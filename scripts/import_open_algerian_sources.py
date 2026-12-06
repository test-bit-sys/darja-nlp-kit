"""Streaming Open-Source Algerian Dataset Importer for darja-nlp-kit Knowledge Packs.

Converts downloaded datasets from Algerian open-source repositories into compact,
RAG-ready / entity-ready JSON packs without loading massive files into RAM:

Supported sources:
  - elner-dz     : Extract frequent Algerian entities (ORG/LOC/PER/LAW) from ELNER-DZ JSONL/Parquet
  - algerian-law : Import Algerian legal Q&A / articles (CSV/JSONL/JSON) into RAG KB entries
  - tamazight    : Import Kabyle/Tamazight parallel phrases (agbalu / Awal TSV/CSV/JSONL)
  - geoalgeria   : Import postal/zip codes & lat/lon metadata (geoalgeria / algeria-cities CSV/JSON)
  - kuliya       : Import Algerian university/college hierarchy (dzcode-io/kuliya JSON)

Usage examples:
  python scripts/import_open_algerian_sources.py --source elner-dz --input D:/data/elner.jsonl --limit 5000
  python scripts/import_open_algerian_sources.py --source geoalgeria --input D:/data/algeria_cities.csv
  python scripts/import_open_algerian_sources.py --source tamazight --input D:/data/agbalu.tsv
"""
from __future__ import annotations

import argparse
import ast
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Tuple

try:
    import pyarrow.parquet as pq
except ImportError:
    pq = None  # type: ignore[assignment]

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PACKS_DIR = ROOT / "data" / "packs"


def _iter_rows(path: Path, batch_size: int = 2048) -> Iterator[Dict[str, Any]]:
    suffix = path.suffix.lower()
    if suffix == ".jsonl":
        with open(path, "rb") as f:
            for raw in f:
                raw = raw.strip()
                if not raw:
                    continue
                try:
                    obj = json.loads(raw.decode("utf-8", errors="strict"))
                    if isinstance(obj, dict):
                        yield obj
                except Exception:
                    continue
    elif suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    yield item
        elif isinstance(data, dict):
            for key, val in data.items():
                if isinstance(val, list):
                    for item in val:
                        if isinstance(item, dict):
                            yield item
                elif isinstance(val, dict):
                    yield {"_id": key, **val}
    elif suffix in (".csv", ".tsv"):
        delim = "\t" if suffix == ".tsv" else ","
        with open(path, "r", encoding="utf-8", errors="replace", newline="") as f:
            reader = csv.DictReader(f, delimiter=delim)
            for row in reader:
                yield dict(row)
    elif suffix == ".parquet":
        if pq is None:
            raise RuntimeError("pyarrow is required to stream Parquet files.")
        pf = pq.ParquetFile(path)
        for batch in pf.iter_batches(batch_size=batch_size):
            for row in batch.to_pylist():
                yield row
            del batch


