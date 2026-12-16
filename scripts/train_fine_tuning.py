"""Production Multi-Stage Algerian LLM Training Launcher (CPT / SFT / DPO) for darja-nlp-kit.

Reads directly from the tiered, curriculum-sorted, decontaminated Parquet Data Lake
built by ``scripts/build_ai_training_factory.py`` (default ``D:/darja_ai_lake`` or
``--lake-dir``), supporting:
  - stage=cpt : Continued Pre-Training on Tier-1 Gold + Tier-2 Silver Algerian text
  - stage=sft : Supervised Fine-Tuning (QLoRA / LoRA) on Gold Multi-Domain + Tool-Use SFT
  - stage=dpo : Direct Preference Optimization on Algerian Contrastive DPO pairs

Compatible with Qwen2.5-7B/14B, Llama-3.1-8B, Gemma-2-9B, Mistral-7B via Unsloth / TRL.

Usage:
    python scripts/train_fine_tuning.py --stage sft --dry-run
    python scripts/train_fine_tuning.py --stage sft --model unsloth/Qwen2.5-7B-Instruct-bnb-4bit --execute
    python scripts/train_fine_tuning.py --stage dpo --model ./outputs/dz-sft-lora --execute
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

try:
    import pyarrow.parquet as pq
except ImportError:
    pq = None  # type: ignore[assignment]

ROOT = Path(__file__).resolve().parent.parent


def default_lake_dir() -> Path:
    d_lake = Path("D:/darja_ai_lake")
    if d_lake.exists():
        return d_lake
    return ROOT / "data" / "clean_corpus"


def load_parquet_split(lake_dir: Path, stage: str, tier: str = "tier1_gold", limit: int = 0) -> List[Dict[str, Any]]:
    if pq is None:
        raise RuntimeError("pyarrow is required to read Parquet training shards.")
    if stage == "pretrain" or stage == "cpt":
        base = lake_dir / "pretrain" / tier
    elif stage == "sft":
        base = lake_dir / "sft" / tier
    elif stage == "dpo":
        base = lake_dir / "dpo"
    else:
        raise ValueError(f"Unsupported stage: {stage}")

    if not base.exists():
        raise FileNotFoundError(f"Training split directory not found: {base}. Run scripts/build_ai_training_factory.py first.")

    rows: List[Dict[str, Any]] = []
    for p in sorted(base.rglob("*.parquet")):
        tbl = pq.read_table(p)
        for rec in tbl.to_pylist():
            rows.append(rec)
            if limit > 0 and len(rows) >= limit:
                return rows
    return rows


def format_chatml_sft(sample: Dict[str, Any]) -> str:
    sys_prompt = sample.get(
        "system",
        "أنت مساعد ذكاء اصطناعي جزائري أصيل وموثوق، خبير بالدارجة الجزائرية (عربية وعربيزي وفرنسية) والأمازيغية وقوانين وإدارة وجغرافيا الـ 69 ولاية الجزائرية.",
    )
    inst = str(sample.get("instruction") or "").strip()
    inp = str(sample.get("input") or "").strip()
    out = str(sample.get("output") or "").strip()
    user_msg = f"{inst}\n{inp}".strip() if inp else inst
    return (
        f"<|im_start|>system\n{sys_prompt}<|im_end|>\n"
        f"<|im_start|>user\n{user_msg}<|im_end|>\n"
        f"<|im_start|>assistant\n{out}<|im_end|>"
    )


def run_training(
    stage: str,
    model_name: str,
    lake_dir: Path,
    tier: str,
    output_dir: str,
    max_seq_len: int = 2048,
    epochs: int = 2,
    lr: float = 2e-4,
    lora_r: int = 32,
    limit: int = 0,
    execute: bool = False,
) -> None:
    rows = load_parquet_split(lake_dir, stage=stage, tier=tier, limit=limit)
    print(f"[DATA] Loaded {len(rows):,} rows for stage={stage} tier={tier} from {lake_dir}")
    if not rows:
        print("[ERROR] No training rows found.", file=sys.stderr)
        sys.exit(1)

    if stage == "sft":
        formatted = [{"text": format_chatml_sft(r)} for r in rows]
        print("[PREVIEW SFT #1]", formatted[0]["text"][:260].replace("\n", " | "))
    elif stage in ("cpt", "pretrain"):
        formatted = [{"text": str(r.get("text", ""))} for r in rows]
        print("[PREVIEW CPT #1]", formatted[0]["text"][:260].replace("\n", " | "))
    elif stage == "dpo":
        formatted = [
            {"prompt": str(r.get("prompt", "")), "chosen": str(r.get("chosen", "")), "rejected": str(r.get("rejected", ""))}
            for r in rows
        ]
        print("[PREVIEW DPO #1] prompt=", formatted[0]["prompt"][:120], "| chosen=", formatted[0]["chosen"][:120])
    else:
        raise ValueError(stage)

    cfg_summary = {
        "stage": stage,
        "model_name": model_name,
        "lake_dir": str(lake_dir),
        "tier": tier,
        "samples": len(formatted),
        "max_seq_len": max_seq_len,
        "epochs": epochs,
        "learning_rate": lr,
        "lora_r": lora_r,
        "output_dir": output_dir,
    }
    print("[CONFIG]", json.dumps(cfg_summary, ensure_ascii=False, indent=2))

    if not execute:
        print("\n[DRY-RUN OK] Pass --execute on a CUDA GPU machine (with unsloth + trl + datasets installed) to launch training.")
        return

    try:
        from datasets import Dataset
        from transformers import TrainingArguments
        from trl import DPOConfig, DPOTrainer, SFTTrainer
        from unsloth import FastLanguageModel
    except ImportError as exc:
        print(
            f"[ERROR] Missing GPU training package ({exc}). Install with:\n"
            "  pip install unsloth trl peft transformers datasets accelerate bitsandbytes",
            file=sys.stderr,
        )
        sys.exit(2)

    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=model_name,
        max_seq_length=max_seq_len,
        dtype=None,
        load_in_4bit=True,
    )
    model = FastLanguageModel.get_peft_model(
        model,
        r=lora_r,
        lora_alpha=lora_r,
        lora_dropout=0.0,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        use_gradient_checkpointing="unsloth",
        random_state=42,
    )
    ds = Dataset.from_list(formatted)

    if stage == "dpo":
        dpo_args = DPOConfig(
            output_dir=output_dir,
            per_device_train_batch_size=2,
            gradient_accumulation_steps=8,
            learning_rate=min(lr, 5e-5),
            num_train_epochs=epochs,
            bf16=FastLanguageModel.is_bfloat16_supported(),
            fp16=not FastLanguageModel.is_bfloat16_supported(),
            logging_steps=10,
            save_strategy="epoch",
            beta=0.1,
            max_length=max_seq_len,
            max_prompt_length=max_seq_len // 2,
        )
        trainer = DPOTrainer(model=model, ref_model=None, tokenizer=tokenizer, train_dataset=ds, args=dpo_args)
    else:
        train_args = TrainingArguments(
            output_dir=output_dir,
            per_device_train_batch_size=4,
            gradient_accumulation_steps=4,
            warmup_ratio=0.05,
            num_train_epochs=epochs,
            learning_rate=lr,
            bf16=FastLanguageModel.is_bfloat16_supported(),
            fp16=not FastLanguageModel.is_bfloat16_supported(),
            optim="adamw_8bit",
            lr_scheduler_type="cosine",
            logging_steps=10,
            save_strategy="epoch",
            seed=42,
        )
        trainer = SFTTrainer(
            model=model,
            tokenizer=tokenizer,
            train_dataset=ds,
            dataset_text_field="text",
            max_seq_length=max_seq_len,
            packing=(stage in ("cpt", "pretrain")),
            args=train_args,
        )

    trainer.train()
    model.save_pretrained(output_dir)
    tokenizer.save_pretrained(output_dir)
    print(f"[DONE] Saved LoRA adapter & tokenizer -> {output_dir}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Train sovereign Algerian LLMs from the darja-nlp-kit Parquet Data Lake.")
    ap.add_argument("--stage", choices=["cpt", "sft", "dpo"], default="sft")
    ap.add_argument("--tier", choices=["tier1_gold", "tier2_silver"], default="tier1_gold")
    ap.add_argument("--lake-dir", type=Path, default=default_lake_dir())
    ap.add_argument("--model", default="unsloth/Qwen2.5-7B-Instruct-bnb-4bit")
    ap.add_argument("--output-dir", default="./outputs/dz-llm-lora")
    ap.add_argument("--max-seq-len", type=int, default=2048)
    ap.add_argument("--epochs", type=int, default=2)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--lora-r", type=int, default=32)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--execute", action="store_true", help="Actually launch GPU training (default is safe dry-run check)")
    args = ap.parse_args()
    run_training(
        stage=args.stage,
        model_name=args.model,
        lake_dir=args.lake_dir,
        tier=args.tier,
        output_dir=args.output_dir,
        max_seq_len=args.max_seq_len,
        epochs=args.epochs,
        lr=args.lr,
        lora_r=args.lora_r,
        limit=args.limit,
        execute=args.execute,
    )


if __name__ == "__main__":
    main()
