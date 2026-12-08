"""Sentiment analysis for Algerian Darja text (Hybrid Linguistic Rules + 55K-trained ML Model)."""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Tuple

from .arabizi import arabizi_to_arabic
from .stopwords import tokenize


_DATA_DIR = Path(__file__).parent / 'data'
_lexicon: Optional[Dict[str, Any]] = None
_sentiment_model: Optional[Dict[str, Any]] = None

NEGATION_FLIP_FACTOR = -0.8
CIRCUMFIX_NEGATION_FACTOR = -0.8

_ARABIC_PREFIXES = ['\u0628\u0627\u0644', '\u0648\u0627\u0644', '\u0641\u0627\u0644', '\u0643\u0627\u0644', '\u0627\u0644', '\u0648', '\u0628', '\u0644', '\u0641', '\u0643']
_ARABIC_SUFFIXES = ['\u064A\u0646', '\u0627\u062A', '\u0629', '\u0647']

_RE_URL = re.compile(r'https?://\S+|@\w+')
_RE_TASH = re.compile(r'[\u064B-\u065F\u0670\u0640]')
_RE_ALEF = re.compile(r'[\u0623\u0625\u0622]')
_RE_ELONG = re.compile(r'(.)\1{2,}')
_RE_ML_TOK = re.compile(r'[a-zA-Z0-9\u0621-\u064A\u0671-\u06D3]+|[\U0001F300-\U0001FAFF\u2600-\u27BF]+')
_RE_ML_TOK_V3 = re.compile(r'[a-zA-Z0-9\u0621-\u064A\u0671-\u06D3]+|[\U0001F300-\U0001FAFF\u2600-\u27BF]')
_RE_HAS_LETTER = re.compile(r'[a-zA-Z\u0621-\u064A\u0671-\u06D3]')
_RE_LATIN_ANY = re.compile(r'[a-zA-Z]')
_ML_NEG_MARKERS = {'ما', 'مش', 'ماشي', 'مشي', 'مو', 'موش', 'ماش', 'لا', 'ماكاش', 'مكاش', 'والو', 'غير', 'بدون', 'بلا', 'لم', 'لن', 'ma', 'machi', 'mechi', 'mchi', 'makach', 'pas', 'non', 'jamais', 'rien', 'sans', 'wala', 'walou', 'walo'}
_EMO_GROUPS: Dict[str, str] = {
    '😂': 'emo:laugh', '🤣': 'emo:laugh', '😆': 'emo:laugh', '😁': 'emo:pos', '😊': 'emo:pos',
    '😍': 'emo:love', '❤️': 'emo:love', '♥': 'emo:love', '💕': 'emo:love', '💖': 'emo:love', '💘': 'emo:love',
    '🌹': 'emo:pos', '👏': 'emo:pos', '👍': 'emo:pos', '🔥': 'emo:pos', '🎉': 'emo:pos', '💯': 'emo:pos',
    '😔': 'emo:sad', '😞': 'emo:sad', '😢': 'emo:sad', '😭': 'emo:sad', '💔': 'emo:sad',
    '😡': 'emo:angry', '🤬': 'emo:angry', '👎': 'emo:neg', '😒': 'emo:neg', '🙄': 'emo:neg', '🤮': 'emo:neg',
    '😱': 'emo:fear', '😨': 'emo:fear', '😰': 'emo:fear', '😲': 'emo:surprise', '😮': 'emo:surprise',
}
_CONTRAST_MARKERS = {'بصح', 'لكن', 'bessah', 'bsah', 'mais', 'malgre'}

SentimentLabel = Literal['POSITIVE', 'NEGATIVE', 'NEUTRAL', 'MIXED']
SentimentMode = Literal['hybrid', 'lexicon', 'ml']


@dataclass
class SarcasmResult:
    is_sarcastic: bool
    confidence: float
    reason: Optional[str] = None
    praise_markers: List[str] = field(default_factory=list)
    contrast_markers: List[str] = field(default_factory=list)


@dataclass
class SentimentResult:
    score: float
    label: SentimentLabel
    positive_tokens: List[str] = field(default_factory=list)
    negative_tokens: List[str] = field(default_factory=list)
    negated: bool = False
    method: str = 'lexicon'
    probabilities: Optional[Dict[str, float]] = None
    sarcastic: bool = False


