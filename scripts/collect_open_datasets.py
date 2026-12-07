"""Resumable streaming collector for open-source Algerian Darja, Arabizi, Tamazight, NER, and Law datasets.

Downloads and verifies real open-source datasets from HuggingFace and GitHub into
a local cache directory (default ``D:/darja_open_sources`` when ``D:`` exists, else
``scratch_corpus/open_sources``) without bloating the git repository or C: drive.

Profiles:
  - core : ~450 MB — all Sentiment, Emotion, Arabizi, NER, Names, Law, Medical,
           Tamazight, MMLU-Darija, Full 50K Translation, Full 373K Chat, 398K QA.
  - full : core + ELNER-DZ (589 MB) + Algerian Telegram (156 MB) + Algerian
           Forum Posts (1.0 GB, 3.2M posts).

Usage:
    python scripts/collect_open_datasets.py --profile full
    python scripts/collect_open_datasets.py --profile core --out-dir D:/darja_open_sources
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

ROOT = Path(__file__).resolve().parent.parent


def default_raw_dir() -> Path:
    if Path("D:/").exists():
        return Path("D:/darja_open_sources")
    return ROOT / "scratch_corpus" / "open_sources"


# Explicit curated targets (repo -> (category, filename_prefixes_or_exact))
HF_DATASET_SPECS: List[Dict[str, Any]] = [
    # --- Tier 1: Core labeled NLP, Arabizi, NER, Law, Medical, Tamazight ---
    {"repo": "ohidaoui/darija-reviews", "cat": "sentiment", "profile": "core", "ext": (".parquet", ".csv", ".json")},
    {"repo": "arbml/Arabizi_Transliteration", "cat": "arabizi", "profile": "core", "ext": (".parquet", ".csv", ".json")},
    {"repo": "medievalo/arabizi-msa-transliteration", "cat": "arabizi", "profile": "core", "ext": (".parquet",)},
    {"repo": "Arabicc/arabizi_toxic_harassment_words", "cat": "safety", "profile": "core", "ext": (".json",)},
    {"repo": "yacinebenak/dzirinames-benchmark", "cat": "ner_names", "profile": "core", "ext": (".jsonl", ".json")},
    {"repo": "81melody/algerian-realestate-ner-dataset", "cat": "ner_names", "profile": "core", "ext": (".json",)},
    {"repo": "81melody/algerian-family-law-qa", "cat": "law_qa", "profile": "core", "ext": (".jsonl", ".csv", ".json")},
    {"repo": "himibraa/AlgerianLegalBench", "cat": "law_qa", "profile": "core", "ext": (".json", ".jsonl")},
    {"repo": "zeynou09/algerian-law-articles", "cat": "law_qa", "profile": "core", "ext": (".parquet",)},
    {"repo": "abdeldjalil-smaili/algerian-medical-llm-v3", "cat": "medical_qa", "profile": "core", "ext": (".parquet",)},
    {"repo": "harirhm/mmlu_algerian_darija", "cat": "qa_eval", "profile": "core", "ext": (".csv",)},
    {"repo": "khadidjaabderrahmane/darja-blindspot-eval", "cat": "qa_eval", "profile": "core", "ext": (".csv", ".json", ".jsonl")},
    {"repo": "Tamazight-NLP/DGLAI", "cat": "tamazight", "profile": "core", "ext": (".tsv", ".csv")},
    {"repo": "Tamazight-NLP/AmaWar", "cat": "tamazight", "profile": "core", "ext": (".tsv",)},
    {"repo": "Sifal/Kabyle-French", "cat": "tamazight", "profile": "core", "ext": (".tsv",)},
    {"repo": "touati-kamel/algerian-arabic-english-translation-50k", "cat": "translation", "profile": "core", "files": ["data/algerian_translation_50k.jsonl"]},
    {"repo": "asce3/algerian-chat-messages", "cat": "conversations", "profile": "core", "files": ["algerian-chat-messages.jsonl"]},
    {"repo": "DarjaCore/Algerian-Darja-QA", "cat": "qa_corpus", "profile": "core", "ext": (".parquet",)},
    # --- Tier 2: Massive scale pretraining & entity extraction ---
    {"repo": "HadjerHaninebgt7878/ELNER-DZ", "cat": "ner_names", "profile": "full", "files": ["data.json"]},
    {"repo": "DarjaCore/algerian-darja-sample", "cat": "conversations", "profile": "full", "ext": (".parquet",)},
    {"repo": "DarjaCore/algerian-darja-forum-posts", "cat": "forums", "profile": "full", "ext": (".parquet",)},
]

GITHUB_RAW_FILES: List[Dict[str, str]] = [
    {
        "name": "dz_algerian_reviews.csv",
        "cat": "sentiment",
        "url": "https://raw.githubusercontent.com/ImedBousakhria/darja_bot_sentiment_analysis/main/data/Algerian%20Review%20(1).csv",
    },
    {
        "name": "dz_bot_dataset_beta.csv",
        "cat": "sentiment",
        "url": "https://raw.githubusercontent.com/ImedBousakhria/darja_bot_sentiment_analysis/main/data/datasetBeta.csv",
    },
    {
        "name": "dz_bot_stopwords.txt",
        "cat": "lexicon",
        "url": "https://raw.githubusercontent.com/ImedBousakhria/darja_bot_sentiment_analysis/main/data/algerian_arabic_stopwords.txt",
    },
    {
        "name": "dzns_algerian_names_sample.csv",
        "cat": "ner_names",
        "url": "https://raw.githubusercontent.com/rykerdz/algerian-names-dataset/master/sample_data/algerian_names.csv",
    },
    {
        "name": "darija_dz_words.csv",
        "cat": "lexicon",
        "url": "https://raw.githubusercontent.com/safaabouayed1-hash/darija-dz-dataset/main/words.csv",
    },
    {
        "name": "leblad_wilayas.json",
        "cat": "geo",
        "url": "https://raw.githubusercontent.com/dzcode-io/leblad/master/data/WilayaList.json",
    },
]


def _safe_slug(repo: str) -> str:
    return repo.replace("/", "__")


def _download_file(session: requests.Session, url: str, dst: Path, expected_size: Optional[int] = None) -> Dict[str, Any]:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and expected_size is not None and dst.stat().st_size == expected_size:
        return {"path": str(dst), "bytes": expected_size, "status": "cached"}
    if dst.exists() and expected_size is None and dst.stat().st_size > 0:
        return {"path": str(dst), "bytes": dst.stat().st_size, "status": "cached"}

    tmp = dst.with_suffix(dst.suffix + ".part")
    for attempt in range(3):
        try:
            with session.get(url, stream=True, timeout=60) as resp:
                if resp.status_code != 200:
                    return {"path": str(dst), "bytes": 0, "status": f"http_{resp.status_code}"}
                total_header = resp.headers.get("Content-Length")
                is_encoded = bool(resp.headers.get("Content-Encoding"))
                exp = expected_size if expected_size is not None else (
                    int(total_header) if (total_header and total_header.isdigit() and not is_encoded) else None
                )
                written = 0
                with open(tmp, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=1024 * 512):
                        if chunk:
                            f.write(chunk)
                            written += len(chunk)
                if exp is not None and written != exp:
                    raise IOError(f"Incomplete download {written} != {exp}")
            tmp.replace(dst)
            return {"path": str(dst), "bytes": written, "status": "downloaded"}
        except Exception as exc:
            if attempt == 2:
                return {"path": str(dst), "bytes": 0, "status": f"error:{exc}"}
            time.sleep(2 * (attempt + 1))
    return {"path": str(dst), "bytes": 0, "status": "failed"}


def _list_hf_files(session: requests.Session, repo: str) -> List[Dict[str, Any]]:
    url = f"https://huggingface.co/api/datasets/{repo}?blobs=true"
    resp = session.get(url, timeout=20)
    if resp.status_code != 200:
        return []
    out: List[Dict[str, Any]] = []
    for sib in resp.json().get("siblings", []):
        rf = sib.get("rfilename", "")
        if rf and not rf.startswith("."):
            out.append({"path": rf, "size": sib.get("size")})
    return out


def collect(
    out_dir: Path,
    profile: str = "core",
    only_categories: Optional[set[str]] = None,
    max_forum_shards: int = 5,
) -> Dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update({"User-Agent": "darja-nlp-kit-collector/1.0"})

    manifest: Dict[str, Any] = {
        "profile": profile,
        "out_dir": str(out_dir),
        "datasets": {},
        "github_files": {},
        "total_bytes": 0,
    }

    # 1. GitHub raw open-source files
    for item in GITHUB_RAW_FILES:
        if only_categories and item["cat"] not in only_categories:
            continue
        dst = out_dir / item["cat"] / item["name"]
        res = _download_file(session, item["url"], dst)
        manifest["github_files"][item["name"]] = res
        manifest["total_bytes"] += int(res.get("bytes", 0))
        print(f"[GH] {item['name']:36s} -> {res['status']} ({res['bytes'] / 1024:.1f} KB)", flush=True)

    # 2. HuggingFace open-source datasets
    for spec in HF_DATASET_SPECS:
        if profile == "core" and spec["profile"] != "core":
            continue
        if only_categories and spec["cat"] not in only_categories:
            continue

        repo = spec["repo"]
        slug = _safe_slug(repo)
        all_files = _list_hf_files(session, repo)
        if not all_files:
            print(f"[HF] SKIP {repo} (failed to list files)", flush=True)
            continue

        if "files" in spec:
            wanted = [f for f in all_files if f["path"] in spec["files"]]
        else:
            exts = spec.get("ext", ())
            wanted = [f for f in all_files if f["path"].lower().endswith(exts)]

        if repo == "DarjaCore/algerian-darja-forum-posts" and max_forum_shards > 0:
            wanted = sorted(wanted, key=lambda x: x["path"])[:max_forum_shards]

        repo_dir = out_dir / spec["cat"] / slug
        ds_stats: Dict[str, Any] = {"category": spec["cat"], "files": [], "bytes": 0}
        for fmeta in wanted:
            rel_path = fmeta["path"]
            exp_size = fmeta.get("size")
            url = f"https://huggingface.co/datasets/{repo}/resolve/main/{rel_path}"
            dst = repo_dir / rel_path
            res = _download_file(session, url, dst, expected_size=exp_size)
            ds_stats["files"].append({"file": rel_path, **res})
            ds_stats["bytes"] += int(res.get("bytes", 0))
            manifest["total_bytes"] += int(res.get("bytes", 0))
            mb = res.get("bytes", 0) / (1024 * 1024)
            print(f"[HF] {repo:48s} | {rel_path:40s} -> {res['status']} ({mb:.2f} MB)", flush=True)

        manifest["datasets"][repo] = ds_stats

    manifest_path = out_dir / "collection_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[DONE] Total collected/cached: {manifest['total_bytes'] / (1024 * 1024):.2f} MB -> {manifest_path}")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect open-source Algerian NLP datasets.")
    parser.add_argument("--out-dir", type=Path, default=default_raw_dir(), help="Target cache directory")
    parser.add_argument("--profile", choices=["core", "full"], default="core", help="Collection size profile")
    parser.add_argument("--categories", nargs="*", default=None, help="Optional category filter")
    parser.add_argument("--forum-shards", type=int, default=2, help="Number of forum-posts shards to fetch in full mode (max 5)")
    args = parser.parse_args()

    cats = set(args.categories) if args.categories else None
    collect(
        out_dir=args.out_dir,
        profile=args.profile,
        only_categories=cats,
        max_forum_shards=args.forum_shards,
    )


if __name__ == "__main__":
    main()
