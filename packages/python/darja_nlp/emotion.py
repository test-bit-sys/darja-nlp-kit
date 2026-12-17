"""Algerian Darja Emotion Classifier (10 Plutchik/Twifil classes + Arabizi/Emoji cues)."""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Literal, Optional, Tuple

from .arabizi import arabizi_to_arabic

_DATA_DIR = Path(__file__).parent / 'data'

EmotionLabel = Literal[
    'NEUTRAL',
    'JOY',
    'SADNESS',
    'ANGER',
    'OPTIMISM',
    'LOVE',
    'DISGUST',
    'SURPRISE',
    'FEAR',
    'TRUST',
]

EMOTION_CLASSES: Tuple[str, ...] = (
    'NEUTRAL', 'JOY', 'SADNESS', 'ANGER', 'OPTIMISM',
    'LOVE', 'DISGUST', 'SURPRISE', 'FEAR', 'TRUST',
)

_RE_URL = re.compile(r'https?://\S+|www\.\S+', re.IGNORECASE)
_RE_MENTION = re.compile(r'@\w+')
_RE_TASHKEEL = re.compile(r'[\u064B-\u065F\u0670\u0640]')
_RE_ELONG = re.compile(r'(.)\1{2,}')
_RE_TOK = re.compile(r'[\u0600-\u06FFa-zA-Z0-9_#]+|[\U0001F300-\U0001FAFF\u2600-\u27BF]')
_RE_LETTER = re.compile(r'[a-zA-Z\u0600-\u06FF]')
_RE_LATIN_ANY = re.compile(r'[a-zA-Z]')

_NEG_MARKERS = frozenset({
    'ما', 'مش', 'ماشي', 'مشي', 'موش', 'ماش', 'لا', 'والو', 'غير', 'بدون', 'بلا', 'لم', 'لن',
    'ma', 'machi', 'mechi', 'mchi', 'non', 'pas', 'jamais', 'rien', 'sans', 'wala', 'walou', 'walo',
})

_EMO_GROUPS: Dict[str, str] = {
    '😂': 'emo:laugh', '🤣': 'emo:laugh', '😆': 'emo:laugh', '😁': 'emo:pos', '😊': 'emo:pos',
    '😍': 'emo:love', '❤️': 'emo:love', '♥': 'emo:love', '💕': 'emo:love', '💖': 'emo:love', '💘': 'emo:love',
    '🌹': 'emo:pos', '👏': 'emo:pos', '👍': 'emo:pos', '🔥': 'emo:pos', '🎉': 'emo:pos', '💯': 'emo:pos',
    '😔': 'emo:sad', '😞': 'emo:sad', '😢': 'emo:sad', '😭': 'emo:sad', '💔': 'emo:sad',
    '😡': 'emo:angry', '🤬': 'emo:angry', '👎': 'emo:neg', '😒': 'emo:neg', '🙄': 'emo:neg', '🤮': 'emo:neg',
    '😱': 'emo:fear', '😨': 'emo:fear', '😰': 'emo:fear', '😲': 'emo:surprise', '😮': 'emo:surprise',
}

# Bilingual Darja + Arabizi + Emoji cue words for zero-shot / hybrid reinforcement
_EMOTION_CUES: Dict[str, Tuple[str, ...]] = {
    'JOY': ('فرحان', 'فرحانة', 'فرحت', 'فرحتوني', 'مبروك', 'هايلة', 'هايل', 'هههه', 'ضحك', 'برافو', 'farhan', 'farhana', 'hayla', 'mebrouk', 'haha', '😂', '🤣', '🎉'),
    'SADNESS': ('حزين', 'حزينة', 'نبكي', 'تبكي', 'دموع', 'فراق', 'يرحمه', 'يرحمها', 'مسكين', 'واجعني', 'خسارة', 'غاضني', '7zin', 'nebki', 'khesara', '😔', '😢', '😭', '💔'),
    'ANGER': ('زعفان', 'زعفانة', 'مقلق', 'كرهت', 'غضب', 'حشومة', 'سرقة', 'نصاب', 'حقرة', 'تبا', 'عيب عليكم', 'z3fan', 'zafan', 'kraht', '7agra', 'ser9a', '😡', '🤬'),
    'OPTIMISM': ('ان شاء الله', 'إن شاء الله', 'يرزقك', 'يسهل', 'يفرج', 'دير النية', 'آمين', 'امين', 'موفق', 'nchallah', 'inchallah', 'rabi ysahel', 'amine', '🤲'),
    'LOVE': ('نحبك', 'نحبكم', 'نموت عليك', 'يعيشك', 'ربي يحفظك', 'عجبني بزاف', 'عشق', 'قلبي', 'n7ebek', 'nabghik', '3ach9', 'habibi', '😍', '❤️', '💕', '💖', '💘'),
    'DISGUST': ('يعيف', 'مقرف', 'تفو', 'خردة', 'مسخرة', 'تبهديلة', 'حاشا', 'عفن', 'تافه', 'tfou', 'khorda', 'm9aref', '5ra', '🤮'),
    'SURPRISE': ('غريبة', 'مدهوش', 'سبحان الله', 'واوو', 'مصدوم', 'ما توقعتش', 'مانيش مصدق', 'من نيتك', 'waaaw', 'ghriba', 'serieux', 'astonished', '😲', '😮'),
    'FEAR': ('خايف', 'خايفة', 'مرعوب', 'نخاف', 'رعب', 'مخلوع', 'يستر', 'خطر', 'khayef', 'khayfa', 'mkhlo3', 'rabi yostor', '😱', '😨', '😰'),
    'TRUST': ('واثق', 'ثقة', 'مضمون', 'مصداقية', 'احترافية', 'صادق', 'أمين', 'ti9a', 'thika', 'serieux', 'fiable', 'confiance'),
}

