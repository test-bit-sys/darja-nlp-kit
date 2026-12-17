"""Builds a standalone, zero-dependency Algerian Editorial Web Studio for GitHub Pages in docs/index.html."""
from __future__ import annotations

import json
from pathlib import Path


def _load_json(path: Path, default):
    if not path.exists():
        return default
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def _compact_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    data_dir = root / 'data'
    docs_dir = root / 'docs'
    docs_dir.mkdir(parents=True, exist_ok=True)

    stopwords_data = _load_json(data_dir / 'stopwords.json', {})
    lexicon_data = _load_json(data_dir / 'lexicon.json', {})
    arabizi_rules = _load_json(data_dir / 'arabizi_rules.json', {})
    wilayas_data = _load_json(data_dir / 'wilayas.json', [])
    dialects_data = _load_json(data_dir / 'dialects.json', {})
    culture_data = _load_json(data_dir / 'culture.json', {})
    darja_verbs_data = _load_json(data_dir / 'darja_verbs.json', {'verbs': []})
    slang_data = _load_json(data_dir / 'slang.json', {'expressions': []})
    profanity_data = _load_json(data_dir / 'profanity.json', {})
    memes_data = _load_json(data_dir / 'memes.json', {'memes': []})
    franco_data = _load_json(data_dir / 'franco_darja.json', {'words': []})
    society_data = _load_json(data_dir / 'algerian_society.json', {})
    knowledge_kb_data = _load_json(data_dir / 'dz_knowledge_kb.json', {'entries': []})
    procedures_data = _load_json(data_dir / 'algerian_procedures.json', {'categories': {}, 'procedures': []})
    services_data = _load_json(data_dir / 'algerian_services.json', {'counts': {}})
    law_data = _load_json(data_dir / 'algerian_law.json', {'domains': {}, 'entries': []})
    encyclopedia_data = _load_json(data_dir / 'algerian_encyclopedia.json', {'history_timeline': [], 'geography_economy': [], 'regional_equivalents': [], 'medical_darja': [], 'algerian_figures': []})
    lake_catalog_data = _load_json(data_dir / 'lake_catalog.json', {})

    kl_sum = lake_catalog_data.get('knowledge_lake_summary', {}) if isinstance(lake_catalog_data, dict) else {}
    ai_sum = lake_catalog_data.get('summary', {}) if isinstance(lake_catalog_data, dict) else {}

    stats_counts = {
        'wilayas': len(wilayas_data),
        'verbs': len(darja_verbs_data.get('verbs', [])),
        'proverbs': len(culture_data.get('proverbs', [])),
        'landmarks': len(culture_data.get('landmarks', [])),
        'gastronomy': len(culture_data.get('gastronomy', [])),
        'traditions': len(culture_data.get('traditions', [])),
        'slang': len(slang_data.get('expressions', [])),
        'franco': len(franco_data.get('words', [])),
        'memes': len(memes_data.get('memes', [])),
        'tamazight': len(society_data.get('tamazight_terms', [])),
        'guides': len(knowledge_kb_data.get('entries', [])),
        'procedures': len(procedures_data.get('procedures', [])),
        'law': len(law_data.get('entries', [])),
        'hist_geo': len(encyclopedia_data.get('history_timeline', [])) + len(encyclopedia_data.get('geography_economy', [])),
        'figures': len(encyclopedia_data.get('algerian_figures', [])),
        'regional': len(encyclopedia_data.get('regional_equivalents', [])),
        'medical': len(encyclopedia_data.get('medical_darja', [])),
        'stopdesks': len(services_data.get('delivery_stopdesks', [])),
        'anem': len(services_data.get('anem_agencies', [])),
        'uni_geo': len(services_data.get('higher_education', [])),
        'airports': len(services_data.get('airports', [])),
        'bus_stations': len(services_data.get('bus_stations', [])),
        'banks': len(services_data.get('banks', [])),
        'ussd': len(services_data.get('emergency_and_ussd', [])),
        'portals': len(services_data.get('official_portals', [])),
        'oss': len(services_data.get('open_source_projects', [])),
        'institutions': len(society_data.get('institutions', [])),
        'universities': len(society_data.get('universities', [])),
        'clubs': len(society_data.get('football_clubs', [])),
        'lake_docs': int(kl_sum.get('total_docs', 0)),
        'ai_rows': int(ai_sum.get('total_ai_training_rows', 0)),
        'ai_tokens_m': round(int(ai_sum.get('total_est_tokens', 0)) / 1_000_000, 1),
    }

    template = r"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>darja-nlp-kit v0.1 | دار الدارجة — نواة وبحيرة الذكاء الاصطناعي الجزائري</title>
  <meta name="description" content="المكتبة الجزائرية المفتوحة المصدر (الإصدار v0.1.0 — Python & TypeScript بصفر تبعيات، 27 أداة MCP): معالجة الدارجة والأمازيغية، 69 ولاية، __COUNT_PROCS__ إجراء إداري، __COUNT_LAW__ دليل قانوني، __COUNT_VERBS__ فعل مصرّف، بحيرة المعرفة (+__COUNT_LAKE_DOCS__ سجل)، ومحرك جمع بيانات تحدي الـ 69 ولاية." />
  <meta property="og:type" content="website" />
  <meta property="og:title" content="darja-nlp-kit v0.1.0 | دار الدارجة — نواة وبحيرة الذكاء الاصطناعي الجزائري" />
  <meta property="og:description" content="مكتبة جزائرية مفتوحة المصدر بـ 0 تبعيات (Python & TypeScript، 27 أداة MCP)، تغطية 69 ولاية، مستخرج طلبيات COD، وتحدّي الـ 69 ولاية لجمع البيانات." />
  <meta property="og:url" content="https://test-bit-sys.github.io/darja-nlp-kit/" />
  <meta property="og:image" content="https://test-bit-sys.github.io/darja-nlp-kit/logo.png?v=6" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="darja-nlp-kit v0.1.0 — Sovereign Algerian NLP & 69-Wilaya Data Engine" />
  <meta name="twitter:image" content="https://test-bit-sys.github.io/darja-nlp-kit/logo.png?v=6" />
  <link rel="icon" type="image/png" href="logo-icon.png?v=6" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Amiri:ital,wght@0,400;0,700;1,700&family=IBM+Plex+Mono:wght@400;500;700&family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    :root {
      --paper: #F5F1E8;
      --surface: #FFFDF8;
      --sand: #ECE5D6;
      --sand-dark: #DFD5C0;
      --ink: #141920;
      --ink-soft: #2E3640;
      --muted: #5A636E;
      --line: #D4CAB6;
      --emerald: #0A6847;
      --emerald-dark: #074F35;
      --emerald-soft: #E3F2EC;
      --terracotta: #BF3B26;
      --terracotta-soft: #FCECE9;
      --ochre: #A97024;
      --ochre-soft: #FAF1DF;
      --cobalt: #1B4980;
      --cobalt-soft: #E8F0FA;
      --radius: 10px;
      --shadow-hard: 4px 4px 0 #141920;
      --shadow-sm: 2px 2px 0 #141920;
    }

    * { box-sizing: border-box; margin: 0; padding: 0; }
    html { scroll-behavior: smooth; }

    body {
      background-color: var(--paper);
      background-image:
        linear-gradient(to right, rgba(20, 25, 32, 0.028) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(20, 25, 32, 0.028) 1px, transparent 1px);
      background-size: 36px 36px;
      color: var(--ink);
      font-family: 'IBM Plex Sans Arabic', system-ui, -apple-system, 'Segoe UI', Tahoma, sans-serif;
      line-height: 1.65;
      min-height: 100vh;
      overflow-x: hidden;
    }

    .serif { font-family: 'Amiri', Georgia, serif; }
    .mono, code, pre {
      font-family: 'IBM Plex Mono', ui-monospace, SFMono-Regular, monospace;
      direction: ltr;
      unicode-bidi: isolate;
    }

    /* Editorial Utility Ticker */
    .edition-bar {
      background: var(--ink);
      color: var(--paper);
      font-size: 11.5px;
      padding: 6px 18px;
      border-bottom: 1px solid #000;
    }
    .edition-inner {
      max-width: 1220px;
      margin: 0 auto;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
    }
    .edition-tags {
      display: flex;
      align-items: center;
      gap: 14px;
      flex-wrap: wrap;
    }
    .edition-dot {
      display: inline-block;
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: #34D399;
      margin-left: 6px;
    }
    .edition-links { display: flex; gap: 14px; align-items: center; }
    .edition-links a {
      color: #E7DFCE;
      text-decoration: none;
      font-weight: 500;
    }
    .edition-links a:hover { color: #FFFDF8; text-decoration: underline; }

    /* Sticky Editorial Header & Navigation */
    .masthead {
      position: sticky;
      top: 0;
      z-index: 60;
      background: rgba(255, 253, 248, 0.96);
      backdrop-filter: blur(8px);
      border-bottom: 2px solid var(--ink);
    }
    .masthead-inner {
      max-width: 1220px;
      margin: 0 auto;
      padding: 10px 18px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
      flex-wrap: wrap;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 11px;
      text-decoration: none;
      color: var(--ink);
    }
    .brand-logo {
      width: 40px;
      height: 40px;
      object-fit: contain;
      background: transparent;
      flex-shrink: 0;
    }
    .brand-name {
      font-family: 'Amiri', Georgia, serif;
      font-size: 23px;
      font-weight: 700;
      line-height: 1.05;
    }
    .brand-sub {
      font-size: 11px;
      color: var(--muted);
      letter-spacing: 0.02em;
    }

    .nav-tabs {
      display: flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
    }
    .nav-btn {
      font-family: inherit;
      font-size: 13px;
      font-weight: 700;
      color: var(--ink);
      background: var(--paper);
      border: 1.5px solid var(--ink);
      border-radius: 7px;
      padding: 7px 13px;
      cursor: pointer;
      transition: transform 0.1s, box-shadow 0.1s, background 0.15s;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .nav-btn:hover { background: var(--sand); transform: translate(-1px, -1px); box-shadow: var(--shadow-sm); }
    .nav-btn.active {
      background: var(--ink);
      color: var(--surface);
      box-shadow: var(--shadow-sm);
    }
    .nav-badge {
      font-family: 'IBM Plex Mono', monospace;
      font-size: 10px;
      padding: 1px 5px;
      border-radius: 4px;
      background: var(--emerald);
      color: #FFFDF8;
    }
    .nav-btn.active .nav-badge { background: #E9B949; color: var(--ink); }

    /* Container */
    .container {
      max-width: 1220px;
      margin: 0 auto;
      padding: 24px 18px 72px;
    }

    .workspace { display: none; }
    .workspace.active { display: block; animation: fadeSlide 0.2s ease; }
    @keyframes fadeSlide {
      from { opacity: 0; transform: translateY(6px); }
      to { opacity: 1; transform: translateY(0); }
    }

    /* Editorial Asymmetric Hero */
    .hero-grid {
      display: grid;
      grid-template-columns: 1.15fr 0.95fr;
      gap: 22px;
      align-items: stretch;
      margin-bottom: 26px;
    }
    .hero-editorial {
      background: var(--surface);
      border: 2px solid var(--ink);
      box-shadow: var(--shadow-hard);
      border-radius: 12px;
      padding: 26px 28px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      position: relative;
      overflow: hidden;
    }
    .hero-kicker {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      font-size: 12px;
      font-weight: 700;
      color: var(--emerald);
      background: var(--emerald-soft);
      border: 1.5px solid var(--emerald);
      border-radius: 6px;
      padding: 3px 10px;
      width: fit-content;
      margin-bottom: 14px;
    }
    .hero-title {
      font-family: 'Amiri', Georgia, serif;
      font-size: clamp(30px, 3.8vw, 44px);
      line-height: 1.22;
      font-weight: 700;
      margin-bottom: 14px;
      color: var(--ink);
    }
    .hero-title em {
      font-style: normal;
      color: var(--emerald);
      text-decoration: underline;
      text-decoration-color: var(--ochre);
      text-decoration-thickness: 3px;
      text-underline-offset: 6px;
    }
    .hero-lead {
      font-size: 15px;
      color: var(--ink-soft);
      margin-bottom: 20px;
      max-width: 58ch;
    }
    .kpi-ledger {
      display: grid;
      grid-template-columns: repeat(5, 1fr);
      gap: 8px;
      border-top: 1.5px solid var(--ink);
      padding-top: 14px;
    }
    .kpi-cell {
      background: var(--paper);
      border: 1px solid var(--line);
      border-radius: 7px;
      padding: 8px 6px;
      text-align: center;
    }
    .kpi-num {
      font-family: 'IBM Plex Mono', monospace;
      font-size: 18px;
      font-weight: 700;
      color: var(--ink);
      line-height: 1.2;
    }
    .kpi-lbl { font-size: 11px; color: var(--muted); }

    /* Right Hero Quick Sandbox */
    .hero-sandbox {
      background: var(--surface);
      border: 2px solid var(--ink);
      box-shadow: var(--shadow-hard);
      border-radius: 12px;
      padding: 20px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
    }
    .panel-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      margin-bottom: 12px;
      padding-bottom: 10px;
      border-bottom: 1px dashed var(--line);
    }
    .panel-title {
      font-family: 'Amiri', Georgia, serif;
      font-size: 21px;
      font-weight: 700;
    }

    /* Zellige Hairline Section Divider */
    .zellige-rule {
      display: flex;
      align-items: center;
      gap: 12px;
      margin: 24px 0 18px;
      color: var(--muted);
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.04em;
    }
    .zellige-rule::before, .zellige-rule::after {
      content: '';
      flex: 1;
      height: 1.5px;
      background: repeating-linear-gradient(to right, var(--ink) 0, var(--ink) 6px, transparent 6px, transparent 10px);
      opacity: 0.25;
    }

    /* Shared Cards & Controls */
    .card {
      background: var(--surface);
      border: 1.5px solid var(--ink);
      border-radius: var(--radius);
      padding: 18px;
      box-shadow: var(--shadow-sm);
    }
    .card-heavy {
      background: var(--surface);
      border: 2px solid var(--ink);
      border-radius: 12px;
      padding: 20px;
      box-shadow: var(--shadow-hard);
    }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
    .grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }

    textarea, input[type="text"], input[type="search"], select {
      width: 100%;
      font-family: inherit;
      font-size: 14.5px;
      color: var(--ink);
      background: var(--paper);
      border: 1.5px solid var(--ink);
      border-radius: 8px;
      padding: 10px 13px;
      outline: none;
    }
    textarea:focus, input:focus, select:focus {
      background: var(--surface);
      box-shadow: 0 0 0 3px rgba(10, 104, 71, 0.16);
    }
    textarea { min-height: 96px; resize: vertical; line-height: 1.6; }

    .btn {
      font-family: inherit;
      font-size: 13.5px;
      font-weight: 700;
      padding: 9px 15px;
      border-radius: 8px;
      border: 1.5px solid var(--ink);
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      transition: transform 0.08s, box-shadow 0.08s, background 0.15s;
      text-decoration: none;
    }
    .btn:hover { transform: translate(-1px, -1px); box-shadow: var(--shadow-sm); }
    .btn:active { transform: translate(1px, 1px); box-shadow: none; }
    .btn-primary { background: var(--emerald); color: #FFFDF8; }
    .btn-primary:hover { background: var(--emerald-dark); }
    .btn-ink { background: var(--ink); color: var(--surface); }
    .btn-sand { background: var(--sand); color: var(--ink); }
    .btn-terracotta { background: var(--terracotta); color: #FFFDF8; }
    .btn-sm { padding: 5px 10px; font-size: 12px; }

    .preset-row {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin: 10px 0 12px;
    }
    .preset-chip {
      font-family: inherit;
      font-size: 12px;
      font-weight: 600;
      background: var(--paper);
      color: var(--ink);
      border: 1px solid var(--line);
      border-radius: 999px;
      padding: 4px 10px;
      cursor: pointer;
    }
    .preset-chip:hover { border-color: var(--ink); background: var(--sand); }

    /* Tags & Badges */
    .tag {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      padding: 2px 8px;
      border-radius: 5px;
      font-size: 11.5px;
      font-weight: 700;
      border: 1px solid currentColor;
    }
    .tag-emerald { background: var(--emerald-soft); color: var(--emerald); }
    .tag-terracotta { background: var(--terracotta-soft); color: var(--terracotta); }
    .tag-ochre { background: var(--ochre-soft); color: var(--ochre); }
    .tag-cobalt { background: var(--cobalt-soft); color: var(--cobalt); }
    .tag-neutral { background: var(--sand); color: var(--ink-soft); border-color: var(--line); }

    /* Analysis Output Cards */
    .meter-bar {
      height: 10px;
      background: var(--sand);
      border: 1px solid var(--ink);
      border-radius: 999px;
      overflow: hidden;
      display: flex;
      margin: 6px 0;
    }
    .meter-seg { height: 100%; transition: width 0.3s ease; }

    .kv-list { display: grid; gap: 8px; font-size: 13.5px; }
    .kv-row {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 10px;
      padding-bottom: 7px;
      border-bottom: 1px dashed var(--line);
    }
    .kv-row:last-child { border-bottom: none; padding-bottom: 0; }
    .kv-label { color: var(--muted); font-weight: 600; font-size: 12.5px; white-space: nowrap; }

    /* Code / JSON Block */
    .code-box {
      background: #171D26;
      color: #E7F0EA;
      border: 1.5px solid var(--ink);
      border-radius: 8px;
      padding: 14px;
      font-size: 12.5px;
      line-height: 1.55;
      overflow-x: auto;
      direction: ltr;
      text-align: left;
      max-height: 360px;
    }

    /* Sub-tabs inside workspaces */
    .subtabs {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-bottom: 14px;
    }
    .subtab {
      font-family: inherit;
      font-size: 12.5px;
      font-weight: 700;
      padding: 6px 12px;
      border-radius: 7px;
      border: 1.5px solid var(--line);
      background: var(--paper);
      color: var(--ink);
      cursor: pointer;
    }
    .subtab.active {
      background: var(--emerald);
      color: #FFFDF8;
      border-color: var(--ink);
      box-shadow: var(--shadow-sm);
    }

    /* Verb Conjugation Card */
    .verb-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(310px, 1fr));
      gap: 14px;
    }
    .verb-card {
      background: var(--surface);
      border: 1.5px solid var(--ink);
      border-radius: 10px;
      padding: 14px;
      box-shadow: var(--shadow-sm);
    }
    .verb-head {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      border-bottom: 1px dashed var(--line);
      padding-bottom: 8px;
      margin-bottom: 10px;
    }
    .verb-ar { font-family: 'Amiri', Georgia, serif; font-size: 25px; font-weight: 700; color: var(--emerald); }
    .conj-table {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 6px;
      margin: 8px 0 10px;
    }
    .conj-cell {
      background: var(--paper);
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 5px 7px;
      font-size: 12px;
    }
    .conj-cell span { display: block; font-size: 10px; color: var(--muted); }
    .conj-cell strong { color: var(--ink); }

    /* Encyclopedia Cards */
    .enc-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
      gap: 13px;
    }
    .enc-card {
      background: var(--surface);
      border: 1.5px solid var(--ink);
      border-radius: 10px;
      padding: 14px;
      box-shadow: var(--shadow-sm);
      display: flex;
      flex-direction: column;
      gap: 7px;
    }

    /* Crowd Arcade Specifics */
    .arcade-layout { display: grid; grid-template-columns: 1.35fr 0.85fr; gap: 18px; align-items: start; }
    .battle-pair { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 12px 0; }
    .battle-card {
      text-align: right;
      font-family: inherit;
      background: var(--paper);
      border: 1.5px solid var(--ink);
      border-radius: 10px;
      padding: 14px;
      cursor: pointer;
      font-size: 14px;
      line-height: 1.6;
      color: var(--ink);
      transition: transform 0.1s, box-shadow 0.1s, background 0.15s;
    }
    .battle-card:hover { background: var(--emerald-soft); transform: translate(-2px, -2px); box-shadow: var(--shadow-hard); }

    .wilaya-mosaic {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(68px, 1fr));
      gap: 5px;
      margin-top: 10px;
    }
    .w-cell {
      font-family: inherit;
      background: var(--paper);
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 5px 3px;
      font-size: 10.5px;
      text-align: center;
      cursor: pointer;
      color: var(--ink);
    }
    .w-cell:hover { border-color: var(--ink); background: var(--sand); }
    .w-cell.active { background: var(--ink); color: var(--surface); border-color: var(--ink); }
    .w-cell.done { background: var(--emerald-soft); border-color: var(--emerald); color: var(--emerald); font-weight: 700; }

    /* Atlas Cards */
    .atlas-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(225px, 1fr));
      gap: 11px;
    }
    .atlas-card {
      background: var(--surface);
      border: 1.5px solid var(--ink);
      border-radius: 9px;
      padding: 12px;
      box-shadow: var(--shadow-sm);
    }
    .atlas-code {
      font-family: 'IBM Plex Mono', monospace;
      font-weight: 700;
      font-size: 13px;
      background: var(--ink);
      color: var(--surface);
      padding: 2px 7px;
      border-radius: 5px;
    }

    /* Toast */
    .toast {
      position: fixed;
      bottom: 22px;
      left: 50%;
      transform: translateX(-50%) translateY(90px);
      background: var(--ink);
      color: var(--surface);
      padding: 10px 18px;
      border-radius: 999px;
      font-size: 13.5px;
      font-weight: 700;
      z-index: 120;
      transition: transform 0.22s ease;
      box-shadow: 0 8px 24px rgba(0,0,0,0.25);
    }
    .toast.show { transform: translateX(-50%) translateY(0); }

    /* Footer */
    footer {
      border-top: 2px solid var(--ink);
      background: var(--surface);
      padding: 20px 18px;
      margin-top: 40px;
      font-size: 13px;
      color: var(--muted);
    }
    .footer-inner {
      max-width: 1220px;
      margin: 0 auto;
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 12px;
    }

    /* Offline Chat Assistant Drawer */
    .chat-fab {
      position: fixed;
      bottom: 22px;
      left: 22px;
      z-index: 95;
      background: var(--emerald);
      color: #FFFDF8;
      border: 2px solid var(--ink);
      box-shadow: var(--shadow-hard);
      border-radius: 999px;
      padding: 11px 18px;
      font-family: inherit;
      font-size: 13.5px;
      font-weight: 700;
      cursor: pointer;
    }
    .chat-fab:hover { background: var(--emerald-dark); transform: translate(-1px, -1px); }
    .chat-drawer {
      position: fixed;
      bottom: 78px;
      left: 22px;
      width: min(410px, calc(100vw - 28px));
      max-height: 72vh;
      background: var(--surface);
      border: 2px solid var(--ink);
      box-shadow: 6px 6px 0 var(--ink);
      border-radius: 12px;
      display: none;
      flex-direction: column;
      z-index: 96;
      overflow: hidden;
    }
    .chat-drawer.open { display: flex; }
    .chat-head {
      background: var(--ink);
      color: var(--surface);
      padding: 11px 14px;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .chat-msgs {
      padding: 12px;
      overflow-y: auto;
      display: grid;
      gap: 9px;
      background: var(--paper);
      min-height: 220px;
      max-height: 46vh;
    }
    .msg-bot, .msg-user {
      padding: 9px 12px;
      border-radius: 9px;
      font-size: 13px;
      line-height: 1.55;
      max-width: 92%;
    }
    .msg-bot { background: var(--surface); border: 1.5px solid var(--ink); justify-self: start; }
    .msg-user { background: var(--emerald); color: #FFFDF8; border: 1.5px solid var(--ink); justify-self: end; }
    .chat-foot {
      padding: 10px;
      border-top: 1.5px solid var(--ink);
      background: var(--surface);
      display: flex;
      gap: 7px;
    }

    @media (max-width: 960px) {
      .hero-grid, .arcade-layout, .grid-2 { grid-template-columns: 1fr; }
      .grid-3 { grid-template-columns: 1fr 1fr; }
      .kpi-ledger { grid-template-columns: repeat(3, 1fr); }
    }
    @media (max-width: 600px) {
      .grid-3, .battle-pair { grid-template-columns: 1fr; }
      .kpi-ledger { grid-template-columns: repeat(2, 1fr); }
      .masthead-inner { padding: 8px 12px; }
    }
  </style>
</head>
<body>
  <!-- Edition Utility Strip -->
  <div class="edition-bar">
    <div class="edition-inner">
      <div class="edition-tags mono">
        <span><span class="edition-dot"></span>DARJA·NLP·KIT // v0.1.0</span>
        <span>0 RUNTIME DEPS</span>
        <span>PYTHON + TYPESCRIPT</span>
        <span>69 WILAYAS (01–69)</span>
      </div>
      <div class="edition-links">
        <a href="https://github.com/test-bit-sys/darja-nlp-kit" target="_blank" rel="noopener">GitHub Repo ↗</a>
        <a href="https://github.com/test-bit-sys/darja-nlp-kit/issues/new" target="_blank" rel="noopener">ساهم عبر Issue ↗</a>
      </div>
    </div>
  </div>

  <!-- Editorial Masthead -->
  <header class="masthead">
    <div class="masthead-inner">
      <a class="brand" href="#studio" onclick="switchWorkspace('studio'); return false;">
        <img src="logo-icon.png?v=6" alt="darja-nlp-kit" class="brand-logo" onerror="this.style.display='none'" />
        <div>
          <div class="brand-name">دار الدارجة — darja-nlp-kit <span class="tag tag-emerald mono" style="font-size:10px;vertical-align:middle;">v0.1.0</span></div>
          <div class="brand-sub">مختبر المعالجة اللغوية • بحيرة الـ AI • طلبيات COD • تحدي الـ 69 ولاية</div>
        </div>
      </a>
      <nav class="nav-tabs" aria-label="الأقسام الرئيسية">
        <button type="button" class="nav-btn active" data-ws="studio" onclick="switchWorkspace('studio')">🔬 المختبر الحي</button>
        <button type="button" class="nav-btn" data-ws="lake" onclick="switchWorkspace('lake')">🧠 بحيرة الـ AI <span class="nav-badge">0.1</span></button>
        <button type="button" class="nav-btn" data-ws="procedures" onclick="switchWorkspace('procedures')">📋 الوثائق والخدمات <span class="nav-badge">__COUNT_PROCS__</span></button>
        <button type="button" class="nav-btn" data-ws="orders" onclick="switchWorkspace('orders')">📦 طلبيات COD</button>
        <button type="button" class="nav-btn" data-ws="crowd" onclick="switchWorkspace('crowd')">🎮 تحدّي الـ 69 ولاية <span class="nav-badge">LIVE</span></button>
        <button type="button" class="nav-btn" data-ws="encyclopedia" onclick="switchWorkspace('encyclopedia')">📚 الموسوعة والأفعال</button>
        <button type="button" class="nav-btn" data-ws="atlas" onclick="switchWorkspace('atlas')">🗺️ الـ 69 ولاية</button>
      </nav>
    </div>
  </header>

  <main class="container">
    <!-- ================= WORKSPACE 1: LIVE NLP STUDIO ================= -->
    <section id="ws-studio" class="workspace active">
      <div class="hero-grid">
        <article class="hero-editorial">
          <div>
            <div class="hero-kicker">🇩🇿 الإصدار v0.1.0 • مفتوح المصدر (MIT) • 0 تبعيات • 27 أداة MCP • Python & TypeScript</div>
            <h1 class="hero-title">ذكاء لغوي جزائري أصيل — من <em>القصبة</em> إلى <em>تمنراست</em></h1>
            <p class="hero-lead">
              مكتبة هندسية وبحيرة معرفية جزائرية شاملة تفهم الدارجة والأرابزي والفرانكو-دارجة والأمازيغية (تيفيناغ)، تحمي أنظمتك من السخرية (التمنشير)، تستخرج طلبيات COD عبر الـ 69 ولاية، وتوفر مصنع بيانات سيادي لتدريب نماذج الذكاء الاصطناعي الجزائرية (CPT • SFT • DPO).
            </p>
            <div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:20px;">
              <button type="button" class="btn btn-primary" onclick="switchWorkspace('lake')">🧠 بحيرة المعرفة ومصنع الـ AI</button>
              <button type="button" class="btn btn-ink" onclick="switchWorkspace('procedures')">📋 الوثائق والقانون (__COUNT_PROCS__ إجراء)</button>
              <button type="button" class="btn btn-sand" onclick="switchWorkspace('encyclopedia')">⚡ الـ __COUNT_VERBS__ فعل والأعلام</button>
            </div>
          </div>
          <div class="kpi-ledger">
            <div class="kpi-cell"><div class="kpi-num">__COUNT_WILAYAS__/69</div><div class="kpi-lbl">تغطية الولايات</div></div>
            <div class="kpi-cell"><div class="kpi-num">__COUNT_LAKE_DOCS_SHORT__</div><div class="kpi-lbl">سجل بحيرة المعرفة</div></div>
            <div class="kpi-cell"><div class="kpi-num">__COUNT_AI_ROWS_SHORT__</div><div class="kpi-lbl">صف تدريب AI</div></div>
            <div class="kpi-cell"><div class="kpi-num">__COUNT_PROCS__</div><div class="kpi-lbl">إجراء إداري</div></div>
            <div class="kpi-cell"><div class="kpi-num">__COUNT_VERBS__</div><div class="kpi-lbl">فعل مصرّف</div></div>
          </div>
        </article>

        <aside class="hero-sandbox">
          <div>
            <div class="panel-header">
              <div class="panel-title">⚡ جرّب المحرّك مباشرة</div>
              <span class="tag tag-emerald mono">CLIENT-SIDE LIVE</span>
            </div>
            <textarea id="nlp-input" placeholder="اكتب جملة بالدارجة، الأرابزي، الفرانكو، أو اسأل عن معلم/عادة جزائرية...">يعطيك الصحة على الخدمة الهايلة بصح الكولي ضاع في وهران وما وصلنيش 0551234567</textarea>
            <div class="preset-row">
              <button type="button" class="preset-chip" onclick="setNlpPreset('يعطيك الصحة على الخدمة الهايلة بصح الكولي ضاع في وهران وما وصلنيش 0551234567')">🎭 فخ السخرية + PII</button>
              <button type="button" class="preset-chip" onclick="setNlpPreset('salam khoya rani hab ncommandi 2 sabbat taille 42 l aflou b 450 alf')">🔤 أرابزي + أفلو + سنتيم</button>
              <button type="button" class="preset-chip" onclick="setNlpPreset('الشدة التلمسانية والكاراكو العاصمي مع طبق الكسكسي في تلمسان')">🪡 تراث يونسكو ومطبخ</button>
              <button type="button" class="preset-chip" onclick="setNlpPreset('غدوة نروح نقارعلك قدام مقام الشهيد باش نشريو الكارنطيطة')">⚡ فعل دارجي + معلم</button>
              <button type="button" class="preset-chip" onclick="setNlpPreset('وش هو ملف بطاقة التعريف الوطنية البيومترية لاكارط؟')">📋 دليل إداري</button>
            </div>
          </div>
          <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
            <button type="button" class="btn btn-primary" style="flex:1;" onclick="runFullNlpAnalysis()">تحليل فوري للنص ↵</button>
            <button type="button" class="btn btn-sand" onclick="document.getElementById('nlp-input').value=''; runFullNlpAnalysis();">مسح</button>
          </div>
        </aside>
      </div>

      <div class="zellige-rule">◈ نتائج التحليل اللغوي والثقافي الفوري ◈</div>

      <div class="grid-3" style="margin-bottom:16px;">
        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
            <strong>المشاعر وحارس السخرية</strong>
            <span id="out-sarcasm-badge" class="tag tag-neutral">—</span>
          </div>
          <div id="out-sentiment-main" style="font-size:22px;font-weight:700;margin-bottom:6px;">—</div>
          <div class="meter-bar"><div id="out-sent-bar" class="meter-seg" style="width:50%;background:var(--emerald);"></div></div>
          <div id="out-sentiment-meta" style="font-size:12px;color:var(--muted);"></div>
        </div>

        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
            <strong>اللهجة ومزيج اللغات</strong>
            <span id="out-dialect-badge" class="tag tag-cobalt">—</span>
          </div>
          <div id="out-cs-bar" class="meter-bar"></div>
          <div id="out-cs-meta" style="font-size:12.5px;color:var(--muted);margin-top:6px;"></div>
        </div>

        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
            <strong>التطبيع والأرابزي وPhonex</strong>
            <span class="tag tag-ochre mono">AR ↔ LAT</span>
          </div>
          <div class="kv-list" id="out-norm-box"></div>
        </div>
      </div>

      <div class="grid-2">
        <div class="card">
          <div class="panel-header">
            <div class="panel-title" style="font-size:19px;">🧭 الكيانات وحجب الخصوصية (NER & PII)</div>
            <span id="out-pii-badge" class="tag tag-emerald">آمن</span>
          </div>
          <div class="kv-list" id="out-entities-box"></div>
        </div>

        <div class="card">
          <div class="panel-header">
            <div class="panel-title" style="font-size:19px;">🏛️ الرادار الثقافي والأفعال والمعرفة</div>
            <span class="tag tag-ochre">LIVE KB</span>
          </div>
          <div id="out-culture-box" style="font-size:13.5px;"></div>
        </div>
      </div>

      <div class="zellige-rule">◈ لماذا darja-nlp-kit وليس ChatGPT وحده؟ (دوره الحقيقي في الإنتاج) ◈</div>

      <div class="card-heavy">
        <div class="panel-header">
          <div>
            <h2 class="serif" style="font-size:25px;">🛡️ ليس بديلاً عن الـ LLM — بل هو الدرع والذاكرة والأدوات الجزائرية بـ 0$</h2>
            <p style="font-size:13px;color:var(--muted);">نماذج الذكاء الاصطناعي العامة تفهم الدارجة في الدردشة، لكن في تطبيقات الإنتاج الجزائرية تحتاج محركاً حتمياً سريعاً ومجانياً يحميها من الهلوسة والتكاليف وخرق الخصوصية:</p>
          </div>
          <span class="tag tag-emerald mono">25 MCP TOOLS • 0$</span>
        </div>
        <div class="grid-3">
          <div style="background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:12px;">
            <strong style="color:var(--emerald);">⚡ 0 دينار وبدون بطاقة دولار</strong>
            <p style="font-size:12.5px;color:var(--ink-soft);margin-top:4px;">معالجة 100 ألف رسالة شهرياً بالـ LLM تكلف مئات الدولارات؛ هنا تعمل محلياً بـ <strong>0$</strong> وتخفض فاتورة الـ AI بنسبة 80%.</p>
          </div>
          <div style="background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:12px;">
            <strong style="color:var(--terracotta);">🔒 حماية الخصوصية (قانون 18-07)</strong>
            <p style="font-size:12.5px;color:var(--ink-soft);margin-top:4px;">يحجب أرقام الهواتف وحسابات <code>CCP/RIP</code> محلياً قبل إرسال أي نص لسحابة أجنبية، ويتحقق رياضياً من مفتاح <strong>Modulo-97</strong>.</p>
          </div>
          <div style="background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:12px;">
            <strong style="color:var(--cobalt);">🎯 صفر هلوسة في حقائق الجزائر</strong>
            <p style="font-size:12.5px;color:var(--ink-soft);margin-top:4px;">الـ 69 ولاية (59–69)، الدورو والسنتيم، __COUNT_STOPDESKS__ مكتب Stop-Desk، __COUNT_PROCS__ ملف وثائق، __COUNT_LAW__ دليلاً قانونياً، وبحيرة معرفة (+__COUNT_LAKE_DOCS__ سجل) — جاهزة للـ LLM عبر <strong>27 أداة MCP</strong>.</p>
          </div>
        </div>
      </div>
    </section>

    <!-- ================= WORKSPACE: KNOWLEDGE LAKE & AI TRAINING DATA FACTORY ================= -->
    <section id="ws-lake" class="workspace">
      <div class="card-heavy" style="margin-bottom:18px;">
        <div class="panel-header">
          <div>
            <h2 class="serif" style="font-size:30px;">🧠 بحيرة المعرفة الجزائرية ومصنع بيانات تدريب الـ AI</h2>
            <p style="font-size:13.5px;color:var(--muted);">
              البنية الهندسية السيادية لتدريب نماذج الذكاء الاصطناعي الجزائرية (CPT • SFT • DPO) والبحث المرجعي الفائق بدون هلوسة عبر 16 مجالاً و69/69 ولاية، مع التطهير الآلي وفق القانون الجزائري 18-07 ومنع التسرب المرجعي بـ 13-gram.
            </p>
          </div>
          <span class="tag tag-emerald mono">LAKE v0.1 • ZERO-LEAKAGE</span>
        </div>
        <div class="kpi-ledger" id="lake-kpi-grid" style="margin-bottom:16px;"></div>
        <div class="grid-2">
          <div class="card">
            <div class="panel-header">
              <div class="panel-title">🗂️ توزيع بحيرة المعرفة عبر 16 مجالاً (SQLite FTS5 + DarjaPhonex)</div>
              <span class="tag tag-cobalt mono">__COUNT_LAKE_DOCS__ DOCS</span>
            </div>
            <div id="lake-domains-bars" style="display:flex;flex-direction:column;gap:8px;"></div>
          </div>
          <div class="card">
            <div class="panel-header">
              <div class="panel-title">🏭 أعمدة مصنع بيانات تدريب الـ AI (ZSTD Sharded Parquet)</div>
              <span class="tag tag-ochre mono">~__COUNT_AI_TOKENS_M__M TOKENS</span>
            </div>
            <div id="lake-pillars-box" style="display:flex;flex-direction:column;gap:10px;"></div>
          </div>
        </div>
      </div>

      <div class="grid-2" style="margin-bottom:18px;">
        <div class="card">
          <div class="panel-header">
            <div class="panel-title">⚙️ الخوارزميات الهندسية وحواجز مكافحة التلوث</div>
            <span class="tag tag-emerald">7 ALGORITHMS</span>
          </div>
          <div id="lake-algos-list" style="display:flex;flex-direction:column;gap:8px;font-size:13px;"></div>
        </div>
        <div class="card">
          <div class="panel-header">
            <div class="panel-title">🚀 أوامر بناء البحيرة وتدريب LLM جزائري (CPT → SFT → DPO)</div>
            <span class="tag tag-cobalt mono">CLI / QLoRA</span>
          </div>
          <pre class="code-box" dir="ltr"># 1) جمع 5 ركائز جزائرية مفتوحة (GeoAlgeria, GitHub CNRC/ANAE, 44+ HF, Wiki AR/KAB/FR/EN, Wikidata CC0)
python scripts/collect_mega_algerian_sources.py --pillars geoalgeria github hf wiki wikidata

# 2) بناء بحيرة المعرفة المفهرسة (SQLite FTS5 + DarjaPhonex + 16 Parquet)
python scripts/build_algerian_knowledge_lake.py

# 3) بناء مصنع بيانات تدريب الـ AI (MinHash LSH + 13-gram/12 Benchmarks + Law 18-07)
python scripts/build_ai_training_factory.py

# 4) المرحلة الثانية: تجهيز وتدريب DzQwen-7B (Qwen2.5-7B QLoRA SFT + Gold DPO + 27 MCP Tools)
python scripts/prepare_qwen_training_mix.py --out-dir D:/darja_ai_lake/qwen_mix
python examples/fine_tune_dzqwen_qlora.py --mix-dir D:/darja_ai_lake/qwen_mix --stage all --export-gguf
python scripts/eval_dz_llm.py --provider ollama --model dzqwen:7b --hybrid-rag

# 5) البحث في بحيرة المعرفة من سطر الأوامر (Python / TypeScript)
darja-nlp lake-stats
darja-nlp lake-search "رمز المقاول الذاتي ANAE" --domain economy_finance --top-k 5</pre>
        </div>
      </div>
    </section>

    <!-- ================= WORKSPACE: PROCEDURES & OPEN SERVICES HUB ================= -->
    <section id="ws-procedures" class="workspace">
      <div class="card-heavy" style="margin-bottom:18px;">
        <div class="panel-header">
          <div>
            <h2 class="serif" style="font-size:29px;">📋 الدليل الشامل للوثائق الإدارية والخدمات الجزائرية</h2>
            <p style="font-size:13.5px;color:var(--muted);">اعرف الوثائق المطلوبة لاستخراج أي شيء في الجزائر (__COUNT_PROCS__ إجراء مع قائمة تحقق تفاعلية، الطوابع والرسوم، الشرح بالدارجة، والروابط الرسمية) + بيانات البنية التحتية المدمجة من مشاريع جزائرية مفتوحة المصدر (GeoAlgeria MIT، Leblad، Kuliya).</p>
          </div>
          <span class="tag tag-emerald mono">lookupProcedure() + GeoAlgeria MIT</span>
        </div>

        <div class="subtabs" id="proc-mode-tabs">
          <button type="button" class="subtab active" data-pmode="docs" onclick="switchProcMode('docs', this)">🧾 الوثائق والإجراءات (__COUNT_PROCS__)</button>
          <button type="button" class="subtab" data-pmode="stopdesks" onclick="switchProcMode('stopdesks', this)">🚚 مكاتب التوصيل COD (__COUNT_STOPDESKS__)</button>
          <button type="button" class="subtab" data-pmode="ussd" onclick="switchProcMode('ussd', this)">🚨 الطوارئ وأكواد USSD (__COUNT_USSD__)</button>
          <button type="button" class="subtab" data-pmode="portals" onclick="switchProcMode('portals', this)">🌐 البوابات الحكومية (__COUNT_PORTALS__)</button>
          <button type="button" class="subtab" data-pmode="banks" onclick="switchProcMode('banks', this)">🏦 البنوك (__COUNT_BANKS__)</button>
          <button type="button" class="subtab" data-pmode="uni" onclick="switchProcMode('uni', this)">🎓 الجامعات (__COUNT_UNI_GEO__)</button>
          <button type="button" class="subtab" data-pmode="anem" onclick="switchProcMode('anem', this)">💼 وكالات ANEM (__COUNT_ANEM__)</button>
          <button type="button" class="subtab" data-pmode="transport" onclick="switchProcMode('transport', this)">✈️ المطارات والمحطات</button>
          <button type="button" class="subtab" data-pmode="oss" onclick="switchProcMode('oss', this)">⚡ مشاريع الجزائر المفتوحة (__COUNT_OSS__)</button>
        </div>

        <div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:10px;">
          <input type="search" id="proc-search" placeholder="ابحث بالدارجة أو العربية أو الفرنسية (مثال: باسبور، بطاقة رمادية، منحة البطالة، سجل تجاري، فيزا، عدل 3، *600#، وهران)..." oninput="renderProceduresHub()" style="flex:1;min-width:240px;" />
          <select id="proc-cat-filter" onchange="renderProceduresHub()" style="max-width:260px;">
            <option value="">كل الفئات (11 فئة)</option>
          </select>
          <select id="proc-wilaya-filter" onchange="renderProceduresHub()" style="max-width:220px;display:none;">
            <option value="">كل الولايات (01–69)</option>
          </select>
        </div>
        <div id="proc-count-bar" style="font-size:12.5px;color:var(--muted);"></div>
      </div>

      <div id="proc-results"></div>
    </section>

    <!-- ================= WORKSPACE 2: COD ORDER LAB ================= -->
    <section id="ws-orders" class="workspace">
      <div class="card-heavy" style="margin-bottom:18px;">
        <div class="panel-header">
          <div>
            <h2 class="serif" style="font-size:28px;">📦 مختبر طلبيات الدفع عند الاستلام (Algerian COD Extractor)</h2>
            <p style="font-size:13.5px;color:var(--muted);">حوّل رسائل الزبائن الفوضوية في واتساب وإنستغرام إلى JSON جاهز لشركات التوصيل الجزائرية مع كشف الأرقام الوهمية وخطر الـ Retour.</p>
          </div>
          <span class="tag tag-emerald mono">extractOrderPayload()</span>
        </div>

        <textarea id="cod-input" placeholder="الصق رسالة زبون جزائري هنا...">سلام خويا حاب نكوموندي 2 حبات صباط أسود طاي 42 لبلدية الخروب قسنطينة ستوب ديسك، الاسم كريم بن علي ورقمي 0661482930 السعر 4500 دج</textarea>

        <div class="preset-row">
          <button type="button" class="preset-chip" onclick="setCodPreset('سلام خويا حاب نكوموندي 2 حبات صباط أسود طاي 42 لبلدية الخروب قسنطينة ستوب ديسك، الاسم كريم بن علي ورقمي 0661482930 السعر 4500 دج')">✅ طلبية قسنطينة (مكتب Stop-Desk)</button>
          <button type="button" class="preset-chip" onclick="setCodPreset('salam khoya ab3atli 1 parfum l aflou wilaya 59 b 320 alf numero 0770987412 isem Yacine')">🆕 طلبية أرابزي لأفلو (ولاية 59)</button>
          <button type="button" class="preset-chip" onclick="setCodPreset('ابعتلي 3 كاسكيتات ب 1500 دج رقمي 0555555555 زربولي اليوم برك')">🚨 اختبار رقم وهمي + نقص ولاية (Retour)</button>
          <button type="button" class="preset-chip" onclick="setCodPreset('خويا راني في باب الواد الجزائر العاصمة ندي 1 هاتف ب 3 ملاين ونص توصيل للدار 0550443322 سمير')">🏠 3 ملاين ونص — باب الواد (16)</button>
          <button type="button" class="preset-chip" onclick="setCodPreset('ابعثلي الكود اللي جاك في SMS تاع بريدي موب باش نكونفيرميلك الطلبية 0550112233 وهران')">🛡️ اختبار احتيال بريدي موب (Phishing)</button>
        </div>

        <button type="button" class="btn btn-primary" onclick="runCodExtraction()">استخراج الطلبية وتوليد JSON التوصيل ⚡</button>
      </div>

      <div class="grid-2">
        <div class="card">
          <div class="panel-header">
            <div class="panel-title">📊 تشخيص الطلبية ومخاطر الـ Retour</div>
            <span id="cod-risk-badge" class="tag tag-emerald">—</span>
          </div>
          <div style="margin-bottom:12px;">
            <div style="display:flex;justify-content:space-between;font-size:12.5px;margin-bottom:4px;">
              <span>اكتمال بيانات الطلبية</span>
              <strong class="mono" id="cod-comp-pct">0%</strong>
            </div>
            <div class="meter-bar"><div id="cod-comp-bar" class="meter-seg" style="width:0%;background:var(--emerald);"></div></div>
          </div>
          <div class="kv-list" id="cod-summary-list"></div>
          <div id="cod-risk-reasons" style="margin-top:12px;"></div>
        </div>

        <div class="card">
          <div class="panel-header">
            <div class="panel-title">🚚 حزمة API لشركة التوصيل</div>
            <button type="button" class="btn btn-sand btn-sm" onclick="copyCodJson()">📋 نسخ JSON</button>
          </div>
          <div class="subtabs" id="carrier-tabs">
            <button type="button" class="subtab active" data-carrier="yalidine" onclick="selectCarrier(this)">Yalidine</button>
            <button type="button" class="subtab" data-carrier="zr_express" onclick="selectCarrier(this)">ZR Express</button>
            <button type="button" class="subtab" data-carrier="maystro" onclick="selectCarrier(this)">Maystro</button>
            <button type="button" class="subtab" data-carrier="guepex" onclick="selectCarrier(this)">Guepex</button>
          </div>
          <pre class="code-box" dir="ltr" id="cod-json-out">{}</pre>
        </div>
      </div>
    </section>

    <!-- ================= WORKSPACE 3: DZCROWD 69-WILAYA DATA COLLECTION ENGINE ================= -->
    <section id="ws-crowd" class="workspace">
      <div class="card-heavy" style="margin-bottom:18px;">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;margin-bottom:12px;">
          <div>
            <h2 class="serif" style="font-size:29px;">🎮 محرك جمع البيانات — تحدّي الـ 69 ولاية (DzCrowd)</h2>
            <p style="font-size:13.5px;color:var(--muted);">ساهم في بناء أكبر مجموعة بيانات جزائرية مفتوحة لتدريب الذكاء الاصطناعي! حكّم بين ذكاءَين (اختصار <span class="mono">1</span> و <span class="mono">2</span>)، مثّل ولايتك على لوحة الصدارة، وأرسل مساهماتك محميةً تلقائياً وفق <strong>القانون 18-07</strong>.</p>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
            <span class="tag tag-emerald" id="cr-rank">🌱 زائر القصبة</span>
            <span class="tag tag-ochre" id="cr-streak">🔥 سلسلة 0</span>
            <span class="tag tag-cobalt mono" id="cr-xp">0 XP</span>
            <span class="tag tag-neutral" id="cr-mode-badge">GitHub Issues + تصدير محلي</span>
          </div>
        </div>
        <div class="meter-bar"><div id="cr-xp-bar" class="meter-seg" style="width:0%;background:var(--emerald);"></div></div>
      </div>

      <div class="arcade-layout">
        <!-- Left: Play Stage, 10-Category Form, Peer Verify & Vault -->
        <div>
          <div class="subtabs">
            <button type="button" class="subtab active" data-cr="play" onclick="switchCrowdSub('play', this)">⚔️ جولة التحدي (12 مهمة)</button>
            <button type="button" class="subtab" data-cr="free" onclick="switchCrowdSub('free', this)">✍️ إضافة مباشرة (10 تصنيفات)</button>
            <button type="button" class="subtab" data-cr="verify" onclick="switchCrowdSub('verify', this)">✅ التحقق المجتمعي</button>
            <button type="button" class="subtab" data-cr="vault" onclick="switchCrowdSub('vault', this)">📤 خزينتي والتصدير (<span id="cr-vault-count">0</span>)</button>
          </div>

          <div id="cr-panel-play" class="card-heavy">
            <div id="cr-stage"></div>
          </div>

          <div id="cr-panel-free" class="card-heavy" style="display:none;">
            <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(138px,1fr));gap:7px;margin-bottom:12px;" id="cr-cat-grid">
              <button type="button" class="subtab active" data-cat="dialect_phrase" onclick="pickCrowdCat(this)">💬 عبارة / لهجة</button>
              <button type="button" class="subtab" data-cat="darja_verb" onclick="pickCrowdCat(this)">⚡ فعل دارجي</button>
              <button type="button" class="subtab" data-cat="cod_ecommerce" onclick="pickCrowdCat(this)">📦 تجارة COD</button>
              <button type="button" class="subtab" data-cat="tamazight_term" onclick="pickCrowdCat(this)">♓ أمازيغية/تيفيناغ</button>
              <button type="button" class="subtab" data-cat="tradition_custom" onclick="pickCrowdCat(this)">🪡 عادة وتقليد</button>
              <button type="button" class="subtab" data-cat="place_landmark" onclick="pickCrowdCat(this)">🏛️ معلم ومكان</button>
              <button type="button" class="subtab" data-cat="culture_proverb" onclick="pickCrowdCat(this)">📜 مثل / أكلة</button>
              <button type="button" class="subtab" data-cat="emotion_sarcasm" onclick="pickCrowdCat(this)">🎭 سخرية / شعور</button>
              <button type="button" class="subtab" data-cat="admin_real_life" onclick="pickCrowdCat(this)">📋 إدارة ووثائق</button>
              <button type="button" class="subtab" data-cat="qa_correction" onclick="pickCrowdCat(this)">🤖 تصحيح AI</button>
            </div>
            <input type="hidden" id="cr-free-cat" value="dialect_phrase" />
            <label style="font-size:12.5px;font-weight:700;display:block;margin-bottom:4px;">النص / الفعل / العبارة (دارجة، أرابزي، أو أمازيغية) *</label>
            <input type="text" id="cr-free-text" placeholder="اكتب بالدارجة أو الأرابزي أو الأمازيغية..." oninput="previewCrowdPii()" style="margin-bottom:10px;" />
            <label style="font-size:12.5px;font-weight:700;display:block;margin-bottom:4px;">الشرح / التصريف / المعنى الدقيق *</label>
            <textarea id="cr-free-meaning" placeholder="اشرح المعنى أو التصريف أو القصة الحقيقية..." oninput="previewCrowdPii()" style="margin-bottom:8px;"></textarea>
            <div id="cr-pii-preview" style="display:none;background:var(--ochre-soft);border:1.5px solid var(--ochre);border-radius:8px;padding:8px 10px;font-size:12px;margin-bottom:8px;"></div>
            <label style="display:flex;align-items:center;gap:8px;font-size:12px;color:var(--ink-soft);margin-bottom:10px;cursor:pointer;">
              <input type="checkbox" id="cr-consent-mit" checked />
              <span>🛡️ أوافق على نشر هذه المساهمة الخالية من البيانات الشخصية برخصة مفتوحة (MIT) لتدريب الذكاء الاصطناعي الجزائري (متوافق مع قانون 18-07).</span>
            </label>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <button type="button" class="btn btn-primary" style="flex:1;" onclick="submitCrowdFree()">حفظ وإرسال المساهمة (+20 XP) ⚡</button>
              <button type="button" class="btn btn-ink" onclick="openGithubIssueFromForm()">إرسال موثّق عبر GitHub ↗</button>
            </div>
          </div>

          <div id="cr-panel-verify" class="card-heavy" style="display:none;">
            <div class="panel-header">
              <div>
                <div class="panel-title">✅ التحقق المجتمعي (Peer Verification)</div>
                <p style="font-size:12px;color:var(--muted);">صوّت بـ 👍 أو 👎 لتوثيق مساهمات الجزائريين (الترقية لـ Verified تلقائياً عند صافي +2).</p>
              </div>
              <button type="button" class="btn btn-sand btn-sm" onclick="loadCrowdFeed()">🔄 تحديث</button>
            </div>
            <div id="cr-verify-list" style="display:grid;gap:10px;"></div>
          </div>

          <div id="cr-panel-vault" class="card-heavy" style="display:none;">
            <div class="panel-header">
              <div class="panel-title">📦 خزينة مساهماتك الجاهزة للمشاركة والتدريب</div>
              <div style="display:flex;gap:6px;flex-wrap:wrap;">
                <button type="button" class="btn btn-primary btn-sm" onclick="submitVaultToGithub()">🚀 إرسال الكل لـ GitHub</button>
                <button type="button" class="btn btn-sand btn-sm" onclick="downloadVault('sft')">⬇ SFT JSONL</button>
                <button type="button" class="btn btn-sand btn-sm" onclick="downloadVault('dpo')">⬇ DPO JSONL</button>
              </div>
            </div>
            <div id="cr-vault-list" style="display:grid;gap:8px;"></div>
          </div>
        </div>

        <!-- Right: 69-Wilaya Leaderboard & Conquest Map -->
        <aside class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
            <strong class="serif" style="font-size:19px;">🏆 ترتيب الـ 69 ولاية</strong>
            <span class="tag tag-emerald" id="cr-wilaya-tag">اختر ولايتك</span>
          </div>
          <div id="cr-leaderboard" style="display:grid;gap:5px;margin-bottom:12px;"></div>
          <p style="font-size:12px;color:var(--muted);margin-bottom:8px;">اضغط على ولايتك (01–69) لترتبط كل مساهماتك بها وتُضيء على خريطة التغطية الوطنية:</p>
          <div class="wilaya-mosaic" id="cr-wilaya-mosaic"></div>
        </aside>
      </div>
    </section>

    <!-- ================= WORKSPACE 4: ENCYCLOPEDIA & 100 VERBS ================= -->
    <section id="ws-encyclopedia" class="workspace">
      <div class="card-heavy" style="margin-bottom:18px;">
        <div class="panel-header">
          <div>
            <h2 class="serif" style="font-size:29px;">📚 الموسوعة الجزائرية ومصرّف الأفعال الدارجية</h2>
            <p style="font-size:13.5px;color:var(--muted);">ابحث في __COUNT_VERBS__ فعل دارجي مصرّف، __COUNT_LAW__ دليلاً قانونياً، __COUNT_FIGURES__ شخصية جزائرية، __COUNT_TRADITIONS__ عادة وتقليد (مع تصنيف اليونسكو)، __COUNT_LANDMARKS__ معلماً عبر 69/69 ولاية، __COUNT_GASTRONOMY__ طبقاً، __COUNT_PROVERBS__ مثلاً، __COUNT_TAMAZIGHT__ مصطلحاً أمازيغياً وتيفيناغ، و__COUNT_GUIDES__ دليلاً عملياً.</p>
          </div>
        </div>
        <div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:12px;">
          <input type="search" id="enc-search" placeholder="ابحث بالعربية أو الأرابزي أو الفرنسية (مثال: راح، الشدة، تيمقاد، كسكسي، أزول، باسبور)..." oninput="renderEncyclopedia()" style="flex:1;min-width:240px;" />
          <label id="unesco-filter-wrap" style="display:none;align-items:center;gap:6px;background:var(--ochre-soft);border:1.5px solid var(--ochre);padding:6px 12px;border-radius:8px;font-size:13px;font-weight:700;cursor:pointer;">
            <input type="checkbox" id="unesco-only" onchange="renderEncyclopedia()" /> 🏛️ تراث اليونسكو فقط
          </label>
        </div>
        <div class="subtabs" id="enc-tabs">
          <button type="button" class="subtab active" data-enc="verbs" onclick="switchEncTab(this)">⚡ الأفعال والمصرّف (__COUNT_VERBS__)</button>
          <button type="button" class="subtab" data-enc="law" onclick="switchEncTab(this)">⚖️ القانون والحقوق (__COUNT_LAW__)</button>
          <button type="button" class="subtab" data-enc="figures" onclick="switchEncTab(this)">🌟 أعلام الجزائر (__COUNT_FIGURES__)</button>
          <button type="button" class="subtab" data-enc="hist_geo" onclick="switchEncTab(this)">🏛️ التاريخ والجغرافيا (__COUNT_HIST_GEO__)</button>
          <button type="button" class="subtab" data-enc="regional" onclick="switchEncTab(this)">🗣️ اللهجات المقارنة (__COUNT_REGIONAL__)</button>
          <button type="button" class="subtab" data-enc="medical" onclick="switchEncTab(this)">🏥 الدارجة الطبية (__COUNT_MEDICAL__)</button>
          <button type="button" class="subtab" data-enc="traditions" onclick="switchEncTab(this)">🪡 العادات والتراث (__COUNT_TRADITIONS__)</button>
          <button type="button" class="subtab" data-enc="landmarks" onclick="switchEncTab(this)">🗺️ المعالم (__COUNT_LANDMARKS__)</button>
          <button type="button" class="subtab" data-enc="gastronomy" onclick="switchEncTab(this)">🍲 المطبخ (__COUNT_GASTRONOMY__)</button>
          <button type="button" class="subtab" data-enc="proverbs" onclick="switchEncTab(this)">📜 الأمثال (__COUNT_PROVERBS__)</button>
          <button type="button" class="subtab" data-enc="tamazight" onclick="switchEncTab(this)">♓ الأمازيغية (__COUNT_TAMAZIGHT__)</button>
          <button type="button" class="subtab" data-enc="franco" onclick="switchEncTab(this)">🔄 الفرانكو (__COUNT_FRANCO__)</button>
          <button type="button" class="subtab" data-enc="slang" onclick="switchEncTab(this)">💬 العامية (__COUNT_SLANG__)</button>
          <button type="button" class="subtab" data-enc="memes" onclick="switchEncTab(this)">😂 الميمز (__COUNT_MEMES__)</button>
          <button type="button" class="subtab" data-enc="guides" onclick="switchEncTab(this)">📋 دليل المواطن (__COUNT_GUIDES__)</button>
        </div>
        <div id="live-conj-box" style="background:var(--paper);border:1.5px solid var(--ink);border-radius:9px;padding:12px;margin-bottom:10px;">
          <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
            <strong style="font-size:13px;">⚡ مصرّف الأفعال الجزائري الفوري (جرّب أي فعل):</strong>
            <input type="text" id="live-conj-input" value="قارع" placeholder="اكتب أي فعل (راح، قارع، كتب، شرا، بارطاجا)..." style="max-width:240px;padding:6px 10px;" onkeydown="if(event.key==='Enter')runLiveConjugator()" />
            <button type="button" class="btn btn-primary btn-sm" onclick="runLiveConjugator()">صرّف مع الـ 8 ضمائر ↵</button>
          </div>
          <div id="live-conj-out" style="margin-top:8px;"></div>
        </div>
        <div id="enc-count-bar" style="font-size:12.5px;color:var(--muted);"></div>
      </div>

      <div id="enc-results"></div>
    </section>

    <!-- ================= WORKSPACE 5: 69-WILAYA ATLAS & DEV DOCS ================= -->
    <section id="ws-atlas" class="workspace">
      <div class="card-heavy" style="margin-bottom:18px;">
        <div class="panel-header">
          <div>
            <h2 class="serif" style="font-size:29px;">🗺️ أطلس الـ 69 ولاية الجزائرية (بما فيها الولايات الجديدة 59–69)</h2>
            <p style="font-size:13.5px;color:var(--muted);">تغطية كاملة للتقسيم الإداري الجزائري مع الرموز البريدية، مفاتيح الهاتف، المرادفات بالدارجة والفرنسية، وأبرز البلديات.</p>
          </div>
        </div>
        <div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:12px;">
          <input type="search" id="atlas-search" placeholder="ابحث بالرقم أو الاسم أو البلدية (مثال: 63، أفلو، تمنراست، Bab El Oued)..." oninput="renderAtlas()" style="flex:1;min-width:220px;" />
          <div class="subtabs" style="margin:0;">
            <button type="button" class="subtab active" data-era="all" onclick="setAtlasEra(this)">الكل (69)</button>
            <button type="button" class="subtab" data-era="1984" onclick="setAtlasEra(this)">01–48</button>
            <button type="button" class="subtab" data-era="2019" onclick="setAtlasEra(this)">49–58 (الجنوب)</button>
            <button type="button" class="subtab" data-era="2025" onclick="setAtlasEra(this)">59–69 (الجديدة ✨)</button>
          </div>
        </div>
        <div class="atlas-grid" id="atlas-grid"></div>
      </div>

      <div class="zellige-rule">◈ دليل البدء السريع للمطورين (Python • TypeScript • CLI • MCP) ◈</div>

      <div class="grid-2">
        <div class="card">
          <div class="panel-header">
            <div class="panel-title">🐍 Python Quickstart</div>
            <span class="tag tag-emerald mono">pip install darja-nlp-kit</span>
          </div>
          <pre class="code-box" dir="ltr">from darja_nlp import (
    analyze_sentiment, extract_order_payload,
    unified_algerian_query, search_knowledge_lake,
    get_lake_stats, lookup_darja_verb,
)

# 1) حارس السخرية والمشاعر
res = analyze_sentiment("يعطيك الصحة على الخدمة الهايلة بصح الكولي ضاع!")
print(res.label, res.sarcastic)  # NEGATIVE, True

# 2) استخراج طلبية COD لشركات التوصيل عبر 69 ولاية
order = extract_order_payload("2 صباط لأفلو 0661234567 ب 4500 دج")
print(order.carrier_payloads["yalidine"])

# 3) البحث الموحّد Weighted RRF وبحيرة المعرفة (16 مجالاً)
ans = unified_algerian_query("قانون الاستثمار 22-18")
hits = search_knowledge_lake("باراسيتامول دواء", domain="health_medicine")
print(get_lake_stats()["total_docs"])</pre>
        </div>

        <div class="card">
          <div class="panel-header">
            <div class="panel-title">📘 TypeScript & CLI & 27 MCP Tools</div>
            <span class="tag tag-cobalt mono">npm i darja-nlp-kit</span>
          </div>
          <pre class="code-box" dir="ltr">import {
  analyzeSentiment, extractOrderPayload,
  unifiedAlgerianQuery, searchKnowledgeLake,
  getLakeStats, getOpenAiToolDefinitions,
} from "darja-nlp-kit";

const s = analyzeSentiment("يعطيك الصحة الخدمة هايلة بصح ما وصلنيش!");
const order = extractOrderPayload("1 حبة لوهران 0551234567 ستوب ديسك");
const lakeHits = searchKnowledgeLake("فريضة الميراث", { topK: 5 });
console.log(getOpenAiToolDefinitions().length); // 27 OpenAI/MCP Tools

# تشغيل الخادم المحلي وواجهات بحيرة المعرفة (/api/lake/*):
$ darja-nlp server --port 8080
# تشغيل خادم MCP (27 أداة جزائرية لوكلاء AI):
$ darja-nlp mcp</pre>
        </div>
      </div>
    </section>
  </main>

  <footer>
    <div class="footer-inner">
      <div>
        <strong class="serif" style="color:var(--ink);font-size:17px;">دار الدارجة — darja-nlp-kit</strong>
        • مشروع جزائري مفتوح المصدر (MIT License) • بدون أي تبعيات خارجية.
      </div>
      <div class="mono" style="font-size:12px;">
        Built for Algeria 🇩🇿 01—69
      </div>
    </div>
  </footer>

  <!-- Offline Sovereign Algerian AI Assistant Drawer -->
  <button type="button" class="chat-fab" onclick="toggleOfflineChat()">💬 اسأل دار الدارجة (محلي مجاني)</button>
  <aside class="chat-drawer" id="offline-chat-drawer" aria-label="مساعد دار الدارجة">
    <div class="chat-head">
      <div>
        <strong class="serif" style="font-size:18px;">🇩🇿 مساعد دار الدارجة (Offline Super-RAG)</strong>
        <div style="font-size:10.5px;color:#D5CBB8;">يجاوبك فوراً من 26 قاعدة معرفية جزائرية بلا API Key</div>
      </div>
      <button type="button" style="background:none;border:none;color:#FFFDF8;font-size:18px;cursor:pointer;" onclick="toggleOfflineChat()">✕</button>
    </div>
    <div class="chat-msgs" id="offline-chat-msgs">
      <div class="msg-bot">
        سلام! أنا مساعد <strong>دار الدارجة</strong> المحلي 🇩🇿. سقسيني بالدارجة على أي وثيقة إدارية، قانون جزائري، ولاية (01–69)، مكتب توصيل Stop-Desk، كود USSD، ولا تصريف فعل!
        <div class="preset-row" style="margin:6px 0 0;">
          <button type="button" class="preset-chip" onclick="askOfflineChat('وش نحتاج باش نخرج باسبور قاصر؟')">باسبور قاصر</button>
          <button type="button" class="preset-chip" onclick="askOfflineChat('حق العطلة السنوية في قانون العمل')">قانون العمل</button>
          <button type="button" class="preset-chip" onclick="askOfflineChat('مكاتب التوصيل في وهران')">ستوب ديسك وهران</button>
          <button type="button" class="preset-chip" onclick="askOfflineChat('كود عروض موبيليس')">كود موبيليس</button>
        </div>
      </div>
    </div>
    <div class="chat-foot">
      <input type="text" id="offline-chat-input" placeholder="سقسيني أي حاجة بالدارجة..." style="padding:8px 10px;font-size:13px;" onkeydown="if(event.key==='Enter')askOfflineChat()" />
      <button type="button" class="btn btn-primary btn-sm" onclick="askOfflineChat()">إرسال</button>
    </div>
  </aside>

  <div class="toast" id="toast"></div>

  <script>
    // ===================== EMBEDDED ZERO-DEP DATASETS =====================
    const DATA = {
      stopwords: __STOPWORDS_JSON__,
      lexicon: __LEXICON_JSON__,
      arabizi: __ARABIZI_JSON__,
      wilayas: __WILAYAS_JSON__,
      dialects: __DIALECTS_JSON__,
      culture: __CULTURE_JSON__,
      verbs: __VERBS_JSON__,
      slang: __SLANG_JSON__,
      profanity: __PROFANITY_JSON__,
      memes: __MEMES_JSON__,
      franco: __FRANCO_JSON__,
      society: __SOCIETY_JSON__,
      guides: __GUIDES_JSON__,
      procedures: __PROCEDURES_JSON__,
      services: __SERVICES_JSON__,
      law: __LAW_JSON__,
      encyclopedia: __ENCYCLOPEDIA_JSON__,
      lake: __LAKE_JSON__,
    };

    const REPO_URL = 'https://github.com/test-bit-sys/darja-nlp-kit';

    function esc(s) {
      return String(s ?? '')
        .replace(/&/g, '&amp;').replace(/</g, '&lt;')
        .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }

    function showToast(msg) {
      const t = document.getElementById('toast');
      t.textContent = msg;
      t.classList.add('show');
      setTimeout(() => t.classList.remove('show'), 2600);
    }

    function switchWorkspace(name) {
      document.querySelectorAll('.workspace').forEach(w => w.classList.remove('active'));
      document.querySelectorAll('.nav-btn').forEach(b => b.classList.toggle('active', b.dataset.ws === name));
      const target = document.getElementById('ws-' + name);
      if (target) target.classList.add('active');
      window.scrollTo({ top: 0, behavior: 'smooth' });
      if (name === 'encyclopedia') renderEncyclopedia();
      if (name === 'procedures') renderProceduresHub();
      if (name === 'lake') renderLakeDashboard();
      if (name === 'atlas') renderAtlas();
      if (name === 'orders') runCodExtraction();
      if (name === 'crowd') renderCrowdAll();
    }

    // ===================== CORE CLIENT-SIDE DARJA ENGINE =====================
    function normalizeDarja(text) {
      return String(text || '')
        .replace(/[\u064B-\u065F\u0670\u0640]/g, '')
        .replace(/[أإآٱ]/g, 'ا')
        .replace(/ى/g, 'ي')
        .replace(/ة/g, 'ه')
        .replace(/([\u0600-\u06FFa-zA-Z])\1{2,}/g, '$1$1')
        .replace(/\s+/g, ' ')
        .trim();
    }

    function arabiziToArabic(text) {
      const vocab = (DATA.arabizi && (DATA.arabizi.overrides || DATA.arabizi.vocabulary)) || {};
      const map = { '2': 'أ', '3': 'ع', '5': 'خ', '6': 'ط', '7': 'ح', '8': 'غ', '9': 'ق' };
      return String(text || '').split(/(\s+)/).map(tok => {
        if (!/[A-Za-z]/.test(tok)) return tok;
        const low = tok.toLowerCase().replace(/[^a-z0-9'-]/g, '');
        if (vocab[low]) return vocab[low];
        if (!/[235789]/.test(low) && low.length < 3) return tok;
        let s = low.replace(/ch|sh/g, 'ش').replace(/kh/g, 'خ').replace(/gh/g, 'غ').replace(/th/g, 'ث').replace(/ou/g, 'و');
        const cmap = { a:'ا', b:'ب', c:'ك', d:'د', e:'', f:'ف', g:'ق', h:'ه', i:'ي', j:'ج', k:'ك', l:'ل', m:'م', n:'ن', o:'و', p:'ب', q:'ق', r:'ر', s:'س', t:'ت', u:'و', v:'ف', w:'و', x:'كس', y:'ي', z:'ز', ...map };
        return s.split('').map(ch => cmap[ch] ?? ch).join('');
      }).join('');
    }

    function darjaPhonex(text) {
      const n = normalizeDarja(arabiziToArabic(text));
      return n.replace(/[قكگ]/g, 'K').replace(/[طتث]/g, 'T').replace(/[دضذظ]/g, 'D')
        .replace(/[سصز]/g, 'S').replace(/[حخهعغ]/g, 'H').replace(/[اوي]/g, '')
        .replace(/[^A-Z\u0600-\u06FF ]/g, '').trim().slice(0, 28) || '—';
    }

    function detectSarcasm(text) {
      const low = normalizeDarja(text).toLowerCase();
      const posMarkers = ['يعطيك الصحه', 'برافو', 'هايل', 'هايله', 'فور', 'ممتاز', 'مليح', 'مليحه', 'top', 'bravo', 'hayel', 'ya3tik saha', 'merci'];
      const negCues = ['بصح', 'لكن', 'ضاع', 'ما وصل', 'ماوصل', 'ما يخدم', 'والو', 'خرد', 'تخرب', 'مكسر', 'ناقص', 'كذب', 'تتمنشر', 'زعما', 'بالك', 'ريحتها', 'غالي', 'فضيحه', 'كارثه', 'ساعه نستنا', 'والو'];
      const hitPos = posMarkers.find(p => low.includes(p));
      const hitNeg = negCues.find(n => low.includes(n));
      if (hitPos && hitNeg) {
        return { sarcastic: true, reason: `إطراء ظاهري («${hitPos}») متبوع بقرينة سلبية («${hitNeg}»)` };
      }
      if (/(زعما|يعطيك الصحه|برافو).*(؟|\.\.\.|ههه)/.test(low) && /(خدمه|انترنت|كونيكسيون|توصيل|بلديه|سيرفيس)/.test(low)) {
        return { sarcastic: true, reason: 'صيغة تهكم جزائرية مألوفة حول جودة الخدمة' };
      }
      return { sarcastic: false, reason: 'لا توجد مؤشرات سخرية عكسية' };
    }

    function analyzeSentimentClient(text) {
      const norm = normalizeDarja(arabiziToArabic(text)).toLowerCase();
      const tokens = norm.split(/[^a-z0-9\u0600-\u06FF]+/).filter(Boolean);
      const posMap = (DATA.lexicon && DATA.lexicon.positive) || {};
      const negMap = (DATA.lexicon && DATA.lexicon.negative) || {};
      let score = 0;
      const matched = [];
      const hasNegWrap = /\bما\s*\S+ش\b/.test(norm) || /\b(ماشي|ماكانش|والو|makach|machi|walo)\b/.test(norm);

      for (const tok of tokens) {
        if (posMap[tok]) { score += Number(posMap[tok]); matched.push('+' + tok); }
        if (negMap[tok]) { score -= Number(negMap[tok]); matched.push('-' + tok); }
      }
      const sarc = detectSarcasm(text);
      if (sarc.sarcastic) {
        score = Math.min(-0.85, -Math.abs(score || 0.9));
      } else if (hasNegWrap && score > 0) {
        score = -score * 0.75;
      }

      let label = 'NEUTRAL', labelAr = 'محايد 😐';
      if (score >= 0.4) { label = 'POSITIVE'; labelAr = 'إيجابي 😊'; }
      else if (score <= -0.4) { label = 'NEGATIVE'; labelAr = sarc.sarcastic ? 'سلبي (ساخر) 🎭' : 'سلبي 😠'; }
      const conf = Math.min(0.98, Math.max(0.52, 0.55 + Math.min(0.42, Math.abs(score) * 0.22)));
      return { label, labelAr, score: Number(score.toFixed(2)), conf: Math.round(conf * 100), hasNegWrap, sarc, matched };
    }

    function analyzeCodeSwitch(text) {
      const toks = String(text || '').trim().split(/\s+/).filter(Boolean);
      let ar = 0, fr = 0, az = 0;
      const frCommon = new Set(['merci','bonjour','salut','taille','prix','livraison','commande','service','normal','problème','probleme','qualité','qualite','top','bravo','stop','desk','parfum','numéro','numero']);
      for (const t of toks) {
        if (/[\u0600-\u06FF]/.test(t)) ar++;
        else if (/[235789]/.test(t) && /[a-z]/i.test(t)) az++;
        else if (/[a-z]/i.test(t)) {
          const clean = t.toLowerCase().replace(/[^a-z]/g, '');
          if (frCommon.has(clean)) fr++; else az++;
        }
      }
      const tot = Math.max(1, ar + fr + az);
      return {
        arPct: Math.round((ar / tot) * 100),
        azPct: Math.round((az / tot) * 100),
        frPct: Math.round((fr / tot) * 100),
      };
    }

    function detectDialectClient(text) {
      const norm = normalizeDarja(text).toLowerCase();
      const regions = (DATA.dialects && DATA.dialects.regions) || {};
      let best = 'GENERAL', bestScore = 0, bestHits = [];
      for (const [reg, cfg] of Object.entries(regions)) {
        const markers = [...(cfg.markers_ar || []), ...(cfg.markers_latin || [])];
        const hits = [];
        for (const m of markers) {
          const nm = normalizeDarja(m).toLowerCase();
          if (nm.length >= 2 && norm.includes(nm)) hits.push(m);
        }
        if (hits.length > bestScore) { bestScore = hits.length; best = reg; bestHits = hits.slice(0, 4); }
      }
      const names = { CENTER: 'الوسط (العاصمة وما جاورها)', WEST: 'الغرب (وهران، تلمسان...)', EAST: 'الشرق (قسنطينة، عنابة...)', SOUTH: 'الجنوب والصحراء', KABYLE: 'منطقة القبائل', GENERAL: 'دارجة جزائرية عامة' };
      return { region: best, nameAr: names[best] || best, hits: bestHits };
    }

    function extractEntitiesClient(text) {
      const raw = String(text || '');
      const norm = normalizeDarja(raw).toLowerCase();
      // Phones
      const phoneRe = /(?:\+213|00213|0)[\s.-]?([567])[\s.-]?(\d{2})[\s.-]?(\d{2})[\s.-]?(\d{2})[\s.-]?(\d{2})/g;
      const phones = [];
      let m;
      while ((m = phoneRe.exec(raw)) !== null) {
        const clean = '0' + m[1] + m[2] + m[3] + m[4] + m[5];
        const op = m[1] === '5' ? 'Ooredoo' : (m[1] === '6' ? 'Mobilis' : 'Djezzy');
        phones.push({ raw: m[0], clean, operator: op });
      }
      // Wilayas (69)
      const wilayas = [];
      const seenW = new Set();
      for (const w of DATA.wilayas) {
        const candidates = [w.name_ar, w.name_fr, w.name_en, ...(w.aliases || []), ...(w.communes_sample || []), ...(w.communes_fr_sample || [])].filter(Boolean);
        for (const c of candidates) {
          const nc = normalizeDarja(c).toLowerCase();
          if (nc.length < 3) continue;
          if (norm.includes(nc)) {
            if (!seenW.has(w.code)) { seenW.add(w.code); wilayas.push({ ...w, matched: c }); }
            break;
          }
        }
      }
      const codeMatch = raw.match(/(?:(?:ال)?ولاي[ةه]|wilaya|w)\s*(?:(?:رقم|n°|no\.?|code|#)\s*)?[:#-]?\s*(0?[1-9]|[1-5]\d|6[0-9])\b/i);
      if (codeMatch) {
        const code = Number(codeMatch[1]);
        const found = DATA.wilayas.find(w => w.code === code);
        if (found && !seenW.has(found.code)) { seenW.add(found.code); wilayas.push({ ...found, matched: codeMatch[0] }); }
      }
      // Prices (DZD / Centimes / Doro / Fractional ملاين ونص / مليار)
      const prices = [];
      let pScan = norm;
      const halfRe = /(?:^|\s)(نص|نصف|noss?)\s*(مليون|مليار|melyoun|mlyon|melyar)/gi;
      while ((m = halfRe.exec(pScan)) !== null) {
        const isBil = /مليار|melyar/.test(m[2]);
        const dzd = isBil ? 5000000 : 5000;
        prices.push({ raw: m[0].trim(), dzd, centimes: dzd * 100 });
        pScan = pScan.replace(m[0], ' ');
      }
      const pRe = /(\d+(?:[.,]\d+)?|زوج|مليون|مليار)?\s*(ملاير|مليار|melyar|مليون|ملاين|ملايين|mlayen|melyoun|mlyon|الف|ألف|alf|دج|دينار|da|dzd|دورو|doro|سنتيم|centimes?)(?:\s*(?:و\s*|w\s+)(نص|نصف|noss?|ربع|rbo3))?/gi;
      while ((m = pRe.exec(pScan)) !== null) {
        const rawN = (m[1] || '').trim();
        const unit = (m[2] || '').toLowerCase();
        const frac = (m[3] || '').toLowerCase();
        if (!rawN && !/مليون|مليار/.test(unit)) continue;
        let val = rawN === 'زوج' ? 2 : (rawN ? parseFloat(rawN.replace(',', '.')) : 1);
        if (isNaN(val)) val = 1;
        if (/نص|نصف|nos/.test(frac)) val += 0.5;
        else if (/ربع|rbo3/.test(frac)) val += 0.25;
        let dzd = val;
        if (/مليار|ملاير|melyar/.test(unit)) dzd = val * 10000000;
        else if (/مليون|ملاين|ملايين|mlayen|melyoun|mlyon/.test(unit)) dzd = val * 10000;
        else if (/الف|ألف|alf/.test(unit)) dzd = val * 10;
        else if (/سنتيم|centime/.test(unit)) dzd = val / 100;
        else if (/دورو|doro/.test(unit)) dzd = val * 5;
        prices.push({ raw: m[0].trim(), dzd: Math.round(dzd), centimes: Math.round(dzd * 100) });
      }
      // PII Redacted
      let redacted = raw.replace(phoneRe, '[PHONE_REDACTED]')
        .replace(/\b00799999\d{12}\b/g, '[RIP_REDACTED]')
        .replace(/\b\d{6,10}\s*(?:cle|clé|مفتاح)\s*\d{2}\b/gi, '[CCP_REDACTED]');
      return { phones, wilayas, prices, redacted, piiCount: phones.length + (redacted.includes('_REDACTED]') && !phones.length ? 1 : 0) };
    }

    function detectCultureAndVerbs(text) {
      const norm = normalizeDarja(text).toLowerCase();
      const hits = { traditions: [], landmarks: [], gastronomy: [], proverbs: [], verbs: [], guides: [] };
      for (const t of (DATA.culture.traditions || [])) {
        if (norm.includes(normalizeDarja(t.name).toLowerCase()) || (t.arabizi && norm.includes(t.arabizi.toLowerCase()))) hits.traditions.push(t);
      }
      for (const l of (DATA.culture.landmarks || [])) {
        const shortName = normalizeDarja(l.name.split('(')[0]).toLowerCase().trim();
        if (shortName.length >= 4 && norm.includes(shortName)) hits.landmarks.push(l);
      }
      for (const g of (DATA.culture.gastronomy || [])) {
        const shortName = normalizeDarja(g.name.split('(')[0]).toLowerCase().trim();
        if (shortName.length >= 4 && norm.includes(shortName)) hits.gastronomy.push(g);
      }
      for (const v of (DATA.verbs.verbs || [])) {
        const forms = [v.verb_ar, v.present_ana, v.past_ana, v.imperative, v.arabizi].filter(Boolean);
        if (forms.some(f => { const nf = normalizeDarja(f).toLowerCase(); return nf.length >= 3 && norm.includes(nf); })) {
          hits.verbs.push(v);
        }
      }
      for (const kb of (DATA.guides.entries || [])) {
        if ((kb.keywords || []).some(k => norm.includes(normalizeDarja(k).toLowerCase()))) hits.guides.push(kb);
      }
      return hits;
    }

    function setNlpPreset(txt) {
      document.getElementById('nlp-input').value = txt;
      runFullNlpAnalysis();
    }

    function runFullNlpAnalysis() {
      const txt = document.getElementById('nlp-input').value.trim();
      if (!txt) return;
      const sent = analyzeSentimentClient(txt);
      const cs = analyzeCodeSwitch(txt);
      const dial = detectDialectClient(txt);
      const ents = extractEntitiesClient(txt);
      const cult = detectCultureAndVerbs(txt);

      const sBadge = document.getElementById('out-sarcasm-badge');
      sBadge.className = sent.sarc.sarcastic ? 'tag tag-terracotta' : 'tag tag-emerald';
      sBadge.textContent = sent.sarc.sarcastic ? '🎭 سخرية / تمنشير' : '✓ نبرة مباشرة';
      document.getElementById('out-sentiment-main').textContent = `${sent.labelAr} (${sent.conf}%)`;
      const bar = document.getElementById('out-sent-bar');
      bar.style.width = sent.conf + '%';
      bar.style.background = sent.label === 'POSITIVE' ? 'var(--emerald)' : (sent.label === 'NEGATIVE' ? 'var(--terracotta)' : 'var(--ochre)');
      document.getElementById('out-sentiment-meta').innerHTML =
        `النتيجة: <strong class="mono">${sent.score}</strong> • نفي ما...ش: <strong>${sent.hasNegWrap ? 'نعم' : 'لا'}</strong><br/>${esc(sent.sarc.reason)}`;

      document.getElementById('out-dialect-badge').textContent = dial.region;
      document.getElementById('out-cs-bar').innerHTML = `
        <div class="meter-seg" style="width:${cs.arPct}%;background:var(--emerald);" title="عربية/دارجة"></div>
        <div class="meter-seg" style="width:${cs.azPct}%;background:var(--ochre);" title="أرابزي"></div>
        <div class="meter-seg" style="width:${cs.frPct}%;background:var(--cobalt);" title="فرنسية"></div>
      `;
      document.getElementById('out-cs-meta').innerHTML =
        `<strong>${esc(dial.nameAr)}</strong><br/>عربية: ${cs.arPct}% • أرابزي: ${cs.azPct}% • فرنسية: ${cs.frPct}%` +
        (dial.hits.length ? `<br/>مؤشرات: ${dial.hits.map(h => `<span class="tag tag-neutral">${esc(h)}</span>`).join(' ')}` : '');

      document.getElementById('out-norm-box').innerHTML = `
        <div class="kv-row"><span class="kv-label">التطبيع:</span><span>${esc(normalizeDarja(txt).slice(0, 75))}</span></div>
        <div class="kv-row"><span class="kv-label">تحويل الأرابزي:</span><span>${esc(arabiziToArabic(txt).slice(0, 75))}</span></div>
        <div class="kv-row"><span class="kv-label">DarjaPhonex:</span><span class="mono">${esc(darjaPhonex(txt))}</span></div>
      `;

      const piiBadge = document.getElementById('out-pii-badge');
      piiBadge.className = ents.piiCount ? 'tag tag-terracotta' : 'tag tag-emerald';
      piiBadge.textContent = ents.piiCount ? `🛡️ حُجب ${ents.piiCount} بيان حساس` : '✓ بلا بيانات حساسة';

      document.getElementById('out-entities-box').innerHTML = `
        <div class="kv-row"><span class="kv-label">الولايات (01–69):</span><span>${ents.wilayas.length ? ents.wilayas.map(w => `<span class="tag tag-emerald">${w.code_str} ${esc(w.name_ar)}</span>`).join(' ') : 'لم تُذكر ولاية'}</span></div>
        <div class="kv-row"><span class="kv-label">أرقام الهاتف:</span><span>${ents.phones.length ? ents.phones.map(p => `<span class="tag tag-cobalt mono">${p.clean} (${p.operator})</span>`).join(' ') : 'لا يوجد'}</span></div>
        <div class="kv-row"><span class="kv-label">الأسعار (دج/سنتيم):</span><span>${ents.prices.length ? ents.prices.map(p => `<span class="tag tag-ochre mono">${p.dzd.toLocaleString()} DZD (${p.centimes.toLocaleString()} cts)</span>`).join(' ') : 'لا يوجد'}</span></div>
        <div class="kv-row"><span class="kv-label">النص المحجوب PII:</span><span style="color:var(--muted);">${esc(ents.redacted)}</span></div>
      `;

      const blocks = [];
      if (cult.traditions.length) {
        blocks.push(`<div><strong>🪡 عادات وتراث مكتشف:</strong> ${cult.traditions.map(t => `<span class="tag tag-emerald">${esc(t.name)}${t.unesco ? ' (UNESCO)' : ''}</span>`).join(' ')}</div>`);
      }
      if (cult.landmarks.length) {
        blocks.push(`<div><strong>🏛️ معالم جزائرية:</strong> ${cult.landmarks.map(l => `<span class="tag tag-cobalt">${esc(l.name)}</span>`).join(' ')}</div>`);
      }
      if (cult.gastronomy.length) {
        blocks.push(`<div><strong>🍲 أطباق تقليدية:</strong> ${cult.gastronomy.map(g => `<span class="tag tag-ochre">${esc(g.name)}</span>`).join(' ')}</div>`);
      }
      if (cult.verbs.length) {
        blocks.push(`<div><strong>⚡ أفعال دارجية:</strong> ${cult.verbs.slice(0, 4).map(v => `<span class="tag tag-neutral">${esc(v.verb_ar)} → ${esc(v.msa_ar)} (${esc(v.present_ana)})</span>`).join(' ')}</div>`);
      }
      const pMatch = (DATA.procedures.procedures || []).find(p =>
        (p.keywords || []).some(k => norm.includes(normalizeDarja(k).toLowerCase()))
      );
      if (pMatch) {
        blocks.push(`<div style="background:var(--emerald-soft);border-right:3px solid var(--emerald);padding:9px 11px;border-radius:6px;margin-top:6px;">
          <strong>🧾 إجراء ووثائق مطابقة: ${esc(pMatch.title_ar)}</strong>
          <div style="font-size:12px;color:var(--ink-soft);margin:4px 0;">${esc(pMatch.darja_guide)}</div>
          <div style="font-size:11.5px;color:var(--emerald);font-weight:700;">الوثائق (${(pMatch.documents_required || []).length}): ${esc((pMatch.documents_required || []).slice(0, 3).join(' • '))}...</div>
        </div>`);
      } else if (cult.guides.length) {
        const g = cult.guides[0];
        blocks.push(`<div style="background:var(--paper);border-right:3px solid var(--emerald);padding:8px 10px;border-radius:6px;margin-top:6px;">
          <strong>📋 دليل مطابق: ${esc(g.title_ar)}</strong><br/>
          <span style="font-size:12.5px;color:var(--ink-soft);">${esc(g.content_darja || g.content_ar)}</span>
        </div>`);
      }
      document.getElementById('out-culture-box').innerHTML = blocks.length
        ? `<div style="display:grid;gap:8px;">${blocks.join('')}</div>`
        : `<p style="color:var(--muted);">جرّب ذكر معلم (مقام الشهيد)، عادة (الشدة التلمسانية)، فعل دارجي (نروح، نقارع)، أو وثيقة (لاكارط، باسبور) لتشاهد الرادار الثقافي والمعرفي يعمل فوراً.</p>`;
    }

    // ===================== COD ORDER EXTRACTOR LAB =====================
    let currentCarrier = 'yalidine';
    let lastCodResult = null;

    function setCodPreset(txt) {
      document.getElementById('cod-input').value = txt;
      runCodExtraction();
    }

    function selectCarrier(btn) {
      document.querySelectorAll('#carrier-tabs .subtab').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      currentCarrier = btn.dataset.carrier;
      renderCodJson();
    }

    function runCodExtraction() {
      const text = document.getElementById('cod-input').value.trim();
      const ents = extractEntitiesClient(text);
      const norm = normalizeDarja(text).toLowerCase();

      const wilaya = ents.wilayas[0] || null;
      const phone = ents.phones[0] || null;
      const price = ents.prices[0] || null;

      const qtyMatch = text.match(/\b([1-9]\d?)\s*(?:حبات|حبه|قطعه|قطع|بياس|صباط|تريكو|كاسكيت|كاسكيتات|سروال|حذاء|سبردينه|parfum|sabbat|pieces?)/i);
      const qty = qtyMatch ? Number(qtyMatch[1]) : 1;
      const sizeMatch = text.match(/(?:طاي|مقاس|taille|size)\s*[:#-]?\s*(XS|S|M|L|XL|XXL|XXXL|\d{2})\b/i);
      const size = sizeMatch ? sizeMatch[1].toUpperCase() : null;
      const nameMatch = text.match(/(?:الاسم|اسمي|سميتي|isem|nom)\s*[:#-]?\s*([^\d,،.\n]{2,32})/i);
      const customerName = nameMatch ? nameMatch[1].trim().split(/\s+/).slice(0, 3).join(' ') : null;
      const isStopDesk = /(ستوب\s*ديسك|stop\s*desk|مكتب|بيرو|agence|bureau)/i.test(text);
      const deliveryType = isStopDesk ? 'stop_desk' : 'home';

      // Completeness & Retour Risk
      const missing = [];
      if (!phone) missing.push('رقم الهاتف');
      if (!wilaya) missing.push('الولاية');
      if (!customerName) missing.push('اسم الزبون');
      if (!price) missing.push('السعر (اختياري)');
      const comp = Math.round(((4 - missing.length) / 4) * 100);

      const riskReasons = [];
      let riskScore = 0;
      if (!phone) { riskScore += 40; riskReasons.push('غياب رقم هاتف جزائري صالح'); }
      else if (/(\d)\1{5,}/.test(phone.clean) || /123456/.test(phone.clean)) { riskScore += 55; riskReasons.push('نمط رقم هاتف مشبوه أو مكرر (احتمال Fake Order)'); }
      if (!wilaya) { riskScore += 25; riskReasons.push('الولاية غير محددة بوضوح'); }
      if (!customerName) { riskScore += 15; riskReasons.push('اسم المستلم غير مذكور في الرسالة'); }
      if (/(زربولي|اليوم برك|بسرعه)/.test(norm) && riskScore > 0) { riskScore += 10; riskReasons.push('ضغط استعجال مع نقص بيانات أساسية'); }
      if (/(ابعثلي\s+الكود|اعطيني\s+الكود|الكود\s+اللي\s+جاك|كود\s+(?:التاكيد|بريدي\s*موب|الذهبيه)|صوره\s+(?:البطاقه\s+)?الذهبيه|code\s+(?:otp|sms|cvv|baridimob))/i.test(norm)) {
        riskScore = Math.min(100, riskScore + 75);
        riskReasons.push('🚨 تحذير احتيال وتصيّد (BaridiMob / Edahabia OTP Phishing — SCAM_PHISHING_SIGNAL)');
      }
      const riskLevel = riskScore >= 50 ? 'HIGH' : (riskScore >= 25 ? 'MEDIUM' : 'LOW');

      const payloads = {
        yalidine: {
          order_id: 'DZ-' + Math.floor(100000 + Math.random() * 899999),
          firstname: customerName || 'غير محدد',
          contact_phone: phone ? phone.clean : '',
          to_wilaya_id: wilaya ? wilaya.code : null,
          to_wilaya_name: wilaya ? wilaya.name_fr : '',
          is_stopdesk: isStopDesk,
          product_list: `المنتج (الكمية: ${qty}${size ? ', المقاس: ' + size : ''})`,
          price: price ? price.dzd : 0,
          freeshipping: false,
        },
        zr_express: {
          NomComplet: customerName || 'غير محدد',
          MobileA: phone ? phone.clean : '',
          IDWilaya: wilaya ? wilaya.code : null,
          TypeLivraison: isStopDesk ? 1 : 0,
          Total: price ? price.dzd : 0,
          Produit: `Qty x${qty}${size ? ' [' + size + ']' : ''}`,
        },
        maystro: {
          customer_name: customerName || 'غير محدد',
          customer_phone: phone ? phone.clean : '',
          wilaya: wilaya ? wilaya.code : null,
          delivery_type: isStopDesk ? 1 : 0,
          total_price: price ? price.dzd : 0,
          note: size ? `Size ${size}` : '',
        },
        guepex: {
          client: customerName || 'غير محدد',
          phone: phone ? phone.clean : '',
          wilaya_code: wilaya ? wilaya.code_str : '',
          stopdesk: isStopDesk,
          cod_amount_dzd: price ? price.dzd : 0,
          quantity: qty,
        },
      };

      lastCodResult = { payloads, riskLevel, riskScore, riskReasons, comp, missing, wilaya, phone, price, qty, size, customerName, deliveryType };

      const rb = document.getElementById('cod-risk-badge');
      rb.className = riskLevel === 'HIGH' ? 'tag tag-terracotta' : (riskLevel === 'MEDIUM' ? 'tag tag-ochre' : 'tag tag-emerald');
      rb.textContent = riskLevel === 'HIGH' ? `🚨 خطر Retour مرتفع (${riskScore}%)` : (riskLevel === 'MEDIUM' ? `⚠️ خطر متوسط (${riskScore}%)` : `✅ خطر منخفض (${riskScore}%)`);

      document.getElementById('cod-comp-pct').textContent = comp + '%';
      const cb = document.getElementById('cod-comp-bar');
      cb.style.width = comp + '%';
      cb.style.background = comp >= 75 ? 'var(--emerald)' : (comp >= 50 ? 'var(--ochre)' : 'var(--terracotta)');

      document.getElementById('cod-summary-list').innerHTML = `
        <div class="kv-row"><span class="kv-label">الزبون:</span><strong>${esc(customerName || 'غير مذكور')}</strong></div>
        <div class="kv-row"><span class="kv-label">الهاتف:</span><span class="mono">${phone ? `${phone.clean} (${phone.operator})` : 'مفقود ❌'}</span></div>
        <div class="kv-row"><span class="kv-label">الولاية:</span><strong>${wilaya ? `${wilaya.code_str} — ${esc(wilaya.name_ar)} (${esc(wilaya.name_fr)})` : 'غير محددة ❌'}</strong></div>
        <div class="kv-row"><span class="kv-label">نوع التوصيل:</span><span class="tag tag-cobalt">${isStopDesk ? '🏢 مكتب (Stop-Desk)' : '🏠 للمنزل (Home)'}</span></div>
        <div class="kv-row"><span class="kv-label">الكمية والمقاس:</span><span>الكمية: <strong class="mono">${qty}</strong> ${size ? `• المقاس: <strong class="mono">${esc(size)}</strong>` : ''}</span></div>
        <div class="kv-row"><span class="kv-label">المبلغ COD:</span><strong class="mono">${price ? `${price.dzd.toLocaleString()} DZD (${price.centimes.toLocaleString()} سنتيم)` : 'غير محدد'}</strong></div>
      `;

      document.getElementById('cod-risk-reasons').innerHTML = riskReasons.length
        ? `<div style="background:var(--terracotta-soft);border:1px solid var(--terracotta);border-radius:8px;padding:9px 12px;font-size:12.5px;color:var(--terracotta);"><strong>ملاحظات الحماية:</strong><ul style="margin:4px 16px 0 0;">${riskReasons.map(r => `<li>${esc(r)}</li>`).join('')}</ul></div>`
        : `<div style="background:var(--emerald-soft);border:1px solid var(--emerald);border-radius:8px;padding:9px 12px;font-size:12.5px;color:var(--emerald);">✅ الطلبية متناسقة وجاهزة للإرسال الفوري إلى شركة التوصيل.</div>`;

      renderCodJson();
    }

    function renderCodJson() {
      if (!lastCodResult) return;
      document.getElementById('cod-json-out').textContent = JSON.stringify(lastCodResult.payloads[currentCarrier], null, 2);
    }

    function copyCodJson() {
      navigator.clipboard?.writeText(document.getElementById('cod-json-out').textContent || '');
      showToast('تم نسخ JSON شركة التوصيل 📋');
    }

    // ===================== DZCROWD 69-WILAYA DATA ENGINE (OFFLINE + SERVERLESS D1 AUTO-SYNC) =====================
    const DEFAULT_CROWD_API = ''; // Set to your deployed Cloudflare Worker URL (deploy/crowd-worker/) when live
    const CROWD_DECK = [
      { type: 'battle', id: 'b_sarcasm', badge: '⚔️ تحكيم DPO — كشف السخرية', xp: 15, prompt: 'زبون كتب: «يعطيك الصحة الخدمة هايلة بصح الكولي ضاع في الطريق!». كيفاش يفهمها الـ AI؟', a: 'مشاعر سلبية (سخرية/تمنشير جزائري): يجب الاعتذار الفوري وفتح تذكرة تتبع للطرد.', b: 'مشاعر إيجابية لأنه بدأ الجملة بعبارة «يعطيك الصحة» و«هايلة».' },
      { type: 'quest', id: 'q_verb', category: 'darja_verb', badge: '⚡ تحدي الأفعال الدارجية', xp: 20, prompt: 'اعطينا فعل دارجي مميّز من ولايتك (غير مشهور في كل الولايات) وكيفاش تصرّفوه!', ph: 'مثال: قارع / حوّد / زقّى / سولف...' },
      { type: 'battle', id: 'b_doro', badge: '⚔️ تحكيم DPO — الدورو والسنتيم', xp: 15, prompt: 'مواطن قالك: «السلعة بـ 300 ألف سنتيم». قداش تساوي بالدينار الجزائري؟', a: 'تساوي 3000 دج (دينار جزائري) — لأن 100 سنتيم = 1 دج.', b: 'تساوي 300,000 دج.' },
      { type: 'quest', id: 'q_cod', category: 'cod_ecommerce', badge: '📦 تحدي التجارة الإلكترونية COD', xp: 20, prompt: 'كيفاش يكتب الزبون في ولايتك باش يطلب توصيل ستوب ديسك أو يسقسي على السومة؟', ph: 'مثال: خويا ديرلي حبة ستوب ديسك ياليدين قالمة...' },
      { type: 'quest', id: 'q_tamazight', category: 'tamazight_term', badge: '♓ تحدي الأمازيغية وتيفيناغ', xp: 25, prompt: 'شاركنا كلمة أو عبارة أمازيغية (قبائلية، شاوية، مزابية، تارقية، شنوية، زناتية) ومعناها:', ph: 'مثال: ⵜⴰⵏⵎⵎⵉⵔⵜ / تانميرت / يطيج / أمان...' },
      { type: 'battle', id: 'b_unesco', badge: '⚔️ تحكيم DPO — التراث الجزائري', xp: 15, prompt: 'سائح يسأل: ما هي «الشدة التلمسانية» و«السبيبة»؟', a: 'الشدة التلمسانية لباس تقليدي ملكي تلمساني، والسبيبة مهرجان وطقس تراثي أصيل في جانت؛ كلاهما مصنّف في التراث اللامادي لليونسكو.', b: 'هما أكلتان تقليديتان من شمال الجزائر فقط.' },
      { type: 'quest', id: 'q_trad', category: 'tradition_custom', badge: '🪡 تحدي العادات والتقاليد', xp: 20, prompt: 'اذكر عادة أو لباساً تقليدياً أو أكلة عريقة من ولايتك مع نبذة سريعة عنها:', ph: 'مثال: التويزة، القندورة، الزفيطي، المردود...' },
      { type: 'battle', id: 'b_wilaya59', badge: '⚔️ تحكيم DPO — الـ 69 ولاية', xp: 15, prompt: 'زبون يطلب التوصيل إلى ولاية أفلو (59) أو القنطرة (62). كيف يرد النظام؟', a: 'يتعرف عليهما ضمن الولايات الـ 11 الجديدة (59–69) ويجهّز التوصيل بدقة.', b: 'يقول أن الجزائر فيها 48 ولاية فقط ويرفض الطلبية.' },
      { type: 'quest', id: 'q_place', category: 'place_landmark', badge: '🏛️ كنوز ومعالم خفية', xp: 20, prompt: 'معلم تاريخي، شاطئ، جبل، أو موقع رائع في ولايتك يستحق أن يعرفه كل جزائري:', ph: 'اسم المعلم والبلدية ونصيحة للزائر...' },
      { type: 'battle', id: 'b_law1807', badge: '⚔️ تحكيم DPO — قانون 18-07', xp: 15, prompt: 'شركة جزائرية تريد إرسال أرقام هواتف وحسابات CCP زبائنها لنموذج ذكاء اصطناعي خارج الجزائر. وش الصح؟', a: 'يجب حجب المعطيات الشخصية محلياً (قانون 18-07) والالتزام بتصريح ANPDP قبل أي معالجة أو نقل للخارج.', b: 'عادي يمكن إرسال كل أرقام الهواتف والـ RIP بلا حجب.' },
      { type: 'quest', id: 'q_sarc', category: 'emotion_sarcasm', badge: '🎭 صائد التمنشير الجزائري', xp: 20, prompt: 'اعطينا جملة ساخرة جزائرية (تمنشير) ظاهرها مدح لكنها نقد أو غضب في الحقيقة:', ph: 'مثال: برافو عليكم الكونيكسيون طيارة اليوم (مافتحش حتى غوغل)...' },
      { type: 'quest', id: 'q_admin', category: 'admin_real_life', badge: '📋 واقع الإدارة والوثائق', xp: 20, prompt: 'نصيحة واقعية أو وثيقة مهمة في إدارة جزائرية (بلدية، جامعة، CNAS، بريد) تنقذ بها مواطناً آخر:', ph: 'مثال: ما تغلفش الباك بالبلاستيك قبل التصديق فالخارجية...' },
    ];

    let crowdIdx = 0;
    let crowdServerLive = false;
    let crowdApiBase = '';
    let crowdLiveStats = null;

    function resolveCrowdApiBase() {
      const qs = new URLSearchParams(window.location.search).get('crowd_api');
      if (qs && /^https?:\/\//i.test(qs)) {
        localStorage.setItem('dz_crowd_api', qs.replace(/\/+$/, ''));
      }
      return (window.DZ_CROWD_API || localStorage.getItem('dz_crowd_api') || DEFAULT_CROWD_API || '').replace(/\/+$/, '');
    }

    function getCrowdState() {
      return {
        xp: Number(localStorage.getItem('pg_cr_xp') || '0'),
        streak: Number(localStorage.getItem('pg_cr_streak') || '0'),
        wilaya: localStorage.getItem('pg_cr_wilaya') ? Number(localStorage.getItem('pg_cr_wilaya')) : null,
        vault: JSON.parse(localStorage.getItem('pg_cr_vault') || '[]'),
        battles: JSON.parse(localStorage.getItem('pg_cr_battles') || '[]'),
      };
    }

    function previewCrowdPii() {
      const box = document.getElementById('cr-pii-preview');
      if (!box) return;
      const t = document.getElementById('cr-free-text')?.value || '';
      const m = document.getElementById('cr-free-meaning')?.value || '';
      const r1 = extractEntitiesClient(t).redacted;
      const r2 = extractEntitiesClient(m).redacted;
      if (r1 !== t || r2 !== m) {
        box.style.display = 'block';
        box.innerHTML = `🛡️ <strong>حماية قانون 18-07 مفعّلة:</strong> سيتم حجب المعلومات الشخصية تلقائياً قبل الحفظ:<br/><span class="mono">${esc(r1)}</span>`;
      } else {
        box.style.display = 'none';
      }
    }

    function saveCrowdContribution(entry) {
      const st = getCrowdState();
      const cleanedText = extractEntitiesClient(entry.text || '').redacted;
      const cleanedMeaning = extractEntitiesClient(entry.meaning || '').redacted;
      const item = {
        ...entry,
        text: cleanedText,
        meaning: cleanedMeaning,
        wilaya_code: st.wilaya,
        consent_open_mit: true,
        created_at: new Date().toISOString(),
      };
      st.vault.unshift(item);
      localStorage.setItem('pg_cr_vault', JSON.stringify(st.vault.slice(0, 100)));
      renderCrowdLeaderboard();
      if (crowdServerLive) {
        fetch(`${crowdApiBase}/api/crowd/submit`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ ...item, consent: true }),
        })
          .then(() => probeCrowdBackend())
          .catch(() => {});
      }
    }

    function addCrowdXp(base) {
      const st = getCrowdState();
      const newStreak = st.streak + 1;
      const mult = newStreak >= 6 ? 2 : (newStreak >= 3 ? 1.5 : 1);
      const earned = Math.round(base * mult);
      localStorage.setItem('pg_cr_xp', String(st.xp + earned));
      localStorage.setItem('pg_cr_streak', String(newStreak));
      renderCrowdHud();
      return earned;
    }

    function renderCrowdHud() {
      const st = getCrowdState();
      let rank = '🌱 زائر القصبة', goal = 100, prev = 0;
      if (st.xp >= 600) { rank = '👑 سفير الـ 69 ولاية'; goal = 1200; prev = 600; }
      else if (st.xp >= 300) { rank = '🏛️ حكواتي الجزائر'; goal = 600; prev = 300; }
      else if (st.xp >= 150) { rank = '🔥 عرّاف الدارجة'; goal = 300; prev = 150; }
      else if (st.xp >= 60) { rank = '⚡ ولد الحومة'; goal = 150; prev = 60; }

      document.getElementById('cr-rank').textContent = rank;
      document.getElementById('cr-streak').textContent = `🔥 سلسلة ${st.streak}`;
      document.getElementById('cr-xp').textContent = `${st.xp} XP`;
      document.getElementById('cr-xp-bar').style.width = Math.min(100, Math.round(((st.xp - prev) / (goal - prev)) * 100)) + '%';
      document.getElementById('cr-vault-count').textContent = String(st.vault.length + st.battles.length);
      const wObj = DATA.wilayas.find(w => w.code === st.wilaya);
      document.getElementById('cr-wilaya-tag').textContent = wObj ? `${wObj.code_str} ${wObj.name_ar}` : 'اختر ولايتك';
    }

    function renderCrowdMosaic() {
      const st = getCrowdState();
      const contributedCodes = new Set(st.vault.map(v => v.wilaya_code).filter(Boolean));
      document.getElementById('cr-wilaya-mosaic').innerHTML = DATA.wilayas.map(w => {
        const cls = w.code === st.wilaya ? 'w-cell active' : (contributedCodes.has(w.code) ? 'w-cell done' : 'w-cell');
        return `<button type="button" class="${cls}" onclick="pickCrowdWilaya(${w.code})" title="${esc(w.name_ar)} (${esc(w.name_fr)})"><strong class="mono">${w.code_str}</strong><br/>${esc(w.name_ar.slice(0, 7))}</button>`;
      }).join('');
    }

    function pickCrowdWilaya(code) {
      localStorage.setItem('pg_cr_wilaya', String(code));
      const w = DATA.wilayas.find(x => x.code === code);
      renderCrowdHud();
      renderCrowdMosaic();
      if (w) showToast(`تم اعتماد ولاية ${w.name_ar} (${w.code_str}) 📍`);
    }

    function renderCrowdStage() {
      const q = CROWD_DECK[crowdIdx % CROWD_DECK.length];
      const stage = document.getElementById('cr-stage');
      if (q.type === 'battle') {
        stage.innerHTML = `
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
            <span class="tag tag-cobalt">${esc(q.badge)}</span>
            <span class="tag tag-ochre mono">+${q.xp} XP</span>
          </div>
          <h3 class="serif" style="font-size:24px;margin-bottom:10px;">${esc(q.prompt)}</h3>
          <div class="battle-pair">
            <button type="button" class="battle-card" onclick="crowdBattleVote('a')">
              <div style="display:flex;justify-content:space-between;margin-bottom:6px;"><strong style="color:var(--emerald);">البطاقة A</strong><span class="tag tag-neutral mono">1</span></div>
              ${esc(q.a)}
            </button>
            <button type="button" class="battle-card" onclick="crowdBattleVote('b')">
              <div style="display:flex;justify-content:space-between;margin-bottom:6px;"><strong style="color:var(--emerald);">البطاقة B</strong><span class="tag tag-neutral mono">2</span></div>
              ${esc(q.b)}
            </button>
          </div>
          <div style="display:flex;justify-content:space-between;align-items:center;margin-top:8px;">
            <span style="font-size:12px;color:var(--muted);">تلميح: اضغط <span class="mono">1</span> أو <span class="mono">2</span> للتحكيم السريع</span>
            <button type="button" class="btn btn-sand btn-sm" onclick="crowdNext(true)">تخطي ⏭</button>
          </div>
        `;
      } else {
        stage.innerHTML = `
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
            <span class="tag tag-emerald">${esc(q.badge)}</span>
            <span class="tag tag-ochre mono">+${q.xp} XP</span>
          </div>
          <h3 class="serif" style="font-size:24px;margin-bottom:12px;">${esc(q.prompt)}</h3>
          <input type="text" id="cr-q-text" placeholder="${esc(q.ph)}" style="margin-bottom:8px;" onkeydown="if(event.key==='Enter')crowdSubmitQuest()" />
          <input type="text" id="cr-q-meaning" placeholder="المعنى أو التصريف أو القصة (اختياري)..." style="margin-bottom:12px;" />
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button type="button" class="btn btn-primary" style="flex:1;" onclick="crowdSubmitQuest()">حفظ وكسب +${q.xp} XP ⚡</button>
            <button type="button" class="btn btn-sand" onclick="crowdNext(true)">تحدٍ آخر ⏭</button>
          </div>
        `;
      }
    }

    function crowdNext(resetStreak = false) {
      if (resetStreak) { localStorage.setItem('pg_cr_streak', '0'); renderCrowdHud(); }
      crowdIdx = (crowdIdx + 1) % CROWD_DECK.length;
      renderCrowdStage();
    }

    function crowdBattleVote(choice) {
      const q = CROWD_DECK[crowdIdx % CROWD_DECK.length];
      const st = getCrowdState();
      const voteObj = { quest_id: q.id, prompt: q.prompt, chosen: choice === 'a' ? q.a : q.b, rejected: choice === 'a' ? q.b : q.a, wilaya_code: st.wilaya };
      st.battles.unshift(voteObj);
      localStorage.setItem('pg_cr_battles', JSON.stringify(st.battles.slice(0, 100)));
      if (crowdServerLive) {
        fetch(`${crowdApiBase}/api/crowd/battle`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(voteObj),
        }).catch(() => {});
      }
      const gained = addCrowdXp(q.xp);
      renderCrowdLeaderboard();
      showToast(`تحكيم DPO ممتاز! +${gained} XP 🔥`);
      crowdNext(false);
    }

    function crowdSubmitQuest() {
      const q = CROWD_DECK[crowdIdx % CROWD_DECK.length];
      const txt = document.getElementById('cr-q-text').value.trim();
      if (txt.length < 2) { showToast('اكتب إجابة واضحة أولاً'); return; }
      const meaning = document.getElementById('cr-q-meaning').value.trim() || q.prompt;
      saveCrowdContribution({ category: q.category, text: txt, meaning });
      const gained = addCrowdXp(q.xp);
      renderCrowdMosaic();
      showToast(`يعطيك الصحة! تم حفظ مساهمتك (+${gained} XP) 🏆`);
      crowdNext(false);
    }

    function switchCrowdSub(name, btn) {
      document.querySelectorAll('#ws-crowd .subtabs .subtab').forEach(b => { if (b.dataset.cr) b.classList.remove('active'); });
      if (btn) btn.classList.add('active');
      ['play', 'free', 'verify', 'vault'].forEach(p => {
        const el = document.getElementById('cr-panel-' + p);
        if (el) el.style.display = p === name ? 'block' : 'none';
      });
      if (name === 'vault') renderCrowdVault();
      if (name === 'verify') loadCrowdFeed();
    }

    function renderCrowdLeaderboard() {
      const el = document.getElementById('cr-leaderboard');
      if (!el) return;
      const st = getCrowdState();
      const scoreMap = new Map();
      // Merge live server leaderboard if connected
      const liveRows = (crowdLiveStats && crowdLiveStats.wilaya_leaderboard) || [];
      for (const r of liveRows) {
        scoreMap.set(Number(r.wilaya_code), Number(r.points || r.count * 10));
      }
      // Merge local session contributions so the contributor sees instant feedback
      for (const v of st.vault) {
        if (v.wilaya_code) scoreMap.set(v.wilaya_code, (scoreMap.get(v.wilaya_code) || 0) + 20);
      }
      for (const b of st.battles) {
        if (b.wilaya_code) scoreMap.set(b.wilaya_code, (scoreMap.get(b.wilaya_code) || 0) + 15);
      }
      const ranked = Array.from(scoreMap.entries()).sort((a, b) => b[1] - a[1]).slice(0, 5);
      if (!ranked.length) {
        el.innerHTML = `<div style="background:var(--paper);border:1px dashed var(--line);border-radius:8px;padding:8px 10px;font-size:12px;color:var(--muted);">اختر ولايتك وشارك بأول عبارة لتتصدر ولايتك قائمة الـ 69 ولاية 🇩🇿</div>`;
        return;
      }
      const medals = ['🥇', '🥈', '🥉', '4️⃣', '5️⃣'];
      el.innerHTML = ranked.map(([code, pts], i) => {
        const w = DATA.wilayas.find(x => x.code === code);
        const wName = w ? `${w.code_str} ${w.name_ar}` : `ولاية ${code}`;
        return `<div style="display:flex;justify-content:space-between;align-items:center;background:var(--paper);border:1px solid var(--line);border-radius:7px;padding:5px 9px;font-size:12.5px;"><span>${medals[i] || '•'} <strong>${esc(wName)}</strong></span><span class="tag tag-emerald mono">${pts} pts</span></div>`;
      }).join('');
    }

    async function loadCrowdFeed() {
      const el = document.getElementById('cr-verify-list');
      if (!el) return;
      if (!crowdServerLive) {
        el.innerHTML = `<div style="background:var(--paper);border:1.5px dashed var(--line);border-radius:9px;padding:14px;font-size:13px;color:var(--ink-soft);">
          <strong>🌐 خادم التحقق المجتمعي الحي (Cloudflare D1 / Local Server):</strong><br/>
          عند تشغيل <code dir="ltr">darja-nlp server</code> محلياً أو نشر <code dir="ltr">deploy/crowd-worker/</code> مجاناً على Cloudflare Workers، تظهر هنا مساهمات الجزائريين للتصويت المباشر (👍 / 👎).<br/>
          <span style="color:var(--emerald);font-weight:600;">حالياً يمكنك المساهمة وإرسال بياناتك فوراً عبر GitHub Issues حيث يتحقق منها البوت الآلي فوراً!</span>
        </div>`;
        return;
      }
      try {
        const res = await fetch(`${crowdApiBase}/api/crowd/feed?status=pending&limit=10`);
        const data = await res.json();
        const items = data.items || [];
        if (!items.length) {
          el.innerHTML = '<p style="color:var(--muted);font-size:13px;">لا توجد مساهمات بانتظار المراجعة حالياً — أضف أول مساهمة من ولايتك!</p>';
          return;
        }
        el.innerHTML = items.map(it => `
          <div style="background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:10px 12px;">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:5px;">
              <span class="tag tag-cobalt">${esc(it.category)}</span>
              <span class="mono" style="font-size:11.5px;color:var(--muted);">${it.wilaya_code ? 'Wilaya ' + String(it.wilaya_code).padStart(2, '0') : 'DZ'} • 👍 ${it.votes_up || 0} / 👎 ${it.votes_down || 0}</span>
            </div>
            <strong>${esc(it.text_clean || it.text)}</strong>
            <div style="font-size:12.5px;color:var(--muted);margin:4px 0 8px;">${esc(it.meaning_clean || it.meaning || '')}</div>
            <div style="display:flex;gap:8px;">
              <button type="button" class="btn btn-primary btn-sm" onclick="voteCrowdItem('${esc(it.id)}', 'up')">👍 صحيح وموثوق</button>
              <button type="button" class="btn btn-sand btn-sm" onclick="voteCrowdItem('${esc(it.id)}', 'down')">👎 غير دقيق</button>
            </div>
          </div>
        `).join('');
      } catch (e) {
        el.innerHTML = '<p style="color:var(--terracotta);font-size:13px;">تعذر تحميل قائمة المراجعة.</p>';
      }
    }

    async function voteCrowdItem(id, direction) {
      if (!crowdServerLive) return;
      try {
        await fetch(`${crowdApiBase}/api/crowd/vote`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ id, direction }),
        });
        addCrowdXp(5);
        showToast('تم تسجيل صوتك (+5 XP) ✅');
        loadCrowdFeed();
        probeCrowdBackend();
      } catch (e) {}
    }

    function pickCrowdCat(btn) {
      document.querySelectorAll('#cr-cat-grid .subtab').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      document.getElementById('cr-free-cat').value = btn.dataset.cat;
    }

    function submitCrowdFree() {
      const consent = document.getElementById('cr-consent-mit');
      if (consent && !consent.checked) { showToast('يرجى الموافقة على شرط الرخصة المفتوحة وحماية قانون 18-07'); return; }
      const cat = document.getElementById('cr-free-cat').value;
      const txt = document.getElementById('cr-free-text').value.trim();
      const mean = document.getElementById('cr-free-meaning').value.trim();
      if (txt.length < 2 || mean.length < 2) { showToast('يرجى ملء النص والشرح معاً'); return; }
      saveCrowdContribution({ category: cat, text: txt, meaning: mean });
      const gained = addCrowdXp(20);
      document.getElementById('cr-free-text').value = '';
      document.getElementById('cr-free-meaning').value = '';
      previewCrowdPii();
      renderCrowdMosaic();
      showToast(crowdServerLive ? `تم الإرسال المباشر للخادم الحي! +${gained} XP ⚡` : `تم الحفظ في خزينتك! +${gained} XP ⚡`);
    }

    function openGithubIssueFromForm() {
      const cat = document.getElementById('cr-free-cat').value;
      const txt = extractEntitiesClient(document.getElementById('cr-free-text').value.trim()).redacted;
      const mean = extractEntitiesClient(document.getElementById('cr-free-meaning').value.trim()).redacted;
      const st = getCrowdState();
      const title = encodeURIComponent(`[DzCrowd][${cat}] ${txt.slice(0, 50) || 'مساهمة جزائرية جديدة'}`);
      const body = encodeURIComponent(`### مساهمة عبر دار الدارجة (DzCrowd — محمية بقانون 18-07)\n- **التصنيف:** \`${cat}\`\n- **الولاية:** ${st.wilaya || 'غير محددة'}\n- **النص:** ${txt}\n- **الشرح / التصريف:** ${mean}\n\n\`\`\`json\n${JSON.stringify({ category: cat, wilaya_code: st.wilaya, text: txt, meaning: mean, consent_open_mit: true }, null, 2)}\n\`\`\``);
      window.open(`${REPO_URL}/issues/new?labels=dzcrowd-data&title=${title}&body=${body}`, '_blank', 'noopener');
    }

    function renderCrowdVault() {
      const st = getCrowdState();
      const el = document.getElementById('cr-vault-list');
      if (!st.vault.length && !st.battles.length) {
        el.innerHTML = '<p style="color:var(--muted);">لم تسجّل مساهمات بعد — العب بطاقة واحدة أو أضف مصطلحاً من ولايتك ليظهر هنا جاهزاً للتصدير أو الإرسال لـ GitHub.</p>';
        return;
      }
      el.innerHTML = st.vault.map(v => `
        <div style="background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:10px 12px;">
          <div style="display:flex;justify-content:space-between;font-size:11.5px;margin-bottom:4px;">
            <span class="tag tag-emerald">${esc(v.category)}</span>
            <span class="mono" style="color:var(--muted);">${v.wilaya_code ? 'Wilaya ' + String(v.wilaya_code).padStart(2, '0') : 'DZ'}</span>
          </div>
          <strong>${esc(v.text)}</strong>
          <div style="font-size:13px;color:var(--muted);">${esc(v.meaning)}</div>
        </div>
      `).join('') + (st.battles.length ? `<div style="font-size:12.5px;color:var(--cobalt);margin-top:6px;">⚔️ بالإضافة إلى ${st.battles.length} حكم A/B جاهز لتصدير DPO JSONL.</div>` : '');
    }

    function submitVaultToGithub() {
      const st = getCrowdState();
      const payload = { contributions: st.vault.slice(0, 15), battle_preferences: st.battles.slice(0, 15) };
      const title = encodeURIComponent(`[DzCrowd Batch] ${st.vault.length} مساهمة + ${st.battles.length} تحكيم`);
      const body = encodeURIComponent(`### حزمة مساهمات مجتمعية من أركيد دار الدارجة\n\`\`\`json\n${JSON.stringify(payload, null, 2)}\n\`\`\``);
      window.open(`${REPO_URL}/issues/new?title=${title}&body=${body}`, '_blank', 'noopener');
    }

    function downloadVault(fmt) {
      const st = getCrowdState();
      let content = '', filename = 'dzcrowd_export.jsonl';
      if (fmt === 'sft') {
        content = st.vault.map(v => JSON.stringify({ messages: [{ role: 'user', content: `اشرح (${v.category}): ${v.text}` }, { role: 'assistant', content: v.meaning }] })).join('\n');
        filename = 'dzcrowd_sft.jsonl';
      } else {
        content = st.battles.map(b => JSON.stringify({ prompt: b.prompt, chosen: b.chosen, rejected: b.rejected })).join('\n');
        filename = 'dzcrowd_dpo.jsonl';
      }
      if (!content) { showToast('الخزينة فارغة لهذا النوع بعد'); return; }
      const blob = new Blob([content], { type: 'application/json;charset=utf-8' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = filename;
      a.click();
      showToast('تم تحميل الملف: ' + filename);
    }

    function renderCrowdAll() {
      renderCrowdHud();
      renderCrowdLeaderboard();
      renderCrowdMosaic();
      renderCrowdStage();
    }

    document.addEventListener('keydown', (e) => {
      if (e.target && ['INPUT', 'TEXTAREA', 'SELECT'].includes(e.target.tagName)) return;
      if (!document.getElementById('ws-crowd').classList.contains('active')) return;
      if (document.getElementById('cr-panel-play').style.display === 'none') return;
      const q = CROWD_DECK[crowdIdx % CROWD_DECK.length];
      if (q.type === 'battle' && e.key === '1') crowdBattleVote('a');
      else if (q.type === 'battle' && e.key === '2') crowdBattleVote('b');
      else if (e.key === 'Escape') crowdNext(true);
    });

    // ===================== ENCYCLOPEDIA & 100-VERB CONJUGATOR =====================
    let currentEncTab = 'verbs';

    function switchEncTab(btn) {
      document.querySelectorAll('#enc-tabs .subtab').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      currentEncTab = btn.dataset.enc;
      document.getElementById('unesco-filter-wrap').style.display = currentEncTab === 'traditions' ? 'inline-flex' : 'none';
      const conjBox = document.getElementById('live-conj-box');
      if (conjBox) conjBox.style.display = currentEncTab === 'verbs' ? 'block' : 'none';
      renderEncyclopedia();
    }

    function runLiveConjugator() {
      const raw = (document.getElementById('live-conj-input')?.value || '').trim();
      const out = document.getElementById('live-conj-out');
      if (!out || !raw) return;
      const nRaw = normalizeDarja(raw).toLowerCase();
      const exact = (DATA.verbs.verbs || []).find(v =>
        [v.verb_ar, v.arabizi, v.present_ana, v.msa_ar].some(x => x && normalizeDarja(x).toLowerCase() === nRaw)
      );
      let base = exact ? exact.verb_ar : normalizeDarja(arabiziToArabic(raw));
      const isDef = base.endsWith('ا') || base.endsWith('ى');
      const isHol = base.length === 3 && base[1] === 'ا';
      let pastStem = exact ? (exact.past_ana.endsWith('ت') ? exact.past_ana.slice(0, -1) : base) : (isDef ? base.slice(0, -1) + 'ي' : (isHol ? base[0] + base[2] : base));
      let presStem = exact ? (exact.present_ana.startsWith('ن') ? exact.present_ana.slice(1) : exact.present_ana) : (isDef ? base.slice(0, -1) + 'ي' : (isHol ? base[0] + 'و' + base[2] : base));
      const pres = [
        ['أنا', exact ? exact.present_ana : 'ن' + presStem],
        ['نتا', exact ? exact.present_nta : 'ت' + presStem],
        ['نتي', presStem.endsWith('ي') ? 'ت' + presStem : 'ت' + presStem + 'ي'],
        ['هو', 'ي' + presStem],
        ['هي', 'ت' + presStem],
        ['حنا', exact ? exact.present_hna : (isDef ? 'ن' + presStem.slice(0, -1) + 'و' : 'ن' + presStem + 'و')],
        ['نتوما', isDef ? 'ت' + presStem.slice(0, -1) + 'و' : 'ت' + presStem + 'و'],
        ['هوما', isDef ? 'ي' + presStem.slice(0, -1) + 'و' : 'ي' + presStem + 'و'],
      ];
      const past = [
        ['أنا', pastStem + 'ت'],
        ['نتا', pastStem + 'ت'],
        ['نتي', pastStem + 'تي'],
        ['هو', base],
        ['هي', isDef ? base.slice(0, -1) + 'ات' : base + 'ت'],
        ['حنا', pastStem + 'نا'],
        ['نتوما', pastStem + 'تو'],
        ['هوما', isDef ? base.slice(0, -1) + 'او' : base + 'و'],
      ];
      out.innerHTML = `
        <div style="font-size:12px;margin-bottom:6px;">
          <span class="tag tag-emerald">${exact ? 'من المعجم الموثّق' : 'تصريف قياسي آلي'}</span>
          ${exact ? `<span style="margin-right:6px;">الفصحى: <strong>${esc(exact.msa_ar)}</strong> • 🇫🇷 ${esc(exact.fr)}</span>` : ''}
        </div>
        <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(135px,1fr));gap:6px;">
          ${pres.map((p, i) => `<div class="conj-cell"><span>${p[0]}</span><strong>${esc(p[1])}</strong><div style="font-size:10.5px;color:var(--muted);">ماضي: ${esc(past[i][1])}</div><div style="font-size:10.5px;color:var(--terracotta);">ما ${esc(p[1])}ش</div></div>`).join('')}
        </div>
      `;
    }

    function renderEncyclopedia() {
      const q = normalizeDarja(document.getElementById('enc-search').value || '').toLowerCase();
      const unescoOnly = document.getElementById('unesco-only').checked;
      const out = document.getElementById('enc-results');
      const countBar = document.getElementById('enc-count-bar');
      const matchStr = (obj) => !q || normalizeDarja(JSON.stringify(obj)).toLowerCase().includes(q);

      if (currentEncTab === 'verbs') {
        runLiveConjugator();
        const items = (DATA.verbs.verbs || []).filter(matchStr);
        countBar.textContent = `عرض ${items.length} فعل دارجي مصرّف (من أصل ${(DATA.verbs.verbs || []).length})`;
        out.innerHTML = `<div class="verb-grid">${items.map(v => `
          <article class="verb-card">
            <div class="verb-head">
              <div>
                <span class="verb-ar">${esc(v.verb_ar)}</span>
                <span class="mono" style="font-size:12px;color:var(--muted);margin-right:6px;">${esc(v.arabizi)}</span>
              </div>
              <span class="tag tag-ochre">${esc(v.msa_ar)}</span>
            </div>
            <div style="font-size:12px;color:var(--muted);margin-bottom:6px;">🇫🇷 ${esc(v.fr)} • 🇬🇧 ${esc(v.en)} • <span class="mono">${esc(v.category)}</span></div>
            <div class="conj-table">
              <div class="conj-cell"><span>أنا (ماضي)</span><strong>${esc(v.past_ana)}</strong></div>
              <div class="conj-cell"><span>أنا (مضارع)</span><strong>${esc(v.present_ana)}</strong></div>
              <div class="conj-cell"><span>أنتَ</span><strong>${esc(v.present_nta)}</strong></div>
              <div class="conj-cell"><span>حنا</span><strong>${esc(v.present_hna)}</strong></div>
              <div class="conj-cell"><span>الأمر</span><strong>${esc(v.imperative)}</strong></div>
              <div class="conj-cell"><span>النفي ما...ش</span><strong style="color:var(--terracotta);">${esc(v.negation_present)}</strong></div>
            </div>
            <div style="background:var(--paper);border-right:3px solid var(--emerald);padding:6px 9px;border-radius:5px;font-size:12.5px;">«${esc(v.example_darja)}»</div>
            ${v.region_variants ? `<div style="font-size:11.5px;color:var(--muted);margin-top:6px;">📍 ${esc(v.region_variants)}</div>` : ''}
          </article>
        `).join('')}</div>`;
      } else if (currentEncTab === 'traditions') {
        const items = (DATA.culture.traditions || []).filter(t => (!unescoOnly || t.unesco) && matchStr(t));
        countBar.textContent = `عرض ${items.length} عادة وتقليد جزائري`;
        out.innerHTML = `<div class="enc-grid">${items.map(t => `
          <article class="enc-card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
              <strong class="serif" style="font-size:21px;">${esc(t.name)}</strong>
              ${t.unesco ? '<span class="tag tag-ochre">🏛️ UNESCO</span>' : `<span class="tag tag-neutral">${esc(t.category)}</span>`}
            </div>
            <div class="mono" style="font-size:11.5px;color:var(--emerald);">${esc(t.arabizi || '')} • ${esc(t.region || '')}</div>
            <p style="font-size:13.5px;color:var(--ink-soft);">${esc(t.description)}</p>
          </article>
        `).join('')}</div>`;
      } else if (currentEncTab === 'landmarks') {
        const items = (DATA.culture.landmarks || []).filter(matchStr);
        countBar.textContent = `عرض ${items.length} معلماً وموقعاً جزائرياً`;
        out.innerHTML = `<div class="enc-grid">${items.map(l => `
          <article class="enc-card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
              <strong class="serif" style="font-size:20px;">${esc(l.name)}</strong>
              <span class="tag tag-cobalt mono">${String(l.wilaya_code || '').padStart(2, '0')}</span>
            </div>
            <div style="font-size:12px;color:var(--emerald);font-weight:700;">📍 ${esc(l.city)} • ${esc(l.category)}</div>
            <p style="font-size:13.5px;color:var(--ink-soft);">${esc(l.description)}</p>
          </article>
        `).join('')}</div>`;
      } else if (currentEncTab === 'gastronomy') {
        const items = (DATA.culture.gastronomy || []).filter(matchStr);
        countBar.textContent = `عرض ${items.length} طبقاً وحلوى تقليدية`;
        out.innerHTML = `<div class="enc-grid">${items.map(g => `
          <article class="enc-card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
              <strong class="serif" style="font-size:20px;">${esc(g.name)}</strong>
              <span class="tag tag-ochre">${esc(g.origin || g.category)}</span>
            </div>
            ${g.arabizi ? `<div class="mono" style="font-size:11.5px;color:var(--muted);">${esc(g.arabizi)}</div>` : ''}
            <p style="font-size:13.5px;color:var(--ink-soft);">${esc(g.description)}</p>
          </article>
        `).join('')}</div>`;
      } else if (currentEncTab === 'proverbs') {
        const items = (DATA.culture.proverbs || []).filter(matchStr);
        countBar.textContent = `عرض ${items.length} مثلاً شعبياً جزائرياً`;
        out.innerHTML = `<div class="enc-grid">${items.map(p => `
          <article class="enc-card">
            <blockquote class="serif" style="font-size:21px;color:var(--emerald);line-height:1.35;">«${esc(p.text)}»</blockquote>
            ${p.arabizi ? `<div class="mono" style="font-size:11.5px;color:var(--muted);">${esc(p.arabizi)}</div>` : ''}
            <p style="font-size:13.5px;color:var(--ink-soft);">${esc(p.meaning)}</p>
            <div style="font-size:11px;color:var(--muted);">${esc(p.category || '')} • ${esc(p.region || 'GENERAL')}</div>
          </article>
        `).join('')}</div>`;
      } else if (currentEncTab === 'tamazight') {
        const items = (DATA.society.tamazight_terms || []).filter(matchStr);
        countBar.textContent = `عرض ${items.length} مصطلحاً أمازيغياً جزائرياً`;
        out.innerHTML = `<div class="enc-grid">${items.map(t => `
          <article class="enc-card">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <strong class="serif" style="font-size:22px;color:var(--cobalt);">${esc(t.term)}</strong>
              <span class="tag tag-cobalt mono">${esc(t.latin)}</span>
            </div>
            <div style="font-size:13.5px;font-weight:600;">${esc(t.meaning_ar)}</div>
            <div style="font-size:11.5px;color:var(--muted);">${esc(t.variant)} • ${esc(t.category)}</div>
          </article>
        `).join('')}</div>`;
      } else if (currentEncTab === 'franco') {
        const items = (DATA.franco.words || []).filter(matchStr);
        countBar.textContent = `عرض ${items.length} كلمة فرانكو-دارجة`;
        out.innerHTML = `<div class="enc-grid">${items.map(f => `
          <article class="enc-card">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <strong style="font-size:18px;color:var(--emerald);">${esc(f.darja_ar)}</strong>
              <span class="tag tag-neutral mono">${esc(f.fr_origin)}</span>
            </div>
            <div class="mono" style="font-size:11.5px;color:var(--muted);">${esc(f.arabizi)}</div>
            <div style="font-size:13.5px;">${esc(f.meaning_ar)}</div>
            ${f.example ? `<div style="font-size:12px;color:var(--muted);">مثال: «${esc(f.example)}»</div>` : ''}
          </article>
        `).join('')}</div>`;
      } else if (currentEncTab === 'slang') {
        const items = (DATA.slang.expressions || []).filter(matchStr);
        countBar.textContent = `عرض ${items.length} تعبيراً من العامية الجزائرية`;
        out.innerHTML = `<div class="enc-grid">${items.map(s => `
          <article class="enc-card">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <strong style="font-size:18px;">${esc(s.term)}</strong>
              <span class="tag ${s.polarity === 'POSITIVE' ? 'tag-emerald' : (s.polarity === 'NEGATIVE' ? 'tag-terracotta' : 'tag-neutral')}">${esc(s.polarity || 'NEUTRAL')}</span>
            </div>
            <div class="mono" style="font-size:11.5px;color:var(--muted);">${esc(s.arabizi || '')}</div>
            <div style="font-size:13.5px;color:var(--ink-soft);">${esc(s.meaning)}</div>
          </article>
        `).join('')}</div>`;
      } else if (currentEncTab === 'memes') {
        const items = (DATA.memes.memes || []).filter(matchStr);
        countBar.textContent = `عرض ${items.length} ميم وعبارة فيروسية جزائرية`;
        out.innerHTML = `<div class="enc-grid">${items.map(m => `
          <article class="enc-card">
            <strong class="serif" style="font-size:21px;color:var(--terracotta);">«${esc(m.phrase)}»</strong>
            <div style="font-size:12px;color:var(--muted);">الأصل: ${esc(m.origin || '')}</div>
            <div style="font-size:13.5px;">${esc(m.meaning)}</div>
          </article>
        `).join('')}</div>`;
      } else if (currentEncTab === 'law') {
        const items = (DATA.law.entries || []).filter(matchStr);
        countBar.textContent = `عرض ${items.length} مادة ودليلاً قانونياً جزائرياً (عمل، أسرة، مرور، تجارة 18-05، معطيات 18-07، سكن وضرائب)`;
        out.innerHTML = `<div class="grid-2">${items.map(lw => `
          <article class="card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:6px;">
              <span class="tag tag-cobalt">${esc(lw.domain_ar)}</span>
              <span class="mono" style="font-size:10.5px;color:var(--muted);">${esc(lw.legal_reference)}</span>
            </div>
            <h3 class="serif" style="font-size:21px;margin-bottom:6px;">${esc(lw.title_ar)}</h3>
            <div style="background:var(--paper);border-right:3px solid var(--emerald);padding:8px 10px;border-radius:6px;font-size:13px;margin-bottom:8px;">${esc(lw.darja_explanation)}</div>
            <p style="font-size:12.5px;color:var(--ink-soft);margin-bottom:6px;">${esc(lw.summary_ar)}</p>
            <ul style="font-size:12px;color:var(--muted);padding-right:16px;">${(lw.key_points || []).map(pt => `<li>${esc(pt)}</li>`).join('')}</ul>
          </article>
        `).join('')}</div>`;
      } else if (currentEncTab === 'figures') {
        const items = (DATA.encyclopedia.algerian_figures || []).filter(matchStr);
        countBar.textContent = `عرض ${items.length} شخصية وعَلَماً جزائرياً عبر التاريخ والثورة والعلم والأدب والفن والرياضة`;
        out.innerHTML = `<div class="enc-grid">${items.map(f => `
          <article class="enc-card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
              <strong class="serif" style="font-size:21px;color:var(--emerald);">${esc(f.name_ar)}</strong>
              <span class="tag tag-ochre mono">${esc(f.era || '')}</span>
            </div>
            <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;font-size:11.5px;color:var(--muted);">
              <span class="mono">${esc(f.name_fr || '')}</span>
              ${f.wilaya_code ? `<span class="tag tag-cobalt mono">ولاية ${String(f.wilaya_code).padStart(2, '0')}</span>` : ''}
              <span class="tag tag-neutral">${esc(f.domain || '')}</span>
            </div>
            <p style="font-size:13px;color:var(--ink-soft);">${esc(f.summary_ar)}</p>
          </article>
        `).join('')}</div>`;
      } else if (currentEncTab === 'hist_geo') {
        const hist = (DATA.encyclopedia.history_timeline || []).filter(matchStr);
        const geo = (DATA.encyclopedia.geography_economy || []).filter(matchStr);
        countBar.textContent = `عرض ${hist.length} محطة تاريخية + ${geo.length} معلومة جغرافية واقتصادية عن الجزائر`;
        out.innerHTML = `<div class="enc-grid">${hist.map(h => `
          <article class="enc-card">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <span class="tag tag-ochre mono">${esc(h.year)}</span>
              <span class="tag tag-neutral">${esc(h.period)}</span>
            </div>
            <strong class="serif" style="font-size:20px;">${esc(h.title_ar)}</strong>
            <p style="font-size:13px;color:var(--ink-soft);">${esc(h.summary_ar)}</p>
          </article>
        `).join('')}${geo.map(g => `
          <article class="enc-card">
            <span class="tag tag-emerald" style="width:fit-content;">🌍 ${esc(g.topic)}</span>
            <strong class="serif" style="font-size:20px;">${esc(g.title_ar)}</strong>
            <p style="font-size:13px;color:var(--ink-soft);">${esc(g.summary_ar)}</p>
          </article>
        `).join('')}</div>`;
      } else if (currentEncTab === 'regional') {
        const items = (DATA.encyclopedia.regional_equivalents || []).filter(matchStr);
        countBar.textContent = `عرض ${items.length} مفهوماً مقارناً عبر اللهجات الجزائرية الست (العاصمة، الغرب، الشرق، الهضاب، القبائل، الجنوب)`;
        out.innerHTML = `<div class="enc-grid">${items.map(r => `
          <article class="enc-card">
            <strong class="serif" style="font-size:21px;color:var(--emerald);">${esc(r.concept_ar)}</strong>
            <div class="conj-table" style="grid-template-columns:1fr 1fr;">
              <div class="conj-cell"><span>الوسط (العاصمة)</span><strong>${esc(r.center)}</strong></div>
              <div class="conj-cell"><span>الغرب (وهران/تلمسان)</span><strong>${esc(r.west)}</strong></div>
              <div class="conj-cell"><span>الشرق (قسنطينة/عنابة)</span><strong>${esc(r.east)}</strong></div>
              <div class="conj-cell"><span>الهضاب (سطيف/باتنة)</span><strong>${esc(r.highlands)}</strong></div>
              <div class="conj-cell"><span>الأمازيغية/القبائلية</span><strong style="color:var(--cobalt);">${esc(r.kabyle)}</strong></div>
              <div class="conj-cell"><span>الجنوب والصحراء</span><strong style="color:var(--ochre);">${esc(r.south)}</strong></div>
            </div>
          </article>
        `).join('')}</div>`;
      } else if (currentEncTab === 'medical') {
        const items = (DATA.encyclopedia.medical_darja || []).filter(matchStr);
        countBar.textContent = `عرض ${items.length} مصطلحاً طبياً بالدارجة الجزائرية (للتوعية ولا يغني عن استشارة الطبيب)`;
        out.innerHTML = `<div class="enc-grid">${items.map(m => `
          <article class="enc-card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
              <strong class="serif" style="font-size:20px;color:var(--terracotta);">${esc(m.term_darja)}</strong>
              <span class="tag tag-cobalt">${esc(m.specialty)}</span>
            </div>
            <div style="font-size:13.5px;font-weight:700;">${esc(m.medical_ar)} <span class="mono" style="font-size:11.5px;color:var(--muted);">(${esc(m.medical_fr)})</span></div>
            <p style="font-size:12.5px;color:var(--ink-soft);">${esc(m.note)}</p>
          </article>
        `).join('')}</div>`;
      } else if (currentEncTab === 'guides') {
        const items = (DATA.guides.entries || []).filter(matchStr);
        countBar.textContent = `عرض ${items.length} دليلاً عملياً جزائرياً (إدارة، سياحة، دراسة، مالية...)`;
        out.innerHTML = `<div class="enc-grid">${items.map(g => `
          <article class="enc-card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
              <strong class="serif" style="font-size:20px;">${esc(g.title_ar)}</strong>
              <span class="tag tag-emerald">${esc(g.category)}</span>
            </div>
            <p style="font-size:13.5px;color:var(--ink-soft);">${esc(g.content_darja || g.content_ar)}</p>
            ${g.steps && g.steps.length ? `<ul style="font-size:12.5px;color:var(--muted);padding-right:16px;">${g.steps.slice(0, 3).map(st => `<li>${esc(st)}</li>`).join('')}</ul>` : ''}
          </article>
        `).join('')}</div>`;
      }
    }

    // ===================== KNOWLEDGE LAKE & AI TRAINING DATA FACTORY =====================
    const DOMAIN_LABELS_AR = {
      geography_infra: 'الجغرافيا والبنية التحتية والمدن',
      law_legislation: 'القانون والتشريع (JORADP والدستور)',
      education_science: 'التعليم والبحث العلمي (ASJP CERIST)',
      health_medicine: 'الصحة والأدوية الجزائرية',
      tamazight_amazigh: 'الأمازيغية والتيفيناغ (قبائلي/شاوي/تارقي/مزابي)',
      religion_society: 'المجتمع والمساجد والمؤسسات',
      sports_media: 'الرياضة والإعلام والملاعب',
      sports_youth: 'النوادي الرياضية والشباب',
      dialects_darja: 'الدارجة الجزائرية والأفعال والمعاجم',
      economy_finance: 'الاقتصاد والبنوك والمالية',
      culture_heritage: 'الثقافة والتراث والمعالم (69/69 ولاية)',
      ecommerce_logistics: 'التجارة الإلكترونية والتوصيل COD',
      history_biography: 'التاريخ وأعلام الجزائر',
      agriculture_env: 'الفلاحة والبيئة والحظائر الوطنية',
      admin_procedures: 'الإجراءات الإدارية ووثائق المواطن',
      tech_digital: 'التكنولوجيا والاتصالات والرقمنة',
      crafts_daily: 'الحرف والحياة اليومية',
      real_estate_housing: 'السكن والعقار والتهيئة',
      general_conversation: 'المحادثات اليومية والمنتديات',
    };

    function renderLakeDashboard() {
      const lake = DATA.lake || {};
      const kl = lake.knowledge_lake_summary || {};
      const sm = lake.summary || {};
      const rej = lake.quarantine_rejections || {};
      const algos = lake.algorithms || {};

      const kpiEl = document.getElementById('lake-kpi-grid');
      if (kpiEl) {
        const totalDocs = Number(kl.total_docs || 0);
        const totalAi = Number(sm.total_ai_training_rows || 0);
        const estTokM = (Number(sm.total_est_tokens || 0) / 1e6).toFixed(1);
        const dups = Number(sm.minhash_near_dups_caught || 0);
        const pii = Number(sm.pii_spans_redacted || 0);
        kpiEl.innerHTML = `
          <div class="kpi-cell"><div class="kpi-num">${totalDocs.toLocaleString()}</div><div class="kpi-lbl">سجل مهيكل بالبحيرة (${esc(kl.db_size_mb || 0)} MB)</div></div>
          <div class="kpi-cell"><div class="kpi-num">${totalAi.toLocaleString()}</div><div class="kpi-lbl">صف نظيف لتدريب الـ AI</div></div>
          <div class="kpi-cell"><div class="kpi-num">~${estTokM}M</div><div class="kpi-lbl">توكن تدريبي (ZSTD Parquet)</div></div>
          <div class="kpi-cell"><div class="kpi-num">${dups.toLocaleString()}</div><div class="kpi-lbl">مكرر أزيل بـ MinHash LSH</div></div>
          <div class="kpi-cell"><div class="kpi-num">${pii.toLocaleString()}</div><div class="kpi-lbl">معلومة شخصية أُخفيت (18-07)</div></div>
        `;
      }

      const domEl = document.getElementById('lake-domains-bars');
      if (domEl) {
        const entries = Object.entries(kl.by_domain || {}).sort((a, b) => Number(b[1]) - Number(a[1]));
        const maxVal = entries.length ? Math.max(...entries.map(e => Number(e[1]))) : 1;
        domEl.innerHTML = entries.map(([dom, cnt]) => {
          const pct = Math.max(4, Math.round((Number(cnt) / maxVal) * 100));
          const lbl = DOMAIN_LABELS_AR[dom] || dom;
          return `
            <div>
              <div style="display:flex;justify-content:space-between;font-size:12.5px;margin-bottom:3px;">
                <span><strong>${esc(lbl)}</strong> <span class="mono" style="font-size:10.5px;color:var(--muted);">(${esc(dom)})</span></span>
                <strong class="mono" style="color:var(--emerald);">${Number(cnt).toLocaleString()}</strong>
              </div>
              <div style="height:8px;background:var(--sand);border-radius:99px;overflow:hidden;">
                <div style="height:100%;width:${pct}%;background:linear-gradient(90deg,var(--emerald),var(--cobalt));border-radius:99px;"></div>
              </div>
            </div>
          `;
        }).join('') || '<p style="color:var(--muted);">شغّل build_algerian_knowledge_lake.py لعرض الإحصاءات.</p>';
      }

      const pilEl = document.getElementById('lake-pillars-box');
      if (pilEl) {
        const pillars = [
          { icon: '📚', name: 'التدريب المسبق (Pretrain Tier-1 & Tier-2)', rows: Number(sm.pretrain_rows || 0), desc: 'منتديات وتلغرام جزائري، جريدة رسمية JORADP، أوراق علمية ASJP CERIST، ويكيبيديا، وبودكاست.' },
          { icon: '🎯', name: 'ضبط التعليمات والوكلاء (Gold SFT + MCP Tool-Use)', rows: Number(sm.sft_rows || 0), desc: 'إجراءات إدارية، قانون، أدوية جزائرية، أفعال، تراث، وتدريب استدعاء 27 أداة MCP.' },
          { icon: '⚖️', name: 'تفضيل ومحاذاة (Gold DPO)', rows: Number(sm.dpo_rows || 0), desc: 'DziriAlign + أزواج مضادة للهلوسة (69 ولاية، دورو/سنتيم، قانون 18-07، السخرية).' },
          { icon: '🔄', name: 'الترجمة المتوازية (Parallel Corpora)', rows: Number(sm.parallel_rows || 0), desc: 'أرابزي↔عربية، دارجة↔إنجليزية، وأمازيغية تيفيناغ/قبائلية↔عربية/فرنسية.' },
        ];
        const nonDz = Number(rej.moroccan_darija || 0) + Number(rej.mashriqi_dialect || 0);
        const mtSlop = Number(rej.darjacore_algerian_qa_mt_slop_quarantined || 0) + Number(rej.medical_truncated_rejected || 0);
        const contam = Number(rej.benchmark_contaminated || 0);
        pilEl.innerHTML = pillars.map(p => `
          <div style="background:var(--paper);border:1.5px solid var(--line);border-radius:8px;padding:10px 12px;">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
              <strong>${p.icon} ${esc(p.name)}</strong>
              <span class="tag tag-emerald mono">${p.rows.toLocaleString()} صف</span>
            </div>
            <div style="font-size:12px;color:var(--muted);margin-top:4px;">${esc(p.desc)}</div>
          </div>
        `).join('') + `
          <div style="background:var(--terracotta-soft);border:1.5px solid var(--terracotta);border-radius:8px;padding:10px 12px;font-size:12.5px;">
            <strong>🛡️ حجر مكافحة التلوث (Quarantine Guard):</strong> تم عزل <strong>${contam.toLocaleString()}</strong> سجل متسرب للاختبارات، <strong>${nonDz.toLocaleString()}</strong> سجل غير جزائري (مغربي/مشرقي)، وحجر <strong>${mtSlop.toLocaleString()}</strong> سجل ترجمة آلية مكسورة أو مقطوعة لضمان نقاء البيانات بنسبة 100%.
          </div>
        `;
      }

      const algEl = document.getElementById('lake-algos-list');
      if (algEl) {
        const algoTitles = {
          near_dedup: '🔍 إزالة التكرار التقريبي (MinHash LSH)',
          exact_dedup: '🔑 البصمة القطعية (64-bit Blake2b)',
          decontamination: '🧪 فك التلوث المرجعي (13-gram Decontamination)',
          privacy: '🔒 تطهير الخصوصية (قانون 18-07 الجزائري)',
          quality_gate: '✨ بوابة الجودة والأصالة الجزائرية',
          organization: '📦 التنظيم الهرمي والتقسيم (ZSTD Parquet)',
          retrieval_ranking: '⚡ محرك البحث والترتيب الهجين (Weighted RRF)',
        };
        algEl.innerHTML = Object.entries(algos).map(([k, v]) => `
          <div style="background:var(--paper);border-right:3px solid var(--emerald);padding:8px 10px;border-radius:6px;">
            <strong>${esc(algoTitles[k] || k)}</strong>
            <div class="mono" style="font-size:11.5px;color:var(--muted);margin-top:2px;">${esc(v)}</div>
          </div>
        `).join('');
      }
    }

    // ===================== 69-WILAYA ATLAS =====================
    let atlasEra = 'all';

    function setAtlasEra(btn) {
      document.querySelectorAll('#ws-atlas .subtab').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      atlasEra = btn.dataset.era;
      renderAtlas();
    }

    function renderAtlas() {
      const q = normalizeDarja(document.getElementById('atlas-search').value || '').toLowerCase();
      const filtered = DATA.wilayas.filter(w => {
        if (atlasEra === '1984' && w.code > 48) return false;
        if (atlasEra === '2019' && (w.code < 49 || w.code > 58)) return false;
        if (atlasEra === '2025' && w.code < 59) return false;
        if (!q) return true;
        return normalizeDarja(JSON.stringify(w)).toLowerCase().includes(q);
      });
      document.getElementById('atlas-grid').innerHTML = filtered.map(w => `
        <div class="atlas-card">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
            <span class="atlas-code">${w.code_str}</span>
            <span class="mono" style="font-size:11px;color:var(--muted);">☎ ${esc(w.phone_code || '')}</span>
          </div>
          <div class="serif" style="font-size:20px;font-weight:700;">${esc(w.name_ar)}</div>
          <div style="font-size:12px;color:var(--emerald);font-weight:600;margin-bottom:6px;">${esc(w.name_fr)}</div>
          <div style="font-size:11.5px;color:var(--muted);">بلديات: ${esc((w.communes_sample || []).slice(0, 4).join('، '))}</div>
        </div>
      `).join('');
    }

    // ===================== PROCEDURES & GEOALGERIA OPEN SERVICES HUB =====================
    let currentProcMode = 'docs';
    let procFiltersInit = false;

    function initProcFilters() {
      if (procFiltersInit) return;
      procFiltersInit = true;
      const catSel = document.getElementById('proc-cat-filter');
      Object.entries(DATA.procedures.categories || {}).forEach(([k, v]) => {
        const opt = document.createElement('option');
        opt.value = k;
        opt.textContent = v;
        catSel.appendChild(opt);
      });
      const wSel = document.getElementById('proc-wilaya-filter');
      (DATA.wilayas || []).forEach(w => {
        const opt = document.createElement('option');
        opt.value = String(w.code);
        opt.textContent = `${w.code_str} — ${w.name_ar}`;
        wSel.appendChild(opt);
      });
    }

    function switchProcMode(mode, btn) {
      currentProcMode = mode;
      document.querySelectorAll('#proc-mode-tabs .subtab').forEach(b => b.classList.remove('active'));
      if (btn) btn.classList.add('active');
      document.getElementById('proc-cat-filter').style.display = mode === 'docs' ? 'block' : 'none';
      document.getElementById('proc-wilaya-filter').style.display = ['stopdesks', 'uni', 'anem', 'transport'].includes(mode) ? 'block' : 'none';
      renderProceduresHub();
    }

    function toggleDocCheck(procId, idx, total) {
      const box = document.getElementById(`pchk-${procId}`);
      if (!box) return;
      const checked = box.querySelectorAll('input[type="checkbox"]:checked').length;
      const badge = document.getElementById(`pprog-${procId}`);
      if (badge) {
        badge.textContent = checked === total ? `✅ ملفك كامل (${checked}/${total})` : `تم تجهيز ${checked} / ${total}`;
        badge.className = checked === total ? 'tag tag-emerald' : 'tag tag-ochre';
      }
    }

    function renderProceduresHub() {
      initProcFilters();
      const q = normalizeDarja(document.getElementById('proc-search').value || '').toLowerCase();
      const qAr = normalizeDarja(arabiziToArabic(document.getElementById('proc-search').value || '')).toLowerCase();
      const cat = document.getElementById('proc-cat-filter').value;
      const wVal = document.getElementById('proc-wilaya-filter').value;
      const wCode = wVal ? Number(wVal) : null;
      const out = document.getElementById('proc-results');
      const bar = document.getElementById('proc-count-bar');
      const hit = (obj) => {
        if (!q) return true;
        const s = normalizeDarja(JSON.stringify(obj)).toLowerCase();
        return s.includes(q) || (qAr && s.includes(qAr));
      };

      if (currentProcMode === 'docs') {
        const items = (DATA.procedures.procedures || []).filter(p => (!cat || p.category === cat) && hit(p));
        bar.textContent = `عرض ${items.length} إجراءً وملف وثائق من أصل ${(DATA.procedures.procedures || []).length} — ضع علامة ✓ على الوثائق التي جهّزتها`;
        out.innerHTML = `<div class="grid-2">${items.map(p => {
          const docs = p.documents_required || [];
          return `
            <article class="card" id="pchk-${esc(p.id)}">
              <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;margin-bottom:6px;">
                <div>
                  <span class="tag tag-cobalt" style="margin-bottom:4px;">${esc(p.category_ar)}</span>
                  <h3 class="serif" style="font-size:21px;line-height:1.3;">${esc(p.title_ar)}</h3>
                  <div class="mono" style="font-size:11px;color:var(--muted);">${esc(p.title_fr)}</div>
                </div>
                <span class="tag tag-ochre" id="pprog-${esc(p.id)}">0 / ${docs.length}</span>
              </div>
              <div style="background:var(--paper);border-right:3px solid var(--emerald);padding:8px 10px;border-radius:6px;font-size:13px;margin:8px 0;">
                ${esc(p.darja_guide)}
              </div>
              <div style="font-size:12px;color:var(--ink-soft);display:grid;gap:3px;margin-bottom:10px;">
                <div><strong>📍 مكان الإيداع:</strong> ${esc(p.where_to_apply)}</div>
                <div><strong>💰 الرسوم/الطوابع:</strong> ${esc(p.fees_dzd)}</div>
                <div><strong>⏱️ المدة التقديرية:</strong> ${esc(p.estimated_time)}</div>
              </div>
              <strong style="font-size:12.5px;display:block;margin-bottom:6px;">📄 الوثائق المطلوبة (قائمة تحقق تفاعلية):</strong>
              <div style="display:grid;gap:5px;margin-bottom:10px;">
                ${docs.map((d, i) => `
                  <label style="display:flex;align-items:flex-start;gap:7px;font-size:12.5px;cursor:pointer;background:var(--paper);padding:5px 8px;border-radius:6px;border:1px solid var(--line);">
                    <input type="checkbox" style="width:15px;height:15px;margin-top:3px;accent-color:var(--emerald);" onchange="toggleDocCheck('${esc(p.id)}', ${i}, ${docs.length})" />
                    <span>${esc(d)}</span>
                  </label>
                `).join('')}
              </div>
              ${p.pro_tips && p.pro_tips.length ? `<div style="font-size:11.5px;color:var(--ochre);margin-bottom:8px;">💡 ${esc(p.pro_tips[0])}</div>` : ''}
              ${p.online_portal ? `<a class="btn btn-primary btn-sm" href="${esc(p.online_portal)}" target="_blank" rel="noopener">🌐 فتح البوابة الرسمية ↗</a>` : ''}
            </article>
          `;
        }).join('')}</div>`;
      } else if (currentProcMode === 'stopdesks') {
        const items = (DATA.services.delivery_stopdesks || []).filter(d => (!wCode || d.wilaya_code === wCode) && hit(d));
        bar.textContent = `عرض ${Math.min(items.length, 90)} من أصل ${items.length} مكتب توصيل COD حقيقي (المصدر: @geoalgeria/livraison — MIT)`;
        out.innerHTML = `<div class="enc-grid">${items.slice(0, 90).map(d => `
          <div class="enc-card">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <strong style="font-size:15px;">${esc(d.name)}</strong>
              <span class="tag tag-emerald mono">${esc(String(d.carrier || '').toUpperCase())}</span>
            </div>
            <div style="font-size:12px;color:var(--cobalt);font-weight:700;">📍 ولاية ${String(d.wilaya_code || '').padStart(2, '0')} ${d.commune ? '— ' + esc(d.commune) : ''}</div>
            ${d.address ? `<div style="font-size:12px;color:var(--muted);">${esc(d.address)}</div>` : ''}
          </div>
        `).join('')}</div>`;
      } else if (currentProcMode === 'ussd') {
        const items = (DATA.services.emergency_and_ussd || []).filter(hit);
        bar.textContent = `عرض ${items.length} رقم طوارئ، خدمة عمومية، وكود USSD للمتعاملين في الجزائر`;
        out.innerHTML = `<div class="enc-grid">${items.map(u => `
          <div class="enc-card">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <span class="atlas-code" style="font-size:16px;background:${u.category === 'emergency' ? 'var(--terracotta)' : 'var(--ink)'};">${esc(u.code)}</span>
              <span class="tag tag-neutral">${esc(u.provider)}</span>
            </div>
            <strong style="font-size:15px;">${esc(u.name_ar)}</strong>
            <div style="font-size:12px;color:var(--muted);">${esc(u.notes)} • <strong>${esc(u.cost)}</strong></div>
          </div>
        `).join('')}</div>`;
      } else if (currentProcMode === 'portals') {
        const items = (DATA.services.official_portals || []).filter(hit);
        bar.textContent = `عرض ${items.length} بوابة رسمية وخدمة رقمية جزائرية (.gov.dz / .dz)`;
        out.innerHTML = `<div class="enc-grid">${items.map(p => `
          <div class="enc-card">
            <span class="tag tag-cobalt" style="width:fit-content;">${esc(p.ministry)}</span>
            <strong style="font-size:15px;">${esc(p.name_ar)}</strong>
            <a href="${esc(p.url)}" target="_blank" rel="noopener" class="mono" style="font-size:12px;color:var(--emerald);word-break:break-all;">${esc(p.url)} ↗</a>
          </div>
        `).join('')}</div>`;
      } else if (currentProcMode === 'banks') {
        const items = (DATA.services.banks || []).filter(hit);
        bar.textContent = `عرض ${items.length} بنكاً ومؤسسة مالية معتمدة في الجزائر (المصدر: @geoalgeria/banques — MIT)`;
        out.innerHTML = `<div class="enc-grid">${items.map(b => `
          <div class="enc-card">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <strong style="font-size:15px;">${esc(b.name)}</strong>
              ${b.code ? `<span class="tag tag-ochre mono">Code ${esc(b.code)}</span>` : ''}
            </div>
            <div style="font-size:12px;color:var(--muted);">${esc(b.type || 'bank')}</div>
            ${b.website ? `<a href="${esc(b.website)}" target="_blank" rel="noopener" class="mono" style="font-size:11.5px;color:var(--emerald);word-break:break-all;">${esc(b.website)} ↗</a>` : ''}
          </div>
        `).join('')}</div>`;
      } else if (currentProcMode === 'uni') {
        const items = (DATA.services.higher_education || []).filter(u => (!wCode || u.wilaya_code === wCode) && hit(u));
        bar.textContent = `عرض ${items.length} جامعة ومدرسة عليا ومركزاً جامعياً (المصدر: @geoalgeria/enseignement-superieur — MIT)`;
        out.innerHTML = `<div class="enc-grid">${items.map(u => `
          <div class="enc-card">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <strong style="font-size:14.5px;">${esc(u.name_ar || u.name)}</strong>
              <span class="tag tag-cobalt mono">${String(u.wilaya_code || '').padStart(2, '0')}</span>
            </div>
            <div style="font-size:12px;color:var(--muted);">${esc(u.name)}</div>
            ${u.website ? `<a href="${esc(u.website)}" target="_blank" rel="noopener" class="mono" style="font-size:11.5px;color:var(--emerald);">${esc(u.website)} ↗</a>` : ''}
          </div>
        `).join('')}</div>`;
      } else if (currentProcMode === 'anem') {
        const items = (DATA.services.anem_agencies || []).filter(a => (!wCode || a.wilaya_code === wCode) && hit(a));
        bar.textContent = `عرض ${Math.min(items.length, 90)} من أصل ${items.length} وكالة تشغيل ANEM/ALEM (المصدر: @geoalgeria/emploi — MIT)`;
        out.innerHTML = `<div class="enc-grid">${items.slice(0, 90).map(a => `
          <div class="enc-card">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <strong style="font-size:14.5px;">${esc(a.name)}</strong>
              <span class="tag tag-emerald mono">${esc(a.type)} • ${String(a.wilaya_code || '').padStart(2, '0')}</span>
            </div>
            ${a.address ? `<div style="font-size:12px;color:var(--muted);">${esc(a.address)}</div>` : ''}
          </div>
        `).join('')}</div>`;
      } else if (currentProcMode === 'transport') {
        const airs = (DATA.services.airports || []).filter(a => (!wCode || a.wilaya_code === wCode) && hit(a));
        const buses = (DATA.services.bus_stations || []).filter(b => (!wCode || b.wilaya_code === wCode) && hit(b));
        bar.textContent = `عرض ${airs.length} مطاراً جزائرياً + ${buses.length} محطة برية SOGRAL (المصدر: @geoalgeria — MIT)`;
        out.innerHTML = `<div class="enc-grid">${airs.map(a => `
          <div class="enc-card">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <strong style="font-size:14.5px;">✈️ ${esc(a.name)}</strong>
              <span class="tag tag-cobalt mono">${esc(a.iata || a.icao || 'DZ')}</span>
            </div>
            <div style="font-size:12px;color:var(--muted);">ولاية ${String(a.wilaya_code || '').padStart(2, '0')} • ICAO: ${esc(a.icao || '—')}</div>
          </div>
        `).join('')}${buses.map(b => `
          <div class="enc-card">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <strong style="font-size:14.5px;">🚌 محطة ${esc(b.name)}</strong>
              <span class="tag tag-ochre mono">${String(b.wilaya_code || '').padStart(2, '0')}</span>
            </div>
            <div style="font-size:12px;color:var(--muted);">${esc(b.commune || '')}</div>
          </div>
        `).join('')}</div>`;
      } else if (currentProcMode === 'oss') {
        const items = (DATA.services.open_source_projects || []).filter(hit);
        bar.textContent = `منظومة المشاريع الجزائرية المفتوحة المصدر المدمجة والمدعومة في darja-nlp-kit (${items.length} مشروعاً)`;
        out.innerHTML = `<div class="enc-grid">${items.map(o => `
          <div class="enc-card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
              <strong style="font-size:16px;">${esc(o.name)}</strong>
              <span class="tag ${o.integrated_in_kit ? 'tag-emerald' : 'tag-neutral'}">${o.integrated_in_kit ? '✓ مدمج' : esc(o.license)}</span>
            </div>
            <div class="mono" style="font-size:11.5px;color:var(--ochre);">${esc(o.license)} • ${esc(o.records)}</div>
            <p style="font-size:13px;color:var(--ink-soft);">${esc(o.description_ar)}</p>
            <a href="${esc(o.repo)}" target="_blank" rel="noopener" class="mono" style="font-size:11.5px;color:var(--cobalt);">${esc(o.repo)} ↗</a>
          </div>
        `).join('')}</div>`;
      }
    }

    // ===================== OFFLINE SOVEREIGN ALGERIAN ASSISTANT =====================
    function toggleOfflineChat() {
      document.getElementById('offline-chat-drawer').classList.toggle('open');
    }

    function askOfflineChat(preset) {
      const inp = document.getElementById('offline-chat-input');
      const q = (preset || inp.value || '').trim();
      if (!q) return;
      if (!preset) inp.value = '';
      const box = document.getElementById('offline-chat-msgs');
      box.innerHTML += `<div class="msg-user">${esc(q)}</div>`;

      const nq = normalizeDarja(q).toLowerCase();
      const nqAr = normalizeDarja(arabiziToArabic(q)).toLowerCase();
      const toks = (nq + ' ' + nqAr).split(/[^\w\u0600-\u06FF]+/).filter(t => t.length >= 2);
      const ents = extractEntitiesClient(q);
      const hits = [];

      // 1) Procedures
      for (const p of (DATA.procedures.procedures || [])) {
        let sc = 0;
        for (const k of (p.keywords || [])) { const nk = normalizeDarja(k).toLowerCase(); if (nq.includes(nk) || nqAr.includes(nk)) sc += 12; }
        for (const t of toks) { if (normalizeDarja(p.title_ar + ' ' + p.darja_guide).toLowerCase().includes(t)) sc += 3; }
        if (sc >= 6) hits.push({ sc: sc + 2, html: `<strong>📋 ${esc(p.title_ar)}</strong><br/>${esc(p.darja_guide)}<br/><small style="color:var(--emerald);"><strong>الوثائق:</strong> ${esc((p.documents_required || []).slice(0, 4).join(' • '))}</small>${p.online_portal ? `<br/><a href="${esc(p.online_portal)}" target="_blank" rel="noopener" style="color:var(--cobalt);font-size:11.5px;">🌐 ${esc(p.online_portal)} ↗</a>` : ''}` });
      }
      // 2) Law
      for (const lw of (DATA.law.entries || [])) {
        let sc = 0;
        for (const k of (lw.keywords || [])) { const nk = normalizeDarja(k).toLowerCase(); if (nq.includes(nk)) sc += 12; }
        for (const t of toks) { if (normalizeDarja(lw.title_ar + ' ' + lw.darja_explanation).toLowerCase().includes(t)) sc += 3; }
        if (sc >= 6) hits.push({ sc, html: `<strong>⚖️ ${esc(lw.title_ar)}</strong> <small>(${esc(lw.legal_reference)})</small><br/>${esc(lw.darja_explanation)}` });
      }
      // 3) USSD & Emergency
      for (const u of (DATA.services.emergency_and_ussd || [])) {
        const b = normalizeDarja(u.code + ' ' + u.name_ar + ' ' + u.provider + ' ' + u.notes).toLowerCase();
        if (toks.some(t => t.length >= 3 && b.includes(t)) || nq.includes(u.code.toLowerCase())) {
          hits.push({ sc: 14, html: `<strong>🚨 ${esc(u.code)} — ${esc(u.name_ar)}</strong><br/>${esc(u.provider)}: ${esc(u.notes)} (${esc(u.cost)})` });
        }
      }
      // 4) Stop-desks if wilaya + delivery mentioned
      if (ents.wilayas.length && /(توصيل|ستوب|ديسك|مكتب|ياليدين|stop|desk|livraison)/.test(nq)) {
        const w = ents.wilayas[0];
        const desks = (DATA.services.delivery_stopdesks || []).filter(d => d.wilaya_code === w.code).slice(0, 5);
        if (desks.length) {
          hits.push({ sc: 25, html: `<strong>🚚 مكاتب التوصيل COD في ${esc(w.name_ar)} (${w.code_str}):</strong><br/>${desks.map(d => `• <strong>${esc(d.name)}</strong> (${esc(d.carrier)})${d.commune ? ' — ' + esc(d.commune) : ''}`).join('<br/>')}` });
        }
      }
      // 5) Encyclopedia (History/Geo/Regional/Medical)
      for (const m of (DATA.encyclopedia.medical_darja || [])) {
        if (toks.some(t => normalizeDarja(m.term_darja + ' ' + m.medical_ar).toLowerCase().includes(t))) {
          hits.push({ sc: 9, html: `<strong>🏥 ${esc(m.term_darja)}</strong> → ${esc(m.medical_ar)} (${esc(m.medical_fr)})<br/>التخصص: ${esc(m.specialty)}. ${esc(m.note)}` });
        }
      }
      for (const h of (DATA.encyclopedia.history_timeline || [])) {
        if (toks.filter(t => normalizeDarja(h.title_ar + ' ' + h.summary_ar).toLowerCase().includes(t)).length >= 2) {
          hits.push({ sc: 8, html: `<strong>🏛️ ${esc(h.title_ar)} (${esc(h.year)})</strong><br/>${esc(h.summary_ar)}` });
        }
      }
      for (const f of (DATA.encyclopedia.algerian_figures || [])) {
        const fb = normalizeDarja(f.name_ar + ' ' + (f.name_fr || '') + ' ' + f.summary_ar).toLowerCase();
        if (toks.some(t => t.length >= 3 && normalizeDarja(f.name_ar + ' ' + (f.name_fr || '')).toLowerCase().includes(t)) || toks.filter(t => fb.includes(t)).length >= 2) {
          hits.push({ sc: 11, html: `<strong>🌟 ${esc(f.name_ar)} (${esc(f.era || '')})</strong><br/>${esc(f.summary_ar)}` });
        }
      }

      hits.sort((a, b) => b.sc - a.sc);
      let reply = '';
      if (hits.length) {
        reply = hits.slice(0, 2).map(x => x.html).join('<hr style="border:none;border-top:1px dashed var(--line);margin:7px 0;"/>');
      } else if (ents.wilayas.length) {
        const w = ents.wilayas[0];
        const desks = (DATA.services.delivery_stopdesks || []).filter(d => d.wilaya_code === w.code).length;
        const unis = (DATA.services.higher_education || []).filter(u => u.wilaya_code === w.code).length;
        reply = `<strong>🗺️ بطاقة ولاية ${esc(w.name_ar)} (${w.code_str} — ${esc(w.name_fr)})</strong><br/>• مكاتب التوصيل COD المسجلة: <strong>${desks}</strong><br/>• مؤسسات التعليم العالي: <strong>${unis}</strong><br/>• بلديات بارزة: ${esc((w.communes_sample || []).slice(0, 5).join('، '))}`;
      } else {
        reply = 'جرب تسقسيني على: وثيقة إدارية (مثل «باسبور قاصر» أو «بطاقة رمادية»)، قانون (مثل «العطلة السنوية» أو «18-05»)، ولاية ومكاتب التوصيل (مثل «ستوب ديسك وهران»)، أو كود (مثل «كود موبيليس»)!';
      }
      box.innerHTML += `<div class="msg-bot">${reply}</div>`;
      box.scrollTop = box.scrollHeight;
    }

    // ===================== BOOTSTRAP =====================
    async function probeCrowdBackend() {
      crowdApiBase = resolveCrowdApiBase();
      const targetUrl = crowdApiBase ? `${crowdApiBase}/api/crowd/stats` : '/api/crowd/stats';
      try {
        const res = await fetch(targetUrl);
        if (res.ok) {
          crowdLiveStats = await res.json();
          crowdServerLive = true;
          const b = document.getElementById('cr-mode-badge');
          if (b) {
            b.className = 'tag tag-emerald';
            b.textContent = crowdApiBase
              ? `🟢 متصل بمحرك D1 الحي (${Number(crowdLiveStats.total_contributions || 0)} مساهمة)`
              : `🟢 متصل بخادم /api/crowd الحي`;
          }
          renderCrowdLeaderboard();
        }
      } catch (e) {}
    }

    runFullNlpAnalysis();
    probeCrowdBackend();
  </script>
</body>
</html>
"""

    replacements = {
        '__COUNT_WILAYAS__': str(stats_counts['wilayas']),
        '__COUNT_VERBS__': str(stats_counts['verbs']),
        '__COUNT_TRADITIONS__': str(stats_counts['traditions']),
        '__COUNT_LANDMARKS__': str(stats_counts['landmarks']),
        '__COUNT_GASTRONOMY__': str(stats_counts['gastronomy']),
        '__COUNT_PROVERBS__': str(stats_counts['proverbs']),
        '__COUNT_TAMAZIGHT__': str(stats_counts['tamazight']),
        '__COUNT_FRANCO__': str(stats_counts['franco']),
        '__COUNT_SLANG__': str(stats_counts['slang']),
        '__COUNT_MEMES__': str(stats_counts['memes']),
        '__COUNT_GUIDES__': str(stats_counts['guides']),
        '__COUNT_PROCS__': str(stats_counts['procedures']),
        '__COUNT_LAW__': str(stats_counts['law']),
        '__COUNT_HIST_GEO__': str(stats_counts['hist_geo']),
        '__COUNT_FIGURES__': str(stats_counts['figures']),
        '__COUNT_REGIONAL__': str(stats_counts['regional']),
        '__COUNT_MEDICAL__': str(stats_counts['medical']),
        '__COUNT_STOPDESKS__': str(stats_counts['stopdesks']),
        '__COUNT_ANEM__': str(stats_counts['anem']),
        '__COUNT_UNI_GEO__': str(stats_counts['uni_geo']),
        '__COUNT_BANKS__': str(stats_counts['banks']),
        '__COUNT_USSD__': str(stats_counts['ussd']),
        '__COUNT_PORTALS__': str(stats_counts['portals']),
        '__COUNT_OSS__': str(stats_counts['oss']),
        '__COUNT_LAKE_DOCS__': f"{stats_counts['lake_docs']:,}",
        '__COUNT_LAKE_DOCS_SHORT__': f"{stats_counts['lake_docs'] // 1000}K+" if stats_counts['lake_docs'] >= 1000 else str(stats_counts['lake_docs']),
        '__COUNT_AI_ROWS_SHORT__': f"{stats_counts['ai_rows'] / 1_000_000:.2f}M" if stats_counts['ai_rows'] >= 1_000_000 else f"{stats_counts['ai_rows']:,}",
        '__COUNT_AI_TOKENS_M__': str(stats_counts['ai_tokens_m']),
        '__STOPWORDS_JSON__': _compact_json(stopwords_data),
        '__LEXICON_JSON__': _compact_json(lexicon_data),
        '__ARABIZI_JSON__': _compact_json(arabizi_rules),
        '__WILAYAS_JSON__': _compact_json(wilayas_data),
        '__DIALECTS_JSON__': _compact_json(dialects_data),
        '__CULTURE_JSON__': _compact_json(culture_data),
        '__VERBS_JSON__': _compact_json(darja_verbs_data),
        '__SLANG_JSON__': _compact_json(slang_data),
        '__PROFANITY_JSON__': _compact_json(profanity_data),
        '__MEMES_JSON__': _compact_json(memes_data),
        '__FRANCO_JSON__': _compact_json(franco_data),
        '__SOCIETY_JSON__': _compact_json(society_data),
        '__GUIDES_JSON__': _compact_json(knowledge_kb_data),
        '__PROCEDURES_JSON__': _compact_json(procedures_data),
        '__SERVICES_JSON__': _compact_json(services_data),
        '__LAW_JSON__': _compact_json(law_data),
        '__ENCYCLOPEDIA_JSON__': _compact_json(encyclopedia_data),
        '__LAKE_JSON__': _compact_json(lake_catalog_data),
    }

    html = template
    for key, val in replacements.items():
        html = html.replace(key, val)

    out_path = docs_dir / 'index.html'
    out_path.write_text(html, encoding='utf-8')
    size_kb = out_path.stat().st_size / 1024
    print(f"Built {out_path} ({size_kb:.1f} KB) | stats={stats_counts}")


if __name__ == '__main__':
    main()
