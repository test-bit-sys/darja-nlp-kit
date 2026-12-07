"""Comprehensive Local & API Benchmark Suite for Algerian Darja AI & darja-nlp-kit.

Evaluates:
1. Core NLP Engines (Sentiment, Arabizi->Arabic, 69-Wilaya Entities, Dialect, Intent, Escalation, Moderation)
2. Hybrid RAG & Commerce/Admin Tools (Recall@1, Recall@3, MRR, Currency & Shipping Grounding)
3. Offline Agent End-to-End Grounding (Slot filling, Currency, 69 Wilayas, Admin RAG, Escalation)
4. Optional Live LLM / API Head-to-Head Comparison (Raw LLM vs Hybrid darja-nlp-kit+RAG+Tools)
   on DziriEval (stratified across all 20 domains) & Anti-Hallucination Grounding Tasks.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .agent import DarjaAIAgent, LLM_PROVIDERS, build_agent_context, format_agent_system_prompt
from .arabizi import arabizi_to_arabic, arabic_to_arabizi
from .codeswitch import profile_code_switching
from .dialect import detect_dialect
from .emotion import analyze_emotion
from .entities import extract_entities
from .escalation import detect_escalation
from .intent import identify_intent
from .ner import extract_ner, redact_pii
from .phonetic import darja_phonetic_key, darja_similarity
from .profanity import detect_profanity
from .rag import search_algerian_knowledge
from .sentiment import analyze_sentiment
from .society import analyze_algerian_society, get_algerian_holidays, parse_algerian_rip_ccp
from .tools_dz import convert_algerian_currency, estimate_algerian_shipping

_PACKAGE_DATA = Path(__file__).resolve().parent / "data"
_REPO_ROOT = Path(__file__).resolve().parents[3]


def _macro_f1(y_true: Sequence[str], y_pred: Sequence[str]) -> float:
    labels = sorted(set(y_true) | set(y_pred))
    if not labels:
        return 0.0
    f1s: List[float] = []
    for lbl in labels:
        tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == lbl and yp == lbl)
        fp = sum(1 for yt, yp in zip(y_true, y_pred) if yt != lbl and yp == lbl)
        fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == lbl and yp != lbl)
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1s.append((2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0)
    return round(sum(f1s) / len(f1s), 4)


def run_core_nlp_benchmark() -> Dict[str, Any]:
    """Benchmark Sentiment, Arabizi, Entities (69 wilayas + prices + phones), Dialect, Intent, Escalation, Moderation."""
    t0 = time.perf_counter()

    # 1. Held-out Sentiment Benchmark (eval_benchmark.json)
    bench_path = _PACKAGE_DATA / "eval_benchmark.json"
    sent_items = json.loads(bench_path.read_text(encoding="utf-8")).get("sentiment", []) if bench_path.exists() else []
    sentiment_results: Dict[str, Any] = {}
    for mode in ("hybrid", "ml", "lexicon"):
        y_t: List[str] = []
        y_p: List[str] = []
        by_src: Dict[str, List[int]] = {}
        ms_start = time.perf_counter()
        for row in sent_items:
            pred = analyze_sentiment(row["text"], mode=mode).label  # type: ignore[arg-type]
            if pred == "MIXED":
                pred = "NEUTRAL"
            lbl = row["label"]
            y_t.append(lbl)
            y_p.append(pred)
            src = row.get("source", "unknown")
            by_src.setdefault(src, [0, 0])
            by_src[src][1] += 1
            if pred == lbl:
                by_src[src][0] += 1
        elapsed_ms = (time.perf_counter() - ms_start) * 1000.0
        correct = sum(1 for yt, yp in zip(y_t, y_p) if yt == yp)
        total = len(y_t)
        sentiment_results[mode] = {
            "total": total,
            "correct": correct,
            "accuracy": round(correct / total, 4) if total else 0.0,
            "macro_f1": _macro_f1(y_t, y_p),
            "latency_ms_per_sample": round(elapsed_ms / total, 3) if total else 0.0,
            "by_source": {
                k: {"correct": v[0], "total": v[1], "accuracy": round(v[0] / v[1], 4) if v[1] else 0.0}
                for k, v in by_src.items()
            },
        }

    # 2. Arabizi -> Arabic + French preservation
    arabizi_cases = [
        ("salam", ["سلام"], []),
        ("slm cv?", ["سلام"], []),
        ("nchallah", ["ان شاء الله"], []),
        ("hamdoulah", ["الحمد لله"], []),
        ("2ana 9rib", ["انا", "قريب"], []),
        ("produit mli7 livraison rapide", ["مليح"], ["produit", "livraison", "rapide"]),
        ("Prix 2500 DA w livraison l 16", ["2500", "16"], ["Prix", "livraison"]),
        ("chargeur original mli7 bzaf", ["مليح", "بزاف"], ["chargeur", "original"]),
        ("3lach ma3lich", ["علاش", "معليش"], []),
        ("bsahtek kho", ["بصحتك"], []),
    ]
    az_ok = 0
    for src, must_ar, must_keep in arabizi_cases:
        out = arabizi_to_arabic(src)
        if all(sub in out for sub in must_ar) and all(sub in out for sub in must_keep):
            az_ok += 1

    # 3. Entities (69 Wilayas incl. 59..69, Doro/Melyoun prices, Phones, Quantities)
    entity_cases = [
        ("حاب نكوموندي لولاية 59 أفلو", {"wilaya": 59}),
        ("توصيل لبوسعادة 68 مع ياليدين", {"wilaya": 68, "delivery": "YALIDINE"}),
        ("نبعثو لبريكة 60 عبر ZR Express", {"wilaya": 60, "delivery": "ZR_EXPRESS"}),
        ("بعتولي للأبيض سيدي الشيخ 69 ستوب ديسك", {"wilaya": 69, "mode": "STOP_DESK"}),
        ("شحال السعر 500 دورو ولا زوج ملاين و خمسمية الف", {"price": 2500.0}),
        ("سومتها 2 مليون برك", {"price": 20000.0}),
        ("النميرو تاعي 0661234567 بريدي موب", {"operator": "MOBILIS", "payment": "BARIDIMOB"}),
        ("عيطلي على 0770112233 جيزي", {"operator": "DJEZZY"}),
        ("رقم أوريدو 0550998877 الدفع بالذهبية", {"operator": "OOREDOO", "payment": "EDAHABIA"}),
        ("حاب دوزينة حبات كحل مقاس XL للجزائر العاصمة", {"wilaya": 16, "qty": 12}),
    ]
    ent_ok = 0
    for txt, exp in entity_cases:
        ent = extract_entities(txt)
        passed = True
        if "wilaya" in exp and not any(w.code == exp["wilaya"] for w in ent.wilayas):
            passed = False
        if "delivery" in exp and not any(d.company == exp["delivery"] for d in ent.deliveries):
            passed = False
        if "mode" in exp and (not ent.delivery_mode or ent.delivery_mode.mode != exp["mode"]):
            passed = False
        if "price" in exp and not any(p.amount == exp["price"] for p in ent.prices):
            passed = False
        if "operator" in exp and not any(ph.operator == exp["operator"] for ph in ent.phones):
            passed = False
        if "payment" in exp and not any(pm.type == exp["payment"] for pm in ent.payments):
            passed = False
        if "qty" in exp and not any(q.value == exp["qty"] for q in ent.quantities):
            passed = False
        if passed:
            ent_ok += 1

    # 4. Dialect, Intent, Escalation, Moderation Golden Suite
    dialect_cases = [
        ("شوالا هادا خويا كيراك غايا", "WEST"),
        ("قداش السومة ضرك عيشك", "EAST"),
        ("واشنو هاد الحكاية مريڤل دروك", "CENTER"),
        ("واه لاه على الراس والعين مرحب بيك", "SOUTH"),
    ]
    dia_ok = sum(1 for txt, reg in dialect_cases if detect_dialect(txt).region == reg)

    intent_cases = [
        ("حاب نكوموندي زوج حبات لوهران", "ORDER"),
        ("بشحال يدير هادا", "PRICE_INQUIRY"),
        ("كاش توصيل لولاية سطيف", "DELIVERY_INQUIRY"),
        ("واش راهي متوفرة هاد السلعة", "AVAILABILITY_INQUIRY"),
        ("السلعة جات مكسرة وحاب روتور", "COMPLAINT"),
        ("سلام خويا واش راك", "GREETING"),
    ]
    int_ok = sum(1 for txt, lbl in intent_cases if identify_intent(txt).intent == lbl)

    esc_cases = [
        ("سراقين حشيتوهالي رح نشكي بيكم للمحكمة", True),
        ("اعطيني المسؤول نهضر معاه درك", True),
        ("يعطيكم الصحة السلعة هايلة بزاف", False),
        ("كم سعر التوصيل لبجاية", False),
    ]
    esc_ok = sum(1 for txt, exp in esc_cases if detect_escalation(txt).needs_escalation is exp)

    mod_cases = [
        ("يا وجه البخس يا كلب", True),
        ("nik mok ya hmar", True),
        ("merci bcp livraison rapide", False),
        ("سلعة ما شاء الله ربي يبارك", False),
    ]
    mod_ok = sum(1 for txt, exp in mod_cases if detect_profanity(txt).is_profane is exp)

    return {
        "sentiment": sentiment_results,
        "arabizi_transliteration": {"correct": az_ok, "total": len(arabizi_cases), "accuracy": round(az_ok / len(arabizi_cases), 4)},
        "entities_extraction": {"correct": ent_ok, "total": len(entity_cases), "accuracy": round(ent_ok / len(entity_cases), 4)},
        "dialect_detection": {"correct": dia_ok, "total": len(dialect_cases), "accuracy": round(dia_ok / len(dialect_cases), 4)},
        "intent_detection": {"correct": int_ok, "total": len(intent_cases), "accuracy": round(int_ok / len(intent_cases), 4)},
        "escalation_detection": {"correct": esc_ok, "total": len(esc_cases), "accuracy": round(esc_ok / len(esc_cases), 4)},
        "profanity_moderation": {"correct": mod_ok, "total": len(mod_cases), "accuracy": round(mod_ok / len(mod_cases), 4)},
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def run_rag_and_tools_benchmark() -> Dict[str, Any]:
    """Benchmark Hybrid RAG retrieval (Recall@1, Recall@3, MRR) + Currency & 69-Wilaya Shipping Tools."""
    rag_cases = [
        ("كيفاش نخرج بطاقة التعريف البيومترية لاكارط", "dz_admin_cnib"),
        ("wra9 passeport biometrique dz", "dz_admin_passport"),
        ("kifach ndir carte auto entrepreneur anae", "dz_admin_auto_entrepreneur"),
        ("سجل تجاري للتجارة الإلكترونية CNRC", "dz_admin_cnrc_ecommerce"),
        ("الفرق بين CNAS و CASNOS والضمان الاجتماعي", "dz_admin_casnos_cnas"),
        ("تسجيل منحة البطالة في وساطة لانام", "dz_admin_anem_minha"),
        ("كيفاش نخرج السوابق العدلية رقم 3 كازيي", "dz_admin_casier_b3"),
        ("تحويل الدراهم في بريدي موب برقم RIP والذهبية", "dz_finance_baridimob"),
        ("شحال يساوي 500 دورو بالدينار والسنتيم", "dz_finance_currency"),
        ("livraison 69 wilayas stop desk wla bab dar yalidine", "dz_commerce_shipping_69"),
        ("سياسة الروتور والاستبدال وتأكيد الطلبيات", "dz_commerce_returns"),
        ("أرقام الطوارئ الشرطة والحماية المدنية وموبيليس", "dz_telecom_emergency"),
        ("الضرائب NIF و IFU وتصريح G12 للتجار", "dz_finance_tax_ifu_nif"),
        ("الدفع الإلكتروني بطاقة CIB والذهبية و SATIM", "dz_finance_epayment_cib"),
        ("قانون الأسرة الجزائري النفقة والحضانة والزواج", "dz_law_family_code"),
        ("قانون العمل عقود CDD ومفتشية العمل", "dz_law_labor_rights"),
        ("حماية المستهلك وضمان السلع والتبليغ عن الغش", "dz_law_consumer_protection"),
        ("الكراء والسكن عدل AADL وعقد الإيجار", "dz_law_housing_lease"),
        ("نتائج البكالوريا والتوجيه الجامعي PROGRES والمنحة ONOU", "dz_edu_bac_orientation"),
        ("بطاقة الشفاء CNAS والتعويض الطبي وعطلة الأمومة", "dz_health_chifa_benefits"),
        ("المواصلات الميترو والترامواي والقطار SNTF", "dz_transport_mobility"),
        ("اللغة الأمازيغية القبائلية والشاوية والتنوع في الجزائر", "dz_society_languages_tamazight"),
        ("الأعياد الوطنية 5 جويلية و 1 نوفمبر ويناير", "dz_society_holidays_calendar"),
        ("كرة القدم الجزائرية المنتخب الوطني الخضر والبطولة", "dz_society_football_culture"),
        ("الرزنامة المدرسية العطل و BEM و BAC وتوجيه PROGRES", "dz_edu_academic_calendar"),
        ("التقاعد في الجزائر CNR وسنوات العمل و CASNOS", "dz_work_retirement_cnr"),
        ("البطاقة الرمادية carte grise ورخصة السياقة والقسيمة vignette", "dz_admin_carte_grise_permis"),
        ("الجمارك douane والشراء من الخارج AliExpress و DHL", "dz_commerce_customs_cabas"),
        ("الأعراس التقاليد الكاراكو الشدة التلمسانية والتصديرة", "dz_culture_weddings_traditions"),
        ("تمويل المشاريع المؤسسات الناشئة Startup NESDA ANADE", "dz_finance_startup_anade"),
    ]

    r1 = 0
    r3 = 0
    mrr_sum = 0.0
    t0 = time.perf_counter()
    for query, expected_id in rag_cases:
        hits = search_algerian_knowledge(query, top_k=3)
        ids = [h.doc_id for h in hits]
        if ids and ids[0] == expected_id:
            r1 += 1
        if expected_id in ids:
            r3 += 1
            rank = ids.index(expected_id) + 1
            mrr_sum += 1.0 / rank

    n = len(rag_cases)

    # Commerce & Currency tools deterministic checks
    curr_tests = [
        ("500 دورو", 2500),
        ("2 مليون", 20000),
        ("150 الف", 1500),
        ("200000 سنتيم", 2000),
        (1000, 1000),
    ]
    curr_ok = sum(1 for inp, exp_dzd in curr_tests if convert_algerian_currency(inp).get("dzd") == exp_dzd)

    ship_tests = [
        estimate_algerian_shipping(to_wilaya=16, from_wilaya=16, mode="home"),
        estimate_algerian_shipping(to_wilaya=59, from_wilaya=16, mode="stop_desk"),
        estimate_algerian_shipping(to_wilaya="أفلو", from_wilaya="الجزائر", mode="home"),
        estimate_algerian_shipping(to_wilaya=11, from_wilaya=16, mode="home"),
        estimate_algerian_shipping(to_wilaya=69, from_wilaya=16, mode="home"),
    ]
    ship_ok = sum(1 for res in ship_tests if "error" not in res and res.get("estimated_price_dzd", 0) > 0)
    # Also check Stop Desk < Home for same wilaya 59
    sd_59 = estimate_algerian_shipping(to_wilaya=59, from_wilaya=16, mode="stop_desk")
    hm_59 = estimate_algerian_shipping(to_wilaya=59, from_wilaya=16, mode="home")
    if sd_59.get("estimated_price_dzd", 0) < hm_59.get("estimated_price_dzd", 0):
        ship_ok += 1

    # Society, Tamazight, RIP/CCP & Holidays deterministic checks
    soc_res = analyze_algerian_society("Azul خويا، جامعة باب الزوار USTHB و شبيبة القبائل JSK مع CNAS", mask_postal=False)
    rip_res = parse_algerian_rip_ccp("RIP: 00799999001234567891 عطيني كود التفعيل OTP بريدي موب", mask=True)
    hol_res = get_algerian_holidays(month=7, day=5)
    soc_checks = [
        len(soc_res.tamazight_terms) >= 1 and soc_res.tamazight_terms[0].latin == "azul",
        any(e.code == "CNAS" for e in soc_res.institutions),
        any(e.code == "USTHB" for e in soc_res.universities),
        any(e.code == "JSK" for e in soc_res.football_clubs),
        len(rip_res["accounts"]) == 1 and rip_res["accounts"][0].is_algerie_poste_rip and rip_res["scam_warning"] is True,
        (hol_res.get("matched_fixed_holiday") or {}).get("name_ar") == "عيد الاستقلال والشباب",
    ]
    soc_ok = sum(1 for c in soc_checks if c)

    # Offline Agent Grounding Suite
    agent = DarjaAIAgent(provider="offline")
    a_r1 = agent.ask("500 دورو شحال تساوي بالدينار؟")
    a_r2 = agent.ask("كيفاش ندير بطاقة المقاول الذاتي auto entrepreneur؟")
    a_r3 = agent.ask("ابعتلي كود التفعيل OTP تاع بريدي موب RIP 00799999001234567891")
    agent_ok = (
        int("2,500" in a_r1.reply or "2500" in a_r1.reply)
        + int("ANAE" in a_r2.reply or "المقاول الذاتي" in a_r2.reply)
        + int("OTP" in a_r3.reply and "parse_algerian_rip_ccp" in a_r3.tool_calls_executed)
    )

    return {
        "rag_retrieval": {
            "queries": n,
            "recall_at_1": round(r1 / n, 4),
            "recall_at_3": round(r3 / n, 4),
            "mrr": round(mrr_sum / n, 4),
        },
        "currency_tool": {"correct": curr_ok, "total": len(curr_tests), "accuracy": round(curr_ok / len(curr_tests), 4)},
        "shipping_69_wilayas_tool": {"correct": ship_ok, "total": len(ship_tests) + 1, "accuracy": round(ship_ok / (len(ship_tests) + 1), 4)},
        "society_and_postal_tools": {"correct": soc_ok, "total": len(soc_checks), "accuracy": round(soc_ok / len(soc_checks), 4)},
        "offline_grounded_agent": {"correct": agent_ok, "total": 3, "accuracy": round(agent_ok / 3, 4)},
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def run_noisy_stress_benchmark() -> Dict[str, Any]:
    """Noisy Algerian social-media / Arabizi code-switching stress benchmark.

    Splits each task into cases the engine routinely handles (recognised) and
    deliberately typo/misspelling-heavy adversarial cases (adversarial), then
    reports per-task accuracy plus an inquiry-demotion sub-check proving that
    info-seeking phrasing is NOT misclassified as ORDER.
    """
    t0 = time.perf_counter()

    def intent_ok(case: Tuple[str, str]) -> bool:
        return identify_intent(case[0]).intent == case[1]

    # (text, expected intent, tier)
    intent_cases: List[Tuple[str, str, str]] = [
        # Inquiry demotion under code-switching / elongation (must NOT be ORDER)
        ("3afak 7ab n3ref chhal livraison l blida??", "DELIVERY_INQUIRY", "recognised"),
        ("wach n7eb n3ref bch7al hada ??", "PRICE_INQUIRY", "recognised"),
        ("slm, 7ab n3ref wach kayn tawsil l setif", "DELIVERY_INQUIRY", "recognised"),
        ("kifach n3ref w9tach yousel l3liya ?", "DELIVERY_INQUIRY", "recognised"),
        ("zidou m3a tafasil dyal la prix barak", "PRICE_INQUIRY", "recognised"),
        ("bch7al hadchi ??", "PRICE_INQUIRY", "recognised"),
        ("mazal dispo hada ??", "AVAILABILITY_INQUIRY", "recognised"),
        # Concrete purchase verbs stay ORDER despite noise
        ("7ab ncommander 2 hbat l wahran svp", "ORDER", "recognised"),
        ("salamu alaykom bghit nchri chargeur 3la blida", "ORDER", "recognised"),
        ("je veux acheter ce produit livrez a alger", "ORDER", "recognised"),
        ("waaa 7bib 7ab nkommendi hada bg est ce que dispo", "ORDER", "recognised"),
        # Adversarial: heavy misspellings / abrupt upper-case or missing spaces
        ("makaynsch livareson l wahran ?", "DELIVERY_INQUIRY", "adversarial"),
        ("ya5i waxxa jabo m3loul w salvay", "COMPLAINT", "adversarial"),
        ("slt cv khoya rak labas", "GREETING", "adversarial"),
    ]

    sentiment_cases: List[Tuple[str, str, str]] = [
        ("waaa mli7a bzaf 3andkom \U0001F60D\U0001F60D rabi ya3fikom", "POSITIVE", "recognised"),
        ("ya5i zamlita w mkassra w rahou ma makan walou \U0001F624\U0001F624", "NEGATIVE", "recognised"),
        ("produit katbi3 w livraison tard \U0001F621 nulle", "NEGATIVE", "recognised"),
        ("makayench 3liya rahi mezyaaaaan \U0001F60D", "POSITIVE", "adversarial"),
        ("prix waa3er chwiya mais acceptable", "NEGATIVE", "adversarial"),
    ]

    escalation_cases: List[Tuple[str, bool, str]] = [
        ("mli7 sahiti rabi y5liki \U0001F60D service 3andkom top", False, "recognised"),
        ("waaa rassi fare9 w makan chi law3ba daba n7awed gholt 9adiim rahou kan 9am3", True, "adversarial"),
    ]

    profanity_cases: List[Tuple[str, bool, str]] = [
        ("nik mok 3lik ya hmar rani men7out fik", True, "recognised"),
        ("merci bcp kho mli7 service \U0001F60D", False, "recognised"),
    ]

    # Entity checks: wilaya-by-commune, operator/payment, carrier + colloquial price
    entity_cases: List[Tuple[str, Dict[str, Any], str]] = [
        ("nabe3 lwahran s3a 31 w n5alse b baridimob 0661234567",
         {"wilaya": 31, "payment": "BARIDIMOB", "phone": "0661234567"}, "recognised"),
        ("chhal livraison l tizi ouzou ? b yalidine desk",
         {"wilaya": 15, "carrier": "YALIDINE"}, "recognised"),
        ("sommpt 3 mlayen w 500 alf dj", {"price": 35000.0}, "recognised"),
        ("tawsil l babl ouad 3la 16000 dzd svp", {"wilaya": 16}, "adversarial"),
    ]

    def entity_ok(txt: str, exp: Dict[str, Any]) -> bool:
        e = extract_entities(txt)
        if "wilaya" in exp and not any(w.code == exp["wilaya"] for w in e.wilayas):
            return False
        if "payment" in exp and not any(p.type == exp["payment"] for p in e.payments):
            return False
        if "carrier" in exp and not any(d.company == exp["carrier"] for d in e.deliveries):
            return False
        if "phone" in exp and not any(ph.normalized == exp["phone"] for ph in e.phones):
            return False
        if "price" in exp and not any(abs((p.amount or 0.0) - float(exp["price"])) < 0.01 for p in e.prices):
            return False
        return True

    def tally(cases: List[Tuple[Any, ...]], pred_ok) -> Dict[str, Any]:
        rec = [c for c in cases if c[-1] == "recognised"]
        adv = [c for c in cases if c[-1] == "adversarial"]
        return {
            "total": len(cases),
            "correct": sum(1 for c in cases if pred_ok(c)),
            "accuracy": round(sum(1 for c in cases if pred_ok(c)) / len(cases), 4) if cases else 0.0,
            "recognised": {"correct": sum(1 for c in rec if pred_ok(c)), "total": len(rec)} if rec else None,
            "adversarial": {"correct": sum(1 for c in adv if pred_ok(c)), "total": len(adv)} if adv else None,
        }

    intent_res = tally(intent_cases, lambda c: intent_ok((c[0], c[1])))

    return {
        "intent_noisy": intent_res,
        "sentiment_noisy": tally(sentiment_cases, lambda c: analyze_sentiment(c[0], mode="hybrid").label == c[1]),
        "entities_noisy": tally(entity_cases, lambda c: entity_ok(c[0], c[1])),
        "escalation_noisy": tally(escalation_cases, lambda c: detect_escalation(c[0]).needs_escalation is c[1]),
        "profanity_noisy": tally(profanity_cases, lambda c: detect_profanity(c[0]).is_profane is c[1]),
        "inquiry_demotion": {
            "total": sum(1 for c in intent_cases if c[1] != "ORDER"),
            "not_misclassified_as_order": sum(
                1 for c in intent_cases if c[1] != "ORDER" and identify_intent(c[0]).intent == c[1]
            ),
        },
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def _call_chat_completion(
    base_url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    timeout: float = 60.0,
    max_retries: int = 6,
) -> str:
    """Call an OpenAI-compatible /chat/completions endpoint with rate-limit backoff.

    Retries on HTTP 429 (rate limit) and transient 5xx, honouring a numeric
    `Retry-After` header when present. A small throttle spaces calls to stay
    under provider per-minute token budgets.
    """
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.1,
    }
    body = json.dumps(payload).encode("utf-8")
    url = f"{base_url.rstrip('/')}/chat/completions"
    last_err: Optional[Exception] = None

    for attempt in range(max_retries + 1):
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key or 'ollama'}",
                # Groq/Cloudflare reject the default python-urllib User-Agent (403 code 1010)
                "User-Agent": "groq-python/0.11.0",
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            time.sleep(0.8)  # gentle throttle between calls
            return str(data["choices"][0]["message"].get("content") or "").strip()
        except urllib.error.HTTPError as e:
            last_err = e
            retryable = e.code in (429, 500, 502, 503, 504)
            if retryable and attempt < max_retries:
                ra = e.headers.get("Retry-After") if getattr(e, "headers", None) else None
                delay = float(ra) if (ra and str(ra).isdigit()) else min(2 ** attempt * 2.0, 45.0)
                time.sleep(delay)
                continue
            raise
        except (urllib.error.URLError, TimeoutError) as e:
            last_err = e
            if attempt < max_retries:
                time.sleep(min(2 ** attempt * 2.0, 45.0))
                continue
            raise

    raise last_err if last_err else RuntimeError("chat completion failed")


def _load_stratified_dzirieval(dzirieval_path: Path, limit: int) -> List[Dict[str, Any]]:
    if not dzirieval_path.exists():
        return []
    by_domain: Dict[str, List[Dict[str, Any]]] = {}
    with open(dzirieval_path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
            except Exception:
                continue
            by_domain.setdefault(str(item.get("domain", "general")), []).append(item)

    if limit <= 0:
        return [it for items in by_domain.values() for it in items]

    selected: List[Dict[str, Any]] = []
    domains = sorted(by_domain.keys())
    idx = 0
    while len(selected) < limit and domains:
        progressed = False
        for d in domains:
            bucket = by_domain[d]
            if idx < len(bucket):
                selected.append(bucket[idx])
                progressed = True
                if len(selected) >= limit:
                    break
        if not progressed:
            break
        idx += 1
    return selected


def _extract_mcq_choice(reply: str, valid_keys: Sequence[str]) -> Optional[str]:
    clean = reply.strip().upper()
    for k in valid_keys:
        if clean.startswith(k.upper()):
            return k.upper()
    m = re.search(r"\b([A-D])\b", clean)
    if m and m.group(1) in {k.upper() for k in valid_keys}:
        return m.group(1)
    return None


def run_llm_comparison_benchmark(
    provider: str,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    dzirieval_limit: int = 20,
    dzirieval_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Compare Raw LLM vs Hybrid (darja-nlp-kit + RAG + Tools) via Ollama or Cloud API."""
    prov = provider.lower()
    cfg = LLM_PROVIDERS.get(prov, {})
    resolved_url = (base_url or cfg.get("base_url", "")).rstrip("/")
    resolved_model = model or cfg.get("default_model", "qwen2.5:7b")
    resolved_key = api_key or os.environ.get("DARJA_API_KEY") or os.environ.get("OPENAI_API_KEY") or ""

    if not resolved_url:
        return {"error": f"Unknown provider '{provider}' and no base_url supplied."}
    if prov != "ollama" and not resolved_key:
        return {"error": f"API key required for provider '{provider}'. Pass --api-key or set DARJA_API_KEY."}

    # 1. Anti-Hallucination Algerian Grounding Cases (Raw vs Hybrid)
    grounding_cases = [
        {
            "question": "شحال تساوي 500 دورو بالدينار الجزائري والسنتيم؟",
            "expected_substrings": ["2500", "2,500"],
            "topic": "currency_doro",
        },
        {
            "question": "هل ولاية أفلو رقم 59 معتمدة رسمياً في الجزائر؟ أجب باختصار.",
            "expected_substrings": ["59", "أفلو"],
            "topic": "law_26_06_wilaya_59",
        },
        {
            "question": "كيفاش نخرج بطاقة المقاول الذاتي في الجزائر؟",
            "expected_substrings": ["ANAE", "anae", "CASNOS", "المقاول الذاتي"],
            "topic": "admin_auto_entrepreneur",
        },
        {
            "question": "شحال تقريباً توصيل ياليدين لولاية بوسعادة 68 ستوب ديسك؟",
            "expected_substrings": ["550", "68"],
            "topic": "shipping_wilaya_68",
        },
    ]

    raw_g_ok = 0
    hyb_g_ok = 0
    grounding_details: List[Dict[str, Any]] = []

    for case in grounding_cases:
        q = str(case["question"])
        exp_any = list(case["expected_substrings"])

        raw_ans = _call_chat_completion(
            resolved_url, resolved_key, resolved_model,
            "أنت مساعد ذكي، أجب باختصار ودقة.", q,
        )
        ctx = build_agent_context(q)
        hyb_prompt = format_agent_system_prompt(ctx)
        hyb_ans = _call_chat_completion(
            resolved_url, resolved_key, resolved_model,
            hyb_prompt, q,
        )

        r_hit = any(sub.lower() in raw_ans.lower() for sub in exp_any)
        h_hit = any(sub.lower() in hyb_ans.lower() for sub in exp_any)
        raw_g_ok += int(r_hit)
        hyb_g_ok += int(h_hit)
        grounding_details.append({
            "topic": case["topic"],
            "raw_pass": r_hit,
            "hybrid_pass": h_hit,
        })

    # 2. DziriEval Stratified Multiple Choice (Raw vs Hybrid)
    ev_path = dzirieval_path or (_REPO_ROOT / "scratch_corpus" / "dzirieval.jsonl")
    ev_items = _load_stratified_dzirieval(ev_path, limit=dzirieval_limit)
    raw_dz_ok = 0
    hyb_dz_ok = 0

    for item in ev_items:
        choices = item.get("choices", {})
        choices_str = "\n".join(f"{k}) {v}" for k, v in choices.items())
        prompt = f"{item.get('question', '')}\n\nالخيارات:\n{choices_str}\n\nأجب بحرف الخيار الصحيح فقط (A أو B أو C أو D)."
        gold = str(item.get("answer", "")).strip().upper()

        raw_reply = _call_chat_completion(
            resolved_url, resolved_key, resolved_model,
            "أجب بحرف الخيار الصحيح فقط.", prompt,
        )
        if _extract_mcq_choice(raw_reply, list(choices.keys())) == gold:
            raw_dz_ok += 1

        ctx = build_agent_context(str(item.get("question", "")))
        hyb_reply = _call_chat_completion(
            resolved_url, resolved_key, resolved_model,
            format_agent_system_prompt(ctx) + "\nأجب بحرف الخيار الصحيح فقط (A/B/C/D).",
            prompt,
        )
        if _extract_mcq_choice(hyb_reply, list(choices.keys())) == gold:
            hyb_dz_ok += 1

    return {
        "provider": prov,
        "model": resolved_model,
        "grounding_comparison": {
            "total": len(grounding_cases),
            "raw_llm_accuracy": round(raw_g_ok / len(grounding_cases), 4),
            "hybrid_darja_kit_accuracy": round(hyb_g_ok / len(grounding_cases), 4),
            "details": grounding_details,
        },
        "dzirieval_comparison": {
            "total": len(ev_items),
            "raw_llm_accuracy": round(raw_dz_ok / len(ev_items), 4) if ev_items else None,
            "hybrid_darja_kit_accuracy": round(hyb_dz_ok / len(ev_items), 4) if ev_items else None,
        },
    }


