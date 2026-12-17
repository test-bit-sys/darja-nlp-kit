/**
 * Algerian E-Commerce COD Order Extraction, Retour Risk Scoring & Carrier Payloads.
 *
 * Zero-dependency module that turns messy Algerian Darja/Arabizi/French customer
 * messages into validated, carrier-ready JSON payloads for Yalidine, ZR Express,
 * Maystro Delivery, and Guepex Express, complete with fake-order / retour risk flags.
 */
import { extractCommunes, resolveCommune } from './communes';
import { extractEntities, getWilayaByCode } from './entities';
import { detectEscalation } from './escalation';
import { identifyIntent } from './intent';
import { extractNer } from './ner';
import { detectProfanity } from './profanity';
import { estimateAlgerianShipping } from './tools_dz';

export type OrderRiskLevel = 'LOW' | 'MEDIUM' | 'HIGH';

export interface OrderExtractOptions {
  fromWilaya?: number | string;
  defaultCarrier?: string;
  productPriceDzd?: number;
  productName?: string;
}

export interface OrderPayload {
  rawText: string;
  intent: string;
  customerName: string | null;
  phone: string | null;
  phoneOperator: string | null;
  whatsappUrl: string | null;
  isValidMobile: boolean;
  wilaya: { code: number; codeStr: string; nameAr: string; nameFr: string } | null;
  commune: { nameAr: string; nameFr: string; postalCode: string | null; daira: string | null } | null;
  streetAddress: string | null;
  deliveryMode: 'home' | 'stop_desk';
  deliveryModeExplicit: boolean;
  carrier: string;
  paymentMethod: string;
  quantities: Array<{ value: number; unit: string; raw: string }>;
  totalUnits: number;
  colors: string[];
  sizes: string[];
  mentionedPriceDzd: number | null;
  shippingEstimateDzd: number | null;
  codTotalDzd: number | null;
  completenessScore: number;
  missingFields: string[];
  readyForDispatch: boolean;
  riskLevel: OrderRiskLevel;
  riskScore: number;
  riskFlags: string[];
  carrierPayloads: Record<string, Record<string, any>>;
}

const CARRIER_MAP: Record<string, string> = {
  YALIDINE: 'yalidine',
  ZR_EXPRESS: 'zr_express',
  MAYSTRO: 'maystro',
  GUEPEX: 'guepex',
  PROCOLIS: 'procolis',
  EMS: 'ems',
  KAZITOUR: 'kazitour',
};

const RE_STREET_ADDRESS =
  /(?:^|[\s,،؛\-])((?:حي|عمارة|شارع|طريق|تجزئة|اقامة|إقامة|قرب|قدام|أمام|امام|مقابل|cit[eé]|rue|lotissement|lot|b[aâ]timent|bt|r[eé]sidence|quartier|pr[eè]s\s+de)\s+[^\n,،;!؟]{2,65})/i;
const RE_PHONE_CUT = /(?:\+213|00213|0)[5-7]\d[\d\s.\-]{6,}/;
const RE_REPEATED_RUN = /(\d)\1{5,}/;

function extractStreetAddress(text: string): string | null {
  const m = RE_STREET_ADDRESS.exec(text);
  if (!m) return null;
  const addr = m[1].trim().split(RE_PHONE_CUT)[0].replace(/^[\s\-،,.]+|[\s\-،,.]+$/g, '');
  return addr.length >= 4 ? addr : null;
}

function isFakeRepeatedPhone(normalizedPhone: string): boolean {
  const digits = normalizedPhone.replace(/\D/g, '');
  if (digits.length < 9) return false;
  const tail = digits.slice(2);
  if (new Set(tail.split('')).size <= 2) return true;
  if (RE_REPEATED_RUN.test(digits)) return true;
  return false;
}

function splitName(fullName: string | null): [string, string] {
  if (!fullName) return ['', ''];
  const parts = fullName.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return ['', ''];
  if (parts.length === 1) return [parts[0], ''];
  return [parts[0], parts.slice(1).join(' ')];
}

