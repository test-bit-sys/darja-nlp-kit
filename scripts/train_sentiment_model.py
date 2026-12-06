import json
import math
import re
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(r"c:\Users\safou\Desktop\darja-nlp-kit")
SCRATCH = ROOT / "scratch_corpus"

RE_URL = re.compile(r"https?://\S+|@\w+")
RE_TASH = re.compile(r"[\u064B-\u065F\u0670\u0640]")
RE_ALEF = re.compile(r"[أإآ]")
RE_ELONG = re.compile(r"(.)\1{2,}")
RE_TOK = re.compile(r"[a-zA-Z0-9\u0621-\u064A\u0671-\u06D3]+|[\U0001F300-\U0001FAFF\u2600-\u27BF]")
RE_HAS_LETTER = re.compile(r"[a-zA-Z\u0621-\u064A\u0671-\u06D3]")

NEG_MARKERS = {"ماشي", "مشي", "مو", "لا", "ماكاش", "مكاش", "machi", "mechi", "makach", "pas", "non", "jamais", "sans"}


def extract_features(text: str) -> Counter:
    t = RE_URL.sub(" ", str(text).lower())
    t = RE_TASH.sub("", t)
    t = RE_ALEF.sub("ا", t).replace("ة", "ه").replace("ى", "ي")
    t = RE_ELONG.sub(r"\1\1", t)
    toks = RE_TOK.findall(t)
    feats = Counter()
    for i, tok in enumerate(toks):
        feats[tok] += 1.0
        if i > 0 and toks[i - 1] in NEG_MARKERS:
            feats[f"neg:{tok}"] += 1.0
        if i > 1 and toks[i - 2] in NEG_MARKERS:
            feats[f"neg:{tok}"] += 0.6
        if tok.startswith("ما") and (tok.endswith("ش") or tok.endswith("تش")) and len(tok) >= 5:
            feats[f"neg:{tok[2:-1]}"] += 1.0
        if tok.startswith("ma") and tok.endswith("ch") and len(tok) >= 5:
            feats[f"neg:{tok[2:-2]}"] += 1.0

    for i in range(len(toks) - 1):
        feats[f"{toks[i]}_{toks[i+1]}"] += 1.0

    for w in toks:
        if not RE_HAS_LETTER.search(w):
            continue
        lw = len(w)
        if lw >= 3:
            padded = f"<{w}>"
            for j in range(len(padded) - 2):
                feats[f"c3:{padded[j:j+3]}"] += 0.7
            if lw >= 4:
                for j in range(len(padded) - 3):
                    feats[f"c4:{padded[j:j+4]}"] += 0.7
    return feats


def load_splits():
    ad_df = pd.read_csv(SCRATCH / "ad_arabic_50k.csv").dropna().sample(frac=1.0, random_state=42).reset_index(drop=True)
    ad_test = ad_df.iloc[:2000]
    ad_train = ad_df.iloc[2000:]

    dz_train = pd.read_csv(SCRATCH / "dziribert_train_sent.csv").dropna(subset=["text", "label"])
    dz_test = pd.read_csv(SCRATCH / "dziribert_test_sent.csv").dropna(subset=["text", "label"])

    sep_train = pd.read_csv(SCRATCH / "sentiment_train.csv").dropna()
    sep_dev = pd.read_csv(SCRATCH / "sentiment_dev.csv").dropna()
    sep_test = pd.read_csv(SCRATCH / "sentiment_test.csv").dropna()

    held_texts = set(ad_test["text"].astype(str)) | set(dz_test["text"].astype(str)) | set(sep_test["text"].astype(str))

    train = []
    for t, l in zip(ad_train["text"], ad_train["label"]):
        if str(t) not in held_texts and int(l) in (0, 1, 2):
            train.append((str(t), int(l), 1.0))
    for t, l in zip(dz_train["text"], dz_train["label"]):
        if str(t) not in held_texts and int(l) in (0, 1, 2):
            train.append((str(t), int(l), 2.0))
    for t, l in zip(sep_train["text"], sep_train["label"]):
        if str(t) not in held_texts:
            train.append((str(t), 0 if int(l) == 0 else 2, 2.5))
    for t, l in zip(sep_dev["text"], sep_dev["label"]):
        if str(t) not in held_texts:
            train.append((str(t), 0 if int(l) == 0 else 2, 2.5))

    return train, ad_test, dz_test, sep_test


