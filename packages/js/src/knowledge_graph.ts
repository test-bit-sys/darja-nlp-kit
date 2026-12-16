/**
 * Algerian Sovereign Knowledge Graph, Law/Encyclopedia Engine, Morphological Verb Conjugator & Super-RAG.
 * Zero external runtime dependencies. Full parity with Python knowledge_graph.py.
 */
import * as fs from 'fs';
import * as path from 'path';
import { arabiziToArabic } from './arabizi';
import { getCommunesByWilaya } from './communes';
import { getCulturalData, lookupDarjaVerb } from './cultural';
import { extractEntities, getWilayaByCode, getWilayas } from './entities';
import { normalize } from './normalizer';
import { findAlgerianServices, findDeliveryStopdesks, lookupProcedure } from './procedures';
import { searchAlgerianKnowledge } from './rag';

const DATA_DIR = path.join(__dirname, '..', 'data');
let lawCache: Record<string, any> | null = null;
let encCache: Record<string, any> | null = null;

export function getLawData(): Record<string, any> {
  if (lawCache) return lawCache;
  const p = path.join(DATA_DIR, 'algerian_law.json');
  if (fs.existsSync(p)) {
    try {
      lawCache = JSON.parse(fs.readFileSync(p, 'utf-8'));
      return lawCache!;
    } catch {
      // fallback
    }
  }
  lawCache = { version: '1.0.0', domains: {}, count: 0, entries: [] };
  return lawCache;
}

export function getEncyclopediaData(): Record<string, any> {
  if (encCache) return encCache;
  const p = path.join(DATA_DIR, 'algerian_encyclopedia.json');
  if (fs.existsSync(p)) {
    try {
      encCache = JSON.parse(fs.readFileSync(p, 'utf-8'));
      return encCache!;
    } catch {
      // fallback
    }
  }
  encCache = {
    version: '1.0.0',
    counts: {},
    history_timeline: [],
    geography_economy: [],
    regional_equivalents: [],
    medical_darja: [],
  };
  return encCache;
}

function norm(text: unknown): string {
  return normalize(String(text ?? '')).toLowerCase().trim();
}

function tokens(text: string): string[] {
  const combo = `${norm(text)} ${norm(arabiziToArabic(text))}`;
  const seen = new Set<string>();
  const out: string[] = [];
  for (const tok of combo.split(/[^\w\u0600-\u06FF]+/)) {
    if (tok.length >= 2 && !seen.has(tok)) {
      seen.add(tok);
      out.push(tok);
    }
  }
  return out;
}

export function lookupAlgerianLaw(
  query: string,
  options: { topK?: number; domain?: string } = {},
): Record<string, any>[] {
  const topK = Math.max(1, options.topK ?? 5);
  let entries: Record<string, any>[] = getLawData().entries || [];
  if (options.domain) entries = entries.filter((e) => e.domain === options.domain);
  const qRaw = norm(query);
  if (!qRaw) return entries.slice(0, topK);

  const qAr = norm(arabiziToArabic(query));
  const toks = tokens(query);
  const scored: Array<[number, Record<string, any>]> = [];

  for (const e of entries) {
    let score = 0;
    const titleAr = norm(e.title_ar);
    const titleFr = norm(e.title_fr);
    const summary = norm(e.summary_ar);
    const darja = norm(e.darja_explanation);
    const kws: string[] = (e.keywords || []).map((k: string) => norm(k)).filter(Boolean);

    for (const kw of kws) {
      if (kw === qRaw || kw === qAr) score += 20;
      else if (qRaw.includes(kw) || qAr.includes(kw) || kw.includes(qRaw)) score += 10;
    }
    if (titleAr.includes(qRaw) || titleFr.includes(qRaw) || (qAr && titleAr.includes(qAr))) score += 14;
    for (const t of toks) {
      if (kws.some((kw) => kw.includes(t))) score += 4.5;
      if (titleAr.includes(t) || titleFr.includes(t)) score += 3.5;
      if (darja.includes(t) || summary.includes(t)) score += 1.5;
    }
    if (score > 0) scored.push([score, { ...e, match_score: Math.round(score * 100) / 100 }]);
  }

  scored.sort((a, b) => b[0] - a[0]);
  return scored.slice(0, topK).map((x) => x[1]);
}

