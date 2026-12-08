/**
 * Algerian Administrative Procedures, Required Documents & Public Infrastructure Services.
 * Zero external runtime dependencies.
 */
import * as fs from 'fs';
import * as path from 'path';
import { normalize } from './normalizer';
import { arabiziToArabic } from './arabizi';

export type ServiceKind =
  | 'airports'
  | 'bus_stations'
  | 'higher_education'
  | 'delivery_carriers'
  | 'delivery_stopdesks'
  | 'anem_agencies'
  | 'banks'
  | 'emergency_and_ussd'
  | 'official_portals'
  | 'open_source_projects';

export const VALID_SERVICE_KINDS: ServiceKind[] = [
  'airports',
  'bus_stations',
  'higher_education',
  'delivery_carriers',
  'delivery_stopdesks',
  'anem_agencies',
  'banks',
  'emergency_and_ussd',
  'official_portals',
  'open_source_projects',
];

export interface AlgerianProcedure {
  id: string;
  category: string;
  category_ar: string;
  title_ar: string;
  title_fr: string;
  keywords: string[];
  where_to_apply: string;
  online_portal?: string | null;
  fees_dzd: string;
  estimated_time: string;
  documents_required: string[];
  steps: string[];
  darja_guide: string;
  pro_tips: string[];
  match_score?: number;
}

export interface RequiredDocumentsResult {
  found: boolean;
  query: string;
  id?: string;
  title_ar?: string;
  title_fr?: string;
  category?: string;
  category_ar?: string;
  where_to_apply?: string;
  online_portal?: string | null;
  fees_dzd?: string;
  estimated_time?: string;
  documents_required: string[];
  steps?: string[];
  darja_guide?: string;
  pro_tips?: string[];
  alternatives: Array<{ id: string; title_ar: string }>;
}

const DATA_DIR = path.join(__dirname, '..', 'data');
let proceduresCache: Record<string, any> | null = null;
let servicesCache: Record<string, any> | null = null;

export function getProceduresData(): Record<string, any> {
  if (proceduresCache) return proceduresCache;
  const p = path.join(DATA_DIR, 'algerian_procedures.json');
  if (fs.existsSync(p)) {
    try {
      proceduresCache = JSON.parse(fs.readFileSync(p, 'utf-8'));
      return proceduresCache!;
    } catch {
      // fallback
    }
  }
  proceduresCache = { version: '1.0.0', categories: {}, count: 0, procedures: [] };
  return proceduresCache;
}

export function getServicesData(): Record<string, any> {
  if (servicesCache) return servicesCache;
  const p = path.join(DATA_DIR, 'algerian_services.json');
  if (fs.existsSync(p)) {
    try {
      servicesCache = JSON.parse(fs.readFileSync(p, 'utf-8'));
      return servicesCache!;
    } catch {
      // fallback
    }
  }
  const fallback: Record<string, any> = { version: '1.0.0', counts: {} };
  for (const k of VALID_SERVICE_KINDS) fallback[k] = [];
  servicesCache = fallback;
  return servicesCache;
}

export function listProcedureCategories(): Record<string, string> {
  return { ...(getProceduresData().categories || {}) };
}

function norm(text: unknown): string {
  return normalize(String(text ?? '')).toLowerCase().trim();
}

function tokenizeQuery(text: string): string[] {
  const combined = `${norm(text)} ${norm(arabiziToArabic(text))}`;
  const seen = new Set<string>();
  const out: string[] = [];
  for (const tok of combined.split(/[^\w\u0600-\u06FF]+/)) {
    if (tok.length >= 2 && !seen.has(tok)) {
      seen.add(tok);
      out.push(tok);
    }
  }
  return out;
}

