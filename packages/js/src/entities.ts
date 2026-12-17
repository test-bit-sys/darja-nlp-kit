import {
  WilayaRaw,
  WilayaEntity,
  PaymentEntity,
  PriceEntity,
  DeliveryEntity,
  DeliveryModeEntity,
  PhoneEntity,
  TelecomOperator,
  EntitiesResult,
} from './types';
import { extractQuantities, extractProductAttributes } from './quantities';
import { extractCommunes } from './communes';
import { darjaPhoneticKey, darjaSimilarity } from './phonetic';
import * as path from 'path';
import * as fs from 'fs';

let _wilayas: WilayaRaw[] | null = null;

export function loadWilayas(): WilayaRaw[] {
  if (_wilayas) {
    return _wilayas;
  }
  const dataPath = path.join(__dirname, '..', 'data', 'wilayas.json');
  const raw = fs.readFileSync(dataPath, 'utf-8');
  _wilayas = JSON.parse(raw) as WilayaRaw[];
  return _wilayas;
}

export function getWilayas(): WilayaRaw[] {
  return loadWilayas();
}

export function getWilayaByCode(code: number | string): WilayaRaw | undefined {
  const wilayas = loadWilayas();
  const num = typeof code === 'string' ? parseInt(code, 10) : code;
  return wilayas.find((w) => w.code === num);
}

const PAYMENT_PATTERNS = [
  {
    type: 'BARIDIMOB' as const,
    label: 'BaridiMob (بريدي موب)',
    pattern: /(?:^|\s|[^\w\u0600-\u06FF])(baridimob|baridi\s*mob|بريدي\s*موب|بريديموب)(?=$|\s|[^\w\u0600-\u06FF])/i,
  },
  {
    type: 'EDAHABIA' as const,
    label: 'Edahabia Card (البطاقة الذهبية)',
    pattern: /(?:^|\s|[^\w\u0600-\u06FF])(edahabia|dahabia|carte\s*edahabia|الذهبيه|الذهبية|بالذهبية|بالذهبيه|بطاقة\s*الذهبيه|بطاقه\s*الذهبيه|لاكارط\s*الذهبيه)(?=$|\s|[^\w\u0600-\u06FF])/i,
  },
  {
    type: 'CCP' as const,
    label: 'CCP Postal Account (حساب بريدي)',
    pattern: /(?:^|\s|[^\w\u0600-\u06FF])(ccp|سي\s*سي\s*بي|حساب\s*بريدي|شيك\s*بريدي|virement\s*ccp)(?=$|\s|[^\w\u0600-\u06FF])/i,
  },
  {
    type: 'COD' as const,
    label: 'Cash on Delivery (الدفع عند الاستلام)',
    pattern: /(?:^|\s|[^\w\u0600-\u06FF])(cod|cash\s*on\s*delivery|main\s*[aà]\s*main|الدفع\s*عند\s*الاستلام|كاش\s*عند\s*الاستلام|خلص\s*كي\s*تلحقك|كاش|يد\s*بيد)(?=$|\s|[^\w\u0600-\u06FF])/i,
  },
];

const DELIVERY_COMPANY_PATTERNS = [
  {
    company: 'YALIDINE' as const,
    label: 'Yalidine Express (ياليدين)',
    pattern: /(?:^|\s|[^\w\u0600-\u06FF])(yalidine|yalidin|ياليدين)(?=$|\s|[^\w\u0600-\u06FF])/i,
  },
  {
    company: 'ZR_EXPRESS' as const,
    label: 'ZR Express (زد ار اكسبرس)',
    pattern: /(?:^|\s|[^\w\u0600-\u06FF])(zr\s*express|zr|زد\s*ار\s*اكسبرس|زد\s*ار)(?=$|\s|[^\w\u0600-\u06FF])/i,
  },
  {
    company: 'MAYSTRO' as const,
    label: 'Maystro Delivery (مايسترو)',
    pattern: /(?:^|\s|[^\w\u0600-\u06FF])(maystro\s*delivery|maystro|مايسترو)(?=$|\s|[^\w\u0600-\u06FF])/i,
  },
  {
    company: 'PROCOLIS' as const,
    label: 'Procolis (بروكولي)',
    pattern: /(?:^|\s|[^\w\u0600-\u06FF])(procolis|pro\s*colis|بروكولي|بروكوليس)(?=$|\s|[^\w\u0600-\u06FF])/i,
  },
  {
    company: 'EMS' as const,
    label: 'EMS Algérie Poste (البريد السريع)',
    pattern: /(?:^|\s|[^\w\u0600-\u06FF])(ems|ems\s*algerie|البريد\s*السريع)(?=$|\s|[^\w\u0600-\u06FF])/i,
  },
  {
    company: 'KAZITOUR' as const,
    label: 'Kazitour Express (كازيتور)',
    pattern: /(?:^|\s|[^\w\u0600-\u06FF])(kazitour|kazi\s*tour|كازيتور)(?=$|\s|[^\w\u0600-\u06FF])/i,
  },
  {
    company: 'GUEPEX' as const,
    label: 'Guepex Express (قيباكس)',
    pattern: /(?:^|\s|[^\w\u0600-\u06FF])(guepex|قيباكس)(?=$|\s|[^\w\u0600-\u06FF])/i,
  },
];

