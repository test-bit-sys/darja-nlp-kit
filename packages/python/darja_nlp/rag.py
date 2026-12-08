"""Zero-dependency Hybrid RAG Engine for Algerian Darja (Arabic, Arabizi & French)."""
from __future__ import annotations

import json
import math
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from .arabizi import arabizi_to_arabic
from .normalizer import normalize
from .phonetic import darja_phonetic_key

_DATA_DIR = Path(__file__).resolve().parent / "data"


def _packs_dirs() -> List[Path]:
    """Return existing optional data/packs directories safely.

    Checks ``DARJA_PACKS_DIR`` if set, package-local ``data/packs``, and
    repo-root ``data/packs`` only inside a verified repository checkout.
    """
    env_dir = os.environ.get("DARJA_PACKS_DIR")
    if env_dir:
        p = Path(env_dir)
        if p.is_dir():
            return [p]
    pkg_packs = _DATA_DIR / "packs"
    if pkg_packs.is_dir():
        return [pkg_packs]
    repo_root = Path(__file__).resolve().parents[3]
    if (repo_root / "scripts" / "sync_data.py").is_file():
        repo_packs = repo_root / "data" / "packs"
        if repo_packs.is_dir():
            return [repo_packs]
    return []

_RE_TOK = re.compile(r"[a-zA-Z0-9\u0600-\u06FF']+")
_RE_LATIN = re.compile(r"[a-zA-Z]")

_RAG_STOPWORDS = frozenset({
    "el", "al", "la", "le", "les", "de", "du", "des", "un", "une", "et", "ou", "en",
    "pour", "avec", "dans", "sur", "comment", "faire", "est", "ce", "que", "qui",
    "wa", "w", "f", "fi", "fel", "l", "li", "ta3", "taa", "men", "mn", "min", "b",
    "ala", "3la", "ya", "kifach", "wach", "wch", "chhal", "في", "من", "على", "الى",
    "إلى", "عن", "مع", "و", "او", "أو", "ال", "لي", "تاع", "نتاع", "ديال", "وش",
    "واش", "يا", "كيفاش", "كيف", "باش", "علاش", "هو", "هي", "ما", "هل",
})

_default_rag: Optional["DarjaRAG"] = None


@dataclass
class RAGDocument:
    """Single knowledge entry indexed by DarjaRAG."""
    doc_id: str
    title: str
    content: str
    category: str = "general"
    keywords: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RAGHit:
    """Ranked retrieval result from DarjaRAG."""
    doc_id: str
    title: str
    category: str
    score: float
    content: str
    matched_terms: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    snippet: str = ""


def _expand_tokens(text: str) -> List[str]:
    """Tokenize and expand query/doc across Arabic normalization and Arabizi->Arabic."""
    if not text:
        return []
    raw_norm = normalize(text.lower())
    toks = [t for t in _RE_TOK.findall(raw_norm) if len(t) >= 2 and t not in _RAG_STOPWORDS]

    latin_toks = [t for t in toks if _RE_LATIN.search(t)]
    if latin_toks:
        seen_toks = set(toks)
        trans = normalize(arabizi_to_arabic(" ".join(latin_toks)).lower())
        for t in _RE_TOK.findall(trans):
            if len(t) >= 2 and t not in _RAG_STOPWORDS and t not in seen_toks:
                seen_toks.add(t)
                toks.append(t)

    # Strip common Arabic definite article "ال" prefix to boost recall
    seen_exp = set(toks)
    expanded: List[str] = list(toks)
    for t in toks:
        if t.startswith("ال") and len(t) >= 4:
            stem = t[2:]
            if stem not in seen_exp:
                seen_exp.add(stem)
                expanded.append(stem)
    return expanded


def _char_ngrams(text: str, n: int = 3) -> Set[str]:
    clean = re.sub(r"\s+", " ", normalize(text.lower())).strip()
    if len(clean) < n:
        return {clean} if clean else set()
    return {clean[i:i + n] for i in range(len(clean) - n + 1)}


def _phonetic_set(toks: Sequence[str]) -> Set[str]:
    out: Set[str] = set()
    for t in toks:
        if len(t) >= 3:
            k = darja_phonetic_key(t, strip_articles=True)
            if len(k) >= 2:
                out.add(k)
    return out


def _best_snippet(content: str, q_toks: Sequence[str], max_len: int = 220) -> str:
    if not content:
        return ""
    lines = [ln.strip() for ln in re.split(r"[\n.!؟]+", content) if ln.strip()]
    if not lines:
        return content[:max_len]
    q_set = set(q_toks)
    best_line = lines[0]
    best_overlap = -1
    for ln in lines:
        l_toks = set(_expand_tokens(ln))
        overlap = len(q_set & l_toks)
        if overlap > best_overlap:
            best_overlap = overlap
            best_line = ln
    return best_line if len(best_line) <= max_len else (best_line[:max_len - 3] + "...")


