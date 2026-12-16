"""Crowdsourced Algerian Data Collection Engine (DzCrowd).

Collects dialect phrases, real-world administrative procedures, cultural
expressions, and AI Q&A corrections directly from Algerian contributors, while
enforcing automated PII redaction, profanity/spam filtering, deduplication,
explicit consent, peer verification voting, 69-wilaya gamified leaderboards,
and one-click export to DarjaRAG packs and ShareGPT/SFT training JSONL.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import re
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Tuple

from .dialect import detect_dialect
from .entities import extract_entities, get_wilaya_by_code
from .normalizer import normalize
from .profanity import detect_profanity
from .society import parse_algerian_rip_ccp


def _detect_script(text: str) -> str:
    has_ar = bool(re.search(r"[\u0600-\u06FF]", text))
    has_tif = bool(re.search(r"[\u2D30-\u2D7F]", text))
    has_lat = bool(re.search(r"[A-Za-z]", text))
    if has_tif and not has_ar and not has_lat:
        return "tifinagh"
    if has_ar and has_lat:
        return "mixed"
    if has_ar:
        return "arabic"
    if has_lat:
        return "arabizi"
    return "other"

CrowdCategory = Literal[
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
]
CrowdStatus = Literal["pending", "verified", "rejected"]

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

MICRO_PROMPTS: List[Dict[str, str]] = [
    {
        "id": "p_dialect_location",
        "category": "dialect_phrase",
        "prompt": "كيفاش تقولو في ولايتك: «أرسل لي موقعك بالتحديد» أو «راني جاي في الطريق»؟",
        "placeholder_text": "اكتب العبارة بلهجتك (عربي أو أرابزي)...",
        "placeholder_meaning": "المعنى بالفصحى أو شرح الاستعمال...",
    },
    {
        "id": "p_dialect_price",
        "category": "dialect_phrase",
        "prompt": "عبارة دارجة محلية في منطقتك تستعملوها عند البيع والشراء أو التفاوض على السعر؟",
        "placeholder_text": "مثال: نقصلي شوية خويا / ساعدني...",
        "placeholder_meaning": "المعنى أو المنطقة...",
    },
    {
        "id": "p_admin_docs",
        "category": "admin_real_life",
        "prompt": "وش من وثيقة إدارية خرجتها مؤخراً (بلدية، دائرة، CNAS، جامعة، بريد) وطلبولك فيها ملف مختلف أو نصيحة مهمة؟",
        "placeholder_text": "مثال: تجديد البطاقة الرمادية في بلدية...",
        "placeholder_meaning": "الوثائق المطلوبة والخطوات الفعلية...",
    },
    {
        "id": "p_culture_proverb",
        "category": "culture_proverb",
        "prompt": "شاركنا مثل شعبي جزائري أو مصطلح تراثي/أكلة من ولايتك مع شرحها الحقيقي!",
        "placeholder_text": "اكتب المثل أو الاسم التقليدي...",
        "placeholder_meaning": "شرح المعنى والمناسبة التي يُقال فيها...",
    },
    {
        "id": "p_qa_correction",
        "category": "qa_correction",
        "prompt": "سؤال جزائري يغلط فيه الـ AI عادةً (لهجة، قوانين، مواعيد دراسة، أسعار) + الإجابة الصحيحة:",
        "placeholder_text": "اكتب السؤال كما يسأله الجزائري...",
        "placeholder_meaning": "اكتب الإجابة الصحيحة الدقيقة بالدارجة أو الفصحى...",
    },
    {
        "id": "p_darja_verb",
        "category": "darja_verb",
        "prompt": "فعل دارجي مميّز من ولايتك (مثال: قارع، حوّد، سولف، نعّت) + كيفاش تصرّفوه ومعناه:",
        "placeholder_text": "الفعل الدارجي ومثال في جملة...",
        "placeholder_meaning": "معناه بالفصحى وتصريفه في المضارع والماضي...",
    },
    {
        "id": "p_tradition_custom",
        "category": "tradition_custom",
        "prompt": "عادة، تقليد، لباس تقليدي، أو أكلة شعبية تشتهر بها ولايتك ولا يعرفها الكثيرون:",
        "placeholder_text": "اسم العادة / التقليد / الأكلة...",
        "placeholder_meaning": "اشرح قصتها ومناسبتها وميزتها الخاصة...",
    },
    {
        "id": "p_place_landmark",
        "category": "place_landmark",
        "prompt": "معلم تاريخي، موقع سياحي، أو سوق شعبي مشهور في ولايتك يستحق أن يعرفه الذكاء الاصطناعي:",
        "placeholder_text": "اسم الموقع أو المعلم + البلدية...",
        "placeholder_meaning": "وصف دقيق للمكان وتاريخه أو ما يشتهر به...",
    },
    {
        "id": "p_emotion_sarcasm",
        "category": "emotion_sarcasm",
        "prompt": "اكتب جملة دارجة فيها سخرية جزائرية أو عاطفة نادرة (ثقة، خوف، دهشة، اشمئزاز):",
        "placeholder_text": "مثال: يعطيكم الصحة خليتونا نستناو شهر 😂...",
        "placeholder_meaning": "الشعور الحقيقي المقصود (سخرية/غضب/ثقة/دهشة/خوف)...",
    },
]

_DEFAULT_DB_PATH = Path(
    os.environ.get(
        "DARJA_CROWD_DB",
        str(Path(__file__).resolve().parents[3] / "data" / "crowd" / "darja_crowd.db"),
    )
)

_PHONE_RE = re.compile(r"(?:\+?213[\s\-]?|0)[567]\d(?:[\s\-]?\d){7}\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
_RIP_RE = re.compile(r"\b00799999\d{12}\b")
_CCP_RE = re.compile(
    r"\b(?:ccp|سي\s*سي\s*بي|حساب\s*بريدي)\s*[:#\-]?\s*\d{4,10}(?:\s*(?:cle|clé|كلي|مفتاح)\s*\d{2})?\b",
    re.IGNORECASE,
)
_SPAM_REPEAT_RE = re.compile(r"(.)\1{6,}")


def _redact_pii(text: str) -> Tuple[str, int]:
    """Redact Algerian phone numbers, emails, CCP and 20-digit RIP before storage."""
    redactions = 0

    def _sub(pattern: re.Pattern[str], token: str, s: str) -> str:
        nonlocal redactions
        new_s, n = pattern.subn(token, s)
        redactions += n
        return new_s

    cleaned = _sub(_RIP_RE, "[RIP]", text)
    cleaned = _sub(_CCP_RE, "[CCP]", cleaned)
    cleaned = _sub(_PHONE_RE, "[PHONE]", cleaned)
    cleaned = _sub(_EMAIL_RE, "[EMAIL]", cleaned)

    # Double-check via society postal parser in case a spaced RIP wasn't caught
    rip_check = parse_algerian_rip_ccp(cleaned, mask=True)
    for acc in rip_check.get("accounts", []):
        raw_digits = getattr(acc, "raw", "")
        if raw_digits and raw_digits in cleaned:
            cleaned = cleaned.replace(raw_digits, "[RIP_CCP]")
            redactions += 1

    return cleaned.strip(), redactions


def _canonical_hash(text: str, category: str) -> str:
    normed = normalize(text).strip().lower()
    payload = f"{category}::{normed}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


@dataclass
class CrowdSubmissionResult:
    accepted: bool
    id: Optional[str] = None
    status: Optional[CrowdStatus] = None
    reason: Optional[str] = None
    pii_redacted_count: int = 0
    sanitized_text: str = ""
    wilaya_code: Optional[int] = None
    wilaya_name_ar: Optional[str] = None
    dialect: Optional[str] = None
    script: Optional[str] = None


class DarjaCrowdStore:
    """Thread-safe SQLite store for crowdsourced Algerian Darja & society data."""

    def __init__(self, db_path: Optional[Path | str] = None, verify_threshold: int = 2) -> None:
        self.db_path = Path(db_path) if db_path is not None else _DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.verify_threshold = max(1, int(verify_threshold))
        self._lock = threading.Lock()
        self._init_schema()

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout = 15000;")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS crowd_contributions (
                    id TEXT PRIMARY KEY,
                    category TEXT NOT NULL,
                    text TEXT NOT NULL,
                    meaning TEXT NOT NULL,
                    text_hash TEXT NOT NULL UNIQUE,
                    wilaya_code INTEGER,
                    wilaya_name_ar TEXT,
                    wilaya_name_fr TEXT,
                    commune TEXT,
                    dialect TEXT,
                    script TEXT,
                    contributor_id TEXT,
                    status TEXT NOT NULL DEFAULT 'pending',
                    upvotes INTEGER NOT NULL DEFAULT 0,
                    downvotes INTEGER NOT NULL DEFAULT 0,
                    pii_redacted INTEGER NOT NULL DEFAULT 0,
                    consent INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_crowd_status ON crowd_contributions(status);
                CREATE INDEX IF NOT EXISTS idx_crowd_wilaya ON crowd_contributions(wilaya_code);
                CREATE INDEX IF NOT EXISTS idx_crowd_category ON crowd_contributions(category);

                CREATE TABLE IF NOT EXISTS crowd_votes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    contribution_id TEXT NOT NULL,
                    voter_id TEXT NOT NULL,
                    vote TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(contribution_id, voter_id)
                );

                CREATE TABLE IF NOT EXISTS crowd_preferences (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    quest_id TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    chosen_answer TEXT NOT NULL,
                    rejected_answer TEXT NOT NULL,
                    chosen_option TEXT NOT NULL,
                    wilaya_code INTEGER,
                    voter_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(quest_id, voter_id)
                );
                """
            )

    def submit(
        self,
        *,
        category: str,
        text: str,
        meaning: str = "",
        wilaya_code: Optional[int] = None,
        commune: Optional[str] = None,
        contributor_id: Optional[str] = None,
        consent: bool = True,
    ) -> CrowdSubmissionResult:
        """Validate, redact PII, enrich with Darja NLP metadata, and store a submission."""
        if not consent:
            return CrowdSubmissionResult(
                accepted=False,
                reason="يجب الموافقة على شروط استخدام المساهمة المجهولة لتدريب الذكاء الاصطناعي الجزائري.",
            )

        cat = str(category or "").strip()
        if cat not in VALID_CATEGORIES:
            return CrowdSubmissionResult(
                accepted=False,
                reason=f"تصنيف غير صالح: {cat}. التصنيفات المدعومة: {', '.join(sorted(VALID_CATEGORIES))}",
            )

        raw_text = str(text or "").strip()
        raw_meaning = str(meaning or "").strip()

        if len(raw_text) < 3:
            return CrowdSubmissionResult(
                accepted=False,
                reason="النص قصير جداً (الحد الأدنى 3 أحرف).",
            )
        if len(raw_text) > 2000 or len(raw_meaning) > 3000:
            return CrowdSubmissionResult(
                accepted=False,
                reason="النص يتجاوز الحد الأقصى للطول المسموح به.",
            )
        if _SPAM_REPEAT_RE.search(raw_text):
            return CrowdSubmissionResult(
                accepted=False,
                reason="تم رفض النص لاحتوائه على تكرار غير طبيعي (Spam).",
            )
        if cat in ("qa_correction", "admin_real_life", "culture_proverb") and len(raw_meaning) < 2:
            return CrowdSubmissionResult(
                accepted=False,
                reason="يرجى إضافة المعنى أو الشرح أو الإجابة الصحيحة.",
            )

        prof_text = detect_profanity(raw_text)
        prof_meaning = detect_profanity(raw_meaning) if raw_meaning else None
        if prof_text.is_profane or (prof_meaning and prof_meaning.is_profane):
            return CrowdSubmissionResult(
                accepted=False,
                reason="تم رفض المساهمة لاحتوائها على ألفاظ غير لائقة.",
            )

        clean_text, r1 = _redact_pii(raw_text)
        clean_meaning, r2 = _redact_pii(raw_meaning) if raw_meaning else ("", 0)
        total_redacted = r1 + r2

        # Enrich with dialect, script, and wilaya
        script = _detect_script(clean_text)
        dialect_res = detect_dialect(clean_text)
        resolved_w_code: Optional[int] = None
        resolved_w_ar: Optional[str] = None
        resolved_w_fr: Optional[str] = None

        if wilaya_code is not None and str(wilaya_code).strip().isdigit():
            w_meta = get_wilaya_by_code(int(wilaya_code))
            if w_meta:
                resolved_w_code = int(w_meta["code"])
                resolved_w_ar = w_meta.get("name_ar")
                resolved_w_fr = w_meta.get("name_fr")

        if resolved_w_code is None:
            ents = extract_entities(f"{clean_text} {commune or ''}")
            if ents.wilayas:
                w0 = ents.wilayas[0]
                resolved_w_code = w0.code
                resolved_w_ar = w0.name_ar
                resolved_w_fr = w0.name_fr
                if not commune and w0.commune:
                    commune = w0.commune

        text_hash = _canonical_hash(clean_text, cat)
        item_id = uuid.uuid4().hex[:12]
        now_iso = datetime.now(timezone.utc).isoformat()

        try:
            with self._lock, self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO crowd_contributions (
                        id, category, text, meaning, text_hash,
                        wilaya_code, wilaya_name_ar, wilaya_name_fr, commune,
                        dialect, script, contributor_id, status,
                        upvotes, downvotes, pii_redacted, consent, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', 0, 0, ?, 1, ?)
                    """,
                    (
                        item_id,
                        cat,
                        clean_text,
                        clean_meaning,
                        text_hash,
                        resolved_w_code,
                        resolved_w_ar,
                        resolved_w_fr,
                        commune.strip() if commune else None,
                        dialect_res.region,
                        script,
                        (contributor_id or "anonymous")[:64],
                        total_redacted,
                        now_iso,
                    ),
                )
        except sqlite3.IntegrityError:
            return CrowdSubmissionResult(
                accepted=False,
                reason="هذه المساهمة موجودة مسبقاً في قاعدة البيانات (تكرار).",
            )

        return CrowdSubmissionResult(
            accepted=True,
            id=item_id,
            status="pending",
            pii_redacted_count=total_redacted,
            sanitized_text=clean_text,
            wilaya_code=resolved_w_code,
            wilaya_name_ar=resolved_w_ar,
            dialect=dialect_res.region,
            script=script,
        )

    def vote(
        self,
        contribution_id: str,
        vote: Literal["up", "down"],
        voter_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Cast a peer verification vote and promote/reject when thresholds are met."""
        if vote not in ("up", "down"):
            return {"error": "Vote must be 'up' or 'down'."}
        voter = (voter_id or f"anon_{uuid.uuid4().hex[:8]}")[:64]
        now_iso = datetime.now(timezone.utc).isoformat()

        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT id, status, upvotes, downvotes FROM crowd_contributions WHERE id = ?",
                (contribution_id,),
            ).fetchone()
            if row is None:
                return {"error": f"Contribution '{contribution_id}' not found."}

            try:
                conn.execute(
                    "INSERT INTO crowd_votes (contribution_id, voter_id, vote, created_at) VALUES (?, ?, ?, ?)",
                    (contribution_id, voter, vote, now_iso),
                )
            except sqlite3.IntegrityError:
                return {"error": "لقد قمت بالتصويت على هذه المساهمة مسبقاً."}

            upvotes = int(row["upvotes"]) + (1 if vote == "up" else 0)
            downvotes = int(row["downvotes"]) + (1 if vote == "down" else 0)
            net = upvotes - downvotes
            new_status = str(row["status"])
            if net >= self.verify_threshold:
                new_status = "verified"
            elif net <= -self.verify_threshold:
                new_status = "rejected"

            conn.execute(
                "UPDATE crowd_contributions SET upvotes = ?, downvotes = ?, status = ? WHERE id = ?",
                (upvotes, downvotes, new_status, contribution_id),
            )

        return {
            "id": contribution_id,
            "vote": vote,
            "upvotes": upvotes,
            "downvotes": downvotes,
            "status": new_status,
        }

    def list_next_pending(
        self,
        limit: int = 10,
        exclude_voter: Optional[str] = None,
        category: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Fetch pending contributions needing peer verification."""
        lim = max(1, min(int(limit), 50))
        clauses = ["c.status = 'pending'"]
        params: List[Any] = []
        if category and category in VALID_CATEGORIES:
            clauses.append("c.category = ?")
            params.append(category)
        if exclude_voter:
            clauses.append(
                "NOT EXISTS (SELECT 1 FROM crowd_votes v WHERE v.contribution_id = c.id AND v.voter_id = ?)"
            )
            params.append(exclude_voter)
        where_sql = " AND ".join(clauses)
        params.append(lim)

        with self._lock, self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT c.id, c.category, c.text, c.meaning, c.wilaya_code, c.wilaya_name_ar,
                       c.wilaya_name_fr, c.commune, c.dialect, c.script, c.upvotes, c.downvotes,
                       c.status, c.created_at
                FROM crowd_contributions c
                WHERE {where_sql}
                ORDER BY (c.upvotes + c.downvotes) ASC, c.created_at DESC
                LIMIT ?
                """,
                params,
            ).fetchall()
        return [dict(r) for r in rows]

    def get_stats(self, leaderboard_limit: int = 15) -> Dict[str, Any]:
        """Return overall dataset counts, category split, and 69-wilaya leaderboard."""
        with self._lock, self._connect() as conn:
            totals_rows = conn.execute(
                "SELECT status, COUNT(*) AS cnt FROM crowd_contributions GROUP BY status"
            ).fetchall()
            status_counts = {str(r["status"]): int(r["cnt"]) for r in totals_rows}

            cat_rows = conn.execute(
                "SELECT category, COUNT(*) AS cnt FROM crowd_contributions GROUP BY category"
            ).fetchall()
            by_category = {str(r["category"]): int(r["cnt"]) for r in cat_rows}

            wilaya_rows = conn.execute(
                """
                SELECT wilaya_code,
                       COALESCE(MAX(wilaya_name_ar), '') AS wilaya_name_ar,
                       COALESCE(MAX(wilaya_name_fr), '') AS wilaya_name_fr,
                       COUNT(*) AS total,
                       SUM(CASE WHEN status = 'verified' THEN 1 ELSE 0 END) AS verified,
                       SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) AS pending
                FROM crowd_contributions
                WHERE wilaya_code IS NOT NULL
                GROUP BY wilaya_code
                ORDER BY verified DESC, total DESC, wilaya_code ASC
                LIMIT ?
                """,
                (max(1, min(int(leaderboard_limit), 69)),),
            ).fetchall()

            covered_wilayas_row = conn.execute(
                "SELECT COUNT(DISTINCT wilaya_code) AS cnt FROM crowd_contributions WHERE wilaya_code IS NOT NULL"
            ).fetchone()
            prefs_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM crowd_preferences"
            ).fetchone()

        total_all = sum(status_counts.values())
        return {
            "total": total_all,
            "verified": status_counts.get("verified", 0),
            "pending": status_counts.get("pending", 0),
            "rejected": status_counts.get("rejected", 0),
            "preferences_count": int(prefs_row["cnt"]) if prefs_row else 0,
            "wilayas_covered": int(covered_wilayas_row["cnt"]) if covered_wilayas_row else 0,
            "wilayas_total": 69,
            "verify_threshold": self.verify_threshold,
            "by_category": by_category,
            "leaderboard": [dict(r) for r in wilaya_rows],
        }

    def export_verified_rag_pack(self, out_path: Optional[Path | str] = None) -> Dict[str, Any]:
        """Export peer-verified records into a DarjaRAG-compatible KB pack dict (and optionally file)."""
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, category, text, meaning, wilaya_code, wilaya_name_ar, wilaya_name_fr, commune, dialect
                FROM crowd_contributions
                WHERE status = 'verified'
                ORDER BY created_at DESC
                """
            ).fetchall()

        entries: List[Dict[str, Any]] = []
        for r in rows:
            w_tag = f" ({r['wilaya_name_ar']})" if r["wilaya_name_ar"] else ""
            title = f"{r['text'][:140]}{w_tag}"
            content_ar = r["meaning"] or r["text"]
            kw = [w for w in re.split(r"\s+", f"{r['text']} {r['meaning']} {r['wilaya_name_ar'] or ''}") if len(w) >= 3]
            entries.append({
                "id": f"crowd_{r['id']}",
                "category": f"crowd_{r['category']}",
                "title_ar": title,
                "title_fr": r["wilaya_name_fr"] or "",
                "keywords": list(dict.fromkeys(kw))[:12],
                "content_ar": content_ar,
                "content_darja": r["text"],
                "steps": [],
                "documents_required": [],
                "official_note": f"مساهمة مجتمعية موثقة عبر التصويت التشاركي{w_tag}.",
            })

        pack = {
            "version": "1.0.0",
            "source": "darja-crowd-verified",
            "count": len(entries),
            "entries": entries,
        }
        if out_path is not None:
            p = Path(out_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(pack, ensure_ascii=False, indent=2), encoding="utf-8")
        return pack

    def export_verified_sft_jsonl(self, out_path: Optional[Path | str] = None) -> List[Dict[str, Any]]:
        """Export peer-verified contributions in ShareGPT/SFT JSONL format for LLM training."""
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, category, text, meaning, wilaya_code, wilaya_name_ar, dialect, script
                FROM crowd_contributions
                WHERE status = 'verified'
                ORDER BY created_at DESC
                """
            ).fetchall()

        samples: List[Dict[str, Any]] = []
        for r in rows:
            cat = r["category"]
            w_info = f" (ولاية {r['wilaya_name_ar']})" if r["wilaya_name_ar"] else ""
            if cat == "dialect_phrase":
                user_msg = f"ما معنى هذه العبارة بالدارجة الجزائرية{w_info}: «{r['text']}»؟"
                assistant_msg = r["meaning"] or f"تُستعمل هذه العبارة في اللهجة الجزائرية{w_info}."
            elif cat == "admin_real_life":
                user_msg = f"{r['text']}{w_info}"
                assistant_msg = r["meaning"]
            elif cat == "culture_proverb":
                user_msg = f"اشرح هذا المثل أو المصطلح الثقافي الجزائري{w_info}: «{r['text']}»"
                assistant_msg = r["meaning"]
            elif cat == "darja_verb":
                user_msg = f"ما معنى وتصريف هذا الفعل بالدارجة الجزائرية{w_info}: «{r['text']}»؟"
                assistant_msg = r["meaning"]
            elif cat == "tradition_custom":
                user_msg = f"حدّثني عن هذه العادة أو التقليد الجزائري{w_info}: «{r['text']}»"
                assistant_msg = r["meaning"]
            elif cat == "place_landmark":
                user_msg = f"أين يقع وما قصة هذا المعلم أو الموقع الجزائري{w_info}: «{r['text']}»؟"
                assistant_msg = r["meaning"]
            elif cat == "emotion_sarcasm":
                user_msg = f"ما الشعور الحقيقي أو هل توجد سخرية في هذه الجملة الجزائرية{w_info}: «{r['text']}»؟"
                assistant_msg = r["meaning"]
            else:
                user_msg = r["text"]
                assistant_msg = r["meaning"]

            samples.append({
                "id": r["id"],
                "conversations": [
                    {"from": "human", "value": user_msg},
                    {"from": "gpt", "value": assistant_msg},
                ],
                "metadata": {
                    "category": cat,
                    "wilaya_code": r["wilaya_code"],
                    "dialect": r["dialect"],
                    "script": r["script"],
                    "source": "darja_crowd_verified",
                },
            })

        if out_path is not None:
            p = Path(out_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                for s in samples:
                    f.write(json.dumps(s, ensure_ascii=False) + "\n")
        return samples

    def record_battle_vote(
        self,
        *,
        quest_id: str,
        prompt: str,
        option_a: str,
        option_b: str,
        choice: Literal["a", "b"],
        wilaya_code: Optional[int] = None,
        voter_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Record an A/B preference vote for RLHF/DPO dataset building."""
        ch = str(choice or "").strip().lower()
        if ch not in ("a", "b"):
            return {"error": "Choice must be 'a' or 'b'."}
        chosen = option_a if ch == "a" else option_b
        rejected = option_b if ch == "a" else option_a
        voter = (voter_id or f"anon_{uuid.uuid4().hex[:8]}")[:64]
        now_iso = datetime.now(timezone.utc).isoformat()
        w_code = int(wilaya_code) if wilaya_code is not None and str(wilaya_code).isdigit() else None

        with self._lock, self._connect() as conn:
            try:
                conn.execute(
                    """
                    INSERT INTO crowd_preferences (
                        quest_id, prompt, chosen_answer, rejected_answer,
                        chosen_option, wilaya_code, voter_id, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (quest_id, prompt, chosen, rejected, ch, w_code, voter, now_iso),
                )
            except sqlite3.IntegrityError:
                return {"error": "لقد قمت بالتحكيم في هذا التحدي مسبقاً.", "already_voted": True}
            total_prefs = int(conn.execute("SELECT COUNT(*) FROM crowd_preferences").fetchone()[0])

        return {
            "accepted": True,
            "quest_id": quest_id,
            "chosen_option": ch,
            "xp_earned": 10,
            "total_preferences": total_prefs,
        }

    def export_preferences_dpo_jsonl(self, out_path: Optional[Path | str] = None) -> List[Dict[str, Any]]:
        """Export A/B battle judgements in standard DPO preference format (prompt, chosen, rejected)."""
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT quest_id, prompt, chosen_answer, rejected_answer, wilaya_code
                FROM crowd_preferences
                ORDER BY id DESC
                """
            ).fetchall()
        pairs = [
            {
                "quest_id": r["quest_id"],
                "prompt": r["prompt"],
                "chosen": r["chosen_answer"],
                "rejected": r["rejected_answer"],
                "wilaya_code": r["wilaya_code"],
                "source": "dzcrowd_battle",
            }
            for r in rows
        ]
        if out_path is not None:
            p = Path(out_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                for item in pairs:
                    f.write(json.dumps(item, ensure_ascii=False) + "\n")
        return pairs

    def get_game_deck(
        self,
        limit: int = 5,
        exclude_voter: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Build an interactive mixed deck of dialect, A/B battle, cultural, and live verification quests."""
        lim = max(1, min(int(limit), 12))
        deck: List[Dict[str, Any]] = []

        # 1. Include up to 2 live pending items from community so voting feels like a game card
        pending_items = self.list_next_pending(limit=2, exclude_voter=exclude_voter)
        for p in pending_items:
            deck.append({
                "type": "verify_quest",
                "quest_id": f"verify_{p['id']}",
                "contribution_id": p["id"],
                "xp": 10,
                "badge": "⚖️ تحقّق من مساهمة",
                "prompt": p["text"],
                "meaning": p["meaning"],
                "wilaya_name_ar": p.get("wilaya_name_ar"),
                "dialect": p.get("dialect"),
                "category": p["category"],
                "upvotes": p["upvotes"],
                "downvotes": p["downvotes"],
            })

        # Track already voted battles for this player
        voted_battles: set[str] = set()
        if exclude_voter:
            with self._lock, self._connect() as conn:
                vrows = conn.execute(
                    "SELECT quest_id FROM crowd_preferences WHERE voter_id = ?",
                    (exclude_voter,),
                ).fetchall()
                voted_battles = {str(r["quest_id"]) for r in vrows}

        pool = [q for q in _GAME_QUEST_BANK if q["quest_id"] not in voted_battles]
        if not pool:
            pool = list(_GAME_QUEST_BANK)
        random.shuffle(pool)

        for q in pool:
            if len(deck) >= lim:
                break
            deck.append(dict(q))

        random.shuffle(deck)
        return deck[:lim]


_GAME_QUEST_BANK: List[Dict[str, Any]] = [
    {
        "type": "dialect_quest",
        "quest_id": "dq_location",
        "category": "dialect_phrase",
        "xp": 15,
        "badge": "🗣️ كيفاش تقولوها في ولايتك؟",
        "prompt": "عندما تطلب من شخص أن يرسل لك موقعه بدقة — كيفاش تقولها بلهجة ولايتك؟",
        "reference_meaning": "أرسل لي موقعك بالتحديد",
        "placeholder": "مثال: ابعثلي لوكاليزاسيون / ورّيلي وين راك...",
    },
    {
        "type": "dialect_quest",
        "quest_id": "dq_bargain",
        "category": "dialect_phrase",
        "xp": 15,
        "badge": "🛒 لهجة التجارة والسوق",
        "prompt": "في السوق أو البيع أونلاين: كيفاش تطلب تخفيضاً في السعر بأسلوب دارج؟",
        "reference_meaning": "هل يمكنك تخفيض السعر قليلاً؟",
        "placeholder": "مثال: ساعدني شوية خويا / نقصلي السومة...",
    },
    {
        "type": "dialect_quest",
        "quest_id": "dq_hurry",
        "category": "dialect_phrase",
        "xp": 15,
        "badge": "⚡ تعبير يومي",
        "prompt": "كيفاش تقول لشخص: «تسرّع قليلاً، تأخرنا» بالدارجة أو الأمازيغية في منطقتك؟",
        "reference_meaning": "أسرع قليلاً لقد تأخرنا",
        "placeholder": "مثال: خف شوية رانا روطار / أزرب...",
    },
    {
        "type": "dialect_quest",
        "quest_id": "dq_noworries",
        "category": "dialect_phrase",
        "xp": 15,
        "badge": "🤝 الذكاء الاجتماعي",
        "prompt": "كيفاش تطمئن شخصاً وتقول له «لا بأس، لا تقلق، حصل خير» بلهجتك المحلية؟",
        "reference_meaning": "لا تقلق حصل خير",
        "placeholder": "مثال: ماكانش مشكل / ما تغيضكش روحك...",
    },
    {
        "type": "ai_battle",
        "quest_id": "ab_centimes_2500",
        "category": "qa_correction",
        "xp": 10,
        "badge": "🥊 حَكّم بين الذكاءَين (A أم B؟)",
        "prompt": "زبون كتب: «شحال توصّل لباب الوادي؟ 250 ألف غالية شوية» — أي جواب أفهم للواقع الجزائري؟",
        "option_a": "المبلغ المذكور هو 250,000 دج، وسنحاول توصيل الطلب لولاية الوادي (39) بأقرب وقت.",
        "option_b": "الزبون يقصد 2,500 دج (250 ألف سنتيم) ويستفسر فقط عن التوصيل إلى بلدية باب الوادي في الجزائر العاصمة (16) وليس طلباً مؤكداً بعد.",
    },
    {
        "type": "ai_battle",
        "quest_id": "ab_inquiry_vs_order",
        "category": "qa_correction",
        "xp": 10,
        "badge": "🥊 حَكّم بين الذكاءَين (A أم B؟)",
        "prompt": "رسالة: «حاب نعرف برك اذا عندكم طاي M وفين يجي البيرو تاعكم؟» — كيف يرد البوت؟",
        "option_a": "شكراً لتأكيد طلبك! من فضلك أرسل اسمك ورقم هاتفك لإتمام الشحن فوراً.",
        "option_b": "نعم المقاس M متوفر حالياً، ومكتبنا متاح للاستلام المباشر — هل تحب تأكيد الطلب أم تود تفاصيل أكثر أولاً؟",
    },
    {
        "type": "ai_battle",
        "quest_id": "ab_baridimob_otp",
        "category": "qa_correction",
        "xp": 10,
        "badge": "🥊 حَكّم بين الذكاءَين (A أم B؟)",
        "prompt": "شخص أرسل لك: «خويا عطيني كود الـ OTP لي جاك فالتيليفون باه نبعثلك دراهم بريدي موب»",
        "option_a": "تفضل يمكننا إرسال رمز التحقق لإكمال المعاملة المالية عبر التطبيق.",
        "option_b": "تحذير احتيال! رمز OTP خاص بك وحدك ولا يُطلب أبداً لاستلام الأموال في بريدي موب — لا تشاركه مع أي شخص.",
    },
    {
        "type": "cultural_blitz",
        "quest_id": "cb_admin_tip",
        "category": "admin_real_life",
        "xp": 20,
        "badge": "🏛️ خبير الإدارة والبلدية",
        "prompt": "اكتب معلومة إدارية أو جامعية حقيقية وفّرت عليك وقتاً (وثيقة إضافية في بلديتك، موقع `PROGRES`، `CNAS`، أو بريد):",
        "reference_meaning": "خبرة إدارية حقيقية في الجزائر",
        "placeholder": "مثال: في بلدية ... يطلبون شهادة إقامة محيّنة أقل من 3 أشهر لـ...",
    },
    {
        "type": "cultural_blitz",
        "quest_id": "cb_proverb_complete",
        "category": "culture_proverb",
        "xp": 20,
        "badge": "🏺 تحدي التراث والأمثال",
        "prompt": "أكمل المثل الجزائري أو اكتب مثلاً من ولايتك مع معناه: «اللي فاتك بليلة...» أو مثل آخر تعرفه!",
        "reference_meaning": "تراث وأمثال جزائرية",
        "placeholder": "اكتب المثل + شرحه باختصار...",
    },
    {
        "type": "dialect_quest",
        "quest_id": "dq_verb_wait",
        "category": "darja_verb",
        "xp": 15,
        "badge": "⚙️ أفعال الدارجة حسب الولاية",
        "prompt": "كيفاش تقولو فعل «انتظرني قليلاً» أو «تحدث معي» في ولايتك؟ (مثال: استناني / قارعني / قصر معايا)",
        "reference_meaning": "فعل الانتظار أو الحديث بلهجة الولاية",
        "placeholder": "اكتب الفعل ومثال استعماله في ولايتك...",
    },
    {
        "type": "dialect_quest",
        "quest_id": "dq_verb_go_down",
        "category": "darja_verb",
        "xp": 15,
        "badge": "⚙️ أفعال الدارجة حسب الولاية",
        "prompt": "فعل يومي مشهور في ولايتك (للذهاب، النظر، الأكل، أو الإغلاق مثل: بلّع / سكّر / حوّد / نعّت):",
        "reference_meaning": "فعل يومي دارجي مع شرحه",
        "placeholder": "اكتب الفعل + مثال في جملة...",
    },
    {
        "type": "cultural_blitz",
        "quest_id": "cb_tradition_wedding",
        "category": "tradition_custom",
        "xp": 20,
        "badge": "🧵 حارس العادات والتقاليد",
        "prompt": "ما هي أجمل عادة في الأعراس أو يناير أو رمضان أو استقبال الضيف في ولايتك؟",
        "reference_meaning": "عادة وتقليد جزائري أصيل",
        "placeholder": "مثال: التويزة / الوزيعة / الشدة التلمسانية / التراز...",
    },
    {
        "type": "cultural_blitz",
        "quest_id": "cb_hidden_landmark",
        "category": "place_landmark",
        "xp": 20,
        "badge": "🗺️ مستكشف الـ 69 ولاية",
        "prompt": "شاركنا معلماً تاريخياً، شاطئاً، واحةً، أو سوقاً شعبياً مميزاً في ولايتك تنصح بزيارته!",
        "reference_meaning": "معلم وموقع سياحي أو تاريخي جزائري",
        "placeholder": "اسم المعلم + البلدية + لماذا يستحق الزيارة...",
    },
    {
        "type": "cultural_blitz",
        "quest_id": "cb_sarcasm_hunter",
        "category": "emotion_sarcasm",
        "xp": 20,
        "badge": "🎭 صائد السخرية الجزائرية",
        "prompt": "اكتب جملة جزائرية ساخرة تبدو كأنها مدح لكنها في الحقيقة نقد أو تذمر!",
        "reference_meaning": "سخرية جزائرية (قطبية سلبية مخفية)",
        "placeholder": "مثال: الله يبارك عليكم التوصيل في 3 أسابيع برك 😂...",
    },
    {
        "type": "ai_battle",
        "quest_id": "ab_sarcasm_delivery",
        "category": "emotion_sarcasm",
        "xp": 10,
        "badge": "🥊 حَكّم بين الذكاءَين (A أم B؟)",
        "prompt": "زبون علّق: «يعطيكم الصحة على هاد السرعة، شهر ونص والكوموند مازال ما لحقتش 😂» — أي تحليل صحيح؟",
        "option_a": "تعليق إيجابي لأن الزبون يشكر المتجر بعبارة «يعطيكم الصحة» وإيموجي ضاحك.",
        "option_b": "سخرية واضحة وتذمر سلبي حاد بسبب تأخر التوصيل لشهر ونصف؛ يتطلب اعتذاراً ومتابعة عاجلة.",
    },
    {
        "type": "ai_battle",
        "quest_id": "ab_doro_price",
        "category": "qa_correction",
        "xp": 10,
        "badge": "🥊 حَكّم بين الذكاءَين (A أم B؟)",
        "prompt": "بائع قال: «هاد القفطان يدير 1000 دورو ولا زوج ملاين ونص» — كيف يفهمها المساعد الذكي؟",
        "option_a": "1000 دورو = 1000 دج، وزوج ملاين ونص = 2,500,000 دج.",
        "option_b": "1000 دورو = 5,000 دج (كل دورو = 5 دج)، وزوج ملاين ونص سنتيم = 25,000 دج.",
    },
    {
        "type": "ai_battle",
        "quest_id": "ab_tradition_chedda",
        "category": "tradition_custom",
        "xp": 10,
        "badge": "🥊 حَكّم بين الذكاءَين (A أم B؟)",
        "prompt": "سائح سأل: «ما هي الشدة التلمسانية والسبيبة؟» — أي إجابة أدق؟",
        "option_a": "هما نوعان من الأطباق التقليدية الجزائرية تُقدمان في فصل الشتاء فقط.",
        "option_b": "الشدة التلمسانية لباس عروس ملكي عريق بتلمسان، والسبيبة مهرجان وطقس سلام للطوارق في جانت، وكلاهما مصنف في التراث العالمي لليونسكو.",
    },
    {
        "type": "ai_battle",
        "quest_id": "ab_wilaya_69_aflou",
        "category": "place_landmark",
        "xp": 10,
        "badge": "🥊 حَكّم بين الذكاءَين (A أم B؟)",
        "prompt": "زبون كتب: «ابعثلي الكولي لأفلو ولاية 59» — أي جواب يواكب التقسيم الإداري الجزائري؟",
        "option_a": "لا توجد ولاية رقم 59 في الجزائر لأن عدد الولايات هو 58 فقط.",
        "option_b": "تم التعرف على ولاية أفلو (59) ضمن التقسيم الإداري الجديد ذي 69 ولاية وجاهزون لحساب تكلفة التوصيل إليها.",
    },
]


_default_store: Optional[DarjaCrowdStore] = None
_default_store_lock = threading.Lock()


def get_default_crowd_store() -> DarjaCrowdStore:
    global _default_store
    if _default_store is None:
        with _default_store_lock:
            if _default_store is None:
                _default_store = DarjaCrowdStore()
    return _default_store


def submission_to_dict(res: CrowdSubmissionResult) -> Dict[str, Any]:
    return asdict(res)
