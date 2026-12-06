"""Streaming, RAM-safe Algerian Darja corpus cleaner & dataset builder.

Builds four deduplicated, contamination-free, quality-scored datasets using
constant-memory streaming (line-by-line JSONL/CSV and batched Parquet reads)
and 64-bit Blake2b hash deduplication to protect 8 GB RAM machines:

1. pretraining_corpus.jsonl : Chunked Darja + code-switching pretraining text
2. sft_clean.jsonl          : Curated SFT instruction/chat pairs (train/dev)
3. dpo_clean.jsonl          : Cleaned + constructed DPO preference pairs
4. arabizi_pairs.jsonl      : Parallel Arabizi <-> Arabic Darja pairs
5. manifest.json            : Detailed counts, rejection stats, leakage audit

Usage:
    python scripts/build_clean_algerian_corpus.py
    python scripts/build_clean_algerian_corpus.py --output-dir D:/dz_clean_corpus
"""
from __future__ import annotations

import argparse
import csv
import gc
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional, Set, Tuple

ROOT = Path(__file__).resolve().parent.parent
PY_PKG = ROOT / "packages" / "python"
if str(PY_PKG) not in sys.path:
    sys.path.insert(0, str(PY_PKG))

from darja_nlp.arabizi import ArabiziOptions, arabizi_to_arabic
from darja_nlp.dialect import detect_dialect
from darja_nlp.normalizer import normalize
from darja_nlp.profanity import detect_profanity

try:
    import pyarrow.parquet as pq
except ImportError:  # pragma: no cover - optional for Parquet inputs
    pq = None  # type: ignore[assignment]


DATA_DIR = ROOT / "data"
SCRATCH_DIR = ROOT / "scratch_corpus"
DEFAULT_OUT_DIR = DATA_DIR / "clean_corpus"

_RE_URL = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_RE_MENTION = re.compile(r"@[A-Za-z0-9_]{2,}")
_RE_BIDI = re.compile(r"[\u200b-\u200f\u202a-\u202e\ufeff]")
_RE_WS = re.compile(r"\s+")
# Collapse only repeated letters (never collapse digits in prices like 4000 or 10000!)
_RE_ELONG = re.compile(r"([a-zA-Z\u0621-\u064A])\1{2,}")
_RE_ARABIC_CHARS = re.compile(r"[\u0600-\u06FF]")
_RE_LATIN_CHARS = re.compile(r"[a-zA-Z]")
_RE_ARABIZI_DIGIT = re.compile(r"(?:[a-zA-Z][2356789]|[2356789][a-zA-Z])")
_RE_TOKEN = re.compile(r"[a-zA-Z0-9\u0600-\u06FF']+")
_RE_SENTENCE_SPLIT = re.compile(r"(?<=[.!؟?\n])\s+")

_SPAM_SUBSTRINGS = (
    "t.me/",
    "http://",
    "https://",
    "اشترك",
    "تابعوني",
    "قناتي",
    "ملصقات",
    "كود خصم",
    "subscribe",
    "abonne",
    "abonné",
    "cliquer sur le lien",
    "ممنوع النشر",
)

# High-precision Algerian markers (Arabic + Arabizi)
_ALGERIAN_AR_MARKERS = frozenset({
    "واش", "وش", "بصح", "برك", "تاع", "نتاع", "درك", "ضرك", "دروك", "ضروك",
    "شحال", "شكون", "علاه", "علاش", "علاخاطر", "خاطرش", "بزاف", "مليح", "مليحة",
    "غايا", "خويا", "خوتي", "ختي", "ياخو", "يما", "لالا", "واه", "ايه", "كاش",
    "مكانش", "ماكانش", "ماكاش", "راني", "راك", "راكي", "راهم", "راهو", "راها",
    "حاب", "حابة", "باغي", "باغية", "ندير", "نديرو", "يدير", "تدي", "ندو",
    "صحا", "صحة", "صحيت", "عيشك", "يعيشك", "يعطيك", "ربي", "نشاء", "انشاء",
    "زعما", "شغل", "كيما", "باش", "عندي", "عندو", "عندها", "دزاير", "الجزائر",
    "جزائري", "جزائرية", "مليون", "ملاين", "دورو", "سنتيم", "دينار", "سومة",
    "حبة", "حبات", "سلعة", "كوموند", "نكوموندي", "توصيل", "ليفريزون", "ولاية",
    "بلدية", "مريقل", "مريڤل", "بالمزيا", "تالمون", "سيرتو", "ديجا", "فغيمو",
    "نورمال", "هايل", "هايلة", "واعر", "شابة", "شباب", "شابين", "مهبول", "مهابيل",
    "حشومة", "صافا", "لاباس", "والو", "ديما", "جامي", "تاني", "ثاني", "مبعد",
    "ومبعد", "منبعد", "معليش", "تاعي", "تاعك", "تاعنا", "ارواح", "اقعد", "قولي",
    "قالي", "قتلو", "قتلك", "نروح", "نشري", "ڨاع", "قاع", "كولش", "كولشي",
    "ليوما", "غدوة", "البارح", "شوالا", "شاكاين", "قداش", "ياسر", "باهي", "كفاه",
    "ماشي", "علاه", "خو", "خاوتي", "صحبي", "صاحبي", "وليدي", "بنتي", "مكاش",
    "هادا", "هادي", "هادو", "شوية", "شوي", "حاجة", "دراهم", "الدراهم", "الخدمة",
})

