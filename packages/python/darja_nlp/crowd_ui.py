"""Self-contained, zero-dependency Gamified RTL Arcade & Contribution Studio UI for DzCrowd (/crowd)."""
from __future__ import annotations

CROWD_HTML = r"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>تحدي دزاير | العب وساهم في بناء الذكاء الاصطناعي الجزائري</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Amiri:wght@700&family=IBM+Plex+Mono:wght@500;700&family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    :root {
      --paper: #F5F1E8;
      --surface: #FFFDF8;
      --sand: #ECE5D6;
      --ink: #141920;
      --muted: #525B66;
      --line: #D5CBB8;
      --emerald: #0A6847;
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
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: 'IBM Plex Sans Arabic', system-ui, -apple-system, 'Segoe UI', Tahoma, Arial, sans-serif;
      background-color: var(--paper);
      background-image:
        linear-gradient(to right, rgba(20,25,32,0.03) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(20,25,32,0.03) 1px, transparent 1px);
      background-size: 32px 32px;
      color: var(--ink);
      line-height: 1.6;
      min-height: 100vh;
    }
    .mono { font-family: 'IBM Plex Mono', ui-monospace, monospace; direction: ltr; unicode-bidi: isolate; }
    .serif { font-family: 'Amiri', Georgia, serif; }

    /* Editorial Masthead */
    .masthead {
      background: var(--surface);
      border-bottom: 2px solid var(--ink);
      padding: 12px 16px;
      position: sticky;
      top: 0;
      z-index: 40;
    }
    .masthead-inner {
      max-width: 820px;
      margin: 0 auto;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 10px;
    }
    .brand-mark {
      width: 34px;
      height: 34px;
      background: var(--emerald);
      color: #FFFDF8;
      border: 1.5px solid var(--ink);
      box-shadow: 2px 2px 0 var(--ink);
      border-radius: 6px;
      display: grid;
      place-items: center;
      font-weight: 700;
      font-size: 14px;
    }
    .brand-title {
      font-family: 'Amiri', Georgia, serif;
      font-size: 21px;
      font-weight: 700;
      line-height: 1.1;
    }
    .brand-sub {
      font-size: 11.5px;
      color: var(--muted);
    }
    .hud-actions {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }
    .pill-chip {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 4px 10px;
      border-radius: 999px;
      border: 1.5px solid var(--ink);
      font-size: 12px;
      font-weight: 700;
      background: var(--surface);
    }
    .pill-rank { background: var(--emerald-soft); color: var(--emerald); }
    .pill-streak { background: var(--ochre-soft); color: var(--ochre); }
    .pill-wilaya {
      cursor: pointer;
      background: var(--sand);
      color: var(--ink);
      transition: transform 0.1s;
    }
    .pill-wilaya:hover { transform: translate(-1px, -1px); box-shadow: var(--shadow-sm); }

    .wrap { max-width: 820px; margin: 0 auto; padding: 18px 14px 64px; }

    /* Passport Strip */
    .passport {
      background: var(--surface);
      border: 1.5px solid var(--ink);
      box-shadow: var(--shadow-hard);
      border-radius: var(--radius);
      padding: 14px 16px;
      margin-bottom: 16px;
    }
    .xp-row {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      font-size: 12.5px;
      margin-bottom: 6px;
      gap: 8px;
      flex-wrap: wrap;
    }
    .xp-track {
      height: 10px;
      background: var(--sand);
      border: 1.5px solid var(--ink);
      border-radius: 999px;
      overflow: hidden;
    }
    .xp-fill {
      height: 100%;
      width: 0%;
      background: repeating-linear-gradient(
        -45deg,
        var(--emerald),
        var(--emerald) 10px,
        #0D7E57 10px,
        #0D7E57 20px
      );
      transition: width 0.35s ease;
    }
    .stats-strip {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 8px;
      margin-top: 12px;
    }
    .stat-cell {
      background: var(--paper);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 7px 6px;
      text-align: center;
    }
    .stat-num {
      font-family: 'IBM Plex Mono', monospace;
      font-size: 16px;
      font-weight: 700;
      color: var(--ink);
    }
    .stat-lbl {
      font-size: 11px;
      color: var(--muted);
    }

    /* Navigation Tabs */
    .tabs {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 8px;
      margin-bottom: 16px;
    }
    .tab-btn {
      background: var(--surface);
      border: 1.5px solid var(--ink);
      border-radius: 8px;
      padding: 10px 8px;
      font-family: inherit;
      font-size: 13px;
      font-weight: 700;
      color: var(--ink);
      cursor: pointer;
      transition: transform 0.1s, box-shadow 0.1s, background 0.15s;
    }
    .tab-btn:hover { background: var(--sand); }
    .tab-btn.active {
      background: var(--ink);
      color: var(--surface);
      box-shadow: var(--shadow-sm);
    }

    .panel { display: none; }
    .panel.active { display: block; }

    /* Stage Card */
    .stage-card {
      background: var(--surface);
      border: 2px solid var(--ink);
      box-shadow: var(--shadow-hard);
      border-radius: 12px;
      padding: 20px;
      position: relative;
    }
    .stage-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 14px;
      padding-bottom: 10px;
      border-bottom: 1px dashed var(--line);
      gap: 8px;
      flex-wrap: wrap;
    }
    .round-dots { display: flex; gap: 6px; align-items: center; }
    .dot {
      width: 24px;
      height: 7px;
      border-radius: 99px;
      background: var(--sand);
      border: 1px solid var(--ink);
    }
    .dot.done { background: var(--emerald); }
    .dot.now { background: var(--ochre); width: 34px; }

    .q-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 12px;
      flex-wrap: wrap;
    }
    .q-badge {
      background: var(--cobalt-soft);
      color: var(--cobalt);
      border: 1.5px solid var(--cobalt);
      padding: 3px 10px;
      border-radius: 6px;
      font-size: 12px;
      font-weight: 700;
    }
    .xp-tag {
      background: var(--ochre-soft);
      color: var(--ochre);
      border: 1.5px solid var(--ochre);
      padding: 3px 10px;
      border-radius: 6px;
      font-size: 12px;
      font-weight: 700;
      font-family: 'IBM Plex Mono', monospace;
    }
    .q-prompt {
      font-family: 'Amiri', Georgia, serif;
      font-size: 24px;
      font-weight: 700;
      line-height: 1.45;
      margin-bottom: 14px;
      color: var(--ink);
    }
    .q-sub {
      background: var(--paper);
      border-right: 4px solid var(--emerald);
      padding: 10px 14px;
      border-radius: 6px;
      margin-bottom: 14px;
      font-size: 14px;
      color: var(--ink);
    }

    /* Battle Arena */
    .battle-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
      margin-bottom: 12px;
    }
    .battle-opt {
      text-align: right;
      background: var(--paper);
      border: 1.5px solid var(--ink);
      border-radius: 10px;
      padding: 14px;
      font-family: inherit;
      font-size: 14.5px;
      line-height: 1.6;
      color: var(--ink);
      cursor: pointer;
      transition: transform 0.1s, box-shadow 0.1s, background 0.15s;
    }
    .battle-opt:hover {
      background: var(--emerald-soft);
      transform: translate(-2px, -2px);
      box-shadow: var(--shadow-hard);
    }
    .battle-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 6px;
    }
    .battle-label {
      font-size: 11.5px;
      font-weight: 700;
      color: var(--emerald);
      text-transform: uppercase;
    }
    .kbd {
      font-family: 'IBM Plex Mono', monospace;
      font-size: 11px;
      background: var(--surface);
      border: 1px solid var(--ink);
      border-radius: 4px;
      padding: 1px 6px;
      color: var(--muted);
    }

    /* Inputs & Buttons */
    input[type="text"], textarea, select {
      width: 100%;
      background: var(--paper);
      border: 1.5px solid var(--ink);
      border-radius: 8px;
      padding: 11px 13px;
      font-family: inherit;
      font-size: 14.5px;
      color: var(--ink);
      margin-bottom: 10px;
      outline: none;
    }
    input[type="text"]:focus, textarea:focus, select:focus {
      background: var(--surface);
      box-shadow: 0 0 0 3px rgba(10, 104, 71, 0.18);
    }
    textarea { min-height: 82px; resize: vertical; }

    .act-row { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 8px; }
    .btn {
      font-family: inherit;
      font-size: 14px;
      font-weight: 700;
      padding: 10px 16px;
      border-radius: 8px;
      border: 1.5px solid var(--ink);
      cursor: pointer;
      transition: transform 0.08s, box-shadow 0.08s;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
    }
    .btn:hover { transform: translate(-1px, -1px); box-shadow: var(--shadow-sm); }
    .btn:active { transform: translate(1px, 1px); box-shadow: none; }
    .btn-go { background: var(--emerald); color: #FFFDF8; flex: 1; }
    .btn-yes { background: var(--emerald-soft); color: var(--emerald); flex: 1; }
    .btn-no { background: var(--terracotta-soft); color: var(--terracotta); flex: 1; }
    .btn-skip { background: var(--sand); color: var(--ink); }

    .kbd-hint {
      margin-top: 12px;
      font-size: 11.5px;
      color: var(--muted);
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
    }

    /* Category Picker Grid (8 Categories) */
    .cat-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
      gap: 8px;
      margin-bottom: 14px;
    }
    .cat-chip {
      text-align: right;
      background: var(--paper);
      border: 1.5px solid var(--line);
      border-radius: 8px;
      padding: 8px 10px;
      font-family: inherit;
      font-size: 12.5px;
      font-weight: 600;
      color: var(--ink);
      cursor: pointer;
    }
    .cat-chip.selected {
      background: var(--emerald-soft);
      border-color: var(--ink);
      box-shadow: var(--shadow-sm);
      color: var(--emerald);
      font-weight: 700;
    }
    .prompt-guide {
      background: var(--ochre-soft);
      border: 1px solid var(--ochre);
      border-radius: 8px;
      padding: 9px 12px;
      font-size: 13px;
      margin-bottom: 12px;
    }
    .safety-note {
      font-size: 12px;
      color: var(--muted);
      background: var(--paper);
      border: 1px dashed var(--line);
      border-radius: 8px;
      padding: 8px 10px;
      margin-bottom: 10px;
    }

    /* 69-Wilaya Conquest Map Grid */
    .wilaya-map {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(64px, 1fr));
      gap: 6px;
      margin: 12px 0 18px;
    }
    .w-tile {
      background: var(--paper);
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 5px 4px;
      text-align: center;
      font-size: 10.5px;
      cursor: pointer;
      transition: transform 0.1s;
    }
    .w-tile:hover { border-color: var(--ink); transform: translateY(-1px); }
    .w-tile.covered {
      background: var(--emerald-soft);
      border-color: var(--emerald);
      color: var(--emerald);
      font-weight: 700;
    }
    .w-tile.mine {
      background: var(--ink);
      color: var(--surface);
      border-color: var(--ink);
    }
    .w-tile .w-code { font-family: 'IBM Plex Mono', monospace; font-weight: 700; display: block; font-size: 11px; }

    .lb-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 9px 12px;
      border-bottom: 1px solid var(--line);
      font-size: 13.5px;
    }
    .lb-row:last-child { border-bottom: none; }

    .export-row {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      margin-top: 16px;
      padding-top: 14px;
      border-top: 1px dashed var(--line);
    }
    .export-link {
      text-decoration: none;
      background: var(--paper);
      color: var(--ink);
      border: 1.5px solid var(--ink);
      border-radius: 8px;
      padding: 7px 12px;
      font-size: 12px;
      font-weight: 700;
    }
    .export-link:hover { background: var(--sand); box-shadow: var(--shadow-sm); }

    /* Badges Grid */
    .badges-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(175px, 1fr));
      gap: 10px;
    }
    .badge-card {
      background: var(--paper);
      border: 1.5px solid var(--line);
      border-radius: 10px;
      padding: 12px;
      opacity: 0.55;
    }
    .badge-card.unlocked {
      opacity: 1;
      background: var(--surface);
      border-color: var(--ink);
      box-shadow: var(--shadow-sm);
    }
    .badge-icon { font-size: 24px; margin-bottom: 4px; }
    .badge-title { font-weight: 700; font-size: 13.5px; }
    .badge-desc { font-size: 11.5px; color: var(--muted); }

    /* Modal */
    .modal-bg {
      position: fixed;
      inset: 0;
      background: rgba(20, 25, 32, 0.55);
      display: none;
      align-items: center;
      justify-content: center;
      z-index: 80;
      padding: 16px;
    }
    .modal-bg.open { display: flex; }
    .modal-box {
      background: var(--surface);
      border: 2px solid var(--ink);
      box-shadow: 6px 6px 0 var(--ink);
      border-radius: 12px;
      padding: 20px;
      width: 100%;
      max-width: 440px;
    }

    /* Toast */
    .toast {
      position: fixed;
      bottom: 20px;
      left: 50%;
      transform: translateX(-50%) translateY(90px);
      background: var(--ink);
      color: var(--surface);
      border: 1.5px solid var(--ink);
      padding: 10px 18px;
      border-radius: 999px;
      font-size: 13.5px;
      font-weight: 700;
      z-index: 100;
      transition: transform 0.25s ease;
      box-shadow: 0 8px 20px rgba(0,0,0,0.2);
    }
    .toast.show { transform: translateX(-50%) translateY(0); }
    .toast.err { background: var(--terracotta); }

    @media (max-width: 640px) {
      .battle-grid { grid-template-columns: 1fr; }
      .tabs { grid-template-columns: repeat(2, 1fr); }
      .stats-strip { grid-template-columns: repeat(2, 1fr); }
      .q-prompt { font-size: 20px; }
    }
  </style>
