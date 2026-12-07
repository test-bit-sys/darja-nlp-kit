"""Unified Open-Source Data Collector Cleaner, Lexicon Enricher, RAG Pack Builder, & Leak-Free Corpus Generator.

Reads raw open-source Algerian NLP datasets cached in ``D:/darja_open_sources``
(or ``scratch_corpus/open_sources``) plus ``scratch_corpus/`` and cleanly builds:
  1. Enriched committed runtime resources in ``data/`` (``lexicon.json``,
     ``stopwords.json``, ``arabizi_rules.json``, ``profanity.json``, ``algerian_names.json``)
     while strictly preserving existing curated rules and excluding all held-out eval texts.
  2. Clean auto-loaded RAG packs in ``data/packs/`` (``pack_law_kb.json``,
     ``pack_tamazight_kb.json``, ``pack_medical_kb.json``, ``pack_realestate_kb.json``,
     ``pack_elner_entities.json``).
  3. Massive leak-free deduplicated corpora in ``data/clean_corpus/``:
     ``pretrain_algerian.jsonl``, ``sft_algerian.jsonl``, ``dpo_algerian.jsonl``,
     ``arabizi_parallel.jsonl``, and ``manifest.json``.

Usage:
    python scripts/build_all_corpora.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PACKS_DIR = DATA_DIR / "packs"
CLEAN_DIR = DATA_DIR / "clean_corpus"
SCRATCH_DIR = ROOT / "scratch_corpus"


def default_raw_dir() -> Path:
    d_path = Path("D:/darja_open_sources")
    return d_path if d_path.exists() else SCRATCH_DIR / "open_sources"


RAW_DIR = default_raw_dir()

_RE_URL = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_RE_MENTION = re.compile(r"@\w+")
_RE_WS = re.compile(r"\s+")
_RE_TASHKEEL = re.compile(r"[\u064B-\u065F\u0670\u0640]")
_RE_ARABIC = re.compile(r"[\u0600-\u06FF]")
_RE_LATIN = re.compile(r"[a-zA-Z]")
_RE_TIFINAGH = re.compile(r"[\u2D30-\u2D7F]")
_RE_ELONG = re.compile(r"(.)\1{2,}")

# Explicit non-Algerian dialect discriminators (Moroccan Darija, Egyptian, Levantine)
_RE_MOROCCAN = re.compile(
    r"(?:^|\s)(?:دابا|زوين|زوينة|ديال|ديالي|ديالك|ديالو|حيت|بزاف\s+د|مزيان|مزيانة|"
    r"واش\s+كاين\s+شي|هاد\s+الشي|داك\s+الشي|هادشي|غادي|شكون\s+هوما|علاش\s+لا|"
    r"كي\s+داير|فشكل|كتقول|كنقلب|كنفضل|سميتو|سميتها|مكتشوفش|"
    r"daba|zwin|zwina|dyal|dyalk|dyali|mzyan|mzyana|hadchi|ghadi|kt9ol|kan9dder|fchkl)(?=$|\s)",
    re.IGNORECASE,
)
_RE_EGYPTIAN_LEV = re.compile(
    r"(?:^|\s)(?:عشان|علشان|ازاي|إزاي|كده|كدا|ايه\s+ده|مش\s+عايز|عاوز|عايزة|اوي|أوي|"
    r"ليه\s+كده|فينك|امبارح|دلوقتي|بتاع|بتاعة|هيك|شو\s+هاد|شلونك|هسه)(?=$|\s)"
)
_RE_ARABIZI_TOK = re.compile(
    r"\b(?:wach|wesh|bessah|bsah|bezzaf|bzf|bzaf|chhal|ch7al|khouya|khoya|khti|mrigel|"
    r"makach|makaynch|nchallah|rabi|ya3tik|sa7a|saha|salam|slm|walou|walo|bghit|hab|hbit|"
    r"doro|mlyon|melyoun|mlayen|alf|dz|dzair|oran|alger|tawssil|tawsil|souma|kifach|3lach|"
    r"[a-zA-Z]{2,}[2356789][a-zA-Z]*|[2356789][a-zA-Z]{2,})\b",
    re.IGNORECASE,
)


def norm_hash_key(text: str) -> str:
    t = _RE_URL.sub(" ", str(text or "")).strip().lower()
    t = _RE_TASHKEEL.sub("", t)
    t = re.sub(r"[أإآ]", "ا", t).replace("ة", "ه").replace("ى", "ي")
    t = _RE_WS.sub(" ", t).strip()
    return hashlib.sha1(t.encode("utf-8", errors="ignore")).hexdigest()[:16]


def clean_social_text(text: str, keep_mentions: bool = False) -> str:
    t = _RE_URL.sub(" ", str(text or ""))
    if not keep_mentions:
        t = _RE_MENTION.sub(" ", t)
    t = _RE_ELONG.sub(r"\1\1", t)
    return _RE_WS.sub(" ", t).strip()


def is_clean_algerian(text: str, allow_msa: bool = True, allow_tamazight: bool = False) -> Tuple[bool, str]:
    t = clean_social_text(text)
    if len(t) < 8 or len(t.split()) < 2:
        return False, "too_short"
    if _RE_MOROCCAN.search(t):
        return False, "moroccan_darija"
    if _RE_EGYPTIAN_LEV.search(t):
        return False, "egyptian_levantine"
    ar_n = len(_RE_ARABIC.findall(t))
    lat_n = len(_RE_LATIN.findall(t))
    tif_n = len(_RE_TIFINAGH.findall(t))
    if allow_tamazight and tif_n >= 4:
        return True, "tifinagh"
    if ar_n >= 4:
        return True, "arabic_dz" if allow_msa else "arabic_general"
    if lat_n >= 6 and _RE_ARABIZI_TOK.search(t):
        return True, "arabizi_dz"
    return False, "non_algerian_latin"


def collect_heldout_hashes() -> Set[str]:
    hashes: Set[str] = set()

    def add_all(items: Iterable[str]) -> None:
        for s in items:
            if s and str(s).strip():
                hashes.add(norm_hash_key(str(s)))

    eb_path = DATA_DIR / "eval_benchmark.json"
    if eb_path.exists():
        eb = json.loads(eb_path.read_text(encoding="utf-8"))
        for k, v in eb.items():
            if isinstance(v, list):
                for row in v:
                    if isinstance(row, dict):
                        for fld in ("text", "query", "input", "prompt"):
                            if row.get(fld):
                                add_all([row[fld]])
                    elif isinstance(row, str):
                        add_all([row])

    for p, cols in [
        (SCRATCH_DIR / "dziribert_test_sent.csv", ("text",)),
        (SCRATCH_DIR / "dziribert_test_emotion.csv", ("text",)),
        (SCRATCH_DIR / "sentiment_test.csv", ("text",)),
        (RAW_DIR / "qa_eval/khadidjaabderrahmane__darja-blindspot-eval/eval_dataset.csv", ("text",)),
        (RAW_DIR / "law_qa/81melody__algerian-family-law-qa/golden_test.csv", ("query_text",)),
        (RAW_DIR / "law_qa/81melody__algerian-family-law-qa/golden_dev.csv", ("query_text",)),
    ]:
        if p.exists():
            df = pd.read_csv(p)
            for c in cols:
                if c in df.columns:
                    add_all(df[c].dropna().astype(str))

    ad_path = SCRATCH_DIR / "ad_arabic_50k.csv"
    if ad_path.exists():
        ad_df = pd.read_csv(ad_path).dropna().sample(frac=1.0, random_state=42).reset_index(drop=True)
        add_all(ad_df.iloc[:2000]["text"].astype(str))

    med_test = RAW_DIR / "medical_qa/abdeldjalil-smaili__algerian-medical-llm-v3/data/test-00000-of-00001.parquet"
    if med_test.exists():
        df = pd.read_parquet(med_test)
        if "text" in df.columns:
            add_all(df["text"].dropna().astype(str))

    re_test = RAW_DIR / "ner_names/81melody__algerian-realestate-ner-dataset/test.json"
    if re_test.exists():
        rows = json.loads(re_test.read_text(encoding="utf-8"))
        for r in rows:
            toks = r.get("tokens") or []
            if toks:
                add_all([" ".join(toks)])

    return hashes


def enrich_runtime_lexicons(heldout: Set[str]) -> Dict[str, Any]:
    stats: Dict[str, Any] = {}

    # 1. Enrich lexicon.json using PMI log-odds over strictly heldout-free authentic Algerian reviews
    lex_path = DATA_DIR / "lexicon.json"
    lex = json.loads(lex_path.read_text(encoding="utf-8"))
    sw_data = json.loads((DATA_DIR / "stopwords.json").read_text(encoding="utf-8"))
    stop_set = {w.strip().lower() for lst in sw_data.values() for w in lst}
    negators_set = {w.strip().lower() for w in lex.get("negators", [])}

    pos_cnt: Counter[str] = Counter()
    neg_cnt: Counter[str] = Counter()
    tot_pos, tot_neg = 0, 0

    def ingest_labeled(pairs: Iterable[Tuple[str, int]]) -> None:
        nonlocal tot_pos, tot_neg
        for txt, pol in pairs:
            if not txt or norm_hash_key(txt) in heldout:
                continue
            ok, _ = is_clean_algerian(txt, allow_msa=True)
            if not ok:
                continue
            cln = clean_social_text(txt).lower()
            cln = _RE_TASHKEEL.sub("", cln)
            cln = re.sub(r"[أإآ]", "ا", cln).replace("ة", "ه").replace("ى", "ي")
            toks = re.findall(r"[\u0600-\u06FFa-zA-Z0-9']{3,}", cln)
            toks = [t for t in toks if t not in stop_set and t not in negators_set and not t.isdigit()]
            if not toks:
                continue
            feats = set(toks) | {f"{toks[i]} {toks[i+1]}" for i in range(len(toks) - 1) if len(toks[i]) >= 3 and len(toks[i+1]) >= 3}
            if pol == 1:
                pos_cnt.update(feats)
                tot_pos += 1
            elif pol == -1:
                neg_cnt.update(feats)
                tot_neg += 1

    ad_path = SCRATCH_DIR / "ad_arabic_50k.csv"
    if ad_path.exists():
        ad_df = pd.read_csv(ad_path).dropna().sample(frac=1.0, random_state=42).reset_index(drop=True).iloc[2000:]
        ingest_labeled((str(t), 1 if int(l) == 2 else -1) for t, l in zip(ad_df["text"], ad_df["label"]) if int(l) in (0, 2))
    dz_tr = SCRATCH_DIR / "dziribert_train_sent.csv"
    if dz_tr.exists():
        df = pd.read_csv(dz_tr).dropna()
        ingest_labeled((str(t), 1 if int(l) == 2 else -1) for t, l in zip(df["text"], df["label"]) if int(l) in (0, 2))
    dz_rev = RAW_DIR / "sentiment/dz_algerian_reviews.csv"
    if dz_rev.exists():
        df = pd.read_csv(dz_rev).dropna(subset=["comment", "sentiment"])
        ingest_labeled((str(t), int(s)) for t, s in zip(df["comment"], df["sentiment"]) if int(s) in (-1, 1))
    oh_rev = RAW_DIR / "sentiment/ohidaoui__darija-reviews/data/test-00000-of-00001-32935e408d2d8cd2.parquet"
    if oh_rev.exists():
        df = pd.read_parquet(oh_rev)
        for t, l in zip(df["review"], df["label"]):
            ls = str(l).strip().lower()
            if ls in ("positive", "negative"):
                ingest_labeled([(str(t), 1 if ls == "positive" else -1)])

    mined_pos, mined_neg = [], []
    if tot_pos > 100 and tot_neg > 100:
        for tok in set(pos_cnt) | set(neg_cnt):
            pc, nc = pos_cnt[tok], neg_cnt[tok]
            tot = pc + nc
            if tot < 12 or "allah" in tok or tok in lex["positive"] or tok in lex["negative"]:
                continue
            p_p = (pc + 1.0) / (tot_pos + 2.0)
            p_n = (nc + 1.0) / (tot_neg + 2.0)
            pmi = math.log(p_p / p_n)
            if pmi >= 1.35 and pc >= 12 and nc <= pc * 0.22:
                score = round(min(0.92, max(0.50, 0.45 + 0.14 * pmi)), 2)
                mined_pos.append((pmi * math.log1p(pc), tok, score))
            elif pmi <= -1.35 and nc >= 12 and pc <= nc * 0.22:
                score = round(max(-0.95, min(-0.50, -0.45 + 0.14 * pmi)), 2)
                mined_neg.append((-pmi * math.log1p(nc), tok, score))
        mined_pos.sort(reverse=True)
        mined_neg.sort(reverse=True)

    added_pos = 0
    for _, tok, sc in mined_pos[:120]:
        if tok not in lex["positive"] and tok not in lex["negative"]:
            lex["positive"][tok] = sc
            added_pos += 1
    added_neg = 0
    for _, tok, sc in mined_neg[:120]:
        if tok not in lex["negative"] and tok not in lex["positive"]:
            lex["negative"][tok] = sc
            added_neg += 1

    # Add curated authentic Algerian Arabizi/French-Darja e-commerce & review lexicon
    curated_pos = {
        "hayla": 0.90, "hayel": 0.90, "toup": 0.85, "chaba": 0.85, "wa3ra": 0.85, "wa3er": 0.85,
        "fay9": 0.75, "3a9el": 0.75, "niquel": 0.85, "impeccable": 0.90, "parfait": 0.90,
        "يعطيك الصحه": 0.90, "ربي يحفظك": 0.85, "الله يبارك": 0.90, "ما شاء الله": 0.85,
        "يرحم والديك": 0.85, "فوور": 0.90, "روعه": 0.90, "تحفه": 0.90, "شابه": 0.85,
    }
    curated_neg = {
        "khra": -0.95, "5ra": -0.95, "khorda": -0.90, "zbel": -0.90, "3ayyan": -0.80, "3ayana": -0.80,
        "fdiha": -0.85, "ser9a": -0.95, "khoroto": -0.85, "7agra": -0.90, "7egra": -0.90,
        "khasser": -0.85, "khreban": -0.85, "mouchkil": -0.70, "katastrof": -0.90,
        "ما تصلحش": -0.85, "لا علاقه": -0.85, "تبهديله": -0.85, "مسخره": -0.85, "كارثه": -0.90,
        "خرده": -0.90, "سراقين": -0.95, "نصاب": -0.95, "فاشل": -0.85, "معفن": -0.85,
    }
    for k, v in curated_pos.items():
        if k not in lex["positive"] and k not in lex["negative"]:
            lex["positive"][k] = v
            added_pos += 1
    for k, v in curated_neg.items():
        if k not in lex["negative"] and k not in lex["positive"]:
            lex["negative"][k] = v
            added_neg += 1

    lex_path.write_text(json.dumps(lex, ensure_ascii=False, indent=2), encoding="utf-8")
    stats["lexicon_added_pos"] = added_pos
    stats["lexicon_added_neg"] = added_neg

    # 2. Safely merge dz_bot_stopwords.txt excluding sentiment/negation/intent keywords
    sw_bot_path = RAW_DIR / "lexicon/dz_bot_stopwords.txt"
    protected = (
        set(lex["positive"].keys()) | set(lex["negative"].keys())
        | set(lex.get("negators", [])) | set(lex.get("intensifiers", {}).keys())
        | {"شحال", "سومة", "توصيل", "طلب", "كوموند", "كاين", "متوفر", "لا", "ما", "غير", "مشي", "ماشي", "علاش", "وين", "بصح"}
    )
    if sw_bot_path.exists():
        sw_path = DATA_DIR / "stopwords.json"
        sw = json.loads(sw_path.read_text(encoding="utf-8"))
        existing = {w.strip().lower() for lst in sw.values() for w in lst}
        extra_sw = []
        for raw_w in sw_bot_path.read_text(encoding="utf-8").splitlines():
            w = raw_w.strip()
            if len(w) >= 2 and w.lower() not in existing and w.lower() not in protected:
                if _RE_ARABIC.fullmatch(w.replace(" ", "")) and " " not in w:
                    extra_sw.append(w)
                    existing.add(w.lower())
        if extra_sw:
            cur_gen = set(sw.get("discourse_markers", []))
            sw["discourse_markers"] = sorted(cur_gen | set(extra_sw[:120]))
            sw_path.write_text(json.dumps(sw, ensure_ascii=False, indent=2), encoding="utf-8")
        stats["stopwords_added"] = min(len(extra_sw), 120)

    # 3. Enrich arabizi_rules.json safely (preserving existing 157 overrides + French whitelist)
    az_path = DATA_DIR / "arabizi_rules.json"
    az = json.loads(az_path.read_text(encoding="utf-8"))
    fr_wl = {w.lower() for w in az.get("french_whitelist", [])}
    overrides = dict(az.get("overrides", {}))
    added_az = 0

    safe_dz_pairs = {
        "makla": "ماكلة", "khobz": "خبز", "5obz": "خبز", "7lib": "حليب", "9ahwa": "قهوة",
        "l7am": "لحم", "djaj": "دجاج", "l7out": "حوت", "batata": "بطاطا", "bsel": "بصل",
        "toum": "ثوم", "felfel": "فلفل", "tomatich": "طماطم", "3des": "عدس", "m3dnous": "معدنوس",
        "gazouz": "قازوز", "so2al": "سؤال", "masa2": "مساء", "ebda3": "ابداع", "7alal": "حلال",
        "7ram": "حرام", "3ib": "عيب", "7kaya": "حكاية", "9alb": "قلب", "7olm": "حلم",
        "3a9l": "عقل", "2amal": "أمل", "5otwa": "خطوة", "7a9i9a": "حقيقة", "tawssil": "توصيل",
        "souma": "سومة", "melyoun": "مليون", "khouya": "خويا", "khti": "اختي", "walou": "والو",
        "nchri": "نشري", "ghodwa": "غدوة", "lyoum": "اليوم", "lbareh": "البارح",
        "we9tach": "وقتاش", "kifach": "كيفاش", "3lach": "علاش", "bsah": "بصح",
        "mrigel": "مريقل", "mrigla": "مريقلة", "ye3tik": "يعطيك", "sa7tek": "صحتك",
        "7ob": "حب", "9ima": "قيمة", "3ayla": "عايلة", "dar": "دار", "khedma": "خدمة",
    }
    for k, v in safe_dz_pairs.items():
        if k not in overrides and k not in fr_wl:
            overrides[k] = v
            added_az += 1

    arbml_p = RAW_DIR / "arabizi/arbml__Arabizi_Transliteration/data/train-00000-of-00001-600f00d132ab2179.parquet"
    if arbml_p.exists():
        df_a = pd.read_parquet(arbml_p)
        for az_w, ar_w in zip(df_a["Arabize"], df_a["Arabic"]):
            if added_az >= 220:
                break
            k = str(az_w or "").strip().lower()
            v = str(ar_w or "").strip()
            if (
                len(k) >= 4 and len(k) <= 12
                and re.fullmatch(r"[a-z0-9]+", k)
                and re.search(r"[23579]", k)  # avoid Gulf '6'/'8'
                and not k.endswith("h")
                and re.fullmatch(r"[\u0621-\u064A]{3,12}", v)
                and k not in overrides and k not in fr_wl
            ):
                overrides[k] = v
                added_az += 1

    az["overrides"] = overrides
    az_path.write_text(json.dumps(az, ensure_ascii=False, indent=2), encoding="utf-8")
    stats["arabizi_overrides_added"] = added_az

    # 4. Enrich profanity.json carefully with non-ambiguous Arabizi slurs
    prof_path = DATA_DIR / "profanity.json"
    prof = json.loads(prof_path.read_text(encoding="utf-8"))
    existing_terms = {t.get("term", "").lower() for t in prof.get("terms", [])}
    extra_prof = [
        {"term": "mo6a5allef", "ar": "متخلف", "arabizi": ["mo6a5allef", "motakhalef", "metkhalef", "m5lf"], "category": "harassment", "severity": "medium"},
        {"term": "ka7ba", "ar": "قحبة", "arabizi": ["ka7ba", "ka7beh", "9a7ba", "qahba", "kahba"], "category": "sexual_harassment", "severity": "high"},
        {"term": "sharmouta", "ar": "شرموطة", "arabizi": ["sharmouta", "sharmo6ah", "charmouta", "chermouta"], "category": "sexual_harassment", "severity": "high"},
        {"term": "5ara", "ar": "خرى", "arabizi": ["5ara", "khara", "5ra", "khra", "khraaaaa"], "category": "profanity", "severity": "medium"},
        {"term": "zamel", "ar": "زامل", "arabizi": ["zamel", "zaml", "zammel"], "category": "hate_speech", "severity": "high"},
    ]
    added_prof = 0
    for item in extra_prof:
        if item["term"] not in existing_terms:
            prof["terms"].append(item)
            added_prof += 1
    prof_path.write_text(json.dumps(prof, ensure_ascii=False, indent=2), encoding="utf-8")
    stats["profanity_added"] = added_prof

    return stats


def _extract_bio_spans(tokens: List[str], tags: List[Any], label_names: Optional[List[str]] = None) -> Dict[str, Counter[str]]:
    out: Dict[str, Counter[str]] = {"PER": Counter(), "ORG": Counter(), "LOC": Counter(), "MISC": Counter()}
    sw_lat = {"les", "la", "le", "de", "du", "des", "el", "al", "et", "un", "une", "en", "au", "aux", "ben", "ou"}
    cur_lbl: Optional[str] = None
    cur_toks: List[str] = []

    def flush() -> None:
        nonlocal cur_lbl, cur_toks
        if cur_lbl and cur_toks:
            phrase = " ".join(cur_toks).strip()
            low = phrase.lower()
            if len(phrase) >= 3 and low not in sw_lat and not low.isdigit():
                out.setdefault(cur_lbl, Counter())[phrase] += 1
        cur_lbl = None
        cur_toks = []

    for tok, raw_tag in zip(tokens, tags):
        tag_str = str(raw_tag)
        if label_names and isinstance(raw_tag, int) and 0 <= raw_tag < len(label_names):
            tag_str = label_names[raw_tag]
        elif isinstance(raw_tag, int):
            # ELNER classic CoNLL tag order if int: 0=O, 1=B-PER, 2=I-PER, 3=B-ORG, 4=I-ORG, 5=B-LOC, 6=I-LOC, 7=B-MISC, 8=I-MISC
            tag_map = {0: "O", 1: "B-PER", 2: "I-PER", 3: "B-ORG", 4: "I-ORG", 5: "B-LOC", 6: "I-LOC", 7: "B-MISC", 8: "I-MISC"}
            tag_str = tag_map.get(raw_tag, "O")

        if tag_str.startswith("B-"):
            flush()
            cur_lbl = tag_str[2:].upper()
            cur_toks = [str(tok)]
        elif tag_str.startswith("I-") and cur_lbl == tag_str[2:].upper():
            cur_toks.append(str(tok))
        else:
            flush()
    flush()
    return out


def build_rag_packs(heldout: Set[str]) -> Dict[str, int]:
    PACKS_DIR.mkdir(parents=True, exist_ok=True)
    counts: Dict[str, int] = {}

    # 1. Clean Statutory Law RAG Pack (zeynou09/algerian-law-articles + LegalBench)
    law_entries: List[Dict[str, Any]] = []
    law_p = RAW_DIR / "law_qa/zeynou09__algerian-law-articles/data/train-00000-of-00001.parquet"
    seen_law: Set[str] = set()
    if law_p.exists():
        df_law = pd.read_parquet(law_p)
        law_fr_map = {
            "family_law": "Code de la Famille Algérien",
            "penal_code": "Code Pénal Algérien",
            "traffic_law": "Code de la Route Algérien",
        }
        for idx, row in df_law.iterrows():
            txt = clean_social_text(str(row.get("text", "")), keep_mentions=True)
            art_no = str(row.get("article_number", "")).strip()
            ltype = str(row.get("law_type", "law")).strip()
            src = str(row.get("source", "")).replace(".pdf", "").replace("_", " ")
            if len(txt) < 20 or txt in seen_law:
                continue
            seen_law.add(txt)
            law_entries.append({
                "id": f"law_art_{ltype}_{idx}",
                "category": "law_and_rights",
                "title_ar": f"المادة {art_no} — {src}" if art_no else src,
                "title_fr": f"Article {art_no} — {law_fr_map.get(ltype, ltype)}",
                "content_darja": txt,
                "keywords": [k for k in [f"المادة {art_no}", src, ltype, law_fr_map.get(ltype, "")] if k],
                "official_note": f"مرجع تشريعي جزائري: {src}",
            })

    lb_p = RAW_DIR / "law_qa/himibraa__AlgerianLegalBench/AlgerianLegalBench_v3.0.json"
    if lb_p.exists():
        lb = json.loads(lb_p.read_text(encoding="utf-8"))
        q_items = lb.get("questions") or lb.get("queries") or (lb if isinstance(lb, list) else [])
        for idx, item in enumerate(q_items):
            if not isinstance(item, dict):
                continue
            q = clean_social_text(str(item.get("question") or item.get("query") or ""), keep_mentions=True)
            ans = clean_social_text(str(item.get("ground_truth_answer") or item.get("answer") or item.get("ground_truth") or item.get("article") or ""), keep_mentions=True)
            if len(q) >= 12 and len(ans) >= 15 and norm_hash_key(q) not in heldout:
                law_entries.append({
                    "id": f"law_bench_{idx}",
                    "category": "law_and_rights",
                    "title_ar": q[:110],
                    "title_fr": str(item.get("category") or "Jurisprudence Algérienne"),
                    "content_darja": f"السؤال: {q}\nالجواب القانوني: {ans}",
                    "keywords": [str(item.get("category", "قانون"))],
                    "official_note": "AlgerianLegalBench v3.0",
                })

    if law_entries:
        (PACKS_DIR / "pack_law_kb.json").write_text(
            json.dumps({"version": "2.0", "source": "zeynou09/algerian-law-articles + AlgerianLegalBench", "entries": law_entries}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        counts["pack_law_kb"] = len(law_entries)

    # 2. Clean Tamazight / Kabyle RAG Pack (DGLAI + AmaWar proverbs/idioms + Kabyle-French)
    tam_entries: List[Dict[str, Any]] = []
    dglai_p = RAW_DIR / "tamazight/Tamazight-NLP__DGLAI/dglai_examples.tsv"
    if dglai_p.exists():
        df_dg = pd.read_csv(dglai_p, sep="\t").dropna()
        for idx, row in df_dg.head(500).iterrows():
            zgh = str(row.get("zgh", "")).strip()
            fr = str(row.get("fr", "")).strip()
            ar = str(row.get("ar", "")).strip()
            if zgh and (fr or ar):
                tam_entries.append({
                    "id": f"tam_dglai_{idx}",
                    "category": "tamazight_heritage",
                    "title_ar": f"{zgh} — {ar}",
                    "title_fr": fr,
                    "content_darja": f"الأمازيغية (تيفيناغ): {zgh}\nالعربية: {ar}\nالفرنسية: {fr}",
                    "keywords": [zgh, ar, fr, "tamazight", "أمازيغية"],
                    "official_note": "Tamazight-NLP/DGLAI",
                })

    for am_name in ("proverbs.tsv", "idioms.tsv", "expressions.tsv"):
        am_p = RAW_DIR / "tamazight/Tamazight-NLP__AmaWar" / am_name
        if am_p.exists():
            with open(am_p, encoding="utf-8", errors="ignore") as f:
                reader = csv.reader(f, delimiter="\t")
                header = next(reader, None)
                for idx, cols in enumerate(reader):
                    if idx >= 150 or len(cols) < 2:
                        break
                    tam_txt = cols[0].strip()
                    trans = " | ".join(c.strip() for c in cols[1:3] if c.strip())
                    if len(tam_txt) >= 5 and trans:
                        tam_entries.append({
                            "id": f"tam_amawar_{am_name[:-4]}_{idx}",
                            "category": "tamazight_heritage",
                            "title_ar": tam_txt[:90],
                            "title_fr": trans[:90],
                            "content_darja": f"التعبير الأمازيغي: {tam_txt}\nالمعنى والترجمة: {trans}",
                            "keywords": ["tamazight", "kabyle", "أمازيغية", am_name[:-4]],
                            "official_note": "Tamazight-NLP/AmaWar",
                        })

    if tam_entries:
        (PACKS_DIR / "pack_tamazight_kb.json").write_text(
            json.dumps({"version": "2.0", "source": "Tamazight-NLP/DGLAI + AmaWar", "entries": tam_entries}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        counts["pack_tamazight_kb"] = len(tam_entries)

    # 3. Clean Medical Algerian RAG Pack (Moroccan-filtered!)
    med_entries: List[Dict[str, Any]] = []
    med_p = RAW_DIR / "medical_qa/abdeldjalil-smaili__algerian-medical-llm-v3/data/train-00000-of-00001.parquet"
    if med_p.exists():
        df_m = pd.read_parquet(med_p)
        for idx, raw_t in enumerate(df_m["text"].dropna().astype(str)):
            if len(med_entries) >= 350:
                break
            if norm_hash_key(raw_t) in heldout:
                continue
            ok, _ = is_clean_algerian(raw_t, allow_msa=True)
            if not ok:
                continue
            m_in = re.search(r"### Input:\s*(.*?)\s*### Response:\s*(.*)", raw_t, re.DOTALL)
            if not m_in:
                continue
            q, ans = clean_social_text(m_in.group(1)), clean_social_text(m_in.group(2))
            if 15 <= len(q) <= 220 and 25 <= len(ans) <= 600:
                med_entries.append({
                    "id": f"med_dz_{idx}",
                    "category": "health_guidance",
                    "title_ar": q[:100],
                    "title_fr": "Information Médicale Générale",
                    "content_darja": f"السؤال: {q}\nالتوجيه العام: {ans}",
                    "keywords": q.split()[:5],
                    "official_note": "إرشاد صحي عام — لا يغني عن استشارة الطبيب المختص.",
                })
    if med_entries:
        (PACKS_DIR / "pack_medical_kb.json").write_text(
            json.dumps({"version": "1.0", "source": "abdeldjalil-smaili/algerian-medical-llm-v3 (DZ filtered)", "entries": med_entries}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        counts["pack_medical_kb"] = len(med_entries)

    # 4. Real-Estate Algerian Guide RAG Pack
    re_tr = RAW_DIR / "ner_names/81melody__algerian-realestate-ner-dataset/train.json"
    re_entries = [
        {
            "id": "realestate_docs_dz",
            "category": "real_estate",
            "title_ar": "الوثائق العقارية الرسمية في الجزائر (الدفتر العقاري وعقد الملكية)",
            "title_fr": "Documents immobiliers en Algérie (Livret foncier, Acte notarié)",
            "content_darja": "في بيع وشراء العقار بالجزائر، الدفتر العقاري (Livret foncier) وعقد الملكية الموثق المشهر هما أقوى وثيقتين، عكس العقد العرفي أو التنازل الإداري الذي لا ينقل الملكية قانونياً.",
            "keywords": ["عقار", "دفتر عقاري", "عقد ملكية", "livret foncier", "شقة", "فيلا", "بيع"],
            "official_note": "استشر دائماً موثقاً معتمداً وتحقق من شهادة المطابقة ورخصة البناء.",
        },
        {
            "id": "realestate_programs_dz",
            "category": "real_estate",
            "title_ar": "صيغ السكن في الجزائر (عدل AADL، الترقوي LPA / LPP، الاجتماعي)",
            "title_fr": "Formules de logement Algérie (AADL, LPA, LPP, Promotionnel)",
            "content_darja": "توجد عدة صيغ سكنية في الجزائر: سكنات البيع بالإيجار (AADL)، السكن الترقوي المدعم (LPA)، السكن الترقوي العمومي (LPP)، والترقوي الحر، إضافة إلى تصنيفات F2 و F3 و F4 و F5.",
            "keywords": ["aadl", "lpa", "lpp", "سكن", "f3", "f4", "شقة", "عدل"],
            "official_note": "القانون يمنع التنازل غير القانوني عن سكنات عدل والترقوي قبل انقضاء المدة القانونية.",
        },
    ]
    if re_tr.exists():
        rows = json.loads(re_tr.read_text(encoding="utf-8"))
        for idx, r in enumerate(rows[:150]):
            toks = r.get("tokens") or []
            txt = " ".join(toks).strip()
            if len(txt) >= 35 and len(re_entries) < 80:
                re_entries.append({
                    "id": f"realestate_ex_{idx}",
                    "category": "real_estate",
                    "title_ar": f"إعلان عقاري جزائري: {txt[:70]}",
                    "title_fr": "Annonce immobilière algérienne",
                    "content_darja": txt,
                    "keywords": ["عقار", "بيع", "كراء", "شقة", "فيلا"],
                    "official_note": "81melody/algerian-realestate-ner-dataset",
                })
    (PACKS_DIR / "pack_realestate_kb.json").write_text(
        json.dumps({"version": "1.0", "source": "curated + 81melody/algerian-realestate-ner-dataset", "entries": re_entries}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    counts["pack_realestate_kb"] = len(re_entries)

    # 5. Clean ELNER-DZ entities pack if ELNER-DZ downloaded, OR scrub stopwords from existing pack_elner_entities.json
    elner_raw = RAW_DIR / "ner_names/HadjerHaninebgt7878__ELNER-DZ/data.json"
    elner_out = PACKS_DIR / "pack_elner_entities.json"
    if elner_raw.exists() and elner_raw.stat().st_size > 1_000_000:
        agg: Dict[str, Counter[str]] = {"PER": Counter(), "ORG": Counter(), "LOC": Counter(), "MISC": Counter()}
        raw_txt = elner_raw.read_text(encoding="utf-8", errors="ignore").strip()
        records = []
        if raw_txt.startswith("["):
            records = json.loads(raw_txt)
        else:
            for line in raw_txt.splitlines():
                if line.strip():
                    try:
                        records.append(json.loads(line))
                    except Exception:
                        pass
        for rec in records:
            if isinstance(rec, dict) and "tokens" in rec and ("ner_tags" in rec or "tags" in rec):
                spans = _extract_bio_spans(rec["tokens"], rec.get("ner_tags") or rec.get("tags") or [])
                for k, cnt in spans.items():
                    agg.setdefault(k, Counter()).update(cnt)
        cleaned_ents = {
            k: [{"text": txt, "count": int(cnt)} for txt, cnt in cnt_map.most_common(300)]
            for k, cnt_map in agg.items()
        }
        elner_out.write_text(
            json.dumps({"version": "2.0", "source": "HadjerHaninebgt7878/ELNER-DZ (BIO decoded)", "entities": cleaned_ents}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        counts["pack_elner_entities"] = sum(len(v) for v in cleaned_ents.values())
    elif elner_out.exists():
        cur_elner = json.loads(elner_out.read_text(encoding="utf-8"))
        sw_noise = {"les", "la", "le", "el", "al", "de", "du", "des", "et", "ben", "verts", "en", "au", "l"}
        for k, lst in cur_elner.get("entities", {}).items():
            cur_elner["entities"][k] = [x for x in lst if str(x.get("text", "")).lower() not in sw_noise and len(str(x.get("text", ""))) >= 3]
        elner_out.write_text(json.dumps(cur_elner, ensure_ascii=False, indent=2), encoding="utf-8")
        counts["pack_elner_entities_scrubbed"] = sum(len(v) for v in cur_elner.get("entities", {}).values())

    return counts


def build_clean_corpora(heldout: Set[str]) -> Dict[str, Any]:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    pre_path = CLEAN_DIR / "pretrain_algerian.jsonl"
    sft_path = CLEAN_DIR / "sft_algerian.jsonl"
    dpo_path = CLEAN_DIR / "dpo_algerian.jsonl"
    az_path = CLEAN_DIR / "arabizi_parallel.jsonl"

    seen_pre: Set[str] = set()
    seen_sft: Set[str] = set()
    seen_az: Set[str] = set()
    pre_counts: Counter[str] = Counter()
    sft_counts: Counter[str] = Counter()
    rejected_counts: Counter[str] = Counter()
    dpo_n = 0
    az_n = 0

    with open(pre_path, "w", encoding="utf-8") as f_pre, \
         open(sft_path, "w", encoding="utf-8") as f_sft, \
         open(dpo_path, "w", encoding="utf-8") as f_dpo, \
         open(az_path, "w", encoding="utf-8") as f_az:

        def emit_pre(text: str, source: str, style: str = "arabic_dz") -> None:
            t = clean_social_text(text)
            h = norm_hash_key(t)
            if h in heldout or h in seen_pre:
                return
            ok, reason = is_clean_algerian(t, allow_msa=True, allow_tamazight=(style == "tamazight"))
            if not ok and style != "kabyle":
                rejected_counts[reason] += 1
                return
            seen_pre.add(h)
            f_pre.write(json.dumps({"text": t, "source": source, "style": style}, ensure_ascii=False) + "\n")
            pre_counts[source] += 1

        def emit_sft(instruction: str, user_input: str, output: str, source: str, task: str) -> None:
            out_cln = clean_social_text(output, keep_mentions=True)
            in_cln = clean_social_text(user_input, keep_mentions=True)
            h = norm_hash_key(in_cln or out_cln)
            if h in heldout or h in seen_sft or len(out_cln) < 3:
                return
            seen_sft.add(h)
            f_sft.write(json.dumps({"instruction": instruction, "input": in_cln, "output": out_cln, "source": source, "task": task}, ensure_ascii=False) + "\n")
            sft_counts[source] += 1

        # 1. touati-kamel 50k Algerian Arabic <-> English
        tk_p = RAW_DIR / "translation/touati-kamel__algerian-arabic-english-translation-50k/data/algerian_translation_50k.jsonl"
        if tk_p.exists():
            with open(tk_p, encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    r = json.loads(line)
                    ar = clean_social_text(r.get("Arabic", ""))
                    en = clean_social_text(r.get("English", ""))
                    if len(ar) >= 6:
                        emit_pre(ar, "touati_kamel_50k")
                        if len(en) >= 6 and not _RE_MOROCCAN.search(ar):
                            emit_sft("ترجم الجملة من الإنجليزية إلى الدارجة الجزائرية.", en, ar, "touati_kamel_50k", "translation_en_dz")

        # 2. asce3/algerian-chat-messages (373k authentic Algerian chat)
        chat_p = RAW_DIR / "conversations/asce3__algerian-chat-messages/algerian-chat-messages.jsonl"
        if chat_p.exists():
            with open(chat_p, encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    txt = json.loads(line).get("text", "")
                    emit_pre(txt, "asce3_algerian_chat")

        # 3. DarjaCore/Algerian-Darja-QA (10 shards, ~400k rows!)
        qa_dir = RAW_DIR / "qa_corpus/DarjaCore__Algerian-Darja-QA/data"
        if qa_dir.exists():
            for pq in sorted(qa_dir.glob("*.parquet")):
                df_q = pd.read_parquet(pq)
                for q_raw, a_raw in zip(df_q["question"], df_q["answer"]):
                    q = clean_social_text(str(q_raw or ""))
                    a = clean_social_text(str(a_raw or ""))
                    if len(q) >= 8 and len(a) >= 12 and not _RE_MOROCCAN.search(q) and not _RE_MOROCCAN.search(a):
                        emit_pre(f"{q}\n{a}", "darjacore_algerian_qa")
                        emit_sft("أجب على السؤال التالي بالدارجة الجزائرية.", q, a, "darjacore_algerian_qa", "qa_dz")

        # 4. Telegram DarjaCore/algerian-darja-sample (if present)
        tg_dir = RAW_DIR / "conversations/DarjaCore__algerian-darja-sample"
        if tg_dir.exists():
            for pq in sorted(tg_dir.rglob("*.parquet")):
                df_t = pd.read_parquet(pq)
                col = "text" if "text" in df_t.columns else df_t.columns[0]
                for txt in df_t[col].dropna().astype(str):
                    emit_pre(txt, "darjacore_telegram_dz")

        # 5. zeynou09/algerian-law-articles & 81melody/algerian-family-law-qa
        law_p = RAW_DIR / "law_qa/zeynou09__algerian-law-articles/data/train-00000-of-00001.parquet"
        if law_p.exists():
            df_l = pd.read_parquet(law_p)
            for art_no, txt, ltype in zip(df_l["article_number"], df_l["text"], df_l["law_type"]):
                emit_pre(f"المادة {art_no} ({ltype}): {txt}", "algerian_law_articles")
        fl_p = RAW_DIR / "law_qa/81melody__algerian-family-law-qa/biencoder_train.jsonl"
        if fl_p.exists():
            with open(fl_p, encoding="utf-8") as f:
                for line in f:
                    r = json.loads(line)
                    q = str(r.get("query") or r.get("question") or "").strip()
                    pos = r.get("positive") or r.get("pos") or []
                    ans = pos[0] if isinstance(pos, list) and pos else str(pos)
                    if q and ans:
                        emit_sft("أجب قانونياً بالاستناد إلى قانون الأسرة الجزائري.", q, str(ans), "algerian_family_law_qa", "legal_qa")

        # 6. 81melody/algerian-realestate-ner-dataset train -> SFT extraction
        re_tr = RAW_DIR / "ner_names/81melody__algerian-realestate-ner-dataset/train.json"
        if re_tr.exists():
            id2l = json.loads((RAW_DIR / "ner_names/81melody__algerian-realestate-ner-dataset/id2label.json").read_text(encoding="utf-8"))
            rows = json.loads(re_tr.read_text(encoding="utf-8"))
            for r in rows[:3000]:
                toks = r.get("tokens", [])
                tags = r.get("ner_tags", [])
                txt = " ".join(toks)
                spans = _extract_bio_spans(toks, tags, [id2l[str(i)] for i in range(len(id2l))])
                flat = {k: list(cnt.keys()) for k, cnt in spans.items() if cnt}
                if txt and flat and norm_hash_key(txt) not in heldout:
                    emit_sft("استخرج كيانات العقار من الإعلان الجزائري التالي بصيغة JSON.", txt, json.dumps(flat, ensure_ascii=False), "algerian_realestate_ner", "ner_realestate")

        # 7. Medical LLM v3 (filtered for authentic DZ / MSA, strictly excluding test split & Moroccan)
        med_tr = RAW_DIR / "medical_qa/abdeldjalil-smaili__algerian-medical-llm-v3/data/train-00000-of-00001.parquet"
        if med_tr.exists():
            df_m = pd.read_parquet(med_tr)
            for raw_t in df_m["text"].dropna().astype(str):
                if norm_hash_key(raw_t) in heldout or _RE_MOROCCAN.search(raw_t):
                    continue
                m_in = re.search(r"### Input:\s*(.*?)\s*### Response:\s*(.*)", raw_t, re.DOTALL)
                if m_in:
                    q, a = m_in.group(1).strip(), m_in.group(2).strip()
                    emit_pre(f"{q}\n{a}", "algerian_medical_v3_clean")
                    emit_sft("أجب على السؤال الطبي التالي بدقة مع التذكير باستشارة الطبيب.", q, a, "algerian_medical_v3_clean", "medical_qa")

        # 8. Kabyle-French & DGLAI Tamazight pairs
        kab_p = RAW_DIR / "tamazight/Sifal__Kabyle-French/Sentence pairs in Kabyle-French - 2023-07-18.tsv"
        if kab_p.exists():
            with open(kab_p, encoding="utf-8", errors="ignore") as f:
                reader = csv.reader(f, delimiter="\t")
                for idx, cols in enumerate(reader):
                    if idx >= 40000 or len(cols) < 4:
                        break
                    kab, fr = cols[1].strip(), cols[3].strip()
                    if len(kab) >= 6 and len(fr) >= 6:
                        h = norm_hash_key(kab)
                        if h not in seen_pre and h not in heldout:
                            seen_pre.add(h)
                            f_pre.write(json.dumps({"text": kab, "source": "sifal_kabyle_french", "style": "kabyle"}, ensure_ascii=False) + "\n")
                            pre_counts["sifal_kabyle_french"] += 1
                        if idx < 15000:
                            emit_sft("Traduire du kabyle vers le français.", kab, fr, "sifal_kabyle_french", "translation_kab_fr")

        # 9. Sentiment & Reviews train split for pretraining (strictly heldout-safe!)
        dz_rev = RAW_DIR / "sentiment/dz_algerian_reviews.csv"
        if dz_rev.exists():
            for txt in pd.read_csv(dz_rev)["comment"].dropna().astype(str):
                emit_pre(txt, "dz_algerian_reviews")

        # 10. DziriAlign DPO + SFT
        align_p = SCRATCH_DIR / "DziriAlign.jsonl"
        if align_p.exists():
            with open(align_p, encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    r = json.loads(line)
                    pr = clean_social_text(str(r.get("prompt") or r.get("question") or ""))
                    ch = clean_social_text(str(r.get("chosen") or r.get("response") or ""))
                    rj = clean_social_text(str(r.get("rejected") or ""))
                    if pr and ch and norm_hash_key(pr) not in heldout:
                        emit_sft("تحدث بالدارجة الجزائرية الأصيلة بأسلوب مهذب وطبيعي.", pr, ch, "dziri_align", "alignment")
                        if rj:
                            f_dpo.write(json.dumps({"prompt": pr, "chosen": ch, "rejected": rj, "source": "dziri_align"}, ensure_ascii=False) + "\n")
                            dpo_n += 1

        # 11. Parallel Arabizi -> Arabic pairs (arbml + Moroccan-filtered medievalo + safe local pairs)
        for src_name, p, col_az, col_ar, filter_dz in [
            ("arbml", RAW_DIR / "arabizi/arbml__Arabizi_Transliteration/data/train-00000-of-00001-600f00d132ab2179.parquet", "Arabize", "Arabic", False),
            ("medievalo", RAW_DIR / "arabizi/medievalo__arabizi-msa-transliteration/data/train-00000-of-00001.parquet", "latin", "arabic", True),
        ]:
            if p.exists():
                df_az = pd.read_parquet(p)
                for az_t, ar_t in zip(df_az[col_az], df_az[col_ar]):
                    az_s = clean_social_text(str(az_t or ""))
                    ar_s = clean_social_text(str(ar_t or ""))
                    if not az_s or not ar_s or len(az_s) < 2 or len(ar_s) < 2:
                        continue
                    if filter_dz and (_RE_MOROCCAN.search(ar_s) or _RE_MOROCCAN.search(az_s)):
                        continue
                    hk = norm_hash_key(az_s)
                    if hk in seen_az or hk in heldout:
                        continue
                    seen_az.add(hk)
                    f_az.write(json.dumps({"arabizi": az_s, "arabic": ar_s, "source": src_name}, ensure_ascii=False) + "\n")
                    az_n += 1

    manifest = {
        "raw_source_dir": str(RAW_DIR),
        "heldout_excluded_hashes": len(heldout),
        "pretrain_total": sum(pre_counts.values()),
        "pretrain_by_source": dict(pre_counts),
        "sft_total": sum(sft_counts.values()),
        "sft_by_source": dict(sft_counts),
        "dpo_total": dpo_n,
        "arabizi_parallel_total": az_n,
        "rejected_counts": dict(rejected_counts),
    }
    (CLEAN_DIR / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    heldout = collect_heldout_hashes()
    print(f"[INFO] Held-out excluded hash count: {len(heldout)}")
    lex_stats = enrich_runtime_lexicons(heldout)
    print("[LEXICONS]", json.dumps(lex_stats, ensure_ascii=False))
    pack_stats = build_rag_packs(heldout)
    print("[PACKS]", json.dumps(pack_stats, ensure_ascii=False))
    corpus_stats = build_clean_corpora(heldout)
    print("[CORPORA]", json.dumps({k: v for k, v in corpus_stats.items() if k != "pretrain_by_source" and k != "sft_by_source"}, ensure_ascii=False))
    print("  Pretrain breakdown:", corpus_stats["pretrain_by_source"])
    print("  SFT breakdown:", corpus_stats["sft_by_source"])


if __name__ == "__main__":
    main()
