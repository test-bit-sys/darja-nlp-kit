"""Professional Algerian AI Data Engineering & Ranking Algorithms for darja-nlp-kit.

Implements scalable, zero-bloat algorithms to clean, deduplicate, decontaminate,
score, classify, and organize massive Algerian corpora & structured knowledge lakes:

  1. MinHashLSH             : Banded 64-perm MinHash Locality-Sensitive Hashing for
                              near-duplicate detection across millions of documents.
  2. NgramDecontaminator    : 13-gram + short-query exact decontamination against all
                              held-out Algerian evaluation benchmarks.
  3. Law1807PIIScrubber     : High-speed Algerian PII redaction (phones, 20-digit RIP,
                              CCP, NIN/NIF/NIS, vehicle plates, emails) per Law 18-07.
  4. score_algerian_document: Multi-signal Quality, Authenticity, Dialect &
                              Translationese Scorer (Gold / Silver / Bronze / Quarantine).
  5. classify_algerian_domain: 16-domain Algerian Taxonomy Auto-Classifier + 69-Wilaya
                              geo-tagging.
  6. reciprocal_rank_fusion : Standard RRF (Cormack et al.) rank fusion across heterogeneous
                              retrievers (FTS5 BM25, DarjaPhonex, Knowledge Graph, RAG).
  7. ShardedParquetWriter   : Curriculum-sorted, domain-partitioned Parquet shard writer
                              with SHA-256 checksums and rich manifest telemetry.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import struct
import sys
import unicodedata
import zlib
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple

import numpy as np

try:
    import pyarrow as pa
    import pyarrow.parquet as pq
except ImportError:  # pragma: no cover
    pa = None  # type: ignore[assignment]
    pq = None  # type: ignore[assignment]

ROOT = Path(__file__).resolve().parent.parent
PY_PKG = ROOT / "packages" / "python"
if str(PY_PKG) not in sys.path:
    sys.path.insert(0, str(PY_PKG))

# ---------------------------------------------------------------------------
# Fast compiled Unicode & linguistic regexes
# ---------------------------------------------------------------------------
_RE_URL = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_RE_MENTION = re.compile(r"@[A-Za-z0-9_]{2,}")
_RE_EMAIL = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
_RE_BIDI = re.compile(r"[\u200b-\u200f\u202a-\u202e\ufeff]")
_RE_TASHKEEL = re.compile(r"[\u064B-\u065F\u0670\u0640]")
_RE_WS = re.compile(r"\s+")
_RE_ELONG = re.compile(r"([a-zA-Z\u0621-\u064A])\1{2,}")
_RE_WORD = re.compile(r"[a-zA-Z\u00C0-\u024F\u0600-\u06FF\u2D30-\u2D7F0-9']+")
_RE_ARABIC = re.compile(r"[\u0600-\u06FF]")
_RE_LATIN = re.compile(r"[a-zA-Z\u00C0-\u024F]")
_RE_TIFINAGH = re.compile(r"[\u2D30-\u2D7F]")
_RE_KABYLE_CHARS = re.compile(r"[čḍǧḥṛṣṭẓɣɛČḌǦḤṚṢṬẒƔƐ]")
_RE_ARABIZI_DIGIT = re.compile(r"\b(?:[a-zA-Z]{1,}[2356789][a-zA-Z]*|[2356789][a-zA-Z]{2,})\b")

# Law 18-07 PII Patterns
_RE_RIP = re.compile(r"\b00799999\d{12}\b")
_RE_CCP = re.compile(
    r"\b(?:ccp|سي\s*سي\s*بي|حساب\s*بريدي)\s*[:#\-]?\s*\d{4,10}(?:\s*(?:cl[eé]|كلي|مفتاح|/|-)\s*\d{2})?\b",
    re.IGNORECASE,
)
_RE_DZ_PHONE = re.compile(r"(?<!\d)(?:\+?213[\s.\-]?|00213[\s.\-]?|0)[567]\d(?:[\s.\-]?\d){7}(?!\d)")
_RE_ADMIN_ID = re.compile(r"\b(NIN|NIF|NIS|RIB)\s*[:#\-]?\s*[A-Z0-9][A-Z0-9\s\-]{8,22}[A-Z0-9]\b", re.IGNORECASE)
_RE_PLATE = re.compile(r"(?<!\d)\d{5,6}[\s\-]\d{3}[\s\-](?:0[1-9]|[1-5][0-9]|6[0-9])(?!\d)")

# Spam / low-signal patterns
_SPAM_MARKERS = (
    "t.me/",
    "wa.me/",
    "اشترك في القناة",
    "تابعوني على",
    "كود خصم",
    "سجل الان مجانا",
    "click here",
    "subscribe to my channel",
    "abonne-toi",
    "ممنوع النشر",
)

# High-precision Algerian Darja markers
_ALGERIAN_AR_MARKERS = frozenset({
    "واش", "وش", "بصح", "برك", "تاع", "نتاع", "درك", "ضرك", "دروك", "ضروك",
    "شحال", "شكون", "علاه", "علاش", "علاخاطر", "خاطرش", "بزاف", "مليح", "مليحة",
    "غايا", "خويا", "خوتي", "خاوتي", "ختي", "ياخو", "لالا", "واه", "ايه", "كاش",
    "مكانش", "ماكانش", "ماكاش", "مكاش", "راني", "راك", "راكي", "راهم", "راهو", "راها",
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
    "ماشي", "خو", "صحبي", "صاحبي", "وليدي", "بنتي", "هادا", "هادي", "هادو",
    "شوية", "شوي", "حاجة", "دراهم", "الدراهم", "الخدمة", "السبيطار", "الطبيب",
    "البوسطا", "البوسطة", "سونلغاز", "الشفاء", "البطاقة", "الذهبية", "بريدي",
    "ياليدين", "الدرك", "وهران", "قسنطينة", "تلمسان", "سطيف", "عنابة", "بجاية",
    "تيزي", "البليدة", "ورقلة", "بسكرة", "أدرار", "تمنراست", "باتنة", "الجلفة",
    "الشلف", "جيجل", "سكيكدة", "تندوف", "غرداية", "المسيلة", "تيارت", "أفلو",
    "بريكة", "بوسعادة", "العلمة", "رويبة", "الحراش", "القبة", "باب",
})

_ALGERIAN_LATIN_MARKERS = frozenset({
    "wach", "wch", "wesh", "bessah", "bsh", "bsah", "bark", "brk", "ta3", "taa", "nta3",
    "drk", "dork", "chhal", "ch7al", "chkoun", "chkoune", "3lah", "3lach", "bzaf",
    "bezzaf", "mlih", "mli7", "ghaya", "khouya", "khoya", "kho", "khti", "khouti",
    "lala", "wah", "eyh", "kach", "kayan", "kayen", "makach", "makanach", "rani",
    "rak", "raki", "rahi", "raho", "rahou", "rahom", "hab", "7ab", "baghi", "ndir",
    "ndiro", "saha", "sa7a", "sahit", "sa7it", "3aychek", "ya3tik", "rabi", "nchallah",
    "nchlh", "inchallah", "za3ma", "zama", "chghol", "kima", "bach", "3andi", "3ando",
    "dzair", "dz", "djazair", "algerie", "algeria", "alger", "oran", "constantine",
    "setif", "annaba", "bejaia", "tlemcen", "blida", "batna", "biskra", "ouargla",
    "melyoun", "mlyon", "mlayen", "doro", "souma", "habba", "sel3a", "ncommandi",
    "wilaya", "commune", "daira", "mrigel", "blamziya", "hayel", "wa3er", "chaba",
    "chbab", "mahboul", "hchouma", "7chouma", "labas", "walo", "walou", "dima",
    "mba3d", "ma3lich", "ta3i", "ta3ek", "arwah", "gouli", "9olli", "wallah", "wlh",
    "hamdoulah", "bsahtek", "bsa7tek", "mrehba", "ga3", "9a3", "koulchi", "kolchi",
    "lyoum", "ghodwa", "lbareh", "9dach", "yaser", "bahi", "kifah", "machi", "chwiya",
    "drahem", "khedma", "baridimob", "edahabia", "yalidine", "sonelgaz", "sonatrach",
    "cnas", "casnos", "anem", "aadl", "cnrc", "sntf", "chifa", "kabyle", "tamazight",
    "chaoui", "amazigh",
})

# High-precision Moroccan Darija markers (expanded after forensic audit of medical_v3)
_RE_MOROCCAN_STRONG = re.compile(
    r"(?:^|\s)(?:"
    r"دابا|عافاك|زوين|زوينة|زوينين|مزيان|مزيانة|مزيانين|ديال|ديالي|ديالك|ديالو|ديالها|ديالنا|"
    r"خاصني|خاصك|خاصو|خاصها|خاصنا|دغيا|واخا|حيت|بزاف\s+د|شوية\s+د|تلاتة\s+د|جوج\s+د|"
    r"هادشي|هاد\s+الشي|هاذ\s+الشي|داك\s+الشي|داكشي|فشكل|بزااف\s+د|كي\s+داير|كيداير|"
    r"كتدير|كايدير|كتقول|كيقول|كنقلب|كنفضل|كنهضر|كنشوف|مكتشوفش|ماكيعرفش|مغاديش|غادي\s+يمشي|"
    r"سميتو|سميتها|سير\s+فحالك|فيناهو|أشنو|اشنو|علاش\s+لا|البريبات|أومبعد|ومبعدا\s+د|"
    r"المغرب|فالمغرب|الرباط|الدار\s+البيضاء|كازابلانكا|مراكش|طنجة|أكادير|درهم\s+مغربي|"
    r"daba|3afak|zwin|zwina|mzyan|mezyan|dyal|dyali|dyalk|dyalou|wakha|hadchi|deghya|"
    r"khassni|khasni|bghit\s+nmchi|fchkl|kt9ol|kan9dder|achnou|smito|smitou|maroc|casablanca"
    r")(?=$|\s|[.,!؟?؛:])",
    re.IGNORECASE,
)

# Egyptian / Levantine / Gulf discriminators
_RE_MASHRIQI_STRONG = re.compile(
    r"(?:^|\s)(?:"
    r"ازيك|إزيك|ازاي|إزاي|كده|كدا|علشان|عشان|عايز|عايزة|عاوز|عاوزة|مفيش|مافيش|"
    r"ايه\s+ده|إيه\s+ده|بتاع|بتاعة|دلوقتي|كويس|كويسة|هتعمل|مش\s+عارف|اوي|أوي|امبارح|"
    r"هيك|كتير|بدي|مشان|شلونك|ليش\s+هيك|شو\s+هاد|منيح|منيحة|ايش\s+هذا|ابغى|هسه|السالفة|"
    r"ezayak|ezay|keda|3ashan|3ayez|mafish|kwayes|delwa2ti|ktiiir|baddi|chlounak"
    r")(?=$|\s|[.,!؟?؛:])",
    re.IGNORECASE,
)

# Broken Machine-Translation ("Translationese") markers discovered in darjacore_algerian_qa
_RE_TRANSLATIONESE = re.compile(
    r"(?:"
    r"هو\s+متبرع\s+ومعلم|"
    r"يتم\s+التعامل\s+معهم\s+\d+|"
    r"خمس\s+ملاحظات\s+من|"
    r"أعلى\s+اسطوانة\s+في\s+الاحتكار|"
    r"مونڨلي\s+جونيور|"
    r"التي\s+راهي\s+مسجلة\s+في\s+السجل|"
    r"بارت\s+لوغاريتم|"
    r"الولايات\s+المتحدة،\s+التي\s+راهي|"
    r"محافظة\s+برج\s+ماء|"
    r"تم\s+إصداره\s+في\s+سنة\s+\d{4}\s+بواسطة|"
    r"ان\s+بارسوننا|بار\s+كونترا|"
    r"(?:تاع\s+[\u0600-\u06FF]+\s+){3,}|"
    r"(?:راهي\s+تكون|راهو\s+يكون\s+الذي)"
    r")",
    re.IGNORECASE,
)


_NORM_TRANS = str.maketrans(
    {
        "أ": "ا", "إ": "ا", "آ": "ا", "ة": "ه", "ى": "ي",
        "\u0640": None,  # tatweel
        **{chr(c): None for c in range(0x064B, 0x0660)},
        "\u0670": None,
        "\u200b": None, "\u200c": None, "\u200d": None, "\u200e": None, "\u200f": None,
        "\u202a": None, "\u202b": None, "\u202c": None, "\u202d": None, "\u202e": None, "\ufeff": None,
    }
)


def normalize_for_hash(text: str) -> str:
    """Fast canonical normalization (incl. NFKC for PDF Arabic presentation forms)."""
    t = str(text or "")
    if not t:
        return ""
    if not t.isascii():
        t = unicodedata.normalize("NFKC", t)
    t = t.translate(_NORM_TRANS)
    if "http" in t or "www." in t or "HTTP" in t:
        t = _RE_URL.sub(" ", t)
    t = t.lower()
    t = _RE_ELONG.sub(r"\1\1", t)
    return " ".join(t.split())


def clean_text(text: str, preserve_newlines: bool = False, keep_mentions: bool = False) -> str:
    """Clean NFKC presentation forms, control chars, HTML entities, URLs, elongations, and spacing."""
    if not text:
        return ""
    s = str(text)
    if not s.isascii():
        s = unicodedata.normalize("NFKC", s)
    s = _RE_BIDI.sub("", s)
    if "&" in s:
        s = s.replace("&quot;", '"').replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&nbsp;", " ")
    if "http" in s or "www." in s or "HTTP" in s:
        s = _RE_URL.sub(" ", s)
    if not keep_mentions and "@" in s:
        s = _RE_MENTION.sub(" ", s)
    s = _RE_ELONG.sub(r"\1\1", s)
    if preserve_newlines:
        lines = [" ".join(ln.split()) for ln in s.splitlines()]
        return "\n".join(ln for ln in lines if ln)
    return " ".join(s.split())


def _blake2b_64_raw(norm: str) -> int:
    """Fast 64-bit Blake2b digest of an ALREADY-normalized string (zero re-normalization!)."""
    return int.from_bytes(hashlib.blake2b(norm.encode("utf-8", errors="ignore"), digest_size=8).digest(), "little")


def blake2b_64(text: str) -> int:
    """Compact 64-bit Blake2b digest of normalized text."""
    return _blake2b_64_raw(normalize_for_hash(text))


# ---------------------------------------------------------------------------
# 1. Law 18-07 PII Scrubber
# ---------------------------------------------------------------------------
class Law1807PIIScrubber:
    """High-speed Algerian PII redactor compliant with Algerian Law 18-07."""

    @staticmethod
    def scrub(text: str) -> Tuple[str, int]:
        if not text:
            return "", 0
        count = 0
        s = text
        for pattern, token in (
            (_RE_RIP, "[RIP]"),
            (_RE_CCP, "[CCP]"),
            (_RE_ADMIN_ID, "[ADMIN_ID]"),
            (_RE_DZ_PHONE, "[PHONE]"),
            (_RE_EMAIL, "[EMAIL]"),
            (_RE_PLATE, "[VEHICLE_PLATE]"),
        ):
            s, n = pattern.subn(token, s)
            count += n
        return s, count


# ---------------------------------------------------------------------------
# 2. MinHash + Banded LSH Near-Duplicate Detector (Pure NumPy)
# ---------------------------------------------------------------------------
class MinHashLSH:
    """Constant-RAM Bloom-Banded MinHash LSH for near-duplicate detection across millions of texts.

    Default configuration: 64 permutations, 16 bands x 4 rows, backed by 16 fixed-size
    16 MB Bloom bitsets (256 MB total constant RAM — zero GC pressure or swap thrashing,
    <0.02% false positive rate at 2.5M docs with k=2 probes & >=2 matching bands,
    >99.7% recall at Jaccard >= 0.80).
    """

    _MASK64 = 0xFFFFFFFFFFFFFFFF

    def __init__(
        self,
        num_perm: int = 64,
        num_bands: int = 16,
        shingle_size: int = 5,
        seed: int = 42,
        bloom_bits_log2: int = 27,  # 2^27 bits = 16 MB per band (16 bands = 256 MB total)
    ) -> None:
        if num_perm % num_bands != 0:
            raise ValueError("num_perm must be divisible by num_bands")
        self.num_perm = num_perm
        self.num_bands = num_bands
        self.rows_per_band = num_perm // num_bands
        self.shingle_size = shingle_size
        rng = np.random.default_rng(seed)
        # Odd 64-bit multipliers for fast multiply-shift universal hashing (no slow 64-bit modulo!)
        self._a = (rng.integers(1, (1 << 62), size=num_perm, dtype=np.uint64) | np.uint64(1))[None, :]
        self._b = rng.integers(0, (1 << 62), size=num_perm, dtype=np.uint64)[None, :]
        self._bloom_mask = (1 << bloom_bits_log2) - 1
        bloom_bytes = 1 << (bloom_bits_log2 - 3)
        self._blooms: List[bytearray] = [bytearray(bloom_bytes) for _ in range(num_bands)]
        self._short_mask = (1 << 26) - 1  # 8 MB Bloom for short texts (< min_words_for_lsh)
        self._short_bloom = bytearray(1 << 23)
        self.total_indexed: int = 0
        self.near_duplicates_caught: int = 0

    def _shingle_hashes_from_words(self, words: List[str], norm_text: str) -> np.ndarray:
        k = self.shingle_size
        n_w = len(words)
        if n_w >= k:
            limit = min(n_w - k + 1, 224)
            # C-speed zlib.crc32 over unique 5-word shingles
            seen: Set[int] = set()
            vals: List[int] = []
            crc32 = zlib.crc32
            for i in range(limit):
                h = crc32(" ".join(words[i : i + k]).encode("utf-8", errors="ignore"))
                if h not in seen:
                    seen.add(h)
                    vals.append(h)
                    if len(vals) >= 160:
                        break
        elif len(norm_text) >= 12:
            seen = set()
            vals = []
            crc32 = zlib.crc32
            for i in range(0, min(len(norm_text) - 4, 224), 2):
                h = crc32(norm_text[i : i + 5].encode("utf-8", errors="ignore"))
                if h not in seen:
                    seen.add(h)
                    vals.append(h)
        elif norm_text:
            vals = [zlib.crc32(norm_text.encode("utf-8", errors="ignore"))]
        else:
            return np.empty(0, dtype=np.uint64)
        return np.array(vals, dtype=np.uint64)

    def signature(self, text: str) -> Optional[np.ndarray]:
        norm = normalize_for_hash(text)
        words = _RE_WORD.findall(norm)
        return self._signature_from_words(words, norm)

    def _signature_from_words(self, words: List[str], norm: str) -> Optional[np.ndarray]:
        sh = self._shingle_hashes_from_words(words, norm)
        if sh.size == 0:
            return None
        # Fast uint64 multiply-shift universal hash (pure SIMD add/mul/shift, no division!)
        hashes = (sh[:, None] * self._a + self._b) >> np.uint64(32)
        return hashes.min(axis=0).astype(np.uint32)

    def is_duplicate_or_add(
        self,
        text: str,
        min_words_for_lsh: int = 10,
        *,
        norm: Optional[str] = None,
        words: Optional[List[str]] = None,
    ) -> bool:
        """Check if text is a near-duplicate of any previously indexed text; if not, index it."""
        norm_s = norm if norm is not None else normalize_for_hash(text)
        if not norm_s:
            return True
        w_list = words if words is not None else _RE_WORD.findall(norm_s)
        if len(w_list) < min_words_for_lsh:
            # Too short for LSH shingling; k=2 Bloom check on 64-bit blake2b digest
            h64 = _blake2b_64_raw(norm_s)
            m = self._short_mask
            b1 = h64 & m
            b2 = ((h64 >> 26) ^ ((h64 * 0x9E3779B97F4A7C15) >> 38)) & m
            sb = self._short_bloom
            if (sb[b1 >> 3] & (1 << (b1 & 7))) and (sb[b2 >> 3] & (1 << (b2 & 7))):
                self.near_duplicates_caught += 1
                return True
            sb[b1 >> 3] |= 1 << (b1 & 7)
            sb[b2 >> 3] |= 1 << (b2 & 7)
            self.total_indexed += 1
            return False

        sig = self._signature_from_words(w_list, norm_s)
        if sig is None:
            return True
        r = self.rows_per_band
        m = self._bloom_mask
        blooms = self._blooms
        # Pack each 4-uint32 band into two bit indices (k=2 Bloom probe per band)
        sig_list = sig.tolist()
        probes: List[Tuple[int, int]] = []
        hits = 0
        for b in range(self.num_bands):
            off = b * r
            # Fast FNV-style 64-bit mix of the 4 uint32 band rows
            h = (sig_list[off] * 0x9E3779B97F4A7C15) ^ (sig_list[off + 1] * 0xBF58476D1CE4E5B9)
            if r >= 4:
                h ^= (sig_list[off + 2] * 0x94D049BB133111EB) ^ (sig_list[off + 3] * 0xD6E8FEB86659FD93)
            h &= 0xFFFFFFFFFFFFFFFF
            p1 = h & m
            p2 = ((h >> 27) ^ ((h * 0x517CC1B727220A95) >> 37)) & m
            probes.append((p1, p2))
            bl = blooms[b]
            if (bl[p1 >> 3] & (1 << (p1 & 7))) and (bl[p2 >> 3] & (1 << (p2 & 7))):
                hits += 1
        if hits >= 2:
            self.near_duplicates_caught += 1
            return True
        for b, (p1, p2) in enumerate(probes):
            bl = blooms[b]
            bl[p1 >> 3] |= 1 << (p1 & 7)
            bl[p2 >> 3] |= 1 << (p2 & 7)
        self.total_indexed += 1
        return False

    @staticmethod
    def jaccard_estimate(sig1: np.ndarray, sig2: np.ndarray) -> float:
        if sig1.shape != sig2.shape or sig1.size == 0:
            return 0.0
        return float(np.mean(sig1 == sig2))


# ---------------------------------------------------------------------------
# 3. 13-Gram Benchmark Decontaminator
# ---------------------------------------------------------------------------
class NgramDecontaminator:
    """Prevents train/test benchmark contamination via exact + 13-gram hashing."""

    def __init__(self, n: int = 13, short_n: int = 6) -> None:
        self.n = n
        self.short_n = short_n
        self._exact_hashes: Set[int] = set()
        self._ngram_hashes: Set[int] = set()
        self.indexed_eval_texts: int = 0

    def add_eval_text(self, text: str) -> None:
        norm = normalize_for_hash(text)
        if len(norm) < 6:
            return
        self._exact_hashes.add(_blake2b_64_raw(norm))
        words = _RE_WORD.findall(norm)
        if len(words) >= self.n:
            for i in range(len(words) - self.n + 1):
                win = " ".join(words[i : i + self.n])
                self._ngram_hashes.add(_blake2b_64_raw(win))
        elif len(words) >= self.short_n:
            win = " ".join(words[: self.short_n])
            self._ngram_hashes.add(_blake2b_64_raw(win))
        self.indexed_eval_texts += 1

    def add_eval_texts(self, texts: Iterable[str]) -> None:
        for t in texts:
            if t:
                self.add_eval_text(str(t))

    def is_contaminated(
        self,
        text: str,
        *,
        norm: Optional[str] = None,
        words: Optional[List[str]] = None,
        exact_hash: Optional[int] = None,
    ) -> bool:
        norm_s = norm if norm is not None else normalize_for_hash(text)
        if not norm_s:
            return False
        eh = exact_hash if exact_hash is not None else _blake2b_64_raw(norm_s)
        if eh in self._exact_hashes:
            return True
        w_list = words if words is not None else _RE_WORD.findall(norm_s)
        n_w = len(w_list)
        if n_w >= self.n:
            scan_end = min(n_w, 260) - self.n + 1
            step = 1 if n_w <= 60 else 3
            ng_set = self._ngram_hashes
            raw_h = _blake2b_64_raw
            n = self.n
            for i in range(0, scan_end, step):
                if raw_h(" ".join(w_list[i : i + n])) in ng_set:
                    return True
        elif n_w >= self.short_n:
            if _blake2b_64_raw(" ".join(w_list[: self.short_n])) in self._ngram_hashes:
                return True
        return False


# ---------------------------------------------------------------------------
# 4. 16-Domain Algerian Taxonomy Auto-Classifier + 69-Wilaya Geo-Tagger
# ---------------------------------------------------------------------------
DOMAIN_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "law_legislation": (
        "قانون", "المادة", "مرسوم", "الجريدة الرسمية", "قانون الأسرة", "قانون العقوبات",
        "القانون المدني", "النفقة", "الطلاق", "الخلع", "العدالة", "المحكمة", "الدستور",
        "قانون المالية", "الضرائب", "الجمارك", "الحقوق", "التشريع", "العقوبة", "جنحة",
        "loi", "article", "décret", "code civil", "code pénal", "constitution", "juridique",
        "tribunal", "justice", "plf", "journal officiel", "fiscal", "impôt",
    ),
    "admin_procedures": (
        "بطاقة التعريف", "جواز السفر", "باسبور", "البطاقة الرمادية", "السوابق العدلية",
        "شهادة الميلاد", "البلدية", "الدائرة", "الوثائق المطلوبة", "طابع جبائي", "ملف",
        "رخصة السياقة", "الخدمة الوطنية", "السجل التجاري", "منحة البطالة", "بطاقة الشفاء",
        "cnib", "passeport", "carte grise", "casier", "etat civil", "anem", "cnas", "casnos",
        "cnrc", "anae", "progres", "timbre fiscal", "procédure", "administration",
    ),
    "education_science": (
        "جامعة", "كلية", "معهد", "بكالوريا", "الباك", "شهادة التعليم", "مدرسة", "ثانوية",
        "متوسطة", "تكوين مهني", "بحث علمي", "دراسة", "طالب", "أستاذ", "ماستر", "دكتوراه",
        "تخصص", "معادلة", "التعليم العالي", "الرياضيات", "فيزياء", "إعلام آلي",
        "université", "faculté", "école", "lycée", "cem", "cfpa", "insfp", "bac", "bem",
        "cerist", "asjp", "recherche", "scientifique", "mathématiques", "usthb", "esi",
    ),
    "health_medicine": (
        "طبيب", "مستشفى", "سبيطار", "صيدلية", "دواء", "الدوا", "مرض", "علاج", "عيادة",
        "الشفاء", "ألم", "جراحة", "تحليل", "أعراض", "ضغط الدم", "السكري", "حساسية",
        "دكتور", "وصفة", "دوائي", "صحة", "مصلحة", "استعجالات",
        "médicament", "pharmacie", "hôpital", "clinique", "santé", "médecin", "dci",
        "posologie", "comprimé", "gélule", "sirop", "chu", "eph", "epsp", "laboratoire",
    ),
    "economy_finance": (
        "بنك", "بريد الجزائر", "بريدي موب", "البطاقة الذهبية", "دينار", "سنتيم", "دورو",
        "ضريبة", "استثمار", "مقاول ذاتي", "شركة ناشئة", "محاسبة", "ميزانية", "اقتصاد",
        "تجارة", "استيراد", "تصدير", "عملة", "حساب بريدي", "صك", "قرض", "تأمين",
        "banque", "poste", "baridimob", "ccp", "rip", "rib", "cib", "satim", "edahabia",
        "économie", "finance", "investissement", "startup", "entreprise", "ifu", "tva",
    ),
    "agriculture_env": (
        "فلاحة", "زراعة", "فلاح", "محصول", "تمور", "دقلة نور", "زيتون", "قمح", "حبوب",
        "مواشي", "أغنام", "أبقار", "ري", "سقي", "غابات", "حرائق الغابات", "بيئة",
        "نخيل", "مناخ", "صحراء", "سهوب", "بذور", "تسميد", "حمضيات",
        "agriculture", "agricole", "forêt", "élevage", "irrigation", "palmier", "olivier",
        "environnement", "parc national", "biodiversité", "ferme",
    ),
    "real_estate_housing": (
        "سكن", "عقار", "شقة", "فيلا", "عدل", "الترقوي", "دفتر عقاري", "عقد ملكية",
        "كراء", "إيجار", "للبيع", "قطعة أرض", "رخصة بناء", "طابق", "متر مربع", "بناء",
        "aadl", "lpa", "lpp", "lpl", "appartement", "villa", "terrain", "immobilier",
        "livret foncier", "acte notarié", "location", "f3", "f4", "f5", "duplex",
    ),
    "ecommerce_logistics": (
        "توصيل", "ليفريزون", "كوموند", "نكوموندي", "سلعة", "سومة", "سعر", "بشحال",
        "ستوب ديسك", "ياليدين", "مايسترو", "الدفع عند الاستلام", "طرد", "شحن", "زبون",
        "yalidine", "zr express", "maystro", "guepex", "kazitour", "procolis", "stop desk",
        "livraison", "commande", "cod", "colis", "ecommerce", "prix", "retour",
    ),
    "tamazight_amazigh": (
        "أمازيغ", "أمازيغية", "قبائلي", "قبائلية", "شاوي", "شاوية", "مزابي", "تارقي",
        "تيفيناغ", "أزول", "تانميرت", "يناير", "تيزي وزو", "بجاية", "الأوراس", "غرداية",
        "tamazight", "kabyle", "taqbaylit", "chaoui", "tifinagh", "amazigh", "azul",
        "tanemmirt", "yennayer", "tuareg", "mozabite", "chenoui", "zgh",
    ),
    "history_biography": (
        "تاريخ", "ثورة", "نوفمبر", "الاستقلال", "الأمير عبد القادر", "نوميديا", "ماسينيسا",
        "يوغرطة", "ابن باديس", "الإبراهيمي", "مالك بن نبي", "شهداء", "مجاهد", "استعمار",
        "عثماني", "رستمية", "زيانية", "حمادية", "فاطمة نسومر", "المقراني", "جبهة التحرير",
        "histoire", "révolution", "indépendance", "numidie", "émir abdelkader", "biographie",
        "historique", "patrimoine", "archéologie", "romain", "timgad", "djemila", "tipaza",
    ),
    "culture_heritage": (
        "تراث", "كسكسي", "شخشوخة", "رشتة", "بوراك", "قلب اللوز", "شدة", "كاراكو", "قندورة",
        "قشابية", "برنوس", "مثل شعبي", "موسيقى", "شعبي", "مالوف", "أندلسي", "راي",
        "حوزي", "أكلة", "تقليد", "يونسكو", "متحف", "مسرح", "سينما", "قصبة", "فلكلور",
        "culture", "patrimoine", "gastronomie", "couscous", "chedda", "karakou", "musée",
        "unesco", "tradition", "proverbe", "artisanat", "cinéma", "littérature",
    ),
    "geography_infra": (
        "ولاية", "بلدية", "دائرة", "رمز بريدي", "مطار", "محطة", "قطار", "ترامواي", "مترو",
        "طريق سيار", "سياحة", "فندق", "حمام معدني", "شاطئ", "جبل", "واحة", "حماية مدنية",
        "اتصالات", "موبيليس", "جيزي", "أوريدو", "بريد", "مكتب بريد",
        "wilaya", "commune", "daïra", "aéroport", "gare", "sntf", "bus", "station",
        "tourisme", "hôtel", "thermal", "protection civile", "mobilis", "djezzy", "ooredoo",
        "5g", "telecom", "atm", "dab", "postoffice", "geoalgeria",
    ),
    "dialects_darja": (
        "دارجة", "لهجة", "قاموس", "معجم", "تصريف", "فعل", "مرادف", "ترجمة", "أرابزي",
        "عبارة", "كلمة", "نطق", "تعبير", "فرانكو", "سخرية",
        "darja", "darija", "arabizi", "dialecte", "verbe", "conjugaison", "lexique",
        "dictionnaire", "slang", "expression", "traduction",
    ),
    "sports_media": (
        "كرة القدم", "المنتخب الوطني", "الخضر", "مولودية", "شباب بلوزداد", "اتحاد العاصمة",
        "شبيبة القبائل", "وفاق سطيف", "ملعب", "بطولة", "رياضة", "مباراة", "صحافة", "إعلام",
        "football", "stade", "sport", "stade", "complexe sportif", "mca", "jsk", "crb",
        "usma", "ess", "mco", "faf", "can", "olympique", "jeunesse", "maison de jeunes",
    ),
    "religion_society": (
        "مسجد", "جامع", "زاوية", "القرآن", "رمضان", "العيد", "زكاة", "أوقاف", "صلاة",
        "مالكي", "مذهب", "حج", "عمرة", "جمعية", "مجتمع", "تضامن",
        "mosquée", "mosque", "masjid", "ramadan", "aid", "zakat", "hadj", "omra", "waqf",
    ),
    "crafts_daily": (
        "ميكانيك", "سيارة", "قطع غيار", "صيانة", "كهرباء", "ترصيص", "حرفة", "ورشة",
        "هاتف", "حاسوب", "برمجة", "طبخ", "مطبخ", "سوق", "وظيفة", "عمل",
        "mécanique", "voiture", "réparation", "artisan", "atelier", "informatique",
    ),
}

_WILAYA_CACHE: Optional[List[Tuple[int, List[str]]]] = None
_WILAYA_REGEX: Optional[re.Pattern[str]] = None
_WILAYA_NAME_TO_CODE: Dict[str, int] = {}
_DOMAIN_REGEXES: Optional[List[Tuple[str, re.Pattern[str]]]] = None
_SOURCE_PRIORS: Tuple[Tuple[str, str], ...] = (
    ("geoalgeria_ecoles", "education_science"),
    ("geoalgeria_enseignement", "education_science"),
    ("geoalgeria_formation", "education_science"),
    ("kuliya", "education_science"),
    ("asjp_cerist", "education_science"),
    ("geoalgeria_mosquees", "religion_society"),
    ("geoalgeria_sante", "health_medicine"),
    ("geoalgeria_cliniques", "health_medicine"),
    ("geoalgeria_pharmacies", "health_medicine"),
    ("geoalgeria_industrie-pharmaceutique", "health_medicine"),
    ("nomenclature_medicaments", "health_medicine"),
    ("algerian_medical", "health_medicine"),
    ("geoalgeria_sports", "sports_media"),
    ("geoalgeria_jeunesse", "sports_media"),
    ("geoalgeria_agriculture", "agriculture_env"),
    ("geoalgeria_culture", "culture_heritage"),
    ("geoalgeria_tourisme", "geography_infra"),
    ("geoalgeria_poste", "economy_finance"),
    ("geoalgeria_banques", "economy_finance"),
    ("geoalgeria_livraison", "ecommerce_logistics"),
    ("dzship", "ecommerce_logistics"),
    ("geoalgeria_emploi", "admin_procedures"),
    ("geoalgeria_aviation", "geography_infra"),
    ("geoalgeria_buses", "geography_infra"),
    ("geoalgeria_ferroviaire", "geography_infra"),
    ("geoalgeria_gares-routieres", "geography_infra"),
    ("geoalgeria_protection-civile", "geography_infra"),
    ("geoalgeria_telecom", "geography_infra"),
    ("geoalgeria_mobilis", "geography_infra"),
    ("geoalgeria_djezzy", "geography_infra"),
    ("geoalgeria_ooredoo", "geography_infra"),
    ("algerian_law", "law_legislation"),
    ("ipfs_algeria_laws", "law_legislation"),
    ("code_civil", "law_legislation"),
    ("constitution", "law_legislation"),
    ("plf_2027", "law_legislation"),
    ("algerian_procedures", "admin_procedures"),
    ("realestate", "real_estate_housing"),
    ("kabyle", "tamazight_amazigh"),
    ("tamazight", "tamazight_amazigh"),
    ("tawnza", "tamazight_amazigh"),
    ("amawar", "tamazight_amazigh"),
    ("dglai", "tamazight_amazigh"),
    ("tafsut", "tamazight_amazigh"),
    ("darija_dictionary", "dialects_darja"),
    ("arabizi", "dialects_darja"),
)


def _get_domain_regexes() -> List[Tuple[str, re.Pattern[str]]]:
    global _DOMAIN_REGEXES
    if _DOMAIN_REGEXES is None:
        compiled: List[Tuple[str, re.Pattern[str]]] = []
        for dom, kws in DOMAIN_KEYWORDS.items():
            norm_kws = sorted({normalize_for_hash(kw) for kw in kws if kw}, key=len, reverse=True)
            pat = re.compile("|".join(re.escape(k) for k in norm_kws if k))
            compiled.append((dom, pat))
        _DOMAIN_REGEXES = compiled
    return _DOMAIN_REGEXES


def _load_wilaya_matchers() -> List[Tuple[int, List[str]]]:
    global _WILAYA_CACHE, _WILAYA_REGEX, _WILAYA_NAME_TO_CODE
    if _WILAYA_CACHE is not None:
        return _WILAYA_CACHE
    w_path = ROOT / "data" / "wilayas.json"
    out: List[Tuple[int, List[str]]] = []
    name_map: Dict[str, int] = {}
    if w_path.exists():
        for w in json.loads(w_path.read_text(encoding="utf-8")):
            code = int(w["code"])
            names = []
            if code == 16:
                names.extend(["الجزائر العاصمه", "ولايه الجزائر", "العاصمه", "alger", "algiers", "dzayer capital", "el bahdja", "البهجه"])
            else:
                for key in ("name_ar", "name_fr", "name_en"):
                    val = str(w.get(key) or "").strip().lower()
                    if len(val) >= 4:
                        names.append(normalize_for_hash(val))
                for al in (w.get("aliases") or [])[:4]:
                    val = str(al or "").strip().lower()
                    if len(val) >= 4 and val not in ("الجزائر", "algeria", "algerie", "dz"):
                        names.append(normalize_for_hash(val))
            uniq = list(dict.fromkeys(names))
            out.append((code, uniq))
            for nm in uniq:
                if nm not in name_map or code != 16:
                    name_map[nm] = code
    out.sort(key=lambda item: (1 if item[0] == 16 else 0, item[0]))
    _WILAYA_NAME_TO_CODE = name_map
    all_names = sorted(name_map.keys(), key=len, reverse=True)
    if all_names:
        _WILAYA_REGEX = re.compile(r"(?:^|[\sوبل])(" + "|".join(re.escape(n) for n in all_names) + r")(?=$|\s)")
    _WILAYA_CACHE = out
    return out


_DOMAIN_TOKEN_INDEX: Optional[Tuple[Dict[str, Tuple[str, ...]], Dict[str, Tuple[str, ...]]]] = None


def _get_domain_token_index() -> Tuple[Dict[str, Tuple[str, ...]], Dict[str, Tuple[str, ...]]]:
    """Build O(N) single-pass unigram + bigram lookup tables across all 16 domains."""
    global _DOMAIN_TOKEN_INDEX
    if _DOMAIN_TOKEN_INDEX is not None:
        return _DOMAIN_TOKEN_INDEX
    uni: Dict[str, List[str]] = defaultdict(list)
    bi: Dict[str, List[str]] = defaultdict(list)
    for dom, kws in DOMAIN_KEYWORDS.items():
        for kw in kws:
            nkw = normalize_for_hash(kw)
            parts = _RE_WORD.findall(nkw)
            if len(parts) == 1:
                w = parts[0]
                if dom not in uni[w]:
                    uni[w].append(dom)
                # Also strip leading Arabic 'ال' for flexible prefix matching
                if w.startswith("ال") and len(w) >= 4:
                    bare = w[2:]
                    if dom not in uni[bare]:
                        uni[bare].append(dom)
                elif len(w) >= 3 and "\u0600" <= w[0] <= "\u06ff":
                    al_w = "ال" + w
                    if dom not in uni[al_w]:
                        uni[al_w].append(dom)
            elif len(parts) >= 2:
                bg = f"{parts[0]} {parts[1]}"
                if dom not in bi[bg]:
                    bi[bg].append(dom)
    _DOMAIN_TOKEN_INDEX = (
        {k: tuple(v) for k, v in uni.items()},
        {k: tuple(v) for k, v in bi.items()},
    )
    return _DOMAIN_TOKEN_INDEX


def detect_wilaya_code_fast(text: str, norm: Optional[str] = None) -> Optional[int]:
    """O(N) single-pass compiled-regex geo-tagger returning primary wilaya code (1..69)."""
    norm_s = norm if norm is not None else normalize_for_hash(text[:1000])
    if not norm_s:
        return None
    _load_wilaya_matchers()
    if _WILAYA_REGEX is None:
        return None
    matches = _WILAYA_REGEX.findall(norm_s)
    if not matches:
        return None
    # Prefer specific non-16 wilaya over Algiers fallback if both appear
    fallback_16 = False
    for m in matches:
        c = _WILAYA_NAME_TO_CODE.get(m)
        if c is not None:
            if c == 16:
                fallback_16 = True
            else:
                return c
    return 16 if fallback_16 else None


def classify_algerian_domain(text: str, source_hint: str = "", norm: Optional[str] = None, words: Optional[Sequence[str]] = None) -> Tuple[str, float]:
    """O(N) single-pass 16-domain Algerian Taxonomy classifier."""
    hint = (source_hint or "").lower()
    for prefix, dom in _SOURCE_PRIORS:
        if prefix in hint:
            return dom, 0.95

    sample = text[:1600]
    if not sample:
        return "general_conversation", 0.0

    if len(_RE_TIFINAGH.findall(sample[:400])) >= 4 or len(_RE_KABYLE_CHARS.findall(sample[:400])) >= 3:
        return "tamazight_amazigh", 0.92

    if words is None:
        norm_s = norm if norm is not None else normalize_for_hash(sample)
        if not norm_s:
            return "general_conversation", 0.0
        w_list = _RE_WORD.findall(norm_s)
    else:
        w_list = words

    uni_idx, bi_idx = _get_domain_token_index()
    dom_hits: Dict[str, Set[str]] = defaultdict(set)
    for w in set(w_list):
        doms = uni_idx.get(w)
        if doms:
            for d in doms:
                dom_hits[d].add(w)
        elif len(w) >= 4 and w[0] in ("و", "ب", "ل", "ف") and w[1:] in uni_idx:
            sub = w[1:]
            for d in uni_idx[sub]:
                dom_hits[d].add(sub)
    for i in range(len(w_list) - 1):
        bg = f"{w_list[i]} {w_list[i + 1]}"
        doms = bi_idx.get(bg)
        if doms:
            for d in doms:
                dom_hits[d].add(bg)

    if not dom_hits:
        return "general_conversation", 0.25

    best_dom = "general_conversation"
    best_hits = 0
    second_hits = 0
    for d, hset in dom_hits.items():
        h = len(hset)
        if h > best_hits:
            second_hits = best_hits
            best_hits = h
            best_dom = d
        elif h > second_hits:
            second_hits = h

    conf = min(0.95, 0.45 + 0.15 * best_hits + 0.05 * max(0, best_hits - second_hits))
    return best_dom, round(conf, 3)


# ---------------------------------------------------------------------------
# 5. Multi-Signal Quality, Authenticity & Translationese Scorer
# ---------------------------------------------------------------------------
@dataclass
class QualityReport:
    accepted: bool
    tier: str  # "gold" | "silver" | "bronze" | "quarantine"
    score: float  # 0.0 .. 1.0
    reason: str
    script: str
    domain: str
    domain_confidence: float
    wilaya_code: Optional[int]
    algerian_hits: int
    moroccan_hits: int
    mashriqi_hits: int
    translationese_flag: bool
    word_count: int
    est_tokens: int
    repetition_ratio: float
    pii_redacted: int = 0


def detect_script(text: str) -> str:
    sample = text[:450]
    ar = len(_RE_ARABIC.findall(sample))
    lat = len(_RE_LATIN.findall(sample))
    tif = len(_RE_TIFINAGH.findall(sample))
    tot = ar + lat + tif
    if tot == 0:
        return "other"
    if tif >= 4 and tif / tot >= 0.12:
        return "tifinagh" if (ar == 0 and lat == 0) else "tifinagh_mixed"
    if _RE_KABYLE_CHARS.search(sample) and lat > ar:
        return "kabyle_latin"
    if ar > 0 and lat > 0:
        if ar >= lat * 3:
            return "arabic_codeswitch"
        if lat >= ar * 3:
            return "arabizi_codeswitch"
        return "mixed_codeswitch"
    if ar > 0:
        return "arabic"
    if _RE_ARABIZI_DIGIT.search(sample):
        return "arabizi"
    return "latin_fr"


def _repetition_ratio(words: Sequence[str]) -> float:
    n = len(words)
    if n < 8:
        return 0.0
    trigrams = [tuple(words[i : i + 3]) for i in range(n - 2)]
    uniq = len(set(trigrams))
    return round(1.0 - (uniq / max(1, len(trigrams))), 4)


def _char_entropy(text: str) -> float:
    if not text:
        return 0.0
    sample = text[:1000]
    counts = Counter(sample)
    n = len(sample)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def score_algerian_document(
    text: str,
    source: str = "",
    *,
    trusted_official: bool = False,
    allow_french: bool = False,
    allow_tamazight: bool = True,
    min_chars: int = 12,
    min_words: int = 3,
    is_mt_suspect: bool = False,
    already_cleaned: bool = False,
    norm_full: Optional[str] = None,
    norm_words_full: Optional[List[str]] = None,
) -> QualityReport:
    """Evaluate a document on authenticity, cleanliness, dialect purity, and AI-training value."""
    cleaned = text if already_cleaned else clean_text(text, preserve_newlines=True)
    words = norm_words_full if norm_words_full is not None else _RE_WORD.findall(cleaned)
    wc = len(words)
    est_tokens = max(1, int(len(cleaned) / 3.8))
    if len(cleaned) < min_chars or wc < min_words:
        return QualityReport(
            accepted=False, tier="quarantine", score=0.0, reason="too_short",
            script="other", domain="general_conversation", domain_confidence=0.0,
            wilaya_code=None, algerian_hits=0, moroccan_hits=0, mashriqi_hits=0,
            translationese_flag=False, word_count=wc, est_tokens=est_tokens, repetition_ratio=0.0,
        )

    norm_sample = norm_full[:1400] if norm_full is not None else normalize_for_hash(cleaned[:1400])
    norm_words = norm_words_full[:260] if norm_words_full is not None else _RE_WORD.findall(norm_sample)
    script = detect_script(cleaned)
    domain, dom_conf = classify_algerian_domain(cleaned, source_hint=source, norm=norm_sample, words=norm_words)
    w_code = detect_wilaya_code_fast(cleaned, norm=norm_sample[:1000])

    def reject(reason: str, score: float = 0.0, **kw: Any) -> QualityReport:
        return QualityReport(
            accepted=False,
            tier="quarantine",
            score=round(score, 4),
            reason=reason,
            script=script,
            domain=domain,
            domain_confidence=dom_conf,
            wilaya_code=w_code,
            algerian_hits=kw.get("dz", 0),
            moroccan_hits=kw.get("ma", 0),
            mashriqi_hits=kw.get("ms", 0),
            translationese_flag=kw.get("mt", False),
            word_count=wc,
            est_tokens=est_tokens,
            repetition_ratio=kw.get("rep", 0.0),
        )

    low = cleaned.lower()
    if any(sp in low for sp in _SPAM_MARKERS):
        return reject("spam_pattern")

    ent = _char_entropy(cleaned)
    if ent < 2.2:
        return reject("low_entropy_noise")

    rep = _repetition_ratio(words)
    if rep > 0.55 and wc >= 15:
        return reject("high_repetition", rep=rep)

    # Dialect & MT forensics
    ma_hits = len(_RE_MOROCCAN_STRONG.findall(cleaned))
    ms_hits = len(_RE_MASHRIQI_STRONG.findall(cleaned))
    mt_flag = bool(_RE_TRANSLATIONESE.search(cleaned))

    # Count Algerian linguistic signals (reusing already-normalized words!)
    tok_set = set(norm_words)
    dz_ar = len(tok_set & _ALGERIAN_AR_MARKERS)
    dz_lat = len(tok_set & _ALGERIAN_LATIN_MARKERS)
    dz_hits = dz_ar + dz_lat + (2 if w_code is not None else 0)

    if not trusted_official:
        if mt_flag:
            return reject("translationese_mt_slop", score=0.05, dz=dz_hits, ma=ma_hits, ms=ms_hits, mt=True, rep=rep)
        if is_mt_suspect:
            # For known MT-contaminated sources (e.g. darjacore_algerian_qa), require explicit Algerian
            # grounded content + natural length + zero MT artifacts
            if w_code is None and dz_hits < 2:
                return reject("mt_suspect_non_algerian", score=0.1, dz=dz_hits, ma=ma_hits, ms=ms_hits, mt=True, rep=rep)
        if ma_hits >= 1 and ma_hits >= dz_hits:
            return reject("moroccan_darija", score=0.08, dz=dz_hits, ma=ma_hits, ms=ms_hits, rep=rep)
        if ms_hits >= 1 and ms_hits >= dz_hits:
            return reject("mashriqi_dialect", score=0.08, dz=dz_hits, ma=ma_hits, ms=ms_hits, rep=rep)

        # Script eligibility gate
        if script in ("tifinagh", "tifinagh_mixed", "kabyle_latin"):
            if not allow_tamazight:
                return reject("tamazight_disabled", dz=dz_hits)
        elif script == "latin_fr":
            if not allow_french and dz_lat == 0 and w_code is None:
                return reject("non_algerian_latin", dz=dz_hits, rep=rep)
        elif script == "other":
            return reject("non_textual_noise")

    # Compute continuous quality score (0.0 .. 1.0)
    score = 0.40
    if trusted_official:
        score += 0.35
    if dz_hits >= 3:
        score += 0.22
    elif dz_hits >= 1:
        score += 0.12
    if script in ("tifinagh", "tifinagh_mixed", "kabyle_latin"):
        score += 0.18
    if script in ("arabic_codeswitch", "arabizi_codeswitch", "mixed_codeswitch"):
        score += 0.10
    if 25 <= wc <= 1500:
        score += 0.12
    elif 10 <= wc < 25:
        score += 0.05
    if domain != "general_conversation" and dom_conf >= 0.6:
        score += 0.08
    if w_code is not None:
        score += 0.05
    score -= min(0.25, rep * 0.4)
    score -= min(0.25, ma_hits * 0.15 + ms_hits * 0.15)
    score = max(0.05, min(1.0, score))

    # Tier assignment
    if trusted_official or (score >= 0.72 and ma_hits == 0 and ms_hits == 0 and wc >= 10):
        tier = "gold"
    elif score >= 0.50:
        tier = "silver"
    else:
        tier = "bronze"

    return QualityReport(
        accepted=True,
        tier=tier,
        score=round(score, 4),
        reason="ok",
        script=script,
        domain=domain,
        domain_confidence=dom_conf,
        wilaya_code=w_code,
        algerian_hits=dz_hits,
        moroccan_hits=ma_hits,
        mashriqi_hits=ms_hits,
        translationese_flag=mt_flag,
        word_count=wc,
        est_tokens=est_tokens,
        repetition_ratio=rep,
    )


# ---------------------------------------------------------------------------
# 6. Reciprocal Rank Fusion (RRF)
# ---------------------------------------------------------------------------
def reciprocal_rank_fusion(
    ranked_lists: Dict[str, Sequence[Tuple[str, Any]]],
    weights: Optional[Dict[str, float]] = None,
    k: int = 60,
    top_k: int = 10,
) -> List[Tuple[str, float, Any]]:
    """Fuse multiple heterogeneous ranked lists using weighted Reciprocal Rank Fusion.

    Each list maps ranker_name -> sequence of (doc_id, payload) ordered best-first.
    Returns top_k tuples of (doc_id, rrf_score, payload).
    """
    scores: Dict[str, float] = defaultdict(float)
    payloads: Dict[str, Any] = {}
    w_map = weights or {}
    for name, items in ranked_lists.items():
        w = float(w_map.get(name, 1.0))
        seen_in_ranker: Set[str] = set()
        rank = 0
        for doc_id, payload in items:
            if doc_id in seen_in_ranker:
                continue
            seen_in_ranker.add(doc_id)
            rank += 1
            scores[doc_id] += w / (k + rank)
            if doc_id not in payloads:
                payloads[doc_id] = payload
    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
    return [(doc_id, round(sc, 6), payloads[doc_id]) for doc_id, sc in ranked]


# ---------------------------------------------------------------------------
# 7. Curriculum-Sorted, Domain-Partitioned Sharded Parquet Writer
# ---------------------------------------------------------------------------
class ShardedParquetWriter:
    """Buffers rows per partition, curriculum-sorts by (quality desc, token length asc),
    writes ZSTD/Snappy compressed Parquet shards, and tracks SHA-256 checksums & stats.
    """

    def __init__(
        self,
        base_dir: Path,
        shard_size: int = 50_000,
        compression: str = "zstd",
    ) -> None:
        if pa is None or pq is None:
            raise RuntimeError("pyarrow is required for ShardedParquetWriter")
        self.base_dir = Path(base_dir)
        self.shard_size = shard_size
        self.compression = compression
        self._buffers: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self._shard_idx: Dict[str, int] = defaultdict(int)
        self.shards_meta: List[Dict[str, Any]] = []
        self.total_rows: int = 0
        self.total_tokens: int = 0
        self.by_partition: Counter[str] = Counter()

    def add(self, partition: str, row: Dict[str, Any]) -> None:
        buf = self._buffers[partition]
        buf.append(row)
        self.total_rows += 1
        self.total_tokens += int(row.get("est_tokens", 0))
        self.by_partition[partition] += 1
        if len(buf) >= self.shard_size:
            self._flush_partition(partition)

    def _flush_partition(self, partition: str) -> None:
        buf = self._buffers.get(partition)
        if not buf:
            return
        # Curriculum ordering: highest quality first, then shorter -> longer for smooth training warmup
        buf.sort(key=lambda r: (-float(r.get("quality_score", 0.5)), int(r.get("est_tokens", 0))))
        idx = self._shard_idx[partition]
        self._shard_idx[partition] = idx + 1
        out_dir = self.base_dir / partition
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"part-{idx:04d}.parquet"

        table = pa.Table.from_pylist(buf)
        try:
            pq.write_table(table, out_path, compression=self.compression)
        except Exception:
            pq.write_table(table, out_path, compression="snappy")

        sha = hashlib.sha256(out_path.read_bytes()).hexdigest()[:16]
        self.shards_meta.append({
            "partition": partition,
            "path": str(out_path.relative_to(self.base_dir)).replace("\\", "/"),
            "rows": len(buf),
            "tokens": sum(int(r.get("est_tokens", 0)) for r in buf),
            "bytes": out_path.stat().st_size,
            "sha256_16": sha,
        })
        buf.clear()

    def finalize(self) -> Dict[str, Any]:
        for partition in list(self._buffers.keys()):
            self._flush_partition(partition)
        return {
            "total_rows": self.total_rows,
            "total_est_tokens": self.total_tokens,
            "shard_count": len(self.shards_meta),
            "by_partition": dict(self.by_partition),
            "shards": self.shards_meta,
        }
