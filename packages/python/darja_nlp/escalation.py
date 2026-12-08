"""
Human escalation and agent handoff detection for Algerian customer support.

Detects when an Algerian customer conversation requires human agent takeover,
such as extreme dissatisfaction, explicit requests for a human, or serious disputes.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Literal, Optional, Tuple

from .arabizi import arabizi_to_arabic
from .normalizer import normalize
from .phonetic import darja_similarity

EscalationUrgency = Literal['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'NONE']
EscalationReason = Literal['ANGRY_CUSTOMER', 'HUMAN_REQUESTED', 'DISPUTE', 'LEGAL_THREAT']


@dataclass
class EscalationResult:
    needs_escalation: bool
    urgency: EscalationUrgency
    reason: Optional[EscalationReason] = None
    matched_triggers: List[str] = field(default_factory=list)
    guideline: str = ''


_HUMAN_REQUEST_TRIGGERS = [
    'احكي مع بنادم', 'مع انسان', 'مع بنادم', 'كاش انسان', 'عطيني المدير', 'اعطيني المدير',
    'عطيني المسؤول', 'اعطيني المسؤول', 'مع المسؤول', 'خدمة الزبائن',
    'خدمة العملاء', 'عيطلي', 'كلمني', 'كلموني', 'حاب نهدر مع واحد', 'حاب نهضر مع واحد',
    'نهدر مع بنادم', 'نهضر مع',
    'عيطولي في الهاتف', 'واحد يفهم', 'انسان حقيقي',
    'appel moi', 'appelez moi', 'parler a un responsable', 'parler a un agent',
    'service client', 'responsable', 'humain', '3aytli', 'nahdar m3a bnadm', 'telephonez moi',
]

_ANGRY_CUSTOMER_TRIGGERS = [
    'حشيتوهالي', 'حشاوها لي', 'سراقين', 'سرقة عيني عينك', 'فضيحة', 'رجعولي دراهمي',
    'وكيلكم ربي', 'حقارين', 'الله لا يربحكم', 'بهدلتو بينا', 'سلعة ميتة ومفاتشة',
    'تندمو', 'ما تحشموش', 'خردة', 'تبهديلة', 'سراق',
    '7chawhali', 'ser9a', 'arnaqueurs', 'la pire boutique', 'fdiha', 'behdeltouna',
    'rej3oli drahmi', 'ma thechmouch', 'voleurs',
]

_DISPUTE_TRIGGERS = [
    'ما رديتوش عليا', 'ما حبيتوش تبدلو', 'روتور مبلوكي', 'سلعة غالطة وما رديتوش',
    'عندي سمانة نستنى', 'عندي شهر', 'ما وصلني والو', 'دراهمي ما رجعوش',
    'pas de reponse', 'bloque', 'bloquer', '1 mois', 'une semaine',
]

_LEGAL_THREAT_TRIGGERS = [
    'نشكي بيكم', 'لابوليس', 'حماية المستهلك', 'العدالة', 'نديرلكم شكوى', 'محكمة',
    'la police', 'lapolice', 'la poliss', 'police', 'protection du consommateur', 'plainte', 'tribunal',
    'nchki bikom', 'nechki bikom', 'nderlkom chakwa', 'shakwa',
]

_ESCALATION_FUZZY_TARGETS = [
    ('LEGAL_THREAT', 'لابوليس'),
    ('LEGAL_THREAT', 'نشكي بيكم'),
    ('LEGAL_THREAT', 'محكمة'),
    ('ANGRY_CUSTOMER', 'سراقين'),
    ('ANGRY_CUSTOMER', 'حشيتوهالي'),
    ('ANGRY_CUSTOMER', 'ارناك'),
    ('HUMAN_REQUESTED', 'المدير'),
    ('HUMAN_REQUESTED', 'المسؤول'),
    ('HUMAN_REQUESTED', 'عيطلي'),
]


def _matches_trigger(trigger: str, cand: str) -> bool:
    if trigger not in cand:
        return False
    esc = re.escape(trigger)
    if re.search(r'[a-zA-Z]', trigger):
        return bool(re.search(rf'(?<![a-zA-Z0-9]){esc}(?![a-zA-Z0-9])', cand))
    return bool(re.search(rf'(?<![\u0600-\u06FFa-zA-Z0-9])(?:وال|بال|ال|لل|و|ف|ب|ل)?{esc}(?![\u0600-\u06FFa-zA-Z0-9])', cand))


def _find_trigger_matches(triggers: List[str], candidates: List[str]) -> List[str]:
    hits: List[str] = []
    for t in triggers:
        t_low = t.lower()
        tl = normalize(t_low)
        if any(_matches_trigger(tl, c) or _matches_trigger(t_low, c) for c in candidates):
            hits.append(t)
    return hits


def detect_escalation(text: str) -> EscalationResult:
    """
    Analyze if customer message warrants immediate human support escalation.
    """
    if not text:
        return EscalationResult(needs_escalation=False, urgency='NONE', reason=None, matched_triggers=[], guideline='')

    lower = text.lower()
    norm_low = normalize(lower)
    ar_conv = normalize(arabizi_to_arabic(text).lower()) if re.search(r'[a-zA-Z]', text) else ''
    candidates = [lower, norm_low] + ([ar_conv] if ar_conv else [])

    # 1. Legal / Police Threat (CRITICAL)
    legal_matches = _find_trigger_matches(_LEGAL_THREAT_TRIGGERS, candidates)
    if legal_matches:
        return EscalationResult(
            needs_escalation=True,
            urgency='CRITICAL',
            reason='LEGAL_THREAT',
            matched_triggers=legal_matches,
            guideline='🚨 الزبون يهدد بمتابعة قانونية أو شكوى رسمية! يجب تحويل المحادثة فوراً للإدارة وتجنب أي جدال آلي.',
        )

    # 2. Angry Customer / Severe Abuse (HIGH)
    angry_matches = _find_trigger_matches(_ANGRY_CUSTOMER_TRIGGERS, candidates)
    if angry_matches:
        return EscalationResult(
            needs_escalation=True,
            urgency='HIGH',
            reason='ANGRY_CUSTOMER',
            matched_triggers=angry_matches,
            guideline='⚠️ الزبون غاضب جداً ويتهم المتجر بسوء النية أو السرقة. يجب تدخل عون بشري لامتصاص الغضب وتقديم تعويض/استرجاع.',
        )

    # 3. Explicit Request for Human (HIGH / MEDIUM)
    human_matches = _find_trigger_matches(_HUMAN_REQUEST_TRIGGERS, candidates)
    if human_matches:
        return EscalationResult(
            needs_escalation=True,
            urgency='HIGH',
            reason='HUMAN_REQUESTED',
            matched_triggers=human_matches,
            guideline='👤 الزبون يطلب التحدث مع شخص حقيقي أو مسؤول. تجنب الردود الآلية الطويلة وسهّل تواصل ممثل خدمة العملاء معه.',
        )

    # 4. Long-standing Dispute / No Response (MEDIUM)
    dispute_matches = _find_trigger_matches(_DISPUTE_TRIGGERS, candidates)
    if dispute_matches:
        return EscalationResult(
            needs_escalation=True,
            urgency='MEDIUM',
            reason='DISPUTE',
            matched_triggers=dispute_matches,
            guideline='📦 نزاع بخصوص تأخر كبير أو عدم استجابة في الاستبدال. يحتاج مراجعة بشرية لحالة الطلبية وشركة التوصيل.',
        )

    # 5. DarjaPhonex fuzzy fallback for noisy/obfuscated Arabizi escalation warnings
    toks = re.findall(r"[a-zA-Z0-9\u0600-\u06FF']{4,}", text)
    cands_toks = toks + [f"{toks[i]} {toks[i+1]}" for i in range(len(toks) - 1)]
    for cand_tok in cands_toks:
        for reason, target in _ESCALATION_FUZZY_TARGETS:
            if (' ' in cand_tok) != (' ' in target):
                continue
            if darja_similarity(cand_tok, target) >= 0.86:
                urg_map: dict[str, EscalationUrgency] = {'LEGAL_THREAT': 'CRITICAL', 'ANGRY_CUSTOMER': 'HIGH', 'HUMAN_REQUESTED': 'HIGH'}
                return EscalationResult(
                    needs_escalation=True,
                    urgency=urg_map.get(reason, 'MEDIUM'),
                    reason=reason,  # type: ignore[arg-type]
                    matched_triggers=[f'{cand_tok}~{target}'],
                    guideline='⚠️ تنبيه تصعيد مرصود عبر المطابقة الصوتية للدارجة؛ يُنصح بتدخل عون بشري.',
                )

    return EscalationResult(
        needs_escalation=False,
        urgency='NONE',
        reason=None,
        matched_triggers=[],
        guideline='محادثة طبيعية، يمكن لوكيل الذكاء الاصطناعي الرد عليها مباشرة.',
    )
