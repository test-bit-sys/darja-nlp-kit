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

def _deobfuscate_token(tok: str) -> str:
    """Strip inline obfuscation symbols (*, ., _, -) and map common leet chars for safety scan."""
    t = re.sub(r'[\u064B-\u065F\u0670\u0640]', '', tok.lower())
    # Strip separators inserted inside words (e.g. k.h.r.a, n*k, 9_a_7_b_a)
    t = re.sub(r'(?<=[a-z0-9\u0600-\u06FF])[\*._\-!]+(?=[a-z0-9\u0600-\u06FF])', '', t)
    t = t.replace('@', 'a').replace('$', 's')
    t = re.sub(r'(.)\1{2,}', r'\1\1', t)
    return t


def _normalize_for_matching(text: str) -> str:
    """Normalize repeated letters and spaces for robust insult detection."""
    t = text.lower()
    # Normalize tashkeel and elongation (tatweel)
    t = re.sub(r'[\u064B-\u065F\u0670\u0640]', '', t)
    # Collapse repetitive chars (e.g. zzzzzebbbbb -> zeb)
    t = re.sub(r'(.)\1{2,}', r'\1\1', t)
    return t

def detect_profanity(text: str, custom_terms: Optional[List[str]] = None) -> ProfanityResult:
    """Detect Algerian profanities, slurs, and toxic terms in Arabic script or Arabizi."""
    if not text or not text.strip():
        return ProfanityResult(is_profane=False, severity="none", matches=[], censored_text=text)

    norm_text = _normalize_for_matching(text)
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
            start, end = m.span()
            matched_str = text[start:end] if end <= len(text) else var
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
        if any(not (t_end <= ms or t_start >= me) for ms, me in matched_spans):
            continue
        raw_tok = tm.group(0)
        deobf = _deobfuscate_token(raw_tok)
        if not deobf or len(deobf) < 3:
            continue
        for term_name, category, severity, var, var_low, pattern in patterns:
            if var_low not in deobf:
                continue
            if pattern.search(deobf):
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
