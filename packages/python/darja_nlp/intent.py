"""
Intent classification for Algerian Darja e-commerce and customer communication.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Literal, Optional, Tuple

from .normalizer import normalize
from .phonetic import darja_similarity

_DATA_DIR = Path(__file__).parent / 'data'
_INTENT_MODEL_CACHE: Optional[Dict] = None
_RE_ELONG1 = re.compile(r'([a-zA-Z\u0621-\u065F\u0670-\u06D3\u06FA-\u06FF])\1+')
_RE_LATIN_CHAR = re.compile(r'[a-zA-Z]')
_KW_REGEX_CACHE: Dict[str, re.Pattern[str]] = {}
_RE_TASH = re.compile(r'[\u064B-\u065F\u0670\u0640]')
_RE_URL = re.compile(r'https?://\S+|www\.\S+', re.IGNORECASE)
_RE_ML_TOK = re.compile(r'[\u0600-\u06FFa-zA-Z0-9_#]+|[\U0001F300-\U0001FAFF\u2600-\u27BF]')
_RE_HAS_LETTER = re.compile(r'[a-zA-Z\u0600-\u06FF]')
_NEG_ML = frozenset({'ما', 'مش', 'ماشي', 'مشي', 'موش', 'لا', 'والو', 'غير', 'ma', 'machi', 'mechi', 'pas', 'walou', 'walo'})

IntentType = Literal[
    'ORDER',
    'PRICE_INQUIRY',
    'AVAILABILITY_INQUIRY',
    'DELIVERY_INQUIRY',
    'COMPLAINT',
    'GREETING',
    'UNKNOWN',
]


@dataclass
class IntentResult:
    intent: IntentType
    confidence: float
    matched_keywords: List[str] = field(default_factory=list)


_INTENT_RULES: List[Tuple[IntentType, List[str]]] = [
    (
        'COMPLAINT',
        [
            'مكسرة', 'مكسر', 'ما وصلتش', 'ما لحقتش', 'روطار', 'سلعة عيانة', 'سلعة ميتة', 'حشيتوهالي',
            'حشاوها لي', 'بدلوهالي', 'روتور', 'رجعولي دراهمي', 'نرجع دراهمي', 'ما رديتوش', 'حقار', 'سراقين', 'سرقة',
            'فضيحة', 'سلعة مفاتشة', 'ماشي كيما الفوتو', 'ماشي كيما التصويرة', 'ناقصة', 'معطوبة', 'مخدوعة',
            'خاسر', 'خربان', 'مشي مشحونة', 'ماشي مشحونة', 'ما توصلنيش',
            'reclamation', 'retour', 'casse', 'mfetcha', 'retard', 'ma wesletch', '7chawhali',
            'arnaque', 'ser9a', 'khorda', 'naqsa', 'khasser', 'khreban', 'rembourser', 'nerja3 drahmi', 'machi mchou7na', 'machi mchouhna'
        ]
    ),
    (
        'ORDER',
        [
            'كوموندي', 'نكوموندي', 'كومونديلي', 'كوموندالي', 'باغي نشري', 'راني باغي', 'باغي', 'حاب نشري',
            'حبيت نشري', 'راني حاب', 'حاب', 'حبيت', 'ابعثلي', 'ابعثهالي', 'ابعثوهالي', 'احجزلي', 'حجز', 'احجز',
            'راني شاري', 'نشريها', 'نشري', 'نخلصك', 'جيبهالي', 'حاب نطلب', 'طلب شراء', 'نحتاج حبة', 'نحتاج زوج', 'نحتاج',
            'commander', 'ncommander', 'ncomondi', 'nkomondi', 'komondi', 'kumundi', 'baghi nchri', 'rani baghi', 'baghi', 'hab nchri', '7ab nchri',
            'rani hab', 'rani 7ab', 'hab', '7ab', 'habb', 'nchri', 'chrit', 'nchriha', 'nchrihoum',
            'ab3atli', 'ab3athali', 'livrili', 'livrihali', 'livreli', '7jezli', 'reserver', 'je veux acheter'
        ]
    ),
    (
        'DELIVERY_INQUIRY',
        [
            'شحال التوصيل', 'كاين توصيل', 'توصلو', 'توصيل لـ', 'توصيل', 'ليفريزون', 'شحال ليفريزون', 'تاريخ التوصيل',
            'وقتاش تلحق', 'وقتاش يوصل', 'شحال تاخذ وقت', 'توصلوها', 'توصيل مجاني', 'شحال فالدار',
            'livraison', 'livrison', 'livareson', 'chhal livraison', 'toussil', 'twaslou', 'we9tach tel7a9', 'wektach telhaq',
            'chhal w9t', 'livraison gratuite', 'frais de livraison', 'delai', 'tarikh ltawsil',
            'tawsil', 'tawsel', 'tawssil', 'twasil', 'twesil', 'yousel', 'ywsal', 'livarez'
        ]
    ),
    (
        'PRICE_INQUIRY',
        [
            'شحال', 'بشحال', 'بقداش', 'قداش', 'سومة', 'شحال السومة', 'شحال يدير', 'شحال دير',
            'شحال راها دير', 'بشحال هاذي', 'شحال تسوى', 'بري', 'بري تاعو', 'سعر', 'شحال السعر',
            'الأسعار', 'أسعار', 'الاسعار', 'اسعار', 'التمن', 'تخفيض', 'ريدوكسيون',
            'prix', 'bch7al', 'ch7al', 'bchhal', 'chhal', '9dach', 'qadach', 'souma', 'c combien',
            'combien', 'chhal ydir', 'chhal tdir', 'ch7al ydir', 'tarif', 'reduction', 'promo'
        ]
    ),
    (
        'AVAILABILITY_INQUIRY',
        [
            'كاينة', 'كاين', 'كاينين', 'متوفرة', 'متوفر', 'مازالت', 'مازال كاين', 'مازال كاينة',
            'ديسبو', 'مازالت عندكم', 'عندكم منها', 'كاش ما بقا', 'كاش جديد', 'كاين ستوك',
            'kayen', 'kayna', 'dispo', 'disponible', 'mazal', 'mazal kayn', 'mazal kayna', '3andkom',
            'fih stock'
        ]
    ),
    (
        'GREETING',
        [
            'سلام', 'سلام عليكم', 'السلام عليكم', 'صباح الخير', 'مساء الخير', 'يعطيك الصحة', 'صحيت',
            'واش راك', 'كيراك', 'كيراكم', 'شراكم', 'واش خويا', 'عيشك', 'خويا لعزيز', 'ربي يحفظك',
            'salam', 'slm', 'salam alikoum', 'sbah lkhir', 'msa lkhir', 'sahit', 'kirak', 'wach rak',
            'wach rakom', 'slt', 'salut', 'rak labas', 'labas', 'koulchi mlih', 'marhaba', 'azul', 'bonjour', 'bonsoir'
        ]
    ),
]


# Info-seeking markers: bare intent verbs ('حاب', 'نحتاج', 'باغي') combined with
# one of these signal an *inquiry*, not a purchase order.
_INQUIRY_MARKERS: List[str] = [
    'نعرف', 'نحب نعرف', 'تفاصيل', 'كيفاش', 'كيف', 'معلومات', 'اشرح', 'اشرحلي', 'شرّح', 'شرحلي', 'قولي', 'قوللي',
    'واش هو', 'واش هي', 'وش هو', 'وش هي', 'واش راه', 'علاش', 'raka wela',
    'kifach', 'kifesh', 'kif', 'n3ref', 'n7eb n3ref', 'detail', 'details', 'info',
    'explique', 'expliquer', 'montrer', 'montre', 'wach', 'c est quoi', "c'est quoi", 'cest quoi',
]

# Concrete purchase-action verbs. Presence of one keeps ORDER even alongside an
# inquiry marker (e.g. 'حاب نكوموندي'); only their absence lets an inquiry win.
_STRONG_ORDER_VERBS: List[str] = [
    'كوموندي', 'نكوموندي', 'كومونديلي', 'كوموندالي', 'نشري', 'نطلب', 'نحجز', 'احجز', 'ابعث', 'نشريها', 'نشريهم',
    'commander', 'ncommander', 'commande', 'reserver', 'reservation', 'acheter', 'achete', 'buy', 'je veux acheter',
    'nchri', 'nchriha', 'nchrihoum', 'ab3at', '7jez', 'baghi nchri', 'hab nchri', '7ab nchri', 'chrit', 'livrili', 'livrer',
]


def _get_kw_pattern(kw: str) -> re.Pattern[str]:
    pat = _KW_REGEX_CACHE.get(kw)
    if pat is not None:
        return pat
    clean_kw = kw.rstrip('ـ').strip()
    esc = re.escape(clean_kw)
    if _RE_LATIN_CHAR.search(clean_kw):
        pat = re.compile(rf'(?<![a-zA-Z0-9]){esc}(?![a-zA-Z0-9])')
    else:
        pat = re.compile(rf'(?<![\u0600-\u06FFa-zA-Z0-9])(?:وال|بال|فال|ال|لل|و|ف|ب|ل)?{esc}(?![\u0600-\u06FFa-zA-Z0-9])')
    _KW_REGEX_CACHE[kw] = pat
    return pat


def _matches_kw(kw: str, surfaces: Tuple[str, ...]) -> bool:
    kw_low = kw.lower().rstrip('ـ').strip()
    if not kw_low:
        return False
    kw_norm = normalize(kw_low)
    variants = (kw_low,) if kw_norm == kw_low else (kw_low, kw_norm)
    for v in variants:
        pat = _get_kw_pattern(v)
        for s in surfaces:
            if v in s and pat.search(s):
                return True
    return False


_PHONETIC_INTENT_TARGETS: List[Tuple[IntentType, Tuple[str, ...]]] = [
    ('COMPLAINT', ('سراقين', 'حشيتوهالي', 'مكسرة', 'روطار', 'ارناك')),
    ('ORDER', ('نكوموندي', 'كوموندي', 'commander', 'احجزلي')),
    ('DELIVERY_INQUIRY', ('ليفريزون', 'توصيل', 'livraison', 'tawsil')),
    ('PRICE_INQUIRY', ('بشحال', 'شحال', 'السومة', 'souma')),
    ('AVAILABILITY_INQUIRY', ('متوفر', 'ديسبو', 'disponible')),
    ('GREETING', ('سلام', 'صباح', 'bonjour')),
]


def _load_intent_model() -> Optional[Dict]:
    global _INTENT_MODEL_CACHE
    if _INTENT_MODEL_CACHE is not None:
        return _INTENT_MODEL_CACHE
    path = _DATA_DIR / 'intent_model.json'
    if not path.exists():
        return None
    _INTENT_MODEL_CACHE = json.loads(path.read_text(encoding='utf-8'))
    return _INTENT_MODEL_CACHE


def _predict_ml_intent(text: str) -> Optional[Tuple[IntentType, float]]:
    model = _load_intent_model()
    if not model or not model.get('weights'):
        return None
    classes = model.get('classes', [])
    priors = model.get('priors', [])
    weights = model['weights']
    if not classes or len(priors) != len(classes):
        return None
    n_cls = len(classes)

    t = _RE_TASH.sub('', _RE_URL.sub(' ', text.lower()))
    t = re.sub(r'[أإآ]', 'ا', t).replace('ة', 'ه').replace('ى', 'ي')
    t = re.sub(r'(.)\1{2,}', r'\1\1', t)
    toks = _RE_ML_TOK.findall(t)
    feats: Dict[str, float] = {}
    for i, tok in enumerate(toks):
        feats[tok] = feats.get(tok, 0.0) + 1.0
        if i > 0 and toks[i - 1] in _NEG_ML:
            feats[f'neg:{tok}'] = feats.get(f'neg:{tok}', 0.0) + 1.0
    for i in range(len(toks) - 1):
        bg = f'{toks[i]}_{toks[i + 1]}'
        feats[bg] = feats.get(bg, 0.0) + 1.0
    for w in toks:
        if not _RE_HAS_LETTER.search(w) or len(w) < 3:
            continue
        pad = f'<{w}>'
        for j in range(len(pad) - 2):
            feats[f'c3:{pad[j:j + 3]}'] = feats.get(f'c3:{pad[j:j + 3]}', 0.0) + 0.7
        if len(w) >= 4:
            for j in range(len(pad) - 3):
                feats[f'c4:{pad[j:j + 4]}'] = feats.get(f'c4:{pad[j:j + 4]}', 0.0) + 0.7
        if len(w) >= 5:
            for j in range(len(pad) - 4):
                feats[f'c5:{pad[j:j + 5]}'] = feats.get(f'c5:{pad[j:j + 5]}', 0.0) + 0.55

    scores = list(priors)
    norm_sq = 0.0
    active: List[Tuple[List[float], float]] = []
    for f, cnt in feats.items():
        row = weights.get(f)
        if row is not None and len(row) > n_cls:
            v = (1.0 + math.log(cnt)) * float(row[n_cls])
            norm_sq += v * v
            active.append((row, v))
    if norm_sq <= 0.0:
        return None
    inv = 1.0 / math.sqrt(norm_sq)
    for row, v in active:
        x = v * inv
        for c in range(n_cls):
            scores[c] += float(row[c]) * x
    max_s = max(scores)
    exps = [math.exp(max(-40.0, s - max_s)) for s in scores]
    tot = sum(exps) or 1.0
    probs = [e / tot for e in exps]
    best_i = max(range(n_cls), key=lambda i: probs[i])
    best_cls = classes[best_i]
    if best_cls == 'UNKNOWN' or probs[best_i] < 0.52:
        return None
    return best_cls, round(probs[best_i], 4)  # type: ignore[return-value]


def identify_intent(text: str) -> IntentResult:
    """
    Identify user intent (ORDER, PRICE_INQUIRY, AVAILABILITY_INQUIRY,
    DELIVERY_INQUIRY, COMPLAINT, GREETING, or UNKNOWN).
    Uses exact + elongation-normalized keywords, DarjaPhonex phonetic matching,
    inquiry-vs-order guards, and ML tfidf_logreg fallback.
    """
    if not text:
        return IntentResult(intent='UNKNOWN', confidence=0.0, matched_keywords=[])

    lower_text = text.lower()
    norm_text = normalize(lower_text)
    collapsed_text = _RE_ELONG1.sub(r'\1', norm_text)
    search_surfaces = (lower_text, norm_text, collapsed_text)
    scores: Dict[IntentType, List[str]] = {
        'COMPLAINT': [],
        'ORDER': [],
        'DELIVERY_INQUIRY': [],
        'PRICE_INQUIRY': [],
        'AVAILABILITY_INQUIRY': [],
        'GREETING': [],
    }

    for intent, keywords in _INTENT_RULES:
        for kw in keywords:
            if _matches_kw(kw, search_surfaces):
                scores[intent].append(kw)

    inquiry_marker = any(_matches_kw(m, (lower_text, norm_text)) for m in _INQUIRY_MARKERS)
    inquiry_commerce = bool(scores['DELIVERY_INQUIRY'] or scores['PRICE_INQUIRY'] or scores['AVAILABILITY_INQUIRY'])
    order_strong = any(_matches_kw(v, search_surfaces) for v in _STRONG_ORDER_VERBS)
    suppress_order = bool(inquiry_marker and inquiry_commerce and scores['ORDER'] and not order_strong)

    business_priority: List[IntentType] = [
        'COMPLAINT',
    ]
    if not suppress_order:
        business_priority.append('ORDER')
    business_priority.extend(['DELIVERY_INQUIRY', 'PRICE_INQUIRY', 'AVAILABILITY_INQUIRY'])

    best_intent: IntentType = 'UNKNOWN'
    best_keywords: List[str] = []

    for intent in business_priority:
        kws = scores[intent]
        if len(kws) > 0:
            best_intent = intent
            best_keywords = kws
            break

    # Fallback 1: GREETING if no operational business intent was matched
    if best_intent == 'UNKNOWN' and len(scores['GREETING']) > 0:
        best_intent = 'GREETING'
        best_keywords = scores['GREETING']

    # Fallback 2: DarjaPhonex phonetic keyword scan for heavy Arabizi/spelling typos
    if best_intent == 'UNKNOWN':
        toks = re.findall(r"[a-zA-Z0-9\u0600-\u06FF']{4,}", text)
        for p_intent, targets in _PHONETIC_INTENT_TARGETS:
            hit_ph: Optional[str] = None
            for tok in toks:
                for tgt in targets:
                    if darja_similarity(tok, tgt) >= 0.85:
                        hit_ph = f'{tok}~{tgt}'
                        break
                if hit_ph:
                    break
            if hit_ph:
                best_intent = p_intent
                best_keywords = [hit_ph]
                break

    # Fallback 3: Trained tfidf_logreg intent classifier
    if best_intent == 'UNKNOWN':
        ml_pred = _predict_ml_intent(text)
        if ml_pred is not None:
            ml_cls, ml_conf = ml_pred
            return IntentResult(intent=ml_cls, confidence=ml_conf, matched_keywords=['ml:tfidf_logreg'])

    if best_intent == 'UNKNOWN':
        return IntentResult(intent='UNKNOWN', confidence=0.0, matched_keywords=[])

    confidence = min(0.99, round(0.70 + (len(best_keywords) * 0.1), 2))
    return IntentResult(
        intent=best_intent,
        confidence=confidence,
        matched_keywords=best_keywords,
    )