export function searchAlgerianEncyclopedia(
  query: string,
  options: { section?: string; topK?: number } = {},
): Record<string, any>[] {
  const topK = Math.max(1, options.topK ?? 5);
  const enc = getEncyclopediaData();
  const validSecs = ['history_timeline', 'geography_economy', 'regional_equivalents', 'medical_darja', 'algerian_figures'];
  const secs = options.section && validSecs.includes(options.section) ? [options.section] : validSecs;
  const qRaw = norm(query);
  const qAr = norm(arabiziToArabic(query));
  const toks = tokens(query);
  const scored: Array<[number, Record<string, any>]> = [];

  for (const sec of secs) {
    for (const row of enc[sec] || []) {
      const blob = norm(
        Object.values(row)
          .filter((v) => v !== null && v !== undefined)
          .join(' '),
      );
      if (!qRaw) {
        scored.push([1, { section: sec, ...row }]);
        continue;
      }
      let score = 0;
      if (blob.includes(qRaw) || (qAr && blob.includes(qAr))) score += 12;
      for (const t of toks) {
        if (blob.includes(t)) score += 3;
      }
      if (score > 0) scored.push([score, { section: sec, match_score: Math.round(score * 100) / 100, ...row }]);
    }
  }

  scored.sort((a, b) => b[0] - a[0]);
  return scored.slice(0, topK).map((x) => x[1]);
}

export function translateRegionalDarja(query: string): Record<string, any>[] {
  return searchAlgerianEncyclopedia(query, { section: 'regional_equivalents', topK: 5 });
}

