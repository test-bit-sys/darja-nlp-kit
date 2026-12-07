"""Token-level Code-Switching Profiler for Algerian Darja (Arabic, Arabizi, French, English, Tamazight)."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Set

_DATA_DIR = Path(__file__).parent / 'data'

LanguageTag = Literal[
    'DARJA_AR',
    'ARABIC',
    'DARJA_ARABIZI',
    'FRENCH',
    'ENGLISH',
    'TAMAZIGHT',
    'NUMBER',
    'EMOJI',
    'OTHER',
]

_RE_TOK = re.compile(
    r"[\u2D30-\u2D7F]+"
    r"|[a-zA-Z0-9\u0600-\u06FF']+"
    r"|[\U0001F300-\U0001FAFF\u2600-\u27BF]+"
)
_RE_ARABIC = re.compile(r'[\u0600-\u06FF]')
_RE_TIFINAGH = re.compile(r'[\u2D30-\u2D7F]')
_RE_LATIN = re.compile(r'[a-zA-Z]')
_RE_ARABIZI_DIGIT = re.compile(r'(?:[a-zA-Z][2356789]|[2356789][a-zA-Z])')
_RE_EMOJI = re.compile(r'^[\U0001F300-\U0001FAFF\u2600-\u27BF]+$')

_FRENCH_CORE: Set[str] = {
    'le', 'la', 'les', 'un', 'une', 'des', 'du', 'de', 'et', 'ou', 'est', 'sont',
    'pour', 'avec', 'sans', 'dans', 'sur', 'sous', 'chez', 'vers', 'par', 'pas',
    'mais', 'donc', 'car', 'si', 'oui', 'non', 'merci', 'bonjour', 'bonsoir',
    'salut', 'svp', 'stp', 'cv', 'bien', 'tres', 'très', 'trop', 'tout', 'tous',
    'prix', 'livraison', 'commande', 'produit', 'service', 'qualite', 'qualité',
    'rapide', 'gratuit', 'gratuite', 'disponible', 'dispo', 'retour', 'client',
    'adresse', 'numero', 'numéro', 'telephone', 'téléphone', 'colis', 'bureau',
    'domicile', 'agence', 'facture', 'garantie', 'original', 'originale', 'noir',
    'blanc', 'rouge', 'bleu', 'vert', 'beige', 'gris', 'taille', 'pointure',
    'couleur', 'acheter', 'commander', 'reserver', 'réserver', 'payer', 'envoyer',
    'je', 'tu', 'il', 'elle', 'nous', 'vous', 'ils', 'mon', 'ton', 'son', 'ce',
    'cette', 'ces', 'qui', 'que', 'quoi', 'quand', 'comment', 'combien', 'estce',
    'cest', "c'est", 'voila', 'voilà', 'deja', 'déjà', 'encore', 'aussi', 'meme',
    'même', 'plus', 'moins', 'beaucoup', 'peu', 'toujours', 'jamais', 'rien',
    'probleme', 'problème', 'message', 'appel', 'appeler', 'reclamation', 'retard',
    'normal', 'super', 'parfait', 'excellent', 'impeccable', 'grave', 'vraiment',
    'tellement', 'surtout', 'acceptable', 'envoi', 'envoyé', 'stop', 'desk',
    'livrer', 'recevoir', 'confirmer', 'annuler', 'echanger', 'échanger', 'quartier',
    'appartement', 'maison', 'villa', 'etage', 'étage', 'article', 'taille', 'expedition',
    'alger', 'oran', 'constantine', 'annaba', 'blida', 'setif', 'sétif', 'bejaia', 'béjaïa',
    'tlemcen', 'batna', 'biskra', 'jijel', 'skikda', 'mostaganem', 'tiaret', 'djelfa', 'medea', 'médéa',
}

_ENGLISH_CORE: Set[str] = {
    'the', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had',
    'do', 'does', 'did', 'will', 'would', 'can', 'could', 'should', 'may',
    'and', 'or', 'but', 'if', 'not', 'no', 'yes', 'ok', 'okay', 'please',
    'thank', 'thanks', 'hello', 'hi', 'hey', 'good', 'bad', 'great', 'nice',
    'best', 'price', 'order', 'delivery', 'shipping', 'buy', 'sell', 'shop',
    'store', 'product', 'service', 'fast', 'free', 'new', 'old', 'how', 'much',
    'what', 'where', 'when', 'why', 'who', 'this', 'that', 'with', 'for', 'from',
    'you', 'your', 'my', 'me', 'we', 'they', 'it', 'very', 'too', 'more',
}

_ARABIC_DARJA_CORE: Set[str] = {
    'واش', 'وش', 'بصح', 'برك', 'تاع', 'نتاع', 'درك', 'ضرك', 'دروك', 'شحال',
    'شكون', 'علاه', 'علاش', 'بزاف', 'مليح', 'مليحة', 'غايا', 'خويا', 'خوتي',
    'ختي', 'واه', 'ايه', 'كاش', 'ماكاش', 'مكانش', 'ماكانش', 'راني', 'راك',
    'راكي', 'راهو', 'راها', 'راهم', 'حاب', 'حبيت', 'باغي', 'ندير', 'يدير',
    'صحة', 'صحا', 'صحيت', 'عيشك', 'يعيشك', 'زعما', 'شغل', 'كيما', 'باش',
    'دزاير', 'دورو', 'مليون', 'ملاين', 'سومة', 'حبة', 'حبات', 'سلعة',
    'كوموند', 'نكوموندي', 'ليفريزون', 'مريقل', 'مريڤل', 'هايل', 'هايلة',
    'واعر', 'شابة', 'شباب', 'والو', 'ديما', 'تاني', 'معليش', 'ارواح',
    'قولي', 'قالي', 'ڨاع', 'قاع', 'كولشي', 'ليوما', 'غدوة', 'شوالا',
    'قداش', 'ياسر', 'باهي', 'كفاه', 'ماشي', 'هادا', 'هادي', 'هادو',
    'شوية', 'دراهم', 'بشحال', 'وقتاش', 'وينتا', 'كيفاش', 'علاخاطر',
}

_ARABIZI_CORE: Set[str] = {
    'wach', 'wch', 'wesh', 'bessah', 'bsah', 'bsh', 'bark', 'brk', 'ta3', 'taa',
    'nta3', 'drk', 'dork', 'dorka', 'chhal', 'ch7al', 'bchhal', 'bch7al', 'chkoun',
    '3lah', '3lach', 'bzaf', 'bezzaf', 'bzf', 'mlih', 'mli7', 'ghaya', 'khouya',
    'khoya', 'kho', 'khti', 'khouti', 'lala', 'wah', 'eyh', 'kach', 'kayan',
    'kayen', 'kayna', 'makach', 'makaynch', 'rani', 'rak', 'raki', 'rahi',
    'raho', 'rahou', 'rahom', 'hab', '7ab', 'hbit', 'baghi', 'bghit', 'ndir',
    'saha', 'sa7a', 'sahit', 'sa7it', '3aychek', 'ya3tik', 'rabi', 'nchallah',
    'nchlh', 'inchallah', 'za3ma', 'chghol', 'kima', 'bach', '3andi', '3ando',
    'dzair', 'dz', 'melyoun', 'mlyon', 'mlayen', 'doro', 'souma', 'hba', 'hbat',
    'habba', 'sel3a', 'ncommandi', 'mrigel', 'mrigla', 'hayel', 'hayla', 'wa3er',
    'chaba', 'chbab', 'walo', 'walou', 'dima', 'tani', 'mba3d', 'ma3lich',
    'arwah', 'gouli', '9olli', 'wallah', 'wlh', 'hmdlh', 'hamdoulah', 'bsahtek',
    'bsa7tek', 'marhba', 'mrehba', 'ga3', '9a3', 'koulchi', 'kolchi', 'lyoum',
    'ghodwa', 'lbareh', '9dach', 'yaser', 'bahi', 'kifah', 'kifach', 'machi',
    'mechi', 'hada', 'hadi', 'hadou', 'chwiya', 'drahem', 'khedma', 'slm',
    'salam', 'nchri', 'ab3atli', 'livrili', 'sava', 'labas', 'kirak', 'kirakom',
    'we9tach', 'wektach', 'mazal', '3andkom', 'ya5i', '7ram', 'khorda',
}

_caches: Optional[Dict[str, Set[str]]] = None


def _load_lexicons() -> Dict[str, Set[str]]:
    global _caches
    if _caches is not None:
        return _caches

    fr_words = set(_FRENCH_CORE)
    fr_suffixes: List[str] = []
    ar_darja = set(_ARABIC_DARJA_CORE)
    az_darja = set(_ARABIZI_CORE)
    tam_words: Set[str] = set()

    ar_path = _DATA_DIR / 'arabizi_rules.json'
    if ar_path.exists():
        data = json.loads(ar_path.read_text(encoding='utf-8'))
        fr_words.update(w.lower() for w in data.get('french_whitelist', []))
        fr_suffixes = [s.lower() for s in data.get('french_suffixes', [])]
        az_darja.update(k.lower() for k in data.get('overrides', {}).keys())

    sw_path = _DATA_DIR / 'stopwords.json'
    if sw_path.exists():
        sw = json.loads(sw_path.read_text(encoding='utf-8'))
        for lst in sw.values():
            for w in lst:
                low = w.lower()
                if _RE_ARABIC.search(low):
                    ar_darja.add(low)
                elif _RE_LATIN.search(low):
                    if low not in fr_words:
                        az_darja.add(low)

    soc_path = _DATA_DIR / 'algerian_society.json'
    if soc_path.exists():
        soc = json.loads(soc_path.read_text(encoding='utf-8'))
        for item in soc.get('tamazight_terms', []):
            for k in ('term', 'latin'):
                v = str(item.get(k, '')).lower().strip()
                if v:
                    tam_words.add(v)

    _caches = {
        'fr_words': fr_words,
        'fr_suffixes': set(fr_suffixes),
        'ar_darja': ar_darja,
        'az_darja': az_darja,
        'tam_words': tam_words,
    }
    return _caches


def _family_of(tag: LanguageTag) -> Optional[str]:
    if tag in ('DARJA_AR', 'ARABIC'):
        return 'ARABIC'
    if tag == 'DARJA_ARABIZI':
        return 'ARABIZI'
    if tag == 'FRENCH':
        return 'FRENCH'
    if tag == 'ENGLISH':
        return 'ENGLISH'
    if tag == 'TAMAZIGHT':
        return 'TAMAZIGHT'
    return None


@dataclass
class TokenLanguageTag:
    token: str
    tag: LanguageTag
    family: Optional[str] = None
    confidence: float = 0.8


@dataclass
class SwitchPoint:
    index: int
    from_token: str
    to_token: str
    from_language: str
    to_language: str


@dataclass
class CodeSwitchProfile:
    matrix_language: str
    is_code_switched: bool
    code_switch_index: float
    language_counts: Dict[str, int] = field(default_factory=dict)
    language_ratios: Dict[str, float] = field(default_factory=dict)
    switch_points: List[SwitchPoint] = field(default_factory=list)
    tokens: List[TokenLanguageTag] = field(default_factory=list)


def _classify_token(tok: str, lex: Dict[str, Set[str]]) -> TokenLanguageTag:
    if _RE_EMOJI.match(tok):
        return TokenLanguageTag(token=tok, tag='EMOJI', family=None, confidence=1.0)
    if tok.isdigit():
        return TokenLanguageTag(token=tok, tag='NUMBER', family=None, confidence=1.0)
    if _RE_TIFINAGH.search(tok):
        return TokenLanguageTag(token=tok, tag='TAMAZIGHT', family='TAMAZIGHT', confidence=0.98)

    low = tok.lower()
    if low in lex['tam_words']:
        return TokenLanguageTag(token=tok, tag='TAMAZIGHT', family='TAMAZIGHT', confidence=0.9)

    if _RE_ARABIC.search(tok):
        norm = low.replace('\u0640', '').replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا').replace('ة', 'ه').replace('ى', 'ي')
        is_darja = (
            low in lex['ar_darja']
            or norm in lex['ar_darja']
            or 'ڤ' in tok
            or (norm.startswith('ما') and (norm.endswith('ش') or norm.endswith('تش')) and len(norm) >= 5)
            or (norm.startswith(('ن', 'ت', 'ي')) and len(norm) >= 4 and norm[1:] in lex['ar_darja'])
        )
        tag: LanguageTag = 'DARJA_AR' if is_darja else 'ARABIC'
        return TokenLanguageTag(token=tok, tag=tag, family='ARABIC', confidence=0.9 if is_darja else 0.75)

    if _RE_LATIN.search(tok):
        if _RE_ARABIZI_DIGIT.search(low):
            return TokenLanguageTag(token=tok, tag='DARJA_ARABIZI', family='ARABIZI', confidence=0.95)
        if low in _FRENCH_CORE:
            return TokenLanguageTag(token=tok, tag='FRENCH', family='FRENCH', confidence=0.92)
        if low in lex['az_darja']:
            return TokenLanguageTag(token=tok, tag='DARJA_ARABIZI', family='ARABIZI', confidence=0.9)
        if low in lex['fr_words'] or any(low.endswith(suf) and len(low) > len(suf) + 2 for suf in lex['fr_suffixes']):
            return TokenLanguageTag(token=tok, tag='FRENCH', family='FRENCH', confidence=0.9)
        if low in _ENGLISH_CORE:
            return TokenLanguageTag(token=tok, tag='ENGLISH', family='ENGLISH', confidence=0.88)
        if any(dig in low for dig in ('kh', 'gh', 'ch', 'dj', 'aa', 'oo', 'ou')):
            return TokenLanguageTag(token=tok, tag='DARJA_ARABIZI', family='ARABIZI', confidence=0.7)
        return TokenLanguageTag(token=tok, tag='DARJA_ARABIZI', family='ARABIZI', confidence=0.55)

    return TokenLanguageTag(token=tok, tag='OTHER', family=None, confidence=0.5)


def profile_code_switching(text: str) -> CodeSwitchProfile:
    """Profile word-level code-switching across Algerian Darja, Arabizi, French, English, and Tamazight."""
    if not text or not text.strip():
        return CodeSwitchProfile(
            matrix_language='UNKNOWN',
            is_code_switched=False,
            code_switch_index=0.0,
        )

    lex = _load_lexicons()
    raw_tokens = _RE_TOK.findall(text)
    tagged = [_classify_token(tok, lex) for tok in raw_tokens]

    lang_counts: Dict[str, int] = {}
    linguistic_tokens: List[TokenLanguageTag] = []
    for item in tagged:
        if item.family:
            lang_counts[item.family] = lang_counts.get(item.family, 0) + 1
            linguistic_tokens.append(item)

    total_ling = len(linguistic_tokens)
    if total_ling == 0:
        return CodeSwitchProfile(
            matrix_language='OTHER',
            is_code_switched=False,
            code_switch_index=0.0,
            tokens=tagged,
        )

    ratios = {k: round(v / total_ling, 4) for k, v in lang_counts.items()}
    switches: List[SwitchPoint] = []
    for i in range(1, total_ling):
        prev_t = linguistic_tokens[i - 1]
        cur_t = linguistic_tokens[i]
        if prev_t.family and cur_t.family and prev_t.family != cur_t.family:
            switches.append(SwitchPoint(
                index=i,
                from_token=prev_t.token,
                to_token=cur_t.token,
                from_language=prev_t.family,
                to_language=cur_t.family,
            ))

    csi = round(len(switches) / max(1, total_ling - 1), 4) if total_ling > 1 else 0.0
    sorted_langs = sorted(lang_counts.items(), key=lambda kv: (-kv[1], kv[0]))
    matrix = sorted_langs[0][0]
    if len(sorted_langs) >= 2 and sorted_langs[0][1] == sorted_langs[1][1]:
        matrix = 'MIXED'

    return CodeSwitchProfile(
        matrix_language=matrix,
        is_code_switched=len(lang_counts) >= 2,
        code_switch_index=csi,
        language_counts=lang_counts,
        language_ratios=ratios,
        switch_points=switches,
        tokens=tagged,
    )
