/**
 * Zero-dependency Algerian Knowledge Lake & AI Data Factory interface for TypeScript/Node.js.
 *
 * Mirrors `darja_nlp.lake` in Python:
 *   - Reads the synced `lake_catalog.json` (or external `DARJA_LAKE_DIR/catalog.json`)
 *     for live Knowledge Lake & AI Training Data Factory statistics.
 *   - Provides `searchKnowledgeLake()` using Darja<->Official synonym expansion,
 *     Arabizi transliteration, DarjaPhonex phonetic matching, and Weighted RRF across
 *     all bundled Algerian knowledge domains (procedures, laws, encyclopedia, figures,
 *     services, wilayas, culture, society, and DarjaRAG).
 */
import * as fs from 'fs';
import * as path from 'path';
import { arabiziToArabic } from './arabizi';
import { normalize } from './normalizer';
import { darjaPhoneticKey } from './phonetic';
import { searchAlgerianKnowledge } from './rag';
import { lookupProcedure, findAlgerianServices } from './procedures';
import { lookupAlgerianLaw, searchAlgerianEncyclopedia } from './knowledge_graph';

export interface LakeHit {
  doc_id: string;
  title: string;
  title_alt: string;
  domain: string;
  subdomain: string;
  source: string;
  license: string;
  wilaya_code: number | null;
  commune: string;
  lang: string;
  quality_score: number;
  tier: string;
  score: number;
  snippet: string;
  content: string;
  metadata: Record<string, any>;
}

export interface LakeSearchOptions {
  topK?: number;
  domain?: string;
  wilayaCode?: number;
}

export interface LakeStats {
  available: boolean;
  engine: string;
  version: string;
  built_at: string;
  total_docs: number;
  db_size_mb: number;
  wilayas_covered: number;
  by_domain: Record<string, number>;
  ai_factory_summary: Record<string, any>;
  algorithms: Record<string, string>;
}

const DARJA_SYNONYM_MAP: Record<string, string[]> = {
  سبيطار: ['مستشفى', 'عيادة', 'hopital'],
  السبيطار: ['مستشفى', 'عيادة', 'hopital'],
  sbitar: ['مستشفى', 'عيادة', 'hopital'],
  فرماسي: ['صيدلية', 'pharmacie'],
  فارماسي: ['صيدلية', 'pharmacie'],
  farmaci: ['صيدلية', 'pharmacie'],
  بوسطا: ['بريد', 'poste', 'ccp'],
  بوسطة: ['بريد', 'poste', 'ccp'],
  bosta: ['بريد', 'poste', 'ccp'],
  دوا: ['دواء', 'medicament'],
  الدوا: ['دواء', 'medicament'],
  باسبور: ['جواز السفر', 'passeport'],
  لاكارط: ['بطاقة التعريف', 'cnib'],
  ليكول: ['مدرسة', 'جامعة', 'ecole'],
  لافاك: ['جامعة', 'كلية', 'universite'],
  ستاد: ['ملعب', 'كرة قدم', 'stade'],
  بنكة: ['بنك', 'مصرف', 'banque'],
  ريجيستر: ['السجل', 'التجاري', 'cnrc', 'commerce'],
  فريلانس: ['المقاول', 'الذاتي', 'anae', 'entrepreneur'],
  كراء: ['إيجار', 'عقد', 'سكن', 'location', 'bail'],
  ابارطومو: ['شقة', 'سكن', 'عقار', 'appartement'],
  سكنة: ['شقة', 'سكن', 'عقار', 'aadl'],
  سيطي: ['إقامة', 'جامعية', 'residence'],
  كونطابيليتي: ['محاسبة', 'comptable', 'scf'],
  لامبو: ['الضرائب', 'الجبائية', 'ifu', 'impot'],
  بيرمي: ['رخصة', 'السياقة', 'permis'],
};

let _catalogCache: Record<string, any> | null | undefined;

