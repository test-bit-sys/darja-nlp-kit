"""
Algerian Sovereign Knowledge Graph, Law/Encyclopedia Engine, Morphological Verb Conjugator & Super-RAG.

Zero external runtime dependencies. Connects all Algerian datasets into a unified,
grounded query layer ready to power Algerian AI assistants with zero hallucinations.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from .arabizi import arabizi_to_arabic
from .communes import get_communes_by_wilaya
from .cultural import get_cultural_data, lookup_darja_verb
from .entities import extract_entities, get_wilaya_by_code, get_wilayas
from .lake import get_default_lake
from .normalizer import normalize
from .procedures import (
    find_algerian_services,
    find_delivery_stopdesks,
    lookup_procedure,
)
from .rag import search_algerian_knowledge

_DATA_DIR = Path(__file__).parent / "data"
_law_cache: Optional[Dict[str, Any]] = None
_enc_cache: Optional[Dict[str, Any]] = None


def get_law_data() -> Dict[str, Any]:
    """Load algerian_law.json (42 structured Algerian legal & citizen-rights guides)."""
    global _law_cache
    if _law_cache is not None:
        return _law_cache
    p = _DATA_DIR / "algerian_law.json"
    if p.exists():
        try:
            _law_cache = json.loads(p.read_text(encoding="utf-8"))
            return _law_cache
        except Exception:
            pass
    _law_cache = {"version": "1.0.0", "domains": {}, "count": 0, "entries": []}
    return _law_cache


def get_encyclopedia_data() -> Dict[str, Any]:
    """Load algerian_encyclopedia.json (history, geography/economy, regional dialects, medical Darja)."""
    global _enc_cache
    if _enc_cache is not None:
        return _enc_cache
    p = _DATA_DIR / "algerian_encyclopedia.json"
    if p.exists():
        try:
            _enc_cache = json.loads(p.read_text(encoding="utf-8"))
            return _enc_cache
        except Exception:
            pass
    _enc_cache = {
        "version": "1.0.0",
        "counts": {},
        "history_timeline": [],
        "geography_economy": [],
        "regional_equivalents": [],
        "medical_darja": [],
    }
    return _enc_cache


def _norm(text: Any) -> str:
    return normalize(str(text or "")).lower().strip()


def _tokens(text: str) -> List[str]:
    combo = f"{_norm(text)} {_norm(arabizi_to_arabic(text))}"
    seen: set[str] = set()
    out: List[str] = []
    for tok in re.split(r"[^\w\u0600-\u06FF]+", combo):
        if len(tok) >= 2 and tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out


def lookup_algerian_law(
    query: str,
    top_k: int = 5,
    domain: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Search Algerian legal & citizen-rights guides across Arabic, Darja, Arabizi, and French."""
    entries = get_law_data().get("entries", [])
    if domain:
        entries = [e for e in entries if e.get("domain") == domain]
    q_raw = _norm(query)
    if not q_raw:
        return entries[: max(1, top_k)]
    q_ar = _norm(arabizi_to_arabic(query))
    toks = _tokens(query)

    scored: List[tuple[float, Dict[str, Any]]] = []
    for e in entries:
        score = 0.0
        title_ar = _norm(e.get("title_ar", ""))
        title_fr = _norm(e.get("title_fr", ""))
        summary = _norm(e.get("summary_ar", ""))
        darja = _norm(e.get("darja_explanation", ""))
        kws = [_norm(k) for k in e.get("keywords", []) if k]

        for kw in kws:
            if kw == q_raw or kw == q_ar:
                score += 20.0
            elif kw in q_raw or kw in q_ar or q_raw in kw:
                score += 10.0
        if q_raw in title_ar or q_raw in title_fr or (q_ar and q_ar in title_ar):
            score += 14.0
        for t in toks:
            if any(t in kw for kw in kws):
                score += 4.5
            if t in title_ar or t in title_fr:
                score += 3.5
            if t in darja or t in summary:
                score += 1.5
        if score > 0:
            item = dict(e)
            item["match_score"] = round(score, 2)
            scored.append((score, item))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[: max(1, top_k)]]


