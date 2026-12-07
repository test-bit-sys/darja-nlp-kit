"""Run the comprehensive Algerian Darja benchmark locally or against Ollama / Cloud APIs.

Usage:
    python scripts/run_benchmark.py
    python scripts/run_benchmark.py --out benchmark_reports/local_report.json
    python scripts/run_benchmark.py --provider ollama --model qwen2.5:3b --dzirieval-limit 20
    python scripts/run_benchmark.py --provider groq --api-key $GROQ_API_KEY --dzirieval-limit 40
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY_PKG = ROOT / "packages" / "python"
if str(PY_PKG) not in sys.path:
    sys.path.insert(0, str(PY_PKG))

from darja_nlp.benchmark import run_full_benchmark


def print_human_report(report: dict) -> None:
    core = report["core_nlp"]
    rag = report["rag_and_tools"]
    print("=== [1/2] Core Algerian NLP Benchmark ===")
    for mode, st in core["sentiment"].items():
        print(f"  Sentiment ({mode:7s}) : {st['correct']}/{st['total']} acc={st['accuracy']:.2%} macro_f1={st['macro_f1']:.4f} ({st['latency_ms_per_sample']} ms/sample)")
    print(f"  Arabizi->Arabic     : {core['arabizi_transliteration']['correct']}/{core['arabizi_transliteration']['total']} ({core['arabizi_transliteration']['accuracy']:.2%})")
    print(f"  Entities (69W/DZD)  : {core['entities_extraction']['correct']}/{core['entities_extraction']['total']} ({core['entities_extraction']['accuracy']:.2%})")
    print(f"  Dialect Detection   : {core['dialect_detection']['correct']}/{core['dialect_detection']['total']} ({core['dialect_detection']['accuracy']:.2%})")
    print(f"  Intent Detection    : {core['intent_detection']['correct']}/{core['intent_detection']['total']} ({core['intent_detection']['accuracy']:.2%})")
    print(f"  Escalation Guard    : {core['escalation_detection']['correct']}/{core['escalation_detection']['total']} ({core['escalation_detection']['accuracy']:.2%})")
    print(f"  Profanity Shield    : {core['profanity_moderation']['correct']}/{core['profanity_moderation']['total']} ({core['profanity_moderation']['accuracy']:.2%})")

    print("\n=== [2/2] Hybrid RAG & Commerce/Admin Tools Benchmark ===")
    rr = rag["rag_retrieval"]
    print(f"  RAG Retrieval ({rr['queries']} q): Recall@1={rr['recall_at_1']:.2%} | Recall@3={rr['recall_at_3']:.2%} | MRR={rr['mrr']:.4f}")
    print(f"  Currency Converter  : {rag['currency_tool']['correct']}/{rag['currency_tool']['total']} ({rag['currency_tool']['accuracy']:.2%})")
    print(f"  69-Wilaya Shipping  : {rag['shipping_69_wilayas_tool']['correct']}/{rag['shipping_69_wilayas_tool']['total']} ({rag['shipping_69_wilayas_tool']['accuracy']:.2%})")
    if "society_and_postal_tools" in rag:
        soc = rag["society_and_postal_tools"]
        print(f"  Society & RIP/OTP   : {soc['correct']}/{soc['total']} ({soc['accuracy']:.2%})")
    print(f"  Offline RAG Agent   : {rag['offline_grounded_agent']['correct']}/{rag['offline_grounded_agent']['total']} ({rag['offline_grounded_agent']['accuracy']:.2%})")

    if "noisy_stress" in report:
        ns = report["noisy_stress"]
        print("\n=== [3/4] Noisy Social-Media / Arabizi Stress (recognised vs adversarial) ===")
        for key in ("intent_noisy", "sentiment_noisy", "entities_noisy", "escalation_noisy", "profanity_noisy"):
            st = ns[key]
            rec = st.get("recognised")
            adv = st.get("adversarial")
            rec_s = f"{rec['correct']}/{rec['total']}" if rec else "-"
            adv_s = f"{adv['correct']}/{adv['total']}" if adv else "-"
            print(f"  {key.replace('_noisy', '').title():18s}: {st['correct']}/{st['total']} ({st['accuracy']:.2%})  [recognised {rec_s} | adversarial {adv_s}]")
        dem = ns["inquiry_demotion"]
        print(f"  Inquiry != ORDER   : {dem['not_misclassified_as_order']}/{dem['total']} demoted correctly (no premature ORDER)")

    if "v4_engines" in report:
        v4 = report["v4_engines"]
        ner = v4["ner_10_classes"]
        em = v4["emotion_golden"]
        print("\n=== [3.5/4] v4 Innovative Engines (NER, Emotion, CodeSwitch, DarjaPhonex) ===")
        print(f"  10-Class NER & PII  : {ner['correct']}/{ner['total']} ({ner['accuracy']:.2%}) | labels={ner['distinct_labels_covered']}/10 | redact_pii={ner['pii_redaction_pass']}")
        print(f"  10-Class Emotion    : {em['correct']}/{em['total']} ({em['accuracy']:.2%})")
        if v4.get("dziribert_emotion_heldout"):
            de = v4["dziribert_emotion_heldout"]
            print(f"  Twifil Emotion Test : {de['correct']}/{de['total']} acc={de['accuracy']:.2%} macro_f1={de['macro_f1']:.4f}")
        if v4.get("darja_blindspot_heldout"):
            bs = v4["darja_blindspot_heldout"]
            print(f"  Darja Blindspot Eval: {bs['correct']}/{bs['total']} acc={bs['accuracy']:.2%}")
        print(f"  Bidirectional Arabz : {v4['arabizi_bidirectional']['correct']}/{v4['arabizi_bidirectional']['total']} ({v4['arabizi_bidirectional']['accuracy']:.2%})")
        print(f"  CodeSwitch Profiler : {v4['codeswitch_profiler']['correct']}/{v4['codeswitch_profiler']['total']} ({v4['codeswitch_profiler']['accuracy']:.2%})")
        print(f"  DarjaPhonex Match   : {v4['darja_phonex']['correct']}/{v4['darja_phonex']['total']} ({v4['darja_phonex']['accuracy']:.2%})")

    if "llm_comparison" in report:
        llm = report["llm_comparison"]
        print(f"\n=== [4/4] Live LLM vs Hybrid darja-nlp-kit ({llm.get('provider')}:{llm.get('model')}) ===")
        if "error" in llm:
            print(f"  Error: {llm['error']}")
        else:
            gc = llm["grounding_comparison"]
            dz = llm["dzirieval_comparison"]
            print(f"  Anti-Hallucination Grounding ({gc['total']}): Raw={gc['raw_llm_accuracy']:.2%} vs Hybrid={gc['hybrid_darja_kit_accuracy']:.2%}")
            if dz["total"]:
                print(f"  DziriEval Stratified ({dz['total']}): Raw={dz['raw_llm_accuracy']:.2%} vs Hybrid={dz['hybrid_darja_kit_accuracy']:.2%}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run comprehensive darja-nlp-kit benchmark (local + optional LLM API).")
    parser.add_argument("--provider", default=None, help="Optional LLM provider: ollama, openai, gemini, groq, deepseek, openrouter")
    parser.add_argument("--model", default=None, help="Optional model name override")
    parser.add_argument("--api-key", default=None, help="Optional API key (or set DARJA_API_KEY / OPENAI_API_KEY)")
    parser.add_argument("--base-url", default=None, help="Optional custom OpenAI-compatible base URL")
    parser.add_argument("--dzirieval-limit", type=int, default=20, help="Stratified DziriEval questions count (when --provider is set)")
    parser.add_argument("--out", type=Path, default=None, help="Optional output JSON report path")
    parser.add_argument("--json", action="store_true", help="Print JSON output to stdout")
    args = parser.parse_args()

    report = run_full_benchmark(
        provider=args.provider,
        model=args.model,
        api_key=args.api_key,
        base_url=args.base_url,
        dzirieval_limit=args.dzirieval_limit,
    )

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_human_report(report)
        if args.out:
            print(f"\n[SAVED] Benchmark report written to: {args.out}")


if __name__ == "__main__":
    main()
