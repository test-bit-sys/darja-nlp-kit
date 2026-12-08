"""Structured Algerian Named Entity Recognition (NER) & PII Redaction Engine.

Extracts 10 Algerian entity types with character offsets:
  - PERSON: Bilingual Algerian given names & surnames (Dzirinames + DZNS + Darja titles)
  - LOCATION: 69 wilayas & 1,541 communes (exact + DarjaPhonex fuzzy fallback)
  - ORGANIZATION: Algerian public agencies, banks, telecoms, utilities, delivery carriers, clubs
  - VEHICLE_PLATE: Algerian license plates (matricules NNNNN-YY(Y)-WW) with year & wilaya metadata
  - REAL_ESTATE: Property typologies (F1..F6, villa, terrain, AADL/LPA), surface, floor, deeds
  - LAW_ARTICLE: Algerian legal codes, articles, decrees & Journal Officiel references
  - POSTAL_ACCOUNT: Algérie Poste CCP, 20-digit BaridiMob RIP (00799999...), RIB, NIN/NIF/RC
  - PHONE: Algerian mobile (Mobilis/Djezzy/Ooredoo) & landline numbers
  - PRICE_DZD: Colloquial & formal Dinar amounts (da, alf, mlyon, melyar, doro, centimes)
  - QUANTITY: Units, dimensions, weights, colors and sizes
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Sequence, Set, Tuple

from .entities import extract_entities, load_wilayas
from .society import compute_ccp_key, compute_rip_key

_DATA_DIR = Path(__file__).parent / 'data'

NerLabel = Literal[
    'PERSON',
    'LOCATION',
    'ORGANIZATION',
    'VEHICLE_PLATE',
    'REAL_ESTATE',
    'LAW_ARTICLE',
    'POSTAL_ACCOUNT',
    'PHONE',
    'PRICE_DZD',
    'QUANTITY',
]

_LABEL_PRIORITY: Dict[str, int] = {
    'POSTAL_ACCOUNT': 10,
    'VEHICLE_PLATE': 9,
    'LAW_ARTICLE': 8,
    'PHONE': 7,
    'PRICE_DZD': 6,
    'REAL_ESTATE': 5,
    'ORGANIZATION': 4,
    'LOCATION': 3,
    'PERSON': 2,
    'QUANTITY': 1,
}

_PLATE_CATEGORY_MAP: Dict[str, str] = {
    '1': 'Passenger Car (Tourisme)',
    '2': 'Heavy Truck (Camion)',
    '3': 'Utility Van (Camionnette)',
    '4': 'Bus / Coach',
    '5': 'Agricultural Tractor',
    '6': 'Trailer (Remorque)',
    '7': 'Special Vehicle',
    '8': 'Semi-Trailer',
    '9': 'Motorcycle',
}

_AR_NAME_PREF_FORMAL: Set[str] = {
    'السيد', 'السيدة', 'الانسة', 'الآنسة', 'الاستاذ', 'الأستاذ', 'الاستاذة', 'الأستاذة',
    'الدكتور', 'الدكتورة', 'المهندس', 'المهندسة', 'الشيخ', 'الحاج', 'الحاجة', 'العم',
    'المدعو', 'المدعوة', 'المرحوم', 'المرحومة',
}
_AR_NAME_PREF_INFORMAL: Set[str] = {'خويا', 'اختي', 'أختي', 'سي', 'عمي', 'خالي', 'شيف'}
_LAT_NAME_PREF_FORMAL: Set[str] = {'m.', 'mr', 'mr.', 'mme', 'mlle', 'dr', 'dr.', 'pr', 'pr.', 'me', 'maitre', 'cheikh', 'hadj'}
_LAT_NAME_PREF_INFORMAL: Set[str] = {'si', 'khouya', 'khoya', 'khti', 'ammi', '3ami'}
_NAME_PARTICLES_AR: Set[str] = {'بن', 'بنت', 'ولد', 'ابو', 'أبو', 'ايت', 'آيت', 'بني'}
_NAME_PARTICLES_LAT: Set[str] = {'ben', 'bel', 'bou', 'ait', 'ouled', 'ould', 'el', 'al'}
_AR_PREPOSITIONS = ('و', 'ل', 'ب', 'ف', 'ك')

_RE_TOKEN = re.compile(r"[a-zA-Z0-9\u0600-\u06FFÀ-ÿ'.-]+")
_RE_TASHKEEL = re.compile(r'[\u064B-\u065F\u0670\u0640]')
_RE_PLATE = re.compile(r'(?:^|[^\d\w])(\d{4,6})\s*[-/\s]\s*(\d{2,3})\s*[-/\s]\s*(0[1-9]|[1-5][0-9]|6[0-9])(?=$|[^\d\w])')
_RE_ISO_DATE = re.compile(r'^(?:19|20)\d{2}[-/](?:0[1-9]|1[0-2])[-/](?:0[1-9]|[12]\d|3[01])$')

_RE_RIP = re.compile(r'(?:^|[^\d])(00799999\d{12})(?=$|[^\d])')
_RE_CCP = re.compile(
    r'(?:^|[^\w\u0600-\u06FF]|[،؛؟])(?:'
    r'(?:ccp|سي\s*سي\s*بي|حساب\s*بريدي)\s*[:#-]?\s*(\d{5,10})(?:\s*(?:cl[eé]|مفتاح|/|-)\s*(\d{2}))?'
    r'|(\d{6,9})\s*(?:cl[eé]|مفتاح)\s*(\d{2})'
    r')(?=$|[^\w\u0600-\u06FF]|[،؛؟])',
    re.IGNORECASE,
)
_RE_ADMIN_ID = re.compile(
    r'(?:^|[^\w\u0600-\u06FF]|[،؛؟])(RIB|NIN|NIF|NIS|RC)\s*[:#-]?\s*([A-Z0-9][A-Z0-9\s-]{6,22}[A-Z0-9])(?=$|[^\w\u0600-\u06FF]|[،؛؟])',
    re.IGNORECASE,
)

_RE_LAW_ARTICLE = re.compile(
    r'(?:^|[^\w\u0600-\u06FF]|[،؛؟])(?:'
    r'المادة\s+\d+(?:\s*(?:مكرر|مكرر\s*\d+|bis|ter))?(?:\s+من\s+(?:قانون\s+(?:ال[\u0600-\u06FF]+|[\u0600-\u06FF]+)(?:\s+ال[\u0600-\u06FF]+)?|القانون\s+ال[\u0600-\u06FF]+|الدستور))?'
    r'|(?:Article|Art\.?)\s+\d+(?:\s*(?:bis|ter|quater))?(?:\s+(?:du|de\s+la)\s+(?:Code\s+[A-Za-zÀ-ÿ-]+(?:\s+[A-Za-zÀ-ÿ-]+)?|Loi\s+[\w-]+))?'
    r'|(?:المرسوم\s+(?:التنفيذي|الرئاسي)|الأمر|القانون)\s+رقم\s*\d{2,4}[-/]\d{1,4}'
    r'|قانون\s+(?:الأسرة|العقوبات|المالية|العمل|المرور|الإجراءات\s+(?:المدنية|الجزائية)|الصفقات\s+العمومية)'
    r'|القانون\s+(?:المدني|التجاري|الإداري|الأساسي)'
    r'|Code\s+(?:de\s+la\s+Famille|P[eé]nal|Civil|du\s+Travail|de\s+Commerce)'
    r'|الجريدة\s+الرسمية|Journal\s+Officiel'
    r')(?=$|[^\w\u0600-\u06FF]|[،؛؟])',
    re.IGNORECASE,
)

_RE_REAL_ESTATE = re.compile(
    r'(?:^|[^\w\u0600-\u06FF]|[،؛؟])(?:'
    r'(?:F[1-6]|T[1-6]|S\+[1-4]|إف\s*[1-6]|اف\s*[1-6])'
    r'|\d+(?:[.,]\d+)?\s*(?:م²|م2|متر\s*مربع|m²|m2|هكتار|hectares?)'
    r'|(?:طابق\s+(?:أرضي|اول|أول|ثاني|ثالث|رابع|خامس|\d+)|طوابق|RDC|rez-de-chauss[eé]e|\d+(?:er|e|[eè]me)\s+[eé]tage)'
    r'|(?:شقة|فيلا|دوبلكس|استوديو|قطعة\s+أرض|محل\s+تجاري|سكن\s+(?:ترقوي|اجتماعي)|دفتر\s+عقاري|عقد\s+(?:ملكية|موثق)|رخصة\s+بناء|شهادة\s+مطابقة|تجزئة)'
    r'|(?:appartement|villa|duplex|studio|terrain|local\s+commercial|hangar|livret\s+foncier|acte\s+notari[eé]|promotion\s+immobili[eè]re|LPA|LPP)'
    r')(?=$|[^\w\u0600-\u06FF]|[،؛؟])',
    re.IGNORECASE,
)

_RE_ORG_PREFIX_AR = re.compile(
    r'(?:^|[^\w\u0600-\u06FF]|[،؛؟])((?:وزارة|جامعة|بنك|مستشفى|مديرية|محكمة|مجلس\s+قضاء|شركة|مؤسسة)\s+[\u0600-\u06FF]{3,}(?:\s+(?:ال[\u0600-\u06FF]{3,}|[\u0600-\u06FF]{3,})){0,2})(?=$|[^\w\u0600-\u06FF]|[،؛؟])'
)
_RE_ORG_PREFIX_LAT = re.compile(
    r"(?:^|[^\w\u0600-\u06FF]|[،؛؟])((?:Minist[eè]re|Universit[eé]|Banque|Tribunal|Direction)\s+(?:de\s+l'|des\s+|de\s+|du\s+)?[A-Za-zÀ-ÿ'-]{3,}(?:\s+[A-Za-zÀ-ÿ'-]{3,}){0,2})(?=$|[^\w\u0600-\u06FF]|[،؛؟])"
)

_LEX_CACHE: Optional[Dict[str, Any]] = None


def _norm_ar(s: str) -> str:
    t = _RE_TASHKEEL.sub('', s.strip())
    return re.sub(r'[أإآ]', 'ا', t).replace('ة', 'ه').replace('ى', 'ي')


def _strip_ar_prep(tok: str) -> str:
    n = _norm_ar(tok)
    if len(n) >= 4 and n[0] in _AR_PREPOSITIONS:
        return n[1:]
    return n


def _load_ner_resources() -> Dict[str, Any]:
    global _LEX_CACHE
    if _LEX_CACHE is not None:
        return _LEX_CACHE

    res: Dict[str, Any] = {
        'first_ar': set(),
        'ambig_ar': set(),
        'first_lat': set(),
        'ambig_lat': set(),
        'last_ar': set(),
        'last_lat': set(),
        'compound_first_ar': set(),
        'compound_first_lat': set(),
        'orgs': [],
        'wilaya_norms': set(),
    }

    for w in load_wilayas():
        for nm in [w.get('name_ar', ''), w.get('name_fr', '')] + list(w.get('aliases', [])):
            if nm:
                res['wilaya_norms'].add(_norm_ar(str(nm)).lower())

    path = _DATA_DIR / 'algerian_names.json'
    if path.exists():
        data = json.loads(path.read_text(encoding='utf-8'))
        for w in data.get('first_names_ar', []):
            n = _norm_ar(w)
            res['first_ar'].add(n)
            if ' ' in n:
                res['compound_first_ar'].add(n)
        for w in data.get('ambiguous_first_names_ar', []):
            res['ambig_ar'].add(_norm_ar(w))
        for w in data.get('first_names_lat', []):
            low = w.strip().lower()
            res['first_lat'].add(low)
            if ' ' in low:
                res['compound_first_lat'].add(low)
        for w in data.get('ambiguous_first_names_lat', []):
            res['ambig_lat'].add(w.strip().lower())
        for w in data.get('surnames_ar', []):
            res['last_ar'].add(_norm_ar(w))
        for w in data.get('surnames_lat', []):
            res['last_lat'].add(w.strip().lower())

        org_patterns = []
        for item in data.get('organizations', []):
            canonical = item['canonical']
            cat = item.get('category', 'ORG')
            aliases = sorted(item.get('aliases', []), key=len, reverse=True)
            for al in aliases:
                is_short_acronym = len(al) <= 4 and al.isascii()
                flags = 0 if is_short_acronym else re.IGNORECASE
                pat_al = al.upper() if is_short_acronym else re.escape(al)
                if is_short_acronym:
                    pat = re.compile(rf'(?:^|[^\w\u0600-\u06FF]|[،؛؟])({re.escape(pat_al)})(?=$|[^\w\u0600-\u06FF]|[،؛؟])')
                elif not al.isascii():
                    pat = re.compile(rf'(?:^|[^\w\u0600-\u06FF]|[،؛؟])(?:ل|ب|و|ك)?({pat_al})(?=$|[^\w\u0600-\u06FF]|[،؛؟])', flags)
                else:
                    pat = re.compile(rf'(?:^|[^\w\u0600-\u06FF]|[،؛؟])({pat_al})(?=$|[^\w\u0600-\u06FF]|[،؛؟])', flags)
                org_patterns.append((pat, canonical, cat))
        res['orgs'] = org_patterns

    _LEX_CACHE = res
    return res


@dataclass
class NerEntity:
    text: str
    label: NerLabel
    start: int
    end: int
    value: Any = None
    confidence: float = 0.9
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class NerResult:
    text: str
    entities: List[NerEntity]
    by_type: Dict[str, List[NerEntity]]
    counts: Dict[str, int]


def _extract_group_span(match: re.Match[str], group_idx: int = 1) -> Tuple[str, int, int]:
    s = match.start(group_idx)
    e = match.end(group_idx)
    if s < 0 or e < 0:
        s, e = match.start(0), match.end(0)
        raw = match.group(0)
        lead = len(raw) - len(raw.lstrip())
        trail = len(raw) - len(raw.rstrip())
        s += lead
        e -= trail
        return raw.strip(), s, e
    return match.group(group_idx), s, e


def _resolve_overlaps(cands: List[NerEntity]) -> List[NerEntity]:
    ordered = sorted(
        cands,
        key=lambda e: (-_LABEL_PRIORITY.get(e.label, 0), -(e.end - e.start), -e.confidence, e.start),
    )
    accepted: List[NerEntity] = []
    for cand in ordered:
        if cand.start >= cand.end:
            continue
        overlaps = any(not (cand.end <= a.start or cand.start >= a.end) for a in accepted)
        if not overlaps:
            accepted.append(cand)
    accepted.sort(key=lambda e: (e.start, -e.end))
    return accepted


def extract_ner(text: str, labels: Optional[Sequence[str]] = None) -> NerResult:
    """Extract structured Algerian named entities with character spans and domain metadata."""
    if not text or not text.strip():
        return NerResult(text=text or '', entities=[], by_type={}, counts={})

    wanted: Optional[Set[str]] = {lbl.upper() for lbl in labels} if labels else None
    res = _load_ner_resources()
    wilayas = load_wilayas()
    wilaya_by_code = {int(w['code']): w for w in wilayas}
    cands: List[NerEntity] = []

    def _want(lbl: str) -> bool:
        return wanted is None or lbl in wanted

    # 1. VEHICLE_PLATE (Algerian matricules)
    if _want('VEHICLE_PLATE'):
        for m in _RE_PLATE.finditer(text):
            raw, s, e = m.group(0), m.start(0), m.end(0)
            while s < e and not text[s].isdigit():
                s += 1
            plate_txt = text[s:e]
            if _RE_ISO_DATE.match(plate_txt):
                continue
            serial, mid, w_str = m.group(1), m.group(2), m.group(3)
            w_code = int(w_str)
            yy = int(mid[-2:])
            if not (yy <= 30 or yy >= 60):
                continue
            year = 2000 + yy if yy <= 30 else 1900 + yy
            cat = _PLATE_CATEGORY_MAP.get(mid[0], 'Vehicle') if len(mid) == 3 else 'Vehicle'
            w_info = wilaya_by_code.get(w_code)
            cands.append(NerEntity(
                text=plate_txt,
                label='VEHICLE_PLATE',
                start=s,
                end=e,
                value=f'{serial}-{mid}-{w_str}',
                confidence=0.95,
                metadata={
                    'serial': serial,
                    'year': year,
                    'category': cat,
                    'wilaya_code': w_code,
                    'wilaya_name_fr': w_info.get('name_fr') if w_info else None,
                    'wilaya_name_ar': w_info.get('name_ar') if w_info else None,
                },
            ))

    # 2. POSTAL_ACCOUNT (RIP / CCP / RIB / NIN / NIF / RC)
    if _want('POSTAL_ACCOUNT'):
        for m in _RE_RIP.finditer(text):
            rip_str = m.group(1)
            ccp_10 = rip_str[8:18]
            rip_key = rip_str[18:20]
            exp_rip = compute_rip_key(ccp_10)
            cands.append(NerEntity(
                text=rip_str,
                label='POSTAL_ACCOUNT',
                start=m.start(1),
                end=m.end(1),
                value=rip_str,
                confidence=0.98 if rip_key == exp_rip else 0.85,
                metadata={
                    'kind': 'RIP_BARIDIMOB',
                    'expected_key': exp_rip,
                    'checksum_valid': rip_key == exp_rip,
                },
            ))
        for m in _RE_CCP.finditer(text):
            raw = m.group(0)
            s, e = m.start(0), m.end(0)
            while s < e and not (text[s].isalnum() or '\u0600' <= text[s] <= '\u06FF'):
                s += 1
            acct = m.group(1) or m.group(3)
            cle = m.group(2) or m.group(4)
            exp_ccp = compute_ccp_key(acct)
            cle_norm = cle.zfill(2) if cle else None
            cands.append(NerEntity(
                text=text[s:e],
                label='POSTAL_ACCOUNT',
                start=s,
                end=e,
                value=f'{acct}/{cle}' if cle else acct,
                confidence=0.95 if (cle_norm is None or cle_norm == exp_ccp) else 0.82,
                metadata={
                    'kind': 'CCP',
                    'account': acct,
                    'cle': cle,
                    'expected_key': exp_ccp,
                    'checksum_valid': (cle_norm == exp_ccp) if cle_norm is not None else None,
                },
            ))
        for m in _RE_ADMIN_ID.finditer(text):
            s = m.start(1)
            e = m.end(2)
            id_type = m.group(1).upper()
            cands.append(NerEntity(
                text=text[s:e],
                label='POSTAL_ACCOUNT',
                start=s,
                end=e,
                value=re.sub(r'\s+', '', m.group(2)),
                confidence=0.92,
                metadata={'kind': id_type},
            ))

    # 3. LAW_ARTICLE
    if _want('LAW_ARTICLE'):
        for m in _RE_LAW_ARTICLE.finditer(text):
            s, e = m.start(0), m.end(0)
            while s < e and not (text[s].isalnum() or '\u0600' <= text[s] <= '\u06FF'):
                s += 1
            cands.append(NerEntity(
                text=text[s:e],
                label='LAW_ARTICLE',
                start=s,
                end=e,
                value=text[s:e],
                confidence=0.92,
                metadata={'domain': 'ALGERIAN_LAW'},
            ))

    # 4. REAL_ESTATE
    if _want('REAL_ESTATE'):
        for m in _RE_REAL_ESTATE.finditer(text):
            s, e = m.start(0), m.end(0)
            while s < e and not (text[s].isalnum() or '\u0600' <= text[s] <= '\u06FF'):
                s += 1
            span_txt = text[s:e]
            cands.append(NerEntity(
                text=span_txt,
                label='REAL_ESTATE',
                start=s,
                end=e,
                value=span_txt.upper() if re.match(r'^(?:f[1-6]|t[1-6]|s\+[1-4]|rdc|lpa|lpp)$', span_txt, re.I) else span_txt,
                confidence=0.89,
                metadata={'domain': 'REAL_ESTATE'},
            ))

    # 5. ORGANIZATION
    if _want('ORGANIZATION'):
        for pat, canonical, cat in res['orgs']:
            for m in pat.finditer(text):
                txt, s, e = _extract_group_span(m, 1)
                cands.append(NerEntity(
                    text=txt,
                    label='ORGANIZATION',
                    start=s,
                    end=e,
                    value=canonical,
                    confidence=0.93,
                    metadata={'category': cat},
                ))
        for pat in (_RE_ORG_PREFIX_AR, _RE_ORG_PREFIX_LAT):
            for m in pat.finditer(text):
                txt, s, e = _extract_group_span(m, 1)
                cands.append(NerEntity(
                    text=txt,
                    label='ORGANIZATION',
                    start=s,
                    end=e,
                    value=txt,
                    confidence=0.84,
                    metadata={'category': 'INSTITUTION'},
                ))

    # 6. PHONE, PRICE_DZD, LOCATION, QUANTITY via extract_entities (exact span search)
    base_ent = extract_entities(text)
    if _want('PHONE'):
        for ph in base_ent.phones:
            idx = text.find(ph.raw)
            if idx >= 0:
                cands.append(NerEntity(
                    text=ph.raw,
                    label='PHONE',
                    start=idx,
                    end=idx + len(ph.raw),
                    value=ph.normalized,
                    confidence=0.97,
                    metadata={'operator': ph.operator, 'operator_label': ph.operator_label},
                ))

    if _want('PRICE_DZD'):
        used_price_spans: List[Tuple[int, int]] = []
        for pr in base_ent.prices:
            if not pr.raw:
                continue
            search_from = 0
            while True:
                idx = text.find(pr.raw, search_from)
                if idx < 0:
                    idx = text.lower().find(pr.raw.lower(), search_from)
                if idx < 0:
                    break
                span = (idx, idx + len(pr.raw))
                if not any(not (span[1] <= u[0] or span[0] >= u[1]) for u in used_price_spans):
                    used_price_spans.append(span)
                    cands.append(NerEntity(
                        text=text[span[0]:span[1]],
                        label='PRICE_DZD',
                        start=span[0],
                        end=span[1],
                        value=pr.amount,
                        confidence=0.94,
                        metadata={'currency': 'DZD'},
                    ))
                    break
                search_from = idx + 1

    if _want('LOCATION'):
        for w in base_ent.wilayas:
            terms = [w.matched_text, w.commune, w.name_ar, w.name_fr]
            for term in terms:
                if not term or len(term) < 3:
                    continue
                m_loc = re.search(rf'(?:^|[^\w\u0600-\u06FF]|[،؛؟])({re.escape(term)})(?=$|[^\w\u0600-\u06FF]|[،؛؟])', text, re.IGNORECASE)
                if not m_loc:
                    m_loc = re.search(re.escape(term), text, re.IGNORECASE) if any('\u0600' <= c <= '\u06FF' for c in term) else None
                if m_loc:
                    txt_loc = m_loc.group(1) if m_loc.lastindex else m_loc.group(0)
                    s_loc = m_loc.start(1) if m_loc.lastindex else m_loc.start()
                    e_loc = m_loc.end(1) if m_loc.lastindex else m_loc.end()
                    cands.append(NerEntity(
                        text=txt_loc,
                        label='LOCATION',
                        start=s_loc,
                        end=e_loc,
                        value=f"{w.name_fr} ({w.code_str})",
                        confidence=0.91,
                        metadata={
                            'wilaya_code': w.code,
                            'wilaya_code_str': w.code_str,
                            'name_ar': w.name_ar,
                            'name_fr': w.name_fr,
                            'commune': w.commune,
                        },
                    ))
                    break

    if _want('QUANTITY'):
        for q in base_ent.quantities:
            m_q = re.search(re.escape(q.raw), text, re.IGNORECASE)
            if m_q:
                cands.append(NerEntity(
                    text=m_q.group(0),
                    label='QUANTITY',
                    start=m_q.start(),
                    end=m_q.end(),
                    value=q.value,
                    confidence=0.86,
                    metadata={'unit': q.unit},
                ))

    # 7. PERSON (Bilingual Algerian names & titled spans)
    if _want('PERSON'):
        tok_matches = list(_RE_TOKEN.finditer(text))
        n = len(tok_matches)
        i = 0
        while i < n:
            m0 = tok_matches[i]
            raw0 = m0.group(0)
            low0 = raw0.lower().rstrip('.')
            ar0 = _strip_ar_prep(raw0)

            # A. Title prefix + name
            is_formal_title = (raw0 in _AR_NAME_PREF_FORMAL or ar0 in _AR_NAME_PREF_FORMAL or raw0.lower() in _LAT_NAME_PREF_FORMAL or low0 in _LAT_NAME_PREF_FORMAL)
            is_informal_title = (raw0 in _AR_NAME_PREF_INFORMAL or raw0.lower() in _LAT_NAME_PREF_INFORMAL)

            if (is_formal_title or is_informal_title) and i + 1 < n:
                j = i + 1
                m1 = tok_matches[j]
                raw1 = m1.group(0)
                ar1 = _norm_ar(raw1)
                low1 = raw1.lower()
                is_known1 = (
                    ar1 in res['first_ar'] or ar1 in res['ambig_ar'] or ar1 in res['last_ar']
                    or low1 in res['first_lat'] or low1 in res['ambig_lat'] or low1 in res['last_lat']
                )
                is_cap1 = len(raw1) >= 3 and raw1[0].isupper() and low1 not in res['wilaya_norms']
                if (is_formal_title and (is_known1 or is_cap1 or ('\u0600' <= raw1[0] <= '\u06FF' and len(ar1) >= 3 and ar1 not in res['wilaya_norms']))) or (is_informal_title and is_known1):
                    end_idx = j
                    # Extend by up to 2 surname/compound parts
                    if j + 1 < n:
                        raw2 = tok_matches[j + 1].group(0)
                        ar2, low2 = _norm_ar(raw2), raw2.lower()
                        if ar2 in _NAME_PARTICLES_AR or low2 in _NAME_PARTICLES_LAT:
                            if j + 2 < n:
                                end_idx = j + 2
                        elif (
                            ar2 in res['last_ar'] or ar2 in res['first_ar']
                            or low2 in res['last_lat'] or low2 in res['first_lat']
                            or (is_formal_title and raw2[0].isupper() and low2 not in res['wilaya_norms'])
                        ):
                            end_idx = j + 1
                    s = tok_matches[j].start()
                    e = tok_matches[end_idx].end()
                    cands.append(NerEntity(
                        text=text[s:e],
                        label='PERSON',
                        start=s,
                        end=e,
                        value=text[s:e],
                        confidence=0.92,
                        metadata={'titled': True, 'title': raw0},
                    ))
                    i = end_idx + 1
                    continue

            # B. Multi-word compound given names or First + Surname (Arabic & Latin)
            matched_person = False
            if i + 2 < n:
                raw1, raw2 = tok_matches[i + 1].group(0), tok_matches[i + 2].group(0)
                tri_ar = f"{ar0} {_norm_ar(raw1)} {_norm_ar(raw2)}"
                tri_lat = f"{raw0.lower()} {raw1.lower()} {raw2.lower()}"
                # "Mohamed Ben Ali" / "Kamel Ait Idir" / "عبد القادر بوزيد"
                is_first0 = (ar0 in res['first_ar'] or ar0 in res['ambig_ar'] or raw0.lower() in res['first_lat'] or raw0.lower() in res['ambig_lat'])
                if (
                    is_first0 and (_norm_ar(raw1) in _NAME_PARTICLES_AR or raw1.lower() in _NAME_PARTICLES_LAT)
                    and (_norm_ar(raw2) in res['last_ar'] or raw2.lower() in res['last_lat'] or raw2[0].isupper() or '\u0600' <= raw2[0] <= '\u06FF')
                ) or (
                    f"{ar0} {_norm_ar(raw1)}" in res['compound_first_ar']
                    and _norm_ar(raw2) in res['last_ar']
                ) or (
                    f"{raw0.lower()} {raw1.lower()}" in res['compound_first_lat']
                    and raw2.lower() in res['last_lat']
                ):
                    s = m0.start() + (len(raw0) - len(ar0) if raw0 != ar0 and _norm_ar(raw0) != ar0 else 0)
                    e = tok_matches[i + 2].end()
                    cands.append(NerEntity(
                        text=text[s:e],
                        label='PERSON',
                        start=s,
                        end=e,
                        value=text[s:e],
                        confidence=0.94,
                        metadata={'pattern': 'COMPOUND_FULL_NAME'},
                    ))
                    i += 3
                    matched_person = True
                    continue

            if not matched_person and i + 1 < n:
                raw1 = tok_matches[i + 1].group(0)
                ar1 = _norm_ar(raw1)
                low0_plain = raw0.lower()
                low1 = raw1.lower()
                bi_ar = f"{ar0} {ar1}"
                bi_lat = f"{low0_plain} {low1}"
                is_first0 = (ar0 in res['first_ar'] or ar0 in res['ambig_ar'] or low0_plain in res['first_lat'] or low0_plain in res['ambig_lat'])
                is_last1 = (ar1 in res['last_ar'] or low1 in res['last_lat'] or (raw0[0].isupper() and raw1[0].isupper() and low0_plain in res['first_lat']))
                if bi_ar in res['compound_first_ar'] or bi_lat in res['compound_first_lat'] or (is_first0 and is_last1 and low1 not in res['wilaya_norms'] and ar1 not in res['wilaya_norms']):
                    prefix_offset = 1 if (len(raw0) >= 4 and _norm_ar(raw0) != ar0) else 0
                    s = m0.start() + prefix_offset
                    e = tok_matches[i + 1].end()
                    cands.append(NerEntity(
                        text=text[s:e],
                        label='PERSON',
                        start=s,
                        end=e,
                        value=text[s:e],
                        confidence=0.91,
                        metadata={'pattern': 'FIRST_LAST'},
                    ))
                    i += 2
                    continue

            # C. Unambiguous single given name
            if (
                (len(ar0) >= 3 and ar0 in res['first_ar'] and ar0 not in res['wilaya_norms'])
                or (len(raw0) >= 4 and raw0.lower() in res['first_lat'] and raw0.lower() not in res['wilaya_norms'])
            ):
                prefix_offset = 1 if (len(raw0) >= 4 and _norm_ar(raw0) != ar0) else 0
                s = m0.start() + prefix_offset
                e = m0.end()
                cands.append(NerEntity(
                    text=text[s:e],
                    label='PERSON',
                    start=s,
                    end=e,
                    value=text[s:e],
                    confidence=0.80,
                    metadata={'pattern': 'GIVEN_NAME'},
                ))
            i += 1

    resolved = _resolve_overlaps(cands)
    by_type: Dict[str, List[NerEntity]] = {}
    counts: Dict[str, int] = {}
    for ent in resolved:
        by_type.setdefault(ent.label, []).append(ent)
        counts[ent.label] = counts.get(ent.label, 0) + 1

    return NerResult(
        text=text,
        entities=resolved,
        by_type=by_type,
        counts=counts,
    )


def redact_pii(
    text: str,
    mask_labels: Sequence[str] = ('PERSON', 'PHONE', 'POSTAL_ACCOUNT', 'VEHICLE_PLATE'),
) -> str:
    """Redact sensitive Algerian PII entities in-place while preserving message structure."""
    if not text:
        return ''
    mask_set = {lbl.upper() for lbl in mask_labels}
    res = extract_ner(text, labels=list(mask_set))
    if not res.entities:
        return text
    out = text
    for ent in sorted(res.entities, key=lambda e: e.start, reverse=True):
        out = out[:ent.start] + f'[{ent.label}]' + out[ent.end:]
    return out
