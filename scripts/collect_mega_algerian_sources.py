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
        "cat": "ecommerce_geo",
        "name": "algeria_cod_shipping_tariff_69.json",
        "license": "CC0-1.0 (hartemyaakoub/algeria-cod-shipping-tariff)",
        "url": "https://raw.githubusercontent.com/hartemyaakoub/algeria-cod-shipping-tariff/main/tariff.json",
    },
    {
        "cat": "education",
        "name": "kuliya_universities.json",
        "license": "MIT (dzcode-io/kuliya)",
        "url": "https://raw.githubusercontent.com/dzcode-io/kuliya/main/python/src/kulya_python/data.json",
    },
    {
        "cat": "education",
        "name": "dz_univ_filieres.json",
        "license": "MIT (dibabdelkrimyt98/json-files-data-algeria)",
        "url": "https://raw.githubusercontent.com/dibabdelkrimyt98/json-files-data-algeria/main/filieres.json",
    },
    {
        "cat": "education",
        "name": "dz_univ_residences.json",
        "license": "MIT (dibabdelkrimyt98/json-files-data-algeria)",
        "url": "https://raw.githubusercontent.com/dibabdelkrimyt98/json-files-data-algeria/main/residences_univ.json",
    },
    {
        "cat": "education",
        "name": "dz_univ_list.json",
        "license": "MIT (dibabdelkrimyt98/json-files-data-algeria)",
        "url": "https://raw.githubusercontent.com/dibabdelkrimyt98/json-files-data-algeria/main/universites.json",
    },
    {
        "cat": "economy_business",
        "name": "cnrc_activities_2026.csv",
        "license": "CC-BY-4.0 (UpGrowth-dz/algeria-open-data)",
        "url": "https://raw.githubusercontent.com/UpGrowth-dz/algeria-open-data/main/data/cnrc-2026.csv",
    },
    {
        "cat": "economy_business",
        "name": "anae_auto_entrepreneur_2026.csv",
        "license": "CC-BY-4.0 (UpGrowth-dz/algeria-open-data)",
        "url": "https://raw.githubusercontent.com/UpGrowth-dz/algeria-open-data/main/data/anae-2026.csv",
    },
    {
        "cat": "law_official",
        "name": "jo_ref_index.json",
        "license": "CC-BY-4.0 (UpGrowth-dz/algeria-open-data)",
        "url": "https://raw.githubusercontent.com/UpGrowth-dz/algeria-open-data/main/data/jo-ref-index.json",
    },
    {
        "cat": "law_official",
        "name": "journal_officiel_archive.csv",
        "license": "CC-BY-4.0 (UpGrowth-dz/algeria-open-data)",
        "url": "https://raw.githubusercontent.com/UpGrowth-dz/algeria-open-data/main/data/journal-officiel-archive.csv",
    },
    {
        "cat": "economy_business",
        "name": "algeria_plan_comptable_scf.csv",
        "license": "MIT (DZOpenSource/open-datasets)",
        "url": "https://raw.githubusercontent.com/DZOpenSource/open-datasets/master/plan_comptable/plan_comptable_fr.csv",
    },
    {
        "cat": "real_estate",
        "name": "algeria_rent_landlord_rules_2026.csv",
        "license": "CC-BY-4.0 (izirento/izirento-algeria-rent-index)",
        "url": "https://raw.githubusercontent.com/izirento/izirento-algeria-rent-index/main/algeria_rent_landlord_rules_2026.csv",
    },
]

