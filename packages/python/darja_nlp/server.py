"""
Zero-dependency HTTP Microservice Server for Algerian Darja NLP.
Ideal for n8n, Make.com, Flowise, local Docker containers, and webhooks.
Uses standard library http.server only.
"""
from __future__ import annotations

import json
import sys
import threading
import time
from collections import OrderedDict
from dataclasses import asdict
from http.server import HTTPServer, ThreadingHTTPServer, BaseHTTPRequestHandler
from typing import Any, Dict
from urllib.parse import parse_qs, urlparse

from .normalizer import normalize
from .arabizi import arabizi_to_arabic, arabic_to_arabizi
from .sentiment import analyze_sentiment
from .emotion import analyze_emotion
from .codeswitch import profile_code_switching
from .entities import extract_entities, get_wilayas, get_wilaya_by_code
from .ner import extract_ner, redact_pii
from .phonetic import darja_phonetic_key, darja_similarity
from .quantities import extract_quantities, extract_product_attributes
from .escalation import detect_escalation
from .dialect import detect_dialect
from .intent import identify_intent
from .cultural import (
    detect_cultural_references,
    get_cultural_data,
    get_slang_data,
    get_memes_data,
    get_franco_darja_data,
    detect_memes,
    detect_franco_darja,
)
from .dialogue import respond_to_darja
from .profanity import detect_profanity, censor_profanity
from .agent import build_agent_context, format_agent_system_prompt
from .pipeline import analyze as run_pipeline_analyze
from .rag import search_algerian_knowledge
from .lake import get_default_lake, get_lake_stats, search_knowledge_lake
from .society import (
    analyze_algerian_society,
    get_algerian_holidays,
    parse_algerian_rip_ccp,
)
from .tools_dz import (
    convert_algerian_currency,
    estimate_algerian_shipping,
    lookup_algerian_admin_guide,
    resolve_algerian_commune,
)
from .crowd import (
    MICRO_PROMPTS,
    get_default_crowd_store,
    submission_to_dict,
)
from .crowd_ui import CROWD_HTML
from .procedures import (
    find_algerian_services,
    find_delivery_stopdesks,
    get_procedures_data,
    get_required_documents,
    get_services_data,
    lookup_procedure,
)
from .knowledge_graph import (
    conjugate_darja_verb,
    get_encyclopedia_data,
    get_law_data,
    get_wilaya_profile,
    lookup_algerian_law,
    search_algerian_encyclopedia,
    unified_algerian_query,
)
from .chat import DarjaChat
from .orders import extract_order_payload

MAX_BODY_BYTES = 1_048_576  # 1 MiB request body cap
MAX_CHAT_SESSIONS = 500
CHAT_SESSION_TTL_SECONDS = 3600

_chat_sessions: "OrderedDict[str, tuple[float, DarjaChat]]" = OrderedDict()
_chat_lock = threading.Lock()


class _BodyTooLarge(Exception):
    pass


class _BadBody(Exception):
    pass


def _get_chat_session(session_id: str, persona: str) -> DarjaChat:
    """Return (or create) a bounded, TTL-expiring DarjaChat session."""
    now = time.time()
    with _chat_lock:
        for sid in [k for k, (ts, _) in _chat_sessions.items() if now - ts > CHAT_SESSION_TTL_SECONDS]:
            _chat_sessions.pop(sid, None)
        entry = _chat_sessions.pop(session_id, None)
        chat = entry[1] if entry else DarjaChat(persona=persona)  # type: ignore[arg-type]
        _chat_sessions[session_id] = (now, chat)
        while len(_chat_sessions) > MAX_CHAT_SESSIONS:
            _chat_sessions.popitem(last=False)
        return chat


