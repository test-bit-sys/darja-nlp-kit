"""Master Builder for the Indexed Algerian Knowledge Lake (SQLite FTS5 + DarjaPhonex + Parquet).

Ingests ALL structured, verified Algerian open-source datasets into a single ultra-fast,
zero-dependency SQLite FTS5 + DarjaPhonex Knowledge Lake (`D:/darja_ai_lake/algerian_knowledge_lake.db`)
AND domain-partitioned ZSTD Parquet tables (`D:/darja_ai_lake/structured_packs/`):

  1. Core darja-nlp-kit Knowledge (69 Wilayas, 1,541 Communes, 85 Procedures, 42 Laws,
     50 KB Guides, 129 Encyclopedia/Figures, 108 Landmarks, 100 Verbs, 116 Tamazight,
     85 Proverbs, 52 Dishes, 42 Traditions, 141 Franco-Darja, 122 Slang, USSD & Portals)
  2. GeoAlgeria FULL (MIT — 44 JSON datasets, ~84,500 verified Algerian facilities across
     Schools, Mosques, Hospitals, Clinics, Pharmacies, Post Offices, ATMs, Banks, CFPA,
     Universities, Sports, Youth, Culture, Tourism, Buses, Railways, Airports, Telecom 5G,
     Civil Protection, Agriculture, Delivery Stop-Desks, ANEM, Dairas, Wilaya Lineage)
  3. Official Algerian Medicines Nomenclature (4,627 registered medicines in Algeria)
  4. Official Algerian Legislation (Civil Code Art. 1..1000+, Constitution, Finance Law
     PLF-2027 15 chapters, Family/Penal/Traffic Codes 907 articles, AlgerianLegalBench,
     and IPFS Algeria Laws IR)
  5. Open Higher Education & Logistics (dzcode-io/kuliya 206 faculties + dzship 102 couriers)
  6. Algerian Scientific Research (DarjaCore/asjp-cerist CERIST academic papers)
  7. Algerian Wikipedia Encyclopedia (CC-BY-SA 4.0 — Arabic, Kabyle & French articles)
  8. Tamazight / Kabyle / Tifinagh & Darja Dictionaries (Awras Darija Dictionary,
     Kabyle Verbs, 1002 Amazigh Proverbs, Tafsut Kabyle Math, DGLAI, AmaWar)

Usage:
    python scripts/build_algerian_knowledge_lake.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sqlite3
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PY_PKG = ROOT / "packages" / "python"
SCRIPTS_DIR = ROOT / "scripts"
for p in (str(PY_PKG), str(SCRIPTS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from darja_nlp.lake import init_lake_schema
from darja_nlp.normalizer import normalize
from darja_nlp.phonetic import darja_phonetic_key
from dz_algorithms import (
    Law1807PIIScrubber,
    ShardedParquetWriter,
    clean_text,
    classify_algerian_domain,
    detect_script,
    detect_wilaya_code_fast,
    normalize_for_hash,
)

DATA_DIR = ROOT / "data"
RAW_DIR = Path("D:/darja_open_sources") if Path("D:/").exists() else (ROOT / "scratch_corpus" / "open_sources")
LAKE_DIR = Path("D:/darja_ai_lake") if Path("D:/").exists() else (ROOT / "data" / "packs" / "lake")

_RE_TOK = re.compile(r"[a-zA-Z\u00C0-\u024F\u0600-\u06FF\u2D30-\u2D7F0-9]+")


def _safe_int(val: Any) -> Optional[int]:
    if val is None:
        return None
    s = str(val).strip()
    if s.isdigit():
        n = int(s)
        return n if 1 <= n <= 69 else None
    return None


def _extract_list(obj: Any) -> List[Dict[str, Any]]:
    if isinstance(obj, list):
        return [x for x in obj if isinstance(x, dict)]
    if isinstance(obj, dict):
        for v in obj.values():
            if isinstance(v, list) and v and isinstance(v[0], dict):
                return v
    return []


def _phonetic_keys_for_doc(title: str, title_alt: str, commune: str) -> List[str]:
    combo = f"{title} {title_alt} {commune}"
    toks = _RE_TOK.findall(normalize(combo).lower())
    seen: Set[str] = set()
    out: List[str] = []
    for t in toks[:14]:
        if len(t) >= 3 and not t.isdigit():
            k = darja_phonetic_key(t, strip_articles=True)
            if len(k) >= 2 and k not in seen:
                seen.add(k)
                out.append(k)
    return out[:10]


class KnowledgeLakeBuilder:
    def __init__(self, db_path: Path, parquet_dir: Path) -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.db_path = db_path
        self.tmp_db_path = db_path.with_suffix(".building.db")
        for extra in (self.tmp_db_path, Path(str(self.tmp_db_path) + "-wal"), Path(str(self.tmp_db_path) + "-shm")):
            if extra.exists():
                extra.unlink()
        self.conn = sqlite3.connect(str(self.tmp_db_path))
        init_lake_schema(self.conn)
        self.pq_writer = ShardedParquetWriter(parquet_dir, shard_size=40_000, compression="zstd")
        self.seen_ids: Set[str] = set()
        self.seen_content_hashes: Set[str] = set()
        self.doc_batch: List[Tuple[Any, ...]] = []
        self.total_docs = 0
        self.by_domain: Counter[str] = Counter()
        self.by_source: Counter[str] = Counter()

    def add_doc(
        self,
        *,
        doc_id: str,
        title: str,
        content: str,
        domain: str,
        source: str,
        license_name: str = "MIT",
        title_alt: str = "",
        subdomain: str = "",
        wilaya_code: Optional[int] = None,
        commune: str = "",
        lang: str = "",
        quality_score: float = 0.88,
        tier: str = "gold",
        metadata: Optional[Dict[str, Any]] = None,
        dedup_content: bool = True,
    ) -> bool:
        t = clean_text(title)[:240]
        c = clean_text(content, preserve_newlines=True)
        if not t or len(c) < 6:
            return False

        did = doc_id[:120]
        if did in self.seen_ids:
            return False

        if dedup_content:
            ch = hashlib.blake2b(f"{domain}:{normalize_for_hash(t)}:{normalize_for_hash(c[:300])}".encode("utf-8", errors="ignore"), digest_size=8).hexdigest()
            if ch in self.seen_content_hashes:
                return False
            self.seen_content_hashes.add(ch)

        self.seen_ids.add(did)
        wc = wilaya_code if (wilaya_code is not None and 1 <= wilaya_code <= 69) else detect_wilaya_code_fast(f"{t} {commune} {c[:500]}")
        lg = lang or detect_script(f"{t} {c[:200]}")
        meta_json = json.dumps(metadata or {}, ensure_ascii=False)

        self.doc_batch.append((
            did, t, clean_text(title_alt)[:240], domain, subdomain[:60], source,
            license_name[:80], wc, clean_text(commune)[:80], lg[:24],
            round(float(quality_score), 3), tier, c, meta_json,
        ))
        self.pq_writer.add(
            domain,
            {
                "id": did,
                "title": t,
                "title_alt": clean_text(title_alt)[:240],
                "domain": domain,
                "subdomain": subdomain[:60],
                "source": source,
                "license": license_name[:80],
                "wilaya_code": int(wc) if wc is not None else 0,
                "commune": clean_text(commune)[:80],
                "lang": lg[:24],
                "quality_score": round(float(quality_score), 3),
                "tier": tier,
                "est_tokens": max(1, int(len(c) / 3.8)),
                "content": c,
            },
        )
        self.total_docs += 1
        self.by_domain[domain] += 1
        self.by_source[source] += 1

        if len(self.doc_batch) >= 4000:
            self._flush_sql()
        return True

    def _flush_sql(self) -> None:
        if not self.doc_batch:
            return
        self.conn.executemany(
            """
            INSERT OR IGNORE INTO docs
            (id, title, title_alt, domain, subdomain, source, license, wilaya_code, commune, lang, quality_score, tier, content, metadata_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            self.doc_batch,
        )
        self.conn.commit()
        self.doc_batch.clear()

    def build_indexes_and_close(self, meta_info: Dict[str, Any]) -> Dict[str, Any]:
        self._flush_sql()
        print("[LAKE] Building SQLite FTS5 inverted index (BM25)...", flush=True)
        self.conn.execute("INSERT INTO docs_fts(docs_fts) VALUES('rebuild');")
        self.conn.commit()

        print("[LAKE] Building DarjaPhonex cross-script phonetic index...", flush=True)
        phon_batch: List[Tuple[str, int]] = []
        cur = self.conn.execute("SELECT rowid, title, title_alt, commune FROM docs")
        for rid, title, title_alt, commune in cur:
            for pk in _phonetic_keys_for_doc(title or "", title_alt or "", commune or ""):
                phon_batch.append((pk, int(rid)))
            if len(phon_batch) >= 25_000:
                self.conn.executemany("INSERT INTO phonetic_idx(phon_key, doc_rowid) VALUES (?, ?)", phon_batch)
                phon_batch.clear()
        if phon_batch:
            self.conn.executemany("INSERT INTO phonetic_idx(phon_key, doc_rowid) VALUES (?, ?)", phon_batch)
        self.conn.commit()

        for k, v in meta_info.items():
            self.conn.execute("INSERT OR REPLACE INTO lake_meta(key, value) VALUES (?, ?)", (str(k), str(v)))
        self.conn.commit()

        print("[LAKE] Optimizing SQLite FTS5 & running ANALYZE...", flush=True)
        self.conn.execute("INSERT INTO docs_fts(docs_fts) VALUES('optimize');")
        self.conn.execute("ANALYZE;")
        self.conn.commit()
        self.conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
        self.conn.execute("PRAGMA journal_mode = DELETE;")
        self.conn.close()
        # Atomically swap newly built DB into place
        for extra in (Path(str(self.db_path) + "-wal"), Path(str(self.db_path) + "-shm")):
            if extra.exists():
                extra.unlink(missing_ok=True)
        self.tmp_db_path.replace(self.db_path)

        pq_stats = self.pq_writer.finalize()
        return {
            "db_path": str(self.db_path),
            "db_size_mb": round(self.db_path.stat().st_size / (1024 * 1024), 2),
            "total_docs": self.total_docs,
            "by_domain": dict(self.by_domain.most_common()),
            "by_source": dict(self.by_source.most_common()),
            "structured_parquet": pq_stats,
        }


