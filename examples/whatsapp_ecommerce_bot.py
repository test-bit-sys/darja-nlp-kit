"""
Algerian E-Commerce WhatsApp Cloud API COD Confirmation Bot (Zero Dependencies).

Features:
- Multi-threaded HTTP webhook server (Meta WhatsApp Cloud API GET challenge + POST).
- Stateful multi-turn DarjaChat session per customer phone number.
- Automatic COD order extraction, retour/fake-order risk scoring, and ready-to-send
  Yalidine / ZR Express / Maystro / Guepex payloads via extract_order_payload().
- Real-time human escalation & profanity guard.
- Optional live reply sending via Meta Graph API when WHATSAPP_TOKEN and
  WHATSAPP_PHONE_NUMBER_ID environment variables are set (safe dry-run otherwise).

Quick start:
  python examples/whatsapp_ecommerce_bot.py
"""
from __future__ import annotations

import json
import os
import sys
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Optional
from urllib.parse import parse_qs, urlparse

# Ensure local darja_nlp package is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "packages", "python")))

from darja_nlp import (
    DarjaChat,
    detect_escalation,
    extract_order_payload,
)

VERIFY_TOKEN = os.environ.get("WHATSAPP_VERIFY_TOKEN", "darja-verify-token")
WHATSAPP_TOKEN = os.environ.get("WHATSAPP_TOKEN", "")
WHATSAPP_PHONE_ID = os.environ.get("WHATSAPP_PHONE_NUMBER_ID", "")
STORE_NAME = os.environ.get("DARJA_STORE_NAME", "Bazar El Djazair")
DEFAULT_CARRIER = os.environ.get("DARJA_DEFAULT_CARRIER", "yalidine")
PRODUCT_PRICE_DZD = float(os.environ.get("DARJA_DEFAULT_PRICE_DZD", "3500"))
MAX_BODY_BYTES = 1_048_576

_SESSIONS: Dict[str, DarjaChat] = {}
_SESSION_HISTORY: Dict[str, list[str]] = {}
_LOCK = threading.Lock()


def _send_whatsapp_reply(to_phone: str, body_text: str) -> Optional[Dict[str, Any]]:
    """Send reply via Meta WhatsApp Cloud API if credentials are configured."""
    if not WHATSAPP_TOKEN or not WHATSAPP_PHONE_ID or not to_phone:
        return None
    url = f"https://graph.facebook.com/v20.0/{WHATSAPP_PHONE_ID}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "to": to_phone,
        "type": "text",
        "text": {"body": body_text},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {WHATSAPP_TOKEN}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        print(f"[WARN] WhatsApp Graph API send failed: {exc}")
        return None


def process_whatsapp_message(sender_phone: str, incoming_text: str) -> Dict[str, Any]:
    """Process one customer message with multi-turn session state & COD order extraction."""
    sid = sender_phone or "anonymous"
    esc = detect_escalation(incoming_text)
    if esc.needs_escalation:
        return {
            "action": "ESCALATE_TO_HUMAN",
            "sender": sid,
            "urgency": esc.urgency,
            "reason": esc.reason,
            "guideline": esc.guideline,
            "notify_admin_message": f"تنبيه زبون ({sid}): {incoming_text}",
        }

    with _LOCK:
        chat = _SESSIONS.get(sid)
        if chat is None:
            chat = DarjaChat(store_name=STORE_NAME, persona="merchant")
            _SESSIONS[sid] = chat
            _SESSION_HISTORY[sid] = []
        _SESSION_HISTORY[sid].append(incoming_text)
        combined_text = " ".join(_SESSION_HISTORY[sid][-6:])
        turn = chat.send(incoming_text)

    # Combine customer turns (+ sender phone if provided by WhatsApp) for full order extraction
    order_input = f"{combined_text} {sender_phone}" if sender_phone and sender_phone not in combined_text else combined_text
    order = extract_order_payload(
        order_input,
        default_carrier=DEFAULT_CARRIER,
        product_price_dzd=PRODUCT_PRICE_DZD,
    )

    if order.ready_for_dispatch:
        w_ar = order.wilaya["name_ar"] if order.wilaya else ""
        c_fr = order.commune["name_fr"] if order.commune else ""
        reply_text = (
            f"يعطيك الصحة خويا! تم تسجيل طلبيتك نحو {w_ar}"
            + (f" ({c_fr})" if c_fr else "")
            + f" عبر {order.carrier.upper()} — المجموع التقديري: {int(order.cod_total_dzd or 0):,} دج. "
            + "نتواصلوا معاك للتأكيد النهائي."
        )
        action = "READY_FOR_CARRIER_DISPATCH"
    elif order.risk_level == "HIGH":
        reply_text = "مرحباً خويا، يرجى تأكيد رقم الهاتف الصحيح والولاية باش نقدروا نسجلوا طلبيتك."
        action = "MANUAL_REVIEW_HIGH_RISK"
    else:
        reply_text = turn.reply
        action = "ASK_MISSING_SLOTS"

    return {
        "action": action,
        "sender": sid,
        "reply": reply_text,
        "intent": turn.intent,
        "dialect": turn.dialect,
        "order": order.to_dict(),
        "ready_carrier_payload": order.carrier_payloads.get(order.carrier) if order.ready_for_dispatch else None,
    }


