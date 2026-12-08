"""Zero-dependency resolver for all 1,541 Algerian communes & Algérie Poste postal codes.

Backed by the committed ``data/algerian_communes.json`` lookup pack (merged from
the open-source geoalgeria + riadh2002 datasets). Resolves a commune by Arabic
name, French/ASCII name, or postal code to its wilaya, and scans free text for
commune mentions to enrich wilaya entity extraction.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, FrozenSet, List, Optional, Tuple

_DATA_DIR = Path(__file__).parent / 'data'

# Latin accent folding + apostrophe/hyphen normalization for French/ASCII names.
_ACCENT_MAP = str.maketrans({
    "à": "a", "á": "a", "â": "a", "ä": "a", "ã": "a",
    "è": "e", "é": "e", "ê": "e", "ë": "e",
    "ì": "i", "í": "i", "î": "i", "ï": "i",
    "ò": "o", "ó": "o", "ô": "o", "ö": "o", "õ": "o",
    "ù": "u", "ú": "u", "û": "u", "ü": "u",
    "ç": "c", "ý": "y", "ÿ": "y", "ñ": "n",
})

_AR_ELONG = re.compile(r"([\u0621-\u065F\u0670-\u06D3\u06FA-\u06FF])\1{2,}")
_LAT_ELONG = re.compile(r"([a-zA-Z])\1{2,}")
_WORD_CHAR = re.compile(r"[0-9a-zA-Z\u0600-\u06FF]")
_AR_PUNCT_STRIP = re.compile(r"^[^\w\u0600-\u06FF]+|[^\w\u0600-\u06FF]+$")
_ADJECTIVE_COMMUNES = frozenset({"جميله", "سعيده", "البيضاء", "العاليه", "العزيزيه"})
_GEO_CONTEXT_PREPS = frozenset({
    "ولايه", "بلديه", "دائره", "مدينه", "في", "من", "الي", "نحو",
    "توصيل", "لتوصيل", "التوصيل", "ليفريزون", "طريق", "حي", "سكان", "ل", "ف",
})


@dataclass
class CommuneMatch:
    """A resolved Algerian commune with its wilaya and Algérie Poste postal code."""
    wilaya_code: int
    wilaya_code_str: str
    name_ar: str
    name_fr: str
    postal_code: str
    daira: str
    matched_text: str
    matched_on: str  # 'name_ar' | 'name_fr' | 'alias' | 'postal_code'


def _norm_ar(text: str) -> str:
    """Normalize an Arabic key: unify alef/hamza, ta-marbuta, alef-maqsura."""
    out = (text or "").replace("أ", "ا").replace("إ", "ا").replace("آ", "ا") \
        .replace("ة", "ه").replace("ى", "ي")
    return " ".join(out.split()).strip()


def _norm_latin(text: str) -> str:
    """Normalize a French/ASCII key: fold accents, unify apostrophes/hyphens."""
    return (text or "").translate(_ACCENT_MAP).replace("'", " ").replace("-", " ").strip().lower()


def _ar_token(tok: str, native_lam_tokens: Optional[set[str]] = None) -> Tuple[str, bool]:
    """Canonicalize one Arabic token: strip a leading directional ل/لل clitic unless native."""
    clean = _AR_PUNCT_STRIP.sub("", tok)
    if native_lam_tokens and clean in native_lam_tokens:
        return clean, False
    if len(clean) >= 5 and clean.startswith("لل"):
        return "ال" + clean[2:], True
    if len(clean) >= 4 and clean.startswith("ل") and len(clean) - 1 >= 3:
        return clean[1:], True
    return clean, False


def _arabic_tokens(text: str, native_lam_tokens: Optional[set[str]] = None) -> Tuple[List[str], List[bool]]:
    folded = _AR_ELONG.sub(r"\1", _norm_ar(text))
    toks: List[str] = []
    lam_flags: List[bool] = []
    for raw in folded.split():
        t, had_lam = _ar_token(raw, native_lam_tokens)
        if t:
            toks.append(t)
            lam_flags.append(had_lam)
    return toks, lam_flags


def _latin_tokens(text: str) -> List[str]:
    folded = _LAT_ELONG.sub(r"\1", _norm_latin(text))
    return folded.split()


class _CommuneIndex:
    """Lazily-built lookup tables over the committed commune pack."""

    def __init__(self) -> None:
        self.by_ar: Dict[str, List[CommuneMatch]] = {}
        self.by_latin: Dict[str, List[CommuneMatch]] = {}
        self.by_postal: Dict[str, CommuneMatch] = {}
        self.by_wilaya: Dict[int, List[CommuneMatch]] = {}
        self.names_by_wilaya: Dict[int, List[str]] = {}
        # (tokens, canonical-string, first-match) sorted longest-first for span scan
        self.ar_keys: List[Tuple[Tuple[str, ...], str, CommuneMatch]] = []
        self.lat_keys: List[Tuple[Tuple[str, ...], str, CommuneMatch]] = []
        self.native_lam_tokens: set[str] = set()
        self._loaded = False

    def _record(self, raw: Dict[str, Any]) -> CommuneMatch:
        return CommuneMatch(
            wilaya_code=int(raw["w"]),
            wilaya_code_str=str(raw.get("ws") or f"{int(raw['w']):02d}"),
            name_ar=str(raw.get("ar") or ""),
            name_fr=str(raw.get("fr") or ""),
            postal_code=str(raw.get("pc") or ""),
            daira=str(raw.get("d") or ""),
            matched_text="",
            matched_on="",
        )

    def _mk(self, rec: CommuneMatch, text: str, on: str) -> CommuneMatch:
        return CommuneMatch(
            wilaya_code=rec.wilaya_code, wilaya_code_str=rec.wilaya_code_str,
            name_ar=rec.name_ar, name_fr=rec.name_fr, postal_code=rec.postal_code,
            daira=rec.daira, matched_text=text, matched_on=on,
        )

    def ensure(self) -> None:
        if self._loaded:
            return
        path = _DATA_DIR / 'algerian_communes.json'
        if not path.exists():
            self._loaded = True
            return
        data = json.loads(path.read_text(encoding='utf-8'))
        for raw in data.get('communes', []):
            rec = self._record(raw)
            ar_key = _norm_ar(rec.name_ar)
            if ar_key:
                self.by_ar.setdefault(ar_key, []).append(rec)
                first_w = ar_key.split()[0]
                if first_w.startswith("ل"):
                    self.native_lam_tokens.add(first_w)
            if rec.postal_code:
                self.by_postal.setdefault(rec.postal_code, rec)
            self.by_wilaya.setdefault(rec.wilaya_code, []).append(rec)
            names: List[str] = []
            if rec.name_ar:
                names.append(rec.name_ar)
            latin_forms = [rec.name_fr] + [str(a) for a in raw.get('alt', [])]
            for form in latin_forms:
                key = _norm_latin(form)
                if key:
                    self.by_latin.setdefault(key, []).append(rec)
            for form in latin_forms:
                if form and form not in names:
                    names.append(form)
            self.names_by_wilaya.setdefault(rec.wilaya_code, []).extend(names)

        # Build longest-first token span keys per script.
        for key, recs in self.by_ar.items():
            toks = tuple(key.split())
            self.ar_keys.append((toks, key, recs[0]))
        for key, recs in self.by_latin.items():
            toks = tuple(key.split())
            if toks and all(len(t) >= 2 for t in toks):
                self.lat_keys.append((toks, key, recs[0]))
        self.ar_keys.sort(key=lambda it: (-len(it[0]), -len(it[1])))
        self.lat_keys.sort(key=lambda it: (-len(it[0]), -len(it[1])))
        self._loaded = True


_index = _CommuneIndex()


def all_communes() -> List[CommuneMatch]:
    """Return all 1,541 Algerian communes (empty list if pack is absent)."""
    _index.ensure()
    out: List[CommuneMatch] = []
    for code in sorted(_index.by_wilaya):
        out.extend(_index.by_wilaya[code])
    return out


def get_communes_by_wilaya(code: int | str) -> List[CommuneMatch]:
    """Return every commune belonging to a wilaya (01-69)."""
    _index.ensure()
    try:
        num = int(code)
    except (TypeError, ValueError):
        return []
    return list(_index.by_wilaya.get(num, []))


def commune_names_for_wilaya(code: int | str) -> List[str]:
    """Return every surface name (Arabic + French + aliases) of a wilaya's communes."""
    _index.ensure()
    try:
        num = int(code)
    except (TypeError, ValueError):
        return []
    return list(_index.names_by_wilaya.get(num, []))