_MODEL_CACHE: Optional[Dict] = None


def _load_emotion_model() -> Optional[Dict]:
    global _MODEL_CACHE
    if _MODEL_CACHE is not None:
        return _MODEL_CACHE
    path = _DATA_DIR / 'emotion_model.json'
    if not path.exists():
        return None
    _MODEL_CACHE = json.loads(path.read_text(encoding='utf-8'))
    return _MODEL_CACHE


@dataclass
class EmotionResult:
    emotion: EmotionLabel
    confidence: float
    scores: Dict[str, float]
    secondary_emotion: Optional[str] = None
    matched_cues: List[str] = field(default_factory=list)
    sentiment_hint: Literal['POSITIVE', 'NEGATIVE', 'NEUTRAL'] = 'NEUTRAL'


def _extract_emotion_features(text: str) -> Dict[str, float]:
    t = text.lower()
    t = _RE_URL.sub(' ', t)
    t = _RE_MENTION.sub(' ', t)
    t = _RE_TASHKEEL.sub('', t)
    t = re.sub(r'[أإآ]', 'ا', t).replace('ة', 'ه').replace('ى', 'ي')
    t = _RE_ELONG.sub(r'\1\1', t)
    toks = _RE_TOK.findall(t)
    feats: Dict[str, float] = {}

    def add(k: str, v: float) -> None:
        feats[k] = feats.get(k, 0.0) + v

    for i, tok in enumerate(toks):
        add(tok, 1.0)
        if tok in _EMO_GROUPS:
            add(_EMO_GROUPS[tok], 1.2)
        if i > 0 and toks[i - 1] in _NEG_MARKERS:
            add(f'neg:{tok}', 1.0)
        if i > 1 and toks[i - 2] in _NEG_MARKERS:
            add(f'neg:{tok}', 0.6)
        if tok.startswith('ما') and (tok.endswith('ش') or tok.endswith('تش')) and len(tok) >= 5:
            add(f'neg:{tok[2:-1]}', 1.0)
        if tok.startswith('ma') and tok.endswith('ch') and len(tok) >= 5:
            add(f'neg:{tok[2:-2]}', 1.0)

    for i in range(len(toks) - 1):
        add(f'{toks[i]}_{toks[i + 1]}', 1.0)

    if _RE_LATIN_ANY.search(t):
        ar_txt = arabizi_to_arabic(text).lower()
        ar_txt = _RE_MENTION.sub(' ', _RE_URL.sub(' ', ar_txt))
        ar_txt = re.sub(r'[أإآ]', 'ا', _RE_TASHKEEL.sub('', ar_txt)).replace('ة', 'ه').replace('ى', 'ي')
        ar_toks = [x for x in _RE_TOK.findall(ar_txt) if any('\u0600' <= ch <= '\u06FF' for ch in x)]
        for i, tok in enumerate(ar_toks):
            if tok not in feats:
                add(tok, 0.65)
            if i > 0 and ar_toks[i - 1] in _NEG_MARKERS:
                add(f'neg:{tok}', 0.65)

    for w in toks:
        if not _RE_LETTER.search(w):
            continue
        lw = len(w)
        if lw >= 3:
            pad = f'<{w}>'
            for j in range(len(pad) - 2):
                add(f'c3:{pad[j:j + 3]}', 0.7)
            if lw >= 4:
                for j in range(len(pad) - 3):
                    add(f'c4:{pad[j:j + 4]}', 0.7)
            if lw >= 5:
                for j in range(len(pad) - 4):
                    add(f'c5:{pad[j:j + 5]}', 0.55)
    return feats


