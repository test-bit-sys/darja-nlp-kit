/**
 * Zero-dependency resolver for all 1,541 Algerian communes & Algérie Poste postal codes.
 *
 * Backed by the committed `algerian_communes.json` lookup pack (merged from the
 * open-source geoalgeria + riadh2002 datasets). Resolves a commune by Arabic
 * name, French/ASCII name, or postal code to its wilaya, and scans free text for
 * commune mentions to enrich wilaya entity extraction.
 */
import * as fs from 'fs';
import * as path from 'path';

export interface CommuneMatch {
  wilayaCode: number;
  wilayaCodeStr: string;
  nameAr: string;
  nameFr: string;
  postalCode: string;
  daira: string;
  matchedText: string;
  matchedOn: string; // 'name_ar' | 'name_fr' | 'alias' | 'postal_code'
}

interface RawCommune {
  w: number;
  ws?: string;
  ar: string;
  fr: string;
  d?: string;
  pc?: string;
  alt?: string[];
}

const DATA_DIR = path.join(__dirname, '..', 'data', 'algerian_communes.json');

const ACCENT_MAP: Record<string, string> = {
  à: 'a', á: 'a', â: 'a', ä: 'a', ã: 'a',
  è: 'e', é: 'e', ê: 'e', ë: 'e',
  ì: 'i', í: 'i', î: 'i', ï: 'i',
  ò: 'o', ó: 'o', ô: 'o', ö: 'o', õ: 'o',
  ù: 'u', ú: 'u', û: 'u', ü: 'u',
  ç: 'c', ý: 'y', ÿ: 'y', ñ: 'n',
};

const AR_ELONG = /([\u0621-\u065F\u0670-\u06D3\u06FA-\u06FF])\1{2,}/g;
const LAT_ELONG = /([a-zA-Z])\1{2,}/g;
const AR_PUNCT_STRIP = /^[^\w\u0600-\u06FF]+|[^\w\u0600-\u06FF]+$/g;
const ADJECTIVE_COMMUNES = new Set(['جميله', 'سعيده', 'البيضاء', 'العاليه', 'العزيزيه']);
const GEO_CONTEXT_PREPS = new Set([
  'ولايه', 'بلديه', 'دائره', 'مدينه', 'في', 'من', 'الي', 'نحو',
  'توصيل', 'لتوصيل', 'التوصيل', 'ليفريزون', 'طريق', 'حي', 'سكان', 'ل', 'ف',
]);

export function normAr(text: string): string {
  return (text || '')
    .replace(/[أإآ]/g, 'ا')
    .replace(/ة/g, 'ه')
    .replace(/ى/g, 'ي')
    .replace(/\s+/g, ' ')
    .trim();
}