def _first(matches: List[CommuneMatch], text: str, on: str) -> CommuneMatch:
    return _index._mk(matches[0], text, on)


def resolve_commune(query: str) -> Optional[CommuneMatch]:
    """Resolve a single commune by Arabic name, French/ASCII name, or postal code."""
    if not query:
        return None
    _index.ensure()
    raw = query.strip()

    ar_key = _norm_ar(raw)
    if ar_key and ar_key in _index.by_ar:
        return _first(_index.by_ar[ar_key], raw, 'name_ar')

    lat_key = _norm_latin(raw)
    if lat_key and lat_key in _index.by_latin:
        return _first(_index.by_latin[lat_key], raw, 'name_fr')

    pc = raw.replace(" ", "")
    if pc.isdigit() and pc in _index.by_postal:
        return _first([_index.by_postal[pc]], raw, 'postal_code')

    return None


def resolve_postal_code(query: str) -> Optional[CommuneMatch]:
    """Resolve an Algérie Poste postal code (or a commune name) to its commune."""
    if not query:
        return None
    _index.ensure()
    raw = str(query).strip()
    pc = raw.replace(" ", "")
    if pc.isdigit():
        if pc in _index.by_postal:
            return _first([_index.by_postal[pc]], raw, 'postal_code')
        if len(pc) == 4:  # tolerate a 4-digit code by zero-padding (one geoalgeria case)
            cand = _index.by_postal.get('0' + pc)
            if cand:
                return _first([cand], raw, 'postal_code')
    return resolve_commune(raw)


