"""
Algerian Administrative Procedures, Required Documents & Public Infrastructure Services.

Provides instant zero-dependency lookup for:
  - 85+ Algerian administrative procedures (documents required, fees, portals, Darja guides)
  - MIT-licensed GeoAlgeria infrastructure (650 COD stop-desks, 331 ANEM agencies,
    171 universities, 74 intercity bus stations, 36 airports, 21 banks)
  - 31+ Emergency, public hotline & telecom USSD codes
  - 32+ Official .gov.dz portals & Algerian Open-Source Projects registry
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from .arabizi import arabizi_to_arabic
from .normalizer import normalize

_DATA_DIR = Path(__file__).parent / "data"
_procedures_cache: Optional[Dict[str, Any]] = None
_services_cache: Optional[Dict[str, Any]] = None

VALID_SERVICE_KINDS = (
    "airports",
    "bus_stations",
    "higher_education",
    "delivery_carriers",
    "delivery_stopdesks",
    "anem_agencies",
    "banks",
    "emergency_and_ussd",
    "official_portals",
    "open_source_projects",
)


def get_procedures_data() -> Dict[str, Any]:
    """Load algerian_procedures.json containing all Algerian procedures and required documents."""
    global _procedures_cache
    if _procedures_cache is not None:
        return _procedures_cache
    path = _DATA_DIR / "algerian_procedures.json"
    if path.exists():
        try:
            _procedures_cache = json.loads(path.read_text(encoding="utf-8"))
            return _procedures_cache
        except Exception:
            pass
    _procedures_cache = {"version": "1.0.0", "categories": {}, "count": 0, "procedures": []}
    return _procedures_cache


def get_services_data() -> Dict[str, Any]:
    """Load algerian_services.json containing MIT GeoAlgeria infrastructure, USSD codes, banks, and portals."""
    global _services_cache
    if _services_cache is not None:
        return _services_cache
    path = _DATA_DIR / "algerian_services.json"
    if path.exists():
        try:
            _services_cache = json.loads(path.read_text(encoding="utf-8"))
            return _services_cache
        except Exception:
            pass
    _services_cache = {"version": "1.0.0", "counts": {}, **{k: [] for k in VALID_SERVICE_KINDS}}
    return _services_cache


def list_procedure_categories() -> Dict[str, str]:
    """Return mapping of procedure category keys to Arabic display titles."""
    return dict(get_procedures_data().get("categories", {}))


def _norm(text: str) -> str:
    return normalize(str(text or "")).lower().strip()


def _tokenize_query(text: str) -> List[str]:
    base = _norm(text)
    ar = _norm(arabizi_to_arabic(text))
    combined = f"{base} {ar}"
    toks = [t for t in re.split(r"[^\w\u0600-\u06FF]+", combined) if len(t) >= 2]
    # Deduplicate preserving order
    seen: set[str] = set()
    out: List[str] = []
    for t in toks:
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out


def lookup_procedure(
    query: str,
    top_k: int = 5,
    category: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Search Algerian administrative procedures across Arabic, Darja, Arabizi, and French."""
    data = get_procedures_data()
    procs = data.get("procedures", [])
    if category:
        procs = [p for p in procs if p.get("category") == category]

    q_raw = _norm(query)
    if not q_raw:
        return procs[: max(1, top_k)]

    q_ar = _norm(arabizi_to_arabic(query))
    tokens = _tokenize_query(query)

    scored: List[tuple[float, Dict[str, Any]]] = []
    for proc in procs:
        score = 0.0
        title_ar = _norm(proc.get("title_ar", ""))
        title_fr = _norm(proc.get("title_fr", ""))
        darja = _norm(proc.get("darja_guide", ""))
        docs_blob = _norm(" ".join(proc.get("documents_required", [])))
        kws = [_norm(k) for k in proc.get("keywords", [])]

        # Exact or substring phrase match on keywords / titles
        for kw in kws:
            if not kw:
                continue
            if kw == q_raw or kw == q_ar:
                score += 20.0
            elif kw in q_raw or kw in q_ar or q_raw in kw:
                score += 10.0

        if q_raw in title_ar or q_raw in title_fr or (q_ar and q_ar in title_ar):
            score += 14.0

        for tok in tokens:
            if any(tok in kw for kw in kws):
                score += 4.5
            if tok in title_ar or tok in title_fr:
                score += 3.5
            if tok in darja:
                score += 1.5
            if tok in docs_blob:
                score += 1.0

        if score > 0:
            item = dict(proc)
            item["match_score"] = round(score, 2)
            scored.append((score, item))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[: max(1, top_k)]]


def get_required_documents(query: str) -> Dict[str, Any]:
    """Return the top matching Algerian administrative procedure with its exact required documents checklist."""
    matches = lookup_procedure(query, top_k=3)
    if not matches:
        return {
            "found": False,
            "query": query,
            "procedure": None,
            "documents_required": [],
            "alternatives": [],
        }
    top = matches[0]
    return {
        "found": True,
        "query": query,
        "id": top["id"],
        "title_ar": top["title_ar"],
        "title_fr": top["title_fr"],
        "category": top["category"],
        "category_ar": top["category_ar"],
        "where_to_apply": top["where_to_apply"],
        "online_portal": top.get("online_portal"),
        "fees_dzd": top["fees_dzd"],
        "estimated_time": top["estimated_time"],
        "documents_required": list(top.get("documents_required", [])),
        "steps": list(top.get("steps", [])),
        "darja_guide": top.get("darja_guide", ""),
        "pro_tips": list(top.get("pro_tips", [])),
        "alternatives": [{"id": m["id"], "title_ar": m["title_ar"]} for m in matches[1:]],
    }


def find_delivery_stopdesks(
    wilaya_code: Optional[int] = None,
    carrier: Optional[str] = None,
    query: Optional[str] = None,
    limit: int = 20,
) -> List[Dict[str, Any]]:
    """Find real Algerian COD delivery stop-desks (from MIT @geoalgeria/livraison)."""
    desks = get_services_data().get("delivery_stopdesks", [])
    out: List[Dict[str, Any]] = []
    c_low = _norm(carrier) if carrier else ""
    q_low = _norm(query) if query else ""

    for d in desks:
        if wilaya_code is not None and d.get("wilaya_code") != int(wilaya_code):
            continue
        if c_low and c_low not in _norm(d.get("carrier", "")):
            continue
        if q_low:
            blob = _norm(f"{d.get('name', '')} {d.get('commune', '')} {d.get('address', '')} {d.get('carrier', '')}")
            if q_low not in blob:
                continue
        out.append(d)
        if len(out) >= limit:
            break
    return out


def find_algerian_services(
    kind: str,
    wilaya_code: Optional[int] = None,
    query: Optional[str] = None,
    limit: int = 20,
) -> List[Dict[str, Any]]:
    """Query integrated Algerian public infrastructure, banks, USSD/emergency codes, portals, or open-source catalog."""
    if kind not in VALID_SERVICE_KINDS:
        return []
    items = get_services_data().get(kind, [])
    q_low = _norm(query) if query else ""
    q_ar = _norm(arabizi_to_arabic(query)) if query else ""
    out: List[Dict[str, Any]] = []

    for row in items:
        if wilaya_code is not None and "wilaya_code" in row and row.get("wilaya_code") != int(wilaya_code):
            continue
        if q_low:
            blob = _norm(" ".join(str(v) for v in row.values() if v is not None))
            if q_low not in blob and (not q_ar or q_ar not in blob):
                continue
        out.append(row)
        if len(out) >= limit:
            break
    return out