# Massive high-value HuggingFace Algerian & Tamazight datasets (v4 — 44+ verified open repos)
MEGA_HF_SPECS: List[Dict[str, Any]] = [
    # Academic & Scientific (CERIST ASJP)
    {"repo": "DarjaCore/asjp-cerist", "cat": "science_academic", "license": "ASJP Open Research", "ext": (".parquet", ".jsonl", ".json", ".csv"), "max_files": 20},
    # Massive Authentic Algerian Social / Forums / Telegram / Lahja (MIT & CC-BY-4.0)
    {"repo": "DarjaCore/algerian-darja-forum-posts", "cat": "forums", "license": "MIT", "ext": (".parquet",), "max_files": 10},
    {"repo": "DarjaCore/algerian-darja-sample", "cat": "conversations", "license": "MIT", "ext": (".parquet",), "max_files": 10},
    {"repo": "awras/lahja-dataset-v1", "cat": "darja_corpus", "license": "CC-BY-4.0", "ext": (".parquet",), "max_files": 10},
    {"repo": "awras/lahja-it-dataset-v1", "cat": "qa_corpus", "license": "CC-BY-4.0", "ext": (".parquet",), "max_files": 10},
    {"repo": "awras/algerian-english-translation-v1", "cat": "translation", "license": "CC-BY-4.0", "ext": (".parquet",), "max_files": 5},
    # Authentic Darja Corpora, Dictionaries, Dialect & Sentiment
    {"repo": "ayoubkirouane/Algerian-Darija", "cat": "darja_corpus", "license": "CC-BY-4.0", "ext": (".parquet", ".jsonl", ".csv", ".txt"), "max_files": 10},
    {"repo": "awras/algerian-darija-dictionary-v1", "cat": "lexicon", "license": "CC-BY-4.0", "ext": (".parquet", ".json", ".jsonl", ".csv"), "max_files": 10},
    {"repo": "touati-kamel/TinyStories-Algerian-Darija", "cat": "darja_stories", "license": "MIT", "ext": (".parquet", ".jsonl", ".json", ".csv"), "max_files": 40},
    {"repo": "nasrellahkharroubi/DarijaDZ_SA", "cat": "sentiment", "license": "CC-BY-4.0", "ext": (".jsonl", ".parquet", ".csv"), "max_files": 5},
    {"repo": "ashabrawy/did-Algiers", "cat": "darja_corpus", "license": "Open Research", "ext": (".parquet", ".csv", ".jsonl"), "max_files": 5},
    {"repo": "Marwan237/algerian-darija-corpus-samples", "cat": "darja_corpus", "license": "MIT", "ext": (".jsonl", ".parquet", ".csv"), "max_files": 5},
    {"repo": "asce3/darja-english", "cat": "translation", "license": "Open Research", "ext": (".parquet", ".jsonl", ".json", ".csv"), "max_files": 10},
    {"repo": "asce3/darja-to-english", "cat": "translation", "license": "Open Research", "ext": (".parquet", ".jsonl", ".json", ".csv"), "max_files": 10},
    # Arabizi Transliteration & Comparable Corpora
    {"repo": "akhanafer/arabic-to-arabizi", "cat": "arabizi", "license": "CC-BY-4.0", "ext": (".parquet", ".csv", ".jsonl"), "max_files": 5},
    {"repo": "elkababi2/Darija-Text-Ar-Arabizi", "cat": "arabizi", "license": "Open Research", "ext": (".parquet", ".csv", ".jsonl"), "max_files": 10},
    {"repo": "arbml/comparable_arabizi", "cat": "arabizi", "license": "Open Research", "ext": (".parquet", ".csv", ".jsonl"), "max_files": 5},
    # Algerian Real Estate, Cars, Training, Pharma & E-commerce
    {"repo": "callioua/algerian-real-estate", "cat": "real_estate", "license": "Open Community", "ext": (".parquet", ".csv", ".jsonl"), "max_files": 10},
    {"repo": "81melody/algerian-cars-realestate-search-dataset", "cat": "real_estate", "license": "Apache-2.0", "ext": (".jsonl", ".json", ".parquet"), "max_files": 5},
    {"repo": "81melody/algerian-realestate-intent", "cat": "real_estate", "license": "Apache-2.0", "ext": (".json", ".jsonl", ".parquet"), "max_files": 5},
    {"repo": "tkawen/algeria-training-catalogue", "cat": "education", "license": "CC-BY-4.0", "ext": (".jsonl", ".csv", ".parquet"), "max_files": 5},
    {"repo": "tkawen/algeria-cod-shipping-tariff", "cat": "ecommerce_geo", "license": "CC0-1.0", "ext": (".json", ".csv"), "max_files": 5},
    {"repo": "tkawen/algerian-drug-nomenclature", "cat": "medical_pharma", "license": "CC-BY-4.0", "ext": (".csv", ".json", ".parquet"), "max_files": 5},
    {"repo": "khadidjabahfir/Drug_rehab_algerian_dialect_QandA", "cat": "medical_qa", "license": "Apache-2.0", "ext": (".csv", ".jsonl", ".parquet"), "max_files": 5},
    # Held-out Algerian Benchmarks (for strict 13-gram decontamination & Phase 2 LLM eval!)
    {"repo": "algerian-nlp/DziriEval", "cat": "qa_eval", "license": "MIT", "ext": (".jsonl", ".json", ".parquet"), "max_files": 5},
    {"repo": "tkawen/algeriabench", "cat": "qa_eval", "license": "CC-BY-4.0", "ext": (".jsonl", ".json", ".parquet"), "max_files": 5},
    # Massive Algerian Law IR & Updated Statutory Codes
    {"repo": "justicedao/ipfs_algeria_laws_ir", "cat": "law_official", "license": "Open Legal Data", "ext": (".parquet", ".jsonl", ".json", ".csv"), "exclude_substr": ("postings", "vocab", "meta"), "max_files": 25, "max_mb": 140},
    {"repo": "zeynou09/traffic_law_v2", "cat": "law_qa", "license": "MIT", "ext": (".parquet", ".json", ".csv"), "max_files": 5},
    {"repo": "zeynou09/family_law_v3", "cat": "law_qa", "license": "MIT", "ext": (".parquet", ".json", ".csv"), "max_files": 5},
    # Official World Bank / WFP / UNESCO / FAOSTAT / Ports / Health Indicators for Algeria
    {"repo": "electricsheepafrica/africa-world-bank-combined-indicators-for-algeria", "cat": "economy_macro", "license": "CC-BY-4.0", "ext": (".parquet", ".json"), "max_files": 5},
    {"repo": "electricsheepafrica/africa-wfp-food-prices-for-algeria", "cat": "economy_macro", "license": "CC-BY-4.0", "ext": (".parquet", ".json"), "max_files": 5},
    {"repo": "electricsheepafrica/africa-unesco-data-for-algeria", "cat": "economy_macro", "license": "CC-BY-4.0", "ext": (".parquet", ".json"), "max_files": 5},
    {"repo": "electricsheepafrica/africa-faostat-food-security-indicators-for-algeria", "cat": "economy_macro", "license": "CC-BY-4.0", "ext": (".parquet", ".json"), "max_files": 5},
    {"repo": "electricsheepafrica/africa-ports-algeria", "cat": "economy_macro", "license": "Open Data", "ext": (".parquet", ".json"), "max_files": 5},
    {"repo": "electricsheepafrica/africa-health-facilities-algeria", "cat": "economy_macro", "license": "Open Data", "ext": (".parquet", ".json"), "max_files": 5},
    # Massive Tamazight / Kabyle / Tamasheq / Tifinagh Corpora (UMMTO, HCA, UBouira, Full Wiki, Taqbaylit, TAWNZA)
    {"repo": "Hillal-titouh/tamazight-kabyle-text", "cat": "tamazight", "license": "Open Community", "ext": (".parquet", ".txt", ".jsonl", ".csv"), "max_files": 10},
    {"repo": "ffatty/plaintext-wikipedia-full-kabyle", "cat": "tamazight", "license": "CC-BY-SA-4.0", "ext": (".parquet", ".json"), "max_files": 10},
    {"repo": "Imsidag-community/kabyle-corpus-ummto", "cat": "tamazight", "license": "CC-BY-SA-4.0", "ext": (".parquet", ".json"), "max_files": 10},
    {"repo": "Imsidag-community/kabyle-corpus-hca", "cat": "tamazight", "license": "CC-BY-SA-4.0", "ext": (".parquet", ".json"), "max_files": 10},
    {"repo": "Imsidag-community/kabyle-corpus-ubouira", "cat": "tamazight", "license": "CC-BY-SA-4.0", "ext": (".parquet", ".json"), "max_files": 10},
    {"repo": "taqbaylit/kabyle-corpus", "cat": "tamazight", "license": "MIT", "ext": (".jsonl", ".txt", ".parquet"), "max_files": 5},
    {"repo": "taqbaylit/tatoeba-en-kab", "cat": "tamazight", "license": "CC0-1.0", "ext": (".parquet",), "max_files": 5},
    {"repo": "taqbaylit/kabyle-english-TM", "cat": "tamazight", "license": "CC-BY-4.0", "ext": (".parquet",), "max_files": 5},
    {"repo": "taqbaylit/kabyle-toponyms", "cat": "tamazight", "license": "ODbL", "ext": (".parquet",), "max_files": 5},
    {"repo": "taqbaylit/kab-en-toponyms-sentences", "cat": "tamazight", "license": "MIT", "ext": (".jsonl", ".parquet"), "max_files": 5},
    {"repo": "taqbaylit/Kabyle_Road_Traffic_Code", "cat": "tamazight", "license": "CC-BY-SA-4.0", "ext": (".csv", ".jsonl"), "max_files": 5},
    {"repo": "taqbaylit/kabyle-named-entities", "cat": "tamazight", "license": "CC-BY-4.0", "ext": (".tsv", ".csv", ".jsonl"), "max_files": 5},
    {"repo": "Tamazight-NLP/TAWNZA_TIFINAGH_ARABIC_DATASET", "cat": "tamazight", "license": "CC-BY-4.0", "ext": (".parquet", ".csv", ".tsv", ".json"), "max_files": 10},
    {"repo": "taqbaylit/kabyle-verbs", "cat": "tamazight", "license": "CC-BY-4.0", "ext": (".parquet", ".json", ".jsonl", ".csv", ".tsv"), "max_files": 25},
    {"repo": "Tamazight-NLP/1002-Amazigh-Proverbs", "cat": "tamazight", "license": "Open Research", "ext": (".parquet", ".csv", ".tsv", ".json"), "max_files": 10},
    {"repo": "Agurzil-Amazigh/tafsut-lexique-mathematiques-kabyle", "cat": "tamazight", "license": "CC-BY-4.0", "ext": (".parquet", ".csv", ".tsv", ".json", ".jsonl"), "max_files": 10},
    {"repo": "Tamazight/Tamazight-Verbs", "cat": "tamazight", "license": "Apache-2.0", "ext": (".parquet", ".csv", ".json"), "max_files": 10},
    {"repo": "Tamazight/Countries_en_zgh", "cat": "tamazight", "license": "Apache-2.0", "ext": (".parquet", ".csv", ".json"), "max_files": 10},
    {"repo": "Tamazight-NLP/NLLB-Seed_Tamasheq-Tifinagh-Script", "cat": "tamazight", "license": "CC-BY-SA-4.0", "ext": (".csv", ".tsv", ".parquet"), "max_files": 5},
    {"repo": "Tamazight-NLP/NLLB-Seed_Tamasheq-Latin-Script", "cat": "tamazight", "license": "CC-BY-SA-4.0", "ext": (".csv", ".tsv", ".parquet"), "max_files": 5},
    {"repo": "Tamazight-NLP/Pontoon-Translations", "cat": "tamazight", "license": "MPL-2.0", "ext": (".tsv", ".csv", ".parquet"), "max_files": 6},
    {"repo": "Tamazight-NLP/translatewiki", "cat": "tamazight", "license": "CC-BY-3.0", "ext": (".csv", ".tsv", ".parquet"), "max_files": 8},
    {"repo": "Tamazight-NLP/IRCAM-CORPUS", "cat": "tamazight", "license": "CC", "ext": (".txt", ".jsonl", ".parquet"), "max_files": 60},
    {"repo": "abdelhaqueidali/Kabyle-Latin-to-Tifinagh-Parallel-Corpus", "cat": "tamazight", "license": "CC-BY-2.0", "ext": (".tsv", ".csv", ".parquet"), "max_files": 5},
    {"repo": "tamazightdev/tamazight-ar-en-fr", "cat": "tamazight", "license": "MIT", "ext": (".jsonl", ".parquet"), "max_files": 4, "max_mb": 600},
    {"repo": "michsethowusu/kabyle-emotions-corpus", "cat": "tamazight", "license": "MIT", "ext": (".parquet",), "max_files": 3},
    {"repo": "michsethowusu/kabyle-sentiments-corpus", "cat": "tamazight", "license": "MIT", "ext": (".parquet",), "max_files": 3},
]

