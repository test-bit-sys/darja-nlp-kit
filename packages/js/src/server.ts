/**
 * Zero-dependency HTTP Microservice Server for Algerian Darja NLP.
 * Ideal for n8n, Make.com, Flowise, local Docker containers, and webhooks.
 * Uses standard Node.js http module only.
 */

import http from 'http';
import { normalize } from './normalizer';
import { arabiziToArabic, arabicToArabizi } from './arabizi';
import { analyzeSentiment } from './sentiment';
import { analyzeEmotion } from './emotion';
import { profileCodeSwitching } from './codeswitch';
import { extractEntities, getWilayas, getWilayaByCode } from './entities';
import { extractNer, redactPii } from './ner';
import { darjaPhoneticKey, darjaSimilarity } from './phonetic';
import { extractQuantities, extractProductAttributes } from './quantities';
import { detectEscalation } from './escalation';
import { detectDialect } from './dialect';
import { identifyIntent } from './intent';
import {
  detectCulturalReferences,
  getCulturalData,
  getSlangData,
  getMemesData,
  getFrancoDarjaData,
  detectMemes,
  detectFrancoDarja,
} from './cultural';
import { respondToDarja, DialoguePersona, DialogueScript, DialogueStrategy } from './dialogue';
import { detectProfanity, censorProfanity } from './profanity';
import { buildAgentContext, formatAgentSystemPrompt } from './agent';
import { analyze as runPipelineAnalyze } from './pipeline';
import { searchAlgerianKnowledge } from './rag';
import {
  analyzeAlgerianSociety,
  getAlgerianHolidays,
  parseAlgerianRipCcp,
} from './society';
import {
  convertAlgerianCurrency,
  estimateAlgerianShipping,
  lookupAlgerianAdminGuide,
  resolveAlgerianCommune,
} from './tools_dz';
import { SentimentMode } from './types';

export interface ServerOptions {
  host?: string;
  port?: number;
}

function formatSocietyEntity(e: { code: string; nameAr: string; kind: string; matchedText: string; metadata: Record<string, any> }) {
  return {
    code: e.code,
    name_ar: e.nameAr,
    kind: e.kind,
    matched_text: e.matchedText,
    metadata: e.metadata,
  };
}

function formatPostalAccount(a: {
  kind: string;
  raw: string;
  normalized: string;
  ccpAccount: string;
  key?: string | null;
  isAlgeriePosteRip: boolean;
  isValidStructure: boolean;
  masked: string;
}) {
  return {
    kind: a.kind,
    raw: a.raw,
    normalized: a.normalized,
    ccp_account: a.ccpAccount,
    key: a.key ?? null,
    is_algerie_poste_rip: a.isAlgeriePosteRip,
    is_valid_structure: a.isValidStructure,
    masked: a.masked,
  };
}