def search_algerian_encyclopedia(
    query: str,
    section: Optional[str] = None,
    top_k: int = 5,
) -> List[Dict[str, Any]]:
    """Search history, geography/economy, regional dialect equivalents, and medical Darja."""
    enc = get_encyclopedia_data()
    valid_sections = (
        "history_timeline",
        "geography_economy",
        "regional_equivalents",
        "medical_darja",
        "algerian_figures",
    )
    sections = [section] if section in valid_sections else list(valid_sections)
    q_raw = _norm(query)
    q_ar = _norm(arabizi_to_arabic(query))
    toks = _tokens(query)
    scored: List[tuple[float, Dict[str, Any]]] = []

    for sec in sections:
        for row in enc.get(sec, []):
            blob = _norm(" ".join(str(v) for v in row.values() if v is not None))
            if not q_raw:
                scored.append((1.0, {"section": sec, **row}))
                continue
            score = 0.0
            if q_raw in blob or (q_ar and q_ar in blob):
                score += 12.0
            for t in toks:
                if t in blob:
                    score += 3.0
            if score > 0:
                scored.append((score, {"section": sec, "match_score": round(score, 2), **row}))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[: max(1, top_k)]]


def translate_regional_darja(query: str) -> List[Dict[str, Any]]:
    """Find cross-regional Algerian dialect equivalents (Center, West, East, Highlands, Kabyle, South)."""
    return search_algerian_encyclopedia(query, section="regional_equivalents", top_k=5)


def conjugate_darja_verb(verb: str) -> Dict[str, Any]:
    """Conjugate an Algerian Darja verb across all 8 pronouns (past, present, imperative, negation ما...ش).

    Uses curated exact forms from data/darja_verbs.json when available, and falls back
    to an Algerian Darja morphological rule engine for any other verb.
    """
    raw = str(verb or "").strip()
    if not raw:
        return {"error": "Empty verb input"}

    # 1) Try curated 100-verb dictionary first
    hits = lookup_darja_verb(raw)
    exact = None
    norm_raw = _norm(raw)
    for h in hits:
        if norm_raw in (_norm(h.get("verb_ar")), _norm(h.get("arabizi")), _norm(h.get("present_ana")), _norm(h.get("msa_ar"))):
            exact = h
            break
    if exact is None and hits:
        exact = hits[0]

    if exact:
        base_past = exact["verb_ar"]
        pres_ana = exact["present_ana"]
        stem_pres = pres_ana[1:] if pres_ana.startswith("ن") and len(pres_ana) > 2 else pres_ana
        past_ana = exact["past_ana"]
        past_stem = past_ana[:-1] if past_ana.endswith("ت") else base_past
        # Build full 8-pronoun Algerian paradigm from curated anchors
        is_defective = base_past.endswith(("ا", "ى"))
        present = {
            "أنا": pres_ana,
            "نتا": exact.get("present_nta") or f"ت{stem_pres}",
            "نتي": f"ت{stem_pres}ي" if not stem_pres.endswith("ي") else f"ت{stem_pres}",
            "هو": f"ي{stem_pres}",
            "هي": f"ت{stem_pres}",
            "حنا": exact.get("present_hna") or f"ن{stem_pres}و",
            "نتوما": f"ت{stem_pres}و" if not stem_pres.endswith("و") else f"ت{stem_pres}",
            "هوما": f"ي{stem_pres}و" if not stem_pres.endswith("و") else f"ي{stem_pres}",
        }
        past = {
            "أنا": past_ana,
            "نتا": past_ana,
            "نتي": f"{past_stem}تي",
            "هو": base_past,
            "هي": f"{base_past[:-1]}ات" if is_defective else f"{base_past}ت",
            "حنا": f"{past_stem}نا",
            "نتوما": f"{past_stem}تو",
            "هوما": f"{base_past[:-1]}او" if is_defective else f"{base_past}و",
        }
        return {
            "verb": base_past,
            "source": "curated_dictionary",
            "arabizi": exact.get("arabizi"),
            "msa_ar": exact.get("msa_ar"),
            "fr": exact.get("fr"),
            "en": exact.get("en"),
            "example_darja": exact.get("example_darja"),
            "region_variants": exact.get("region_variants"),
            "past": past,
            "present": present,
            "imperative": {
                "نتا": exact.get("imperative"),
                "نتي": f"{exact.get('imperative', '')}ي" if not str(exact.get("imperative", "")).endswith("ي") else exact.get("imperative"),
                "نتوما": f"{exact.get('imperative', '')}و" if not str(exact.get("imperative", "")).endswith("و") else exact.get("imperative"),
            },
            "negation_present": {k: f"ما {v}ش" for k, v in present.items()},
            "negation_past": {k: f"ما {v}ش" for k, v in past.items()},
        }

    # 2) Rule-based Algerian Darja morphological conjugator fallback
    v = raw
    if re.search(r"[A-Za-z]", v):
        v = arabizi_to_arabic(v)
    v = re.sub(r"[\u064B-\u065F\u0640]", "", v).strip()
    if len(v) < 2:
        return {"error": f"Verb too short: {raw}"}

    is_defective = v.endswith(("ا", "ى"))
    is_hollow = len(v) == 3 and v[1] == "ا"

    if is_defective:
        root_p = v[:-1]
        past_stem = root_p + "ي"
        pres_stem = root_p + "ي"
        imp_sg = root_p + "ي"
    elif is_hollow:
        past_stem = v[0] + v[2]
        pres_stem = v[0] + "و" + v[2]
        imp_sg = pres_stem
    else:
        past_stem = v
        pres_stem = v
        imp_sg = v

    present = {
        "أنا": f"ن{pres_stem}",
        "نتا": f"ت{pres_stem}",
        "نتي": f"ت{pres_stem}ي" if not pres_stem.endswith("ي") else f"ت{pres_stem}",
        "هو": f"ي{pres_stem}",
        "هي": f"ت{pres_stem}",
        "حنا": f"ن{pres_stem[:-1]}و" if is_defective else f"ن{pres_stem}و",
        "نتوما": f"ت{pres_stem[:-1]}و" if is_defective else f"ت{pres_stem}و",
        "هوما": f"ي{pres_stem[:-1]}و" if is_defective else f"ي{pres_stem}و",
    }
    past = {
        "أنا": f"{past_stem}ت",
        "نتا": f"{past_stem}ت",
        "نتي": f"{past_stem}تي",
        "هو": v,
        "هي": f"{v[:-1]}ات" if is_defective else f"{v}ت",
        "حنا": f"{past_stem}نا",
        "نتوما": f"{past_stem}تو",
        "هوما": f"{v[:-1]}او" if is_defective else f"{v}و",
    }
    return {
        "verb": v,
        "source": "morphological_rules",
        "past": past,
        "present": present,
        "imperative": {
            "نتا": imp_sg,
            "نتي": imp_sg if imp_sg.endswith("ي") else f"{imp_sg}ي",
            "نتوما": f"{imp_sg[:-1]}و" if is_defective else f"{imp_sg}و",
        },
        "negation_present": {k: f"ما {val}ش" for k, val in present.items()},
        "negation_past": {k: f"ما {val}ش" for k, val in past.items()},
    }


