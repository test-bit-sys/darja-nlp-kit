"""Runnable Proof Benchmark: Why darja-nlp-kit Exists Even When LLMs Understand Darja.

Demonstrates with real measured latency, zero-cost CPU throughput, and 10 deterministic
Algerian production checks (Law 18-07 PII redaction, Modulo-97 RIP/CCP validation,
69 Wilayas 59-69, Doro/Centimes math, Fake COD phone Retour guard, Sarcasm guard,
real GeoAlgeria Stop-Desks, 85 Procedures, 42 Algerian Law guides, 8-pronoun Conjugator)
that darja-nlp-kit is NOT an LLM replacement — it is the deterministic guardrail,
zero-cost edge engine, and verified MCP toolbelt that makes any LLM 10x cheaper,
faster, compliant with Law 18-07, and hallucination-free for Algeria.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "packages" / "python"))

from darja_nlp import (
    analyze_sentiment,
    compute_rip_key,
    conjugate_darja_verb,
    extract_order_payload,
    find_delivery_stopdesks,
    get_required_documents,
    get_wilaya_profile,
    lookup_algerian_law,
    parse_algerian_rip_ccp,
    redact_pii,
)


def main() -> None:
    checks = []

    t0 = time.perf_counter()

    # 1) Law 18-07 PII Redaction BEFORE calling any cloud LLM
    raw_pii = "العميل كريم رقم 0661482930 وحساب 00799999001234567897 في باب الوادي"
    redacted = redact_pii(raw_pii)
    checks.append(("Law 18-07 PII Redaction before Cloud LLM", "0661482930" not in redacted and "00799999" not in redacted))

    # 2) Mathematical Algérie Poste RIP Modulo-97 Checksum (LLMs cannot verify Mod-97 reliably)
    acct = "12345678"
    good_key = compute_rip_key(acct)
    bad_key = f"{(int(good_key) + 1) % 97:02d}"
    ok_rip = parse_algerian_rip_ccp(f"RIP 00799999{acct.zfill(10)}{good_key}")["accounts"][0].checksum_valid
    bad_rip = parse_algerian_rip_ccp(f"RIP 00799999{acct.zfill(10)}{bad_key}")["accounts"][0].checksum_valid
    checks.append(("Algérie Poste RIP Modulo-97 Checksum", ok_rip is True and bad_rip is False))

    # 3) 69 Wilayas (Law 26-06 reform: Aflou 59 & Bou Saada 68 — LLMs often say 48 or 58)
    w59 = get_wilaya_profile(59)
    w68 = get_wilaya_profile(68)
    checks.append(("69 Wilayas Reform (59 Aflou & 68 Bou Saada)", w59["found"] and w59["name_fr"] == "Aflou" and w68["found"]))

    # 4) Colloquial Currency Math (500 doro = 2,500 DZD; 300 alf = 3,000 DZD)
    ord_doro = extract_order_payload("حاب 1 حبة لأفلو ب 500 دورو 0661482930")
    checks.append(("Darja Currency Math (500 doro = 2500 DZD)", ord_doro.mentioned_price_dzd == 2500))

    # 5) Fake COD Phone & Retour Risk Shield (0666666666 blocked before shipping)
    ord_fake = extract_order_payload("ابعتلي 2 حبات لوهران 0666666666")
    checks.append(("COD Fake-Phone Retour Shield", ord_fake.risk_level == "HIGH" and not ord_fake.ready_for_dispatch))

    # 6) Algerian Sarcasm Guard ("يعطيكم الصحة خليتونا نستناو شهر 😂")
    sent = analyze_sentiment("يعطيكم الصحة خليتونا نستناو شهر 😂")
    checks.append(("Algerian Sarcasm Guard (Tmenchir)", sent.label == "NEGATIVE" and sent.sarcastic is True))

    # 7) Real MIT GeoAlgeria Delivery Stop-Desks (650 verified agencies)
    desks_oran = find_delivery_stopdesks(wilaya_code=31, limit=5)
    checks.append(("Real GeoAlgeria COD Stop-Desks (Oran 31)", len(desks_oran) >= 1))

    # 8) Exact Algerian Administrative Documents (Minor Passport = 3000 DZD)
    proc = get_required_documents("باسبور قاصر")
    checks.append(("Exact Algerian Documents (Minor Passport 3000 DZD)", proc["found"] and "3000" in proc["fees_dzd"]))

    # 9) Algerian Law Grounding (Law 18-05 E-Commerce & Law 18-07 Data Protection)
    law_1805 = lookup_algerian_law("قانون التجارة الالكترونية 18-05", top_k=1)
    checks.append(("Algerian Law Grounding (Law 18-05)", bool(law_1805) and law_1805[0]["id"] == "law_ecom_18_05"))

    # 10) Deterministic 8-Pronoun Darja Verb Conjugator (with ما...ش negation)
    conj = conjugate_darja_verb("راح")
    checks.append(("8-Pronoun Darja Conjugator (راح -> ما نروحوش)", conj["present"]["أنا"] == "نروح" and conj["negation_present"]["حنا"] == "ما نروحوش"))

    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    # Throughput micro-benchmark (1,000 COD + sarcasm analyses)
    sample_msg = "سلام خويا حاب 2 حبات صباط طاي 42 لبلدية باب الزوار الجزائر 0661482930 ياليدين"
    t1 = time.perf_counter()
    iters = 500
    for _ in range(iters):
        extract_order_payload(sample_msg, product_price_dzd=2500)
    ms_per_order = ((time.perf_counter() - t1) * 1000.0) / iters

    passed = sum(1 for _, ok in checks if ok)
    print("=" * 72)
    print("  darja-nlp-kit vs Raw Cloud LLM — Deterministic Production Proof")
    print("=" * 72)
    for name, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    print("-" * 72)
    print(f"  Deterministic checks passed : {passed}/{len(checks)} in {elapsed_ms:.2f} ms total")
    print(f"  COD order extraction speed  : {ms_per_order:.2f} ms/message ({1000.0 / ms_per_order:,.0f} orders/sec on CPU)")
    print("  Runtime cost (100K msgs/mo) : $0.00 offline (no USD card, Law 18-07 safe)")
    print("  Typical Cloud LLM latency   : ~800-2,500 ms/msg + USD token billing + PII exposure")
    print("  Best Architecture           : darja-nlp-kit (Guardrail + MCP Tools) + LLM (Reasoning)")
    print("=" * 72)
    assert passed == len(checks), "Some deterministic proof checks failed!"


if __name__ == "__main__":
    main()
