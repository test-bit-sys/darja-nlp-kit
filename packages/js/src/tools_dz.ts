/**
 * Algerian E-Commerce, Currency, Shipping (69 Wilayas), and Admin Grounding Tools.
 */
import { extractEntities, getWilayas } from './entities';
import { resolveCommune, resolvePostalCode } from './communes';
import { normalize } from './normalizer';
import { searchAlgerianKnowledge } from './rag';
import { WilayaRaw } from './types';

const EXTREME_SOUTH_CODES = new Set([11, 33, 37, 50, 53, 54, 56]);
const SOUTH_CODES = new Set([1, 8, 30, 39, 47, 49, 51, 52, 55, 57, 58, 69]);
const HIGHLANDS_CODES = new Set([3, 7, 12, 17, 28, 32, 45, 59, 60, 61, 62, 63, 64, 65, 66, 68]);
const NORTH_CENTER_CODES = new Set([9, 10, 15, 16, 26, 35, 42, 44]);

const ZONE_TARIFFS: Record<string, { home: number; stop_desk: number; eta: [number, number] }> = {
  SAME_WILAYA: { home: 400, stop_desk: 250, eta: [12, 24] },
  NORTH_CENTER: { home: 600, stop_desk: 400, eta: [24, 48] },
  NORTH_MAJOR: { home: 700, stop_desk: 450, eta: [24, 48] },
  HIGHLANDS: { home: 850, stop_desk: 550, eta: [48, 72] },
  SOUTH: { home: 1150, stop_desk: 800, eta: [48, 96] },
  EXTREME_SOUTH: { home: 1650, stop_desk: 1200, eta: [72, 120] },
};

const CARRIER_LABELS: Record<string, string> = {
  yalidine: 'Yalidine Express (ياليدين)',
  zr_express: 'ZR Express (زاد آر إكسبريس)',
  maystro: 'Maystro Delivery (مايسترو)',
  guepex: 'Guepex (غيبيكس)',
  procolis: 'Procolis (بروكوليس)',
  ems: 'EMS Champion Post (بريد الجزائر)',
  kazitour: 'Kazitour (كازيتور)',
};

const RE_CENTIMES = /(\d+(?:[.,]\d+)?)\s*(?:سنتيم|centimes?|cts?)\b/i;
const RE_PLAIN_NUM = /^\s*(\d+(?:[.,]\d+)?)\s*$/;

export function resolveWilaya(query: number | string): WilayaRaw | null {
  if (query === null || query === undefined) return null;
  const wilayas = getWilayas();
  const raw = String(query).trim();
  if (!raw) return null;

  if (/^\d+$/.test(raw)) {
    const code = parseInt(raw, 10);
    const byCode = wilayas.find((w) => w.code === code);
    if (byCode) return byCode;
    // not a 1..69 wilaya code -> fall through (e.g. a 5-digit Algérie Poste code)
  }

  const normQ = normalize(raw).toLowerCase();
  for (const w of wilayas) {
    const names = [w.name_ar, w.name_fr, ...(w.aliases || [])];
    if (names.some((nm) => nm && normalize(String(nm)).toLowerCase() === normQ)) {
      return w;
    }
  }

  // Fallback: exact commune name or Algérie Poste postal code -> wilaya
  const com = resolveCommune(raw) || resolvePostalCode(raw);
  if (com) {
    return wilayas.find((w) => w.code === com.wilayaCode) || null;
  }

  for (const w of wilayas) {
    const communes = [...(w.communes_sample || []), ...(w.communes_fr_sample || [])];
    if (communes.some((c) => c && normalize(String(c)).toLowerCase() === normQ)) {
      return w;
    }
  }

  const ent = extractEntities(raw);
  if (ent.wilayas.length > 0) {
    const code = ent.wilayas[0].code;
    return wilayas.find((w) => w.code === code) || null;
  }
  return null;
}