const DELIVERY_MODE_PATTERNS = [
  {
    mode: 'STOP_DESK' as const,
    label: 'Stop Desk (استلام من المكتب)',
    pattern: /(?:^|\s|[^\w\u0600-\u06FF])(stop\s*desk|stopdesk|سطوب\s*ديسك|ستوب\s*ديسك|المكتب|فالبيرو|في\s*البيرو|agence)(?=$|\s|[^\w\u0600-\u06FF])/i,
  },
  {
    mode: 'HOME_DELIVERY' as const,
    label: 'Home Delivery (توصيل للمنزل)',
    pattern: /(?:^|\s|[^\w\u0600-\u06FF])(a\s*domicile|[aà]\s*domicile|للدار|لباب\s*الدار|توصيل\s*للمنزل|توصيل\s*للدار|فالدار)(?=$|\s|[^\w\u0600-\u06FF])/i,
  },
];

const PHONE_PATTERN =
  /(?:^|\s|[^\w\u0600-\u06FF]|[،؛؟])((?:\+213|00213|0)\s*(?:[5-7](?:[\s.-]?\d){8}|(?:2[0-9]|3[0-9]|4[0-9])(?:[\s.-]?\d){6}))(?=$|\s|[^\w\u0600-\u06FF]|[،؛؟])/g;

const DARJA_MILLIONS_WORDS: Record<string, number> = {
  زوج: 2, تلات: 3, تلاتة: 3, ربع: 4, ربعة: 4,
  خمس: 5, خمسة: 5, ست: 6, ستة: 6, سبع: 7,
  سبعة: 7, تمن: 8, تمنية: 8, تسع: 9, تسعة: 9,
  عشر: 10, عشرة: 10,
  zouj: 2, zoudj: 2, tlata: 3, tleta: 3, rab3a: 4, reb3a: 4,
  khamsa: 5, setta: 6, seb3a: 7, tmenya: 8, tes3a: 9, '3achra': 10,
};

const DARJA_THOUSANDS_WORDS: Record<string, number> = {
  مية: 100, ميتين: 200, تلمية: 300, تلتمية: 300, تلاتمية: 300,
  ربعمية: 400, خمسمية: 500, ستمية: 600, سبعمية: 700, تمنمية: 800,
  تسعمية: 900, عشرين: 20, تلاتين: 30, ربعين: 40, خمسين: 50,
  ستين: 60, سبعين: 70, تمانين: 80, تسعين: 90,
  mya: 100, myat: 100, mitin: 200, mitayn: 200, teltmya: 300,
  rab3mya: 400, khamsmya: 500, settmya: 600, seb3mya: 700,
  tmenmya: 800, tes3mya: 900, '3echrin': 20, tlatin: 30, rab3in: 40,
  khamsin: 50, settin: 60, seb3in: 70, tmanin: 80, tes3in: 90,
};

const MILLIONS_WORDS_STR = 'زوج|تلات|تلاتة|ربع|ربعة|خمس|خمسة|ست|ستة|سبع|سبعة|تمن|تمنية|تسع|تسعة|عشر|عشرة|zouj|zoudj|tlata|tleta|rab3a|reb3a|khamsa|setta|seb3a|tmenya|tes3a|3achra';
const THOUSANDS_WORDS_STR = 'مية|ميتين|تلمية|تلتمية|تلاتمية|ربعمية|خمسمية|ستمية|سبعمية|تمنمية|تسعمية|عشرين|تلاتين|ربعين|خمسين|ستين|سبعين|تمانين|تسعين|mya|myat|mitin|mitayn|teltmya|rab3mya|khamsmya|settmya|seb3mya|tmenmya|tes3mya|3echrin|tlatin|rab3in|khamsin|settin|seb3in|tmanin|tes3in';

const COMPOUND_PRICE_PATTERN = new RegExp(
  `(?:^|\\s|[^\\w\\u0600-\\u06FF])(\\d+(?:[.,]\\d+)?|${MILLIONS_WORDS_STR})?\\s*(?:ملاين|ملايين|مليون|mlyon|melyon|melyoun|mlayen|mlayin|mlayoun)\\s*(?:و|\\+|et|w)\\s*(\\d+(?:[.,]\\d+)?|${THOUSANDS_WORDS_STR})?\\s*(?:الف|ألف|alf)(?=$|\\s|[^\\w\\u0600-\\u06FF])`,
  'gi',
);