def analyze_emotion(text: str) -> EmotionResult:
    """Detect primary and secondary Algerian Darja emotions (Twifil Plutchik 10-class + Darja cues)."""
    if not text or not text.strip():
        empty_scores = {c: (1.0 if c == 'NEUTRAL' else 0.0) for c in EMOTION_CLASSES}
        return EmotionResult(emotion='NEUTRAL', confidence=1.0, scores=empty_scores, sentiment_hint='NEUTRAL')

    model = _load_emotion_model()
    classes = list(model.get('classes', EMOTION_CLASSES)) if model else list(EMOTION_CLASSES)
    n_cls = len(classes)
    logits = list(model.get('priors', [0.0] * n_cls)) if model else [0.0] * n_cls
    if not model:
        logits[0] = 0.8  # neutral prior fallback

    has_ml_signal = False
    if model and model.get('weights'):
        weights = model['weights']
        feats = _extract_emotion_features(text)
        active: List[Tuple[List[float], float]] = []
        norm_sq = 0.0
        for f, cnt in feats.items():
            row = weights.get(f)
            if row is not None and len(row) > n_cls:
                v = (1.0 + math.log(cnt)) * float(row[n_cls])
                norm_sq += v * v
                active.append((row, v))
        if norm_sq > 0.0:
            has_ml_signal = True
            inv = 1.0 / math.sqrt(norm_sq)
            for row, v in active:
                x = v * inv
                for c in range(n_cls):
                    logits[c] += float(row[c]) * x

    # Explicit Darja / Arabizi / Emoji cue boost (word-boundary & clitic aware)
    norm_txt = _RE_TASHKEEL.sub('', text.lower())
    norm_txt = re.sub(r'[أإآ]', 'ا', norm_txt).replace('ة', 'ه').replace('ى', 'ي')
    matched_cues: List[str] = []
    cue_counts: Dict[str, int] = {}
    for idx, cls_name in enumerate(classes):
        cues = _EMOTION_CUES.get(cls_name, ())
        for cue in cues:
            c_norm = _RE_TASHKEEL.sub('', cue.lower())
            c_norm = re.sub(r'[أإآ]', 'ا', c_norm).replace('ة', 'ه').replace('ى', 'ي')
            if c_norm not in norm_txt:
                continue
            if not _RE_LETTER.search(c_norm) or c_norm in ('هههه', 'haha'):
                is_hit = True
            elif re.search(r'[a-zA-Z]', c_norm):
                is_hit = bool(re.search(rf'(?<![a-zA-Z0-9]){re.escape(c_norm)}(?![a-zA-Z0-9])', norm_txt))
            else:
                is_hit = bool(re.search(rf'(?<![\u0600-\u06FFa-zA-Z0-9])(?:وال|بال|ال|و|ف|ب)?{re.escape(c_norm)}(?![\u0600-\u06FFa-zA-Z0-9])', norm_txt))
            if is_hit:
                matched_cues.append(cue)
                cue_counts[cls_name] = cue_counts.get(cls_name, 0) + 1
                logits[idx] += 1.65

    if not has_ml_signal and not matched_cues:
        empty_scores = {c: (1.0 if c == 'NEUTRAL' else 0.0) for c in classes}
        return EmotionResult(emotion='NEUTRAL', confidence=1.0, scores=empty_scores, sentiment_hint='NEUTRAL')

    max_l = max(logits)
    exps = [math.exp(max(-40.0, l - max_l)) for l in logits]
    tot = sum(exps) or 1.0
    probs = [e / tot for e in exps]
    scores = {classes[i]: round(probs[i], 4) for i in range(n_cls)}

    ranked = sorted(range(n_cls), key=lambda i: probs[i], reverse=True)
    best_i = ranked[0]
    best_emotion = classes[best_i]
    second_emotion = classes[ranked[1]] if len(ranked) > 1 and probs[ranked[1]] >= 0.15 else None

    if best_emotion in ('JOY', 'LOVE', 'OPTIMISM', 'TRUST'):
        hint: Literal['POSITIVE', 'NEGATIVE', 'NEUTRAL'] = 'POSITIVE'
    elif best_emotion in ('SADNESS', 'ANGER', 'DISGUST', 'FEAR'):
        hint = 'NEGATIVE'
    else:
        hint = 'NEUTRAL'

    return EmotionResult(
        emotion=best_emotion,  # type: ignore[arg-type]
        confidence=round(probs[best_i], 4),
        scores=scores,
        secondary_emotion=second_emotion,
        matched_cues=matched_cues[:8],
        sentiment_hint=hint,
    )
