<div align="center">
  <a href="https://test-bit-sys.github.io/darja-nlp-kit/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/test-bit-sys/darja-nlp-kit/main/assets/logo-dark.png?v=6" />
      <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/test-bit-sys/darja-nlp-kit/main/assets/logo.png?v=6" />
      <img src="https://raw.githubusercontent.com/test-bit-sys/darja-nlp-kit/main/assets/logo.png?v=6" alt="darja-nlp-kit logo" width="185" />
    </picture>
  </a>
  <h1>darja-nlp-kit <code>v0.1.0</code></h1>
  <p><strong>Algeria's Open-Source Sovereign NLP Engine, Knowledge Lake & AI Data Factory (Python & TypeScript • Zero Dependencies)</strong></p>

  <p>
    <a href="https://github.com/test-bit-sys/darja-nlp-kit/actions/workflows/ci.yml"><img src="https://github.com/test-bit-sys/darja-nlp-kit/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
    <a href="https://test-bit-sys.github.io/darja-nlp-kit/"><img src="https://img.shields.io/badge/Live_Demo-Interactive_Studio-10b981.svg" alt="Live Demo" /></a>
    <a href="#"><img src="https://img.shields.io/badge/version-v0.1.0-0A6847.svg" alt="Version 0.1.0" /></a>
    <a href="#"><img src="https://img.shields.io/badge/dependencies-0-brightgreen.svg" alt="Zero Dependencies" /></a>
    <a href="#"><img src="https://img.shields.io/badge/MCP_Tools-27-1B4980.svg" alt="27 MCP Tools" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License: MIT" /></a>
  </p>
  <p>
    <strong><a href="https://test-bit-sys.github.io/darja-nlp-kit/">Try the Live Interactive Playground & 69-Wilaya Challenge &rarr;</a></strong>
  </p>
</div>

Zero-dependency, dual-language (**Python & TypeScript**) **Deterministic Algerian NLP Engine, Sovereign Knowledge Lake, 69-Wilaya Data Collection Engine & MCP Toolbelt** for **Algerian Darja, Tamazight (Tifinagh) & Algerian Society**.

Built as the open foundation for Algerian developers, e-commerce COD automation, Law 18-07 privacy compliance, and training sovereign Algerian LLMs (`DzQwen-7B`: `CPT → SFT → DPO`): **27 synchronized core datasets** (`4.83 MB`), **27 OpenAI/MCP AI tools** (100% Python & TypeScript parity), **346,062 indexed Algerian Knowledge Lake records** (`SQLite FTS5 + DarjaPhonex + RRF`, `579.15 MB`, 16 canonical domains), **3.67M+ decontaminated Parquet AI training rows (~136.4M tokens)**, **Live 69-Wilaya Data Collection Engine (`DzCrowd` + Cloudflare D1 Worker + GitHub Auto-Validator)**, **Phase 2 `DzQwen-7B` QLoRA/DPO Training & Eval Kit**, and **311 passing tests** (158 Python + 153 TypeScript).

## Why `darja-nlp-kit` When ChatGPT / Gemini Already Understand Darja?

> **`darja-nlp-kit` is NOT a replacement for LLMs — it is the deterministic Algerian guardrail, zero-cost pre-processor, and verified MCP toolbelt that sits IN FRONT OF and ALONGSIDE any LLM.**

Testing an LLM on one casual sentence in a chat window is easy. Running a real Algerian production app (e-commerce COD, customer support, citizen portal, fintech) is completely different:

| Production Reality in Algeria | Raw Cloud LLM Alone | `darja-nlp-kit` (Standalone or + LLM via MCP) |
|---|---|---|
| **Cost at 100K messages/month** | `$60–$300+/mo` (requires USD card) | **`$0.00`** offline on CPU (cuts LLM API bills by 70–90%) |
| **Algerian Law 18-07 (PII Privacy)** | Sends raw phones, names & CCP/RIP to foreign servers | **Redacts PII locally** before any cloud call (`redact_pii`) |
| **69 Wilayas (Law 26-06: 59–69)** | Frequently hallucinates 48 or 58 wilayas | **100% deterministic**: all 69 wilayas + 1,541 communes + postal codes |
| **Algérie Poste CCP/RIP Keys** | Cannot reliably verify Modulo-97 checksums | **Exact mathematical Modulo-97 validation** (`compute_rip_key`) |
| **COD Delivery & Retour Shield** | Free-text guesses, misses fake phones & stop-desks | **Ready JSON** for Yalidine/ZR/Maystro/Guepex + **650 real GeoAlgeria Stop-Desks** + fake-phone risk score |
| **Doro / Centimes / Sarcasm** | Often confuses `300 alf` (`3,000` vs `300,000 DZD`) & sarcasm | **Exact currency math** + **Sarcasm Guard** (`detect_sarcasm`) |
| **Offline / Edge / Open Data** | Requires internet, closed weights & datasets | **Works 100% offline** (Browser/PWA/Server) + **MIT Open Knowledge** for training sovereign Algerian AI |

Run the live 10-check proof locally anytime: `python scripts/prove_why_not_just_llm.py`

## Features