_SARCASM_PRAISE = (
    'يعطيكم الصحه', 'يعطيك الصحه', 'ما شاء الله', 'ماشاء الله', 'تبارك الله', 'ربي يبارك',
    'برافو', 'هايله', 'هايل', 'روعه', 'ممتازه', 'صحيتو', 'ميرسي', 'شكرا',
    'bravo', 'merci', 'super', 'parfait', 'chapeau', 'hayla', 'hayel',
)
_SARCASM_FAILURE = (
    'زيرو', 'صفر', '0/10', 'نستناو', 'نستني', 'سمانه', 'سمانتين', 'شهر',
    'ما يرد', 'ما يردوش', 'ما رديتوش', 'ما وصلتش', 'ما لحقتش',
    'مكسره', 'مكسر', 'خاسر', 'خاسره', 'خرده', 'كارثه', 'فضيحه', 'تبهديله', 'مسخره',
    'سرقه', 'سراقين', 'نصاب', 'بلوكي', 'روطار',
    'retard', 'zero', 'khorda', 'casse', 'arnaque', 'catastrophe', 'nul', 'bloque',
    'ma wesletch', 'ma radditoch', 'service zero',
)
_SARCASM_IRONY = ('زعما', 'زعمة', 'za3ma', 'zaama', 'من نيتكم', 'من نيتك', 'يا حسراه')
_SARCASM_EMOJIS = ('😂', '🤣', '🙄', '😒', '🤡', '💀', '👏')


def _sarcasm_norm(text: str) -> str:
    t = _RE_TASH.sub('', text.lower())
    t = _RE_ALEF.sub('ا', t).replace('ة', 'ه').replace('ى', 'ي')
    return re.sub(r'\s+', ' ', t).strip()


def _sarcasm_has_term(norm_text: str, term: str) -> bool:
    if not term:
        return False
    if not _RE_HAS_LETTER.search(term):
        return term in norm_text
    esc = re.escape(term)
    if _RE_LATIN_ANY.search(term):
        return bool(re.search(rf'(?<![a-zA-Z0-9]){esc}(?![a-zA-Z0-9])', norm_text))
    return bool(re.search(rf'(?<![\u0600-\u06FFa-zA-Z0-9])(?:وال|بال|ال|و|ف|ب)?{esc}(?![\u0600-\u06FFa-zA-Z0-9])', norm_text))


def detect_sarcasm(text: str) -> SarcasmResult:
    """Detect Algerian Darja sarcasm / ironic praise masking service failure or mockery."""
    if not text or not text.strip():
        return SarcasmResult(is_sarcastic=False, confidence=0.0)

    norm = _sarcasm_norm(text)
    praise_hits = [p for p in _SARCASM_PRAISE if _sarcasm_has_term(norm, p)]
    fail_hits = [f for f in _SARCASM_FAILURE if _sarcasm_has_term(norm, f)]
    irony_hits = [ir for ir in _SARCASM_IRONY if _sarcasm_has_term(norm, ir)]
    emoji_hits = [em for em in _SARCASM_EMOJIS if em in text]

    if praise_hits and fail_hits:
        conf = min(0.96, round(0.80 + 0.06 * (len(praise_hits) + len(fail_hits)) + (0.05 if emoji_hits else 0.0), 2))
        return SarcasmResult(
            is_sarcastic=True,
            confidence=conf,
            reason='PRAISE_FAILURE_CONTRAST',
            praise_markers=praise_hits[:4],
            contrast_markers=(fail_hits + emoji_hits)[:5],
        )

    if irony_hits and (praise_hits or fail_hits) and (emoji_hits or fail_hits):
        return SarcasmResult(
            is_sarcastic=True,
            confidence=0.84,
            reason='IRONY_MARKER_CONTRAST',
            praise_markers=(praise_hits + irony_hits)[:4],
            contrast_markers=(fail_hits + emoji_hits)[:4],
        )

    if fail_hits and emoji_hits and any(em in ('😂', '🤣', '👏', '🙄', '🤡') for em in emoji_hits):
        return SarcasmResult(
            is_sarcastic=True,
            confidence=0.78,
            reason='MOCKING_EMOJI_WITH_FAILURE',
            praise_markers=emoji_hits[:3],
            contrast_markers=fail_hits[:4],
        )

    return SarcasmResult(is_sarcastic=False, confidence=0.0)


