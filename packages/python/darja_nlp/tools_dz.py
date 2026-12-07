"""Algerian E-Commerce, Currency, Shipping (69 Wilayas), and Admin Grounding Tools."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Union

from .entities import extract_entities, load_wilayas
from .communes import resolve_commune, resolve_postal_code
from .normalizer import normalize
from .rag import search_algerian_knowledge

_EXTREME_SOUTH_CODES = frozenset({11, 33, 37, 50, 53, 54, 56})
_SOUTH_CODES = frozenset({1, 8, 30, 39, 47, 49, 51, 52, 55, 57, 58, 69})
_HIGHLANDS_CODES = frozenset({3, 7, 12, 17, 28, 32, 45, 59, 60, 61, 62, 63, 64, 65, 66, 68})
_NORTH_CENTER_CODES = frozenset({9, 10, 15, 16, 26, 35, 42, 44})

_ZONE_TARIFFS: Dict[str, Dict[str, Any]] = {
    "SAME_WILAYA": {"home": 400, "stop_desk": 250, "eta": (12, 24)},
    "NORTH_CENTER": {"home": 600, "stop_desk": 400, "eta": (24, 48)},
    "NORTH_MAJOR": {"home": 700, "stop_desk": 450, "eta": (24, 48)},
    "HIGHLANDS": {"home": 850, "stop_desk": 550, "eta": (48, 72)},
    "SOUTH": {"home": 1150, "stop_desk": 800, "eta": (48, 96)},
    "EXTREME_SOUTH": {"home": 1650, "stop_desk": 1200, "eta": (72, 120)},
}

_CARRIER_LABELS: Dict[str, str] = {
    "yalidine": "Yalidine Express (ياليدين)",
    "zr_express": "ZR Express (زاد آر إكسبريس)",
    "maystro": "Maystro Delivery (مايسترو)",
    "guepex": "Guepex (غيبيكس)",
    "procolis": "Procolis (بروكوليس)",
    "ems": "EMS Champion Post (بريد الجزائر)",
    "kazitour": "Kazitour (كازيتور)",
}

_RE_CENTIMES = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:سنتيم|centimes?|cts?)\b", re.IGNORECASE)
_RE_PLAIN_NUM = re.compile(r"^\s*(\d+(?:[.,]\d+)?)\s*$")


def resolve_wilaya(query: Union[int, str]) -> Optional[Dict[str, Any]]:
    """Resolve an Algerian wilaya (01-69) by numeric code, Arabic/French name, commune, or postal code."""
    if query is None:
        return None
    wilayas = load_wilayas()
    raw = str(query).strip()
    if not raw:
        return None

    if raw.isdigit():
        num = int(raw)
        by_code = next((w for w in wilayas if w["code"] == num), None)
        if by_code:
            return by_code
        # not a 1..69 wilaya code -> fall through (e.g. a 5-digit Algérie Poste code)

    norm_q = normalize(raw).lower()
    for w in wilayas:
        names = [w.get("name_ar", ""), w.get("name_fr", ""), w.get("name_en", "")]
        names.extend(w.get("aliases", []))
        for nm in names:
            if nm and normalize(str(nm)).lower() == norm_q:
                return w

    # Fallback: exact commune name or Algérie Poste postal code -> wilaya
    com = resolve_commune(raw) or resolve_postal_code(raw)
    if com:
        return next((w for w in wilayas if w["code"] == com.wilaya_code), None)

    # Fallback: commune match (normalized sample lists) or entities extractor
    for w in wilayas:
        communes = w.get("communes_sample", []) + w.get("communes_fr_sample", [])
        for c in communes:
            if c and normalize(str(c)).lower() == norm_q:
                return w

    ent = extract_entities(raw)
    if ent.wilayas:
        code = ent.wilayas[0].code
        return next((w for w in wilayas if w["code"] == code), None)
    return None


def resolve_algerian_commune(query: str, mask: bool = False) -> Dict[str, Any]:
    """Resolve any of the 1,541 Algerian communes by name or Algérie Poste postal code."""
    if not query or not str(query).strip():
        return {"error": "Empty commune name or postal code."}
    match = resolve_postal_code(str(query)) or resolve_commune(str(query))
    if not match:
        return {"error": f"Could not resolve commune or postal code: {query}"}
    return {
        "query": str(query),
        "matched_on": match.matched_on or ("postal_code" if match.postal_code and match.postal_code in str(query) else "name"),
        "commune_name_ar": match.name_ar,
        "commune_name_fr": match.name_fr,
        "daira": match.daira,
        "wilaya_code": match.wilaya_code,
        "wilaya_code_str": match.wilaya_code_str,
        "postal_code": match.postal_code,
    }


def _classify_wilaya_zone(code: int) -> str:
    if code in _EXTREME_SOUTH_CODES:
        return "EXTREME_SOUTH"
    if code in _SOUTH_CODES:
        return "SOUTH"
    if code in _HIGHLANDS_CODES:
        return "HIGHLANDS"
    if code in _NORTH_CENTER_CODES:
        return "NORTH_CENTER"
    return "NORTH_MAJOR"


def estimate_algerian_shipping(
    to_wilaya: Union[int, str],
    from_wilaya: Union[int, str] = 16,
    mode: str = "home",
    carrier: str = "yalidine",
    weight_kg: float = 1.0,
) -> Dict[str, Any]:
    """Estimate standard Algerian e-commerce shipping tariff & ETA across all 69 wilayas."""
    dst = resolve_wilaya(to_wilaya)
    src = resolve_wilaya(from_wilaya)

    if not dst:
        return {"error": f"Unknown destination wilaya: {to_wilaya}. Expected code 1..69 or valid Algerian wilaya name."}
    if not src:
        return {"error": f"Unknown origin wilaya: {from_wilaya}. Expected code 1..69 or valid Algerian wilaya name."}

    norm_mode = "stop_desk" if str(mode).lower().replace("-", "_") in ("stop_desk", "stopdesk", "desk", "office") else "home"
    carrier_key = str(carrier or "yalidine").lower().replace(" ", "_")
    carrier_label = _CARRIER_LABELS.get(carrier_key, f"{carrier} (شركة توصيل)")

    if src["code"] == dst["code"]:
        zone = "SAME_WILAYA"
    else:
        zone = _classify_wilaya_zone(int(dst["code"]))

    tariff = _ZONE_TARIFFS[zone]
    base_dzd = int(tariff[norm_mode])
    eta_min, eta_max = tariff["eta"]

    eff_weight = max(0.1, float(weight_kg or 1.0))
    extra_kg = max(0.0, eff_weight - 5.0)
    weight_surcharge = int(round(extra_kg * 100))
    total_dzd = base_dzd + weight_surcharge
    total_centimes = total_dzd * 100
    total_doro = total_dzd / 5.0

    mode_ar = "توصيل للمكتب (Stop Desk)" if norm_mode == "stop_desk" else "توصيل لباب الدار"
    summary_ar = (
        f"تقدير التوصيل من {src['name_ar']} ({src['code_str']}) إلى {dst['name_ar']} ({dst['code_str']}) "
        f"عبر {carrier_label} ({mode_ar}): حوالي {total_dzd:,} دج ({total_centimes // 1000:,} ألف سنتيم)، "
        f"والمدة المتوقعة {eta_min} إلى {eta_max} ساعة."
    )

    return {
        "from_wilaya": {"code": src["code"], "code_str": src["code_str"], "name_ar": src["name_ar"], "name_fr": src["name_fr"]},
        "to_wilaya": {"code": dst["code"], "code_str": dst["code_str"], "name_ar": dst["name_ar"], "name_fr": dst["name_fr"]},
        "zone": zone,
        "carrier": carrier_key,
        "carrier_label": carrier_label,
        "mode": norm_mode,
        "weight_kg": eff_weight,
        "estimated_price_dzd": total_dzd,
        "estimated_price_centimes": total_centimes,
        "estimated_price_doro": int(total_doro) if total_doro.is_integer() else round(total_doro, 2),
        "eta_hours_min": eta_min,
        "eta_hours_max": eta_max,
        "is_indicative_estimate": True,
        "summary_ar": summary_ar,
    }


def _format_colloquial_dz_amount(dzd: float) -> Dict[str, Any]:
    centimes = round(dzd * 100.0, 2)
    doro = round(dzd / 5.0, 2)
    dzd_clean = int(dzd) if float(dzd).is_integer() else round(dzd, 2)
    centimes_clean = int(centimes) if float(centimes).is_integer() else centimes
    doro_clean = int(doro) if float(doro).is_integer() else doro

    if dzd >= 10_000_000:
        mlayer = dzd / 10_000_000.0
        mlayer_str = f"{int(mlayer)} مليار" if mlayer.is_integer() else f"{mlayer:.2f} مليار"
        colloquial_ar = f"{dzd_clean:,} دج ({mlayer_str} سنتيم)"
    elif dzd >= 10000:
        mlayen = dzd / 10000.0
        mlayen_str = f"{int(mlayen)} مليون" if mlayen.is_integer() else f"{mlayen:.2f} مليون"
        colloquial_ar = f"{dzd_clean:,} دج ({mlayen_str} سنتيم)"
    elif dzd >= 1000:
        alf_c = centimes / 1000.0
        alf_str = f"{int(alf_c)} ألف" if alf_c.is_integer() else f"{alf_c:.1f} ألف"
        colloquial_ar = f"{dzd_clean:,} دج ({alf_str} سنتيم)"
    else:
        colloquial_ar = f"{dzd_clean:,} دج ({centimes_clean:,} سنتيم)"

    return {
        "dzd": dzd_clean,
        "centimes": centimes_clean,
        "doro": doro_clean,
        "colloquial_ar": colloquial_ar,
        "summary_ar": f"{dzd_clean:,} دج = {centimes_clean:,} سنتيم = {doro_clean:,} دورو",
    }


def convert_algerian_currency(amount_or_text: Union[int, float, str]) -> Dict[str, Any]:
    """Convert accurately between Algerian Dinars (DZD), Centimes, Millions, and Doro (1 doro = 5 DZD)."""
    if isinstance(amount_or_text, (int, float)):
        res = _format_colloquial_dz_amount(float(amount_or_text))
        res["raw"] = str(amount_or_text)
        res["source_unit"] = "DZD"
        return res

    raw = str(amount_or_text or "").strip()
    if not raw:
        return {"error": "Empty amount or expression"}

    m_plain = _RE_PLAIN_NUM.match(raw)
    if m_plain:
        val = float(m_plain.group(1).replace(",", "."))
        res = _format_colloquial_dz_amount(val)
        res["raw"] = raw
        res["source_unit"] = "DZD"
        return res

    m_cent = _RE_CENTIMES.search(raw)
    if m_cent and not any(
        k in raw.lower()
        for k in (
            "مليار", "ملاير", "melyar", "mlyar", "mlayer", "milliard",
            "مليون", "ملاين", "ملايين", "melyoun", "melyon", "mlayen",
            "الف", "ألف", "alf", "دورو", "doro",
        )
    ):
        cent_val = float(m_cent.group(1).replace(",", "."))
        res = _format_colloquial_dz_amount(cent_val / 100.0)
        res["raw"] = raw
        res["source_unit"] = "CENTIMES"
        return res

    ent = extract_entities(raw)
    valid_prices = [p for p in ent.prices if p.amount is not None]
    if valid_prices:
        p = valid_prices[0]
        res = _format_colloquial_dz_amount(float(p.amount or 0.0))
        res["raw"] = p.raw
        res["source_unit"] = "DARJA_EXPRESSION"
        return res

    return {"error": f"Could not parse Algerian currency expression: {raw}"}


def lookup_algerian_admin_guide(
    query: str,
    category: Optional[str] = None,
    top_k: int = 3,
) -> Dict[str, Any]:
    """Retrieve grounded Algerian administrative, financial, and e-commerce guides via Hybrid RAG."""
    hits = search_algerian_knowledge(query, top_k=top_k, category=category)
    return {
        "query": query,
        "count": len(hits),
        "results": [
            {
                "id": h.doc_id,
                "title": h.title,
                "category": h.category,
                "score": h.score,
                "matched_terms": h.matched_terms,
                "content_darja": h.metadata.get("content_darja") or h.content,
                "steps": h.metadata.get("steps", []),
                "documents_required": h.metadata.get("documents_required", []),
                "official_note": h.metadata.get("official_note", ""),
            }
            for h in hits
        ],
    }
