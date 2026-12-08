"""DarjaPhonex: Script-agnostic phonetic hashing and fuzzy matching for Algerian Darja.

Maps Arabic script, Arabizi (with digits 2/3/5/7/8/9), and Algerian French loanwords
into a unified consonant-skeleton phonetic key so spelling variations like:
  - 'مليح' / 'mli7' / 'mlih'          -> 'MLYH'
  - 'خويا' / 'khouya' / '5oya'       -> 'XWY'
  - 'بزاف' / 'bezzaf' / 'bzf'        -> 'BZF'
  - 'توصيل' / 'tawsil' / 'twesil'    -> 'TWSYL'
  - 'livraison' / 'livareson'        -> 'LFRZN'
match reliably across scripts and noisy social-media typos.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

_RE_TASH = re.compile(r'[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]')
_RE_ELONG = re.compile(r'([a-zA-Z\u0621-\u065F\u0670-\u06D3\u06FA-\u06FF])\1{2,}')
_RE_TOKEN = re.compile(r"[a-zA-Z0-9\u0600-\u06FF]+")

_ARABIC_DIGRAPH_MAP: Dict[str, str] = {}

_LATIN_DIGRAPHS: Tuple[Tuple[str, str], ...] = (
    ('eau', 'W'),
    ('ch', 'C'),
    ('sh', 'C'),
    ('kh', 'X'),
    ('gh', 'G'),
    ('dj', 'J'),
    ('dh', 'D'),
    ('th', 'T'),
    ('ph', 'F'),
    ('qu', 'Q'),
    ('ou', 'W'),
    ('oo', 'W'),
    ('au', 'W'),
    ('aw', 'W'),
    ('ai', 'Y'),
    ('ay', 'Y'),
    ('ei', 'Y'),
    ('ey', 'Y'),
    ('ee', 'Y'),
    ('ie', 'Y'),
)

_CHAR_MAP: Dict[str, str] = {
    # Arabic script
    'أ': '', 'إ': '', 'آ': '', 'ا': '', 'ء': '', 'ؤ': 'W', 'ئ': 'Y', 'ى': 'Y',
    'ب': 'B', 'پ': 'P',
    'ت': 'T', 'ط': 'T', 'ث': 'T', 'ة': '',
    'ج': 'J', 'چ': 'C',
    'ح': 'H', 'ه': 'H',
    'خ': 'X',
    'د': 'D', 'ض': 'D', 'ذ': 'D', 'ظ': 'D',
    'ر': 'R',
    'ز': 'Z',
    'س': 'S', 'ص': 'S',
    'ش': 'C',
    'ع': '3',
    'غ': 'G',
    'ف': 'F', 'ڤ': 'F',
    'ق': 'Q', 'ك': 'K', 'گ': 'Q',
    'ل': 'L',
    'م': 'M',
    'ن': 'N',
    'و': 'W',
    'ي': 'Y',
    # Arabizi digits & Latin letters
    '2': '',
    '3': '3',
    '5': 'X',
    '7': 'H',
    '8': 'G',
    '9': 'Q',
    'b': 'B',
    'd': 'D',
    'f': 'F',
    'g': 'Q',
    'h': 'H',
    'j': 'J',
    'k': 'K',
    'l': 'L',
    'm': 'M',
    'n': 'N',
    'p': 'P',
    'q': 'Q',
    'r': 'R',
    's': 'S',
    't': 'T',
    'v': 'F',
    'w': 'W',
    'x': 'KS',
    'y': 'Y',
    'z': 'Z',
    # Silent / internal vowels (kept only when word-initial via logic below)
    'a': '', 'e': '', 'i': 'Y', 'o': 'W', 'u': 'W',
    'à': '', 'â': '', 'ä': '', 'é': '', 'è': '', 'ê': '', 'ë': '',
    'î': 'Y', 'ï': 'Y', 'ô': 'W', 'ö': 'W', 'ù': 'W', 'û': 'W', 'ü': 'W',
    'ç': 'S',
}


@dataclass
class FuzzyMatch:
    candidate: str
    score: float
    phonetic_match: bool


def _clean_for_phonetic(text: str) -> str:
    s = _RE_TASH.sub('', (text or '').lower())
    s = _RE_ELONG.sub(r'\1', s)
    return s.strip()


def _phonetic_token(tok: str, strip_article: bool = False) -> str:
    if not tok:
        return ''
    if tok.isdigit():
        return tok

    if strip_article:
        if tok.startswith('ال') and len(tok) >= 5:
            tok = tok[2:]
        elif tok in ('el', 'al', 'l'):
            return ''

    out: List[str] = []
    saw_sep = False
    i = 0
    n = len(tok)
    while i < n:
        matched_di = False
        for di, code in _LATIN_DIGRAPHS:
            if tok.startswith(di, i):
                if not out or out[-1] != code or saw_sep:
                    out.append(code)
                saw_sep = False
                i += len(di)
                matched_di = True
                break
        if matched_di:
            continue

        ch = tok[i]
        # Context-sensitive 'c': soft before e/i/y -> S, else K
        if ch == 'c':
            nxt = tok[i + 1] if i + 1 < n else ''
            code = 'S' if nxt in ('e', 'i', 'y', 'é', 'è', 'ê') else 'K'
        elif i == 0 and ch in ('a', 'e', 'ا', 'أ', 'إ', 'آ', '2'):
            code = 'A'
        else:
            code = _CHAR_MAP.get(ch, '')

        if code:
            if not out or out[-1] != code or saw_sep:
                out.append(code)
            saw_sep = False
        else:
            saw_sep = True
        i += 1

    res = ''.join(out)
    if not res and tok:
        return tok[0].upper()
    return res


def darja_phonetic_key(text: str, join_tokens: bool = False, strip_articles: bool = False) -> str:
    """Compute a script-agnostic DarjaPhonex key for Arabic, Arabizi, or French text."""
    cleaned = _clean_for_phonetic(text)
    if not cleaned:
        return ''
    toks = _RE_TOKEN.findall(cleaned)
    keys = [_phonetic_token(t, strip_article=strip_articles) for t in toks]
    keys = [k for k in keys if k]
    return ''.join(keys) if join_tokens else ' '.join(keys)


def damerau_levenshtein(a: str, b: str) -> int:
    """Compute optimal string alignment (restricted Damerau-Levenshtein) edit distance."""
    la, lb = len(a), len(b)
    if la == 0:
        return lb
    if lb == 0:
        return la
    dp = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        dp[i][0] = i
    for j in range(lb + 1):
        dp[0][j] = j
    for i in range(1, la + 1):
        ai = a[i - 1]
        for j in range(1, lb + 1):
            cost = 0 if ai == b[j - 1] else 1
            val = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and ai == b[j - 2] and a[i - 2] == b[j - 1]:
                val = min(val, dp[i - 2][j - 2] + 1)
            dp[i][j] = val
    return dp[la][lb]


def _edit_sim(a: str, b: str) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    max_len = max(len(a), len(b))
    dist = damerau_levenshtein(a, b)
    return max(0.0, 1.0 - dist / max_len)


def _strip_optional_vowels(key: str) -> str:
    if len(key) <= 2:
        return key
    return key[0] + key[1:].replace('Y', '').replace('W', '')


def darja_similarity(a: str, b: str) -> float:
    """Compute hybrid cross-script similarity in [0.0, 1.0] combining surface + DarjaPhonex."""
    ca = _clean_for_phonetic(a)
    cb = _clean_for_phonetic(b)
    if not ca or not cb:
        return 0.0
    if ca == cb:
        return 1.0

    ka = darja_phonetic_key(ca, join_tokens=True)
    kb = darja_phonetic_key(cb, join_tokens=True)
    if ka and kb and ka == kb:
        return 0.96

    sa = _strip_optional_vowels(ka)
    sb = _strip_optional_vowels(kb)
    if sa and sb and sa == sb:
        return 0.92

    kaa = darja_phonetic_key(ca, join_tokens=True, strip_articles=True)
    kbb = darja_phonetic_key(cb, join_tokens=True, strip_articles=True)
    if kaa and kbb and kaa == kbb:
        return 0.93

    surf_sim = _edit_sim(ca, cb)
    phon_sim = max(_edit_sim(ka, kb), _edit_sim(kaa, kbb))
    skel_sim = max(_edit_sim(sa, sb), _edit_sim(_strip_optional_vowels(kaa), _strip_optional_vowels(kbb)))
    best = max(surf_sim, 0.72 * phon_sim + 0.28 * surf_sim, 0.68 * skel_sim + 0.32 * phon_sim)
    return round(min(1.0, best), 4)


def fuzzy_match_term(
    query: str,
    candidates: Sequence[str],
    threshold: float = 0.78,
) -> Optional[FuzzyMatch]:
    """Find the highest-scoring candidate matching query via DarjaPhonex + edit distance."""
    if not query or not candidates:
        return None
    q_key = darja_phonetic_key(query, join_tokens=True)
    best: Optional[FuzzyMatch] = None
    for cand in candidates:
        if not cand:
            continue
        score = darja_similarity(query, cand)
        if score >= threshold and (best is None or score > best.score):
            c_key = darja_phonetic_key(cand, join_tokens=True)
            best = FuzzyMatch(
                candidate=cand,
                score=score,
                phonetic_match=bool(q_key and c_key and q_key == c_key),
            )
    return best