export function lookupProcedure(
  query: string,
  options: { topK?: number; category?: string } = {},
): AlgerianProcedure[] {
  const topK = Math.max(1, options.topK ?? 5);
  let procs: AlgerianProcedure[] = getProceduresData().procedures || [];
  if (options.category) {
    procs = procs.filter((p) => p.category === options.category);
  }
  const qRaw = norm(query);
  if (!qRaw) return procs.slice(0, topK);

  const qAr = norm(arabiziToArabic(query));
  const tokens = tokenizeQuery(query);
  const scored: Array<[number, AlgerianProcedure]> = [];

  for (const proc of procs) {
    let score = 0;
    const titleAr = norm(proc.title_ar);
    const titleFr = norm(proc.title_fr);
    const darja = norm(proc.darja_guide);
    const docsBlob = norm((proc.documents_required || []).join(' '));
    const kws = (proc.keywords || []).map((k) => norm(k)).filter(Boolean);

    for (const kw of kws) {
      if (kw === qRaw || kw === qAr) score += 20;
      else if (qRaw.includes(kw) || qAr.includes(kw) || kw.includes(qRaw)) score += 10;
    }
    if (titleAr.includes(qRaw) || titleFr.includes(qRaw) || (qAr && titleAr.includes(qAr))) {
      score += 14;
    }
    for (const tok of tokens) {
      if (kws.some((kw) => kw.includes(tok))) score += 4.5;
      if (titleAr.includes(tok) || titleFr.includes(tok)) score += 3.5;
      if (darja.includes(tok)) score += 1.5;
      if (docsBlob.includes(tok)) score += 1.0;
    }
    if (score > 0) {
      scored.push([score, { ...proc, match_score: Math.round(score * 100) / 100 }]);
    }
  }

  scored.sort((a, b) => b[0] - a[0]);
  return scored.slice(0, topK).map((x) => x[1]);
}

export function getRequiredDocuments(query: string): RequiredDocumentsResult {
  const matches = lookupProcedure(query, { topK: 3 });
  if (!matches.length) {
    return { found: false, query, documents_required: [], alternatives: [] };
  }
  const top = matches[0];
  return {
    found: true,
    query,
    id: top.id,
    title_ar: top.title_ar,
    title_fr: top.title_fr,
    category: top.category,
    category_ar: top.category_ar,
    where_to_apply: top.where_to_apply,
    online_portal: top.online_portal ?? null,
    fees_dzd: top.fees_dzd,
    estimated_time: top.estimated_time,
    documents_required: [...(top.documents_required || [])],
    steps: [...(top.steps || [])],
    darja_guide: top.darja_guide,
    pro_tips: [...(top.pro_tips || [])],
    alternatives: matches.slice(1).map((m) => ({ id: m.id, title_ar: m.title_ar })),
  };
}

export function findDeliveryStopdesks(
  options: { wilayaCode?: number; carrier?: string; query?: string; limit?: number } = {},
): Record<string, any>[] {
  const limit = Math.max(1, options.limit ?? 20);
  const desks: Record<string, any>[] = getServicesData().delivery_stopdesks || [];
  const cLow = options.carrier ? norm(options.carrier) : '';
  const qLow = options.query ? norm(options.query) : '';
  const out: Record<string, any>[] = [];

  for (const d of desks) {
    if (options.wilayaCode !== undefined && d.wilaya_code !== options.wilayaCode) continue;
    if (cLow && !norm(d.carrier).includes(cLow)) continue;
    if (qLow) {
      const blob = norm(`${d.name || ''} ${d.commune || ''} ${d.address || ''} ${d.carrier || ''}`);
      if (!blob.includes(qLow)) continue;
    }
    out.push(d);
    if (out.length >= limit) break;
  }
  return out;
}

export function findAlgerianServices(
  kind: ServiceKind,
  options: { wilayaCode?: number; query?: string; limit?: number } = {},
): Record<string, any>[] {
  if (!VALID_SERVICE_KINDS.includes(kind)) return [];
  const limit = Math.max(1, options.limit ?? 20);
  const items: Record<string, any>[] = getServicesData()[kind] || [];
  const qLow = options.query ? norm(options.query) : '';
  const qAr = options.query ? norm(arabiziToArabic(options.query)) : '';
  const out: Record<string, any>[] = [];

  for (const row of items) {
    if (options.wilayaCode !== undefined && 'wilaya_code' in row && row.wilaya_code !== options.wilayaCode) {
      continue;
    }
    if (qLow) {
      const blob = norm(
        Object.values(row)
          .filter((v) => v !== null && v !== undefined)
          .join(' '),
      );
      if (!blob.includes(qLow) && (!qAr || !blob.includes(qAr))) continue;
    }
    out.push(row);
    if (out.length >= limit) break;
  }
  return out;
}
