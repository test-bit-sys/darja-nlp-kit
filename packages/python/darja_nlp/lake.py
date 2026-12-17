"""Zero-dependency SQLite FTS5 + BM25 + DarjaPhonex + RRF Knowledge Lake Engine.

Indexes and searches 100,000+ structured Algerian records across 16 domains
(GeoAlgeria 31 packages, Algerian Law & Constitution & PLF, Official Medicine
Nomenclature, ASJP CERIST Scientific Abstracts, Wikipedia AR/KAB/FR, Tamazight
Lexicons & Verbs, Administrative Procedures, Culture & 69-Wilaya Profiles) with
near-zero RAM overhead and sub-20ms query latency using Python's stdlib sqlite3.
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .arabizi import arabizi_to_arabic
from .normalizer import normalize
from .phonetic import darja_phonetic_key

_RE_TOK = re.compile(r"[a-zA-Z\u00C0-\u024F\u0600-\u06FF\u2D30-\u2D7F0-9]+")
_RE_LATIN = re.compile(r"[a-zA-Z]")

_QUERY_STOPWORDS = frozenset({
    "el", "al", "la", "le", "les", "de", "du", "des", "un", "une", "et", "ou", "en",
    "pour", "avec", "dans", "sur", "est", "ce", "que", "qui", "the", "and", "for",
    "في", "من", "على", "الى", "إلى", "عن", "مع", "و", "او", "أو", "هل", "ما", "هو", "هي",
    "واش", "وش", "تاع", "نتاع", "باش", "كيفاش", "وين", "شحال", "علاش",
})

_default_lake: Optional["AlgerianKnowledgeLake"] = None


@dataclass
class LakeHit:
    """Single ranked hit from the Algerian Knowledge Lake."""
    doc_id: str
    title: str
    title_alt: str
    domain: str
    subdomain: str
    source: str
    license: str
    wilaya_code: Optional[int]
    commune: str
    lang: str
    quality_score: float
    tier: str
    score: float
    snippet: str
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def find_default_lake_db() -> Optional[Path]:
    """Locate the Algerian Knowledge Lake SQLite database safely if built on disk."""
    candidates: List[Path] = []
    env_p = os.environ.get("DARJA_LAKE_DB")
    if env_p:
        candidates.append(Path(env_p))
    env_dir = os.environ.get("DARJA_LAKE_DIR")
    if env_dir:
        candidates.append(Path(env_dir) / "algerian_knowledge_lake.db")

    pkg_dir = Path(__file__).resolve().parent
    candidates.append(pkg_dir / "data" / "algerian_knowledge_lake.db")

    repo_root = pkg_dir.parents[2]
    if (repo_root / "scripts" / "sync_data.py").is_file():
        candidates.append(repo_root / "data" / "packs" / "algerian_knowledge_lake.db")

    # Standard external D: lake path for large local builds
    d_lake = Path("D:/darja_ai_lake/algerian_knowledge_lake.db")
    candidates.append(d_lake)

    for c in candidates:
        if c.is_file() and c.stat().st_size > 4096:
            return c
    return None


_DARJA_SYNONYM_MAP: Dict[str, Tuple[str, ...]] = {
    "سبيطار": ("مستشفى", "استشفائي", "عيادة", "hopital"),
    "السبيطار": ("مستشفى", "استشفائي", "عيادة", "hopital"),
    "sbitar": ("مستشفى", "استشفائي", "عيادة", "hopital"),
    "فرماسي": ("صيدلية", "pharmacie"),
    "فارماسي": ("صيدلية", "pharmacie"),
    "farmaci": ("صيدلية", "pharmacie"),
    "بوسطا": ("بريد", "poste"),
    "بوسطة": ("بريد", "poste"),
    "bosta": ("بريد", "poste"),
    "الدوا": ("دواء", "مادة", "medicament"),
    "دوا": ("دواء", "medicament"),
    "dwa": ("دواء", "medicament"),
    "ليكول": ("مدرسة", "ابتدائية", "متوسطة", "ثانوية", "ecole"),
    "لافاك": ("جامعة", "كلية", "معهد", "universite"),
    "باسبور": ("جواز", "السفر", "passeport"),
    "تران": ("قطار", "محطة", "sntf", "ferroviaire"),
    "كار": ("محطة", "حافلات", "برية", "bus"),
    "ستاد": ("ملعب", "رياضي", "stade"),
    "جامع": ("مسجد", "mosquee"),
    "لاميري": ("بلدية", "الحالة", "المدنية"),
    "طوموبيل": ("سيارة", "مركبة", "المرور"),
    "بنكة": ("بنك", "مصرف", "banque"),
    "حمام": ("معدني", "حموي", "thermal"),
    "ريجيستر": ("السجل", "التجاري", "cnrc", "commerce"),
    "كوميرس": ("التجاري", "السجل", "cnrc", "commerce"),
    "فريلانس": ("المقاول", "الذاتي", "anae", "entrepreneur"),
    "مقاول": ("المقاول", "الذاتي", "anae", "casnos"),
    "كراء": ("إيجار", "عقد", "كراء", "سكن", "location", "bail"),
    "لكرا": ("إيجار", "عقد", "كراء", "سكن", "location", "bail"),
    "ابارطومو": ("شقة", "سكن", "عقار", "appartement", "f3"),
    "بارتومو": ("شقة", "سكن", "عقار", "appartement", "f3"),
    "سكنة": ("شقة", "سكن", "عقار", "aadl", "lpa"),
    "سيطي": ("إقامة", "جامعية", "residence"),
    "سيتي": ("إقامة", "جامعية", "residence"),
    "كونطابيليتي": ("محاسبة", "حساب", "comptable", "scf"),
    "ضريبة": ("الضرائب", "الجبائية", "ifu", "impot", "fiscal"),
    "لامبو": ("الضرائب", "الجبائية", "ifu", "impot"),
    "لاكارط": ("بطاقة", "التعريف", "cnib"),
    "بيرمي": ("رخصة", "السياقة", "permis"),
}


def _clean_query_tokens(text: str) -> List[str]:
    norm = normalize(text or "").lower()
    raw_toks = [t for t in _RE_TOK.findall(norm) if len(t) >= 2 and t not in _QUERY_STOPWORDS]
    seen: Set[str] = set()
    out: List[str] = []
    for t in raw_toks:
        if t not in seen:
            seen.add(t)
            out.append(t)
        if t.startswith("ال") and len(t) >= 4:
            stem = t[2:]
            if stem not in seen and stem not in _QUERY_STOPWORDS:
                seen.add(stem)
                out.append(stem)
        for syn in _DARJA_SYNONYM_MAP.get(t, ()):
            ns = normalize(syn).lower()
            if ns and ns not in seen:
                seen.add(ns)
                out.append(ns)
    return out


def _fts_or_query(tokens: Sequence[str], max_terms: int = 10) -> str:
    safe = []
    for t in tokens[:max_terms]:
        clean = t.replace('"', "").strip()
        if len(clean) >= 2:
            safe.append(f'"{clean}"')
    return " OR ".join(safe)


def _fts_and_query(tokens: Sequence[str], max_terms: int = 5) -> str:
    safe = []
    for t in tokens[:max_terms]:
        clean = t.replace('"', "").strip()
        if len(clean) >= 2:
            safe.append(f'"{clean}"')
    return " AND ".join(safe)


def _make_snippet(content: str, tokens: Sequence[str], max_len: int = 240) -> str:
    if not content:
        return ""
    if len(content) <= max_len:
        return content
    low = normalize(content).lower()
    best_pos = 0
    for tok in tokens:
        idx = low.find(tok)
        if idx >= 0:
            best_pos = max(0, idx - 50)
            break
    snip = content[best_pos : best_pos + max_len].strip()
    if best_pos > 0:
        snip = "..." + snip
    if best_pos + max_len < len(content):
        snip = snip + "..."
    return snip


def init_lake_schema(conn: sqlite3.Connection) -> None:
    """Create the FTS5 + Phonetic + Metadata schema for the Algerian Knowledge Lake."""
    conn.executescript(
        """
        PRAGMA journal_mode = WAL;
        PRAGMA synchronous = NORMAL;
        PRAGMA temp_store = MEMORY;

        CREATE TABLE IF NOT EXISTS docs (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            title_alt TEXT DEFAULT '',
            domain TEXT NOT NULL,
            subdomain TEXT DEFAULT '',
            source TEXT NOT NULL,
            license TEXT DEFAULT '',
            wilaya_code INTEGER,
            commune TEXT DEFAULT '',
            lang TEXT DEFAULT 'ar',
            quality_score REAL DEFAULT 0.8,
            tier TEXT DEFAULT 'gold',
            content TEXT NOT NULL,
            metadata_json TEXT DEFAULT '{}'
        );

        CREATE VIRTUAL TABLE IF NOT EXISTS docs_fts USING fts5(
            title,
            title_alt,
            content,
            domain,
            subdomain,
            commune,
            content='docs',
            content_rowid='rowid',
            tokenize='unicode61 remove_diacritics 2'
        );

        CREATE TABLE IF NOT EXISTS phonetic_idx (
            phon_key TEXT NOT NULL,
            doc_rowid INTEGER NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_phon_key ON phonetic_idx(phon_key);
        CREATE INDEX IF NOT EXISTS idx_docs_domain ON docs(domain);
        CREATE INDEX IF NOT EXISTS idx_docs_wilaya ON docs(wilaya_code);
        CREATE INDEX IF NOT EXISTS idx_docs_source ON docs(source);
        CREATE INDEX IF NOT EXISTS idx_docs_tier ON docs(tier);
        CREATE INDEX IF NOT EXISTS idx_docs_lang ON docs(lang);

        CREATE TABLE IF NOT EXISTS lake_meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        """
    )


class AlgerianKnowledgeLake:
    """High-speed zero-dependency FTS5 + DarjaPhonex + RRF Knowledge Lake retriever."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = Path(db_path) if db_path else find_default_lake_db()
        self._conn: Optional[sqlite3.Connection] = None

    @property
    def available(self) -> bool:
        return self.db_path is not None and self.db_path.is_file()

    def _get_conn(self) -> sqlite3.Connection:
        if self._conn is None:
            if not self.available or self.db_path is None:
                raise FileNotFoundError("Algerian Knowledge Lake DB not found. Run scripts/build_algerian_knowledge_lake.py")
            # check_same_thread=False safe for read-only multi-threaded HTTP server queries
            self._conn = sqlite3.connect(f"file:{self.db_path}?mode=ro", uri=True, check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
            try:
                self._conn.execute("PRAGMA cache_size = -64000;")
                self._conn.execute("PRAGMA mmap_size = 268435456;")
            except sqlite3.Error:
                pass
        return self._conn

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def _fetch_rows_by_rowids(self, rowids: Sequence[int]) -> Dict[int, sqlite3.Row]:
        if not rowids:
            return {}
        conn = self._get_conn()
        placeholders = ",".join("?" for _ in rowids)
        cur = conn.execute(f"SELECT rowid, * FROM docs WHERE rowid IN ({placeholders})", list(rowids))
        return {int(r["rowid"]): r for r in cur.fetchall()}

    def search(
        self,
        query: str,
        top_k: int = 10,
        domain: Optional[str] = None,
        wilaya_code: Optional[int] = None,
        source: Optional[str] = None,
        tier: Optional[str] = None,
        rrf_k: int = 60,
    ) -> List[LakeHit]:
        """Multi-stage hybrid search fusing Exact-AND BM25 + Relaxed-OR BM25 + Arabizi-expanded BM25 + DarjaPhonex via RRF."""
        if not self.available or not query or not query.strip():
            return []

        conn = self._get_conn()
        toks = _clean_query_tokens(query)
        ar_toks: List[str] = []
        if _RE_LATIN.search(query):
            ar_conv = arabizi_to_arabic(query)
            ar_toks = [t for t in _clean_query_tokens(ar_conv) if t not in toks]

        filters: List[str] = []
        filter_params: List[Any] = []
        if domain:
            filters.append("+d.domain = ?")
            filter_params.append(domain)
        if wilaya_code is not None:
            filters.append("+d.wilaya_code = ?")
            filter_params.append(int(wilaya_code))
        if source:
            filters.append("+d.source = ?")
            filter_params.append(source)
        if tier:
            filters.append("+d.tier = ?")
            filter_params.append(tier)
        where_extra = (" AND " + " AND ".join(filters)) if filters else ""

        pool_limit = max(30, top_k * 5)
        rankers: Dict[str, List[int]] = {}

        def _run_fts(fts_expr: str) -> List[int]:
            if not fts_expr:
                return []
            # Push domain filter natively into FTS5 posting-list intersection for O(log N) speed
            expr = f'domain:"{domain}" AND ({fts_expr})' if domain else fts_expr
            sql = (
                "SELECT f.rowid FROM docs_fts f "
                "CROSS JOIN docs d ON d.rowid = f.rowid "
                f"WHERE docs_fts MATCH ?{where_extra} "
                "ORDER BY bm25(docs_fts, 4.0, 2.5, 1.0, 1.5, 1.2, 2.0) ASC "
                "LIMIT ?"
            )
            try:
                rows = conn.execute(sql, [expr, *filter_params, pool_limit]).fetchall()
                return [int(r[0]) for r in rows]
            except sqlite3.OperationalError:
                return []

        # Ranker 1: Strict AND BM25 (highest precision)
        if len(toks) >= 2:
            rankers["fts_and"] = _run_fts(_fts_and_query(toks))

        # Ranker 2: Relaxed OR BM25 (high recall)
        rankers["fts_or"] = _run_fts(_fts_or_query(toks))

        # Ranker 3: Arabizi -> Arabic cross-script BM25
        if ar_toks:
            rankers["fts_arabizi"] = _run_fts(_fts_or_query(ar_toks))

        # Ranker 4: DarjaPhonex phonetic inverted lookup (selective >=3-char keys for sub-10ms latency)
        phon_keys: List[str] = []
        for t in (toks + ar_toks)[:6]:
            if len(t) >= 3:
                pk = darja_phonetic_key(t, strip_articles=True)
                if len(pk) >= 3 and pk not in phon_keys:
                    phon_keys.append(pk)
        if phon_keys:
            ph = ",".join("?" for _ in phon_keys)
            sql_ph = (
                "SELECT p.doc_rowid, COUNT(DISTINCT p.phon_key) AS hits "
                "FROM phonetic_idx p "
                "CROSS JOIN docs d ON d.rowid = p.doc_rowid "
                f"WHERE p.phon_key IN ({ph}){where_extra} "
                "GROUP BY p.doc_rowid "
                "ORDER BY hits DESC, d.quality_score DESC "
                "LIMIT ?"
            )
            try:
                rows = conn.execute(sql_ph, [*phon_keys, *filter_params, pool_limit]).fetchall()
                rankers["phonex"] = [int(r[0]) for r in rows]
            except sqlite3.OperationalError:
                pass

        # Reciprocal Rank Fusion (RRF)
        weights = {"fts_and": 1.8, "fts_or": 1.2, "fts_arabizi": 1.1, "phonex": 0.75}
        rrf_scores: Dict[int, float] = defaultdict(float)
        for name, rids in rankers.items():
            w = weights.get(name, 1.0)
            for rank_idx, rid in enumerate(rids, start=1):
                rrf_scores[rid] += w / (rrf_k + rank_idx)

        if not rrf_scores:
            return []

        top_cand_ids = [rid for rid, _ in sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)[: max(top_k * 2, 20)]]
        rows_map = self._fetch_rows_by_rowids(top_cand_ids)

        # Final re-ranking with quality_score prior
        final_hits: List[LakeHit] = []
        all_q_toks = toks + ar_toks
        for rid in top_cand_ids:
            row = rows_map.get(rid)
            if row is None:
                continue
            q_prior = float(row["quality_score"] or 0.7)
            combined = rrf_scores[rid] * (0.85 + 0.30 * q_prior)
            try:
                meta = json.loads(row["metadata_json"] or "{}")
            except Exception:
                meta = {}
            content = str(row["content"] or "")
            final_hits.append(
                LakeHit(
                    doc_id=str(row["id"]),
                    title=str(row["title"]),
                    title_alt=str(row["title_alt"] or ""),
                    domain=str(row["domain"]),
                    subdomain=str(row["subdomain"] or ""),
                    source=str(row["source"]),
                    license=str(row["license"] or ""),
                    wilaya_code=int(row["wilaya_code"]) if row["wilaya_code"] is not None else None,
                    commune=str(row["commune"] or ""),
                    lang=str(row["lang"] or "ar"),
                    quality_score=round(q_prior, 3),
                    tier=str(row["tier"] or "gold"),
                    score=round(combined, 6),
                    snippet=_make_snippet(content, all_q_toks),
                    content=content,
                    metadata=meta,
                )
            )

        final_hits.sort(key=lambda h: h.score, reverse=True)
        return final_hits[: max(1, top_k)]

    def wilaya_summary(self, wilaya_code: int) -> Dict[str, Any]:
        """Return multi-sector counts & top entries for any of the 69 wilayas from the Knowledge Lake."""
        if not self.available:
            return {"available": False, "wilaya_code": wilaya_code}
        conn = self._get_conn()
        w = int(wilaya_code)
        total = int(conn.execute("SELECT COUNT(*) FROM docs WHERE wilaya_code = ?", (w,)).fetchone()[0])
        by_domain = {
            str(r[0]): int(r[1])
            for r in conn.execute(
                "SELECT domain, COUNT(*) FROM docs WHERE wilaya_code = ? GROUP BY domain ORDER BY COUNT(*) DESC",
                (w,),
            ).fetchall()
        }
        by_subdomain = {
            str(r[0]): int(r[1])
            for r in conn.execute(
                "SELECT subdomain, COUNT(*) FROM docs WHERE wilaya_code = ? AND subdomain != '' GROUP BY subdomain ORDER BY COUNT(*) DESC LIMIT 20",
                (w,),
            ).fetchall()
        }
        return {
            "available": True,
            "wilaya_code": w,
            "total_records": total,
            "by_domain": by_domain,
            "top_subdomains": by_subdomain,
        }

    def stats(self) -> Dict[str, Any]:
        """Return full Knowledge Lake statistics across domains, sources, languages, and tiers."""
        if not self.available:
            return {"available": False, "db_path": None, "total_docs": 0}
        conn = self._get_conn()
        total = int(conn.execute("SELECT COUNT(*) FROM docs").fetchone()[0])
        by_domain = {
            str(r[0]): int(r[1])
            for r in conn.execute("SELECT domain, COUNT(*) FROM docs GROUP BY domain ORDER BY COUNT(*) DESC").fetchall()
        }
        by_source = {
            str(r[0]): int(r[1])
            for r in conn.execute("SELECT source, COUNT(*) FROM docs GROUP BY source ORDER BY COUNT(*) DESC LIMIT 40").fetchall()
        }
        by_lang = {
            str(r[0]): int(r[1])
            for r in conn.execute("SELECT lang, COUNT(*) FROM docs GROUP BY lang ORDER BY COUNT(*) DESC").fetchall()
        }
        by_tier = {
            str(r[0]): int(r[1])
            for r in conn.execute("SELECT tier, COUNT(*) FROM docs GROUP BY tier ORDER BY COUNT(*) DESC").fetchall()
        }
        wilayas_covered = int(
            conn.execute("SELECT COUNT(DISTINCT wilaya_code) FROM docs WHERE wilaya_code BETWEEN 1 AND 69").fetchone()[0]
        )
        meta = {str(r[0]): str(r[1]) for r in conn.execute("SELECT key, value FROM lake_meta").fetchall()}
        return {
            "available": True,
            "db_path": str(self.db_path),
            "db_size_mb": round(self.db_path.stat().st_size / (1024 * 1024), 2) if self.db_path else 0.0,
            "total_docs": total,
            "wilayas_covered": wilayas_covered,
            "by_domain": by_domain,
            "by_source": by_source,
            "by_lang": by_lang,
            "by_tier": by_tier,
            "meta": meta,
        }


def get_default_lake() -> AlgerianKnowledgeLake:
    global _default_lake
    if _default_lake is None:
        _default_lake = AlgerianKnowledgeLake()
    return _default_lake


def search_knowledge_lake(
    query: str,
    top_k: int = 8,
    domain: Optional[str] = None,
    wilaya_code: Optional[int] = None,
    source: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Convenience function to query the Algerian Knowledge Lake and return serializable dicts."""
    lake = get_default_lake()
    if not lake.available:
        return []
    return [h.to_dict() for h in lake.search(query, top_k=top_k, domain=domain, wilaya_code=wilaya_code, source=source)]


def get_lake_stats() -> Dict[str, Any]:
    """Return statistics of the active Algerian Knowledge Lake if present on disk."""
    return get_default_lake().stats()