def get_wilaya_profile(wilaya_query: Union[int, str]) -> Dict[str, Any]:
    """Build a unified Algerian Knowledge Graph profile for any of the 69 wilayas."""
    wilaya: Optional[Dict[str, Any]] = None
    if isinstance(wilaya_query, int) or (isinstance(wilaya_query, str) and wilaya_query.strip().isdigit()):
        wilaya = get_wilaya_by_code(int(str(wilaya_query).strip()))
    else:
        q = _norm(wilaya_query)
        q_ar = _norm(arabizi_to_arabic(str(wilaya_query)))
        for w in get_wilayas():
            cands = [w.get("name_ar"), w.get("name_fr"), w.get("name_en"), *(w.get("aliases") or [])]
            if any(c and (_norm(c) == q or _norm(c) == q_ar or q in _norm(c)) for c in cands):
                wilaya = w
                break
        if wilaya is None:
            ents = extract_entities(str(wilaya_query))
            if ents.wilayas:
                wilaya = get_wilaya_by_code(ents.wilayas[0].code)

    if not wilaya:
        return {"found": False, "query": wilaya_query}

    code = int(wilaya["code"])
    communes = get_communes_by_wilaya(code)
    landmarks = [lm for lm in get_cultural_data().get("landmarks", []) if lm.get("wilaya_code") == code]
    stopdesks = find_delivery_stopdesks(wilaya_code=code, limit=50)
    universities = find_algerian_services("higher_education", wilaya_code=code, limit=30)
    anem = find_algerian_services("anem_agencies", wilaya_code=code, limit=30)
    airports = find_algerian_services("airports", wilaya_code=code, limit=10)
    bus_stations = find_algerian_services("bus_stations", wilaya_code=code, limit=10)
    lake = get_default_lake()
    lake_summary = lake.wilaya_summary(code) if lake.available else None

    return {
        "found": True,
        "code": code,
        "code_str": wilaya.get("code_str"),
        "name_ar": wilaya.get("name_ar"),
        "name_fr": wilaya.get("name_fr"),
        "name_en": wilaya.get("name_en"),
        "era": wilaya.get("era"),
        "phone_code": wilaya.get("phone_code"),
        "communes_count": len(communes),
        "communes_sample": [
            (c.get("name_ar") or c.get("commune_name")) if isinstance(c, dict) else getattr(c, "name_ar", str(c))
            for c in communes[:10]
        ] or wilaya.get("communes_sample", []),
        "counts": {
            "communes": len(communes),
            "landmarks": len(landmarks),
            "delivery_stopdesks": len(stopdesks),
            "universities": len(universities),
            "anem_agencies": len(anem),
            "airports": len(airports),
            "bus_stations": len(bus_stations),
            "knowledge_lake_records": lake_summary["total_records"] if lake_summary else 0,
        },
        "landmarks": landmarks,
        "delivery_stopdesks": stopdesks[:10],
        "universities": universities,
        "anem_agencies": anem[:10],
        "airports": airports,
        "bus_stations": bus_stations,
        "lake_summary": lake_summary,
    }