def _scan(
    tokens: List[str],
    keys: List[Tuple[Tuple[str, ...], str, CommuneMatch]],
    lam_flags: Optional[List[bool]] = None,
) -> List[CommuneMatch]:
    """Longest-first, non-overlapping token-sequence matching of keys in tokens."""
    used: set[int] = set()
    found: List[Tuple[int, CommuneMatch, str]] = []
    single_tok_input = len(tokens) == 1
    for key_tokens, key_str, rec in keys:
        L = len(key_tokens)
        if L == 0 or L > len(tokens):
            continue
        for i in range(len(tokens) - L + 1):
            if any((i + j) in used for j in range(L)):
                continue
            if tuple(tokens[i:i + L]) == key_tokens:
                if L == 1 and key_str in _ADJECTIVE_COMMUNES and not single_tok_input:
                    has_lam = bool(lam_flags and lam_flags[i])
                    has_geo_prev = i > 0 and tokens[i - 1] in _GEO_CONTEXT_PREPS
                    if not (has_lam or has_geo_prev):
                        continue
                for j in range(L):
                    used.add(i + j)
                found.append((i, _index._mk(rec, key_str, 'name_ar' if _index.by_ar.get(key_str) else 'name_fr'), key_str))
                break
    found.sort(key=lambda it: it[0])
    return [m for _, m, _ in found]


def extract_communes(text: str) -> List[CommuneMatch]:
    """Scan free text for 1,541-commune mentions; returns matches (Arabic + French).

    Multi-word names ('Bab El Oued') are preferred over a single nested token
    ('El Oued') via longest-first, non-overlapping matching.
    """
    if not text:
        return []
    _index.ensure()
    if not _index.by_ar and not _index.by_latin:
        return []

    results: List[CommuneMatch] = []
    seen: set[int] = set()

    ar_tokens, lam_flags = _arabic_tokens(text, _index.native_lam_tokens)
    for m in _scan(ar_tokens, _index.ar_keys, lam_flags):
        if m.wilaya_code not in seen:
            seen.add(m.wilaya_code)
            results.append(m)

    if re.search(r"[a-zA-Z]", text):
        lat_tokens = _latin_tokens(text)
        for m in _scan(lat_tokens, _index.lat_keys):
            if m.wilaya_code not in seen:
                seen.add(m.wilaya_code)
                results.append(m)

    return results