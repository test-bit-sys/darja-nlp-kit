"""
Intent classification for Algerian Darja e-commerce and customer communication.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Literal, Tuple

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
            'حشاوها لي', 'بدلوهالي', 'روتور', 'رجعولي دراهمي', 'ما رديتوش', 'حقار', 'سراقين', 'سرقة',
            'فضيحة', 'سلعة مفاتشة', 'ماشي كيما الفوتو', 'ماشي كيما التصويرة', 'ناقصة', 'معطوبة', 'مخدوعة',
            'reclamation', 'retour', 'casse', 'mfetcha', 'retard', 'ma wesletch', '7chawhali',
            'arnaque', 'ser9a', 'khorda', 'naqsa'
        ]
    ),
    (
        'ORDER',
        [
            'كوموندي', 'نكوموندي', 'كومونديلي', 'كوموندالي', 'باغي نشري', 'راني باغي', 'باغي', 'حاب نشري',
            'حبيت نشري', 'راني حاب', 'حاب', 'حبيت', 'ابعثلي', 'ابعثهالي', 'ابعثوهالي', 'احجزلي', 'حجز', 'احجز',
            'راني شاري', 'نشريها', 'نشري', 'جيبهالي', 'حاب نطلب', 'طلب شراء', 'نحتاج حبة', 'نحتاج زوج', 'نحتاج',
            'commander', 'ncommander', 'baghi nchri', 'rani baghi', 'baghi', 'hab nchri', '7ab nchri',
            'rani hab', 'rani 7ab', 'hab', '7ab', 'habb', 'nchri', 'chrit', 'nchriha', 'nchrihoum',
            'ab3atli', 'ab3athali', 'livrili', 'livrihali', 'livreli', '7jezli', 'reserver', 'je veux acheter'
        ]
    ),
    (
        'DELIVERY_INQUIRY',
        [
            'شحال التوصيل', 'كاين توصيل', 'توصلو', 'توصيل لـ', 'توصيل', 'ليفريزون', 'شحال ليفريزون',
            'وقتاش تلحق', 'وقتاش يوصل', 'شحال تاخذ وقت', 'توصلوها', 'توصيل مجاني', 'شحال فالدار',
            'livraison', 'chhal livraison', 'toussil', 'twaslou', 'we9tach tel7a9', 'wektach telhaq',
            'chhal w9t', 'livraison gratuite', 'frais de livraison', 'delai',
            'tawsil', 'twasil', 'twesil', 'yousel', 'ywsal', 'livarez'
        ]
    ),
    (
        'PRICE_INQUIRY',
        [
            'شحال', 'بشحال', 'بقداش', 'قداش', 'سومة', 'شحال السومة', 'شحال يدير', 'شحال دير',
            'شحال راها دير', 'بشحال هاذي', 'شحال تسوى', 'بري', 'بري تاعو', 'سعر', 'شحال السعر',
            'الأسعار', 'أسعار', 'الاسعار', 'اسعار', 'التمن',
            'prix', 'bch7al', 'ch7al', 'bchhal', 'chhal', '9dach', 'qadach', 'souma', 'c combien',
            'combien', 'chhal ydir', 'chhal tdir', 'ch7al ydir', 'tarif'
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
    'كوموندي', 'نكوموندي', 'كومونديلي', 'كوموندالي', 'نشري', 'نطل', 'نحجز', 'احجز', 'ابعث', 'نشريها', 'نشريهم',
    'commander', 'ncommander', 'commande', 'reserver', 'reservation', 'acheter', 'achete', 'buy', 'je veux acheter',
    'nchri', 'nchriha', 'nchrihoum', 'ab3at', '7jez', 'baghi nchri', 'hab nchri', '7ab nchri', 'chrit', 'livrili', 'livrer',
]


def identify_intent(text: str) -> IntentResult:
    """
    Identify user intent (ORDER, PRICE_INQUIRY, AVAILABILITY_INQUIRY,
    DELIVERY_INQUIRY, COMPLAINT, GREETING, or UNKNOWN).
    """
    if not text:
        return IntentResult(intent='UNKNOWN', confidence=0.0, matched_keywords=[])

    lower_text = text.lower()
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
            kw_lower = kw.lower()
            if kw_lower in lower_text:
                scores[intent].append(kw)

    # Priority order for operational/business intents:
    # COMPLAINT > ORDER > DELIVERY_INQUIRY > PRICE_INQUIRY > AVAILABILITY_INQUIRY
    # Inquiry guard: 'حاب نعرف...' / 'نحتاج تفاصيل...' / 'كيفاش ...' paired with a
    # delivery/price/availability inquiry should NOT prematurely classify as ORDER
    # unless a concrete purchase verb (كوموندي، نشري، commander, ...) is present.
    inquiry_marker = any(m in lower_text for m in _INQUIRY_MARKERS)
    inquiry_commerce = bool(scores['DELIVERY_INQUIRY'] or scores['PRICE_INQUIRY'] or scores['AVAILABILITY_INQUIRY'])
    order_strong = any(v in lower_text for v in _STRONG_ORDER_VERBS)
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

    # Fallback to GREETING only if no operational business intent was expressed
    if best_intent == 'UNKNOWN' and len(scores['GREETING']) > 0:
        best_intent = 'GREETING'
        best_keywords = scores['GREETING']

    if best_intent == 'UNKNOWN':
        return IntentResult(intent='UNKNOWN', confidence=0.0, matched_keywords=[])

    confidence = min(0.99, round(0.70 + (len(best_keywords) * 0.1), 2))
    return IntentResult(
        intent=best_intent,
        confidence=confidence,
        matched_keywords=best_keywords,
    )