const PRICE_DORO_NUMERIC_PATTERN = /(?:^|\s|[^\w\u0600-\u06FF])(\d+(?:[.,]\d+)?)\s*(?:دورو|doro|doros)(?=$|\s|[^\w\u0600-\u06FF])/gi;
const PRICE_NUMERIC_PATTERN = /(?:^|\s|[^\w\u0600-\u06FF])(\d+(?:[.,]\d+)?)\s*(da|dzd|دج|دينار|الف|ألف|alf)(?:\s+(da|dzd|دج|دينار))?(?=$|\s|[^\w\u0600-\u06FF])/gi;
const COMPOUND_MILLIARD_PATTERN = new RegExp(
  `(?:^|\\s|[^\\w\\u0600-\\u06FF])(\\d+(?:[.,]\\d+)?|${MILLIONS_WORDS_STR})?\\s*(?:ملاير|مليار|melyar|mlyar|mlayer|milliard|milliards)\\s*(?:و|\\+|et|w)\\s*(\\d+(?:[.,]\\d+)?|${THOUSANDS_WORDS_STR}|${MILLIONS_WORDS_STR})?\\s*(?:ملاين|ملايين|مليون|mlyon|melyon|melyoun|mlayen|mlayin)(?=$|\\s|[^\\w\\u0600-\\u06FF])`,
  'gi',
);
const DYNAMIC_MILLIARDS_PATTERN = new RegExp(
  `(?:^|\\s|[^\\w\\u0600-\\u06FF])(\\d+(?:[.,]\\d+)?|${MILLIONS_WORDS_STR})?\\s*(?:ملاير|مليار|melyar|mlyar|mlayer|milliard|milliards)(?:\\s*(?:و\\s*|\\+\\s*|et\\s+|w\\s+)(نص|نصف|noss?|demi|ربع|rbo3|quart))?(?=$|\\s|[^\\w\\u0600-\\u06FF])`,
  'gi',
);
const DYNAMIC_MILLIONS_PATTERN = new RegExp(
  `(?:^|\\s|[^\\w\\u0600-\\u06FF])(\\d+(?:[.,]\\d+)?|${MILLIONS_WORDS_STR})?\\s*(?:ملاين|ملايين|مليون|mlyon|melyon|melyoun|mlayen|mlayin|mlayoun)(?:\\s*(?:و\\s*|\\+\\s*|et\\s+|w\\s+)(نص|نصف|noss?|demi|ربع|rbo3|quart))?(?=$|\\s|[^\\w\\u0600-\\u06FF])`,
  'gi',
);
const HALF_UNIT_PATTERN = /(?:^|\s|[^\w\u0600-\u06FF])(?:نص|نصف|noss?|demi)\s*(مليون|مليار|mlyon|melyon|melyoun|melyar|mlyar|milliard)(?=$|\s|[^\w\u0600-\u06FF])/gi;
const DARJA_AMOUNTS: Array<{ pattern: RegExp; value: number }> = [
  { pattern: /(?:^|\s|[^\w\u0600-\u06FF])(عشرين\s*دورو|20\s*doro)(?=$|\s|[^\w\u0600-\u06FF])/i, value: 100 },
  { pattern: /(?:^|\s|[^\w\u0600-\u06FF])(مية\s*دورو|100\s*doro)(?=$|\s|[^\w\u0600-\u06FF])/i, value: 500 },
  { pattern: /(?:^|\s|[^\w\u0600-\u06FF])(ميتين\s*دورو|200\s*doro)(?=$|\s|[^\w\u0600-\u06FF])/i, value: 1000 },
  { pattern: /(?:^|\s|[^\w\u0600-\u06FF])(خمسمية\s*دورو|500\s*doro)(?=$|\s|[^\w\u0600-\u06FF])/i, value: 2500 },
  { pattern: /(?:^|\s|[^\w\u0600-\u06FF])(ألف\s*دورو|الف\s*دورو|1000\s*doro)(?=$|\s|[^\w\u0600-\u06FF])/i, value: 5000 },
  { pattern: /(?:^|\s|[^\w\u0600-\u06FF])(مية\s*الف|100\s*الف|mya|myat\s*alf)(?=$|\s|[^\w\u0600-\u06FF])/i, value: 1000 },
  { pattern: /(?:^|\s|[^\w\u0600-\u06FF])(ميتين\s*الف|200\s*الف|mitin\s*alf)(?=$|\s|[^\w\u0600-\u06FF])/i, value: 2000 },
  { pattern: /(?:^|\s|[^\w\u0600-\u06FF])(خمسمية\s*الف|500\s*الف|khams\s*mya|500\s*alf)(?=$|\s|[^\w\u0600-\u06FF])/i, value: 5000 },
  { pattern: /(?:^|\s|[^\w\u0600-\u06FF])(مليون|mlyon|melyon|melyoun|1\s*mlyon)(?=$|\s|[^\w\u0600-\u06FF])/i, value: 10000 },
  { pattern: /(?:^|\s|[^\w\u0600-\u06FF])(زوج\s*ملاين|زوج\s*ملايين|zoudj\s*mlayen|zouj\s*mlayen)(?=$|\s|[^\w\u0600-\u06FF])/i, value: 20000 },
  { pattern: /(?:^|\s|[^\w\u0600-\u06FF])(خمس\s*ملاين|khams\s*mlayen)(?=$|\s|[^\w\u0600-\u06FF])/i, value: 50000 },
  { pattern: /(?:^|\s|[^\w\u0600-\u06FF])(عشر\s*ملاين|3achr\s*mlayen)(?=$|\s|[^\w\u0600-\u06FF])/i, value: 100000 },
];

function normGeoText(s: string): string {
  return s
    .toLowerCase()
    .replace(/[أإآ]/g, 'ا')
    .replace(/ة/g, 'ه')
    .replace(/ى/g, 'ي')
    .replace(/(^|\s)لل([\u0621-\u064A])/g, '$1ل ال$2');
}