export function getLakeCatalog(): Record<string, any> {
  if (_catalogCache !== undefined) {
    return _catalogCache || {};
  }
  const candidates: string[] = [];
  if (process.env.DARJA_LAKE_DIR) {
    candidates.push(path.join(process.env.DARJA_LAKE_DIR, 'catalog.json'));
  }
  candidates.push(path.join(__dirname, '..', 'data', 'lake_catalog.json'));
  candidates.push(path.join(__dirname, '..', '..', '..', 'data', 'lake_catalog.json'));

  for (const p of candidates) {
    try {
      if (fs.existsSync(p)) {
        _catalogCache = JSON.parse(fs.readFileSync(p, 'utf-8'));
        return _catalogCache || {};
      }
    } catch {
      // ignore malformed candidate
    }
  }
  _catalogCache = {};
  return {};
}

export function getLakeStats(): LakeStats {
  const cat = getLakeCatalog();
  const kl = cat.knowledge_lake_summary || cat.knowledge_lake || {};
  const totalDocs = Number(kl.total_docs || 0);
  return {
    available: true,
    engine: 'TypeScript Zero-Dep RRF + Bundled Lake Catalog (DarjaPhonex + Synonym Expansion)',
    version: String(cat.version || '3.0.0'),
    built_at: String(cat.built_at || ''),
    total_docs: totalDocs,
    db_size_mb: Number(kl.db_size_mb || 0),
    wilayas_covered: 69,
    by_domain: (kl.by_domain as Record<string, number>) || {},
    ai_factory_summary: (cat.summary as Record<string, any>) || {},
    algorithms: (cat.algorithms as Record<string, string>) || {},
  };
}

function expandQuery(query: string): string {
  const parts: string[] = [query];
  if (/[a-zA-Z]/.test(query)) {
    const ar = arabiziToArabic(query);
    if (ar && ar !== query) parts.push(ar);
  }
  const norm = normalize(query).toLowerCase();
  for (const tok of norm.split(/\s+/)) {
    const syns = DARJA_SYNONYM_MAP[tok];
    if (syns) parts.push(...syns);
  }
  return parts.join(' ');
}

function mapCategoryToDomain(category: string): string {
  const c = (category || '').toLowerCase();
  if (c.includes('law') || c.includes('legal')) return 'law_legislation';
  if (c.includes('proc') || c.includes('admin') || c.includes('civil') || c.includes('guide')) return 'admin_procedures';
  if (c.includes('med') || c.includes('health')) return 'health_medicine';
  if (c.includes('hist') || c.includes('fig')) return 'history_biography';
  if (c.includes('cult') || c.includes('trad') || c.includes('proverb') || c.includes('gastro')) return 'culture_heritage';
  if (c.includes('tama') || c.includes('kab')) return 'tamazight_amazigh';
  if (c.includes('dialect') || c.includes('verb') || c.includes('slang')) return 'dialects_darja';
  if (c.includes('ecom') || c.includes('ship') || c.includes('cod') || c.includes('deliv')) return 'ecommerce_logistics';
  if (c.includes('eco') || c.includes('bank') || c.includes('tax') || c.includes('fin')) return 'economy_finance';
  if (c.includes('edu') || c.includes('uni')) return 'education_science';
  return 'geography_infra';
}

