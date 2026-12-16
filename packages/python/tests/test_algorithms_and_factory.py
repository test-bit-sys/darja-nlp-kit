"""Unit tests for the Algerian AI Data Engineering & Ranking Algorithms (scripts/dz_algorithms.py)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("numpy")

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = ROOT / "scripts"
if not (SCRIPTS_DIR / "dz_algorithms.py").is_file():
    pytest.skip("scripts/dz_algorithms.py not available in packaged install", allow_module_level=True)
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from dz_algorithms import (
    Law1807PIIScrubber,
    MinHashLSH,
    NgramDecontaminator,
    classify_algerian_domain,
    detect_wilaya_code_fast,
    reciprocal_rank_fusion,
    score_algerian_document,
)


def test_minhash_lsh_near_duplicate_detection() -> None:
    lsh = MinHashLSH(num_perm=64, num_bands=16, shingle_size=5, seed=7)
    d1 = "السلام عليكم خويا حاب نكوموندي زوج حبات صباط طاي 42 لولاية الجزائر العاصمة باب الوادي مع ياليدين"
    d2 = "السلام عليكم خويا حاب نكوموندي زوج حبات صباط طاي 42 لولاية الجزائر العاصمة باب الوادي مع ياليدين شكرا بزاف"
    d3 = "كيفاش نخرج جواز السفر البيومتري في بلدية وهران وما هي الوثائق المطلوبة والطابع الجبائي لسنة 2026"
    assert lsh.is_duplicate_or_add(d1) is False
    assert lsh.is_duplicate_or_add(d2) is True
    assert lsh.is_duplicate_or_add(d3) is False
    assert lsh.near_duplicates_caught == 1


def test_13gram_benchmark_decontamination() -> None:
    dec = NgramDecontaminator(n=13, short_n=6)
    eval_sent = "هذا نص تقييم جزائري حساس جدا لا يجب أن يتسرب أبدا إلى بيانات تدريب النماذج اللغوية الجزائرية"
    dec.add_eval_text(eval_sent)
    assert dec.is_contaminated(f"مقدمة عشوائية {eval_sent} خاتمة") is True
    assert dec.is_contaminated("ولاية تمنراست هي أكبر ولاية في جنوب الجزائر وتشتهر بجبال الأهقار") is False


def test_law_18_07_pii_scrubber() -> None:
    raw = "خويا رقمي 0661482930 وحسابي 00799999001234567897 وماتريكيل 12345-124-16 وايميل test@dz.com"
    scrubbed, n = Law1807PIIScrubber.scrub(raw)
    assert n == 4
    assert "0661482930" not in scrubbed
    assert "00799999001234567897" not in scrubbed
    assert "12345-124-16" not in scrubbed
    assert "test@dz.com" not in scrubbed


def test_quality_dialect_and_translationese_gate() -> None:
    mt = score_algerian_document(
        "برج ماء شيكاغو برج ماء تاع شيكاوا هو متبرع ومعلم في محافظة برج ماء تاع شيكاوا القديم",
        is_mt_suspect=True,
    )
    assert mt.accepted is False and mt.reason == "translationese_mt_slop"

    ma = score_algerian_document(
        "عندي ألم فالقلب وخاصني نمشي للسبيطار وگال لي ناخد تلاتة د البريبات د فيتامين بي"
    )
    assert ma.accepted is False and ma.reason == "moroccan_darija"

    dz = score_algerian_document(
        "واش خويا راني حاب نعرف كيفاش نخرج البطاقة الذهبية من بريد الجزائر في ولاية قسنطينة وبشحال الطابع الجبائي"
    )
    assert dz.accepted is True and dz.tier == "gold" and dz.wilaya_code == 25

    tif = score_algerian_document("ⴰⵣⵓⵍ ⴼⴻⵍⵍⴰⵡⴻⵏ ⴰ ⵉⵎⴷⴷⵓⴽⴰⵍ ⵏ ⵍⵣⵣⴰⵢⴻⵔ", allow_tamazight=True)
    assert tif.accepted is True and tif.domain == "tamazight_amazigh"

    kab = score_algerian_document("Ẓriɣ dacu ara d-tiniḍ, tanemmirt aṭas i yemdukal n Lezzayer.", allow_tamazight=True)
    assert kab.accepted is True and kab.domain == "tamazight_amazigh"


def test_domain_classifier_wilaya_disambiguation_and_rrf() -> None:
    dom_law, conf = classify_algerian_domain("المادة 53 من قانون الأسرة الجزائري حول التطليق والنفقة في المحكمة")
    assert dom_law == "law_legislation" and conf >= 0.7

    dom_med, _ = classify_algerian_domain("دواء Doliprane 1000mg مسجل في النومونكلاتور الوطني للأدوية في الجزائر")
    assert dom_med == "health_medicine"

    # Must disambiguate "بريد الجزائر" (country) from Wilaya 25 (Constantine)
    assert detect_wilaya_code_fast("خدمات بريد الجزائر في ولاية قسنطينة") == 25
    assert detect_wilaya_code_fast("ولاية أفلو رقم 59 في جبل عمور") == 59

    fused = reciprocal_rank_fusion(
        {"bm25": [("doc1", "A"), ("doc2", "B")], "phonex": [("doc2", "B"), ("doc1", "A")]},
        weights={"bm25": 1.3, "phonex": 1.0},
    )
    assert fused[0][0] == "doc1" and fused[1][0] == "doc2"