export function extractOrderPayload(text: string, options: OrderExtractOptions = {}): OrderPayload {
  const fromWilaya = options.fromWilaya ?? 16;
  const defaultCarrier = (options.defaultCarrier || 'yalidine').toLowerCase().trim() || 'yalidine';
  const productPriceDzd = options.productPriceDzd;
  const productName = options.productName || '';

  if (!text || !text.trim()) {
    return {
      rawText: text || '',
      intent: 'UNKNOWN',
      customerName: null,
      phone: null,
      phoneOperator: null,
      whatsappUrl: null,
      isValidMobile: false,
      wilaya: null,
      commune: null,
      streetAddress: null,
      deliveryMode: 'home',
      deliveryModeExplicit: false,
      carrier: defaultCarrier,
      paymentMethod: 'COD',
      quantities: [],
      totalUnits: 1,
      colors: [],
      sizes: [],
      mentionedPriceDzd: null,
      shippingEstimateDzd: null,
      codTotalDzd: null,
      completenessScore: 0,
      missingFields: ['phone', 'wilaya', 'commune', 'customer_name'],
      readyForDispatch: false,
      riskLevel: 'HIGH',
      riskScore: 0.65,
      riskFlags: ['MISSING_PHONE', 'MISSING_WILAYA'],
      carrierPayloads: {},
    };
  }

  const ents = extractEntities(text);
  const intentRes = identifyIntent(text);
  const esc = detectEscalation(text);
  const prof = detectProfanity(text);
  const nerRes = extractNer(text, ['PERSON']);
  const communeHits = extractCommunes(text);

  // 1. Customer Name
  const personEnts = nerRes.entities.filter((e) => e.label === 'PERSON');
  const customerName: string | null = personEnts.length > 0 ? String(personEnts[0].value) : null;

  // 2. Phone & Operator
  let phone: string | null = null;
  let phoneOperator: string | null = null;
  let whatsappUrl: string | null = null;
  let isValidMobile = false;
  if (ents.phones && ents.phones.length > 0) {
    const mob = ents.phones.find(
      (p) => p.normalized.length === 10 && ['05', '06', '07'].includes(p.normalized.slice(0, 2))
    );
    const chosen = mob || ents.phones[0];
    phone = chosen.normalized;
    phoneOperator = chosen.operator ?? null;
    whatsappUrl = chosen.whatsappUrl ?? null;
    isValidMobile = phone.length === 10 && ['05', '06', '07'].includes(phone.slice(0, 2));
  }

  // 3. Wilaya & Commune
  let wilayaObj: { code: number; codeStr: string; nameAr: string; nameFr: string } | null = null;
  let communeObj: { nameAr: string; nameFr: string; postalCode: string | null; daira: string | null } | null = null;

  if (ents.wilayas.length > 0) {
    const w = ents.wilayas[0];
    wilayaObj = { code: w.code, codeStr: w.codeStr, nameAr: w.nameAr, nameFr: w.nameFr };
    if (w.commune) {
      const resolvedC = resolveCommune(w.commune);
      if (resolvedC) {
        communeObj = {
          nameAr: resolvedC.nameAr,
          nameFr: resolvedC.nameFr,
          postalCode: resolvedC.postalCode || null,
          daira: resolvedC.daira || null,
        };
      } else {
        communeObj = { nameAr: w.commune, nameFr: w.commune, postalCode: null, daira: null };
      }
    }
  }

  if (!communeObj && communeHits.length > 0) {
    const cm = communeHits[0];
    communeObj = {
      nameAr: cm.nameAr,
      nameFr: cm.nameFr,
      postalCode: cm.postalCode || null,
      daira: cm.daira || null,
    };
    if (!wilayaObj) {
      const wLookup = getWilayaByCode(cm.wilayaCode);
      wilayaObj = {
        code: cm.wilayaCode,
        codeStr: String(cm.wilayaCode).padStart(2, '0'),
        nameAr: wLookup?.name_ar || '',
        nameFr: wLookup?.name_fr || '',
      };
    }
  }

  const streetAddress = extractStreetAddress(text);

  // 4. Delivery mode, carrier & payment
  let deliveryMode: 'home' | 'stop_desk' = 'home';
  let deliveryModeExplicit = false;
  if (ents.deliveryMode) {
    deliveryModeExplicit = true;
    deliveryMode = ents.deliveryMode.mode === 'STOP_DESK' ? 'stop_desk' : 'home';
  }

  let carrier = defaultCarrier;
  if (ents.deliveries && ents.deliveries.length > 0) {
    carrier = CARRIER_MAP[ents.deliveries[0].company] || carrier;
  }

  const paymentMethod = ents.payments.length > 0 ? ents.payments[0].type : 'COD';

  // 5. Quantities, attributes & pricing
  const quantities = (ents.quantities || []).map((q) => ({ value: q.value, unit: q.unit, raw: q.raw }));
  const totalUnits =
    quantities.length > 0 ? Math.max(1, Math.trunc(quantities.reduce((s, q) => s + q.value, 0))) : 1;
  const colors = ents.attributes ? [...ents.attributes.colors] : [];
  const sizes = ents.attributes ? [...ents.attributes.sizes] : [];

  let mentionedPriceDzd: number | null = null;
  for (const p of ents.prices) {
    if (p.amount !== null && p.amount !== undefined) {
      mentionedPriceDzd = Number(p.amount);
      break;
    }
  }

  let shippingEstimateDzd: number | null = null;
  if (wilayaObj) {
    const ship = estimateAlgerianShipping({
      toWilaya: wilayaObj.code,
      fromWilaya,
      mode: deliveryMode,
      carrier,
    });
    if (typeof ship.estimated_price_dzd === 'number') {
      shippingEstimateDzd = Math.round(ship.estimated_price_dzd);
    }
  }

  let baseProductTotal: number | null = null;
  if (productPriceDzd !== undefined && productPriceDzd !== null) {
    baseProductTotal = Number(productPriceDzd) * totalUnits;
  } else if (mentionedPriceDzd !== null) {
    baseProductTotal = mentionedPriceDzd;
  }

  const codTotalDzd =
    baseProductTotal !== null ? Math.round((baseProductTotal + (shippingEstimateDzd || 0)) * 100) / 100 : null;

  // 6. Completeness & Retour / Fake-Order Risk Scoring
  const missingFields: string[] = [];
  let comp = 0;
  if (isValidMobile) comp += 0.35;
  else missingFields.push('phone');
  if (wilayaObj) comp += 0.3;
  else missingFields.push('wilaya');
  if (communeObj) comp += 0.15;
  else missingFields.push('commune');
  if (quantities.length > 0 || colors.length > 0 || sizes.length > 0) comp += 0.1;
  if (customerName || streetAddress) comp += 0.1;
  if (!customerName) missingFields.push('customer_name');
  const completenessScore = Math.round(Math.min(1, comp) * 100) / 100;

  const riskFlags: string[] = [];
  let riskRaw = 0;
  if (esc.needsEscalation) {
    riskFlags.push('ESCALATION_DETECTED');
    riskRaw += 0.55;
  }
  if (prof.isProfane) {
    riskFlags.push('PROFANITY_DETECTED');
    riskRaw += 0.45;
  }
  if (!phone) {
    riskFlags.push('MISSING_PHONE');
    riskRaw += 0.35;
  } else if (!isValidMobile) {
    riskFlags.push('INVALID_OR_LANDLINE_PHONE');
    riskRaw += 0.25;
  } else if (isFakeRepeatedPhone(phone)) {
    riskFlags.push('FAKE_REPEATED_DIGITS_PHONE');
    riskRaw += 0.55;
  }
  if (!wilayaObj) {
    riskFlags.push('MISSING_WILAYA');
    riskRaw += 0.3;
  }
  if (deliveryMode === 'home' && !communeObj) {
    riskFlags.push('MISSING_COMMUNE_FOR_HOME_DELIVERY');
    riskRaw += 0.1;
  }
const RE_DZ_SCAM_PHISHING =
  /(?:ابعثلي\s+الكود|أبعثلي\s+الكود|اعطيني\s+الكود|الكود\s+اللي\s+جاك|كود\s+(?:التأكيد|التفعيل|بريدي\s*موب|الذهبية)|صورة\s+(?:البطاقة\s+)?الذهبية\s*(?:من\s+الوجهين|recto|verso)|رقم\s+cvv|الرقم\s+السري\s+تاع\s+(?:البطاقة|بريدي)|code\s+(?:otp|sms|secret|cvv|baridimob|confirmation\s+baridimob)|photo\s+(?:carte\s+)?edahabia\s+recto\s*verso|mot\s+de\s+passe\s+baridimob|ربحت\s+(?:جائزة|مبلغ|هاتف)\s+مع\s+(?:بريد\s+الجزائر|موبيليس|جيزي|أوريدو))/i;

  if (paymentMethod === 'COD' && codTotalDzd !== null && codTotalDzd >= 30000 && (!communeObj || !customerName)) {
    riskFlags.push('HIGH_VALUE_COD_UNVERIFIED');
    riskRaw += 0.15;
  }
  if (RE_DZ_SCAM_PHISHING.test(text)) {
    riskFlags.push('SCAM_PHISHING_SIGNAL');
    riskRaw += 0.75;
  }

  const riskScore = Math.round(Math.min(1, riskRaw) * 100) / 100;
  const riskLevel: OrderRiskLevel = riskScore >= 0.5 ? 'HIGH' : riskScore >= 0.25 ? 'MEDIUM' : 'LOW';

  const readyForDispatch = Boolean(
    isValidMobile && wilayaObj !== null && !esc.needsEscalation && !prof.isProfane && riskLevel !== 'HIGH'
  );

  // 7. Carrier-Ready Payloads
  const [firstname, familyname] = splitName(customerName);
  const wNameFr = wilayaObj ? wilayaObj.nameFr : '';
  const wCode = wilayaObj ? wilayaObj.code : null;
  const cNameFr = communeObj ? communeObj.nameFr : '';
  const addrLine = [streetAddress, cNameFr, wNameFr].filter(Boolean).join(' - ');
  const attrsDesc = [productName, colors.join(', '), sizes.join(', ')].filter(Boolean).join(' / ');
  const prodList = attrsDesc ? `${totalUnits}x ${attrsDesc}` : `${totalUnits}x article`;
  const priceVal = codTotalDzd !== null ? Math.round(codTotalDzd) : 0;
  const isStopdesk = deliveryMode === 'stop_desk';

  const carrierPayloads: Record<string, Record<string, any>> = {
    yalidine: {
      firstname,
      familyname,
      contact_phone: phone || '',
      address: addrLine,
      to_commune_name: cNameFr,
      to_wilaya_name: wNameFr,
      is_stopdesk: isStopdesk,
      freeshipping: false,
      price: priceVal,
      product_list: prodList,
    },
    zr_express: {
      Client: customerName || '',
      MobileA: phone || '',
      Adresse: addrLine,
      IDWilaya: wCode,
      Commune: cNameFr,
      TypeLivraison: isStopdesk ? 1 : 0,
      Total: priceVal,
      TProduit: prodList,
    },
    maystro: {
      customer_name: customerName || '',
      customer_phone: phone || '',
      destination_text: addrLine,
      wilaya: wCode,
      commune: cNameFr,
      delivery_type: isStopdesk ? 1 : 0,
      total_price: priceVal,
      product_summary: prodList,
    },
    guepex: {
      firstname,
      familyname,
      contact_phone: phone || '',
      address: addrLine,
      to_commune_name: cNameFr,
      to_wilaya_name: wNameFr,
      is_stopdesk: isStopdesk,
      price: priceVal,
      product_list: prodList,
    },
  };

  return {
    rawText: text,
    intent: intentRes.intent,
    customerName,
    phone,
    phoneOperator,
    whatsappUrl,
    isValidMobile,
    wilaya: wilayaObj,
    commune: communeObj,
    streetAddress,
    deliveryMode,
    deliveryModeExplicit,
    carrier,
    paymentMethod,
    quantities,
    totalUnits,
    colors,
    sizes,
    mentionedPriceDzd,
    shippingEstimateDzd,
    codTotalDzd,
    completenessScore,
    missingFields,
    readyForDispatch,
    riskLevel,
    riskScore,
    riskFlags,
    carrierPayloads,
  };
}
