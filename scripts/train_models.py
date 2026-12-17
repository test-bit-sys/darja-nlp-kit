"""Pure Vectorized NumPy Trainers for Darja Sentiment v4, Emotion, & Intent Models.

Exports compact, zero-dependency sparse JSON models (`tfidf_logreg`) synced to both
Python and TypeScript runtimes via ``scripts/sync_data.py``:
  - ``data/sentiment_model.json`` (3-class: NEGATIVE, NEUTRAL, POSITIVE)
  - ``data/emotion_model.json``   (10-class Plutchik/Twifil + Darja emotions)
  - ``data/intent_model.json``    (7-class Algerian e-commerce & support intent)

Strictly enforces zero test-leakage across ``eval_benchmark.json``,
``dziribert_test_sent.csv``, ``dziribert_test_emotion.csv``, ``sentiment_test.csv``,
``darja-blindspot-eval``, and the fixed 2,000-row ``ad_arabic_50k`` validation split.
"""
from __future__ import annotations

import json
import math
import re
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

import numpy as np
import pandas as pd

from darja_nlp.arabizi import arabizi_to_arabic

from build_all_corpora import (
    DATA_DIR,
    RAW_DIR,
    SCRATCH_DIR,
    clean_social_text,
    collect_heldout_hashes,
    norm_hash_key,
    _RE_MOROCCAN,
    _RE_EGYPTIAN_LEV,
)

_RE_URL = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_RE_MENTION = re.compile(r"@\w+")
_RE_TASHKEEL = re.compile(r"[\u064B-\u065F\u0670\u0640]")
_RE_ELONG = re.compile(r"(.)\1{2,}")
_RE_TOK = re.compile(r"[\u0600-\u06FFa-zA-Z0-9_#]+|[\U0001F300-\U0001FAFF\u2600-\u27BF]")
_RE_LETTER = re.compile(r"[a-zA-Z\u0600-\u06FF]")
_RE_LATIN_ANY = re.compile(r"[a-zA-Z]")

_NEG_MARKERS = frozenset({
    "ما", "مش", "ماشي", "مشي", "مو", "موش", "ماش", "لا", "ماكاش", "مكاش", "والو", "غير", "بدون", "بلا", "لم", "لن",
    "ma", "machi", "mechi", "mchi", "makach", "non", "pas", "jamais", "rien", "sans", "wala", "walou", "walo",
})

_EMO_GROUPS: Dict[str, str] = {
    "😂": "emo:laugh", "🤣": "emo:laugh", "😆": "emo:laugh", "😁": "emo:pos", "😊": "emo:pos",
    "😍": "emo:love", "❤️": "emo:love", "♥": "emo:love", "💕": "emo:love", "💖": "emo:love", "💘": "emo:love",
    "🌹": "emo:pos", "👏": "emo:pos", "👍": "emo:pos", "🔥": "emo:pos", "🎉": "emo:pos", "💯": "emo:pos",
    "😔": "emo:sad", "😞": "emo:sad", "😢": "emo:sad", "😭": "emo:sad", "💔": "emo:sad",
    "😡": "emo:angry", "🤬": "emo:angry", "👎": "emo:neg", "😒": "emo:neg", "🙄": "emo:neg", "🤮": "emo:neg",
    "😱": "emo:fear", "😨": "emo:fear", "😰": "emo:fear", "😲": "emo:surprise", "😮": "emo:surprise",
}


def extract_tfidf_features(
    text: str,
    use_c5: bool = False,
    use_emo_groups: bool = False,
    strip_mentions: bool = False,
    use_arabizi_shadow: bool = False,
) -> Dict[str, float]:
    raw_str = str(text or "")
    t = raw_str.lower()
    t = _RE_URL.sub(" ", t)
    if strip_mentions:
        t = _RE_MENTION.sub(" ", t)
    t = _RE_TASHKEEL.sub("", t)
    t = re.sub(r"[أإآ]", "ا", t).replace("ة", "ه").replace("ى", "ي")
    t = _RE_ELONG.sub(r"\1\1", t)
    toks = _RE_TOK.findall(t)
    feats: Dict[str, float] = {}

    def add(k: str, v: float) -> None:
        feats[k] = feats.get(k, 0.0) + v

    for i, tok in enumerate(toks):
        add(tok, 1.0)
        if use_emo_groups and tok in _EMO_GROUPS:
            add(_EMO_GROUPS[tok], 1.2)
        if i > 0 and toks[i - 1] in _NEG_MARKERS:
            add(f"neg:{tok}", 1.0)
        if i > 1 and toks[i - 2] in _NEG_MARKERS:
            add(f"neg:{tok}", 0.6)
        if tok.startswith("ما") and (tok.endswith("ش") or tok.endswith("تش")) and len(tok) >= 5:
            add(f"neg:{tok[2:-1]}", 1.0)
        if tok.startswith("ma") and tok.endswith("ch") and len(tok) >= 5:
            add(f"neg:{tok[2:-2]}", 1.0)

    for i in range(len(toks) - 1):
        add(f"{toks[i]}_{toks[i + 1]}", 1.0)

    if use_arabizi_shadow and _RE_LATIN_ANY.search(t):
        ar_txt = arabizi_to_arabic(raw_str).lower()
        ar_txt = _RE_URL.sub(" ", ar_txt)
        if strip_mentions:
            ar_txt = _RE_MENTION.sub(" ", ar_txt)
        ar_txt = re.sub(r"[أإآ]", "ا", _RE_TASHKEEL.sub("", ar_txt)).replace("ة", "ه").replace("ى", "ي")
        ar_toks = [x for x in _RE_TOK.findall(ar_txt) if any("\u0600" <= ch <= "\u06FF" for ch in x)]
        for i, tok in enumerate(ar_toks):
            if tok not in feats:
                add(tok, 0.65)
            if i > 0 and ar_toks[i - 1] in _NEG_MARKERS:
                add(f"neg:{tok}", 0.65)

    for w in toks:
        if not _RE_LETTER.search(w):
            continue
        lw = len(w)
        if lw >= 3:
            pad = f"<{w}>"
            for j in range(len(pad) - 2):
                add(f"c3:{pad[j:j + 3]}", 0.7)
            if lw >= 4:
                for j in range(len(pad) - 3):
                    add(f"c4:{pad[j:j + 4]}", 0.7)
            if use_c5 and lw >= 5:
                for j in range(len(pad) - 4):
                    add(f"c5:{pad[j:j + 5]}", 0.55)
    return feats


