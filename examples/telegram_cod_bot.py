"""
Zero-Dependency Algerian E-Commerce Telegram COD Confirmation Bot.

Uses Python standard library (urllib.request) only — no python-telegram-bot needed.
Maintains a multi-turn DarjaChat session per Telegram chat_id, extracts validated
Algerian COD orders via extract_order_payload(), alerts ADMIN_CHAT_ID on angry
customers or high-risk fake orders, and prints ready Yalidine/ZR Express payloads.

Usage:
  export TELEGRAM_BOT_TOKEN="123456:ABC..."
  export TELEGRAM_ADMIN_CHAT_ID="987654321"   # optional manager alerts
  python examples/telegram_cod_bot.py
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.request
from typing import Any, Dict, List

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "packages", "python")))

from darja_nlp import DarjaChat, detect_escalation, extract_order_payload

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
ADMIN_CHAT_ID = os.environ.get("TELEGRAM_ADMIN_CHAT_ID", "")
STORE_NAME = os.environ.get("DARJA_STORE_NAME", "Bazar El Djazair")
DEFAULT_CARRIER = os.environ.get("DARJA_DEFAULT_CARRIER", "yalidine")
DEFAULT_PRICE_DZD = float(os.environ.get("DARJA_DEFAULT_PRICE_DZD", "3500"))

_CHATS: Dict[int, DarjaChat] = {}
_HISTORY: Dict[int, List[str]] = {}


def _tg_call(method: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=35) as resp:
        return json.loads(resp.read().decode("utf-8"))


def handle_telegram_text(chat_id: int, text: str) -> Dict[str, Any]:
    """Pure, testable handler for one Telegram message (works offline too)."""
    clean = (text or "").strip()
    if clean in ("/start", "/reset"):
        _CHATS[chat_id] = DarjaChat(store_name=STORE_NAME, persona="merchant")
        _HISTORY[chat_id] = []
        return {
            "action": "WELCOME",
            "reply": f"مرحباً بيك في {STORE_NAME}! ابعثلي واش حاب تشري مع الولاية، البلدية ورقم الهاتف.",
            "admin_alert": None,
        }

    esc = detect_escalation(clean)
    if esc.needs_escalation:
        return {
            "action": "ESCALATE",
            "reply": "نعتذروا منك بزاف خويا، حولنا رسالتك فوراً للمسؤول وراح يتصل بيك في أقرب وقت.",
            "admin_alert": f"[ESCALATION {esc.urgency}] chat_id={chat_id} | {esc.reason}: {clean}",
        }

    chat = _CHATS.setdefault(chat_id, DarjaChat(store_name=STORE_NAME, persona="merchant"))
    hist = _HISTORY.setdefault(chat_id, [])
    hist.append(clean)
    turn = chat.send(clean)

    order = extract_order_payload(
        " ".join(hist[-6:]),
        default_carrier=DEFAULT_CARRIER,
        product_price_dzd=DEFAULT_PRICE_DZD,
    )

    if order.ready_for_dispatch:
        w_ar = order.wilaya["name_ar"] if order.wilaya else ""
        c_fr = order.commune["name_fr"] if order.commune else ""
        summary = (
            f"تم تأكيد معلومات الطلبية:\n"
            f"- الولاية: {w_ar}" + (f" ({c_fr})" if c_fr else "") + "\n"
            f"- الهاتف: {order.phone}\n"
            f"- التوصيل: {order.carrier.upper()} ({order.delivery_mode})\n"
            f"- المجموع التقديري: {int(order.cod_total_dzd or 0):,} دج"
        )
        return {
            "action": "READY_FOR_DISPATCH",
            "reply": summary,
            "order": order.to_dict(),
            "admin_alert": f"[NEW COD ORDER] {w_ar} | {order.phone} | {order.carrier} | {int(order.cod_total_dzd or 0)} DZD",
        }

    return {
        "action": "FOLLOW_UP",
        "reply": turn.reply,
        "order": order.to_dict(),
        "admin_alert": (
            f"[HIGH RISK ORDER] chat_id={chat_id} flags={order.risk_flags}"
            if order.risk_level == "HIGH"
            else None
        ),
    }


def run_polling() -> None:
    if not BOT_TOKEN:
        print("Set TELEGRAM_BOT_TOKEN environment variable first.")
        print("Dry-run test:")
        print(json.dumps(handle_telegram_text(101, "كريم حاب 2 حبات كحل لباب الزوار الجزائر ياليدين 0661234567"), ensure_ascii=False, indent=2))
        return

    print(f"Telegram Algerian COD Bot polling started for store '{STORE_NAME}'...")
    offset = 0
    while True:
        try:
            updates = _tg_call("getUpdates", {"offset": offset, "timeout": 25})
            for item in updates.get("result", []):
                offset = item["update_id"] + 1
                msg = item.get("message") or {}
                chat_id = msg.get("chat", {}).get("id")
                text = msg.get("text", "")
                if not chat_id or not text:
                    continue
                res = handle_telegram_text(int(chat_id), text)
                _tg_call("sendMessage", {"chat_id": chat_id, "text": res["reply"]})
                if ADMIN_CHAT_ID and res.get("admin_alert"):
                    _tg_call("sendMessage", {"chat_id": ADMIN_CHAT_ID, "text": res["admin_alert"]})
        except KeyboardInterrupt:
            print("\nStopping Telegram COD Bot...")
            break
        except Exception as exc:
            print(f"[WARN] Polling error: {exc}")
            time.sleep(3)


if __name__ == "__main__":
    run_polling()