export function conjugateDarjaVerb(verb: string): Record<string, any> {
  const raw = String(verb || '').trim();
  if (!raw) return { error: 'Empty verb input' };

  const hits = lookupDarjaVerb(raw);
  const normRaw = norm(raw);
  let exact: any =
    hits.find((h) =>
      [norm(h.verb_ar), norm(h.arabizi), norm(h.present_ana), norm(h.msa_ar)].includes(normRaw),
    ) || hits[0];

  if (exact) {
    const basePast: string = exact.verb_ar;
    const presAna: string = exact.present_ana;
    const stemPres = presAna.startsWith('ن') && presAna.length > 2 ? presAna.slice(1) : presAna;
    const pastAna: string = exact.past_ana;
    const pastStem = pastAna.endsWith('ت') ? pastAna.slice(0, -1) : basePast;
    const isDef = basePast.endsWith('ا') || basePast.endsWith('ى');

    const present: Record<string, string> = {
      'أنا': presAna,
      'نتا': exact.present_nta || `ت${stemPres}`,
      'نتي': stemPres.endsWith('ي') ? `ت${stemPres}` : `ت${stemPres}ي`,
      'هو': `ي${stemPres}`,
      'هي': `ت${stemPres}`,
      'حنا': exact.present_hna || `ن${stemPres}و`,
      'نتوما': stemPres.endsWith('و') ? `ت${stemPres}` : `ت${stemPres}و`,
      'هوما': stemPres.endsWith('و') ? `ي${stemPres}` : `ي${stemPres}و`,
    };
    const past: Record<string, string> = {
      'أنا': pastAna,
      'نتا': pastAna,
      'نتي': `${pastStem}تي`,
      'هو': basePast,
      'هي': isDef ? `${basePast.slice(0, -1)}ات` : `${basePast}ت`,
      'حنا': `${pastStem}نا`,
      'نتوما': `${pastStem}تو`,
      'هوما': isDef ? `${basePast.slice(0, -1)}او` : `${basePast}و`,
    };
    const imp = String(exact.imperative || '');
    const negPres: Record<string, string> = {};
    const negPast: Record<string, string> = {};
    for (const [k, v] of Object.entries(present)) negPres[k] = `ما ${v}ش`;
    for (const [k, v] of Object.entries(past)) negPast[k] = `ما ${v}ش`;

    return {
      verb: basePast,
      source: 'curated_dictionary',
      arabizi: exact.arabizi,
      msa_ar: exact.msa_ar,
      fr: exact.fr,
      en: exact.en,
      example_darja: exact.example_darja,
      region_variants: exact.region_variants,
      past,
      present,
      imperative: {
        'نتا': imp,
        'نتي': imp.endsWith('ي') ? imp : `${imp}ي`,
        'نتوما': imp.endsWith('و') ? imp : `${imp}و`,
      },
      negation_present: negPres,
      negation_past: negPast,
    };
  }

  let v = /[A-Za-z]/.test(raw) ? arabiziToArabic(raw) : raw;
  v = v.replace(/[\u064B-\u065F\u0640]/g, '').trim();
  if (v.length < 2) return { error: `Verb too short: ${raw}` };

  const isDef = v.endsWith('ا') || v.endsWith('ى');
  const isHollow = v.length === 3 && v[1] === 'ا';
  let pastStem = v;
  let presStem = v;
  let impSg = v;

  if (isDef) {
    const r = v.slice(0, -1);
    pastStem = `${r}ي`;
    presStem = `${r}ي`;
    impSg = `${r}ي`;
  } else if (isHollow) {
    pastStem = `${v[0]}${v[2]}`;
    presStem = `${v[0]}و${v[2]}`;
    impSg = presStem;
  }

  const present: Record<string, string> = {
    'أنا': `ن${presStem}`,
    'نتا': `ت${presStem}`,
    'نتي': presStem.endsWith('ي') ? `ت${presStem}` : `ت${presStem}ي`,
    'هو': `ي${presStem}`,
    'هي': `ت${presStem}`,
    'حنا': isDef ? `ن${presStem.slice(0, -1)}و` : `ن${presStem}و`,
    'نتوما': isDef ? `ت${presStem.slice(0, -1)}و` : `ت${presStem}و`,
    'هوما': isDef ? `ي${presStem.slice(0, -1)}و` : `ي${presStem}و`,
  };
  const past: Record<string, string> = {
    'أنا': `${pastStem}ت`,
    'نتا': `${pastStem}ت`,
    'نتي': `${pastStem}تي`,
    'هو': v,
    'هي': isDef ? `${v.slice(0, -1)}ات` : `${v}ت`,
    'حنا': `${pastStem}نا`,
    'نتوما': `${pastStem}تو`,
    'هوما': isDef ? `${v.slice(0, -1)}او` : `${v}و`,
  };
  const negPres: Record<string, string> = {};
  const negPast: Record<string, string> = {};
  for (const [k, val] of Object.entries(present)) negPres[k] = `ما ${val}ش`;
  for (const [k, val] of Object.entries(past)) negPast[k] = `ما ${val}ش`;

  return {
    verb: v,
    source: 'morphological_rules',
    past,
    present,
    imperative: {
      'نتا': impSg,
      'نتي': impSg.endsWith('ي') ? impSg : `${impSg}ي`,
      'نتوما': isDef ? `${impSg.slice(0, -1)}و` : `${impSg}و`,
    },
    negation_present: negPres,
    negation_past: negPast,
  };
}