# ---------------------------------------------------------------------------
# Ingestors per Source Family
# ---------------------------------------------------------------------------
def ingest_core_kit(b: KnowledgeLakeBuilder) -> None:
    print("[1/8] Ingesting Core darja-nlp-kit Curated Datasets...", flush=True)
    # Wilayas
    for w in json.loads((DATA_DIR / "wilayas.json").read_text(encoding="utf-8")):
        code = int(w["code"])
        aliases = ", ".join(w.get("aliases") or [])
        communes = "، ".join(w.get("communes_sample") or [])
        b.add_doc(
            doc_id=f"core_wilaya_{code:02d}",
            title=f"ولاية {w['name_ar']} ({w['code_str']})",
            title_alt=f"Wilaya {w['name_fr']} {w.get('name_en','')}",
            domain="geography_infra",
            subdomain="wilaya_69",
            source="darja_nlp_core",
            license_name="MIT",
            wilaya_code=code,
            lang="ar",
            quality_score=0.98,
            content=f"ولاية {w['name_ar']} ({w['name_fr']}) — الرمز الرسمي: {w['code_str']} | التقسيم: {w.get('era','')} | رمز الهاتف: {w.get('phone_code','')} | الألقاب: {aliases} | أبرز البلديات: {communes}",
        )

    # Communes (1,541)
    comm_data = json.loads((DATA_DIR / "algerian_communes.json").read_text(encoding="utf-8"))
    for idx, c in enumerate(comm_data.get("communes", [])):
        wc = _safe_int(c.get("w"))
        ar = str(c.get("ar") or "")
        fr = str(c.get("fr") or "")
        daira = str(c.get("d") or "")
        pc = str(c.get("pc") or "")
        b.add_doc(
            doc_id=f"core_commune_{idx:04d}",
            title=f"بلدية {ar} ({pc})" if pc else f"بلدية {ar}",
            title_alt=f"Commune {fr} Daira {daira}",
            domain="geography_infra",
            subdomain="commune_1541",
            source="algeria_cities_core",
            license_name="MIT/Community",
            wilaya_code=wc,
            commune=ar or fr,
            lang="ar",
            quality_score=0.95,
            content=f"بلدية {ar} ({fr}) — الدائرة: {daira} | الولاية رقم: {c.get('ws', wc)} | الرمز البريدي (بريد الجزائر): {pc}",
        )

    # Procedures (85)
    proc_data = json.loads((DATA_DIR / "algerian_procedures.json").read_text(encoding="utf-8"))
    for p in proc_data.get("procedures", []):
        docs = "، ".join(p.get("documents_required") or [])
        steps = " | ".join(p.get("steps") or [])
        b.add_doc(
            doc_id=f"core_proc_{p['id']}",
            title=p.get("title_ar", ""),
            title_alt=p.get("title_fr", ""),
            domain="admin_procedures",
            subdomain=str(p.get("category", "")),
            source="darja_nlp_procedures",
            license_name="MIT",
            lang="ar",
            quality_score=0.99,
            content=f"{p.get('darja_guide','')}\nالوثائق المطلوبة: {docs}\nالرسوم/الطوابع: {p.get('fees_dzd','')}\nمكان الإيداع: {p.get('where_to_apply','')}\nالبوابة الرسمية: {p.get('online_portal','')}\nالخطوات: {steps}",
            metadata={"fees_dzd": p.get("fees_dzd"), "online_portal": p.get("online_portal"), "last_verified": p.get("last_verified")},
        )

    # Curated Law (42)
    law_data = json.loads((DATA_DIR / "algerian_law.json").read_text(encoding="utf-8"))
    for lw in law_data.get("entries", []):
        pts = " • ".join(lw.get("key_points") or [])
        b.add_doc(
            doc_id=f"core_law_{lw['id']}",
            title=lw.get("title_ar", ""),
            title_alt=lw.get("title_fr", ""),
            domain="law_legislation",
            subdomain=str(lw.get("domain", "")),
            source="darja_nlp_law",
            license_name="MIT",
            lang="ar",
            quality_score=0.99,
            content=f"{lw.get('legal_reference','')}\n{lw.get('summary_ar','')}\nشرح بالدارجة: {lw.get('darja_explanation','')}\nأهم النقاط: {pts}",
            metadata={"legal_reference": lw.get("legal_reference"), "source_url": lw.get("source_url")},
        )

    # DZ Knowledge KB (50)
    kb_data = json.loads((DATA_DIR / "dz_knowledge_kb.json").read_text(encoding="utf-8"))
    for e in kb_data.get("entries", []):
        dom, _ = classify_algerian_domain(f"{e.get('title_ar','')} {e.get('content_ar','')}")
        b.add_doc(
            doc_id=f"core_kb_{e['id']}",
            title=e.get("title_ar", ""),
            title_alt=e.get("title_fr", ""),
            domain=dom,
            subdomain=str(e.get("category", "")),
            source="darja_nlp_kb",
            license_name="MIT",
            lang="ar",
            quality_score=0.97,
            content=f"{e.get('content_darja','')}\n{e.get('content_ar','')}",
        )

    # Encyclopedia (History, Eco/Agri, Regional Dialects, Medical Darja, Algerian Figures)
    enc = json.loads((DATA_DIR / "algerian_encyclopedia.json").read_text(encoding="utf-8"))
    for row in enc.get("history_timeline", []):
        b.add_doc(
            doc_id=f"core_hist_{row.get('id', row.get('period',''))}",
            title=f"{row.get('period','')} — {row.get('title_ar','')}",
            title_alt=row.get("title_fr", ""),
            domain="history_biography",
            subdomain="history_timeline",
            source="darja_nlp_encyclopedia",
            license_name="MIT",
            lang="ar",
            quality_score=0.97,
            content=str(row.get("summary_ar", "")),
        )
    for row in enc.get("geography_economy", []):
        dom = "agriculture_env" if row.get("domain") in ("agriculture", "environment") else "economy_finance"
        b.add_doc(
            doc_id=f"core_eco_{row.get('id','')}",
            title=str(row.get("title_ar", "")),
            domain=dom,
            subdomain=str(row.get("domain", "economy")),
            source="darja_nlp_encyclopedia",
            license_name="MIT",
            lang="ar",
            quality_score=0.96,
            content=str(row.get("summary_ar", "")),
        )
    for row in enc.get("algerian_figures", []):
        b.add_doc(
            doc_id=f"core_fig_{row.get('id','')}",
            title=f"{row.get('name_ar','')} ({row.get('era','')})",
            title_alt=str(row.get("name_fr", "")),
            domain="history_biography",
            subdomain=str(row.get("domain", "biography")),
            source="darja_nlp_encyclopedia",
            license_name="MIT",
            wilaya_code=_safe_int(row.get("wilaya_code")),
            lang="ar",
            quality_score=0.98,
            content=f"{row.get('name_ar','')} ({row.get('name_fr','')}, {row.get('era','')}): {row.get('summary_ar','')}",
        )
    for idx, row in enumerate(enc.get("regional_equivalents", [])):
        b.add_doc(
            doc_id=f"core_reg_{idx:03d}",
            title=f"مرادفات «{row.get('concept_ar','')}» في اللهجات الجزائرية",
            title_alt=str(row.get("concept_fr", "")),
            domain="dialects_darja",
            subdomain="regional_atlas",
            source="darja_nlp_encyclopedia",
            license_name="MIT",
            lang="ar",
            quality_score=0.97,
            content=f"المفهوم: {row.get('concept_ar','')} | العاصمة: {row.get('center','')} | الغرب: {row.get('west','')} | الشرق: {row.get('east','')} | الهضاب: {row.get('highlands','')} | القبائل: {row.get('kabyle','')} | الجنوب: {row.get('south','')}",
        )
    for idx, row in enumerate(enc.get("medical_darja", [])):
        b.add_doc(
            doc_id=f"core_med_{idx:03d}",
            title=f"الدارجة الطبية: {row.get('term_darja','')} ({row.get('medical_ar','')})",
            title_alt=str(row.get("medical_fr", "")),
            domain="health_medicine",
            subdomain="medical_darja",
            source="darja_nlp_encyclopedia",
            license_name="MIT",
            lang="ar",
            quality_score=0.97,
            content=f"المصطلح بالدارجة: {row.get('term_darja','')} | المصطلح الطبي: {row.get('medical_ar','')} ({row.get('medical_fr','')}) | التخصص: {row.get('specialty','')} | ملاحظة: {row.get('note','')}",
        )

    # Culture: 108 Landmarks (69/69 wilayas!), 85 Proverbs, 52 Dishes, 42 Traditions
    cult = json.loads((DATA_DIR / "culture.json").read_text(encoding="utf-8"))
    for idx, lm in enumerate(cult.get("landmarks", [])):
        b.add_doc(
            doc_id=f"core_lmk_{lm.get('id', idx)}",
            title=str(lm.get("name", "")),
            title_alt=str(lm.get("city", "")),
            domain="culture_heritage",
            subdomain="landmark_69",
            source="darja_nlp_culture",
            license_name="MIT",
            wilaya_code=_safe_int(lm.get("wilaya_code")),
            commune=str(lm.get("city", "")),
            lang="ar",
            quality_score=0.98,
            content=f"معلم جزائري: {lm.get('name','')} ({lm.get('city','')}) — التصنيف: {lm.get('category','')} — {lm.get('description','')}",
        )
    for idx, p in enumerate(cult.get("proverbs", [])):
        b.add_doc(
            doc_id=f"core_prv_{p.get('id', idx)}",
            title=f"مثل شعبي جزائري: {p.get('text','')}",
            title_alt=str(p.get("arabizi", "")),
            domain="culture_heritage",
            subdomain="proverb",
            source="darja_nlp_culture",
            license_name="MIT",
            lang="ar",
            quality_score=0.96,
            content=f"المثل: «{p.get('text','')}» ({p.get('arabizi','')}) — المعنى: {p.get('meaning','')} | المنطقة: {p.get('region','')}",
        )
    for idx, f in enumerate(cult.get("gastronomy", [])):
        b.add_doc(
            doc_id=f"core_food_{f.get('id', idx)}",
            title=f"أكلة جزائرية: {f.get('name','')}",
            title_alt=str(f.get("arabizi", "")),
            domain="culture_heritage",
            subdomain="gastronomy",
            source="darja_nlp_culture",
            license_name="MIT",
            lang="ar",
            quality_score=0.96,
            content=f"{f.get('name','')} ({f.get('arabizi','')}) — الأصل: {f.get('origin','')} — {f.get('description','')}",
        )
    for idx, t in enumerate(cult.get("traditions", [])):
        b.add_doc(
            doc_id=f"core_trd_{t.get('id', idx)}",
            title=f"تراث جزائري: {t.get('name','')}",
            title_alt=str(t.get("arabizi", "")),
            domain="culture_heritage",
            subdomain="tradition_unesco" if t.get("unesco") else "tradition",
            source="darja_nlp_culture",
            license_name="MIT",
            lang="ar",
            quality_score=0.97,
            content=f"{t.get('name','')} ({t.get('arabizi','')}) — المنطقة: {t.get('region','')} — {'مصنف باليونسكو — ' if t.get('unesco') else ''}{t.get('description','')}",
        )

    # Darja Verbs (100) + Tamazight (116) + Institutions/Clubs + Franco-Darja + Slang + USSD/Portals
    verbs = json.loads((DATA_DIR / "darja_verbs.json").read_text(encoding="utf-8")).get("verbs", [])
    for idx, v in enumerate(verbs):
        b.add_doc(
            doc_id=f"core_verb_{idx:03d}",
            title=f"الفعل الدارجي «{v.get('verb_ar','')}» ({v.get('msa_ar','')})",
            title_alt=f"{v.get('arabizi','')} {v.get('fr','')} {v.get('en','')}",
            domain="dialects_darja",
            subdomain="darja_verb",
            source="darja_nlp_verbs",
            license_name="MIT",
            lang="ar",
            quality_score=0.98,
            content=f"الفعل: {v.get('verb_ar','')} ({v.get('arabizi','')}) | الفصحى: {v.get('msa_ar','')} | FR: {v.get('fr','')} | EN: {v.get('en','')} | الماضي (أنا): {v.get('past_ana','')} | المضارع (أنا): {v.get('present_ana','')} | الأمر: {v.get('imperative','')} | النفي: {v.get('negation_present','')} | مثال: {v.get('example_darja','')}",
        )

    soc = json.loads((DATA_DIR / "algerian_society.json").read_text(encoding="utf-8"))
    for idx, tz in enumerate(soc.get("tamazight_terms", [])):
        tif = tz.get("tifinagh", "")
        b.add_doc(
            doc_id=f"core_tz_{idx:03d}",
            title=f"{tz.get('term','')} ({tz.get('latin','')}) {tif}".strip(),
            title_alt=str(tz.get("meaning_ar", "")),
            domain="tamazight_amazigh",
            subdomain=str(tz.get("variant", "tamazight")),
            source="darja_nlp_society",
            license_name="MIT",
            lang="tifinagh_mixed" if tif else "ar",
            quality_score=0.97,
            content=f"مصطلح أمازيغي ({tz.get('variant','')}): {tz.get('term','')} | لاتيني: {tz.get('latin','')} | تيفيناغ: {tif} | المعنى: {tz.get('meaning_ar','')}",
        )
    for inst in soc.get("institutions", []):
        b.add_doc(
            doc_id=f"core_inst_{inst.get('code','')}",
            title=f"{inst.get('name_ar','')} ({inst.get('code','')})",
            title_alt=" ".join(inst.get("aliases") or []),
            domain="economy_finance" if inst.get("sector") in ("banking", "finance", "fintech", "commerce") else "admin_procedures",
            subdomain=f"institution_{inst.get('sector','public')}",
            source="darja_nlp_society",
            license_name="MIT",
            lang="ar",
            quality_score=0.98,
            content=f"مؤسسة/هيئة جزائرية: {inst.get('name_ar','')} ({inst.get('code','')}) | القطاع: {inst.get('sector','')} | الوصف: {inst.get('description','')} | المرادفات: {', '.join(inst.get('aliases') or [])}",
        )
    for club in soc.get("football_clubs", []):
        b.add_doc(
            doc_id=f"core_club_{club.get('code','')}",
            title=f"{club.get('name_ar','')} ({club.get('code','')})",
            title_alt=" ".join(club.get("aliases") or []),
            domain="sports_media",
            subdomain="football_club_dz",
            source="darja_nlp_society",
            license_name="MIT",
            wilaya_code=_safe_int(club.get("wilaya_code")),
            lang="ar",
            quality_score=0.96,
            content=f"نادي كرة قدم جزائري: {club.get('name_ar','')} ({club.get('code','')}) | الألقاب: {', '.join(club.get('aliases') or [])}",
        )

    svc = json.loads((DATA_DIR / "algerian_services.json").read_text(encoding="utf-8"))
    for u in svc.get("emergency_and_ussd", []):
        b.add_doc(
            doc_id=f"core_ussd_{u['code']}",
            title=f"رمز {u['code']} — {u['name_ar']}",
            title_alt=str(u.get("name_fr", "")),
            domain="geography_infra",
            subdomain="emergency_ussd",
            source="darja_nlp_services",
            license_name="MIT",
            lang="ar",
            quality_score=0.99,
            content=f"الرقم/الرمز: {u['code']} | الخدمة: {u['name_ar']} ({u.get('name_fr','')}) | المزود: {u.get('provider','')} | التكلفة: {u.get('cost','')} | التفاصيل: {u.get('notes','')}",
        )
    for pt in svc.get("official_portals", []):
        b.add_doc(
            doc_id=f"core_{pt['id']}",
            title=str(pt.get("name_ar", "")),
            title_alt=str(pt.get("ministry", "")),
            domain="admin_procedures",
            subdomain="official_portal",
            source="darja_nlp_services",
            license_name="MIT",
            lang="ar",
            quality_score=0.99,
            content=f"البوابة الرسمية: {pt.get('name_ar','')} | الوزارة/الهيئة: {pt.get('ministry','')} | الرابط الرسمي: {pt.get('url','')}",
        )


