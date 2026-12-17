"""Algerian entity extraction (Wilayas, Payment Methods, Prices)."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from .quantities import (
    QuantityEntity,
    ProductAttributes,
    extract_quantities,
    extract_product_attributes,
)
from .communes import extract_communes
from .phonetic import darja_phonetic_key, darja_similarity


_DATA_DIR = Path(__file__).parent / 'data'
_wilayas: Optional[List[Dict[str, Any]]] = None

PaymentMethodType = Literal['BARIDIMOB', 'EDAHABIA', 'CCP', 'COD']
DeliveryCompanyType = Literal['YALIDINE', 'ZR_EXPRESS', 'MAYSTRO', 'PROCOLIS', 'EMS', 'KAZITOUR', 'GUEPEX']
DeliveryModeType = Literal['STOP_DESK', 'HOME_DELIVERY']


@dataclass
class WilayaEntity:
    code: int
    code_str: str
    name_ar: str
    name_fr: str
    matched_text: str
    commune: Optional[str] = None


@dataclass
class PaymentEntity:
    type: PaymentMethodType
    label: str
    matched_text: str


@dataclass
class DeliveryEntity:
    company: DeliveryCompanyType
    label: str
    matched_text: str


@dataclass
class DeliveryModeEntity:
    mode: DeliveryModeType
    label: str
    matched_text: str


TelecomOperator = Literal['MOBILIS', 'DJEZZY', 'OOREDOO', 'ALGERIE_TELECOM']


@dataclass
class PhoneEntity:
    raw: str
    normalized: str
    operator: Optional[TelecomOperator] = None
    operator_label: Optional[str] = None
    formatted: Optional[str] = None
    whatsapp_url: Optional[str] = None


@dataclass
class PriceEntity:
    raw: str
    amount: Optional[float]
    currency: str = 'DZD'


@dataclass
class EntitiesResult:
    wilayas: List[WilayaEntity] = field(default_factory=list)
    payments: List[PaymentEntity] = field(default_factory=list)
    prices: List[PriceEntity] = field(default_factory=list)
    deliveries: List[DeliveryEntity] = field(default_factory=list)
    delivery_mode: Optional[DeliveryModeEntity] = None
    phones: List[PhoneEntity] = field(default_factory=list)
    quantities: List[QuantityEntity] = field(default_factory=list)
    attributes: Optional[ProductAttributes] = None


def load_wilayas() -> List[Dict[str, Any]]:
    global _wilayas
    if _wilayas is not None:
        return _wilayas

    wilayas_path = _DATA_DIR / 'wilayas.json'
    with open(wilayas_path, 'r', encoding='utf-8') as f:
        _wilayas = json.load(f)
    return _wilayas


def get_wilayas() -> List[Dict[str, Any]]:
    """Return all 69 Algerian wilayas."""
    return load_wilayas()


def get_wilaya_by_code(code: int | str) -> Optional[Dict[str, Any]]:
    """Get wilaya details by numeric or string code."""
    wilayas = load_wilayas()
    num = int(code) if isinstance(code, str) else code
    for w in wilayas:
        if w['code'] == num:
            return w
    return None


_PAYMENT_PATTERNS = [
    (
        'BARIDIMOB',
        'BaridiMob (بريدي موب)',
        re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(baridimob|baridi\s*mob|بريدي\s*موب|بريديموب)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE),
    ),
    (
        'EDAHABIA',
        'Edahabia Card (البطاقة الذهبية)',
        re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(edahabia|dahabia|carte\s*edahabia|الذهبيه|الذهبية|بالذهبية|بالذهبيه|بطاقة\s*الذهبيه|بطاقه\s*الذهبيه|لاكارط\s*الذهبيه)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE),
    ),
    (
        'CCP',
        'CCP Postal Account (حساب بريدي)',
        re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(ccp|سي\s*سي\s*بي|حساب\s*بريدي|شيك\s*بريدي|virement\s*ccp)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE),
    ),
    (
        'COD',
        'Cash on Delivery (الدفع عند الاستلام)',
        re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(cod|cash\s*on\s*delivery|main\s*[aà]\s*main|الدفع\s*عند\s*الاستلام|كاش\s*عند\s*الاستلام|خلص\s*كي\s*تلحقك|كاش|يد\s*بيد)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE),
    ),
]

_DELIVERY_COMPANY_PATTERNS = [
    (
        'YALIDINE',
        'Yalidine Express (ياليدين)',
        re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(yalidine|yalidin|ياليدين)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE),
    ),
    (
        'ZR_EXPRESS',
        'ZR Express (زد ار اكسبرس)',
        re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(zr\s*express|zr|زد\s*ار\s*اكسبرس|زد\s*ار)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE),
    ),
    (
        'MAYSTRO',
        'Maystro Delivery (مايسترو)',
        re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(maystro\s*delivery|maystro|مايسترو)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE),
    ),
    (
        'PROCOLIS',
        'Procolis (بروكولي)',
        re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(procolis|pro\s*colis|بروكولي|بروكوليس)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE),
    ),
    (
        'EMS',
        'EMS Algérie Poste (البريد السريع)',
        re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(ems|ems\s*algerie|البريد\s*السريع)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE),
    ),
    (
        'KAZITOUR',
        'Kazitour Express (كازيتور)',
        re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(kazitour|kazi\s*tour|كازيتور)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE),
    ),
    (
        'GUEPEX',
        'Guepex Express (قيباكس)',
        re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(guepex|قيباكس)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE),
    ),
]

_DELIVERY_MODE_PATTERNS = [
    (
        'STOP_DESK',
        'Stop Desk (استلام من المكتب)',
        re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(stop\s*desk|stopdesk|سطوب\s*ديسك|ستوب\s*ديسك|المكتب|فالبيرو|في\s*البيرو|agence)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE),
    ),
    (
        'HOME_DELIVERY',
        'Home Delivery (توصيل للمنزل)',
        re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(a\s*domicile|[aà]\s*domicile|للدار|لباب\s*الدار|توصيل\s*للمنزل|توصيل\s*للدار|فالدار)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE),
    ),
]

_PHONE_PATTERN = re.compile(
    r'(?:^|\s|[^\w\u0600-\u06FF]|[،؛؟])((?:\+213|00213|0)\s*(?:[5-7](?:[\s.-]?\d){8}|(?:2[0-9]|3[0-9]|4[0-9])(?:[\s.-]?\d){6}))(?=$|\s|[^\w\u0600-\u06FF]|[،؛؟])'
)

_DARJA_MILLIONS_WORDS: Dict[str, float] = {
    'زوج': 2.0, 'تلات': 3.0, 'تلاتة': 3.0, 'ربع': 4.0, 'ربعة': 4.0,
    'خمس': 5.0, 'خمسة': 5.0, 'ست': 6.0, 'ستة': 6.0, 'سبع': 7.0,
    'سبعة': 7.0, 'تمن': 8.0, 'تمنية': 8.0, 'تسع': 9.0, 'تسعة': 9.0,
    'عشر': 10.0, 'عشرة': 10.0,
    'zouj': 2.0, 'zoudj': 2.0, 'tlata': 3.0, 'tleta': 3.0, 'rab3a': 4.0, 'reb3a': 4.0,
    'khamsa': 5.0, 'setta': 6.0, 'seb3a': 7.0, 'tmenya': 8.0, 'tes3a': 9.0, '3achra': 10.0,
}

_DARJA_THOUSANDS_WORDS: Dict[str, float] = {
    'مية': 100.0, 'ميتين': 200.0, 'تلمية': 300.0, 'تلتمية': 300.0, 'تلاتمية': 300.0,
    'ربعمية': 400.0, 'خمسمية': 500.0, 'ستمية': 600.0, 'سبعمية': 700.0, 'تمنمية': 800.0,
    'تسعمية': 900.0, 'عشرين': 20.0, 'تلاتين': 30.0, 'ربعين': 40.0, 'خمسين': 50.0,
    'ستين': 60.0, 'سبعين': 70.0, 'تمانين': 80.0, 'تسعين': 90.0,
    'mya': 100.0, 'myat': 100.0, 'mitin': 200.0, 'mitayn': 200.0, 'teltmya': 300.0,
    'rab3mya': 400.0, 'khamsmya': 500.0, 'settmya': 600.0, 'seb3mya': 700.0,
    'tmenmya': 800.0, 'tes3mya': 900.0, '3echrin': 20.0, 'tlatin': 30.0, 'rab3in': 40.0,
    'khamsin': 50.0, 'settin': 60.0, 'seb3in': 70.0, 'tmanin': 80.0, 'tes3in': 90.0,
}

_MILLIONS_MATCH_WORDS = r'زوج|تلات|تلاتة|ربع|ربعة|خمس|خمسة|ست|ستة|سبع|سبعة|تمن|تمنية|تسع|تسعة|عشر|عشرة|zouj|zoudj|tlata|tleta|rab3a|reb3a|khamsa|setta|seb3a|tmenya|tes3a|3achra'
_THOUSANDS_MATCH_WORDS = r'مية|ميتين|تلمية|تلتمية|تلاتمية|ربعمية|خمسمية|ستمية|سبعمية|تمنمية|تسعمية|عشرين|تلاتين|ربعين|خمسين|ستين|سبعين|تمانين|تسعين|mya|myat|mitin|mitayn|teltmya|rab3mya|khamsmya|settmya|seb3mya|tmenmya|tes3mya|3echrin|tlatin|rab3in|khamsin|settin|seb3in|tmanin|tes3in'

_COMPOUND_PRICE_PATTERN = re.compile(
    rf'(?:^|\s|[^\w\u0600-\u06FF])'
    rf'(\d+(?:[.,]\d+)?|{_MILLIONS_MATCH_WORDS})?\s*(?:ملاين|ملايين|مليون|mlyon|melyon|melyoun|mlayen|mlayin|mlayoun)'
    rf'\s*(?:و|\+|et|w)\s*'
    rf'(\d+(?:[.,]\d+)?|{_THOUSANDS_MATCH_WORDS})?\s*(?:الف|ألف|alf)'
    rf'(?=$|\s|[^\w\u0600-\u06FF])',
    re.IGNORECASE,
)

_PRICE_DORO_NUMERIC_PATTERN = re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(\d+(?:[.,]\d+)?)\s*(?:دورو|doro|doros)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE)
_PRICE_NUMERIC_PATTERN = re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(\d+(?:[.,]\d+)?)\s*(da|dzd|دج|دينار|الف|ألف|alf)(?:\s+(da|dzd|دج|دينار))?(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE)
_COMPOUND_MILLIARD_PATTERN = re.compile(
    rf'(?:^|\s|[^\w\u0600-\u06FF])'
    rf'(\d+(?:[.,]\d+)?|{_MILLIONS_MATCH_WORDS})?\s*(?:ملاير|مليار|melyar|mlyar|mlayer|milliard|milliards)'
    rf'\s*(?:و|\+|et|w)\s*'
    rf'(\d+(?:[.,]\d+)?|{_THOUSANDS_MATCH_WORDS}|{_MILLIONS_MATCH_WORDS})?\s*(?:ملاين|ملايين|مليون|mlyon|melyon|melyoun|mlayen|mlayin)'
    rf'(?=$|\s|[^\w\u0600-\u06FF])',
    re.IGNORECASE,
)
_DYNAMIC_MILLIARDS_PATTERN = re.compile(
    rf'(?:^|\s|[^\w\u0600-\u06FF])(\d+(?:[.,]\d+)?|{_MILLIONS_MATCH_WORDS})?\s*(?:ملاير|مليار|melyar|mlyar|mlayer|milliard|milliards)(?:\s*(?:و\s*|\+\s*|et\s+|w\s+)(نص|نصف|noss?|demi|ربع|rbo3|quart))?(?=$|\s|[^\w\u0600-\u06FF])',
    re.IGNORECASE,
)
_DYNAMIC_MILLIONS_PATTERN = re.compile(
    rf'(?:^|\s|[^\w\u0600-\u06FF])(\d+(?:[.,]\d+)?|{_MILLIONS_MATCH_WORDS})?\s*(?:ملاين|ملايين|مليون|mlyon|melyon|melyoun|mlayen|mlayin|mlayoun)(?:\s*(?:و\s*|\+\s*|et\s+|w\s+)(نص|نصف|noss?|demi|ربع|rbo3|quart))?(?=$|\s|[^\w\u0600-\u06FF])',
    re.IGNORECASE,
)
_HALF_UNIT_PATTERN = re.compile(
    r'(?:^|\s|[^\w\u0600-\u06FF])(?:نص|نصف|noss?|demi)\s*(مليون|مليار|mlyon|melyon|melyoun|melyar|mlyar|milliard)(?=$|\s|[^\w\u0600-\u06FF])',
    re.IGNORECASE,
)
_DARJA_AMOUNTS = [
    (re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(عشرين\s*دورو|20\s*doro)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE), 100.0),
    (re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(مية\s*دورو|100\s*doro)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE), 500.0),
    (re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(ميتين\s*دورو|200\s*doro)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE), 1000.0),
    (re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(خمسمية\s*دورو|500\s*doro)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE), 2500.0),
    (re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(ألف\s*دورو|الف\s*دورو|1000\s*doro)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE), 5000.0),
    (re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(مية\s*الف|100\s*الف|mya|myat\s*alf)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE), 1000.0),
    (re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(ميتين\s*الف|200\s*الف|mitin\s*alf)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE), 2000.0),
    (re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(خمسمية\s*الف|500\s*الف|khams\s*mya|500\s*alf)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE), 5000.0),
    (re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(مليون|mlyon|melyon|melyoun|1\s*mlyon)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE), 10000.0),
    (re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(زوج\s*ملاين|زوج\s*ملايين|zoudj\s*mlayen|zouj\s*mlayen)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE), 20000.0),
    (re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(خمس\s*ملاين|khams\s*mlayen)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE), 50000.0),
    (re.compile(r'(?:^|\s|[^\w\u0600-\u06FF])(عشر\s*ملاين|3achr\s*mlayen)(?=$|\s|[^\w\u0600-\u06FF])', re.IGNORECASE), 100000.0),
]


def _norm_geo_text(s: str) -> str:
    """Normalize Arabic alef/ta-marbuta/alef-maqsura and 'لل' preposition for wilaya matching."""
    t = re.sub(r'[أإآ]', 'ا', s.lower()).replace('ة', 'ه').replace('ى', 'ي')
    return re.sub(r'(^|\s)لل([\u0621-\u064A])', r'\1ل ال\2', t)


def _mask_commune_span(text: str, phrase: str) -> str:
    parts = [re.escape(p) for p in phrase.split() if p]
    if not parts:
        return text
    pat = re.compile(r"[\s\-']+".join(parts), re.IGNORECASE)
    return pat.sub(" ", text)


_ADJECTIVE_GEO_HOMOGRAPHS = frozenset({'جميله', 'سعيده', 'البيضاء', 'العاليه', 'العزيزيه'})
_WILAYA_CODE_REGEX = re.compile(
    r'(?<![a-zA-Z0-9\u0600-\u06FF])(?:'
    r'(?:wilaya|(?:ال)?ولاي[ةه])\s*(?:(?:رقم|n°|no\.?|num[eé]ro|code|#)\s*)?([0-6]?[0-9])'
    r'|w([0-6]?[0-9])'
    r'|l\s+([0-6]?[0-9])(?!\s*(?:alf|الف|ألف|da|dzd|دج|دينار|doro|doros|دورو|سنتيم|centimes?|mlyon|melyon|melyoun|mlayen|مليون|ملاين|مليار|hba|hbat|7ba|7bat|حبة|حبات|شكارة|شكاير|باكية|كرطونة|سنة|عام|يوم|ساعة|kg|كغ|%))'
    r')(?![a-zA-Z0-9\u0600-\u06FF])',
    re.IGNORECASE,
)
_GEO_CUE_BEFORE = re.compile(
    r'(?:ولاية|ولايه|بلدية|بلديه|دائرة|دائره|مدينة|مدينه|في|من|إلى|الى|نحو|توصيل|لتوصيل|التوصيل|ليفريزون|طريق|حي|سكان)\s+$'
)


def _matches_geo_term(target_text: str, target_term: str) -> bool:
    escaped = re.escape(target_term)
    if re.search(r'[a-zA-Z]', target_term):
        prefix = r"(?:l['']?)?" if len(target_term) >= 5 else ""
        pat = re.compile(rf'(?<![a-zA-Z0-9]){prefix}{escaped}(?![a-zA-Z0-9])', re.IGNORECASE)
        return bool(pat.search(target_text))

    pat = re.compile(
        rf'(?<![\u0600-\u06FFa-zA-Z0-9])(وال|بال|فال|لل|و|ف|ب|ل)?{escaped}(?![\u0600-\u06FFa-zA-Z0-9])',
        re.IGNORECASE,
    )
    for m in pat.finditer(target_text):
        clitic = m.group(1) or ''
        norm_term = _norm_geo_text(target_term)
        if norm_term in _ADJECTIVE_GEO_HOMOGRAPHS and _norm_geo_text(target_text).strip() != norm_term:
            if clitic in ('ل', 'لل', 'ف', 'فال'):
                return True
            before = _norm_geo_text(target_text[:m.start()])
            if _GEO_CUE_BEFORE.search(before):
                return True
            continue
        return True
    return False


def _extract_wilayas(text: str, wilayas: List[Dict[str, Any]]) -> List[WilayaEntity]:
    results: List[WilayaEntity] = []
    added_codes: set[int] = set()
    commune_matches = extract_communes(text)

    # Mask multi-word matched communes (e.g., 'Bab El Oued') so nested wilaya names
    # like 'El Oued' (39) are not falsely matched before/alongside 'Alger' (16).
    wilaya_scan_raw = text
    for cm in commune_matches:
        span_src = cm.matched_text or cm.name_fr or cm.name_ar
        if len(span_src.split()) >= 2:
            wilaya_scan_raw = _mask_commune_span(wilaya_scan_raw, span_src)
            if cm.name_fr and cm.name_fr.lower() != span_src.lower():
                wilaya_scan_raw = _mask_commune_span(wilaya_scan_raw, cm.name_fr)
            if cm.name_ar and cm.name_ar != span_src:
                wilaya_scan_raw = _mask_commune_span(wilaya_scan_raw, cm.name_ar)

    lower_text = wilaya_scan_raw.lower()
    norm_text = _norm_geo_text(wilaya_scan_raw)

    # 1. Direct code patterns like "wilaya 16", "w16", "l 16" (never bare Arabizi conjunction "w 50 alf")
    for code_match in _WILAYA_CODE_REGEX.finditer(text):
        code_grp = code_match.group(1) or code_match.group(2) or code_match.group(3)
        if not code_grp:
            continue
        num = int(code_grp)
        if 1 <= num <= 69 and num not in added_codes:
            w = next((item for item in wilayas if item['code'] == num), None)
            if w:
                added_codes.add(num)
                results.append(WilayaEntity(
                    code=w['code'],
                    code_str=w['code_str'],
                    name_ar=w['name_ar'],
                    name_fr=w['name_fr'],
                    matched_text=code_match.group(0),
                ))

    # 2. Name & Aliases matching (on multi-word-commune-masked text with strict word/clitic boundaries)
    for w in wilayas:
        if w['code'] in added_codes:
            continue

        candidates = [w['name_ar'], w['name_fr']] + w.get('aliases', [])
        for cand in candidates:
            if not cand or len(cand) < 2:
                continue
            cand_lower = cand.lower()
            cand_norm = _norm_geo_text(cand)
            if cand_lower not in lower_text and cand_norm not in norm_text:
                continue
            matched_cand = (
                (cand_lower in lower_text and _matches_geo_term(lower_text, cand_lower))
                or (cand_norm in norm_text and _matches_geo_term(norm_text, cand_norm))
            )
            if matched_cand:
                added_codes.add(w['code'])
                all_sample = w.get('communes_sample', []) + w.get('communes_fr_sample', [])
                matched_com = next((c for c in all_sample if c.lower() == cand_lower), None)
                results.append(WilayaEntity(
                    code=w['code'],
                    code_str=w['code_str'],
                    name_ar=w['name_ar'],
                    name_fr=w['name_fr'],
                    matched_text=cand,
                    commune=matched_com,
                ))
                break

    # 3. Longest-first 1,541-commune extraction (prevents nested false positives)
    matched_norms = [_norm_geo_text(cm.matched_text or cm.name_fr or cm.name_ar) for cm in commune_matches]
    for cm in commune_matches:
        display_commune = cm.name_ar if cm.matched_on == "name_ar" else (cm.name_fr or cm.name_ar)
        if cm.wilaya_code in added_codes:
            existing = next((r for r in results if r.code == cm.wilaya_code and not r.commune), None)
            if existing is not None:
                existing.commune = display_commune
            continue
        w = next((item for item in wilayas if item['code'] == cm.wilaya_code), None)
        if w:
            added_codes.add(w['code'])
            results.append(WilayaEntity(
                code=w['code'],
                code_str=w['code_str'],
                name_ar=w['name_ar'],
                name_fr=w['name_fr'],
                matched_text=cm.matched_text or display_commune,
                commune=display_commune,
            ))

    # 4. Curated sample commune aliases fallback (including shared names across wilayas like 'عين الترك')
    raw_lower = text.lower()
    raw_norm = _norm_geo_text(text)
    for w in wilayas:
        if w['code'] in added_codes:
            continue

        communes = w.get('communes_sample', []) + w.get('communes_fr_sample', [])
        for com in communes:
            if not com or len(com) < 3:
                continue
            com_lower = com.lower()
            com_norm = _norm_geo_text(com)
            # Do not match a proper sub-phrase of an already matched multi-word commune (e.g., 'El Oued' in 'Bab El Oued')
            if any(com_norm != mn and com_norm in mn for mn in matched_norms):
                continue
            if com_lower not in raw_lower and com_norm not in raw_norm:
                continue
            matched = (
                (com_lower in raw_lower and _matches_geo_term(raw_lower, com_lower))
                or (com_norm in raw_norm and _matches_geo_term(raw_norm, com_norm))
            )

            if matched:
                added_codes.add(w['code'])
                results.append(WilayaEntity(
                    code=w['code'],
                    code_str=w['code_str'],
                    name_ar=w['name_ar'],
                    name_fr=w['name_fr'],
                    matched_text=com,
                    commune=com,
                ))
                break

    # 5. DarjaPhonex fuzzy fallback for noisy Latin/Arabizi city or commune typos (e.g. 'babl ouad')
    if not results:
        toks = [t for t in re.findall(r"[a-zA-Z\u0600-\u06FF']+", text) if len(t) >= 2]
        skip_toks = {
            'livraison', 'tawsil', 'commande', 'produit', 'service', 'bonjour', 'salam', 'khouya', 'merci',
            'wilaya', 'algerie', 'melyon', 'mlyon', 'mlayen', 'melyar', 'milliard', 'doro',
            'توصيل', 'مليون', 'مليار', 'ملاين', 'ملاير', 'ملايين', 'دورو', 'دينار', 'سنتيم',
            'سلام', 'مرحبا', 'خويا', 'شكرا', 'شقة', 'فيلا', 'سكن',
        }
        cands: List[str] = []
        for i in range(len(toks)):
            if re.search(r'[a-zA-Z]', toks[i]) and toks[i].lower() not in skip_toks and len(toks[i]) >= 5:
                cands.append(toks[i])
            if i + 1 < len(toks):
                bi = f"{toks[i]} {toks[i + 1]}"
                if re.search(r'[a-zA-Z]', bi) and toks[i].lower() not in skip_toks and len(bi) >= 7:
                    cands.append(bi)
            if i + 2 < len(toks):
                tri = f"{toks[i]} {toks[i + 1]} {toks[i + 2]}"
                if re.search(r'[a-zA-Z]', tri) and toks[i].lower() not in skip_toks and len(tri) >= 9:
                    cands.append(tri)

        best_hit: Optional[tuple[float, Dict[str, Any], Optional[str], str]] = None
        for cand_str in cands:
            c_key = darja_phonetic_key(cand_str, join_tokens=True, strip_articles=True)
            if not c_key or len(c_key) < 3:
                continue
            min_sim = 0.76 if ' ' in cand_str else 0.88
            for w in wilayas:
                for nm in [w['name_fr']] + list(w.get('aliases', [])):
                    if not nm or not re.search(r'[a-zA-Z]', nm) or len(nm) < 5:
                        continue
                    nk = darja_phonetic_key(nm, join_tokens=True, strip_articles=True)
                    if not nk or nk[0] != c_key[0] or abs(len(nk) - len(c_key)) > 2:
                        continue
                    sim = darja_similarity(cand_str, nm)
                    if sim >= min_sim and (best_hit is None or sim > best_hit[0]):
                        best_hit = (sim, w, None, cand_str)
                for com in w.get('communes_fr_sample', []):
                    if not com or len(com) < 5:
                        continue
                    ck = darja_phonetic_key(com, join_tokens=True, strip_articles=True)
                    if not ck or ck[0] != c_key[0] or abs(len(ck) - len(c_key)) > 2:
                        continue
                    sim = darja_similarity(cand_str, com)
                    if sim >= min_sim and (best_hit is None or sim > best_hit[0]):
                        best_hit = (sim, w, com, cand_str)
        if best_hit is not None:
            _, w, com, matched_txt = best_hit
            results.append(WilayaEntity(
                code=w['code'],
                code_str=w['code_str'],
                name_ar=w['name_ar'],
                name_fr=w['name_fr'],
                matched_text=matched_txt,
                commune=com,
            ))

    return results


def _extract_payments(text: str) -> List[PaymentEntity]:
    results: List[PaymentEntity] = []
    added_types: set[str] = set()

    for p_type, label, pattern in _PAYMENT_PATTERNS:
        match = pattern.search(text)
        if match and p_type not in added_types:
            added_types.add(p_type)
            results.append(PaymentEntity(
                type=p_type,  # type: ignore[arg-type]
                label=label,
                matched_text=match.group(0),
            ))

    return results


def _extract_prices(text: str) -> List[PriceEntity]:
    results: List[PriceEntity] = []
    masked_text = text

    # 1. Match compound prices first (e.g. "زوج ملاين و خمسمية الف", "3 mlayen w 500 alf", "مليون وميتين الف")
    for match in _COMPOUND_PRICE_PATTERN.finditer(text):
        raw_m = match.group(1)
        raw_k = match.group(2)
        raw_full = match.group(0).strip()

        if not raw_m:
            millions_val = 1.0
        else:
            m_key = raw_m.lower()
            if m_key in _DARJA_MILLIONS_WORDS:
                millions_val = _DARJA_MILLIONS_WORDS[m_key]
            else:
                try:
                    millions_val = float(m_key.replace(',', '.'))
                except ValueError:
                    millions_val = 1.0

        if not raw_k:
            thousands_val = 1.0
        else:
            k_key = raw_k.lower()
            if k_key in _DARJA_THOUSANDS_WORDS:
                thousands_val = _DARJA_THOUSANDS_WORDS[k_key]
            else:
                try:
                    thousands_val = float(k_key.replace(',', '.'))
                except ValueError:
                    thousands_val = 0.0

        total_dzd = (millions_val * 10000.0) + (thousands_val * 10.0)
        results.append(PriceEntity(
            raw=raw_full,
            amount=total_dzd,
            currency='DZD',
        ))

        start, end = match.start(), match.end()
        masked_text = masked_text[:start] + (' ' * (end - start)) + masked_text[end:]

    # 1b. Match compound milliards + millions (e.g. "2 مليار و 500 مليون" = 25,000,000 DZD)
    for match in _COMPOUND_MILLIARD_PATTERN.finditer(masked_text):
        raw_b = match.group(1)
        raw_m = match.group(2)
        if not raw_b:
            b_val = 1.0
        else:
            bk = raw_b.lower()
            b_val = _DARJA_MILLIONS_WORDS.get(bk, float(bk.replace(',', '.')) if bk.replace(',', '.').replace('.', '', 1).isdigit() else 1.0)
        if not raw_m:
            m_val = 0.0
        else:
            mk = raw_m.lower()
            m_val = _DARJA_THOUSANDS_WORDS.get(mk, _DARJA_MILLIONS_WORDS.get(mk, float(mk.replace(',', '.')) if mk.replace(',', '.').replace('.', '', 1).isdigit() else 0.0))
        total_dzd = (b_val * 10_000_000.0) + (m_val * 10_000.0)
        results.append(PriceEntity(raw=match.group(0).strip(), amount=total_dzd, currency='DZD'))
        start, end = match.start(), match.end()
        masked_text = masked_text[:start] + (' ' * (end - start)) + masked_text[end:]

    def _parse_frac_suffix(frac: Optional[str]) -> float:
        if not frac:
            return 0.0
        fl = frac.lower()
        if fl in ('نص', 'نصف', 'nos', 'noss', 'demi'):
            return 0.5
        if fl in ('ربع', 'rbo3', 'quart'):
            return 0.25
        return 0.0

    # 1b2. Half-million / half-milliard colloquial phrases ("نص مليون" = 5,000 DZD, "نص مليار" = 5,000,000 DZD)
    for match in _HALF_UNIT_PATTERN.finditer(masked_text):
        u = match.group(1).lower()
        amt = 5_000_000.0 if any(k in u for k in ('مليار', 'melyar', 'mlyar', 'milliard')) else 5_000.0
        results.append(PriceEntity(raw=match.group(0).strip(), amount=amt, currency='DZD'))
        start, end = match.start(), match.end()
        masked_text = masked_text[:start] + (' ' * (end - start)) + masked_text[end:]

    # 1c. Match dynamic colloquial milliards (e.g. "2.1 مليار" = 21M DZD, "2 ملاير ونص" = 25M DZD)
    for match in _DYNAMIC_MILLIARDS_PATTERN.finditer(masked_text):
        raw_b = match.group(1)
        if not raw_b:
            b_val = 1.0
        else:
            bk = raw_b.lower()
            b_val = _DARJA_MILLIONS_WORDS.get(bk, float(bk.replace(',', '.')) if bk.replace(',', '.').replace('.', '', 1).isdigit() else 1.0)
        b_val += _parse_frac_suffix(match.group(2))
        results.append(PriceEntity(raw=match.group(0).strip(), amount=b_val * 10_000_000.0, currency='DZD'))
        start, end = match.start(), match.end()
        masked_text = masked_text[:start] + (' ' * (end - start)) + masked_text[end:]

    # 2. Match standard numbers with currency on masked_text
    for match in _PRICE_NUMERIC_PATTERN.finditer(masked_text):
        raw_val = match.group(1).replace(',', '.')
        unit = match.group(2).lower()
        val = float(raw_val)
        if unit in ('الف', 'ألف', 'alf'):
            # If followed by explicit dinar unit ("150 الف دج"), multiply by 1000; otherwise Algerian centimes ("150 الف" = 1500 DZD)
            val = val * (1000.0 if match.group(3) else 10.0)
        results.append(PriceEntity(
            raw=match.group(0).strip(),
            amount=val,
            currency='DZD',
        ))
        start, end = match.start(), match.end()
        masked_text = masked_text[:start] + (' ' * (end - start)) + masked_text[end:]

    # 2b. Match numeric doro prices (1 doro = 5 DZD) on masked_text
    for match in _PRICE_DORO_NUMERIC_PATTERN.finditer(masked_text):
        raw_val = match.group(1).replace(',', '.')
        val = float(raw_val) * 5.0
        results.append(PriceEntity(
            raw=match.group(0).strip(),
            amount=val,
            currency='DZD',
        ))
        start, end = match.start(), match.end()
        masked_text = masked_text[:start] + (' ' * (end - start)) + masked_text[end:]

    # 3. Match dynamic colloquial millions (e.g. "3 ملاين ونص" = 35,000 DZD, "مليون ونص" = 15,000 DZD)
    for match in _DYNAMIC_MILLIONS_PATTERN.finditer(masked_text):
        raw_m = match.group(1)
        if not raw_m:
            m_val = 1.0
        else:
            mk = raw_m.lower()
            m_val = _DARJA_MILLIONS_WORDS.get(mk, float(mk.replace(',', '.')) if mk.replace(',', '.').replace('.', '', 1).isdigit() else 1.0)
        m_val += _parse_frac_suffix(match.group(2))
        val = m_val * 10000.0
        results.append(PriceEntity(
            raw=match.group(0).strip(),
            amount=val,
            currency='DZD',
        ))
        start, end = match.start(), match.end()
        masked_text = masked_text[:start] + (' ' * (end - start)) + masked_text[end:]

    # 4. Match Darja fixed colloquial amounts on masked_text
    for pattern, val in _DARJA_AMOUNTS:
        match = pattern.search(masked_text)
        if match:
            results.append(PriceEntity(
                raw=match.group(0).strip(),
                amount=val,
                currency='DZD',
            ))
            start, end = match.start(), match.end()
            masked_text = masked_text[:start] + (' ' * (end - start)) + masked_text[end:]

    return results


def _extract_deliveries(text: str) -> List[DeliveryEntity]:
    results: List[DeliveryEntity] = []
    added: set[str] = set()

    for d_comp, label, pattern in _DELIVERY_COMPANY_PATTERNS:
        match = pattern.search(text)
        if match and d_comp not in added:
            added.add(d_comp)
            results.append(DeliveryEntity(
                company=d_comp,  # type: ignore[arg-type]
                label=label,
                matched_text=match.group(0).strip(),
            ))

    return results


def _extract_delivery_mode(text: str) -> Optional[DeliveryModeEntity]:
    for d_mode, label, pattern in _DELIVERY_MODE_PATTERNS:
        match = pattern.search(text)
        if match:
            return DeliveryModeEntity(
                mode=d_mode,  # type: ignore[arg-type]
                label=label,
                matched_text=match.group(0).strip(),
            )
    return None


def _detect_telecom_operator(phone: str) -> tuple[Optional[TelecomOperator], Optional[str]]:
    """Detect Algerian telecom operator from normalized phone number."""
    if not phone or len(phone) < 3:
        return None, None
    prefix = phone[:2]
    if prefix == '06':
        return 'MOBILIS', 'Mobilis (موبيليس)'
    elif prefix == '07':
        return 'DJEZZY', 'Djezzy (جيزي)'
    elif prefix == '05':
        return 'OOREDOO', 'Ooredoo (أوريدو)'
    elif prefix in ('02', '03', '04'):
        return 'ALGERIE_TELECOM', 'Algérie Télécom (اتصالات الجزائر)'
    return None, None


def _format_algerian_phone(phone: str) -> tuple[Optional[str], Optional[str]]:
    """Format Algerian phone into readable format (+213 661 23 45 67) and WhatsApp URL."""
    if not phone:
        return None, None
    if len(phone) == 10 and phone.startswith(('05', '06', '07')):
        formatted = f"+213 {phone[1:4]} {phone[4:6]} {phone[6:8]} {phone[8:10]}"
        whatsapp_url = f"https://wa.me/213{phone[1:]}"
        return formatted, whatsapp_url
    elif len(phone) == 9 and phone.startswith(('02', '03', '04')):
        formatted = f"+213 {phone[1:3]} {phone[3:5]} {phone[5:7]} {phone[7:9]}"
        return formatted, None
    return None, None


def _extract_phones(text: str) -> List[PhoneEntity]:
    results: List[PhoneEntity] = []
    added_nums: set[str] = set()

    for match in _PHONE_PATTERN.finditer(text):
        raw_val = match.group(1).strip()
        cleaned = re.sub(r'[\s.-]', '', raw_val)
        if cleaned.startswith('00213'):
            cleaned = '0' + cleaned[5:]
        elif cleaned.startswith('+213'):
            cleaned = '0' + cleaned[4:]

        if cleaned not in added_nums:
            added_nums.add(cleaned)
            op, op_label = _detect_telecom_operator(cleaned)
            formatted, wa_url = _format_algerian_phone(cleaned)
            results.append(PhoneEntity(
                raw=raw_val,
                normalized=cleaned,
                operator=op,
                operator_label=op_label,
                formatted=formatted,
                whatsapp_url=wa_url,
            ))

    return results


def extract_entities(text: str) -> EntitiesResult:
    """Extract Algerian Wilayas, Payments, Prices, Logistics, Phones, Quantities, and Attributes."""
    if not text:
        return EntitiesResult()

    wilayas = load_wilayas()
    return EntitiesResult(
        wilayas=_extract_wilayas(text, wilayas),
        payments=_extract_payments(text),
        prices=_extract_prices(text),
        deliveries=_extract_deliveries(text),
        delivery_mode=_extract_delivery_mode(text),
        phones=_extract_phones(text),
        quantities=extract_quantities(text),
        attributes=extract_product_attributes(text),
    )