def _load_lexicon() -> Dict[str, Any]:
    global _lexicon
    if _lexicon is not None:
        return _lexicon
    lexicon_path = _DATA_DIR / 'lexicon.json'
    with open(lexicon_path, 'r', encoding='utf-8') as f:
        _lexicon = json.load(f)
    return _lexicon


def _load_sentiment_model() -> Optional[Dict[str, Any]]:
    global _sentiment_model
    if _sentiment_model is not None:
        return _sentiment_model
    model_path = _DATA_DIR / 'sentiment_model.json'
    if model_path.exists():
        try:
            with open(model_path, 'r', encoding='utf-8') as f:
                _sentiment_model = json.load(f)
                return _sentiment_model
        except Exception:
            return None
    return None


def _strip_arabic_prefix(token: str) -> Optional[str]:
    for prefix in _ARABIC_PREFIXES:
        if token.startswith(prefix) and len(token) > len(prefix) + 1:
            return token[len(prefix):]
    return None


def _strip_arabic_suffix(token: str) -> Optional[str]:
    for suffix in _ARABIC_SUFFIXES:
        if token.endswith(suffix) and len(token) > len(suffix) + 1:
            return token[:-len(suffix)]
    return None


def _check_lexicon_direct(
    word: str,
    lexicon: Dict[str, Any],
    custom_positive: Optional[Dict[str, float]] = None,
    custom_negative: Optional[Dict[str, float]] = None,
) -> Optional[float]:
    lower = word.lower()
    if custom_positive:
        if word in custom_positive:
            return custom_positive[word]
        if lower in custom_positive:
            return custom_positive[lower]
    if custom_negative:
        if word in custom_negative:
            return custom_negative[word]
        if lower in custom_negative:
            return custom_negative[lower]

    positive: Dict[str, float] = lexicon['positive']
    negative: Dict[str, float] = lexicon['negative']

    if word in positive:
        return positive[word]
    if lower in positive:
        return positive[lower]
    if word in negative:
        return negative[word]
    if lower in negative:
        return negative[lower]
    return None


def _lookup_score(
    token: str,
    lexicon: Dict[str, Any],
    custom_positive: Optional[Dict[str, float]] = None,
    custom_negative: Optional[Dict[str, float]] = None,
) -> Optional[float]:
    direct = _check_lexicon_direct(token, lexicon, custom_positive, custom_negative)
    if direct is not None:
        return direct

    stripped_prefix = _strip_arabic_prefix(token)
    if stripped_prefix:
        score = _check_lexicon_direct(stripped_prefix, lexicon, custom_positive, custom_negative)
        if score is not None:
            return score

    stripped_suffix = _strip_arabic_suffix(token)
    if stripped_suffix:
        score = _check_lexicon_direct(stripped_suffix, lexicon, custom_positive, custom_negative)
        if score is not None:
            return score

    if stripped_prefix:
        stripped_both = _strip_arabic_suffix(stripped_prefix)
        if stripped_both:
            score = _check_lexicon_direct(stripped_both, lexicon, custom_positive, custom_negative)
            if score is not None:
                return score

    return None


def _get_intensifier_multiplier(token: str, lexicon: Dict[str, Any]) -> Optional[float]:
    lower = token.lower()
    intensifiers: Dict[str, float] = lexicon['intensifiers']
    if token in intensifiers:
        return intensifiers[token]
    if lower in intensifiers:
        return intensifiers[lower]
    return None


def _is_negator(token: str, lexicon: Dict[str, Any]) -> bool:
    lower = token.lower()
    negators: List[str] = lexicon['negators']
    return token in negators or lower in negators


def _determine_label(
    score: float,
    positive_count: int,
    negative_count: int,
) -> SentimentLabel:
    if positive_count > 0 and negative_count > 0:
        return 'MIXED'
    if score > 0.05:
        return 'POSITIVE'
    if score < -0.05:
        return 'NEGATIVE'
    return 'NEUTRAL'