class WhatsAppWebhookHandler(BaseHTTPRequestHandler):
    """Multi-threaded webhook server for WhatsApp Cloud API."""

    def do_GET(self):
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        if "hub.challenge" in query:
            token = query.get("hub.verify_token", [""])[0]
            if VERIFY_TOKEN and token and token != VERIFY_TOKEN:
                self.send_response(403)
                self.end_headers()
                return
            challenge = query.get("hub.challenge", [""])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(challenge.encode("utf-8"))
            return

        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps({
            "status": "online",
            "bot": "Algerian Darja WhatsApp COD Bot",
            "store": STORE_NAME,
            "live_whatsapp_send": bool(WHATSAPP_TOKEN and WHATSAPP_PHONE_ID),
        }, ensure_ascii=False).encode("utf-8"))

    def do_POST(self):
        try:
            content_length = int(self.headers.get("Content-Length", "0") or "0")
        except ValueError:
            self.send_response(400)
            self.end_headers()
            return
        if content_length > MAX_BODY_BYTES:
            self.send_response(413)
            self.end_headers()
            return

        post_data = self.rfile.read(content_length).decode("utf-8", errors="replace") if content_length else "{}"
        try:
            payload = json.loads(post_data)
        except Exception:
            payload = {"text": post_data}

        incoming_text = ""
        sender_phone = ""
        try:
            entry = payload.get("entry", [{}])[0]
            changes = entry.get("changes", [{}])[0]
            value = changes.get("value", {})
            messages = value.get("messages", [])
            if messages:
                incoming_text = messages[0].get("text", {}).get("body", "")
                sender_phone = messages[0].get("from", "")
        except Exception:
            pass

        if not incoming_text:
            incoming_text = str(payload.get("text") or payload.get("message") or "").strip()
            sender_phone = str(payload.get("from") or payload.get("phone") or "").strip()

        if not incoming_text:
            self.send_response(200)
            self.end_headers()
            return

        result = process_whatsapp_message(sender_phone, incoming_text)
        if result.get("reply") and sender_phone:
            _send_whatsapp_reply(sender_phone, result["reply"])

        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(result, ensure_ascii=False, indent=2).encode("utf-8"))


def run_bot_server(port: int = 5000):
    server = ThreadingHTTPServer(("0.0.0.0", port), WhatsAppWebhookHandler)
    server.daemon_threads = True
    print(f"WhatsApp Algerian COD Bot running on http://0.0.0.0:{port}")
    print(f"Test: curl -X POST http://localhost:{port} -H 'Content-Type: application/json' -d '{{\"from\":\"0661234567\",\"text\":\"سليم حاب 2 حبات كحل لباب الزوار الجزائر ياليدين\"}}'")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping WhatsApp COD bot...")
        server.server_close()


if __name__ == "__main__":
    run_bot_server()