def build_chi2_vocab(
    samples: Sequence[Tuple[str, int, float]],
    num_classes: int,
    max_vocab: int = 20000,
    min_df: int = 3,
    **feat_kwargs: Any,
) -> Tuple[List[str], Dict[str, int], np.ndarray, List[Dict[str, float]]]:
    df: Counter[str] = Counter()
    cls_cnt: Dict[int, Counter[str]] = {c: Counter() for c in range(num_classes)}
    cls_tot = np.zeros(num_classes, dtype=np.float64)
    doc_feats: List[Dict[str, float]] = []

    for txt, lbl, wt in samples:
        fs = extract_tfidf_features(txt, **feat_kwargs)
        doc_feats.append(fs)
        cls_tot[lbl] += wt
        for f in fs:
            df[f] += 1
            cls_cnt[lbl][f] += wt

    n_docs = len(samples)
    total_wt = max(1e-9, float(cls_tot.sum()))
    cls_p = np.maximum(1e-6, cls_tot / total_wt)
    scored: List[Tuple[float, str]] = []

    for f, d in df.items():
        if d < min_df or (len(f) <= 1 and ord(f) < 128) or f.startswith("@") or f.isdigit():
            continue
        tot = sum(cls_cnt[c][f] for c in range(num_classes))
        chi = 0.0
        for c in range(num_classes):
            exp = tot * cls_p[c] + 1e-6
            chi += ((cls_cnt[c][f] - exp) ** 2) / exp
        scored.append((chi, f))

    scored.sort(reverse=True)
    vocab = [f for _, f in scored[:max_vocab]]
    vocab_idx = {f: i for i, f in enumerate(vocab)}
    idf = np.array([math.log((1.0 + n_docs) / (1.0 + df[f])) + 1.0 for f in vocab], dtype=np.float32)
    return vocab, vocab_idx, idf, doc_feats