def ingest_geoalgeria_full(b: KnowledgeLakeBuilder) -> None:
    print("[2/8] Ingesting GeoAlgeria FULL (44 MIT datasets — ~84,500 records)...", flush=True)
    geo_dir = RAW_DIR / "geoalgeria_full"
    if not geo_dir.exists():
        print("  [SKIP] geoalgeria_full not found.", flush=True)
        return

    domain_map = {
        "ecoles": ("education_science", "school"),
        "enseignement_superieur": ("education_science", "university"),
        "formation_professionnelle": ("education_science", "cfpa_vocational"),
        "mosquees": ("religion_society", "mosque"),
        "sante": ("health_medicine", "hospital"),
        "cliniques": ("health_medicine", "clinic"),
        "pharmacies": ("health_medicine", "pharmacy"),
        "industrie_pharmaceutique": ("health_medicine", "pharma_industry"),
        "poste_postoffices": ("economy_finance", "post_office"),
        "poste_atms": ("economy_finance", "post_atm"),
        "banques_banks": ("economy_finance", "bank"),
        "banques_branches": ("economy_finance", "bank_branch"),
        "livraison_carriers": ("ecommerce_logistics", "delivery_carrier"),
        "livraison_stopdesks": ("ecommerce_logistics", "cod_stopdesk"),
        "emploi_alem": ("admin_procedures", "anem_alem"),
        "emploi_awem": ("admin_procedures", "anem_awem"),
        "agriculture": ("agriculture_env", "agriculture_infra"),
        "dataset_burned_area": ("agriculture_env", "forest_fires"),
        "culture": ("culture_heritage", "cultural_venue"),
        "tourisme_historic": ("culture_heritage", "historic_site"),
        "tourisme_attractions": ("geography_infra", "tourism_attraction"),
        "tourisme_lodging": ("geography_infra", "hotel_lodging"),
        "tourisme_parks": ("agriculture_env", "national_park"),
        "tourisme_thermal_springs": ("geography_infra", "thermal_spring"),
        "sports": ("sports_media", "sports_facility"),
        "jeunesse": ("sports_media", "youth_center"),
        "aviation_airports": ("geography_infra", "airport"),
        "aviation_routes": ("geography_infra", "flight_route"),
        "ferroviaire": ("geography_infra", "train_station"),
        "gares_routieres": ("geography_infra", "bus_terminal"),
        "buses_stations": ("geography_infra", "bus_station"),
        "buses_lines": ("geography_infra", "bus_line"),
        "buses_operators": ("geography_infra", "bus_operator"),
        "protection_civile": ("geography_infra", "civil_protection"),
        "djezzy_boutiques": ("geography_infra", "telecom_djezzy"),
        "mobilis_agences": ("geography_infra", "telecom_mobilis"),
        "mobilis_pdv": ("geography_infra", "telecom_mobilis_pdv"),
        "ooredoo_stores": ("geography_infra", "telecom_ooredoo"),
        "telecom_5g_djezzy": ("geography_infra", "telecom_5g_djezzy"),
        "telecom_5g_mobilis": ("geography_infra", "telecom_5g_mobilis"),
        "telecom_5g_ooredoo": ("geography_infra", "telecom_5g_ooredoo"),
        "dataset_dairas": ("geography_infra", "daira"),
        "dataset_wilaya_lineage": ("geography_infra", "wilaya_lineage"),
        "dataset_name_history": ("history_biography", "place_name_history"),
    }

    for path in sorted(geo_dir.glob("*.json")):
        slug = path.stem
        dom, subdom = domain_map.get(slug, ("geography_infra", slug))
        try:
            raw_obj = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            continue
        rows = _extract_list(raw_obj)
        added = 0
        for idx, r in enumerate(rows):
            name_ar = str(r.get("name_ar") or "").strip()
            name_fr = str(r.get("name_fr") or r.get("name") or "").strip()
            title = name_ar or name_fr or f"{subdom} #{idx + 1}"
            title_alt = name_fr if name_ar and name_fr != name_ar else str(r.get("name_en") or "")
            wc = _safe_int(r.get("wilaya_code") or r.get("code"))
            comm = str(r.get("commune_ar") or r.get("commune") or "").strip()
            addr = str(r.get("address") or "").strip()
            parts = [f"{title}"]
            if title_alt:
                parts.append(f"({title_alt})")
            parts.append(f"— {subdom}")
            if wc is not None:
                parts.append(f"| الولاية: {wc:02d}")
            if comm:
                parts.append(f"| البلدية: {comm}")
            if addr:
                parts.append(f"| العنوان: {addr}")
            if r.get("carrier") or r.get("operator"):
                parts.append(f"| المشغل: {r.get('carrier') or r.get('operator')}")
            if r.get("website"):
                parts.append(f"| الموقع: {r['website']}")
            if r.get("lat") is not None and r.get("lng") is not None:
                parts.append(f"| الإحداثيات: {r['lat']}, {r['lng']}")
            if slug == "aviation_routes":
                title = f"خط جوي: {r.get('from','')} -> {r.get('to','')} ({r.get('carrier','')})"
                parts = [f"رحلة طيران داخلي/دولي: من {r.get('from','')} إلى {r.get('to','')} | الشركة: {r.get('carrier','')} | الرحلة: {r.get('flight','')}"]
            elif slug == "dataset_wilaya_lineage":
                title = f"تاريخ وتقسيم الولاية رقم {r.get('code','')}"
                parts = [f"التسلسل الإداري للولاية {r.get('code','')}: سنة الإنشاء {r.get('created','')} | في تقسيم 58 ولاية: {r.get('wilaya_code_58','')} | في تقسيم 48 ولاية: {r.get('wilaya_code_48','')}"]

            rid = str(r.get("id") or f"{idx:06d}")
            ok = b.add_doc(
                doc_id=f"geo_{slug}_{rid}_{idx}",
                title=title,
                title_alt=title_alt,
                domain=dom,
                subdomain=subdom,
                source=f"geoalgeria/{slug}",
                license_name="MIT",
                wilaya_code=wc,
                commune=comm,
                lang="ar" if name_ar else "latin_fr",
                quality_score=0.90,
                content=" ".join(parts),
                metadata={k: r[k] for k in ("lat", "lng", "commune_code", "type", "website") if r.get(k) is not None},
                dedup_content=False,
            )
            if ok:
                added += 1
        print(f"  [GEO] {slug:28s} -> +{added:6,d} docs ({dom})", flush=True)


def ingest_algerian_medicines(b: KnowledgeLakeBuilder) -> None:
    print("[3/8] Ingesting Official Algerian Pharmaceutical Nomenclature (4,627 medicines)...", flush=True)
    p = RAW_DIR / "medical_pharma" / "nomenclature_medicaments_dz.json"
    if not p.exists():
        return
    raw = json.loads(p.read_text(encoding="utf-8", errors="replace"))
    rows = []
    for blk in raw:
        if isinstance(blk, dict) and isinstance(blk.get("data"), list):
            rows.extend(blk["data"])
    added = 0
    for idx, m in enumerate(rows):
        brand = str(m.get("NOM_DE_MARQUE") or "").strip()
        dci = str(m.get("DENOMINATION_COMMUNE_INTERNATIONALE") or "").strip()
        forme = str(m.get("FORME") or "").strip()
        dosage = str(m.get("DOSAGE") or "").strip()
        cond = str(m.get("COND") or "").strip()
        lab = str(m.get("LABORATOIRES_DETENTEUR_DE_LA_DECISION_DENREGISTREMENT") or "").strip()
        country = str(m.get("PAYS_DU_LABORATOIRE_DETENTEUR_DE_LA_DECISION_DENREGISTREMENT") or "").strip()
        price = str(m.get("PRIX_PORTE_SUR_LA_DECISION_DENREGISTREMENT") or "").strip()
        remb = str(m.get("REMBOURSEMENT") or "").strip()
        reg = str(m.get("NUM_ENREGISTREMENT") or "").strip()
        if not brand and not dci:
            continue
        title = f"{brand} — {dci}" if brand and dci else (brand or dci)
        content = (
            f"دواء مسجل في النومونكلاتور الوطني الجزائري: {brand} | المادة الفعالة (DCI): {dci} "
            f"| الشكل الصيدلاني: {forme} | الجرعة: {dosage} | التعبئة: {cond} "
            f"| المخبر: {lab} ({country}) | رقم التسجيل: {reg}"
            + (f" | السعر المرجعي: {price}" if price else "")
            + (f" | التعويض (الشفاء): {remb}" if remb else "")
            + " | تنبيه: يُرجى استشارة الطبيب أو الصيدلي قبل استخدام أي دواء."
        )
        if b.add_doc(
            doc_id=f"med_dz_nom_{m.get('ID', idx)}_{idx}",
            title=title,
            title_alt=f"{dci} {forme} {dosage}",
            domain="health_medicine",
            subdomain="nomenclature_medicaments",
            source="nomenclature_medicaments_dz",
            license_name="Public Official Nomenclature (MIPH Algeria)",
            lang="latin_fr",
            quality_score=0.95,
            content=content,
            metadata={"dci": dci, "brand": brand, "lab": lab, "country": country, "price": price, "reg": reg},
            dedup_content=False,
        ):
            added += 1
    print(f"  [MED] Official Algerian Medicines -> +{added:,} docs", flush=True)