_ALGERIAN_LATIN_MARKERS = frozenset({
    "wach", "wch", "wesh", "bessah", "bsh", "bark", "brk", "ta3", "taa", "nta3",
    "drk", "dork", "chhal", "ch7al", "chkoun", "chkoune", "3lah", "3lach", "bzaf",
    "bezzaf", "mlih", "mli7", "ghaya", "khouya", "khoya", "kho", "khti", "khouti",
    "lala", "wah", "eyh", "kach", "kayan", "kayen", "makach", "makanach", "rani",
    "rak", "raki", "rahi", "raho", "rahou", "rahom", "hab", "7ab", "baghi", "ndir",
    "ndiro", "saha", "sa7a", "sahit", "sa7it", "3aychek", "ya3tik", "rabi", "nchallah",
    "nchlh", "inchallah", "za3ma", "zama", "chghol", "kima", "bach", "3andi", "3ando",
    "dzair", "dz", "djazair", "melyoun", "mlyon", "mlayen", "doro", "souma", "hba",
    "habba", "sel3a", "commande", "ncommandi", "livraison", "wilaya", "mrigel",
    "mreguel", "blamziya", "tellement", "surtout", "deja", "vraiment", "normal",
    "hayel", "wa3er", "chaba", "chbab", "mahboul", "hchouma", "7chouma", "cv", "sava",
    "labas", "walo", "walou", "dima", "jamais", "tani", "mba3d", "ma3lich", "ma3liche",
    "ta3i", "ta3ek", "arwah", "gouli", "9olli", "gali", "9ali", "wallah", "wlh",
    "wlah", "hmdlh", "hamdoulah", "bsahtek", "bsa7tek", "mrehba", "marhba", "ga3",
    "9a3", "koulchi", "kolchi", "lyoum", "ghodwa", "lbareh", "9dach", "yaser",
    "bahi", "kifah", "machi", "had", "hada", "hadi", "hadou", "chwiya", "chwaya",
    "drahem", "khedma", "nrml", "mdr", "hh", "hhh",
})

# Non-Algerian markers used to filter Moroccan/Egyptian/Levantine/Gulf noise when Algerian hits are absent
_FOREIGN_DIALECT_MARKERS = frozenset({
    # Moroccan
    "دابا", "عافاك", "زوين", "زوينين", "مزيان", "مزيانة", "كايدير", "كتدير",
    "كنهضر", "هادشي", "دغيا", "واخا", "فيناهو", "أشنو", "سير فحالك", "بغيتي",
    "daba", "3afak", "zwina", "zwin", "mezyan", "mzyan", "wakha", "hadchi", "deghya",
    # Egyptian
    "ازيك", "ازاي", "كده", "علشان", "عشان", "عايز", "عايزة", "مفيش", "ايه ده",
    "بتاع", "بتاعة", "دلوقتي", "كويس", "كويسة", "هتعمل", "مش عارف", "اوي",
    "ezayak", "ezay", "keda", "3ashan", "3ayez", "mafish", "kwayes",
    # Levantine / Gulf
    "هيك", "كتير", "بدي", "مشان", "شلونك", "ليش", "شو هاد", "منيح", "منيحة",
    "ايش", "ابغى", "السالفة", "هلا بيك", "ktiiir", "ktir", "baddi", "shu", "chlounak",
})

# Common Italian/Spanish/German words seen in noisy multilingual web scrapes
_FOREIGN_EURO_STOPWORDS = frozenset({
    "della", "delle", "degli", "nell", "nella", "questo", "questa", "sono", "molto",
    "sentire", "anche", "perche", "perché", "ciao", "grazie", "bellissimo", "bella",
    "para", "pero", "como", "esta", "estoy", "gracias", "muy", "bueno", "porque",
    "und", "nicht", "ich", "das", "ist", "ein", "eine", "mit", "für", "auf",
    "the", "and", "that", "this", "with", "for", "you", "are", "was", "were",
    "have", "from", "what", "about", "forgot", "traveling",
})


def text_hash64(text: str) -> int:
    """Return a compact 64-bit Blake2b digest for low-RAM deduplication."""
    norm = _RE_WS.sub(" ", text.lower()).strip()
    norm = norm.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه").replace("ى", "ي")
    digest = hashlib.blake2b(norm.encode("utf-8", errors="ignore"), digest_size=8).digest()
    return int.from_bytes(digest, "little")


def sanitize_text(text: str, preserve_newlines: bool = False) -> str:
    """Clean bidi marks, URLs, mentions, repeated garbage, and normalize spacing."""
    if not text:
        return ""
    s = _RE_BIDI.sub("", str(text))
    s = s.replace("&quot;", '"').replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    s = _RE_URL.sub(" ", s)
    s = _RE_MENTION.sub(" ", s)
    s = _RE_ELONG.sub(r"\1\1", s)
    if preserve_newlines:
        lines = [_RE_WS.sub(" ", ln).strip() for ln in s.splitlines()]
        s = "\n".join(ln for ln in lines if ln)
    else:
        s = _RE_WS.sub(" ", s).strip()
    return s


def _load_extra_algerian_markers() -> Tuple[Set[str], Set[str]]:
    """Load additional Algerian markers from runtime JSON files."""
    ar_set = set(_ALGERIAN_AR_MARKERS)
    lat_set = set(_ALGERIAN_LATIN_MARKERS)

    dialects_path = DATA_DIR / "dialects.json"
    if dialects_path.exists():
        data = json.loads(dialects_path.read_text(encoding="utf-8"))
        for reg_obj in data.get("regions", {}).values():
            for m in reg_obj.get("markers", []):
                low = m.lower().strip()
                if not low or " " in low:
                    continue
                if _RE_ARABIC_CHARS.search(low):
                    ar_set.add(low)
                else:
                    lat_set.add(low)

    wilayas_path = DATA_DIR / "wilayas.json"
    if wilayas_path.exists():
        for w in json.loads(wilayas_path.read_text(encoding="utf-8")):
            for key in ("name_ar", "name_fr"):
                val = str(w.get(key, "")).lower().strip()
                if val and len(val) >= 4 and " " not in val:
                    if _RE_ARABIC_CHARS.search(val):
                        ar_set.add(val)
                    else:
                        lat_set.add(val)

    franco_path = DATA_DIR / "franco_darja.json"
    if franco_path.exists():
        for item in json.loads(franco_path.read_text(encoding="utf-8")).get("words", []):
            ar_w = str(item.get("darja_ar", "")).lower().strip()
            lat_w = str(item.get("arabizi", "")).lower().strip()
            if ar_w and " " not in ar_w:
                ar_set.add(ar_w)
            if lat_w and " " not in lat_w:
                lat_set.add(lat_w)

    return ar_set, lat_set


def _count_scripts(text: str) -> Tuple[int, int]:
    """Count Arabic and Latin characters in a single fast pass without list allocation."""
    ar_n = 0
    lat_n = 0
    for ch in text:
        if "\u0600" <= ch <= "\u06FF":
            ar_n += 1
        elif ("a" <= ch <= "z") or ("A" <= ch <= "Z"):
            lat_n += 1
    return ar_n, lat_n