- **Algerian E-Commerce COD Order Extractor + BaridiMob Scam Guard (`extract_order_payload` / `extractOrderPayload`)** — Turns messy WhatsApp/Instagram Darja messages into validated, carrier-ready JSON payloads for **Yalidine, ZR Express, Maystro, and Guepex**, complete with completeness scoring, fake-phone/retour risk flags, **BaridiMob/Edahabia OTP & PIN phishing shield (`SCAM_PHISHING_SIGNAL`)**, fractional Darja currency math (`3 ملاين ونص` → `35,000 DZD`, `مليون وربع` → `12,500 DZD`, `نص مليار` → `5,000,000 DZD`), wilaya-by-number extraction (`الولاية رقم 69`), and matching against **650 real GeoAlgeria Stop-Desks**
- **130 Algerian Administrative Procedures & Required Documents (`lookup_procedure`, `get_required_documents`)** — Interactive document checklists, exact fiscal stamps/fees (`fees_dzd`), official `.gov.dz` portals, and Darja guides across 11 life categories (CNIB, Passport, Carte Grise, Casier B3, Minha ANEM, CNRC, ANAE Auto-Entrepreneur, G12/G50 Tax, Frédha, AAPI, INAPI, ONDA, ANPDP 18-07, NIC.DZ, AADL 3, Chifa, Campus France, MAE Auth, Schengen Visa, CCR, Baccalauréat/PROGRES, LPP/LPA, Import/Customs...)
- **76 Algerian Legal & Citizen-Rights Guides (`lookup_algerian_law`)** — Grounded Algerian references across 9 legal domains: Labor Law (`90-11`, `23-02`, `23-08`), Family Law (`05-02`), Traffic Code, E-Commerce (`18-05`), Consumer Protection (`09-03`), Personal Data (`18-07` & `25-11`), Cybercrime (`09-04`), Investment (`22-18`), Public Procurement (`23-12`), Auto-Entrepreneur (`22-23`), Tenancy/Rent (`07-05`), 69-Wilaya Reform (`26-06`), Islamic Finance (`BA 20-02`), Housing/Civil Code, Criminal Procedure, Health (`18-11`), Media (`23-14`), and Tax/Customs
- **Algerian Knowledge Lake v4 (`AlgerianKnowledgeLake`, `search_knowledge_lake` / `searchKnowledgeLake`, `lake-search`)** — Zero-dependency **SQLite FTS5 BM25 + DarjaPhonex (`1.83M` phonetic keys) + Darja Synonym Expansion + Weighted Reciprocal Rank Fusion (RRF)** engine indexing **346,062 structured Algerian records** (`579.15 MB` DB) across **all 69/69 wilayas & 16 clean canonical domains**: all 44 MIT GeoAlgeria datasets (`84,469`), **110,000 PII-scrubbed Algerian real estate listings & Law 07-05 rent rules**, **67,815 legal records** (Civil Code + Constitution + PLF-2027 + `54,920` JORADP passages + `5,288` JO 1962–2026 archive + Traffic/Family QA), **24,078 health & pharma records** (`4,627` MIPH medicines + `6,168` OSM health facilities + GeoAlgeria clinics/pharmacies/hospitals), **21,503 ASJP CERIST Algerian scientific papers**, **16,532 economy/business records** (`2,136` CNRC 2026 codes + `1,564` ANAE 2026 Auto-Entrepreneur codes + `641` SCF accounting + `2,263` World Bank indicators + `72` maritime port-year stats), **6,788 Wikidata CC0 Algerian entities**, **9,434 Wikipedia Algeria articles** (AR/KAB/FR/EN + Full Kabyle Wikipedia), **69-wilaya CC0 COD shipping tariffs**, ONOU university residences & filières, `dzcode-io/kuliya`, `dzship` (`102` couriers), Awras Darija Dictionary (`4,636`), and **31,745 Tamazight/Kabyle/Tifinagh entries** (`8,849` Amazigh toponyms, `6,166` Kabyle verb conjugations, Kabyle Road Traffic Code, 1,002 proverbs, Tafsut math, DGLAI, AmaWar) — sub-20ms queries with near-zero RAM ([OPEN_SOURCES.md](OPEN_SOURCES.md))
- **Unified Sovereign AI Data Factory v4 (`scripts/dz_algorithms.py` & `scripts/build_ai_training_factory.py`)** — Production data-engineering pipeline combining **Constant-RAM Bloom-Banded MinHash LSH** (`256 MB` fixed RAM, 64-perm `16×4` bands, `k=2` bitsets; caught `281,965` near-dups & `822,038` exact dups), **13-gram Benchmark Decontamination** (against `18,519` held-out eval items across **12 benchmarks** incl. `DziriEval` & `AlgeriaBench`; removed `1,820` contaminated items), **Law 18-07 PII Scrubber** (`8,209` PII spans redacted), **Algerian Dialect Purity & Translationese/MT Quarantine Gate** (quarantined `398,014` MT-slop, `17,775` Moroccan Darija, `7,647` Mashriqi, `75,298` truncated medical rows), **16-Domain Auto-Classifier**, and **Curriculum-Sorted ZSTD Sharded Parquet** (`2,607,683` Pretrain ~96.57M tokens + `220,257` Gold/Silver SFT ~21.52M tokens incl. `75,444` `awras/lahja-it`, `9,877` Real-Estate Intent, `3,700` CNRC/ANAE business & `1,917` MCP 27-tool trajectories + `1,706` Contrastive Gold DPO + `845,317` Parallel pairs = **3,674,963 clean rows / ~136.4M tokens**)
- **Phase 2 Sovereign Algerian LLM Training & Eval Kit (`DzQwen-7B`)** — Complete pipeline turning the Parquet Factory into Qwen2.5-7B ChatML CPT/SFT/DPO datasets (`scripts/prepare_qwen_training_mix.py`), ready-to-run Unsloth/TRL QLoRA & DPO trainer (`examples/fine_tune_dzqwen_qlora.py`), and unified Algerian LLM evaluation harness (`scripts/eval_dz_llm.py` covering `DziriEval`, `AlgeriaBench`, `darja-blindspot-eval`, 69-wilaya/RIP anti-hallucination, COD extraction, and Law 18-07 PII compliance — `8/8 = 100%` offline deterministic baseline)
- **Unified Wilaya Knowledge Graph & RRF Super-RAG (`get_wilaya_profile`, `unified_algerian_query`)** — Single-call grounded profile for any of the **69/69 wilayas** uniting communes (`1,541`), landmarks (`108` covering all 69 wilayas), COD stop-desks (`650`), universities (`171`), ANEM agencies (`331`), airports (`36`), bus stations (`74`), banks (`21`), emergency & USSD codes (`31`), official portals (`32`), plus live `KnowledgeLake` multi-sector summary and **Weighted RRF** fusion across all knowledge layers
- **180 Curated Darja Verbs + 8-Pronoun Morphological Conjugator (`lookup_darja_verb`, `conjugate_darja_verb`)** — Exact + rule-based conjugation across all 8 Algerian pronouns (`أنا..هوما`), past/present/imperative, and circumfix `ما...ش` negation
- **Algerian History, Figures, Geography, 6-Region Dialect Atlas & Medical Darja (`search_algerian_encyclopedia`, `translate_regional_darja`)** — **36 historical milestones**, **46 iconic Algerian figures**, **25 geography/economy/energy/water/mining guides**, **70 cross-regional dialect comparisons**, **60 medical Darja terms**, **42 Algerian Traditions (11 UNESCO)**, **85 Proverbs**, **108 Landmarks (69/69 wilayas)**, **52 Dishes**, **156 Multi-Variety Tamazight/Tifinagh terms** (all 5 Algerian varieties: Kabyle, Chaoui, Mozabite, Chenoui, Tamasheq/Targui), **66 Algerian Institutions**, **45 Football Clubs**, **141 Franco-Darja**, **122 Slang**, and **25 integrated Algerian open-source projects**
- **Algerian Sarcasm Guard (`detect_sarcasm` / `detectSarcasm`)** — Catches ironic Darja praise-then-failure patterns (`يعطيكم الصحة خليتونا نستناو شهر 😂`) with zero false positives on mixed/positive reviews