export function resolveAlgerianCommune(query: string): Record<string, any> {
  if (!query || !String(query).trim()) {
    return { error: 'Empty commune name or postal code.' };
  }
  const match = resolvePostalCode(String(query)) || resolveCommune(String(query));
  if (!match) {
    return { error: `Could not resolve commune or postal code: ${query}` };
  }
  const matchedOn = match.matchedOn
    || (match.postalCode && String(query).includes(match.postalCode) ? 'postal_code' : 'name');
  return {
    query: String(query),
    matched_on: matchedOn,
    commune_name_ar: match.nameAr,
    commune_name_fr: match.nameFr,
    daira: match.daira,
    wilaya_code: match.wilayaCode,
    wilaya_code_str: match.wilayaCodeStr,
    postal_code: match.postalCode,
  };
}

function classifyWilayaZone(code: number): string {
  if (EXTREME_SOUTH_CODES.has(code)) return 'EXTREME_SOUTH';
  if (SOUTH_CODES.has(code)) return 'SOUTH';
  if (HIGHLANDS_CODES.has(code)) return 'HIGHLANDS';
  if (NORTH_CENTER_CODES.has(code)) return 'NORTH_CENTER';
  return 'NORTH_MAJOR';
}

export function estimateAlgerianShipping(options: {
  toWilaya: number | string;
  fromWilaya?: number | string;
  mode?: string;
  carrier?: string;
  weightKg?: number;
}): Record<string, any> {
  const dst = resolveWilaya(options.toWilaya);
  const src = resolveWilaya(options.fromWilaya ?? 16);

  if (!dst) {
    return { error: `Unknown destination wilaya: ${options.toWilaya}. Expected code 1..69 or valid Algerian wilaya name.` };
  }
  if (!src) {
    return { error: `Unknown origin wilaya: ${options.fromWilaya}. Expected code 1..69 or valid Algerian wilaya name.` };
  }

  const rawMode = String(options.mode || 'home').toLowerCase().replace('-', '_');
  const normMode: 'home' | 'stop_desk' = ['stop_desk', 'stopdesk', 'desk', 'office'].includes(rawMode)
    ? 'stop_desk'
    : 'home';
  const carrierKey = String(options.carrier || 'yalidine').toLowerCase().replace(/\s+/g, '_');
  const carrierLabel = CARRIER_LABELS[carrierKey] || `${options.carrier} (شركة توصيل)`;

  const zone = src.code === dst.code ? 'SAME_WILAYA' : classifyWilayaZone(dst.code);
  const tariff = ZONE_TARIFFS[zone];
  const baseDzd = tariff[normMode];
  const [etaMin, etaMax] = tariff.eta;

  const effWeight = Math.max(0.1, Number(options.weightKg ?? 1.0));
  const extraKg = Math.max(0, effWeight - 5.0);
  const weightSurcharge = Math.round(extraKg * 100);
  const totalDzd = baseDzd + weightSurcharge;
  const totalCentimes = totalDzd * 100;
  const totalDoro = totalDzd / 5;

  const modeAr = normMode === 'stop_desk' ? 'توصيل للمكتب (Stop Desk)' : 'توصيل لباب الدار';
  const summaryAr = `تقدير التوصيل من ${src.name_ar} (${src.code_str}) إلى ${dst.name_ar} (${dst.code_str}) عبر ${carrierLabel} (${modeAr}): حوالي ${totalDzd.toLocaleString('en-US')} دج (${Math.floor(totalCentimes / 1000).toLocaleString('en-US')} ألف سنتيم)، والمدة المتوقعة ${etaMin} إلى ${etaMax} ساعة.`;

  return {
    from_wilaya: { code: src.code, code_str: src.code_str, name_ar: src.name_ar, name_fr: src.name_fr },
    to_wilaya: { code: dst.code, code_str: dst.code_str, name_ar: dst.name_ar, name_fr: dst.name_fr },
    zone,
    carrier: carrierKey,
    carrier_label: carrierLabel,
    mode: normMode,
    weight_kg: effWeight,
    estimated_price_dzd: totalDzd,
    estimated_price_centimes: totalCentimes,
    estimated_price_doro: Number.isInteger(totalDoro) ? totalDoro : Math.round(totalDoro * 100) / 100,
    eta_hours_min: etaMin,
    eta_hours_max: etaMax,
    is_indicative_estimate: true,
    summary_ar: summaryAr,
  };
}

