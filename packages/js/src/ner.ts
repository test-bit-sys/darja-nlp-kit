/**
 * Structured Algerian Named Entity Recognition (NER) & PII Redaction Engine.
 *
 * Extracts 10 Algerian entity types with character offsets:
 *   PERSON, LOCATION, ORGANIZATION, VEHICLE_PLATE, REAL_ESTATE,
 *   LAW_ARTICLE, POSTAL_ACCOUNT, PHONE, PRICE_DZD, QUANTITY.
 */
import * as fs from 'fs';
import * as path from 'path';
import { extractEntities, loadWilayas } from './entities';
import { computeCcpKey, computeRipKey } from './society';

export type NerLabel =
  | 'PERSON'
  | 'LOCATION'
  | 'ORGANIZATION'
  | 'VEHICLE_PLATE'
  | 'REAL_ESTATE'
  | 'LAW_ARTICLE'
  | 'POSTAL_ACCOUNT'
  | 'PHONE'
  | 'PRICE_DZD'
  | 'QUANTITY';

export interface NerEntity {
  text: string;
  label: NerLabel;
  start: number;
  end: number;
  value: string | number | null;
  confidence: number;
  metadata: Record<string, any>;
}

export interface NerResult {
  text: string;
  entities: NerEntity[];
  byType: Record<string, NerEntity[]>;
  counts: Record<string, number>;
}

const LABEL_PRIORITY: Record<string, number> = {
  POSTAL_ACCOUNT: 10,
  VEHICLE_PLATE: 9,
  LAW_ARTICLE: 8,
  PHONE: 7,
  PRICE_DZD: 6,
  REAL_ESTATE: 5,
  ORGANIZATION: 4,
  LOCATION: 3,
  PERSON: 2,
  QUANTITY: 1,
};

const PLATE_CATEGORY_MAP: Record<string, string> = {
  '1': 'Passenger Car (Tourisme)',
  '2': 'Heavy Truck (Camion)',
  '3': 'Utility Van (Camionnette)',
  '4': 'Bus / Coach',
  '5': 'Agricultural Tractor',
  '6': 'Trailer (Remorque)',
  '7': 'Special Vehicle',
  '8': 'Semi-Trailer',
  '9': 'Motorcycle',
};

const AR_NAME_PREF_FORMAL = new Set([
  'السيد', 'السيدة', 'الانسة', 'الآنسة', 'الاستاذ', 'الأستاذ', 'الاستاذة', 'الأستاذة',
  'الدكتور', 'الدكتورة', 'المهندس', 'المهندسة', 'الشيخ', 'الحاج', 'الحاجة', 'العم',
  'المدعو', 'المدعوة', 'المرحوم', 'المرحومة',
]);
const AR_NAME_PREF_INFORMAL = new Set(['خويا', 'اختي', 'أختي', 'سي', 'عمي', 'خالي', 'شيف']);
const LAT_NAME_PREF_FORMAL = new Set(['m.', 'mr', 'mr.', 'mme', 'mlle', 'dr', 'dr.', 'pr', 'pr.', 'me', 'maitre', 'cheikh', 'hadj']);
const LAT_NAME_PREF_INFORMAL = new Set(['si', 'khouya', 'khoya', 'khti', 'ammi', '3ami']);
const NAME_PARTICLES_AR = new Set(['بن', 'بنت', 'ولد', 'ابو', 'أبو', 'ايت', 'آيت', 'بني']);
const NAME_PARTICLES_LAT = new Set(['ben', 'bel', 'bou', 'ait', 'ouled', 'ould', 'el', 'al']);
const AR_PREPOSITIONS = new Set(['و', 'ل', 'ب', 'ف', 'ك']);

