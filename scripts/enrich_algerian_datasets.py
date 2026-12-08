"""Idempotent enrichment of Algerian linguistic, cultural, verb, tradition, landmark & knowledge datasets.

Run:
  python scripts/enrich_algerian_datasets.py
  python scripts/sync_data.py
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"


def _load(name: str) -> Any:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def _save(name: str, obj: Any) -> None:
    (DATA_DIR / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def _append_unique(items: List[Dict[str, Any]], new_items: List[Dict[str, Any]], key: str) -> int:
    seen = {str(x.get(key, "")).strip().lower() for x in items}
    added = 0
    for it in new_items:
        k = str(it.get(key, "")).strip().lower()
        if k and k not in seen:
            items.append(it)
            seen.add(k)
            added += 1
    return added


# ==============================================================================
# 1. BRAND NEW: 100 Essential Algerian Darja Verbs with Full Conjugation
# ==============================================================================

DARJA_VERBS: List[Dict[str, Any]] = [
    # Movement & Travel
    {"id": "v_001", "verb_ar": "راح", "arabizi": "rah", "msa_ar": "ذهب", "fr": "aller", "en": "to go", "category": "movement", "past_ana": "رحت", "present_ana": "نروح", "present_nta": "تروح", "present_hna": "نروحو", "imperative": "روح", "negation_present": "ما نروحش", "example_darja": "غدوة نروح للخدمة بكري", "region_variants": "عام في الجزائر (في الغرب والشرق أيضاً: مشى)"},
    {"id": "v_002", "verb_ar": "جا", "arabizi": "ja", "msa_ar": "جاء / أتى", "fr": "venir", "en": "to come", "category": "movement", "past_ana": "جيت", "present_ana": "نجي", "present_nta": "تجي", "present_hna": "نجيو", "imperative": "أرواح", "negation_present": "ما نجيش", "example_darja": "راني جاي في الطريق", "region_variants": "أمرها الشائع: أرواح / أرواحو"},
    {"id": "v_003", "verb_ar": "خرج", "arabizi": "khrej", "msa_ar": "خرج", "fr": "sortir", "en": "to go out", "category": "movement", "past_ana": "خرجت", "present_ana": "نخرج", "present_nta": "تخرج", "present_hna": "نخرجو", "imperative": "أخرج", "negation_present": "ما نخرجش", "example_darja": "العشية نخرجو نحوسو فالكورنيش", "region_variants": "عام في كل الولايات"},
    {"id": "v_004", "verb_ar": "دخل", "arabizi": "dkhel", "msa_ar": "دخل", "fr": "entrer", "en": "to enter", "category": "movement", "past_ana": "دخلت", "present_ana": "ندخل", "present_nta": "تدخل", "present_hna": "ندخلو", "imperative": "أدخل", "negation_present": "ما ندخلش", "example_darja": "ادخل للدار راك في دارك", "region_variants": "عام في كل الولايات"},
    {"id": "v_005", "verb_ar": "رجع / ولّى", "arabizi": "rja3 / wella", "msa_ar": "عاد / رجع", "fr": "revenir", "en": "to return", "category": "movement", "past_ana": "رجعت / وليت", "present_ana": "نرجع / نولي", "present_nta": "ترجع / تولي", "present_hna": "نرجعو / نوليو", "imperative": "أرجع / ولي", "negation_present": "ما نوليش", "example_darja": "العشية نولي للدار", "region_variants": "ولّى شائعة جداً في الوسط والغرب والشرق"},
    {"id": "v_006", "verb_ar": "طلع", "arabizi": "tla3", "msa_ar": "صعد / ارتفع", "fr": "monter", "en": "to go up", "category": "movement", "past_ana": "طلعت", "present_ana": "نطلع", "present_nta": "تطلع", "present_hna": "نطلعو", "imperative": "أطلع", "negation_present": "ما نطلعش", "example_darja": "طلعنا لتيكجدة نشوفو الثلج", "region_variants": "تُستعمل أيضاً لارتفاع الأسعار: السومة طلعت"},
    {"id": "v_007", "verb_ar": "هبط", "arabizi": "hbet", "msa_ar": "نزل", "fr": "descendre", "en": "to go down", "category": "movement", "past_ana": "هبطت", "present_ana": "نهبط", "present_nta": "تهبط", "present_hna": "نهبطو", "imperative": "أهبط", "negation_present": "ما نهبطش", "example_darja": "هبطت لوسط المدينة نقضي صوالحي", "region_variants": "في الغرب والجنوب أيضاً: حوّد / نزل"},
    {"id": "v_008", "verb_ar": "جرى", "arabizi": "jra", "msa_ar": "ركض / جرى", "fr": "courir", "en": "to run", "category": "movement", "past_ana": "جريت", "present_ana": "نجري", "present_nta": "تجري", "present_hna": "نجريو", "imperative": "أجري", "negation_present": "ما نجريش", "example_darja": "أجري باش نلحقو البوس", "region_variants": "عام في كل الولايات"},
    {"id": "v_009", "verb_ar": "مشى", "arabizi": "mcha", "msa_ar": "مشى / سار", "fr": "marcher", "en": "to walk", "category": "movement", "past_ana": "مشيت", "present_ana": "نمشي", "present_nta": "تمشي", "present_hna": "نمشييو", "imperative": "أمشي", "negation_present": "ما نمشيش", "example_darja": "مشيت على رجلي حتى لباب الوادي", "region_variants": "في الغرب تعني أيضاً: ذهب"},
    {"id": "v_010", "verb_ar": "لحق / وصل", "arabizi": "l7a9 / wsel", "msa_ar": "وصل / أدرك", "fr": "arriver", "en": "to arrive", "category": "movement", "past_ana": "لحقت", "present_ana": "نلحق", "present_nta": "تلحق", "present_hna": "نلحقو", "imperative": "ألحق", "negation_present": "ما نلحقش", "example_darja": "الكوموند لحقتني في يومين", "region_variants": "لحق شائعة جداً للتوصيل والزمن"},
    {"id": "v_011", "verb_ar": "طاح", "arabizi": "tah", "msa_ar": "سقط / وقع", "fr": "tomber", "en": "to fall", "category": "movement", "past_ana": "طحت", "present_ana": "نطيح", "present_nta": "تطيح", "present_hna": "نطيحو", "imperative": "طيح", "negation_present": "ما نطيحش", "example_darja": "طاحت الشتا بقوة اليوم في جيجل", "region_variants": "تُستعمل للمطر والأسعار والوقت (طاح الليل)"},
    {"id": "v_012", "verb_ar": "سافر", "arabizi": "safer", "msa_ar": "سافر", "fr": "voyager", "en": "to travel", "category": "movement", "past_ana": "سافرت", "present_ana": "نسافر", "present_nta": "تسافر", "present_hna": "نسافرو", "imperative": "سافر", "negation_present": "ما نسافرش", "example_darja": "الصيف الجاي نسافرو لجانت وتاغيت", "region_variants": "عام في كل الولايات"},
    {"id": "v_013", "verb_ar": "ساق", "arabizi": "sa9", "msa_ar": "قاد السيارة", "fr": "conduire", "en": "to drive", "category": "movement", "past_ana": "سقت", "present_ana": "نسوق", "present_nta": "تسوق", "present_hna": "نسوقو", "imperative": "سوق", "negation_present": "ما نسوقش", "example_darja": "سوق بعقلك الطريق راهي زالقة", "region_variants": "عام في كل الولايات"},
    {"id": "v_014", "verb_ar": "حوّس", "arabizi": "7awes", "msa_ar": "بحث / تنزّه", "fr": "chercher / se promener", "en": "to search / stroll", "category": "movement", "past_ana": "حوست", "present_ana": "نحوس", "present_nta": "تحوس", "present_hna": "نحوسو", "imperative": "حوس", "negation_present": "ما نحوسش", "example_darja": "راني نحوس على خدمة ولا راني نحوس في عنابة", "region_variants": "معنيان: بحث عن شيء، أو تنزّه"},
    {"id": "v_015", "verb_ar": "قعد / ريّح", "arabizi": "93ad / reyah", "msa_ar": "جلس / بقي", "fr": "s'asseoir / rester", "en": "to sit / stay", "category": "movement", "past_ana": "قعدت", "present_ana": "نقعد", "present_nta": "تقعد", "present_hna": "نقعدو", "imperative": "أقعد", "negation_present": "ما نقعدش", "example_darja": "أقعد معانا تشرب كاس أتاي", "region_variants": "ريّح في الوسط والغرب تعني: ابقَ أو ارتح"},
    {"id": "v_016", "verb_ar": "وقف", "arabizi": "w9ef", "msa_ar": "وقف", "fr": "s'arrêter / se lever", "en": "to stop / stand", "category": "movement", "past_ana": "وقفت", "present_ana": "نوقف", "present_nta": "توقف", "present_hna": "نوقفو", "imperative": "أوقف", "negation_present": "ما نوقفش", "example_darja": "وقفلي هنا قدام البريد المركزي", "region_variants": "عام في كل الولايات"},
    # Daily Life & Actions
    {"id": "v_017", "verb_ar": "دار", "arabizi": "dar", "msa_ar": "فعل / صنع / وضع", "fr": "faire / mettre", "en": "to do / make / put", "category": "daily_life", "past_ana": "درت", "present_ana": "ندير", "present_nta": "تدير", "present_hna": "نديرو", "imperative": "دير", "negation_present": "ما نديرش", "example_darja": "دير النية وربي يسهل", "region_variants": "الفعل الأكثر استعمالاً في الدارجة الجزائرية"},
    {"id": "v_018", "verb_ar": "خدم", "arabizi": "khdem", "msa_ar": "عمل / اشتغل", "fr": "travailler", "en": "to work", "category": "daily_life", "past_ana": "خدمت", "present_ana": "نخدم", "present_nta": "تخدم", "present_hna": "نخدمو", "imperative": "أخدم", "negation_present": "ما نخدمش", "example_darja": "يخدم من الصباح حتى العشية", "region_variants": "تُستعمل للأشخاص والأجهزة (التيليفون ما يخدمش)"},
    {"id": "v_019", "verb_ar": "قرا", "arabizi": "9ra", "msa_ar": "قرأ / درس", "fr": "lire / étudier", "en": "to read / study", "category": "daily_life", "past_ana": "قريت", "present_ana": "نقرا", "present_nta": "تقرا", "present_hna": "نقراو", "imperative": "أقرا", "negation_present": "ما نقراش", "example_darja": "يقرا إعلام آلي في باب الزوار", "region_variants": "عام في كل الولايات"},
    {"id": "v_020", "verb_ar": "كتب", "arabizi": "kteb", "msa_ar": "كتب", "fr": "écrire", "en": "to write", "category": "daily_life", "past_ana": "كتبت", "present_ana": "نكتب", "present_nta": "تكتب", "present_hna": "نكتبو", "imperative": "أكتب", "negation_present": "ما نكتبش", "example_darja": "أكتبلي العنوان كامل بالولاية والبلدية", "region_variants": "عام في كل الولايات"},
    {"id": "v_021", "verb_ar": "رقد", "arabizi": "r9ed", "msa_ar": "نام", "fr": "dormir", "en": "to sleep", "category": "daily_life", "past_ana": "رقدت", "present_ana": "نرقد", "present_nta": "ترقد", "present_hna": "نرقدو", "imperative": "أرقد", "negation_present": "ما نرقدش", "example_darja": "البارح رقدت بكري كنت عيان", "region_variants": "في الشرق والوسط والغرب: رقد / نعس"},
    {"id": "v_022", "verb_ar": "ناض", "arabizi": "nad", "msa_ar": "نهض / استيقظ", "fr": "se lever / se réveiller", "en": "to wake up / get up", "category": "daily_life", "past_ana": "نضت", "present_ana": "نوض", "present_nta": "تنوض", "present_hna": "نوضو", "imperative": "نوض", "negation_present": "ما نوضش", "example_darja": "كل يوم نوض على الستة تاع الصباح", "region_variants": "في الشرق أيضاً: فاق / ناض"},
    {"id": "v_023", "verb_ar": "فاق", "arabizi": "fa9", "msa_ar": "أفاق / انتبه / تفطّن", "fr": "se réveiller / réaliser", "en": "to wake / realize", "category": "daily_life", "past_ana": "فقت", "present_ana": "نفيق", "present_nta": "تفيق", "present_hna": "نفيقو", "imperative": "فيق", "negation_present": "ما نفيقش", "example_darja": "فقتلو باللي راهو يكذب", "region_variants": "تعني الاستيقاظ وأيضاً التفطّن للخدعة"},
    {"id": "v_024", "verb_ar": "شاف", "arabizi": "chaf", "msa_ar": "رأى / نظر", "fr": "voir / regarder", "en": "to see / look", "category": "daily_life", "past_ana": "شفت", "present_ana": "نشوف", "present_nta": "تشوف", "present_hna": "نشوفو", "imperative": "شوف", "negation_present": "ما نشوفش", "example_darja": "شوفلي إذا مازال كاين طاي M", "region_variants": "عام في كل الولايات"},
    {"id": "v_025", "verb_ar": "سمع", "arabizi": "sma3", "msa_ar": "سمع", "fr": "entendre / écouter", "en": "to hear / listen", "category": "daily_life", "past_ana": "سمعت", "present_ana": "نسمع", "present_nta": "تسمع", "present_hna": "نسمعو", "imperative": "أسمع", "negation_present": "ما نسمعش", "example_darja": "أسمعني مليح خويا واش راح نقولك", "region_variants": "عام في كل الولايات"},
    {"id": "v_026", "verb_ar": "رفد / هز", "arabizi": "rfed / haz", "msa_ar": "حمل / رفع", "fr": "porter / soulever", "en": "to carry / lift", "category": "daily_life", "past_ana": "رفدت", "present_ana": "نرفد", "present_nta": "ترفد", "present_hna": "نرفدو", "imperative": "أرفد", "negation_present": "ما نرفدش", "example_darja": "رفدلي معاك هاد الكرطونة", "region_variants": "رفد شائعة في الوسط والغرب، هزّ في الشرق"},
    {"id": "v_027", "verb_ar": "حطّ", "arabizi": "7at", "msa_ar": "وضع", "fr": "poser / mettre", "en": "to put / place", "category": "daily_life", "past_ana": "حطيت", "present_ana": "نحط", "present_nta": "تحط", "present_hna": "نحطو", "imperative": "حط", "negation_present": "ما نحطش", "example_darja": "حط الطابلة رانا جايين نفطرو", "region_variants": "عام في كل الولايات"},
    {"id": "v_028", "verb_ar": "عطى", "arabizi": "3ta", "msa_ar": "أعطى", "fr": "donner", "en": "to give", "category": "daily_life", "past_ana": "عطيت", "present_ana": "نعطي", "present_nta": "تعطي", "present_hna": "نعطيو", "imperative": "أعطيني", "negation_present": "ما نعطيش", "example_darja": "أعطيني رقم التيليفون تاعك", "region_variants": "عام في كل الولايات"},
    {"id": "v_029", "verb_ar": "دّا", "arabizi": "dda", "msa_ar": "أخذ", "fr": "prendre / emmener", "en": "to take", "category": "daily_life", "past_ana": "ديت", "present_ana": "ندي", "present_nta": "تدي", "present_hna": "نديو", "imperative": "أدّي", "negation_present": "ما نديش", "example_darja": "دّي معاك الباسبور ولاكارط", "region_variants": "في الشرق والوسط والغرب: دّا / هزّ"},
    {"id": "v_030", "verb_ar": "جاب", "arabizi": "jab", "msa_ar": "أحضر / جلب", "fr": "apporter / ramener", "en": "to bring", "category": "daily_life", "past_ana": "جبت", "present_ana": "نجيب", "present_nta": "تجيب", "present_hna": "نجيبو", "imperative": "جيب", "negation_present": "ما نجيبش", "example_darja": "جيبلي معاك خبزة وقرعة ما", "region_variants": "عام في كل الولايات"},
    {"id": "v_031", "verb_ar": "حلّ", "arabizi": "7al", "msa_ar": "فتح", "fr": "ouvrir", "en": "to open", "category": "daily_life", "past_ana": "حليت", "present_ana": "نحل", "present_nta": "تحل", "present_hna": "نحلو", "imperative": "حل", "negation_present": "ما نحلش", "example_darja": "حل الباب ولا حل الحانوت بكري", "region_variants": "عام في كل الولايات"},
    {"id": "v_032", "verb_ar": "غلق / بلّع", "arabizi": "ghla9 / bella3", "msa_ar": "أغلق", "fr": "fermer", "en": "to close", "category": "daily_life", "past_ana": "غلقت / بلعت", "present_ana": "نغلق / نبلع", "present_nta": "تغلق / تبلع", "present_hna": "نغلقو / نبلعو", "imperative": "أغلق / بلع", "negation_present": "ما نغلقش", "example_darja": "بلّع الطاقة راهو البرد", "region_variants": "بلّع مشهورة جداً في الغرب والوسط، سكر/غلق في الشرق"},
    {"id": "v_033", "verb_ar": "شعل", "arabizi": "ch3el", "msa_ar": "أشعل / شغّل", "fr": "allumer", "en": "to turn on / light", "category": "daily_life", "past_ana": "شعلت", "present_ana": "نشعل", "present_nta": "تشعل", "present_hna": "نشعلو", "imperative": "أشعل", "negation_present": "ما نشعلش", "example_darja": "شعل الضو ولا شعل الميكرو", "region_variants": "عام في كل الولايات"},
    {"id": "v_034", "verb_ar": "طفّى", "arabizi": "taffa", "msa_ar": "أطفأ", "fr": "éteindre", "en": "to turn off", "category": "daily_life", "past_ana": "طفيت", "present_ana": "نطفي", "present_nta": "تطفي", "present_hna": "نطفيو", "imperative": "طفي", "negation_present": "ما نطفيش", "example_darja": "طفي الضو كي تخرج من البيت", "region_variants": "عام في كل الولايات"},
    {"id": "v_035", "verb_ar": "كسّر", "arabizi": "kasser", "msa_ar": "كسر", "fr": "casser", "en": "to break", "category": "daily_life", "past_ana": "كسرت", "present_ana": "نكسر", "present_nta": "تكسر", "present_hna": "نكسرو", "imperative": "كسر", "negation_present": "ما نكسرش", "example_darja": "السلعة لحقتني مكسرة", "region_variants": "في الغرب أيضاً: هرّس"},
    {"id": "v_036", "verb_ar": "صلّح / سقّم", "arabizi": "salla7 / saggem", "msa_ar": "أصلح / رتّب", "fr": "réparer / arranger", "en": "to fix / tidy", "category": "daily_life", "past_ana": "سقمت", "present_ana": "نسقم", "present_nta": "تسقم", "present_hna": "نسقمو", "imperative": "سقم", "negation_present": "ما نسقمش", "example_darja": "سقّملي الطوموبيل عند الميكانيسيان", "region_variants": "سقّم مميزة جداً للدارجة الجزائرية"},
    {"id": "v_037", "verb_ar": "بدّل", "arabizi": "beddel", "msa_ar": "غيّر / بدّل", "fr": "changer", "en": "to change / exchange", "category": "daily_life", "past_ana": "بدلت", "present_ana": "نبدل", "present_nta": "تبدل", "present_hna": "نبدلو", "imperative": "بدل", "negation_present": "ما نبدلش", "example_darja": "تقدر تبدلي لاطاي إذا جاتني صغيرة؟", "region_variants": "عام في كل الولايات"},
    {"id": "v_038", "verb_ar": "ستنّى / قارع", "arabizi": "stenna / 9are3", "msa_ar": "انتظر", "fr": "attendre", "en": "to wait", "category": "daily_life", "past_ana": "ستنيت", "present_ana": "نستنى", "present_nta": "تستنى", "present_hna": "نستناو", "imperative": "ستنى", "negation_present": "ما نستناش", "example_darja": "استناني خمس دقايق راني نازل", "region_variants": "قارع مشهورة في الغرب الجزائري (وهران وتلمسان)"},
    {"id": "v_039", "verb_ar": "كمّل", "arabizi": "kemmel", "msa_ar": "أكمل / أنهى", "fr": "finir / continuer", "en": "to finish", "category": "daily_life", "past_ana": "كملت", "present_ana": "نكمل", "present_nta": "تكمل", "present_hna": "نكملو", "imperative": "كمل", "negation_present": "ما نكملش", "example_darja": "كي نكمل الخدمة نعيطلك", "region_variants": "عام في كل الولايات"},
    {"id": "v_040", "verb_ar": "بدا", "arabizi": "bda", "msa_ar": "بدأ", "fr": "commencer", "en": "to start", "category": "daily_life", "past_ana": "بديت", "present_ana": "نبدا", "present_nta": "تبدا", "present_hna": "نبداو", "imperative": "أبدا", "negation_present": "ما نبداش", "example_darja": "نبداو المشروع نهار الأحد إن شاء الله", "region_variants": "عام في كل الولايات"},
    {"id": "v_041", "verb_ar": "قدر / نجم", "arabizi": "9der / njem", "msa_ar": "استطاع / قدر", "fr": "pouvoir", "en": "to be able to", "category": "daily_life", "past_ana": "قدرت", "present_ana": "نقدر", "present_nta": "تقدر", "present_hna": "نقدرو", "imperative": "—", "negation_present": "ما نقدرش", "example_darja": "نقدر نخلص ببريدي موب؟", "region_variants": "نجم شائعة في الغرب والشرق والجنوب"},
    {"id": "v_042", "verb_ar": "خلى", "arabizi": "khalla", "msa_ar": "ترك / سمح", "fr": "laisser", "en": "to leave / let", "category": "daily_life", "past_ana": "خليت", "present_ana": "نخلي", "present_nta": "تخلي", "present_hna": "نخليو", "imperative": "خلي", "negation_present": "ما نخليش", "example_darja": "خليلي حبة فالستوك حتى غدوة", "region_variants": "عام في كل الولايات"},
    {"id": "v_043", "verb_ar": "نحّى", "arabizi": "na77a", "msa_ar": "أزال / نزع", "fr": "enlever / retirer", "en": "to remove", "category": "daily_life", "past_ana": "نحيت", "present_ana": "ننحي", "present_nta": "تنحي", "present_hna": "ننحيو", "imperative": "نحي", "negation_present": "ما ننحيش", "example_darja": "نحّي السباط عند الباب", "region_variants": "عام في كل الولايات"},
    {"id": "v_044", "verb_ar": "خبّى", "arabizi": "khabba", "msa_ar": "أخفى / احتفظ", "fr": "cacher / garder", "en": "to hide / keep", "category": "daily_life", "past_ana": "خبيت", "present_ana": "نخبي", "present_nta": "تخبي", "present_hna": "نخبيو", "imperative": "خبي", "negation_present": "ما نخبيش", "example_darja": "خبّي هاد الوصل تاع البريد تحتاجو", "region_variants": "عام في كل الولايات"},
    {"id": "v_045", "verb_ar": "لقى / صاب", "arabizi": "l9a / sab", "msa_ar": "وجد", "fr": "trouver", "en": "to find", "category": "daily_life", "past_ana": "لقيت / صبت", "present_ana": "نلقى / نصيب", "present_nta": "تلقى / تصيب", "present_hna": "نلقاو / نصيبو", "imperative": "ألقى", "negation_present": "ما نلقاش", "example_darja": "صبتو في السوق بسومة هايلة", "region_variants": "صاب شائعة جداً في الوسط والغرب"},
    # Communication & Social
    {"id": "v_046", "verb_ar": "هدر", "arabizi": "hder", "msa_ar": "تحدث / تكلم", "fr": "parler", "en": "to speak / talk", "category": "communication", "past_ana": "هدرت", "present_ana": "نهدر", "present_nta": "تهدر", "present_hna": "نهدرو", "imperative": "أهدر", "negation_present": "ما نهدرش", "example_darja": "راني نهدر معاك بصح ما تسمعش", "region_variants": "في الوسط: قصّر، في الجنوب: سولف، في الشرق: هدر"},
    {"id": "v_047", "verb_ar": "قال", "arabizi": "9al", "msa_ar": "قال", "fr": "dire", "en": "to say / tell", "category": "communication", "past_ana": "قلت", "present_ana": "نقول", "present_nta": "تقول", "present_hna": "نقولو", "imperative": "قول", "negation_present": "ما نقولش", "example_darja": "قولي برك شحال يدير التوصيل", "region_variants": "عام في كل الولايات"},
    {"id": "v_048", "verb_ar": "سقسى", "arabizi": "sa9sa", "msa_ar": "سأل / استفسر", "fr": "demander", "en": "to ask", "category": "communication", "past_ana": "سقسيت", "present_ana": "نسقسي", "present_nta": "تسقسي", "present_hna": "نسقسيو", "imperative": "سقسي", "negation_present": "ما نسقسيش", "example_darja": "حبيت نسقسيك على بطاقة المقاول الذاتي", "region_variants": "أصلها العربي استقصى، شائعة في كل الجزائر"},
    {"id": "v_049", "verb_ar": "جاوب / ردّ", "arabizi": "jaweb / rad", "msa_ar": "أجاب / ردّ", "fr": "répondre", "en": "to reply / answer", "category": "communication", "past_ana": "جاوبت", "present_ana": "نجاوب", "present_nta": "تجاوب", "present_hna": "نجاوبو", "imperative": "جاوب", "negation_present": "ما نجاوبش", "example_darja": "بعثتلك ميساج وما رديتش عليا", "region_variants": "عام في كل الولايات"},
    {"id": "v_050", "verb_ar": "عيّط", "arabizi": "3ayet", "msa_ar": "اتصل / نادى", "fr": "appeler / crier", "en": "to call / shout", "category": "communication", "past_ana": "عيطت", "present_ana": "نعيط", "present_nta": "تعيط", "present_hna": "نعيطو", "imperative": "عيط", "negation_present": "ما نعيطش", "example_darja": "كي يوصل الليفرور يعيطلك فالتيليفون", "region_variants": "تعني الاتصال الهاتفي وأيضاً المناداة"},
    {"id": "v_051", "verb_ar": "بعث", "arabizi": "b3ath", "msa_ar": "أرسل", "fr": "envoyer", "en": "to send", "category": "communication", "past_ana": "بعثت", "present_ana": "نبعث", "present_nta": "تبعث", "present_hna": "نبعثو", "imperative": "أبعث", "negation_present": "ما نبعثش", "example_darja": "ابعثلي الكوموند لوهران بالياليدين", "region_variants": "في الغرب أيضاً: سيفط / رسل"},
    {"id": "v_052", "verb_ar": "ورّى", "arabizi": "warra", "msa_ar": "أرى / أظهر", "fr": "montrer", "en": "to show", "category": "communication", "past_ana": "وريت", "present_ana": "نوري", "present_nta": "توري", "present_hna": "نوريو", "imperative": "وريلي", "negation_present": "ما نوريش", "example_darja": "وريلي التصويرة الحقيقية تاع المنتوج", "region_variants": "في الشرق أيضاً: نعّت"},
    {"id": "v_053", "verb_ar": "فهم", "arabizi": "fhem", "msa_ar": "فهم", "fr": "comprendre", "en": "to understand", "category": "communication", "past_ana": "فهمت", "present_ana": "نفهم", "present_nta": "تفهم", "present_hna": "نفهمو", "imperative": "أفهم", "negation_present": "ما نفهمش", "example_darja": "ما فهمتش علاش التوصيل طول", "region_variants": "عام في كل الولايات"},
    {"id": "v_054", "verb_ar": "عرف", "arabizi": "3ref", "msa_ar": "عرف", "fr": "savoir / connaître", "en": "to know", "category": "communication", "past_ana": "عرفت", "present_ana": "نعرف", "present_nta": "تعرف", "present_hna": "نعرفو", "imperative": "أعرف", "negation_present": "ما نعرفش", "example_darja": "حاب نعرف برك السومة تاعو", "region_variants": "عام في كل الولايات"},
    {"id": "v_055", "verb_ar": "نسى", "arabizi": "nsa", "msa_ar": "نسي", "fr": "oublier", "en": "to forget", "category": "communication", "past_ana": "نسيت", "present_ana": "ننسى", "present_nta": "تنسى", "present_hna": "ننساو", "imperative": "أنسى", "negation_present": "ما ننساش", "example_darja": "ما تنساش تدي معاك شهادة الإقامة", "region_variants": "عام في كل الولايات"},
    {"id": "v_056", "verb_ar": "تفكّر / شفا", "arabizi": "tfakkar / chfa", "msa_ar": "تذكّر", "fr": "se souvenir", "en": "to remember", "category": "communication", "past_ana": "تفكرت / شفيت", "present_ana": "نتفكر / نشفى", "present_nta": "تتفكر / تشفى", "present_hna": "نتفكرو / نشفاو", "imperative": "تفكر", "negation_present": "ما نشفاش", "example_darja": "راك شافي على ماتش أم درمان؟", "region_variants": "شفا (يشفى) مميزة جداً للدارجة الجزائرية"},
    {"id": "v_057", "verb_ar": "قصّر", "arabizi": "9asser", "msa_ar": "تسامر / دردش", "fr": "bavarder / discuter", "en": "to chat / hang out", "category": "communication", "past_ana": "قصرت", "present_ana": "نقصر", "present_nta": "تقصر", "present_hna": "نقصرو", "imperative": "قصر", "negation_present": "ما نقصرش", "example_darja": "قعدنا نقصرو فالمقهى حتى الليل", "region_variants": "شائعة جداً في الجزائر العاصمة والوسط"},
    {"id": "v_058", "verb_ar": "زعق / تمسخر", "arabizi": "za3a9 / tmeskher", "msa_ar": "مزح / استهزأ", "fr": "plaisanter / se moquer", "en": "to joke / mock", "category": "communication", "past_ana": "زعقت", "present_ana": "نزعق", "present_nta": "تزعق", "present_hna": "نزعقو", "imperative": "—", "negation_present": "ما نزعقش", "example_darja": "راني غير نتمسخر معاك ما تزعفش", "region_variants": "في الشرق: نفدلك / نبوزي، في الوسط: نتمسخر"},
    {"id": "v_059", "verb_ar": "شكى", "arabizi": "chka", "msa_ar": "اشتكى", "fr": "se plaindre / porter plainte", "en": "to complain", "category": "communication", "past_ana": "شكيت", "present_ana": "نشكي", "present_nta": "تشكي", "present_hna": "نشكييو", "imperative": "أشكي", "negation_present": "ما نشكيش", "example_darja": "راح نشكي بيكم لحماية المستهلك", "region_variants": "عام في كل الولايات"},
    # Commerce & Money
    {"id": "v_060", "verb_ar": "شرى", "arabizi": "chra", "msa_ar": "اشترى", "fr": "acheter", "en": "to buy", "category": "commerce", "past_ana": "شريت", "present_ana": "نشري", "present_nta": "تشري", "present_hna": "نشريو", "imperative": "أشري", "negation_present": "ما نشريش", "example_darja": "راني حاب نشري زوج حبات كحل", "region_variants": "عام في كل الولايات"},
    {"id": "v_061", "verb_ar": "باع", "arabizi": "ba3", "msa_ar": "باع", "fr": "vendre", "en": "to sell", "category": "commerce", "past_ana": "بعت", "present_ana": "نبيع", "present_nta": "تبيع", "present_hna": "نبيعو", "imperative": "بيع", "negation_present": "ما نبيعش", "example_darja": "يبيعو بالجملة وبالتجزئة", "region_variants": "عام في كل الولايات"},
    {"id": "v_062", "verb_ar": "خلّص", "arabizi": "khalles", "msa_ar": "دفع المال / سدّد", "fr": "payer", "en": "to pay", "category": "commerce", "past_ana": "خلصت", "present_ana": "نخلص", "present_nta": "تخلص", "present_hna": "نخلصو", "imperative": "خلص", "negation_present": "ما نخلصش", "example_darja": "نخلصك كي تلحقني السلعة لباب الدار", "region_variants": "عام في كل الجزائر للتجارة والفواتير"},
    {"id": "v_063", "verb_ar": "قضى", "arabizi": "9da", "msa_ar": "تسوّق / اشترى مؤونة", "fr": "faire les courses", "en": "to shop for groceries", "category": "commerce", "past_ana": "قضيت", "present_ana": "نقضي", "present_nta": "تقضي", "present_hna": "نقضيو", "imperative": "أقضي", "negation_present": "ما نقضيش", "example_darja": "رحت للسوق نقضي الخضرة والفاكهة", "region_variants": "شائعة جداً لمشتريات البيت اليومية"},
    {"id": "v_064", "verb_ar": "سلف", "arabizi": "sellef", "msa_ar": "أقرض / أعار", "fr": "prêter", "en": "to lend", "category": "commerce", "past_ana": "سلفت", "present_ana": "نسلف", "present_nta": "تسلف", "present_hna": "نسلفو", "imperative": "سلفلي", "negation_present": "ما نسلفش", "example_darja": "سلفلي ميتين ألف حتى آخر الشهر", "region_variants": "عام في كل الولايات"},
    {"id": "v_065", "verb_ar": "كرى", "arabizi": "kra", "msa_ar": "استأجر / أجّر", "fr": "louer", "en": "to rent", "category": "commerce", "past_ana": "كريت", "present_ana": "نكري", "present_nta": "تكري", "present_hna": "نكريو", "imperative": "أكري", "negation_present": "ما نكريش", "example_darja": "كريت دار F3 في بجاية للصيف", "region_variants": "تُستعمل للمؤجر والمستأجر حسب السياق"},
    {"id": "v_066", "verb_ar": "حسب", "arabizi": "7seb", "msa_ar": "حسب / ظنّ", "fr": "compter / penser", "en": "to count / assume", "category": "commerce", "past_ana": "حسبت", "present_ana": "نحسب", "present_nta": "تحسب", "present_hna": "نحسبو", "imperative": "أحسب", "negation_present": "ما نحسبش", "example_darja": "أحسبلي التوتال شحال يطلع بالتوصيل", "region_variants": "حسبتلي تعني أيضاً: ظننت"},
    {"id": "v_067", "verb_ar": "نقص", "arabizi": "na99es", "msa_ar": "أنقص / خفّض", "fr": "baisser / réduire", "en": "to reduce / discount", "category": "commerce", "past_ana": "نقصت", "present_ana": "ننقص", "present_nta": "تنقص", "present_hna": "ننقصو", "imperative": "نقصلي", "negation_present": "ما ننقصش", "example_darja": "نقصلي شوية فالسومة راني كليون قديم", "region_variants": "أساسية في التفاوض التجاري الجزائري"},
    {"id": "v_068", "verb_ar": "ربح", "arabizi": "rba7", "msa_ar": "ربح / فاز", "fr": "gagner", "en": "to win / profit", "category": "commerce", "past_ana": "ربحت", "present_ana": "نربح", "present_nta": "تربح", "present_hna": "نربحو", "imperative": "أربح", "negation_present": "ما نربحش", "example_darja": "إن شاء الله نربحو الماتش ولا المشروع", "region_variants": "عام في كل الولايات"},
    {"id": "v_069", "verb_ar": "خسر", "arabizi": "khser", "msa_ar": "خسر / تعطل / فسد", "fr": "perdre / tomber en panne", "en": "to lose / break down", "category": "commerce", "past_ana": "خسرت", "present_ana": "نخسر", "present_nta": "تخسر", "present_hna": "نخسرو", "imperative": "—", "negation_present": "ما نخسرش", "example_darja": "الطوموبيل خسرتلي في الطريق السيار", "region_variants": "خاسر تعني: معطّل أو تالف"},
    {"id": "v_070", "verb_ar": "حجز / ريزيرفا", "arabizi": "7jez / reserva", "msa_ar": "حجز", "fr": "réserver", "en": "to book / reserve", "category": "commerce", "past_ana": "حجزت", "present_ana": "نحجز", "present_nta": "تحجز", "present_hna": "نحجزو", "imperative": "أحجزلي", "negation_present": "ما نحجزش", "example_darja": "احجزلي زوج حبات قبل ما يكمل الستوك", "region_variants": "عام في التجارة الإلكترونية"},
    {"id": "v_071", "verb_ar": "وزن", "arabizi": "wzen", "msa_ar": "وزن", "fr": "peser", "en": "to weigh", "category": "commerce", "past_ana": "وزنت", "present_ana": "نوزن", "present_nta": "توزن", "present_hna": "نوزنو", "imperative": "أوزن", "negation_present": "ما نوزنش", "example_darja": "أوزنلي زوج كيلو تمر دقلة نور", "region_variants": "عام في الأسواق"},
    # Emotion, Desire & Mind
    {"id": "v_072", "verb_ar": "حبّ / بغى", "arabizi": "7ab / bgha", "msa_ar": "أحبّ / أراد", "fr": "aimer / vouloir", "en": "to love / want", "category": "emotion_mind", "past_ana": "حبيت / بغيت", "present_ana": "نحب / نبغي", "present_nta": "تحب / تبغي", "present_hna": "نحبو / نبغيو", "imperative": "حب", "negation_present": "ما نحبش", "example_darja": "حاب نشري هاد الجاكيط", "region_variants": "بغى شائعة جداً في الغرب والجنوب، وحب في الوسط والشرق"},
    {"id": "v_073", "verb_ar": "كره", "arabizi": "krah", "msa_ar": "كره / سئم", "fr": "détester / en avoir marre", "en": "to hate / be fed up", "category": "emotion_mind", "past_ana": "كرهت", "present_ana": "نكره", "present_nta": "تكره", "present_hna": "نكرهو", "imperative": "—", "negation_present": "ما نكرهش", "example_darja": "كرهت من السيركولاسيون كل صباح", "region_variants": "عام في كل الولايات"},
    {"id": "v_074", "verb_ar": "فرح", "arabizi": "fra7", "msa_ar": "فرح", "fr": "être content", "en": "to be happy", "category": "emotion_mind", "past_ana": "فرحت", "present_ana": "نفرح", "present_nta": "تفرح", "present_hna": "نفرحو", "imperative": "أفرح", "negation_present": "ما نفرحش", "example_darja": "فرحت بزاف كي نجح خويا فالباك", "region_variants": "عام في كل الولايات"},
    {"id": "v_075", "verb_ar": "زعف", "arabizi": "z3ef", "msa_ar": "غضب / استاء", "fr": "se fâcher", "en": "to get angry", "category": "emotion_mind", "past_ana": "زعفت", "present_ana": "نزعف", "present_nta": "تزعف", "present_hna": "نزعفو", "imperative": "ما تزعفش", "negation_present": "ما نزعفش", "example_darja": "ما تزعفش خويا حقك على راسي", "region_variants": "في الغرب أيضاً: تقاقى / غضب"},
    {"id": "v_076", "verb_ar": "خاف", "arabizi": "khaf", "msa_ar": "خاف", "fr": "avoir peur", "en": "to fear", "category": "emotion_mind", "past_ana": "خفت", "present_ana": "نخاف", "present_nta": "تخاف", "present_hna": "نخافو", "imperative": "ما تخافش", "negation_present": "ما نخافش", "example_darja": "ما تخافش الدفع راهو عند الاستلام", "region_variants": "عام في كل الولايات"},
    {"id": "v_077", "verb_ar": "تخلّع", "arabizi": "tkhalla3", "msa_ar": "فزع / اندهش بشدة", "fr": "être effrayé / choqué", "en": "to be startled / shocked", "category": "emotion_mind", "past_ana": "تخلعت", "present_ana": "نتخلع", "present_nta": "تتخلع", "present_hna": "نتخلعو", "imperative": "—", "negation_present": "ما نتخلعش", "example_darja": "تخلعت كي شفت السومة طالعة", "region_variants": "شائعة جداً في الجزائر كلها"},
    {"id": "v_078", "verb_ar": "ضحك", "arabizi": "d7ak", "msa_ar": "ضحك", "fr": "rire", "en": "to laugh", "category": "emotion_mind", "past_ana": "ضحكت", "present_ana": "نضحك", "present_nta": "تضحك", "present_hna": "نضحكو", "imperative": "أضحك", "negation_present": "ما نضحكش", "example_darja": "قتلني بالضحك هاد السكاتش", "region_variants": "عام في كل الولايات"},
    {"id": "v_079", "verb_ar": "بكى", "arabizi": "bka", "msa_ar": "بكى", "fr": "pleurer", "en": "to cry", "category": "emotion_mind", "past_ana": "بكيت", "present_ana": "نبكي", "present_nta": "تبكي", "present_hna": "نبكيو", "imperative": "—", "negation_present": "ما نبكيش", "example_darja": "الدري الصغير راهو يبكي", "region_variants": "عام في كل الولايات"},
    {"id": "v_080", "verb_ar": "توحّش", "arabizi": "twa7ech", "msa_ar": "اشتاق", "fr": "manquer à quelqu'un", "en": "to miss someone", "category": "emotion_mind", "past_ana": "توحشت", "present_ana": "نتوحش", "present_nta": "تتوحش", "present_hna": "نتوحشو", "imperative": "—", "negation_present": "ما نتوحشوش", "example_darja": "توحشتك بزاف يا يما لعزيزة", "region_variants": "من أجمل وأشهر أفعال الشوق في الدارجة"},
    {"id": "v_081", "verb_ar": "حشم", "arabizi": "7chem", "msa_ar": "استحى / خجل", "fr": "avoir honte / être timide", "en": "to be shy / ashamed", "category": "emotion_mind", "past_ana": "حشمت", "present_ana": "نحشم", "present_nta": "تحشم", "present_hna": "نحشمو", "imperative": "أحشم", "negation_present": "ما نحشمش", "example_darja": "ما تحشمش كول راك في دار خوك", "region_variants": "عام في كل الولايات"},
    {"id": "v_082", "verb_ar": "خمم", "arabizi": "khammem", "msa_ar": "فكّر / تأمّل", "fr": "réfléchir / penser", "en": "to think", "category": "emotion_mind", "past_ana": "خممت", "present_ana": "نخمم", "present_nta": "تخمم", "present_hna": "نخممو", "imperative": "خمم", "negation_present": "ما نخممش", "example_darja": "خمم مليح قبل ما تاخذ القرار", "region_variants": "مميزة جداً للدارجة الجزائرية والمغاربية"},
    {"id": "v_083", "verb_ar": "تقلّق", "arabizi": "t9alla9", "msa_ar": "قلق / انزعج / استعجل", "fr": "s'inquiéter / s'énerver", "en": "to worry / get upset", "category": "emotion_mind", "past_ana": "تقلقت", "present_ana": "نتقلق", "present_nta": "تتقلق", "present_hna": "نتقلقو", "imperative": "ما تتقلقش", "negation_present": "ما نتقلقش", "example_darja": "ما تتقلقش خويا دوك نسقمولك المشكل", "region_variants": "تُستعمل للقلق والغضب والاستعجال"},
    {"id": "v_084", "verb_ar": "صبر", "arabizi": "sber", "msa_ar": "صبر / تمهّل", "fr": "patienter", "en": "to be patient", "category": "emotion_mind", "past_ana": "صبرت", "present_ana": "نصبر", "present_nta": "تصبر", "present_hna": "نصبرو", "imperative": "أصبر", "negation_present": "ما نصبرش", "example_darja": "أصبر شوية برك دوك نرد عليك", "region_variants": "عام في كل الولايات"},
    {"id": "v_085", "verb_ar": "آمن / صدّق", "arabizi": "amen / sadda9", "msa_ar": "صدّق / وثق", "fr": "croire", "en": "to believe", "category": "emotion_mind", "past_ana": "آمنت", "present_ana": "نآمن", "present_nta": "تآمن", "present_hna": "نآمنو", "imperative": "—", "negation_present": "ما نآمنش", "example_darja": "والله ما آمنت عيني كي شفتها", "region_variants": "عام في كل الولايات"},
    # Food, Home & Hospitality
    {"id": "v_086", "verb_ar": "كلا", "arabizi": "kla", "msa_ar": "أكل", "fr": "manger", "en": "to eat", "category": "food_home", "past_ana": "كليت", "present_ana": "ناكل", "present_nta": "تاكل", "present_hna": "ناكلو", "imperative": "كول", "negation_present": "ما ناكلش", "example_darja": "اليوم كلينا شخشوخة بسكرية حارة", "region_variants": "عام في كل الولايات"},
    {"id": "v_087", "verb_ar": "شرب", "arabizi": "chreb", "msa_ar": "شرب", "fr": "boire", "en": "to drink", "category": "food_home", "past_ana": "شربت", "present_ana": "نشرب", "present_nta": "تشرب", "present_hna": "نشربو", "imperative": "أشرب", "negation_present": "ما نشربش", "example_darja": "أرواح تشرب قهوة ولا أتاي بالنعناع", "region_variants": "عام في كل الولايات"},
    {"id": "v_088", "verb_ar": "طيّب", "arabizi": "tayyeb", "msa_ar": "طبخ / طهى", "fr": "cuisiner", "en": "to cook", "category": "food_home", "past_ana": "طيبت", "present_ana": "نطيب", "present_nta": "تطيب", "present_hna": "نطيبو", "imperative": "طيب", "negation_present": "ما نطيبش", "example_darja": "يما راهي تطيب الرشتة للجمعة", "region_variants": "عام في كل الولايات"},
    {"id": "v_089", "verb_ar": "لبس", "arabizi": "lbes", "msa_ar": "لبس / ارتدى", "fr": "porter / s'habiller", "en": "to wear", "category": "food_home", "past_ana": "لبست", "present_ana": "نلبس", "present_nta": "تلبس", "present_hna": "نلبسو", "imperative": "ألبس", "negation_present": "ما نلبسش", "example_darja": "العيد نلبسو القشابية ولا البرنوس", "region_variants": "عام في كل الولايات"},
    {"id": "v_090", "verb_ar": "غسل", "arabizi": "ghsel", "msa_ar": "غسل", "fr": "laver", "en": "to wash", "category": "food_home", "past_ana": "غسلت", "present_ana": "نغسل", "present_nta": "تغسل", "present_hna": "نغسلو", "imperative": "أغسل", "negation_present": "ما نغسلش", "example_darja": "أغسل يديك قبل الماكلة", "region_variants": "عام في كل الولايات"},
    {"id": "v_091", "verb_ar": "نقّى / مسح", "arabizi": "na99a / msa7", "msa_ar": "نظّف / مسح", "fr": "nettoyer", "en": "to clean", "category": "food_home", "past_ana": "نقيت", "present_ana": "ننقي", "present_nta": "تنقي", "present_hna": "ننقيو", "imperative": "نقي", "negation_present": "ما ننقيش", "example_darja": "نقينا الدار قبل رمضان", "region_variants": "عام في كل الولايات"},
    {"id": "v_092", "verb_ar": "سكن", "arabizi": "sken", "msa_ar": "سكن / أقام", "fr": "habiter", "en": "to live / reside", "category": "food_home", "past_ana": "سكنت", "present_ana": "نسكن", "present_nta": "تسكن", "present_hna": "نسكنو", "imperative": "أسكن", "negation_present": "ما نسكنش", "example_darja": "راني ساكن في سطيف وسط المدينة", "region_variants": "عام في كل الولايات"},
    # Social, Culture & Helping
    {"id": "v_093", "verb_ar": "عاون", "arabizi": "3awen", "msa_ar": "ساعد / أعان", "fr": "aider", "en": "to help", "category": "social_culture", "past_ana": "عاونت", "present_ana": "نعاون", "present_nta": "تعاون", "present_hna": "نعاونو", "imperative": "عاوني", "negation_present": "ما نعاونش", "example_darja": "الله يعاونك خويا في خدمتك", "region_variants": "عام في كل الجزائر"},
    {"id": "v_094", "verb_ar": "تلاقى", "arabizi": "tla9a", "msa_ar": "التقى / تقابل", "fr": "se rencontrer", "en": "to meet", "category": "social_culture", "past_ana": "تلاقيت", "present_ana": "نتلاقى", "present_nta": "تتلاقى", "present_hna": "نتلاقاو", "imperative": "تلاقاو", "negation_present": "ما نتلاقاوش", "example_darja": "نتلاقاو العشية عند ساحة أول ماي", "region_variants": "عام في كل الولايات"},
    {"id": "v_095", "verb_ar": "تفاهم", "arabizi": "tfaham", "msa_ar": "تفاهم / اتفق", "fr": "s'entendre / se mettre d'accord", "en": "to agree / get along", "category": "social_culture", "past_ana": "تفاهمت", "present_ana": "نتفاهم", "present_nta": "تتفاهم", "present_hna": "نتفاهمو", "imperative": "تفاهمو", "negation_present": "ما نتفاهموش", "example_darja": "تفاهمنا على السومة والتوصيل", "region_variants": "عام في كل الولايات"},
    {"id": "v_096", "verb_ar": "زغرد", "arabizi": "zaghred", "msa_ar": "زغرد", "fr": "pousser des youyous", "en": "to ululate", "category": "social_culture", "past_ana": "زغردت", "present_ana": "نزغرد", "present_nta": "تزغرد", "present_hna": "نزغردو", "imperative": "زغردي", "negation_present": "ما نزغردش", "example_darja": "زغردت يما كي خرجت نتيجة الباك", "region_variants": "رمز الفرح الجزائري في الأعراس والنجاحات"},
    {"id": "v_097", "verb_ar": "شطح", "arabizi": "chta7", "msa_ar": "رقص", "fr": "danser", "en": "to dance", "category": "social_culture", "past_ana": "شطحت", "present_ana": "نشطح", "present_nta": "تشطح", "present_hna": "نشطحو", "imperative": "أشطح", "negation_present": "ما نشطحش", "example_darja": "فالعرس شطحنا على العلاوي والشاوي", "region_variants": "عام في كل الولايات"},
    {"id": "v_098", "verb_ar": "تشهّى", "arabizi": "tchahha", "msa_ar": "اشتهى", "fr": "avoir envie de (nourriture)", "en": "to crave", "category": "social_culture", "past_ana": "تشهيت", "present_ana": "نتشهى", "present_nta": "تتشهى", "present_hna": "نتشهاو", "imperative": "—", "negation_present": "ما نتشهاش", "example_darja": "تشهيت محاجب سخونين وحارين اليوم", "region_variants": "عام في كل الولايات"},
    # Modern & Tech Darja
    {"id": "v_099", "verb_ar": "برونشا / كونيكتا", "arabizi": "broncha / connecta", "msa_ar": "وصل بالكهرباء / اتصل بالإنترنت", "fr": "brancher / connecter", "en": "to plug in / connect", "category": "tech_modern", "past_ana": "كونيكتيت", "present_ana": "نكونيكتي", "present_nta": "تكونيكتي", "present_hna": "نكونيكتيو", "imperative": "كونيكتي", "negation_present": "ما نكونيكتيش", "example_darja": "الويفي تقطع ما قدرتش نكونيكتي", "region_variants": "دارجة تقنية يومية في كل الولايات"},
    {"id": "v_100", "verb_ar": "بارطاجى", "arabizi": "partaja", "msa_ar": "شارك / نشر", "fr": "partager", "en": "to share", "category": "tech_modern", "past_ana": "بارطاجيت", "present_ana": "نبارطاجي", "present_nta": "تبارطاجي", "present_hna": "نبارطاجيو", "imperative": "بارطاجي", "negation_present": "ما نبارطاجيش", "example_darja": "بارطاجي المشروع مع صحابك باش يستفادو", "region_variants": "دارجة رقمية عامة في الشبكات الاجتماعية"},
]


# ==============================================================================
# 2. CULTURE.JSON ENRICHMENT (Proverbs, Landmarks, Gastronomy, NEW Traditions!)
# ==============================================================================

EXTRA_PROVERBS: List[Dict[str, Any]] = [
    {"id": "prv_042", "text": "اللي فاتك بليلة فاتك بحيلة", "arabizi": "li fatek blila fatek b7ila", "meaning": "صاحب التجربة والخبرة يسبقك دائماً بالحكمة والدراية.", "category": "wisdom", "region": "GENERAL"},
    {"id": "prv_043", "text": "اللي ما يلحقش للعنب يقول قارص", "arabizi": "li ma yelha9ch lel 3neb ygoul 9ares", "meaning": "من يعجز عن تحقيق هدف يبرر فشله بالتقليل من قيمته.", "category": "psychology", "region": "GENERAL"},
    {"id": "prv_044", "text": "اللي بغا العسل يصبر لقريص النحل", "arabizi": "li bgha l3sel yesber l9ris en-n7el", "meaning": "لا نجاح ولا غنيمة دون تعب وصبر وتضحية.", "category": "work", "region": "GENERAL"},
    {"id": "prv_045", "text": "يد وحدة ما تصفقش", "arabizi": "yed wahda ma tseffa9ch", "meaning": "التعاون والعمل الجماعي أساس الإنجاز ولا يستطيع الفرد فعل كل شيء وحده.", "category": "solidarity", "region": "GENERAL"},
    {"id": "prv_046", "text": "الباب اللي يجيك منو الريح سدّو واستريح", "arabizi": "lbab li yjik mennou rri7 seddou w estri7", "meaning": "تجنّب مصادر المشاكل والإزعاج لحفظ راحتك وسلامك النفسي.", "category": "wisdom", "region": "GENERAL"},
    {"id": "prv_047", "text": "مول النية دايماً رابح", "arabizi": "moul en-niya daymen rabe7", "meaning": "صاحب القلب الصافي والنية الطيبة يوفقه الله في النهاية.", "category": "values", "region": "GENERAL"},
    {"id": "prv_048", "text": "كي تشبع الكرش تقول للراس غنّي", "arabizi": "ki techba3 lkerch tgoul lerrass ghanni", "meaning": "عندما تُلبّى الحاجات الأساسية يلتفت الإنسان للرفاهية والفن.", "category": "humor", "region": "GENERAL"},
    {"id": "prv_049", "text": "عصفور في اليد خير من عشرة فوق الشجرة", "arabizi": "3asfour fel yed khir men 3achra fou9 chejra", "meaning": "الشيء المضمون المتاح الآن أفضل من وعود كبيرة غير مؤكدة.", "category": "pragmatism", "region": "GENERAL"},
    {"id": "prv_050", "text": "اللي يحفر حفرة لخوه يطيح فيها", "arabizi": "li ya7fer 7ofra lkhouh yti7 fiha", "meaning": "من يدبّر السوء لغيره ينقلب عليه مكره.", "category": "justice", "region": "GENERAL"},
    {"id": "prv_051", "text": "الدنيا تدور والايام تتبدل", "arabizi": "ed-denya tdour w liyam tetbeddel", "meaning": "لا حال يدوم؛ الدنيا متقلبة فعلى الإنسان التواضع في اليسر والصبر في العسر.", "category": "wisdom", "region": "GENERAL"},
    {"id": "prv_052", "text": "الزين في الدفلى والمرارة في قلبها", "arabizi": "ez-zin fed-defla wel mrara f galbha", "meaning": "المظاهر الخلابة قد تخفي خلفها باطناً صعباً أو مؤذياً.", "category": "warning", "region": "WEST"},
    {"id": "prv_053", "text": "الجمل ما يشوفش حدبتو يشوف غير حدبة خوه", "arabizi": "ej-jmel ma ychoufch 7edbtou", "meaning": "ينشغل الإنسان بعيوب الآخرين وينسى عيوب نفسه.", "category": "psychology", "region": "SOUTH"},
    {"id": "prv_054", "text": "اللي ما عندو كبير يشريلو كبير", "arabizi": "li ma 3andouch kbir yechrilou kbir", "meaning": "الحاجة الدائمة لمشورة الحكماء وأهل الخبرة في العائلة والمجتمع.", "category": "family", "region": "GENERAL"},
    {"id": "prv_055", "text": "الرخيص غالي والغالي رخيص", "arabizi": "er-rkhis ghali wel ghali rkhis", "meaning": "شراء السلعة الرديئة الرخيصة يكلفك أكثر على المدى البعيد من شراء الجيد المتين.", "category": "commerce", "region": "GENERAL"},
    {"id": "prv_056", "text": "ما تبيعش الحوت في البحر", "arabizi": "ma tbi3ch l7out fel b7ar", "meaning": "لا تبرم صفقة أو تعِد بما لم تمتلكه بعد.", "category": "commerce", "region": "CENTER"},
    {"id": "prv_057", "text": "ضرب عصفورين بحجرة وحدة", "arabizi": "dreb 3asfourin b7ajra wahda", "meaning": "تحقيق هدفين مهمين بعمل واحد ذكي.", "category": "pragmatism", "region": "GENERAL"},
    {"id": "prv_058", "text": "سقسي المجرب ولا تسقسي الطبيب", "arabizi": "sa9si lmjerreb wala tsa9si tbib", "meaning": "التجربة العملية الميدانية تمنح معرفة لا تقل أهمية عن النظرية.", "category": "experience", "region": "GENERAL"},
    {"id": "prv_059", "text": "الوقت سيف إذا ما قطعتوش يقطعك", "arabizi": "el wa9t sif", "meaning": "أهمية استغلال الوقت قبل ضياعه.", "category": "work", "region": "GENERAL"},
    {"id": "prv_060", "text": "البعيد عن العين بعيد عن القلب", "arabizi": "lb3id 3al 3in b3id 3al galb", "meaning": "قلة التواصل والبعد الطويل يضعفان الروابط.", "category": "social", "region": "GENERAL"},
    {"id": "prv_061", "text": "اللي دارها بيديه يفكها بسنيه", "arabizi": "li darha byeddih yefekha bsenih", "meaning": "الإنسان مسؤول عن نتائج أفعاله وقراراته المتسرعة.", "category": "responsibility", "region": "GENERAL"},
    {"id": "prv_062", "text": "الخير بالخير والبادي أكرم", "arabizi": "el khir bel khir wel badi akram", "meaning": "الفضل دائماً لمن يبادر بالإحسان والصلح.", "category": "values", "region": "GENERAL"},
    {"id": "prv_063", "text": "الماء يمشي لمجراه", "arabizi": "el ma yemchi lmajrah", "meaning": "الأمور تعود في النهاية إلى أصلها الطبيعي الصحيح.", "category": "wisdom", "region": "EAST"},
    {"id": "prv_064", "text": "الجار قبل الدار والرفيق قبل الطريق", "arabizi": "el jar 9bel ed-dar", "meaning": "اختيار حسن الجوار والصحبة الصالحة أهم من المكان نفسه.", "category": "social", "region": "GENERAL"},
    {"id": "prv_065", "text": "الشمس ما تتغطاش بالغربال", "arabizi": "ech-chems ma tetghattach bel ghorbal", "meaning": "الحقيقة الواضحة الساطعة لا يمكن إخفاؤها بالحجج الواهية.", "category": "truth", "region": "GENERAL"},
    {"id": "prv_066", "text": "الكثرة تغلب الشجاعة", "arabizi": "el kethra teghleb ech-chaja3a", "meaning": "قوة العدد والتنظيم تتفوق على الجهد الفردي المعزول.", "category": "solidarity", "region": "GENERAL"},
    {"id": "prv_067", "text": "اللي خاف سلم", "arabizi": "li khaf slem", "meaning": "الحذر والاحتياط يحميان صاحبهما من المخاطر.", "category": "warning", "region": "GENERAL"},
    {"id": "prv_068", "text": "القلب يعرف خوه", "arabizi": "el galb ya3ref khouh", "meaning": "الأرواح المتشابهة تتآلف وتفهم بعضها بسرعة.", "category": "empathy", "region": "GENERAL"},
    {"id": "prv_069", "text": "الحوت الكبير ياكل الحوت الصغير", "arabizi": "el 7out lekbir yakol es-sghir", "meaning": "في الأسواق غير المنظمة قد يهيمن الكبار على الصغار.", "category": "commerce", "region": "GENERAL"},
    {"id": "prv_070", "text": "الخبزة الحلال فيها البركة", "arabizi": "el khobza l7lal fiha lbaraka", "meaning": "الرزق المكتسب بجهد شريف يبارك الله فيه ولو كان بسيطاً.", "category": "values", "region": "GENERAL"},
    {"id": "prv_071", "text": "تاقربت نـ يماك (قريبة مثل أمك)", "arabizi": "taqerbt n yemmak", "meaning": "تعبير قبائلي وجزائري للتأكيد على دفء القرابة والثقة.", "category": "family", "region": "KABYLIA"},
    {"id": "prv_072", "text": "أدرار ما يتلاقاش مع أدرار بصح بنادم يتلاقى مع بنادم", "arabizi": "adrar ma yetla9ach m3a adrar", "meaning": "الجبال لا تلتقي لكن البشر يلتقون مجدداً، فلا تقطع حبال الود.", "category": "values", "region": "KABYLIA"},
    {"id": "prv_073", "text": "الرزق على ربي والسبب على العبد", "arabizi": "er-rez9 3la rabi wes-seba 3al 3abd", "meaning": "التوكل على الله يقترن بالسعي والعمل الجاد.", "category": "work", "region": "GENERAL"},
    {"id": "prv_074", "text": "طول بالك تاكل البنان", "arabizi": "tawel balek takol lbanane", "meaning": "الصبر والهدوء يقودان لقطف ثمار الجهد.", "category": "patience", "region": "CENTER"},
    {"id": "prv_075", "text": "القناعة كنز ما يفناش", "arabizi": "el 9ana3a kenz ma yefnach", "meaning": "الرضا بما قسمه الله يمنح غنى النفس وراحة البال.", "category": "values", "region": "GENERAL"},
    {"id": "prv_076", "text": "النار تخلف الرماد", "arabizi": "en-nar tkhallef er-rmad", "meaning": "الغضب والخلاف الشديد يترك آثاراً بعد انطفائه، وقد يقال أيضاً عن تباين الأجيال.", "category": "wisdom", "region": "EAST"},
    {"id": "prv_077", "text": "اللي يزرع الريح يحصد العاصفة", "arabizi": "li yezra3 er-ri7 ye7sed l3asifa", "meaning": "من يثير الفتن والمشاكل يجني عواقبها المضاعفة.", "category": "justice", "region": "GENERAL"},
    {"id": "prv_078", "text": "السلف تلف والرد خسارة", "arabizi": "es-selef telef", "meaning": "يُقال مازحاً أو محذّراً من توتر العلاقات بسبب الديون غير المسددة.", "category": "commerce", "region": "GENERAL"},
    {"id": "prv_079", "text": "كلمة حلوة تخرج الحنش من غارو", "arabizi": "kelma 7louwa tkharrej l7nech", "meaning": "اللطف وحسن الكلام يذللان أصعب العقبات.", "category": "communication", "region": "GENERAL"},
    {"id": "prv_080", "text": "الضحك بلا سبب من قلة الأدب", "arabizi": "ed-da7k bla sbab", "meaning": "دعوة للرزانة واحترام المقامات.", "category": "etiquette", "region": "GENERAL"},
    {"id": "prv_081", "text": "الصحراء تربي الرجال على الصبر والكرم", "arabizi": "es-sa7ra trabbi er-rjal", "meaning": "البيئة الصحراوية الجزائرية رمز للضيافة والشهامة والتحمّل.", "category": "heritage", "region": "SOUTH"},
    {"id": "prv_082", "text": "الحر بالغمزة والبرهوش بالدبزة", "arabizi": "el 7or bel ghamza", "meaning": "الذكي اللبيب يفهم بالإشارة الخفيفة دون حاجة للتكرار.", "category": "wisdom", "region": "GENERAL"},
    {"id": "prv_083", "text": "إذا شفت صاحبك عسل ما تلحسوش كامل", "arabizi": "ida cheft sa7bek 3sel", "meaning": "لا تستغل طيبة أصدقائك وكرمهم بشكل مفرط.", "category": "social", "region": "GENERAL"},
    {"id": "prv_084", "text": "البس قدك يواتيك", "arabizi": "elbes 9addek ywatik", "meaning": "عِش على قدر إمكانياتك وتواضع دون تكلّف.", "category": "humility", "region": "GENERAL"},
    {"id": "prv_085", "text": "كي تغيب القطوطة تلعب الفيران", "arabizi": "ki tghib l9atouta tel3ab lfiran", "meaning": "غياب الرقابة والمسؤول يؤدي للفوضى والتسيب.", "category": "management", "region": "GENERAL"},
]

EXTRA_LANDMARKS: List[Dict[str, Any]] = [
    {"id": "lmk_027", "name": "جامع الجزائر الأعظم", "arabizi": "djamaa el djazair", "wilaya": "الجزائر (16)", "category": "architecture", "description": "ثالث أكبر مسجد في العالم وأطول مئذنة في العالم (265 متراً) يطل على خليج الجزائر في المحمدية."},
    {"id": "lmk_028", "name": "حديقة التجارب الحامة", "arabizi": "jardin d'essai el hamma", "wilaya": "الجزائر (16)", "category": "nature", "description": "من أقدم وأجمل الحدائق النباتية في إفريقيا (تأسست 1832) وتضم آلاف الأصناف النباتية النادرة."},
    {"id": "lmk_029", "name": "البريد المركزي (La Grande Poste)", "arabizi": "la grande poste alger", "wilaya": "الجزائر (16)", "category": "architecture", "description": "تحفة معمارية نيو-موريسكية في قلب العاصمة الجزائرية ورمز تاريخي ومعماري بارز."},
    {"id": "lmk_030", "name": "متحف باردو الوطني", "arabizi": "musee du bardo", "wilaya": "الجزائر (16)", "category": "museum", "description": "قصر عثماني يعرض كنوز ما قبل التاريخ والإثنوغرافيا الجزائرية بما فيها ملكة الطوارق تينهنان."},
    {"id": "lmk_031", "name": "قلعة بني حماد (اليونسكو)", "arabizi": "kalaa beni hammad", "wilaya": "المسيلة (28)", "category": "unesco_heritage", "description": "أول عاصمة للدولة الحمادية (1007م) وموقع تراث عالمي لليونسكو بجبال المعاضيد."},
    {"id": "lmk_032", "name": "وادي ميزاب والقصور الخمسة (اليونسكو)", "arabizi": "vallee du mzab ghardaia", "wilaya": "غرداية (47)", "category": "unesco_heritage", "description": "خمسة قصور عتيقة (غرداية، بني يزقن، مليكة، العطف، بونورة) بنظام عمراني ومائي عبقري مصنف عالمياً."},
    {"id": "lmk_033", "name": "قصر المشور", "arabizi": "palais el mechouar", "wilaya": "تلمسان (13)", "category": "heritage", "description": "القصر الملكي التاريخي للدولة الزيانية في قلب تلمسان، تحفة فن العمارة الأندلسية المغاربية."},
    {"id": "lmk_034", "name": "قلعة المنصورة ومئذنتها", "arabizi": "mansourah tlemcen", "wilaya": "تلمسان (13)", "category": "heritage", "description": "معلم أثري شامخ من القرن الرابع عشر بمئذنة مهيبة تشهد على تاريخ تلمسان العريق."},
    {"id": "lmk_035", "name": "مغارات بني عاد", "arabizi": "grottes de beni add", "wilaya": "تلمسان (13)", "category": "nature", "description": "كهوف كلسية ساحرة بعمق 57 متراً تحت الأرض بتشكيلات صواعد ونوازل طبيعية مبهرة."},
    {"id": "lmk_036", "name": "شلالات لوريط", "arabizi": "cascades el ourit", "wilaya": "تلمسان (13)", "category": "nature", "description": "شلالات طبيعية خلابة يتوسطها جسر حديدي تاريخي صممه غوستاف إيفل."},
    {"id": "lmk_037", "name": "ضريح إمدغاسن", "arabizi": "medracen batna", "wilaya": "باتنة (05)", "category": "archaeology", "description": "أقدم ضريح ملكي نوميدي في شمال إفريقيا (القرن 3 ق.م) شاهد على حضارة الأوراس ونوميديا."},
    {"id": "lmk_038", "name": "شرفات غوفي", "arabizi": "balcons de ghoufi", "wilaya": "باتنة (05)", "category": "nature_heritage", "description": "أخدود صخري مذهل تزينه القرى الشاوية الحجرية وبساتين النخيل المعلقة في جبال الأوراس."},
    {"id": "lmk_039", "name": "الضريح الملكي الموريتاني (قبر الرومية)", "arabizi": "tombeau de la chretienne tipaza", "wilaya": "تيبازة (42)", "category": "archaeology", "description": "ضريح ملكي دائري ضخم يعود للملك يوبا الثاني وكليوباترا سيليني يطل على سهل متيجة والبحر."},
    {"id": "lmk_040", "name": "كاب كاربون ويما قورايا", "arabizi": "cap carbon yemma gouraya", "wilaya": "بجاية (06)", "category": "nature", "description": "أعلى منارة طبيعية على البحر المتوسط وقمة جبلية ساحرة تحتضن خليج بجاية."},
    {"id": "lmk_041", "name": "شلالات كفريدة", "arabizi": "cascades de kefrida", "wilaya": "بجاية (06)", "category": "nature", "description": "أعلى شلال في الجزائر (50 متراً) يتدفق وسط غابات خضراء على طريق بجاية-سطيف."},
    {"id": "lmk_042", "name": "جبال جرجرة وتيكجدة", "arabizi": "djurdjura tikjda", "wilaya": "البويرة / تيزي وزو (10/15)", "category": "nature", "description": "سلسلة جبلية شاهقة (قمة لالة خديجة 2308م) ومحطة سياحية جبلية للثلوج والتسلق."},
    {"id": "lmk_043", "name": "جبال الشريعة", "arabizi": "chrea blida", "wilaya": "البليدة (09)", "category": "nature", "description": "الحظيرة الوطنية للشريعة بغابات الأرز الأطلسي والتلفريك السياحي المطل على متيجة."},
    {"id": "lmk_044", "name": "حمام دباغ (المسخوطين)", "arabizi": "hammam debbagh guelma", "wilaya": "قالمة (24)", "category": "nature", "description": "شلالات مائية ساخنة طبيعية تفوق حرارتها 96°م بتشكيلات كلسية نادرة عالمياً."},
    {"id": "lmk_045", "name": "المسرح الروماني بقالمة", "arabizi": "theatre romain guelma", "wilaya": "قالمة (24)", "category": "archaeology", "description": "مسرح روماني محفوظ بعناية يشهد على تاريخ مدينة كالاما القديمة."},
    {"id": "lmk_046", "name": "قصر أحمد باي", "arabizi": "palais ahmed bey constantine", "wilaya": "قسنطينة (25)", "category": "heritage", "description": "تحفة معمارية من القرن 19 بزليج فاخر وحدائق أندلسية ولوحات تاريخية في قلب قسنطينة."},
    {"id": "lmk_047", "name": "جسر سيدي مسيد المعلق", "arabizi": "pont sidi mcid", "wilaya": "قسنطينة (25)", "category": "architecture", "description": "أيقونة مدينة الجسور المعلقة، يرتفع 175 متراً فوق أخدود وادي الرمال."},
    {"id": "lmk_048", "name": "عين الفوارة", "arabizi": "ain el fouara setif", "wilaya": "سطيف (19)", "category": "landmark", "description": "النافورة الشهيرة بقلب مدينة سطيف ورمزها الشعبي الذي يقصده الزوار للشرب من مائها البارد."},
    {"id": "lmk_049", "name": "مدينة جميلة الأثرية (كويكول - اليونسكو)", "arabizi": "djemila cuicul", "wilaya": "سطيف (19)", "category": "unesco_heritage", "description": "مدينة رومانية جبلية كاملة المعالم مصنفة في التراث العالمي لليونسكو بولاية سطيف."},
    {"id": "lmk_050", "name": "بازيليك القديس أوغسطين", "arabizi": "basilique saint augustin annaba", "wilaya": "عنابة (23)", "category": "heritage", "description": "معلم تاريخي ومعماري يطل على آثار هيبون العريقة وخليج عنابة الساحر."},
    {"id": "lmk_051", "name": "بحيرات القالة (تونغا وأوبيرا)", "arabizi": "el kala lac tonga", "wilaya": "الطارف (36)", "category": "nature", "description": "محمية طبيعية رطبة مصنفة دولياً (رامسار) وتشتهر بالمرجان والطيور المهاجرة."},
    {"id": "lmk_052", "name": "الكورنيش الجيجلي والكهوف العجيبة", "arabizi": "corniche jijel grottes merveilleuses", "wilaya": "جيجل (18)", "category": "nature", "description": "طريق ساحلي جبلي من الأجمل في المتوسط مع شواطئ فيروزية والكهوف العجيبة."},
    {"id": "lmk_053", "name": "هضبة أسكرام وجبال الهقار", "arabizi": "assekrem hoggar tamanrasset", "wilaya": "تمنراست (11)", "category": "nature_sahara", "description": "قمة بركانية بارتفاع 2728م تُعرف بأنها من أجمل مواقع شروق وغروب الشمس في العالم."},
    {"id": "lmk_054", "name": "حظيرة طاسيلي ناجر (اليونسكو)", "arabizi": "tassili najjer djanet", "wilaya": "جانت (56)", "category": "unesco_heritage", "description": "أكبر متحف مفتوح للرسوم والنقوش الصخرية ما قبل التاريخ في العالم، مع كثبان سيفار وتادرارت."},
    {"id": "lmk_055", "name": "واحة تاغيت والكثبان الذهبية", "arabizi": "taghit bechar", "wilaya": "بشار (08)", "category": "nature_sahara", "description": "ساحرة الساورة حيث تتعانق أشجار النخيل مع كثبان العرق الغربي الكبير والنقوش الصخرية."},
    {"id": "lmk_056", "name": "واحة بني عباس (جوهرة الساورة)", "arabizi": "beni abbes", "wilaya": "بني عباس (52)", "category": "nature_sahara", "description": "واحة صحراوية ساحرة على شكل عقرب من النخيل تشتهر باحتفالات المولد النبوي والسبّوع."},
    {"id": "lmk_057", "name": "الواحة الحمراء تيميمون والفقارات", "arabizi": "timimoun foggara", "wilaya": "تيميمون (49)", "category": "unesco_heritage", "description": "مدينة القصور الطينية الحمراء ونظام الري التقليدي العبقري بالفقارات المصنف في اليونسكو."},
    {"id": "lmk_058", "name": "متحف نصر الدين دينيه وقصر الدير", "arabizi": "boussaada musee dinet", "wilaya": "المسيلة (28)", "category": "culture", "description": "واحة بوسعادة بوابة الصحراء ومتحف الفنان التشكيلي إتيان (نصر الدين) دينيه."},
    {"id": "lmk_059", "name": "قلعة سانتا كروز وجبل مرجاجو", "arabizi": "santa cruz murdjadjo oran", "wilaya": "وهران (31)", "category": "heritage", "description": "حصن تاريخي يطل على كامل خليج وهران ومينائها من قمة جبل مرجاجو."},
    {"id": "lmk_060", "name": "مسجد سيدي عقبة", "arabizi": "mosquee sidi okba biskra", "wilaya": "بسكرة (07)", "category": "heritage", "description": "من أقدم المساجد في شمال إفريقيا (القرن السابع الميلادي) بواحة سيدي عقبة قرب بسكرة."},
    {"id": "lmk_061", "name": "مدينة القباب وادي سوف", "arabizi": "el oued ville aux mille coupoles", "wilaya": "الوادي (39)", "category": "architecture", "description": "تُلقّب بمدينة الألف قبة بفضل هندستها المعمارية الصحراوية الفريدة وغوط النخيل."},
    {"id": "lmk_062", "name": "الأهرامات الأمازيغية (الأجدار)", "arabizi": "djeddars tiaret", "wilaya": "تيارت (14)", "category": "archaeology", "description": "13 هرماً حجرياً جنائزياً يعود للقرن الرابع والسابع الميلادي بولاية تيارت."},
    {"id": "lmk_063", "name": "آثار مادوروس (مداوروش)", "arabizi": "madaure souk ahras", "wilaya": "سوق أهراس (41)", "category": "archaeology", "description": "المدينة النوميدية الرومانية التي درس فيها القديس أوغسطين وأبوليوس صاحب أول رواية في التاريخ."},
    {"id": "lmk_064", "name": "آثار تيمقاد (اليونسكو)", "arabizi": "timgad thamugadi", "wilaya": "باتنة (05)", "category": "unesco_heritage", "description": "تُلقّب ببومبي إفريقيا، مدينة رومانية مخططة هندسياً بشوارع متعامدة وقوس تراجان الشهير."},
    {"id": "lmk_065", "name": "ساحة الشهداء والقصبة العتيقة (اليونسكو)", "arabizi": "casbah d'alger", "wilaya": "الجزائر (16)", "category": "unesco_heritage", "description": "المدينة التاريخية للجزائر العتيقة بأزقتها المدرّجة وبيوتها البيضاء ذات الوسط الدار وقصورها العثمانية."},
]

EXTRA_GASTRONOMY: List[Dict[str, Any]] = [
    {"id": "food_025", "name": "الشخشوخة البسكرية", "arabizi": "chakhchoukha biskria", "category": "main_dish", "origin": "SOUTH_BISKRA", "description": "رقائق خبز رقيق مسقية بمرقة حمراء حارة بلحم الخروف والحمص والبطاطا، رمز كرم الزيبان."},
    {"id": "food_026", "name": "شخشوخة الظفر القسنطينية", "arabizi": "chakhchoukha constantinoise", "category": "festive_dish", "origin": "EAST_CONSTANTINE", "description": "قطع عجين صغيرة جداً مقطعة بالأصابع ومطهوة على البخار ومسقية بمرق اللحم والحمص والزبدة."},
    {"id": "food_027", "name": "الرشتة العاصمية", "arabizi": "rechta algeroise", "category": "festive_dish", "origin": "CENTER_ALGIERS", "description": "شعيرية رفيعة طازجة مطهوة على البخار مع مرق أبيض بالدجاج واللفت والقرعة والقرفة، طبق الجمعة والأعياد."},
    {"id": "food_028", "name": "المحاجب", "arabizi": "mhajeb / mahdjouba", "category": "street_food", "origin": "PAN_ALGERIAN", "description": "فطائر سميد مورقة محشوة بشكشوكة البصل والطماطم والفلفل الحار، أيقونة أكل الشارع الجزائري."},
    {"id": "food_029", "name": "الكرنتيكا (القرنطيطة)", "arabizi": "karantika / garantita", "category": "street_food", "origin": "WEST_ORAN", "description": "فطيرة دافئة من دقيق الحمص بالكمون والهريسة تُؤكل داخل خبز الباغيت، محبوبة الطلبة والجميع."},
    {"id": "food_030", "name": "شوربة فريك", "arabizi": "chorba frik", "category": "soup", "origin": "PAN_ALGERIAN", "description": "سيدة المائدة الرمضانية الجزائرية بالقمح الأخضر المدخن (الفريك) واللحم والحشيش والنعناع."},
    {"id": "food_031", "name": "البوراك الجزائري", "arabizi": "bourak", "category": "appetizer", "origin": "PAN_ALGERIAN", "description": "أوراق ديول مقرمشة محشوة باللحم المفروم أو التونة أو البطاطا والجبن والبقدونس مع عصرة ليمون."},
    {"id": "food_032", "name": "قلب اللوز (الشامية)", "arabizi": "kalb el louz / chamia", "category": "ramadan_sweet", "origin": "PAN_ALGERIAN", "description": "حلوى رمضان الأولى بالسميد الخشن واللوز وماء الزهر المسقية بالشربات الدافئة."},
    {"id": "food_033", "name": "زلابية بوفاريك", "arabizi": "zlabia boufarik", "category": "ramadan_sweet", "origin": "CENTER_BLIDA", "description": "زلابية ذهبية عريضة مقرمشة ومعسلة تشتهر بها مدينة بوفاريك في سهرات رمضان."},
    {"id": "food_034", "name": "المقروط الجزائري", "arabizi": "makrout", "category": "traditional_sweet", "origin": "PAN_ALGERIAN", "description": "معينات السميد المحشوة بالغرس (عجينة التمر) أو اللوز والمعسلة بماء الزهر، تاج الحلويات التقليدية."},
    {"id": "food_035", "name": "الجوزية القسنطينية", "arabizi": "djouzia constantinoise", "category": "festive_sweet", "origin": "EAST_CONSTANTINE", "description": "نوجة بيضاء فاخرة محضرة بعسل النحل الصافي وحبات الجوز الكاملة، فخر قسنطينة."},
    {"id": "food_036", "name": "الدزيريات", "arabizi": "dziriettes", "category": "festive_sweet", "origin": "CENTER_ALGIERS", "description": "حلوى عاصمية راقية مقروصة على شكل زهرة ومحشوة بعقدة اللوز المعطرة بماء الزهر وقشر الليمون."},
    {"id": "food_037", "name": "القريوش", "arabizi": "griwech", "category": "traditional_sweet", "origin": "PAN_ALGERIAN", "description": "عجين مضفّر مقرمش مقلي ومعسّل ومرشوش بالجلجلان المحمص، مرافق للشاي في الأعياد."},
    {"id": "food_038", "name": "طاجين الحلو (اللحم الحلو)", "arabizi": "lham lahlou", "category": "ramadan_dish", "origin": "PAN_ALGERIAN", "description": "طبق رمضاني فريد يجمع البرقوق المجفف والمشمش والزبيب بماء الزهر والقرفة واللوز."},
    {"id": "food_039", "name": "تيكربابين (العصبان القبائلي)", "arabizi": "tikourbabine", "category": "main_dish", "origin": "KABYLIA", "description": "كرات سميد متبلة بالنعناع والكسبر مطهوة في مرق خضار ولحم دافئ في جبال جرجرة."},
    {"id": "food_040", "name": "آغروم أقران / آغروم لحوال", "arabizi": "aghroum aqourane / lahwal", "category": "bread", "origin": "KABYLIA", "description": "كسرة قبائلية تقليدية بالسميد وزيت الزيتون أو محشوة بالأعشاب الجبلية العطرية."},
    {"id": "food_041", "name": "خبز تاغلة (الملة الصحراوية)", "arabizi": "taguella / mella", "category": "bread", "origin": "SOUTH_HOGGAR", "description": "الخبز التارقي العريق المخبوز تحت الرمل الساخن وجمر الصحراء، يقدم مفتتاً مع مرق ساخن."},
    {"id": "food_042", "name": "الرفيس القسنطيني", "arabizi": "rfiss constantinois", "category": "festive_sweet", "origin": "EAST_CONSTANTINE", "description": "فتات مبسّس مطهو على البخار ومسقي بالزبدة والعسل والحليب وماء الورد ومزين بالجوز."},
    {"id": "food_043", "name": "الروينة والبسيسة", "arabizi": "rouina / bsissa", "category": "traditional_food", "origin": "PAN_ALGERIAN", "description": "دقيق القمح والشعير المحمص والمطحون مع التوابل، يُخلط بالماء أو الزيت والعسل كغذاء طاقوي أصيل."},
    {"id": "food_044", "name": "البوزلوف", "arabizi": "bouzellouf", "category": "festive_dish", "origin": "PAN_ALGERIAN", "description": "طبق عيد الأضحى التقليدي المحضّر من رأس الخروف المشوّط والمطهو بالكمون والثوم والدرسة."},
    {"id": "food_045", "name": "العصبان والدوارة", "arabizi": "osbane / douara", "category": "festive_dish", "origin": "PAN_ALGERIAN", "description": "طبق عائلي تقليدي في عيد الأضحى محشو بالأرز والحمص والنعناع والبهارات في مرق أحمر."},
    {"id": "food_046", "name": "الدوبارة البسكرية", "arabizi": "doubara biskria", "category": "street_food", "origin": "SOUTH_BISKRA", "description": "حمص وفول ساخن مع صلصة طماطم حارة وزيت زيتون وكمون وكسبر، إفطار شتوي شهير ببسكرة."},
    {"id": "food_047", "name": "السفيرية العاصمية", "arabizi": "sfiria", "category": "main_dish", "origin": "CENTER_ALGIERS", "description": "كرات مقرمشة من الخبز والجبن والبيض تُقدّم في مرق أبيض بالدجاج والحمص والقرفة."},
    {"id": "food_048", "name": "الكباب العاصمي", "arabizi": "kebab algerois", "category": "main_dish", "origin": "CENTER_ALGIERS", "description": "بطاطا مقلية متبلة مغمورة في مرق دجاج أبيض بالحمص والبقدونس وعقدة البيض والليمون."},
    {"id": "food_049", "name": "البقلاوة الجزائرية", "arabizi": "baklawa dziria", "category": "festive_sweet", "origin": "PAN_ALGERIAN", "description": "طبقات عجين رقيقة مورّقة محشوة باللوز والجوز ومعسّلة بماء الزهر، سيدة أعراس الجزائر."},
    {"id": "food_050", "name": "المشوك", "arabizi": "mchewek", "category": "traditional_sweet", "origin": "PAN_ALGERIAN", "description": "كرات اللوز الطرية المغلفة برقائق اللوز والمزينة بحبة كرز، حاضرة في كل صينية عيد."},
    {"id": "food_051", "name": "الشاي الصحراوي بالتقليد التارقي", "arabizi": "atay sahraoui", "category": "beverage", "origin": "SOUTH", "description": "طقس ضيافة من ثلاث كؤوس (الأول مر كالحياة، الثاني حلو كالحب، الثالث خفيف كالنسيم) برغوة كثيفة."},
    {"id": "food_052", "name": "المخنفر والمطلوع", "arabizi": "matlou3 / mkhanfer", "category": "bread", "origin": "PAN_ALGERIAN", "description": "الخبز المنزلي الجزائري المخبوز على طاجين الطين أو الحديد، أساسي مع الشوربة والزيتون."},
]

TRADITIONS_LIST: List[Dict[str, Any]] = [
    # Traditional Dress & UNESCO Heritage
    {"id": "trd_001", "name": "الشدة التلمسانية", "arabizi": "chedda tlemcenienne", "category": "traditional_dress", "region": "WEST_TLEMCEN", "unesco": True, "description": "لباس العروس التلمسانية الملكي المرصّع بخيوط الفتلة والجوهر والتاج المخروطي، مصنف في التراث اللامادي لليونسكو (2012)."},
    {"id": "trd_002", "name": "الكاراكو العاصمي", "arabizi": "karakou algerois", "category": "traditional_dress", "region": "CENTER_ALGIERS", "unesco": True, "description": "سترة مخملية مطرزة بخيوط المجبود والفتلة الذهبية تُرتدى مع سروال الشلقة أو المدور في الأعراس العاصمية."},
    {"id": "trd_003", "name": "القندورة القسنطينية (الفرقاني)", "arabizi": "gandoura constantinoise fergani", "category": "traditional_dress", "region": "EAST_CONSTANTINE", "unesco": True, "description": "فستان قطيفة فاخر مطرز يدوياً بخيوط الذهب المجبود، تحفة تراث الشرق الجزائري المصنف عالمياً."},
    {"id": "trd_004", "name": "البلوزة الوهرانية", "arabizi": "blousa wahrania", "category": "traditional_dress", "region": "WEST_ORAN", "unesco": False, "description": "لباس تقليدي أنيق في الغرب الجزائري يتميز بصدر مرصّع بالعقيق والأحجار والزخارف اللامعة."},
    {"id": "trd_005", "name": "الجبة القبائلية", "arabizi": "djebba kabyle / takendourt", "category": "traditional_dress", "region": "KABYLIA", "unesco": False, "description": "فستان ملون زاهٍ مزين بشرائط التطريز الهندسي الأمازيغي والحزام والفوطة وحلي أث يني الفضية."},
    {"id": "trd_006", "name": "الملحفة الشاوية", "arabizi": "melhfa chaouia", "category": "traditional_dress", "region": "EAST_AURES", "unesco": True, "description": "لباس المرأة الأوراسية الفضفاض المشدود بخلال فضي تقليدي وحزام مزركش يعكس عراقة الأوراس."},
    {"id": "trd_007", "name": "الحايك والعجار", "arabizi": "el hayek wel 3jar", "category": "traditional_dress", "region": "CENTER", "unesco": False, "description": "الرداء الأبيض الحريري أو الصوفي التقليدي للجزائريات، رمز الأناقة والوقار التاريخي في القصبة والمدن العتيقة."},
    {"id": "trd_008", "name": "البرنوس الجزائري الوبري", "arabizi": "burnous", "category": "traditional_dress", "region": "PAN_ALGERIAN", "unesco": False, "description": "معطف صوفي أو وبري طويل بغطاء رأس يرمز للهيبة والرجولة والكرم ويُهدى في المناسبات الكبرى."},
    {"id": "trd_009", "name": "القشابية الجلفاوية / المسعدية", "arabizi": "kachabia", "category": "traditional_dress", "region": "HIGH_PLATEAUS", "unesco": False, "description": "رداء شتوي منسوج يدوياً من وبر الإبل وصوف الغنم يقي من برد الهضاب العليا وتشتهر به الجلفة ومسعد."},
    {"id": "trd_010", "name": "تاقلموست (اللثام التارقي)", "arabizi": "tagelmust / cheche", "category": "traditional_dress", "region": "SOUTH_HOGGAR", "unesco": False, "description": "عمامة ولثام طويل بلون النيلة الأزرق يرتديه رجال الطوارق في الهقار والطاسيلي لحماية الوجه والوقار."},
    # Customs, Rituals & Celebrations
    {"id": "trd_011", "name": "التويزة", "arabizi": "twiza", "category": "customs_solidarity", "region": "PAN_ALGERIAN", "unesco": False, "description": "تقليد تضامني عريق يتطوع فيه الجيران وأهل القرية معاً للبناء أو الحصاد أو جني الزيتون أو تحضير الأعراس."},
    {"id": "trd_012", "name": "الوزيعة (ثيمشرط)", "arabizi": "lwzi3a / timechret", "category": "customs_solidarity", "region": "KABYLIA", "unesco": False, "description": "عادة تكافل اجتماعي قبائلية تُذبح فيها الذبائح وتُقسّم بالتساوي على كل عائلات القرية فقيرها وغنيها."},
    {"id": "trd_013", "name": "احتفالات يناير (أمنزو ن يناير)", "arabizi": "yennayer", "category": "celebration", "region": "PAN_ALGERIAN", "unesco": False, "description": "رأس السنة الأمازيغية في 12 جانفي (عطلة وطنية رسمية)، تُحضّر فيه أطباق تقليدية وتُوزّع حلويات التراز على الأطفال."},
    {"id": "trd_014", "name": "السبيبة في جانت", "arabizi": "sebeiba djanet", "category": "celebration", "region": "SOUTH_DJANET", "unesco": True, "description": "مهرجان وطقس سلام تاريخي عريق للطوارق في جانت يمتد عشرة أيام من الرقص والإنشاد، مصنف في اليونسكو (2014)."},
    {"id": "trd_015", "name": "الركب السنوي لسيدي الشيخ", "arabizi": "rakb sidi cheikh", "category": "celebration", "region": "SOUTH_EL_BAYADH", "unesco": True, "description": "تظاهرة ثقافية وروحية سنوية في الأبيض سيدي الشيخ تجمع الفنتازيا والمديح والضيافة، مصنفة في اليونسكو."},
    {"id": "trd_016", "name": "احتفال السبّوع في تيميمون", "arabizi": "sboua timimoun", "category": "celebration", "region": "SOUTH_TIMIMOUN", "unesco": True, "description": "احتفالات المولد النبوي على مدى أسبوع كامل في قصور قورارة بالمديح الديني والأعلام، مصنف في اليونسكو."},
    {"id": "trd_017", "name": "ليلة الحنة وتصديرة العروس", "arabizi": "lilet lhenna w tasdira", "category": "wedding", "region": "PAN_ALGERIAN", "unesco": False, "description": "من أجمل طقوس العرس الجزائري حيث تتألق العروس بسبعة ألبسة تقليدية من مختلف مناطق الوطن وتُخضّب يداها بالحناء."},
    {"id": "trd_018", "name": "العولة السنوية", "arabizi": "el 3oula", "category": "customs_home", "region": "PAN_ALGERIAN", "unesco": False, "description": "تحضير المؤونة السنوية في الصيف (فتل الكسكس والبركوكس، تجفيف الطماطم والفلفل، إعداد الفريك والتوابل)."},
    {"id": "trd_019", "name": "سهرة رمضان والقصرة", "arabizi": "sahret ramdan", "category": "celebration", "region": "PAN_ALGERIAN", "unesco": False, "description": "الاجتماع العائلي بعد التراويح حول صينية الشاي بالنعناع وقلب اللوز والزلابية وألعاب الدومينو والبوڤالة."},
    {"id": "trd_020", "name": "البوڤالة العاصمية", "arabizi": "el bougala", "category": "folklore", "region": "CENTER", "unesco": False, "description": "تراث شعري شفوي نسائي تُلقى فيه أبيات مسجوعة جميلة في سهرات رمضان للتفاؤل والغزل والود."},
    {"id": "trd_021", "name": "الباروك (هدية البركة)", "arabizi": "el barouk", "category": "customs_hospitality", "region": "PAN_ALGERIAN", "unesco": False, "description": "تقليد جزائري لطيف بإهداء الجيران والضيوف نصيباً من حلويات العيد أو العرس أو عمرة العائدين."},
    {"id": "trd_022", "name": "الختان (الطهارة)", "arabizi": "el khitan / tahara", "category": "celebration", "region": "PAN_ALGERIAN", "unesco": False, "description": "احتفال عائلي بهيج يرتدي فيه الطفل البرنوس الأبيض والجبادولي وتُقدّم فيه الطمينة والشاي والزغاريد."},
    {"id": "trd_023", "name": "ليلة 27 من رمضان (صيام الطفل الأول)", "arabizi": "lilet 27 ramdan", "category": "celebration", "region": "PAN_ALGERIAN", "unesco": False, "description": "الاحتفاء بالطفل الذي يصوم أول يوم له بوضعه فوق مائدة مزينة بشربة الشربات والحلويات والتصوير العائلي."},
    {"id": "trd_024", "name": "قهوة الصباح والعصر", "arabizi": "9ahwet sba7 wel 3asser", "category": "customs_hospitality", "region": "PAN_ALGERIAN", "unesco": False, "description": "طقس يومي أساسي في البيوت والمقاهي الجزائرية مع البغرير أو المسمن أو السفنج أو القاطو."},
    {"id": "trd_025", "name": "التبوريضة / الفنتازيا (العلفة)", "arabizi": "fantasia / el baroud", "category": "equestrian", "region": "PAN_ALGERIAN", "unesco": False, "description": "عروض الفروسية التقليدية بالخيل البربرية وإطلاق البارود المتزامن في الأعياد والوعدات."},
    # Music & Performing Arts
    {"id": "trd_026", "name": "الراي الوهراني", "arabizi": "rai algerien", "category": "music", "region": "WEST", "unesco": True, "description": "فن غنائي شعبي جزائري عالمي نشأ في الغرب الجزائري ويعبر عن هموم وأفراح الشباب، مصنف في اليونسكو (2022)."},
    {"id": "trd_027", "name": "المالوف القسنطيني", "arabizi": "malouf constantinois", "category": "music", "region": "EAST_CONSTANTINE", "unesco": False, "description": "الموسيقى الأندلسية العريقة لمدينة قسنطينة وعنابة بآلات العود والرباب والكمان والدف."},
    {"id": "trd_028", "name": "الشعبي العاصمي", "arabizi": "chaabi algerois", "category": "music", "region": "CENTER_ALGIERS", "unesco": False, "description": "فن القصبة الأصيل بآلة الماندول وشعر الملحون، أرسى دعائمه الحاج امحمد العنقة."},
    {"id": "trd_029", "name": "الحوزي والغرناطي التلمساني", "arabizi": "hawzi tlemcenien", "category": "music", "region": "WEST_TLEMCEN", "unesco": False, "description": "طبع موسيقي أندلسي رقيق يجمع الشعر الملحون والمقامات العريقة في تلمسان."},
    {"id": "trd_030", "name": "الإمزاد (الهقار)", "arabizi": "imzad", "category": "music", "region": "SOUTH_HOGGAR", "unesco": True, "description": "آلة موسيقية وترية وحيدة الوتر تعزفها نساء الطوارق حصراً وترافق الشعر والبطولات، مصنفة في اليونسكو (2013)."},
    {"id": "trd_031", "name": "موسيقى الديوان والقناوي", "arabizi": "diwan bechar", "category": "music", "region": "SOUTH_WEST", "unesco": False, "description": "تراث موسيقي روحي وإيقاعي بآلة القمبري والقراقب، يحتضنه المهرجان الوطني للديوان ببشار."},
    {"id": "trd_032", "name": "الغناء الشاوي والقصبة والبندير", "arabizi": "chaoui gasba bendir", "category": "music", "region": "EAST_AURES", "unesco": False, "description": "فن الأوراس الحماسي بإيقاعات البندير والقصبة والرقص الشاوي الأصيل."},
    {"id": "trd_033", "name": "أهليل قورارة", "arabizi": "ahellil du gourara", "category": "music", "region": "SOUTH_TIMIMOUN", "unesco": True, "description": "غناء جماعي شعري زناتي عريق في واحات قورارة وتيميمون، مصنف في التراث العالمي لليونسكو (2008)."},
    {"id": "trd_034", "name": "الشعر الملحون", "arabizi": "el melhoun", "category": "literature", "region": "PAN_ALGERIAN", "unesco": False, "description": "ديوان العرب والدارجة الجزائرية الذي وثّق التاريخ والحكمة والغزل بأبيات خالدة."},
    {"id": "trd_035", "name": "الركروك والعلاوي", "arabizi": "allaoui", "category": "dance", "region": "WEST", "unesco": False, "description": "رقصة رجولية جماعية حماسية في الغرب الجزائري تتميز بحركات الأكتاف المتناغمة مع الزرنة والطبول."},
    # Traditional Crafts
    {"id": "trd_036", "name": "الحلي الفضية لأث يني", "arabizi": "bijoux ath yenni", "category": "crafts", "region": "KABYLIA", "unesco": False, "description": "صياغة الفضة المزينة بالمينا الملونة والمرجان الأحمر في قرى بني يني بولاية تيزي وزو."},
    {"id": "trd_037", "name": "النحاس القسنطيني", "arabizi": "dinanderie constantinoise", "category": "crafts", "region": "EAST_CONSTANTINE", "unesco": False, "description": "فن النقش اليدوي على الصواني وأباريق النحاس والقطارة لتقطير ماء الزهر والورد بقسنطينة."},
    {"id": "trd_038", "name": "زربية بابار وغرداية وجبل عمور", "arabizi": "tapis babar ghardaia", "category": "crafts", "region": "EAST_SOUTH", "unesco": False, "description": "سجاد صوفي يدوي برموز هندسية أمازيغية وألوان طبيعية تشتهر به خنشلة وغرداية والأغواط."},
    {"id": "trd_039", "name": "فخار القبائل والأوراس", "arabizi": "poterie kabyle", "category": "crafts", "region": "KABYLIA_AURES", "unesco": False, "description": "أوانٍ طينية مشكّلة يدوياً ومزخرفة برسومات هندسية قديمة تُستعمل للطبخ وحفظ الماء وزيت الزيتون."},
    {"id": "trd_040", "name": "تقطير ماء الزهر والورد", "arabizi": "ta9tir ma zhar", "category": "crafts", "region": "EAST_CENTER", "unesco": False, "description": "تقليد ربيعي عريق في قسنطينة والبليدة لتقطير أزهار النارنج والورد في القطارة النحاسية."},
    {"id": "trd_041", "name": "نظام الفقارة الصحراوي", "arabizi": "foggara", "category": "heritage_engineering", "region": "SOUTH_ADRAR", "unesco": True, "description": "شبكة قنوات مائية جوفية تقليدية وتوزيع عادل للمياه بـ «كيال الماء» في أدرار وتيميمون، مصنفة في اليونسكو."},
    {"id": "trd_042", "name": "صناعة السروج والجلد التقليدي", "arabizi": "sellerie traditionnelle", "category": "crafts", "region": "HIGH_PLATEAUS", "unesco": False, "description": "سروج خيول مطرزة بالخيط الذهبي والفضي تشتهر بها تيارت والأغواط والبيض والجلفة."},
]


# ==============================================================================
# 3. SLANG, FRANCO-DARJA, MEMES, SOCIETY & KNOWLEDGE KB ENRICHMENTS
# ==============================================================================

EXTRA_SLANG: List[Dict[str, Any]] = [
    {"term": "النية", "arabizi": "en-niya", "meaning": "الصفاء الداخلي وحسن الظن والثقة في الخير.", "type": "cultural_value", "polarity": "POSITIVE"},
    {"term": "قوة", "arabizi": "9owa", "meaning": "رائع جداً ومبهر يفوق التوقعات.", "type": "youth_slang", "polarity": "POSITIVE"},
    {"term": "هبال", "arabizi": "hbal", "meaning": "جميل جداً لدرجة الجنون أو موقف مثير للغاية.", "type": "youth_slang", "polarity": "POSITIVE"},
    {"term": "حطة", "arabizi": "7atta", "meaning": "أناقة لافتة ومظهر راقٍ ومرتّب.", "type": "youth_slang", "polarity": "POSITIVE"},
    {"term": "شيكي", "arabizi": "chiki", "meaning": "التفاخر الزائد أو التصرف بتعالي (يدير الشيكي).", "type": "youth_slang", "polarity": "NEGATIVE"},
    {"term": "طري بيان", "arabizi": "tres bien", "meaning": "ممتاز وجيد جداً.", "type": "everyday", "polarity": "POSITIVE"},
    {"term": "مريڤل", "arabizi": "mrigel", "meaning": "منضبط، منظم، كل شيء على ما يرام.", "type": "everyday", "polarity": "POSITIVE"},
    {"term": "مقلب", "arabizi": "m9alleb", "meaning": "مزاج متعكر أو أمر مقلوب رأساً على عقب.", "type": "everyday", "polarity": "NEGATIVE"},
    {"term": "قافز", "arabizi": "9afez", "meaning": "فطن، ذكي، سريع البديهة، لا ينخدع.", "type": "everyday", "polarity": "POSITIVE"},
    {"term": "فحل", "arabizi": "f7al", "meaning": "شهم، مجتهد، قدير في عمله ومسؤولياته.", "type": "cultural_value", "polarity": "POSITIVE"},
    {"term": "زوالي", "arabizi": "zawali", "meaning": "إنسان بسيط ومكافح على قد حاله.", "type": "social", "polarity": "NEUTRAL"},
    {"term": "قليّل", "arabizi": "9lil", "meaning": "محدود الدخل أو متواضع الحال.", "type": "social", "polarity": "NEUTRAL"},
    {"term": "شبعان", "arabizi": "cheb3an", "meaning": "مكتفٍ أو مترف (وقد تقال لمن لا يعير اهتماماً).", "type": "social", "polarity": "NEUTRAL"},
    {"term": "مسخسخ", "arabizi": "msakhsakh", "meaning": "منهك تماماً من التعب أو غارق في الضحك.", "type": "everyday", "polarity": "NEUTRAL"},
    {"term": "مفحط", "arabizi": "mfahhet", "meaning": "شخص متعب جداً أو بلا مال في نهاية الشهر.", "type": "youth_slang", "polarity": "NEGATIVE"},
    {"term": "مديڤوتي", "arabizi": "mdegouti", "meaning": "محبط، متضايق نفسياً، سئم من الوضع.", "type": "emotion_slang", "polarity": "NEGATIVE"},
    {"term": "مبونكي", "arabizi": "mbonki", "meaning": "عالق في مكانه أو متوقف بلا تقدم.", "type": "youth_slang", "polarity": "NEGATIVE"},
    {"term": "كوليكتيف", "arabizi": "collectif", "meaning": "العمل الجماعي أو سيارة أجرة جماعية.", "type": "everyday", "polarity": "NEUTRAL"},
    {"term": "كلاص", "arabizi": "classe", "meaning": "راقٍ وأنيق ومستوى عالٍ.", "type": "youth_slang", "polarity": "POSITIVE"},
    {"term": "بيان سيوغ", "arabizi": "bien sur", "meaning": "بالتأكيد وبطبيعة الحال.", "type": "everyday", "polarity": "POSITIVE"},
    {"term": "فالصو", "arabizi": "falso", "meaning": "مقلّد أو مزوّر أو غير أصلي.", "type": "commerce_slang", "polarity": "NEGATIVE"},
    {"term": "أوريجينال", "arabizi": "original", "meaning": "أصلي وبجودة مضمونة.", "type": "commerce_slang", "polarity": "POSITIVE"},
    {"term": "دوزيام ما", "arabizi": "deuxieme main", "meaning": "مستعمل بحالة جيدة (كابا أو أوكازيون).", "type": "commerce_slang", "polarity": "NEUTRAL"},
    {"term": "سومة تاع خاوة", "arabizi": "souma ta3 khawa", "meaning": "سعر مخفض وأخوي للزبائن المقربين.", "type": "commerce_slang", "polarity": "POSITIVE"},
    {"term": "بالطاي", "arabizi": "bel taille", "meaning": "بالمقاس المضبوط تماماً.", "type": "commerce_slang", "polarity": "POSITIVE"},
    {"term": "سبيسيال", "arabizi": "special", "meaning": "مميز وخاص عن المعتاد.", "type": "everyday", "polarity": "POSITIVE"},
    {"term": "طوب", "arabizi": "top", "meaning": "في القمة وممتاز للغاية.", "type": "everyday", "polarity": "POSITIVE"},
    {"term": "زيرو", "arabizi": "zero", "meaning": "سيئ جداً ودون المستوى.", "type": "everyday", "polarity": "NEGATIVE"},
    {"term": "كارثة", "arabizi": "karitha", "meaning": "مشكلة كبيرة أو نتيجة سيئة جداً.", "type": "everyday", "polarity": "NEGATIVE"},
    {"term": "صايي", "arabizi": "sayi", "meaning": "انتهى الأمر / خلاص / تمام.", "type": "west_darja", "polarity": "NEUTRAL"},
    {"term": "بلا مزية", "arabizi": "bla mziya", "meaning": "عفواً ولا شكر على واجب.", "type": "politeness", "polarity": "POSITIVE"},
    {"term": "على راسي وعيني", "arabizi": "3la rassi w 3ini", "meaning": "بكل سرور وتقدير وترحاب.", "type": "politeness", "polarity": "POSITIVE"},
    {"term": "ماشي مشكل", "arabizi": "machi mochkel", "meaning": "لا مشكلة إطلاقاً.", "type": "politeness", "polarity": "POSITIVE"},
    {"term": "صحيت بزاف", "arabizi": "sa7it bezzaf", "meaning": "شكراً جزيلاً وبارك الله فيك.", "type": "politeness", "polarity": "POSITIVE"},
    {"term": "ربي يعيشك", "arabizi": "rabi y3aychek", "meaning": "دعاء لطيف بالشكر وطول العمر.", "type": "politeness", "polarity": "POSITIVE"},
    {"term": "ربي يقدرك", "arabizi": "rabi y9adrek", "meaning": "دعاء بالتوفيق والعون في العمل.", "type": "politeness", "polarity": "POSITIVE"},
    {"term": "بصحتك", "arabizi": "bsa7tek", "meaning": "هنيئاً لك (تقال للطعام أو الملابس الجديدة أو النجاح).", "type": "politeness", "polarity": "POSITIVE"},
    {"term": "العقوبة ليك", "arabizi": "la39ouba lik", "meaning": "أتمنى لك نفس الفرحة والنجاح قريباً.", "type": "politeness", "polarity": "POSITIVE"},
    {"term": "تعيش وتزيد", "arabizi": "t3ich w tzid", "meaning": "رد لطيف على الشكر أو الهدية.", "type": "politeness", "polarity": "POSITIVE"},
    {"term": "طريق السلامة", "arabizi": "tri9 selama", "meaning": "تمنّي سفر آمن ووصول بخير.", "type": "politeness", "polarity": "POSITIVE"},
    {"term": "صحا فطورك", "arabizi": "sa7a ftourek", "meaning": "تقال عند الإفطار في رمضان أو بعد وجبة الغداء.", "type": "politeness", "polarity": "POSITIVE"},
    {"term": "صحا سحورك", "arabizi": "sa7a s7ourek", "meaning": "تقال في ليالي رمضان عند وجبة السحور.", "type": "politeness", "polarity": "POSITIVE"},
    {"term": "صحا عيدك", "arabizi": "sa7a 3idek", "meaning": "تهنئة العيد في الجزائر.", "type": "politeness", "polarity": "POSITIVE"},
    {"term": "بالتوفيق والنجاح", "arabizi": "b tawfi9", "meaning": "تمني النجاح في الامتحان أو المشروع.", "type": "politeness", "polarity": "POSITIVE"},
    {"term": "ياسر", "arabizi": "yasser", "meaning": "كثيراً جداً (مشهورة في الشرق الجزائري).", "type": "east_darja", "polarity": "NEUTRAL"},
    {"term": "باهي", "arabizi": "bahi", "meaning": "جميل، حسن، جيد (مشهورة في الشرق والجنوب).", "type": "east_darja", "polarity": "POSITIVE"},
    {"term": "غايا", "arabizi": "ghaya", "meaning": "بخير وممتاز ورائع (مشهورة في الغرب الجزائري).", "type": "west_darja", "polarity": "POSITIVE"},
    {"term": "شوالا", "arabizi": "chwala", "meaning": "ماذا / ما هذا؟ (مشهورة في الغرب الجزائري).", "type": "west_darja", "polarity": "NEUTRAL"},
    {"term": "واشنو", "arabizi": "wachnou", "meaning": "ما هذا / ماذا؟ (الوسط الجزائري).", "type": "center_darja", "polarity": "NEUTRAL"},
    {"term": "واشنهي", "arabizi": "wachnhi", "meaning": "ما هي / ما الأمر؟ (الشرق الجزائري).", "type": "east_darja", "polarity": "NEUTRAL"},
    {"term": "دروك / ضرك", "arabizi": "dork / drk", "meaning": "الآن / في هذه اللحظة.", "type": "everyday", "polarity": "NEUTRAL"},
    {"term": "بكري", "arabizi": "bekri", "meaning": "مبكراً أو في الزمن القديم.", "type": "everyday", "polarity": "NEUTRAL"},
    {"term": "من بكري", "arabizi": "men bekri", "meaning": "منذ زمن طويل / منذ وقت باكر.", "type": "everyday", "polarity": "NEUTRAL"},
    {"term": "على غفلة", "arabizi": "3la ghafla", "meaning": "فجأة ودون سابق إنذار.", "type": "everyday", "polarity": "NEUTRAL"},
    {"term": "بالزربة", "arabizi": "bezzarba", "meaning": "بسرعة فائقة وعجلة.", "type": "everyday", "polarity": "NEUTRAL"},
    {"term": "غير بالعقل", "arabizi": "ghir bel 3a9el", "meaning": "بهدوء وتروٍّ وعدم تسرع.", "type": "everyday", "polarity": "POSITIVE"},
    {"term": "شوية شوية", "arabizi": "chwiya chwiya", "meaning": "تدريجياً خطوة بخطوة.", "type": "everyday", "polarity": "NEUTRAL"},
    {"term": "كاش جديد", "arabizi": "kach jdid", "meaning": "هل هناك أخبار أو منتجات جديدة؟", "type": "everyday", "polarity": "NEUTRAL"},
    {"term": "لاباس الحمد لله", "arabizi": "labas hamdoulah", "meaning": "بخير والحمد لله.", "type": "everyday", "polarity": "POSITIVE"},
    {"term": "مازال الحال", "arabizi": "mazal l7al", "meaning": "لا يزال الوقت مبكراً ولم يفت الأوان.", "type": "everyday", "polarity": "NEUTRAL"},
    {"term": "الدزاير زينة", "arabizi": "dzayer zina", "meaning": "الجزائر جميلة ومتنوعة.", "type": "cultural_value", "polarity": "POSITIVE"},
    {"term": "حرّاقي", "arabizi": "7arragui", "meaning": "شخص متسرع يتجاوز الطابور أو الإشارة.", "type": "youth_slang", "polarity": "NEGATIVE"},
    {"term": "معريفة", "arabizi": "ma3rifa", "meaning": "وساطة أو علاقات شخصية.", "type": "social", "polarity": "NEGATIVE"},
    {"term": "شان", "arabizi": "chan", "meaning": "قيمة ومكانة وهيبة (عندو الشان).", "type": "cultural_value", "polarity": "POSITIVE"},
    {"term": "همة", "arabizi": "hemma", "meaning": "أناقة ورفعة وذوق رفيع (الهمة والشان).", "type": "cultural_value", "polarity": "POSITIVE"},
    {"term": "قصر راسو", "arabizi": "9asser rassou", "meaning": "شخص هادئ لا يدخل في المشاكل أو متفهم.", "type": "everyday", "polarity": "POSITIVE"},
    {"term": "طاح المورال", "arabizi": "tah lmoral", "meaning": "انخفضت المعنويات وشعر بالإحباط.", "type": "emotion_slang", "polarity": "NEGATIVE"},
    {"term": "طلع المورال", "arabizi": "tla3 lmoral", "meaning": "ارتفعت المعنويات وتجدد الحماس.", "type": "emotion_slang", "polarity": "POSITIVE"},
    {"term": "في الصواب", "arabizi": "fes-swab", "meaning": "كلام حكيم وفي محله تماماً.", "type": "cultural_value", "polarity": "POSITIVE"},
    {"term": "تاع الصح", "arabizi": "ta3 essa7", "meaning": "حقيقي وجدي 100%.", "type": "everyday", "polarity": "POSITIVE"},
]

EXTRA_FRANCO_DARJA: List[Dict[str, Any]] = [
    {"darja_ar": "كونجي", "arabizi": "conge", "fr_origin": "congé", "category": "work", "meaning_ar": "عطلة عمل سنوية", "example": "راني في كونجي هاد السمانة"},
    {"darja_ar": "فورماسيون", "arabizi": "formation", "fr_origin": "formation", "category": "education", "meaning_ar": "دورة تكوينية أو تدريب", "example": "درت فورماسيون في البرمجة"},
    {"darja_ar": "دوسي", "arabizi": "dossier", "fr_origin": "dossier", "category": "admin", "meaning_ar": "ملف إداري", "example": "دفعت الدوسي فالبلدية"},
    {"darja_ar": "ليغاليزاسيون", "arabizi": "legalisation", "fr_origin": "légalisation", "category": "admin", "meaning_ar": "المصادقة على الوثائق", "example": "رحت ندير ليغاليزاسيون للديبلوم"},
    {"darja_ar": "كاشي", "arabizi": "cachet", "fr_origin": "cachet", "category": "admin", "meaning_ar": "ختم رسمي", "example": "الورقة لازم يكون فيها كاشي"},
    {"darja_ar": "فيرسمون", "arabizi": "versement", "fr_origin": "versement", "category": "finance", "meaning_ar": "دفع أو تحويل مالي", "example": "درتلك فيرسمون في بريدي موب"},
    {"darja_ar": "فاكتور", "arabizi": "facture", "fr_origin": "facture", "category": "commerce", "meaning_ar": "فاتورة شراء أو خدمات", "example": "ابعثلي الفاكتور مع السلعة"},
    {"darja_ar": "غارونتي", "arabizi": "garantie", "fr_origin": "garantie", "category": "commerce", "meaning_ar": "ضمان المنتوج", "example": "التيليفون فيه غارونتي عام"},
    {"darja_ar": "أوكازيون", "arabizi": "occasion", "fr_origin": "occasion", "category": "commerce", "meaning_ar": "فرصة جيدة أو منتج مستعمل", "example": "شريت طوموبيل أوكازيون نقية"},
    {"darja_ar": "ريزو", "arabizi": "reseau", "fr_origin": "réseau", "category": "tech", "meaning_ar": "شبكة الهاتف أو الإنترنت", "example": "ماكانش ريزو هنا"},
    {"darja_ar": "تشارجي", "arabizi": "chargi", "fr_origin": "charger", "category": "tech", "meaning_ar": "شحن البطارية أو تحميل ملف", "example": "تشارجي التيليفون قبل ما تخرج"},
    {"darja_ar": "تيليشارجي", "arabizi": "telechargi", "fr_origin": "télécharger", "category": "tech", "meaning_ar": "تنزيل تطبيق أو ملف", "example": "تيليشارجي تطبيق بريدي موب"},
    {"darja_ar": "نسكاني", "arabizi": "nscani", "fr_origin": "scanner", "category": "tech", "meaning_ar": "مسح وثيقة ضوئياً", "example": "نسكاني لاكارط ونبعثهالك"},
    {"darja_ar": "نامبريمي", "arabizi": "nimprimi", "fr_origin": "imprimer", "category": "tech", "meaning_ar": "طباعة وثيقة", "example": "رحت للسيبار نامبريمي الدوسي"},
    {"darja_ar": "لاريت", "arabizi": "l'arret", "fr_origin": "arrêt de bus", "category": "transport", "meaning_ar": "موقف الحافلة", "example": "راني نستناك في لاريت"},
    {"darja_ar": "ترامواي", "arabizi": "tramway", "fr_origin": "tramway", "category": "transport", "meaning_ar": "قطار الترامواي الحضري", "example": "نركب الترامواي من باب الزوار"},
    {"darja_ar": "كارط غريز", "arabizi": "carte grise", "fr_origin": "carte grise", "category": "admin", "meaning_ar": "البطاقة الرمادية للسيارة", "example": "بدلت الكارط غريز في الدائرة"},
    {"darja_ar": "بيرمي", "arabizi": "permis", "fr_origin": "permis de conduire", "category": "admin", "meaning_ar": "رخصة السياقة", "example": "عندي الكرينو تاع البيرمي غدوة"},
    {"darja_ar": "كونترول تيكنيك", "arabizi": "controle technique", "fr_origin": "contrôle technique", "category": "transport", "meaning_ar": "المراقبة التقنية للسيارات", "example": "لازم ندير كونترول تيكنيك هاد الشهر"},
    {"darja_ar": "ميكانيسيان", "arabizi": "mecanicien", "fr_origin": "mécanicien", "category": "work", "meaning_ar": "ميكانيكي سيارات", "example": "ديت الطوموبيل للميكانيسيان"},
    {"darja_ar": "فارماسي", "arabizi": "pharmacie", "fr_origin": "pharmacie", "category": "health", "meaning_ar": "صيدلية", "example": "جبت الدواء من الفارماسي ببطاقة الشفاء"},
    {"darja_ar": "رونديفو", "arabizi": "rendez-vous", "fr_origin": "rendez-vous", "category": "everyday", "meaning_ar": "موعد محدد", "example": "عندي رونديفو عند الطبيب على العشرة"},
    {"darja_ar": "فاك", "arabizi": "fac", "fr_origin": "faculté", "category": "education", "meaning_ar": "الكلية / الجامعة", "example": "راني رايح للفاك عندي كور"},
    {"darja_ar": "كور", "arabizi": "cours", "fr_origin": "cours", "category": "education", "meaning_ar": "محاضرة أو درس", "example": "الكور تاع اليوم كان ساهل"},
    {"darja_ar": "تي دي", "arabizi": "td", "fr_origin": "travaux dirigés", "category": "education", "meaning_ar": "أعمال موجهة بالجامعة", "example": "عندي حصة تي دي غدوة الصباح"},
    {"darja_ar": "ستاج", "arabizi": "stage", "fr_origin": "stage", "category": "work", "meaning_ar": "تربص ميداني", "example": "راني ندير ستاج في سوناطراك"},
    {"darja_ar": "ميموار", "arabizi": "memoire", "fr_origin": "mémoire", "category": "education", "meaning_ar": "مذكرة تخرج جامعية", "example": "قريب نكمل الميموار تاع الماستر"},
    {"darja_ar": "سوتنونس", "arabizi": "soutenance", "fr_origin": "soutenance", "category": "education", "meaning_ar": "مناقشة مذكرة التخرج", "example": "مبروك عليك السوتنونس"},
    {"darja_ar": "بورس", "arabizi": "bourse", "fr_origin": "bourse", "category": "education", "meaning_ar": "المنحة الجامعية", "example": "دخلت البورس فـ CCP"},
    {"darja_ar": "سيتي", "arabizi": "cite", "fr_origin": "cité universitaire / quartier", "category": "everyday", "meaning_ar": "إقامة جامعية أو حي سكني", "example": "راني ساكن في سيتي 500 مسكن"},
    {"darja_ar": "باطيما", "arabizi": "batima", "fr_origin": "bâtiment", "category": "everyday", "meaning_ar": "عمارة سكنية", "example": "باطيما ب الطابق الثالث"},
    {"darja_ar": "كوارتيي", "arabizi": "quartier", "fr_origin": "quartier", "category": "everyday", "meaning_ar": "حي أو حومة", "example": "الكوارتيي تاعنا هادئ بزاف"},
    {"darja_ar": "بالكون", "arabizi": "balcon", "fr_origin": "balcon", "category": "home", "meaning_ar": "شرفة المنزل", "example": "قعدنا فالبالكون نشربو أتاي"},
    {"darja_ar": "كوزينة", "arabizi": "kouzina", "fr_origin": "cuisine", "category": "home", "meaning_ar": "المطبخ", "example": "الريحة تاع الشوربة معمرة الكوزينة"},
    {"darja_ar": "طابلة", "arabizi": "tabla", "fr_origin": "table", "category": "home", "meaning_ar": "طاولة", "example": "حط الفطور فوق الطابلة"},
    {"darja_ar": "فريجيدار", "arabizi": "frigidaire", "fr_origin": "frigidaire", "category": "home", "meaning_ar": "ثلاجة", "example": "جبد الماء البارد من الفريجيدار"},
    {"darja_ar": "كليماتيزور", "arabizi": "climatiseur", "fr_origin": "climatiseur", "category": "home", "meaning_ar": "مكيف هواء", "example": "شعل الكليماتيزور راهو الصهد"},
    {"darja_ar": "شوفاج", "arabizi": "chauffage", "fr_origin": "chauffage", "category": "home", "meaning_ar": "مدفأة", "example": "الشتا دخلت لازم نشعلو الشوفاج"},
    {"darja_ar": "تريسيان", "arabizi": "tricien", "fr_origin": "électricien", "category": "work", "meaning_ar": "كهربائي", "example": "عيطنا للتريسيان يصلح البريزة"},
    {"darja_ar": "بلومبيي", "arabizi": "plombier", "fr_origin": "plombier", "category": "work", "meaning_ar": "رصاص / سباك", "example": "البلومبيي سقم العين"},
    {"darja_ar": "بريكولاج", "arabizi": "bricolage", "fr_origin": "bricolage", "category": "work", "meaning_ar": "أشغال يدوية وإصلاحات منزلية", "example": "نهار الجمعة ندير شوية بريكولاج فالدار"},
    {"darja_ar": "كادو", "arabizi": "cadeau", "fr_origin": "cadeau", "category": "social", "meaning_ar": "هدية", "example": "شريت كادو ليما في عيد الأم"},
    {"darja_ar": "سوربريز", "arabizi": "surprise", "fr_origin": "surprise", "category": "social", "meaning_ar": "مفاجأة", "example": "دارولي سوربريز هايلة"},
    {"darja_ar": "بروبلام", "arabizi": "probleme", "fr_origin": "problème", "category": "everyday", "meaning_ar": "مشكلة", "example": "ماكان حتى بروبلام خويا"},
    {"darja_ar": "سوليسيون", "arabizi": "solution", "fr_origin": "solution", "category": "everyday", "meaning_ar": "حل", "example": "لازم نلقاو سوليسيون سريعة"},
    {"darja_ar": "ديسيزيون", "arabizi": "decision", "fr_origin": "décision", "category": "everyday", "meaning_ar": "قرار", "example": "خذيت ديسيزيون نبدا مشروعي"},
    {"darja_ar": "بروجي", "arabizi": "projet", "fr_origin": "projet", "category": "work", "meaning_ar": "مشروع", "example": "راني نخدم على بروجي تاع ذكاء اصطناعي"},
    {"darja_ar": "كليون", "arabizi": "client", "fr_origin": "client", "category": "commerce", "meaning_ar": "زبون", "example": "الكليون دايماً عندو الحق"},
    {"darja_ar": "كوليس", "arabizi": "colis", "fr_origin": "colis", "category": "commerce", "meaning_ar": "طرد بريدي أو شحنة", "example": "الكوليس راهو في مكتب ياليدين"},
    {"darja_ar": "ستوك", "arabizi": "stock", "fr_origin": "stock", "category": "commerce", "meaning_ar": "مخزون البضاعة", "example": "مازال كاين ستوك في اللون الأسود"},
    {"darja_ar": "برومو", "arabizi": "promo", "fr_origin": "promotion", "category": "commerce", "meaning_ar": "تخفيض وعرض خاص", "example": "درنا برومو كبيرة بمناسبة العيد"},
    {"darja_ar": "فري", "arabizi": "frais", "fr_origin": "frais", "category": "commerce", "meaning_ar": "مصاريف أو طازج", "example": "شحال لي فري تاع التوصيل؟"},
    {"darja_ar": "كاليتي", "arabizi": "qualite", "fr_origin": "qualité", "category": "commerce", "meaning_ar": "الجودة والنوعية", "example": "الكاليتي تاع هاد السلعة توب"},
    {"darja_ar": "مودال", "arabizi": "modele", "fr_origin": "modèle", "category": "commerce", "meaning_ar": "طراز أو تصميم", "example": "ورّيلي المودال الجديد"},
    {"darja_ar": "ماركة", "arabizi": "marque", "fr_origin": "marque", "category": "commerce", "meaning_ar": "علامة تجارية", "example": "واش من ماركة هاد السبردينة؟"},
]

EXTRA_MEMES: List[Dict[str, Any]] = [
    {"id": "meme_031", "phrase": "عاشور العاشر", "arabizi": "achour el acher", "origin": "سلسلة السلطان عاشور العاشر", "category": "tv_comedy", "sentiment": "POSITIVE", "intent": "CASUAL_CHAT", "meaning": "أشهر مسلسل كوميدي تاريخي جزائري ومصدر لعشرات الجمل المتداولة.", "tags": ["achour10", "comedy"]},
    {"id": "meme_032", "phrase": "الباجوري ما يفوتش", "arabizi": "el bajouri ma yfoutch", "origin": "السلطان عاشور العاشر", "category": "tv_comedy", "sentiment": "NEUTRAL", "intent": "CASUAL_CHAT", "meaning": "تعبير ساخر عن الدهاء والمناورة الذكية.", "tags": ["achour10", "comedy"]},
    {"id": "meme_033", "phrase": "وان تو ثري فيفا لالجيري", "arabizi": "one two three viva l'algerie", "origin": "الأهازيج الشعبية وكرة القدم الجزائرية", "category": "football", "sentiment": "POSITIVE", "intent": "GREETING", "meaning": "النشيد الجماهيري الأشهر للجزائريين في الملاعب والاحتفالات العالمية.", "tags": ["football", "national_pride"]},
    {"id": "meme_034", "phrase": "معاك يا الخضرا ديري حالة", "arabizi": "m3ak ya lkhadra diri 7ala", "origin": "تشجيع المنتخب الوطني الجزائري", "category": "football", "sentiment": "POSITIVE", "intent": "CASUAL_CHAT", "meaning": "هتاف حماسي لدعم محاربي الصحراء في البطولات القارية والعالمية.", "tags": ["football", "enthusiasm"]},
    {"id": "meme_035", "phrase": "الباهية وهران", "arabizi": "el bahia wahran", "origin": "الثقافة الشعبية والأغنية الوهرانية", "category": "regional_pride", "sentiment": "POSITIVE", "intent": "CASUAL_CHAT", "meaning": "اللقب المحبّب لمدينة وهران الجميلة.", "tags": ["oran", "pride"]},
    {"id": "meme_036", "phrase": "سيرتا أم الحواضر", "arabizi": "cirta constantine", "origin": "تراث قسنطينة التاريخي", "category": "regional_pride", "sentiment": "POSITIVE", "intent": "CASUAL_CHAT", "meaning": "تعبير فخر بتاريخ قسنطينة وعراقة جسورها.", "tags": ["constantine", "pride"]},
    {"id": "meme_037", "phrase": "دير النية ومشي", "arabizi": "dir niya w emchi", "origin": "الثقافة اليومية الجزائرية", "category": "street_wisdom", "sentiment": "POSITIVE", "intent": "CASUAL_CHAT", "meaning": "دعوة للتفاؤل والإقدام بحسن نية.", "tags": ["optimism", "street"]},
    {"id": "meme_038", "phrase": "كي تكون النية صافية", "arabizi": "ki tkoun niya safya", "origin": "الخطاب الاجتماعي الجزائري", "category": "street_wisdom", "sentiment": "POSITIVE", "intent": "CASUAL_CHAT", "meaning": "التأكيد على أن الصدق يفتح الأبواب المغلقة.", "tags": ["values"]},
    {"id": "meme_039", "phrase": "خليها على ربي", "arabizi": "khalliha 3la rabi", "origin": "التعبير الشعبي الجزائري", "category": "street_wisdom", "sentiment": "NEUTRAL", "intent": "CASUAL_CHAT", "meaning": "التوكل على الله عند الصعاب أو تعقّد الأمور.", "tags": ["patience"]},
    {"id": "meme_040", "phrase": "رانا فيها غير بالقدر", "arabizi": "rana fiha ghir bel 9adr", "origin": "التعبير الشعبي الجزائري", "category": "street_wisdom", "sentiment": "POSITIVE", "intent": "CASUAL_CHAT", "meaning": "التعامل بالاحترام المتبادل وحفظ الكرامة.", "tags": ["respect"]},
    {"id": "meme_041", "phrase": "السيركولاسيون تاع الصباح", "arabizi": "la circulation ta3 sba7", "origin": "يوميات المدن الجزائرية", "category": "everyday_humor", "sentiment": "NEGATIVE", "intent": "CASUAL_CHAT", "meaning": "شكوى ساخرة مألوفة من الازدحام المروري الصباحي.", "tags": ["traffic", "humor"]},
    {"id": "meme_042", "phrase": "السستم طايح", "arabizi": "le systeme tayeh", "origin": "يوميات الإدارة والبريد", "category": "everyday_humor", "sentiment": "NEGATIVE", "intent": "COMPLAINT", "meaning": "عبارة ساخرة شهيرة عند توقف الشبكة في مكتب إداري أو بريد.", "tags": ["admin", "humor"]},
    {"id": "meme_043", "phrase": "ولّي غدوة", "arabizi": "welli ghodwa", "origin": "كوميديا البيروقراطية", "category": "everyday_humor", "sentiment": "NEGATIVE", "intent": "COMPLAINT", "meaning": "تعبير ساخر عن تأجيل المعاملات الإدارية.", "tags": ["admin", "humor"]},
    {"id": "meme_044", "phrase": "هاك الكوشي", "arabizi": "hak el kouchi", "origin": "كوميديا التلفزيون الجزائري", "category": "tv_comedy", "sentiment": "NEUTRAL", "intent": "CASUAL_CHAT", "meaning": "عبارة ساخرة تقال عند إلقاء مهمة غير متوقعة على أحدهم.", "tags": ["comedy"]},
    {"id": "meme_045", "phrase": "الحاجة لي تروح ما توليش", "arabizi": "lhaja li trouh ma twellich", "origin": "الأغنية الشعبية", "category": "music_quote", "sentiment": "NEUTRAL", "intent": "CASUAL_CHAT", "meaning": "تذكير بقيمة الفرص والزمن قبل فوات الأوان.", "tags": ["chaabi", "wisdom"]},
    {"id": "meme_046", "phrase": "يا الرايح وين مسافر", "arabizi": "ya rayah win msafer", "origin": "أغنية دحمان الحراشي الخالدة", "category": "music_quote", "sentiment": "NEUTRAL", "intent": "CASUAL_CHAT", "meaning": "أشهر قصيدة شعبية جزائرية عن الغربة والحنين للوطن.", "tags": ["chaabi", "classic"]},
    {"id": "meme_047", "phrase": "سبحان الله يا لطيف", "arabizi": "sobhan allah ya latif", "origin": "التعبير الدارجي للدهشة", "category": "reaction", "sentiment": "NEUTRAL", "intent": "CASUAL_CHAT", "meaning": "عبارة دهشة واستغراب من موقف عجيب أو خبر صادم.", "tags": ["surprise"]},
    {"id": "meme_048", "phrase": "صحا ليكيب", "arabizi": "sa7a l'equipe", "origin": "الشباب الجزائري", "category": "greeting", "sentiment": "POSITIVE", "intent": "GREETING", "meaning": "تحية ودّية جماعية للأصدقاء وفريق العمل.", "tags": ["youth", "greeting"]},
    {"id": "meme_049", "phrase": "بون كوراج الخاوة", "arabizi": "bon courage lkhawa", "origin": "الشباب الجزائري", "category": "encouragement", "sentiment": "POSITIVE", "intent": "GREETING", "meaning": "تشجيع أخوي حار عند العمل أو الامتحانات.", "tags": ["youth", "support"]},
    {"id": "meme_050", "phrase": "الشتا والمحاجب", "arabizi": "ech-chta wel mhajeb", "origin": "الثقافة الشتوية الجزائرية", "category": "everyday_humor", "sentiment": "POSITIVE", "intent": "CASUAL_CHAT", "meaning": "ثنائي جزائري شهير يرتبط بأول قطرات المطر في الخريف والشتاء.", "tags": ["food", "weather"]},
    {"id": "meme_051", "phrase": "عقلية ديزاد", "arabizi": "3a9liya dz", "origin": "ثقافة الإنترنت الجزائرية", "category": "identity", "sentiment": "POSITIVE", "intent": "CASUAL_CHAT", "meaning": "الأسلوب الجزائري الذكي والمبتكر والساخر في التعامل مع الحياة.", "tags": ["identity", "dz"]},
    {"id": "meme_052", "phrase": "سيرفيس خمس نجوم", "arabizi": "service 5 etoiles", "origin": "التجارة الإلكترونية والمدح", "category": "commerce", "sentiment": "POSITIVE", "intent": "CASUAL_CHAT", "meaning": "مدح للخدمة الراقية وسرعة التوصيل (وقد يُستخدم ساخراً مع مؤشرات الفشل).", "tags": ["commerce", "praise"]},
]

EXTRA_TAMAZIGHT: List[Dict[str, Any]] = [
    {"term": "أزول فلاون", "latin": "azul fellawen", "variant": "Kabyle/Pan-Amazigh", "meaning_ar": "السلام عليكم / مرحباً بكم جميعاً", "category": "greeting"},
    {"term": "أمازيغية", "latin": "tamazight", "variant": "Pan-Amazigh", "meaning_ar": "اللغة الأمازيغية (لغة وطنية ورسمية في الجزائر)", "category": "identity"},
    {"term": "ثانميرث أتاس", "latin": "tanemmirt atas", "variant": "Kabyle", "meaning_ar": "شكراً جزيلاً جداً", "category": "gratitude"},
    {"term": "أولي", "latin": "ul", "variant": "Pan-Amazigh", "meaning_ar": "القلب", "category": "body_emotion"},
    {"term": "ثايري", "latin": "tayri", "variant": "Pan-Amazigh", "meaning_ar": "المحبة / العشق", "category": "emotion"},
    {"term": "ثومرث", "latin": "tumert", "variant": "Pan-Amazigh", "meaning_ar": "الفرح / السعادة", "category": "emotion"},
    {"term": "ثالمست", "latin": "talwit", "variant": "Pan-Amazigh", "meaning_ar": "السلام / السكينة", "category": "values"},
    {"term": "ثيدت", "latin": "tidet", "variant": "Pan-Amazigh", "meaning_ar": "الحقيقة / الصدق", "category": "values"},
    {"term": "أوال", "latin": "awal", "variant": "Pan-Amazigh", "meaning_ar": "الكلمة / القول / الحديث", "category": "language"},
    {"term": "أذليس", "latin": "adlis", "variant": "Pan-Amazigh", "meaning_ar": "الكتاب", "category": "education"},
    {"term": "أغارباز", "latin": "agherbaz", "variant": "Pan-Amazigh", "meaning_ar": "المدرسة", "category": "education"},
    {"term": "ثاسداويث", "latin": "tasdawit", "variant": "Pan-Amazigh", "meaning_ar": "الجامعة", "category": "education"},
    {"term": "أسلماد", "latin": "aselmad", "variant": "Pan-Amazigh", "meaning_ar": "الأستاذ / المعلم", "category": "education"},
    {"term": "أبريد", "latin": "abrid", "variant": "Kabyle/Chaoui", "meaning_ar": "الطريق / السبيل", "category": "geography"},
    {"term": "ثاغزوث", "latin": "taghzut", "variant": "Kabyle/Chaoui", "meaning_ar": "السهل / البستان", "category": "geography"},
    {"term": "أقني", "latin": "agni", "variant": "Kabyle", "meaning_ar": "الهضبة / الساحة المرتفعة", "category": "geography"},
    {"term": "ثيزيري", "latin": "tiziri", "variant": "Pan-Amazigh", "meaning_ar": "البدر / ضوء القمر", "category": "nature"},
    {"term": "أدفيل", "latin": "adfel", "variant": "Pan-Amazigh", "meaning_ar": "الثلج", "category": "weather"},
    {"term": "أكفور / أنزار", "latin": "anzar", "variant": "Pan-Amazigh", "meaning_ar": "المطر / الغيث", "category": "weather"},
    {"term": "أضو", "latin": "adu", "variant": "Pan-Amazigh", "meaning_ar": "الريح / الهواء", "category": "weather"},
    {"term": "ثاكسوث / ثاجرا", "latin": "tasekla", "variant": "Pan-Amazigh", "meaning_ar": "الأدب", "category": "culture"},
    {"term": "إيزلان", "latin": "izlan", "variant": "Chaoui/Kabyle", "meaning_ar": "الأشعار والأغاني التراثية", "category": "culture"},
    {"term": "أقزون", "latin": "aqjun", "variant": "Kabyle", "meaning_ar": "الكلب", "category": "animals"},
    {"term": "أمشيش", "latin": "amchich", "variant": "Pan-Amazigh", "meaning_ar": "القط", "category": "animals"},
    {"term": "إيزم", "latin": "izem", "variant": "Pan-Amazigh", "meaning_ar": "الأسد (يرمز للشجاعة)", "category": "animals"},
    {"term": "أقيدور", "latin": "aguedour", "variant": "Kabyle/Chaoui", "meaning_ar": "القدر / الوعاء", "category": "home"},
    {"term": "أخام", "latin": "axxam", "variant": "Kabyle", "meaning_ar": "البيت / المنزل / العائلة", "category": "home"},
    {"term": "أذرار ن جرجرة", "latin": "adrar n djurdjura", "variant": "Kabyle", "meaning_ar": "جبل جرجرة الشامخ", "category": "geography"},
    {"term": "أوراس", "latin": "awras", "variant": "Chaoui", "meaning_ar": "جبال الأوراس الأبية", "category": "geography"},
    {"term": "تينهنان", "latin": "tinhinan", "variant": "Tuareg", "meaning_ar": "الملكة التاريخية للطوارق في الهقار", "category": "history"},
    {"term": "إيموهاغ", "latin": "imuhagh", "variant": "Tuareg", "meaning_ar": "الطوارق (الأحرار النبلاء في الهقار)", "category": "identity"},
    {"term": "تيفيناغ", "latin": "tifinagh", "variant": "Pan-Amazigh", "meaning_ar": "الأبجدية الأمازيغية العريقة", "category": "language"},
    {"term": "ثاقمات", "latin": "tagmat", "variant": "Pan-Amazigh", "meaning_ar": "الأخوّة والتآخي", "category": "values"},
    {"term": "ثازمرث", "latin": "tazmert", "variant": "Pan-Amazigh", "meaning_ar": "القوة / الصحة والعافية", "category": "health"},
    {"term": "أسغون", "latin": "asghun", "variant": "Pan-Amazigh", "meaning_ar": "الرابط / الصلة", "category": "everyday"},
    {"term": "ثامسيرث", "latin": "tamsirt", "variant": "Pan-Amazigh", "meaning_ar": "الدرس / العبرة", "category": "education"},
    {"term": "أمسلاي", "latin": "ameslay", "variant": "Pan-Amazigh", "meaning_ar": "اللغة / الكلام", "category": "language"},
    {"term": "إيمكلي", "latin": "imekli", "variant": "Kabyle/Chaoui", "meaning_ar": "وجبة الغداء", "category": "gastronomy"},
    {"term": "إيمنسي", "latin": "imensi", "variant": "Kabyle/Chaoui", "meaning_ar": "وجبة العشاء", "category": "gastronomy"},
    {"term": "أزكا", "latin": "azekka", "variant": "Pan-Amazigh", "meaning_ar": "غداً / المستقبل", "category": "time"},
]

EXTRA_INSTITUTIONS: List[Dict[str, Any]] = [
    {"code": "SETRAM", "name_ar": "سيترام (ترامواي الجزائر)", "aliases": ["setram", "سيترام", "الترامواي"], "sector": "transport", "description": "شركة استغلال شبكات الترامواي في الجزائر العاصمة، وهران، قسنطينة، سطيف، سيدي بلعباس، ورقلة ومستغانم"},
    {"code": "ETUSA", "name_ar": "إيتوزا (النقل الحضري للعاصمة)", "aliases": ["etusa", "ايتوزا"], "sector": "transport", "description": "المؤسسة العمومية للنقل الحضري وشبه الحضري لمدينة الجزائر"},
    {"code": "SEAAL", "name_ar": "سيال (المياه والتطهير للجزائر وتيبازة)", "aliases": ["seaal", "سيال"], "sector": "utilities", "description": "شركة المياه والتطهير للجزائر العاصمة وتيبازة (1594)"},
    {"code": "ADE", "name_ar": "الجزائرية للمياه", "aliases": ["ade", "الجزائرية للمياه"], "sector": "utilities", "description": "المؤسسة الوطنية لتوزيع المياه الصالحة للشرب عبر الولايات"},
    {"code": "OPGI", "name_ar": "ديوان الترقية والتسيير العقاري", "aliases": ["opgi", "او بي جي اي", "السكن الاجتماعي"], "sector": "housing", "description": "الهيئة العمومية لإنجاز وتسيير السكنات العمومية الإيجارية والترقوية"},
    {"code": "ENPI", "name_ar": "المؤسسة الوطنية للترقية العقارية (LPP)", "aliases": ["enpi", "lpp", "الترقية العقارية"], "sector": "housing", "description": "الهيئة المكلفة ببرنامج السكن الترقوي العمومي LPP"},
    {"code": "BDL", "name_ar": "بنك التنمية المحلية", "aliases": ["bdl", "بنك التنمية المحلية"], "sector": "banking_payments", "description": "مصرف عمومي جزائري للأفراد والمؤسسات الصغيرة والمتوسطة"},
    {"code": "BANK_OF_ALGERIA", "name_ar": "بنك الجزائر (البنك المركزي)", "aliases": ["بنك الجزائر", "banque d'algerie"], "sector": "banking_payments", "description": "البنك المركزي للجمهورية الجزائرية الديمقراطية الشعبية"},
    {"code": "AL_SALAM_BANK", "name_ar": "مصرف السلام الجزائر", "aliases": ["مصرف السلام", "al salam bank"], "sector": "banking_payments", "description": "مصرف يقدم خدمات الصيرفة الإسلامية في الجزائر"},
    {"code": "GENDARMERIE", "name_ar": "الدرك الوطني الجزائري", "aliases": ["الدرك الوطني", "gendarmerie", "1055", "tariki"], "sector": "security", "description": "سلك الدرك الوطني ومنصة طريقي لحالة الطرقات (الرقم الأخضر 1055)"},
    {"code": "ONEC", "name_ar": "الديوان الوطني للامتحانات والمسابقات", "aliases": ["onec", "الباك", "البيام", "bac.onec.dz"], "sector": "education", "description": "الهيئة المشرفة على امتحانات البكالوريا وشهادة التعليم المتوسط"},
    {"code": "ONDA", "name_ar": "الديوان الوطني لحقوق المؤلف والحقوق المجاورة", "aliases": ["onda", "حقوق المؤلف"], "sector": "culture", "description": "حماية الملكية الأدبية والفنية للمبدعين الجزائريين"},
    {"code": "INAPI", "name_ar": "المعهد الوطني الجزائري للملكية الصناعية", "aliases": ["inapi", "براءة اختراع", "تسجيل علامة"], "sector": "commerce", "description": "هيئة تسجيل العلامات التجارية وبراءات الاختراع في الجزائر"},
    {"code": "AAPI", "name_ar": "الوكالة الجزائرية لترقية الاستثمار", "aliases": ["aapi", "andi", "ترقية الاستثمار"], "sector": "investment", "description": "الشباك الوحيد لمرافقة المشاريع الاستثمارية في الجزائر"},
    {"code": "STARTUP_DZ", "name_ar": "اللجنة الوطنية لمنح علامة مؤسسة ناشئة (Startup.dz)", "aliases": ["startup.dz", "مؤسسة ناشئة", "لابال ستارتاب", "asf"], "sector": "entrepreneurship", "description": "منح علامة مشروع مبتكر ومؤسسة ناشئة وتمويل صندوق ASF"},
]

EXTRA_UNIVERSITIES: List[Dict[str, Any]] = [
    {"code": "UNIV_MOSTAGANEM", "name_ar": "جامعة عبد الحميد بن باديس مستغانم", "aliases": ["جامعة مستغانم", "umag", "ابن باديس مستغانم"], "wilaya_code": 27},
    {"code": "UNIV_CHLEF", "name_ar": "جامعة حسيبة بن بوعلي الشلف", "aliases": ["جامعة الشلف", "uhbc"], "wilaya_code": 2},
    {"code": "UNIV_MEDEA", "name_ar": "جامعة يحيى فارس المدية", "aliases": ["جامعة المدية", "يحيى فارس"], "wilaya_code": 26},
    {"code": "UNIV_JIJEL", "name_ar": "جامعة محمد الصديق بن يحيى جيجل", "aliases": ["جامعة جيجل", "تاسوست"], "wilaya_code": 18},
    {"code": "UNIV_SKIKDA", "name_ar": "جامعة 20 أوت 1955 سكيكدة", "aliases": ["جامعة سكيكدة"], "wilaya_code": 21},
    {"code": "UNIV_MASCARA", "name_ar": "جامعة مصطفى اسطمبولي معسكر", "aliases": ["جامعة معسكر"], "wilaya_code": 29},
    {"code": "UNIV_ADRAR", "name_ar": "جامعة أحمد دراية أدرار", "aliases": ["جامعة أدرار", "احمد دراية"], "wilaya_code": 1},
    {"code": "UNIV_TAMANRASSET", "name_ar": "جامعة تمنراست (أمين العقال الحاج موسى آق أخموك)", "aliases": ["جامعة تمنراست"], "wilaya_code": 11},
    {"code": "UNIV_GHARDAIA", "name_ar": "جامعة غرداية", "aliases": ["جامعة غرداية"], "wilaya_code": 47},
    {"code": "UNIV_EL_OUED", "name_ar": "جامعة الشهيد حمه لخضر الوادي", "aliases": ["جامعة الوادي", "حمه لخضر"], "wilaya_code": 39},
    {"code": "ENSIA_ALGER", "name_ar": "المدرسة الوطنية العليا للذكاء الاصطناعي (ENSIA سيدي عبد الله)", "aliases": ["ensia", "مدرسة الذكاء الاصطناعي", "سيدي عبد الله"], "wilaya_code": 16},
    {"code": "NHSM_ALGER", "name_ar": "المدرسة الوطنية العليا للرياضيات (سيدي عبد الله)", "aliases": ["nhsm", "مدرسة الرياضيات"], "wilaya_code": 16},
    {"code": "ENSA_ALGER", "name_ar": "المدرسة الوطنية العليا للفلاحة (الحراش)", "aliases": ["ensa", "مدرسة الفلاحة"], "wilaya_code": 16},
    {"code": "ENSSEA_KOLEA", "name_ar": "المدرسة الوطنية العليا للإحصاء والاقتصاد التطبيقي (القليعة)", "aliases": ["enssea", "القليعة"], "wilaya_code": 42},
]

EXTRA_CLUBS: List[Dict[str, Any]] = [
    {"code": "ASO_CHLEF", "name_ar": "أولمبي الشلف", "aliases": ["aso", "الشلف", "الجوارح"], "wilaya_code": 2},
    {"code": "USB_BISKRA", "name_ar": "اتحاد بسكرة", "aliases": ["اتحاد بسكرة", "خضراء الزيبان"], "wilaya_code": 7},
    {"code": "USMK_KHENCHELA", "name_ar": "اتحاد خنشلة", "aliases": ["اتحاد خنشلة", "usmk"], "wilaya_code": 40},
    {"code": "OA_AKBOU", "name_ar": "أولمبيك أقبو", "aliases": ["اولمبيك اقبو", "اقبو"], "wilaya_code": 6},
    {"code": "ESM_MOSTAGANEM", "name_ar": "ترجي مستغانم", "aliases": ["ترجي مستغانم", "الترجي"], "wilaya_code": 27},
    {"code": "NCM_MAGRA", "name_ar": "نجم مقرة", "aliases": ["نجم مقرة", "مقرة"], "wilaya_code": 28},
    {"code": "NAHD", "name_ar": "نصر حسين داي", "aliases": ["nahd", "النصرية", "حسين داي"], "wilaya_code": 16},
    {"code": "RCK", "name_ar": "رائد القبة", "aliases": ["rck", "رائد القبة", "القبة"], "wilaya_code": 16},
    {"code": "MCEB", "name_ar": "مولودية البيض", "aliases": ["مولودية البيض", "البيض"], "wilaya_code": 32},
]

EXTRA_KB_ENTRIES: List[Dict[str, Any]] = [
    {
        "id": "dz_admin_casier_b3",
        "category": "administration",
        "title_ar": "استخراج صحيفة السوابق العدلية (رقم 03) عبر الإنترنت",
        "title_fr": "Casier Judiciaire Bulletin N°3 en ligne",
        "keywords": ["السوابق العدلية", "كازيي", "casier judiciaire", "b3", "وزارة العدل", "محكمة"],
        "content_ar": "يمكن استخراج صحيفة السوابق العدلية رقم 03 إلكترونياً ومجاناً عبر بوابة وزارة العدل (interieur/mjustice.dz) بعد التفعيل الأولي لدى أقرب محكمة أو مجلس قضاء للحصول على اسم المستخدم وكلمة المرور.",
        "content_darja": "كازيي جوديسيار (صحيفة السوابق العدلية) ما تحتاجش كل مرة تشد لاشان: روح مرة وحدة للمحكمة ببطاقة التعريف يعطوك مودباس تاع سيت وزارة العدل، ومن بعد وقت ما تحتاجها تخرجها PDF أونلاين فيها كود QR رسمي.",
        "steps": [
            "التقدم مرة واحدة لأقرب محكمة ببطاقة التعريف الوطنية لاستلام بيانات الدخول الشخصية.",
            "الدخول إلى بوابة الخدمات الإلكترونية لوزارة العدل وطلب الصحيفة رقم 03.",
            "تحميل الوثيقة الممضاة إلكترونياً وطباعتها مباشرة."
        ],
        "documents_required": ["بطاقة التعريف الوطنية البيومترية عند التفعيل الأول فقط"],
        "official_note": "النسخة الإلكترونية تحمل توقيعاً رقمياً ورمز استجابة سريعة للتحقق الفوري."
    },
    {
        "id": "dz_admin_anem_chomage",
        "category": "employment",
        "title_ar": "التسجيل في منحة البطالة ومنصة وسيط (ANEM)",
        "title_fr": "Allocation Chômage & Plateforme Wassit (ANEM)",
        "keywords": ["منحة البطالة", "لانام", "anem", "wassit", "وسيط", "بطالة", "منحة", "chomage"],
        "content_ar": "تُمنح منحة البطالة لطالبي العمل لأول مرة المسجلين في الوكالة الوطنية للتشغيل (ANEM) عبر منصة «منحة» ومنصة «وسيط» وفق شروط السن وعدم التوفر على دخل أو نشاط تجاري وتجديد الطلب كل 6 أشهر.",
        "content_darja": "باش تسجل في منحة البطالة: أولاً تسجل طالب عمل في منصة وسيط (wassitonline.anem.dz) وتجددها كل 6 أشهر، ومن بعد تدخل لمنصة منحة (minha.anem.dz) برقم التعريف الوطني وبطاقة التسجيل وتحجز موعد فالوكالة المحلية.",
        "steps": [
            "التسجيل كطالب عمل في منصة وسيط (ANEM) وتجديد الطلب بانتظام كل 6 أشهر.",
            "التحقق من الأهلية وحجز موعد عبر منصة منحة (minha.anem.dz).",
            "إيداع الملف بالوكالة المحلية للتشغيل مرفوقاً بصك بريدي مشطوب CCP."
        ],
        "documents_required": ["بطاقة التعريف البيومترية", "صك بريدي مشطوب CCP", "شهادة التسجيل في وسيط", "شهادة التخرج أو التكوين إن وجدت"],
        "official_note": "عدم تجديد التسجيل في وسيط يوقف المنحة آلياً."
    },
    {
        "id": "dz_admin_startup_label",
        "category": "entrepreneurship",
        "title_ar": "الحصول على علامة مؤسسة ناشئة أو مشروع مبتكر (Startup.dz)",
        "title_fr": "Label Projet Innovant & Startup (Startup.dz)",
        "keywords": ["مؤسسة ناشئة", "ستارتاب", "startup", "startup.dz", "مشروع مبتكر", "لابال", "asf", "حاضنة"],
        "content_ar": "تمنح وزارة اقتصاد المعرفة والمؤسسات الناشئة علامة «مشروع مبتكر» للأفراد وعلامة «مؤسسة ناشئة» للشركات الفتية ذات نموذج أعمال مبتكر، مما يتيح إعفاءات ضريبية وتمويلاً من الصندوق الجزائري للمؤسسات الناشئة (ASF).",
        "content_darja": "إذا عندك فكرة تقنية ولا تطبيق ولا شركة ناشئة، تقدر تقدم أونلاين في startup.dz بفيديو قصير وعرض Pitch Deck يشرح الابتكار. كي تدي اللابال تستفاد من إعفاءات ضريبية وتقدر تطلب تمويل من صندوق ASF.",
        "steps": [
            "تحضير عرض تقديمي (Pitch Deck) ونموذج أولي (MVP) أو فيديو توضيحي للمشروع.",
            "تقديم الطلب مجاناً عبر البوابة الوطنية startup.dz.",
            "دراسة الملف من طرف اللجنة الوطنية لمنح العلامة واستلام الشهادة الرقمية."
        ],
        "documents_required": ["عرض Pitch Deck مفصل", "نموذج أولي MVP أو براءة اختراع إن وجدت", "سجل تجاري للشركات الناشئة (اختياري لمشروع مبتكر)"],
        "official_note": "تُعفى المؤسسات الناشئة الحائزة على العلامة من عدة ضرائب خلال سنواتها الأولى وفق قانون المالية."
    },
    {
        "id": "dz_housing_aadl3",
        "category": "housing",
        "title_ar": "برنامج سكنات البيع بالإيجار (عدل AADL)",
        "title_fr": "Logement Location-Vente (AADL)",
        "keywords": ["عدل", "aadl", "aadl 3", "عدل 3", "سكن", "البيع بالايجار", "اكتتاب عدل"],
        "content_ar": "برنامج عدل (البيع بالإيجار) موجّه للمواطنين الجزائريين ذوي الدخل المتوسط الذين لا يملكون عقاراً سكنياً ولم يستفيدوا من إعانة سكنية سابقة، ويتم التسجيل ومتابعة الملف إلكترونياً عبر المنصة الرسمية لوكالة AADL.",
        "content_darja": "التسجيل في سكنات عدل (AADL) يتم 100% رقمياً عبر منصة الوكالة برقم التعريف الوطني NIN ورقم الضمان الاجتماعي، ويُشترط أن يكون الدخل في المجال القانوني وعدم امتلاك سكن أو قطعة أرض صالحة للبناء.",
        "steps": [
            "التحقق من شروط الأهلية (الدخل، عدم الملكية، عدم الاستفادة المسبقة).",
            "التسجيل وتفعيل الحساب عبر المنصة الرقمية الرسمية لوكالة عدل.",
            "تحميل الملف الإلكتروني ومتابعة مراحل الموافقة ودفع الأشطر عبر البوابة."
        ],
        "documents_required": ["رقم التعريف الوطني NIN", "رقم الضمان الاجتماعي CNAS/CASNOS", "كشف الراتب أو التصريح بالمداخيل", "شهادة إقامة"],
        "official_note": "يُنصح بمتابعة البلاغات الرسمية لوكالة AADL فقط وتجنب الروابط المزيفة."
    },
    {
        "id": "dz_edu_progres_bourse",
        "category": "education",
        "title_ar": "بوابة الطالب PROGRES والمنحة والإقامة الجامعية (ONOU)",
        "title_fr": "Portail Étudiant PROGRES, Bourse & Hébergement (ONOU)",
        "keywords": ["بروغراس", "progres", "منحة جامعية", "اقامة جامعية", "onou", "الخدمات الجامعية", "تسجيل جامعي", "webetu"],
        "content_ar": "تُدار التسجيلات الجامعية، بطاقة الطالب الرقمية، طلبات الإقامة، النقل الجامعي، والمنحة إلكترونياً عبر منصة PROGRES وتطبيق WebEtu المعتمدين من وزارة التعليم العالي.",
        "content_darja": "الطلبة الجدد والقدامى يخدمو كلش من تطبيق WebEtu ومنصة PROGRES: التسجيل النهائي، خلاص الحقوق بالبطاقة الذهبية، طلب الإقامة الجامعية، بطاقة النقل، والمنحة (البورس) اللي تدخل مباشرة في حساب CCP تاع الطالب.",
        "steps": [
            "الدخول إلى منصة PROGRES أو تطبيق WebEtu برقم تسجيل البكالوريا والرقم السري.",
            "دفع حقوق التسجيل والنقل والإيواء إلكترونياً بالبطاقة الذهبية.",
            "إدخال رقم حساب CCP الخاص بالطالب لاستلام المنحة الجامعية."
        ],
        "documents_required": ["كشف نقاط البكالوريا", "البطاقة الذهبية للدفع الإلكتروني", "صك بريدي CCP باسم الطالب للمنحة"],
        "official_note": "تُصرف المنحة الجامعية كل ثلاثة أشهر بناءً على الدخل العائلي."
    },
    {
        "id": "dz_admin_permis_biometrique",
        "category": "administration",
        "title_ar": "رخصة السياقة البيومترية بالتنقيط",
        "title_fr": "Permis de Conduire Biométrique à Points",
        "keywords": ["رخصة السياقة", "بيرمي", "permis", "بيومتري", "تبديل البيرمي", "تجديد رخصة السياقة"],
        "content_ar": "رخصة السياقة البيومترية تُستخرج أو تُجدد على مستوى البلدية أو الدائرة بعد اجتياز الفحص الطبي وإرفاق الشهادات المطلوبة ودفع الطابع الجبائي، وتعمل بنظام الرصيد النقطي (24 نقطة، و12 نقطة للفترة الاختبارية).",
        "content_darja": "باش تخرج ولا تجدد البيرمي البيومتري: تدير فحص طبي عام وعينين عند طبيب معتمد، تدي زمرة الدم، شهادة إقامة، صور بيومترية، والطابع الجبائي، وتدفع الدوسي فالبلدية.",
        "steps": [
            "إجراء الفحص الطبي (طب عام + طب العيون) في استمارة رسمية.",
            "إحضار شهادة الإقامة، بطاقة الزمرة الدموية، ونسخة من بطاقة التعريف.",
            "إيداع الملف بمصلحة البيومتري في البلدية ومتابعة جاهزيته."
        ],
        "documents_required": ["شهادة طبية سارية", "شهادة إقامة", "بطاقة التعريف الوطنية", "بطاقة الزمرة الدموية", "الطابع الجبائي"],
        "official_note": "للسائق الجديد فترة اختبارية مدتها سنتان برصيد 12 نقطة."
    },
    {
        "id": "dz_transport_sntf_metro",
        "category": "transport",
        "title_ar": "النقل بالقطارات (SNTF) والمترو والترامواي في الجزائر",
        "title_fr": "Trains SNTF, Métro d'Alger & Tramway SETRAM",
        "keywords": ["القطار", "التيران", "sntf", "كوراديا", "المترو", "الترامواي", "setram", "سفر بالقطار"],
        "content_ar": "تربط شبكة SNTF المدن الكبرى بقطارات كوراديا السريعة (الجزائر–وهران، الجزائر–قسنطينة، الجزائر–سطيف، الجزائر–بجاية، الجزائر–توقرت...)، كما تتوفر شبكات ترامواي في 7 مدن ومترو حديث بالعاصمة.",
        "content_darja": "السفر بالقطار (التيران كوراديا) مريح وسريع بين الولايات (مثلاً الجزائر-وهران حوالي 4 ساعات ونصف). وداخل العاصمة كاين المترو والترامواي (سيترام) وتقدر تشري بطاقة اشتراك شهرية بأثمان جد معقولة.",
        "steps": [
            "مراجعة مواعيد القطارات عبر الموقع أو التطبيق الرسمي لـ SNTF.",
            "حجز التذكرة من المحطة قبل الانطلاق (يفضل مبكراً في نهاية الأسبوع والعطل).",
            "في الترامواي والمترو: شراء تذكرة موحدة أو بطاقة اشتراك شهرية/طلبة من الشباك."
        ],
        "documents_required": ["بطاقة التعريف للرحلات الطويلة أو بطاقة الطالب للاستفادة من التخفيض"],
        "official_note": "يستفيد الطلبة وذوو الاحتياجات الخاصة من تخفيضات معتبرة في النقل العمومي."
    },
    {
        "id": "dz_emergency_numbers",
        "category": "public_services",
        "title_ar": "أرقام الطوارئ والخدمات العمومية في الجزائر",
        "title_fr": "Numéros d'Urgence et Services Publics en Algérie",
        "keywords": ["ارقام الطوارئ", "الحماية المدنية", "الشرطة", "الدرك", "سونلغاز", "14", "17", "1548", "1055", "1021", "3303"],
        "content_ar": "أهم الأرقام الخضراء المجانية في الجزائر: الحماية المدنية (14 أو 1021)، الشرطة/الأمن الوطني (17 أو 1548)، الدرك الوطني (1055)، طوارئ الكهرباء والغاز سونلغاز (3303)، بريد الجزائر (1530)، اتصالات الجزائر (12)، المياه سيال (1594).",
        "content_darja": "احفظ هاد الأرقام المجانية في الجزائر: 14 و 1021 للحماية المدنية، 1548 و 17 للشرطة، 1055 للدرك الوطني، 3303 لأعطال تريسيتي والغاز سونلغاز، 1530 لبريد الجزائر، و 12 لاتصالات الجزائر.",
        "steps": [
            "في الحوادث والحرائق والإسعاف: اتصل فوراً بـ 14 أو الرقم الأخضر 1021.",
            "للأمن والنجدة داخل المدن: 1548 أو 17، وخارج المدن والطرقات: الدرك 1055.",
            "لتسرب الغاز أو انقطاع الكهرباء: اتصل فوراً بطوارئ سونلغاز 3303."
        ],
        "documents_required": [],
        "official_note": "جميع الأرقام المختصرة الخضراء مجانية وتعمل 24/24 ساعة."
    },
    {
        "id": "dz_tourism_sahara_tassili",
        "category": "tourism",
        "title_ar": "دليل السياحة الصحراوية: جانت، الطاسيلي، الهقار وتاغيت",
        "title_fr": "Guide Tourisme Saharien : Djanet, Tassili, Hoggar & Taghit",
        "keywords": ["السياحة الصحراوية", "جانت", "تمنراست", "الطاسيلي", "الهقار", "تاغيت", "تيميمون", "غرداية", "اسكرام", "سياحة"],
        "content_ar": "يمتد أفضل موسم للسياحة الصحراوية الجزائرية من أكتوبر إلى أبريل؛ وتشمل أبرز الوجهات حظيرة طاسيلي ناجر بجانت، أسكرام والهقار بتمنراست، كثبان تاغيت وبني عباس، قصور تيميمون الحمراء، ووادي ميزاب بغرداية.",
        "content_darja": "أحسن وقت تحوّس فيه فالصحراء الجزائرية هو من أكتوبر لأفريل (الجو دافئ فالنهار وبارد فالليل). عندك جانت والطاسيلي، تمنراست وأسكرام، تاغيت وبني عباس، تيميمون، وغرداية. لازم وكالة سياحية معتمدة لمسارات الطاسيلي العميقة.",
        "steps": [
            "اختيار الفصل المناسب (أكتوبر–أفريل) وتجهيز ملابس دافئة لليل الصحراوي.",
            "الحجز عبر وكالة سياحية محلية معتمدة للرحلات داخل الحظائر الوطنية (الطاسيلي والهقار).",
            "احترام التراث الصخري والبيئة الصحراوية وعادات السكان المحليين."
        ],
        "documents_required": ["بطاقة التعريف الوطنية أو جواز السفر", "تأشيرة سياحية ميسّرة للأجانب عند الوصول عبر الوكالات المعتمدة"],
        "official_note": "الجزائر تمنح تسهيلات تأشيرة عند الوصول للسياح الأجانب القادمين لولايات الجنوب عبر وكالات معتمدة."
    },
    {
        "id": "dz_tourism_north_heritage",
        "category": "tourism",
        "title_ar": "دليل السياحة الثقافية والساحلية: القصبة، قسنطينة، تلمسان، بجاية وتيبازة",
        "title_fr": "Tourisme Culturel & Côtier : Casbah, Constantine, Tlemcen, Béjaïa",
        "keywords": ["سياحة", "القصبة", "قسنطينة", "تلمسان", "بجاية", "جيجل", "تيبازة", "تيمقاد", "جميلة", "وهران"],
        "content_ar": "تزخر الجزائر بـ 7 مواقع تراث عالمي لليونسكو، منها قصبة الجزائر، تيبازة، جميلة، تيمقاد، وقلعة بني حماد، إضافة إلى 1600 كلم من الشواطئ المتوسطية في جيجل وبجاية وعنابة والقالة ومستغانم وتيبازة.",
        "content_darja": "في الشمال الجزائري عندك كلش: التاريخ فقصبة دزاير، قسنطينة الجسور المعلقة، تلمسان القصر والمغارات، الآثار الرومانية فتيمقاد وجميلة وتيبازة، والشواطئ الزرقاء في جيجل وبجاية والقالة ووهران.",
        "steps": [
            "زيارة المواقع المصنفة في اليونسكو برفقة مرشد محلي لفهم قصتها الحقيقية.",
            "تجربة المطبخ المحلي الأصيل لكل مدينة (الرشتة في العاصمة، الشخشوخة في قسنطينة وبسكرة، الحريرة في وهران، الزفيطي في بوسعادة).",
            "استغلال القطارات أو الطريق السيار شرق-غرب للتنقل المريح بين الولايات."
        ],
        "documents_required": [],
        "official_note": "المتاحف الوطنية تفتح أبوابها بأسعار رمزية وتُخصص أياماً مجانية."
    },
    {
        "id": "dz_health_carte_chifa",
        "category": "health",
        "title_ar": "استعمال بطاقة الشفاء وتعويض الأدوية (CNAS / CASNOS)",
        "title_fr": "Utilisation de la Carte Chifa et Remboursement Médicaments",
        "keywords": ["بطاقة الشفاء", "chifa", "شفا", "تعويض الدواء", "الدواء", "صيدلية", "تحيين الشفاء"],
        "content_ar": "تتيح بطاقة الشفاء الدفع من قبل الغير في الصيدليات المتعاقدة بنسبة تغطية 80% للأدوية العادية و100% للأمراض المزمنة، مع رفع السقف السنوي للتعويض وإمكانية التحيين المباشر لدى الصيدلي.",
        "content_darja": "ببطاقة الشفاء تدي الدواء من الفارماسي وتخلص غير 20% (ولا باطل 100% للأمراض المزمنة). التحيين (mise à jour) تاع البطاقة تقدر تديرو عند الصيدلي ولا في وكالة الضمان الاجتماعي، وتتابع تعويضاتك في تطبيق الهناء (El Hanaa).",
        "steps": [
            "التأكد من تحيين بطاقة الشفاء وسريان اشتراك CNAS أو CASNOS.",
            "تقديم الوصفة الطبية الأصلية وبطاقة الشفاء لدى أي صيدلية متعاقدة.",
            "متابعة رصيد التعويضات وتجديد البطاقة عبر تطبيق El Hanaa أو Damancom."
        ],
        "documents_required": ["بطاقة الشفاء سارية ومحيّنة", "وصفة طبية مختومة من الطبيب"],
        "official_note": "النسخة الثانية من بطاقة الشفاء (Chifa 2) رفعت سقف التعويض السنوي وسعة التخزين."
    },
    {
        "id": "dz_admin_certificat_residence",
        "category": "administration",
        "title_ar": "استخراج شهادة الإقامة وشهادة الميلاد S12",
        "title_fr": "Certificat de Résidence & Acte de Naissance S12",
        "keywords": ["شهادة الاقامة", "شهادة الميلاد", "s12", "الحالة المدنية", "بلدية", "residence", "etat civil"],
        "content_ar": "تُستخرج وثائق الحالة المدنية (شهادة الميلاد، الزواج، الوفاة) من أي بلدية في الوطن عبر السجل الوطني الموحد أو إلكترونياً عبر بوابة وزارة الداخلية، بينما تُستخرج شهادة الإقامة من بلدية السكن بإثبات السكن.",
        "content_darja": "شهادة الميلاد (حتى S12) تقدر تخرجها من أي بلدية في الجزائر ولا أونلاين من بوابة الحالة المدنية لوزارة الداخلية. أما شهادة الإقامة تخرجها من بلديتك ببطاقة التعريف وفاتورة كهرباء/ماء سونلغاز ولا عقد كراء/ملكية.",
        "steps": [
            "لوثائق الحالة المدنية: استخدم بوابة etatcivil.interieur.gov.dz أو أي شباك بلدية.",
            "لشهادة الإقامة: أحضر بطاقة التعريف وإثبات السكن (فاتورة سونلغاز/سيال، عقد كراء، أو دفتر عائلي)."
        ],
        "documents_required": ["بطاقة التعريف الوطنية", "فاتورة كهرباء أو ماء أو عقد إيجار/ملكية لشهادة الإقامة"],
        "official_note": "تم إلغاء شرط شهادة الميلاد S12 الورقية في العديد من الملفات الإدارية بفضل الربط الرقمي ببطاقة التعريف البيومترية."
    },
    {
        "id": "dz_finance_baridimob_fees",
        "category": "finance",
        "title_ar": "تحويل الأموال ودفع الفواتير عبر بريدي موب (BaridiMob)",
        "title_fr": "Virements et Paiement Factures via BaridiMob",
        "keywords": ["بريدي موب", "baridimob", "تحويل اموال", "rip", "بطاقة ذهبية", "فليكسي", "تعبئة", "دفع الفواتير"],
        "content_ar": "يتيح تطبيق BaridiMob الرسمي من بريد الجزائر التحويل الفوري بين حسابات RIP (00799999...)، دفع فواتير سونلغاز واتصالات الجزائر، تعبئة الرصيد (موبيليس/جيزي/أوريدو)، وحظر البطاقة الذهبية فوراً عند الضياع.",
        "content_darja": "في بريدي موب تقدر تبعث دراهم لأي RIP يبدا بـ 00799999 في ثواني، وتخلص فاتورة سونلغاز والويفي وتفليكسي. وملاحظة أمنية مهمة: ما تعطي لحتى واحد كود الـ OTP ولا رقم الـ CVV تاع بطاقتك الذهبية أبداً!",
        "steps": [
            "التسجيل في التطبيق برقم البطاقة الذهبية ورقم الهاتف المرتبط بالحساب البريدي في الموزع الآلي (GAB).",
            "للتحويل: أدخل رقم RIP المكون من 20 رقماً والمبلغ ثم أكّد برمز التحقق SMS.",
            "لا تشارك رمز SMS (OTP) مع أي شخص تحت أي ذريعة."
        ],
        "documents_required": ["بطاقة ذهبية سارية الصلاحية", "رقم هاتف مسجّل بالبريد"],
        "official_note": "تحذير أمني: استلام الأموال يتطلب رقم RIP فقط ولا يتطلب أبداً إعطاء كلمة السر أو رمز OTP."
    },
    {
        "id": "dz_commerce_cod_tips",
        "category": "ecommerce",
        "title_ar": "نصائح التجارة الإلكترونية والدفع عند الاستلام (COD) في الجزائر",
        "title_fr": "Conseils E-Commerce & Paiement à la Livraison (COD) en Algérie",
        "keywords": ["التجارة الالكترونية", "الدفع عند الاستلام", "cod", "روتور", "retour", "ياليدين", "زد ار", "تأكيد الطلبية"],
        "content_ar": "لتقليص نسبة الإرجاع (Retour) في التجارة الإلكترونية بالجزائر، يُنصح بتأكيد الطلبية هاتفياً أو عبر واتساب، التحقق من البلدية الصحيحة من بين 1541 بلدية، وتوضيح خيار Stop Desk الأقل تكلفة للزبون.",
        "content_darja": "باش تنقّص الروتور في التجارة الإلكترونية: أكّد دايماً الولاية والبلدية ونمرة التيليفون قبل الشحن، اقترح للزبون Stop Desk إذا حب توصيل أرخص وأسرع، وتحقّق من النمر المشبوهة ولا المكررة قبل ما تبعث الكولي.",
        "steps": [
            "التحقق من رقم الهاتف (05/06/07) والولاية والبلدية بدقة قبل إنشاء الطرد.",
            "إرسال رسالة تأكيد بالدارجة تذكر السعر الإجمالي مع التوصيل وموعد الوصول التقديري.",
            "تفعيل الدفع عند الاستلام مع خيار فتح الطرد عند شركات التوصيل المتعاقدة."
        ],
        "documents_required": ["سجل تجاري للتجارة الإلكترونية أو بطاقة المقاول الذاتي للأنشطة الرقمية"],
        "official_note": "استخدم دالة extract_order_payload في darja-nlp-kit لاستخراج وتدقيق الطلبيات تلقائياً."
    },
    {
        "id": "dz_culture_calendar_seasons",
        "category": "culture",
        "title_ar": "التقويم الفلاحي الجزائري التقليدي (العجمي) والمواسم",
        "title_fr": "Calendrier Agraire Traditionnel Algérien",
        "keywords": ["التقويم الفلاحي", "يناير", "الليالي", "السمايم", "حسوم", "قرة العنز", "الشتا", "العجمي"],
        "content_ar": "يحفظ التراث الجزائري تقويماً فلاحياً عريقاً يحدد مواسم البرد والحر والزراعة، مثل: الليالي البيض والليالي السود (ذروة برد الشتاء)، قرة العنز، الحسوم، نيسان (مطر البركة)، والسمايم (ذروة حر الصيف في جويلية وأوت).",
        "content_darja": "عند جدودنا كاين تقويم فلاحي معروف بزاف: «الليالي» تاع البرد القارس في ديسمبر وجانفي، و«يناير» بداية العام الفلاحي، و«الحسوم» في مارس، و«السمايم» تاع السخانة القوية في الصيف (جويلية وأوت).",
        "steps": [
            "يناير (12 جانفي): رأس السنة الأمازيغية وبداية الموسم الفلاحي الجديد.",
            "الليالي (ديسمبر–جانفي): أربعون ليلة من أشد برد الشتاء.",
            "السمايم (25 جويلية – 2 سبتمبر): أربعون يوماً من ذروة حرارة الصيف."
        ],
        "documents_required": [],
        "official_note": "لا يزال هذا التقويم متداولاً بقوة في الأمثال الشعبية والزراعة الجزائرية."
    },
    {
        "id": "dz_edu_bac_orientation",
        "category": "education",
        "title_ar": "التوجيه الجامعي بعد البكالوريا في الجزائر (Orientation)",
        "title_fr": "Orientation Universitaire après le BAC en Algérie",
        "keywords": ["البكالوريا", "الباك", "التوجيه الجامعي", "بطاقة الرغبات", "معدل القبول", "orientation", "mesrs"],
        "content_ar": "يمر التوجيه الجامعي لحاملي البكالوريا الجدد بمرحلة التسجيل الأولي وملء بطاقة الرغبات (6 إلى 10 اختيارات) عبر البوابة الرسمية، ثم التأكيد وإعلان نتائج التوجيه، ويُحسب المعدل الموزون حسب الشعبة والتخصص.",
        "content_darja": "بعد ما يخرج الباك مبروك عليك! تدخل لمنصة التوجيه الجامعي تعمر بطاقة الرغبات بذكاء (رتّب التخصصات حسب المعدل الموزون تاع شعبتك)، وتأكد الاختيارات قبل غلق المنصة، ومن بعد تسجل نهائياً في WebEtu.",
        "steps": [
            "تحميل المنشور الوزاري للتوجيه والاطلاع على شروط ومعدلات المدارس العليا والتخصصات.",
            "ملء بطاقة الرغبات وترتيبها بدقة وتأكيدها عبر المنصة.",
            "بعد ظهور التوجيه: إتمام التسجيل النهائي ودفع الحقوق عبر البطاقة الذهبية."
        ],
        "documents_required": ["كشف نقاط البكالوريا الأصلي", "بطاقة التعريف الوطنية"],
        "official_note": "تعتمد العديد من التخصصات والمدارس العليا (مثل ENSIA و ESI و ENP) على المعدل الموزون."
    },
    {
        "id": "dz_finance_zakat_awqaf",
        "category": "finance",
        "title_ar": "نصاب الزكاة وصندوق الزكاة الجزائري",
        "title_fr": "Nisab Zakat et Fonds National de la Zakat",
        "keywords": ["الزكاة", "نصاب الزكاة", "صندوق الزكاة", "وزارة الشؤون الدينية", "zakat"],
        "content_ar": "تحدد وزارة الشؤون الدينية والأوقاف سنوياً قيمة نصاب الزكاة بالدينار الجزائري بناءً على سعر 85 غراماً من الذهب عيار 18 قيراطاً، وتُخرج بنسبة 2.5% (ربع العشر) على المال الذي بلغ النصاب وحال عليه الحول.",
        "content_darja": "نصاب الزكاة في الجزائر تعلن عليه وزارة الشؤون الدينية كل عام (على حساب سومة 85 غرام ذهب عيار 18). إذا فاتو دراهمك النصاب ودار عليهم العام تخرج 2.5% (يعني 25 ألف سنتيم على كل مليون) للفقراء أو لصندوق الزكاة.",
        "steps": [
            "التحقق من النصاب المعلن للسنة الجارية من طرف وزارة الشؤون الدينية والأوقاف.",
            "حساب 2.5% (القسمة على 40) من إجمالي المدخرات أو عروض التجارة التي حال عليها الحول.",
            "إخراجها مباشرة لمستحقيها أو عبر الحسابات الرسمية لصندوق الزكاة في الولاية."
        ],
        "documents_required": [],
        "official_note": "تتغير قيمة النصاب سنوياً تبعاً لسعر الذهب الرسمي."
    },
    {
        "id": "dz_tech_idoom_fibre",
        "category": "telecom",
        "title_ar": "اشتراك الإنترنت المنزلي (Idoom Fibre / ADSL / 4G LTE)",
        "title_fr": "Abonnement Internet Idoom Fibre & ADSL (Algérie Télécom)",
        "keywords": ["ايدوم", "idoom", "فيبر", "fibre", "اتصالات الجزائر", "انترنت", "ويفي", "تعبئة الويفي"],
        "content_ar": "تقدم اتصالات الجزائر خدمات الإنترنت المنزلي عبر الألياف البصرية (Idoom Fibre بسرعات تصل إلى 1Gbps)، وADSL، و4G LTE، مع إمكانية التعبئة الإلكترونية عبر البطاقة الذهبية أو CIB أو تطبيق My Idoom والحصول على أيام إضافية مجانية.",
        "content_darja": "تقدر تعبي الويفي (Idoom Fibre ولا ADSL ولا 4G) من دارك في ثواني بتطبيق My Idoom ولا بريدي موب بالبطاقة الذهبية وبلا ما تروح للوكالة، وتدي أيام مجانية كهدية على الدفع الإلكتروني!",
        "steps": [
            "لطلب خط جديد: التوجه للوكالة التجارية لاتصالات الجزائر ببطاقة التعريف وإثبات السكن.",
            "لتجديد الاشتراك: استخدام تطبيق My Idoom أو موقع paiement.algerietelecom.dz.",
            "عند حدوث عطل: التبليغ عبر الرقم المجاني 12 أو التطبيق."
        ],
        "documents_required": ["بطاقة التعريف الوطنية", "إثبات السكن لطلب خط جديد"],
        "official_note": "الدفع الإلكتروني يمنح أياماً مجانية إضافية وفق عروض اتصالات الجزائر."
    },
    {
        "id": "dz_admin_carte_grise",
        "category": "administration",
        "title_ar": "تحويل البطاقة الرمادية للسيارة والمراقبة التقنية",
        "title_fr": "Carte Grise (Certificat d'Immatriculation) & Contrôle Technique",
        "keywords": ["البطاقة الرمادية", "كارط غريز", "carte grise", "بيع سيارة", "شراء سيارة", "المراقبة التقنية"],
        "content_ar": "عند شراء سيارة مستعملة في الجزائر، يتم تحرير عقد البيع والمصادقة عليه بالبلدية مع شهادة عدم الرهن ومراقبة تقنية سارية، ثم إيداع الملف بدائرة إقامة المشتري لاستخراج البطاقة الرمادية الجديدة.",
        "content_darja": "كي تشري طوموبيل أوكازيون في الجزائر: لازم المراقبة التقنية تكون سارية، شهادة عدم الرهن (non-gage)، وبطاقة المراقبة إذا من ولاية أخرى، وتعمر عقد البيع وتليغاليزيه فالبلدية مع البائع ومن بعد تدفع الدوسي في دائرتك للكارط غريز الجديدة.",
        "steps": [
            "التحقق من رقم الهيكل (Châssis) وصلاحية المراقبة التقنية وشهادة عدم الرهن.",
            "توقيع ومصادقة عقد البيع لدى مصالح البلدية بحضور البائع والمشتري.",
            "إيداع الملف بمصلحة البطاقات الرمادية بالدائرة مع الطابع الجبائي."
        ],
        "documents_required": ["البطاقة الرمادية الأصلية مشطوبة", "عقد بيع مصادق عليه", "شهادة عدم الرهن", "محضر المراقبة التقنية ساري", "شهادة إقامة وبطاقة التعريف"],
        "official_note": "في حال اختلاف الولاية يلزم إرفاق بطاقة المراقبة الخاصة بالسيارة."
    },
]


def main() -> None:
    # 1. Write new darja_verbs.json
    verbs_doc = {
        "version": "1.0.0",
        "description": "100 essential Algerian Darja verbs with full conjugations (past, present, imperative, ma...ch negation), Arabizi, MSA, French, English & regional notes.",
        "count": len(DARJA_VERBS),
        "verbs": DARJA_VERBS,
    }
    _save("darja_verbs.json", verbs_doc)
    print(f"[OK] data/darja_verbs.json -> {len(DARJA_VERBS)} verbs")

    # 2. Enrich culture.json
    cult = _load("culture.json")
    n_prv = _append_unique(cult.setdefault("proverbs", []), EXTRA_PROVERBS, "id")
    n_lmk = _append_unique(cult.setdefault("landmarks", []), EXTRA_LANDMARKS, "id")
    n_food = _append_unique(cult.setdefault("gastronomy", []), EXTRA_GASTRONOMY, "id")
    n_trd = _append_unique(cult.setdefault("traditions", []), TRADITIONS_LIST, "id")
    _save("culture.json", cult)
    print(
        f"[OK] data/culture.json -> proverbs={len(cult['proverbs'])} (+{n_prv}), "
        f"landmarks={len(cult['landmarks'])} (+{n_lmk}), "
        f"gastronomy={len(cult['gastronomy'])} (+{n_food}), "
        f"traditions={len(cult['traditions'])} (+{n_trd})"
    )

    # 3. Enrich slang.json
    slang = _load("slang.json")
    n_sl = _append_unique(slang.setdefault("expressions", []), EXTRA_SLANG, "term")
    _save("slang.json", slang)
    print(f"[OK] data/slang.json -> expressions={len(slang['expressions'])} (+{n_sl})")

    # 4. Enrich franco_darja.json
    franco = _load("franco_darja.json")
    n_fr = _append_unique(franco.setdefault("words", []), EXTRA_FRANCO_DARJA, "darja_ar")
    franco["count"] = len(franco["words"])
    _save("franco_darja.json", franco)
    print(f"[OK] data/franco_darja.json -> words={len(franco['words'])} (+{n_fr})")

    # 5. Enrich memes.json
    memes = _load("memes.json")
    n_mm = _append_unique(memes.setdefault("memes", []), EXTRA_MEMES, "id")
    memes["count"] = len(memes["memes"])
    _save("memes.json", memes)
    print(f"[OK] data/memes.json -> memes={len(memes['memes'])} (+{n_mm})")

    # 6. Enrich algerian_society.json
    soc = _load("algerian_society.json")
    n_tam = _append_unique(soc.setdefault("tamazight_terms", []), EXTRA_TAMAZIGHT, "latin")
    n_ins = _append_unique(soc.setdefault("institutions", []), EXTRA_INSTITUTIONS, "code")
    n_uni = _append_unique(soc.setdefault("universities", []), EXTRA_UNIVERSITIES, "code")
    n_clb = _append_unique(soc.setdefault("football_clubs", []), EXTRA_CLUBS, "code")
    _save("algerian_society.json", soc)
    print(
        f"[OK] data/algerian_society.json -> tamazight={len(soc['tamazight_terms'])} (+{n_tam}), "
        f"institutions={len(soc['institutions'])} (+{n_ins}), "
        f"universities={len(soc['universities'])} (+{n_uni}), "
        f"clubs={len(soc['football_clubs'])} (+{n_clb})"
    )

    # 7. Enrich dz_knowledge_kb.json
    kb = _load("dz_knowledge_kb.json")
    n_kb = _append_unique(kb.setdefault("entries", []), EXTRA_KB_ENTRIES, "id")
    _save("dz_knowledge_kb.json", kb)
    print(f"[OK] data/dz_knowledge_kb.json -> entries={len(kb['entries'])} (+{n_kb})")


if __name__ == "__main__":
    main()