export function normLatin(text: string): string {
  const folded = (text || '').replace(/[àáâäãèéêëìíîïòóôöõùúûüçýÿñ]/g, (ch) => ACCENT_MAP[ch] || ch);
  return folded.replace(/'/g, ' ').replace(/-/g, ' ').trim().toLowerCase();
}

/** Strip a leading directional ل/لل clitic ('لباب' -> 'باب') unless native. */
function arToken(tok: string, nativeLam?: Set<string>): [string, boolean] {
  const clean = tok.replace(AR_PUNCT_STRIP, '');
  if (nativeLam && nativeLam.has(clean)) return [clean, false];
  if (clean.length >= 5 && clean.startsWith('لل')) return ['ال' + clean.slice(2), true];
  if (clean.length >= 4 && clean.startsWith('ل') && clean.length - 1 >= 3) return [clean.slice(1), true];
  return [clean, false];
}

function arabicTokens(text: string, nativeLam?: Set<string>): { tokens: string[]; lamFlags: boolean[] } {
  const folded = normAr(text).replace(AR_ELONG, '$1');
  const tokens: string[] = [];
  const lamFlags: boolean[] = [];
  for (const raw of folded.split(' ')) {
    if (!raw) continue;
    const [t, hadLam] = arToken(raw, nativeLam);
    if (t) {
      tokens.push(t);
      lamFlags.push(hadLam);
    }
  }
  return { tokens, lamFlags };
}

function latinTokens(text: string): string[] {
  const folded = normLatin(text).replace(LAT_ELONG, '$1');
  return folded.split(' ').filter(Boolean);
}

class CommuneIndex {
  public byAr = new Map<string, CommuneMatch[]>();
  public byLatin = new Map<string, CommuneMatch[]>();
  public byPostal = new Map<string, CommuneMatch>();
  public byWilaya = new Map<number, CommuneMatch[]>();
  public namesByWilaya = new Map<number, string[]>();
  public arKeys: Array<{ tokens: string[]; key: string; rec: CommuneMatch }> = [];
  public latKeys: Array<{ tokens: string[]; key: string; rec: CommuneMatch }> = [];
  public nativeLamTokens = new Set<string>();
  private loaded = false;

  private record(raw: RawCommune): CommuneMatch {
    const w = Number(raw.w);
    return {
      wilayaCode: w,
      wilayaCodeStr: String(raw.ws ?? String(w).padStart(2, '0')),
      nameAr: String(raw.ar || ''),
      nameFr: String(raw.fr || ''),
      postalCode: String(raw.pc || ''),
      daira: String(raw.d || ''),
      matchedText: '',
      matchedOn: '',
    };
  }

  ensure(): void {
    if (this.loaded) return;
    if (!fs.existsSync(DATA_DIR)) {
      this.loaded = true;
      return;
    }
    const data = JSON.parse(fs.readFileSync(DATA_DIR, 'utf-8'));
    for (const raw of (data.communes || []) as RawCommune[]) {
      const rec = this.record(raw);
      const arKey = normAr(rec.nameAr);
      if (arKey) {
        (this.byAr.get(arKey) || this.byAr.set(arKey, []).get(arKey)!).push(rec);
        const firstW = arKey.split(' ')[0];
        if (firstW && firstW.startsWith('ل')) this.nativeLamTokens.add(firstW);
      }
      if (rec.postalCode && !this.byPostal.has(rec.postalCode)) {
        this.byPostal.set(rec.postalCode, rec);
      }
      (this.byWilaya.get(rec.wilayaCode) || this.byWilaya.set(rec.wilayaCode, []).get(rec.wilayaCode)!).push(rec);

      const names: string[] = [];
      if (rec.nameAr) names.push(rec.nameAr);
      const latinForms = [rec.nameFr, ...(raw.alt || [])];
      for (const form of latinForms) {
        const key = normLatin(form);
        if (key) {
          (this.byLatin.get(key) || this.byLatin.set(key, []).get(key)!).push(rec);
        }
      }
      for (const form of latinForms) {
        if (form && !names.includes(form)) names.push(form);
      }
      const existing = this.namesByWilaya.get(rec.wilayaCode);
      if (existing) existing.push(...names);
      else this.namesByWilaya.set(rec.wilayaCode, [...names]);
    }

    for (const [key, recs] of this.byAr) {
      this.arKeys.push({ tokens: key.split(' '), key, rec: recs[0] });
    }
    for (const [key, recs] of this.byLatin) {
      const toks = key.split(' ');
      if (toks.length > 0 && toks.every((t) => t.length >= 2)) {
        this.latKeys.push({ tokens: toks, key, rec: recs[0] });
      }
    }
    const byLenDesc = (a: { tokens: string[]; key: string }, b: { tokens: string[]; key: string }) =>
      b.tokens.length - a.tokens.length || b.key.length - a.key.length;
    this.arKeys.sort(byLenDesc);
    this.latKeys.sort(byLenDesc);
    this.loaded = true;
  }
}

const index = new CommuneIndex();

function withMatched(rec: CommuneMatch, text: string, on: string): CommuneMatch {
  return { ...rec, matchedText: text, matchedOn: on };
}

function first(matches: CommuneMatch[], text: string, on: string): CommuneMatch {
  return withMatched(matches[0], text, on);
}

export function allCommunes(): CommuneMatch[] {
  index.ensure();
  const out: CommuneMatch[] = [];
  for (const code of [...index.byWilaya.keys()].sort((a, b) => a - b)) {
    out.push(...index.byWilaya.get(code)!);
  }
  return out;
}

export function getCommunesByWilaya(code: number | string): CommuneMatch[] {
  index.ensure();
  const num = typeof code === 'string' ? parseInt(code, 10) : code;
  if (isNaN(num)) return [];
  return [...(index.byWilaya.get(num) || [])];
}

export function communeNamesForWilaya(code: number | string): string[] {
  index.ensure();
  const num = typeof code === 'string' ? parseInt(code, 10) : code;
  if (isNaN(num)) return [];
  return [...(index.namesByWilaya.get(num) || [])];
}

export function resolveCommune(query: string): CommuneMatch | null {
  if (!query) return null;
  index.ensure();
  const raw = query.trim();

  const arKey = normAr(raw);
  const arHits = arKey ? index.byAr.get(arKey) : undefined;
  if (arHits && arHits.length > 0) return first(arHits, raw, 'name_ar');

  const latKey = normLatin(raw);
  const latHits = latKey ? index.byLatin.get(latKey) : undefined;
  if (latHits && latHits.length > 0) return first(latHits, raw, 'name_fr');

  const pc = raw.replace(/ /g, '');
  if (/^\d+$/.test(pc) && index.byPostal.has(pc)) return first([index.byPostal.get(pc)!], raw, 'postal_code');

  return null;
}

export function resolvePostalCode(query: string): CommuneMatch | null {
  if (!query) return null;
  index.ensure();
  const raw = String(query).trim();
  const pc = raw.replace(/ /g, '');
  if (/^\d+$/.test(pc)) {
    if (index.byPostal.has(pc)) return first([index.byPostal.get(pc)!], raw, 'postal_code');
    if (pc.length === 4) {
      const cand = index.byPostal.get('0' + pc);
      if (cand) return first([cand], raw, 'postal_code');
    }
  }
  return resolveCommune(raw);
}

function scan(
  tokens: string[],
  keys: Array<{ tokens: string[]; key: string; rec: CommuneMatch }>,
  on: 'name_ar' | 'name_fr',
  lamFlags?: boolean[],
): CommuneMatch[] {
  const used = new Set<number>();
  const found: Array<{ pos: number; match: CommuneMatch }> = [];
  const singleTokInput = tokens.length === 1;
  for (const { tokens: keyTokens, key, rec } of keys) {
    const L = keyTokens.length;
    if (L === 0 || L > tokens.length) continue;
    for (let i = 0; i <= tokens.length - L; i++) {
      let overlap = false;
      for (let j = 0; j < L; j++) {
        if (used.has(i + j)) { overlap = true; break; }
      }
      if (overlap) continue;
      let match = true;
      for (let j = 0; j < L; j++) {
        if (tokens[i + j] !== keyTokens[j]) { match = false; break; }
      }
      if (match) {
        if (on === 'name_ar' && L === 1 && ADJECTIVE_COMMUNES.has(key) && !singleTokInput) {
          const hasLam = Boolean(lamFlags && lamFlags[i]);
          const hasGeoPrev = i > 0 && GEO_CONTEXT_PREPS.has(tokens[i - 1]);
          if (!hasLam && !hasGeoPrev) continue;
        }
        for (let j = 0; j < L; j++) used.add(i + j);
        found.push({ pos: i, match: withMatched(rec, key, on) });
        break;
      }
    }
  }
  found.sort((a, b) => a.pos - b.pos);
  return found.map((f) => f.match);
}

export function extractCommunes(text: string): CommuneMatch[] {
  if (!text) return [];
  index.ensure();
  if (index.byAr.size === 0 && index.byLatin.size === 0) return [];

  const results: CommuneMatch[] = [];
  const seen = new Set<number>();

  const { tokens: arToks, lamFlags } = arabicTokens(text, index.nativeLamTokens);
  for (const m of scan(arToks, index.arKeys, 'name_ar', lamFlags)) {
    if (!seen.has(m.wilayaCode)) {
      seen.add(m.wilayaCode);
      results.push(m);
    }
  }

  if (/[a-zA-Z]/.test(text)) {
    for (const m of scan(latinTokens(text), index.latKeys, 'name_fr')) {
      if (!seen.has(m.wilayaCode)) {
        seen.add(m.wilayaCode);
        results.push(m);
      }
    }
  }

  return results;
}