const RE_TOKEN = /[a-zA-Z0-9\u0600-\u06FFÀ-ÿ'.-]+/g;
const RE_TASHKEEL = /[\u064B-\u065F\u0670\u0640]/g;
const RE_PLATE = /(?:^|[^\d\w])(\d{4,6})\s*[-/\s]\s*(\d{2,3})\s*[-/\s]\s*(0[1-9]|[1-5][0-9]|6[0-9])(?=$|[^\d\w])/g;
const RE_ISO_DATE = /^(?:19|20)\d{2}[-/](?:0[1-9]|1[0-2])[-/](?:0[1-9]|[12]\d|3[01])$/;

const RE_RIP = /(?:^|[^\d])(00799999\d{12})(?=$|[^\d])/g;
const RE_CCP = /(?:^|[^\w\u0600-\u06FF]|[،؛؟])(?:(?:ccp|سي\s*سي\s*بي|حساب\s*بريدي)\s*[:#-]?\s*(\d{5,10})(?:\s*(?:cl[eé]|مفتاح|\/|-)\s*(\d{2}))?|(\d{6,9})\s*(?:cl[eé]|مفتاح)\s*(\d{2}))(?=$|[^\w\u0600-\u06FF]|[،؛؟])/gi;
const RE_ADMIN_ID = /(?:^|[^\w\u0600-\u06FF]|[،؛؟])(RIB|NIN|NIF|NIS|RC)\s*[:#-]?\s*([A-Z0-9][A-Z0-9\s-]{6,22}[A-Z0-9])(?=$|[^\w\u0600-\u06FF]|[،؛؟])/gi;

const RE_LAW_ARTICLE = /(?:^|[^\w\u0600-\u06FF]|[،؛؟])(?:المادة\s+\d+(?:\s*(?:مكرر|مكرر\s*\d+|bis|ter))?(?:\s+من\s+(?:قانون\s+(?:ال[\u0600-\u06FF]+|[\u0600-\u06FF]+)(?:\s+ال[\u0600-\u06FF]+)?|القانون\s+ال[\u0600-\u06FF]+|الدستور))?|(?:Article|Art\.?)\s+\d+(?:\s*(?:bis|ter|quater))?(?:\s+(?:du|de\s+la)\s+(?:Code\s+[A-Za-zÀ-ÿ-]+(?:\s+[A-Za-zÀ-ÿ-]+)?|Loi\s+[\w-]+))?|(?:المرسوم\s+(?:التنفيذي|الرئاسي)|الأمر|القانون)\s+رقم\s*\d{2,4}[-/]\d{1,4}|قانون\s+(?:الأسرة|العقوبات|المالية|العمل|المرور|الإجراءات\s+(?:المدنية|الجزائية)|الصفقات\s+العمومية)|القانون\s+(?:المدني|التجاري|الإداري|الأساسي)|Code\s+(?:de\s+la\s+Famille|P[eé]nal|Civil|du\s+Travail|de\s+Commerce)|الجريدة\s+الرسمية|Journal\s+Officiel)(?=$|[^\w\u0600-\u06FF]|[،؛؟])/gi;

const RE_REAL_ESTATE = /(?:^|[^\w\u0600-\u06FF]|[،؛؟])(?:(?:F[1-6]|T[1-6]|S\+[1-4]|إف\s*[1-6]|اف\s*[1-6])|\d+(?:[.,]\d+)?\s*(?:م²|م2|متر\s*مربع|m²|m2|هكتار|hectares?)|(?:طابق\s+(?:أرضي|اول|أول|ثاني|ثالث|رابع|خامس|\d+)|طوابق|RDC|rez-de-chauss[eé]e|\d+(?:er|e|[eè]me)\s+[eé]tage)|(?:شقة|فيلا|دوبلكس|استوديو|قطعة\s+أرض|محل\s+تجاري|سكن\s+(?:ترقوي|اجتماعي)|دفتر\s+عقاري|عقد\s+(?:ملكية|موثق)|رخصة\s+بناء|شهادة\s+مطابقة|تجزئة)|(?:appartement|villa|duplex|studio|terrain|local\s+commercial|hangar|livret\s+foncier|acte\s+notari[eé]|promotion\s+immobili[eè]re|LPA|LPP))(?=$|[^\w\u0600-\u06FF]|[،؛؟])/gi;

const RE_ORG_PREFIX_AR = /(?:^|[^\w\u0600-\u06FF]|[،؛؟])((?:وزارة|جامعة|بنك|مستشفى|مديرية|محكمة|مجلس\s+قضاء|شركة|مؤسسة)\s+[\u0600-\u06FF]{3,}(?:\s+(?:ال[\u0600-\u06FF]{3,}|[\u0600-\u06FF]{3,})){0,2})(?=$|[^\w\u0600-\u06FF]|[،؛؟])/g;
const RE_ORG_PREFIX_LAT = /(?:^|[^\w\u0600-\u06FF]|[،؛؟])((?:Minist[eè]re|Universit[eé]|Banque|Tribunal|Direction)\s+(?:de\s+l'|des\s+|de\s+|du\s+)?[A-Za-zÀ-ÿ'-]{3,}(?:\s+[A-Za-zÀ-ÿ'-]{3,}){0,2})(?=$|[^\w\u0600-\u06FF]|[،؛؟])/g;

interface NerResources {
  firstAr: Set<string>;
  ambigAr: Set<string>;
  firstLat: Set<string>;
  ambigLat: Set<string>;
  lastAr: Set<string>;
  lastLat: Set<string>;
  compoundFirstAr: Set<string>;
  compoundFirstLat: Set<string>;
  orgs: Array<{ pattern: RegExp; canonical: string; category: string }>;
  wilayaNorms: Set<string>;
}

let _lexCache: NerResources | null = null;

function normAr(s: string): string {
  return s
    .trim()
    .replace(RE_TASHKEEL, '')
    .replace(/[أإآ]/g, 'ا')
    .replace(/ة/g, 'ه')
    .replace(/ى/g, 'ي');
}

function stripArPrep(tok: string): string {
  const n = normAr(tok);
  if (n.length >= 4 && AR_PREPOSITIONS.has(n[0])) {
    return n.slice(1);
  }
  return n;
}

function escapeRegExp(s: string): string {
  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

function isWordOrArChar(ch: string): boolean {
  return /[\d\w\u0600-\u06FF]/.test(ch);
}

function trimSpanLeading(text: string, s: number, e: number): { txt: string; start: number; end: number } {
  while (s < e && !isWordOrArChar(text[s])) {
    s++;
  }
  while (e > s && /\s/.test(text[e - 1])) {
    e--;
  }
  return { txt: text.slice(s, e), start: s, end: e };
}

function loadNerResources(): NerResources {
  if (_lexCache) return _lexCache;
  const res: NerResources = {
    firstAr: new Set(),
    ambigAr: new Set(),
    firstLat: new Set(),
    ambigLat: new Set(),
    lastAr: new Set(),
    lastLat: new Set(),
    compoundFirstAr: new Set(),
    compoundFirstLat: new Set(),
    orgs: [],
    wilayaNorms: new Set(),
  };

  for (const w of loadWilayas()) {
    for (const nm of [w.name_ar, w.name_fr, ...(w.aliases || [])]) {
      if (nm) res.wilayaNorms.add(normAr(String(nm)).toLowerCase());
    }
  }

  const dataPath = path.join(__dirname, '..', 'data', 'algerian_names.json');
  if (fs.existsSync(dataPath)) {
    const data = JSON.parse(fs.readFileSync(dataPath, 'utf-8'));
    for (const w of data.first_names_ar || []) {
      const n = normAr(w);
      res.firstAr.add(n);
      if (n.includes(' ')) res.compoundFirstAr.add(n);
    }
    for (const w of data.ambiguous_first_names_ar || []) res.ambigAr.add(normAr(w));
    for (const w of data.first_names_lat || []) {
      const low = String(w).trim().toLowerCase();
      res.firstLat.add(low);
      if (low.includes(' ')) res.compoundFirstLat.add(low);
    }
    for (const w of data.ambiguous_first_names_lat || []) res.ambigLat.add(String(w).trim().toLowerCase());
    for (const w of data.surnames_ar || []) res.lastAr.add(normAr(w));
    for (const w of data.surnames_lat || []) res.lastLat.add(String(w).trim().toLowerCase());

    for (const item of data.organizations || []) {
      const canonical = item.canonical;
      const category = item.category || 'ORG';
      const aliases = [...(item.aliases || [])].sort((a: string, b: string) => b.length - a.length);
      for (const al of aliases) {
        const isShortAscii = al.length <= 4 && /^[\x00-\x7F]+$/.test(al);
        const patStr = isShortAscii ? escapeRegExp(al.toUpperCase()) : escapeRegExp(al);
        const flags = isShortAscii ? 'g' : 'gi';
        const arProclitic = !/^[\x00-\x7F]+$/.test(al) ? '(?:ل|ب|و|ك)?' : '';
        res.orgs.push({
          pattern: new RegExp(`(?:^|[^\\w\\u0600-\\u06FF]|[،؛؟])${arProclitic}(${patStr})(?=$|[^\\w\\u0600-\\u06FF]|[،؛؟])`, flags),
          canonical,
          category,
        });
      }
    }
  }

  _lexCache = res;
  return res;
}

function resolveOverlaps(cands: NerEntity[]): NerEntity[] {
  const ordered = [...cands].sort((a, b) => {
    const pDiff = (LABEL_PRIORITY[b.label] || 0) - (LABEL_PRIORITY[a.label] || 0);
    if (pDiff !== 0) return pDiff;
    const lenDiff = (b.end - b.start) - (a.end - a.start);
    if (lenDiff !== 0) return lenDiff;
    const cDiff = b.confidence - a.confidence;
    if (cDiff !== 0) return cDiff;
    return a.start - b.start;
  });

  const accepted: NerEntity[] = [];
  for (const cand of ordered) {
    if (cand.start >= cand.end) continue;
    const overlaps = accepted.some((a) => !(cand.end <= a.start || cand.start >= a.end));
    if (!overlaps) accepted.push(cand);
  }
  accepted.sort((a, b) => a.start - b.start || b.end - a.end);
  return accepted;
}

export function extractNer(text: string, labels?: NerLabel[] | string[]): NerResult {
  if (!text || !text.trim()) {
    return { text: text || '', entities: [], byType: {}, counts: {} };
  }

  const wanted = labels && labels.length > 0 ? new Set(labels.map((l) => l.toUpperCase())) : null;
  const want = (lbl: string) => !wanted || wanted.has(lbl);
  const res = loadNerResources();
  const wilayas = loadWilayas();
  const wilayaByCode = new Map(wilayas.map((w) => [w.code, w]));
  const cands: NerEntity[] = [];

  // 1. VEHICLE_PLATE
  if (want('VEHICLE_PLATE')) {
    const rx = new RegExp(RE_PLATE.source, 'g');
    let m: RegExpExecArray | null;
    while ((m = rx.exec(text)) !== null) {
      let s = m.index;
      const e = s + m[0].length;
      while (s < e && !/\d/.test(text[s])) s++;
      const plateTxt = text.slice(s, e);
      if (RE_ISO_DATE.test(plateTxt)) continue;
      const [, serial, mid, wStr] = m;
      const wCode = parseInt(wStr, 10);
      const yy = parseInt(mid.slice(-2), 10);
      if (!(yy <= 30 || yy >= 60)) continue;
      const year = yy <= 30 ? 2000 + yy : 1900 + yy;
      const cat = mid.length === 3 ? (PLATE_CATEGORY_MAP[mid[0]] || 'Vehicle') : 'Vehicle';
      const wInfo = wilayaByCode.get(wCode);
      cands.push({
        text: plateTxt,
        label: 'VEHICLE_PLATE',
        start: s,
        end: e,
        value: `${serial}-${mid}-${wStr}`,
        confidence: 0.95,
        metadata: {
          serial,
          year,
          category: cat,
          wilaya_code: wCode,
          wilaya_name_fr: wInfo?.name_fr ?? null,
          wilaya_name_ar: wInfo?.name_ar ?? null,
        },
      });
    }
  }

  // 2. POSTAL_ACCOUNT
  if (want('POSTAL_ACCOUNT')) {
    const rxRip = new RegExp(RE_RIP.source, 'g');
    let mRip: RegExpExecArray | null;
    while ((mRip = rxRip.exec(text)) !== null) {
      const ripStr = mRip[1];
      const start = text.indexOf(ripStr, mRip.index);
      const ccp10 = ripStr.slice(8, 18);
      const ripKey = ripStr.slice(18, 20);
      const expRip = computeRipKey(ccp10);
      cands.push({
        text: ripStr,
        label: 'POSTAL_ACCOUNT',
        start,
        end: start + ripStr.length,
        value: ripStr,
        confidence: ripKey === expRip ? 0.98 : 0.85,
        metadata: { kind: 'RIP_BARIDIMOB', expectedKey: expRip, checksumValid: ripKey === expRip },
      });
    }

    const rxCcp = new RegExp(RE_CCP.source, 'gi');
    let mCcp: RegExpExecArray | null;
    while ((mCcp = rxCcp.exec(text)) !== null) {
      const span = trimSpanLeading(text, mCcp.index, mCcp.index + mCcp[0].length);
      const acct = mCcp[1] || mCcp[3];
      const cle = mCcp[2] || mCcp[4] || null;
      const expCcp = computeCcpKey(acct);
      const cleNorm = cle ? cle.padStart(2, '0') : null;
      cands.push({
        text: span.txt,
        label: 'POSTAL_ACCOUNT',
        start: span.start,
        end: span.end,
        value: cle ? `${acct}/${cle}` : acct,
        confidence: cleNorm === null || cleNorm === expCcp ? 0.95 : 0.82,
        metadata: {
          kind: 'CCP',
          account: acct,
          cle,
          expectedKey: expCcp,
          checksumValid: cleNorm !== null ? cleNorm === expCcp : null,
        },
      });
    }

    const rxId = new RegExp(RE_ADMIN_ID.source, 'gi');
    let mId: RegExpExecArray | null;
    while ((mId = rxId.exec(text)) !== null) {
      const span = trimSpanLeading(text, mId.index, mId.index + mId[0].length);
      cands.push({
        text: span.txt,
        label: 'POSTAL_ACCOUNT',
        start: span.start,
        end: span.end,
        value: mId[2].replace(/\s+/g, ''),
        confidence: 0.92,
        metadata: { kind: mId[1].toUpperCase() },
      });
    }
  }

  // 3. LAW_ARTICLE
  if (want('LAW_ARTICLE')) {
    const rx = new RegExp(RE_LAW_ARTICLE.source, 'gi');
    let m: RegExpExecArray | null;
    while ((m = rx.exec(text)) !== null) {
      const span = trimSpanLeading(text, m.index, m.index + m[0].length);
      cands.push({
        text: span.txt,
        label: 'LAW_ARTICLE',
        start: span.start,
        end: span.end,
        value: span.txt,
        confidence: 0.92,
        metadata: { domain: 'ALGERIAN_LAW' },
      });
    }
  }

  // 4. REAL_ESTATE
  if (want('REAL_ESTATE')) {
    const rx = new RegExp(RE_REAL_ESTATE.source, 'gi');
    let m: RegExpExecArray | null;
    while ((m = rx.exec(text)) !== null) {
      const span = trimSpanLeading(text, m.index, m.index + m[0].length);
      const val = /^(?:f[1-6]|t[1-6]|s\+[1-4]|rdc|lpa|lpp)$/i.test(span.txt) ? span.txt.toUpperCase() : span.txt;
      cands.push({
        text: span.txt,
        label: 'REAL_ESTATE',
        start: span.start,
        end: span.end,
        value: val,
        confidence: 0.89,
        metadata: { domain: 'REAL_ESTATE' },
      });
    }
  }

  // 5. ORGANIZATION
  if (want('ORGANIZATION')) {
    for (const org of res.orgs) {
      const rx = new RegExp(org.pattern.source, org.pattern.flags);
      let m: RegExpExecArray | null;
      while ((m = rx.exec(text)) !== null) {
        const grp = m[1] || m[0];
        const idx = text.indexOf(grp, m.index);
        if (idx >= 0) {
          cands.push({
            text: grp,
            label: 'ORGANIZATION',
            start: idx,
            end: idx + grp.length,
            value: org.canonical,
            confidence: 0.93,
            metadata: { category: org.category },
          });
        }
      }
    }
    for (const pat of [RE_ORG_PREFIX_AR, RE_ORG_PREFIX_LAT]) {
      const rx = new RegExp(pat.source, 'g');
      let m: RegExpExecArray | null;
      while ((m = rx.exec(text)) !== null) {
        const grp = m[1];
        const idx = text.indexOf(grp, m.index);
        if (idx >= 0) {
          cands.push({
            text: grp,
            label: 'ORGANIZATION',
            start: idx,
            end: idx + grp.length,
            value: grp,
            confidence: 0.84,
            metadata: { category: 'INSTITUTION' },
          });
        }
      }
    }
  }

  // 6. PHONE, PRICE_DZD, LOCATION, QUANTITY via extractEntities
  const baseEnt = extractEntities(text);
  if (want('PHONE')) {
    for (const ph of baseEnt.phones || []) {
      const idx = text.indexOf(ph.raw);
      if (idx >= 0) {
        cands.push({
          text: ph.raw,
          label: 'PHONE',
          start: idx,
          end: idx + ph.raw.length,
          value: ph.normalized,
          confidence: 0.97,
          metadata: { operator: ph.operator, operator_label: ph.operatorLabel },
        });
      }
    }
  }

  if (want('PRICE_DZD')) {
    const usedSpans: Array<[number, number]> = [];
    for (const pr of baseEnt.prices || []) {
      if (!pr.raw) continue;
      let searchFrom = 0;
      while (true) {
        let idx = text.indexOf(pr.raw, searchFrom);
        if (idx < 0) idx = text.toLowerCase().indexOf(pr.raw.toLowerCase(), searchFrom);
        if (idx < 0) break;
        const s = idx;
        const e = idx + pr.raw.length;
        if (!usedSpans.some(([us, ue]) => !(e <= us || s >= ue))) {
          usedSpans.push([s, e]);
          cands.push({
            text: text.slice(s, e),
            label: 'PRICE_DZD',
            start: s,
            end: e,
            value: pr.amount,
            confidence: 0.94,
            metadata: { currency: 'DZD' },
          });
          break;
        }
        searchFrom = idx + 1;
      }
    }
  }

  if (want('LOCATION')) {
    for (const w of baseEnt.wilayas || []) {
      const terms = [w.matchedText, w.commune, w.nameAr, w.nameFr];
      for (const term of terms) {
        if (!term || term.length < 3) continue;
        let mLoc = new RegExp(`(?:^|[^\\w\\u0600-\\u06FF]|[،؛؟])(${escapeRegExp(term)})(?=$|[^\\w\\u0600-\\u06FF]|[،؛؟])`, 'i').exec(text);
        if (!mLoc && /[\u0600-\u06FF]/.test(term)) {
          mLoc = new RegExp(escapeRegExp(term), 'i').exec(text);
        }
        if (mLoc) {
          const matchedLoc = mLoc[1] ?? mLoc[0];
          const startLoc = text.indexOf(matchedLoc, mLoc.index);
          cands.push({
            text: matchedLoc,
            label: 'LOCATION',
            start: startLoc,
            end: startLoc + matchedLoc.length,
            value: `${w.nameFr} (${w.codeStr})`,
            confidence: 0.91,
            metadata: {
              wilaya_code: w.code,
              wilaya_code_str: w.codeStr,
              name_ar: w.nameAr,
              name_fr: w.nameFr,
              commune: w.commune,
            },
          });
          break;
        }
      }
    }
  }

  if (want('QUANTITY')) {
    for (const q of baseEnt.quantities || []) {
      const mQ = new RegExp(escapeRegExp(q.raw), 'i').exec(text);
      if (mQ) {
        cands.push({
          text: mQ[0],
          label: 'QUANTITY',
          start: mQ.index,
          end: mQ.index + mQ[0].length,
          value: q.value,
          confidence: 0.86,
          metadata: { unit: q.unit },
        });
      }
    }
  }

  // 7. PERSON
  if (want('PERSON')) {
    const tokMatches: Array<{ raw: string; start: number; end: number }> = [];
    const tokRx = new RegExp(RE_TOKEN.source, 'g');
    let tm: RegExpExecArray | null;
    while ((tm = tokRx.exec(text)) !== null) {
      tokMatches.push({ raw: tm[0], start: tm.index, end: tm.index + tm[0].length });
    }
    const isUpperFirst = (s: string) => s.length > 0 && s[0] === s[0].toUpperCase() && s[0] !== s[0].toLowerCase();
    const isArabicFirst = (s: string) => s.length > 0 && s[0] >= '\u0600' && s[0] <= '\u06FF';

    let i = 0;
    const n = tokMatches.length;
    while (i < n) {
      const m0 = tokMatches[i];
      const raw0 = m0.raw;
      const low0 = raw0.toLowerCase().replace(/\.$/, '');
      const ar0 = stripArPrep(raw0);

      const isFormalTitle = AR_NAME_PREF_FORMAL.has(raw0) || AR_NAME_PREF_FORMAL.has(ar0) || LAT_NAME_PREF_FORMAL.has(raw0.toLowerCase()) || LAT_NAME_PREF_FORMAL.has(low0);
      const isInformalTitle = AR_NAME_PREF_INFORMAL.has(raw0) || LAT_NAME_PREF_INFORMAL.has(raw0.toLowerCase());

      if ((isFormalTitle || isInformalTitle) && i + 1 < n) {
        const j = i + 1;
        const raw1 = tokMatches[j].raw;
        const ar1 = normAr(raw1);
        const low1 = raw1.toLowerCase();
        const isKnown1 = res.firstAr.has(ar1) || res.ambigAr.has(ar1) || res.lastAr.has(ar1)
          || res.firstLat.has(low1) || res.ambigLat.has(low1) || res.lastLat.has(low1);
        const isCap1 = raw1.length >= 3 && isUpperFirst(raw1) && !res.wilayaNorms.has(low1);
        const isArCand = isArabicFirst(raw1) && ar1.length >= 3 && !res.wilayaNorms.has(ar1);

        if ((isFormalTitle && (isKnown1 || isCap1 || isArCand)) || (isInformalTitle && isKnown1)) {
          let endIdx = j;
          if (j + 1 < n) {
            const raw2 = tokMatches[j + 1].raw;
            const ar2 = normAr(raw2);
            const low2 = raw2.toLowerCase();
            if (NAME_PARTICLES_AR.has(ar2) || NAME_PARTICLES_LAT.has(low2)) {
              if (j + 2 < n) endIdx = j + 2;
            } else if (
              res.lastAr.has(ar2) || res.firstAr.has(ar2)
              || res.lastLat.has(low2) || res.firstLat.has(low2)
              || (isFormalTitle && isUpperFirst(raw2) && !res.wilayaNorms.has(low2))
            ) {
              endIdx = j + 1;
            }
          }
          const s = tokMatches[j].start;
          const e = tokMatches[endIdx].end;
          cands.push({
            text: text.slice(s, e),
            label: 'PERSON',
            start: s,
            end: e,
            value: text.slice(s, e),
            confidence: 0.92,
            metadata: { titled: true, title: raw0 },
          });
          i = endIdx + 1;
          continue;
        }
      }

      let matchedCompound = false;
      if (i + 2 < n) {
        const raw1 = tokMatches[i + 1].raw;
        const raw2 = tokMatches[i + 2].raw;
        const ar1 = normAr(raw1);
        const ar2 = normAr(raw2);
        const low0p = raw0.toLowerCase();
        const low1 = raw1.toLowerCase();
        const low2 = raw2.toLowerCase();
        const isFirst0 = res.firstAr.has(ar0) || res.ambigAr.has(ar0) || res.firstLat.has(low0p) || res.ambigLat.has(low0p);

        const condParticle = isFirst0 && (NAME_PARTICLES_AR.has(ar1) || NAME_PARTICLES_LAT.has(low1))
          && (res.lastAr.has(ar2) || res.lastLat.has(low2) || isUpperFirst(raw2) || isArabicFirst(raw2));
        const condCompAr = res.compoundFirstAr.has(`${ar0} ${ar1}`) && res.lastAr.has(ar2);
        const condCompLat = res.compoundFirstLat.has(`${low0p} ${low1}`) && res.lastLat.has(low2);

        if (condParticle || condCompAr || condCompLat) {
          const prepOff = raw0.length >= 4 && normAr(raw0) !== ar0 ? 1 : 0;
          const s = m0.start + prepOff;
          const e = tokMatches[i + 2].end;
          cands.push({
            text: text.slice(s, e),
            label: 'PERSON',
            start: s,
            end: e,
            value: text.slice(s, e),
            confidence: 0.94,
            metadata: { pattern: 'COMPOUND_FULL_NAME' },
          });
          i += 3;
          matchedCompound = true;
          continue;
        }
      }

      if (!matchedCompound && i + 1 < n) {
        const raw1 = tokMatches[i + 1].raw;
        const ar1 = normAr(raw1);
        const low0p = raw0.toLowerCase();
        const low1 = raw1.toLowerCase();
        const biAr = `${ar0} ${ar1}`;
        const biLat = `${low0p} ${low1}`;
        const isFirst0 = res.firstAr.has(ar0) || res.ambigAr.has(ar0) || res.firstLat.has(low0p) || res.ambigLat.has(low0p);
        const isLast1 = res.lastAr.has(ar1) || res.lastLat.has(low1) || (isUpperFirst(raw0) && isUpperFirst(raw1) && res.firstLat.has(low0p));
        if (
          res.compoundFirstAr.has(biAr)
          || res.compoundFirstLat.has(biLat)
          || (isFirst0 && isLast1 && !res.wilayaNorms.has(low1) && !res.wilayaNorms.has(ar1))
        ) {
          const prepOff = raw0.length >= 4 && normAr(raw0) !== ar0 ? 1 : 0;
          const s = m0.start + prepOff;
          const e = tokMatches[i + 1].end;
          cands.push({
            text: text.slice(s, e),
            label: 'PERSON',
            start: s,
            end: e,
            value: text.slice(s, e),
            confidence: 0.91,
            metadata: { pattern: 'FIRST_LAST' },
          });
          i += 2;
          continue;
        }
      }

      if (
        (ar0.length >= 3 && res.firstAr.has(ar0) && !res.wilayaNorms.has(ar0))
        || (raw0.length >= 4 && res.firstLat.has(raw0.toLowerCase()) && !res.wilayaNorms.has(raw0.toLowerCase()))
      ) {
        const prepOff = raw0.length >= 4 && normAr(raw0) !== ar0 ? 1 : 0;
        const s = m0.start + prepOff;
        const e = m0.end;
        cands.push({
          text: text.slice(s, e),
          label: 'PERSON',
          start: s,
          end: e,
          value: text.slice(s, e),
          confidence: 0.80,
          metadata: { pattern: 'GIVEN_NAME' },
        });
      }
      i += 1;
    }
  }

  const resolved = resolveOverlaps(cands);
  const byType: Record<string, NerEntity[]> = {};
  const counts: Record<string, number> = {};
  for (const ent of resolved) {
    if (!byType[ent.label]) byType[ent.label] = [];
    byType[ent.label].push(ent);
    counts[ent.label] = (counts[ent.label] || 0) + 1;
  }

  return { text, entities: resolved, byType, counts };
}

export function redactPii(
  text: string,
  maskLabels: NerLabel[] | string[] = ['PERSON', 'PHONE', 'POSTAL_ACCOUNT', 'VEHICLE_PLATE'],
): string {
  if (!text) return '';
  const res = extractNer(text, maskLabels);
  if (res.entities.length === 0) return text;
  let out = text;
  for (const ent of [...res.entities].sort((a, b) => b.start - a.start)) {
    out = out.slice(0, ent.start) + `[${ent.label}]` + out.slice(ent.end);
  }
  return out;
}