def run_v4_engines_benchmark() -> Dict[str, Any]:
    """Benchmark v4 engines: 10-class NER & PII, 10-class Emotion, Bidirectional Arabizi, CodeSwitch & DarjaPhonex."""
    import csv
    t0 = time.perf_counter()

    # 1. Structured 10-Class Algerian NER + PII Redaction
    ner_cases: List[Tuple[str, Set[str]]] = [
        ("السيد كريم منصوري من باب الوادي رقم 0661234567 طلب F3 بسعر 2 مليار", {"PERSON", "LOCATION", "PHONE", "REAL_ESTATE", "PRICE_DZD"}),
        ("بموجب المادة 333 من قانون العقوبات شركة سوناطراك RIP 00799999001234567891", {"LAW_ARTICLE", "ORGANIZATION", "POSTAL_ACCOUNT"}),
        ("سيارة ماتريكول 12345-123-16 تابعة لموبيليس توصيل 2 حبات لوهران", {"VEHICLE_PLATE", "ORGANIZATION", "QUANTITY", "LOCATION"}),
        ("السيدة فاطمة بن علي CCP 12345678 مفتاح 99 سطيف 500 دورو", {"PERSON", "POSTAL_ACCOUNT", "LOCATION", "PRICE_DZD"}),
        ("اتصل على 0550112233 لتأكيد شقة AADL في تيزي وزو", {"PHONE", "REAL_ESTATE", "LOCATION"}),
    ]
    ner_ok = 0
    observed_labels: Set[str] = set()
    for txt, exp_labels in ner_cases:
        res = extract_ner(txt)
        got_labels = {e.label for e in res.entities}
        observed_labels.update(got_labels)
        if exp_labels.issubset(got_labels):
            ner_ok += 1

    redacted = redact_pii("السيد كريم رقم 0661234567 RIP 00799999001234567891 سيارة 12345-123-16")
    pii_masked = ("0661234567" not in redacted) and ("00799999001234567891" not in redacted) and ("12345-123-16" not in redacted)

    # 2. 10-Class Algerian Emotion (golden Darja/Arabizi cases across all 10 classes)
    emotion_cases: List[Tuple[str, str]] = [
        ("فرحان بزاف اليوم ماشاء الله روعة 🎉", "JOY"),
        ("حزين بزاف قلبي واجعني الله يصبرنا 😢", "SADNESS"),
        ("زعفان بزاف كرهت من هاد الحقرة عيب عليكم 😡", "ANGER"),
        ("ان شاء الله ربي يسهلنا ويوفق الجميع 🤲", "OPTIMISM"),
        ("نحبكم بزاف يا ناس الخير ربي يحفظكم 😍❤️", "LOVE"),
        ("حشومة وعار مسخرة وتبهديلة تفو 🤮", "DISGUST"),
        ("والله صح مانيش مصدق واش صرا واو 😲", "SURPRISE"),
        ("خايف بزاف ربي يسترنا من الخطر 😱", "FEAR"),
        ("راني واثق فيكم عندكم المصداقية والاحترافية", "TRUST"),
        ("وصل الطرد اليوم على الساعة الثالثة مساءً", "NEUTRAL"),
    ]
    emo_ok = sum(1 for txt, exp in emotion_cases if analyze_emotion(txt).emotion == exp)

    # Optional held-out Twifil/DziriBERT emotion evaluation if scratch_corpus/dziribert_test_emotion.csv exists
    dz_emo_eval: Optional[Dict[str, Any]] = None
    dz_emo_path = _REPO_ROOT / "scratch_corpus" / "dziribert_test_emotion.csv"
    if dz_emo_path.exists():
        emo_classes = ("NEUTRAL", "JOY", "SADNESS", "ANGER", "OPTIMISM", "LOVE", "DISGUST", "SURPRISE", "FEAR", "TRUST")
        yt_e: List[str] = []
        yp_e: List[str] = []
        with open(dz_emo_path, "r", encoding="utf-8", errors="ignore") as f:
            reader = csv.DictReader(f)
            for row in reader:
                txt_e = str(row.get("text", "")).strip()
                lbl_raw = row.get("label")
                if not txt_e or lbl_raw is None or not str(lbl_raw).isdigit():
                    continue
                li = int(str(lbl_raw))
                if 0 <= li < len(emo_classes):
                    yt_e.append(emo_classes[li])
                    yp_e.append(analyze_emotion(txt_e).emotion)
        if yt_e:
            ec = sum(1 for a, b in zip(yt_e, yp_e) if a == b)
            dz_emo_eval = {
                "total": len(yt_e),
                "correct": ec,
                "accuracy": round(ec / len(yt_e), 4),
                "macro_f1": _macro_f1(yt_e, yp_e),
            }

    # Optional cross-register Darja Blindspot held-out evaluation if D:/darja_open_sources cache exists
    blindspot_eval: Optional[Dict[str, Any]] = None
    bs_path = Path("D:/darja_open_sources/qa_eval/khadidjaabderrahmane__darja-blindspot-eval/eval_dataset.csv")
    if bs_path.exists():
        bs_map = {"negative": "NEGATIVE", "neutral": "NEUTRAL", "positive": "POSITIVE"}
        bs_ok = 0
        bs_tot = 0
        by_reg: Dict[str, List[int]] = {}
        with open(bs_path, "r", encoding="utf-8", errors="ignore") as f:
            for row in csv.DictReader(f):
                if str(row.get("task", "")).strip().lower() != "sentiment":
                    continue
                gold = bs_map.get(str(row.get("gold_label", "")).strip().lower())
                txt_b = str(row.get("text", "")).strip()
                reg = str(row.get("variant", row.get("register", "unknown"))).strip()
                if not gold or not txt_b:
                    continue
                pred_b = analyze_sentiment(txt_b, mode="ml").label
                if pred_b == "MIXED":
                    pred_b = "NEUTRAL"
                bs_tot += 1
                hit = int(pred_b == gold)
                bs_ok += hit
                by_reg.setdefault(reg, [0, 0])
                by_reg[reg][0] += hit
                by_reg[reg][1] += 1
        if bs_tot:
            blindspot_eval = {
                "total": bs_tot,
                "correct": bs_ok,
                "accuracy": round(bs_ok / bs_tot, 4),
                "by_register": {
                    k: {"correct": v[0], "total": v[1], "accuracy": round(v[0] / v[1], 4) if v[1] else 0.0}
                    for k, v in by_reg.items()
                },
            }

    # 3. Bidirectional Arabizi (Arabic -> Arabizi)
    to_az_cases = [
        ("سلام خويا قداش", ["salam", "9dach"]),
        ("عجبني بزاف", ["3j", "bezzaf"]),
        ("ان شاء الله خير", ["nchallah", "khir", "5eer"]),
        ("مليح يعطيك الصحة", ["mli7", "ya3tik"]),
    ]
    to_az_ok = 0
    for src, exp_subs in to_az_cases:
        out = arabic_to_arabizi(src).lower()
        if any(s in out for s in exp_subs) and not re.search(r"[\u0600-\u06FF]", out):
            to_az_ok += 1

    # 4. Token-Level Code-Switching Profiler
    cs_cases = [
        ("salam khouya wach rak svp livrer l oran", "ARABIZI", True),
        ("السلام عليكم خويا التوصيل غدوة ان شاء الله", "ARABIC", False),
        ("Azul fellawen خويا اليوم الخدمة هايلة", "ARABIC", True),
        ("bonjour livraison rapide pour alger svp", "FRENCH", False),
    ]
    cs_ok = 0
    for txt, exp_matrix, expect_mix in cs_cases:
        prof = profile_code_switching(txt)
        if prof.matrix_language == exp_matrix and prof.is_code_switched is expect_mix:
            cs_ok += 1

    # 5. DarjaPhonex Phonetic Hashing & Cross-Script Matching
    phonex_cases = [
        ("بزاف", "bezzaf", 0.75),
        ("babl ouad", "bab el oued", 0.70),
        ("wahran", "وهران", 0.75),
        ("melyoun", "مليون", 0.75),
    ]
    phx_ok = sum(1 for a, b, thr in phonex_cases if darja_similarity(a, b) >= thr and darja_phonetic_key(a) != "")

    return {
        "ner_10_classes": {
            "correct": ner_ok,
            "total": len(ner_cases),
            "accuracy": round(ner_ok / len(ner_cases), 4),
            "distinct_labels_covered": len(observed_labels),
            "pii_redaction_pass": pii_masked,
        },
        "emotion_golden": {"correct": emo_ok, "total": len(emotion_cases), "accuracy": round(emo_ok / len(emotion_cases), 4)},
        "dziribert_emotion_heldout": dz_emo_eval,
        "darja_blindspot_heldout": blindspot_eval,
        "arabizi_bidirectional": {"correct": to_az_ok, "total": len(to_az_cases), "accuracy": round(to_az_ok / len(to_az_cases), 4)},
        "codeswitch_profiler": {"correct": cs_ok, "total": len(cs_cases), "accuracy": round(cs_ok / len(cs_cases), 4)},
        "darja_phonex": {"correct": phx_ok, "total": len(phonex_cases), "accuracy": round(phx_ok / len(phonex_cases), 4)},
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def run_full_benchmark(
    provider: Optional[str] = None,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    dzirieval_limit: int = 20,
    dzirieval_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Execute complete local benchmark and optional live LLM/API comparison."""
    report: Dict[str, Any] = {
        "core_nlp": run_core_nlp_benchmark(),
        "rag_and_tools": run_rag_and_tools_benchmark(),
        "noisy_stress": run_noisy_stress_benchmark(),
        "v4_engines": run_v4_engines_benchmark(),
    }
    if provider:
        try:
            report["llm_comparison"] = run_llm_comparison_benchmark(
                provider=provider,
                model=model,
                api_key=api_key,
                base_url=base_url,
                dzirieval_limit=dzirieval_limit,
                dzirieval_path=dzirieval_path,
            )
        except Exception as e:  # transient API failure must not abort the report
            report["llm_comparison"] = {"error": f"{type(e).__name__}: {e}", "provider": provider.lower(), "model": model}
    return report
