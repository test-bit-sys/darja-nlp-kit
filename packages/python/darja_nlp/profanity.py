"""Algerian Darja profanity, vulgarity, and toxic language detection and censorship."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Tuple

_DATA_DIR = Path(__file__).resolve().parent / "data"

SeverityType = Literal["none", "low", "medium", "high"]

@dataclass
class ProfanityMatch:
    term: str
    category: str
    severity: SeverityType
    matched_text: str
    start: int
    end: int

@dataclass
class ProfanityResult:
    is_profane: bool
    severity: SeverityType
    matches: List[ProfanityMatch] = field(default_factory=list)
    censored_text: str = ""

_profanity_data: Optional[Dict[str, Any]] = None
_compiled_builtin_patterns: Optional[List[Tuple[str, str, SeverityType, str, str, re.Pattern[str]]]] = None


def _get_compiled_builtin_patterns() -> List[Tuple[str, str, SeverityType, str, str, re.Pattern[str]]]:
    global _compiled_builtin_patterns
    if _compiled_builtin_patterns is not None:
        return _compiled_builtin_patterns
    data = load_profanity_data()
    compiled: List[Tuple[str, str, SeverityType, str, str, re.Pattern[str]]] = []
    for item in data.get("terms", []):
        term_name = item.get("term", "")
        term_ar = item.get("ar", "")
        arabizi_variants = item.get("arabizi", [])
        category = item.get("category", "insult_street")
        severity = item.get("severity", "medium")
        variants = ([term_ar] if term_ar else []) + list(arabizi_variants)
        for var in variants:
            if var:
                escaped = re.escape(var)
                compiled.append((
                    term_name or var,
                    category,
                    severity,
                    var,
                    var.lower(),
                    re.compile(rf'(?<!\w){escaped}(?!\w)', re.IGNORECASE),
                ))
    _compiled_builtin_patterns = compiled
    return compiled

def load_profanity_data() -> Dict[str, Any]:
    global _profanity_data
    if _profanity_data is not None:
        return _profanity_data

    path = _DATA_DIR / "profanity.json"
    with open(path, "r", encoding="utf-8") as f:
        _profanity_data = json.load(f)
    return _profanity_data

_TASH_TATWEEL_RE = re.compile(r'[\u064B-\u065F\u0670\u0640]')


def _deobfuscate_token(tok: str) -> str:
    """Strip inline obfuscation symbols (*, ., _, -) and map common leet chars for safety scan."""
    t = _TASH_TATWEEL_RE.sub('', tok.lower())
    # Strip separators inserted inside words (e.g. k.h.r.a, n*k, 9_a_7_b_a)
    t = re.sub(r'(?<=[a-z0-9\u0600-\u06FF])[\*._\-!]+(?=[a-z0-9\u0600-\u06FF])', '', t)
    t = t.replace('@', 'a').replace('$', 's')
    t = re.sub(r'(.)\1{2,}', r'\1\1', t)
    return t


def _normalize_with_offsets(text: str) -> Tuple[str, List[int], List[int]]:
    """Normalize tashkeel/tatweel and repeated letters while tracking exact original character spans."""
    s1_chars: List[str] = []
    s1_starts: List[int] = []
    s1_ends: List[int] = []

    for idx, ch in enumerate(text):
        if _TASH_TATWEEL_RE.match(ch):
            if s1_ends:
                s1_ends[-1] = idx + 1
            continue
        s1_chars.append(ch.lower())
        s1_starts.append(idx)
        s1_ends.append(idx + 1)

    norm_chars: List[str] = []
    norm_starts: List[int] = []
    norm_ends: List[int] = []
    run_ch = ''
    run_len = 0

    for ch, st, en in zip(s1_chars, s1_starts, s1_ends):
        if ch == run_ch:
            run_len += 1
        else:
            run_ch = ch
            run_len = 1
        if run_len <= 2:
            norm_chars.append(ch)
            norm_starts.append(st)
            norm_ends.append(en)
        else:
            norm_ends[-1] = en

    return ''.join(norm_chars), norm_starts, norm_ends

def detect_profanity(text: str, custom_terms: Optional[List[str]] = None) -> ProfanityResult:
    """Detect Algerian profanities, slurs, and toxic terms in Arabic script or Arabizi."""
    if not text or not text.strip():
        return ProfanityResult(is_profane=False, severity="none", matches=[], censored_text=text)

    norm_text, norm_starts, norm_ends = _normalize_with_offsets(text)
    patterns = list(_get_compiled_builtin_patterns())
    if custom_terms:
        for ct in custom_terms:
            if ct and ct.strip():
                v = ct.strip()
                escaped = re.escape(v)
                patterns.append((v, "custom", "medium", v, v.lower(), re.compile(rf'(?<!\w){escaped}(?!\w)', re.IGNORECASE)))

    matches: List[ProfanityMatch] = []
    matched_spans: set[Tuple[int, int]] = set()
    censored = list(text)

    highest_severity: SeverityType = "none"
    severity_order = {"none": 0, "low": 1, "medium": 2, "high": 3}

    for term_name, category, severity, var, var_low, pattern in patterns:
        if var_low not in norm_text:
            continue
        for m in pattern.finditer(norm_text):
            n_start, n_end = m.span()
            if n_start >= n_end or n_start >= len(norm_starts):
                continue
            start = norm_starts[n_start]
            end = norm_ends[min(n_end - 1, len(norm_ends) - 1)]
            if any(not (end <= ms or start >= me) for ms, me in matched_spans):
                continue
            matched_str = text[start:end]
            matched_spans.add((start, end))

            matches.append(ProfanityMatch(
                term=term_name,
                category=category,
                severity=severity,
                matched_text=matched_str,
                start=start,
                end=end,
            ))

            if severity_order.get(severity, 0) > severity_order.get(highest_severity, 0):
                highest_severity = severity

            for i in range(start, min(end, len(censored))):
                censored[i] = "*"

    # Second pass: catch obfuscated/leet/elongated tokens while preserving exact source offsets
    for tm in re.finditer(r'\S+', text):
        t_start, t_end = tm.span()
        # Trim trailing/leading sentence punctuation outside the word core
        while t_start < t_end and text[t_start] in '.,!?;:()[]{}"\'،؛؟':
            t_start += 1
        while t_end > t_start and text[t_end - 1] in '.,!?;:()[]{}"\'،؛؟':
            t_end -= 1
        if t_start >= t_end:
            continue
        if any(not (t_end <= ms or t_start >= me) for ms, me in matched_spans):
            continue
        raw_tok = text[t_start:t_end]
        deobf = _deobfuscate_token(raw_tok)
        if not deobf or len(deobf) < 3:
            continue
        deobf_single = re.sub(r'(.)\1+', r'\1', deobf)
        probes = (deobf,) if deobf_single == deobf else (deobf, deobf_single)
        for term_name, category, severity, var, var_low, pattern in patterns:
            if not any(var_low in pr and pattern.search(pr) for pr in probes):
                continue
            matched_spans.add((t_start, t_end))
            matches.append(ProfanityMatch(
                term=term_name,
                category=category,
                severity=severity,
                matched_text=raw_tok,
                start=t_start,
                end=t_end,
            ))
            if severity_order.get(severity, 0) > severity_order.get(highest_severity, 0):
                highest_severity = severity
            for i in range(t_start, min(t_end, len(censored))):
                censored[i] = "*"
            break

    is_profane = len(matches) > 0
    return ProfanityResult(
        is_profane=is_profane,
        severity=highest_severity if is_profane else "none",
        matches=matches,
        censored_text="".join(censored)
    )

def is_profane(text: str, custom_terms: Optional[List[str]] = None) -> bool:
    """Quick boolean check if text contains Algerian profanity."""
    return detect_profanity(text, custom_terms=custom_terms).is_profane

def censor_profanity(text: str, mask: str = "***", custom_terms: Optional[List[str]] = None) -> str:
    """Replace profane substrings with mask."""
    result = detect_profanity(text, custom_terms=custom_terms)
    if not result.is_profane:
        return text
    # Replace contiguous sequences of asterisks with mask
    return re.sub(r'\*+', mask, result.censored_text)
