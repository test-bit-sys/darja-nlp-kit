"""Build a compact, committed 1,541-commune lookup pack for darja-nlp-kit.

Merges two open-source Algerian datasets into ``data/algerian_communes.json``:

  * geoalgeria (yasserstudio/geoalgeria)  -> PRIMARY: bilingual commune names,
    daira, wilaya mapping and *real Algérie Poste postal codes* (validated:
    Alger Centre == 16000, wilaya 16; historical postal prefixes preserved).
  * riadh2002/algeria-69-wilayas-1541-communes -> secondary French/ASCII
    transliteration aliases (only attached when the Arabic commune name and
    wilaya match an existing record exactly).

The output pack powers zero-dependency commune + postal-code resolution in
``packages/python/darja_nlp/communes.py`` and ``packages/js/src/communes.ts``.

Usage (downloads live on D: to keep C: free):
    python scripts/build_commune_lookup.py \
        --geo D:/darja_packs_src/geoalgeria_communes.json \
        --aliases D:/darja_packs_src/riadh_communes.json \
        --out data/algerian_communes.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "data" / "algerian_communes.json"

# Latin accents occasionally appear in hand-maintained variants; fold them so
# user input like "Cherga"/"Chraga" matches the canonical ASCII name.
_ACCENT_MAP = str.maketrans({
    "à": "a", "á": "a", "â": "a", "ä": "a", "ã": "a",
    "è": "e", "é": "e", "ê": "e", "ë": "e",
    "ì": "i", "í": "i", "î": "i", "ï": "i",
    "ò": "o", "ó": "o", "ô": "o", "ö": "o", "õ": "o",
    "ù": "u", "ú": "u", "û": "u", "ü": "u",
    "ç": "c", "ý": "y", "ÿ": "y", "ñ": "n",
})


def _fold_latin(s: str) -> str:
    return s.translate(_ACCENT_MAP).replace("'", " ").replace("-", " ").strip().lower()


def _norm_ar(s: str) -> str:
    out = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا") \
        .replace("ة", "ه").replace("ى", "ي")
    return " ".join(out.split()).strip()


def _load_geo(path: Path) -> List[Dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data if isinstance(data, list) else data.get("communes", [])
    communes: List[Dict[str, Any]] = []
    for r in rows:
        w = r.get("wilaya_code")
        ar = str(r.get("commune_name_ar") or "").strip()
        fr = str(r.get("commune_name_fr") or "").strip()
        daira = str(r.get("daira_name_fr") or r.get("daira_name_ar") or "").strip()
        pc = str(r.get("postal_code") or "").strip()
        if w is None or not ar:
            continue
        communes.append({
            "w": int(w),
            "ws": f"{int(w):02d}",
            "ar": ar,
            "fr": fr,
            "d": daira,
            "pc": pc if pc.isdigit() else "",
        })
    return communes


def _alias_index(path: Path) -> Dict[Any, str]:
    """Map (wilaya_code, normalized arabic name) -> folded french alias."""
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data if isinstance(data, list) else data.get("communes", [])
    idx: Dict[Any, str] = {}
    for r in rows:
        w = r.get("wilaya_code")
        ar = str(r.get("name_ar") or "").strip()
        fr = str(r.get("name") or "").strip()
        if w is None or not ar or not fr:
            continue
        idx[(int(w), _norm_ar(ar))] = fr
    return idx


def build(geo_path: Path, alias_path: Optional[Path]) -> Dict[str, Any]:
    communes = _load_geo(geo_path)
    aliases = _alias_index(alias_path) if alias_path else {}

    alt_added = 0
    for c in communes:
        alt_fr = aliases.get((c["w"], _norm_ar(c["ar"])))
        # attach a distinct, ascii-friendly french/ascii alias only when it is
        # genuinely different from the canonical (folded) name.
        if alt_fr and _fold_latin(alt_fr) != _fold_latin(c["fr"]) and _norm_ar(alt_fr) != _norm_ar(c["ar"]):
            c["alt"] = [alt_fr]
            alt_added += 1

    communes.sort(key=lambda x: (x["w"], x["ar"]))
    wilaya_codes = sorted({c["w"] for c in communes})
    missing_pc = [c for c in communes if not c["pc"]]

    return {
        "version": "1.0.0",
        "source": "geoalgeria (real Algerie Poste postal codes) + riadh2002 aliases",
        "count": len(communes),
        "wilayas": len(wilaya_codes),
        "communes": communes,
        "_stats": {
            "communes": len(communes),
            "wilayas": len(wilaya_codes),
            "with_postal_code": len(communes) - len(missing_pc),
            "missing_postal": len(missing_pc),
            "alt_aliases": alt_added,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build committed 1,541-commune lookup pack.")
    parser.add_argument("--geo", required=True, type=Path, help="geoalgeria ecommerce/communes.json")
    parser.add_argument("--aliases", type=Path, default=None, help="Optional riadh2002 communes.json for FR aliases")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output JSON path")
    args = parser.parse_args()

    if not args.geo.exists():
        print(f"[ERROR] geoalgeria input not found: {args.geo}", file=sys.stderr)
        sys.exit(1)

    pack = build(args.geo, args.aliases)
    stats = pack.pop("_stats")

    if stats["communes"] != 1541:
        print(f"[ERROR] Expected 1541 communes, built {stats['communes']}.", file=sys.stderr)
        sys.exit(1)
    if stats["wilayas"] != 69:
        print(f"[ERROR] Expected 69 wilayas, built {stats['wilayas']}.", file=sys.stderr)
        sys.exit(1)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(pack, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Wrote {args.out} :: {stats}")


if __name__ == "__main__":
    main()