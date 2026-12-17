"""Curriculum-Weighted Qwen2.5 ChatML Dataset Mixer for Phase 2 (DzQwen-7B / DzQwen-3B).

Consumes the decontaminated, Law 18-07 scrubbed ZSTD Parquet partitions produced by
``scripts/build_ai_training_factory.py`` in ``D:/darja_ai_lake/`` and exports ready-to-train
JSONL files in native Qwen2.5 ChatML / ShareGPT & TRL DPO formats:

  1. ``cpt_algerian_mix.jsonl``  : Domain-balanced Continual Pretraining text mix
  2. ``sft_dzqwen_chatml.jsonl`` : Instruction + Grounded Knowledge + 27-Tool MCP Function Calling
  3. ``dpo_dzqwen_gold.jsonl``   : Preference Alignment pairs (prompt / chosen / rejected)
  4. ``mix_manifest.json``       : Exact token budgets, source quotas, and SHA-256 checksums

Usage:
    python scripts/prepare_qwen_training_mix.py --out-dir D:/darja_ai_lake/qwen_mix --sft-target 80000 --cpt-target 200000
    python scripts/prepare_qwen_training_mix.py --dry-run
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LAKE_DIR = Path("D:/darja_ai_lake") if Path("D:/").exists() else (ROOT / "data" / "packs" / "lake")

DZQWEN_SYSTEM_PROMPT = (
    "أنت مساعد ذكي جزائري سيادي متخصص (DzQwen) مبني على منظومة darja-nlp-kit. "
    "تفهم وتجيب بطلاقة بالدارجة الجزائرية الأصيلة (العربية والعربيزي)، العربية الفصحى، الفرنسية، والأمازيغية. "
    "تلتزم بدقة بالتقسيم الإداري الجزائري المحدّث (69 ولاية — القانون 26-06)، حسابات الدينار والسنتيم والدورو "
    "(1 دورو = 5 دج، 1 مليون سنتيم = 10,000 دج)، حماية المعطيات الشخصية (القانون 18-07)، "
    "وتستدعي أدوات darja-nlp-kit عند الحاجة لضمان صفر هلوسة."
)

# Balanced SFT task sampling weights so high-volume translation never drowns out
# grounded Algerian knowledge, MCP tool-use, legal/admin guides, or natural Darja chat.
SFT_TASK_QUOTAS: Dict[str, float] = {
    "tier1_gold/mcp_tool_use": 0.14,
    "tier1_gold/darja_chat": 0.16,
    "tier1_gold/algerian_instruct_lahja": 0.14,
    "tier1_gold/algerian_geo_qa": 0.08,
    "tier1_gold/algerian_legal_qa": 0.08,
    "tier1_gold/algerian_admin_qa": 0.06,
    "tier1_gold/algerian_pharma_qa": 0.06,
    "tier1_gold/algerian_medical_qa": 0.06,
    "tier1_gold/algerian_business_qa": 0.05,
    "tier1_gold/algerian_culture_qa": 0.04,
    "tier1_gold/ner_realestate": 0.04,
    "tier1_gold/translation_en_dz": 0.03,
    "tier1_gold/translation_kab_fr": 0.03,
    "tier1_gold/translation_tifinagh_ar": 0.03,
}


def _collect_parquet_rows(root_dir: Path, max_per_partition: int = 50_000, seed: int = 42) -> Dict[str, List[Dict[str, Any]]]:
    rng = random.Random(seed)
    by_part: Dict[str, List[Dict[str, Any]]] = {}
    if not root_dir.exists():
        return by_part
    for pq_file in sorted(root_dir.rglob("*.parquet")):
        rel_part = pq_file.parent.relative_to(root_dir).as_posix()
        bucket = by_part.setdefault(rel_part, [])
        if len(bucket) >= max_per_partition:
            continue
        pf = pq.ParquetFile(pq_file)
        for batch in pf.iter_batches(batch_size=8192):
            rows = batch.to_pylist()
            for r in rows:
                bucket.append(r)
                if len(bucket) >= max_per_partition:
                    break
            if len(bucket) >= max_per_partition:
                break
    for k, rows in by_part.items():
        rng.shuffle(rows)
    return by_part


def _to_chatml(instruction: str, inp: str, output: str, system: str = DZQWEN_SYSTEM_PROMPT) -> Dict[str, Any]:
    user_msg = f"{instruction.strip()}\n\n{inp.strip()}".strip() if inp and inp.strip() else instruction.strip()
    return {
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user_msg},
            {"role": "assistant", "content": output.strip()},
        ]
    }


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build_qwen_mix(
    lake_dir: Path,
    out_dir: Path,
    cpt_target: int = 250_000,
    sft_target: int = 100_000,
    val_ratio: float = 0.02,
    seed: int = 42,
    dry_run: bool = False,
) -> Dict[str, Any]:
    rng = random.Random(seed)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Inspect available Parquet shards
    pre_parts = sorted({p.parent.relative_to(lake_dir / "pretrain").as_posix() for p in (lake_dir / "pretrain").rglob("*.parquet")}) if (lake_dir / "pretrain").exists() else []
    sft_parts = sorted({p.parent.relative_to(lake_dir / "sft").as_posix() for p in (lake_dir / "sft").rglob("*.parquet")}) if (lake_dir / "sft").exists() else []
    dpo_parts = sorted({p.parent.relative_to(lake_dir / "dpo").as_posix() for p in (lake_dir / "dpo").rglob("*.parquet")}) if (lake_dir / "dpo").exists() else []

    if dry_run:
        summary = {
            "mode": "dry_run",
            "lake_dir": str(lake_dir),
            "pretrain_partitions": len(pre_parts),
            "sft_partitions": len(sft_parts),
            "dpo_partitions": len(dpo_parts),
            "cpt_target": cpt_target,
            "sft_target": sft_target,
        }
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return summary

    # 2. Continual Pretraining (CPT) domain-balanced sample (70% Tier-1 Gold, 30% Tier-2 Silver)
    cpt_rows: List[Dict[str, Any]] = []
    pre_dir = lake_dir / "pretrain"
    if pre_dir.exists() and cpt_target > 0:
        gold_parts = [p for p in pre_parts if p.startswith("tier1_gold/")]
        silver_parts = [p for p in pre_parts if p.startswith("tier2_silver/")]
        gold_budget = int(cpt_target * 0.70)
        silver_budget = cpt_target - gold_budget

        def _sample_tier(parts: List[str], budget: int) -> List[Dict[str, Any]]:
            if not parts or budget <= 0:
                return []
            per_part = max(500, budget // len(parts))
            picked: List[Dict[str, Any]] = []
            for part in parts:
                p_dir = pre_dir / part
                part_buf: List[Dict[str, Any]] = []
                for fp in sorted(p_dir.glob("*.parquet")):
                    pf = pq.ParquetFile(fp)
                    for batch in pf.iter_batches(batch_size=8192, columns=["text", "domain", "source", "tier", "est_tokens"]):
                        for row in batch.to_pylist():
                            if row.get("text"):
                                part_buf.append(row)
                            if len(part_buf) >= per_part * 2:
                                break
                        if len(part_buf) >= per_part * 2:
                            break
                rng.shuffle(part_buf)
                picked.extend(part_buf[:per_part])
            rng.shuffle(picked)
            return picked[:budget]

        cpt_rows = _sample_tier(gold_parts, gold_budget) + _sample_tier(silver_parts, silver_budget)
        rng.shuffle(cpt_rows)

    # 3. Instruction SFT + MCP Tool-Use ChatML mix
    sft_by_part = _collect_parquet_rows(lake_dir / "sft", max_per_partition=max(20_000, sft_target // 2), seed=seed)
    sft_selected: List[Tuple[str, Dict[str, Any]]] = []
    sft_counts: Counter[str] = Counter()

    # Allocate by explicit quota first, then distribute remaining budget proportionally across all remaining partitions
    remaining_budget = sft_target
    for part, frac in SFT_TASK_QUOTAS.items():
        if part in sft_by_part:
            take = min(len(sft_by_part[part]), max(1, int(sft_target * frac)))
            for r in sft_by_part[part][:take]:
                sft_selected.append((part, r))
            sft_counts[part] += take
            remaining_budget -= take

    if remaining_budget > 0:
        leftover_pool: List[Tuple[str, Dict[str, Any]]] = []
        for part, rows in sft_by_part.items():
            used = sft_counts[part]
            cap_extra = min(len(rows) - used, 15_000)
            for r in rows[used : used + cap_extra]:
                leftover_pool.append((part, r))
        rng.shuffle(leftover_pool)
        for part, r in leftover_pool[:remaining_budget]:
            sft_selected.append((part, r))
            sft_counts[part] += 1

    rng.shuffle(sft_selected)
    n_val_sft = max(100, int(len(sft_selected) * val_ratio)) if len(sft_selected) > 500 else 0
    sft_val = sft_selected[:n_val_sft]
    sft_train = sft_selected[n_val_sft:]

    # 4. Gold DPO Preference pairs
    dpo_by_part = _collect_parquet_rows(lake_dir / "dpo", max_per_partition=50_000, seed=seed)
    dpo_all = [r for rows in dpo_by_part.values() for r in rows]
    rng.shuffle(dpo_all)

    # Write outputs
    cpt_path = out_dir / "cpt_algerian_mix.jsonl"
    sft_train_path = out_dir / "sft_dzqwen_train.jsonl"
    sft_val_path = out_dir / "sft_dzqwen_val.jsonl"
    dpo_path = out_dir / "dpo_dzqwen_gold.jsonl"

    cpt_toks = 0
    with open(cpt_path, "w", encoding="utf-8") as f:
        for r in cpt_rows:
            cpt_toks += int(r.get("est_tokens") or max(1, len(str(r["text"])) // 4))
            f.write(json.dumps({"text": r["text"], "domain": r.get("domain", ""), "source": r.get("source", "")}, ensure_ascii=False) + "\n")

    sft_toks = 0
    with open(sft_train_path, "w", encoding="utf-8") as f:
        for part, r in sft_train:
            sft_toks += int(r.get("est_tokens") or 64)
            msg = _to_chatml(str(r.get("instruction", "")), str(r.get("input", "")), str(r.get("output", "")))
            msg["task"] = str(r.get("task") or part)
            f.write(json.dumps(msg, ensure_ascii=False) + "\n")

    with open(sft_val_path, "w", encoding="utf-8") as f:
        for part, r in sft_val:
            msg = _to_chatml(str(r.get("instruction", "")), str(r.get("input", "")), str(r.get("output", "")))
            msg["task"] = str(r.get("task") or part)
            f.write(json.dumps(msg, ensure_ascii=False) + "\n")

    with open(dpo_path, "w", encoding="utf-8") as f:
        for r in dpo_all:
            rec = {
                "prompt": [
                    {"role": "system", "content": DZQWEN_SYSTEM_PROMPT},
                    {"role": "user", "content": str(r.get("prompt", ""))},
                ],
                "chosen": [{"role": "assistant", "content": str(r.get("chosen", ""))}],
                "rejected": [{"role": "assistant", "content": str(r.get("rejected", ""))}],
                "category": str(r.get("category", "")),
            }
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    manifest = {
        "lake_dir": str(lake_dir),
        "out_dir": str(out_dir),
        "cpt": {"rows": len(cpt_rows), "est_tokens": cpt_toks, "file": cpt_path.name, "sha256": _sha256_file(cpt_path)},
        "sft_train": {"rows": len(sft_train), "est_tokens": sft_toks, "file": sft_train_path.name, "sha256": _sha256_file(sft_train_path), "by_partition": dict(sft_counts.most_common())},
        "sft_val": {"rows": len(sft_val), "file": sft_val_path.name, "sha256": _sha256_file(sft_val_path)},
        "dpo": {"rows": len(dpo_all), "file": dpo_path.name, "sha256": _sha256_file(dpo_path)},
    }
    (out_dir / "mix_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return manifest


def main() -> None:
    ap = argparse.ArgumentParser(description="Build Qwen2.5 ChatML CPT/SFT/DPO Training Mix from D:/darja_ai_lake")
    ap.add_argument("--lake-dir", type=Path, default=DEFAULT_LAKE_DIR)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_LAKE_DIR / "qwen_mix")
    ap.add_argument("--cpt-target", type=int, default=250_000)
    ap.add_argument("--sft-target", type=int, default=100_000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    build_qwen_mix(
        lake_dir=args.lake_dir,
        out_dir=args.out_dir,
        cpt_target=args.cpt_target,
        sft_target=args.sft_target,
        seed=args.seed,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()
