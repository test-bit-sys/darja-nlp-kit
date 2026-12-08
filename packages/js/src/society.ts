/**
 * Algerian Society Engine: Tamazight glossary, institutions, universities, sports, holidays & RIP/CCP parsing.
 */
import * as fs from 'fs';
import * as path from 'path';
import { normalize } from './normalizer';

export interface TamazightMatch {
  term: string;
  latin: string;
  variant: string;
  meaningAr: string;
  category: string;
  matchedText: string;
}

export interface SocietyEntity {
  code: string;
  nameAr: string;
  kind: 'institution' | 'university' | 'football_club';
  matchedText: string;
  metadata: Record<string, any>;
}

export interface PostalAccountMatch {
  kind: 'RIP' | 'CCP';
  raw: string;
  normalized: string;
  ccpAccount: string;
  key?: string | null;
  isAlgeriePosteRip: boolean;
  isValidStructure: boolean;
  masked: string;
  expectedKey?: string | null;
  checksumValid?: boolean | null;
}

export function computeCcpKey(ccpAccount: string): string {
  const digits = String(ccpAccount || '').replace(/\D/g, '');
  if (!digits) return '00';
  const padded = digits.slice(-10).padStart(10, '0');
  let total = 0;
  for (let i = 0; i < 10; i++) {
    total += Number(padded[i]) * (13 - i);
  }
  return String(total % 100).padStart(2, '0');
}

export function computeRipKey(ccpAccount: string): string {
  const digits = String(ccpAccount || '').replace(/\D/g, '');
  if (!digits) return '97';
  const ccp10 = digits.slice(-10).padStart(10, '0');
  const rem = Number((BigInt(`00799999${ccp10}`) * 100n) % 97n);
  return String(97 - rem).padStart(2, '0');
}

export interface SocietyAnalysisResult {
  hasSocietySignals: boolean;
  tamazightTerms: TamazightMatch[];
  institutions: SocietyEntity[];
  universities: SocietyEntity[];
  footballClubs: SocietyEntity[];
  postalAccounts: PostalAccountMatch[];
  scamWarning: boolean;
  summary: string;
}

