"""Zero-dependency trainable Naive Bayes n-gram text classifier for Algerian Darja."""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

from .normalizer import normalize


_RE_TOK = re.compile(r"[a-zA-Z0-9\u0621-\u064A\u0671-\u06D3]+|[\U0001F300-\U0001FAFF\u2600-\u27BF]+")
_RE_ALPHA = re.compile(r"^[a-zA-Z\u0621-\u064A\u0671-\u06D3]+$")


@dataclass
class ClassificationPrediction:
    label: str
    confidence: float
    probabilities: Dict[str, float] = field(default_factory=dict)


@dataclass
class EvaluationResult:
    accuracy: float
    macro_f1: float
    total: int
    correct: int
    per_class: Dict[str, Dict[str, float]] = field(default_factory=dict)
    confusion_matrix: Dict[str, Dict[str, int]] = field(default_factory=dict)


class DarjaClassifier:
    """Zero-dependency, Darja-aware Multinomial Naive Bayes classifier.

    Supports unigrams, bigrams, 3-char subwords, optional TF-IDF weighting,
    K-fold cross-validation, top-feature inspection, and JSON round-trip parity
    between Python and TypeScript/Node.js.
    """

    def __init__(
        self,
        alpha: float = 1.0,
        use_bigrams: bool = True,
        use_subwords: bool = True,
        use_tfidf: bool = False,
    ) -> None:
        self.alpha = float(alpha)
        self.use_bigrams = bool(use_bigrams)
        self.use_subwords = bool(use_subwords)
        self.use_tfidf = bool(use_tfidf)
        self.class_counts: Dict[str, int] = {}
        self.token_counts: Dict[str, Dict[str, int]] = {}
        self.class_totals: Dict[str, int] = {}
        self.vocab: set[str] = set()
        self.doc_freq: Dict[str, int] = {}

    def _extract_features(self, text: str) -> List[str]:
        if not text:
            return []
        normed = normalize(text.lower())
        toks = _RE_TOK.findall(normed)
        feats: List[str] = list(toks)
        if self.use_bigrams and len(toks) > 1:
            for i in range(len(toks) - 1):
                feats.append(f"{toks[i]}_{toks[i + 1]}")
        if self.use_subwords:
            for w in toks:
                if len(w) >= 5 and _RE_ALPHA.match(w):
                    feats.append(f"p3:{w[:3]}")
                    feats.append(f"s3:{w[-3:]}")
        return feats

    def fit(self, texts: Sequence[str], labels: Sequence[str]) -> "DarjaClassifier":
        """Train classifier from scratch on texts and labels."""
        if len(texts) != len(labels):
            raise ValueError("texts and labels must have the same length")
        self.class_counts = {}
        self.token_counts = {}
        self.class_totals = {}
        self.vocab = set()
        self.doc_freq = {}
        return self.partial_fit(texts, labels)

    def partial_fit(self, texts: Sequence[str], labels: Sequence[str]) -> "DarjaClassifier":
        """Incrementally update classifier with additional training samples."""
        if len(texts) != len(labels):
            raise ValueError("texts and labels must have the same length")
        for text, label in zip(texts, labels):
            lbl = str(label)
            if lbl not in self.class_counts:
                self.class_counts[lbl] = 0
                self.token_counts[lbl] = {}
                self.class_totals[lbl] = 0
            self.class_counts[lbl] += 1
            feats = self._extract_features(text)
            c_map = self.token_counts[lbl]
            for uf in set(feats):
                self.doc_freq[uf] = self.doc_freq.get(uf, 0) + 1
            for f in feats:
                c_map[f] = c_map.get(f, 0) + 1
                self.class_totals[lbl] += 1
                self.vocab.add(f)
        return self

    def _idf(self, feat: str, total_docs: int) -> float:
        if not self.use_tfidf:
            return 1.0
        df = self.doc_freq.get(feat, 0)
        return math.log((1.0 + total_docs) / (1.0 + df)) + 1.0

    def predict(self, text: str) -> ClassificationPrediction:
        """Predict label and calibrated class probabilities for a Darja text."""
        if not self.class_counts:
            raise ValueError("Classifier has not been fitted yet")

        labels = sorted(self.class_counts.keys())
        total_docs = sum(self.class_counts.values())
        v_size = max(1, len(self.vocab))
        feats = self._extract_features(text)

        log_scores: Dict[str, float] = {}
        for lbl in labels:
            prior = math.log(self.class_counts[lbl] / total_docs)
            denom = self.class_totals[lbl] + self.alpha * v_size
            c_map = self.token_counts[lbl]
            score = prior
            for f in feats:
                if f in self.vocab:
                    wt = self._idf(f, total_docs)
                    score += wt * math.log((c_map.get(f, 0) + self.alpha) / denom)
            log_scores[lbl] = score

        max_s = max(log_scores.values())
        exps = {lbl: math.exp(max(-50.0, s - max_s)) for lbl, s in log_scores.items()}
        exp_sum = sum(exps.values()) or 1.0
        probs = {lbl: round(v / exp_sum, 4) for lbl, v in exps.items()}
        best_label = max(labels, key=lambda l: (probs[l], log_scores[l]))
        return ClassificationPrediction(
            label=best_label,
            confidence=probs[best_label],
            probabilities=probs,
        )

    def predict_batch(self, texts: Sequence[str]) -> List[ClassificationPrediction]:
        return [self.predict(t) for t in texts]

    def evaluate(self, texts: Sequence[str], labels: Sequence[str]) -> EvaluationResult:
        """Evaluate accuracy, precision, recall, and macro-F1 on labeled samples."""
        if len(texts) != len(labels):
            raise ValueError("texts and labels must have the same length")
        if not texts:
            return EvaluationResult(accuracy=0.0, macro_f1=0.0, total=0, correct=0)

        tp: Counter[str] = Counter()
        fp: Counter[str] = Counter()
        fn: Counter[str] = Counter()
        correct = 0
        all_labels = sorted(set(str(l) for l in labels) | set(self.class_counts.keys()))
        conf_mat: Dict[str, Dict[str, int]] = {t_lbl: {p_lbl: 0 for p_lbl in all_labels} for t_lbl in all_labels}

        for text, true_l in zip(texts, labels):
            true_str = str(true_l)
            pred = self.predict(text).label
            conf_mat.setdefault(true_str, {p_lbl: 0 for p_lbl in all_labels})
            conf_mat[true_str][pred] = conf_mat[true_str].get(pred, 0) + 1
            if pred == true_str:
                correct += 1
                tp[true_str] += 1
            else:
                fp[pred] += 1
                fn[true_str] += 1

        per_class: Dict[str, Dict[str, float]] = {}
        f1_sum = 0.0
        present_classes = 0
        for lbl in all_labels:
            support = tp[lbl] + fn[lbl]
            prec = tp[lbl] / (tp[lbl] + fp[lbl]) if (tp[lbl] + fp[lbl]) > 0 else 0.0
            rec = tp[lbl] / support if support > 0 else 0.0
            f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
            if support > 0:
                f1_sum += f1
                present_classes += 1
            per_class[lbl] = {
                "precision": round(prec, 4),
                "recall": round(rec, 4),
                "f1": round(f1, 4),
                "support": float(support),
            }

        total = len(texts)
        return EvaluationResult(
            accuracy=round(correct / total, 4),
            macro_f1=round(f1_sum / present_classes, 4) if present_classes else 0.0,
            total=total,
            correct=correct,
            per_class=per_class,
            confusion_matrix=conf_mat,
        )

    def top_features(self, label: str, top_k: int = 15) -> List[Dict[str, Any]]:
        """Return top discriminative features for a target label via log-odds ratio."""
        lbl = str(label)
        if lbl not in self.class_counts:
            return []
        v_size = max(1, len(self.vocab))
        lbl_map = self.token_counts[lbl]
        lbl_denom = self.class_totals[lbl] + self.alpha * v_size
        other_tot = sum(cnt for k, cnt in self.class_totals.items() if k != lbl)
        other_denom = other_tot + self.alpha * v_size
        scored: List[Tuple[float, str, int]] = []
        for tok in self.vocab:
            c_in = lbl_map.get(tok, 0)
            if c_in == 0:
                continue
            c_out = sum(self.token_counts[k].get(tok, 0) for k in self.class_counts if k != lbl)
            log_odds = math.log((c_in + self.alpha) / lbl_denom) - math.log((c_out + self.alpha) / other_denom)
            scored.append((log_odds, tok, c_in))
        scored.sort(reverse=True)
        return [
            {"feature": tok, "log_odds": round(lo, 4), "count": cnt}
            for lo, tok, cnt in scored[:max(1, top_k)]
        ]

    @staticmethod
    def cross_validate(
        texts: Sequence[str],
        labels: Sequence[str],
        k: int = 5,
        alpha: float = 1.0,
        use_bigrams: bool = True,
        use_subwords: bool = True,
        use_tfidf: bool = False,
        seed: int = 42,
    ) -> Dict[str, Any]:
        """Run deterministic K-fold cross-validation and return accuracy & macro-F1 summary."""
        import random
        n = len(texts)
        if n != len(labels):
            raise ValueError("texts and labels must have the same length")
        if k < 2 or k > n:
            raise ValueError("k must satisfy 2 <= k <= len(texts)")
        rng = random.Random(seed)
        by_lbl: Dict[str, List[int]] = {}
        for idx, lbl in enumerate(labels):
            by_lbl.setdefault(str(lbl), []).append(idx)
        folds: List[List[int]] = [[] for _ in range(k)]
        cursor = 0
        for lbl in sorted(by_lbl.keys()):
            grp = list(by_lbl[lbl])
            rng.shuffle(grp)
            for idx in grp:
                folds[cursor % k].append(idx)
                cursor += 1
        fold_accs: List[float] = []
        fold_f1s: List[float] = []
        for f_i in range(k):
            val_set = set(folds[f_i])
            tr_x = [texts[j] for j in range(n) if j not in val_set]
            tr_y = [labels[j] for j in range(n) if j not in val_set]
            va_x = [texts[j] for j in folds[f_i]]
            va_y = [labels[j] for j in folds[f_i]]
            clf = DarjaClassifier(alpha=alpha, use_bigrams=use_bigrams, use_subwords=use_subwords, use_tfidf=use_tfidf)
            clf.fit(tr_x, tr_y)
            ev = clf.evaluate(va_x, va_y)
            fold_accs.append(ev.accuracy)
            fold_f1s.append(ev.macro_f1)
        return {
            "k": k,
            "total": n,
            "mean_accuracy": round(sum(fold_accs) / k, 4),
            "mean_macro_f1": round(sum(fold_f1s) / k, 4),
            "fold_accuracies": fold_accs,
            "fold_macro_f1s": fold_f1s,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": "2.0.0",
            "alpha": self.alpha,
            "use_bigrams": self.use_bigrams,
            "use_subwords": self.use_subwords,
            "use_tfidf": self.use_tfidf,
            "class_counts": self.class_counts,
            "class_totals": self.class_totals,
            "doc_freq": self.doc_freq,
            "token_counts": self.token_counts,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DarjaClassifier":
        obj = cls(
            alpha=float(data.get("alpha", 1.0)),
            use_bigrams=bool(data.get("use_bigrams", True)),
            use_subwords=bool(data.get("use_subwords", True)),
            use_tfidf=bool(data.get("use_tfidf", False)),
        )
        obj.class_counts = {str(k): int(v) for k, v in data.get("class_counts", {}).items()}
        obj.class_totals = {str(k): int(v) for k, v in data.get("class_totals", {}).items()}
        obj.doc_freq = {str(k): int(v) for k, v in data.get("doc_freq", {}).items()}
        obj.token_counts = {
            str(lbl): {str(tok): int(cnt) for tok, cnt in tmap.items()}
            for lbl, tmap in data.get("token_counts", {}).items()
        }
        vocab: set[str] = set()
        for tmap in obj.token_counts.values():
            vocab.update(tmap.keys())
        obj.vocab = vocab
        return obj

    def save(self, filepath: Union[str, Path]) -> None:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, filepath: Union[str, Path]) -> "DarjaClassifier":
        with open(filepath, "r", encoding="utf-8") as f:
            return cls.from_dict(json.load(f))