- **Structured 10-Class Algerian NER & PII Redaction (`extract_ner` / `extractNer`, `redact_pii` / `redactPii`)** — Extracts character-span entities for `PERSON` (`algerian_names.json` from Dzirinames + DZNS), `LOCATION` (69 wilayas & 1,541 communes with `DarjaPhonex` fuzzy fallback), `ORGANIZATION` (agencies, banks, telecoms, carriers incl. proclitics like `لموبيليس`), `VEHICLE_PLATE`, `REAL_ESTATE`, `LAW_ARTICLE`, `POSTAL_ACCOUNT` (CCP/RIP/RIB), `PHONE`, `PRICE_DZD` (`doro`/`melyoun`/`مليار`), and `QUANTITY`, plus in-place PII redaction (`[PHONE]`, `[POSTAL_ACCOUNT]`, `[VEHICLE_PLATE]`, `[PERSON]`)
- **10-Class Algerian Emotion Classifier (`analyze_emotion` / `analyzeEmotion`)** — Zero-dependency TF-IDF logistic model (`data/emotion_model.json`, Twifil Plutchik 10 classes: `NEUTRAL`, `JOY`, `SADNESS`, `ANGER`, `OPTIMISM`, `LOVE`, `DISGUST`, `SURPRISE`, `FEAR`, `TRUST`) with **Arabizi shadow feature bridging** + bilingual Darja/Arabizi/emoji cues (**`10/10 = 100%`** golden suite; **`61.03%`** acc / **`0.3413`** Macro-F1 on held-out `dziribert_test_emotion.csv`)
- **DarjaPhonex Cross-Script Phonetic Hashing (`darja_phonetic_key`, `darja_similarity`, `fuzzy_match_term`)** — Maps Arabic script, Arabizi (`2/3/5/7/8/9`), and French loanwords into a unified consonant skeleton with Damerau-Levenshtein similarity for typo-tolerant matching (`babl ouad` $\leftrightarrow$ `Bab El Oued`, `بزاف` $\leftrightarrow$ `bezzaf`)
- **Token-Level Code-Switching Profiler (`profile_code_switching` / `profileCodeSwitching`)** — Per-token script & language tagging across `DARJA_AR`, `ARABIC`, `DARJA_ARABIZI`, `FRENCH`, `ENGLISH`, and `TAMAZIGHT` with matrix language detection and Code-Switching Index (`CSI`)
- **Unified Ergonomic Pipeline (`DarjaPipeline` & `analyze()`)** — Run normalization, bidirectional Arabizi transliteration, hybrid ML sentiment, 10-class emotion, hybrid intent, dialect, code-switching profile, entities & NER, escalation, de-obfuscated moderation, cultural analysis, and natural replies in one customizable call with fluent `.extendLexicon()`, `.addStopwords()`, `.addProfanity()`, `.addDialogueRule()`, and batch support
- **Zero-Dependency Custom Classifier (`DarjaClassifier` v2)** — Built-in Naive Bayes with optional **IDF weighting (`use_tfidf`)**, **stratified K-fold `cross_validate` / `crossValidate`**, **log-odds `top_features` / `topFeatures`**, per-class `confusion_matrix`, incremental `partial_fit`, and JSON serialization interoperable between Python and Node.js
- **Stateful Multi-Turn Chat Session (`DarjaChat`)** — Turn-by-turn customer session that accumulates entities (wilayas, phones, quantities, colors, sizes, prices, payments, carriers), tracks detected script/dialect, detects human escalation, and prompts only for missing order slots
- **Hybrid 101.7K-Trained Sentiment v4.2 Engine + Built-In Benchmark** — Combines PMI/curated Darja lexicon rules (816 positive/negative entries, circumfix negation, double negation, intensifiers) with a **TF-IDF logistic classifier** (`data/sentiment_model.json` v4.2) trained leak-free on **101,728** authentic Algerian AR/FR/Arabizi samples (incl. `ADArabic-50K`, `DziriBERT`, `Algerian_sentiment`, and `DarijaDZ_SA`): **`76.67%`** hybrid (`460/600`, Macro-F1 **`0.7412`**) on `eval_benchmark.json`, **`79.10%`** on held-out `ADArabic-50K`, **`85.56%`** on `Algerian_sentiment`, and **`75.00%`** (`+12.5%` jump, **`100%`** Arabizi & **`87.5%`** Code-Switch) on held-out 6-register `darja-blindspot-eval` + hybrid **7-class Intent ML fallback** (`intent_model.json`, `91.53%` 5-fold CV)
- **Conversational Dialogue & KB Retrieval (`respondToDarja`)** — Authentic colloquial response engine (e.g., `wach ya khoy` $\rightarrow$ `We cv hamdoulah w nta kho? Koulchi mlih?`), automatic Arabic/Arabizi script parity, multiple personas (`casual`, `merchant`, `assistant`), `customRules`, and zero-dependency TF-IDF cosine retrieval over 599 grounded Algerian entries (`data/dialogue_kb.json` from `DziriAlign`, `DziriEval`, and e-commerce dialogues)
- **Content Moderation & De-Obfuscated Profanity Shield** — Filter and censor Algerian profanity (Arabic & Arabizi variants with obfuscation de-masking like `n*k` and `k.h.r.a`), severity grading (`low`, `medium`, `high`), and runtime `customTerms`
- **Algeria-Geo 69 Wilayas & 1,541 Communes** — 100% synchronized with [`algeria-geo`](https://github.com/test-bit-sys/algeria-geo), covering all 69 official Wilayas (Law 26-06 reform including 59–69: Aflou through El Abiodh Sidi Cheikh), 538 Dairas, and 1,541 Communes with fast pre-filtered + `DarjaPhonex` fallback extraction. Resolve any commune by Arabic/French name or **real Algérie Poste postal code** (`resolve_algerian_commune` / `resolveAlgerianCommune`)
- **Open-Source Knowledge Packs & Hybrid RAG** — `DarjaRAG` indexes curated Algerian guides + O(1) incremental token scoring with grounded `snippet` extraction and **auto-loads optional open-source packs** (`data/packs/pack_*_kb.json`) from open Algerian Law (907 statutory articles), Tamazight/Kabyle-French, Medical, Real-Estate NER, and ELNER datasets — gracefully ignored on clean CI checkouts
- **Bidirectional Arabizi Transliteration (`arabizi_to_arabic` & `arabic_to_arabizi`)** — Unify Arabic letter variants, strip diacritics, reduce elongation, preserve standalone prices/phones, transliterate Arabizi via **414** irregular overrides & 252 French whitelist safeguards, and convert Darja Arabic phrases (`ان شاء الله` $\rightarrow$ `nchallah`) back into natural Arabizi
- **Algerian Logistics, Operators & Darja Prices (`doro` / `melyoun` / `مليار`)** — Extract carriers (Yalidine, ZR Express, Maystro, Procolis, EMS, Kazitour, Guepex), delivery mode, phone operators with WhatsApp deep links, payments (BaridiMob, Edahabia, CCP, COD), quantities, attributes, and colloquial fractional currencies (`500 دورو` $\rightarrow$ 2,500 DZD, `3 ملاين ونص` $\rightarrow$ 35,000 DZD, `مليون وربع` $\rightarrow$ 12,500 DZD, `2 مليار و 500 مليون` $\rightarrow$ 25,000,000 DZD)
- **Regional Dialect & Cultural Society Pack** — Dialect regions (`WEST`, `EAST`, `CENTER`, `SOUTH`, `GENERAL_DARJA`), `franco_darja.json`, `memes.json`, `culture.json`, `slang.json`, plus `algerian_society.json` (Tamazight, institutions, universities, football clubs, holidays)
- **Live 69-Wilaya Data Collection Engine (`DzCrowd` + `deploy/crowd-worker/` + `.github/workflows/crowd-ingest.yml`)** — Production community data flywheel featuring a **69-Wilaya Leaderboard**, 12 gamified SFT & DPO A/B Battle quests across 10 categories (dialects, verbs, COD e-commerce, Tamazight/Tifinagh, traditions, sarcasm, admin/law), live **Law 18-07 PII redaction**, peer-verification voting, a ready-to-deploy free-tier **Cloudflare Workers + D1 SQLite API** (`100K req/day`), and an automated **GitHub Issues validator bot** (`scripts/ingest_crowd_issue.py`)
- **Zero-Dependency CLI, Microservice, 27 OpenAI/MCP Tools & DzCrowd** — Multi-threaded CORS-enabled REST API (`/api/analyze`, `/api/order`, `/api/procedures`, `/api/services`, `/api/law`, `/api/encyclopedia`, `/api/wilaya-profile/:code`, `/api/conjugate`, `/api/ask`, `/api/lake/search`, `/api/lake/stats`, `/api/lake/wilaya/:code`, `/api/ner`, `/api/emotion`, `/crowd`), **27 OpenAI & MCP Tools**, and CLI (`analyze`, `order`, `lake-search`, `lake-stats`, `normalize`, `arabizi`, `to-arabizi`, `ner`, `emotion`, `codeswitch`, `phonetic`, `parse`, `intent`, `escalation`, `sentiment`, `culture`, `commune`, `rip`, `holidays`, `crowd`, `eval`, `server`, `mcp`)

## Installation

### Python

```bash
# Instant 1-command install directly from GitHub (works immediately, zero extra dependencies)
pip install "git+https://github.com/test-bit-sys/darja-nlp-kit.git#subdirectory=packages/python"
```

Or from a local clone:
```bash
cd packages/python
pip install -e .
```

### AI Agent & MCP Server (1-Step Plug & Play)

After installing the Python package above, run the interactive Darja AI Agent or connect it directly to Claude Desktop, Cursor, VS Code, Windsurf, or Antigravity via the built-in zero-dependency **MCP server**:

```bash
# 1. Generate ready-to-paste MCP configuration for your AI client
darja-nlp agent-setup

# 2. Chat interactively in terminal (offline mode — no API key needed)
darja-nlp agent

# 3. Connect to OpenAI / Gemini / Groq / DeepSeek / local Ollama (uses stdlib urllib, zero extra packages)
darja-nlp agent --provider gemini --api-key YOUR_KEY
darja-nlp agent --provider ollama --model qwen2.5:7b

# 4. Run the built-in MCP stdio server
darja-nlp mcp
```

### TypeScript / JavaScript

```bash
git clone https://github.com/test-bit-sys/darja-nlp-kit.git
cd darja-nlp-kit/packages/js
npm install
npm run build
```

Or install from npm (once published):
```bash
npm install @dz-open-suite/darja-nlp-kit
```

### Data Sync

Both packages consume shared linguistic data from `/data`. Run the sync script after any data changes:

```bash
python scripts/sync_data.py
```

## API Reference

### `normalize(text, options?)`

Normalizes Algerian Darja text by unifying Arabic letter forms and cleaning noise.

**Transformations:**
- Alef variants (أ, إ, آ) to bare alef (ا)
- Ta marbuta (ة) to ha (ه)
- Alef maqsura (ى) to ya (ي)
- Strip tashkeel (diacritics) and tatweel (kashida)
- Reduce character elongation (بزاااااف to بزاف, haaaayel to hayel)
- Normalize whitespace and punctuation

**TypeScript:**
```typescript
import { normalize } from '@dz-open-suite/darja-nlp-kit';

normalize('بِسْمِ اللَّهِ');
// => 'بسم الله'

normalize('كتـــاب');
// => 'كتاب'

normalize('بزاااااف');
// => 'بزاف'

normalize('haaaayel');
// => 'hayel'
```

**Python:**
```python
from darja_nlp import normalize

normalize('بِسْمِ اللَّهِ')
# => 'بسم الله'

normalize('بزاااااف')
# => 'بزاف'
```

**Options:**

| Option | Type | Default | Description |
|---|---|---|---|
| `preserveTashkeel` / `preserve_tashkeel` | boolean | `false` | Keep Arabic diacritics |
| `preserveLength` / `preserve_length` | boolean | `false` | Keep character repetitions |

---

### `arabiziToArabic(text, options?)` / `arabizi_to_arabic(text, options?)`

Converts Arabizi (Latin-script Algerian Arabic) to Arabic script with smart code-switching awareness.

**Features:**
- French loanword preservation via whitelist + suffix heuristics (`-tion`, `-ment`, `-eur`, `-ique`)
- French words containing Arabizi digraphs (`achat`, `chambre`, `douche`, `marche`, `couleur`, `bouton`, `retour`, `choix`, `chargeur`, `compte`, `boutique`) are preserved intact
- Irregular Darja dictionary overrides (`slm`, `cv`, `nchallah`, `hamdoulah`, `2ana`)
- Digraph mappings applied before single characters (`ch`, `kh`, `gh`, `sh`, `ou`, `th`, `dh`)
- Context-sensitive number conversion (`3` to ع, `7` to ح, `9` to ق) only when adjacent to letters
- Standalone numbers (prices, phone numbers, postal codes) are preserved intact

**TypeScript:**
```typescript
import { arabiziToArabic } from '@dz-open-suite/darja-nlp-kit';

arabiziToArabic('Prix 2500 DA w livraison l 16');
// => 'Prix 2500 دا و livraison ل 16' (numbers 2500 and 16 preserved)

arabiziToArabic('2ana 9rib');
// => 'انا قريب'

arabiziToArabic('produit mli7 livraison rapide');
// => 'produit مليح livraison rapide' (French words preserved)

arabiziToArabic('slm cv?');
// => 'سلام صافا?'
```

**Python:**
```python
from darja_nlp import arabizi_to_arabic

arabizi_to_arabic('Prix 2500 DA w livraison l 16')
# => 'Prix 2500 دا و livraison ل 16'

arabizi_to_arabic('2ana 9rib')
# => 'انا قريب'
```

**Options:**

| Option | Type | Default | Description |
|---|---|---|---|
| `preserveFrench` / `preserve_french` | boolean | `true` | Keep detected French words intact |

---

### `tokenize(text)`

Tokenizes mixed Arabic/Latin text and detects Algerian circumfix negation patterns (`ما...ش` / `ma...ch`).

**TypeScript:**
```typescript
import { tokenize } from '@dz-open-suite/darja-nlp-kit';

const result = tokenize('مافهمتش الحاجة');
// result.tokens => ['مافهمتش', 'الحاجة']
// result.negations => [{ original: 'مافهمتش', root: 'فهمت', negated: true }]
```

**Python:**
```python
from darja_nlp import tokenize

result = tokenize('مافهمتش الحاجة')
# result.tokens => ['مافهمتش', 'الحاجة']
# result.negations[0].root => 'فهمت'
```

---

### `removeStopwords(text)` / `remove_stopwords(text)`

Removes Algerian Darja stopwords from text with support for common Arabic prefix stripping (`ال`, `ب`, `و`, `ل`). Handles both Arabic script and Arabizi.

**TypeScript:**
```typescript
import { removeStopwords, isStopword } from '@dz-open-suite/darja-nlp-kit';

isStopword('بالزربة');
// => true

removeStopwords('المنتوج هايل بالزربة');
// => 'المنتوج هايل'

removeStopwords('had produit ta3 hayel');
// => 'produit hayel'
```

**Python:**
```python
from darja_nlp import remove_stopwords, is_stopword

is_stopword('بالزربة')
# => True

remove_stopwords('المنتوج هايل بالزربة')
# => 'المنتوج هايل'
```

---

### `analyzeSentiment(text)` / `analyze_sentiment(text)`

Analyzes sentiment with support for negation inversion, double negation, intensifiers, Arabic prefixes, and code-switching.

**Returns:**

| Field | Type | Description |
|---|---|---|
| `score` | number | Aggregated score between -1.0 and +1.0 |
| `label` | string | `POSITIVE`, `NEGATIVE`, `NEUTRAL`, or `MIXED` |
| `positiveTokens` / `positive_tokens` | string[] | Words contributing positively |
| `negativeTokens` / `negative_tokens` | string[] | Words contributing negatively |
| `negated` | boolean | Whether negation was detected |

**TypeScript:**
```typescript
import { analyzeSentiment } from '@dz-open-suite/darja-nlp-kit';

// Double negation: properly inverts negative to POSITIVE
analyzeSentiment('ماشي عيان');
// => { score: 0.68, label: 'POSITIVE', positiveTokens: ['عيان'], negativeTokens: [], negated: true }

analyzeSentiment('machi 3ayan');
// => { score: 0.68, label: 'POSITIVE', positiveTokens: ['3ayan'], negativeTokens: [], negated: true }

// Prefix support on nouns and adjectives
analyzeSentiment('المنتوج هايل');
// => { score: 0.9, label: 'POSITIVE', positiveTokens: ['هايل'], negativeTokens: [], negated: false }

// Intensifier scaling
analyzeSentiment('هايل بزاف');
// => { score: 0.9, label: 'POSITIVE', ... }

// Mixed reviews
analyzeSentiment('هايل بصح غالي');
// => { label: 'MIXED', positiveTokens: ['هايل'], negativeTokens: ['غالي'], ... }
```

**Python:**
```python
from darja_nlp import analyze_sentiment

result = analyze_sentiment('ماشي عيان')
# result.label == 'POSITIVE'
# result.score > 0
# result.negated == True

result = analyze_sentiment('المنتوج هايل')
# result.label == 'POSITIVE'
# result.score == 0.9
```

---

### `extractEntities(text)` / `extract_entities(text)`

Extracts Algerian entities:
- **Wilayas (69 Provinces) & 550+ Communes**: Matches by postal codes (`16`, `31`, `w16`), Arabic/French names (`الجزائر`, `Alger`, `بوسعادة`), popular aliases (`البهجة`, `الباهية`, `سيرتا`), and **550+ major Algerian communes** (e.g. `Rouiba`, `El Eulma`, `Ain El Turk`, `Hassi Messaoud`) which automatically resolve to their parent Wilaya with a `commune` property. Fully compliant with Law 26-06.
- **Payment Methods**: `BARIDIMOB`, `EDAHABIA` (البطاقة الذهبية), `CCP`, `COD` (الدفع عند الاستلام).
- **Compound Colloquial Prices**: Accurately parses compound Algerian centimes and dinars:
  - `زوج ملاين و خمسمية الف` / `2 mlayen w 500 alf` $\rightarrow$ 25,000 DZD
  - `زوج ملاين و خمسين الف` $\rightarrow$ 20,500 DZD
  - `مليون و ميتين الف` $\rightarrow$ 12,000 DZD
- **Delivery Carriers & Modes**: `YALIDINE`, `ZR_EXPRESS`, `MAYSTRO`, `PROCOLIS`, `EMS`, `KAZITOUR`, `GUEPEX`, plus `STOP_DESK` (استلام من المكتب) vs `HOME_DELIVERY` (توصيل للدار).
- **Phone Numbers**: Normalizes mobile/landline numbers (`05xx`, `06xx`, `07xx`, `+213`, `00213`) to standard 10-digit format.

**TypeScript:**
```typescript
import { extractEntities } from '@dz-open-suite/darja-nlp-kit';

const res = extractEntities('livrili l Rouiba b 2 mlayen w 500 alf b yalidine stop desk num: 0555123456');
// res.wilayas => [{ code: 16, codeStr: '16', nameAr: 'الجزائر', nameFr: 'Alger', commune: 'Rouiba', matchedText: 'Rouiba' }]
// res.prices => [{ raw: '2 mlayen w 500 alf', amount: 25000, currency: 'DZD' }]
// res.deliveries => [{ company: 'YALIDINE', label: 'Yalidine Express (ياليدين)', matchedText: 'yalidine' }]
// res.deliveryMode => { mode: 'STOP_DESK', label: 'Stop Desk (استلام من المكتب)' }
// res.phones => [{ raw: '0555123456', normalized: '0555123456' }]
```

**Python:**
```python
from darja_nlp import extract_entities

res = extract_entities('livrili l Rouiba b 2 mlayen w 500 alf b yalidine stop desk num: 0555123456')
# res.wilayas[0].code == 16
# res.wilayas[0].commune == 'Rouiba'
# res.prices[0].amount == 25000.0
# res.deliveries[0].company == 'YALIDINE'
# res.delivery_mode.mode == 'STOP_DESK'
# res.phones[0].normalized == '0555123456'
```

### Commune & Postal Resolution — all 1,541 communes

`extract_entities(...)` resolves **all 1,541 Algerian communes** (Arabic, French/ASCII, and attached-directional `لـ` forms such as *لباب الوادي*). For direct lookups, `resolve_algerian_commune` / `resolveAlgerianCommune` resolve a commune by name or a real Algérie Poste postal code, and `resolve_wilaya` accepts commune names and postal codes:

**Python:**
```python
from darja_nlp import resolve_algerian_commune, resolve_wilaya

resolve_algerian_commune("باب الوادي")
# { commune_name_fr: "Bab El Oued", wilaya_code: 16, postal_code: "16008", ... }

resolve_algerian_commune("31019")            # by postal code -> Mers El Kebir (Oran, 31)
resolve_wilaya("باب الوادي")["code"]          # 16
```

**TypeScript:**
```typescript
import { resolveAlgerianCommune, resolveWilaya } from '@dz-open-suite/darja-nlp-kit';

resolveAlgerianCommune('Bab El Oued');      // { commune_name_ar: 'باب الوادي', wilaya_code: 16, postal_code: '16008', ... }
resolveWilaya('31019')?.code;               // 31
```

---

### `identifyIntent(text)` / `identify_intent(text)`

Classifies the customer's operational intent in Algerian Arabic / Arabizi / French code-switching:
- `ORDER`: طلب شراء أو حجز (e.g. *حاب نكوموندي*, *rani baghi nchri*, *ابعثوهالي للدار*)
- `PRICE_INQUIRY`: استفسار عن السعر (e.g. *بشحال هادي*, *شحال السومة*, *bch7al*, *c combien*)
- `AVAILABILITY_INQUIRY`: استفسار عن توفر السلعة والكمية (e.g. *كاينة منها*, *مازالت ديسبو*, *fih stock*)
- `DELIVERY_INQUIRY`: استفسار عن التوصيل والشحن (e.g. *شحال ليفريزون*, *وقتاش تلحق*, *كاين توصيل للدار*)
- `COMPLAINT`: شكوى أو استرجاع (e.g. *سلعة مكسرة*, *حشيتوهالي*, *روتور*, *سلعة عيانة*)
- `GREETING`: تحية وتواصل (e.g. *السلام عليكم*, *واش راك خويا*, *salam*, *azul*)
- `UNKNOWN`: غير محدد

> **Inquiry guard:** bare intent verbs (*حاب، نحتاج، باغي*) paired with an inquiry marker (*نعرف، تفاصيل، كيفاش، kifach...*) and a delivery/price/availability inquiry do **not** prematurely classify as `ORDER` — unless a concrete purchase verb (*كوموندي، نشري، commander, acheter...*) is present.

**TypeScript:**
```typescript
import { identifyIntent } from '@dz-open-suite/darja-nlp-kit';

identifyIntent('سلام خاوتي حاب نكوموندي زوج حبات ابعثهالي للدار');
// => { intent: 'ORDER', confidence: 0.9, matchedKeywords: ['حاب', 'ابعثهالي'] }

identifyIntent('بشحال هاذي خاوة السومة تاعها؟');
// => { intent: 'PRICE_INQUIRY', confidence: 0.9, matchedKeywords: ['بشحال', 'السومة'] }
```

**Python:**
```python
from darja_nlp import identify_intent

res = identify_intent('سلام خاوتي حاب نكوموندي زوج حبات ابعثهالي للدار')
# res.intent == 'ORDER'
# res.confidence >= 0.8
```

---

### `detectDialect(text)` / `detect_dialect(text)`

Identifies regional Algerian dialect variants based on distinctive vocabulary:
- `WEST`: Oran, Tlemcen, Mostaganem (شوالا، شاكاين، غايا، باغي، حرز، درك، شراكم...)
- `EAST`: Constantine, Setif, Batna, Annaba (واشنهي، قداش، ياسر، ضرك، زي، باهي...)
- `CENTER`: Algiers, Blida, Tipaza, Boumerdes (واشنو، حكاية، دروك، هكدا، حوايج...)
- `SOUTH`: Adrar, Ghardaia, Ouargla, Bechar (واه، لاه، حتة...)
- `GENERAL_DARJA`: Neutral or common Algerian text

**TypeScript:**
```typescript
import { detectDialect } from '@dz-open-suite/darja-nlp-kit';

detectDialect('شوالا راك باغي خوية غايا؟');
// => { region: 'WEST', confidence: 0.9, detectedMarkers: ['شوالا', 'باغي', 'غايا'] }

detectDialect('واشنهي هادا قداش يدير ياسر باهي');
// => { region: 'EAST', confidence: 0.9, detectedMarkers: ['واشنهي', 'قداش', 'ياسر', 'باهي'] }
```

**Python:**
```python
from darja_nlp import detect_dialect

res = detect_dialect('شوالا راك باغي خوية غايا؟')
# res.region == 'WEST'
# res.confidence >= 0.9
```

## Data Files

All linguistic data lives in `/data` and is synced to both packages:

| File | Description |
|---|---|
| `wilayas.json` | All 69 Algerian Wilayas with Arabic/French names, codes, popular aliases, and commercial communes |
| `algerian_communes.json` | All **1,541 communes** across the 69 wilayas with Arabic/French/ASCII names, daira, and **real Algérie Poste postal codes** (merged open data: geoalgeria + riadh2002) |
| `dialects.json` | Dialect regions (WEST, EAST, CENTER, SOUTH, GENERAL_DARJA) with vocabulary markers, greetings, closure, and tone guides |
| `dialogues.json` | 100+ authentic multi-dialect Algerian customer-merchant dialogues across 7 intents and domains |
| `algerian_names.json` | Bilingual Algerian first names, surnames (Dzirinames + DZNS), and 47 curated Algerian organizations for NER |
| `sentiment_model.json` | 23,927-feature TF-IDF Logistic Sentiment v4 model trained on 56,933 filtered Algerian samples |
| `emotion_model.json` | 12,000-feature TF-IDF 10-class Twifil Emotion classifier (`JOY`, `SADNESS`, `ANGER`, `FEAR`, `LOVE`, `OPTIMISM`, `DISGUST`, `SURPRISE`, `TRUST`, `NEUTRAL`) |
| `intent_model.json` | 8,000-feature TF-IDF 7-class commerce intent fallback classifier (`91.69%` 5-fold CV) |
| `stopwords.json` | 592 categorized regional and general stopwords across 13 grammatical categories |
| `lexicon.json` | Algerian sentiment dictionary with 407 positive, 409 negative phrases, 33 negators, and 44 intensifiers |
| `arabizi_rules.json` | Transliteration rules, 252 French whitelist terms, and 377 irregular Darja overrides |
| `data/fine_tuning/` | Pre-exported AI training datasets: `alpaca_darja.json`, `sharegpt_darja.json`, `openai_finetune_darja.jsonl` |

### `getFewShotDialogues(region, intent, limit)` & Dialect Grounding

Retrieves real-world customer-merchant dialogues tailored to the customer's region and intent to anchor LLMs in authentic Algerian phrasing:

**TypeScript:**
```typescript
import { getFewShotDialogues, getDialectMetadata } from '@dz-open-suite/darja-nlp-kit';

// 1. Get regional metadata
const westInfo = getDialectMetadata('WEST');
// westInfo.name_ar => "لهجة الغرب الجزائري (الوهراني / التلمساني / المستغانمي)"

// 2. Retrieve authentic few-shot dialogues
const dialogues = getFewShotDialogues('WEST', 'ORDER', 2);
// dialogues[0].customerMessage => "خويا باغي نكوموندي زوج حبات كيت بلوتوث لوهران درك..."
// dialogues[0].merchantResponse => "مرحبا بيك خويا في وهران الباهية! زوج حبات نحسبهملك 4,400 دج..."
```

**Python:**
```python
from darja_nlp import get_few_shot_dialogues, get_dialect_metadata

# Retrieve real few-shot dialogues from the dataset
dialogues = get_few_shot_dialogues(region='EAST', intent='PRICE_INQUIRY', limit=2)
# dialogues[0]['customer_message'] -> "عيشك خويا قداش السومة تاع هاد لفيستا الكحلة؟"
# dialogues[0]['merchant_response'] -> "يعيشك خويا العزيز ومرحبا بيك! السومة تاع لفيستا راهي 6,800 دج..."
```

### LLM Fine-Tuning Pipeline (Alpaca, ShareGPT, OpenAI JSONL)

`darja-nlp-kit` provides ready-to-train datasets and fine-tuning scripts to train Llama-3, Mistral, Qwen, or OpenAI models on authentic Algerian Darja:

- **Alpaca Format**: `data/fine_tuning/alpaca_darja.json`
- **ShareGPT Format**: `data/fine_tuning/sharegpt_darja.json`
- **OpenAI Fine-Tuning**: `data/fine_tuning/openai_finetune_darja.jsonl`
- **Training Guide & Script**: `examples/fine_tune_llama_darja.py` (Unsloth & Hugging Face TRL SFTTrainer)

```bash
# Export or regenerate datasets
python scripts/export_datasets.py

# Run LoRA/QLoRA fine-tuning on Llama-3-8B
python examples/fine_tune_llama_darja.py
```

### `buildAgentContext(message)` & `formatAgentSystemPrompt(context)`

Empower AI models (GPT-4o, Claude, Gemini, Llama) to act as realistic Algerian customer representatives. Extracts grounded facts (exact DZD price, confirmed Wilaya, delivery carrier, phone) and generates a dialect-mirroring, tone-calibrated system prompt with zero hallucinations.

**Python:**
```python
from darja_nlp import build_agent_context, format_agent_system_prompt

# 1. Build structured ground-truth context
ctx = build_agent_context(
    "salam khoya hab nchrih b 2 mlayen l Constantine b yalidine stop desk. num: 0661234567"
)

# 2. Generate enriched system prompt for LLM
prompt = format_agent_system_prompt(ctx)
# -> Ready to be sent to OpenAI / Anthropic / Gemini API
```

**TypeScript:**
```typescript
import { buildAgentContext, formatAgentSystemPrompt } from '@dz-open-suite/darja-nlp-kit';

const ctx = buildAgentContext(
  'salam khoya hab nchrih b 2 mlayen l Constantine b yalidine stop desk. num: 0661234567'
);
const prompt = formatAgentSystemPrompt(ctx);
```

### `detectEscalation(text)` — Smart Human Escalation & Agent Handoff

Detects when an Algerian customer conversation requires human agent takeover, classifying urgency (`CRITICAL`, `HIGH`, `MEDIUM`, `NONE`) and reason (`LEGAL_THREAT`, `ANGRY_CUSTOMER`, `HUMAN_REQUESTED`, `DISPUTE`).

```typescript
import { detectEscalation } from '@dz-open-suite/darja-nlp-kit';

detectEscalation('سراقين حشيتوهالي رجعولي دراهمي');
// => {
//   needsEscalation: true,
//   urgency: 'HIGH',
//   reason: 'ANGRY_CUSTOMER',
//   matchedTriggers: ['سراقين', 'حشيتوهالي', 'رجعولي دراهمي'],
//   guideline: '⚠️ الزبون غاضب جداً ويتهم المتجر بسوء النية أو السرقة. يجب تدخل عون بشري...'
// }

detectEscalation('نشكي بيكم للعدالة ولابوليس');
// => { needsEscalation: true, urgency: 'CRITICAL', reason: 'LEGAL_THREAT', ... }
```

### `extractQuantities(text)` & `extractProductAttributes(text)`

Extracts colloquial Algerian quantities and product specifications (colors, clothing sizes XS-3XL, shoe sizes 35-48).

```typescript
import { extractQuantities, extractProductAttributes } from '@dz-open-suite/darja-nlp-kit';

extractQuantities('حاب زوج حبات و 3 شكاير و دوزينة');
// => [
//   { raw: 'زوج حبات', value: 2, unit: 'حبة' },
//   { raw: '3 شكاير', value: 3, unit: 'شكارة' },
//   { raw: 'دوزينة', value: 12, unit: 'دوزينة' }
// ]

extractProductAttributes('بيجاما كحلة وبيضا مقاس XL وبونتير 42');
// => {
//   colors: ['كحل / noir', 'بيض / blanc'],
//   sizes: ['XL', '42']
// }
```

### Telecom Operator Routing & WhatsApp Deep Links

Automatically classifies Algerian phone numbers by telecom operator and creates 1-click WhatsApp chat links:

```typescript
import { extractEntities } from '@dz-open-suite/darja-nlp-kit';

const res = extractEntities('اتصل بي على 0661234567');
// res.phones[0]:
// {
//   normalized: '0661234567',
//   operator: 'MOBILIS',
//   operatorLabel: 'Mobilis (موبيليس)',
//   formatted: '+213 661 23 45 67',
//   whatsappUrl: 'https://wa.me/213661234567'
// }
```

### `detectCulturalReferences(text)` — Proverbs, Memes, Landmarks, Gastronomy & Slang

Zero-dependency cultural and linguistic knowledge extraction. Detects classic proverbs, viral memes, historical landmarks/markets, traditional gastronomy dishes, and street/commercial slang expressions.

**Python:**
```python
from darja_nlp import detect_cultural_references

res = detect_cultural_references("طاح الحك وصاب غطاه ابعثلي رشتة عاصمية لباب الواد")
# res.has_cultural_reference -> True
# res.proverbs[0].canonical_name -> "طاح الحك وصاب غطاه"
# res.landmarks[0].canonical_name -> "ساحة الشهداء وباب الواد"
# res.gastronomy[0].canonical_name -> "الرشتة العاصمية"
# res.cultural_summary -> "أمثال شعبية: 'طاح الحك وصاب غطاه' | معالم وأسواق: 'ساحة الشهداء وباب الواد' | مأكولات جزائرية: 'الرشتة العاصمية'"
```

**TypeScript:**
```typescript
import { detectCulturalReferences } from '@dz-open-suite/darja-nlp-kit';

const res = detectCulturalReferences('تيكي تاكا يا خويا الكولي وصلني وسلعتكم كابا أصلية');
// res.hasCulturalReference -> true
// res.memesAndTrends[0].canonicalName -> 'تيكي تاكا'
// res.slangExpressions[0].canonicalName -> 'سلعة كابا'
```

### `DarjaPipeline` & `analyze(text)` — Unified Customizable Pipeline

Run full Algerian NLP analysis in one call, or configure a domain-specific pipeline with custom sentiment lexicons, stopwords, profanity filters, and dialogue rules.

**Python:**
```python
from darja_nlp import DarjaPipeline, analyze

# 1. One-line full analysis
report = analyze("salam kho hab nchri 2 hbat noir l wahran 0661234567")
print(report.intent.intent)                 # "ORDER"
print(report.entities.wilayas[0].name_ar)   # "وهران"
print(report.entities.phones[0].whatsapp_url)
print(report.reply.reply)                   # Authentic Arabizi order response

# 2. Custom e-commerce pipeline with batching
nlp = (
    DarjaPipeline(store_name="DzShop", persona="merchant")
    .extend_lexicon(positive={"ممتازجدا": 0.95}, negative={"كارثي": -0.9})
    .add_stopwords(["كلمةزايدة"])
    .add_profanity(["منبوذ"])
)
reports = nlp.analyze_batch(["wach ya khoy", "سلعة ممتازجدا"])
```

**TypeScript:**
```typescript
import { DarjaPipeline, analyze } from '@dz-open-suite/darja-nlp-kit';

const report = analyze('salam kho hab nchri 2 hbat noir l wahran 0661234567');
console.log(report.intent?.intent); // 'ORDER'

const nlp = new DarjaPipeline({ storeName: 'DzShop', persona: 'merchant' })
  .extendLexicon({ ممتازجدا: 0.95 }, { كارثي: -0.9 })
  .addStopwords(['كلمةزايدة'])
  .addProfanity(['منبوذ']);
const batch = nlp.analyzeBatch(['wach ya khoy', 'سلعة ممتازجدا']);
```

### `extractNer(text)` & `redactPii(text)` — 10-Class Algerian NER

Extracts structured character-offset spans (`PERSON`, `LOCATION`, `ORGANIZATION`, `VEHICLE_PLATE`, `REAL_ESTATE`, `LAW_ARTICLE`, `POSTAL_ACCOUNT`, `PHONE`, `PRICE_DZD`, `QUANTITY`) and redacts PII safely.

**Python:**
```python
from darja_nlp import extract_ner, redact_pii

txt = "السيد كريم منصوري رقم 0661234567 طلب شقة F3 بسعر 2 مليار سيارة 12345-123-16 RIP 00799999001234567891"
ner = extract_ner(txt)
print(ner.counts)         # {'PERSON': 1, 'PHONE': 1, 'REAL_ESTATE': 1, 'PRICE_DZD': 1, ...}
print(redact_pii(txt))    # "السيد [PERSON] رقم [PHONE] طلب شقة F3 بسعر 2 مليار سيارة [VEHICLE_PLATE] RIP [POSTAL_ACCOUNT]"
```

**TypeScript:**
```typescript
import { extractNer, redactPii } from '@dz-open-suite/darja-nlp-kit';

const res = extractNer('السيد كريم رقم 0661234567 في باب الوادي');
const safe = redactPii('السيد كريم 0661234567');
```

### `analyzeEmotion`, `profileCodeSwitching`, `darjaSimilarity` & `arabicToArabizi`

**Python:**
```python
from darja_nlp import analyze_emotion, profile_code_switching, arabic_to_arabizi, darja_similarity

em = analyze_emotion("فرحان بزاف اليوم ماشاء الله روعة 🎉")   # emotion='JOY', sentiment_hint='POSITIVE'
cs = profile_code_switching("salam khouya svp livrer l oran") # is_code_switched=True, code_switch_index > 0
az = arabic_to_arabizi("ان شاء الله خير خويا")                # "nchallah 5eer 5ouya"
sim = darja_similarity("babl ouad", "Bab El Oued")            # >= 0.77 (DarjaPhonex cross-script matching)
```

### `DarjaClassifier` — Zero-Dependency Trainable Classifier

Train custom Darja classifiers with zero external ML libraries, optional IDF weighting (`use_tfidf`), stratified `cross_validate`, log-odds `top_features`, incremental `partial_fit`, and portable JSON serialization across Python and Node.js.

**Python:**
```python
from darja_nlp import DarjaClassifier

clf = DarjaClassifier().fit(
    ["سلام حاب نكوموندي", "شحال السومة تاعها", "خردة وحشيتوهالي"],
    ["ORDER", "PRICE", "COMPLAINT"],
)
pred = clf.predict("بشحال التوصيل لوهران؟")
metrics = clf.evaluate(val_texts, val_labels)  # accuracy & macro_f1
clf.save("custom_intent_model.json")
```

**TypeScript:**
```typescript
import { DarjaClassifier } from '@dz-open-suite/darja-nlp-kit';

const clf = new DarjaClassifier().fit(
  ['سلام حاب نكوموندي', 'شحال السومة تاعها', 'خردة وحشيتوهالي'],
  ['ORDER', 'PRICE', 'COMPLAINT'],
);
const restored = DarjaClassifier.fromJSON(clf.toJSON());
console.log(restored.predict('حشيتوهالي خردة').label); // 'COMPLAINT'
```

### `DarjaChat` — Stateful Multi-Turn Conversation Session

Automatically tracks extracted slots (`wilaya`, `phone`, `quantity`, `colors`, `sizes`, `payment`, `carrier`, `price_dzd`), customer script/dialect, and escalation flags across multiple turns.

**Python:**
```python
from darja_nlp import DarjaChat

chat = DarjaChat(store_name="DzShop", persona="merchant")
t1 = chat.send("salam hab nchri 2 hbat noir")
t2 = chat.send("l wahran 0661234567 b yalidine")
print(t2.extracted_slots["wilayas"])  # [{"code": 31, "name_ar": "وهران", ...}]
print(t2.missing_slots)               # [] when all required slots are filled
```

**TypeScript:**
```typescript
import { DarjaChat } from '@dz-open-suite/darja-nlp-kit';

const chat = new DarjaChat({ storeName: 'DzShop', persona: 'merchant' });
chat.send('salam hab nchri 2 hbat noir');
const t2 = chat.send('l wahran 0661234567 b yalidine');
console.log(t2.extractedSlots.wilayas); // [{ code: 31, nameAr: 'وهران', ... }]
```

### `DarjaAIAgent` & Built-In MCP Server — Plug-and-Play LLM & Offline Agent

Combine multi-turn slot-filling (`DarjaChat`), grounded fact extraction (`buildAgentContext`), OpenAI tool execution (`executeAgentTool`), and optional LLM calls (OpenAI, Gemini, Groq, DeepSeek, Ollama — zero external dependencies) or expose all built-in Algerian NLP & commerce tools natively over **Model Context Protocol (MCP)**:

**Python:**
```python
from darja_nlp import DarjaAIAgent, execute_agent_tool

# Works 100% offline with zero API keys, or pass provider="gemini"/"openai"/"ollama" + api_key
bot = DarjaAIAgent(store_name="DzShop")
res = bot.ask("hab nchri 2 hbat XL l aflou 0661234567")
print(res.reply)           # Grounded Algerian Darja reply
print(res.slots["wilayas"])

# Or generate copy-paste MCP JSON config for Claude / Cursor / VS Code / Antigravity
print(DarjaAIAgent.get_mcp_config())
```

**TypeScript:**
```typescript
import { DarjaAIAgent, executeAgentTool } from '@dz-open-suite/darja-nlp-kit';

const bot = new DarjaAIAgent({ storeName: 'DzShop' });
const res = await bot.ask('hab nchri 2 hbat XL l aflou 0661234567');
console.log(res.reply, res.readyToConfirm);
```

## Zero-Dependency CLI

`darja-nlp-kit` comes with an instant command-line tool requiring zero extra dependencies:

```bash
# Plug-and-play AI Agent REPL & MCP server setup
darja-nlp agent
darja-nlp agent "hab nchri 2 hbat l aflou 0661234567"
darja-nlp agent-setup
darja-nlp mcp

# Unified full-pipeline analysis (entities, sentiment, dialect, intent, reply)
darja-nlp analyze "salam kho hab nchri 2 hbat noir l wahran 0661234567"

# Run the built-in 600-sample held-out Algerian sentiment benchmark
darja-nlp eval --mode hybrid
darja-nlp eval --mode ml
```

### Live LLM vs Hybrid comparison & interactive chat demo

Measure a raw LLM against the grounded Hybrid (`RAG + 1,541 communes + society/tools` engine) on Anti-Hallucination Algerian grounding tasks and the 1,000-question DziriEval suite, then chat with both side by side in your browser:

```bash
# Head-to-head (any OpenAI-compatible provider; auto-retries on 429 rate limits)
python scripts/run_benchmark.py --provider groq --model openai/gpt-oss-120b --api-key $DARJA_API_KEY --out benchmark_reports/local_benchmark.json

# Interactive web chat: Raw LLM vs Hybrid, side by side (key stays server-side, never committed)
$env:DARJA_API_KEY="gsk_..."; python scripts/run_llm_chat_demo.py --port 8099
# then open http://127.0.0.1:8099
```

```bash
# Normalize Darja text & bidirectional Arabizi
darja-nlp normalize "بزاااااف هاااايل"
darja-nlp arabizi "slm cv? 2ana 9rib"
darja-nlp to-arabizi "ان شاء الله خير خويا"

# 10-class NER (with PII redaction), Emotion, Code-Switching & DarjaPhonex
darja-nlp ner "السيد كريم رقم 0661234567 في باب الوادي" --redact
darja-nlp emotion "فرحان بزاف اليوم روعة 🎉"
darja-nlp codeswitch "salam khouya svp livrer l oran"
darja-nlp phonetic "babl ouad" --compare "Bab El Oued"

# Parse all Algerian entities (Wilayas, communes, phones, prices, quantities)
darja-nlp parse "نحوس على 2 حبات مقاس XL نبعثهم لوهران 0661234567"

# Check human escalation & sentiment
darja-nlp escalation "سراقين حشيتوهالي رجعولي دراهمي"
darja-nlp sentiment "هايل بزاف بصح غالي شوية" --mode hybrid

# Intent & cultural analysis
darja-nlp intent "شحال التوصيل لسطيف؟"
darja-nlp culture "طاح الحك وصاب غطاه ابعثلي رشتة عاصمية لباب الواد"

# Start local HTTP microservice server (for n8n, Make, Docker)
darja-nlp server --port 8080
```

## Zero-Dependency HTTP Microservice (for n8n, Make.com, Webhooks)

Run a high-performance local microservice using standard library HTTP servers:

```bash
# In Python
python -m darja_nlp.server

# Or in Node.js
node dist/cli.js server --port 8080
```

### Endpoints:
- `GET  /api/health` — Service status, version, and active capabilities
- `POST /api/analyze` — Unified full-pipeline analysis report (all modules in one request)
- `POST /api/ner` — 10-class Algerian NER with character offsets and optional `redact: true` PII masking
- `POST /api/emotion` — 10-class Plutchik/Twifil emotion classification
- `POST /api/codeswitch` — Token-level Arabic / Arabizi / French / English / Tamazight profiler & CSI
- `POST /api/phonetic` — `DarjaPhonex` phonetic key generation & cross-script similarity (`other`)
- `POST /api/to-arabizi` — Arabic Darja to natural Arabizi transliteration
- `POST /api/batch` — Batch process an array of `texts` through `DarjaPipeline`
- `POST /api/agent-context` — Complete context & formatted prompt for LLMs (GPT-4o, Gemini)
- `POST /api/parse` — Entities, wilayas, phones, operator, prices, quantities, and attributes
- `POST /api/intent` — Customer intent classification
- `POST /api/escalation` — Human takeover detection
- `POST /api/quantities` — Algerian quantities & product attributes
- `POST /api/culture` — Detect Algerian proverbs, viral memes, landmarks, gastronomy, and slang
- `POST /api/sentiment` — Hybrid/ML/lexicon sentiment score, label, and token breakdown (`mode`)
- `POST /api/dialect` — Regional dialect detection (`WEST`, `EAST`, `CENTER`, `SOUTH`)
- `GET  /api/culture` — Cultural dataset statistics and coverage
- `GET  /api/wilayas` — List all 69 official Algerian Wilayas
- `GET  /api/wilayas/:code` — Wilaya details by code (1 to 69)

## Algerian AI Automation Blueprints (`/examples`)

Ready-to-use blueprints for Algerian developers and automation engineers:

| Blueprint | Description |
|---|---|
| `examples/whatsapp_ecommerce_bot.py` | Production WhatsApp Cloud API webhook bot with human escalation and grounded Darja replies |
| `examples/n8n_algerian_ecommerce_workflow.json` | Importable n8n workflow file connecting incoming leads, darja-nlp-kit, and Telegram/WhatsApp alerts |
| `examples/langchain_agent_tools.py` | OpenAI & LangChain function calling definitions for Algerian NLP |
| `examples/fastapi_ecommerce_service.py` | FastAPI microservice template |
| `examples/express_ecommerce_service.ts` | Express.js microservice template |

## Algerian LLM Fine-Tuning & ML Corpora (`data/`)

To power both zero-dependency classical inference and LLM fine-tuning (Llama 3.1, Mistral, Qwen 2.5, Gemma 2), `darja-nlp-kit` provides curated open-source datasets built from authentic Algerian sources:

- **`data/fine_tuning/algerian_corpus_alpaca.json`** — **8,628** supervised instruction/conversation/cultural samples in Stanford Alpaca format (`instruction`, `input`, `output`).
- **`data/fine_tuning/algerian_corpus_sharegpt.json`** — **8,628** multi-turn conversation samples in ShareGPT format (Unsloth, Axolotl, LLaMA-Factory).
- **`data/fine_tuning/algerian_corpus_openai.jsonl`** — **8,628** samples in OpenAI Chat Completions JSONL format.
- **`data/fine_tuning/algerian_dpo_align.jsonl`** — **1,000** authentic Algerian DPO preference pairs (`prompt`, `chosen`, `rejected`) from `touati-kamel/DziriAlign`.
- **`data/fine_tuning/algerian_translation_pairs.json`** — **3,000** parallel bilingual pairs (Algerian Darja ↔ English).
- **`data/sentiment_model.json`** — TF-IDF logistic sentiment v4.2 classifier trained leak-free on **101,728** authentic Algerian AR/FR/Arabizi samples (`85.56%` on held-out `Algerian_sentiment`, `79.10%` on `ADArabic-50K`, `76.67%` hybrid / `0.7412` Macro-F1 on 600-sample `data/eval_benchmark.json`, `75.00%` on cross-register `darja-blindspot-eval`).
- **`data/emotion_model.json`** — 10-class TF-IDF emotion classifier with Arabizi shadow bridging (`10/10 = 100%` golden; `61.03%` / `0.3413` Macro-F1 on held-out `dziribert_test_emotion.csv`).
- **`data/intent_model.json`** — 7-class TF-IDF intent fallback classifier (`91.53%` 5-fold CV).
- **`data/algerian_names.json`** — Bilingual Algerian first names (`787` AR / `1,834` Latin), surnames (`1,241` AR / `1,949` Latin), and 47 curated Algerian organizations.
- **`data/dialogue_kb.json`** — **599** grounded Algerian response entries used by the zero-dependency TF-IDF retriever.
- **`D:/darja_ai_lake/`** *(local / gitignored — summarized in `data/lake_catalog.json`)* — Built via `collect_mega_algerian_sources.py` + `build_algerian_knowledge_lake.py` + `build_ai_training_factory.py` with **18,519** held-out eval texts excluded across **12 benchmarks**: **346,062** SQLite FTS5 + DarjaPhonex Knowledge Lake records (`579.15 MB`) and **3,674,963** clean ZSTD Parquet AI training rows (**~136.4M tokens**: `2,607,683` Pretrain + `220,257` SFT + `1,706` Gold DPO + `845,317` Parallel pairs).

### Phase 2: Sovereign Algerian LLM Training & Evaluation (`DzQwen-7B`):
```bash
# 1. Export curriculum-balanced Qwen2.5 ChatML CPT + SFT + DPO JSONL mixes with SHA-256 manifest
python scripts/prepare_qwen_training_mix.py --out-dir D:/darja_ai_lake/qwen_mix --cpt-target 200000 --sft-target 100000

# 2. Verify training config (zero GPU needed) or launch Unsloth/TRL QLoRA & DPO training
python examples/fine_tune_dzqwen_qlora.py --stage sft --config-check
python examples/fine_tune_dzqwen_qlora.py --stage sft --data-dir D:/darja_ai_lake/qwen_mix --output-dir ./checkpoints/dzqwen-7b-sft

# 3. Evaluate offline deterministic baseline (8/8 = 100%) or any OpenAI/Ollama/vLLM endpoint
python scripts/eval_dz_llm.py --offline-baseline
```

### Authentic Algerian Data Sources Integrated:
1. **`Abdou/dz-sentiment-yt-comments` (`ADArabic`)**: 50,016 real labeled Algerian YouTube comments (Negative / Neutral / Positive).
2. **`alger-ia/dziribert`**: 9,437 labeled Algerian sentiment tweets/comments (`train` + `test` splits).
3. **`touati-kamel/DziriAlign`**: 1,000 Algerian Darja preference alignment pairs (`DPO`) for natural conversational grounding.
4. **`touati-kamel/DziriEval`**: 1,000 Algerian cultural & linguistic QA benchmarks across 20 domains.
5. **`asce3/algerian-chat-messages`**: Authentic Algerian human-to-human chat exchanges.
6. **`touati-kamel/algerian-arabic-english-translation-50k`**: Parallel bilingual Algerian Darja <-> English sentences.
7. **`sepidmnorozy/Algerian_sentiment`**: Labeled real-world Algerian social media sentiment comments.
8. **`test-bit-sys/algeria-geo`**: Official logistics ground truth covering all 69 Wilayas, 538 Dairas, and 1,541 Communes.

### Ready-to-Use LoRA / Unsloth Training Script:
```bash
python scripts/train_fine_tuning.py --model_name unsloth/llama-3-8b-Instruct-bnb-4bit
```

## Running Tests

### Python
```bash
cd packages/python
python -m pytest tests/ -v
```

### TypeScript
```bash
cd packages/js
npm run build
npm test
```

## Project Structure

```
darja-nlp-kit/
├── .github/
│   └── workflows/
│       ├── ci.yml                 # GitHub Actions CI workflow (sync check + Py & JS tests)
│       └── publish.yml            # Release publishing to npm & PyPI
├── data/                          # Shared linguistic, ML, and cultural datasets (27 synced files, 4.83 MB)
│   ├── sentiment_model.json       # TF-IDF LogReg Sentiment v4.2 model (101.7K authentic Algerian samples)
│   ├── emotion_model.json         # 10-class Twifil Emotion classifier + Arabizi shadow bridging
│   ├── intent_model.json          # 7-class Intent fallback classifier (91.53% 5-fold CV)
│   ├── algerian_names.json        # Bilingual Algerian names (Dzirinames + DZNS) & organizations for NER
│   ├── dialogue_kb.json           # 599 grounded Algerian KB retrieval entries
│   ├── eval_benchmark.json        # 600 held-out Algerian sentiment evaluation samples
│   ├── stopwords.json             # 592 categorized Darja stopwords
│   ├── lexicon.json               # 816 sentiment terms + 33 negators + 44 intensifiers
│   ├── arabizi_rules.json         # 414 overrides + 252 French loanwords whitelist
│   ├── wilayas.json               # All 69 Algerian Wilayas (Law 26-06) + 1,541 Communes
│   ├── dialects.json              # Regional dialect markers & metadata (WEST, EAST, CENTER, SOUTH)
│   ├── dialogues.json             # 158 customer-merchant few-shot dialogues
│   ├── franco_darja.json          # 141 Franco-Darja loanwords & hybrid verbs
│   ├── memes.json                 # 30 iconic Algerian memes
│   ├── profanity.json             # 40 categorized profanity entries (Arabic & Arabizi forms)
│   ├── culture.json               # Proverbs, landmarks (69/69 wilayas), gastronomy & 42 traditions (11 UNESCO)
│   ├── slang.json                 # 122 street, youth, and e-commerce slang expressions
│   ├── algerian_society.json      # 156 5-variety Tamazight/Tifinagh terms, 66 institutions, universities, 45 clubs
│   ├── algerian_procedures.json   # 130 Algerian administrative procedures & official fees/portals
│   ├── algerian_law.json          # 76 Algerian legal & citizen-rights guides
│   ├── algerian_services.json     # 650 COD stop-desks, 331 ANEM, 171 universities, 25 integrated OSS projects
│   ├── lake_catalog.json          # Lightweight Knowledge Lake v4 (346K docs) & AI Factory v4 (3.67M rows) catalog
│   ├── dz_knowledge_kb.json       # Curated Algerian life, calendar, admin, work & law guides
│   └── fine_tuning/               # 8,628 SFT (Alpaca/ShareGPT/OpenAI) + 1,000 DPO + 3,000 translations
├── docs/                          # Standalone GitHub Pages interactive web studio & 69-Wilaya Challenge
├── examples/                      # Production bots, n8n/FastAPI/Express blueprints & fine_tune_dzqwen_qlora.py
├── packages/
│   ├── js/                        # TypeScript/JavaScript package (@dz-open-suite/darja-nlp-kit)
│   │   ├── src/                   # pipeline, ner, emotion, codeswitch, phonetic, sentiment, orders, lake, mcp, ...
│   │   ├── tests/
│   │   └── package.json
│   └── python/                    # Python package (darja-nlp-kit)
│       ├── darja_nlp/             # pipeline, ner, emotion, codeswitch, phonetic, sentiment, orders, lake, mcp, ...
│       ├── tests/
│       └── pyproject.toml
├── scripts/
│   ├── collect_mega_algerian_sources.py # 5-pillar resumable collector (GeoAlgeria, GitHub, Wiki, Wikidata, 44+ HF)
│   ├── build_algerian_knowledge_lake.py # Builds 346K-doc SQLite FTS5 + DarjaPhonex + RRF Knowledge Lake v4
│   ├── build_ai_training_factory.py     # Constant-RAM Bloom MinHash LSH + 13-gram Decon + PII -> 3.67M Parquet rows
│   ├── prepare_qwen_training_mix.py     # Exports curriculum-balanced DzQwen-7B ChatML CPT/SFT/DPO JSONL + SHA-256
│   ├── eval_dz_llm.py                   # Unified DziriEval / AlgeriaBench / Blindspot / Law 18-07 eval harness
│   ├── train_models.py                  # Trains sentiment_model v4.2, emotion_model & intent_model (leak-free)
│   ├── run_benchmark.py                 # Runs core, RAG, noisy stress, v4 engines & optional LLM benchmarks
│   ├── build_playground.py              # Builds zero-dep HTML web studio (docs/index.html)
│   └── sync_data.py                     # Compact-syncs all 27 JSON datasets & README across Python & JS packages
└── README.md
```

## License

MIT