def _extract_ml_features_v3(text: str, use_v4: bool = False) -> Dict[str, float]:
    t = _RE_URL.sub(' ', text.lower())
    t = _RE_TASH.sub('', t)
    t = _RE_ALEF.sub('\u0627', t).replace('\u0629', '\u0647').replace('\u0649', '\u064A')
    t = _RE_ELONG.sub(r'\1\1', t)
    toks = _RE_ML_TOK_V3.findall(t)
    feats: Dict[str, float] = {}

    def add_feat(k: str, val: float) -> None:
        feats[k] = feats.get(k, 0.0) + val

    n = len(toks)
    for i, tok in enumerate(toks):
        add_feat(tok, 1.0)
        if use_v4 and tok in _EMO_GROUPS:
            add_feat(_EMO_GROUPS[tok], 1.2)
        if i > 0 and toks[i - 1] in _ML_NEG_MARKERS:
            add_feat(f'neg:{tok}', 1.0)
        if i > 1 and toks[i - 2] in _ML_NEG_MARKERS:
            add_feat(f'neg:{tok}', 0.6)
        if tok.startswith('ما') and (tok.endswith('ش') or tok.endswith('تش')) and len(tok) >= 5:
            add_feat(f'neg:{tok[2:-1]}', 1.0)
        if tok.startswith('ma') and tok.endswith('ch') and len(tok) >= 5:
            add_feat(f'neg:{tok[2:-2]}', 1.0)

    for i in range(n - 1):
        add_feat(f'{toks[i]}_{toks[i + 1]}', 1.0)

    if use_v4 and _RE_LATIN_ANY.search(t):
        ar_txt = _RE_URL.sub(' ', arabizi_to_arabic(text).lower())
        ar_txt = _RE_ALEF.sub('\u0627', _RE_TASH.sub('', ar_txt)).replace('\u0629', '\u0647').replace('\u0649', '\u064A')
        ar_toks = [x for x in _RE_ML_TOK_V3.findall(ar_txt) if any('\u0600' <= c <= '\u06FF' for c in x)]
        for i, atok in enumerate(ar_toks):
            if atok not in feats:
                add_feat(atok, 0.65)
            if i > 0 and ar_toks[i - 1] in _ML_NEG_MARKERS:
                add_feat(f'neg:{atok}', 0.65)

    for w in toks:
        if not _RE_HAS_LETTER.search(w):
            continue
        lw = len(w)
        if lw >= 3:
            padded = f'<{w}>'
            lp = len(padded)
            for j in range(lp - 2):
                add_feat(f'c3:{padded[j:j + 3]}', 0.7)
            if lw >= 4:
                for j in range(lp - 3):
                    add_feat(f'c4:{padded[j:j + 4]}', 0.7)
            if use_v4 and lw >= 5:
                for j in range(lp - 4):
                    add_feat(f'c5:{padded[j:j + 5]}', 0.55)
    return feats


def _extract_ml_features(text: str) -> List[str]:
    t = _RE_URL.sub(' ', text.lower())
    t = _RE_TASH.sub('', t)
    t = _RE_ALEF.sub('\u0627', t).replace('\u0629', '\u0647').replace('\u0649', '\u064A')
    t = _RE_ELONG.sub(r'\1\1', t)
    toks = _RE_ML_TOK.findall(t)
    feats = list(toks)
    for i in range(len(toks) - 1):
        feats.append(f'{toks[i]}_{toks[i + 1]}')
    for w in toks:
        if len(w) >= 5 and w.isalpha():
            feats.append(f'p3:{w[:3]}')
            feats.append(f's3:{w[-3:]}')
    return feats


