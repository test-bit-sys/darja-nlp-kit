/**
 * DzCrowd Serverless API — Cloudflare Worker + D1 SQLite (Free Tier: 100K req/day)
 *
 * Powers the live 69-Wilaya Algerian Data Collection Engine for darja-nlp-kit:
 *   - GET  /api/crowd/stats                -> Live totals & 69-Wilaya Leaderboard
 *   - POST /api/crowd/submit               -> Submit sanitized contribution (Law 18-07 PII scrubbed)
 *   - POST /api/crowd/battle               -> Submit A/B preference vote (DPO pair)
 *   - GET  /api/crowd/feed?status=pending  -> Fetch items for community peer verification
 *   - POST /api/crowd/vote                 -> Upvote / downvote (auto-verifies at net >= 2)
 *   - GET  /api/crowd/export?format=sft|dpo|jsonl -> Export verified training data (X-Admin-Key)
 */

const VALID_CATEGORIES = new Set([
  'dialect_phrase',
  'admin_real_life',
  'culture_proverb',
  'qa_correction',
  'darja_verb',
  'tradition_custom',
  'place_landmark',
  'emotion_sarcasm',
  'cod_ecommerce',
  'tamazight_term',
]);

// Law 18-07 PII Patterns (phones, emails, 20-digit RIP, CCP, Algerian plates, NIN)
const PII_RULES = [
  [/(?:\+?213[\s\-]?|0)[567]\d(?:[\s\-]?\d){7}\b/g, '[PHONE]'],
  [/\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b/g, '[EMAIL]'],
  [/\b00799999\d{12}\b/g, '[RIP]'],
  [/\b(?:ccp|سي\s*سي\s*بي|حساب\s*بريدي)\s*[:#\-]?\s*\d{4,10}(?:\s*(?:cle|clé|كلي|مفتاح)\s*\d{2})?\b/gi, '[CCP]'],
  [/\b\d{5,6}[\s\-](?:1\d{2}|2\d{2}|3\d{2})[\s\-](?:0[1-9]|[1-5]\d|6[0-9])\b/g, '[PLATE]'],
  [/\b\d{18}\b/g, '[NIN]'],
];

const PROFANITY_BLOCK = /(?:نيك|زب[يّ]|قحب|شرموط|طيز|كس\s*ام|nik\s*mok|9a7ba|kahba|zabi|zebi)/i;
const SPAM_REPEAT = /(.)\1{7,}/;

function corsHeaders(origin) {
  return {
    'Access-Control-Allow-Origin': origin || '*',
    'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type, X-Admin-Key',
    'Content-Type': 'application/json; charset=utf-8',
  };
}

function jsonResp(data, status = 200, origin = '*') {
  return new Response(JSON.stringify(data, null, 2), { status, headers: corsHeaders(origin) });
}

function scrubPii(input) {
  let out = String(input || '').trim();
  let count = 0;
  for (const [rx, token] of PII_RULES) {
    out = out.replace(rx, () => {
      count += 1;
      return token;
    });
  }
  return { clean: out.replace(/\s+/g, ' ').trim(), count };
}

function detectScript(text) {
  const hasAr = /[\u0600-\u06FF]/.test(text);
  const hasTif = /[\u2D30-\u2D7F]/.test(text);
  const hasLat = /[A-Za-z]/.test(text);
  if (hasTif && !hasAr && !hasLat) return 'tifinagh';
  if (hasAr && hasLat) return 'mixed';
  if (hasAr) return 'arabic';
  if (hasLat) return 'arabizi';
  return 'other';
}

async function sha256Hex(str) {
  const buf = new TextEncoder().encode(str.toLowerCase().trim());
  const hash = await crypto.subtle.digest('SHA-256', buf);
  return Array.from(new Uint8Array(hash))
    .map((b) => b.toString(16).padStart(2, '0'))
    .join('')
    .slice(0, 32);
}

export default {
  async fetch(request, env) {
    const origin = request.headers.get('Origin') || '*';
    if (request.method === 'OPTIONS') {
      return new Response(null, { status: 204, headers: corsHeaders(origin) });
    }

    const url = new URL(request.url);
    const pathname = url.pathname.replace(/\/+$/, '');

    try {
      // 1) Health & Live 69-Wilaya Leaderboard Stats
      if (request.method === 'GET' && (pathname === '' || pathname === '/api/crowd/stats')) {
        const totals = await env.DB.prepare(
          `SELECT
             COUNT(*) AS total_contributions,
             SUM(CASE WHEN status = 'verified' THEN 1 ELSE 0 END) AS verified_contributions,
             SUM(pii_redactions) AS total_pii_redacted,
             COUNT(DISTINCT CASE WHEN wilaya_code BETWEEN 1 AND 69 THEN wilaya_code END) AS wilayas_covered
           FROM contributions WHERE status != 'rejected'`
        ).first();

        const battles = await env.DB.prepare('SELECT COUNT(*) AS total_battles FROM battle_votes').first();

        const lbRows = await env.DB.prepare(
          `SELECT wilaya_code,
                  COUNT(*) AS count,
                  SUM(CASE WHEN status = 'verified' THEN 25 ELSE 10 END) AS points
           FROM contributions
           WHERE wilaya_code BETWEEN 1 AND 69 AND status != 'rejected'
           GROUP BY wilaya_code
           ORDER BY points DESC, count DESC
           LIMIT 69`
        ).all();

        const catRows = await env.DB.prepare(
          `SELECT category, COUNT(*) AS count FROM contributions WHERE status != 'rejected' GROUP BY category ORDER BY count DESC`
        ).all();

        return jsonResp(
          {
            service: 'darja-nlp-kit DzCrowd Live Engine',
            version: '0.1.0',
            law_18_07_compliant: true,
            total_contributions: Number(totals?.total_contributions || 0),
            verified_contributions: Number(totals?.verified_contributions || 0),
            total_battles: Number(battles?.total_battles || 0),
            total_pii_redacted: Number(totals?.total_pii_redacted || 0),
            wilayas_covered: Number(totals?.wilayas_covered || 0),
            wilaya_leaderboard: (lbRows.results || []).map((r) => ({
              wilaya_code: Number(r.wilaya_code),
              count: Number(r.count),
              points: Number(r.points),
            })),
            by_category: Object.fromEntries((catRows.results || []).map((r) => [r.category, Number(r.count)])),
          },
          200,
          origin
        );
      }

      // 2) Submit Sanitized Contribution (Law 18-07 PII Scrubbed)
      if (request.method === 'POST' && pathname === '/api/crowd/submit') {
        const body = await request.json().catch(() => null);
        if (!body || typeof body !== 'object') {
          return jsonResp({ error: 'Invalid JSON payload' }, 400, origin);
        }
        const category = String(body.category || 'dialect_phrase').trim();
        if (!VALID_CATEGORIES.has(category)) {
          return jsonResp({ error: `Unsupported category: ${category}` }, 400, origin);
        }
        if (body.consent_open_mit === false) {
          return jsonResp({ error: 'Explicit open-dataset consent is required (Law 18-07).' }, 400, origin);
        }

        const tScrub = scrubPii(body.text);
        const mScrub = scrubPii(body.meaning || body.explanation || '');
        if (tScrub.clean.length < 2 || tScrub.clean.length > 600) {
          return jsonResp({ error: 'Text must be between 2 and 600 characters.' }, 400, origin);
        }
        if (mScrub.clean.length > 1000) {
          return jsonResp({ error: 'Meaning must be <= 1000 characters.' }, 400, origin);
        }
        if (PROFANITY_BLOCK.test(tScrub.clean) || PROFANITY_BLOCK.test(mScrub.clean)) {
          return jsonResp({ error: 'Rejected by Algerian profanity guard.' }, 422, origin);
        }
        if (SPAM_REPEAT.test(tScrub.clean)) {
          return jsonResp({ error: 'Rejected by anti-spam filter.' }, 422, origin);
        }

        const wcRaw = body.wilaya_code !== undefined && body.wilaya_code !== null ? parseInt(String(body.wilaya_code), 10) : null;
        const wilayaCode = wcRaw && wcRaw >= 1 && wcRaw <= 69 ? wcRaw : null;
        const contentHash = await sha256Hex(`${category}|${tScrub.clean}`);
        const id = `dzc_${crypto.randomUUID().replace(/-/g, '').slice(0, 14)}`;
        const now = new Date().toISOString();

        try {
          await env.DB.prepare(
            `INSERT INTO contributions
             (id, category, wilaya_code, script, text_clean, meaning_clean, content_hash, pii_redactions, status, consent_open_mit, created_at)
             VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', 1, ?)`
          )
            .bind(
              id,
              category,
              wilayaCode,
              detectScript(tScrub.clean),
              tScrub.clean,
              mScrub.clean,
              contentHash,
              tScrub.count + mScrub.count,
              now
            )
            .run();
        } catch (err) {
          if (String(err).includes('UNIQUE')) {
            return jsonResp({ status: 'duplicate', message: 'Already contributed — thank you!' }, 200, origin);
          }
          throw err;
        }

        return jsonResp(
          {
            status: 'accepted',
            id,
            wilaya_code: wilayaCode,
            pii_redactions: tScrub.count + mScrub.count,
            text_stored: tScrub.clean,
          },
          201,
          origin
        );
      }

      // 3) Submit A/B Battle Preference (DPO Pair)
      if (request.method === 'POST' && pathname === '/api/crowd/battle') {
        const body = await request.json().catch(() => null);
        if (!body || !body.prompt || !body.chosen || !body.rejected) {
          return jsonResp({ error: 'Missing prompt, chosen, or rejected' }, 400, origin);
        }
        const id = `dpo_${crypto.randomUUID().replace(/-/g, '').slice(0, 14)}`;
        const wcRaw = body.wilaya_code ? parseInt(String(body.wilaya_code), 10) : null;
        const wilayaCode = wcRaw && wcRaw >= 1 && wcRaw <= 69 ? wcRaw : null;
        await env.DB.prepare(
          `INSERT INTO battle_votes (id, quest_id, prompt, chosen, rejected, wilaya_code, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)`
        )
          .bind(
            id,
            String(body.quest_id || 'battle'),
            scrubPii(body.prompt).clean.slice(0, 400),
            scrubPii(body.chosen).clean.slice(0, 600),
            scrubPii(body.rejected).clean.slice(0, 600),
            wilayaCode,
            new Date().toISOString()
          )
          .run();
        return jsonResp({ status: 'accepted', id }, 201, origin);
      }

      // 4) Peer-Verification Feed
      if (request.method === 'GET' && pathname === '/api/crowd/feed') {
        const status = url.searchParams.get('status') || 'pending';
        const limit = Math.min(50, Math.max(1, parseInt(url.searchParams.get('limit') || '12', 10) || 12));
        const rows = await env.DB.prepare(
          `SELECT id, category, wilaya_code, script, text_clean, meaning_clean, status, votes_up, votes_down, created_at
           FROM contributions WHERE status = ? ORDER BY created_at DESC LIMIT ?`
        )
          .bind(status, limit)
          .all();
        return jsonResp({ count: (rows.results || []).length, items: rows.results || [] }, 200, origin);
      }

      // 5) Community Peer Vote (auto-verifies at net >= 2, rejects at net <= -2)
      if (request.method === 'POST' && pathname === '/api/crowd/vote') {
        const body = await request.json().catch(() => null);
        const id = String(body?.id || '').trim();
        const dir = String(body?.direction || body?.vote || '').toLowerCase();
        if (!id || !['up', 'down'].includes(dir)) {
          return jsonResp({ error: 'Provide id and direction (up|down)' }, 400, origin);
        }
        const col = dir === 'up' ? 'votes_up' : 'votes_down';
        await env.DB.prepare(`UPDATE contributions SET ${col} = ${col} + 1 WHERE id = ?`).bind(id).run();
        const row = await env.DB.prepare('SELECT votes_up, votes_down, status FROM contributions WHERE id = ?').bind(id).first();
        if (!row) return jsonResp({ error: 'Not found' }, 404, origin);

        const net = Number(row.votes_up) - Number(row.votes_down);
        let newStatus = row.status;
        if (net >= 2) newStatus = 'verified';
        else if (net <= -2) newStatus = 'rejected';
        if (newStatus !== row.status) {
          await env.DB.prepare('UPDATE contributions SET status = ? WHERE id = ?').bind(newStatus, id).run();
        }
        return jsonResp({ id, votes_up: row.votes_up, votes_down: row.votes_down, status: newStatus }, 200, origin);
      }

      // 6) Export Verified Training JSONL (Protected by ADMIN_EXPORT_KEY secret)
      if (request.method === 'GET' && pathname === '/api/crowd/export') {
        const key = request.headers.get('X-Admin-Key') || url.searchParams.get('key') || '';
        if (!env.ADMIN_EXPORT_KEY || key !== env.ADMIN_EXPORT_KEY) {
          return jsonResp({ error: 'Unauthorized export request' }, 401, origin);
        }
        const fmt = (url.searchParams.get('format') || 'sft').toLowerCase();
        const includeAll = url.searchParams.get('all') === '1';

        if (fmt === 'dpo') {
          const rows = await env.DB.prepare('SELECT prompt, chosen, rejected, wilaya_code FROM battle_votes ORDER BY created_at DESC LIMIT 10000').all();
          const lines = (rows.results || []).map((r) => JSON.stringify(r)).join('\n');
          return new Response(lines + '\n', {
            status: 200,
            headers: { ...corsHeaders(origin), 'Content-Type': 'application/x-ndjson; charset=utf-8' },
          });
        }

        const where = includeAll ? "status != 'rejected'" : "status = 'verified'";
        const rows = await env.DB.prepare(
          `SELECT id, category, wilaya_code, script, text_clean, meaning_clean, votes_up, created_at
           FROM contributions WHERE ${where} ORDER BY created_at DESC LIMIT 10000`
        ).all();

        const lines = (rows.results || [])
          .map((r) =>
            fmt === 'sft'
              ? JSON.stringify({
                  messages: [
                    { role: 'user', content: `اشرح بالدارجة الجزائرية (${r.category}): ${r.text_clean}` },
                    { role: 'assistant', content: r.meaning_clean },
                  ],
                  wilaya_code: r.wilaya_code,
                  source: 'dzcrowd_live',
                })
              : JSON.stringify(r)
          )
          .join('\n');

        return new Response(lines + '\n', {
          status: 200,
          headers: { ...corsHeaders(origin), 'Content-Type': 'application/x-ndjson; charset=utf-8' },
        });
      }

      return jsonResp({ error: 'Route not found' }, 404, origin);
    } catch (err) {
      return jsonResp({ error: 'Internal Worker error', detail: String(err) }, 500, origin);
    }
  },
};
