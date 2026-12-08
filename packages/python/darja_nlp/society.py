"""Algerian Society Engine: Tamazight glossary, institutions, universities, sports, holidays & RIP/CCP parsing."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from .normalizer import normalize

_DATA_DIR = Path(__file__).resolve().parent / "data"
_society_cache: Optional[Dict[str, Any]] = None

_RE_RIP_20 = re.compile(
    r"(?:^|[^\d])(007[\s\-]*99999(?:[\s\-]*\d){12})(?=$|[^\d])"
)
_RE_CCP_CL = re.compile(
    r"(?:ccp|سي\s*سي\s*بي|حساب\s*بريدي)\s*[:#\-]?\s*(\d{5,10})(?:\s*(?:cl[eé]|مفتاح|المفتاح|/|\-)\s*(\d{1,2}))?",
    re.IGNORECASE,
)
_SCAM_KEYWORDS = (
    "otp", "كود سري", "الرقم السري", "كود التفعيل", "mot de passe",
    "تحديث البطاقة", "cliquez sur le lien", "اضغط على الرابط",
)


@dataclass
class TamazightMatch:
    term: str
    latin: str
    variant: str
    meaning_ar: str
    category: str
    matched_text: str


@dataclass
class SocietyEntity:
    code: str
    name_ar: str
    kind: str  # institution | university | football_club
    matched_text: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PostalAccountMatch:
    kind: str  # RIP | CCP
    raw: str
    normalized: str
    ccp_account: str
    key: Optional[str] = None
    is_algerie_poste_rip: bool = False
    is_valid_structure: bool = False
    masked: str = ""
    expected_key: Optional[str] = None
    checksum_valid: Optional[bool] = None


def compute_ccp_key(ccp_account: str) -> str:
    """Compute the official 2-digit Algérie Poste Clé CCP (weights 13..4 mod 100)."""
    digits = re.sub(r"\D", "", str(ccp_account or ""))
    if not digits:
        return "00"
    padded = digits[-10:].zfill(10)
    total = sum(int(ch) * (13 - idx) for idx, ch in enumerate(padded))
    return f"{total % 100:02d}"


def compute_rip_key(ccp_account: str) -> str:
    """Compute the official 2-digit Algérie Poste Clé RIP (modulo 97 on 00799999 + 10-digit CCP)."""
    digits = re.sub(r"\D", "", str(ccp_account or ""))
    if not digits:
        return "97"
    ccp_10 = digits[-10:].zfill(10)
    base_num = int(f"00799999{ccp_10}") * 100
    rem = base_num % 97
    key_val = 97 - rem
    return f"{key_val:02d}"


@dataclass
class SocietyAnalysisResult:
    has_society_signals: bool
    tamazight_terms: List[TamazightMatch] = field(default_factory=list)
    institutions: List[SocietyEntity] = field(default_factory=list)
    universities: List[SocietyEntity] = field(default_factory=list)
    football_clubs: List[SocietyEntity] = field(default_factory=list)
    postal_accounts: List[PostalAccountMatch] = field(default_factory=list)
    scam_warning: bool = False
    summary: str = ""


def get_society_data() -> Dict[str, Any]:
    """Load and cache algerian_society.json."""
    global _society_cache
    if _society_cache is not None:
        return _society_cache
    path = _DATA_DIR / "algerian_society.json"
    if path.exists():
        _society_cache = json.loads(path.read_text(encoding="utf-8"))
    else:
        _society_cache = {}
    return _society_cache


def _match_alias(norm_text: str, raw_lower: str, alias: str) -> Optional[str]:
    if not alias:
        return None
    low = alias.lower().strip()
    norm_alias = normalize(low)
    for target, cand in ((raw_lower, low), (norm_text, norm_alias)):
        if cand not in target:
            continue
        if len(cand) >= 4:
            escaped = re.escape(cand)
            if re.search(rf"(?<![\w\u0600-\u06FF]){escaped}(?![\w\u0600-\u06FF])", target, re.IGNORECASE):
                return alias
        else:
            escaped = re.escape(cand)
            if re.search(rf"(?:^|\s|[.,!?;:()]){escaped}(?=$|\s|[.,!?;:()])", target, re.IGNORECASE):
                return alias
    return None


def detect_tamazight_terms(text: str) -> List[TamazightMatch]:
    """Detect common Algerian Tamazight / Kabyle / Chaoui / Tuareg words in Arabic or Latin script."""
    if not text:
        return []
    data = get_society_data()
    raw_low = text.lower()
    norm_t = normalize(raw_low)
    matches: List[TamazightMatch] = []
    seen = set()

    for item in data.get("tamazight_terms", []):
        term_ar = str(item.get("term", ""))
        latin = str(item.get("latin", ""))
        hit = _match_alias(norm_t, raw_low, term_ar) or _match_alias(norm_t, raw_low, latin)
        if hit and term_ar not in seen:
            seen.add(term_ar)
            matches.append(TamazightMatch(
                term=term_ar,
                latin=latin,
                variant=str(item.get("variant", "Tamazight")),
                meaning_ar=str(item.get("meaning_ar", "")),
                category=str(item.get("category", "general")),
                matched_text=hit,
            ))
    return matches


def extract_society_entities(text: str) -> Dict[str, List[SocietyEntity]]:
    """Extract Algerian public institutions, universities, and football clubs from text."""
    out: Dict[str, List[SocietyEntity]] = {
        "institutions": [],
        "universities": [],
        "football_clubs": [],
    }
    if not text:
        return out
    data = get_society_data()
    raw_low = text.lower()
    norm_t = normalize(raw_low)

    for key, kind in (
        ("institutions", "institution"),
        ("universities", "university"),
        ("football_clubs", "football_club"),
    ):
        seen = set()
        for item in data.get(key, []):
            code = str(item.get("code", ""))
            aliases = list(item.get("aliases", [])) + [item.get("name_ar", "")]
            for alias in aliases:
                hit = _match_alias(norm_t, raw_low, str(alias))
                if hit and code not in seen:
                    seen.add(code)
                    meta = {k: v for k, v in item.items() if k not in ("code", "name_ar", "aliases")}
                    out[key].append(SocietyEntity(
                        code=code,
                        name_ar=str(item.get("name_ar", "")),
                        kind=kind,
                        matched_text=hit,
                        metadata=meta,
                    ))
                    break
    return out


def parse_algerian_rip_ccp(text: str, mask: bool = False) -> Dict[str, Any]:
    """Extract and structurally validate 20-digit Algérie Poste RIPs and CCP numbers."""
    if not text:
        return {"accounts": [], "scam_warning": False}

    accounts: List[PostalAccountMatch] = []
    seen_norm = set()

    for m in _RE_RIP_20.finditer(text):
        raw_rip = m.group(1).strip()
        digits = re.sub(r"[\s\-]", "", raw_rip)
        if len(digits) == 20 and digits.startswith("00799999"):
            ccp_10 = digits[8:18]
            rip_key = digits[18:20]
            exp_rip_key = compute_rip_key(ccp_10)
            masked = f"{digits[:8]}******{digits[14:]}" if mask else digits
            if digits not in seen_norm:
                seen_norm.add(digits)
                accounts.append(PostalAccountMatch(
                    kind="RIP",
                    raw=raw_rip,
                    normalized=digits,
                    ccp_account=ccp_10.lstrip("0") or "0",
                    key=rip_key,
                    is_algerie_poste_rip=True,
                    is_valid_structure=True,
                    masked=masked,
                    expected_key=exp_rip_key,
                    checksum_valid=(rip_key == exp_rip_key),
                ))

    for m in _RE_CCP_CL.finditer(text):
        acct = m.group(1)
        cle = m.group(2).zfill(2) if m.group(2) else None
        exp_ccp_key = compute_ccp_key(acct)
        norm_ccp = f"{acct}/{cle}" if cle else acct
        if acct not in seen_norm and not any(a.ccp_account == acct.lstrip("0") for a in accounts):
            seen_norm.add(acct)
            masked = (f"***{acct[-3:]}/{cle}" if cle else f"***{acct[-3:]}") if mask else norm_ccp
            accounts.append(PostalAccountMatch(
                kind="CCP",
                raw=m.group(0).strip(),
                normalized=norm_ccp,
                ccp_account=acct,
                key=cle,
                is_algerie_poste_rip=False,
                is_valid_structure=5 <= len(acct) <= 10,
                masked=masked,
                expected_key=exp_ccp_key,
                checksum_valid=(cle == exp_ccp_key) if cle is not None else None,
            ))

    low = text.lower()
    scam_warning = bool(accounts or "baridimob" in low or "بريدي موب" in low) and any(k in low for k in _SCAM_KEYWORDS)
    return {
        "accounts": accounts,
        "scam_warning": scam_warning,
    }


def get_algerian_holidays(month: Optional[int] = None, day: Optional[int] = None) -> Dict[str, Any]:
    """Return official fixed & religious Algerian holidays, optionally matching a specific month/day."""
    data = get_society_data()
    fixed = list(data.get("fixed_holidays", []))
    lunar = list(data.get("lunar_holidays_info", []))
    matched = None
    if month is not None and day is not None:
        matched = next((h for h in fixed if h.get("month") == int(month) and h.get("day") == int(day)), None)
    return {
        "matched_fixed_holiday": matched,
        "fixed_holidays": fixed,
        "lunar_holidays_info": lunar,
    }


def analyze_algerian_society(text: str, mask_postal: bool = False) -> SocietyAnalysisResult:
    """Run complete Algerian society analysis (Tamazight, institutions, universities, clubs, RIP/CCP)."""
    tam = detect_tamazight_terms(text)
    ents = extract_society_entities(text)
    rip_info = parse_algerian_rip_ccp(text, mask=mask_postal)
    postal: List[PostalAccountMatch] = rip_info["accounts"]
    scam_warn = bool(rip_info["scam_warning"])

    parts: List[str] = []
    if tam:
        parts.append("أمازيغية: " + "، ".join(f"{t.term} ({t.meaning_ar})" for t in tam))
    if ents["institutions"]:
        parts.append("مؤسسات: " + "، ".join(i.name_ar for i in ents["institutions"]))
    if ents["universities"]:
        parts.append("جامعات: " + "، ".join(u.name_ar for u in ents["universities"]))
    if ents["football_clubs"]:
        parts.append("كرة القدم: " + "، ".join(c.name_ar for c in ents["football_clubs"]))
    if postal:
        parts.append("حسابات بريدية: " + "، ".join(f"{p.kind}:{p.masked}" for p in postal))
    if scam_warn:
        parts.append("تنبيه أمني: احتمال محاولة تصيد أو طلب رمز سري")

    has_any = bool(tam or ents["institutions"] or ents["universities"] or ents["football_clubs"] or postal or scam_warn)
    return SocietyAnalysisResult(
        has_society_signals=has_any,
        tamazight_terms=tam,
        institutions=ents["institutions"],
        universities=ents["universities"],
        football_clubs=ents["football_clubs"],
        postal_accounts=postal,
        scam_warning=scam_warn,
        summary=" | ".join(parts),
    )