export function getWilayaProfile(wilayaQuery: number | string): Record<string, any> {
  let wilaya: any = null;
  if (typeof wilayaQuery === 'number' || /^\d+$/.test(String(wilayaQuery).trim())) {
    wilaya = getWilayaByCode(parseInt(String(wilayaQuery).trim(), 10));
  } else {
    const q = norm(wilayaQuery);
    const qAr = norm(arabiziToArabic(String(wilayaQuery)));
    for (const w of getWilayas()) {
      const cands = [w.name_ar, w.name_fr, (w as any).name_en, ...(w.aliases || [])].filter(Boolean);
      if (cands.some((c) => norm(c) === q || norm(c) === qAr || norm(c).includes(q))) {
        wilaya = w;
        break;
      }
    }
    if (!wilaya) {
      const ents = extractEntities(String(wilayaQuery));
      if (ents.wilayas.length) wilaya = getWilayaByCode(ents.wilayas[0].code);
    }
  }
  if (!wilaya) return { found: false, query: wilayaQuery };

  const code = Number(wilaya.code);
  const communes = getCommunesByWilaya(code);
  const landmarks = (getCulturalData().landmarks || []).filter((lm: any) => lm.wilaya_code === code);
  const stopdesks = findDeliveryStopdesks({ wilayaCode: code, limit: 50 });
  const universities = findAlgerianServices('higher_education', { wilayaCode: code, limit: 30 });
  const anem = findAlgerianServices('anem_agencies', { wilayaCode: code, limit: 30 });
  const airports = findAlgerianServices('airports', { wilayaCode: code, limit: 10 });
  const busStations = findAlgerianServices('bus_stations', { wilayaCode: code, limit: 10 });

  return {
    found: true,
    code,
    code_str: wilaya.code_str,
    name_ar: wilaya.name_ar,
    name_fr: wilaya.name_fr,
    name_en: wilaya.name_en,
    era: wilaya.era,
    phone_code: wilaya.phone_code,
    communes_count: communes.length,
    communes_sample: communes.slice(0, 10).map((c: any) => c.name_ar || c.commune_name || c.nameAr),
    counts: {
      communes: communes.length,
      landmarks: landmarks.length,
      delivery_stopdesks: stopdesks.length,
      universities: universities.length,
      anem_agencies: anem.length,
      airports: airports.length,
      bus_stations: busStations.length,
    },
    landmarks,
    delivery_stopdesks: stopdesks.slice(0, 10),
    universities,
    anem_agencies: anem.slice(0, 10),
    airports,
    bus_stations: busStations,
  };
}