const RE_RIP_20 = /(?:^|[^\d])(007[\s\-]*99999(?:[\s\-]*\d){12})(?=$|[^\d])/g;
const RE_CCP_CL = /(?:ccp|سي\s*سي\s*بي|حساب\s*بريدي)\s*[:#\-]?\s*(\d{5,10})(?:\s*(?:cl[eé]|مفتاح|المفتاح|\/|\-)\s*(\d{1,2}))?/gi;
const SCAM_KEYWORDS = [
  'otp', 'كود سري', 'الرقم السري', 'كود التفعيل', 'mot de passe',
  'تحديث البطاقة', 'cliquez sur le lien', 'اضغط على الرابط',
];

let _societyCache: Record<string, any> | null = null;

export function getSocietyData(): Record<string, any> {
  if (_societyCache) return _societyCache;
  const dataPath = path.join(__dirname, '..', 'data', 'algerian_society.json');
  if (fs.existsSync(dataPath)) {
    _societyCache = JSON.parse(fs.readFileSync(dataPath, 'utf-8'));
  } else {
    _societyCache = {};
  }
  return _societyCache || {};
}

function escapeRegex(str: string): string {
  return str.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

function matchAlias(normText: string, rawLower: string, alias: string): string | null {
  if (!alias) return null;
  const low = alias.toLowerCase().trim();
  const normAlias = normalize(low);
  for (const [target, cand] of [[rawLower, low], [normText, normAlias]]) {
    if (!target.includes(cand)) continue;
    const escaped = escapeRegex(cand);
    const re = cand.length >= 4
      ? new RegExp(`(?:^|[^\\w\\u0600-\\u06FF])${escaped}(?=$|[^\\w\\u0600-\\u06FF])`, 'i')
      : new RegExp(`(?:^|\\s|[.,!?;:()])${escaped}(?=$|\\s|[.,!?;:()])`, 'i');
    if (re.test(target)) return alias;
  }
  return null;
}

export function detectTamazightTerms(text: string): TamazightMatch[] {
  if (!text) return [];
  const data = getSocietyData();
  const rawLow = text.toLowerCase();
  const normT = normalize(rawLow);
  const matches: TamazightMatch[] = [];
  const seen = new Set<string>();

  for (const item of data.tamazight_terms || []) {
    const termAr = String(item.term || '');
    const latin = String(item.latin || '');
    const hit = matchAlias(normT, rawLow, termAr) || matchAlias(normT, rawLow, latin);
    if (hit && !seen.has(termAr)) {
      seen.add(termAr);
      matches.push({
        term: termAr,
        latin,
        variant: String(item.variant || 'Tamazight'),
        meaningAr: String(item.meaning_ar || ''),
        category: String(item.category || 'general'),
        matchedText: hit,
      });
    }
  }
  return matches;
}

export function extractSocietyEntities(text: string): {
  institutions: SocietyEntity[];
  universities: SocietyEntity[];
  footballClubs: SocietyEntity[];
} {
  const out = {
    institutions: [] as SocietyEntity[],
    universities: [] as SocietyEntity[],
    footballClubs: [] as SocietyEntity[],
  };
  if (!text) return out;

  const data = getSocietyData();
  const rawLow = text.toLowerCase();
  const normT = normalize(rawLow);

  const mappings: Array<[string, keyof typeof out, SocietyEntity['kind']]> = [
    ['institutions', 'institutions', 'institution'],
    ['universities', 'universities', 'university'],
    ['football_clubs', 'footballClubs', 'football_club'],
  ];

  for (const [dataKey, outKey, kind] of mappings) {
    const seen = new Set<string>();
    for (const item of data[dataKey] || []) {
      const code = String(item.code || '');
      const aliases = [...(item.aliases || []), item.name_ar || ''];
      for (const alias of aliases) {
        const hit = matchAlias(normT, rawLow, String(alias));
        if (hit && !seen.has(code)) {
          seen.add(code);
          const meta: Record<string, any> = {};
          for (const [k, v] of Object.entries(item)) {
            if (!['code', 'name_ar', 'aliases'].includes(k)) meta[k] = v;
          }
          out[outKey].push({
            code,
            nameAr: String(item.name_ar || ''),
            kind,
            matchedText: hit,
            metadata: meta,
          });
          break;
        }
      }
    }
  }
  return out;
}

export function parseAlgerianRipCcp(text: string, mask = false): {
  accounts: PostalAccountMatch[];
  scamWarning: boolean;
} {
  if (!text) return { accounts: [], scamWarning: false };
  const accounts: PostalAccountMatch[] = [];
  const seen = new Set<string>();

  const ripRegex = new RegExp(RE_RIP_20.source, 'g');
  let rm: RegExpExecArray | null;
  while ((rm = ripRegex.exec(text)) !== null) {
    const rawRip = rm[1].trim();
    const digits = rawRip.replace(/[\s\-]/g, '');
    if (digits.length === 20 && digits.startsWith('00799999') && !seen.has(digits)) {
      seen.add(digits);
      const ccp10 = digits.slice(8, 18);
      const ripKey = digits.slice(18, 20);
      const expRipKey = computeRipKey(ccp10);
      accounts.push({
        kind: 'RIP',
        raw: rawRip,
        normalized: digits,
        ccpAccount: ccp10.replace(/^0+/, '') || '0',
        key: ripKey,
        isAlgeriePosteRip: true,
        isValidStructure: true,
        masked: mask ? `${digits.slice(0, 8)}******${digits.slice(14)}` : digits,
        expectedKey: expRipKey,
        checksumValid: ripKey === expRipKey,
      });
    }
  }

  const ccpRegex = new RegExp(RE_CCP_CL.source, 'gi');
  let cm: RegExpExecArray | null;
  while ((cm = ccpRegex.exec(text)) !== null) {
    const acct = cm[1];
    const cle = cm[2] ? cm[2].padStart(2, '0') : null;
    const expCcpKey = computeCcpKey(acct);
    const normCcp = cle ? `${acct}/${cle}` : acct;
    const stripped = acct.replace(/^0+/, '') || '0';
    if (!seen.has(acct) && !accounts.some((a) => a.ccpAccount === stripped)) {
      seen.add(acct);
      const maskedVal = mask
        ? (cle ? `***${acct.slice(-3)}/${cle}` : `***${acct.slice(-3)}`)
        : normCcp;
      accounts.push({
        kind: 'CCP',
        raw: cm[0].trim(),
        normalized: normCcp,
        ccpAccount: acct,
        key: cle,
        isAlgeriePosteRip: false,
        isValidStructure: acct.length >= 5 && acct.length <= 10,
        masked: maskedVal,
        expectedKey: expCcpKey,
        checksumValid: cle !== null ? cle === expCcpKey : null,
      });
    }
  }

  const low = text.toLowerCase();
  const hasPostalContext = accounts.length > 0 || low.includes('baridimob') || low.includes('بريدي موب');
  const scamWarning = hasPostalContext && SCAM_KEYWORDS.some((k) => low.includes(k));
  return { accounts, scamWarning };
}

export function getAlgerianHolidays(month?: number, day?: number): Record<string, any> {
  const data = getSocietyData();
  const fixed: Array<Record<string, any>> = data.fixed_holidays || [];
  const lunar: Array<Record<string, any>> = data.lunar_holidays_info || [];
  let matched: Record<string, any> | null = null;
  if (month !== undefined && day !== undefined) {
    matched = fixed.find((h) => h.month === month && h.day === day) || null;
  }
  return {
    matched_fixed_holiday: matched,
    fixed_holidays: fixed,
    lunar_holidays_info: lunar,
  };
}

export function analyzeAlgerianSociety(text: string, maskPostal = false): SocietyAnalysisResult {
  const tam = detectTamazightTerms(text);
  const ents = extractSocietyEntities(text);
  const ripInfo = parseAlgerianRipCcp(text, maskPostal);
  const postal = ripInfo.accounts;
  const scamWarn = ripInfo.scamWarning;

  const parts: string[] = [];
  if (tam.length > 0) parts.push('أمازيغية: ' + tam.map((t) => `${t.term} (${t.meaningAr})`).join('، '));
  if (ents.institutions.length > 0) parts.push('مؤسسات: ' + ents.institutions.map((i) => i.nameAr).join('، '));
  if (ents.universities.length > 0) parts.push('جامعات: ' + ents.universities.map((u) => u.nameAr).join('، '));
  if (ents.footballClubs.length > 0) parts.push('كرة القدم: ' + ents.footballClubs.map((c) => c.nameAr).join('، '));
  if (postal.length > 0) parts.push('حسابات بريدية: ' + postal.map((p) => `${p.kind}:${p.masked}`).join('، '));
  if (scamWarn) parts.push('تنبيه أمني: احتمال محاولة تصيد أو طلب رمز سري');

  const hasAny =
    tam.length > 0 ||
    ents.institutions.length > 0 ||
    ents.universities.length > 0 ||
    ents.footballClubs.length > 0 ||
    postal.length > 0 ||
    scamWarn;

  return {
    hasSocietySignals: hasAny,
    tamazightTerms: tam,
    institutions: ents.institutions,
    universities: ents.universities,
    footballClubs: ents.footballClubs,
    postalAccounts: postal,
    scamWarning: scamWarn,
    summary: parts.join(' | '),
  };
}
