"""Self-contained, zero-dependency Gamified RTL Quiz & Arena UI for DzCrowd (/crowd)."""
from __future__ import annotations

CROWD_HTML = r"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>تحدي دزاير | العب وساهم في بناء الذكاء الاصطناعي الجزائري</title>
  <style>
    :root {
      --bg: #08100d;
      --card: #111d18;
      --card2: #162620;
      --border: #244034;
      --text: #eef6f2;
      --muted: #98b2a5;
      --accent: #10b981;
      --gold: #f59e0b;
      --purple: #a78bfa;
      --danger: #ef4444;
      --radius: 16px;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, "Segoe UI", Tahoma, Arial, sans-serif;
      background: radial-gradient(circle at top center, #113024 0%, var(--bg) 58%);
      color: var(--text);
      line-height: 1.55;
      min-height: 100vh;
    }
    .wrap { max-width: 740px; margin: 0 auto; padding: 14px 14px 56px; }

    /* Player HUD */
    .hud {
      background: linear-gradient(135deg, #132c22, #0d1a15);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 14px 16px;
      margin-bottom: 12px;
      box-shadow: 0 10px 28px rgba(0, 0, 0, 0.35);
    }
    .hud-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      flex-wrap: wrap;
    }
    .rank-pill {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      background: rgba(16, 185, 129, 0.16);
      border: 1px solid rgba(16, 185, 129, 0.4);
      color: #6ee7b7;
      padding: 4px 12px;
      border-radius: 999px;
      font-size: 12.5px;
      font-weight: 700;
    }
    .hud-chips {
      display: flex;
      gap: 8px;
      align-items: center;
      flex-wrap: wrap;
    }
    .streak-pill {
      background: rgba(245, 158, 11, 0.16);
      border: 1px solid rgba(245, 158, 11, 0.4);
      color: #fcd34d;
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 12.5px;
      font-weight: 700;
    }
    .wilaya-btn {
      background: var(--card2);
      border: 1px solid var(--border);
      color: var(--text);
      padding: 4px 11px;
      border-radius: 999px;
      font-size: 12px;
      cursor: pointer;
    }
    .xp-wrap { margin-top: 10px; }
    .xp-head {
      display: flex;
      justify-content: space-between;
      font-size: 12px;
      color: var(--muted);
      margin-bottom: 5px;
    }
    .xp-bar {
      height: 8px;
      background: rgba(255,255,255,0.08);
      border-radius: 999px;
      overflow: hidden;
    }
    .xp-fill {
      height: 100%;
      width: 0%;
      background: linear-gradient(90deg, var(--accent), #34d399, var(--gold));
      border-radius: 999px;
      transition: width 0.35s ease;
    }
    .mini-stats {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 6px;
      margin-top: 10px;
      text-align: center;
      font-size: 11px;
      color: var(--muted);
    }
    .mini-stats div {
      background: rgba(0,0,0,0.22);
      border-radius: 8px;
      padding: 5px 4px;
    }
    .mini-stats strong { display: block; color: #d1fae5; font-size: 14px; }

    /* Nav Tabs */
    .tabs {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      margin-bottom: 12px;
    }
    .tab-btn {
      background: var(--card);
      color: var(--muted);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 10px 6px;
      font-size: 13.5px;
      font-weight: 700;
      cursor: pointer;
    }
    .tab-btn.active {
      background: var(--accent);
      color: #032114;
      border-color: var(--accent);
    }
    .panel { display: none; }
    .panel.active { display: block; }

    /* Round Dots */
    .round-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 10px;
      font-size: 13px;
      color: var(--muted);
    }
    .dots { display: flex; gap: 6px; }
    .dot {
      width: 24px;
      height: 7px;
      border-radius: 999px;
      background: rgba(255,255,255,0.12);
      transition: background 0.2s;
    }
    .dot.done { background: var(--accent); }
    .dot.now { background: var(--gold); }

    /* Game Stage Card */
    .stage-card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 18px;
      position: relative;
      box-shadow: 0 14px 30px rgba(0, 0, 0, 0.3);
      animation: popIn 0.22s ease;
    }
    @keyframes popIn {
      from { opacity: 0; transform: translateY(8px) scale(0.99); }
      to { opacity: 1; transform: translateY(0) scale(1); }
    }
    .q-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      margin-bottom: 10px;
    }
    .q-badge {
      font-size: 12.5px;
      font-weight: 700;
      color: #a7f3d0;
      background: rgba(16,185,129,0.13);
      border: 1px solid rgba(16,185,129,0.3);
      padding: 4px 10px;
      border-radius: 999px;
    }
    .xp-tag {
      font-size: 12px;
      font-weight: 800;
      color: #fde68a;
      background: rgba(245, 158, 11, 0.16);
      padding: 4px 9px;
      border-radius: 999px;
    }
    .q-prompt {
      font-size: 17.5px;
      font-weight: 700;
      margin: 6px 0 14px;
      line-height: 1.5;
    }
    .q-sub {
      background: var(--card2);
      border-right: 3px solid var(--accent);
      padding: 9px 12px;
      border-radius: 8px;
      font-size: 13.5px;
      color: var(--muted);
      margin-bottom: 14px;
    }

    /* Battle Cards */
    .battle-grid {
      display: grid;
      grid-template-columns: 1fr;
      gap: 10px;
      margin-bottom: 12px;
    }
    .battle-opt {
      text-align: right;
      background: var(--card2);
      border: 2px solid var(--border);
      color: var(--text);
      border-radius: 14px;
      padding: 13px 14px;
      cursor: pointer;
      transition: transform 0.12s, border-color 0.15s;
      font-family: inherit;
      font-size: 14px;
      line-height: 1.55;
    }
    .battle-opt:hover {
      border-color: var(--accent);
      transform: translateY(-2px);
    }
    .battle-label {
      display: inline-block;
      font-size: 11.5px;
      font-weight: 800;
      color: #6ee7b7;
      margin-bottom: 4px;
    }

    input[type="text"], textarea, select {
      width: 100%;
      background: #0a120f;
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 11px;
      padding: 11px 12px;
      font-size: 14.5px;
      font-family: inherit;
      margin-bottom: 10px;
    }
    textarea { min-height: 76px; resize: vertical; }
    input:focus, textarea:focus, select:focus { outline: none; border-color: var(--accent); }

    .act-row {
      display: flex;
      gap: 8px;
      margin-top: 6px;
    }
    .btn-go {
      flex: 1;
      background: var(--accent);
      color: #032114;
      border: none;
      border-radius: 12px;
      padding: 12px 14px;
      font-size: 15px;
      font-weight: 800;
      cursor: pointer;
    }
    .btn-go:hover { background: #34d399; }
    .btn-skip {
      background: transparent;
      border: 1px solid var(--border);
      color: var(--muted);
      border-radius: 12px;
      padding: 12px 14px;
      font-size: 13.5px;
      font-weight: 700;
      cursor: pointer;
    }
    .btn-yes, .btn-no {
      flex: 1;
      border-radius: 12px;
      padding: 12px;
      font-size: 14.5px;
      font-weight: 800;
      cursor: pointer;
      border: 1px solid var(--border);
      background: var(--card2);
      color: var(--text);
    }
    .btn-yes:hover { border-color: var(--accent); background: rgba(16,185,129,0.16); color: #6ee7b7; }
    .btn-no:hover { border-color: var(--danger); background: rgba(239,68,68,0.14); color: #fca5a5; }

    /* Toast */
    .toast {
      position: fixed;
      top: 16px;
      left: 50%;
      transform: translateX(-50%) translateY(-80px);
      background: #064e3b;
      border: 1px solid var(--accent);
      color: #ecfdf5;
      padding: 10px 18px;
      border-radius: 999px;
      font-size: 14px;
      font-weight: 700;
      box-shadow: 0 12px 30px rgba(0,0,0,0.45);
      transition: transform 0.25s ease;
      z-index: 999;
      text-align: center;
      max-width: 92vw;
    }
    .toast.show { transform: translateX(-50%) translateY(0); }
    .toast.err { background: #7f1d1d; border-color: var(--danger); }

    /* Modal for Wilaya setup */
    .modal-bg {
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(0,0,0,0.72);
      z-index: 998;
      align-items: center;
      justify-content: center;
      padding: 16px;
    }
    .modal-bg.open { display: flex; }
    .modal {
      width: 100%;
      max-width: 420px;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 18px;
    }

    .lb-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 9px 10px;
      border-bottom: 1px solid rgba(255,255,255,0.06);
      font-size: 13.5px;
    }
    .export-row { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 12px; }
    .export-link {
      flex: 1;
      min-width: 150px;
      text-align: center;
      text-decoration: none;
      background: var(--card2);
      border: 1px solid var(--border);
      color: #a7f3d0;
      padding: 10px 8px;
      border-radius: 10px;
      font-size: 12.5px;
      font-weight: 700;
    }
    @media (max-width: 520px) {
      .mini-stats { grid-template-columns: repeat(2, 1fr); }
    }
  </style>
</head>
<body>
  <div id="toast" class="toast"></div>

  <div id="wilaya-modal" class="modal-bg">
    <div class="modal">
      <h3 style="margin:0 0 8px;">اختر ولايتك لبدء التحدي</h3>
      <p style="margin:0 0 12px;font-size:13px;color:var(--muted);">كل نقطة تكسبها تُرفع باسم ولايتك في الترتيب الوطني للـ 69 ولاية (يُحفظ اختيارك تلقائياً).</p>
      <select id="player-wilaya-select"><option value="">-- اختر الولاية --</option></select>
      <button type="button" class="btn-go" onclick="savePlayerWilaya()">حفظ والانطلاق في اللعب 🚀</button>
    </div>
  </div>

  <div class="wrap">
    <div class="hud">
      <div class="hud-top">
        <span class="rank-pill" id="hud-rank">🌱 مكتشف الدارجة</span>
        <div class="hud-chips">
          <span class="streak-pill" id="hud-streak">🔥 سلسلة: 0</span>
          <button type="button" class="wilaya-btn" id="hud-wilaya-btn" onclick="openWilayaModal()">📍 حدد ولايتك</button>
        </div>
      </div>
      <div class="xp-wrap">
        <div class="xp-head">
          <span id="hud-xp-text">0 XP</span>
          <span id="hud-next-rank">المستوى التالي: 100 XP</span>
        </div>
        <div class="xp-bar"><div class="xp-fill" id="hud-xp-fill"></div></div>
      </div>
      <div class="mini-stats">
        <div><strong id="st-total">0</strong>إجمالي الجمل</div>
        <div><strong id="st-verified">0</strong>موثقة للتدريب</div>
        <div><strong id="st-prefs">0</strong>تحكيمات A/B</div>
        <div><strong id="st-wilayas">0/69</strong>ولايات نشطة</div>
      </div>
    </div>

    <div class="tabs">
      <button class="tab-btn active" onclick="switchTab('game', this)">🎮 العب التحدي</button>
      <button class="tab-btn" onclick="switchTab('free', this)">✍️ أضف مساهمة</button>
      <button class="tab-btn" onclick="switchTab('board', this)">🏆 حرب الولايات</button>
    </div>

    <!-- TAB 1: GAME ARENA -->
    <section id="tab-game" class="panel active">
      <div class="round-bar">
        <span id="round-label">الجولة 1 من 5</span>
        <div class="dots" id="round-dots"></div>
      </div>
      <div id="game-stage" class="stage-card">
        <p style="color:var(--muted);">جاري تجهيز تحديات الجولة...</p>
      </div>
    </section>

    <!-- TAB 2: FREE ADD -->
    <section id="tab-free" class="panel">
      <div class="stage-card">
        <h3 style="margin:0 0 10px;">أضف عبارة، خبرة إدارية، أو مثل شعبي (+20 XP)</h3>
        <select id="free-cat">
          <option value="dialect_phrase">🗣️ عبارة بالدارجة أو الأرابزي</option>
          <option value="admin_real_life">🏛️ تجربة أو وثيقة إدارية / جامعية</option>
          <option value="culture_proverb">🏺 مثل شعبي أو أكلة تقليدية</option>
          <option value="qa_correction">🤖 سؤال جزائري وإجابته الصحيحة</option>
        </select>
        <input type="text" id="free-commune" placeholder="البلدية أو الرمز البريدي (اختياري، مثال: باب الوادي)" />
        <textarea id="free-text" placeholder="النص بالدارجة أو السؤال (تُحجب أرقام الهاتف والـ CCP/RIP آلياً)..."></textarea>
        <textarea id="free-meaning" placeholder="المعنى بالفصحى أو الشرح / الوثائق / الإجابة..."></textarea>
        <label style="display:flex;gap:8px;align-items:flex-start;font-size:12.5px;color:var(--muted);margin-bottom:12px;">
          <input type="checkbox" id="free-consent" checked style="width:17px;height:17px;accent-color:var(--accent);" />
          أوافق على استخدام هذه المساهمة المجهولة الهوية لبناء قاعدة البيانات وتدريب الذكاء الاصطناعي الجزائري.
        </label>
        <button type="button" class="btn-go" onclick="submitFreeForm()">إرسال وكسب +20 XP ⚡</button>
      </div>
    </section>

    <!-- TAB 3: LEADERBOARD -->
    <section id="tab-board" class="panel">
      <div class="stage-card">
        <h3 style="margin:0 0 6px;">🏆 ترتيب الولايات الـ 69</h3>
        <p style="margin:0 0 12px;font-size:13px;color:var(--muted);">البيانات التي تأخذ تأكيدين من اللاعبين تدخل مباشرة إلى ملفات التدريب المفتوحة.</p>
        <div id="lb-list"><p style="color:var(--muted);">جاري التحميل...</p></div>
        <div class="export-row">
          <a class="export-link" href="/api/crowd/export?format=rag" download="pack_crowd_verified_kb.json">⬇ RAG Pack (JSON)</a>
          <a class="export-link" href="/api/crowd/export?format=sft" download="crowd_sft_train.jsonl">⬇ SFT Train (JSONL)</a>
          <a class="export-link" href="/api/crowd/export?format=dpo" download="crowd_dpo_prefs.jsonl">⬇ DPO Battles (JSONL)</a>
        </div>
      </div>
    </section>
  </div>

  <script>
    let wilayasList = [];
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
        wilayaCode: localStorage.getItem('dzcrowd_wilaya_code') ? Number(localStorage.getItem('dzcrowd_wilaya_code')) : null,
        wilayaName: localStorage.getItem('dzcrowd_wilaya_name') || '',
      };
    }

    function addXp(amount, resetStreak = false) {
      const st = getState();
      const newXp = st.xp + amount;
      const newStreak = resetStreak ? 0 : (st.streak + 1);
      localStorage.setItem('dzcrowd_xp', String(newXp));
      localStorage.setItem('dzcrowd_streak', String(newStreak));
      if (!resetStreak) roundXp += amount;
      renderHud();
    }

    function renderHud() {
      const st = getState();
      let rank = '🌱 مكتشف الدارجة';
      let nextGoal = 100;
      let prevGoal = 0;
      if (st.xp >= 700) { rank = '👑 حكيم الـ 69 ولاية'; nextGoal = 1500; prevGoal = 700; }
      else if (st.xp >= 300) { rank = '🔥 عميد اللهجات'; nextGoal = 700; prevGoal = 300; }
      else if (st.xp >= 100) { rank = '⚡ ابن الحومة الخبير'; nextGoal = 300; prevGoal = 100; }

      document.getElementById('hud-rank').textContent = rank;
      document.getElementById('hud-streak').textContent = `🔥 سلسلة: ${st.streak}`;
      document.getElementById('hud-wilaya-btn').textContent = st.wilayaName ? `📍 ${st.wilayaName}` : '📍 حدد ولايتك';
      document.getElementById('hud-xp-text').textContent = `${st.xp} XP`;
      document.getElementById('hud-next-rank').textContent = `المستوى التالي: ${nextGoal} XP`;
      const pct = Math.min(100, Math.round(((st.xp - prevGoal) / (nextGoal - prevGoal)) * 100));
      document.getElementById('hud-xp-fill').style.width = pct + '%';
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

    function savePlayerWilaya() {
      const sel = document.getElementById('player-wilaya-select');
      const val = Number(sel.value);
      if (val) {
        const found = wilayasList.find(w => w.code === val);
        localStorage.setItem('dzcrowd_wilaya_code', String(val));
        localStorage.setItem('dzcrowd_wilaya_name', found ? found.name_ar : `ولاية ${val}`);
      }
      document.getElementById('wilaya-modal').classList.remove('open');
      renderHud();
    }

    function switchTab(name, btn) {
      document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.getElementById('tab-' + name).classList.add('active');
      btn.classList.add('active');
      if (name === 'board') loadStats();
    }

    async function loadStats() {
      try {
        const res = await fetch('/api/crowd/stats');
        const st = await res.json();
        document.getElementById('st-total').textContent = st.total ?? 0;
        document.getElementById('st-verified').textContent = st.verified ?? 0;
        document.getElementById('st-prefs').textContent = st.preferences_count ?? 0;
        document.getElementById('st-wilayas').textContent = `${st.wilayas_covered ?? 0}/69`;

        const lb = document.getElementById('lb-list');
        if (!st.leaderboard || !st.leaderboard.length) {
          lb.innerHTML = '<p style="color:var(--muted);">الميدان فارغ الآن — العب جولة واحدة وارفع ولايتك إلى المركز #1!</p>';
          return;
        }
        lb.innerHTML = st.leaderboard.map((r, i) => `
          <div class="lb-row">
            <span>${i === 0 ? '🥇' : i === 1 ? '🥈' : i === 2 ? '🥉' : `#${i + 1}`} <strong>${esc(r.wilaya_name_ar)} (${r.wilaya_code})</strong></span>
            <span>موثق: <strong style="color:#6ee7b7">${r.verified}</strong> • الكل: ${r.total}</span>
          </div>
        `).join('');
      } catch (e) {}
    }

    async function startNewRound() {
      const st = getState();
      roundXp = 0;
      cardIdx = 0;
      const res = await fetch('/api/crowd/game-deck?limit=5&exclude_voter=' + encodeURIComponent(st.voterId));
      const data = await res.json();
      deck = data.deck || [];
      renderCard();
    }

    function renderDots() {
      const total = Math.max(1, deck.length);
      document.getElementById('round-label').textContent = cardIdx < deck.length
        ? `التحدي ${cardIdx + 1} من ${total}`
        : `اكتملت الجولة! 🎉`;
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
          <div style="text-align:center;padding:12px 4px;">
            <div style="font-size:40px;margin-bottom:8px;">🏆</div>
            <h2 style="margin:0 0 8px;">كفو! أنهيت جولة التحدي</h2>
            <p style="color:var(--muted);margin:0 0 16px;">
              جمعت <strong style="color:#fde68a;">+${roundXp} XP</strong> في هذه الجولة
              ${st.wilayaName ? `باسم ولاية <strong style="color:#6ee7b7;">${esc(st.wilayaName)}</strong>` : ''}.
            </p>
            <div class="act-row">
              <button type="button" class="btn-go" onclick="startNewRound()">🎮 جولة جديدة (5 تحديات)</button>
              <button type="button" class="btn-skip" onclick="switchTab('board', document.querySelectorAll('.tab-btn')[2])">🏆 الترتيب</button>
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
              <span class="battle-label">البطاقة A</span><br/>${esc(q.option_a)}
            </button>
            <button type="button" class="battle-opt" onclick="voteBattle('b')">
              <span class="battle-label">البطاقة B</span><br/>${esc(q.option_b)}
            </button>
          </div>
          <div id="custom-fix-box" style="display:none;margin-top:8px;">
            <textarea id="custom-fix-text" placeholder="اكتب أنت الجواب الصحيح والأفضل (+25 XP)..."></textarea>
            <button type="button" class="btn-go" onclick="submitBattleCustom()">إرسال جوابي الأفضل (+25 XP)</button>
          </div>
          <div class="act-row">
            <button type="button" class="btn-skip" style="flex:1;" onclick="document.getElementById('custom-fix-box').style.display='block'">✍️ كليهما ضعيف — أكتب أحسن</button>
            <button type="button" class="btn-skip" onclick="skipCard()">تخطي ⏭</button>
          </div>
        `;
      } else if (q.type === 'verify_quest') {
        stage.innerHTML = `
          <div class="q-header">
            <span class="q-badge">${esc(q.badge)}</span>
            <span class="xp-tag">+${q.xp} XP</span>
          </div>
          <div class="q-prompt">${esc(q.prompt)}</div>
          ${q.meaning ? `<div class="q-sub">الشرح المقترح: ${esc(q.meaning)}</div>` : ''}
          <div style="font-size:12px;color:var(--muted);margin-bottom:10px;">
            ${q.wilaya_name_ar ? `📍 ${esc(q.wilaya_name_ar)} • ` : ''}التقييمات الحالية: 👍 ${q.upvotes} / 👎 ${q.downvotes}
          </div>
          <div class="act-row">
            <button type="button" class="btn-yes" onclick="voteCommunity('up')">✅ صحيح ومفيد (+10 XP)</button>
            <button type="button" class="btn-no" onclick="voteCommunity('down')">❌ غير دقيق / خطأ (+10 XP)</button>
          </div>
          <div class="act-row" style="margin-top:8px;">
            <button type="button" class="btn-skip" style="width:100%;" onclick="skipCard()">تخطي ⏭</button>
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
          <input type="text" id="quest-meaning" placeholder="شرح إضافي أو معنى أدق (اختياري)..." />
          <div class="act-row">
            <button type="button" class="btn-go" onclick="submitQuest()">أرسل واكسب +${q.xp} XP ⚡</button>
            <button type="button" class="btn-skip" onclick="skipCard()">تخطي ⏭</button>
          </div>
        `;
      }
    }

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
        showToast('تم احتساب تخطي التحدي المحكّم مسبقاً', false);
        advanceCard();
        return;
      }
      if (!res.ok) { showToast(data.error || 'خطأ', true); return; }
      addXp(q.xp || 10);
      showToast(`أحسنت! +${q.xp || 10} XP 🔥`);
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
      addXp(25);
      showToast('بطل! تم حفظ إجابتك الأفضل (+25 XP) 🏆');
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
      addXp(10);
      showToast(`شكراً! الحالة الآن: ${data.status} (+10 XP) ⚡`);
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
      addXp(q.xp || 15);
      let note = `+${q.xp || 15} XP!`;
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
      if (!res.ok || !data.accepted) { showToast(data.reason || 'تحقق من الحقول', true); return; }
      addXp(20);
      document.getElementById('free-text').value = '';
      document.getElementById('free-meaning').value = '';
      showToast('تم حفظ مساهمتك! +20 XP ⚡');
      loadStats();
    }

    async function init() {
      renderHud();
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
      } catch (e) {}
      if (!getState().wilayaCode) openWilayaModal();
      await Promise.all([loadStats(), startNewRound()]);
    }

    init();
  </script>
</body>
</html>
"""