def _predict_ml_sentiment(text: str) -> Optional[Tuple[SentimentLabel, float, Dict[str, float], List[str], List[str]]]:
    model = _load_sentiment_model()
    if not model:
        return None
    priors = model.get('priors')
    weights = model.get('weights')
    if not priors or not weights:
        return None

    scores = [float(priors[0]), float(priors[1]), float(priors[2])]
    matched_pos: List[str] = []
    matched_neg: List[str] = []
    hits = 0

    if model.get('algorithm') == 'tfidf_logreg':
        is_v4 = str(model.get('version', '3.0')).startswith('4')
        feat_counts = _extract_ml_features_v3(text, use_v4=is_v4)
        if not feat_counts:
            return None
        active: List[Tuple[List[float], float, str]] = []
        norm_sq = 0.0
        for f, cnt in feat_counts.items():
            w = weights.get(f)
            if w is not None and len(w) >= 4:
                hits += 1
                v = (1.0 + math.log(cnt)) * float(w[3])
                norm_sq += v * v
                active.append((w, v, f))
        if hits == 0 or norm_sq <= 0.0:
            return None
        inv_norm = 1.0 / math.sqrt(norm_sq)
        for w, v, f in active:
            x = v * inv_norm
            scores[0] += float(w[0]) * x
            scores[1] += float(w[1]) * x
            scores[2] += float(w[2]) * x
            if '_' not in f and not f.startswith(('c3:', 'c4:', 'c5:', 'neg:', 'emo:')):
                if w[2] - w[0] > 0.8 and f not in matched_pos:
                    matched_pos.append(f)
                elif w[0] - w[2] > 0.8 and f not in matched_neg:
                    matched_neg.append(f)
    else:
        feats = _extract_ml_features(text)
        if not feats:
            return None
        for f in feats:
            w = weights.get(f)
            if w is not None:
                hits += 1
                scores[0] += w[0]
                scores[1] += w[1]
                scores[2] += w[2]
                if '_' not in f and not f.startswith(('p3:', 's3:')):
                    if w[2] - w[0] > 0.4 and f not in matched_pos:
                        matched_pos.append(f)
                    elif w[0] - w[2] > 0.4 and f not in matched_neg:
                        matched_neg.append(f)
        if hits == 0:
            return None

    max_s = max(scores)
    exps = [math.exp(max(-50.0, s - max_s)) for s in scores]
    total_e = sum(exps) or 1.0
    probs = [e / total_e for e in exps]
    prob_dict = {
        'NEGATIVE': round(probs[0], 4),
        'NEUTRAL': round(probs[1], 4),
        'POSITIVE': round(probs[2], 4),
    }

    if probs[2] >= probs[0] and probs[2] >= probs[1]:
        pred_label: SentimentLabel = 'POSITIVE'
    elif probs[0] >= probs[2] and probs[0] >= probs[1]:
        pred_label = 'NEGATIVE'
    else:
        pred_label = 'NEUTRAL'

    polarity = round(max(-1.0, min(1.0, probs[2] - probs[0])), 2)
    return pred_label, polarity, prob_dict, matched_pos[:6], matched_neg[:6]


def _scan_phrase_matches(
    tokens: List[str],
    lexicon: Dict[str, Any],
    custom_positive: Optional[Dict[str, float]] = None,
    custom_negative: Optional[Dict[str, float]] = None,
) -> Tuple[List[Tuple[int, int, str, float]], set[int]]:
    """Match multi-word lexicon phrases across token slices without double counting."""
    phrase_map: Dict[str, float] = {}
    for src in (lexicon['positive'], lexicon['negative']):
        for k, v in src.items():
            if ' ' in k:
                phrase_map[k.lower()] = float(v)
    if custom_positive:
        for k, v in custom_positive.items():
            if ' ' in k:
                phrase_map[k.lower()] = float(v)
    if custom_negative:
        for k, v in custom_negative.items():
            if ' ' in k:
                phrase_map[k.lower()] = float(v)

    if not phrase_map or len(tokens) < 2:
        return [], set()

    lower_tokens = [t.lower() for t in tokens]
    matches: List[Tuple[int, int, str, float]] = []
    covered: set[int] = set()

    n = len(lower_tokens)
    for window in (4, 3, 2):
        for i in range(0, n - window + 1):
            if any(idx in covered for idx in range(i, i + window)):
                continue
            cand = ' '.join(lower_tokens[i:i + window])
            if cand in phrase_map:
                matches.append((i, i + window, ' '.join(tokens[i:i + window]), phrase_map[cand]))
                covered.update(range(i, i + window))

    return matches, covered