class DarjaRAG:
    """Zero-dependency BM25 + Character N-Gram + DarjaPhonex Hybrid Retriever for Algerian Knowledge."""

    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.documents: List[RAGDocument] = []
        self._doc_tokens: List[List[str]] = []
        self._doc_lens: List[int] = []
        self._doc_tf: List[Dict[str, int]] = []
        self._doc_ngrams: List[Set[str]] = []
        self._doc_ngram_lens: List[int] = []
        self._doc_phonetic: List[Set[str]] = []
        self._df: Dict[str, int] = {}
        self._token_postings: Dict[str, List[int]] = {}
        self._ngram_postings: Dict[str, List[int]] = {}
        self._phon_postings: Dict[str, List[int]] = {}
        self._total_tokens: int = 0
        self._avg_len: float = 1.0
        self._loaded_optional_packs: int = 0

    def add_document(self, doc: RAGDocument) -> None:
        """Index a single RAGDocument incrementally."""
        doc_idx = len(self.documents)
        full_text = " ".join([
            doc.title,
            doc.title,  # boost title weight
            doc.category,
            " ".join(doc.keywords),
            " ".join(doc.keywords),  # boost keywords
            doc.content,
        ])
        toks = _expand_tokens(full_text)
        tf: Dict[str, int] = {}
        for tok in toks:
            tf[tok] = tf.get(tok, 0) + 1
        for tok in tf:
            self._df[tok] = self._df.get(tok, 0) + 1
            self._token_postings.setdefault(tok, []).append(doc_idx)

        self.documents.append(doc)
        self._doc_tokens.append(toks)
        self._doc_lens.append(max(1, len(toks)))
        self._doc_tf.append(tf)
        title_kw = f"{doc.title} {' '.join(doc.keywords)}"
        ngrams = _char_ngrams(title_kw)
        phon = _phonetic_set(_expand_tokens(title_kw))
        self._doc_ngrams.append(ngrams)
        self._doc_ngram_lens.append(len(ngrams))
        self._doc_phonetic.append(phon)
        for ng in ngrams:
            self._ngram_postings.setdefault(ng, []).append(doc_idx)
        for ph in phon:
            self._phon_postings.setdefault(ph, []).append(doc_idx)
        self._total_tokens += len(toks)
        self._avg_len = max(1.0, self._total_tokens / len(self._doc_tokens))

    def add_documents(self, docs: Sequence[RAGDocument]) -> None:
        """Index a batch of RAGDocuments."""
        for doc in docs:
            self.add_document(doc)

    def add_kb_file(self, kb_path: Path) -> int:
        """Load and index entries from any DarjaKB-formatted JSON file (e.g., imported open-source packs)."""
        kb_path = Path(kb_path)
        if not kb_path.exists():
            return 0
        data = json.loads(kb_path.read_text(encoding="utf-8"))
        entries = data.get("entries", [])
        added = 0
        for item in entries:
            steps = item.get("steps") or []
            docs_req = item.get("documents_required") or []
            content_parts = [item.get("content_darja", ""), item.get("content_ar", "")]
            if steps:
                content_parts.append("الخطوات: " + " | ".join(steps))
            if docs_req:
                content_parts.append("الوثائق المطلوبة: " + "، ".join(docs_req))
            self.add_document(
                RAGDocument(
                    doc_id=str(item.get("id", f"ext_{added}")),
                    title=str(item.get("title_ar") or item.get("title_fr") or ""),
                    content="\n".join(p for p in content_parts if p),
                    category=str(item.get("category", "general")),
                    keywords=list(item.get("keywords", [])),
                    metadata={
                        "title_fr": item.get("title_fr", ""),
                        "steps": steps,
                        "documents_required": docs_req,
                        "official_note": item.get("official_note", ""),
                        "content_darja": item.get("content_darja", ""),
                    },
                )
            )
            added += 1
        return added

    @classmethod
    def from_default_kb(cls) -> "DarjaRAG":
        """Build a DarjaRAG index from built-in dz_knowledge_kb.json and any optional packs.

        Optionally auto-loads ``data/packs/pack_*_kb.json`` open-source packs when
        present on disk (e.g. a local checkout that ran the importer). This is a
        graceful no-op on clean CI or fresh installs where ``data/packs/`` is absent
        (the directory is gitignored).
        """
        rag = cls()
        kb_path = _DATA_DIR / "dz_knowledge_kb.json"
        rag.add_kb_file(kb_path)

        packs_count = 0
        for packs_dir in _packs_dirs():
            if not packs_dir.is_dir():
                continue
            for pack_path in sorted(packs_dir.glob("pack_*_kb.json")):
                packs_count += rag.add_kb_file(pack_path)
        rag._loaded_optional_packs = packs_count  # type: ignore[attr-defined]
        return rag

    def query(
        self,
        question: str,
        top_k: int = 3,
        category: Optional[str] = None,
        min_score: float = 0.05,
    ) -> List[RAGHit]:
        """Retrieve top-k Algerian knowledge documents matching question (Arabic/Arabizi/FR)."""
        if not question or not self.documents:
            return []

        q_toks = _expand_tokens(question)
        q_tok_set = list(dict.fromkeys(q_toks))
        q_ngrams = _char_ngrams(question)
        if _RE_LATIN.search(question):
            q_ngrams |= _char_ngrams(arabizi_to_arabic(question))
        q_phon = _phonetic_set(q_toks)

        n_docs = len(self.documents)
        cat_low = category.lower() if category else None

        # Term-at-a-time BM25 + inverted postings accumulation (100% lossless)
        bm25_map: Dict[int, float] = {}
        matched_map: Dict[int, List[str]] = {}
        k1 = self.k1
        b = self.b
        avg_len = self._avg_len
        doc_lens = self._doc_lens
        doc_tf = self._doc_tf

        for qt in q_tok_set:
            postings = self._token_postings.get(qt)
            if not postings:
                continue
            df = self._df.get(qt, 0)
            idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
            for idx in postings:
                freq = doc_tf[idx][qt]
                denom = freq + k1 * (1.0 - b + b * (doc_lens[idx] / avg_len))
                bm25_map[idx] = bm25_map.get(idx, 0.0) + idf * ((freq * (k1 + 1.0)) / denom)
                m_list = matched_map.get(idx)
                if m_list is not None:
                    m_list.append(qt)
                else:
                    matched_map[idx] = [qt]

        ngram_hits: Dict[int, int] = {}
        for ng in q_ngrams:
            postings = self._ngram_postings.get(ng)
            if postings:
                for idx in postings:
                    ngram_hits[idx] = ngram_hits.get(idx, 0) + 1

        phon_hits: Dict[int, int] = {}
        for ph in q_phon:
            postings = self._phon_postings.get(ph)
            if postings:
                for idx in postings:
                    phon_hits[idx] = phon_hits.get(idx, 0) + 1

        candidate_ids: Set[int] = set(bm25_map.keys()) | set(phon_hits.keys()) | set(ngram_hits.keys())
        if min_score <= 0.0:
            candidate_ids = set(range(n_docs))

        q_ng_len = len(q_ngrams)
        q_ph_len = len(q_phon)
        doc_ngram_lens = self._doc_ngram_lens
        docs = self.documents
        scored_raw: List[Tuple[float, int, List[str]]] = []

        for idx in candidate_ids:
            if cat_low and docs[idx].category.lower() != cat_low:
                continue

            bm25 = bm25_map.get(idx, 0.0)
            ng_inter = ngram_hits.get(idx, 0)
            ngram_sim = 0.0
            if ng_inter > 0 and q_ng_len > 0:
                union = q_ng_len + doc_ngram_lens[idx] - ng_inter
                ngram_sim = (ng_inter / union) if union > 0 else 0.0

            ph_inter = phon_hits.get(idx, 0)
            phon_sim = (ph_inter / q_ph_len) if (ph_inter > 0 and q_ph_len > 0) else 0.0

            combined = bm25 + (ngram_sim * 3.5) + (phon_sim * 2.2)
            if combined < min_score:
                continue

            scored_raw.append((combined, idx, matched_map.get(idx, [])))

        scored_raw.sort(key=lambda item: (-item[0], item[1]))
        top_slice = scored_raw[:max(1, top_k)]
        return [
            RAGHit(
                doc_id=self.documents[idx].doc_id,
                title=self.documents[idx].title,
                category=self.documents[idx].category,
                score=round(combined, 4),
                content=self.documents[idx].content,
                matched_terms=matched,
                metadata=self.documents[idx].metadata,
                snippet=_best_snippet(self.documents[idx].content, q_toks),
            )
            for combined, idx, matched in top_slice
        ]


def get_default_rag() -> DarjaRAG:
    """Return cached singleton DarjaRAG loaded with dz_knowledge_kb.json."""
    global _default_rag
    if _default_rag is None:
        _default_rag = DarjaRAG.from_default_kb()
    return _default_rag


def search_algerian_knowledge(
    query: str,
    top_k: int = 3,
    category: Optional[str] = None,
    min_score: float = 0.05,
) -> List[RAGHit]:
    """Search Algerian administrative, financial, commerce, and public-service knowledge."""
    return get_default_rag().query(query, top_k=top_k, category=category, min_score=min_score)