function maskCommuneSpan(text: string, phrase: string): string {
  const parts = phrase
    .split(/\s+/)
    .filter(Boolean)
    .map((p) => p.replace(/[-[\]{}()*+?.,\\^$|#\s]/g, '\\$&'));
  if (parts.length === 0) return text;
  const pat = new RegExp(parts.join(`[\\s\\-']+`), 'gi');
  return text.replace(pat, ' ');
}

const ADJECTIVE_GEO_HOMOGRAPHS = new Set(['جميله', 'سعيده', 'البيضاء', 'العاليه', 'العزيزيه']);
const WILAYA_CODE_REGEX = /(?<![a-zA-Z0-9\u0600-\u06FF])(?:(?:wilaya|(?:ال)?ولاي[ةه])\s*(?:(?:رقم|n°|no\.?|num[eé]ro|code|#)\s*)?([0-6]?[0-9])|w([0-6]?[0-9])|l\s+([0-6]?[0-9])(?!\s*(?:alf|الف|ألف|da|dzd|دج|دينار|doro|doros|دورو|سنتيم|centimes?|mlyon|melyon|melyoun|mlayen|مليون|ملاين|مليار|hba|hbat|7ba|7bat|حبة|حبات|شكارة|شكاير|باكية|كرطونة|سنة|عام|يوم|ساعة|kg|كغ|%)))(?![a-zA-Z0-9\u0600-\u06FF])/gi;
const GEO_CUE_BEFORE = /(?:ولاية|ولايه|بلدية|بلديه|دائرة|دائره|مدينة|مدينه|في|من|إلى|الى|نحو|توصيل|لتوصيل|التوصيل|ليفريزون|طريق|حي|سكان)\s+$/;

function matchesGeoTerm(targetText: string, targetTerm: string): boolean {
  const escaped = targetTerm.replace(/[-[\]{}()*+?.,\\^$|#\s]/g, '\\$&');
  if (/[a-zA-Z]/.test(targetTerm)) {
    const prefix = targetTerm.length >= 5 ? "(?:l['']?)?" : '';
    return new RegExp(`(?<![a-zA-Z0-9])${prefix}${escaped}(?![a-zA-Z0-9])`, 'i').test(targetText);
  }
  const pat = new RegExp(`(?<![\\u0600-\\u06FFa-zA-Z0-9])(وال|بال|فال|لل|و|ف|ب|ل)?${escaped}(?![\\u0600-\\u06FFa-zA-Z0-9])`, 'gi');
  let m: RegExpExecArray | null;
  while ((m = pat.exec(targetText)) !== null) {
    const clitic = m[1] || '';
    const normTerm = normGeoText(targetTerm);
    if (ADJECTIVE_GEO_HOMOGRAPHS.has(normTerm) && normGeoText(targetText).trim() !== normTerm) {
      if (clitic === 'ل' || clitic === 'لل' || clitic === 'ف' || clitic === 'فال') return true;
      const before = normGeoText(targetText.slice(0, m.index));
      if (GEO_CUE_BEFORE.test(before)) return true;
      continue;
    }
    return true;
  }
  return false;
}

function extractWilayas(text: string, wilayas: WilayaRaw[]): WilayaEntity[] {
  const results: WilayaEntity[] = [];
  const addedCodes = new Set<number>();
  const communeMatches = extractCommunes(text);

  // Mask multi-word matched communes (e.g., 'Bab El Oued') so nested wilaya names
  // like 'El Oued' (39) are not falsely matched before/alongside 'Alger' (16).
  let wilayaScanRaw = text;
  for (const cm of communeMatches) {
    const spanSrc = cm.matchedText || cm.nameFr || cm.nameAr;
    if (spanSrc.split(/\s+/).filter(Boolean).length >= 2) {
      wilayaScanRaw = maskCommuneSpan(wilayaScanRaw, spanSrc);
      if (cm.nameFr && cm.nameFr.toLowerCase() !== spanSrc.toLowerCase()) {
        wilayaScanRaw = maskCommuneSpan(wilayaScanRaw, cm.nameFr);
      }
      if (cm.nameAr && cm.nameAr !== spanSrc) {
        wilayaScanRaw = maskCommuneSpan(wilayaScanRaw, cm.nameAr);
      }
    }
  }

  const lowerText = wilayaScanRaw.toLowerCase();
  const normText = normGeoText(wilayaScanRaw);

  // 1. Direct code patterns like "wilaya 16", "w16", "l 16" (never bare Arabizi conjunction "w 50 alf")
  const codeRegex = new RegExp(WILAYA_CODE_REGEX.source, 'gi');
  let codeMatch: RegExpExecArray | null;
  while ((codeMatch = codeRegex.exec(text)) !== null) {
    const codeGrp = codeMatch[1] || codeMatch[2] || codeMatch[3];
    if (!codeGrp) continue;
    const num = parseInt(codeGrp, 10);
    if (num >= 1 && num <= 69 && !addedCodes.has(num)) {
      const w = wilayas.find((item) => item.code === num);
      if (w) {
        addedCodes.add(num);
        results.push({
          code: w.code,
          codeStr: w.code_str,
          nameAr: w.name_ar,
          nameFr: w.name_fr,
          matchedText: codeMatch[0],
        });
      }
    }
  }

  // 2. Name & Aliases matching (on multi-word-commune-masked text with strict word/clitic boundaries)
  for (const w of wilayas) {
    if (addedCodes.has(w.code)) continue;

    const candidates = [w.name_ar, w.name_fr, ...w.aliases];
    for (const cand of candidates) {
      if (!cand || cand.length < 2) continue;
      const candLower = cand.toLowerCase();
      const candNorm = normGeoText(cand);
      const inRaw = lowerText.includes(candLower);
      const inNorm = normText.includes(candNorm);
      if (!inRaw && !inNorm) continue;

      const matchedCand =
        (inRaw && matchesGeoTerm(lowerText, candLower)) ||
        (inNorm && matchesGeoTerm(normText, candNorm));

      if (matchedCand) {
        addedCodes.add(w.code);
        const allSample = [...(w.communes_sample || []), ...(w.communes_fr_sample || [])];
        const matchedCommune = allSample.find((c) => c.toLowerCase() === candLower) || null;
        results.push({
          code: w.code,
          codeStr: w.code_str,
          nameAr: w.name_ar,
          nameFr: w.name_fr,
          matchedText: cand,
          commune: matchedCommune,
        });
        break;
      }
    }
  }

  // 3. Longest-first 1,541-commune extraction (prevents nested false positives)
  const matchedNorms = communeMatches.map((cm) => normGeoText(cm.matchedText || cm.nameFr || cm.nameAr));
  for (const cm of communeMatches) {
    const displayCommune = cm.matchedOn === 'name_ar' ? cm.nameAr : (cm.nameFr || cm.nameAr);
    if (addedCodes.has(cm.wilayaCode)) {
      const existing = results.find((r) => r.code === cm.wilayaCode && !r.commune);
      if (existing) {
        existing.commune = displayCommune;
      }
      continue;
    }
    const w = wilayas.find((item) => item.code === cm.wilayaCode);
    if (w) {
      addedCodes.add(w.code);
      results.push({
        code: w.code,
        codeStr: w.code_str,
        nameAr: w.name_ar,
        nameFr: w.name_fr,
        matchedText: cm.matchedText || displayCommune,
        commune: displayCommune,
      });
    }
  }

  // 4. Curated sample commune aliases fallback (including shared names across wilayas like 'عين الترك')
  const rawLower = text.toLowerCase();
  const rawNorm = normGeoText(text);
  for (const w of wilayas) {
    if (addedCodes.has(w.code)) continue;

    const communes = [...(w.communes_sample || []), ...(w.communes_fr_sample || [])];
    for (const com of communes) {
      if (!com || com.length < 3) continue;
      const comLower = com.toLowerCase();
      const comNorm = normGeoText(com);
      if (matchedNorms.some((mn) => comNorm !== mn && mn.includes(comNorm))) continue;
      const inRaw = rawLower.includes(comLower);
      const inNorm = rawNorm.includes(comNorm);
      if (!inRaw && !inNorm) continue;

      const matchedCom =
        (inRaw && matchesGeoTerm(rawLower, comLower)) ||
        (inNorm && matchesGeoTerm(rawNorm, comNorm));

      if (matchedCom) {
        addedCodes.add(w.code);
        results.push({
          code: w.code,
          codeStr: w.code_str,
          nameAr: w.name_ar,
          nameFr: w.name_fr,
          matchedText: com,
          commune: com,
        });
        break;
      }
    }
  }

  // 5. DarjaPhonex fuzzy fallback for noisy Latin/Arabizi city or commune typos (e.g. 'babl ouad')
  if (results.length === 0) {
    const rawToks = text.match(/[a-zA-Z\u0600-\u06FF']+/g) || [];
    const toks = rawToks.filter((t) => t.length >= 2);
    const skipToks = new Set([
      'livraison', 'tawsil', 'commande', 'produit', 'service', 'bonjour', 'salam', 'khouya', 'merci',
      'wilaya', 'algerie', 'melyon', 'mlyon', 'mlayen', 'melyar', 'milliard', 'doro',
      'توصيل', 'مليون', 'مليار', 'ملاين', 'ملاير', 'ملايين', 'دورو', 'دينار', 'سنتيم',
      'سلام', 'مرحبا', 'خويا', 'شكرا', 'شقة', 'فيلا', 'سكن',
    ]);
    const hasLat = (s: string) => /[a-zA-Z]/.test(s);
    const cands: string[] = [];
    for (let i = 0; i < toks.length; i++) {
      if (hasLat(toks[i]) && !skipToks.has(toks[i].toLowerCase()) && toks[i].length >= 5) {
        cands.push(toks[i]);
      }
      if (i + 1 < toks.length) {
        const bi = `${toks[i]} ${toks[i + 1]}`;
        if (hasLat(bi) && !skipToks.has(toks[i].toLowerCase()) && bi.length >= 7) cands.push(bi);
      }
      if (i + 2 < toks.length) {
        const tri = `${toks[i]} ${toks[i + 1]} ${toks[i + 2]}`;
        if (hasLat(tri) && !skipToks.has(toks[i].toLowerCase()) && tri.length >= 9) cands.push(tri);
      }
    }

    let bestHit: { sim: number; w: WilayaRaw; com?: string; matched: string } | null = null;
    for (const candStr of cands) {
      const cKey = darjaPhoneticKey(candStr, true, true);
      if (!cKey || cKey.length < 3) continue;
      const minSim = candStr.includes(' ') ? 0.76 : 0.88;
      for (const w of wilayas) {
        for (const nm of [w.name_fr, ...(w.aliases || [])]) {
          if (!nm || !hasLat(nm) || nm.length < 5) continue;
          const nk = darjaPhoneticKey(nm, true, true);
          if (!nk || nk[0] !== cKey[0] || Math.abs(nk.length - cKey.length) > 2) continue;
          const sim = darjaSimilarity(candStr, nm);
          if (sim >= minSim && (!bestHit || sim > bestHit.sim)) {
            bestHit = { sim, w, matched: candStr };
          }
        }
        const comList = w.communes_fr_sample || [];
        for (const com of comList) {
          if (!com || com.length < 5) continue;
          const ck = darjaPhoneticKey(com, true, true);
          if (!ck || ck[0] !== cKey[0] || Math.abs(ck.length - cKey.length) > 2) continue;
          const sim = darjaSimilarity(candStr, com);
          if (sim >= minSim && (!bestHit || sim > bestHit.sim)) {
            bestHit = { sim, w, com, matched: candStr };
          }
        }
      }
    }
    if (bestHit) {
      results.push({
        code: bestHit.w.code,
        codeStr: bestHit.w.code_str,
        nameAr: bestHit.w.name_ar,
        nameFr: bestHit.w.name_fr,
        matchedText: bestHit.matched,
        commune: bestHit.com,
      });
    }
  }

  return results;
}

function extractPayments(text: string): PaymentEntity[] {
  const results: PaymentEntity[] = [];
  const addedTypes = new Set<string>();

  for (const item of PAYMENT_PATTERNS) {
    const match = text.match(item.pattern);
    if (match && !addedTypes.has(item.type)) {
      addedTypes.add(item.type);
      results.push({
        type: item.type,
        label: item.label,
        matchedText: match[0],
      });
    }
  }

  return results;
}

function extractPrices(text: string): PriceEntity[] {
  const results: PriceEntity[] = [];
  let maskedText = text;

  // 1. Compound prices (e.g., "زوج ملاين و خمسمية الف", "3 mlayen w 500 alf")
  const compRegex = new RegExp(COMPOUND_PRICE_PATTERN.source, 'gi');
  let compMatch: RegExpExecArray | null;
  while ((compMatch = compRegex.exec(text)) !== null) {
    const rawM = compMatch[1];
    const rawK = compMatch[2];
    const rawFull = compMatch[0].trim();

    let millionsVal = 1;
    if (rawM) {
      const mKey = rawM.toLowerCase();
      if (DARJA_MILLIONS_WORDS[mKey] !== undefined) {
        millionsVal = DARJA_MILLIONS_WORDS[mKey];
      } else {
        const parsed = parseFloat(mKey.replace(',', '.'));
        millionsVal = isNaN(parsed) ? 1 : parsed;
      }
    }

    let thousandsVal = 1;
    if (rawK) {
      const kKey = rawK.toLowerCase();
      if (DARJA_THOUSANDS_WORDS[kKey] !== undefined) {
        thousandsVal = DARJA_THOUSANDS_WORDS[kKey];
      } else {
        const parsed = parseFloat(kKey.replace(',', '.'));
        thousandsVal = isNaN(parsed) ? 0 : parsed;
      }
    }

    const totalDzd = (millionsVal * 10000) + (thousandsVal * 10);
    results.push({
      raw: rawFull,
      amount: totalDzd,
      currency: 'DZD',
    });

    const start = compMatch.index;
    const len = compMatch[0].length;
    maskedText = maskedText.slice(0, start) + ' '.repeat(len) + maskedText.slice(start + len);
  }

  // 1b. Compound milliards + millions (e.g. "2 مليار و 500 مليون" = 25,000,000 DZD)
  const milliardCompRegex = new RegExp(COMPOUND_MILLIARD_PATTERN.source, 'gi');
  let milliardCompMatch: RegExpExecArray | null;
  while ((milliardCompMatch = milliardCompRegex.exec(maskedText)) !== null) {
    const rawB = milliardCompMatch[1];
    const rawM = milliardCompMatch[2];
    let bVal = 1;
    if (rawB) {
      const bk = rawB.toLowerCase();
      if (DARJA_MILLIONS_WORDS[bk] !== undefined) {
        bVal = DARJA_MILLIONS_WORDS[bk];
      } else {
        const parsed = parseFloat(bk.replace(',', '.'));
        bVal = isNaN(parsed) ? 1 : parsed;
      }
    }
    let mVal = 0;
    if (rawM) {
      const mk = rawM.toLowerCase();
      if (DARJA_THOUSANDS_WORDS[mk] !== undefined) {
        mVal = DARJA_THOUSANDS_WORDS[mk];
      } else if (DARJA_MILLIONS_WORDS[mk] !== undefined) {
        mVal = DARJA_MILLIONS_WORDS[mk];
      } else {
        const parsed = parseFloat(mk.replace(',', '.'));
        mVal = isNaN(parsed) ? 0 : parsed;
      }
    }
    const totalDzd = (bVal * 10000000) + (mVal * 10000);
    results.push({
      raw: milliardCompMatch[0].trim(),
      amount: totalDzd,
      currency: 'DZD',
    });
    const start = milliardCompMatch.index;
    const len = milliardCompMatch[0].length;
    maskedText = maskedText.slice(0, start) + ' '.repeat(len) + maskedText.slice(start + len);
  }

  const parseFracSuffix = (frac?: string): number => {
    if (!frac) return 0;
    const fl = frac.toLowerCase();
    if (fl === 'نص' || fl === 'نصف' || fl === 'nos' || fl === 'noss' || fl === 'demi') return 0.5;
    if (fl === 'ربع' || fl === 'rbo3' || fl === 'quart') return 0.25;
    return 0;
  };

  // 1b2. Half-million / half-milliard colloquial phrases ("نص مليون" = 5,000 DZD, "نص مليار" = 5,000,000 DZD)
  const halfUnitRegex = new RegExp(HALF_UNIT_PATTERN.source, 'gi');
  let halfMatch: RegExpExecArray | null;
  while ((halfMatch = halfUnitRegex.exec(maskedText)) !== null) {
    const u = halfMatch[1].toLowerCase();
    const amt = u.includes('مليار') || u.includes('melyar') || u.includes('mlyar') || u.includes('milliard') ? 5000000 : 5000;
    results.push({ raw: halfMatch[0].trim(), amount: amt, currency: 'DZD' });
    const start = halfMatch.index;
    const len = halfMatch[0].length;
    maskedText = maskedText.slice(0, start) + ' '.repeat(len) + maskedText.slice(start + len);
  }

  // 1c. Dynamic colloquial milliards (e.g. "2.1 مليار" = 21M DZD, "2 ملاير ونص" = 25M DZD)
  const dynMilliardRegex = new RegExp(DYNAMIC_MILLIARDS_PATTERN.source, 'gi');
  let dynMilliardMatch: RegExpExecArray | null;
  while ((dynMilliardMatch = dynMilliardRegex.exec(maskedText)) !== null) {
    const rawB = dynMilliardMatch[1];
    let bVal = 1;
    if (rawB) {
      const bk = rawB.toLowerCase();
      if (DARJA_MILLIONS_WORDS[bk] !== undefined) {
        bVal = DARJA_MILLIONS_WORDS[bk];
      } else {
        const parsed = parseFloat(bk.replace(',', '.'));
        bVal = isNaN(parsed) ? 1 : parsed;
      }
    }
    bVal += parseFracSuffix(dynMilliardMatch[2]);
    results.push({
      raw: dynMilliardMatch[0].trim(),
      amount: bVal * 10000000,
      currency: 'DZD',
    });
    const start = dynMilliardMatch.index;
    const len = dynMilliardMatch[0].length;
    maskedText = maskedText.slice(0, start) + ' '.repeat(len) + maskedText.slice(start + len);
  }

  // 2. Standard numbers with currency
  const numRegex = new RegExp(PRICE_NUMERIC_PATTERN.source, 'gi');
  let numMatch: RegExpExecArray | null;
  while ((numMatch = numRegex.exec(maskedText)) !== null) {
    const rawVal = numMatch[1].replace(',', '.');
    const unit = numMatch[2].toLowerCase();
    let val = parseFloat(rawVal);
    if (unit === 'الف' || unit === 'ألف' || unit === 'alf') {
      // If followed by explicit dinar unit ("150 الف دج"), multiply by 1000; otherwise Algerian centimes ("150 الف" = 1500 DZD)
      val = val * (numMatch[3] ? 1000 : 10);
    }
    results.push({
      raw: numMatch[0].trim(),
      amount: val,
      currency: 'DZD',
    });
    const start = numMatch.index;
    const len = numMatch[0].length;
    maskedText = maskedText.slice(0, start) + ' '.repeat(len) + maskedText.slice(start + len);
  }

  // 2b. Numeric doro prices (1 doro = 5 DZD)
  const doroRegex = new RegExp(PRICE_DORO_NUMERIC_PATTERN.source, 'gi');
  let doroMatch: RegExpExecArray | null;
  while ((doroMatch = doroRegex.exec(maskedText)) !== null) {
    const rawVal = doroMatch[1].replace(',', '.');
    const val = parseFloat(rawVal) * 5;
    results.push({
      raw: doroMatch[0].trim(),
      amount: val,
      currency: 'DZD',
    });
    const start = doroMatch.index;
    const len = doroMatch[0].length;
    maskedText = maskedText.slice(0, start) + ' '.repeat(len) + maskedText.slice(start + len);
  }

  // 3. Dynamic colloquial millions (e.g. "3 ملاين ونص" = 35,000 DZD, "مليون ونص" = 15,000 DZD)
  const dynRegex = new RegExp(DYNAMIC_MILLIONS_PATTERN.source, 'gi');
  let dynMatch: RegExpExecArray | null;
  while ((dynMatch = dynRegex.exec(maskedText)) !== null) {
    const rawM = dynMatch[1];
    let mVal = 1;
    if (rawM) {
      const mk = rawM.toLowerCase();
      if (DARJA_MILLIONS_WORDS[mk] !== undefined) {
        mVal = DARJA_MILLIONS_WORDS[mk];
      } else {
        const parsed = parseFloat(mk.replace(',', '.'));
        mVal = isNaN(parsed) ? 1 : parsed;
      }
    }
    mVal += parseFracSuffix(dynMatch[2]);
    const val = mVal * 10000;
    results.push({
      raw: dynMatch[0].trim(),
      amount: val,
      currency: 'DZD',
    });
    const start = dynMatch.index;
    const len = dynMatch[0].length;
    maskedText = maskedText.slice(0, start) + ' '.repeat(len) + maskedText.slice(start + len);
  }

  // 4. Fixed colloquial amounts
  for (const item of DARJA_AMOUNTS) {
    const match = maskedText.match(item.pattern);
    if (match) {
      results.push({
        raw: match[0].trim(),
        amount: item.value,
        currency: 'DZD',
      });
      const start = match.index || 0;
      const len = match[0].length;
      maskedText = maskedText.slice(0, start) + ' '.repeat(len) + maskedText.slice(start + len);
    }
  }

  return results;
}

function extractDeliveries(text: string): DeliveryEntity[] {
  const results: DeliveryEntity[] = [];
  const added = new Set<string>();

  for (const item of DELIVERY_COMPANY_PATTERNS) {
    const match = text.match(item.pattern);
    if (match && !added.has(item.company)) {
      added.add(item.company);
      results.push({
        company: item.company,
        label: item.label,
        matchedText: match[0].trim(),
      });
    }
  }

  return results;
}

function extractDeliveryMode(text: string): DeliveryModeEntity | null {
  for (const item of DELIVERY_MODE_PATTERNS) {
    const match = text.match(item.pattern);
    if (match) {
      return {
        mode: item.mode,
        label: item.label,
        matchedText: match[0].trim(),
      };
    }
  }
  return null;
}

function detectTelecomOperator(phone: string): { operator: TelecomOperator | null; label: string | null } {
  if (!phone || phone.length < 3) return { operator: null, label: null };
  const prefix = phone.slice(0, 2);
  if (prefix === '06') return { operator: 'MOBILIS', label: 'Mobilis (موبيليس)' };
  if (prefix === '07') return { operator: 'DJEZZY', label: 'Djezzy (جيزي)' };
  if (prefix === '05') return { operator: 'OOREDOO', label: 'Ooredoo (أوريدو)' };
  if (['02', '03', '04'].includes(prefix))
    return { operator: 'ALGERIE_TELECOM', label: 'Algérie Télécom (اتصالات الجزائر)' };
  return { operator: null, label: null };
}

function formatAlgerianPhone(phone: string): { formatted: string | null; whatsappUrl: string | null } {
  if (!phone) return { formatted: null, whatsappUrl: null };
  if (phone.length === 10 && ['05', '06', '07'].includes(phone.slice(0, 2))) {
    const formatted = `+213 ${phone.slice(1, 4)} ${phone.slice(4, 6)} ${phone.slice(6, 8)} ${phone.slice(8, 10)}`;
    const whatsappUrl = `https://wa.me/213${phone.slice(1)}`;
    return { formatted, whatsappUrl };
  } else if (phone.length === 9 && ['02', '03', '04'].includes(phone.slice(0, 2))) {
    const formatted = `+213 ${phone.slice(1, 3)} ${phone.slice(3, 5)} ${phone.slice(5, 7)} ${phone.slice(7, 9)}`;
    return { formatted, whatsappUrl: null };
  }
  return { formatted: null, whatsappUrl: null };
}

function extractPhones(text: string): PhoneEntity[] {
  const results: PhoneEntity[] = [];
  const added = new Set<string>();
  const regex = new RegExp(PHONE_PATTERN.source, 'gi');
  let match: RegExpExecArray | null;

  while ((match = regex.exec(text)) !== null) {
    const rawVal = match[1].trim();
    let cleaned = rawVal.replace(/[\s.-]/g, '');
    if (cleaned.startsWith('00213')) {
      cleaned = '0' + cleaned.slice(5);
    } else if (cleaned.startsWith('+213')) {
      cleaned = '0' + cleaned.slice(4);
    }

    if (!added.has(cleaned)) {
      added.add(cleaned);
      const { operator, label } = detectTelecomOperator(cleaned);
      const { formatted, whatsappUrl } = formatAlgerianPhone(cleaned);
      results.push({
        raw: rawVal,
        normalized: cleaned,
        operator,
        operatorLabel: label,
        formatted,
        whatsappUrl,
      });
    }
  }

  return results;
}

export function extractEntities(text: string): EntitiesResult {
  if (!text) {
    return {
      wilayas: [],
      payments: [],
      prices: [],
      deliveries: [],
      deliveryMode: null,
      phones: [],
      quantities: [],
      attributes: { colors: [], sizes: [] },
    };
  }

  const wilayasData = loadWilayas();
  return {
    wilayas: extractWilayas(text, wilayasData),
    payments: extractPayments(text),
    prices: extractPrices(text),
    deliveries: extractDeliveries(text),
    deliveryMode: extractDeliveryMode(text),
    phones: extractPhones(text),
    quantities: extractQuantities(text),
    attributes: extractProductAttributes(text),
  };
}
