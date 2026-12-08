"""Bidirectional Arabizi <-> Arabic transliterator with French code-switching awareness."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


_DATA_DIR = Path(__file__).parent / 'data'
_rules: Optional[Dict[str, Any]] = None
_french_whitelist_set: Optional[frozenset[str]] = None
_reverse_overrides: Optional[Dict[str, str]] = None

_SPLIT_PATTERN = re.compile(r'(\s+)')
_ARABIC_START = re.compile(r'^[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]')
_PUNCT_WRAP = re.compile(r'^([^\w\u0600-\u06FF]*)(.*?)([^\w\u0600-\u06FF]*)$')
_TASHKEEL = re.compile(r'[\u064B-\u065F\u0670\u0640]')
_STANDALONE_NUM = re.compile(r'^\d+$')
_LETTER_PATTERN = re.compile(r'[a-zA-Z\u0600-\u06FF]')

# Canonical Arabic -> Arabizi dictionary for natural Algerian spelling
_CANONICAL_AR_TO_AZ: Dict[str, str] = {
    'سلام': 'salam',
    'السلام': 'salam',
    'عليكم': 'alikoum',
    'صباح': 'sbah',
    'مساء': 'msa',
    'الخير': 'lkhir',
    'صافا': 'cv',
    'لاباس': 'labas',
    'الحمد': 'hamdoulah',
    'ان شاء الله': 'nchallah',
    'ما شاء الله': 'machallah',
    'بزاف': 'bezzaf',
    'شوية': 'chwiya',
    'خويا': 'khouya',
    'اختي': 'khti',
    'صاحبي': 'sahbi',
    'خاوتي': 'khouti',
    'واش': 'wach',
    'وش': 'wch',
    'شنو': 'chnou',
    'واشنو': 'wachnou',
    'شوالا': 'chwala',
    'شحال': 'ch7al',
    'بشحال': 'bch7al',
    'قداش': '9dach',
    'بقداش': 'b9dach',
    'علاه': '3lah',
    'علاش': '3lach',
    'كيفاش': 'kifach',
    'وقتاش': 'we9tach',
    'شكون': 'chkoun',
    'وين': 'win',
    'مليح': 'mli7',
    'مليحة': 'mli7a',
    'هايل': 'hayel',
    'هايلة': 'hayla',
    'شابة': 'chaba',
    'شباب': 'chbab',
    'غايا': 'ghaya',
    'باهي': 'bahi',
    'عيان': '3ayan',
    'عيانة': '3ayana',
    'غالي': 'ghali',
    'غالية': 'ghalya',
    'رخيص': 'rkhis',
    'معليش': 'ma3lich',
    'بصح': 'bessah',
    'برك': 'bark',
    'والو': 'walou',
    'ديما': 'dima',
    'جامي': 'jamais',
    'درك': 'drk',
    'ضرك': 'drk',
    'دروك': 'dork',
    'غدوة': 'ghodwa',
    'ليوما': 'lyoum',
    'البارح': 'lbareh',
    'كاين': 'kayen',
    'كاينة': 'kayna',
    'ماكاش': 'makach',
    'مكانش': 'makach',
    'ماشي': 'machi',
    'راني': 'rani',
    'راك': 'rak',
    'راكي': 'raki',
    'راهو': 'raho',
    'راها': 'raha',
    'حاب': '7ab',
    'حبيت': '7abit',
    'باغي': 'baghi',
    'نشري': 'nchri',
    'شريت': 'chrit',
    'نكوموندي': 'ncommandi',
    'كوموندي': 'commandi',
    'توصيل': 'tawsil',
    'للدار': 'ldar',
    'دار': 'dar',
    'بصحتك': 'bsa7tek',
    'صحيت': 'sa7it',
    'صحة': 'sa7a',
    'عيشك': '3aychek',
    'يعيشك': 'y3aychek',
    'يعطيك': 'ya3tik',
    'مرحبا': 'marhba',
    'بيك': 'bik',
    'ربي': 'rabi',
    'يحفظك': 'ya7fdhek',
    'يبارك': 'ybarek',
    'والله': 'wallah',
    'سومة': 'souma',
    'السومة': 'souma',
    'سلعة': 'sel3a',
    'حبة': '7ba',
    'حبات': '7bat',
    'زوج': 'zouj',
    'دراهم': 'drahem',
    'مليون': 'melyoun',
    'ملاين': 'mlayen',
    'ملايين': 'mlayen',
    'مليار': 'melyar',
    'دورو': 'doro',
    'الجزائر': 'dzayer',
    'دزاير': 'dzayer',
    'وهران': 'wahran',
    'قسنطينة': 'constantine',
    'تاع': 'ta3',
    'نتاع': 'nta3',
    'باش': 'bach',
    'كيما': 'kima',
    'عندي': '3andi',
    'عندك': '3andek',
    'عندكم': '3andkom',
    'قولي': '9olli',
    'قالي': '9ali',
    'شوف': 'chouf',
    'اسمع': 'asma3',
    'ارواح': 'arwah',
    'فهمت': 'fhamt',
    'مافهمتش': 'mafhamtch',
    'مريقل': 'mrigel',
    'مريڤل': 'mrigel',
    'مريقلة': 'mrigla',
    'قاع': 'ga3',
    'ڨاع': 'ga3',
    'كولشي': 'koulchi',
    'انا': 'ana',
    'نتا': 'nta',
    'نتي': 'nti',
    'حنا': '7na',
    'هوما': 'houma',
    'هادا': 'hada',
    'هادي': 'hadi',
    'هادو': 'hadou',
    'لا': 'la',
    'ايه': 'eyh',
    'واه': 'wah',
    'خردة': 'khorda',
    'سراقين': 'sera9in',
    'حشيتوهالي': '7chawhali',
}

_AR_CHAR_TO_AZ: Dict[str, str] = {
    'أ': 'a', 'إ': 'i', 'آ': 'a', 'ا': 'a', 'ء': '2', 'ؤ': 'w', 'ئ': 'y', 'ى': 'a',
    'ب': 'b', 'پ': 'p',
    'ت': 't', 'ة': 'a', 'ث': 'th',
    'ج': 'dj', 'چ': 'tch',
    'ح': '7', 'خ': 'kh',
    'د': 'd', 'ذ': 'dh',
    'ر': 'r', 'ز': 'z',
    'س': 's', 'ش': 'ch',
    'ص': 's', 'ض': 'd',
    'ط': 't', 'ظ': 'dh',
    'ع': '3', 'غ': 'gh',
    'ف': 'f', 'ڤ': 'g', 'گ': 'g',
    'ق': '9', 'ك': 'k',
    'ل': 'l', 'م': 'm', 'ن': 'n',
    'ه': 'h',
    'و': 'ou',
    'ي': 'i',
}


class ArabiziOptions:
    __slots__ = ('preserve_french',)

    def __init__(self, preserve_french: bool = True) -> None:
        self.preserve_french = preserve_french


def _load_rules() -> Dict[str, Any]:
    global _rules, _french_whitelist_set
    if _rules is not None:
        return _rules
    rules_path = _DATA_DIR / 'arabizi_rules.json'
    with open(rules_path, 'r', encoding='utf-8') as f:
        _rules = json.load(f)
    _french_whitelist_set = frozenset(_rules.get('french_whitelist', ()))
    return _rules


def _load_reverse_overrides() -> Dict[str, str]:
    global _reverse_overrides
    if _reverse_overrides is not None:
        return _reverse_overrides
    rev = dict(_CANONICAL_AR_TO_AZ)
    rules = _load_rules()
    for az, ar in rules.get('overrides', {}).items():
        if ' ' in ar:
            continue
        norm_ar = ar.replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا').replace('ة', 'ه').replace('ى', 'ي')
        rev.setdefault(ar, az)
        rev.setdefault(norm_ar, az)
    _reverse_overrides = rev
    return _reverse_overrides


def _is_french_word(word: str, rules: Dict[str, Any]) -> bool:
    lower = word.lower()
    if _french_whitelist_set is not None:
        if lower in _french_whitelist_set:
            return True
    elif lower in rules['french_whitelist']:
        return True
    suffixes: List[str] = rules['french_suffixes']
    for suffix in suffixes:
        if lower.endswith(suffix) and len(lower) > len(suffix) + 2:
            return True
    return False


def _is_standalone_number(token: str) -> bool:
    return bool(_STANDALONE_NUM.match(token))


def _has_adjacent_letter(text: str, index: int) -> bool:
    before = text[index - 1] if index > 0 else ''
    after = text[index + 1] if index < len(text) - 1 else ''
    return bool(_LETTER_PATTERN.match(before) or _LETTER_PATTERN.match(after))


def _transliterate_token(token: str, rules: Dict[str, Any]) -> str:
    if _is_standalone_number(token):
        return token

    lower_token = token.lower()
    overrides: Dict[str, str] = rules['overrides']
    if lower_token in overrides:
        return overrides[lower_token]

    digraphs: Dict[str, str] = rules['digraphs']
    singles: Dict[str, str] = rules['singles']
    numbers: Dict[str, str] = rules['numbers']

    result: list[str] = []
    i = 0

    while i < len(lower_token):
        matched = False

        if i + 1 < len(lower_token):
            digraph = lower_token[i:i + 2]
            if digraph in digraphs:
                result.append(digraphs[digraph])
                i += 2
                matched = True

        if not matched:
            char = lower_token[i]

            if char.isdigit() and char in numbers:
                if _has_adjacent_letter(lower_token, i):
                    result.append(numbers[char])
                else:
                    result.append(char)
                i += 1
            elif char in singles:
                result.append(singles[char])
                i += 1
            else:
                result.append(char)
                i += 1

    return ''.join(result)


def arabizi_to_arabic(text: str, options: Optional[ArabiziOptions] = None) -> str:
    """Convert Arabizi text to Arabic script.

    Handles French loanword detection, irregular overrides,
    digraph mappings, punctuation preservation, and context-sensitive number conversion.
    """
    if not text:
        return ''

    rules = _load_rules()
    opts = options or ArabiziOptions()
    tokens = _SPLIT_PATTERN.split(text)
    result: list[str] = []

    for token in tokens:
        if re.match(r'^\s+$', token):
            result.append(token)
            continue

        if not token:
            continue

        m = _PUNCT_WRAP.match(token)
        lead, core, trail = (m.group(1), m.group(2), m.group(3)) if m else ('', token, '')
        if not core:
            result.append(token)
            continue

        if _ARABIC_START.match(core):
            result.append(token)
            continue

        if opts.preserve_french and _is_french_word(core, rules):
            result.append(token)
            continue

        result.append(f'{lead}{_transliterate_token(core, rules)}{trail}')

    return ''.join(result)


def _transliterate_arabic_word(word: str, rev_overrides: Dict[str, str]) -> str:
    clean = _TASHKEEL.sub('', word)
    if not clean:
        return ''
    if clean in rev_overrides:
        return rev_overrides[clean]
    norm = clean.replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا').replace('ة', 'ه').replace('ى', 'ي')
    if norm in rev_overrides:
        return rev_overrides[norm]

    out: List[str] = []
    start_idx = 0
    if clean.startswith('ال') and len(clean) >= 4:
        out.append('el')
        start_idx = 2

    n = len(clean)
    for i in range(start_idx, n):
        ch = clean[i]
        if ch == 'و':
            out.append('w' if i == start_idx or i == n - 1 else 'ou')
        elif ch == 'ي':
            out.append('y' if i == start_idx else 'i')
        elif ch == 'ا' and i == start_idx:
            out.append('a')
        else:
            out.append(_AR_CHAR_TO_AZ.get(ch, ch))
    return ''.join(out)


_AR_PHRASE_TO_AZ: Tuple[Tuple[str, str], ...] = (
    ('إن شاء الله', 'nchallah'),
    ('ان شاء الله', 'nchallah'),
    ('ما شاء الله', 'machallah'),
    ('الحمد لله', 'hamdoulah'),
    ('يعطيكم الصحة', 'ya3tikom sa7a'),
    ('يعطيك الصحة', 'ya3tik sa7a'),
    ('السلام عليكم', 'salam alaykom'),
    ('واش راكم', 'wach rakom'),
    ('واش راك', 'wach rak'),
    ('بارك الله فيك', 'baraka allah fik'),
    ('الله يبارك', 'allah ybarek'),
    ('عندك الحق', '3andek l7a9'),
)


def arabic_to_arabizi(text: str) -> str:
    """Convert Arabic-script Algerian Darja text into natural Arabizi (Latin + 3/7/9)."""
    if not text:
        return ''

    pre = _TASHKEEL.sub('', text)
    for ar_phr, az_phr in _AR_PHRASE_TO_AZ:
        if ar_phr in pre:
            pre = pre.replace(ar_phr, az_phr)

    rev_overrides = _load_reverse_overrides()
    tokens = _SPLIT_PATTERN.split(pre)
    result: List[str] = []

    for token in tokens:
        if re.match(r'^\s+$', token):
            result.append(token)
            continue
        if not token:
            continue

        m = _PUNCT_WRAP.match(token)
        lead, core, trail = (m.group(1), m.group(2), m.group(3)) if m else ('', token, '')
        if not core or not _ARABIC_START.match(core):
            result.append(token)
            continue

        result.append(f'{lead}{_transliterate_arabic_word(core, rev_overrides)}{trail}')

    return ''.join(result)