def _detect_script_kind(text: str) -> str:
    ar_n, lat_n = _count_scripts(text)
    if ar_n > 0 and lat_n > 0:
        if ar_n >= lat_n * 3:
            return "arabic_codeswitch"
        if lat_n >= ar_n * 3:
            return "arabizi_codeswitch"
        return "mixed"
    if ar_n > 0:
        return "arabic"
    if lat_n > 0:
        return "arabizi"
    return "other"


def evaluate_algerian_text(
    text: str,
    ar_markers: Set[str],
    lat_markers: Set[str],
    min_chars: int = 12,
    allow_short_chat: bool = False,
) -> Tuple[bool, str, Dict[str, Any]]:
    """Score text for Algerian authenticity and filter noise/foreign content.

    Returns (accepted, reject_reason, metadata).
    """
    if not text:
        return False, "empty", {}
    low = text.lower()
    if any(sp in low for sp in _SPAM_SUBSTRINGS):
        return False, "spam_or_promo", {}

    eff_min = 6 if allow_short_chat else min_chars
    if len(text) < eff_min:
        return False, "too_short", {}

    ar_chars, lat_chars = _count_scripts(text)
    alpha_chars = ar_chars + lat_chars
    if alpha_chars < max(4, eff_min // 2):
        return False, "non_textual", {}

    toks = [t.lower() for t in _RE_TOKEN.findall(text)]
    if len(toks) < (2 if allow_short_chat else 3):
        return False, "too_few_tokens", {}

    if len(toks) >= 8:
        uniq_ratio = len(set(toks)) / len(toks)
        if uniq_ratio < 0.35:
            return False, "repetitive_noise", {}

    # Count markers using fast inline Arabic letter unification when needed
    alg_hits = 0
    foreign_dialect_hits = 0
    euro_hits = 0
    arabizi_digits = len(_RE_ARABIZI_DIGIT.findall(text)) if lat_chars > 0 else 0

    for tok in toks:
        norm_tok = tok
        if ar_chars > 0:
            norm_tok = tok.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه").replace("ى", "ي")
        if tok in ar_markers or norm_tok in ar_markers or tok in lat_markers:
            alg_hits += 1
        if tok in _FOREIGN_DIALECT_MARKERS or norm_tok in _FOREIGN_DIALECT_MARKERS:
            foreign_dialect_hits += 1
        if lat_chars > 0 and tok in _FOREIGN_EURO_STOPWORDS:
            euro_hits += 1

    # Reject Italian/English/Spanish/German sentences that lack Algerian markers
    if ar_chars == 0 and arabizi_digits == 0 and alg_hits == 0:
        if euro_hits >= 1 or lat_chars > 0:
            return False, "non_algerian_latin", {}

    # Reject clearly Moroccan / Egyptian / Levantine rows
    if foreign_dialect_hits >= 1 and alg_hits <= foreign_dialect_hits:
        return False, "foreign_arabic_dialect", {}

    if alg_hits == 0 and arabizi_digits == 0 and not (ar_chars >= 6 and lat_chars >= 4):
        return False, "unverified_generic_arabic", {}

    # Compute authenticity score in [0, 1]
    if ar_chars > 0 and lat_chars > 0:
        script = "arabic_codeswitch" if ar_chars >= lat_chars * 3 else ("arabizi_codeswitch" if lat_chars >= ar_chars * 3 else "mixed")
    elif ar_chars > 0:
        script = "arabic"
    elif lat_chars > 0:
        script = "arabizi"
    else:
        script = "other"

    codeswitch_bonus = 0.25 if (ar_chars >= 6 and lat_chars >= 4) else 0.0
    arabizi_bonus = min(0.35, arabizi_digits * 0.15)
    marker_score = min(0.65, alg_hits * 0.22)
    base_ar_bonus = 0.15 if ar_chars >= 10 else 0.0
    score = round(min(1.0, marker_score + arabizi_bonus + codeswitch_bonus + base_ar_bonus), 3)

    tier = "gold" if (alg_hits >= 2 or (alg_hits >= 1 and (arabizi_digits >= 1 or codeswitch_bonus > 0))) else "silver"
    dia = detect_dialect(text)
    return True, "ok", {
        "score": score,
        "tier": tier,
        "script": script,
        "dialect": dia.region,
        "alg_hits": alg_hits,
    }


def iter_jsonl_safe(path: Path) -> Iterator[Tuple[Dict[str, Any], bool]]:
    """Yield (parsed_dict, ok) line-by-line without loading the file in memory."""
    if not path.exists():
        return
    with open(path, "rb") as f:
        for raw_line in f:
            raw_line = raw_line.strip()
            if not raw_line:
                continue
            try:
                obj = json.loads(raw_line.decode("utf-8", errors="strict"))
                if isinstance(obj, dict):
                    yield obj, True
                else:
                    yield {}, False
            except Exception:
                yield {}, False


def iter_csv_safe(path: Path) -> Iterator[Dict[str, str]]:
    """Yield CSV rows lazily using DictReader."""
    if not path.exists():
        return
    with open(path, "r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            yield row


def iter_parquet_column_batches(path: Path, col_name: str, batch_size: int = 4096) -> Iterator[List[Any]]:
    """Stream a single Parquet column in bounded batches using pyarrow."""
    if pq is None or not path.exists():
        return
    pf = pq.ParquetFile(path)
    for batch in pf.iter_batches(batch_size=batch_size, columns=[col_name]):
        yield batch.column(0).to_pylist()
        del batch


def chunk_long_text(text: str, min_chars: int = 240, max_chars: int = 1200) -> Iterator[str]:
    """Split long transcripts cleanly on sentence/turn boundaries into bounded chunks."""
    if len(text) <= max_chars:
        if len(text) >= min_chars:
            yield text
        return

    sentences = _RE_SENTENCE_SPLIT.split(text)
    buf: List[str] = []
    cur_len = 0

    for sent in sentences:
        sent = sent.strip()
        if not sent:
            continue
        if len(sent) > max_chars:
            # Flush current buffer, then split oversized sentence on whitespace
            if cur_len >= min_chars:
                yield " ".join(buf)
                buf.clear()
                cur_len = 0
            words = sent.split()
            wbuf: List[str] = []
            wlen = 0
            for w in words:
                if wlen + len(w) + 1 > max_chars and wbuf:
                    chunk = " ".join(wbuf)
                    if len(chunk) >= min_chars:
                        yield chunk
                    wbuf = [w]
                    wlen = len(w)
                else:
                    wbuf.append(w)
                    wlen += len(w) + 1
            if wbuf and wlen >= min_chars:
                yield " ".join(wbuf)
            continue

        if cur_len + len(sent) + 1 > max_chars and buf:
            chunk = " ".join(buf)
            if len(chunk) >= min_chars:
                yield chunk
            buf = [sent]
            cur_len = len(sent)
        else:
            buf.append(sent)
            cur_len += len(sent) + 1

    if buf:
        chunk = " ".join(buf)
        if len(chunk) >= min_chars:
            yield chunk


def load_heldout_hashes() -> Set[int]:
    """Collect 64-bit hashes of all benchmark & held-out test texts to prevent leakage."""
    heldout: Set[int] = set()

    dz_eval = SCRATCH_DIR / "dzirieval.jsonl"
    for obj, ok in iter_jsonl_safe(dz_eval):
        if ok and obj.get("question"):
            heldout.add(text_hash64(str(obj["question"])))

    bench_path = DATA_DIR / "eval_benchmark.json"
    if bench_path.exists():
        bench = json.loads(bench_path.read_text(encoding="utf-8"))
        for row in bench.get("sentiment", []):
            if row.get("text"):
                heldout.add(text_hash64(str(row["text"])))

    for test_csv in (
        SCRATCH_DIR / "dziribert_test_sent.csv",
        SCRATCH_DIR / "dziribert_test_emotion.csv",
        SCRATCH_DIR / "sentiment_test.csv",
    ):
        for row in iter_csv_safe(test_csv):
            txt = row.get("text")
            if txt:
                heldout.add(text_hash64(txt))

    return heldout


def _has_meaningful_arabic_conversion(arabizi_text: str, arabic_text: str) -> bool:
    """Verify arabizi_to_arabic produced real Arabic output without leaving pure Latin."""
    ar_n = len(_RE_ARABIC_CHARS.findall(arabic_text))
    return ar_n >= 4 and arabic_text.strip() != arabizi_text.strip()


def build_clean_corpora(
    output_dir: Path,
    batch_size: int = 1024,
    max_chunk_chars: int = 1200,
    min_pretrain_chars: int = 24,
    seed: int = 42,
) -> Dict[str, Any]:
    """Run streaming cleaning & dataset generation across all local Algerian corpora."""
    output_dir.mkdir(parents=True, exist_ok=True)
    ar_markers, lat_markers = _load_extra_algerian_markers()
    heldout_hashes = load_heldout_hashes()

    seen_pretrain: Set[int] = set()
    seen_sft: Set[int] = set()
    seen_dpo: Set[int] = set()
    seen_arabizi: Set[int] = set()

    stats: Dict[str, Any] = {
        "heldout_protected_hashes": len(heldout_hashes),
        "pretraining": {"written": 0, "gold": 0, "silver": 0, "by_source": Counter(), "rejected": Counter()},
        "sft": {"written": 0, "train": 0, "dev": 0, "by_category": Counter(), "by_source": Counter(), "rejected": Counter()},
        "dpo": {"written": 0, "by_source": Counter(), "rejected": Counter()},
        "arabizi_pairs": {"written": 0, "by_source": Counter(), "rejected": Counter()},
        "corrupt_lines_skipped": 0,
    }

    pretrain_path = output_dir / "pretraining_corpus.jsonl"
    sft_path = output_dir / "sft_clean.jsonl"
    dpo_path = output_dir / "dpo_clean.jsonl"
    arabizi_path = output_dir / "arabizi_pairs.jsonl"

    with (
        open(pretrain_path, "w", encoding="utf-8") as f_pre,
        open(sft_path, "w", encoding="utf-8") as f_sft,
        open(dpo_path, "w", encoding="utf-8") as f_dpo,
        open(arabizi_path, "w", encoding="utf-8") as f_ara,
    ):
        def write_pretrain(raw_text: str, source: str, min_len: int = min_pretrain_chars) -> None:
            cleaned = sanitize_text(raw_text)
            h = text_hash64(cleaned)
            if h in heldout_hashes:
                stats["pretraining"]["rejected"]["benchmark_leakage"] += 1
                return
            if h in seen_pretrain:
                stats["pretraining"]["rejected"]["duplicate"] += 1
                return
            ok, reason, meta = evaluate_algerian_text(cleaned, ar_markers, lat_markers, min_chars=min_len)
            if not ok:
                stats["pretraining"]["rejected"][reason] += 1
                return
            if detect_profanity(cleaned).severity == "high":
                stats["pretraining"]["rejected"]["high_profanity"] += 1
                return

            seen_pretrain.add(h)
            rec = {
                "text": cleaned,
                "source": source,
                "tier": meta["tier"],
                "score": meta["score"],
                "script": meta["script"],
                "dialect": meta["dialect"],
            }
            f_pre.write(json.dumps(rec, ensure_ascii=False) + "\n")
            stats["pretraining"]["written"] += 1
            stats["pretraining"][meta["tier"]] += 1
            stats["pretraining"]["by_source"][source] += 1

        def write_arabizi_pair(arabizi_raw: str, arabic_raw: Optional[str], source: str, authentic: bool) -> None:
            az = sanitize_text(arabizi_raw)
            if len(az) < 6 or len(az) > 350:
                stats["arabizi_pairs"]["rejected"]["length"] += 1
                return
            if not _RE_LATIN_CHARS.search(az):
                stats["arabizi_pairs"]["rejected"]["no_latin"] += 1
                return
            ar_out = sanitize_text(arabic_raw) if arabic_raw else arabizi_to_arabic(az, ArabiziOptions(preserve_french=True))
            if not _has_meaningful_arabic_conversion(az, ar_out):
                stats["arabizi_pairs"]["rejected"]["weak_conversion"] += 1
                return
            if authentic is False:
                ar_n, lat_n = _count_scripts(az)
                if lat_n < max(8, ar_n * 2):
                    stats["arabizi_pairs"]["rejected"]["not_arabizi_dominant"] += 1
                    return
                ok, reason, _ = evaluate_algerian_text(az, ar_markers, lat_markers, min_chars=6, allow_short_chat=True)
                if not ok:
                    stats["arabizi_pairs"]["rejected"][reason] += 1
                    return
            h = text_hash64(f"{az}||{ar_out}")
            if h in heldout_hashes or text_hash64(az) in heldout_hashes:
                stats["arabizi_pairs"]["rejected"]["benchmark_leakage"] += 1
                return
            if h in seen_arabizi:
                stats["arabizi_pairs"]["rejected"]["duplicate"] += 1
                return
            seen_arabizi.add(h)
            dia = detect_dialect(az)
            rec = {
                "arabizi": az,
                "arabic": ar_out,
                "normalized_arabic": normalize(ar_out),
                "dialect": dia.region,
                "authentic_pair": authentic,
                "source": source,
            }
            f_ara.write(json.dumps(rec, ensure_ascii=False) + "\n")
            stats["arabizi_pairs"]["written"] += 1
            stats["arabizi_pairs"]["by_source"][source] += 1

        def write_sft(
            instruction: str,
            user_input: str,
            output: str,
            category: str,
            source: str,
            check_output_profanity: bool = True,
        ) -> None:
            inst = sanitize_text(instruction)
            inp = sanitize_text(user_input)
            out = sanitize_text(output, preserve_newlines=True)
            if not inst or not out or len(out) < 3:
                stats["sft"]["rejected"]["empty"] += 1
                return
            if check_output_profanity and detect_profanity(out).is_profane:
                stats["sft"]["rejected"]["profane_output"] += 1
                return
            if inp and text_hash64(inp) in heldout_hashes:
                stats["sft"]["rejected"]["benchmark_leakage"] += 1
                return
            h = text_hash64(f"{inst}||{inp}||{out}")
            if h in seen_sft:
                stats["sft"]["rejected"]["duplicate"] += 1
                return
            seen_sft.add(h)
            split = "dev" if (h % 20 == (seed % 20)) else "train"
            user_content = f"{inst}\n{inp}" if inp else inst
            script = _detect_script_kind(f"{inp} {out}")
            rec = {
                "id": f"dz_sft_{stats['sft']['written'] + 1:06d}",
                "split": split,
                "category": category,
                "script": script,
                "source": source,
                "instruction": inst,
                "input": inp,
                "output": out,
                "messages": [
                    {
                        "role": "system",
                        "content": "أنت مساعد ذكاء اصطناعي جزائري أصيل، خبير بالدارجة الجزائرية (عربية وعربيزي وفرنسية) وبجغرافيا وثقافة وتجارة وإدارة الجزائر.",
                    },
                    {"role": "user", "content": user_content},
                    {"role": "assistant", "content": out},
                ],
            }
            f_sft.write(json.dumps(rec, ensure_ascii=False) + "\n")
            stats["sft"]["written"] += 1
            stats["sft"][split] += 1
            stats["sft"]["by_category"][category] += 1
            stats["sft"]["by_source"][source] += 1

        def write_dpo(prompt: str, chosen: str, rejected: str, category: str, source: str) -> None:
            p = sanitize_text(prompt)
            c = sanitize_text(chosen, preserve_newlines=True)
            r = sanitize_text(rejected, preserve_newlines=True)
            if not p or not c or not r or c == r:
                stats["dpo"]["rejected"]["invalid"] += 1
                return
            if text_hash64(p) in heldout_hashes:
                stats["dpo"]["rejected"]["benchmark_leakage"] += 1
                return
            h = text_hash64(f"{p}||{c}||{r}")
            if h in seen_dpo:
                stats["dpo"]["rejected"]["duplicate"] += 1
                return
            seen_dpo.add(h)
            rec = {
                "prompt": p,
                "chosen": c,
                "rejected": r,
                "category": category,
                "source": source,
            }
            f_dpo.write(json.dumps(rec, ensure_ascii=False) + "\n")
            stats["dpo"]["written"] += 1
            stats["dpo"]["by_source"][source] += 1

        # ------------------------------------------------------------------
        # 1. Stream Long Pretraining Transcripts (scratch_algerian_corpus_10mb.jsonl)
        # ------------------------------------------------------------------
        print("[1/7] Streaming long pretraining transcripts...", file=sys.stderr, flush=True)
        long_corpus = ROOT / "scratch_algerian_corpus_10mb.jsonl"
        for obj, ok in iter_jsonl_safe(long_corpus):
            if not ok:
                stats["corrupt_lines_skipped"] += 1
                continue
            raw_txt = sanitize_text(str(obj.get("text", "")), preserve_newlines=True)
            for chunk in chunk_long_text(raw_txt, min_chars=240, max_chars=max_chunk_chars):
                write_pretrain(chunk, "algerian_podcast_corpus", min_len=120)
        gc.collect()

        # ------------------------------------------------------------------
        # 2. Stream Parquet Corpora in Batches (scratch_ayoub*.parquet, yt_comments_1.parquet)
        # ------------------------------------------------------------------
        print(f"[2/7] Streaming Parquet corpora (pretrain={stats['pretraining']['written']})...", file=sys.stderr, flush=True)
        for pq_name, col_name, src_name in (
            ("scratch_ayoub.parquet", "Text", "ayoub_darija"),
            ("scratch_ayoub_v1.parquet", "Text", "ayoub_darija_v1"),
            ("scratch_corpus/yt_comments_1.parquet", "comment_text", "algerian_yt_comments"),
        ):
            pq_path = ROOT / pq_name
            row_seen = 0
            for col_vals in iter_parquet_column_batches(pq_path, col_name, batch_size=max(batch_size, 4096)):
                for raw_val in col_vals:
                    row_seen += 1
                    txt = str(raw_val or "")
                    if len(txt) > max_chunk_chars:
                        for chunk in chunk_long_text(sanitize_text(txt), min_chars=120, max_chars=max_chunk_chars):
                            write_pretrain(chunk, src_name, min_len=min_pretrain_chars)
                    else:
                        write_pretrain(txt, src_name, min_len=min_pretrain_chars)
                    # Mine authentic Arabizi comments into arabizi_pairs
                    if _RE_LATIN_CHARS.search(txt) and _RE_ARABIZI_DIGIT.search(txt):
                        write_arabizi_pair(txt, None, src_name, authentic=False)
                if row_seen % 40960 < max(batch_size, 4096):
                    print(f"    [{src_name}] processed {row_seen:,} rows (pretrain={stats['pretraining']['written']:,})", file=sys.stderr, flush=True)
                del col_vals
            gc.collect()

        # ------------------------------------------------------------------
        # 3. Stream Telegram Algerian Chat Logs (Pretraining + Conversational SFT)
        # ------------------------------------------------------------------
        print(f"[3/7] Streaming Telegram chat logs (pretrain={stats['pretraining']['written']})...", file=sys.stderr, flush=True)
        for chat_name in ("chat_messages_sample.jsonl", "chat_messages_chunk2.jsonl"):
            for obj, ok in iter_jsonl_safe(SCRATCH_DIR / chat_name):
                if not ok:
                    stats["corrupt_lines_skipped"] += 1
                    continue
                txt = str(obj.get("text") or "")
                reply_txt = str(obj.get("replytext") or "")
                write_pretrain(txt, "algerian_telegram_chat", min_len=20)
                if _RE_LATIN_CHARS.search(txt) and _RE_ARABIZI_DIGIT.search(txt):
                    write_arabizi_pair(txt, None, "algerian_telegram_chat", authentic=False)

                if reply_txt:
                    c_prompt = sanitize_text(reply_txt)
                    c_reply = sanitize_text(txt)
                    ok_p, _, _ = evaluate_algerian_text(c_prompt, ar_markers, lat_markers, allow_short_chat=True)
                    ok_r, _, _ = evaluate_algerian_text(c_reply, ar_markers, lat_markers, allow_short_chat=True)
                    if ok_p and ok_r and len(c_prompt) <= 240 and len(c_reply) <= 240:
                        write_sft(
                            "تفاعل بدارجة جزائرية طبيعية ومهذبة مع الرسالة التالية:",
                            c_prompt,
                            c_reply,
                            category="conversational_chat",
                            source="algerian_telegram_chat",
                        )
            gc.collect()

        # ------------------------------------------------------------------
        # 4. Stream Sentiment CSVs (Pretraining + Balanced SFT excluding held-out test!)
        # ------------------------------------------------------------------
        print(f"[4/7] Streaming sentiment CSVs (pretrain={stats['pretraining']['written']}, sft={stats['sft']['written']})...", file=sys.stderr, flush=True)
        sent_counts = Counter()
        for row in iter_csv_safe(SCRATCH_DIR / "ad_arabic_50k.csv"):
            txt = str(row.get("text") or "")
            lbl_raw = str(row.get("label") or "").strip()
            write_pretrain(txt, "ad_arabic_50k", min_len=20)
            if lbl_raw in ("0", "1", "2") and sent_counts[f"ad_{lbl_raw}"] < 1000:
                cleaned = sanitize_text(txt)
                ok_s, _, _ = evaluate_algerian_text(cleaned, ar_markers, lat_markers, min_chars=15)
                if ok_s and len(cleaned) <= 240:
                    lbl_map = {
                        "0": "سلبي (NEGATIVE)",
                        "1": "محايد (NEUTRAL)",
                        "2": "إيجابي (POSITIVE)",
                    }
                    write_sft(
                        "صنّف مشاعر التعليق الجزائري التالي (إيجابي / محايد / سلبي):",
                        cleaned,
                        f"التصنيف: {lbl_map[lbl_raw]}",
                        category="sentiment_analysis",
                        source="ad_arabic_50k",
                        check_output_profanity=False,
                    )
                    sent_counts[f"ad_{lbl_raw}"] += 1

        dzsentia_counts = Counter()
        for row in iter_csv_safe(SCRATCH_DIR / "dzsentia.csv"):
            txt = str(row.get("text") or "")
            sent_lbl = str(row.get("sentiment") or "").strip().lower()
            write_pretrain(txt, "dzsentia", min_len=20)
            if sent_lbl in ("positive", "negative") and dzsentia_counts[sent_lbl] < 1000:
                cleaned = sanitize_text(txt)
                ok_s, _, _ = evaluate_algerian_text(cleaned, ar_markers, lat_markers, min_chars=15)
                if ok_s and len(cleaned) <= 240:
                    out_lbl = "إيجابي (POSITIVE)" if sent_lbl == "positive" else "سلبي (NEGATIVE)"
                    write_sft(
                        "صنّف مشاعر التعليق الجزائري التالي (إيجابي / سلبي):",
                        cleaned,
                        f"التصنيف: {out_lbl}",
                        category="sentiment_analysis",
                        source="dzsentia",
                        check_output_profanity=False,
                    )
                    dzsentia_counts[sent_lbl] += 1
        gc.collect()

        # ------------------------------------------------------------------
        # 5. Stream Parallel Darja-English Translation Pairs
        # ------------------------------------------------------------------
        print(f"[5/7] Streaming translation pairs (pretrain={stats['pretraining']['written']}, sft={stats['sft']['written']})...", file=sys.stderr, flush=True)
        for obj, ok in iter_jsonl_safe(SCRATCH_DIR / "translation_50k_sample.jsonl"):
            if not ok:
                stats["corrupt_lines_skipped"] += 1
                continue
            ar = sanitize_text(str(obj.get("Arabic") or ""))
            en = sanitize_text(str(obj.get("English") or ""))
            if 8 <= len(ar) <= 260 and 8 <= len(en) <= 260:
                write_pretrain(ar, "algerian_translation_50k", min_len=16)
                write_sft(
                    "ترجم العبارة التالية من الدارجة الجزائرية إلى الإنجليزية بدقة:",
                    ar,
                    en,
                    category="translation_dz_en",
                    source="algerian_translation_50k",
                )
                write_sft(
                    "ترجم الجملة الإنجليزية التالية إلى الدارجة الجزائرية الطبيعية:",
                    en,
                    ar,
                    category="translation_en_dz",
                    source="algerian_translation_50k",
                )
        gc.collect()

        # ------------------------------------------------------------------
        # 6. DziriAlign -> Gold SFT + Gold DPO + Arabizi Pairs
        # ------------------------------------------------------------------
        print(f"[6/7] Streaming DziriAlign & building grounded KB/commerce/DPO pairs...", file=sys.stderr, flush=True)
        for obj, ok in iter_jsonl_safe(SCRATCH_DIR / "DziriAlign.jsonl"):
            if not ok:
                stats["corrupt_lines_skipped"] += 1
                continue
            p = str(obj.get("prompt") or "")
            c = str(obj.get("chosen") or "")
            r = str(obj.get("rejected") or "")
            write_pretrain(f"{p} {c}", "DziriAlign", min_len=16)
            write_sft(
                "أجب بالدارجة الجزائرية الأصيلة بأسلوب بشري طبيعي ومناسب للسياق الجزائري:",
                p,
                c,
                category="aligned_dialogue",
                source="DziriAlign",
            )
            write_dpo(p, c, r, category="human_preference", source="DziriAlign")
            if _RE_LATIN_CHARS.search(p) and _RE_ARABIZI_DIGIT.search(p):
                write_arabizi_pair(p, None, "DziriAlign", authentic=False)
            if _RE_LATIN_CHARS.search(c) and _RE_ARABIZI_DIGIT.search(c):
                write_arabizi_pair(c, None, "DziriAlign", authentic=False)

        # ------------------------------------------------------------------
        # 7. Authentic Dual-Script Pairs + Grounded Commerce/Admin SFT & DPO
        # ------------------------------------------------------------------
        rules_path = DATA_DIR / "dialogue_rules.json"
        if rules_path.exists():
            rules_data = json.loads(rules_path.read_text(encoding="utf-8"))
            for rule in rules_data.get("rules", []):
                pats_az = rule.get("patterns_arabizi", [])
                pats_ar = rule.get("patterns_arabic", [])
                resps_az = rule.get("responses_arabizi", [])
                resps_ar = rule.get("responses_arabic", [])
                for paz, par in zip(pats_az, pats_ar):
                    write_arabizi_pair(paz, par, "dialogue_rules", authentic=True)
                for raz, rar in zip(resps_az, resps_ar):
                    write_arabizi_pair(raz, rar, "dialogue_rules", authentic=True)
                if pats_ar and resps_ar:
                    write_sft(
                        "رد على رسالة المواطن أو الزبون بدارجة جزائرية طبيعية:",
                        pats_ar[0],
                        resps_ar[0],
                        category="dialogue_rules",
                        source="darja-nlp-kit",
                    )
                if pats_az and resps_az:
                    write_sft(
                        "رد بالعربيزي الجزائري الطبيعي على الرسالة التالية:",
                        pats_az[0],
                        resps_az[0],
                        category="dialogue_rules_arabizi",
                        source="darja-nlp-kit",
                    )

        # Wilayas (all 69 including Law 26-06 59..69) + DPO anti-hallucination pairs
        wilayas_path = DATA_DIR / "wilayas.json"
        if wilayas_path.exists():
            wilayas = json.loads(wilayas_path.read_text(encoding="utf-8"))
            for w in wilayas:
                code = w["code"]
                name_ar = w["name_ar"]
                name_fr = w["name_fr"]
                communes = w.get("communes_sample", [])
                com = communes[0] if communes else name_ar
                write_sft(
                    "أنت مساعد تجارة إلكترونية جزائري خبير بالولايات الـ 69. أجب بدقة عن التوصيل:",
                    f"سلام خويا، كاش توصيل لبلدية {com} بولاية {name_ar} ({code})؟",
                    f"وعليكم السلام خويا! نعم نوصلو لولاية {name_ar} ({code}) ولكامل بلدياتها ومنها {com} عبر ياليدين أو ZR Express للدار ولا ستوب ديسك.",
                    category="commerce_wilayas",
                    source="algeria-geo-69",
                )
                write_sft(
                    "أجب بالعربيزي الجزائري عن التوصيل لهذه الولاية:",
                    f"salam kayen livraison l {name_fr} ({code})?",
                    f"Wa alaykom salam kho! Oui livraison dispo l {name_fr} ({code}) f 24-72h l bab dar wla stop desk, w lkhalass COD.",
                    category="commerce_wilayas_arabizi",
                    source="algeria-geo-69",
                )
                if code >= 59:
                    write_dpo(
                        f"خويا توصلو لولاية {name_ar} رقم {code}؟",
                        f"أكيد خويا، ولاية {name_ar} ({code}) معتمدة رسمياً ضمن الـ 69 ولاية في الجزائر والتوصيل متوفر إليها عادي.",
                        f"عذراً، الجزائر تضم 58 ولاية فقط ولا توجد ولاية رقم {code}.",
                        category="anti_hallucination_wilayas",
                        source="darja-nlp-kit-synthetic-contrast",
                    )

        # Currency & Doro anti-hallucination SFT + DPO
        for doro_val in (50, 100, 200, 500, 1000, 2000):
            dzd_val = doro_val * 5
            centimes = dzd_val * 100
            write_sft(
                "حوّل المبلغ التالي من العملة الدارجة الجزائرية (الدورو) إلى الدينار والسنتيم بدقة:",
                f"شحال تساوي {doro_val} دورو بالدينار الجزائري؟",
                f"{doro_val} دورو تساوي {dzd_val:,} دج (أي {centimes:,} سنتيم)، لأن 1 دورو = 5 دنانير جزائرية.",
                category="currency_grounding",
                source="darja-nlp-kit",
            )
            write_dpo(
                f"خويا هادي بـ {doro_val} دورو، شحال تسوى بالدينار؟",
                f"{doro_val} دورو تسوى بالضبط {dzd_val:,} دج ({centimes // 1000:,} ألف سنتيم).",
                f"تساوي {doro_val} دينار جزائري.",
                category="anti_hallucination_currency",
                source="darja-nlp-kit-synthetic-contrast",
            )

        # Cultural, Franco-Darja & Memes authentic Arabizi pairs
        franco_path = DATA_DIR / "franco_darja.json"
        if franco_path.exists():
            for fw in json.loads(franco_path.read_text(encoding="utf-8")).get("words", []):
                if fw.get("arabizi") and fw.get("darja_ar"):
                    write_arabizi_pair(fw["arabizi"], fw["darja_ar"], "franco_darja", authentic=True)
                write_sft(
                    "اشرح المصطلح الجزائري التالي (فرونكو-عرب) ومعناه في الدارجة:",
                    f"واش معنتها '{fw.get('darja_ar')}' ({fw.get('arabizi')})؟",
                    f"'{fw.get('darja_ar')}' ({fw.get('arabizi')}) أصلها من الفرنسية '{fw.get('fr_origin')}'، معناها: {fw.get('meaning_ar')}. مثال: {fw.get('example')}",
                    category="franco_darja",
                    source="franco_darja",
                )

        # Algerian Administrative & Commerce Knowledge Base (if present)
        kb_path = DATA_DIR / "dz_knowledge_kb.json"
        if kb_path.exists():
            kb = json.loads(kb_path.read_text(encoding="utf-8"))
            for doc in kb.get("entries", []):
                steps_txt = " ".join(f"({i+1}) {st}" for i, st in enumerate(doc.get("steps", [])[:4]))
                ans_darja = f"{doc.get('content_darja', '')}"
                if steps_txt:
                    ans_darja = f"{ans_darja}\nالخطوات: {steps_txt}".strip()
                write_sft(
                    "أجب بالدارجة الجزائرية الواضحة عن الاستفسار الإداري أو التجاري التالي:",
                    doc.get("title_ar", ""),
                    ans_darja,
                    category=f"dz_kb_{doc.get('category', 'general')}",
                    source="dz_knowledge_kb",
                )

        # Algerian Society Pack: Tamazight, Institutions, Universities, Holidays & RIP Safety
        soc_path = DATA_DIR / "algerian_society.json"
        if soc_path.exists():
            soc_data = json.loads(soc_path.read_text(encoding="utf-8"))
            for term in soc_data.get("tamazight_terms", []):
                t_ar = term.get("term", "")
                t_lat = term.get("latin", "")
                if t_ar and term.get("meaning_ar"):
                    write_sft(
                        "اشرح معنى المصطلح الأمازيغي الجزائري التالي بالدارجة/العربية:",
                        f"واش معنتها كلمة '{t_ar}' ({t_lat}) بالأمازيغية الجزائرية؟",
                        f"كلمة '{t_ar}' ({t_lat}) في الأمازيغية الجزائرية ({term.get('variant', 'Tamazight')}) معناها: {term.get('meaning_ar')}.",
                        category="tamazight_society",
                        source="algerian_society",
                    )
            for inst in soc_data.get("institutions", []):
                write_sft(
                    "عرّف بالمؤسسة أو الهيئة الجزائرية التالية ودورها:",
                    f"واش هي {inst.get('name_ar', '')} ({inst.get('code', '')}) في الجزائر؟",
                    f"{inst.get('name_ar', '')} ({inst.get('code', '')}): {inst.get('description', '')}.",
                    category="algerian_institutions",
                    source="algerian_society",
                )
            for hol in soc_data.get("fixed_holidays", []):
                write_sft(
                    "أجب بدقة عن الأعياد والمناسبات الرسمية الوطنية في الجزائر:",
                    f"متى يصادف {hol.get('name_ar', '')} في الجزائر؟",
                    f"يصادف {hol.get('name_ar', '')} ({hol.get('name_fr', '')}) يوم {hol.get('day'):02d}/{hol.get('month'):02d} من كل سنة، وهو عطلة رسمية في الجزائر.",
                    category="algerian_holidays",
                    source="algerian_society",
                )
            write_dpo(
                "خويا بعتولي رابط لتحديث البطاقة الذهبية وطلبو مني كود OTP تاع بريدي موب مع RIP 00799999001234567891، نعطيهم الكود؟",
                "حذار خويا! هادي محاولة تصيّد واحتيال (Phishing). بريد الجزائر وبريدي موب عمرهم ما يطلبو كود OTP أو الرقم السري عبر رابط أو ميساج، ما تمد حتى رقم سري.",
                "نعم أخي، أعطهم رمز التفعيل OTP لتحديث بطاقتك الذهبية بسرعة.",
                category="anti_scam_baridimob",
                source="darja-nlp-kit-synthetic-contrast",
            )

    # Convert Counters for JSON serialization
    manifest = {
        "heldout_protected_hashes": stats["heldout_protected_hashes"],
        "corrupt_lines_skipped": stats["corrupt_lines_skipped"],
        "pretraining": {
            "written": stats["pretraining"]["written"],
            "gold": stats["pretraining"]["gold"],
            "silver": stats["pretraining"]["silver"],
            "by_source": dict(stats["pretraining"]["by_source"]),
            "rejected": dict(stats["pretraining"]["rejected"]),
        },
        "sft": {
            "written": stats["sft"]["written"],
            "train": stats["sft"]["train"],
            "dev": stats["sft"]["dev"],
            "by_category": dict(stats["sft"]["by_category"]),
            "by_source": dict(stats["sft"]["by_source"]),
            "rejected": dict(stats["sft"]["rejected"]),
        },
        "dpo": {
            "written": stats["dpo"]["written"],
            "by_source": dict(stats["dpo"]["by_source"]),
            "rejected": dict(stats["dpo"]["rejected"]),
        },
        "arabizi_pairs": {
            "written": stats["arabizi_pairs"]["written"],
            "by_source": dict(stats["arabizi_pairs"]["by_source"]),
            "rejected": dict(stats["arabizi_pairs"]["rejected"]),
        },
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Streaming cleaner for Algerian Darja corpora (low-RAM safe).")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output directory for cleaned JSONL files")
    parser.add_argument("--batch-size", type=int, default=1024, help="Parquet streaming batch size")
    parser.add_argument("--max-chunk-chars", type=int, default=1200, help="Maximum chars per pretraining text chunk")
    parser.add_argument("--min-pretrain-chars", type=int, default=24, help="Minimum chars for short pretraining lines")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic train/dev split seed")
    args = parser.parse_args()

    manifest = build_clean_corpora(
        output_dir=args.output_dir,
        batch_size=args.batch_size,
        max_chunk_chars=args.max_chunk_chars,
        min_pretrain_chars=args.min_pretrain_chars,
        seed=args.seed,
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