def build_vocab(train, max_vocab=16000, min_df=4):
    df = Counter()
    cls_cnt = {0: Counter(), 1: Counter(), 2: Counter()}
    cls_tot = Counter()
    doc_feats = []
    for txt, lbl, wt in train:
        fs = extract_features(txt)
        doc_feats.append(fs)
        cls_tot[lbl] += wt
        for f in fs:
            df[f] += 1
            cls_cnt[lbl][f] += wt

    N_docs = len(train)
    N_wt = sum(cls_tot.values())
    scored = []
    for f, d in df.items():
        if d < min_df or (len(f) <= 1 and ord(f) < 128):
            continue
        tot = cls_cnt[0][f] + cls_cnt[1][f] + cls_cnt[2][f]
        chi = sum(
            ((cls_cnt[c][f] - tot * (cls_tot[c] / N_wt)) ** 2) / (tot * (cls_tot[c] / N_wt) + 1e-6)
            for c in (0, 1, 2)
        )
        scored.append((chi, f))
    scored.sort(reverse=True)
    vocab = [f for _, f in scored[:max_vocab]]
    vocab_idx = {f: i for i, f in enumerate(vocab)}
    idf = np.array([math.log((1.0 + N_docs) / (1.0 + df[f])) + 1.0 for f in vocab], dtype=np.float32)
    return vocab, vocab_idx, idf, doc_feats


def vectorize_from_feats(doc_feats, vocab_idx, idf):
    indptr = [0]
    indices = []
    data = []
    for fs in doc_feats:
        idxs = []
        vals = []
        norm_sq = 0.0
        for f, cnt in fs.items():
            vi = vocab_idx.get(f)
            if vi is not None:
                v = (1.0 + math.log(cnt)) * float(idf[vi])
                idxs.append(vi)
                vals.append(v)
                norm_sq += v * v
        if norm_sq > 0:
            inv = 1.0 / math.sqrt(norm_sq)
            for vi, v in zip(idxs, vals):
                indices.append(vi)
                data.append(v * inv)
        indptr.append(len(indices))
    return (
        np.array(indptr, dtype=np.int32),
        np.array(indices, dtype=np.int32),
        np.array(data, dtype=np.float32),
    )


