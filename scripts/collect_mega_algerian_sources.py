"""Mega Open-Source Algerian Data Collector for darja-nlp-kit Knowledge Lake & AI Factory.

Resumable, polite, license-tracked collector fetching massive real open-source Algerian
datasets onto D:/darja_open_sources (preserving C: disk space) across 4 pillars:

  1. GeoAlgeria FULL (MIT)          : All ~30 data domains (schools, mosques, hospitals,
                                      clinics, pharmacies, post offices, ATMs, banks,
                                      CFPA, universities, sports, youth, culture, tourism,
                                      buses, railways, airports, civil protection, telecom,
                                      agriculture, delivery, ANEM) -> ~100,000+ records.
  2. Algerian Open GitHub Repos     : Official Algerian Medicine Nomenclature (3MB JSON),
                                      Algerian Civil Code & Constitution (MIT), PLF-2027
                                      Finance Law Markdown, dzship 101 couriers (MIT),
                                      dzcode-io/kuliya universities hierarchy (MIT).
  3. Massive HuggingFace Datasets   : ASJP CERIST Algerian Scientific Papers, DarjaCore
                                      1GB Forum Posts & Telegram, Algerian Laws IR,
                                      TinyStories-Darija, Ayoub Algerian-Darija, Awras
                                      Darija Dictionary, Tamazight/Kabyle/Tifinagh corpora
                                      (Hillal, TAWNZA, Kabyle Verbs, 1002 Proverbs, Math).
  4. Wikimedia API Encyclopedia     : Clean CC-BY-SA 4.0 Algerian articles from Arabic,
                                      Kabyle, and French Wikipedia across 25+ categories.

Usage:
    python scripts/collect_mega_algerian_sources.py --all
    python scripts/collect_mega_algerian_sources.py --pillars geoalgeria github hf wiki
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import requests

ROOT = Path(__file__).resolve().parent.parent


def default_raw_dir() -> Path:
    if Path("D:/").exists():
        return Path("D:/darja_open_sources")
    return ROOT / "scratch_corpus" / "open_sources"


GEO_BASE = "https://raw.githubusercontent.com/yasserstudio/geoalgeria/main"

# Verified real paths from yasserstudio/geoalgeria main tree (MIT License)
GEOALGERIA_FULL_FILES: List[Tuple[str, str]] = [
    ("agriculture", "packages/agriculture/data/agriculture.json"),
    ("aviation_airports", "packages/aviation/data/airports.json"),
    ("aviation_routes", "packages/aviation/data/routes.json"),
    ("banques_banks", "packages/banques/data/banks.json"),
    ("banques_branches", "packages/banques/data/branches.json"),
    ("buses_stations", "packages/buses/data/stations.json"),
    ("buses_lines", "packages/buses/data/lines.json"),
    ("buses_operators", "packages/buses/data/operators.json"),
    ("cliniques", "packages/cliniques/data/cliniques.json"),
    ("culture", "packages/culture/data/culture.json"),
    ("dataset_dairas", "packages/dataset/data/dairas.json"),
    ("dataset_wilaya_lineage", "packages/dataset/data/wilaya-lineage.json"),
    ("dataset_name_history", "packages/dataset/data/name-history.json"),
    ("dataset_burned_area", "packages/dataset/data/fires/burned-area.json"),
    ("djezzy_boutiques", "packages/djezzy/data/boutiques.json"),
    ("ecoles", "packages/ecoles/data/ecoles.json"),
    ("emploi_alem", "packages/emploi/data/alem.json"),
    ("emploi_awem", "packages/emploi/data/awem.json"),
    ("enseignement_superieur", "packages/enseignement-superieur/data/institutions.json"),
    ("ferroviaire", "packages/ferroviaire/data/stations.json"),
    ("formation_professionnelle", "packages/formation-professionnelle/data/establishments.json"),
    ("gares_routieres", "packages/gares-routieres/data/stations.json"),
    ("industrie_pharmaceutique", "packages/industrie-pharmaceutique/data/industrie-pharmaceutique.json"),
    ("jeunesse", "packages/jeunesse/data/institutions.json"),
    ("livraison_carriers", "packages/livraison/data/carriers.json"),
    ("livraison_stopdesks", "packages/livraison/data/stopdesks.json"),
    ("mobilis_agences", "packages/mobilis/data/agences.json"),
    ("mobilis_pdv", "packages/mobilis/data/pdv.json"),
    ("mosquees", "packages/mosquees/data/mosquees.json"),
    ("ooredoo_stores", "packages/ooredoo/data/stores.json"),
    ("pharmacies", "packages/pharmacies/data/pharmacies.json"),
    ("poste_postoffices", "packages/poste/data/postoffices.json"),
    ("poste_atms", "packages/poste/data/atms.json"),
    ("protection_civile", "packages/protection-civile/data/protection-civile.json"),
    ("sante", "packages/sante/data/sante.json"),
    ("sports", "packages/sports/data/facilities.json"),
    ("telecom_5g_djezzy", "packages/telecom/data/5g-djezzy.json"),
    ("telecom_5g_mobilis", "packages/telecom/data/5g-mobilis.json"),
    ("telecom_5g_ooredoo", "packages/telecom/data/5g-ooredoo.json"),
    ("tourisme_attractions", "packages/tourisme/data/attractions.json"),
    ("tourisme_historic", "packages/tourisme/data/historic.json"),
    ("tourisme_lodging", "packages/tourisme/data/lodging.json"),
    ("tourisme_parks", "packages/tourisme/data/parks.json"),
    ("tourisme_thermal_springs", "packages/tourisme/data/thermal-springs.json"),
]

# Verified open-source Algerian GitHub data files
GITHUB_OPEN_REPOS: List[Dict[str, str]] = [
    {
        "cat": "medical_pharma",
        "name": "nomenclature_medicaments_dz.json",
        "license": "Open Community Data (MIPH Algeria)",
        "url": "https://raw.githubusercontent.com/mahmoudBens/Nomenclature-des-medicaments-en-algerie/master/dist/medicament.json",
    },
    {
        "cat": "law_official",
        "name": "algerian_code_civil.md",
        "license": "MIT (nisbenz/Local-RAG-for-Algerian-Law)",
        "url": "https://raw.githubusercontent.com/nisbenz/Local-RAG-for-Algerian-Law/main/FastApi/Parsed%20Data/Code_Civil.md",
    },
    {
        "cat": "law_official",
        "name": "algerian_constitution.md",
        "license": "MIT (nisbenz/Local-RAG-for-Algerian-Law)",
        "url": "https://raw.githubusercontent.com/nisbenz/Local-RAG-for-Algerian-Law/main/FastApi/Parsed%20Data/Fconsti.md",
    },
    {
        "cat": "ecommerce_geo",
        "name": "dzship_couriers.json",
        "license": "MIT (DZBuild-com/dzship)",
        "url": "https://raw.githubusercontent.com/DZBuild-com/dzship/main/data/couriers.json",
    },
    {
        "cat": "education",
        "name": "kuliya_universities.json",
        "license": "MIT (dzcode-io/kuliya)",
        "url": "https://raw.githubusercontent.com/dzcode-io/kuliya/main/python/src/kulya_python/data.json",
    },
]

# Massive high-value HuggingFace Algerian & Tamazight datasets
MEGA_HF_SPECS: List[Dict[str, Any]] = [
    # Academic & Scientific (CERIST ASJP)
    {"repo": "DarjaCore/asjp-cerist", "cat": "science_academic", "license": "ASJP Open Research", "ext": (".parquet", ".jsonl", ".json", ".csv"), "max_files": 20},
    # Massive Authentic Algerian Social / Forums / Telegram (MIT)
    {"repo": "DarjaCore/algerian-darja-forum-posts", "cat": "forums", "license": "MIT", "ext": (".parquet",), "max_files": 10},
    {"repo": "DarjaCore/algerian-darja-sample", "cat": "conversations", "license": "MIT", "ext": (".parquet",), "max_files": 10},
    # Authentic Darja Corpora & Dictionaries
    {"repo": "ayoubkirouane/Algerian-Darija", "cat": "darja_corpus", "license": "CC-BY-4.0", "ext": (".parquet", ".jsonl", ".csv", ".txt"), "max_files": 10},
    {"repo": "awras/algerian-darija-dictionary-v1", "cat": "lexicon", "license": "CC-BY-4.0", "ext": (".parquet", ".json", ".jsonl", ".csv"), "max_files": 10},
    {"repo": "touati-kamel/TinyStories-Algerian-Darija", "cat": "darja_stories", "license": "MIT", "ext": (".parquet", ".jsonl", ".json", ".csv"), "max_files": 40},
    {"repo": "asce3/darja-english", "cat": "translation", "license": "Open Research", "ext": (".parquet", ".jsonl", ".json", ".csv"), "max_files": 10},
    {"repo": "asce3/darja-to-english", "cat": "translation", "license": "Open Research", "ext": (".parquet", ".jsonl", ".json", ".csv"), "max_files": 10},
    # Massive Algerian Law IR (skip bm25/postings index files; fetch canonical/articles + documents)
    {"repo": "justicedao/ipfs_algeria_laws_ir", "cat": "law_official", "license": "Open Legal Data", "ext": (".parquet", ".jsonl", ".json", ".csv"), "exclude_substr": ("postings", "vocab", "meta"), "max_files": 25, "max_mb": 140},
    # Massive Tamazight / Kabyle / Tifinagh Corpora
    {"repo": "Hillal-titouh/tamazight-kabyle-text", "cat": "tamazight", "license": "Open Community", "ext": (".parquet", ".txt", ".jsonl", ".csv"), "max_files": 10},
    {"repo": "Tamazight-NLP/TAWNZA_TIFINAGH_ARABIC_DATASET", "cat": "tamazight", "license": "CC-BY-4.0", "ext": (".parquet", ".csv", ".tsv", ".json"), "max_files": 10},
    {"repo": "taqbaylit/kabyle-verbs", "cat": "tamazight", "license": "CC-BY-4.0", "ext": (".parquet", ".json", ".jsonl", ".csv", ".tsv"), "max_files": 25},
    {"repo": "Tamazight-NLP/1002-Amazigh-Proverbs", "cat": "tamazight", "license": "Open Research", "ext": (".parquet", ".csv", ".tsv", ".json"), "max_files": 10},
    {"repo": "Agurzil-Amazigh/tafsut-lexique-mathematiques-kabyle", "cat": "tamazight", "license": "CC-BY-4.0", "ext": (".parquet", ".csv", ".tsv", ".json", ".jsonl"), "max_files": 10},
    {"repo": "Tamazight/Tamazight-Verbs", "cat": "tamazight", "license": "Apache-2.0", "ext": (".parquet", ".csv", ".json"), "max_files": 10},
    {"repo": "Tamazight/Countries_en_zgh", "cat": "tamazight", "license": "Apache-2.0", "ext": (".parquet", ".csv", ".json"), "max_files": 10},
]

# Wikipedia categories (CC-BY-SA 4.0) for Algerian Encyclopedia coverage
WIKI_TARGETS: List[Tuple[str, str, int]] = [
    # Arabic Wikipedia
    ("ar", "تصنيف:ولايات الجزائر", 100),
    ("ar", "تصنيف:مدن الجزائر", 180),
    ("ar", "تصنيف:تاريخ الجزائر", 160),
    ("ar", "تصنيف:ثورة التحرير الجزائرية", 160),
    ("ar", "تصنيف:جغرافيا الجزائر", 120),
    ("ar", "تصنيف:ثقافة جزائرية", 140),
    ("ar", "تصنيف:مطبخ جزائري", 120),
    ("ar", "تصنيف:اقتصاد الجزائر", 120),
    ("ar", "تصنيف:قانون الجزائر", 80),
    ("ar", "تصنيف:جامعات الجزائر", 100),
    ("ar", "تصنيف:موسيقى جزائرية", 100),
    ("ar", "تصنيف:أدب جزائري", 100),
    ("ar", "تصنيف:معالم أثرية في الجزائر", 120),
    ("ar", "تصنيف:السياحة في الجزائر", 100),
    ("ar", "تصنيف:النقل في الجزائر", 80),
    ("ar", "تصنيف:الزراعة في الجزائر", 80),
    ("ar", "تصنيف:الرياضة في الجزائر", 100),
    ("ar", "تصنيف:التعليم في الجزائر", 80),
    ("ar", "تصنيف:الصحة في الجزائر", 60),
    ("ar", "تصنيف:مساجد الجزائر", 100),
    ("ar", "تصنيف:الحدائق الوطنية في الجزائر", 50),
    # Kabyle Wikipedia (massive native Amazigh encyclopedia!)
    ("kab", "Taggayt:Lezzayer", 200),
    ("kab", "Taggayt:Timdinin n Lezzayer", 200),
    ("kab", "Taggayt:Tigezmiyin n Lezzayer", 150),
    ("kab", "Taggayt:Amezruy n Lezzayer", 150),
    # French Wikipedia (Algerian institutions, wilayas, law, economy, heritage)
    ("fr", "Catégorie:Wilaya d'Algérie", 80),
    ("fr", "Catégorie:Droit en Algérie", 100),
    ("fr", "Catégorie:Économie en Algérie", 100),
    ("fr", "Catégorie:Gastronomie algérienne", 100),
    ("fr", "Catégorie:Parc national en Algérie", 40),
    ("fr", "Catégorie:Patrimoine mondial en Algérie", 40),
    ("fr", "Catégorie:Histoire de l'Algérie", 120),
    ("fr", "Catégorie:Culture algérienne", 120),
]


def _make_session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": "darja-nlp-kit-open-collector/3.0 (https://github.com/test-bit-sys/darja-nlp-kit; MIT)"})
    return s


def _download_file(session: requests.Session, url: str, dst: Path, expected_size: Optional[int] = None) -> Dict[str, Any]:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        cur_sz = dst.stat().st_size
        if (expected_size is not None and cur_sz == expected_size) or (expected_size is None and cur_sz > 0):
            return {"path": str(dst), "bytes": cur_sz, "status": "cached"}
    tmp = dst.with_suffix(dst.suffix + ".part")
    for attempt in range(4):
        try:
            with requests.get(
                url,
                stream=True,
                timeout=120,
                headers={"User-Agent": session.headers.get("User-Agent", "darja-nlp-kit/3.0"), "Connection": "close"},
            ) as resp:
                if resp.status_code != 200:
                    return {"path": str(dst), "bytes": 0, "status": f"http_{resp.status_code}"}
                total_hdr = resp.headers.get("Content-Length")
                is_enc = bool(resp.headers.get("Content-Encoding"))
                exp = expected_size if expected_size is not None else (
                    int(total_hdr) if (total_hdr and total_hdr.isdigit() and not is_enc) else None
                )
                written = 0
                with open(tmp, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=1024 * 256):
                        if chunk:
                            f.write(chunk)
                            written += len(chunk)
                if exp is not None and written != exp:
                    raise IOError(f"Incomplete {written} != {exp}")
            tmp.replace(dst)
            return {"path": str(dst), "bytes": written, "status": "downloaded"}
        except Exception as exc:
            if attempt == 3:
                if tmp.exists():
                    tmp.unlink(missing_ok=True)
                return {"path": str(dst), "bytes": 0, "status": f"err:{exc}"}
            time.sleep(2 * (attempt + 1))
    return {"path": str(dst), "bytes": 0, "status": "failed"}


def collect_geoalgeria(out_dir: Path) -> Dict[str, Any]:
    print("\n=== [PILLAR 1] Collecting GeoAlgeria FULL (MIT License — 44 JSON files) ===", flush=True)
    geo_dir = out_dir / "geoalgeria_full"
    geo_dir.mkdir(parents=True, exist_ok=True)
    results: Dict[str, Any] = {}
    tot_b = 0

    def fetch_one(item: Tuple[str, str]) -> Tuple[str, Dict[str, Any]]:
        slug, rel = item
        s = _make_session()
        res = _download_file(s, f"{GEO_BASE}/{rel}", geo_dir / f"{slug}.json")
        return slug, res

    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(fetch_one, it) for it in GEOALGERIA_FULL_FILES]
        for fut in as_completed(futs):
            slug, res = fut.result()
            results[slug] = res
            tot_b += int(res.get("bytes", 0))
            print(f"  [GEO] {slug:30s} -> {res['status']:10s} ({res['bytes']/1024:8.1f} KB)", flush=True)

    print(f"[PILLAR 1 DONE] GeoAlgeria total: {tot_b/(1024*1024):.2f} MB", flush=True)
    return {"bytes": tot_b, "files": results}


def collect_github_repos(out_dir: Path) -> Dict[str, Any]:
    print("\n=== [PILLAR 2] Collecting Open Algerian GitHub Data Repos ===", flush=True)
    s = _make_session()
    results: Dict[str, Any] = {}
    tot_b = 0

    for item in GITHUB_OPEN_REPOS:
        dst = out_dir / item["cat"] / item["name"]
        res = _download_file(s, item["url"], dst)
        res["license"] = item["license"]
        results[item["name"]] = res
        tot_b += int(res.get("bytes", 0))
        print(f"  [GH] {item['name']:38s} -> {res['status']:10s} ({res['bytes']/1024:7.1f} KB)", flush=True)

    # Also fetch all Markdown files from monaam/plf-2027-dz (Algerian Finance Law text)
    try:
        tr = s.get("https://api.github.com/repos/monaam/plf-2027-dz/git/trees/main?recursive=1", timeout=20)
        if tr.status_code == 200:
            plf_dir = out_dir / "law_official" / "plf_2027_dz"
            md_files = [x["path"] for x in tr.json().get("tree", []) if x["path"].startswith("text/") and x["path"].endswith(".md")]
            for rel in md_files:
                url = f"https://raw.githubusercontent.com/monaam/plf-2027-dz/main/{urllib.parse.quote(rel)}"
                dst = plf_dir / Path(rel).name
                res = _download_file(s, url, dst)
                results[f"plf_2027/{Path(rel).name}"] = res
                tot_b += int(res.get("bytes", 0))
                print(f"  [GH] plf_2027/{Path(rel).name:29s} -> {res['status']:10s} ({res['bytes']/1024:7.1f} KB)", flush=True)
    except Exception as exc:
        print(f"  [WARN] plf-2027-dz skipped: {exc}", flush=True)

    print(f"[PILLAR 2 DONE] GitHub Open Repos total: {tot_b/(1024*1024):.2f} MB", flush=True)
    return {"bytes": tot_b, "files": results}


def collect_hf_datasets(out_dir: Path, max_repo_mb: float = 1200.0) -> Dict[str, Any]:
    print("\n=== [PILLAR 3] Collecting Massive Open HuggingFace Algerian Datasets ===", flush=True)
    s = _make_session()
    results: Dict[str, Any] = {}
    tot_b = 0

    for spec in MEGA_HF_SPECS:
        repo = spec["repo"]
        slug = repo.replace("/", "__")
        sibs = []
        for list_try in range(3):
            try:
                r = s.get(f"https://huggingface.co/api/datasets/{repo}?blobs=true", timeout=25)
                if r.status_code == 200:
                    sibs = r.json().get("siblings", [])
                    break
                time.sleep(2 * (list_try + 1))
            except Exception as exc:
                if list_try == 2:
                    print(f"  [HF] SKIP {repo} ({exc})", flush=True)
                else:
                    time.sleep(2 * (list_try + 1))
        if not sibs:
            continue

        exts = spec.get("ext", (".parquet", ".jsonl", ".json", ".csv", ".tsv"))
        excl = tuple(spec.get("exclude_substr", ()))
        wanted = [
            {"path": x["rfilename"], "size": x.get("size")}
            for x in sibs
            if x.get("rfilename")
            and not x["rfilename"].startswith(".")
            and x["rfilename"].lower().endswith(exts)
            and "readme" not in x["rfilename"].lower()
            and not any(ex in x["rfilename"].lower() for ex in excl)
        ]
        wanted.sort(key=lambda x: x["path"])
        max_files = int(spec.get("max_files", 15))
        cap_mb = float(spec.get("max_mb", max_repo_mb))

        repo_dir = out_dir / spec["cat"] / slug
        repo_b = 0
        repo_files = []
        for fmeta in wanted[:max_files]:
            f_mb = (fmeta.get("size") or 0) / (1024 * 1024)
            if repo_b / (1024 * 1024) + f_mb > cap_mb and repo_files:
                break
            rel = fmeta["path"]
            url = f"https://huggingface.co/datasets/{repo}/resolve/main/{urllib.parse.quote(rel)}"
            dst = repo_dir / rel
            res = _download_file(s, url, dst, expected_size=fmeta.get("size"))
            repo_files.append({"file": rel, **res})
            repo_b += int(res.get("bytes", 0))
            tot_b += int(res.get("bytes", 0))
            print(f"  [HF] {repo:48s} | {rel[-34:]:34s} -> {res['status']:10s} ({res['bytes']/1024/1024:6.2f} MB)", flush=True)

        results[repo] = {"category": spec["cat"], "license": spec["license"], "bytes": repo_b, "files": len(repo_files)}

    print(f"[PILLAR 3 DONE] HuggingFace Mega total: {tot_b/(1024*1024):.2f} MB", flush=True)
    return {"bytes": tot_b, "datasets": results}


def collect_wikipedia_algeria(out_dir: Path, max_per_lang: int = 1200) -> Dict[str, Any]:
    print("\n=== [PILLAR 4] Collecting Algerian Wikipedia Encyclopedia (AR + KAB + FR, CC-BY-SA 4.0) ===", flush=True)
    wiki_dir = out_dir / "wikipedia_algeria"
    wiki_dir.mkdir(parents=True, exist_ok=True)
    s = _make_session()

    titles_by_lang: Dict[str, Dict[str, str]] = {"ar": {}, "kab": {}, "fr": {}}

    # 1. Discover page titles per Algerian category via official Wikimedia API
    for lang, cat_title, limit in WIKI_TARGETS:
        api = f"https://{lang}.wikipedia.org/w/api.php"
        cmcontinue = None
        collected = 0
        while collected < limit and len(titles_by_lang[lang]) < max_per_lang:
            params: Dict[str, Any] = {
                "action": "query",
                "list": "categorymembers",
                "cmtitle": cat_title,
                "cmtype": "page",
                "cmlimit": min(100, limit - collected),
                "format": "json",
            }
            if cmcontinue:
                params["cmcontinue"] = cmcontinue
            try:
                r = s.get(api, params=params, timeout=20)
                if r.status_code != 200:
                    break
                data = r.json()
            except Exception:
                break
            members = data.get("query", {}).get("categorymembers", [])
            if not members:
                break
            for m in members:
                t = m.get("title", "")
                if t and ":" not in t and t not in titles_by_lang[lang]:
                    titles_by_lang[lang][t] = cat_title
                    collected += 1
                    if len(titles_by_lang[lang]) >= max_per_lang:
                        break
            cmcontinue = data.get("continue", {}).get("cmcontinue")
            if not cmcontinue:
                break
            time.sleep(0.12)

    # Also grab general Kabyle Wikipedia articles (since kab.wikipedia is heavily Algerian/Amazigh!)
    try:
        api = "https://kab.wikipedia.org/w/api.php"
        apcontinue = None
        while len(titles_by_lang["kab"]) < max_per_lang:
            params = {"action": "query", "list": "allpages", "aplimit": 100, "apfilterredir": "nonredirects", "format": "json"}
            if apcontinue:
                params["apcontinue"] = apcontinue
            r = s.get(api, params=params, timeout=20)
            if r.status_code != 200:
                break
            data = r.json()
            pages = data.get("query", {}).get("allpages", [])
            if not pages:
                break
            for p in pages:
                t = p.get("title", "")
                if t and ":" not in t and t not in titles_by_lang["kab"]:
                    titles_by_lang["kab"][t] = "kab_wikipedia"
                    if len(titles_by_lang["kab"]) >= max_per_lang:
                        break
            apcontinue = data.get("continue", {}).get("apcontinue")
            if not apcontinue:
                break
            time.sleep(0.12)
    except Exception:
        pass

    stats: Dict[str, Any] = {}
    tot_b = 0

    for lang, title_map in titles_by_lang.items():
        out_jsonl = wiki_dir / f"wikipedia_{lang}_algeria.jsonl"
        existing_titles: Set[str] = set()
        if out_jsonl.exists():
            with open(out_jsonl, encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        try:
                            existing_titles.add(json.loads(line).get("title", ""))
                        except Exception:
                            pass

        to_fetch = [t for t in title_map.keys() if t not in existing_titles]
        print(f"  [WIKI:{lang}] Discovered {len(title_map)} titles ({len(existing_titles)} cached, {len(to_fetch)} to fetch)...", flush=True)
        api = f"https://{lang}.wikipedia.org/w/api.php"
        written = len(existing_titles)

        with open(out_jsonl, "a", encoding="utf-8") as fout:
            # Wikimedia extracts API allows up to 20 titles per batch when exintro=false isn't limited,
            # use exlimit=20 + exchars=4500 for clean high-signal encyclopedic text
            for i in range(0, len(to_fetch), 20):
                batch = to_fetch[i : i + 20]
                params = {
                    "action": "query",
                    "prop": "extracts|info",
                    "inprop": "url",
                    "exintro": 1,
                    "explaintext": 1,
                    "exchars": 2500,
                    "exlimit": len(batch),
                    "titles": "|".join(batch),
                    "redirects": 1,
                    "format": "json",
                }
                try:
                    r = s.get(api, params=params, timeout=25)
                    if r.status_code != 200:
                        time.sleep(1.0)
                        continue
                    pages = r.json().get("query", {}).get("pages", {})
                    for pid, pinfo in pages.items():
                        if str(pid).startswith("-"):
                            continue
                        title = str(pinfo.get("title") or "").strip()
                        extract = str(pinfo.get("extract") or "").strip()
                        url = str(pinfo.get("fullurl") or f"https://{lang}.wikipedia.org/wiki/{urllib.parse.quote(title)}")
                        if len(extract) >= 120:
                            rec = {
                                "lang": lang,
                                "title": title,
                                "category": title_map.get(title, "algeria"),
                                "url": url,
                                "license": "CC-BY-SA-4.0",
                                "text": extract,
                            }
                            fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
                            written += 1
                except Exception:
                    time.sleep(0.5)
                time.sleep(0.15)

        sz = out_jsonl.stat().st_size if out_jsonl.exists() else 0
        tot_b += sz
        stats[lang] = {"articles": written, "bytes": sz}
        print(f"  [WIKI:{lang}] Saved {written:,} articles ({sz/1024/1024:.2f} MB) -> {out_jsonl.name}", flush=True)

    print(f"[PILLAR 4 DONE] Wikipedia Algeria total: {tot_b/(1024*1024):.2f} MB", flush=True)
    return {"bytes": tot_b, "by_lang": stats}


def main() -> None:
    ap = argparse.ArgumentParser(description="Mega Open-Source Algerian Dataset Collector")
    ap.add_argument("--out-dir", type=Path, default=default_raw_dir())
    ap.add_argument("--pillars", nargs="+", default=["geoalgeria", "github", "hf", "wiki"], choices=["geoalgeria", "github", "hf", "wiki"])
    ap.add_argument("--wiki-max", type=int, default=1200, help="Max Wikipedia articles per language")
    args = ap.parse_args()

    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest: Dict[str, Any] = {"out_dir": str(out_dir), "pillars": {}}

    if "geoalgeria" in args.pillars:
        manifest["pillars"]["geoalgeria"] = collect_geoalgeria(out_dir)
    if "github" in args.pillars:
        manifest["pillars"]["github"] = collect_github_repos(out_dir)
    if "hf" in args.pillars:
        manifest["pillars"]["hf"] = collect_hf_datasets(out_dir)
    if "wiki" in args.pillars:
        manifest["pillars"]["wiki"] = collect_wikipedia_algeria(out_dir, max_per_lang=args.wiki_max)

    mpath = out_dir / "mega_collection_manifest.json"
    mpath.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    tot_mb = sum(p.get("bytes", 0) for p in manifest["pillars"].values()) / (1024 * 1024)
    print(f"\n[MEGA COLLECTOR COMPLETE] Total collected/verified: {tot_mb:.2f} MB -> {mpath}", flush=True)


if __name__ == "__main__":
    main()
