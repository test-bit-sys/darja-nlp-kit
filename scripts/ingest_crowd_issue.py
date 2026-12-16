"""Automated DzCrowd GitHub Issue Validator & Ingestor (Law 18-07 Safe).

Parses structured JSON blocks from `[DzCrowd]` GitHub Issues, enforces:
  1. Algerian Law 18-07 PII redaction (phones, RIP, CCP, emails, plates, NIN)
  2. Profanity & spam guard via darja_nlp
  3. Wilaya (1..69) & category validation
  4. Content deduplication (SHA-256)
  5. Optional append to `data/crowd/community_verified.jsonl` (or validation-only mode for CI)

Usage:
    python scripts/ingest_crowd_issue.py --issue-body-file issue.md --validate-only
    python scripts/ingest_crowd_issue.py --issue-body-file issue.md --out data/crowd/community_verified.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
PY_PKG = ROOT / "packages" / "python"
if str(PY_PKG) not in sys.path:
    sys.path.insert(0, str(PY_PKG))

from darja_nlp.profanity import detect_profanity  # noqa: E402
from darja_nlp.entities import get_wilaya_by_code  # noqa: E402

VALID_CATEGORIES = {
    "dialect_phrase",
    "admin_real_life",
    "culture_proverb",
    "qa_correction",
    "darja_verb",
    "tradition_custom",
    "place_landmark",
    "emotion_sarcasm",
    "cod_ecommerce",
    "tamazight_term",
}

_PII_PATTERNS: List[Tuple[re.Pattern[str], str]] = [
    (re.compile(r"(?:\+?213[\s\-]?|0)[567]\d(?:[\s\-]?\d){7}\b"), "[PHONE]"),
    (re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"), "[EMAIL]"),
    (re.compile(r"\b00799999\d{12}\b"), "[RIP]"),
    (re.compile(r"\b(?:ccp|سي\s*سي\s*بي|حساب\s*بريدي)\s*[:#\-]?\s*\d{4,10}(?:\s*(?:cle|clé|كلي|مفتاح)\s*\d{2})?\b", re.I), "[CCP]"),
    (re.compile(r"\b\d{5,6}[\s\-](?:1\d{2}|2\d{2}|3\d{2})[\s\-](?:0[1-9]|[1-5]\d|6[0-9])\b"), "[PLATE]"),
    (re.compile(r"\b\d{18}\b"), "[NIN]"),
]
_JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)```", re.I)


def scrub_pii(text: str) -> Tuple[str, int]:
    out = str(text or "").strip()
    total = 0
    for rx, tok in _PII_PATTERNS:
        out, n = rx.subn(tok, out)
        total += n
    return re.sub(r"\s+", " ", out).strip(), total


def parse_issue_contributions(body: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    contribs: List[Dict[str, Any]] = []
    battles: List[Dict[str, Any]] = []
    for match in _JSON_BLOCK_RE.finditer(body or ""):
        raw = match.group(1).strip()
        try:
            obj = json.loads(raw)
        except Exception:
            continue
        if isinstance(obj, dict):
            if "contributions" in obj or "battle_preferences" in obj:
                for c in obj.get("contributions") or []:
                    if isinstance(c, dict):
                        contribs.append(c)
                for b in obj.get("battle_preferences") or []:
                    if isinstance(b, dict):
                        battles.append(b)
            elif "text" in obj:
                contribs.append(obj)
            elif "chosen" in obj and "rejected" in obj:
                battles.append(obj)
        elif isinstance(obj, list):
            for item in obj:
                if isinstance(item, dict) and "text" in item:
                    contribs.append(item)
    return contribs, battles


def validate_and_sanitize(body: str) -> Dict[str, Any]:
    raw_contribs, raw_battles = parse_issue_contributions(body)
    accepted: List[Dict[str, Any]] = []
    accepted_battles: List[Dict[str, Any]] = []
    rejected: List[Dict[str, str]] = []
    total_pii = 0

    for item in raw_contribs:
        cat = str(item.get("category") or "dialect_phrase").strip()
        if cat not in VALID_CATEGORIES:
            rejected.append({"reason": f"invalid_category:{cat}", "text": str(item.get("text", ""))[:60]})
            continue
        t_clean, p1 = scrub_pii(str(item.get("text") or ""))
        m_clean, p2 = scrub_pii(str(item.get("meaning") or item.get("explanation") or ""))
        total_pii += p1 + p2
        if len(t_clean) < 2 or len(t_clean) > 600:
            rejected.append({"reason": "invalid_length", "text": t_clean[:60]})
            continue
        if detect_profanity(t_clean).is_profane or detect_profanity(m_clean).is_profane:
            rejected.append({"reason": "profanity_guard", "text": t_clean[:60]})
            continue
        wc_raw = item.get("wilaya_code")
        wc = int(wc_raw) if isinstance(wc_raw, (int, str)) and str(wc_raw).isdigit() and 1 <= int(wc_raw) <= 69 else None
        w_info = get_wilaya_by_code(wc) if wc else None
        chash = hashlib.sha256(f"{cat}|{t_clean.lower()}".encode("utf-8")).hexdigest()[:24]
        accepted.append(
            {
                "id": f"gh_{chash[:12]}",
                "category": cat,
                "wilaya_code": wc,
                "wilaya_name": w_info["name_ar"] if w_info else None,
                "text": t_clean,
                "meaning": m_clean,
                "pii_redactions": p1 + p2,
                "content_hash": chash,
                "verified_at": datetime.now(timezone.utc).isoformat(),
            }
        )

    for b in raw_battles:
        pr, p1 = scrub_pii(str(b.get("prompt") or ""))
        ch, p2 = scrub_pii(str(b.get("chosen") or ""))
        rj, p3 = scrub_pii(str(b.get("rejected") or ""))
        total_pii += p1 + p2 + p3
        if pr and ch and rj:
            accepted_battles.append({"prompt": pr, "chosen": ch, "rejected": rj, "wilaya_code": b.get("wilaya_code")})

    return {
        "accepted_count": len(accepted),
        "accepted_battles_count": len(accepted_battles),
        "rejected_count": len(rejected),
        "pii_redactions": total_pii,
        "accepted": accepted,
        "accepted_battles": accepted_battles,
        "rejected": rejected,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate and ingest DzCrowd GitHub Issue JSON payloads.")
    ap.add_argument("--issue-body-file", type=Path, help="Path to file containing the GitHub Issue markdown body.")
    ap.add_argument("--body", type=str, default="", help="Inline markdown body string.")
    ap.add_argument("--out", type=Path, default=None, help="Optional JSONL file to append validated records.")
    ap.add_argument("--validate-only", action="store_true", help="Only print validation JSON summary.")
    args = ap.parse_args()

    body = args.issue_body_file.read_text(encoding="utf-8") if args.issue_body_file else args.body
    report = validate_and_sanitize(body)

    if args.out and not args.validate_only and report["accepted"]:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        existing_hashes = set()
        if args.out.exists():
            for ln in args.out.read_text(encoding="utf-8").splitlines():
                if ln.strip():
                    try:
                        existing_hashes.add(json.loads(ln).get("content_hash"))
                    except Exception:
                        pass
        appended = 0
        with open(args.out, "a", encoding="utf-8") as f:
            for rec in report["accepted"]:
                if rec["content_hash"] not in existing_hashes:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    existing_hashes.add(rec["content_hash"])
                    appended += 1
        report["appended_new"] = appended

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if (report["accepted_count"] > 0 or report["accepted_battles_count"] > 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())