def analyze_sentiment(
    text: str,
    mode: SentimentMode = 'hybrid',
    custom_positive: Optional[Dict[str, float]] = None,
    custom_negative: Optional[Dict[str, float]] = None,
) -> SentimentResult:
    """Analyze sentiment of Algerian Darja text.

    Supports three modes:
    - 'hybrid' (default): linguistic lexicon + circumfix negation + 55K-trained ML fallback
    - 'lexicon': pure deterministic rule/lexicon engine
    - 'ml': trained zero-dependency statistical classifier (55K+ real Algerian texts)
    """
    if not text:
        return SentimentResult(score=0.0, label='NEUTRAL', method=mode)

    if mode == 'ml':
        ml_res = _predict_ml_sentiment(text)
        if ml_res:
            ml_label, ml_score, probs, m_pos, m_neg = ml_res
            return SentimentResult(
                score=ml_score,
                label=ml_label,
                positive_tokens=m_pos,
                negative_tokens=m_neg,
                negated=False,
                method='ml',
                probabilities=probs,
            )
        return SentimentResult(score=0.0, label='NEUTRAL', method='ml')

    lexicon = _load_lexicon()
    result = tokenize(text)
    tokens = result.tokens
    negations = result.negations

    positive_tokens: List[str] = []
    negative_tokens: List[str] = []
    total_score = 0.0
    scored_count = 0
    has_negation = False

    # 1. Multi-word lexicon phrase matches first
    phrase_matches, covered_indices = _scan_phrase_matches(tokens, lexicon, custom_positive, custom_negative)
    for start_i, end_i, phrase_str, p_score in phrase_matches:
        prev_token = tokens[start_i - 1] if start_i > 0 else None
        if prev_token is not None and _is_negator(prev_token, lexicon):
            p_score *= NEGATION_FLIP_FACTOR
            has_negation = True
        next_token = tokens[end_i] if end_i < len(tokens) else None
        if next_token is not None:
            mult = _get_intensifier_multiplier(next_token, lexicon)
            if mult is not None:
                p_score *= mult
        total_score += p_score
        scored_count += 1
        if p_score > 0:
            positive_tokens.append(phrase_str)
        elif p_score < 0:
            negative_tokens.append(phrase_str)

    # 2. Unigram + circumfix negation + intensifiers
    circumfix_originals = {n.original for n in negations if n.negated}

    for i, token in enumerate(tokens):
        if i in covered_indices:
            continue

        if token in circumfix_originals:
            has_negation = True
            neg_info = next((n for n in negations if n.original == token), None)
            if neg_info is not None:
                root_score = _lookup_score(neg_info.root, lexicon, custom_positive, custom_negative)
                if root_score is not None:
                    flipped = root_score * CIRCUMFIX_NEGATION_FACTOR
                    total_score += flipped
                    scored_count += 1
                    if flipped > 0:
                        positive_tokens.append(token)
                    else:
                        negative_tokens.append(token)
                    continue

        score = _lookup_score(token, lexicon, custom_positive, custom_negative)
        if score is None:
            continue

        prev_token = tokens[i - 1] if i > 0 else None
        if prev_token is not None and _is_negator(prev_token, lexicon):
            score = score * NEGATION_FLIP_FACTOR
            has_negation = True

        next_token = tokens[i + 1] if i + 1 < len(tokens) else None
        if next_token is not None:
            intensifier = _get_intensifier_multiplier(next_token, lexicon)
            if intensifier is not None:
                score = score * intensifier

        if prev_token is not None:
            intensifier = _get_intensifier_multiplier(prev_token, lexicon)
            if intensifier is not None and not _is_negator(prev_token, lexicon):
                score = score * intensifier

        total_score += score
        scored_count += 1

        if score > 0:
            positive_tokens.append(token)
        elif score < 0:
            negative_tokens.append(token)

    custom_keys = list(custom_positive or ()) + list(custom_negative or ())
    text_low = text.lower() if custom_keys else ''
    has_custom_hit = any(k.lower() in text_low for k in custom_keys) if custom_keys else False

    sarcasm = detect_sarcasm(text)
    ml_res = _predict_ml_sentiment(text) if mode == 'hybrid' else None
    ml_probs = ml_res[2] if ml_res else None

    if sarcasm.is_sarcastic and not has_custom_hit:
        sarc_score = round(-max(0.65, min(0.95, sarcasm.confidence)), 2)
        return SentimentResult(
            score=sarc_score,
            label='NEGATIVE',
            positive_tokens=positive_tokens,
            negative_tokens=list(dict.fromkeys(negative_tokens + sarcasm.contrast_markers)),
            negated=has_negation,
            method='sarcasm_guard',
            probabilities=ml_probs,
            sarcastic=True,
        )

    if mode == 'hybrid' and ml_res is not None and not has_custom_hit:
        ml_label, ml_score, probs, m_pos, m_neg = ml_res
        lower_toks = {t.lower() for t in tokens}
        has_contrast = bool(lower_toks & _CONTRAST_MARKERS)

        if positive_tokens and negative_tokens and (
            (has_contrast and len(tokens) <= 20) or (len(tokens) <= 6 and abs(ml_score) < 0.35)
        ):
            mix_score = max(-1.0, min(1.0, total_score / scored_count)) if scored_count > 0 else 0.0
            return SentimentResult(
                score=round(mix_score * 100) / 100,
                label='MIXED',
                positive_tokens=positive_tokens,
                negative_tokens=negative_tokens,
                negated=has_negation,
                method='hybrid',
                probabilities=probs,
            )

        if has_negation and scored_count > 0 and len(tokens) <= 4:
            neg_score = max(-1.0, min(1.0, total_score / scored_count))
            return SentimentResult(
                score=round(neg_score * 100) / 100,
                label=_determine_label(neg_score, len(positive_tokens), len(negative_tokens)),
                positive_tokens=positive_tokens,
                negative_tokens=negative_tokens,
                negated=True,
                method='hybrid',
                probabilities=probs,
            )

        if scored_count == 0:
            if ml_label != 'NEUTRAL' and abs(ml_score) >= 0.05:
                return SentimentResult(
                    score=ml_score,
                    label=ml_label,
                    positive_tokens=m_pos,
                    negative_tokens=m_neg,
                    negated=has_negation,
                    method='ml',
                    probabilities=probs,
                )
            return SentimentResult(
                score=0.0,
                label='NEUTRAL',
                negated=has_negation,
                method='hybrid',
                probabilities=probs,
            )

        lex_avg = total_score / scored_count
        if len(tokens) <= 3:
            lex_w = 2.6
        elif ml_label == 'NEUTRAL' and abs(lex_avg) < 0.65:
            lex_w = 0.0
        else:
            lex_w = 0.45 * min(scored_count, 3) / 2.0
        s_neg = math.log(max(probs['NEGATIVE'], 1e-6)) + (-lex_avg * lex_w if lex_avg < 0 else 0.0)
        s_neu = math.log(max(probs['NEUTRAL'], 1e-6))
        s_pos = math.log(max(probs['POSITIVE'], 1e-6)) + (lex_avg * lex_w if lex_avg > 0 else 0.0)

        max_f = max(s_neg, s_neu, s_pos)
        e_neg = math.exp(max(-50.0, s_neg - max_f))
        e_neu = math.exp(max(-50.0, s_neu - max_f))
        e_pos = math.exp(max(-50.0, s_pos - max_f))
        e_sum = (e_neg + e_neu + e_pos) or 1.0
        p_neg, p_neu, p_pos = e_neg / e_sum, e_neu / e_sum, e_pos / e_sum

        if p_pos >= p_neg and p_pos >= p_neu:
            fused_label: SentimentLabel = 'POSITIVE'
        elif p_neg >= p_pos and p_neg >= p_neu:
            fused_label = 'NEGATIVE'
        else:
            fused_label = 'NEUTRAL'

        fused_score = round(max(-1.0, min(1.0, p_pos - p_neg)), 2)
        if len(tokens) <= 3 and fused_label != 'NEUTRAL':
            lex_clipped = max(-1.0, min(1.0, lex_avg))
            if (fused_label == 'POSITIVE' and lex_clipped > 0) or (fused_label == 'NEGATIVE' and lex_clipped < 0):
                fused_score = round((fused_score + lex_clipped) / 2.0, 2)

        return SentimentResult(
            score=fused_score,
            label=fused_label,
            positive_tokens=positive_tokens or m_pos,
            negative_tokens=negative_tokens or m_neg,
            negated=has_negation,
            method='hybrid',
            probabilities={
                'NEGATIVE': round(p_neg, 4),
                'NEUTRAL': round(p_neu, 4),
                'POSITIVE': round(p_pos, 4),
            },
        )

    final_score = max(-1.0, min(1.0, total_score / scored_count)) if scored_count > 0 else 0.0
    final_score = round(final_score * 100) / 100

    label = _determine_label(final_score, len(positive_tokens), len(negative_tokens))

    return SentimentResult(
        score=final_score,
        label=label,
        positive_tokens=positive_tokens,
        negative_tokens=negative_tokens,
        negated=has_negation,
        method='lexicon' if mode == 'lexicon' else 'hybrid',
        probabilities=ml_probs,
    )