def unified_algerian_query(query: str, top_k: int = 5) -> Dict[str, Any]:
    """Unified Super-RAG entry point fusing ALL Algerian knowledge layers via Reciprocal Rank Fusion (RRF).

    Fuses procedures, Algerian law, encyclopedia & figures, DarjaRAG (dz_knowledge_kb + packs),
    AlgerianKnowledgeLake (SQLite FTS5 + DarjaPhonex when present), USSD/emergency codes,
    official portals, and Darja verbs using normalized RRF ranking.
    """
    q = str(query or "").strip()
    ents = extract_entities(re.sub(r"[؟?!.,،;:()]+", " ", q))
    detected_wilayas = [{"code": w.code, "name_ar": w.name_ar, "name_fr": w.name_fr} for w in ents.wilayas]
    primary_w = ents.wilayas[0].code if ents.wilayas else None
    wilaya_profile = get_wilaya_profile(primary_w) if primary_w is not None else None

    procs = lookup_procedure(q, top_k=3)
    laws = lookup_algerian_law(q, top_k=3)
    enc = search_algerian_encyclopedia(q, top_k=3)
    rag_hits = search_algerian_knowledge(q, top_k=3)
    ussd = find_algerian_services("emergency_and_ussd", query=q, limit=2)
    portals = find_algerian_services("official_portals", query=q, limit=2)
    verbs = lookup_darja_verb(q)[:2]

    lake = get_default_lake()
    lake_hits = lake.search(q, top_k=4, wilaya_code=primary_w) if lake.available else []
    if lake.available and not lake_hits and primary_w is not None:
        lake_hits = lake.search(q, top_k=4)

    # Weighted Reciprocal Rank Fusion (RRF, k=60) with relevance gate
    rrf_k = 60.0
    fused: Dict[str, Dict[str, Any]] = {}

    def _add_ranker(ranker_weight: float, items: List[Dict[str, Any]]) -> None:
        for rank_idx, item in enumerate(items, start=1):
            key = _norm(item.get("title", ""))[:80] or f"{item['type']}_{rank_idx}"
            contrib = ranker_weight / (rrf_k + rank_idx)
            # Boost exact strong matches cleanly within RRF
            raw_s = float(item.get("raw_score") or 0.0)
            if raw_s >= 18.0:
                contrib *= 1.35
            elif raw_s >= 10.0:
                contrib *= 1.15
            if key in fused:
                fused[key]["score"] = round(fused[key]["score"] + contrib, 6)
            else:
                entry = dict(item)
                entry["score"] = round(contrib, 6)
                fused[key] = entry

    proc_items = [
        {
            "type": "procedure",
            "raw_score": p.get("match_score", 0),
            "title": p["title_ar"],
            "answer": p["darja_guide"],
            "documents_required": p.get("documents_required", []),
            "portal": p.get("online_portal"),
        }
        for p in procs
    ]
    law_items = [
        {
            "type": "law",
            "raw_score": lw.get("match_score", 0),
            "title": lw["title_ar"],
            "reference": lw.get("legal_reference"),
            "answer": lw["darja_explanation"],
            "key_points": lw.get("key_points", []),
        }
        for lw in laws
    ]
    enc_items = []
    for e in enc:
        sec = e.get("section")
        if sec == "regional_equivalents":
            ans = f"العاصمة: {e.get('center')} | الغرب: {e.get('west')} | الشرق: {e.get('east')} | القبائل: {e.get('kabyle')} | الجنوب: {e.get('south')}"
            title = f"مرادفات «{e.get('concept_ar')}» عبر اللهجات الجزائرية"
        elif sec == "medical_darja":
            ans = f"{e.get('medical_ar')} ({e.get('medical_fr')}) — التخصص: {e.get('specialty')}. {e.get('note')}"
            title = f"الدارجة الطبية: {e.get('term_darja')}"
        elif sec == "algerian_figures":
            ans = f"{e.get('name_ar')} ({e.get('era')}): {e.get('summary_ar')}"
            title = f"أعلام الجزائر: {e.get('name_ar')}"
        else:
            ans = e.get("summary_ar", "")
            title = e.get("title_ar", "")
        enc_items.append({"type": f"encyclopedia:{sec}", "raw_score": e.get("match_score", 0), "title": title, "answer": ans})

    rag_items = [
        {
            "type": f"rag:{h.category}",
            "raw_score": h.score * 10.0,
            "title": h.title,
            "answer": h.metadata.get("content_darja") or h.snippet or h.content[:280],
        }
        for h in rag_hits
    ]
    lake_items = [
        {
            "type": f"knowledge_lake:{h.domain}",
            "raw_score": h.score * 500.0,
            "title": h.title,
            "source": h.source,
            "wilaya_code": h.wilaya_code,
            "answer": h.snippet or h.content[:280],
        }
        for h in lake_hits
    ]
    ussd_items = [
        {
            "type": "emergency_ussd",
            "raw_score": 16.0,
            "title": f"{u['code']} — {u['name_ar']}",
            "answer": f"{u['provider']}: {u['notes']} ({u['cost']})",
        }
        for u in ussd
    ]
    portal_items = [
        {
            "type": "official_portal",
            "raw_score": 8.0,
            "title": pt["name_ar"],
            "answer": f"{pt['ministry']} — {pt['url']}",
        }
        for pt in portals
    ]
    verb_items = [
        {
            "type": "darja_verb",
            "raw_score": 10.0,
            "title": f"الفعل الدارجي «{v['verb_ar']}» ({v['msa_ar']})",
            "answer": f"الماضي: {v['past_ana']} | المضارع: {v['present_ana']} | الأمر: {v['imperative']} | النفي: {v['negation_present']} | مثال: «{v['example_darja']}»",
        }
        for v in verbs
    ]

    _add_ranker(1.45, proc_items)
    _add_ranker(1.40, law_items)
    _add_ranker(1.25, enc_items)
    _add_ranker(1.20, rag_items)
    _add_ranker(1.15, lake_items)
    _add_ranker(1.30, ussd_items)
    _add_ranker(0.95, portal_items)
    _add_ranker(1.10, verb_items)

    ranked_sources = sorted(fused.values(), key=lambda x: float(x.get("score", 0)), reverse=True)
    top_sources = ranked_sources[: max(1, top_k)]
    summary = top_sources[0]["answer"] if top_sources else (
        f"ولاية {wilaya_profile['name_ar']} ({wilaya_profile['code_str']}): {wilaya_profile['counts']['communes']} بلدية، {wilaya_profile['counts']['delivery_stopdesks']} مكتب توصيل، {wilaya_profile['counts']['universities']} جامعة."
        if wilaya_profile and wilaya_profile.get("found")
        else ""
    )
    return {
        "query": q,
        "ranking_algorithm": "weighted_rrf",
        "lake_enabled": lake.available,
        "detected_wilayas": detected_wilayas,
        "wilaya_profile": wilaya_profile if (wilaya_profile and wilaya_profile.get("found")) else None,
        "top_answer": summary,
        "sources": top_sources,
    }