export function unifiedAlgerianQuery(query: string, topK = 5): Record<string, any> {
  const q = String(query || '').trim();
  const ents = extractEntities(q.replace(/[؟?!.,،;:()]+/g, ' '));
  const detectedWilayas = ents.wilayas.map((w) => ({ code: w.code, name_ar: w.nameAr, name_fr: w.nameFr }));
  const wilayaProfile = ents.wilayas.length ? getWilayaProfile(ents.wilayas[0].code) : null;

  const procs = lookupProcedure(q, { topK: 3 });
  const laws = lookupAlgerianLaw(q, { topK: 3 });
  const enc = searchAlgerianEncyclopedia(q, { topK: 3 });
  const ragHits = searchAlgerianKnowledge(q, 3);
  const ussd = findAlgerianServices('emergency_and_ussd', { query: q, limit: 2 });
  const portals = findAlgerianServices('official_portals', { query: q, limit: 2 });
  const verbs = lookupDarjaVerb(q).slice(0, 2);

  // Weighted Reciprocal Rank Fusion (RRF, k=60)
  const rrfK = 60;
  const fused = new Map<string, Record<string, any>>();
  const addRanker = (weight: number, items: Record<string, any>[]) => {
    items.forEach((item, idx) => {
      const rank = idx + 1;
      const key = norm(item.title || '').slice(0, 80) || `${item.type}_${rank}`;
      let contrib = weight / (rrfK + rank);
      const rawS = Number(item.raw_score || 0);
      if (rawS >= 18) contrib *= 1.35;
      else if (rawS >= 10) contrib *= 1.15;
      const prev = fused.get(key);
      if (prev) {
        prev.score = Math.round((prev.score + contrib) * 1e6) / 1e6;
      } else {
        fused.set(key, { ...item, score: Math.round(contrib * 1e6) / 1e6 });
      }
    });
  };

  addRanker(
    1.45,
    procs.map((p) => ({
      type: 'procedure',
      raw_score: p.match_score || 0,
      title: p.title_ar,
      answer: p.darja_guide,
      documents_required: p.documents_required || [],
      portal: p.online_portal || null,
    })),
  );
  addRanker(
    1.4,
    laws.map((lw) => ({
      type: 'law',
      raw_score: lw.match_score || 0,
      title: lw.title_ar,
      reference: lw.legal_reference,
      answer: lw.darja_explanation,
      key_points: lw.key_points || [],
    })),
  );
  addRanker(
    1.25,
    enc.map((e) => {
      const sec = e.section;
      let title = e.title_ar || '';
      let answer = e.summary_ar || '';
      if (sec === 'regional_equivalents') {
        title = `مرادفات «${e.concept_ar}» عبر اللهجات الجزائرية`;
        answer = `العاصمة: ${e.center} | الغرب: ${e.west} | الشرق: ${e.east} | القبائل: ${e.kabyle} | الجنوب: ${e.south}`;
      } else if (sec === 'medical_darja') {
        title = `الدارجة الطبية: ${e.term_darja}`;
        answer = `${e.medical_ar} (${e.medical_fr}) — التخصص: ${e.specialty}. ${e.note}`;
      } else if (sec === 'algerian_figures') {
        title = `أعلام الجزائر: ${e.name_ar}`;
        answer = `${e.name_ar} (${e.era}): ${e.summary_ar}`;
      }
      return { type: `encyclopedia:${sec}`, raw_score: e.match_score || 0, title, answer };
    }),
  );
  addRanker(
    1.2,
    ragHits.map((h) => ({
      type: `rag:${h.category}`,
      raw_score: (h.score || 0) * 10,
      title: h.title,
      answer: h.metadata?.content_darja || h.snippet || h.content.slice(0, 280),
    })),
  );
  addRanker(
    1.3,
    ussd.map((u) => ({
      type: 'emergency_ussd',
      raw_score: 16,
      title: `${u.code} — ${u.name_ar}`,
      answer: `${u.provider}: ${u.notes} (${u.cost})`,
    })),
  );
  addRanker(
    0.95,
    portals.map((pt) => ({
      type: 'official_portal',
      raw_score: 8,
      title: pt.name_ar,
      answer: `${pt.ministry} — ${pt.url}`,
    })),
  );
  addRanker(
    1.1,
    verbs.map((v) => ({
      type: 'darja_verb',
      raw_score: 10,
      title: `الفعل الدارجي «${v.verb_ar}» (${v.msa_ar})`,
      answer: `الماضي: ${v.past_ana} | المضارع: ${v.present_ana} | الأمر: ${v.imperative} | النفي: ${v.negation_present}`,
    })),
  );

  const ranked = Array.from(fused.values()).sort((a, b) => Number(b.score || 0) - Number(a.score || 0));
  const topSources = ranked.slice(0, Math.max(1, topK));
  const topAnswer =
    topSources[0]?.answer ||
    (wilayaProfile?.found
      ? `ولاية ${wilayaProfile.name_ar} (${wilayaProfile.code_str}): ${wilayaProfile.counts.communes} بلدية، ${wilayaProfile.counts.delivery_stopdesks} مكتب توصيل، ${wilayaProfile.counts.universities} جامعة.`
      : '');

  return {
    query: q,
    ranking_algorithm: 'weighted_rrf',
    detected_wilayas: detectedWilayas,
    wilaya_profile: wilayaProfile?.found ? wilayaProfile : null,
    top_answer: topAnswer,
    sources: topSources,
  };
}