def vectorize_csr(
    doc_feats: Sequence[Dict[str, float]],
    vocab_idx: Dict[str, int],
    idf: np.ndarray,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    indptr = [0]
    indices: List[int] = []
    data: List[float] = []
    for fs in doc_feats:
        idxs: List[int] = []
        vals: List[float] = []
        norm_sq = 0.0
        for f, cnt in fs.items():
            vi = vocab_idx.get(f)
            if vi is not None:
                v = (1.0 + math.log(cnt)) * float(idf[vi])
                idxs.append(vi)
                vals.append(v)
                norm_sq += v * v
        if norm_sq > 0.0:
            inv = 1.0 / math.sqrt(norm_sq)
            indices.extend(idxs)
            data.extend(v * inv for v in vals)
        indptr.append(len(indices))
    return (
        np.array(indptr, dtype=np.int32),
        np.array(indices, dtype=np.int32),
        np.array(data, dtype=np.float32),
    )


def train_csr_adam(
    indptr: np.ndarray,
    indices: np.ndarray,
    data: np.ndarray,
    labels: np.ndarray,
    weights: np.ndarray,
    num_vocab: int,
    num_classes: int,
    epochs: int = 18,
    lr_max: float = 0.045,
    l2: float = 1.2e-5,
    batch_size: int = 1024,
    seed: int = 42,
) -> Tuple[np.ndarray, np.ndarray]:
    W = np.zeros((num_vocab, num_classes), dtype=np.float32)
    b = np.zeros(num_classes, dtype=np.float32)
    mW = np.zeros_like(W)
    vW = np.zeros_like(W)
    mb = np.zeros_like(b)
    vb = np.zeros_like(b)
    beta1, beta2, eps = 0.9, 0.999, 1e-8
    step = 0
    rng = np.random.default_rng(seed)
    n = len(labels)
    total_steps = max(1, epochs * math.ceil(n / batch_size))

    for epoch in range(epochs):
        perm = rng.permutation(n)
        for start in range(0, n, batch_size):
            batch_ids = perm[start:start + batch_size]
            B = len(batch_ids)
            step += 1
            lr = lr_max * 0.5 * (1.0 + math.cos(math.pi * min(step, total_steps) / total_steps))
            if lr < 1e-4:
                lr = 1e-4

            starts = indptr[batch_ids]
            ends = indptr[batch_ids + 1]
            lengths = ends - starts
            tot_nnz = int(lengths.sum())

            logits = np.broadcast_to(b, (B, num_classes)).copy()
            if tot_nnz > 0:
                # Build flat CSR index arrays vectorized per batch
                seg_offsets = np.cumsum(lengths) - lengths
                pos = np.arange(tot_nnz, dtype=np.int32)
                row_ptr = np.repeat(np.arange(B, dtype=np.int32), lengths)
                raw_idx = np.repeat(starts, lengths) + (pos - np.repeat(seg_offsets, lengths))
                flat_cols = indices[raw_idx]
                flat_vals = data[raw_idx]
                np.add.at(logits, row_ptr, W[flat_cols] * flat_vals[:, None])
            else:
                row_ptr = np.empty(0, dtype=np.int32)
                flat_cols = np.empty(0, dtype=np.int32)
                flat_vals = np.empty(0, dtype=np.float32)

            logits -= logits.max(axis=1, keepdims=True)
            exps = np.exp(np.clip(logits, -40.0, 40.0))
            probs = exps / exps.sum(axis=1, keepdims=True)

            y_b = labels[batch_ids]
            bw = weights[batch_ids]
            w_sum = max(1e-6, float(bw.sum()))
            grad_logits = probs
            grad_logits[np.arange(B), y_b] -= 1.0
            grad_logits *= (bw / w_sum)[:, None]

            grad_b = grad_logits.sum(axis=0)
            mb = beta1 * mb + (1.0 - beta1) * grad_b
            vb = beta2 * vb + (1.0 - beta2) * (grad_b ** 2)
            mb_hat = mb / (1.0 - beta1 ** step)
            vb_hat = vb / (1.0 - beta2 ** step)
            b -= lr * mb_hat / (np.sqrt(vb_hat) + eps)

            if tot_nnz > 0:
                uniq_cols, inv_cols = np.unique(flat_cols, return_inverse=True)
                grad_u = np.zeros((len(uniq_cols), num_classes), dtype=np.float32)
                np.add.at(grad_u, inv_cols, grad_logits[row_ptr] * flat_vals[:, None])
                grad_u += l2 * W[uniq_cols]

                mW_u = beta1 * mW[uniq_cols] + (1.0 - beta1) * grad_u
                vW_u = beta2 * vW[uniq_cols] + (1.0 - beta2) * (grad_u ** 2)
                mW[uniq_cols] = mW_u
                vW[uniq_cols] = vW_u
                m_hat = mW_u / (1.0 - beta1 ** step)
                v_hat = vW_u / (1.0 - beta2 ** step)
                W[uniq_cols] -= lr * m_hat / (np.sqrt(v_hat) + eps)

    return W, b


def predict_csr_probs(
    texts: Sequence[str],
    vocab_idx: Dict[str, int],
    idf: np.ndarray,
    W: np.ndarray,
    b: np.ndarray,
    **feat_kwargs: Any,
) -> np.ndarray:
    doc_feats = [extract_tfidf_features(t, **feat_kwargs) for t in texts]
    indptr, indices, data = vectorize_csr(doc_feats, vocab_idx, idf)
    B = len(texts)
    C = len(b)
    logits = np.broadcast_to(b, (B, C)).copy()
    lengths = indptr[1:] - indptr[:-1]
    tot = int(lengths.sum())
    if tot > 0:
        row_ptr = np.repeat(np.arange(B, dtype=np.int32), lengths)
        np.add.at(logits, row_ptr, W[indices] * data[:, None])
    logits -= logits.max(axis=1, keepdims=True)
    exps = np.exp(np.clip(logits, -40.0, 40.0))
    return exps / exps.sum(axis=1, keepdims=True)


def export_tfidf_model(
    path: Path,
    version: str,
    classes: List[str],
    vocab: List[str],
    idf: np.ndarray,
    W: np.ndarray,
    b: np.ndarray,
    min_abs_weight: float = 0.03,
    extra_meta: Optional[Dict[str, Any]] = None,
) -> int:
    weights_dict: Dict[str, List[float]] = {}
    for i, feat in enumerate(vocab):
        row = W[i]
        if float(np.max(np.abs(row))) < min_abs_weight:
            continue
        weights_dict[feat] = [round(float(x), 4) for x in row] + [round(float(idf[i]), 4)]

    payload: Dict[str, Any] = {
        "version": version,
        "algorithm": "tfidf_logreg",
        "classes": classes,
        "priors": [round(float(x), 4) for x in b],
        "vocab_size": len(weights_dict),
        "weights": weights_dict,
    }
    if extra_meta:
        payload.update(extra_meta)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return len(weights_dict)


# ==============================================================================
# 1. SENTIMENT v4 TRAINER & ABLATION EVALUATION
# ==============================================================================

def train_sentiment_model(heldout: Set[str]) -> Dict[str, Any]:
    t0 = time.time()
    ad_df = pd.read_csv(SCRATCH_DIR / "ad_arabic_50k.csv").dropna().sample(frac=1.0, random_state=42).reset_index(drop=True)
    ad_test = ad_df.iloc[:2000]
    ad_train = ad_df.iloc[2000:]

    dz_train = pd.read_csv(SCRATCH_DIR / "dziribert_train_sent.csv").dropna(subset=["text", "label"])
    dz_test = pd.read_csv(SCRATCH_DIR / "dziribert_test_sent.csv").dropna(subset=["text", "label"])

    sep_train = pd.read_csv(SCRATCH_DIR / "sentiment_train.csv").dropna()
    sep_dev = pd.read_csv(SCRATCH_DIR / "sentiment_dev.csv").dropna()
    sep_test = pd.read_csv(SCRATCH_DIR / "sentiment_test.csv").dropna()

    samples: List[Tuple[str, int, float]] = []

    def add_sample(txt: str, lbl: int, wt: float, reject_foreign: bool = True) -> None:
        s = str(txt or "").strip()
        if not s or norm_hash_key(s) in heldout:
            return
        if reject_foreign and (_RE_MOROCCAN.search(s) or _RE_EGYPTIAN_LEV.search(s)):
            return
        samples.append((s, lbl, wt))

    for t, l in zip(ad_train["text"], ad_train["label"]):
        if int(l) in (0, 1, 2):
            add_sample(t, int(l), 1.3, reject_foreign=True)
    for t, l in zip(dz_train["text"], dz_train["label"]):
        if int(l) in (0, 1, 2):
            add_sample(t, int(l), 2.1, reject_foreign=False)
    for t, l in zip(sep_train["text"], sep_train["label"]):
        add_sample(t, 0 if int(l) == 0 else 2, 2.0, reject_foreign=False)
    for t, l in zip(sep_dev["text"], sep_dev["label"]):
        add_sample(t, 0 if int(l) == 0 else 2, 2.0, reject_foreign=False)

    # Authentic Algerian Instagram/FB comments (ONLY clear POS=1 / NEG=-1 to avoid neutral promo noise)
    dz_rev = RAW_DIR / "sentiment/dz_algerian_reviews.csv"
    if dz_rev.exists():
        df_r = pd.read_csv(dz_rev).dropna(subset=["comment", "sentiment"])
        for t, s in zip(df_r["comment"], df_r["sentiment"]):
            si = int(s)
            if si == -1:
                add_sample(t, 0, 1.0, reject_foreign=True)
            elif si == 1:
                add_sample(t, 2, 1.0, reject_foreign=True)

    # Authentic Algerian non-Moroccan rows from ohidaoui/darija-reviews
    oh_rev = RAW_DIR / "sentiment/ohidaoui__darija-reviews/data/test-00000-of-00001-32935e408d2d8cd2.parquet"
    if oh_rev.exists():
        df_oh = pd.read_parquet(oh_rev)
        oh_map = {"negative": 0, "neutral": 1, "positive": 2}
        for t, l in zip(df_oh["review"], df_oh["label"]):
            ls = str(l).strip().lower()
            if ls in oh_map:
                add_sample(t, oh_map[ls], 1.2, reject_foreign=True)

    # Authentic Algerian YouTube / social multi-script comments (nasrellahkharroubi/DarijaDZ_SA — 46K AR/FR/Arabizi!)
    dz_sa_dir = RAW_DIR / "sentiment/nasrellahkharroubi__DarijaDZ_SA"
    if dz_sa_dir.exists():
        sa_map = {"NEG": 0, "NEU": 1, "POS": 2}
        for jl in sorted(dz_sa_dir.rglob("*.jsonl")):
            with open(jl, encoding="utf-8", errors="ignore") as f_sa:
                for ln in f_sa:
                    if not ln.strip():
                        continue
                    try:
                        row_sa = json.loads(ln)
                    except Exception:
                        continue
                    lbl_sa = sa_map.get(str(row_sa.get("label", "")).strip().upper())
                    txt_sa = str(row_sa.get("text", "")).replace("[MENTION]", " ").strip()
                    if lbl_sa is not None and 4 <= len(txt_sa) <= 500:
                        add_sample(txt_sa, lbl_sa, 0.85, reject_foreign=True)

    # Non-leaky cross-register sentiment anchors (English, French, MSA, Arabizi, Darja)
    # Improves multi-register robustness (Darja-FR-EN-MSA-Arabizi) without touching heldout benchmarks.
    bilingual_seeds = [
        # French positive / negative / neutral
        ("le service est excellent et rapide merci beaucoup", 2),
        ("produit parfait tres bonne qualite je recommande vivement", 2),
        ("super boutique livraison rapide et serieux", 2),
        ("tres satisfait de mon achat equipe professionnelle", 2),
        ("magnifique accueil endroit propre et agreable", 2),
        ("rapport qualite prix imbattable bravo a toute l equipe", 2),
        ("tres bon prix et qualite excellente je suis ravi", 2),
        ("excellente application tres utile et facile a utiliser", 2),
        ("catastrophe totale produit casse et service nul", 0),
        ("tres decu mauvaise qualite a eviter arnaque", 0),
        ("delai beaucoup trop long personne ne repond au telephone", 0),
        ("montant exagere pour une qualite mediocre quel regret", 0),
        ("service client horrible impoli et zero professionnalisme", 0),
        ("impossible de se connecter bug permanent perte de temps", 0),
        ("cout correct pour une qualite acceptable ni plus ni moins", 1),
        ("le colis est arrive dans les delais prevus merci", 1),
        ("horaires d ouverture de huit heures a seize heures tous les jours", 1),
        ("le bureau de poste est situe en face de la mairie", 1),
        ("document depose ce matin en attente de traitement administratif", 1),
        # English positive / negative / neutral
        ("very good product fast delivery great quality", 2),
        ("amazing customer support really helpful and friendly staff", 2),
        ("loved this place delicious food and warm hospitality", 2),
        ("works smoothly and saves me a lot of time highly recommended", 2),
        ("outstanding performance clean interface and reliable service", 2),
        ("so happy with the results worth every penny", 2),
        ("terrible experience broken item waste of money", 0),
        ("worst service ever rude staff and endless delays", 0),
        ("completely useless crashes all the time very disappointed", 0),
        ("never buying from here again poor quality and overpriced", 0),
        ("scam alert took my money and stopped replying", 0),
        ("slow connection constant errors frustrating experience", 0),
        ("the package arrived on tuesday afternoon at three pm", 1),
        ("standard quality average price nothing special about it", 1),
        ("the meeting is scheduled for next monday morning", 1),
        ("available in three colors and two standard sizes", 1),
        ("please check the official website for updated office hours", 1),
        # MSA positive / negative / neutral
        ("خدمة ممتازة واحترافية عالية أنصح الجميع بالتعامل معهم", 2),
        ("تجربة رائعة جداً ومنتج ذو جودة عالية وسعر مناسب", 2),
        ("أشكركم جزيل الشكر على الاستقبال الحسن وسرعة الاستجابة", 2),
        ("تطبيق مفيد للغاية يسهل المعاملات اليومية للمواطن", 2),
        ("تقدم ملحوظ وجودة تستحق الإشادة والتقدير", 2),
        ("تجربة سيئة جداً وجودة رديئة لا أنصح بها إطلاقاً", 0),
        ("تأخر كبير وإهمال واضح في التعامل مع شكاوى الزبائن", 0),
        ("المنتج تالف تماماً ولا يطابق المواصفات المعلنة خسارة مال", 0),
        ("أسعار مبالغ فيها مقابل خدمة متدنية ومخيبة للآمال", 0),
        ("عطل متكرر وبطء شديد في الأداء يسبب الإحباط", 0),
        ("السلعة وصلت عادية السعر مقبول", 1),
        ("يفتح المكتب أبوابه من الأحد إلى الخميس ابتداء من الثامنة صباحاً", 1),
        ("الوثيقة المطلوبة هي شهادة الإقامة ونسخة بطاقة التعريف", 1),
        ("الموعد محدد يوم الثلاثاء القادم في مقر الإدارة الولائية", 1),
        ("يقع المعرض الدولي في قصر المعارض بالصنوبر البحري", 1),
        # Arabizi positive / negative / neutral
        ("service hayel w tawssil sari3 top bezzaf", 2),
        ("mashaallah khadma nqiya w nass mtrabyin ya3tikom sa7a", 2),
        ("produit chbab bezzaf w souma mliha baraka allah fikom", 2),
        ("3jebni bezzaf top qualité w rapide", 2),
        ("bravo l equipe khadma pro w fiable 100%", 2),
        ("produit khasser w cnx thabila catastrophique", 0),
        ("machi mlih ga3 khorda w ghalya bla fayda", 0),
        ("ma 3jebnich retard kbir w ma yrodoch 3la tel", 0),
        ("arnaque 3ini 3inek drahmi rahou batel 7chouma", 0),
        ("service zero w ghalya bezaf ma tchehich", 0),
        ("kraht men had lconnexion kol youm taqta3", 0),
        ("lcommande weslet normal souma moyenne", 1),
        ("kayan livraison l 69 wilayas w stop desk", 1),
        ("lbureau yeftah men 8h l 16h kol youm", 1),
        ("rani rayeh l la poste njbed lwarqa", 1),
        # Darja Arabic clear anchors
        ("المنتوج هايل والتوصيل سريع يعطيكم الصحة", 2),
        ("خدمة كارثية السلعة مكسرة وعيب كبير", 0),
    ]
    for s_txt, s_lbl in bilingual_seeds:
        add_sample(s_txt, s_lbl, 2.5, reject_foreign=False)

    feat_cfg = {"use_c5": False, "use_emo_groups": True, "strip_mentions": True, "use_arabizi_shadow": True}
    counts_by_lbl = Counter(l for _, l, _ in samples)
    vocab, vocab_idx, idf, doc_feats = build_chi2_vocab(samples, num_classes=3, max_vocab=28000, min_df=3, **feat_cfg)
    indptr, indices, data = vectorize_csr(doc_feats, vocab_idx, idf)
    labels_arr = np.array([l for _, l, _ in samples], dtype=np.int32)
    weights_arr = np.array([w for _, _, w in samples], dtype=np.float32)

    W, b = train_csr_adam(
        indptr, indices, data, labels_arr, weights_arr,
        num_vocab=len(vocab), num_classes=3, epochs=20, lr_max=0.040, l2=1.6e-5, batch_size=1024,
    )

    def eval_split(texts: Sequence[str], y_true: Sequence[int]) -> float:
        probs = predict_csr_probs(texts, vocab_idx, idf, W, b, **feat_cfg)
        preds = np.argmax(probs, axis=1)
        return float(np.mean(preds == np.array(y_true)))

    acc_ad = eval_split(ad_test["text"].astype(str).tolist(), [int(x) for x in ad_test["label"]])
    acc_dz = eval_split(dz_test["text"].astype(str).tolist(), [int(x) for x in dz_test["label"]])
    acc_sep = eval_split(sep_test["text"].astype(str).tolist(), [0 if int(x) == 0 else 2 for x in sep_test["label"]])

    eb = json.loads((DATA_DIR / "eval_benchmark.json").read_text(encoding="utf-8"))
    sent_eb = eb["sentiment"]
    eb_map = {"NEGATIVE": 0, "NEUTRAL": 1, "POSITIVE": 2}
    acc_eb = eval_split([x["text"] for x in sent_eb], [eb_map[x.get("label") or x.get("expected_label")] for x in sent_eb])

    bs_path = RAW_DIR / "qa_eval/khadidjaabderrahmane__darja-blindspot-eval/eval_dataset.csv"
    acc_bs = None
    if bs_path.exists():
        df_bs = pd.read_csv(bs_path)
        sub_bs = df_bs[df_bs["task"] == "sentiment"]
        bs_map = {"negative": 0, "neutral": 1, "positive": 2}
        acc_bs = eval_split(sub_bs["text"].astype(str).tolist(), [bs_map[str(x).lower()] for x in sub_bs["gold_label"]])

    exported_vocab = export_tfidf_model(
        DATA_DIR / "sentiment_model.json",
        version="4.2",
        classes=["NEGATIVE", "NEUTRAL", "POSITIVE"],
        vocab=vocab,
        idf=idf,
        W=W,
        b=b,
        min_abs_weight=0.032,
        extra_meta={"train_samples": len(samples)},
    )

    return {
        "train_samples": len(samples),
        "class_counts": dict(counts_by_lbl),
        "exported_vocab": exported_vocab,
        "ad_test_acc": round(acc_ad, 4),
        "dziribert_test_sent_acc": round(acc_dz, 4),
        "sentiment_test_acc": round(acc_sep, 4),
        "eval_benchmark_ml_acc": round(acc_eb, 4),
        "darja_blindspot_sent_acc": round(acc_bs, 4) if acc_bs is not None else None,
        "seconds": round(time.time() - t0, 2),
    }


# ==============================================================================
# 2. EMOTION CLASSIFIER TRAINER (Twifil 10-class + Darja/Arabizi Augmentation)
# ==============================================================================

EMOTION_CLASSES = [
    "NEUTRAL", "JOY", "SADNESS", "ANGER", "OPTIMISM",
    "LOVE", "DISGUST", "SURPRISE", "FEAR", "TRUST",
]


def train_emotion_model(heldout: Set[str]) -> Dict[str, Any]:
    t0 = time.time()
    em_tr = pd.read_csv(SCRATCH_DIR / "dziribert_train_emotion.csv").dropna(subset=["text", "label"])
    em_te = pd.read_csv(SCRATCH_DIR / "dziribert_test_emotion.csv").dropna(subset=["text", "label"])
    # Exclude ONLY emotion & benchmark test splits so valid emotion tweets overlapping unrelated tasks aren't lost
    em_held = {norm_hash_key(clean_social_text(str(t))) for t in em_te["text"] if str(t).strip()}
    eb = json.loads((DATA_DIR / "eval_benchmark.json").read_text(encoding="utf-8"))
    for row in eb.get("sentiment", []):
        if row.get("text"):
            em_held.add(norm_hash_key(row["text"]))

    clean_rows: List[Tuple[str, int]] = []
    for txt, lbl in zip(em_tr["text"], em_tr["label"]):
        s = clean_social_text(str(txt))
        li = int(lbl)
        if s and norm_hash_key(s) not in em_held and 0 <= li < 10:
            clean_rows.append((s, li))

    cnts = Counter(li for _, li in clean_rows)
    max_c = max(cnts.values())
    cls_weights = {c: min(8.0, (max_c / max(1, cnts[c])) ** 0.56) for c in range(10)}
    samples: List[Tuple[str, int, float]] = [(s, li, cls_weights[li]) for s, li in clean_rows]

    # Authentic Algerian Darja & Arabizi emotion anchors (strictly non-leaky; reinforces rare Plutchik classes)
    dz_emo_seeds = [
        # NEUTRAL (0) — balanced factual/informational anchors (shipping, weather, admin, transport, schedule)
        ("المكتب يفتح صباحاً على الساعة الثامنة ويغلق الرابعة مساءً", 0),
        ("الوثائق المطلوبة هي شهادة الميلاد وبطاقة الإقامة", 0),
        ("المباراة مبرمجة يوم الجمعة على ملعب خمسة جويلية", 0),
        ("تقع ولاية قسنطينة في الشرق الجزائري وتعرف بمدينة الجسور", 0),
        ("تنطلق الرحلة من مطار هواري بومدين في منتصف النهار", 0),
        ("أعلنت الوزارة عن رزنامة التسجيلات الجامعية للسنة الجديدة", 0),
        ("السعر المحدد في البطاقة هو ألف وخمسمائة دينار جزائري", 0),
        ("تم تسليم الملف الإداري لدى مصلحة الحالة المدنية بالبلدية", 0),
        ("تم استلام الشحنة في مركز التوزيع المركزي صباح اليوم", 0),
        ("يتوقف القطار في محطة البليدة على الساعة الثانية بعد الظهر", 0),
        ("تتوزع البلديات عبر تسع وستين ولاية وفق التقسيم الإداري", 0),
        ("يُشترط تقديم نسخة من السجل التجاري عند فتح الحساب البنكي", 0),
        ("تستغرق مدة التوصيل بين أربع وعشرين وثمان وأربعين ساعة", 0),
        ("تم إرسال الرسالة البريدية إلى المكتب الجهوي بالولاية", 0),
        ("يعقد الاجتماع الإداري يوم الاثنين القادم في القاعة الرئيسية", 0),
        ("الطلبية قيد التحضير وسيتم شحنها غداً صباحاً", 0),
        ("lbureau yeftah ghodwa 3la 8h", 0),
        ("la poste ferme a seize heures du dimanche au jeudi", 0),
        ("le colis est arrive au bureau de livraison ce matin", 0),
        ("the train departs from algiers station at nine am", 0),
        # JOY (1)
        ("مبروك النجاح فالباك فرحة كبيرة للعائلة كامل", 1),
        ("farhan bezzaf lyoum rahi hayla", 1),
        ("يعطيكم الصحة فرحتوني بزاف بهاد الخبر الزين", 1),
        ("ههههه قتلتني بالضحك هايلة هادي النكتة", 1),
        ("اليوم عيد وسعادة كبيرة الحمد لله ربحنا الماتش", 1),
        ("mebrouk 3likom farha kbira w jaw hayel", 1),
        # SADNESS (2)
        ("حزين بزاف قلبي واجعني الله يصبرنا على الفراق", 2),
        ("7zin bezzaf rani nebki 3la li rah", 2),
        ("والله غير تبكي خسارة كبيرة ربي يرحمو ويغفرلو", 2),
        ("galbi twaja3 za3ma khesara kbira", 2),
        ("غاضني الحال بزاف دموعي سالو كي سمعت الخبر", 2),
        ("ضاق خاطري والهم غلبني الله يفرج الهم", 2),
        # ANGER (3)
        ("زعفان بزاف كرهت من هاد الخدمة عيب عليكم", 3),
        ("z3fan bezzaf krahht menkom w men had lmachakil", 3),
        ("مقلق وغاضب واش هاد الحقرة وسرقة الناس", 3),
        ("wesh had l7agra 3ib 3likom ma ta7achmoch", 3),
        ("طلعولي الدم والسكر من الصباح وانا نستنى بلا فايدة", 3),
        ("والله ما نسكت على حقي هادي مهزلة وظلم كبير", 3),
        # OPTIMISM (4)
        ("ان شاء الله ربي يسهلنا ويوفق الجميع فالخير", 4),
        ("nchallah rabi ysahel w yfaraj 3lina", 4),
        ("دير النية ان شاء الله خير القدام والأيام الجاية أحسن", 4),
        ("dir niya nchallah khir w rabi yerzaqna", 4),
        ("متفائل بزاف بالمستقبل ربي يفتح علينا أبواب الرزق", 4),
        ("يا رب يسر أمورنا ووفق ولادنا فالامتحانات آمين", 4),
        # LOVE (5)
        ("نحبكم بزاف يا ناس الخير ربي يحفظكم ويخليكم", 5),
        ("n7ebkom bezzaf merci rabi ya7fadkom", 5),
        ("عجبني بزاف نموت على هاد الخدمة توب", 5),
        ("nabghik ya khouya ya3tik sa7a 3la kolchi", 5),
        ("الله يحفظلك ميمتك ويعطيها الصحة والعافية قلبي معاك", 5),
        ("نعشق بلادي الجزائر وتراثها الأصيل بكل فخر", 5),
        # DISGUST (6)
        ("عيب وعار مسخرة وتبهديلة لا تطاق إطلاقاً", 6),
        ("khorda w zbel tfou 3la had lmostawa", 6),
        ("تفو مقرفين بزاف بلا حيا ولا تربية", 6),
        ("m9erfin bezzaf bla 7ya w fdi7a", 6),
        ("يعيف بزاف قرف وكارثة حاشاكم والوسخ في كل بلاصة", 6),
        ("beurk m9aref w fdi7a kbira ma yatqbelch", 6),
        ("تافهين وعفن مقزز ما يليقش حتى نسمعوه", 6),
        ("رائحة كريهة ومكان متسخ يعيف النفس", 6),
        # SURPRISE (7)
        ("والله صح مانيش مصدق يا لطيف واش صرا اليوم", 7),
        ("wallah ghir ghriba ma amantch 3iniya", 7),
        ("سبحان الله ما توقعتهاش كامل فاجأتوني بالنتيجة", 7),
        ("waaaw chhal ghriba hadi kifach srat", 7),
        ("يا جدك معقول هاد الشي صدمة كبيرة ومفاجأة", 7),
        ("choque wallah kifach srat hadi la surprise", 7),
        ("تدهشت بزاف من السرعة والتطور غير متوقع", 7),
        ("من نيتك صح هاد الخبر والله ما كنت عارف", 7),
        # FEAR (8)
        ("خايف بزاف ربي يسترنا من اللي جاي ويحفظنا", 8),
        ("khayef bezzaf rabi yostor men had lkhatar", 8),
        ("مرعوب وقلقان بزاف على الوضعية ربي يلطف", 8),
        ("rani mkhlo3 w khayef men zenzla w rih", 8),
        ("خلعتني بزاف قلبي طاح من الخوف والرعب", 8),
        ("khla3tni rani mpaniki bezzaf rabi yahfedna", 8),
        ("تخوف هاد الطريق فالليل والضباب خطر كبير", 8),
        ("راني متخوف بزاف من النتيجة والامتحان غدوة", 8),
        ("يا ربي سترك وحفظك الموقف راهو يخوّف صح", 8),
        ("خوف شديد وهلع وسط السكان الله يحمي الجميع", 8),
        # TRUST (9)
        ("راني واثق فيكم عندكم المصداقية والاحترافية الكاملة", 9),
        ("rani dayr fiha ti9a bezzaf nass serieu", 9),
        ("ثقة عمياء في الخدمة تاعكم ناس ثقة وأمانة", 9),
        ("nass thi9a w amana madmonin 100%", 9),
        ("مضمون وموثوق مية بالمية نعتمد عليكم دائما", 9),
        ("fiable 100% daymen m3akom thi9a kamla", 9),
        ("أثق تماماً في كلامكم والتزامكم بالمواعيد", 9),
        ("إنسان صادق وأمين نتعامل معاه بعينيا مغمضين", 9),
        ("بكل ثقة واطمئنان نوصي الجميع بهاد المؤسسة", 9),
        ("مصداقية عالية وشغل نظيف يستحق الثقة", 9),
    ]
    for txt, lbl in dz_emo_seeds:
        if norm_hash_key(txt) not in heldout and norm_hash_key(txt) not in em_held:
            samples.append((txt, lbl, 2.4 if lbl == 0 else 2.2))

    emo_feat_cfg = {"use_c5": True, "use_emo_groups": True, "strip_mentions": True, "use_arabizi_shadow": True}
    # Tune post-hoc logit prior adjustment strictly on 5-fold CV training samples
    emp_cnts = np.array([max(1, cnts.get(c, 1)) for c in range(10)], dtype=np.float32)
    log_priors = np.log(emp_cnts / emp_cnts.sum())

    rng_cv = np.random.default_rng(42)
    perm_cv = rng_cv.permutation(len(samples))
    folds_cv = np.array_split(perm_cv, 5)
    oof_logits = np.zeros((len(samples), 10), dtype=np.float32)
    oof_y = np.array([l for _, l, _ in samples], dtype=np.int32)
    for fi in range(5):
        val_idx = folds_cv[fi]
        val_set = set(val_idx.tolist())
        tr_fold = [samples[j] for j in range(len(samples)) if j not in val_set]
        v_f, vi_f, idf_f, df_f = build_chi2_vocab(
            tr_fold, num_classes=10, max_vocab=12500, min_df=2, **emo_feat_cfg,
        )
        ip_f, ix_f, da_f = vectorize_csr(df_f, vi_f, idf_f)
        W_f, b_f = train_csr_adam(
            ip_f, ix_f, da_f,
            np.array([l for _, l, _ in tr_fold], dtype=np.int32),
            np.array([w for _, _, w in tr_fold], dtype=np.float32),
            num_vocab=len(v_f), num_classes=10, epochs=28, lr_max=0.045, l2=6.0e-6, batch_size=128,
        )
        val_texts = [samples[j][0] for j in val_idx]
        p_f = predict_csr_probs(val_texts, vi_f, idf_f, W_f, b_f, **emo_feat_cfg)
        oof_logits[val_idx] = np.log(np.clip(p_f, 1e-7, 1.0))

    def _macro_f1_np(yt: np.ndarray, yp: np.ndarray) -> float:
        vals = []
        for c in range(10):
            tp = int(np.sum((yt == c) & (yp == c)))
            fp = int(np.sum((yt != c) & (yp == c)))
            fn = int(np.sum((yt == c) & (yp != c)))
            denom = 2 * tp + fp + fn
            vals.append((2.0 * tp / denom) if denom > 0 else 0.0)
        return float(np.mean(vals))

    # 2-pass per-class coordinate ascent bias calibration strictly on 5-fold OOF logits
    base_acc_cv = float(np.mean(np.argmax(oof_logits, axis=1) == oof_y))
    delta = np.zeros(10, dtype=np.float32)
    cur_preds = np.argmax(oof_logits, axis=1)
    best_obj = 0.30 * base_acc_cv + 0.70 * _macro_f1_np(oof_y, cur_preds)
    for _pass in range(2):
        for c in range(10):
            best_dc = float(delta[c])
            for cand in np.linspace(-0.5, 1.1, 17):
                trial = delta.copy()
                trial[c] = float(cand)
                adj_preds = np.argmax(oof_logits + trial[None, :], axis=1)
                acc_cv = float(np.mean(adj_preds == oof_y))
                if acc_cv < base_acc_cv - 0.035:
                    continue
                obj = 0.30 * acc_cv + 0.70 * _macro_f1_np(oof_y, adj_preds)
                if obj > best_obj + 1e-5:
                    best_obj = obj
                    best_dc = float(cand)
            delta[c] = best_dc
    best_tau = 0.0

    vocab, vocab_idx, idf, doc_feats = build_chi2_vocab(
        samples, num_classes=10, max_vocab=12500, min_df=2, **emo_feat_cfg,
    )
    indptr, indices, data = vectorize_csr(doc_feats, vocab_idx, idf)
    labels_arr = np.array([l for _, l, _ in samples], dtype=np.int32)
    weights_arr = np.array([w for _, _, w in samples], dtype=np.float32)

    W, b = train_csr_adam(
        indptr, indices, data, labels_arr, weights_arr,
        num_vocab=len(vocab), num_classes=10, epochs=30, lr_max=0.045, l2=6.0e-6, batch_size=128,
    )
    b = (b + delta).astype(np.float32)

    test_texts = [clean_social_text(str(t)) for t in em_te["text"]]
    test_y = np.array([int(x) for x in em_te["label"]], dtype=np.int32)
    probs = predict_csr_probs(test_texts, vocab_idx, idf, W, b, **emo_feat_cfg)
    preds = np.argmax(probs, axis=1)
    acc = float(np.mean(preds == test_y))
    macro_f1 = _macro_f1_np(test_y, preds)

    exported_vocab = export_tfidf_model(
        DATA_DIR / "emotion_model.json",
        version="2.0",
        classes=EMOTION_CLASSES,
        vocab=vocab,
        idf=idf,
        W=W,
        b=b,
        min_abs_weight=0.032,
        extra_meta={"train_samples": len(samples), "use_c5": True, "use_emo_groups": True, "strip_mentions": True, "use_arabizi_shadow": True},
    )
    return {
        "train_samples": len(samples),
        "exported_vocab": exported_vocab,
        "best_tau": round(best_tau, 4),
        "dziribert_test_emotion_acc": round(acc, 4),
        "dziribert_test_emotion_macro_f1": round(macro_f1, 4),
        "seconds": round(time.time() - t0, 2),
    }


# ==============================================================================
# 3. HYBRID INTENT CLASSIFIER TRAINER (7 Commerce & Chat Intents)
# ==============================================================================

INTENT_CLASSES = [
    "ORDER", "PRICE_INQUIRY", "AVAILABILITY_INQUIRY", "DELIVERY_INQUIRY",
    "COMPLAINT", "GREETING", "UNKNOWN",
]


def train_intent_model(heldout: Set[str]) -> Dict[str, Any]:
    t0 = time.time()
    raw_pairs: List[Tuple[str, int, float]] = []

    # High-precision weak supervision over real Algerian chat + Darja QA corpora (excluding all heldout hashes!)
    patterns = [
        (0, re.compile(r"(?:نكوموندي|نطلب|راني حاب نشري|ابعثلي حبة|أرسلي|احجزلي|كونفيرميلي|أعطيني زوج|ncommandi|nchri|je veux commander|bghit nchri|ab3atli)", re.I)),
        (1, re.compile(r"(?:شحال|بشحال|السومة|سومتو|قداش|(?<![\u0600-\u06FF])(?:البري|بري\s+تاع|بري)(?![\u0600-\u06FF])|اسكو كاين ريدوكسيون|تخفيض|chhal|bchhal|bch7al|ch7al|souma|combien|le prix|9dach)", re.I)),
        (2, re.compile(r"(?:كاش|كاين|متوفر|مازال كاين|باقي|لا طاي|كولور|موجود|kach|kayen|kayan|mazal|dispo|disponible|en stock)", re.I)),
        (3, re.compile(r"(?:توصيل|توصلو|ليفريزون|الولاية|لباب الدار|ستوب ديسك|ياليدين|زد ار|متى توصل|وقتاش يوصل|livraison|tawsil|tawssil|livrer|yalidine|zr express|stop desk)", re.I)),
        (4, re.compile(r"(?:خاسر|مكسر|خردة|عيب|سرقة|حشيتوهالي|سراقين|نرجع دراهمي|ما رديتوش|مشي مشحونة|مشكلة|ديكلارا|شكوى|khasser|mkasser|khreban|ser9a|reclamation|rembourser|arnaque|drahmi|retard)", re.I)),
        (5, re.compile(r"^(?:السلام عليكم|سلام خويا|صباح الخير|مساء الخير|اهلا|مرحبا|واش راكم|لاباس|أزول|salam|slm|wach|wesh|bonjour|bonsoir|azul|labas|sahit|يعطيك الصحة|شكرا|merci)\b", re.I)),
    ]

    chat_p = RAW_DIR / "conversations/asce3__algerian-chat-messages/algerian-chat-messages.jsonl"
    per_cls_cap = {c: 0 for c in range(7)}
    if chat_p.exists():
        with open(chat_p, encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                txt = clean_social_text(json.loads(line).get("text", ""))
                if len(txt) < 8 or len(txt) > 220 or norm_hash_key(txt) in heldout:
                    continue
                for cid, rx in patterns:
                    if per_cls_cap[cid] < 600 and rx.search(txt):
                        # Avoid greeting matched simultaneously with price/order/complaint
                        if cid == 5 and any(patterns[k][1].search(txt) for k in range(5)):
                            continue
                        raw_pairs.append((txt, cid, 1.0))
                        per_cls_cap[cid] += 1
                        break
                else:
                    if per_cls_cap[6] < 700 and re.search(r"[\u0600-\u06FF]", txt) and len(txt.split()) >= 4:
                        raw_pairs.append((txt, 6, 0.8))
                        per_cls_cap[6] += 1
                if all(v >= 600 for v in per_cls_cap.values()):
                    break

    # Use authentic Algerian forum posts instead of machine-translated Wikipedia QA
    forum_pq = RAW_DIR / "forums/DarjaCore__algerian-darja-forum-posts/data/train-00000-of-00005.parquet"
    if forum_pq.exists() and (per_cls_cap[0] < 450 or per_cls_cap[3] < 450):
        df_f = pd.read_parquet(forum_pq, columns=["messages"])
        for msgs in df_f["messages"]:
            if not isinstance(msgs, (list, np.ndarray)):
                continue
            for m in msgs:
                if not isinstance(m, dict):
                    continue
                txt = clean_social_text(str(m.get("content", "")))
                if len(txt) < 10 or len(txt) > 200 or norm_hash_key(txt) in heldout:
                    continue
                for cid in (0, 1, 2, 3, 4):
                    if per_cls_cap[cid] < 600 and patterns[cid][1].search(txt):
                        raw_pairs.append((txt, cid, 1.1))
                        per_cls_cap[cid] += 1
                        break
            if all(per_cls_cap[k] >= 550 for k in (0, 1, 2, 3, 4)):
                break

    dz_rev = RAW_DIR / "sentiment/dz_algerian_reviews.csv"
    if dz_rev.exists():
        for c_raw in pd.read_csv(dz_rev)["comment"].dropna().astype(str):
            txt = clean_social_text(c_raw)
            if len(txt) < 8 or len(txt) > 200 or norm_hash_key(txt) in heldout:
                continue
            for cid in (0, 1, 2, 3, 4):
                if per_cls_cap[cid] < 600 and patterns[cid][1].search(txt):
                    raw_pairs.append((txt, cid, 1.4))
                    per_cls_cap[cid] += 1
                    break

    # Balanced multi-register commerce paraphrases across Arabic, Arabizi, & French (disjoint from heldout)
    curated_intents = [
        ("حاب نكوموندي هاد الحذاء طاي 42 لبليدة", 0), ("n7eb ncommandi wehda men had lmontre", 0),
        ("ابعثلي زوج حبات لوهران الدفع عند الاستلام", 0), ("sajel li had lcommande svp Alger", 0),
        ("راني مكونفيرمي الطلبية رقم الهاتف 0550112233", 0), ("nchri had lpantalon blanc taille L", 0),
        ("احجزلي وحدة في اللون الكحل لولاية قسنطينة", 0), ("7ab nchri 2 hbat taille M livraison stop desk", 0),
        ("ابعثوهالي لباب الدار الاسم كريم سطيف", 0), ("je veux commander cet article a domicile Oran", 0),
        ("نطلب زوج قفاطين لبجاية والدفع كاش", 0), ("livrili wahda l blida stp 0661223344", 0),
        ("شحال السومة تاع الساك خويا", 1), ("bch7al had lproduit ta3ich", 1),
        ("اسكو كاين تخفيض ولا السومة فيكس", 1), ("le prix mellekher chhal yeddi", 1),
        ("قداش يطلع التوتال بالدولار ولا الدينار", 1), ("chhal dir lveste hadik bezaf ghalya", 1),
        ("واش مازال كاين طاي 40 في الأسود", 2), ("eske kayen men had lmodele en stock", 2),
        ("متوفر عندكم فالمحل ولا كمل", 2), ("mazal kayen la couleur beige ou lala", 2),
        ("اسكو تقدرو توصلو لبرج بوعريريج", 3), ("livrison l constantine chhal تدير", 3),
        ("وقتاش تلحقني الكوموند ستوب ديسك ياليدين", 3), ("est ce que vous livrez par zr express a domicile", 3),
        ("التوصيل لتلمسان شحال يدوم ساعات", 3), ("frais de livraison pour ouargla bch7al", 3),
        ("كاين توصيل للمنزل في عنابة عن طريق مايسترو", 3), ("waqtach ywsal lcolis l tizi ouzou", 3),
        ("السلعة جاتني مكسرة وبلا علبة نرجع دراهمي", 4), ("lproduit ja khasser ma yekhdemch", 4),
        ("عندي خمس ايام نستنى وما وصلني والو", 4), ("3lach ma radditoch 3liya 3la lretour", 4),
        ("السلام عليكم خويا واش راكم صحا فطوركم", 5), ("salam khouya cv labas ya3tikom sa7a", 5),
        ("صباح الخير ميرسي على الرد السريع", 5), ("bonjour equipe baraka allah fikom", 5),
        ("الطقس اليوم بارد بزاف في سطيف", 6), ("rani rayeh lel jami3a nchallah", 6),
    ]
    for txt, cid in curated_intents:
        if norm_hash_key(txt) not in heldout:
            raw_pairs.append((txt, cid, 3.5))

    # 5-fold CV estimate before final full-train export
    rng = np.random.default_rng(42)
    idx_perm = rng.permutation(len(raw_pairs))
    folds = np.array_split(idx_perm, 5)
    cv_accs: List[float] = []
    for f_i in range(5):
        val_set = set(folds[f_i].tolist())
        tr_s = [raw_pairs[j] for j in range(len(raw_pairs)) if j not in val_set]
        va_s = [raw_pairs[j] for j in range(len(raw_pairs)) if j in val_set]
        v_f, vi_f, idf_f, df_f = build_chi2_vocab(tr_s, num_classes=7, max_vocab=8000, min_df=2, use_c5=True)
        ip, ix, da = vectorize_csr(df_f, vi_f, idf_f)
        W_f, b_f = train_csr_adam(
            ip, ix, da,
            np.array([l for _, l, _ in tr_s], dtype=np.int32),
            np.array([w for _, _, w in tr_s], dtype=np.float32),
            len(v_f), 7, epochs=20, lr_max=0.05, l2=1.2e-5, batch_size=256,
        )
        probs_f = predict_csr_probs([t for t, _, _ in va_s], vi_f, idf_f, W_f, b_f, use_c5=True)
        cv_accs.append(float(np.mean(np.argmax(probs_f, axis=1) == np.array([l for _, l, _ in va_s]))))

    vocab, vocab_idx, idf, doc_feats = build_chi2_vocab(raw_pairs, num_classes=7, max_vocab=8000, min_df=2, use_c5=True)
    indptr, indices, data = vectorize_csr(doc_feats, vocab_idx, idf)
    W, b = train_csr_adam(
        indptr, indices, data,
        np.array([l for _, l, _ in raw_pairs], dtype=np.int32),
        np.array([w for _, _, w in raw_pairs], dtype=np.float32),
        len(vocab), 7, epochs=22, lr_max=0.05, l2=1.2e-5, batch_size=256,
    )
    exported_vocab = export_tfidf_model(
        DATA_DIR / "intent_model.json",
        version="1.0",
        classes=INTENT_CLASSES,
        vocab=vocab,
        idf=idf,
        W=W,
        b=b,
        min_abs_weight=0.03,
        extra_meta={"train_samples": len(raw_pairs), "use_c5": True},
    )
    return {
        "train_samples": len(raw_pairs),
        "class_counts": dict(per_cls_cap),
        "exported_vocab": exported_vocab,
        "cv5_acc": round(float(np.mean(cv_accs)), 4),
        "seconds": round(time.time() - t0, 2),
    }


def main() -> None:
    heldout = collect_heldout_hashes()
    print(f"[INFO] Held-out excluded hashes: {len(heldout)}")
    s_res = train_sentiment_model(heldout)
    print("[SENTIMENT v4]", json.dumps(s_res, ensure_ascii=False))
    e_res = train_emotion_model(heldout)
    print("[EMOTION v1]", json.dumps(e_res, ensure_ascii=False))
    i_res = train_intent_model(heldout)
    print("[INTENT v1]", json.dumps(i_res, ensure_ascii=False))


if __name__ == "__main__":
    main()