export function startServer(options: ServerOptions = {}): http.Server {
  const host = options.host || '0.0.0.0';
  const port = options.port ?? 8080;

  const server = http.createServer((req, res) => {
    // Set CORS headers
    res.setHeader('Access-Control-Allow-Origin', '*');
    res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
    res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization');

    if (req.method === 'OPTIONS') {
      res.writeHead(204);
      res.end();
      return;
    }

    const urlObj = new URL(req.url || '/', `http://${req.headers.host || '127.0.0.1'}`);
    const pathname = urlObj.pathname.replace(/\/+$/, '');

    const sendJson = (data: unknown, statusCode = 200) => {
      res.writeHead(statusCode, { 'Content-Type': 'application/json; charset=utf-8' });
      res.end(JSON.stringify(data, null, 2));
    };

    const sendError = (msg: string, statusCode = 400) => {
      sendJson({ error: msg }, statusCode);
    };

    if (req.method === 'GET') {
      if (pathname === '' || pathname === '/api' || pathname === '/api/health') {
        sendJson({
          service: 'darja-nlp-kit',
          status: 'online',
          version: '1.0.0',
          endpoints: [
            'POST /api/analyze',
            'POST /api/batch',
            'POST /api/parse',
            'POST /api/intent',
            'POST /api/sentiment',
            'POST /api/dialect',
            'POST /api/escalation',
            'POST /api/quantities',
            'POST /api/culture',
            'POST /api/chat',
            'POST /api/moderate',
            'POST /api/memes',
            'POST /api/franco',
            'POST /api/normalize',
            'POST /api/arabizi',
            'POST /api/agent-context',
            'POST /api/rag',
            'POST /api/society',
            'POST /api/tools/shipping',
            'POST /api/tools/currency',
            'POST /api/tools/admin',
            'POST /api/tools/rip',
            'POST /api/tools/commune',
            'GET  /api/wilayas',
            'GET  /api/wilayas/:code',
            'GET  /api/culture',
            'GET  /api/holidays',
            'GET  /api/memes',
            'GET  /api/franco',
          ],
        });
        return;
      }

      if (pathname === '/api/culture') {
        const cData = getCulturalData();
        const sData = getSlangData();
        sendJson({
          service: 'darja-nlp-kit cultural knowledge engine',
          proverbs_count: (cData.proverbs || []).length,
          memes_count: (cData.memes_and_trends || []).length,
          landmarks_count: (cData.landmarks || []).length,
          gastronomy_count: (cData.gastronomy || []).length,
          slang_count: (sData.expressions || []).length,
        });
        return;
      }

      if (pathname === '/api/wilayas') {
        const wilayas = getWilayas();
        sendJson({
          count: wilayas.length,
          wilayas: wilayas.map((w) => ({
            code: w.code,
            code_str: w.code_str,
            name_ar: w.name_ar,
            name_fr: w.name_fr,
            communes_sample: w.communes_sample,
          })),
        });
        return;
      }

      if (pathname.startsWith('/api/wilayas/')) {
        const param = pathname.split('/').pop() || '';
        const codeNum = parseInt(param, 10);
        if (!isNaN(codeNum)) {
          const w = getWilayaByCode(codeNum);
          if (w) {
            sendJson({
              code: w.code,
              code_str: w.code_str,
              name_ar: w.name_ar,
              name_fr: w.name_fr,
              communes_sample: w.communes_sample,
              communes_fr_sample: w.communes_fr_sample,
            });
          } else {
            sendError(`Wilaya ${codeNum} not found (must be 1-69)`, 404);
          }
        } else {
          sendError('Invalid wilaya code (expected integer 1-69)', 400);
        }
        return;
      }

      if (pathname === '/api/holidays') {
        const mParam = urlObj.searchParams.get('month');
        const dParam = urlObj.searchParams.get('day');
        const m = mParam !== null && /^-?\d+$/.test(mParam) ? parseInt(mParam, 10) : undefined;
        const d = dParam !== null && /^-?\d+$/.test(dParam) ? parseInt(dParam, 10) : undefined;
        sendJson(getAlgerianHolidays(m, d));
        return;
      }

      if (pathname === '/api/memes') {
        sendJson(getMemesData());
        return;
      }

      if (pathname === '/api/franco') {
        sendJson(getFrancoDarjaData());
        return;
      }

      sendError('Endpoint not found', 404);
      return;
    }

    if (req.method === 'POST') {
      let bodyStr = '';
      req.on('data', (chunk) => {
        bodyStr += chunk;
      });

      req.on('end', () => {
        let body: Record<string, any> = {};
        if (bodyStr) {
          try {
            body = JSON.parse(bodyStr);
          } catch {
            sendError('Invalid JSON body in request', 400);
            return;
          }
        }

        if (pathname === '/api/batch') {
          if (!Array.isArray(body.texts)) {
            sendError("Field 'texts' (array of strings) is required in JSON body", 400);
            return;
          }
          const results = body.texts.map((t: unknown) =>
            runPipelineAnalyze(String(t), { tasks: body.tasks })
          );
          sendJson({ count: results.length, results });
          return;
        }

        if (pathname === '/api/rag') {
          const query = String(body.query || body.text || '').trim();
          if (!query) {
            sendError("Field 'query' or 'text' is required in JSON body", 400);
            return;
          }
          const hits = searchAlgerianKnowledge(query, Number(body.top_k || 3), body.category);
          sendJson({
            query,
            count: hits.length,
            results: hits.map((h) => ({
              id: h.docId,
              title: h.title,
              category: h.category,
              score: h.score,
              content: h.content,
              matched_terms: h.matchedTerms,
            })),
          });
          return;
        }

        if (pathname === '/api/tools/shipping') {
          const toW = body.to_wilaya ?? body.to;
          if (!toW) {
            sendError("Field 'to_wilaya' is required in JSON body", 400);
            return;
          }
          const resObj = estimateAlgerianShipping({
            toWilaya: toW,
            fromWilaya: body.from_wilaya ?? 16,
            mode: String(body.mode || 'home'),
            carrier: String(body.carrier || 'yalidine'),
            weightKg: Number(body.weight_kg ?? 1.0),
          });
          sendJson(resObj, resObj.error ? 400 : 200);
          return;
        }

        if (pathname === '/api/tools/currency') {
          const amt = body.amount_or_text ?? body.amount ?? body.text;
          if (amt === undefined || amt === null || amt === '') {
            sendError("Field 'amount_or_text', 'amount', or 'text' is required in JSON body", 400);
            return;
          }
          const resObj = convertAlgerianCurrency(amt);
          sendJson(resObj, resObj.error ? 400 : 200);
          return;
        }

        if (pathname === '/api/tools/admin') {
          const query = String(body.query || body.text || '').trim();
          if (!query) {
            sendError("Field 'query' or 'text' is required in JSON body", 400);
            return;
          }
          sendJson(lookupAlgerianAdminGuide(query, body.category, Number(body.top_k || 3)));
          return;
        }

        if (pathname === '/api/tools/commune') {
          const query = String(body.query || body.text || body.postal_code || '').trim();
          if (!query) {
            sendError("Field 'query' (or 'text' / 'postal_code') is required in JSON body", 400);
            return;
          }
          sendJson(resolveAlgerianCommune(query));
          return;
        }

        if (pathname === '/api/society') {
          const textArg = String(body.text || '').trim();
          if (!textArg) {
            sendError("Field 'text' is required in JSON body", 400);
            return;
          }
          const soc = analyzeAlgerianSociety(textArg, Boolean(body.mask_postal));
          sendJson({
            has_society_signals: soc.hasSocietySignals,
            tamazight_terms: soc.tamazightTerms.map((t) => ({
              term: t.term,
              latin: t.latin,
              variant: t.variant,
              meaning_ar: t.meaningAr,
              category: t.category,
              matched_text: t.matchedText,
            })),
            institutions: soc.institutions.map(formatSocietyEntity),
            universities: soc.universities.map(formatSocietyEntity),
            football_clubs: soc.footballClubs.map(formatSocietyEntity),
            postal_accounts: soc.postalAccounts.map(formatPostalAccount),
            scam_warning: soc.scamWarning,
            summary: soc.summary,
          });
          return;
        }

        if (pathname === '/api/tools/rip') {
          const textArg = String(body.text || '').trim();
          if (!textArg) {
            sendError("Field 'text' is required in JSON body", 400);
            return;
          }
          const rip = parseAlgerianRipCcp(textArg, Boolean(body.mask));
          sendJson({
            scam_warning: rip.scamWarning,
            accounts: rip.accounts.map(formatPostalAccount),
          });
          return;
        }

        const text = typeof body.text === 'string' ? body.text : '';
        if (!text && pathname !== '/api/agent-context') {
          sendError("Field 'text' is required in JSON body", 400);
          return;
        }

        if (pathname === '/api/analyze') {
          const persona = (body.persona || 'casual') as DialoguePersona;
          const sentimentMode = (body.sentiment_mode || body.sentimentMode || 'hybrid') as SentimentMode;
          const report = runPipelineAnalyze(text, {
            tasks: body.tasks,
            persona,
            sentimentMode,
          });
          sendJson(report);
          return;
        }

        if (pathname === '/api/parse') {
          const entities = extractEntities(text);
          const cult = detectCulturalReferences(text);
          sendJson({
            input: text,
            wilayas: entities.wilayas.map((w) => ({
              code: w.code,
              code_str: w.codeStr,
              name_ar: w.nameAr,
              name_fr: w.nameFr,
              matched_text: w.matchedText,
              commune: w.commune,
            })),
            prices: entities.prices.map((p) => ({
              raw: p.raw,
              amount: p.amount,
              currency: p.currency,
            })),
            phones: (entities.phones || []).map((ph) => ({
              raw: ph.raw,
              normalized: ph.normalized,
              operator: ph.operator,
              operator_label: ph.operatorLabel,
              formatted: ph.formatted,
              whatsapp_url: ph.whatsappUrl,
            })),
            payments: (entities.payments || []).map((p) => ({
              type: p.type,
              label: p.label,
              matched_text: p.matchedText,
            })),
            deliveries: (entities.deliveries || []).map((d) => ({
              company: d.company,
              label: d.label,
              matched_text: d.matchedText,
            })),
            delivery_mode: entities.deliveryMode
              ? {
                  mode: entities.deliveryMode.mode,
                  label: entities.deliveryMode.label,
                  matched_text: entities.deliveryMode.matchedText,
                }
              : null,
            quantities: (entities.quantities || []).map((q) => ({
              raw: q.raw,
              value: q.value,
              unit: q.unit,
            })),
            attributes: {
              colors: entities.attributes?.colors || [],
              sizes: entities.attributes?.sizes || [],
            },
            cultural: {
              has_cultural_reference: cult.hasCulturalReference,
              summary: cult.hasCulturalReference ? cult.culturalSummary : null,
            },
          });
          return;
        }

        if (pathname === '/api/intent') {
          const res = identifyIntent(text);
          sendJson({
            input: text,
            intent: res.intent,
            confidence: res.confidence,
            matched_keywords: res.matchedKeywords,
          });
          return;
        }

        if (pathname === '/api/sentiment') {
          const mode = (body.mode || 'hybrid') as SentimentMode;
          const res = analyzeSentiment(text, { mode });
          sendJson({
            input: text,
            label: res.label,
            score: res.score,
            method: res.method,
            probabilities: res.probabilities,
            positive_tokens: res.positiveTokens,
            negative_tokens: res.negativeTokens,
            negated: res.negated,
          });
          return;
        }

        if (pathname === '/api/dialect') {
          const res = detectDialect(text);
          sendJson({
            input: text,
            region: res.region,
            confidence: res.confidence,
            detected_markers: res.detectedMarkers,
          });
          return;
        }

        if (pathname === '/api/escalation') {
          const res = detectEscalation(text);
          sendJson({
            input: text,
            needs_escalation: res.needsEscalation,
            reason: res.reason,
            urgency: res.urgency,
            matched_triggers: res.matchedTriggers,
            guideline: res.guideline,
          });
          return;
        }

        if (pathname === '/api/quantities') {
          const quants = extractQuantities(text);
          const attrs = extractProductAttributes(text);
          sendJson({
            input: text,
            quantities: quants.map((q) => ({ raw: q.raw, value: q.value, unit: q.unit })),
            attributes: { colors: attrs.colors, sizes: attrs.sizes },
          });
          return;
        }

        if (pathname === '/api/culture' || pathname === '/api/cultural') {
          const cult = detectCulturalReferences(text);
          sendJson({
            input: text,
            has_cultural_reference: cult.hasCulturalReference,
            proverbs: cult.proverbs.map((p) => ({
              canonical_name: p.canonicalName,
              meaning: p.meaning,
              region: p.metadata?.region,
            })),
            memes_and_trends: cult.memesAndTrends.map((m) => ({
              canonical_name: m.canonicalName,
              meaning: m.meaning,
              tone: m.metadata?.tone,
            })),
            landmarks: cult.landmarks.map((l) => ({
              canonical_name: l.canonicalName,
              city: l.metadata?.city,
              wilaya_code: l.metadata?.wilaya_code,
              description: l.meaning,
            })),
            gastronomy: cult.gastronomy.map((g) => ({
              canonical_name: g.canonicalName,
              origin: g.metadata?.origin,
              category: g.metadata?.category,
            })),
            slang_expressions: cult.slangExpressions.map((s) => ({
              canonical_name: s.canonicalName,
              meaning: s.meaning,
              polarity: s.metadata?.polarity,
            })),
            cultural_summary: cult.culturalSummary,
          });
          return;
        }

        if (pathname === '/api/agent-context') {
          const storeName = body.store_name || body.storeName || 'Bazar El Djazair';
          const ctx = buildAgentContext(text, storeName);
          const systemPrompt = formatAgentSystemPrompt(ctx);
          sendJson({
            context: ctx,
            formatted_system_prompt: systemPrompt,
          });
          return;
        }

        if (pathname === '/api/normalize') {
          sendJson({ input: text, normalized: normalize(text) });
          return;
        }

        if (pathname === '/api/arabizi') {
          sendJson({ input: text, arabic: arabiziToArabic(text) });
          return;
        }

        if (pathname === '/api/chat') {
          const persona = (body.persona || 'casual') as DialoguePersona;
          const script = (body.script || 'auto') as DialogueScript;
          const strategy = (body.strategy || 'auto') as DialogueStrategy;
          const vary = Boolean(body.vary);
          const res = respondToDarja(text, { persona, script, strategy, vary });
          sendJson({
            input: text,
            reply: res.reply,
            intent: res.intent,
            script: res.script,
            confidence: res.confidence,
            matched_pattern: res.matchedPattern,
            source: res.source,
          });
          return;
        }

        if (pathname === '/api/moderate') {
          const mask = typeof body.mask === 'string' ? body.mask : '***';
          const res = detectProfanity(text);
          const censored = censorProfanity(text, mask);
          sendJson({
            input: text,
            is_profane: res.isProfane,
            severity: res.severity,
            matches: res.matches.map((m) => ({
              term: m.term,
              category: m.category,
              severity: m.severity,
              matched_text: m.matchedText,
            })),
            censored_text: censored,
          });
          return;
        }

        if (pathname === '/api/memes') {
          const memes = detectMemes(text);
          sendJson({
            input: text,
            memes: memes.map((m) => ({
              phrase: m.canonicalName,
              meaning: m.meaning,
              metadata: m.metadata,
            })),
          });
          return;
        }

        if (pathname === '/api/franco') {
          const matches = detectFrancoDarja(text);
          sendJson({
            input: text,
            matches,
          });
          return;
        }

        if (pathname === '/api/ner') {
          const res = extractNer(text, Array.isArray(body.labels) ? body.labels : undefined);
          const payload: Record<string, any> = { ...res };
          if (body.redact) payload.redacted_text = redactPii(text);
          sendJson(payload);
          return;
        }

        if (pathname === '/api/emotion') {
          sendJson(analyzeEmotion(text));
          return;
        }

        if (pathname === '/api/codeswitch') {
          sendJson(profileCodeSwitching(text));
          return;
        }

        if (pathname === '/api/phonetic') {
          const other = body.other ? String(body.other) : null;
          const out: Record<string, any> = { input: text, phonetic_key: darjaPhoneticKey(text) };
          if (other) {
            out.other = other;
            out.other_key = darjaPhoneticKey(other);
            out.similarity = darjaSimilarity(text, other);
          }
          sendJson(out);
          return;
        }

        if (pathname === '/api/to-arabizi') {
          sendJson({ input: text, arabizi: arabicToArabizi(text) });
          return;
        }

        sendError(`Endpoint '${pathname}' not found`, 404);
      });
      return;
    }

    sendError(`Method ${req.method} not allowed`, 405);
  });

  server.listen(port, host, () => {
    const bound = server.address();
    const activePort = typeof bound === 'object' && bound ? bound.port : port;
    console.log(`🚀 darja-nlp-kit Microservice running on http://${host}:${activePort}`);
    console.log(`📦 Ready for n8n, Make.com, webhooks, and local AI automations.`);
    console.log(`Endpoints:`);
    console.log(`  • GET  http://${host}:${activePort}/api/health`);
    console.log(`  • GET  http://${host}:${activePort}/api/wilayas`);
    console.log(`  • POST http://${host}:${activePort}/api/parse`);
    console.log(`  • POST http://${host}:${activePort}/api/intent`);
    console.log(`  • POST http://${host}:${activePort}/api/sentiment`);
    console.log(`  • POST http://${host}:${activePort}/api/dialect`);
    console.log(`  • POST http://${host}:${activePort}/api/escalation`);
    console.log(`  • POST http://${host}:${activePort}/api/agent-context`);
  });

  return server;
}