HEALTH_ENDPOINTS = [
    "POST /api/analyze",
    "POST /api/order",
    "POST /api/batch",
    "POST /api/parse",
    "POST /api/intent",
    "POST /api/sentiment",
    "POST /api/dialect",
    "POST /api/escalation",
    "POST /api/quantities",
    "POST /api/culture",
    "POST /api/chat",
    "POST /api/moderate",
    "POST /api/memes",
    "POST /api/franco",
    "POST /api/normalize",
    "POST /api/arabizi",
    "POST /api/to-arabizi",
    "POST /api/ner",
    "POST /api/emotion",
    "POST /api/codeswitch",
    "POST /api/phonetic",
    "POST /api/agent-context",
    "POST /api/rag",
    "POST /api/society",
    "POST /api/tools/shipping",
    "POST /api/tools/currency",
    "POST /api/tools/admin",
    "POST /api/tools/rip",
    "POST /api/tools/commune",
    "GET  /api/wilayas",
    "GET  /api/wilayas/<code_1_to_69>",
    "GET  /api/culture",
    "GET  /api/holidays",
    "GET  /api/memes",
    "GET  /api/franco",
    "GET  /crowd",
    "GET  /api/crowd/stats",
    "GET  /api/crowd/prompts",
    "GET  /api/crowd/next",
    "GET  /api/crowd/game-deck",
    "GET  /api/crowd/export",
    "POST /api/crowd/submit",
    "POST /api/crowd/vote",
    "POST /api/crowd/battle-vote",
]