def train_adam(indptr, indices, data, labels, weights, V, epochs=16, lr_max=0.04, l2=1.2e-5, batch_size=1024):
    W = np.zeros((V, 3), dtype=np.float32)
    b = np.zeros(3, dtype=np.float32)
    mW = np.zeros_like(W)
    vW = np.zeros_like(W)
    mb = np.zeros_like(b)
    vb = np.zeros_like(b)
    beta1, beta2, eps = 0.9, 0.999, 1e-8
    step = 0
    rng = np.random.default_rng(42)
    n = len(labels)
    total_steps = epochs * ((n + batch_size - 1) // batch_size)

    for ep in range(epochs):
        perm = rng.permutation(n)
        for s in range(0, n, batch_size):
            batch = perm[s:s + batch_size]
            bs = len(batch)
            step += 1
            lr = lr_max * (0.2 + 0.8 * 0.5 * (1.0 + math.cos(math.pi * step / total_steps)))

            b_rows = []
            b_cols = []
            b_vals = []
            for k, di in enumerate(batch):
                st, en = indptr[di], indptr[di + 1]
                if en > st:
                    b_rows.extend([k] * (en - st))
                    b_cols.extend(indices[st:en].tolist())
                    b_vals.extend(data[st:en].tolist())

            b_rows_arr = np.array(b_rows, dtype=np.int32)
            b_cols_arr = np.array(b_cols, dtype=np.int32)
            b_vals_arr = np.array(b_vals, dtype=np.float32)

            logits = np.tile(b, (bs, 1))
            if b_rows_arr.size:
                np.add.at(logits, b_rows_arr, b_vals_arr[:, None] * W[b_cols_arr])

            logits -= logits.max(axis=1, keepdims=True)
            exps = np.exp(logits)
            probs = exps / exps.sum(axis=1, keepdims=True)

            g_logits = probs
            g_logits[np.arange(bs), labels[batch]] -= 1.0
            g_logits *= weights[batch, None]
            g_logits /= weights[batch].sum()

            gb = g_logits.sum(axis=0)
            mb = beta1 * mb + (1 - beta1) * gb
            vb = beta2 * vb + (1 - beta2) * (gb * gb)
            b -= lr * (mb / (1 - beta1 ** step)) / (np.sqrt(vb / (1 - beta2 ** step)) + eps)

            if b_cols_arr.size:
                u_cols, inv_cols = np.unique(b_cols_arr, return_inverse=True)
                g_sub = np.zeros((len(u_cols), 3), dtype=np.float32)
                np.add.at(g_sub, inv_cols, b_vals_arr[:, None] * g_logits[b_rows_arr])
                g_sub += 2.0 * l2 * W[u_cols]

                mW[u_cols] = beta1 * mW[u_cols] + (1 - beta1) * g_sub
                vW[u_cols] = beta2 * vW[u_cols] + (1 - beta2) * (g_sub * g_sub)
                m_hat = mW[u_cols] / (1 - beta1 ** step)
                v_hat = vW[u_cols] / (1 - beta2 ** step)
                W[u_cols] -= lr * m_hat / (np.sqrt(v_hat) + eps)

    return b, W


def eval_split(texts, gold, vocab_idx, idf, b, W):
    feats = [extract_features(t) for t in texts]
    ip, ic, dt = vectorize_from_feats(feats, vocab_idx, idf)
    ok = 0
    for i, g in enumerate(gold):
        st, en = ip[i], ip[i + 1]
        s = b.copy()
        if en > st:
            s += (dt[st:en, None] * W[ic[st:en]]).sum(axis=0)
        pred = int(np.argmax(s))
        if pred == int(g):
            ok += 1
    return ok, len(gold), ok / len(gold)


if __name__ == "__main__":
    t0 = time.perf_counter()
    train, ad_test, dz_test, sep_test = load_splits()
    vocab, vocab_idx, idf, doc_feats = build_vocab(train, max_vocab=16000, min_df=4)
    ip, ic, dt = vectorize_from_feats(doc_feats, vocab_idx, idf)
    labels = np.array([x[1] for x in train], dtype=np.int32)
    weights = np.array([x[2] for x in train], dtype=np.float32)
    b, W = train_adam(ip, ic, dt, labels, weights, len(vocab), epochs=16, lr_max=0.04, l2=1.2e-5, batch_size=1024)
    print(f"Trained V={len(vocab)} in {time.perf_counter()-t0:.2f}s")

    ad_ok, ad_tot, ad_acc = eval_split(ad_test["text"], ad_test["label"], vocab_idx, idf, b, W)
    dz_ok, dz_tot, dz_acc = eval_split(dz_test["text"], dz_test["label"], vocab_idx, idf, b, W)
    sp_ok, sp_tot, sp_acc = eval_split(sep_test["text"], [0 if int(x) == 0 else 2 for x in sep_test["label"]], vocab_idx, idf, b, W)
    print(f"  Held-out ADArabic-2K      : {ad_ok}/{ad_tot} ({ad_acc:.2%})")
    print(f"  Held-out DziriBERT-2.3K   : {dz_ok}/{dz_tot} ({dz_acc:.2%})")
    print(f"  Held-out Algerian_sent-92 : {sp_ok}/{sp_tot} ({sp_acc:.2%})")

    bench = json.load(open(ROOT / "data" / "eval_benchmark.json", encoding="utf-8"))["sentiment"]
    lbl_map = {"NEGATIVE": 0, "NEUTRAL": 1, "POSITIVE": 2}
    ok, tot, acc = eval_split([x["text"] for x in bench], [lbl_map[x["label"]] for x in bench], vocab_idx, idf, b, W)
    print(f"  eval_benchmark (600)      : {ok}/{tot} ({acc:.2%})")

    weights_json = {
        f: [round(float(W[i, 0]), 3), round(float(W[i, 1]), 3), round(float(W[i, 2]), 3), round(float(idf[i]), 3)]
        for i, f in enumerate(vocab)
    }
    model_obj = {
        "version": "3.0.0",
        "algorithm": "tfidf_logreg",
        "labels": ["NEGATIVE", "NEUTRAL", "POSITIVE"],
        "vocab_size": len(weights_json),
        "training_samples": {
            "total_documents": len(train),
            "heldout_strictly_excluded": True,
        },
        "heldout_eval": {
            "ad_arabic_2k_acc": round(ad_acc, 4),
            "dziribert_test_acc": round(dz_acc, 4),
            "algerian_sentiment_test_acc": round(sp_acc, 4),
        },
        "priors": [round(float(x), 4) for x in b.tolist()],
        "weights": weights_json,
    }
    out_model = ROOT / "data" / "sentiment_model.json"
    out_model.write_text(json.dumps(model_obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"  Saved {out_model} ({out_model.stat().st_size / 1024:.1f} KB)")