export function searchKnowledgeLake(query: string, options: LakeSearchOptions = {}): LakeHit[] {
  const q = (query || '').trim();
  if (!q) return [];
  const topK = Math.max(1, Math.min(50, options.topK ?? 8));
  const domainFilter = options.domain ? options.domain.toLowerCase().trim() : undefined;
  const wilayaFilter = options.wilayaCode !== undefined && options.wilayaCode !== null ? Number(options.wilayaCode) : undefined;
  const expanded = expandQuery(q);
  const qPhon = darjaPhoneticKey(q);

  const rrfScores = new Map<string, number>();
  const docs = new Map<string, LakeHit>();

  const addRanked = (list: LakeHit[], weight: number) => {
    list.forEach((hit, idx) => {
      if (domainFilter && hit.domain.toLowerCase() !== domainFilter) return;
      if (wilayaFilter && hit.wilaya_code !== null && hit.wilaya_code !== wilayaFilter) return;
      const contrib = weight / (60 + idx + 1);
      const prev = rrfScores.get(hit.doc_id) || 0;
      // Small phonetic bonus if phonetic keys intersect
      let bonus = 0;
      if (qPhon && qPhon.length >= 3 && darjaPhoneticKey(hit.title).includes(qPhon.slice(0, 4))) {
        bonus = 0.004;
      }
      rrfScores.set(hit.doc_id, prev + contrib + bonus);
      if (!docs.has(hit.doc_id)) docs.set(hit.doc_id, hit);
    });
  };

  // Channel 1: Core Procedures
  const procHits: LakeHit[] = lookupProcedure(expanded, { topK: 6 }).map((p: any) => ({
    doc_id: `core_proc_${p.id}`,
    title: String(p.title_ar || ''),
    title_alt: String(p.title_fr || ''),
    domain: 'admin_procedures',
    subdomain: String(p.category || 'procedure'),
    source: 'darja_nlp_procedures',
    license: 'MIT',
    wilaya_code: null,
    commune: '',
    lang: 'ar',
    quality_score: 0.99,
    tier: 'gold',
    score: 0,
    snippet: String(p.darja_guide || '').slice(0, 240),
    content: `${p.darja_guide || ''}\nالوثائق: ${(p.documents_required || []).join('، ')}`,
    metadata: { fees_dzd: p.fees_dzd, online_portal: p.online_portal, last_verified: p.last_verified },
  }));
  addRanked(procHits, 1.25);

  // Channel 2: Core Law
  const lawHits: LakeHit[] = lookupAlgerianLaw(expanded, { topK: 6 }).map((lw: any) => ({
    doc_id: `core_law_${lw.id}`,
    title: String(lw.title_ar || ''),
    title_alt: String(lw.title_fr || ''),
    domain: 'law_legislation',
    subdomain: String(lw.domain || 'law'),
    source: 'darja_nlp_law',
    license: 'MIT',
    wilaya_code: null,
    commune: '',
    lang: 'ar',
    quality_score: 0.99,
    tier: 'gold',
    score: 0,
    snippet: String(lw.darja_explanation || lw.summary_ar || '').slice(0, 240),
    content: `${lw.legal_reference || ''}\n${lw.summary_ar || ''}\n${lw.darja_explanation || ''}`,
    metadata: { legal_reference: lw.legal_reference, source_url: lw.source_url },
  }));
  addRanked(lawHits, 1.25);

  // Channel 3: Encyclopedia (History, Geo, Medical, Regional, Algerian Figures)
  const encRows = searchAlgerianEncyclopedia(expanded, { topK: 8 });
  const encHits: LakeHit[] = [];
  for (const row of encRows) {
    const sec = String(row.section || '');
    if (sec === 'history_timeline') {
      encHits.push({
        doc_id: `core_hist_${row.id}`,
        title: `${row.title_ar} (${row.year || ''})`,
        title_alt: String(row.period || ''),
        domain: 'history_biography',
        subdomain: 'history_timeline',
        source: 'darja_nlp_encyclopedia',
        license: 'MIT',
        wilaya_code: null,
        commune: '',
        lang: 'ar',
        quality_score: 0.97,
        tier: 'gold',
        score: 0,
        snippet: String(row.summary_ar || '').slice(0, 240),
        content: String(row.summary_ar || ''),
        metadata: { year: row.year },
      });
    } else if (sec === 'algerian_figures') {
      encHits.push({
        doc_id: `core_fig_${row.id}`,
        title: `${row.name_ar} (${row.era || ''})`,
        title_alt: String(row.name_fr || ''),
        domain: 'history_biography',
        subdomain: String(row.domain || 'biography'),
        source: 'darja_nlp_encyclopedia',
        license: 'MIT',
        wilaya_code: row.wilaya_code ? Number(row.wilaya_code) : null,
        commune: '',
        lang: 'ar',
        quality_score: 0.98,
        tier: 'gold',
        score: 0,
        snippet: String(row.summary_ar || '').slice(0, 240),
        content: `${row.name_ar} (${row.name_fr || ''}): ${row.summary_ar || ''}`,
        metadata: { era: row.era, domain: row.domain },
      });
    } else if (sec === 'geography_economy') {
      encHits.push({
        doc_id: `core_geo_${row.id}`,
        title: String(row.title_ar || ''),
        title_alt: String(row.topic || ''),
        domain: 'economy_finance',
        subdomain: 'geography_economy',
        source: 'darja_nlp_encyclopedia',
        license: 'MIT',
        wilaya_code: null,
        commune: '',
        lang: 'ar',
        quality_score: 0.96,
        tier: 'gold',
        score: 0,
        snippet: String(row.summary_ar || '').slice(0, 240),
        content: String(row.summary_ar || ''),
        metadata: { topic: row.topic },
      });
    } else if (sec === 'medical_darja') {
      encHits.push({
        doc_id: `core_med_${row.arabizi || row.term_darja}`,
        title: `${row.term_darja} — ${row.medical_ar}`,
        title_alt: String(row.medical_fr || ''),
        domain: 'health_medicine',
        subdomain: 'medical_darja',
        source: 'darja_nlp_encyclopedia',
        license: 'MIT',
        wilaya_code: null,
        commune: '',
        lang: 'ar',
        quality_score: 0.97,
        tier: 'gold',
        score: 0,
        snippet: `${row.medical_ar} (${row.medical_fr}) — ${row.note || ''}`.slice(0, 240),
        content: `${row.term_darja} -> ${row.medical_ar} (${row.medical_fr}) | ${row.specialty || ''} | ${row.note || ''}`,
        metadata: { specialty: row.specialty },
      });
    } else if (sec === 'regional_equivalents') {
      encHits.push({
        doc_id: `core_reg_${row.concept_ar}`,
        title: `مرادفات «${row.concept_ar}» في اللهجات الجزائرية`,
        title_alt: '',
        domain: 'dialects_darja',
        subdomain: 'regional_atlas',
        source: 'darja_nlp_encyclopedia',
        license: 'MIT',
        wilaya_code: null,
        commune: '',
        lang: 'ar',
        quality_score: 0.96,
        tier: 'gold',
        score: 0,
        snippet: `العاصمة: ${row.center} | الغرب: ${row.west} | الشرق: ${row.east} | القبائل: ${row.kabyle} | الجنوب: ${row.south}`,
        content: `المفهوم: ${row.concept_ar} | العاصمة: ${row.center} | الغرب: ${row.west} | الشرق: ${row.east} | الهضاب: ${row.highlands} | القبائل: ${row.kabyle} | الجنوب: ${row.south}`,
        metadata: {},
      });
    }
  }
  addRanked(encHits, 1.1);

  // Channel 4: DarjaRAG (BM25 over KB, culture, wilayas, dialogues, USSD, etc.)
  const ragHits: LakeHit[] = searchAlgerianKnowledge(expanded, 8).map((r) => ({
    doc_id: `rag_${r.docId}`,
    title: r.title,
    title_alt: r.category,
    domain: mapCategoryToDomain(r.category),
    subdomain: r.category,
    source: 'darja_nlp_rag',
    license: 'MIT',
    wilaya_code: null,
    commune: '',
    lang: 'ar',
    quality_score: 0.95,
    tier: 'gold',
    score: 0,
    snippet: r.content.slice(0, 240),
    content: r.content,
    metadata: { matched_terms: r.matchedTerms },
  }));
  addRanked(ragHits, 1.0);

  // Channel 5: Services / Delivery / USSD / Portals (if wilaya or service query)
  if (wilayaFilter) {
    const desks = findAlgerianServices('delivery_stopdesks', { wilayaCode: wilayaFilter, query: q, limit: 4 });
    const svcHits: LakeHit[] = desks.map((d: any, i: number) => ({
      doc_id: `svc_desk_${wilayaFilter}_${i}`,
      title: `${d.name || d.carrier || 'Stop-Desk'} (${d.carrier || ''})`,
      title_alt: String(d.commune || ''),
      domain: 'ecommerce_logistics',
      subdomain: 'delivery_stopdesk',
      source: 'darja_nlp_services',
      license: 'MIT',
      wilaya_code: wilayaFilter,
      commune: String(d.commune || ''),
      lang: 'latin_fr',
      quality_score: 0.94,
      tier: 'gold',
      score: 0,
      snippet: `${d.carrier || ''} — ${d.name || ''} (${d.commune || ''})`,
      content: `${d.carrier || ''} | ${d.name || ''} | ${d.commune || ''} | ${d.address || ''}`,
      metadata: d,
    }));
    addRanked(svcHits, 1.15);
  }

  return Array.from(rrfScores.entries())
    .sort((a, b) => b[1] - a[1])
    .slice(0, topK)
    .map(([id, sc]) => {
      const hit = docs.get(id)!;
      return { ...hit, score: Math.round(sc * 10000) / 10000 };
    });
}