class DarjaRequestHandler(BaseHTTPRequestHandler):
    """Zero-dependency HTTP request handler with CORS support."""

    def _set_cors_headers(self, status: int = 200, content_type: str = "application/json; charset=utf-8"):
        self.send_response(status)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Content-Type", content_type)
        self.end_headers()

    def do_OPTIONS(self):
        self._set_cors_headers(204)

    def _read_json_body(self) -> Dict[str, Any]:
        raw_len = self.headers.get("Content-Length", "0") or "0"
        try:
            content_length = int(raw_len)
        except (TypeError, ValueError):
            raise _BadBody("Invalid Content-Length header")
        if content_length < 0:
            raise _BadBody("Invalid Content-Length header")
        if content_length > MAX_BODY_BYTES:
            raise _BodyTooLarge()
        if content_length == 0:
            return {}
        body = self.rfile.read(content_length).decode("utf-8", errors="replace")
        try:
            data = json.loads(body)
        except Exception:
            return {}
        return data if isinstance(data, dict) else {}

    def _send_json(self, data: Any, status: int = 200):
        self._set_cors_headers(status)
        self.wfile.write(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"))

    def _send_error(self, message: str, status: int = 400):
        self._send_json({"error": message}, status=status)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")

        if path in ("", "/api", "/api/health"):
            self._send_json({
                "service": "darja-nlp-kit",
                "status": "online",
                "version": "1.0.0",
                "max_body_bytes": MAX_BODY_BYTES,
                "endpoints": HEALTH_ENDPOINTS,
            })
        elif path == "/api/culture":
            c_data = get_cultural_data()
            s_data = get_slang_data()
            self._send_json({
                "service": "darja-nlp-kit cultural knowledge engine",
                "proverbs_count": len(c_data.get("proverbs", [])),
                "memes_count": len(c_data.get("memes_and_trends", [])),
                "landmarks_count": len(c_data.get("landmarks", [])),
                "gastronomy_count": len(c_data.get("gastronomy", [])),
                "slang_count": len(s_data.get("expressions", [])),
            })
        elif path == "/api/wilayas":
            wilayas = get_wilayas()
            self._send_json({
                "count": len(wilayas),
                "wilayas": [
                    {
                        "code": w.get("code"),
                        "code_str": w.get("code_str"),
                        "name_ar": w.get("name_ar"),
                        "name_fr": w.get("name_fr"),
                        "era": w.get("era"),
                        "communes_sample": w.get("communes_sample", []),
                    }
                    for w in wilayas
                ],
            })
        elif path.startswith("/api/wilayas/"):
            param = path.split("/")[-1]
            if param.isdigit():
                w = get_wilaya_by_code(int(param))
                if w:
                    self._send_json({
                        "code": w.get("code"),
                        "code_str": w.get("code_str"),
                        "name_ar": w.get("name_ar"),
                        "name_fr": w.get("name_fr"),
                        "era": w.get("era"),
                        "phone_code": w.get("phone_code"),
                        "communes_sample": w.get("communes_sample", []),
                        "communes_fr_sample": w.get("communes_fr_sample", []),
                    })
                else:
                    self._send_error(f"Wilaya {param} not found (must be 1-69)", 404)
            else:
                self._send_error("Invalid wilaya code (expected integer 1-69)", 400)
        elif path == "/api/holidays":
            qs = parse_qs(parsed.query)
            m_str = (qs.get("month") or [None])[0]
            d_str = (qs.get("day") or [None])[0]
            m = int(m_str) if m_str and str(m_str).lstrip("-").isdigit() else None
            d = int(d_str) if d_str and str(d_str).lstrip("-").isdigit() else None
            self._send_json(get_algerian_holidays(month=m, day=d))
        elif path == "/api/memes":
            self._send_json(get_memes_data())
        elif path == "/api/lake/stats":
            self._send_json(get_lake_stats())
        elif path.startswith("/api/lake/wilaya/"):
            param = path.split("/")[-1]
            if param.isdigit():
                self._send_json(get_default_lake().wilaya_summary(int(param)))
            else:
                self._send_error("Invalid wilaya code (expected integer 1-69)", 400)
        elif path == "/api/franco":
            self._send_json(get_franco_darja_data())
        elif path == "/api/procedures":
            qs = parse_qs(parsed.query)
            q = (qs.get("q") or qs.get("query") or [""])[0].strip()
            cat = (qs.get("category") or [None])[0]
            top_k = int((qs.get("top_k") or ["10"])[0]) if (qs.get("top_k") or ["10"])[0].isdigit() else 10
            if q:
                matches = lookup_procedure(q, top_k=top_k, category=cat)
                self._send_json({"query": q, "count": len(matches), "procedures": matches})
            else:
                data = get_procedures_data()
                procs = [p for p in data.get("procedures", []) if not cat or p.get("category") == cat]
                self._send_json({"count": len(procs), "categories": data.get("categories", {}), "procedures": procs})
        elif path == "/api/services":
            qs = parse_qs(parsed.query)
            kind = (qs.get("kind") or [""])[0].strip()
            w_str = (qs.get("wilaya") or qs.get("wilaya_code") or [""])[0].strip()
            w_code = int(w_str) if w_str.isdigit() else None
            q = (qs.get("q") or qs.get("query") or [""])[0].strip() or None
            lim = int((qs.get("limit") or ["20"])[0]) if (qs.get("limit") or ["20"])[0].isdigit() else 20
            if not kind:
                self._send_json({"counts": get_services_data().get("counts", {}), "attribution": get_services_data().get("attribution", {})})
            else:
                res = find_algerian_services(kind, wilaya_code=w_code, query=q, limit=lim)
                self._send_json({"kind": kind, "count": len(res), "results": res})
        elif path == "/api/law":
            qs = parse_qs(parsed.query)
            q = (qs.get("q") or qs.get("query") or [""])[0].strip()
            dom = (qs.get("domain") or [None])[0]
            if q:
                items = lookup_algerian_law(q, top_k=10, domain=dom)
                self._send_json({"query": q, "count": len(items), "entries": items})
            else:
                d = get_law_data()
                entries = [e for e in d.get("entries", []) if not dom or e.get("domain") == dom]
                self._send_json({"count": len(entries), "domains": d.get("domains", {}), "entries": entries})
        elif path == "/api/encyclopedia":
            qs = parse_qs(parsed.query)
            q = (qs.get("q") or qs.get("query") or [""])[0].strip()
            sec = (qs.get("section") or [None])[0]
            if q:
                items = search_algerian_encyclopedia(q, section=sec, top_k=10)
                self._send_json({"query": q, "count": len(items), "results": items})
            else:
                self._send_json(get_encyclopedia_data())
        elif path.startswith("/api/wilaya-profile/"):
            param = path.split("/")[-1]
            prof = get_wilaya_profile(int(param) if param.isdigit() else param)
            self._send_json(prof, status=200 if prof.get("found") else 404)
        elif path == "/crowd":
            self._set_cors_headers(200, "text/html; charset=utf-8")
            self.wfile.write(CROWD_HTML.encode("utf-8"))
        elif path == "/api/crowd/stats":
            store = getattr(self.server, "crowd_store", None) or get_default_crowd_store()
            qs = parse_qs(parsed.query)
            lim_str = (qs.get("limit") or ["15"])[0]
            lim = int(lim_str) if lim_str.isdigit() else 15
            self._send_json(store.get_stats(leaderboard_limit=lim))
        elif path == "/api/crowd/prompts":
            self._send_json({"prompts": MICRO_PROMPTS})
        elif path == "/api/crowd/next":
            store = getattr(self.server, "crowd_store", None) or get_default_crowd_store()
            qs = parse_qs(parsed.query)
            lim_str = (qs.get("limit") or ["10"])[0]
            lim = int(lim_str) if lim_str.isdigit() else 10
            ex_voter = (qs.get("exclude_voter") or [None])[0]
            cat = (qs.get("category") or [None])[0]
            self._send_json({"items": store.list_next_pending(limit=lim, exclude_voter=ex_voter, category=cat)})
        elif path == "/api/crowd/game-deck":
            store = getattr(self.server, "crowd_store", None) or get_default_crowd_store()
            qs = parse_qs(parsed.query)
            lim_str = (qs.get("limit") or ["5"])[0]
            lim = int(lim_str) if lim_str.isdigit() else 5
            ex_voter = (qs.get("exclude_voter") or [None])[0]
            self._send_json({"deck": store.get_game_deck(limit=lim, exclude_voter=ex_voter)})
        elif path == "/api/crowd/export":
            store = getattr(self.server, "crowd_store", None) or get_default_crowd_store()
            qs = parse_qs(parsed.query)
            fmt = ((qs.get("format") or ["rag"])[0]).lower()
            if fmt == "sft":
                samples = store.export_verified_sft_jsonl()
                body_str = "".join(json.dumps(s, ensure_ascii=False) + "\n" for s in samples)
                self._set_cors_headers(200, "application/x-ndjson; charset=utf-8")
                self.wfile.write(body_str.encode("utf-8"))
            elif fmt == "dpo":
                pairs = store.export_preferences_dpo_jsonl()
                body_str = "".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs)
                self._set_cors_headers(200, "application/x-ndjson; charset=utf-8")
                self.wfile.write(body_str.encode("utf-8"))
            else:
                self._send_json(store.export_verified_rag_pack())
        else:
            self._send_error("Endpoint not found", 404)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        try:
            body = self._read_json_body()
        except _BodyTooLarge:
            self.close_connection = True
            self._send_error(f"Request body exceeds {MAX_BODY_BYTES} bytes", 413)
            return
        except _BadBody as exc:
            self._send_error(str(exc), 400)
            return

        if path == "/api/batch":
            texts = body.get("texts")
            if not isinstance(texts, list):
                self._send_error("Field 'texts' (array of strings) is required in JSON body")
                return
            tasks = body.get("tasks")
            results = [run_pipeline_analyze(str(t), tasks=tasks).to_dict() for t in texts]
            self._send_json({"count": len(results), "results": results})
            return

        if path == "/api/rag":
            query = str(body.get("query") or body.get("text") or "").strip()
            if not query:
                self._send_error("Field 'query' or 'text' is required in JSON body")
                return
            hits = search_algerian_knowledge(
                query,
                top_k=int(body.get("top_k", 3)),
                category=body.get("category"),
            )
            self._send_json({
                "query": query,
                "count": len(hits),
                "results": [
                    {
                        "id": h.doc_id,
                        "title": h.title,
                        "category": h.category,
                        "score": h.score,
                        "content": h.content,
                        "matched_terms": h.matched_terms,
                    }
                    for h in hits
                ],
            })
            return

        if path == "/api/tools/shipping":
            to_w = body.get("to_wilaya") or body.get("to")
            if not to_w:
                self._send_error("Field 'to_wilaya' is required in JSON body")
                return
            res = estimate_algerian_shipping(
                to_wilaya=to_w,
                from_wilaya=body.get("from_wilaya", 16),
                mode=str(body.get("mode", "home")),
                carrier=str(body.get("carrier", "yalidine")),
                weight_kg=float(body.get("weight_kg", 1.0)),
            )
            self._send_json(res, status=400 if "error" in res else 200)
            return

        if path == "/api/tools/currency":
            amt = body.get("amount_or_text") if body.get("amount_or_text") is not None else (body.get("amount") if body.get("amount") is not None else body.get("text"))
            if amt is None or amt == "":
                self._send_error("Field 'amount_or_text', 'amount', or 'text' is required in JSON body")
                return
            res = convert_algerian_currency(amt)
            self._send_json(res, status=400 if "error" in res else 200)
            return

        if path == "/api/tools/admin":
            query = str(body.get("query") or body.get("text") or "").strip()
            if not query:
                self._send_error("Field 'query' or 'text' is required in JSON body")
                return
            self._send_json(lookup_algerian_admin_guide(query, category=body.get("category"), top_k=int(body.get("top_k", 3))))
            return

        if path == "/api/tools/commune":
            query = str(body.get("query") or body.get("text") or body.get("postal_code") or "").strip()
            if not query:
                self._send_error("Field 'query' (or 'text' / 'postal_code') is required in JSON body")
                return
            self._send_json(resolve_algerian_commune(query))
            return

        if path == "/api/crowd/submit":
            store = getattr(self.server, "crowd_store", None) or get_default_crowd_store()
            res = store.submit(
                category=str(body.get("category") or ""),
                text=str(body.get("text") or ""),
                meaning=str(body.get("meaning") or ""),
                wilaya_code=body.get("wilaya_code"),
                commune=body.get("commune"),
                contributor_id=body.get("contributor_id"),
                consent=bool(body.get("consent", True)),
            )
            payload = submission_to_dict(res)
            self._send_json(payload, status=201 if res.accepted else 400)
            return

        if path == "/api/crowd/vote":
            store = getattr(self.server, "crowd_store", None) or get_default_crowd_store()
            cid = str(body.get("id") or body.get("contribution_id") or "").strip()
            vote = str(body.get("vote") or "").strip().lower()
            if not cid or vote not in ("up", "down"):
                self._send_error("Fields 'id' and 'vote' ('up' or 'down') are required.")
                return
            res = store.vote(cid, vote, voter_id=body.get("voter_id"))  # type: ignore[arg-type]
            self._send_json(res, status=400 if "error" in res else 200)
            return

        if path == "/api/crowd/battle-vote":
            store = getattr(self.server, "crowd_store", None) or get_default_crowd_store()
            qid = str(body.get("quest_id") or "").strip()
            choice = str(body.get("choice") or "").strip().lower()
            prompt_txt = str(body.get("prompt") or "").strip()
            opt_a = str(body.get("option_a") or "").strip()
            opt_b = str(body.get("option_b") or "").strip()
            if not qid or choice not in ("a", "b") or not prompt_txt or not opt_a or not opt_b:
                self._send_error("Fields 'quest_id', 'prompt', 'option_a', 'option_b', and 'choice' ('a'|'b') are required.")
                return
            res = store.record_battle_vote(
                quest_id=qid,
                prompt=prompt_txt,
                option_a=opt_a,
                option_b=opt_b,
                choice=choice,  # type: ignore[arg-type]
                wilaya_code=body.get("wilaya_code"),
                voter_id=body.get("voter_id"),
            )
            self._send_json(res, status=400 if "error" in res else 200)
            return

        if path == "/api/procedures":
            q = str(body.get("query") or body.get("text") or "").strip()
            cat = body.get("category")
            top_k = int(body.get("top_k", 5))
            if top_k == 1 and q and not cat:
                self._send_json(get_required_documents(q))
            else:
                matches = lookup_procedure(q, top_k=top_k, category=cat)
                self._send_json({"query": q, "count": len(matches), "procedures": matches})
            return

        if path == "/api/services":
            kind = str(body.get("kind") or "delivery_stopdesks")
            w_code = int(body["wilaya_code"]) if body.get("wilaya_code") is not None else None
            q = str(body.get("query") or "") or None
            lim = int(body.get("limit", 20))
            if kind == "delivery_stopdesks" and body.get("carrier"):
                res = find_delivery_stopdesks(wilaya_code=w_code, carrier=str(body["carrier"]), query=q, limit=lim)
            else:
                res = find_algerian_services(kind, wilaya_code=w_code, query=q, limit=lim)
            self._send_json({"kind": kind, "count": len(res), "results": res})
            return

        if path == "/api/law":
            q = str(body.get("query") or body.get("text") or "").strip()
            items = lookup_algerian_law(q, top_k=int(body.get("top_k", 5)), domain=body.get("domain"))
            self._send_json({"query": q, "count": len(items), "entries": items})
            return

        if path == "/api/conjugate":
            v = str(body.get("verb") or body.get("text") or "").strip()
            self._send_json(conjugate_darja_verb(v))
            return

        if path == "/api/ask":
            q = str(body.get("query") or body.get("text") or "").strip()
            self._send_json(unified_algerian_query(q, top_k=int(body.get("top_k", 5))))
            return

        if path == "/api/lake/search":
            q = str(body.get("query") or body.get("text") or "").strip()
            if not q:
                self._send_error("Field 'query' is required in JSON body")
                return
            w = int(body["wilaya_code"]) if body.get("wilaya_code") is not None else None
            hits = search_knowledge_lake(
                q,
                top_k=int(body.get("top_k", 8)),
                domain=body.get("domain"),
                wilaya_code=w,
                source=body.get("source"),
            )
            self._send_json({"query": q, "count": len(hits), "results": hits})
            return

        if path == "/api/society":
            text_arg = str(body.get("text") or "").strip()
            if not text_arg:
                self._send_error("Field 'text' is required in JSON body")
                return
            soc = analyze_algerian_society(text_arg, mask_postal=bool(body.get("mask_postal", False)))
            self._send_json(asdict(soc))
            return

        if path == "/api/tools/rip":
            text_arg = str(body.get("text") or "").strip()
            if not text_arg:
                self._send_error("Field 'text' is required in JSON body")
                return
            rip = parse_algerian_rip_ccp(text_arg, mask=bool(body.get("mask", False)))
            self._send_json({
                "scam_warning": rip["scam_warning"],
                "accounts": [asdict(a) for a in rip["accounts"]],
            })
            return

        text = body.get("text", "")
        if not text and path != "/api/agent-context":
            self._send_error("Field 'text' is required in JSON body")
            return

        if path == "/api/analyze":
            tasks = body.get("tasks")
            persona = body.get("persona", "casual")
            sentiment_mode = body.get("sentiment_mode", "hybrid")
            report = run_pipeline_analyze(
                text,
                tasks=tasks,
                persona=persona,
                sentiment_mode=sentiment_mode,
            )
            self._send_json(report.to_dict())
        elif path == "/api/parse":
            entities = extract_entities(text)
            cult = detect_cultural_references(text)
            self._send_json({
                "input": text,
                "wilayas": [
                    {
                        "code": w.code,
                        "code_str": w.code_str,
                        "name_ar": w.name_ar,
                        "name_fr": w.name_fr,
                        "matched_text": w.matched_text,
                        "commune": w.commune,
                    }
                    for w in entities.wilayas
                ],
                "prices": [
                    {"raw": p.raw, "amount": p.amount, "currency": p.currency}
                    for p in entities.prices
                ],
                "phones": [
                    {
                        "raw": ph.raw,
                        "normalized": ph.normalized,
                        "operator": ph.operator,
                        "operator_label": ph.operator_label,
                        "formatted": ph.formatted,
                        "whatsapp_url": ph.whatsapp_url,
                    }
                    for ph in entities.phones
                ],
                "payments": [
                    {"type": p.type, "label": p.label, "matched_text": p.matched_text}
                    for p in entities.payments
                ],
                "deliveries": [
                    {"company": d.company, "label": d.label, "matched_text": d.matched_text}
                    for d in entities.deliveries
                ],
                "delivery_mode": {
                    "mode": entities.delivery_mode.mode,
                    "label": entities.delivery_mode.label,
                    "matched_text": entities.delivery_mode.matched_text,
                } if entities.delivery_mode else None,
                "quantities": [
                    {"raw": q.raw, "value": q.value, "unit": q.unit}
                    for q in (entities.quantities or [])
                ],
                "attributes": {
                    "colors": entities.attributes.colors if entities.attributes else [],
                    "sizes": entities.attributes.sizes if entities.attributes else [],
                },
                "cultural": {
                    "has_cultural_reference": cult.has_cultural_reference,
                    "summary": cult.cultural_summary if cult.has_cultural_reference else None,
                },
            })
        elif path == "/api/intent":
            res = identify_intent(text)
            self._send_json({
                "input": text,
                "intent": res.intent,
                "confidence": res.confidence,
                "matched_keywords": res.matched_keywords,
            })
        elif path == "/api/sentiment":
            mode = body.get("mode", "hybrid")
            res = analyze_sentiment(text, mode=mode)
            self._send_json({
                "input": text,
                "label": res.label,
                "score": res.score,
                "method": res.method,
                "probabilities": res.probabilities,
                "positive_tokens": res.positive_tokens,
                "negative_tokens": res.negative_tokens,
                "negated": res.negated,
            })
        elif path == "/api/dialect":
            res = detect_dialect(text)
            self._send_json({
                "input": text,
                "region": res.region,
                "confidence": res.confidence,
                "detected_markers": res.detected_markers,
            })
        elif path == "/api/escalation":
            res = detect_escalation(text)
            self._send_json({
                "input": text,
                "needs_escalation": res.needs_escalation,
                "reason": res.reason,
                "urgency": res.urgency,
                "matched_triggers": res.matched_triggers,
                "guideline": res.guideline,
            })
        elif path == "/api/quantities":
            quants = extract_quantities(text)
            attrs = extract_product_attributes(text)
            self._send_json({
                "input": text,
                "quantities": [{"raw": q.raw, "value": q.value, "unit": q.unit} for q in quants],
                "attributes": {"colors": attrs.colors, "sizes": attrs.sizes},
            })
        elif path in ("/api/culture", "/api/cultural"):
            cult = detect_cultural_references(text)
            self._send_json({
                "input": text,
                "has_cultural_reference": cult.has_cultural_reference,
                "proverbs": [
                    {"canonical_name": p.canonical_name, "meaning": p.meaning, "region": p.metadata.get("region")}
                    for p in cult.proverbs
                ],
                "memes_and_trends": [
                    {"canonical_name": m.canonical_name, "meaning": m.meaning, "tone": m.metadata.get("tone")}
                    for m in cult.memes_and_trends
                ],
                "landmarks": [
                    {"canonical_name": l.canonical_name, "city": l.metadata.get("city"), "wilaya_code": l.metadata.get("wilaya_code"), "description": l.meaning}
                    for l in cult.landmarks
                ],
                "gastronomy": [
                    {"canonical_name": g.canonical_name, "origin": g.metadata.get("origin"), "category": g.metadata.get("category")}
                    for g in cult.gastronomy
                ],
                "slang_expressions": [
                    {"canonical_name": s.canonical_name, "meaning": s.meaning, "polarity": s.metadata.get("polarity")}
                    for s in cult.slang_expressions
                ],
                "cultural_summary": cult.cultural_summary,
            })
        elif path == "/api/agent-context":
            store_name = body.get("store_name", "Bazar El Djazair")
            ctx = build_agent_context(text, store_name=store_name)
            system_prompt = format_agent_system_prompt(ctx)
            self._send_json({
                "context": ctx,
                "formatted_system_prompt": system_prompt,
            })
        elif path == "/api/normalize":
            self._send_json({"input": text, "normalized": normalize(text)})
        elif path == "/api/arabizi":
            self._send_json({"input": text, "arabic": arabizi_to_arabic(text)})
        elif path == "/api/chat":
            persona = body.get("persona", "casual")
            script = body.get("script", "auto")
            strategy = body.get("strategy", "auto")
            vary = bool(body.get("vary", False))
            session_id = body.get("session_id")
            if session_id:
                chat = _get_chat_session(str(session_id)[:128], persona if persona in ("casual", "merchant", "assistant") else "merchant")
                turn = chat.send(text, vary=vary)
                self._send_json({
                    "input": text,
                    "session_id": str(session_id)[:128],
                    "reply": turn.reply,
                    "intent": turn.intent,
                    "script": turn.script,
                    "dialect": turn.dialect,
                    "extracted_slots": turn.extracted_slots,
                    "missing_slots": turn.missing_slots,
                    "ready_to_confirm": turn.ready_to_confirm,
                    "needs_escalation": turn.escalation.needs_escalation,
                    "source": "session",
                })
                return
            res = respond_to_darja(text, persona=persona, script=script, strategy=strategy, vary=vary)
            self._send_json({
                "input": text,
                "reply": res.reply,
                "intent": res.intent,
                "script": res.script,
                "confidence": res.confidence,
                "matched_pattern": res.matched_pattern,
                "source": res.source,
            })
        elif path == "/api/moderate":
            mask = body.get("mask", "***")
            res = detect_profanity(text)
            censored = censor_profanity(text, mask=mask)
            self._send_json({
                "input": text,
                "is_profane": res.is_profane,
                "severity": res.severity,
                "matches": [
                    {"term": m.term, "category": m.category, "severity": m.severity, "matched_text": m.matched_text}
                    for m in res.matches
                ],
                "censored_text": censored,
            })
        elif path == "/api/holidays":
            qs = parse_qs(parsed.query)
            m_str = (qs.get("month") or [None])[0]
            d_str = (qs.get("day") or [None])[0]
            m = int(m_str) if m_str and str(m_str).lstrip("-").isdigit() else None
            d = int(d_str) if d_str and str(d_str).lstrip("-").isdigit() else None
            self._send_json(get_algerian_holidays(month=m, day=d))
        elif path == "/api/memes":
            memes = detect_memes(text)
            self._send_json({
                "input": text,
                "memes": [
                    {"phrase": m.canonical_name, "meaning": m.meaning, "metadata": m.metadata}
                    for m in memes
                ],
            })
        elif path == "/api/franco":
            matches = detect_franco_darja(text)
            self._send_json({
                "input": text,
                "matches": matches,
            })
        elif path == "/api/ner":
            labels = body.get("labels")
            res = extract_ner(text, labels=labels)
            payload = asdict(res)
            if bool(body.get("redact", False)):
                payload["redacted_text"] = redact_pii(text)
            self._send_json(payload)
        elif path == "/api/emotion":
            self._send_json(asdict(analyze_emotion(text)))
        elif path == "/api/codeswitch":
            self._send_json(asdict(profile_code_switching(text)))
        elif path == "/api/phonetic":
            other = body.get("other")
            out: Dict[str, Any] = {"input": text, "phonetic_key": darja_phonetic_key(text)}
            if other:
                out["other"] = str(other)
                out["other_key"] = darja_phonetic_key(str(other))
                out["similarity"] = darja_similarity(text, str(other))
            self._send_json(out)
        elif path == "/api/to-arabizi":
            self._send_json({"input": text, "arabizi": arabic_to_arabizi(text)})
        elif path == "/api/order":
            order = extract_order_payload(
                text,
                from_wilaya=body.get("from_wilaya", 16),
                default_carrier=str(body.get("default_carrier", "yalidine")),
                product_price_dzd=float(body["product_price_dzd"]) if body.get("product_price_dzd") is not None else None,
                product_name=str(body.get("product_name", "")),
            )
            self._send_json(order.to_dict())
        else:
            self._send_error(f"Endpoint '{path}' not found", 404)

    def log_message(self, format: str, *args: Any):
        """Clean log output."""
        sys.stderr.write(f"[{self.log_date_time_string()}] {format % args}\n")


def start_server(host: str = "0.0.0.0", port: int = 8080) -> HTTPServer:
    """Start the zero-dependency Algerian NLP microservice (multi-threaded)."""
    server_address = (host, port)
    httpd = ThreadingHTTPServer(server_address, DarjaRequestHandler)
    httpd.daemon_threads = True
    print(f"darja-nlp-kit Microservice running on http://{host}:{port}")
    print("Ready for n8n, Make.com, webhooks, and local AI automations.")
    print("Endpoints:")
    print(f"  - GET  http://{host}:{port}/api/health")
    print(f"  - GET  http://{host}:{port}/api/wilayas")
    print(f"  - POST http://{host}:{port}/api/analyze")
    print(f"  - POST http://{host}:{port}/api/batch")
    print(f"  - POST http://{host}:{port}/api/parse")
    print(f"  - POST http://{host}:{port}/api/chat")
    print(f"  - POST http://{host}:{port}/api/moderate")
    print(f"  - POST http://{host}:{port}/api/sentiment")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
        httpd.server_close()
    return httpd