function formatColloquialDzAmount(dzd: number): Record<string, any> {
  const centimes = Math.round(dzd * 100 * 100) / 100;
  const doro = Math.round((dzd / 5) * 100) / 100;
  const dzdClean = Number.isInteger(dzd) ? dzd : Math.round(dzd * 100) / 100;
  const centimesClean = Number.isInteger(centimes) ? centimes : centimes;
  const doroClean = Number.isInteger(doro) ? doro : doro;

  let colloquialAr: string;
  if (dzd >= 10_000_000) {
    const mlayer = dzd / 10_000_000;
    const mlayerStr = Number.isInteger(mlayer) ? `${mlayer} مليار` : `${mlayer.toFixed(2)} مليار`;
    colloquialAr = `${dzdClean.toLocaleString('en-US')} دج (${mlayerStr} سنتيم)`;
  } else if (dzd >= 10000) {
    const mlayen = dzd / 10000;
    const mlayenStr = Number.isInteger(mlayen) ? `${mlayen} مليون` : `${mlayen.toFixed(2)} مليون`;
    colloquialAr = `${dzdClean.toLocaleString('en-US')} دج (${mlayenStr} سنتيم)`;
  } else if (dzd >= 1000) {
    const alfC = centimes / 1000;
    const alfStr = Number.isInteger(alfC) ? `${alfC} ألف` : `${alfC.toFixed(1)} ألف`;
    colloquialAr = `${dzdClean.toLocaleString('en-US')} دج (${alfStr} سنتيم)`;
  } else {
    colloquialAr = `${dzdClean.toLocaleString('en-US')} دج (${centimesClean.toLocaleString('en-US')} سنتيم)`;
  }

  return {
    dzd: dzdClean,
    centimes: centimesClean,
    doro: doroClean,
    colloquial_ar: colloquialAr,
    summary_ar: `${dzdClean.toLocaleString('en-US')} دج = ${centimesClean.toLocaleString('en-US')} سنتيم = ${doroClean.toLocaleString('en-US')} دورو`,
  };
}

export function convertAlgerianCurrency(amountOrText: number | string): Record<string, any> {
  if (typeof amountOrText === 'number') {
    return { ...formatColloquialDzAmount(amountOrText), raw: String(amountOrText), source_unit: 'DZD' };
  }
  const raw = String(amountOrText || '').trim();
  if (!raw) return { error: 'Empty amount or expression' };

  const plainMatch = RE_PLAIN_NUM.exec(raw);
  if (plainMatch) {
    const val = parseFloat(plainMatch[1].replace(',', '.'));
    return { ...formatColloquialDzAmount(val), raw, source_unit: 'DZD' };
  }

  const centMatch = RE_CENTIMES.exec(raw);
  const low = raw.toLowerCase();
  if (
    centMatch &&
    ![
      'مليار', 'ملاير', 'melyar', 'mlyar', 'mlayer', 'milliard',
      'مليون', 'ملاين', 'ملايين', 'melyoun', 'melyon', 'mlayen',
      'الف', 'ألف', 'alf', 'دورو', 'doro',
    ].some((k) => low.includes(k))
  ) {
    const centVal = parseFloat(centMatch[1].replace(',', '.'));
    return { ...formatColloquialDzAmount(centVal / 100), raw, source_unit: 'CENTIMES' };
  }

  const ent = extractEntities(raw);
  const valid = ent.prices.filter((p) => p.amount !== null);
  if (valid.length > 0) {
    const p = valid[0];
    return {
      ...formatColloquialDzAmount(Number(p.amount || 0)),
      raw: p.raw,
      source_unit: 'DARJA_EXPRESSION',
    };
  }

  return { error: `Could not parse Algerian currency expression: ${raw}` };
}

export function lookupAlgerianAdminGuide(query: string, category?: string, topK = 3): Record<string, any> {
  const hits = searchAlgerianKnowledge(query, topK, category);
  return {
    query,
    count: hits.length,
    results: hits.map((h) => ({
      id: h.docId,
      title: h.title,
      category: h.category,
      score: h.score,
      matched_terms: h.matchedTerms,
      content_darja: h.metadata.contentDarja || h.content,
      steps: h.metadata.steps || [],
      documents_required: h.metadata.documentsRequired || [],
      official_note: h.metadata.officialNote || '',
    })),
  };
}