def _split_markdown_articles(md_text: str, prefix_regex: str) -> List[Tuple[str, str]]:
    """Split legal Markdown into (article_title, article_body) chunks cleanly."""
    pat = re.compile(prefix_regex, re.MULTILINE | re.IGNORECASE)
    matches = list(pat.finditer(md_text))
    if not matches:
        # Fallback to paragraph chunks
        chunks = [c.strip() for c in re.split(r"\n#{1,3}\s+", md_text) if len(c.strip()) >= 80]
        return [(c.splitlines()[0][:120], c) for c in chunks]
    out: List[Tuple[str, str]] = []
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(md_text)
        body = md_text[start:end].strip()
        first_line = body.splitlines()[0].strip("#* ")[:150]
        if len(body) >= 40:
            out.append((first_line, body[:3500]))
    return out


def ingest_official_laws(b: KnowledgeLakeBuilder) -> None:
    print("[4/8] Ingesting Official Algerian Legislation (Civil Code, Constitution, PLF-2027, Family/Penal/Traffic, LegalBench, IPFS Laws)...", flush=True)
    # 1) Algerian Civil Code (MIT)
    cc_p = RAW_DIR / "law_official" / "algerian_code_civil.md"
    if cc_p.exists():
        chunks = _split_markdown_articles(
            cc_p.read_text(encoding="utf-8", errors="replace"),
            r"^(?:\*\*)?(?:Art(?:icle)?\.?\s+\d+|المادة\s+\d+)",
        )
        added = 0
        for idx, (title, body) in enumerate(chunks):
            if b.add_doc(
                doc_id=f"law_civil_{idx:04d}",
                title=f"القانون المدني الجزائري — {title}",
                title_alt="Code Civil Algérien (Ordonnance 75-58)",
                domain="law_legislation",
                subdomain="code_civil",
                source="algerian_code_civil_mit",
                license_name="MIT / Official JORADP",
                quality_score=0.97,
                content=body,
            ):
                added += 1
        print(f"  [LAW] Algerian Civil Code -> +{added:,} articles", flush=True)

    # 2) Algerian Constitution (MIT)
    co_p = RAW_DIR / "law_official" / "algerian_constitution.md"
    if co_p.exists():
        chunks = _split_markdown_articles(
            co_p.read_text(encoding="utf-8", errors="replace"),
            r"^(?:#+\s*)?(?:\*\*)?(?:Art(?:icle)?\.?\s+\d+|PREAMBULE|TITRE\s+[IVX]+)",
        )
        added = 0
        for idx, (title, body) in enumerate(chunks):
            if b.add_doc(
                doc_id=f"law_consti_{idx:04d}",
                title=f"الدستور الجزائري — {title}",
                title_alt="Constitution de la République Algérienne",
                domain="law_legislation",
                subdomain="constitution",
                source="algerian_constitution_mit",
                license_name="MIT / Official JORADP",
                quality_score=0.98,
                content=body,
            ):
                added += 1
        print(f"  [LAW] Algerian Constitution -> +{added:,} articles", flush=True)

    # 3) Algerian Finance Law PLF-2027 (15 Markdown chapters)
    plf_dir = RAW_DIR / "law_official" / "plf_2027_dz"
    if plf_dir.exists():
        added = 0
        for md_f in sorted(plf_dir.glob("*.md")):
            chunks = _split_markdown_articles(
                md_f.read_text(encoding="utf-8", errors="replace"),
                r"^(?:#{1,3}\s+.*|المادة\s+\d+|Art(?:icle)?\.?\s+\d+)",
            )
            for idx, (title, body) in enumerate(chunks):
                if b.add_doc(
                    doc_id=f"law_plf27_{md_f.stem}_{idx:04d}",
                    title=f"قانون المالية (PLF) — {title}",
                    title_alt=md_f.stem,
                    domain="law_legislation",
                    subdomain="finance_law_plf",
                    source="plf_2027_dz",
                    license_name="Public Draft Law (monaam/plf-2027-dz)",
                    quality_score=0.94,
                    content=body,
                ):
                    added += 1
        print(f"  [LAW] Finance Law PLF-2027 -> +{added:,} articles/sections", flush=True)

    # 4) zeynou09/algerian-law-articles (907 Family / Penal / Traffic articles)
    law_pq = RAW_DIR / "law_qa" / "zeynou09__algerian-law-articles" / "data" / "train-00000-of-00001.parquet"
    if law_pq.exists():
        df_l = pd.read_parquet(law_pq)
        added = 0
        for idx, row in df_l.iterrows():
            art_no = str(row.get("article_number") or idx).strip()
            ltype = str(row.get("law_type") or "algerian_law").strip()
            txt = str(row.get("text") or "").strip()
            if len(txt) < 15:
                continue
            if b.add_doc(
                doc_id=f"law_stat_{ltype}_{idx:04d}",
                title=f"المادة {art_no} — {ltype}",
                title_alt=f"Article {art_no} {ltype}",
                domain="law_legislation",
                subdomain=ltype,
                source="zeynou09/algerian-law-articles",
                license_name="Open Legal Research",
                lang="ar",
                quality_score=0.96,
                content=f"المادة {art_no} ({ltype}): {txt}",
            ):
                added += 1
        print(f"  [LAW] Family/Penal/Traffic Statutory Articles -> +{added:,} articles", flush=True)

    # 5) himibraa/AlgerianLegalBench document_registry (official statutes index; test questions excluded from RAG/training)
    alb_dir = RAW_DIR / "law_qa" / "himibraa__AlgerianLegalBench"
    if alb_dir.exists():
        added = 0
        for fp in sorted(alb_dir.rglob("*.json")):
            try:
                obj = json.loads(fp.read_text(encoding="utf-8", errors="replace"))
            except Exception:
                continue
            if isinstance(obj, dict) and isinstance(obj.get("document_registry"), dict):
                for code_id, meta in obj["document_registry"].items():
                    if not isinstance(meta, dict):
                        continue
                    ttl = clean_text(str(meta.get("title") or ""))
                    if not ttl:
                        continue
                    if b.add_doc(
                        doc_id=f"law_alb_reg_{code_id}",
                        title=f"النص التشريعي الجزائري {code_id} — {ttl}",
                        title_alt=code_id,
                        domain="law_legislation",
                        subdomain="statute_registry",
                        source="himibraa/AlgerianLegalBench",
                        license_name="Open Legal Research (Registry)",
                        lang="ar",
                        quality_score=0.95,
                        content=f"مرجع تشريعي جزائري رسمي ({code_id}): {ttl}",
                    ):
                        added += 1
        print(f"  [LAW] AlgerianLegalBench Statute Registry -> +{added:,} docs", flush=True)

    # 6) justicedao/ipfs_algeria_laws_ir (JORADP Official Algerian Journal Officiel!)
    ipfs_dir = RAW_DIR / "law_official" / "justicedao__ipfs_algeria_laws_ir"
    if ipfs_dir.exists():
        added = 0
        # Prioritize canonical/articles.parquet, then data/corpus/part-*.parquet
        all_fps = sorted(
            [p for p in ipfs_dir.rglob("*") if p.is_file() and "postings" not in str(p).lower()],
            key=lambda p: (0 if "articles.parquet" in p.name else (1 if "corpus" in str(p).lower() else 2), str(p)),
        )
        for fp in all_fps:
            if added >= 185_000:
                break
            try:
                if fp.suffix == ".parquet":
                    df = pd.read_parquet(fp)
                    rows_it = df.to_dict("records")
                elif fp.suffix == ".jsonl":
                    rows_it = [json.loads(ln) for ln in fp.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
                elif fp.suffix == ".json":
                    obj = json.loads(fp.read_text(encoding="utf-8", errors="replace"))
                    rows_it = obj if isinstance(obj, list) else ([obj] if isinstance(obj, dict) else [])
                else:
                    continue
            except Exception:
                continue
            for idx, r in enumerate(rows_it):
                if not isinstance(r, dict):
                    continue
                txt = clean_text(str(r.get("text") or r.get("content") or r.get("body") or r.get("passage") or ""), preserve_newlines=True)
                ttl = clean_text(str(r.get("title") or r.get("official_identifier") or r.get("doc_id") or r.get("id") or fp.stem))
                if len(txt) < 60:
                    continue
                first_ln = txt.splitlines()[0].strip()[:140] if txt else ttl
                nice_title = f"{ttl} — {first_ln}" if (len(ttl) <= 16 and first_ln and first_ln != ttl) else ttl
                if b.add_doc(
                    doc_id=f"law_ipfs_{fp.stem}_{idx:05d}",
                    title=nice_title[:180],
                    title_alt=str(r.get("official_identifier") or ""),
                    domain="law_legislation",
                    subdomain="joradp_official",
                    source="justicedao/ipfs_algeria_laws_ir",
                    license_name="JORADP Official Public Law (Algeria)",
                    quality_score=0.95,
                    content=txt[:3500],
                    metadata={k: r[k] for k in ("source_url", "date_issued", "law_status", "official_identifier") if r.get(k) not in (None, "None", "")},
                ):
                    added += 1
                    if added >= 185_000:
                        break
        print(f"  [LAW] IPFS Algeria Laws IR (JORADP) -> +{added:,} official legal articles/passages", flush=True)

    # 7) Journal Officiel Archive (1962-2026 index, CC-BY-4.0 UpGrowth-dz) + Traffic v2 / Family v3
    jo_csv = RAW_DIR / "law_official" / "journal_officiel_archive.csv"
    if jo_csv.exists():
        added_jo = 0
        df_jo = pd.read_csv(jo_csv, on_bad_lines="skip")
        for idx, r in df_jo.iterrows():
            yr = str(r.get("year") or "").strip()
            iss = str(r.get("issue") or "").strip()
            u_ar = str(r.get("url_ar") or "").strip()
            u_fr = str(r.get("url_fr") or "").strip()
            if not yr or not iss:
                continue
            body = f"الجريدة الرسمية للجمهورية الجزائرية الديمقراطية الشعبية — السنة {yr}، العدد {iss}"
            if u_ar and u_ar != "nan":
                body += f" | النسخة العربية: {u_ar}"
            if u_fr and u_fr != "nan":
                body += f" | النسخة الفرنسية: {u_fr}"
            if b.add_doc(
                doc_id=f"law_joradp_arch_{yr}_{iss}",
                title=f"الجريدة الرسمية الجزائرية — العدد {iss} لسنة {yr} (JORADP)",
                title_alt=f"Journal Officiel Algérie {yr} N°{iss}",
                domain="law_legislation",
                subdomain="joradp_archive_index",
                source="UpGrowth-dz/algeria-open-data",
                license_name="CC-BY-4.0",
                lang="ar",
                quality_score=0.94,
                content=body,
                dedup_content=False,
            ):
                added_jo += 1
        print(f"  [LAW] JORADP Archive Index (1962-2026) -> +{added_jo:,} issues", flush=True)

    for slug, sub in (("zeynou09__traffic_law_v2", "traffic_law_v2"), ("zeynou09__family_law_v3", "family_law_v3")):
        sdir = RAW_DIR / "law_qa" / slug
        if not sdir.exists():
            continue
        added_lqa = 0
        for fp in sorted(sdir.rglob("*.parquet")):
            try:
                df_q = pd.read_parquet(fp)
            except Exception:
                continue
            for idx, r in df_q.iterrows():
                ins = clean_text(str(r.get("instruction") or ""))
                inp = clean_text(str(r.get("input") or ""))
                out = clean_text(str(r.get("output") or ""), preserve_newlines=True)
                if len(out) < 20:
                    continue
                if b.add_doc(
                    doc_id=f"law_qa_{sub}_{idx:04d}",
                    title=f"{inp} — {ins}"[:180] if inp else ins[:180],
                    title_alt=sub,
                    domain="law_legislation",
                    subdomain=sub,
                    source=slug.replace("__", "/"),
                    license_name="MIT",
                    lang="ar",
                    quality_score=0.96,
                    content=f"السؤال: {ins}\nالمرجع: {inp}\nالنص/الإجابة: {out}",
                ):
                    added_lqa += 1
        print(f"  [LAW] {slug:38s} -> +{added_lqa:,} legal Q&A docs", flush=True)


def ingest_edu_and_logistics(b: KnowledgeLakeBuilder) -> None:
    print("[5/8] Ingesting dzcode-io/kuliya (Universities/Faculties) & dzship (102 Couriers)...", flush=True)
    kul_p = RAW_DIR / "education" / "kuliya_universities.json"
    if kul_p.exists():
        kul = json.loads(kul_p.read_text(encoding="utf-8", errors="replace"))
        added = 0
        if isinstance(kul, dict):
            for key, val in kul.items():
                if not isinstance(val, dict):
                    continue
                nm = val.get("name") or {}
                ar = str(nm.get("ar") or "").strip()
                fr = str(nm.get("fr") or "").strip()
                en = str(nm.get("en") or "").strip()
                title = ar or fr or en or key
                if b.add_doc(
                    doc_id=f"kuliya_{key.replace('/', '_')}",
                    title=title,
                    title_alt=f"{fr} {en}".strip(),
                    domain="education_science",
                    subdomain="kuliya_faculty",
                    source="dzcode-io/kuliya",
                    license_name="MIT",
                    content=f"مؤسسة/كلية جامعية جزائرية ({key}): {ar} | {fr} | {en} | الموقع: {val.get('website','')}",
                ):
                    added += 1
        print(f"  [EDU] dzcode-io/kuliya -> +{added:,} universities/faculties", flush=True)

    dzs_p = RAW_DIR / "ecommerce_geo" / "dzship_couriers.json"
    if dzs_p.exists():
        couriers = json.loads(dzs_p.read_text(encoding="utf-8", errors="replace"))
        added = 0
        for idx, c in enumerate(couriers):
            if not isinstance(c, dict):
                continue
            name = str(c.get("name") or c.get("key") or "").strip()
            caps = [k for k in ("create", "track", "rates", "desks", "label", "cancel") if c.get(k)]
            if b.add_doc(
                doc_id=f"dzship_{c.get('key', idx)}",
                title=f"شركة توصيل جزائرية: {name}",
                title_alt=str(c.get("platform") or ""),
                domain="ecommerce_logistics",
                subdomain="delivery_courier_102",
                source="DZBuild-com/dzship",
                license_name="MIT",
                lang="latin_fr",
                quality_score=0.94,
                content=f"شركة توصيل في الجزائر: {name} (المفتاح: {c.get('key','')}, المنصة: {c.get('platform','')}) | الميزات المدعومة: {', '.join(caps)}",
            ):
                added += 1
        print(f"  [ECOM] DZBuild-com/dzship -> +{added:,} Algerian couriers", flush=True)


def ingest_asjp_cerist(b: KnowledgeLakeBuilder) -> None:
    print("[6/8] Ingesting DarjaCore/asjp-cerist (21,604 Algerian Scientific Journal Platform CERIST papers)...", flush=True)
    asjp_dir = RAW_DIR / "science_academic" / "DarjaCore__asjp-cerist"
    if not asjp_dir.exists():
        print("  [SKIP] asjp-cerist not yet cached.", flush=True)
        return
    added = 0
    for fp in sorted(asjp_dir.rglob("*")):
        if not fp.is_file() or fp.suffix not in (".jsonl", ".parquet"):
            continue
        if fp.suffix == ".jsonl":
            with open(fp, encoding="utf-8", errors="ignore") as f:
                for idx, line in enumerate(f):
                    if not line.strip():
                        continue
                    try:
                        row = json.loads(line)
                    except Exception:
                        continue
                    title = clean_text(str(row.get("title") or ""))
                    abstract = clean_text(str(row.get("abstract") or ""), preserve_newlines=True)
                    journal = clean_text(str(row.get("journal_title") or ""))
                    kws = clean_text(str(row.get("keywords") or ""))
                    inst = clean_text(str(row.get("institutions") or ""))
                    if not title or len(abstract) < 60:
                        continue
                    dom, _ = classify_algerian_domain(f"{title} {journal} {kws} {abstract[:500]}")
                    if dom == "general_conversation":
                        dom = "education_science"
                    body = f"{title}\nالمجلة: {journal} | الكلمات المفتاحية: {kws} | المؤسسة: {inst}\nالملخص: {abstract}"
                    if b.add_doc(
                        doc_id=f"asjp_{idx:06d}",
                        title=title[:200],
                        title_alt=journal[:160],
                        domain=dom,
                        subdomain="asjp_cerist_paper",
                        source="DarjaCore/asjp-cerist",
                        license_name="ASJP CERIST Open Academic",
                        quality_score=0.95,
                        content=body[:3500],
                        metadata={k: row[k] for k in ("journal_title", "publication_date", "article_url") if row.get(k)},
                    ):
                        added += 1
        elif fp.suffix == ".parquet":
            try:
                df = pd.read_parquet(fp)
            except Exception:
                continue
            for idx, row in enumerate(df.to_dict("records")):
                title = clean_text(str(row.get("title") or row.get("titre") or ""))
                abstract = clean_text(str(row.get("abstract") or row.get("text") or ""), preserve_newlines=True)
                if not title or len(abstract) < 60:
                    continue
                dom, _ = classify_algerian_domain(f"{title} {abstract[:600]}")
                if dom == "general_conversation":
                    dom = "education_science"
                if b.add_doc(
                    doc_id=f"asjp_pq_{fp.stem}_{idx:06d}",
                    title=title[:200],
                    domain=dom,
                    subdomain="asjp_cerist_paper",
                    source="DarjaCore/asjp-cerist",
                    license_name="ASJP CERIST Open Academic",
                    quality_score=0.95,
                    content=abstract[:3500],
                ):
                    added += 1
    print(f"  [SCI] ASJP CERIST Academic Papers -> +{added:,} docs", flush=True)


def ingest_wikipedia_algeria(b: KnowledgeLakeBuilder) -> None:
    print("[7/8] Ingesting Algerian Wikipedia Encyclopedia (AR + KAB + FR, CC-BY-SA 4.0)...", flush=True)
    wiki_dir = RAW_DIR / "wikipedia_algeria"
    if not wiki_dir.exists():
        return
    for fp in sorted(wiki_dir.glob("wikipedia_*_algeria.jsonl")):
        added = 0
        with open(fp, encoding="utf-8") as f:
            for idx, line in enumerate(f):
                if not line.strip():
                    continue
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                lang = str(r.get("lang") or "ar")
                title = str(r.get("title") or "").strip()
                txt = str(r.get("text") or "").strip()
                cat = str(r.get("category") or "")
                if not title or len(txt) < 80:
                    continue
                if lang == "kab":
                    dom = "tamazight_amazigh"
                else:
                    dom, _ = classify_algerian_domain(f"{title} {cat} {txt[:600]}")
                    if dom == "general_conversation":
                        dom = "history_biography" if ("تاريخ" in cat or "ثورة" in cat or "Histoire" in cat) else "culture_heritage"
                if b.add_doc(
                    doc_id=f"wiki_{lang}_{idx:05d}_{hashlib.md5(title.encode('utf-8')).hexdigest()[:8]}",
                    title=title,
                    title_alt=cat,
                    domain=dom,
                    subdomain=f"wikipedia_{lang}",
                    source=f"wikipedia_{lang}_algeria",
                    license_name="CC-BY-SA-4.0",
                    lang="kabyle_latin" if lang == "kab" else ("ar" if lang == "ar" else ("latin_en" if lang == "en" else "latin_fr")),
                    quality_score=0.94,
                    content=txt[:3500],
                    metadata={"url": r.get("url"), "category": cat},
                ):
                    added += 1
        print(f"  [WIKI] {fp.name:30s} -> +{added:,} encyclopedia articles", flush=True)

    # Full Plaintext Kabyle Wikipedia (ffatty/plaintext-wikipedia-full-kabyle, CC-BY-SA-4.0)
    kab_full = RAW_DIR / "tamazight" / "ffatty__plaintext-wikipedia-full-kabyle" / "articles.parquet"
    if kab_full.exists():
        added_kf = 0
        try:
            df_kf = pd.read_parquet(kab_full, columns=["title", "text", "article_url"])
            for idx, r in df_kf.iterrows():
                ttl = clean_text(str(r.get("title") or ""))
                txt = clean_text(str(r.get("text") or ""), preserve_newlines=True)
                if not ttl or len(txt) < 120 or txt.startswith("{|") or "asebter agejdan" in ttl.lower():
                    continue
                if b.add_doc(
                    doc_id=f"wiki_kab_full_{idx:05d}",
                    title=ttl[:180],
                    title_alt="Wikipedia Taqbaylit (Full)",
                    domain="tamazight_amazigh",
                    subdomain="wikipedia_kab_full",
                    source="ffatty/plaintext-wikipedia-full-kabyle",
                    license_name="CC-BY-SA-4.0",
                    lang="kabyle_latin",
                    quality_score=0.94,
                    content=txt[:3500],
                    metadata={"url": str(r.get("article_url") or "")},
                ):
                    added_kf += 1
        except Exception as exc:
            print(f"  [WARN] kab full wiki: {exc}", flush=True)
        print(f"  [WIKI] Full Kabyle Wikipedia (ffatty) -> +{added_kf:,} full articles", flush=True)


def ingest_tamazight_and_lexicons(b: KnowledgeLakeBuilder) -> None:
    print("[8/8] Ingesting Tamazight / Kabyle / Tifinagh & Algerian Darja Lexicons...", flush=True)
    # Awras Darija Dictionary
    awras_dir = RAW_DIR / "lexicon" / "awras__algerian-darija-dictionary-v1"
    if awras_dir.exists():
        added = 0
        for fp in sorted(awras_dir.rglob("*")):
            if not fp.is_file():
                continue
            rows_it = []
            try:
                if fp.suffix == ".parquet":
                    rows_it = pd.read_parquet(fp).to_dict("records")
                elif fp.suffix == ".json":
                    obj = json.loads(fp.read_text(encoding="utf-8", errors="replace"))
                    rows_it = obj if isinstance(obj, list) else []
                elif fp.suffix == ".jsonl":
                    rows_it = [json.loads(ln) for ln in fp.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
                elif fp.suffix == ".csv":
                    rows_it = pd.read_csv(fp).to_dict("records")
            except Exception:
                continue
            for idx, r in enumerate(rows_it):
                if not isinstance(r, dict):
                    continue
                word = clean_text(str(r.get("word") or ""))
                fr_w = clean_text(str(r.get("french_writing") or ""))
                defn = clean_text(str(r.get("definition") or ""))
                ex = clean_text(str(r.get("example") or ""))
                if word and defn:
                    content = f"الكلمة: {word}" + (f" ({fr_w})" if fr_w else "") + f" | الشرح: {defn}" + (f" | مثال: {ex}" if ex else "")
                    title = f"قاموس الدارجة: {word}"
                else:
                    vals = [f"{k}: {v}" for k, v in r.items() if v is not None and str(v).strip() not in ("", "nan")]
                    if not vals:
                        continue
                    first_v = str(next((v for v in r.values() if v is not None and str(v).strip()), ""))
                    title = f"قاموس الدارجة: {first_v[:100]}"
                    content = " | ".join(vals)[:1200]
                if b.add_doc(
                    doc_id=f"awras_dict_{fp.stem}_{idx:05d}",
                    title=title,
                    title_alt=fr_w,
                    domain="dialects_darja",
                    subdomain="darija_dictionary",
                    source="awras/algerian-darija-dictionary-v1",
                    license_name="CC-BY-4.0",
                    quality_score=0.95,
                    content=content[:1500],
                ):
                    added += 1
        print(f"  [LEX] Awras Darija Dictionary -> +{added:,} entries", flush=True)

    # Dedicated structured ingestor for taqbaylit/kabyle-verbs (6,198 clean conjugation tables!)
    kv_dir = RAW_DIR / "tamazight" / "taqbaylit__kabyle-verbs" / "conjugation-tables"
    if kv_dir.exists():
        added = 0
        for fp in sorted(kv_dir.glob("*.parquet")):
            try:
                rows_it = pd.read_parquet(fp).to_dict("records")
            except Exception:
                continue
            for idx, r in enumerate(rows_it):
                vname = clean_text(str(r.get("name") or ""))
                trans = clean_text(str(r.get("translation") or ""))
                if not vname:
                    continue
                def _fmt_tense(raw_val: Any) -> str:
                    try:
                        d = json.loads(raw_val) if isinstance(raw_val, str) else raw_val
                        if isinstance(d, dict):
                            parts = []
                            for k in ("firstSingular", "secondSingular", "thirdSingular", "firstPlural", "secondPlural"):
                                val = d.get(k)
                                if isinstance(val, list) and val:
                                    parts.append(f"{k}:{val[0]}")
                            return ", ".join(parts)
                    except Exception:
                        pass
                    return ""
                imp = _fmt_tense(r.get("imperative"))
                aor = _fmt_tense(r.get("aorist"))
                pret = _fmt_tense(r.get("preterite"))
                npret = _fmt_tense(r.get("negativePreterite"))
                body = (
                    f"الفعل الأمازيغي القبائلي: {vname} | المعنى (FR): {trans}"
                    + (f" | الأمر: {imp}" if imp else "")
                    + (f" | المضارع (Aorist): {aor}" if aor else "")
                    + (f" | الماضي (Prétérit): {pret}" if pret else "")
                    + (f" | النفي: {npret}" if npret else "")
                )
                if b.add_doc(
                    doc_id=f"tz_kverb_{fp.stem}_{idx:05d}",
                    title=f"الفعل القبائلي «{vname}» ({trans})" if trans else f"الفعل القبائلي «{vname}»",
                    title_alt=f"{vname} {trans}".strip(),
                    domain="tamazight_amazigh",
                    subdomain="kabyle_verb",
                    source="taqbaylit/kabyle-verbs",
                    license_name="CC-BY-4.0",
                    lang="kabyle_latin",
                    quality_score=0.95,
                    content=body[:1500],
                ):
                    added += 1
        print(f"  [TZ]  {'taqbaylit__kabyle-verbs':48s} -> +{added:,} structured Kabyle verb conjugations", flush=True)

    # 1002 Amazigh Proverbs, Tafsut Kabyle Math, DGLAI, AmaWar
    tz_sources = [
        ("Tamazight-NLP__1002-Amazigh-Proverbs", "amazigh_proverb", "Open Research", 2000),
        ("Agurzil-Amazigh__tafsut-lexique-mathematiques-kabyle", "kabyle_math", "CC-BY-4.0", 5000),
        ("Tamazight__Tamazight-Verbs", "tamazight_verb", "Apache-2.0", 3000),
        ("Tamazight-NLP__DGLAI", "dglai_lexicon", "Open Research", 3000),
        ("Tamazight-NLP__AmaWar", "amawar_lexicon", "Apache-2.0", 3000),
    ]
    for slug, subdom, lic, cap in tz_sources:
        sdir = RAW_DIR / "tamazight" / slug
        if not sdir.exists():
            continue
        added = 0
        for fp in sorted(sdir.rglob("*")):
            if not fp.is_file() or added >= cap:
                break
            rows_it = []
            try:
                if fp.suffix == ".parquet":
                    rows_it = pd.read_parquet(fp).to_dict("records")
                elif fp.suffix == ".csv":
                    rows_it = pd.read_csv(fp, on_bad_lines="skip").to_dict("records")
                elif fp.suffix == ".tsv":
                    rows_it = pd.read_csv(fp, sep="\t", on_bad_lines="skip").to_dict("records")
                elif fp.suffix == ".json":
                    obj = json.loads(fp.read_text(encoding="utf-8", errors="replace"))
                    rows_it = obj if isinstance(obj, list) else ([obj] if isinstance(obj, dict) else [])
                elif fp.suffix == ".jsonl":
                    rows_it = [json.loads(ln) for ln in fp.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
            except Exception:
                continue
            for idx, r in enumerate(rows_it):
                if not isinstance(r, dict) or added >= cap:
                    break
                pairs = [f"{k}: {str(v).strip()}" for k, v in r.items() if v is not None and str(v).strip() not in ("", "nan", "None")]
                if not pairs:
                    continue
                t0 = str(next((v for v in r.values() if v is not None and str(v).strip() not in ("", "nan")), ""))[:120]
                if b.add_doc(
                    doc_id=f"tz_{subdom}_{fp.stem}_{idx:05d}",
                    title=f"{subdom}: {t0}",
                    domain="tamazight_amazigh",
                    subdomain=subdom,
                    source=slug.replace("__", "/"),
                    license_name=lic,
                    quality_score=0.92,
                    content=" | ".join(pairs)[:1500],
                ):
                    added += 1
        print(f"  [TZ]  {slug:48s} -> +{added:,} entries", flush=True)

    # Kabyle Toponyms (ODbL) & Kabyle Road Traffic Code (CC-BY-SA-4.0)
    top_dir = RAW_DIR / "tamazight" / "taqbaylit__kabyle-toponyms"
    if top_dir.exists():
        added_top = 0
        for fp in sorted(top_dir.rglob("*.parquet")):
            try:
                df_t = pd.read_parquet(fp)
            except Exception:
                continue
            for idx, r in enumerate(df_t.to_dict("records")):
                pairs = [f"{k}: {str(v).strip()}" for k, v in r.items() if v is not None and str(v).strip() not in ("", "nan", "None")]
                if not pairs:
                    continue
                t0 = str(r.get("kab") or r.get("name") or next((v for v in r.values() if v is not None and str(v).strip()), ""))[:140]
                if b.add_doc(
                    doc_id=f"tz_toponym_{idx:05d}",
                    title=f"اسم مكان أمازيغي: {t0}",
                    title_alt=str(r.get("fr") or r.get("ar") or ""),
                    domain="tamazight_amazigh",
                    subdomain="kabyle_toponym",
                    source="taqbaylit/kabyle-toponyms",
                    license_name="ODbL",
                    lang="kabyle_latin",
                    quality_score=0.94,
                    content=" | ".join(pairs)[:1200],
                    dedup_content=False,
                ):
                    added_top += 1
        print(f"  [TZ]  taqbaylit/kabyle-toponyms -> +{added_top:,} Algerian Amazigh toponyms", flush=True)

    rtc_dir = RAW_DIR / "tamazight" / "taqbaylit__Kabyle_Road_Traffic_Code"
    if rtc_dir.exists():
        added_rtc = 0
        for fp in sorted(rtc_dir.rglob("*")):
            if fp.suffix not in (".csv", ".jsonl"):
                continue
            try:
                rows_it = pd.read_csv(fp, on_bad_lines="skip").to_dict("records") if fp.suffix == ".csv" else [json.loads(ln) for ln in fp.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
            except Exception:
                continue
            for idx, r in enumerate(rows_it):
                if not isinstance(r, dict):
                    continue
                pairs = [f"{k}: {str(v).strip()}" for k, v in r.items() if v is not None and str(v).strip() not in ("", "nan", "None")]
                if not pairs:
                    continue
                if b.add_doc(
                    doc_id=f"tz_traffic_{fp.stem}_{idx:04d}",
                    title=f"قانون المرور بالقبائلية — {pairs[0][:120]}",
                    domain="tamazight_amazigh",
                    subdomain="kabyle_traffic_code",
                    source="taqbaylit/Kabyle_Road_Traffic_Code",
                    license_name="CC-BY-SA-4.0",
                    lang="kabyle_latin",
                    quality_score=0.95,
                    content=" | ".join(pairs)[:1500],
                ):
                    added_rtc += 1
        print(f"  [TZ]  taqbaylit/Kabyle_Road_Traffic_Code -> +{added_rtc:,} traffic rules", flush=True)


def ingest_business_cnrc_anae_cod(b: KnowledgeLakeBuilder) -> None:
    print("[9/12] Ingesting CNRC 2026, ANAE Auto-Entrepreneur 2026, SCF Accounting & 69-Wilaya COD Tariffs...", flush=True)
    # 1. CNRC 2026 (2,136 official business activity codes)
    cnrc_p = RAW_DIR / "economy_business" / "cnrc_activities_2026.csv"
    if cnrc_p.exists():
        added = 0
        df = pd.read_csv(cnrc_p, on_bad_lines="skip")
        for idx, r in df.iterrows():
            code = str(r.get("code") or "").strip()
            ar = clean_text(str(r.get("label_ar") or ""))
            fr = clean_text(str(r.get("label_fr") or ""))
            en = clean_text(str(r.get("label_en") or ""))
            cont = clean_text(str(r.get("contenue_fr") or ""))
            tut = clean_text(str(r.get("tutelle_fr") or ""))
            auth = clean_text(str(r.get("type_autorisation_fr") or ""))
            if not code or (not ar and not fr):
                continue
            body = (
                f"رمز السجل التجاري الجزائري (CNRC): {code} | التسمية بالعربية: {ar} | FR: {fr}"
                + (f" | EN: {en}" if en and en != "nan" else "")
                + (f" | الوصاية: {tut}" if tut and tut != "nan" else "")
                + (f" | الترخيص: {auth}" if auth and auth != "nan" else "")
                + (f" | محتوى النشاط: {cont}" if cont and cont != "nan" else "")
            )
            if b.add_doc(
                doc_id=f"cnrc_2026_{code}_{idx}",
                title=f"رمز CNRC {code} — {ar or fr}"[:200],
                title_alt=f"{fr} {en}".strip()[:200],
                domain="economy_finance",
                subdomain="cnrc_activity_code",
                source="UpGrowth-dz/algeria-open-data",
                license_name="CC-BY-4.0",
                lang="ar" if ar else "latin_fr",
                quality_score=0.97,
                content=body[:2500],
                metadata={"code": code, "status": str(r.get("status") or "")},
                dedup_content=False,
            ):
                added += 1
        print(f"  [BIZ] CNRC 2026 Commercial Codes -> +{added:,} official activities", flush=True)

    # 2. ANAE Auto-Entrepreneur 2026 (1,564 official freelance codes)
    anae_p = RAW_DIR / "economy_business" / "anae_auto_entrepreneur_2026.csv"
    if anae_p.exists():
        added = 0
        df = pd.read_csv(anae_p, on_bad_lines="skip")
        for idx, r in df.iterrows():
            code = str(r.get("code") or "").strip().zfill(6)
            ar = clean_text(str(r.get("label_ar") or ""))
            fr = clean_text(str(r.get("label_fr") or ""))
            en = clean_text(str(r.get("label_en") or ""))
            dom_ar = clean_text(str(r.get("domain_ar") or ""))
            dom_fr = clean_text(str(r.get("domain_fr") or ""))
            if not code or (not ar and not fr):
                continue
            body = (
                f"رمز نشاط المقاول الذاتي في الجزائر (ANAE): {code} | النشاط: {ar} ({fr})"
                + (f" | EN: {en}" if en and en != "nan" else "")
                + f" | المجال: {dom_ar} ({dom_fr}) | النظام: ضريبة IFU 0.5% واشتراك CASNOS 24,000 دج/سنة"
            )
            if b.add_doc(
                doc_id=f"anae_2026_{code}_{idx}",
                title=f"رمز المقاول الذاتي ANAE {code} — {ar or fr}"[:200],
                title_alt=f"{fr} {dom_fr}".strip()[:200],
                domain="economy_finance",
                subdomain="anae_auto_entrepreneur",
                source="UpGrowth-dz/algeria-open-data",
                license_name="CC-BY-4.0",
                lang="ar" if ar else "latin_fr",
                quality_score=0.98,
                content=body[:2000],
                metadata={"code": code, "domain_ar": dom_ar},
                dedup_content=False,
            ):
                added += 1
        print(f"  [BIZ] ANAE 2026 Auto-Entrepreneur Codes -> +{added:,} activities", flush=True)

    # 3. Algerian SCF Accounting Chart of Accounts (641 accounts)
    scf_p = RAW_DIR / "economy_business" / "algeria_plan_comptable_scf.csv"
    if scf_p.exists():
        added = 0
        df = pd.read_csv(scf_p, on_bad_lines="skip")
        for idx, r in df.iterrows():
            code = str(r.iloc[0]).strip()
            name = clean_text(str(r.iloc[1]))
            if not code or not name or name == "nan":
                continue
            if b.add_doc(
                doc_id=f"scf_acct_{code}_{idx}",
                title=f"حساب المحاسبة الجزائري SCF {code} — {name}"[:200],
                title_alt=f"Plan Comptable Algérien SCF {code}",
                domain="economy_finance",
                subdomain="plan_comptable_scf",
                source="DZOpenSource/open-datasets",
                license_name="MIT",
                lang="latin_fr",
                quality_score=0.95,
                content=f"النظام المحاسبي المالي الجزائري (SCF): رقم الحساب {code} — {name}",
                dedup_content=False,
            ):
                added += 1
        print(f"  [BIZ] Algerian SCF Plan Comptable -> +{added:,} accounts", flush=True)

    # 4. Real 69-Wilaya COD Shipping Tariffs (CC0-1.0)
    cod_p = RAW_DIR / "ecommerce_geo" / "algeria_cod_shipping_tariff_69.json"
    if cod_p.exists():
        added = 0
        rows = json.loads(cod_p.read_text(encoding="utf-8", errors="replace"))
        for r in rows:
            wc = _safe_int(r.get("code"))
            ar = str(r.get("name_ar") or "").strip()
            fr = str(r.get("name") or "").strip()
            home = r.get("home_dzd")
            desk = r.get("desk_dzd")
            if wc is None:
                continue
            if b.add_doc(
                doc_id=f"cod_tariff_69_{wc:02d}",
                title=f"تسعيرة التوصيل COD لولاية {ar} ({wc:02d}) — {home} دج للمنزل / {desk} دج ستوب ديسك",
                title_alt=f"COD Tariff Wilaya {wc:02d} {fr}",
                domain="ecommerce_logistics",
                subdomain="cod_tariff_69",
                source="hartemyaakoub/algeria-cod-shipping-tariff",
                license_name="CC0-1.0",
                wilaya_code=wc,
                lang="ar",
                quality_score=0.98,
                content=f"متوسط أسعار التوصيل بالدفع عند الاستلام (COD) إلى ولاية {ar} ({fr} - {wc:02d}): التوصيل لباب الدار {home} دج | التوصيل لمكتب التوصيل (Stop Desk) {desk} دج (مرجع {r.get('sources', 5)} شركات توصيل جزائرية).",
                metadata={"home_dzd": home, "desk_dzd": desk},
            ):
                added += 1
        print(f"  [ECOM] 69-Wilaya COD Shipping Tariffs -> +{added:,} wilayas", flush=True)


def ingest_real_estate_and_higher_ed(b: KnowledgeLakeBuilder) -> None:
    print("[10/12] Ingesting Algerian Real Estate (PII-scrubbed), Tenancy Rules & University Filières/Residences...", flush=True)
    # 1. Verified Algerian Rent & Landlord Rules 2026 (CC-BY-4.0)
    rent_csv = RAW_DIR / "real_estate" / "algeria_rent_landlord_rules_2026.csv"
    if rent_csv.exists():
        added = 0
        df = pd.read_csv(rent_csv, on_bad_lines="skip")
        for idx, r in df.iterrows():
            fld = clean_text(str(r.get("field") or ""))
            val = clean_text(str(r.get("value") or ""))
            note = clean_text(str(r.get("note") or ""))
            if not fld or not val:
                continue
            if b.add_doc(
                doc_id=f"rent_rule_dz_{idx:03d}",
                title=f"قواعد الكراء والعقار في الجزائر: {fld}",
                title_alt=str(r.get("topic") or "tenancy_law"),
                domain="real_estate_housing",
                subdomain="rent_landlord_law",
                source="izirento/izirento-algeria-rent-index",
                license_name="CC-BY-4.0",
                lang="latin_en",
                quality_score=0.96,
                content=f"قاعدة الإيجار في الجزائر ({r.get('topic','')}) — {fld}: {val} | ملاحظة: {note} | المصدر: {r.get('source_publisher','')}",
            ):
                added += 1
        print(f"  [RE] Algeria Rent & Landlord Rules -> +{added:,} rules", flush=True)

    # 2. callioua/algerian-real-estate (186K listings -> clean, PII-scrubbed, up to 110,000 indexed!)
    re_dir = RAW_DIR / "real_estate" / "callioua__algerian-real-estate"
    if re_dir.exists():
        added = 0
        for fp in sorted(re_dir.rglob("*.parquet")):
            if added >= 110_000:
                break
            try:
                df = pd.read_parquet(
                    fp,
                    columns=[c for c in ("id", "title", "description", "price_normalized", "priceUnit", "category_name", "city_name", "region_name", "superficie", "pieces") if True],
                )
            except Exception:
                try:
                    df = pd.read_parquet(fp)
                except Exception:
                    continue
            for idx, r in enumerate(df.to_dict("records")):
                if added >= 110_000:
                    break
                ttl = clean_text(str(r.get("title") or ""))
                desc = clean_text(str(r.get("description") or ""))
                if not ttl or len(ttl) < 6:
                    continue
                ttl_s, _ = Law1807PIIScrubber.scrub(ttl)
                desc_s, _ = Law1807PIIScrubber.scrub(desc[:500])
                reg = str(r.get("region_name") or "").strip()
                city = str(r.get("city_name") or "").strip()
                cat = str(r.get("category_name") or "").strip()
                price = r.get("price_normalized")
                unit = str(r.get("priceUnit") or "").strip()
                sup = r.get("superficie")
                pcs = r.get("pieces")
                parts = [f"إعلان عقاري جزائري: {ttl_s}"]
                if cat and cat != "nan":
                    parts.append(f"| النوع: {cat}")
                if reg and reg != "nan":
                    parts.append(f"| الولاية: {reg}")
                if city and city != "nan":
                    parts.append(f"| البلدية/الحي: {city}")
                if price is not None and str(price) != "nan":
                    parts.append(f"| السعر: {price} {unit}".strip())
                if sup is not None and str(sup) != "nan":
                    parts.append(f"| المساحة: {sup} م²")
                if pcs is not None and str(pcs) != "nan":
                    parts.append(f"| الغرف: {pcs}")
                if desc_s and desc_s != "nan":
                    parts.append(f"| الوصف: {desc_s}")
                if b.add_doc(
                    doc_id=f"re_dz_{r.get('id', idx)}_{idx}",
                    title=f"{ttl_s} ({reg})"[:200] if reg and reg != "nan" else ttl_s[:200],
                    title_alt=f"{cat} {city} {reg}".strip()[:180],
                    domain="real_estate_housing",
                    subdomain=cat[:40] if cat and cat != "nan" else "real_estate_listing",
                    source="callioua/algerian-real-estate",
                    license_name="Open Community Data (Law 18-07 PII-Scrubbed)",
                    commune=city if city != "nan" else "",
                    quality_score=0.86,
                    tier="silver",
                    content=" ".join(parts)[:1200],
                    dedup_content=False,
                ):
                    added += 1
        print(f"  [RE] Algerian Real Estate Listings (PII-Scrubbed) -> +{added:,} listings", flush=True)

    # 3. Algerian University Filières, Residences, Universities & Training Catalogue
    fil_p = RAW_DIR / "education" / "dz_univ_filieres.json"
    if fil_p.exists():
        added = 0
        obj = json.loads(fil_p.read_text(encoding="utf-8", errors="replace"))
        for dom_item in obj.get("domains", []):
            dname = str(dom_item.get("nom") or "")
            dcode = str(dom_item.get("code") or "")
            fils = dom_item.get("filieres") or []
            if b.add_doc(
                doc_id=f"univ_domain_{dcode}",
                title=f"ميدان جامعي جزائري ({dcode}): {dname}",
                domain="education_science",
                subdomain="university_filiere",
                source="dibabdelkrimyt98/json-files-data-algeria",
                license_name="MIT",
                lang="ar",
                quality_score=0.96,
                content=f"ميدان التكوين الجامعي الجزائري {dname} (الرمز {dcode}) | التخصصات والشعب (Filières): {'، '.join(str(x) for x in fils)}",
            ):
                added += 1
        print(f"  [EDU] University Domains & Filières -> +{added:,} domains", flush=True)

    res_p = RAW_DIR / "education" / "dz_univ_residences.json"
    if res_p.exists():
        added = 0
        obj = json.loads(res_p.read_text(encoding="utf-8", errors="replace"))
        for dir_item in obj.get("directions_oeuvres_universitaires", []):
            w_info = dir_item.get("wilaya") or {}
            wc = _safe_int(w_info.get("id"))
            wn = str(w_info.get("nom") or dir_item.get("nom_direction") or "")
            for idx, r in enumerate(dir_item.get("residences_universitaires") or []):
                rname = str(r.get("nom") or "").strip()
                if not rname:
                    continue
                if b.add_doc(
                    doc_id=f"univ_res_{wc or 0}_{idx}_{hashlib.md5(rname.encode('utf-8')).hexdigest()[:6]}",
                    title=f"{rname} — ولاية {wn}",
                    domain="education_science",
                    subdomain="university_residence",
                    source="dibabdelkrimyt98/json-files-data-algeria",
                    license_name="MIT",
                    wilaya_code=wc,
                    lang="ar",
                    quality_score=0.95,
                    content=f"إقامة جامعية جزائرية (ONOU): {rname} | مديرية الخدمات الجامعية: {dir_item.get('nom_direction','')} | الولاية: {wn}",
                ):
                    added += 1
        print(f"  [EDU] Algerian University Residences (ONOU) -> +{added:,} residences", flush=True)

    tr_dir = RAW_DIR / "education" / "tkawen__algeria-training-catalogue"
    if tr_dir.exists():
        added = 0
        for fp in sorted(tr_dir.rglob("*.csv")):
            df_t = pd.read_csv(fp, on_bad_lines="skip")
            for idx, r in df_t.iterrows():
                code = str(r.get("code") or idx)
                ar = clean_text(str(r.get("title_ar") or ""))
                fr = clean_text(str(r.get("title_fr") or ""))
                sub_ar = clean_text(str(r.get("subtitle_ar") or ""))
                facts = clean_text(str(r.get("facts") or ""))[:1000]
                if not ar and not fr:
                    continue
                if b.add_doc(
                    doc_id=f"tkawen_tr_{code}",
                    title=f"تكوين مهني وتجاري ({code}): {ar or fr}"[:200],
                    title_alt=fr[:180],
                    domain="education_science",
                    subdomain="algeria_training_catalogue",
                    source="tkawen/algeria-training-catalogue",
                    license_name="CC-BY-4.0",
                    lang="ar",
                    quality_score=0.96,
                    content=f"دورة تكوينية جزائرية ({code}): {ar} ({fr}) | {sub_ar} | معطيات: {facts}",
                ):
                    added += 1
        print(f"  [EDU] tkawen Algeria Training Catalogue -> +{added:,} courses", flush=True)


def ingest_macro_and_wikidata(b: KnowledgeLakeBuilder) -> None:
    print("[11/12] Ingesting World Bank / WFP / Ports / OSM Health Indicators + Wikidata CC0 Algeria (6,791 entities)...", flush=True)
    # 1. Wikidata CC0 Algeria (6,791 structured entities: people, places, heritage, orgs, clubs)
    wd_p = RAW_DIR / "wikidata_algeria" / "wikidata_algeria_entities.jsonl"
    if wd_p.exists():
        added_wd = 0
        with open(wd_p, encoding="utf-8", errors="ignore") as f:
            for ln in f:
                if not ln.strip():
                    continue
                try:
                    r = json.loads(ln)
                except Exception:
                    continue
                qid = str(r.get("qid") or "")
                lar = clean_text(str(r.get("label_ar") or ""))
                lfr = clean_text(str(r.get("label_fr") or ""))
                len_ = clean_text(str(r.get("label_en") or ""))
                dar = clean_text(str(r.get("desc_ar") or ""))
                dfr = clean_text(str(r.get("desc_fr") or ""))
                cat = str(r.get("category") or "")
                typ = clean_text(str(r.get("type_or_occ") or ""))
                title = lar or lfr or len_
                if not title or len(title) < 2:
                    continue
                if cat == "algerian_people":
                    dom = "history_biography"
                elif cat == "algerian_orgs_companies_clubs":
                    dom = "sports_media" if "football" in typ.lower() or "club" in typ.lower() else "economy_finance"
                else:
                    dom = "geography_infra" if typ.lower() in ("city", "town", "mountain", "river", "airport", "train station", "port") else "culture_heritage"
                body = f"{title}" + (f" ({lfr})" if lfr and lfr != title else "") + (f" | {len_}" if len_ and len_ not in (title, lfr) else "")
                if typ:
                    body += f" | التصنيف: {typ}"
                if dar:
                    body += f" | الوصف: {dar}"
                elif dfr:
                    body += f" | Description: {dfr}"
                if r.get("coord"):
                    body += f" | الإحداثيات: {r['coord']}"
                if b.add_doc(
                    doc_id=f"wikidata_{qid}",
                    title=title[:200],
                    title_alt=f"{lfr} {len_}".strip()[:200],
                    domain=dom,
                    subdomain=cat,
                    source="wikidata_algeria_cc0",
                    license_name="CC0-1.0 (Wikidata)",
                    lang="ar" if lar else "latin_fr",
                    quality_score=0.95,
                    content=body[:1500],
                    metadata={"qid": qid, "type": typ},
                ):
                    added_wd += 1
        print(f"  [WD]  Wikidata CC0 Algeria Entities -> +{added_wd:,} entities", flush=True)

    # 2. World Bank Combined Indicators for Algeria (concat all splits, group by indicator with latest 6 years!)
    wb_dir = RAW_DIR / "economy_macro" / "electricsheepafrica__africa-world-bank-combined-indicators-for-algeria"
    if wb_dir.exists():
        added_wb = 0
        dfs_wb = []
        for fp in sorted(wb_dir.rglob("*.parquet")):
            try:
                dfs_wb.append(pd.read_parquet(fp))
            except Exception:
                continue
        if dfs_wb:
            df = pd.concat(dfs_wb, ignore_index=True).dropna(subset=["indicator_name", "value", "year"]).drop_duplicates(subset=["indicator_name", "year"])
            for ind_name, grp in df.groupby("indicator_name"):
                grp_s = grp.sort_values("year", ascending=False).head(6)
                code = str(grp_s.iloc[0].get("indicator_code") or "")
                series_str = " | ".join(f"{int(r.year)}: {round(float(r.value), 3)}" for r in grp_s.itertuples())
                dom, _ = classify_algerian_domain(str(ind_name))
                if dom == "general_conversation":
                    dom = "economy_finance"
                if b.add_doc(
                    doc_id=f"wb_dz_{hashlib.md5(str(ind_name).encode('utf-8')).hexdigest()[:12]}",
                    title=f"مؤشر البنك الدولي للجزائر: {str(ind_name)[:160]}",
                    title_alt=f"World Bank Algeria ({code})",
                    domain=dom,
                    subdomain="world_bank_indicator",
                    source="WorldBank/electricsheepafrica",
                    license_name="CC-BY-4.0",
                    lang="latin_en",
                    quality_score=0.96,
                    content=f"مؤشر رسمي للجزائر (World Bank — {code}): {ind_name} | القيم السنوية الأخيرة: {series_str}",
                ):
                    added_wb += 1
        print(f"  [MAC] World Bank Algeria Indicators -> +{added_wb:,} indicators", flush=True)

    # 3. WFP Algeria Food Prices (concat all splits, grouped by market + commodity)
    wfp_dir = RAW_DIR / "economy_macro" / "electricsheepafrica__africa-wfp-food-prices-for-algeria"
    if wfp_dir.exists():
        added_wfp = 0
        dfs_wfp = []
        for fp in sorted(wfp_dir.rglob("*.parquet")):
            try:
                dfs_wfp.append(pd.read_parquet(fp))
            except Exception:
                continue
        if dfs_wfp:
            df = pd.concat(dfs_wfp, ignore_index=True).drop_duplicates(subset=["market", "commodity", "date"])
            for (mkt, comm), grp in df.groupby(["market", "commodity"]):
                grp_s = grp.sort_values("date", ascending=False).head(4)
                latest = grp_s.iloc[0]
                hist = " | ".join(f"{str(r.date)[:10]}: {r.price} {r.currency}/{r.unit}" for r in grp_s.itertuples())
                if b.add_doc(
                    doc_id=f"wfp_dz_{hashlib.md5(f'{mkt}_{comm}'.encode('utf-8')).hexdigest()[:12]}",
                    title=f"أسعار الغذاء في الجزائر ({mkt}) — {comm}",
                    title_alt=f"WFP Algeria {latest.get('admin1','')}",
                    domain="agriculture_env",
                    subdomain="wfp_food_prices",
                    source="WFP/electricsheepafrica",
                    license_name="CC-BY-4.0",
                    lang="latin_en",
                    quality_score=0.93,
                    content=f"رصد أسعار المواد الغذائية الأساسية في الجزائر (WFP): السوق {mkt} ({latest.get('admin1','')}) | المادة: {comm} ({latest.get('category','')}) | آخر الأسعار المسجلة: {hist}",
                ):
                    added_wfp += 1
        print(f"  [MAC] WFP Algeria Food Prices -> +{added_wfp:,} market-commodity series", flush=True)

    # 4. OSM Health Facilities in Algeria (9,342 facilities)
    hf_dir = RAW_DIR / "economy_macro" / "electricsheepafrica__africa-health-facilities-algeria"
    if hf_dir.exists():
        added_hf = 0
        for fp in sorted(hf_dir.rglob("*.parquet")):
            try:
                df = pd.read_parquet(fp)
            except Exception:
                continue
            for idx, r in enumerate(df.to_dict("records")):
                nm = clean_text(str(r.get("name") or ""))
                if not nm or nm == "nan" or len(nm) < 3:
                    continue
                city = clean_text(str(r.get("addr_city") or ""))
                amen = clean_text(str(r.get("amenity") or r.get("healthcare") or "health_facility"))
                if b.add_doc(
                    doc_id=f"osm_health_dz_{r.get('osm_id', idx)}",
                    title=nm[:180],
                    title_alt=f"{amen} {city}".strip()[:160],
                    domain="health_medicine",
                    subdomain=f"osm_{amen[:30]}",
                    source="OSM_Healthsites/electricsheepafrica",
                    license_name="ODbL / Open Data",
                    commune=city if city != "nan" else "",
                    quality_score=0.89,
                    content=f"مرفق صحي جزائري ({amen}): {nm}" + (f" | المدينة: {city}" if city and city != "nan" else "") + f" | الإحداثيات: {r.get('y','')}, {r.get('x','')}",
                ):
                    added_hf += 1
        print(f"  [MAC] OSM Algeria Health Facilities -> +{added_hf:,} facilities", flush=True)

    # 5. Algeria Maritime Ports Activity Summary (concat all splits, grouped by port + year)
    ports_dir = RAW_DIR / "economy_macro" / "electricsheepafrica__africa-ports-algeria"
    if ports_dir.exists():
        added_pt = 0
        dfs_pt = []
        for fp in sorted(ports_dir.rglob("*.parquet")):
            try:
                dfs_pt.append(pd.read_parquet(fp))
            except Exception:
                continue
        if dfs_pt:
            df = pd.concat(dfs_pt, ignore_index=True).drop_duplicates(subset=["portname", "date"]) if "date" in dfs_pt[0].columns else pd.concat(dfs_pt, ignore_index=True)
            for (pname, yr), grp in df.groupby(["portname", "year"]):
                calls = int(grp["portcalls"].sum()) if "portcalls" in grp else 0
                imp = round(float(grp["import"].sum()), 1) if "import" in grp else 0.0
                exp = round(float(grp["export"].sum()), 1) if "export" in grp else 0.0
                if b.add_doc(
                    doc_id=f"port_dz_{pname}_{yr}",
                    title=f"ميناء {pname} الجزائري — نشاط الملاحة البحرية لسنة {yr}",
                    title_alt=f"Port of {pname} Algeria {yr}",
                    domain="economy_finance",
                    subdomain="algeria_maritime_port",
                    source="PortWatch/electricsheepafrica",
                    license_name="Open Data",
                    lang="ar",
                    quality_score=0.94,
                    content=f"إحصائيات الميناء الجزائري {pname} لسنة {yr}: عدد رسوّ السفن {calls:,} | حجم الواردات التقديري {imp:,.1f} | حجم الصادرات التقديري {exp:,.1f}",
                ):
                    added_pt += 1
        print(f"  [MAC] Algeria Maritime Ports Activity -> +{added_pt:,} port-year records", flush=True)


def main() -> None:
    t0 = time.perf_counter()
    LAKE_DIR.mkdir(parents=True, exist_ok=True)
    db_path = LAKE_DIR / "algerian_knowledge_lake.db"
    pq_dir = LAKE_DIR / "structured_packs"

    builder = KnowledgeLakeBuilder(db_path=db_path, parquet_dir=pq_dir)
    ingest_core_kit(builder)
    ingest_geoalgeria_full(builder)
    ingest_algerian_medicines(builder)
    ingest_official_laws(builder)
    ingest_edu_and_logistics(builder)
    ingest_asjp_cerist(builder)
    ingest_wikipedia_algeria(builder)
    ingest_tamazight_and_lexicons(builder)
    ingest_business_cnrc_anae_cod(builder)
    ingest_real_estate_and_higher_ed(builder)
    ingest_macro_and_wikidata(builder)

    elapsed = round(time.perf_counter() - t0, 2)
    stats = builder.build_indexes_and_close(
        {
            "version": "4.0.0",
            "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "build_seconds": str(elapsed),
            "engine": "SQLite FTS5 BM25 + DarjaPhonex + Weighted RRF",
        }
    )

    # Save catalog JSON both in LAKE_DIR and lightweight copy in repo data/lake_catalog.json
    (LAKE_DIR / "knowledge_lake_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n" + "=" * 72)
    print(f"  ALGERIAN KNOWLEDGE LAKE BUILT IN {elapsed:.1f}s")
    print(f"  SQLite FTS5 DB : {stats['db_path']} ({stats['db_size_mb']} MB)")
    print(f"  Total Records  : {stats['total_docs']:,} structured Algerian records")
    print(f"  Domains        : {stats['by_domain']}")
    print("=" * 72, flush=True)


if __name__ == "__main__":
    main()
