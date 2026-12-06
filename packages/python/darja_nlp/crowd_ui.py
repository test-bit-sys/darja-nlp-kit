"""Self-contained, zero-dependency Mobile-First RTL Web UI for DzCrowd (/crowd)."""
from __future__ import annotations

CROWD_HTML = r"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>دزاير كراود | بناء قاعدة بيانات الذكاء الاصطناعي الجزائري</title>
  <style>
    :root {
      --bg: #0b1310;
      --card: #121f1a;
      --card2: #172721;
      --border: #254035;
      --text: #eef5f1;
      --muted: #9eb7ab;
      --accent: #10b981;
      --accent-dark: #059669;
      --danger: #ef4444;
      --warn: #f59e0b;
      --radius: 14px;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, "Segoe UI", Tahoma, Arial, sans-serif;
      background: radial-gradient(circle at top right, #102a20 0%, var(--bg) 55%);
      color: var(--text);
      line-height: 1.6;
      min-height: 100vh;
    }
    .wrap {
      max-width: 780px;
      margin: 0 auto;
      padding: 16px 14px 48px;
    }
    header {
      background: linear-gradient(135deg, #132a21, #0f1d18);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 18px;
      margin-bottom: 14px;
    }
    .badge-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 8px;
      align-items: center;
      justify-content: space-between;
    }
    .pill {
      display: inline-block;
      font-size: 12px;
      font-weight: 600;
      padding: 3px 10px;
      border-radius: 999px;
      background: rgba(16, 185, 129, 0.14);
      color: #6ee7b7;
      border: 1px solid rgba(16, 185, 129, 0.3);
    }
    h1 {
      margin: 4px 0 6px;
      font-size: 21px;
      line-height: 1.35;
    }
    .sub {
      margin: 0;
      color: var(--muted);
      font-size: 13.5px;
    }
    .stats-bar {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 8px;
      margin-top: 14px;
    }
    .stat-box {
      background: rgba(0, 0, 0, 0.25);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 8px 6px;
      text-align: center;
    }
    .stat-box strong {
      display: block;
      font-size: 18px;
      color: #6ee7b7;
    }
    .stat-box span {
      font-size: 11px;
      color: var(--muted);
    }
    .tabs {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      margin-bottom: 14px;
    }
    .tab-btn {
      background: var(--card);
      color: var(--muted);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 11px 8px;
      font-size: 14px;
      font-weight: 700;
      cursor: pointer;
      transition: all 0.15s ease;
    }
    .tab-btn.active {
      background: var(--accent);
      color: #041b11;
      border-color: var(--accent);
    }
    .panel { display: none; }
    .panel.active { display: block; }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 16px;
      margin-bottom: 12px;
    }
    .prompt-box {
      background: var(--card2);
      border-right: 4px solid var(--accent);
      border-radius: 10px;
      padding: 12px 14px;
      margin-bottom: 14px;
      display: flex;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
    }
    .prompt-text {
      font-size: 14px;
      font-weight: 600;
      color: #d1fae5;
    }
    .btn-ghost {
      background: transparent;
      border: 1px solid var(--border);
      color: var(--text);
      padding: 6px 10px;
      border-radius: 8px;
      font-size: 12px;
      cursor: pointer;
      white-space: nowrap;
    }
    .cats {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 8px;
      margin-bottom: 14px;
    }
    .cat-chip {
      background: var(--card2);
      border: 1px solid var(--border);
      color: var(--text);
      border-radius: 10px;
      padding: 9px 10px;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      text-align: right;
    }
    .cat-chip.selected {
      border-color: var(--accent);
      background: rgba(16, 185, 129, 0.16);
      color: #a7f3d0;
    }
    label {
      display: block;
      font-size: 13px;
      font-weight: 600;
      margin: 10px 0 5px;
      color: #d8ebe2;
    }
    select, input[type="text"], textarea {
      width: 100%;
      background: #0d1612;
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 10px 12px;
      font-size: 14px;
      font-family: inherit;
    }
    textarea { min-height: 82px; resize: vertical; }
    select:focus, input:focus, textarea:focus {
      outline: none;
      border-color: var(--accent);
    }
    .row2 {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
    }
    .consent-row {
      display: flex;
      gap: 8px;
      align-items: flex-start;
      margin: 12px 0;
      font-size: 12.5px;
      color: var(--muted);
    }
    .consent-row input { margin-top: 4px; width: 17px; height: 17px; accent-color: var(--accent); }
    .btn-primary {
      width: 100%;
      background: var(--accent);
      color: #032114;
      border: none;
      border-radius: 12px;
      padding: 12px;
      font-size: 15px;
      font-weight: 800;
      cursor: pointer;
    }
    .btn-primary:hover { background: #34d399; }
    .msg {
      margin-top: 12px;
      padding: 10px 12px;
      border-radius: 10px;
      font-size: 13.5px;
      display: none;
    }
    .msg.ok { display: block; background: rgba(16, 185, 129, 0.15); border: 1px solid var(--accent); color: #a7f3d0; }
    .msg.err { display: block; background: rgba(239, 68, 68, 0.14); border: 1px solid var(--danger); color: #fecaca; }
    .verify-card {
      background: var(--card2);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px;
      margin-bottom: 10px;
    }
    .verify-meta {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-bottom: 8px;
      font-size: 12px;
    }
    .tag {
      background: rgba(255, 255, 255, 0.07);
      padding: 2px 8px;
      border-radius: 999px;
      color: var(--muted);
    }
    .vote-btns {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      margin-top: 10px;
    }
    .btn-up, .btn-down {
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 9px;
      font-size: 13.5px;
      font-weight: 700;
      cursor: pointer;
      color: var(--text);
      background: #0e1814;
    }
    .btn-up:hover { border-color: var(--accent); color: #6ee7b7; }
    .btn-down:hover { border-color: var(--danger); color: #fca5a5; }
    .lb-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 9px 10px;
      border-bottom: 1px solid rgba(255,255,255,0.06);
      font-size: 13.5px;
    }
    .lb-row:last-child { border-bottom: none; }
    .export-row {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      margin-top: 12px;
    }
    .export-link {
      flex: 1;
      text-align: center;
      text-decoration: none;
      background: var(--card2);
      border: 1px solid var(--border);
      color: #a7f3d0;
      padding: 10px;
      border-radius: 10px;
      font-size: 13px;
      font-weight: 700;
    }
    @media (max-width: 560px) {
      .stats-bar { grid-template-columns: repeat(2, 1fr); }
      .row2, .cats { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div class="badge-row">
        <span class="pill">DzCrowd • مفتوح للجميع</span>
        <span style="font-size:12px;color:var(--muted);">حماية آلية للخصوصية (PII Masking)</span>
      </div>
      <h1>ساهم في بناء أكبر قاعدة بيانات للذكاء الاصطناعي الجزائري</h1>
      <p class="sub">لهجات الـ 69 ولاية، الإدارة اليومية، الثقافة، وتصحيح إجابات الذكاء الاصطناعي في 15 ثانية.</p>
      <div class="stats-bar">
        <div class="stat-box"><strong id="st-total">0</strong><span>إجمالي المساهمات</span></div>
        <div class="stat-box"><strong id="st-verified">0</strong><span>موثّقة للتدريب</span></div>
        <div class="stat-box"><strong id="st-pending">0</strong><span>بانتظار التصويت</span></div>
        <div class="stat-box"><strong id="st-wilayas">0/69</strong><span>ولايات مشاركة</span></div>
      </div>
    </header>

    <div class="tabs">
      <button class="tab-btn active" onclick="switchTab('contribute', this)">1. ساهم الآن</button>
      <button class="tab-btn" onclick="switchTab('verify', this)">2. تحقّق وصوّت</button>
      <button class="tab-btn" onclick="switchTab('leaderboard', this)">3. ترتيب الولايات</button>
    </div>

    <section id="tab-contribute" class="panel active">
      <div class="card">
        <div class="prompt-box">
          <div class="prompt-text" id="prompt-text">كيفاش تقولو في ولايتك: «أرسل لي موقعك بالتحديد»؟</div>
          <button type="button" class="btn-ghost" onclick="nextPrompt()">تبديل السؤال ↻</button>
        </div>

        <label>اختر نوع المساهمة</label>
        <div class="cats" id="cat-group">
          <button type="button" class="cat-chip selected" data-cat="dialect_phrase" onclick="selectCat(this)">🗣️ لهجة / أرابزي</button>
          <button type="button" class="cat-chip" data-cat="admin_real_life" onclick="selectCat(this)">🏛️ إدارة / دراسة / عمل</button>
          <button type="button" class="cat-chip" data-cat="culture_proverb" onclick="selectCat(this)">🏺 أمثال / تقاليد</button>
          <button type="button" class="cat-chip" data-cat="qa_correction" onclick="selectCat(this)">🤖 سؤال وجواب / تصحيح</button>
        </div>

        <div class="row2">
          <div>
            <label for="wilaya-select">الولاية (69 ولاية)</label>
            <select id="wilaya-select"><option value="">-- اختياري / كشف آلي --</option></select>
          </div>
          <div>
            <label for="commune-input">البلدية أو الرمز البريدي (اختياري)</label>
            <input type="text" id="commune-input" placeholder="مثال: باب الوادي أو 16008" />
          </div>
        </div>

        <label for="text-input">النص بالدارجة أو السؤال</label>
        <textarea id="text-input" placeholder="اكتب العبارة أو السؤال بلهجتك (تُحجب أرقام الهاتف والـ RIP آلياً)..."></textarea>

        <label for="meaning-input">المعنى بالفصحى أو الشرح / الإجابة الصحيحة</label>
        <textarea id="meaning-input" placeholder="اشرح المعنى أو اكتب الوثائق والخطوات أو الجواب الصحيح..."></textarea>

        <div class="consent-row">
          <input type="checkbox" id="consent-chk" checked />
          <label for="consent-chk" style="margin:0;font-weight:400;">
            أوافق على استخدام هذه المساهمة المجهولة الهوية لبناء قاعدة البيانات وتدريب نماذج الذكاء الاصطناعي للمجتمع الجزائري.
          </label>
        </div>

        <button type="button" class="btn-primary" onclick="submitContribution()">إرسال المساهمة وحفظها</button>
        <div id="submit-msg" class="msg"></div>
      </div>
    </section>

    <section id="tab-verify" class="panel">
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
          <strong>مساهمات بانتظار المراجعة الجماعية</strong>
          <button type="button" class="btn-ghost" onclick="loadPending()">تحديث ↻</button>
        </div>
        <div id="pending-list"><p class="sub">جاري التحميل...</p></div>
      </div>
    </section>

    <section id="tab-leaderboard" class="panel">
      <div class="card">
        <strong>ترتيب الولايات الأكثر مساهمة</strong>
        <p class="sub" style="margin-bottom:10px;">كل مساهمة تحصل على تأكيدين تدخل مباشرة إلى الطبقة الذهبية للتدريب.</p>
        <div id="lb-list"><p class="sub">جاري التحميل...</p></div>
        <div class="export-row">
          <a class="export-link" href="/api/crowd/export?format=rag" download="pack_crowd_verified_kb.json">⬇ تصدير حزمة RAG (JSON)</a>
          <a class="export-link" href="/api/crowd/export?format=sft" download="crowd_sft_train.jsonl">⬇ تصدير تدريب LLM (JSONL)</a>
        </div>
      </div>
    </section>
  </div>

  <script>
    let currentCat = 'dialect_phrase';
    let prompts = [];
    let promptIdx = 0;

    function getVoterId() {
      let id = localStorage.getItem('dzcrowd_voter_id');
      if (!id) {
        id = 'v_' + Math.random().toString(36).slice(2, 12);
        localStorage.setItem('dzcrowd_voter_id', id);
      }
      return id;
    }

    function esc(s) {
      return String(s || '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
    }

    function switchTab(name, btn) {
      document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.getElementById('tab-' + name).classList.add('active');
      btn.classList.add('active');
      if (name === 'verify') loadPending();
      if (name === 'leaderboard') loadStats();
    }

    function selectCat(el) {
      document.querySelectorAll('.cat-chip').forEach(c => c.classList.remove('selected'));
      el.classList.add('selected');
      currentCat = el.dataset.cat;
    }

    function nextPrompt() {
      if (!prompts.length) return;
      promptIdx = (promptIdx + 1) % prompts.length;
      const p = prompts[promptIdx];
      document.getElementById('prompt-text').textContent = p.prompt;
      const chip = document.querySelector(`.cat-chip[data-cat="${p.category}"]`);
      if (chip) selectCat(chip);
    }

    async function init() {
      try {
        const [wRes, pRes] = await Promise.all([
          fetch('/api/wilayas'),
          fetch('/api/crowd/prompts'),
        ]);
        const wData = await wRes.json();
        const sel = document.getElementById('wilaya-select');
        (wData.wilayas || []).forEach(w => {
          const opt = document.createElement('option');
          opt.value = w.code;
          opt.textContent = `${w.code_str} — ${w.name_ar} (${w.name_fr})`;
          sel.appendChild(opt);
        });
        const pData = await pRes.json();
        prompts = pData.prompts || [];
      } catch (e) {}
      loadStats();
    }

    async function loadStats() {
      try {
        const res = await fetch('/api/crowd/stats');
        const st = await res.json();
        document.getElementById('st-total').textContent = st.total ?? 0;
        document.getElementById('st-verified').textContent = st.verified ?? 0;
        document.getElementById('st-pending').textContent = st.pending ?? 0;
        document.getElementById('st-wilayas').textContent = `${st.wilayas_covered ?? 0}/69`;

        const lb = document.getElementById('lb-list');
        if (!st.leaderboard || !st.leaderboard.length) {
          lb.innerHTML = '<p class="sub">لا توجد مساهمات بولاية محددة بعد — كن أول من يرفع علم ولايته!</p>';
          return;
        }
        lb.innerHTML = st.leaderboard.map((r, i) => `
          <div class="lb-row">
            <span>#${i + 1} — <strong>${esc(r.wilaya_code)} • ${esc(r.wilaya_name_ar)}</strong></span>
            <span>موثق: <strong style="color:#6ee7b7">${r.verified}</strong> / الكل: ${r.total}</span>
          </div>
        `).join('');
      } catch (e) {}
    }

    async function submitContribution() {
      const msgEl = document.getElementById('submit-msg');
      msgEl.className = 'msg';
      const payload = {
        category: currentCat,
        text: document.getElementById('text-input').value.trim(),
        meaning: document.getElementById('meaning-input').value.trim(),
        wilaya_code: document.getElementById('wilaya-select').value ? Number(document.getElementById('wilaya-select').value) : null,
        commune: document.getElementById('commune-input').value.trim() || null,
        contributor_id: getVoterId(),
        consent: document.getElementById('consent-chk').checked,
      };
      try {
        const res = await fetch('/api/crowd/submit', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (!res.ok || !data.accepted) {
          msgEl.className = 'msg err';
          msgEl.textContent = data.reason || data.error || 'تعذر حفظ المساهمة.';
          return;
        }
        msgEl.className = 'msg ok';
        let extra = [];
        if (data.wilaya_name_ar) extra.push(`الولاية: ${data.wilaya_name_ar}`);
        if (data.dialect) extra.push(`اللهجة: ${data.dialect}`);
        if (data.pii_redacted_count > 0) extra.push(`تم حجب ${data.pii_redacted_count} معلومة حساسة آلياً`);
        msgEl.textContent = `شكراً! تم تسجيل مساهمتك (${data.id}) للمراجعة الجماعية. ${extra.join(' • ')}`;
        document.getElementById('text-input').value = '';
        document.getElementById('meaning-input').value = '';
        loadStats();
      } catch (e) {
        msgEl.className = 'msg err';
        msgEl.textContent = 'حدث خطأ في الاتصال بالخادم.';
      }
    }

    async function loadPending() {
      const box = document.getElementById('pending-list');
      box.innerHTML = '<p class="sub">جاري التحميل...</p>';
      try {
        const res = await fetch('/api/crowd/next?limit=8&exclude_voter=' + encodeURIComponent(getVoterId()));
        const data = await res.json();
        const items = data.items || [];
        if (!items.length) {
          box.innerHTML = '<p class="sub">لا توجد مساهمات معلّقة للتصويت حالياً — يمكنك إضافة مساهمة جديدة من التبويب الأول!</p>';
          return;
        }
        box.innerHTML = items.map(it => `
          <div class="verify-card" id="vc-${esc(it.id)}">
            <div class="verify-meta">
              <span class="tag">${esc(it.category)}</span>
              ${it.wilaya_name_ar ? `<span class="tag">📍 ${esc(it.wilaya_name_ar)}</span>` : ''}
              ${it.dialect ? `<span class="tag">🗣️ ${esc(it.dialect)}</span>` : ''}
            </div>
            <div style="font-weight:700;margin-bottom:6px;">${esc(it.text)}</div>
            ${it.meaning ? `<div style="color:var(--muted);font-size:13.5px;">${esc(it.meaning)}</div>` : ''}
            <div class="vote-btns">
              <button type="button" class="btn-up" onclick="castVote('${esc(it.id)}', 'up')">👍 صحيح ومفيد (${it.upvotes})</button>
              <button type="button" class="btn-down" onclick="castVote('${esc(it.id)}', 'down')">👎 خطأ / غير واضح (${it.downvotes})</button>
            </div>
          </div>
        `).join('');
      } catch (e) {
        box.innerHTML = '<p class="sub">تعذر تحميل المساهمات.</p>';
      }
    }

    async function castVote(id, vote) {
      try {
        const res = await fetch('/api/crowd/vote', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ id, vote, voter_id: getVoterId() }),
        });
        const data = await res.json();
        const card = document.getElementById('vc-' + id);
        if (res.ok && !data.error && card) {
          card.innerHTML = `<div class="sub">تم تسجيل صوتك (الحالة الحالية: <strong>${esc(data.status)}</strong>). شكراً لمساهمتك!</div>`;
          loadStats();
        } else if (data.error) {
          alert(data.error);
        }
      } catch (e) {}
    }

    init();
  </script>
</body>
</html>
"""
