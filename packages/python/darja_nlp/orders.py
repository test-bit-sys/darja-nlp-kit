"""Algerian E-Commerce COD Order Extraction, Retour Risk Scoring & Carrier Payloads.

Zero-dependency module that turns messy Algerian Darja/Arabizi/French customer
messages into validated, carrier-ready JSON payloads for Yalidine, ZR Express,
Maystro Delivery, and Guepex Express, complete with fake-order / retour risk flags.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional

from .communes import extract_communes, resolve_commune
from .entities import extract_entities
from .escalation import detect_escalation
from .intent import identify_intent
from .ner import extract_ner
from .profanity import detect_profanity
from .tools_dz import estimate_algerian_shipping

RiskLevel = Literal["LOW", "MEDIUM", "HIGH"]

_CARRIER_MAP: Dict[str, str] = {
    "YALIDINE": "yalidine",
    "ZR_EXPRESS": "zr_express",
    "MAYSTRO": "maystro",
    "GUEPEX": "guepex",
    "PROCOLIS": "procolis",
    "EMS": "ems",
    "KAZITOUR": "kazitour",
}

_RE_STREET_ADDRESS = re.compile(
    r"(?:^|[\s,،؛\-])("
    r"(?:حي|عمارة|شارع|طريق|تجزئة|اقامة|إقامة|قرب|قدام|أمام|امام|مقابل|"
    r"cit[eé]|rue|lotissement|lot|b[aâ]timent|bt|r[eé]sidence|quartier|pr[eè]s\s+de)"
    r"\s+[^\n,،;!؟]{2,65})",
    re.IGNORECASE,
)

_RE_PHONE_CUT = re.compile(r"(?:\+213|00213|0)[5-7]\d[\d\s.\-]{6,}")
_RE_REPEATED_RUN = re.compile(r"(\d)\1{5,}")
_RE_DZ_SCAM_PHISHING = re.compile(
    r"(?:ابعثلي\s+الكود|أبعثلي\s+الكود|اعطيني\s+الكود|الكود\s+اللي\s+جاك|كود\s+(?:التأكيد|التفعيل|بريدي\s*موب|الذهبية)|"
    r"صورة\s+(?:البطاقة\s+)?الذهبية\s*(?:من\s+الوجهين|recto|verso)|رقم\s+cvv|الرقم\s+السري\s+تاع\s+(?:البطاقة|بريدي)|"
    r"code\s+(?:otp|sms|secret|cvv|baridimob|confirmation\s+baridimob)|"
    r"photo\s+(?:carte\s+)?edahabia\s+recto\s*verso|mot\s+de\s+passe\s+baridimob|"
    r"ربحت\s+(?:جائزة|مبلغ|هاتف)\s+مع\s+(?:بريد\s+الجزائر|موبيليس|جيزي|أوريدو))",
    re.IGNORECASE,
)


@dataclass
class OrderPayload:
    raw_text: str
    intent: str
    customer_name: Optional[str] = None
    phone: Optional[str] = None
    phone_operator: Optional[str] = None
    whatsapp_url: Optional[str] = None
    is_valid_mobile: bool = False
    wilaya: Optional[Dict[str, Any]] = None
    commune: Optional[Dict[str, Any]] = None
    street_address: Optional[str] = None
    delivery_mode: Literal["home", "stop_desk"] = "home"
    delivery_mode_explicit: bool = False
    carrier: str = "yalidine"
    payment_method: str = "COD"
    quantities: List[Dict[str, Any]] = field(default_factory=list)
    total_units: int = 1
    colors: List[str] = field(default_factory=list)
    sizes: List[str] = field(default_factory=list)
    mentioned_price_dzd: Optional[float] = None
    shipping_estimate_dzd: Optional[int] = None
    cod_total_dzd: Optional[float] = None
    completeness_score: float = 0.0
    missing_fields: List[str] = field(default_factory=list)
    ready_for_dispatch: bool = False
    risk_level: RiskLevel = "MEDIUM"
    risk_score: float = 0.0
    risk_flags: List[str] = field(default_factory=list)
    carrier_payloads: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "raw_text": self.raw_text,
            "intent": self.intent,
            "customer_name": self.customer_name,
            "phone": self.phone,
            "phone_operator": self.phone_operator,
            "whatsapp_url": self.whatsapp_url,
            "is_valid_mobile": self.is_valid_mobile,
            "wilaya": self.wilaya,
            "commune": self.commune,
            "street_address": self.street_address,
            "delivery_mode": self.delivery_mode,
            "delivery_mode_explicit": self.delivery_mode_explicit,
            "carrier": self.carrier,
            "payment_method": self.payment_method,
            "quantities": self.quantities,
            "total_units": self.total_units,
            "colors": self.colors,
            "sizes": self.sizes,
            "mentioned_price_dzd": self.mentioned_price_dzd,
            "shipping_estimate_dzd": self.shipping_estimate_dzd,
            "cod_total_dzd": self.cod_total_dzd,
            "completeness_score": self.completeness_score,
            "missing_fields": self.missing_fields,
            "ready_for_dispatch": self.ready_for_dispatch,
            "risk_level": self.risk_level,
            "risk_score": self.risk_score,
            "risk_flags": self.risk_flags,
            "carrier_payloads": self.carrier_payloads,
        }


def _extract_street_address(text: str) -> Optional[str]:
    m = _RE_STREET_ADDRESS.search(text)
    if not m:
        return None
    addr = m.group(1).strip()
    addr = _RE_PHONE_CUT.split(addr)[0].strip(" -،,.")
    return addr if len(addr) >= 4 else None


def _is_fake_repeated_phone(normalized_phone: str) -> bool:
    digits = re.sub(r"\D", "", normalized_phone)
    if len(digits) < 9:
        return False
    tail = digits[2:]
    if len(set(tail)) <= 2:
        return True
    if _RE_REPEATED_RUN.search(digits):
        return True
    return False


def _split_name(full_name: Optional[str]) -> tuple[str, str]:
    if not full_name:
        return "", ""
    parts = [p for p in full_name.strip().split() if p]
    if not parts:
        return "", ""
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], " ".join(parts[1:])


def extract_order_payload(
    text: str,
    *,
    from_wilaya: int | str = 16,
    default_carrier: str = "yalidine",
    product_price_dzd: Optional[float] = None,
    product_name: str = "",
) -> OrderPayload:
    """Extract a validated, carrier-ready Algerian COD order payload from raw customer text."""
    if not text or not text.strip():
        return OrderPayload(
            raw_text=text or "",
            intent="UNKNOWN",
            carrier=default_carrier,
            missing_fields=["phone", "wilaya", "commune", "customer_name"],
            risk_level="HIGH",
            risk_score=0.65,
            risk_flags=["MISSING_PHONE", "MISSING_WILAYA"],
        )

    ents = extract_entities(text)
    intent_res = identify_intent(text)
    esc = detect_escalation(text)
    prof = detect_profanity(text)
    ner_res = extract_ner(text, labels=["PERSON"])
    commune_hits = extract_communes(text)

    # 1. Customer Name
    person_ents = [e for e in ner_res.entities if e.label == "PERSON"]
    customer_name = person_ents[0].value if person_ents else None

    # 2. Phone & Operator
    phone: Optional[str] = None
    phone_operator: Optional[str] = None
    whatsapp_url: Optional[str] = None
    is_valid_mobile = False
    if ents.phones:
        # Prefer mobile (05/06/07) over landline
        mob = next((p for p in ents.phones if p.normalized[:2] in ("05", "06", "07") and len(p.normalized) == 10), None)
        chosen_p = mob or ents.phones[0]
        phone = chosen_p.normalized
        phone_operator = chosen_p.operator
        whatsapp_url = chosen_p.whatsapp_url
        is_valid_mobile = len(phone) == 10 and phone[:2] in ("05", "06", "07")

    # 3. Wilaya & Commune
    wilaya_obj: Optional[Dict[str, Any]] = None
    commune_obj: Optional[Dict[str, Any]] = None

    if ents.wilayas:
        w = ents.wilayas[0]
        wilaya_obj = {
            "code": w.code,
            "code_str": w.code_str,
            "name_ar": w.name_ar,
            "name_fr": w.name_fr,
        }
        if w.commune:
            resolved_c = resolve_commune(w.commune)
            if resolved_c:
                commune_obj = {
                    "name_ar": resolved_c.name_ar,
                    "name_fr": resolved_c.name_fr,
                    "postal_code": resolved_c.postal_code,
                    "daira": resolved_c.daira,
                }
            else:
                commune_obj = {
                    "name_ar": w.commune,
                    "name_fr": w.commune,
                    "postal_code": None,
                    "daira": None,
                }

    if commune_obj is None and commune_hits:
        cm = commune_hits[0]
        commune_obj = {
            "name_ar": cm.name_ar,
            "name_fr": cm.name_fr,
            "postal_code": cm.postal_code,
            "daira": cm.daira,
        }
        if wilaya_obj is None:
            wilaya_obj = {
                "code": cm.wilaya_code,
                "code_str": str(cm.wilaya_code).zfill(2),
                "name_ar": cm.wilaya_name_ar,
                "name_fr": cm.wilaya_name_fr,
            }

    street_address = _extract_street_address(text)

    # 4. Delivery mode, carrier & payment
    delivery_mode: Literal["home", "stop_desk"] = "home"
    delivery_mode_explicit = False
    if ents.delivery_mode:
        delivery_mode_explicit = True
        delivery_mode = "stop_desk" if ents.delivery_mode.mode == "STOP_DESK" else "home"

    carrier = default_carrier.lower().strip() or "yalidine"
    if ents.deliveries:
        carrier = _CARRIER_MAP.get(ents.deliveries[0].company, carrier)

    payment_method = ents.payments[0].type if ents.payments else "COD"

    # 5. Quantities, attributes & pricing
    quantities = [
        {"value": q.value, "unit": q.unit, "raw": q.raw}
        for q in (ents.quantities or [])
    ]
    total_units = max(1, int(sum(q["value"] for q in quantities))) if quantities else 1
    colors = list(ents.attributes.colors) if ents.attributes else []
    sizes = list(ents.attributes.sizes) if ents.attributes else []

    mentioned_price_dzd: Optional[float] = None
    for p in ents.prices:
        if p.amount is not None:
            mentioned_price_dzd = float(p.amount)
            break

    shipping_estimate_dzd: Optional[int] = None
    if wilaya_obj:
        ship = estimate_algerian_shipping(
            to_wilaya=wilaya_obj["code"],
            from_wilaya=from_wilaya,
            mode=delivery_mode,
            carrier=carrier,
        )
        if isinstance(ship.get("estimated_price_dzd"), (int, float)):
            shipping_estimate_dzd = int(ship["estimated_price_dzd"])

    base_product_total: Optional[float] = None
    if product_price_dzd is not None:
        base_product_total = float(product_price_dzd) * total_units
    elif mentioned_price_dzd is not None:
        base_product_total = mentioned_price_dzd

    cod_total_dzd: Optional[float] = None
    if base_product_total is not None:
        cod_total_dzd = round(base_product_total + (shipping_estimate_dzd or 0), 2)

    # 6. Completeness & Retour / Fake-Order Risk Scoring
    missing_fields: List[str] = []
    comp = 0.0
    if is_valid_mobile:
        comp += 0.35
    else:
        missing_fields.append("phone")
    if wilaya_obj:
        comp += 0.30
    else:
        missing_fields.append("wilaya")
    if commune_obj:
        comp += 0.15
    else:
        missing_fields.append("commune")
    if quantities or colors or sizes:
        comp += 0.10
    if customer_name or street_address:
        comp += 0.10
    if not customer_name:
        missing_fields.append("customer_name")
    completeness_score = round(min(1.0, comp), 2)

    risk_flags: List[str] = []
    risk_raw = 0.0
    if esc.needs_escalation:
        risk_flags.append("ESCALATION_DETECTED")
        risk_raw += 0.55
    if prof.is_profane:
        risk_flags.append("PROFANITY_DETECTED")
        risk_raw += 0.45
    if not phone:
        risk_flags.append("MISSING_PHONE")
        risk_raw += 0.35
    elif not is_valid_mobile:
        risk_flags.append("INVALID_OR_LANDLINE_PHONE")
        risk_raw += 0.25
    elif _is_fake_repeated_phone(phone):
        risk_flags.append("FAKE_REPEATED_DIGITS_PHONE")
        risk_raw += 0.55
    if not wilaya_obj:
        risk_flags.append("MISSING_WILAYA")
        risk_raw += 0.30
    if delivery_mode == "home" and not commune_obj:
        risk_flags.append("MISSING_COMMUNE_FOR_HOME_DELIVERY")
        risk_raw += 0.10
    if payment_method == "COD" and cod_total_dzd is not None and cod_total_dzd >= 30000 and (not commune_obj or not customer_name):
        risk_flags.append("HIGH_VALUE_COD_UNVERIFIED")
        risk_raw += 0.15
    if _RE_DZ_SCAM_PHISHING.search(text):
        risk_flags.append("SCAM_PHISHING_SIGNAL")
        risk_raw += 0.75

    risk_score = round(min(1.0, risk_raw), 2)
    risk_level: RiskLevel = "HIGH" if risk_score >= 0.50 else ("MEDIUM" if risk_score >= 0.25 else "LOW")

    ready_for_dispatch = bool(
        is_valid_mobile
        and wilaya_obj is not None
        and not esc.needs_escalation
        and not prof.is_profane
        and risk_level != "HIGH"
    )

    # 7. Ready-to-send Carrier Payloads (Yalidine, ZR Express, Maystro, Guepex)
    firstname, familyname = _split_name(customer_name)
    w_name_fr = wilaya_obj["name_fr"] if wilaya_obj else ""
    w_code = wilaya_obj["code"] if wilaya_obj else None
    c_name_fr = commune_obj["name_fr"] if commune_obj else ""
    addr_line = " - ".join(p for p in [street_address, c_name_fr, w_name_fr] if p)
    attrs_desc = " / ".join(p for p in [product_name, ", ".join(colors), ", ".join(sizes)] if p)
    prod_list = f"{total_units}x {attrs_desc}" if attrs_desc else f"{total_units}x article"
    price_val = int(round(cod_total_dzd)) if cod_total_dzd is not None else 0
    is_stopdesk = delivery_mode == "stop_desk"

    carrier_payloads: Dict[str, Dict[str, Any]] = {
        "yalidine": {
            "firstname": firstname,
            "familyname": familyname,
            "contact_phone": phone or "",
            "address": addr_line,
            "to_commune_name": c_name_fr,
            "to_wilaya_name": w_name_fr,
            "is_stopdesk": is_stopdesk,
            "freeshipping": False,
            "price": price_val,
            "product_list": prod_list,
        },
        "zr_express": {
            "Client": customer_name or "",
            "MobileA": phone or "",
            "Adresse": addr_line,
            "IDWilaya": w_code,
            "Commune": c_name_fr,
            "TypeLivraison": 1 if is_stopdesk else 0,
            "Total": price_val,
            "TProduit": prod_list,
        },
        "maystro": {
            "customer_name": customer_name or "",
            "customer_phone": phone or "",
            "destination_text": addr_line,
            "wilaya": w_code,
            "commune": c_name_fr,
            "delivery_type": 1 if is_stopdesk else 0,
            "total_price": price_val,
            "product_summary": prod_list,
        },
        "guepex": {
            "firstname": firstname,
            "familyname": familyname,
            "contact_phone": phone or "",
            "address": addr_line,
            "to_commune_name": c_name_fr,
            "to_wilaya_name": w_name_fr,
            "is_stopdesk": is_stopdesk,
            "price": price_val,
            "product_list": prod_list,
        },
    }

    return OrderPayload(
        raw_text=text,
        intent=intent_res.intent,
        customer_name=customer_name,
        phone=phone,
        phone_operator=phone_operator,
        whatsapp_url=whatsapp_url,
        is_valid_mobile=is_valid_mobile,
        wilaya=wilaya_obj,
        commune=commune_obj,
        street_address=street_address,
        delivery_mode=delivery_mode,
        delivery_mode_explicit=delivery_mode_explicit,
        carrier=carrier,
        payment_method=payment_method,
        quantities=quantities,
        total_units=total_units,
        colors=colors,
        sizes=sizes,
        mentioned_price_dzd=mentioned_price_dzd,
        shipping_estimate_dzd=shipping_estimate_dzd,
        cod_total_dzd=cod_total_dzd,
        completeness_score=completeness_score,
        missing_fields=missing_fields,
        ready_for_dispatch=ready_for_dispatch,
        risk_level=risk_level,
        risk_score=risk_score,
        risk_flags=risk_flags,
        carrier_payloads=carrier_payloads,
    )
