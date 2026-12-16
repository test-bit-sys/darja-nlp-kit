"""Interactive local web chat: Raw LLM (Groq) vs Hybrid darja-nlp-kit — side by side.

The Groq API key is read from the environment (DARJA_API_KEY / GROQ_API_KEY) and
kept server-side only. It is never written to disk nor embedded into the served
page, so nothing sensitive is committed.

Usage (PowerShell):
    $env:DARJA_API_KEY="gsk_..."; python scripts/run_llm_chat_demo.py --port 8099
Then open http://127.0.0.1:8099 in your browser.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "packages" / "python"))

from darja_nlp.agent import DarjaAIAgent  # noqa: E402
from darja_nlp.benchmark import _call_chat_completion  # noqa: E402
from darja_nlp.entities import extract_entities  # noqa: E402
from darja_nlp.intent import identify_intent  # noqa: E402
from darja_nlp.rag import search_algerian_knowledge  # noqa: E402
from darja_nlp.society import analyze_algerian_society  # noqa: E402

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
RAW_SYSTEM = "أنت مساعد ذكي، أجب بإيجاز وبشكل مباشر."


def resolve_key() -> str:
    return os.environ.get("DARJA_API_KEY") or os.environ.get("GROQ_API_KEY") or ""


def grounding_meta(message: str) -> dict:
    ent = extract_entities(message)
    soc = analyze_algerian_society(message)
    intent = identify_intent(message)
    rag = search_algerian_knowledge(message, top_k=3)
    return {
        "intent": {"intent": intent.intent, "confidence": intent.confidence},
        "wilayas": [
            {"code": w.code, "name_ar": w.name_ar, "name_fr": w.name_fr, "commune": w.commune}
            for w in ent.wilayas
        ],
        "prices": [p.raw for p in ent.prices],
        "rag_sources": [h.title for h in rag if h.title],
        "society_signal": soc.has_society_signals,
        "scam_warning": soc.scam_warning,
    }


def answer(message: str, model: str, key: str) -> dict:
    meta = grounding_meta(message)
    out: dict = {"meta": meta, "model": model}

    # Raw LLM: no grounding context at all
    try:
        out["raw"] = _call_chat_completion(GROQ_BASE_URL, key, model, RAW_SYSTEM, message)
    except Exception as e:  # noqa: BLE001
        out["raw"] = f"[خطأ Groq] {type(e).__name__}: {e}"

    # Hybrid: darja-nlp-kit builds grounded agent context (RAG + society + tools) then calls the LLM
    try:
        agent = DarjaAIAgent(provider="groq", api_key=key, model=model)
        reply = agent.ask(message)
        out["hybrid"] = reply.reply
        out["tools"] = list(reply.tool_calls_executed)
        out["hybrid_intent"] = reply.intent
    except Exception as e:  # noqa: BLE001
        out["hybrid"] = f"[خطأ Hybrid] {type(e).__name__}: {e}"
        out["tools"] = []
    return out


HTML = r"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>darja-nlp-kit · دردشة Raw LLM مقابل Hybrid</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;800;900&family=JetBrains+Mono&display=swap" rel="stylesheet">
<style>
  :root{--bg:#060a12;--card:#101829;--card2:#0d1424;--bd:#1e293b;--tx:#f1f5f9;--mu:#94a3b8;
    --grn:#10b981;--grn-s:rgba(16,185,129,.14);--amb:#f59e0b;--amb-s:rgba(245,158,11,.14);
    --red:#ef4444;--blue:#3b82f6;--cy:#22d3ee;}
  *{box-sizing:border-box;margin:0;padding:0}
  body{background:var(--bg);color:var(--tx);font-family:'Cairo',system-ui,sans-serif;min-height:100vh;
    background-image:radial-gradient(ellipse 70% 40% at 50% 0,rgba(16,185,129,.12),transparent);}
  code,.mono{font-family:'JetBrains Mono',monospace;direction:ltr;unicode-bidi:isolate}
  header{position:sticky;top:0;z-index:9;backdrop-filter:blur(12px);background:rgba(6,10,18,.85);border-bottom:1px solid var(--bd)}
  .hd{max-width:1080px;margin:auto;padding:12px 18px;display:flex;align-items:center;gap:14px;flex-wrap:wrap}
  .logo{width:38px;height:38px;border-radius:10px;border:1px solid var(--bd)}
  h1{font-size:1rem;font-weight:900}
  h1 small{display:block;font-size:.7rem;color:var(--mu);font-weight:600}
  .cfg{margin-inline-start:auto;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
  .cfg input,.cfg button{font-family:inherit;font-size:12px;padding:7px 11px;border-radius:9px;border:1px solid var(--bd);background:#070b13;color:var(--tx)}
  .cfg input{min-width:210px}
  .warn{max-width:1080px;margin:10px auto 0;padding:8px 14px;font-size:12px;color:#fca5a5;
    background:rgba(239,68,68,.1);border:1px solid rgba(239,68,68,.4);border-radius:10px}
  main{max-width:1080px;margin:auto;padding:16px 18px 40px}
  .turn{border:1px solid var(--bd);border-radius:14px;margin:14px 0;overflow:hidden;background:var(--card2)}
  .q{background:#1e293b;padding:11px 15px;font-weight:700;font-size:15px;border-bottom:1px solid var(--bd)}
  .cols{display:grid;grid-template-columns:1fr 1fr;gap:0}
  @media(max-width:780px){.cols{grid-template-columns:1fr}}
  .col{padding:14px 16px}
  .col+.col{border-top:1px solid var(--bd)}
  @media(min-width:781px){.col+.col{border-top:0;border-inline-start:1px solid var(--bd)}}
  .lbl{font-size:12px;font-weight:800;margin-bottom:8px;display:inline-flex;gap:6px;align-items:center;padding:4px 10px;border-radius:8px}
  .raw .lbl{background:var(--amb-s);color:#fcd34d;border:1px solid rgba(245,158,11,.4)}
  .hyb .lbl{background:var(--grn-s);color:#6ee7b7;border:1px solid rgba(16,185,129,.4)}
  .ans{font-size:14.5px;line-height:1.7;white-space:pre-wrap}
  .chips{margin-top:12px;display:flex;flex-wrap:wrap;gap:6px}
  .chip{font-size:11px;font-weight:700;padding:4px 9px;border-radius:7px;background:#0f172a;border:1px solid var(--bd);color:#cbd5e1}
  .chiplbl{font-size:11px;color:var(--mu);font-weight:700;width:100%;margin-top:4px}
  .c-grn{background:var(--grn-s);border-color:rgba(16,185,129,.4);color:#6ee7b7}
  .c-amb{background:var(--amb-s);border-color:rgba(245,158,11,.4);color:#fcd34d}
  .c-cy{background:rgba(34,211,238,.14);border-color:rgba(34,211,238,.4);color:#67e8f9}
  .loader{color:var(--mu);font-size:13px;font-style:italic}
  .composer{position:sticky;bottom:0;background:rgba(6,10,18,.92);backdrop-filter:blur(10px);border-top:1px solid var(--bd);padding:12px 0}
  .comp{max-width:1080px;margin:auto;padding:0 18px;display:flex;gap:10px}
  .comp textarea{flex:1;font-family:inherit;font-size:15px;padding:12px 15px;border-radius:12px;border:1.5px solid var(--bd);background:#070b13;color:var(--tx);resize:none;height:56px}
  .comp button{font-family:inherit;font-weight:800;font-size:14px;padding:0 22px;border-radius:12px;border:0;background:var(--grn);color:#03150e;cursor:pointer}
  .comp button:disabled{opacity:.5;cursor:default}
  .sugg{max-width:1080px;margin:0 auto 12px;padding:0 18px;display:flex;flex-wrap:wrap;gap:6px}
  .sugg button{font-family:inherit;font-size:12px;padding:5px 10px;border-radius:8px;border:1px solid var(--bd);background:#0f172a;color:#cbd5e1;cursor:pointer}
  .sugg button:hover{border-color:var(--grn);color:#fff}
</style>
</head>
<body>
<header><div class="hd">
  <img class="logo" src="https://raw.githubusercontent.com/test-bit-sys/darja-nlp-kit/main/assets/logo-icon.png?v=6" alt="logo">
  <h1>دردشة تفاعلية: Raw LLM مقابل Hybrid<small dir="ltr">darja-nlp-kit · RAG + 1,541 communes + outils · powered by Groq</small></h1>
  <div class="cfg">
    <input id="model" list="models" dir="ltr" value="openai/gpt-oss-120b" title="نموذج Groq">
    <datalist id="models">
      <option value="openai/gpt-oss-120b"><option value="openai/gpt-oss-20b">
      <option value="llama-3.1-8b-instant"><option value="gemma2-9b-it"><option value="qwen-2.5-32b">
    </datalist>
    <button onclick="resetChat()">جلسة جديدة</button>
  </div>
</div></header>
<main id="log"></main>
<div class="composer"><div class="comp">
  <textarea id="m" dir="auto" placeholder="اكتب رسالة زبون جزائري (عربي/دارجة/أرابيزي/فرنسي) ثم Enter..." onkeydown="if(event.key==='Enter'&&!event.shiftKey){event.preventDefault();send();}"></textarea>
  <button id="go" onclick="send()">إرسال</button>
</div></div>
<div class="sugg">
  <button onclick="quick('حاب نكوموندي زوج حبات لوهران 31 بشحال التوصيل؟')">طلب + سعر التوصيل (وهران)</button>
  <button onclick="quick('كيفاش نخرج جواز السفر البيومتري؟')">استفسار إداري (RAG)</button>
  <button onclick="quick('شحال توصيل ياليدين لباب الوادي 16008 ستوب ديسك؟')">توصيل لبلدية (Bab El Oued)</button>
  <button onclick="quick('500 دورو شحال تساوي بالدينار؟')">تحويل عملة (دورو)</button>
  <button onclick="quick('ابعثلي كود التفعيل OTP تاع بريدي موب RIP 00799999001234567891')">تحذير نصب/OTP</button>
</div>
<script>
const log=document.getElementById('log');
function resetChat(){log.innerHTML='';}
function esc(s){const A=String.fromCharCode(38);return (s||'').split('&').join(A+'amp;').split('<').join(A+'lt;').split('>').join(A+'gt;');}
function turn(q){
  const d=document.createElement('div');d.className='turn';
  d.innerHTML='<div class="q">'+esc(q)+'</div><div class="cols">'
    +'<div class="col raw"><span class="lbl">⚡ Raw LLM (بدون سياق)</span><div class="ans"><span class="loader">...جارٍ التفكير</span></div></div>'
    +'<div class="col hyb"><span class="lbl">🧠 Hybrid darja-nlp-kit (مُحصّن بالحقائق)</span><div class="ans"><span class="loader">...جارٍ الاسترجاع والتفكير</span></div><div class="chips"></div></div>'
    +'</div>';
  log.appendChild(d);window.scrollTo({top:document.body.scrollHeight,behavior:'smooth'});return d;
}
function chips(d,r){
  const box=d.querySelector('.hyb .chips');const m=r.meta||{};let h='';
  if(m.intent)h+='<span class="chip c-grn">intent: '+esc(m.intent.intent)+' ('+Math.round((m.intent.confidence||0)*100)+'%)</span>';
  (m.wilayas||[]).forEach(w=>{h+='<span class="chip c-cy">wilaya '+w.code+' · '+esc(w.name_fr||w.name_ar)+(w.commune?(' · '+esc(w.commune)):'')+'</span>';});
  (m.prices||[]).forEach(p=>{h+='<span class="chip c-amb">prix: '+esc(p)+'</span>';});
  if(m.scam_warning)h+='<span class="chip" style="background:rgba(239,68,68,.16);border-color:rgba(239,68,68,.5);color:#fca5a5">⚠ تحذير نصب OTP</span>';
  (m.rag_sources||[]).forEach(t=>{h+='<span class="chip">📚 '+esc(t)+'</span>';});
  (r.tools||[]).forEach(t=>{h+='<span class="chip c-grn">🔧 '+esc(t)+'</span>';});
  box.innerHTML=h;
}
async function send(){
  const ta=document.getElementById('m');const q=ta.value.trim();if(!q)return;
  const go=document.getElementById('go');go.disabled=true;ta.value='';
  const d=turn(q);
  try{
    const res=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:q,model:document.getElementById('model').value})});
    const r=await res.json();
    d.querySelector('.raw .ans').textContent=r.raw||'';
    d.querySelector('.hyb .ans').textContent=r.hybrid||'';
    chips(d,r);
  }catch(e){
    d.querySelector('.raw .ans').textContent='[خطأ] '+e;d.querySelector('.hyb .ans').textContent='[خطأ] '+e;
  }
  go.disabled=false;window.scrollTo({top:document.body.scrollHeight,behavior:'smooth'});
}
function quick(t){document.getElementById('m').value=t;send();}
</script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: str, ctype: str) -> None:
        raw = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:  # noqa: N802
        if self.path in ("/", "/index.html"):
            self._send(200, HTML, "text/html; charset=utf-8")
        else:
            self._send(404, "Not found", "text/plain; charset=utf-8")

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/api/chat":
            self._send(404, "Not found", "text/plain; charset=utf-8")
            return
        length = int(self.headers.get("Content-Length") or 0)
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
        except Exception:
            self._send(400, json.dumps({"error": "invalid JSON"}, ensure_ascii=False), "application/json; charset=utf-8")
            return
        message = str(payload.get("message") or "").strip()
        model = str(payload.get("model") or "openai/gpt-oss-120b")
        key = resolve_key()
        if not message:
            self._send(400, json.dumps({"error": "empty message"}, ensure_ascii=False), "application/json; charset=utf-8")
            return
        if not key:
            self._send(500, json.dumps({"raw": "[خطأ]", "hybrid": "لم يتم ضبط مفتاح Groq على الخادم (DARJA_API_KEY / GROQ_API_KEY).", "meta": grounding_meta(message)}, ensure_ascii=False), "application/json; charset=utf-8")
            return
        result = answer(message, model, key)
        self._send(200, json.dumps(result, ensure_ascii=False), "application/json; charset=utf-8")

    def log_message(self, *args) -> None:  # silence default logging
        return


def main() -> None:
    # Windows consoles default to cp1252; force UTF-8 so Arabic/emoji prints never crash.
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:
            pass
    parser = argparse.ArgumentParser(description="Interactive Raw-vs-Hybrid darja-nlp-kit chat (Groq).")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8099, help="Port to serve (default 8099)")
    args = parser.parse_args()
    if not resolve_key():
        print("[WARN] No Groq key found. Set DARJA_API_KEY or GROQ_API_KEY before sending messages.", file=sys.stderr)
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"\n🚀 دردشة Raw-vs-Hybrid تعمل على: http://{args.host}:{args.port}")
    print("   النموذج الافتراضي: openai/gpt-oss-120b (يمكن تغييره من الواجهة)")
    print("   المفتاح يُقرأ من البيئة ويبقى على الخادم فقط (غير مضمّن في الصفحة). اضغط Ctrl+C للإيقاف.\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[OK] تم إيقاف الخادم.")
        server.server_close()


if __name__ == "__main__":
    main()