def import_elner_dz(input_path: Path, out_dir: Path, top_n: int = 5000) -> Path:
    """Stream ELNER-DZ entities and export top frequent Algerian entities by type."""
    counts: Dict[str, Counter] = {"ORG": Counter(), "LOC": Counter(), "PER": Counter(), "LAW": Counter(), "MISC": Counter()}
    for row in _iter_rows(input_path):
        ents = row.get("entities") or row.get("ner") or []
        if isinstance(ents, str):
            try:
                ents = json.loads(ents)
            except Exception:
                try:
                    ents = ast.literal_eval(ents)
                except Exception:
                    ents = []
        for ent in ents:
            if not isinstance(ent, dict):
                continue
            name = str(
                ent.get("text")
                or ent.get("mention")
                or ent.get("surface")
                or ent.get("entity")
                or ""
            ).strip()
            etype = str(ent.get("type_label") or ent.get("type") or ent.get("label") or "MISC").upper()
            if etype in ("NONE", "NULL", ""):
                etype = str(ent.get("label") or "MISC").upper()
            if etype not in counts:
                etype = "MISC"
            if 2 <= len(name) <= 60:
                counts[etype][name] += 1

    out_obj = {
        "version": "1.0.0",
        "source": "ELNER-DZ",
        "entities": {
            etype: [{"text": text, "count": cnt} for text, cnt in counter.most_common(top_n)]
            for etype, counter in counts.items()
            if counter
        },
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "pack_elner_entities.json"
    out_path.write_text(json.dumps(out_obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def import_algerian_law(input_path: Path, out_dir: Path, limit: int = 5000) -> Path:
    """Stream Algerian legal Q&A or statute rows into a DarjaRAG-compatible KB pack."""
    entries: List[Dict[str, Any]] = []
    seen_pairs: set[Tuple[str, str]] = set()
    for row in _iter_rows(input_path):
        if len(entries) >= limit:
            break
        if "label" in row and str(row["label"]).strip().lower() not in ("1", "true"):
            continue
        q = str(row.get("query") or row.get("question") or row.get("query_text") or row.get("title") or "").strip()
        article_id = str(row.get("article_id") or "").strip()
        a = str(
            row.get("article_text")
            or row.get("article_structured")
            or row.get("article")
            or row.get("answer")
            or row.get("positive")
            or row.get("content")
            or row.get("text")
            or ""
        ).strip()
        if not q or not a:
            continue
        pair_key = (article_id or a[:80], q[:80])
        if pair_key in seen_pairs:
            continue
        seen_pairs.add(pair_key)
        title = f"{article_id} — {q}" if article_id else q
        structured = str(row.get("article_structured") or "").strip()
        content_ar = f"{article_id}: {structured or a}" if article_id and not (structured or a).startswith(article_id) else (structured or a)
        entries.append({
            "id": f"law_ext_{len(entries) + 1:05d}",
            "category": "law_and_rights",
            "title_ar": title[:160],
            "title_fr": str(row.get("title_fr") or ""),
            "keywords": list({w for w in (q + " " + article_id).split() if len(w) >= 3})[:12],
            "content_ar": content_ar,
            "content_darja": str(row.get("content_darja") or q),
            "steps": [],
            "documents_required": [],
            "official_note": "مستورد من مصدر قانوني مفتوح المصدر؛ يُراجع النص الرسمي عند الحاجة.",
        })

    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "pack_law_kb.json"
    out_path.write_text(json.dumps({"version": "1.0.0", "source": "algerian-law", "entries": entries}, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def import_tamazight(input_path: Path, out_dir: Path, limit: int = 10000) -> Path:
    """Stream Kabyle/Tamazight parallel phrases (agbalu / Awal) into a society pack."""
    items: List[Dict[str, str]] = []
    for row in _iter_rows(input_path):
        if len(items) >= limit:
            break
        tz = str(
            row.get("kab")
            or row.get("ber")
            or row.get("tamazight")
            or row.get("source_string")
            or row.get("source")
            or ""
        ).strip()
        tr = str(
            row.get("ar")
            or row.get("fr")
            or row.get("en")
            or row.get("target_string")
            or row.get("target")
            or ""
        ).strip()
        if tz and tr:
            items.append({"tamazight": tz, "translation": tr})

    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "pack_tamazight.json"
    out_path.write_text(json.dumps({"version": "1.0.0", "source": "tamazight-open", "count": len(items), "pairs": items}, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def import_geoalgeria(input_path: Path, out_dir: Path) -> Path:
    """Stream geoalgeria / algeria-cities postal codes & lat/lon coordinates.

    Recognises the geoalgeria schema (``commune_name_ar``, ``commune_name_fr``,
    ``daira_name_ar``, ``postal_code``) as well as the older algeria-cities keys
    (``commune_name``, ``post_code``, ``lat``/``lng``).
    """
    communes: List[Dict[str, Any]] = []
    for row in _iter_rows(input_path):
        w_code = row.get("wilaya_code") or row.get("code_wilaya") or row.get("wilaya_id")
        name_ar = row.get("commune_name_ar") or row.get("commune_name") or row.get("name_ar") or row.get("commune_ar") or ""
        name_fr = row.get("commune_name_fr") or row.get("commune_name_ascii") or row.get("name_fr") or row.get("commune_fr") or ""
        daira = row.get("daira_name_ar") or row.get("daira_name_fr") or row.get("daira") or ""
        postal = row.get("postal_code") or row.get("post_code") or row.get("zip_code") or ""
        lat = row.get("latitude") or row.get("lat")
        lon = row.get("longitude") or row.get("lng") or row.get("lon")
        if name_ar or name_fr:
            communes.append({
                "wilaya_code": int(w_code) if str(w_code).isdigit() else w_code,
                "name_ar": str(name_ar).strip(),
                "name_fr": str(name_fr).strip(),
                "daira": str(daira).strip(),
                "postal_code": str(postal).strip(),
                "lat": float(lat) if lat not in (None, "") else None,
                "lon": float(lon) if lon not in (None, "") else None,
            })

    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "pack_geo_infra.json"
    out_path.write_text(json.dumps({"version": "1.0.0", "source": "geoalgeria-open", "count": len(communes), "communes": communes}, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def import_kuliya(input_path: Path, out_dir: Path) -> Path:
    """Import dzcode-io/kuliya university/college hierarchy."""
    rows = list(_iter_rows(input_path))
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "pack_universities.json"
    out_path.write_text(json.dumps({"version": "1.0.0", "source": "dzcode-io/kuliya", "count": len(rows), "institutions": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Import open-source Algerian datasets into darja-nlp-kit Knowledge Packs.")
    parser.add_argument("--source", required=True, choices=["elner-dz", "algerian-law", "tamazight", "geoalgeria", "kuliya"])
    parser.add_argument("--input", required=True, type=Path, help="Path to local JSONL/JSON/CSV/TSV/Parquet file")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_PACKS_DIR, help="Output directory for packs")
    parser.add_argument("--limit", type=int, default=5000, help="Max items/entities to export")
    args = parser.parse_args()

    if not args.input.exists():
        print(f"[ERROR] Input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    if args.source == "elner-dz":
        out = import_elner_dz(args.input, args.out_dir, top_n=args.limit)
    elif args.source == "algerian-law":
        out = import_algerian_law(args.input, args.out_dir, limit=args.limit)
    elif args.source == "tamazight":
        out = import_tamazight(args.input, args.out_dir, limit=args.limit)
    elif args.source == "geoalgeria":
        out = import_geoalgeria(args.input, args.out_dir)
    else:
        out = import_kuliya(args.input, args.out_dir)

    print(f"[OK] Exported {args.source} pack to: {out}")


if __name__ == "__main__":
    main()