</head>
<body>
  <header class="masthead">
    <div class="masthead-inner">
      <div class="brand">
        <div class="brand-mark mono">DZ</div>
        <div>
          <div class="brand-title">تحدي دزاير — DzCrowd</div>
          <div class="brand-sub">أركيد جمع التراث والدارجة الجزائرية عبر الـ 69 ولاية</div>
        </div>
      </div>
      <div class="hud-actions">
        <span class="pill-chip pill-rank" id="hud-rank">🌱 زائر القصبة</span>
        <span class="pill-chip pill-streak" id="hud-streak">🔥 سلسلة 0</span>
        <button type="button" class="pill-chip pill-wilaya" id="hud-wilaya-btn" onclick="openWilayaModal()">📍 حدد ولايتك</button>
      </div>
    </div>
  </header>

  <div class="wrap">
    <!-- Player Passport -->
    <section class="passport">
      <div class="xp-row">
        <div>
          <strong class="mono" id="hud-xp-text">0 XP</strong>
          <span id="hud-combo" style="margin-right:8px;font-size:12px;color:var(--terracotta);font-weight:700;"></span>
        </div>
        <span style="color:var(--muted);" id="hud-next-rank">المستوى التالي: 100 XP</span>
      </div>
      <div class="xp-track"><div class="xp-fill" id="hud-xp-fill"></div></div>
      <div class="stats-strip">
        <div class="stat-cell"><div class="stat-num" id="st-total">0</div><div class="stat-lbl">إجمالي المساهمات</div></div>
        <div class="stat-cell"><div class="stat-num" style="color:var(--emerald);" id="st-verified">0</div><div class="stat-lbl">موثّقة للتدريب</div></div>
        <div class="stat-cell"><div class="stat-num" style="color:var(--ochre);" id="st-prefs">0</div><div class="stat-lbl">تحكيم A/B</div></div>
        <div class="stat-cell"><div class="stat-num" style="color:var(--cobalt);" id="st-wilayas">0/69</div><div class="stat-lbl">الولايات المغطاة</div></div>
      </div>
    </section>

    <!-- Navigation -->
    <nav class="tabs">
      <button type="button" class="tab-btn active" onclick="switchTab('play', this)">🎮 جولة التحدي</button>
      <button type="button" class="tab-btn" onclick="switchTab('add', this)">✍️ إضافة سريعة</button>
      <button type="button" class="tab-btn" onclick="switchTab('board', this)">🗺️ الـ 69 ولاية</button>
      <button type="button" class="tab-btn" onclick="switchTab('badges', this)">🏅 بطاقتي</button>
    </nav>

    <!-- TAB 1: PLAY ARCADE -->
    <section id="tab-play" class="panel active">
      <div class="stage-card">
        <div class="stage-top">
          <span style="font-weight:700;font-size:13.5px;" id="round-label">التحدي 1 من 5</span>
          <div class="round-dots" id="round-dots"></div>
        </div>
        <div id="game-stage">
          <p style="color:var(--muted);">جاري تجهيز بطاقات التحدي...</p>
        </div>
      </div>
    </section>

    <!-- TAB 2: QUICK ADD (8 CATEGORIES) -->
    <section id="tab-add" class="panel">
      <div class="stage-card">
        <h3 class="serif" style="margin:0 0 4px;font-size:23px;">أضف للذاكرة اللغوية والثقافية الجزائرية</h3>
        <p style="margin:0 0 12px;font-size:13px;color:var(--muted);">اختر التصنيف المناسب وأضف معلومة أصلية من ولايتك — تُراجع مجتمعياً وتدخل مباشرة لبيانات التدريب المفتوحة.</p>

        <div class="cat-grid" id="cat-picker">
          <button type="button" class="cat-chip selected" data-cat="dialect_phrase" onclick="selectCat(this)">💬 عبارة / لهجة</button>
          <button type="button" class="cat-chip" data-cat="darja_verb" onclick="selectCat(this)">⚡ فعل دارجي وتصريفه</button>
          <button type="button" class="cat-chip" data-cat="tradition_custom" onclick="selectCat(this)">🪡 عادة / لباس / تقليد</button>
          <button type="button" class="cat-chip" data-cat="place_landmark" onclick="selectCat(this)">🏛️ معلم ومكان جزائري</button>
          <button type="button" class="cat-chip" data-cat="culture_proverb" onclick="selectCat(this)">📜 مثل شعبي / أكلة</button>
          <button type="button" class="cat-chip" data-cat="emotion_sarcasm" onclick="selectCat(this)">🎭 سخرية / مشاعر</button>
          <button type="button" class="cat-chip" data-cat="admin_real_life" onclick="selectCat(this)">📋 إدارة ووثائق</button>
          <button type="button" class="cat-chip" data-cat="qa_correction" onclick="selectCat(this)">🤖 تصحيح AI</button>
        </div>
        <input type="hidden" id="free-cat" value="dialect_phrase" />

        <div class="prompt-guide" id="cat-guide">💡 مثال: كيفاش تقولو «أرسل لي موقعك بالتحديد» أو «تفاوض على السعر» في ولايتك؟</div>

        <label style="font-size:12.5px;font-weight:700;display:block;margin-bottom:4px;">النص أو المصطلح أو الفعل *</label>
        <input type="text" id="free-text" placeholder="اكتب النص بالدارجة أو الأرابزي أو الأمازيغية..." />

        <label style="font-size:12.5px;font-weight:700;display:block;margin-bottom:4px;">الشرح / التصريف / المعنى الحقيقي *</label>
        <textarea id="free-meaning" placeholder="اشرح المعنى، التصريف، السياق أو الخطوات بدقة..."></textarea>

        <label style="font-size:12.5px;font-weight:700;display:block;margin-bottom:4px;">البلدية أو المنطقة (اختياري)</label>
        <input type="text" id="free-commune" placeholder="مثال: باب الواد، الخروب، مغنية، عين الصفراء، أفلو..." />

        <div class="safety-note">🛡️ حماية الخصوصية آلية: أي أرقام هواتف أو حسابات بريدية CCP/RIP تُحجب تلقائياً قبل الحفظ.</div>

        <label style="display:flex;align-items:center;gap:8px;font-size:13px;margin-bottom:14px;cursor:pointer;">
          <input type="checkbox" id="free-consent" checked style="width:16px;height:16px;accent-color:var(--emerald);" />
          أوافق على مشاركة هذه المساهمة ضمن البيانات المفتوحة للدارجة الجزائرية (MIT / CC-BY).
        </label>

        <button type="button" class="btn btn-go" style="width:100%;" onclick="submitFreeForm()">إرسال المساهمة وكسب +20 XP ⚡</button>
      </div>
    </section>

    <!-- TAB 3: 69 WILAYAS CONQUEST & LEADERBOARD -->
    <section id="tab-board" class="panel">
      <div class="stage-card">
        <div style="display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:8px;">
          <h3 class="serif" style="margin:0;font-size:23px;">خريطة تغطية الـ 69 ولاية</h3>
          <span style="font-size:12px;color:var(--muted);">اضغط على أي ولاية لتختارها كولايتك وتمثلها</span>
        </div>
        <div class="wilaya-map" id="wilaya-map-grid"></div>

        <h4 style="margin:12px 0 6px;font-size:15px;">🏆 ترتيب الولايات الأكثر نشاطاً</h4>
        <div id="lb-list" style="background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:4px 0;">
          <p style="color:var(--muted);padding:10px 14px;margin:0;">جاري التحميل...</p>
        </div>

        <div class="export-row">
          <a class="export-link" href="/api/crowd/export?format=rag" download="pack_crowd_verified_kb.json">⬇ تصدير RAG Pack (JSON)</a>
          <a class="export-link" href="/api/crowd/export?format=sft" download="crowd_sft_train.jsonl">⬇ تصدير SFT (JSONL)</a>
          <a class="export-link" href="/api/crowd/export?format=dpo" download="crowd_dpo_prefs.jsonl">⬇ تصدير DPO Battles (JSONL)</a>
        </div>
      </div>
    </section>

    <!-- TAB 4: PASSPORT & BADGES -->
    <section id="tab-badges" class="panel">
      <div class="stage-card">
        <h3 class="serif" style="margin:0 0 6px;font-size:23px;">بطاقة المساهم والإنجازات</h3>
        <p style="margin:0 0 14px;font-size:13px;color:var(--muted);">كلما لعبت أكثر وأثريت الدارجة والتراث، تفتح أوسمة جديدة وترتقي في الرتب الجزائرية.</p>
        <div class="badges-grid" id="badges-grid"></div>
      </div>
    </section>
  </div>

  <!-- Wilaya Modal -->
  <div class="modal-bg" id="wilaya-modal">
    <div class="modal-box">
      <h3 class="serif" style="margin:0 0 6px;font-size:24px;">📍 اختر ولايتك من الـ 69 ولاية</h3>
      <p style="margin:0 0 12px;font-size:13px;color:var(--muted);">كل نقطة تكسبها في التحدي تُضاف تلقائياً لترتيب ولايتك وتوثّق لهجتها المحلية.</p>
      <select id="player-wilaya-select"><option value="">-- اختر ولايتك --</option></select>
      <div class="act-row">
        <button type="button" class="btn btn-go" onclick="savePlayerWilaya()">اعتماد الولاية واللعب ⚡</button>
        <button type="button" class="btn btn-skip" onclick="document.getElementById('wilaya-modal').classList.remove('open')">لاحقاً</button>
      </div>
    </div>
  </div>

  <div class="toast" id="toast"></div>

  <script>
    const CAT_GUIDES = {
      dialect_phrase: {
        guide: '💡 شارك عبارة محلية من ولايتك (التفاوض، الترحيب، السفر، وصف المكان...) سواء بالعربية أو الأرابزي.',
        phText: 'مثال: راني في الطريق قارعني شوية / rani jay...',
        phMeaning: 'المعنى بالفصحى ومتى تُستعمل...',
      },
      darja_verb: {
        guide: '⚡ أضف فعلاً دارجياً مميزاً مع طريقة تصريفه في الماضي والمضارع والأمر والنفي (ما...ش).',
        phText: 'مثال: الفعل «قارع» (راني نقارعلك قدام المحطة)',
        phMeaning: 'المعنى: انتظر | الماضي: قارعت | المضارع: نقارع | الأمر: قارع',
      },
      tradition_custom: {
        guide: '🪡 وثّق عادة، لباساً تقليدياً، حفلاً، أو حرفة تشتهر بها ولايتك.',
        phText: 'مثال: التويزة / الشدة التلمسانية / القندورة القسنطينية...',
        phMeaning: 'اشرح قصتها، مناسبتها، وميزتها في منطقتك...',
      },
      place_landmark: {
        guide: '🏛️ عرّف الناس بمعلم تاريخي، شاطئ، جبل، أو موقع خفي رائع في ولايتك.',
        phText: 'مثال: قصبة دلس / قصر تاغيت / مغارات سوق أهراس...',
        phMeaning: 'الموقع، نبذة تاريخية، ونصيحة للزائر...',
      },
      culture_proverb: {
        guide: '📜 شارك مثلاً شعبياً جزائرياً أصيلاً أو أكلة تقليدية مع معناها الحقيقي.',
        phText: 'مثال: اللي فاتو الطعام يقول شبعت / الزفيطي...',
        phMeaning: 'المعنى والموقف الذي يُقال فيه...',
      },
      emotion_sarcasm: {
        guide: '🎭 جملة فيها سخرية جزائرية (تمنشير) ظاهرها إيجابي لكنها ساخرة أو غاضبة في الحقيقة.',
        phText: 'مثال: يعطيك الصحة على الخدمة الهايلة بصح الكولي ماوصلش!',
        phMeaning: 'الشعور الحقيقي (سخرية/غضب) ولماذا تُفهم كذلك...',
      },
      admin_real_life: {
        guide: '📋 نصيحة إدارية واقعية أو ملف مطلوب فعلياً في البلدية، الدائرة، البريد، CNAS أو الجامعة.',
        phText: 'مثال: استخراج شهادة الإقامة أو تجديد جواز السفر البيومتري...',
        phMeaning: 'الوثائق المطلوبة والخطوات الفعلية لتوفير الوقت...',
      },
      qa_correction: {
        guide: '🤖 سؤال جزائري يخطئ فيه الـ AI عادةً مع الجواب الصحيح والدقيق.',
        phText: 'السؤال كما يطرحه الجزائري (مثال: قداه 1500 دج بالدورو؟)',
        phMeaning: 'الإجابة الدقيقة (150 ألف سنتيم = 30 ألف دورو)...',
      },
    };

    let wilayasList = [];
    let coveredWilayaCodes = new Set();
    let deck = [];
    let cardIdx = 0;
    let roundXp = 0;

    function getState() {
      const voterId = localStorage.getItem('dzcrowd_voter_id') || ('v_' + Math.random().toString(36).slice(2, 12));
      localStorage.setItem('dzcrowd_voter_id', voterId);
      return {
        voterId,
        xp: Number(localStorage.getItem('dzcrowd_xp') || '0'),
        streak: Number(localStorage.getItem('dzcrowd_streak') || '0'),
        bestStreak: Number(localStorage.getItem('dzcrowd_best_streak') || '0'),
        battles: Number(localStorage.getItem('dzcrowd_battles') || '0'),
        submits: Number(localStorage.getItem('dzcrowd_submits') || '0'),
        votes: Number(localStorage.getItem('dzcrowd_votes') || '0'),
        wilayaCode: localStorage.getItem('dzcrowd_wilaya_code') ? Number(localStorage.getItem('dzcrowd_wilaya_code')) : null,
        wilayaName: localStorage.getItem('dzcrowd_wilaya_name') || '',
      };
    }

    function comboMultiplier(streak) {
      if (streak >= 6) return 2.0;
      if (streak >= 3) return 1.5;
      return 1.0;
    }

    function addXp(baseAmount, kind = 'submit', resetStreak = false) {
      const st = getState();
      const newStreak = resetStreak ? 0 : (st.streak + 1);
      const mult = resetStreak ? 1 : comboMultiplier(newStreak);
      const earned = Math.round(baseAmount * mult);
      localStorage.setItem('dzcrowd_xp', String(st.xp + earned));
      localStorage.setItem('dzcrowd_streak', String(newStreak));
      if (newStreak > st.bestStreak) localStorage.setItem('dzcrowd_best_streak', String(newStreak));
      if (kind === 'battle') localStorage.setItem('dzcrowd_battles', String(st.battles + 1));
      if (kind === 'submit') localStorage.setItem('dzcrowd_submits', String(st.submits + 1));
      if (kind === 'vote') localStorage.setItem('dzcrowd_votes', String(st.votes + 1));
      if (!resetStreak) roundXp += earned;
      renderHud();
      renderBadges();
      return earned;
    }

    function renderHud() {
      const st = getState();
      let rank = '🌱 زائر القصبة';
      let nextGoal = 100, prevGoal = 0;
      if (st.xp >= 1200) { rank = '👑 سفير الـ 69 ولاية'; nextGoal = 2500; prevGoal = 1200; }
      else if (st.xp >= 600) { rank = '🏛️ حكواتي الجزائر'; nextGoal = 1200; prevGoal = 600; }
      else if (st.xp >= 250) { rank = '🔥 عرّاف الدارجة'; nextGoal = 600; prevGoal = 250; }
      else if (st.xp >= 100) { rank = '⚡ ولد الحومة'; nextGoal = 250; prevGoal = 100; }

      const mult = comboMultiplier(st.streak);
      document.getElementById('hud-rank').textContent = rank;
      document.getElementById('hud-streak').textContent = `🔥 سلسلة ${st.streak}`;
      document.getElementById('hud-wilaya-btn').textContent = st.wilayaName ? `📍 ${st.wilayaName}` : '📍 حدد ولايتك';
      document.getElementById('hud-xp-text').textContent = `${st.xp} XP`;
      document.getElementById('hud-combo').textContent = mult > 1 ? `مضاعف السلسلة ×${mult}` : '';
      document.getElementById('hud-next-rank').textContent = `الرتبة التالية: ${nextGoal} XP`;
      const pct = Math.min(100, Math.round(((st.xp - prevGoal) / (nextGoal - prevGoal)) * 100));
      document.getElementById('hud-xp-fill').style.width = pct + '%';
    }

    function renderBadges() {
      const st = getState();
      const badges = [
        { icon: '🌱', title: 'أول بصمة جزائرية', desc: 'أضف أول مساهمة لغوية أو ثقافية', ok: st.submits >= 1 },
        { icon: '⚔️', title: 'حكم الذكاء الاصطناعي', desc: 'حكّم في 3 مواجهات A/B على الأقل', ok: st.battles >= 3 },
        { icon: '🔥', title: 'سلسلة نارية ×5', desc: 'حافظ على سلسلة 5 إجابات متتالية', ok: st.bestStreak >= 5 },
        { icon: '📍', title: 'سفير ولايتك', desc: 'اختر ولايتك من الـ 69 ولاية ومثّلها', ok: Boolean(st.wilayaCode) },
        { icon: '🛡️', title: 'مدقق المجتمع', desc: 'قيّم 3 مساهمات من لاعبين آخرين', ok: st.votes >= 3 },
        { icon: '👑', title: 'حافظ التراث (300 XP)', desc: 'اجمع 300 نقطة خبرة في تحدي دزاير', ok: st.xp >= 300 },
      ];
      document.getElementById('badges-grid').innerHTML = badges.map(b => `
        <div class="badge-card ${b.ok ? 'unlocked' : ''}">
          <div class="badge-icon">${b.icon}</div>
          <div class="badge-title">${esc(b.title)} ${b.ok ? '✓' : '🔒'}</div>
          <div class="badge-desc">${esc(b.desc)}</div>
        </div>
      `).join('');
    }

    function showToast(msg, isErr = false) {
      const t = document.getElementById('toast');
      t.textContent = msg;
      t.className = 'toast show' + (isErr ? ' err' : '');
      setTimeout(() => { t.className = 'toast'; }, 2600);
    }

    function esc(s) {
      return String(s || '')
        .replace(/&/g, '&amp;').replace(/</g, '&lt;')
        .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }

    function openWilayaModal() {
      const st = getState();
      if (st.wilayaCode) document.getElementById('player-wilaya-select').value = String(st.wilayaCode);
      document.getElementById('wilaya-modal').classList.add('open');
    }

    function setWilayaByCode(code) {
      const found = wilayasList.find(w => w.code === Number(code));
      if (!found) return;
      localStorage.setItem('dzcrowd_wilaya_code', String(found.code));
      localStorage.setItem('dzcrowd_wilaya_name', found.name_ar);
      renderHud();
      renderBadges();
      renderWilayaMap();
      showToast(`تم اختيار ولاية ${found.name_ar} (${found.code_str}) 📍`);
    }

    function savePlayerWilaya() {
      const val = Number(document.getElementById('player-wilaya-select').value);
      if (val) setWilayaByCode(val);
      document.getElementById('wilaya-modal').classList.remove('open');
    }

    function selectCat(btn) {
      document.querySelectorAll('.cat-chip').forEach(b => b.classList.remove('selected'));
      btn.classList.add('selected');
      const cat = btn.dataset.cat;
      document.getElementById('free-cat').value = cat;
      const g = CAT_GUIDES[cat] || CAT_GUIDES.dialect_phrase;
      document.getElementById('cat-guide').textContent = g.guide;
      document.getElementById('free-text').placeholder = g.phText;
      document.getElementById('free-meaning').placeholder = g.phMeaning;
    }

    function switchTab(name, btn) {
      document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.getElementById('tab-' + name).classList.add('active');
      if (btn) btn.classList.add('active');
      if (name === 'board') { loadStats(); renderWilayaMap(); }
      if (name === 'badges') renderBadges();
    }

    function renderWilayaMap() {
      const el = document.getElementById('wilaya-map-grid');
      if (!el || !wilayasList.length) return;
      const myCode = getState().wilayaCode;
      el.innerHTML = wilayasList.map(w => {
        const cls = w.code === myCode ? 'w-tile mine' : (coveredWilayaCodes.has(w.code) ? 'w-tile covered' : 'w-tile');
        return `<button type="button" class="${cls}" title="${esc(w.name_ar)} (${esc(w.name_fr)})" onclick="setWilayaByCode(${w.code})">
          <span class="w-code">${w.code_str}</span>${esc(w.name_ar.slice(0, 9))}
        </button>`;
      }).join('');
    }

    async function loadStats() {
      try {
        const res = await fetch('/api/crowd/stats');
        const st = await res.json();
        document.getElementById('st-total').textContent = st.total ?? 0;
        document.getElementById('st-verified').textContent = st.verified ?? 0;
        document.getElementById('st-prefs').textContent = st.preferences_count ?? 0;
        document.getElementById('st-wilayas').textContent = `${st.wilayas_covered ?? 0}/69`;

        coveredWilayaCodes = new Set((st.leaderboard || []).map(r => r.wilaya_code));
        renderWilayaMap();

        const lb = document.getElementById('lb-list');
        if (!st.leaderboard || !st.leaderboard.length) {
          lb.innerHTML = '<p style="color:var(--muted);padding:12px 14px;margin:0;">الميدان مفتوح الآن — العب جولة واحدة وارفع ولايتك إلى المركز #1!</p>';
          return;
        }
        lb.innerHTML = st.leaderboard.map((r, i) => `
          <div class="lb-row">
            <span>${i === 0 ? '🥇' : i === 1 ? '🥈' : i === 2 ? '🥉' : `#${i + 1}`} <strong>${esc(r.wilaya_name_ar)}</strong> <span class="mono" style="color:var(--muted);">(${String(r.wilaya_code).padStart(2,'0')})</span></span>
            <span>موثّق: <strong style="color:var(--emerald)">${r.verified}</strong> • الكل: <strong class="mono">${r.total}</strong></span>
          </div>
        `).join('');
      } catch (e) {}
    }

    async function startNewRound() {
      const st = getState();
      roundXp = 0;
      cardIdx = 0;
      try {
        const res = await fetch('/api/crowd/game-deck?limit=5&exclude_voter=' + encodeURIComponent(st.voterId));
        if (!res.ok) throw new Error('HTTP ' + res.status);
        const data = await res.json();
        deck = data.deck || [];
        renderCard();
      } catch (e) {
        document.getElementById('game-stage').innerHTML = `
          <div style="text-align:center;padding:16px;">
            <p style="color:var(--terracotta);margin-bottom:12px;">تعذر تحميل بطاقات التحدي مؤقتاً.</p>
            <button type="button" class="btn btn-go" onclick="startNewRound()">🔄 إعادة المحاولة</button>
          </div>
        `;
      }
    }

    function renderDots() {
      const total = Math.max(1, deck.length);
      document.getElementById('round-label').textContent = cardIdx < deck.length
        ? `التحدي ${cardIdx + 1} من ${total}`
        : 'اكتملت الجولة! 🎉';
      document.getElementById('round-dots').innerHTML = deck.map((_, i) => {
        const cls = i < cardIdx ? 'dot done' : (i === cardIdx ? 'dot now' : 'dot');
        return `<span class="${cls}"></span>`;
      }).join('');
    }

    function advanceCard() {
      cardIdx += 1;
      renderCard();
      loadStats();
    }

    function skipCard() {
      localStorage.setItem('dzcrowd_streak', '0');
      renderHud();
      advanceCard();
    }

    function renderCard() {
      renderDots();
      const stage = document.getElementById('game-stage');
      if (cardIdx >= deck.length) {
        const st = getState();
        stage.innerHTML = `
          <div style="text-align:center;padding:18px 8px;">
            <div style="font-size:44px;margin-bottom:8px;">🏆</div>
            <h2 class="serif" style="margin:0 0 8px;font-size:28px;">يعطيك الصحة! أنهيت جولة التحدي</h2>
            <p style="color:var(--muted);margin:0 0 18px;">
              جمعت <strong class="mono" style="color:var(--emerald);">+${roundXp} XP</strong> في هذه الجولة
              ${st.wilayaName ? `باسم ولاية <strong>${esc(st.wilayaName)}</strong>` : ''}.
            </p>
            <div class="act-row" style="justify-content:center;">
              <button type="button" class="btn btn-go" style="max-width:260px;" onclick="startNewRound()">🎮 جولة جديدة (5 تحديات)</button>
              <button type="button" class="btn btn-skip" onclick="switchTab('board', document.querySelectorAll('.tab-btn')[2])">🗺️ خريطة الولايات</button>
            </div>
          </div>
        `;
        return;
      }

      const q = deck[cardIdx];
      if (q.type === 'ai_battle') {
        stage.innerHTML = `
          <div class="q-header">
            <span class="q-badge">${esc(q.badge)}</span>
            <span class="xp-tag">+${q.xp} XP</span>
          </div>
          <div class="q-prompt">${esc(q.prompt)}</div>
          <div class="battle-grid">
            <button type="button" class="battle-opt" onclick="voteBattle('a')">
              <div class="battle-head"><span class="battle-label">البطاقة A</span><span class="kbd">1</span></div>
              ${esc(q.option_a)}
            </button>
            <button type="button" class="battle-opt" onclick="voteBattle('b')">
              <div class="battle-head"><span class="battle-label">البطاقة B</span><span class="kbd">2</span></div>
              ${esc(q.option_b)}
            </button>
          </div>
          <div id="custom-fix-box" style="display:none;margin-top:8px;">
            <textarea id="custom-fix-text" placeholder="اكتب أنت الإجابة الجزائرية الأدق والأفضل (+25 XP)..."></textarea>
            <button type="button" class="btn btn-go" style="width:100%;" onclick="submitBattleCustom()">إرسال جوابي الأفضل (+25 XP)</button>
          </div>
          <div class="act-row">
            <button type="button" class="btn btn-skip" style="flex:1;" onclick="document.getElementById('custom-fix-box').style.display='block'">✍️ كليهما ضعيف — أكتب أحسن</button>
            <button type="button" class="btn btn-skip" onclick="skipCard()">تخطي ⏭</button>
          </div>
          <div class="kbd-hint"><span>اختصارات سريعة: <span class="kbd">1</span> البطاقة A</span><span><span class="kbd">2</span> البطاقة B</span><span><span class="kbd">Esc</span> تخطي</span></div>
        `;
      } else if (q.type === 'verify_quest') {
        stage.innerHTML = `
          <div class="q-header">
            <span class="q-badge">${esc(q.badge)}</span>
            <span class="xp-tag">+${q.xp} XP</span>
          </div>
          <div class="q-prompt">${esc(q.prompt)}</div>
          ${q.meaning ? `<div class="q-sub"><strong>الشرح المقترح:</strong> ${esc(q.meaning)}</div>` : ''}
          <div style="font-size:12.5px;color:var(--muted);margin-bottom:12px;">
            ${q.wilaya_name_ar ? `📍 ${esc(q.wilaya_name_ar)} • ` : ''}التصويتات: 👍 ${q.upvotes} / 👎 ${q.downvotes}
          </div>
          <div class="act-row">
            <button type="button" class="btn btn-yes" onclick="voteCommunity('up')">✅ صحيح وأصيل (+10 XP)</button>
            <button type="button" class="btn btn-no" onclick="voteCommunity('down')">❌ غير دقيق (+10 XP)</button>
            <button type="button" class="btn btn-skip" onclick="skipCard()">تخطي ⏭</button>
          </div>
        `;
      } else {
        stage.innerHTML = `
          <div class="q-header">
            <span class="q-badge">${esc(q.badge)}</span>
            <span class="xp-tag">+${q.xp} XP</span>
          </div>
          <div class="q-prompt">${esc(q.prompt)}</div>
          <input type="text" id="quest-answer" placeholder="${esc(q.placeholder)}" onkeydown="if(event.key==='Enter'){submitQuest();}" />
          <input type="text" id="quest-meaning" placeholder="شرح إضافي، تصريف، أو سياق الاستعمال (اختياري)..." />
          <div class="act-row">
            <button type="button" class="btn btn-go" onclick="submitQuest()">أرسل واكسب +${q.xp} XP ⚡</button>
            <button type="button" class="btn btn-skip" onclick="skipCard()">تخطي ⏭</button>
          </div>
        `;
      }
    }

    document.addEventListener('keydown', (e) => {
      if (e.target && ['INPUT', 'TEXTAREA', 'SELECT'].includes(e.target.tagName)) return;
      if (!document.getElementById('tab-play').classList.contains('active')) return;
      const q = deck[cardIdx];
      if (!q) return;
      if (q.type === 'ai_battle' && e.key === '1') voteBattle('a');
      else if (q.type === 'ai_battle' && e.key === '2') voteBattle('b');
      else if (e.key === 'Escape') skipCard();
    });

    async function voteBattle(choice) {
      const q = deck[cardIdx];
      const st = getState();
      const res = await fetch('/api/crowd/battle-vote', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          quest_id: q.quest_id,
          prompt: q.prompt,
          option_a: q.option_a,
          option_b: q.option_b,
          choice,
          wilaya_code: st.wilayaCode,
          voter_id: st.voterId,
        }),
      });
      const data = await res.json();
      if (data.already_voted) {
        showToast('تم تخطي تحدٍ محكّم مسبقاً');
        advanceCard();
        return;
      }
      if (!res.ok) { showToast(data.error || 'خطأ', true); return; }
      const gained = addXp(q.xp || 10, 'battle');
      showToast(`حكم ممتاز! +${gained} XP 🔥`);
      advanceCard();
    }

    async function submitBattleCustom() {
      const q = deck[cardIdx];
      const st = getState();
      const ans = document.getElementById('custom-fix-text').value.trim();
      const res = await fetch('/api/crowd/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          category: 'qa_correction',
          text: q.prompt,
          meaning: ans,
          wilaya_code: st.wilayaCode,
          contributor_id: st.voterId,
          consent: true,
        }),
      });
      const data = await res.json();
      if (!res.ok || !data.accepted) { showToast(data.reason || 'أدخل جواباً أوضح', true); return; }
      const gained = addXp(25, 'submit');
      showToast(`بطل! تم حفظ إجابتك الأدق (+${gained} XP) 🏆`);
      advanceCard();
    }

    async function voteCommunity(vote) {
      const q = deck[cardIdx];
      const st = getState();
      const res = await fetch('/api/crowd/vote', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: q.contribution_id, vote, voter_id: st.voterId }),
      });
      const data = await res.json();
      if (!res.ok || data.error) { showToast(data.error || 'تعذر التصويت', true); advanceCard(); return; }
      const gained = addXp(10, 'vote');
      showToast(`تم التقييم (${data.status}) • +${gained} XP ⚡`);
      advanceCard();
    }

    async function submitQuest() {
      const q = deck[cardIdx];
      const st = getState();
      const textVal = document.getElementById('quest-answer').value.trim();
      const extraMeaning = document.getElementById('quest-meaning').value.trim();
      const meaningVal = extraMeaning || q.reference_meaning || q.prompt;
      const res = await fetch('/api/crowd/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          category: q.category || 'dialect_phrase',
          text: textVal,
          meaning: meaningVal,
          wilaya_code: st.wilayaCode,
          contributor_id: st.voterId,
          consent: true,
        }),
      });
      const data = await res.json();
      if (!res.ok || !data.accepted) { showToast(data.reason || 'اكتب عبارة واضحة أكثر', true); return; }
      const gained = addXp(q.xp || 15, 'submit');
      let note = `+${gained} XP!`;
      if (data.dialect) note += ` • ${data.dialect}`;
      if (data.pii_redacted_count > 0) note += ' • تم حجب بيانات حساسة آلياً';
      showToast(note);
      advanceCard();
    }

    async function submitFreeForm() {
      const st = getState();
      const res = await fetch('/api/crowd/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          category: document.getElementById('free-cat').value,
          text: document.getElementById('free-text').value.trim(),
          meaning: document.getElementById('free-meaning').value.trim(),
          commune: document.getElementById('free-commune').value.trim() || null,
          wilaya_code: st.wilayaCode,
          contributor_id: st.voterId,
          consent: document.getElementById('free-consent').checked,
        }),
      });
      const data = await res.json();
      if (!res.ok || !data.accepted) { showToast(data.reason || 'تحقق من الحقول المطلوبة', true); return; }
      const gained = addXp(20, 'submit');
      document.getElementById('free-text').value = '';
      document.getElementById('free-meaning').value = '';
      showToast(`تم حفظ مساهمتك! +${gained} XP ⚡`);
      loadStats();
    }

    async function init() {
      renderHud();
      renderBadges();
      try {
        const wRes = await fetch('/api/wilayas');
        const wData = await wRes.json();
        wilayasList = wData.wilayas || [];
        const sel = document.getElementById('player-wilaya-select');
        wilayasList.forEach(w => {
          const opt = document.createElement('option');
          opt.value = w.code;
          opt.textContent = `${w.code_str} — ${w.name_ar} (${w.name_fr})`;
          sel.appendChild(opt);
        });
        renderWilayaMap();
      } catch (e) {}
      if (!getState().wilayaCode) openWilayaModal();
      await Promise.all([loadStats(), startNewRound()]);
    }

    init();
  </script>
</body>
</html>
"""