# Wikipedia categories (CC-BY-SA 4.0) for Algerian Encyclopedia coverage (AR + KAB + FR + EN)
WIKI_TARGETS: List[Tuple[str, str, int]] = [
    # Arabic Wikipedia (deep multi-domain Algeria coverage)
    ("ar", "تصنيف:ولايات الجزائر", 100),
    ("ar", "تصنيف:مدن الجزائر", 250),
    ("ar", "تصنيف:تاريخ الجزائر", 220),
    ("ar", "تصنيف:ثورة التحرير الجزائرية", 220),
    ("ar", "تصنيف:أعلام الجزائر", 200),
    ("ar", "تصنيف:كتاب جزائريون", 180),
    ("ar", "تصنيف:شعراء جزائريون", 120),
    ("ar", "تصنيف:علماء جزائريون", 150),
    ("ar", "تصنيف:جغرافيا الجزائر", 160),
    ("ar", "تصنيف:جبال الجزائر", 100),
    ("ar", "تصنيف:أنهار الجزائر", 80),
    ("ar", "تصنيف:ثقافة جزائرية", 180),
    ("ar", "تصنيف:مطبخ جزائري", 150),
    ("ar", "تصنيف:اقتصاد الجزائر", 160),
    ("ar", "تصنيف:شركات جزائرية", 150),
    ("ar", "تصنيف:بنوك الجزائر", 60),
    ("ar", "تصنيف:قانون الجزائر", 100),
    ("ar", "تصنيف:سياسة الجزائر", 120),
    ("ar", "تصنيف:جامعات الجزائر", 120),
    ("ar", "تصنيف:موسيقى جزائرية", 150),
    ("ar", "تصنيف:أدب جزائري", 140),
    ("ar", "تصنيف:سينما جزائرية", 100),
    ("ar", "تصنيف:معالم أثرية في الجزائر", 150),
    ("ar", "تصنيف:السياحة في الجزائر", 120),
    ("ar", "تصنيف:النقل في الجزائر", 100),
    ("ar", "تصنيف:الزراعة في الجزائر", 100),
    ("ar", "تصنيف:الطاقة في الجزائر", 80),
    ("ar", "تصنيف:الرياضة في الجزائر", 150),
    ("ar", "تصنيف:أندية كرة قدم في الجزائر", 120),
    ("ar", "تصنيف:التعليم في الجزائر", 100),
    ("ar", "تصنيف:الصحة في الجزائر", 80),
    ("ar", "تصنيف:مساجد الجزائر", 120),
    ("ar", "تصنيف:الحدائق الوطنية في الجزائر", 60),
    ("ar", "تصنيف:لغات الجزائر", 60),
    # Kabyle Wikipedia (native Amazigh encyclopedia!)
    ("kab", "Taggayt:Lezzayer", 250),
    ("kab", "Taggayt:Timdinin n Lezzayer", 250),
    ("kab", "Taggayt:Tigezmiyin n Lezzayer", 200),
    ("kab", "Taggayt:Amezruy n Lezzayer", 200),
    # French Wikipedia (Algerian institutions, wilayas, law, economy, heritage, science)
    ("fr", "Catégorie:Wilaya d'Algérie", 80),
    ("fr", "Catégorie:Commune en Algérie", 250),
    ("fr", "Catégorie:Droit en Algérie", 150),
    ("fr", "Catégorie:Économie en Algérie", 150),
    ("fr", "Catégorie:Entreprise ayant son siège en Algérie", 180),
    ("fr", "Catégorie:Gastronomie algérienne", 120),
    ("fr", "Catégorie:Parc national en Algérie", 40),
    ("fr", "Catégorie:Patrimoine mondial en Algérie", 40),
    ("fr", "Catégorie:Histoire de l'Algérie", 200),
    ("fr", "Catégorie:Guerre d'Algérie", 180),
    ("fr", "Catégorie:Culture algérienne", 180),
    ("fr", "Catégorie:Musique algérienne", 150),
    ("fr", "Catégorie:Université en Algérie", 100),
    ("fr", "Catégorie:Transport en Algérie", 120),
    ("fr", "Catégorie:Énergie en Algérie", 80),
    ("fr", "Catégorie:Sport en Algérie", 120),
    # English Wikipedia (global cross-lingual Algeria knowledge!)
    ("en", "Category:Provinces of Algeria", 80),
    ("en", "Category:Cities in Algeria", 160),
    ("en", "Category:History of Algeria", 160),
    ("en", "Category:Algerian War", 120),
    ("en", "Category:Economy of Algeria", 120),
    ("en", "Category:Companies of Algeria", 140),
    ("en", "Category:Algerian culture", 140),
    ("en", "Category:Algerian cuisine", 100),
    ("en", "Category:Music of Algeria", 100),
    ("en", "Category:Universities in Algeria", 100),
    ("en", "Category:Geography of Algeria", 120),
    ("en", "Category:Law of Algeria", 80),
    ("en", "Category:Transport in Algeria", 100),
    ("en", "Category:World Heritage Sites in Algeria", 40),
    ("en", "Category:Berber languages", 60),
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


def collect_wikipedia_algeria(out_dir: Path, max_per_lang: int = 2600) -> Dict[str, Any]:
    print("\n=== [PILLAR 4] Collecting Algerian Wikipedia Encyclopedia (AR + KAB + FR + EN, CC-BY-SA 4.0) ===", flush=True)
    wiki_dir = out_dir / "wikipedia_algeria"
    wiki_dir.mkdir(parents=True, exist_ok=True)
    s = _make_session()

    titles_by_lang: Dict[str, Dict[str, str]] = {"ar": {}, "kab": {}, "fr": {}, "en": {}}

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


def collect_wikidata_algeria(out_dir: Path) -> Dict[str, Any]:
    """Collect CC0 structured Algerian Knowledge Graph entities from Wikidata SPARQL."""
    print("\n=== [PILLAR 5] Collecting Structured Algerian Entities from Wikidata (CC0 Public Domain) ===", flush=True)
    wd_dir = out_dir / "wikidata_algeria"
    wd_dir.mkdir(parents=True, exist_ok=True)
    out_jsonl = wd_dir / "wikidata_algeria_entities.jsonl"
    if out_jsonl.exists() and out_jsonl.stat().st_size > 200_000:
        cnt = sum(1 for _ in open(out_jsonl, "rb"))
        print(f"  [WD] Cached {cnt:,} Wikidata Algerian entities ({out_jsonl.stat().st_size/1024/1024:.2f} MB)", flush=True)
        return {"bytes": out_jsonl.stat().st_size, "entities": cnt}

    endpoint = "https://query.wikidata.org/sparql"
    headers = {
        "User-Agent": "darja-nlp-kit-open-collector/4.0 (https://github.com/test-bit-sys/darja-nlp-kit; MIT)",
        "Accept": "application/sparql-results+json",
    }
    queries = [
        ("algerian_people", """
SELECT DISTINCT ?item ?labelAr ?labelFr ?labelEn ?descAr ?descFr ?occLabel WHERE {
  ?item wdt:P31 wd:Q5 ; wdt:P27 wd:Q262 .
  OPTIONAL { ?item rdfs:label ?labelAr . FILTER(LANG(?labelAr)="ar") }
  OPTIONAL { ?item rdfs:label ?labelFr . FILTER(LANG(?labelFr)="fr") }
  OPTIONAL { ?item rdfs:label ?labelEn . FILTER(LANG(?labelEn)="en") }
  OPTIONAL { ?item schema:description ?descAr . FILTER(LANG(?descAr)="ar") }
  OPTIONAL { ?item schema:description ?descFr . FILTER(LANG(?descFr)="fr") }
  OPTIONAL { ?item wdt:P106 ?occ . ?occ rdfs:label ?occLabel . FILTER(LANG(?occLabel)="fr") }
  FILTER(BOUND(?labelAr) || BOUND(?labelFr))
} LIMIT 3500
"""),
        ("algerian_places_heritage", """
SELECT DISTINCT ?item ?labelAr ?labelFr ?labelEn ?descAr ?descFr ?typeLabel ?coord WHERE {
  ?item wdt:P17 wd:Q262 ; wdt:P31 ?type .
  VALUES ?type { wd:Q515 wd:Q3957 wd:Q8502 wd:Q4022 wd:Q46169 wd:Q33506 wd:Q483110 wd:Q3918 wd:Q16917 wd:Q32815 wd:Q839954 wd:Q23413 wd:Q1248784 wd:Q55488 wd:Q44782 }
  OPTIONAL { ?item rdfs:label ?labelAr . FILTER(LANG(?labelAr)="ar") }
  OPTIONAL { ?item rdfs:label ?labelFr . FILTER(LANG(?labelFr)="fr") }
  OPTIONAL { ?item rdfs:label ?labelEn . FILTER(LANG(?labelEn)="en") }
  OPTIONAL { ?item schema:description ?descAr . FILTER(LANG(?descAr)="ar") }
  OPTIONAL { ?item schema:description ?descFr . FILTER(LANG(?descFr)="fr") }
  OPTIONAL { ?type rdfs:label ?typeLabel . FILTER(LANG(?typeLabel)="en") }
  OPTIONAL { ?item wdt:P625 ?coord . }
  FILTER(BOUND(?labelAr) || BOUND(?labelFr))
} LIMIT 4000
"""),
        ("algerian_orgs_companies_clubs", """
SELECT DISTINCT ?item ?labelAr ?labelFr ?labelEn ?descAr ?descFr ?typeLabel WHERE {
  ?item wdt:P17 wd:Q262 ; wdt:P31 ?type .
  VALUES ?type { wd:Q4830453 wd:Q783794 wd:Q476028 wd:Q11032 wd:Q15265344 wd:Q2001305 wd:Q31855 wd:Q3918 wd:Q7278 }
  OPTIONAL { ?item rdfs:label ?labelAr . FILTER(LANG(?labelAr)="ar") }
  OPTIONAL { ?item rdfs:label ?labelFr . FILTER(LANG(?labelFr)="fr") }
  OPTIONAL { ?item rdfs:label ?labelEn . FILTER(LANG(?labelEn)="en") }
  OPTIONAL { ?item schema:description ?descAr . FILTER(LANG(?descAr)="ar") }
  OPTIONAL { ?item schema:description ?descFr . FILTER(LANG(?descFr)="fr") }
  OPTIONAL { ?type rdfs:label ?typeLabel . FILTER(LANG(?typeLabel)="en") }
  FILTER(BOUND(?labelAr) || BOUND(?labelFr))
} LIMIT 3000
"""),
    ]

    seen_qids: Set[str] = set()
    rows: List[Dict[str, Any]] = []
    for cat_name, sparql in queries:
        try:
            r = requests.get(endpoint, params={"query": sparql}, headers=headers, timeout=55)
            if r.status_code != 200:
                print(f"  [WD] {cat_name}: HTTP {r.status_code}", flush=True)
                continue
            bindings = r.json().get("results", {}).get("bindings", [])
            added_q = 0
            for b in bindings:
                uri = b.get("item", {}).get("value", "")
                qid = uri.rsplit("/", 1)[-1]
                if not qid or qid in seen_qids:
                    continue
                seen_qids.add(qid)
                rec = {
                    "qid": qid,
                    "category": cat_name,
                    "label_ar": b.get("labelAr", {}).get("value", ""),
                    "label_fr": b.get("labelFr", {}).get("value", ""),
                    "label_en": b.get("labelEn", {}).get("value", ""),
                    "desc_ar": b.get("descAr", {}).get("value", ""),
                    "desc_fr": b.get("descFr", {}).get("value", ""),
                    "type_or_occ": b.get("typeLabel", {}).get("value", "") or b.get("occLabel", {}).get("value", ""),
                    "coord": b.get("coord", {}).get("value", ""),
                }
                rows.append(rec)
                added_q += 1
            print(f"  [WD] {cat_name:32s} -> +{added_q:,} CC0 entities", flush=True)
            time.sleep(1.5)
        except Exception as exc:
            print(f"  [WD] {cat_name} WARN: {exc}", flush=True)

    with open(out_jsonl, "w", encoding="utf-8") as fout:
        for r in rows:
            fout.write(json.dumps(r, ensure_ascii=False) + "\n")
    sz = out_jsonl.stat().st_size if out_jsonl.exists() else 0
    print(f"[PILLAR 5 DONE] Wikidata Algeria total: {len(rows):,} entities ({sz/1024/1024:.2f} MB)", flush=True)
    return {"bytes": sz, "entities": len(rows)}


def main() -> None:
    ap = argparse.ArgumentParser(description="Mega Open-Source Algerian Dataset Collector")
    ap.add_argument("--out-dir", type=Path, default=default_raw_dir())
    ap.add_argument("--pillars", nargs="+", default=["geoalgeria", "github", "hf", "wiki", "wikidata"], choices=["geoalgeria", "github", "hf", "wiki", "wikidata"])
    ap.add_argument("--wiki-max", type=int, default=2600, help="Max Wikipedia articles per language")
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
    if "wikidata" in args.pillars:
        manifest["pillars"]["wikidata"] = collect_wikidata_algeria(out_dir)

    mpath = out_dir / "mega_collection_manifest.json"
    mpath.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    tot_mb = sum(p.get("bytes", 0) for p in manifest["pillars"].values()) / (1024 * 1024)
    print(f"\n[MEGA COLLECTOR COMPLETE] Total collected/verified: {tot_mb:.2f} MB -> {mpath}", flush=True)


if __name__ == "__main__":
    main()
