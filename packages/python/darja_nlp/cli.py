"""
Command-Line Interface (CLI) for darja-nlp-kit.

Usage examples:
  darja-nlp analyze "salam kho rani hab nchrih b 2 mlayen l wahran 0661234567"
  darja-nlp parse "نحوس على 2 حبات مقاس XL نبعثهم لوهران 0661234567"
  darja-nlp intent "شحال التوصيل لسطيف؟"
  darja-nlp escalation "سراقين حشيتوهالي رجعولي دراهمي"
  darja-nlp sentiment "سلعة بزاف شابة يعطيكم الصحة"
  darja-nlp chat "wach ya khoy"
  darja-nlp eval
  darja-nlp server --port 8080
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from .normalizer import normalize
from .arabizi import arabizi_to_arabic, arabic_to_arabizi
from .sentiment import analyze_sentiment
from .emotion import analyze_emotion
from .codeswitch import profile_code_switching
from .entities import extract_entities
from .ner import extract_ner, redact_pii
from .phonetic import darja_phonetic_key, darja_similarity
from .quantities import extract_quantities, extract_product_attributes
from .escalation import detect_escalation
from .dialect import detect_dialect
from .intent import identify_intent
from .cultural import detect_cultural_references, detect_memes
from .dialogue import respond_to_darja
from .profanity import detect_profanity, censor_profanity
from .pipeline import analyze as run_analyze
from .agent import DarjaAIAgent, LLM_PROVIDERS, build_agent_context, format_agent_system_prompt
from .benchmark import run_full_benchmark
from .mcp import run_mcp_server
from .rag import search_algerian_knowledge
from .lake import get_lake_stats, search_knowledge_lake
from .society import (
    analyze_algerian_society,
    get_algerian_holidays,
    parse_algerian_rip_ccp,
)
from .server import start_server
from .orders import extract_order_payload
from .tools_dz import convert_algerian_currency, estimate_algerian_shipping, resolve_algerian_commune


def main():
    parser = argparse.ArgumentParser(
        prog="darja-nlp",
        description="Zero-dependency NLP & AI Automation Toolkit for Algerian Darja",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

    # Command: analyze (All-in-one)
    p_analyze = subparsers.add_parser("analyze", help="Run complete end-to-end NLP analysis on Darja text")
    p_analyze.add_argument("text", help="Algerian Darja / Arabizi text to analyze")
    p_analyze.add_argument("--persona", choices=["casual", "merchant", "assistant"], default="casual")
    p_analyze.add_argument("--mode", choices=["hybrid", "lexicon", "ml"], default="hybrid")
    p_analyze.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: normalize
    p_norm = subparsers.add_parser("normalize", help="Normalize Arabic/Arabizi Darja text")
    p_norm.add_argument("text", help="Text to normalize")
    p_norm.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: arabizi
    p_arab = subparsers.add_parser("arabizi", help="Convert Arabizi text to Arabic script")
    p_arab.add_argument("text", help="Arabizi text to transliterate")
    p_arab.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: to-arabizi
    p_to_az = subparsers.add_parser("to-arabizi", help="Convert Arabic Darja text into Latin/Arabizi script")
    p_to_az.add_argument("text", help="Arabic Darja text")
    p_to_az.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: ner
    p_ner = subparsers.add_parser("ner", help="Extract structured 10-class Algerian entities & PII")
    p_ner.add_argument("text", help="Algerian Darja, Arabic, or French text")
    p_ner.add_argument("--redact", action="store_true", help="Output PII-redacted text")
    p_ner.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: emotion
    p_emo = subparsers.add_parser("emotion", help="Classify 10-class Algerian Darja emotions")
    p_emo.add_argument("text", help="Algerian Darja, Arabic, or Arabizi text")
    p_emo.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: codeswitch
    p_cs = subparsers.add_parser("codeswitch", help="Profile token-level code-switching across Arabic/Arabizi/FR/EN/Tamazight")
    p_cs.add_argument("text", help="Multilingual Darja text")
    p_cs.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: phonetic
    p_ph = subparsers.add_parser("phonetic", help="Compute DarjaPhonex key or cross-script similarity")
    p_ph.add_argument("text", help="First phrase (Arabic, Arabizi, or French)")
    p_ph.add_argument("--other", "--compare", dest="other", default=None, help="Optional second phrase to compare similarity")
    p_ph.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: parse
    p_parse = subparsers.add_parser("parse", help="Extract Algerian entities, wilayas, phones, operator, prices, and quantities")
    p_parse.add_argument("text", help="Algerian text to parse")
    p_parse.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: intent
    p_intent = subparsers.add_parser("intent", help="Identify Algerian customer business intent")
    p_intent.add_argument("text", help="Message text")
    p_intent.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: escalation
    p_esc = subparsers.add_parser("escalation", help="Detect angry customers, legal threats, or human agent requests")
    p_esc.add_argument("text", help="Message text")
    p_esc.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: sentiment
    p_sent = subparsers.add_parser("sentiment", help="Analyze Algerian sentiment (POSITIVE, NEGATIVE, NEUTRAL, MIXED)")
    p_sent.add_argument("text", help="Message text")
    p_sent.add_argument("--mode", choices=["hybrid", "lexicon", "ml"], default="hybrid", help="Analysis engine mode")
    p_sent.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: dialect
    p_dia = subparsers.add_parser("dialect", help="Detect Algerian regional dialect (Center, East, West, South)")
    p_dia.add_argument("text", help="Message text")
    p_dia.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: quantities
    p_qty = subparsers.add_parser("quantities", help="Extract Algerian colloquial quantities and product attributes")
    p_qty.add_argument("text", help="Message text")
    p_qty.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: culture
    p_cult = subparsers.add_parser("culture", help="Detect Algerian proverbs, viral memes, landmarks, dishes, and slang")
    p_cult.add_argument("text", help="Message or expression text")
    p_cult.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: agent-prompt
    p_prompt = subparsers.add_parser("agent-prompt", help="Build grounded context and system prompt for LLMs (GPT, Claude, Gemini)")
    p_prompt.add_argument("text", help="Customer message")
    p_prompt.add_argument("--store", default="Bazar El Djazair", help="Store name")

    # Command: agent (interactive or single-turn plug-and-play AI Agent)
    p_agent = subparsers.add_parser("agent", help="Run plug-and-play Algerian Darja AI Agent (offline or OpenAI/Gemini/Groq/Ollama)")
    p_agent.add_argument("text", nargs="*", help="Optional message (omit to start interactive terminal chat)")
    p_agent.add_argument("--provider", choices=["offline", *LLM_PROVIDERS.keys()], default=None, help="LLM provider (default: auto/offline)")
    p_agent.add_argument("--model", default=None, help="Optional model override")
    p_agent.add_argument("--api-key", default=None, help="Optional API key (or set DARJA_API_KEY / OPENAI_API_KEY)")
    p_agent.add_argument("--base-url", default=None, help="Custom OpenAI-compatible base URL")
    p_agent.add_argument("--store", default="Bazar El Djazair", help="Store name")
    p_agent.add_argument("--persona", choices=["casual", "merchant", "assistant"], default="merchant")
    p_agent.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: mcp (stdio Model Context Protocol server)
    subparsers.add_parser("mcp", help="Start zero-dependency MCP stdio server for Claude, Cursor, VS Code, or Antigravity")

    # Command: agent-setup (1-step installation & MCP config helper)
    p_setup = subparsers.add_parser("agent-setup", help="Generate plug-and-play MCP config and quickstart guide for AI clients")
    p_setup.add_argument("--client", choices=["generic", "claude", "cursor", "vscode", "antigravity"], default="generic")
    p_setup.add_argument("--out", default=None, help="Optional file path to write MCP JSON configuration")
    p_setup.add_argument("--json", action="store_true", help="Print only the MCP JSON configuration")

    # Command: chat
    p_chat = subparsers.add_parser("chat", help="Generate natural Algerian Darja response (e.g. 'wach ya khoy' -> 'we cv')")
    p_chat.add_argument("text", help="Algerian message or greeting")
    p_chat.add_argument("--persona", choices=["casual", "merchant", "assistant"], default="casual", help="Persona style")
    p_chat.add_argument("--script", choices=["auto", "arabizi", "arabic"], default="auto", help="Output script")
    p_chat.add_argument("--strategy", choices=["auto", "rules", "retrieval"], default="auto", help="Reply strategy")
    p_chat.add_argument("--vary", action="store_true", help="Vary responses instead of picking the top deterministic reply")
    p_chat.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: moderate
    p_mod = subparsers.add_parser("moderate", help="Detect profanities, toxic slurs, and censor Algerian text")
    p_mod.add_argument("text", help="Message to inspect")
    p_mod.add_argument("--mask", default="***", help="Mask replacement string")
    p_mod.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: memes
    p_meme = subparsers.add_parser("memes", help="Detect Algerian viral memes and TV comedy quotes")
    p_meme.add_argument("text", help="Text containing meme or quote")
    p_meme.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: eval
    p_eval = subparsers.add_parser("eval", help="Evaluate toolkit sentiment accuracy on real held-out Algerian benchmark")
    p_eval.add_argument("--mode", choices=["hybrid", "lexicon", "ml"], default="hybrid")
    p_eval.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: rag
    p_rag = subparsers.add_parser("rag", help="Search Algerian administrative, financial & commerce RAG knowledge base")
    p_rag.add_argument("query", help="Question in Darja, Arabic, Arabizi, or French")
    p_rag.add_argument("--category", default=None, help="Optional category filter")
    p_rag.add_argument("--top-k", type=int, default=3, help="Number of results")
    p_rag.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: shipping
    p_ship = subparsers.add_parser("shipping", help="Estimate indicative Algerian shipping across 69 wilayas")
    p_ship.add_argument("to_wilaya", help="Destination wilaya code (1-69) or name")
    p_ship.add_argument("--from-wilaya", default="16", help="Origin wilaya (default: 16 Alger)")
    p_ship.add_argument("--mode", choices=["home", "stop_desk"], default="home")
    p_ship.add_argument("--carrier", default="yalidine")
    p_ship.add_argument("--weight", type=float, default=1.0)
    p_ship.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: currency
    p_curr = subparsers.add_parser("currency", help="Convert Algerian DZD, Centimes, Millions, and Doro")
    p_curr.add_argument("amount", help="Expression like '500 دورو', '2 مليون', or numeric DZD")
    p_curr.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: benchmark
    p_bench = subparsers.add_parser("benchmark", help="Run comprehensive local & optional API benchmark suite")
    p_bench.add_argument("--provider", default=None, help="Optional LLM provider (ollama, openai, gemini, groq, deepseek, openrouter)")
    p_bench.add_argument("--model", default=None, help="Optional model override")
    p_bench.add_argument("--api-key", default=None, help="Optional API key")
    p_bench.add_argument("--base-url", default=None, help="Optional OpenAI-compatible base URL")
    p_bench.add_argument("--dzirieval-limit", type=int, default=20, help="Stratified DziriEval limit when --provider is set")
    p_bench.add_argument("--out", default=None, help="Optional output JSON report path")
    p_bench.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: server
    p_srv = subparsers.add_parser("server", help="Start local zero-dependency HTTP microservice (for n8n, Make, webhooks)")
    p_srv.add_argument("--host", default="0.0.0.0", help="Host interface (default: 0.0.0.0)")
    p_srv.add_argument("--port", type=int, default=8080, help="Port number (default: 8080)")

    # Command: society
    p_soc = subparsers.add_parser("society", help="Analyze Tamazight terms, institutions, universities, clubs & RIP/CCP")
    p_soc.add_argument("text", help="Input Algerian Arabic, Arabizi, French, or Tamazight text")
    p_soc.add_argument("--mask", action="store_true", help="Mask sensitive RIP/CCP account digits")
    p_soc.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: rip
    p_rip = subparsers.add_parser("rip", help="Extract and validate Algérie Poste 20-digit RIP or CCP structure")
    p_rip.add_argument("text", help="Text containing 00799999... RIP or CCP account")
    p_rip.add_argument("--mask", action="store_true", help="Mask sensitive digits")
    p_rip.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: holidays
    p_hol = subparsers.add_parser("holidays", help="List official Algerian holidays or match a fixed month/day")
    p_hol.add_argument("--month", type=int, default=None, help="Calendar month (1-12)")
    p_hol.add_argument("--day", type=int, default=None, help="Calendar day (1-31)")
    p_hol.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: commune
    p_com = subparsers.add_parser("commune", help="Resolve an Algerian commune name or 5-digit postal code")
    p_com.add_argument("query", nargs="+", help="Commune name or 5-digit postal code (e.g., Bab El Oued or 16008)")
    p_com.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: order
    p_ord = subparsers.add_parser("order", help="Extract validated Algerian COD order payload (Yalidine/ZR/Maystro/Guepex) & risk score")
    p_ord.add_argument("text", help="Raw Algerian customer order message")
    p_ord.add_argument("--from-wilaya", default="16", help="Origin wilaya (default: 16)")
    p_ord.add_argument("--carrier", default="yalidine", help="Default carrier (default: yalidine)")
    p_ord.add_argument("--price", type=float, default=None, help="Optional unit product price in DZD")
    p_ord.add_argument("--product", default="", help="Optional product name")
    p_ord.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: crowd
    p_crowd = subparsers.add_parser("crowd", help="DzCrowd community data collection portal, stats, and exports")
    p_crowd.add_argument("--serve", action="store_true", help="Start HTTP server with the Mobile-First /crowd UI")
    p_crowd.add_argument("--host", default="127.0.0.1", help="Bind host for --serve (default 127.0.0.1)")
    p_crowd.add_argument("--port", type=int, default=8080, help="Port for --serve (default 8080)")
    p_crowd.add_argument("--db", default=None, help="Optional custom SQLite DB path")
    p_crowd.add_argument("--stats", action="store_true", help="Show collection stats and 69-wilaya leaderboard")
    p_crowd.add_argument("--export-rag", default=None, help="Export verified entries as DarjaRAG JSON pack")
    p_crowd.add_argument("--export-sft", default=None, help="Export verified entries as ShareGPT/SFT JSONL")
    p_crowd.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: lake-search
    p_ls = subparsers.add_parser("lake-search", help="Search the indexed SQLite FTS5 + DarjaPhonex Algerian Knowledge Lake")
    p_ls.add_argument("query", help="Search query in Arabic, Darja, Arabizi, French, or Tamazight")
    p_ls.add_argument("--domain", default=None, help="Optional canonical domain filter")
    p_ls.add_argument("--wilaya", type=int, default=None, help="Optional wilaya code filter (1..69)")
    p_ls.add_argument("--top-k", type=int, default=8, help="Max results (default 8)")
    p_ls.add_argument("--json", action="store_true", help="Output raw JSON")

    # Command: lake-stats
    p_lst = subparsers.add_parser("lake-stats", help="Show Algerian Knowledge Lake inventory stats")
    p_lst.add_argument("--json", action="store_true", help="Output raw JSON")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    if args.command == "analyze":
        report = run_analyze(args.text, persona=args.persona, sentiment_mode=args.mode)
        data = report.to_dict()
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print("=== Darja NLP Unified Analysis ===")
            print(f"Normalized : {report.normalized}")
            if report.arabic != report.raw_text:
                print(f"Arabic     : {report.arabic}")
            if report.sentiment:
                print(f"Sentiment  : {report.sentiment.label} ({report.sentiment.score:+.2f}) [{report.sentiment.method}]")
            if report.intent:
                print(f"Intent     : {report.intent.intent} ({report.intent.confidence:.2f})")
            if report.dialect:
                print(f"Dialect    : {report.dialect.region} ({report.dialect.confidence:.2f})")
            if report.entities and report.entities.wilayas:
                print("Wilayas    :", ", ".join(f"{w.name_ar} ({w.code})" for w in report.entities.wilayas))
            if report.entities and report.entities.prices:
                print("Prices DZD :", ", ".join(f"{p.amount:,.0f}" for p in report.entities.prices if p.amount is not None))
            if report.entities and report.entities.phones:
                print("Phones     :", ", ".join(p.normalized for p in report.entities.phones))
            if report.profanity and report.profanity.is_profane:
                print(f"Moderation : PROFANE ({report.profanity.severity}) -> {report.profanity.censored_text}")
            if report.reply:
                print(f"Reply      : {report.reply.reply} [{report.reply.source}]")

    elif args.command == "normalize":
        res = normalize(args.text)
        if args.json:
            print(json.dumps({"input": args.text, "normalized": res}, ensure_ascii=False, indent=2))
        else:
            print(res)

    elif args.command == "arabizi":
        res = arabizi_to_arabic(args.text)
        if args.json:
            print(json.dumps({"input": args.text, "arabic": res}, ensure_ascii=False, indent=2))
        else:
            print(res)

    elif args.command == "parse":
        entities = extract_entities(args.text)
        cult = detect_cultural_references(args.text)
        res = {
            "wilayas": [{"code": w.code, "name_ar": w.name_ar, "commune": w.commune} for w in entities.wilayas],
            "prices_dzd": [{"amount": p.amount, "raw": p.raw} for p in entities.prices],
            "phones": [{"normalized": ph.normalized, "operator": ph.operator_label, "whatsapp": ph.whatsapp_url} for ph in entities.phones],
            "quantities": [{"value": q.value, "unit": q.unit, "raw": q.raw} for q in (entities.quantities or [])],
            "attributes": {
                "colors": entities.attributes.colors if entities.attributes else [],
                "sizes": entities.attributes.sizes if entities.attributes else [],
            },
            "delivery": [d.label for d in entities.deliveries],
            "cultural": {
                "has_cultural_reference": cult.has_cultural_reference,
                "summary": cult.cultural_summary if cult.has_cultural_reference else None,
            },
        }
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print("=== Algerian Entities Extracted ===")
            if res["wilayas"]:
                w_str = ", ".join(f"{w['name_ar']} ({w['code']})" + (f" - بلدية {w['commune']}" if w['commune'] else "") for w in res["wilayas"])
                print(f"📍 Wilayas: {w_str}")
            if res["prices_dzd"]:
                p_str = ", ".join(f"{p['amount']:,} DZD ({p['raw']})" for p in res["prices_dzd"] if p["amount"] is not None)
                print(f"💰 Prices: {p_str}")
            if res["phones"]:
                ph_str = ", ".join(f"{ph['normalized']} [{ph['operator']}]" for ph in res["phones"])
                print(f"📞 Phones: {ph_str}")
            if res["quantities"]:
                q_str = ", ".join(f"{q['value']} {q['unit']} ({q['raw']})" for q in res["quantities"])
                print(f"📦 Quantities: {q_str}")
            if res["attributes"]["colors"] or res["attributes"]["sizes"]:
                print(f"🎨 Attributes: Colors={res['attributes']['colors']}, Sizes={res['attributes']['sizes']}")
            if cult.has_cultural_reference:
                print(f"🏛️ Culture/Slang: {cult.cultural_summary}")

    elif args.command == "intent":
        res = identify_intent(args.text)
        data = {
            "intent": res.intent,
            "confidence": res.confidence,
            "matched_keywords": res.matched_keywords,
        }
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print(f"🎯 Intent: {res.intent} (Confidence: {res.confidence:.2f})")
            print(f"🔑 Matched Keywords: {', '.join(res.matched_keywords)}")

    elif args.command == "escalation":
        res = detect_escalation(args.text)
        data = {
            "needs_escalation": res.needs_escalation,
            "reason": res.reason,
            "urgency": res.urgency,
            "guideline": res.guideline,
            "matched_triggers": res.matched_triggers,
        }
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            status = "ESCALATION REQUIRED" if res.needs_escalation else "NORMAL (No Escalation)"
            print(f"Status: {status}")
            print(f"Reason: {res.reason} | Urgency: {res.urgency}")
            print(f"Guideline: {res.guideline}")
            if res.matched_triggers:
                print(f"Triggers: {', '.join(res.matched_triggers)}")

    elif args.command == "sentiment":
        res = analyze_sentiment(args.text, mode=args.mode)
        data = {
            "label": res.label,
            "score": res.score,
            "method": res.method,
            "probabilities": res.probabilities,
            "positive_tokens": res.positive_tokens,
            "negative_tokens": res.negative_tokens,
            "negated": res.negated,
        }
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print(f"Sentiment: {res.label} (Score: {res.score:+.2f}, Method: {res.method})")
            if res.positive_tokens:
                print(f"Positive terms: {', '.join(res.positive_tokens)}")
            if res.negative_tokens:
                print(f"Negative terms: {', '.join(res.negative_tokens)}")

    elif args.command == "dialect":
        res = detect_dialect(args.text)
        data = {
            "region": res.region,
            "confidence": res.confidence,
            "detected_markers": res.detected_markers,
        }
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print(f"🗺️ Region: {res.region} (Confidence: {res.confidence:.2f})")
            print(f"Markers: {', '.join(res.detected_markers) if res.detected_markers else 'None'}")

    elif args.command == "quantities":
        quants = extract_quantities(args.text)
        attrs = extract_product_attributes(args.text)
        data = {
            "quantities": [{"value": q.value, "unit": q.unit, "raw": q.raw} for q in quants],
            "attributes": {"colors": attrs.colors, "sizes": attrs.sizes},
        }
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print("📦 Quantities:", ", ".join(f"{q.value} {q.unit} ({q.raw})" for q in quants) or "None")
            print(f"🎨 Colors: {', '.join(attrs.colors) or 'None'}")
            print(f"📏 Sizes: {', '.join(attrs.sizes) or 'None'}")

    elif args.command == "culture":
        cult = detect_cultural_references(args.text)
        data = {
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
        }
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print("=== Algerian Cultural References & Slang ===")
            print(f"Has Reference : {'Yes' if data['has_cultural_reference'] else 'No'}")
            print(f"Summary       : {data['cultural_summary']}")
            if data["proverbs"]:
                print(f"Proverbs      : {', '.join(p['canonical_name'] for p in data['proverbs'])}")
            if data["memes_and_trends"]:
                print(f"Memes/Trends  : {', '.join(m['canonical_name'] for m in data['memes_and_trends'])}")
            if data["landmarks"]:
                print(f"Landmarks     : {', '.join(l['canonical_name'] for l in data['landmarks'])}")
            if data["gastronomy"]:
                print(f"Gastronomy    : {', '.join(g['canonical_name'] for g in data['gastronomy'])}")
            if data["slang_expressions"]:
                print(f"Slang Terms   : {', '.join(s['canonical_name'] for s in data['slang_expressions'])}")

    elif args.command == "chat":
        res = respond_to_darja(
            args.text,
            persona=args.persona,
            script=args.script,
            strategy=args.strategy,
            vary=args.vary,
        )
        data = {
            "reply": res.reply,
            "intent": res.intent,
            "script": res.script,
            "confidence": res.confidence,
            "matched_pattern": res.matched_pattern,
            "source": res.source,
        }
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print("=== Algerian Conversational Response ===")
            print(f"Reply          : {res.reply}")
            print(f"Intent         : {res.intent}")
            print(f"Script         : {res.script}")
            print(f"Source         : {res.source}")
            print(f"Confidence     : {res.confidence:.2f}")

    elif args.command == "moderate":
        res = detect_profanity(args.text)
        censored = censor_profanity(args.text, mask=args.mask)
        data = {
            "is_profane": res.is_profane,
            "severity": res.severity,
            "matches_count": len(res.matches),
            "matches": [
                {"term": m.term, "category": m.category, "severity": m.severity, "matched_text": m.matched_text}
                for m in res.matches
            ],
            "censored_text": censored,
        }
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print("=== Content Moderation & Profanity Check ===")
            print(f"Is Profane     : {'Yes' if res.is_profane else 'No'}")
            print(f"Severity       : {res.severity.upper()}")
            print(f"Matches        : {len(res.matches)}")
            print(f"Censored Text  : {censored}")

    elif args.command == "memes":
        memes = detect_memes(args.text)
        data = [
            {"phrase": m.canonical_name, "meaning": m.meaning, "metadata": m.metadata}
            for m in memes
        ]
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print("=== Algerian Memes & Pop-Culture ===")
            if not memes:
                print("No viral memes detected in text.")
            for m in memes:
                print(f"Meme: {m.canonical_name}")
                print(f"  Meaning: {m.meaning}")
                if m.metadata.get("origin"):
                    print(f"  Origin : {m.metadata['origin']}")

    elif args.command == "eval":
        bench_path = Path(__file__).resolve().parent / "data" / "eval_benchmark.json"
        if not bench_path.exists():
            print("Error: eval_benchmark.json not found in package data.", file=sys.stderr)
            sys.exit(1)
        bench = json.loads(bench_path.read_text(encoding="utf-8")).get("sentiment", [])
        by_src = {}
        ok = 0
        for row in bench:
            pred = analyze_sentiment(row["text"], mode=args.mode).label
            if pred == "MIXED":
                pred = "NEUTRAL"
            src = row.get("source", "unknown")
            by_src.setdefault(src, [0, 0])
            by_src[src][1] += 1
            if pred == row["label"]:
                ok += 1
                by_src[src][0] += 1
        summary = {
            "mode": args.mode,
            "total": len(bench),
            "correct": ok,
            "accuracy": round(ok / len(bench), 4) if bench else 0.0,
            "by_source": {k: {"correct": v[0], "total": v[1], "accuracy": round(v[0] / v[1], 4)} for k, v in by_src.items()},
        }
        if args.json:
            print(json.dumps(summary, ensure_ascii=False, indent=2))
        else:
            print(f"=== Held-Out Sentiment Benchmark (mode={args.mode}) ===")
            print(f"Overall Accuracy : {ok}/{len(bench)} ({summary['accuracy']:.2%})")
            for src, stats in summary["by_source"].items():
                print(f"  - {src:20s}: {stats['correct']}/{stats['total']} ({stats['accuracy']:.2%})")

    elif args.command == "rag":
        hits = search_algerian_knowledge(args.query, top_k=args.top_k, category=args.category)
        out = [
            {"id": h.doc_id, "title": h.title, "category": h.category, "score": h.score, "content": h.content}
            for h in hits
        ]
        if args.json:
            print(json.dumps(out, ensure_ascii=False, indent=2))
        else:
            for i, h in enumerate(hits, 1):
                print(f"[{i}] {h.title} ({h.category}, score={h.score})")
                print(f"    {h.metadata.get('content_darja') or h.content}")

    elif args.command == "shipping":
        res = estimate_algerian_shipping(
            to_wilaya=args.to_wilaya,
            from_wilaya=args.from_wilaya,
            mode=args.mode,
            carrier=args.carrier,
            weight_kg=args.weight,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(res.get("summary_ar") or res.get("error"))

    elif args.command == "currency":
        res = convert_algerian_currency(args.amount)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(res.get("summary_ar") or res.get("error"))

    elif args.command == "benchmark":
        report = run_full_benchmark(
            provider=args.provider,
            model=args.model,
            api_key=args.api_key,
            base_url=args.base_url,
            dzirieval_limit=args.dzirieval_limit,
        )
        if args.out:
            out_path = Path(args.out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            core = report["core_nlp"]
            rag = report["rag_and_tools"]
            print(f"Core NLP Sentiment (hybrid): {core['sentiment']['hybrid']['accuracy']:.2%} | Arabizi: {core['arabizi_transliteration']['accuracy']:.2%} | Entities: {core['entities_extraction']['accuracy']:.2%}")
            print(f"RAG Retrieval: Recall@1={rag['rag_retrieval']['recall_at_1']:.2%} Recall@3={rag['rag_retrieval']['recall_at_3']:.2%} MRR={rag['rag_retrieval']['mrr']:.4f}")
            print(f"Currency Tool: {rag['currency_tool']['accuracy']:.2%} | 69-Wilaya Shipping: {rag['shipping_69_wilayas_tool']['accuracy']:.2%}")
            if "llm_comparison" in report:
                print(json.dumps(report["llm_comparison"], ensure_ascii=False, indent=2))

    elif args.command == "agent-prompt":
        ctx = build_agent_context(args.text, store_name=args.store)
        prompt = format_agent_system_prompt(ctx)
        print(prompt)

    elif args.command == "agent":
        agent = DarjaAIAgent(
            store_name=args.store,
            persona=args.persona,
            provider=args.provider,
            api_key=args.api_key,
            model=args.model,
            base_url=args.base_url,
        )
        msg_text = " ".join(args.text).strip()
        if msg_text:
            res = agent.ask(msg_text)
            if args.json:
                print(json.dumps({
                    "reply": res.reply,
                    "provider": res.provider,
                    "model": res.model,
                    "intent": res.intent,
                    "dialect": res.dialect,
                    "needs_escalation": res.needs_escalation,
                    "ready_to_confirm": res.ready_to_confirm,
                    "missing_slots": res.missing_slots,
                    "slots": res.slots,
                    "tool_calls_executed": res.tool_calls_executed,
                }, ensure_ascii=False, indent=2))
            else:
                print(f"[{res.provider}:{res.model}] ({res.intent} | {res.dialect})")
                print(f"Agent > {res.reply}")
                if res.missing_slots and not res.needs_escalation:
                    print(f"Slots missing: {', '.join(res.missing_slots)}")
        else:
            print(f"=== DarjaAIAgent Interactive Chat ({agent.provider}:{agent.model}) ===")
            print("Type customer messages in Arabic/Arabizi. Commands: /slots, /reset, /exit")
            while True:
                try:
                    line = input("You > ").strip()
                except (EOFError, KeyboardInterrupt):
                    print()
                    break
                if not line:
                    continue
                if line in ("/exit", "exit", "quit"):
                    break
                if line == "/reset":
                    agent.reset()
                    print("[session reset]")
                    continue
                if line == "/slots":
                    print(json.dumps(agent.slots, ensure_ascii=False, indent=2))
                    continue
                res = agent.ask(line)
                print(f"Agent [{res.intent}] > {res.reply}")

    elif args.command == "mcp":
        run_mcp_server()

    elif args.command == "agent-setup":
        cfg = DarjaAIAgent.get_mcp_config(runtime="python")
        if args.out:
            out_path = Path(args.out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if args.json:
            print(json.dumps(cfg, ensure_ascii=False, indent=2))
        else:
            print(f"=== darja-nlp-kit AI Agent Setup ({args.client}) ===")
            print("1. One-Command Install (Python from GitHub):")
            print('   pip install "git+https://github.com/test-bit-sys/darja-nlp-kit.git#subdirectory=packages/python"')
            print("\n2. MCP Server Config (Claude Desktop / Cursor / VS Code / Antigravity):")
            print(json.dumps(cfg, ensure_ascii=False, indent=2))
            if args.out:
                print(f"\n[SAVED] Wrote MCP config to: {args.out}")
            print("\n3. Quick Terminal AI Agent Chat:")
            print("   darja-nlp agent                          # Offline Algerian Darja Agent")
            print("   darja-nlp agent --provider ollama        # Local Ollama (qwen2.5:7b)")
            print("   darja-nlp agent --provider openai        # GPT-4o-mini (uses OPENAI_API_KEY)")
            print("   darja-nlp agent --provider gemini        # Gemini 2.5 Flash (uses DARJA_API_KEY)")

    elif args.command == "server":
        start_server(host=args.host, port=args.port)

    elif args.command == "society":
        soc = analyze_algerian_society(args.text, mask_postal=args.mask)
        if args.json:
            print(json.dumps(asdict(soc), ensure_ascii=False, indent=2))
        else:
            print(soc.summary or "لا توجد إشارات مجتمعية أو إدارية مرصودة.")

    elif args.command == "rip":
        rip = parse_algerian_rip_ccp(args.text, mask=args.mask)
        payload = {
            "scam_warning": rip["scam_warning"],
            "accounts": [asdict(a) for a in rip["accounts"]],
        }
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(json.dumps(payload, ensure_ascii=False, indent=2))

    elif args.command == "holidays":
        hol = get_algerian_holidays(month=args.month, day=args.day)
        if args.json:
            print(json.dumps(hol, ensure_ascii=False, indent=2))
        else:
            if hol.get("matched_fixed_holiday"):
                m = hol["matched_fixed_holiday"]
                print(f"{m['day']:02d}/{m['month']:02d}: {m['name_ar']} ({m.get('type', '')})")
            else:
                for h in hol.get("fixed_holidays", []):
                    print(f"{h['day']:02d}/{h['month']:02d} — {h['name_ar']}")

    elif args.command == "commune":
        query = " ".join(args.query).strip()
        res = resolve_algerian_commune(query)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            if res.get("error"):
                print(f"Not found: {res['error']}")
            else:
                print(
                    f"{res.get('commune_name_fr')} / {res.get('commune_name_ar')} "
                    f"(Wilaya {res.get('wilaya_code_str')}, Postal {res.get('postal_code') or 'N/A'})"
                )

    elif args.command == "crowd":
        from http.server import HTTPServer
        from .crowd import DarjaCrowdStore
        from .server import DarjaRequestHandler

        store = DarjaCrowdStore(db_path=args.db)
        if args.export_rag:
            pack = store.export_verified_rag_pack(args.export_rag)
            print(f"[OK] Exported {pack['count']} verified entries to RAG pack: {args.export_rag}")
        if args.export_sft:
            rows = store.export_verified_sft_jsonl(args.export_sft)
            print(f"[OK] Exported {len(rows)} verified samples to SFT JSONL: {args.export_sft}")
        if args.stats or (not args.serve and not args.export_rag and not args.export_sft):
            st = store.get_stats()
            if args.json:
                print(json.dumps(st, ensure_ascii=False, indent=2))
            else:
                print("=== DzCrowd Community Dataset Stats ===")
                print(f"Total    : {st['total']} (Verified: {st['verified']}, Pending: {st['pending']})")
                print(f"Wilayas  : {st['wilayas_covered']}/{st['wilayas_total']}")
                for row in st["leaderboard"]:
                    print(f"  - W{row['wilaya_code']:02d} {row['wilaya_name_ar']}: {row['verified']} verified / {row['total']} total")
        if args.serve:
            httpd = HTTPServer((args.host, args.port), DarjaRequestHandler)
            httpd.crowd_store = store  # type: ignore[attr-defined]
            print(f"DzCrowd Portal running on http://{args.host}:{args.port}/crowd")
            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                print("\nStopping DzCrowd server...")
                httpd.server_close()

    elif args.command == "to-arabizi":
        res = arabic_to_arabizi(args.text)
        if args.json:
            print(json.dumps({"input": args.text, "arabizi": res}, ensure_ascii=False, indent=2))
        else:
            print(res)

    elif args.command == "ner":
        res = extract_ner(args.text)
        payload = asdict(res)
        if args.redact:
            payload["redacted_text"] = redact_pii(args.text)
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            if args.redact:
                print(payload["redacted_text"])
            else:
                print("=== Algerian Structured NER ===")
                for ent in res.entities:
                    print(f"  [{ent.label}] {ent.text} -> {ent.value} ({ent.start}:{ent.end})")

    elif args.command == "emotion":
        res = analyze_emotion(args.text)
        if args.json:
            print(json.dumps(asdict(res), ensure_ascii=False, indent=2))
        else:
            print(f"Emotion: {res.emotion} ({res.confidence:.2f}) | Hint: {res.sentiment_hint}")
            if res.secondary_emotion:
                print(f"Secondary: {res.secondary_emotion}")

    elif args.command == "codeswitch":
        res = profile_code_switching(args.text)
        if args.json:
            print(json.dumps(asdict(res), ensure_ascii=False, indent=2))
        else:
            print(f"Matrix: {res.matrix_language} | Code-Switched: {res.is_code_switched} | CSI: {res.code_switch_index:.2f}")
            print("Ratios:", res.language_ratios)

    elif args.command == "phonetic":
        key = darja_phonetic_key(args.text)
        out = {"input": args.text, "phonetic_key": key}
        if args.other:
            out["other"] = args.other
            out["other_key"] = darja_phonetic_key(args.other)
            out["similarity"] = darja_similarity(args.text, args.other)
        if args.json:
            print(json.dumps(out, ensure_ascii=False, indent=2))
        else:
            print(f"DarjaPhonex: {key}" + (f" | sim({args.other})={out['similarity']:.4f}" if args.other else ""))

    elif args.command == "order":
        ord_res = extract_order_payload(
            args.text,
            from_wilaya=args.from_wilaya,
            default_carrier=args.carrier,
            product_price_dzd=args.price,
            product_name=args.product,
        )
        if args.json:
            print(json.dumps(ord_res.to_dict(), ensure_ascii=False, indent=2))
        else:
            w_str = f"{ord_res.wilaya['name_ar']} ({ord_res.wilaya['code']})" if ord_res.wilaya else "N/A"
            c_str = ord_res.commune["name_fr"] if ord_res.commune else "N/A"
            print("=== Algerian COD Order Payload ===")
            print(f"Ready      : {ord_res.ready_for_dispatch} | Risk: {ord_res.risk_level} ({ord_res.risk_score}) | Completeness: {ord_res.completeness_score:.0%}")
            print(f"Customer   : {ord_res.customer_name or 'N/A'} | Phone: {ord_res.phone or 'N/A'}")
            print(f"Location   : {w_str} / {c_str} | Mode: {ord_res.delivery_mode} | Carrier: {ord_res.carrier}")
            if ord_res.cod_total_dzd is not None:
                print(f"COD Total  : {ord_res.cod_total_dzd:,.0f} DZD (Shipping est: {ord_res.shipping_estimate_dzd or 0} DZD)")
            if ord_res.risk_flags:
                print(f"Risk Flags : {', '.join(ord_res.risk_flags)}")

    elif args.command == "lake-search":
        hits = search_knowledge_lake(args.query, top_k=args.top_k, domain=args.domain, wilaya_code=args.wilaya)
        if args.json:
            print(json.dumps({"query": args.query, "count": len(hits), "results": hits}, ensure_ascii=False, indent=2))
        else:
            print(f"=== Algerian Knowledge Lake ({len(hits)} hits) ===")
            for i, h in enumerate(hits, 1):
                w_tag = f" [W{h['wilaya_code']:02d}]" if h.get("wilaya_code") else ""
                print(f"{i}. [{h['domain']}]{w_tag} {h['title']} (src={h['source']}, score={h['score']:.4f})")
                print(f"   {h['snippet']}")

    elif args.command == "lake-stats":
        st = get_lake_stats()
        if args.json:
            print(json.dumps(st, ensure_ascii=False, indent=2))
        else:
            print("=== Algerian Knowledge Lake Stats ===")
            print(f"Available : {st.get('available')} | Path: {st.get('db_path')} ({st.get('db_size_mb', 0)} MB)")
            print(f"Documents : {st.get('total_docs', 0):,} | Wilayas covered: {st.get('wilayas_covered', 0)}/69")
            if st.get("by_domain"):
                print("Domains   :", st["by_domain"])


if __name__ == "__main__":
    main()
