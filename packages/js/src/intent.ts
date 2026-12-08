import * as fs from 'fs';
import * as path from 'path';
import { normalize } from './normalizer';
import { darjaSimilarity } from './phonetic';

export type IntentType =
  | 'ORDER'
  | 'PRICE_INQUIRY'
  | 'AVAILABILITY_INQUIRY'
  | 'DELIVERY_INQUIRY'
  | 'COMPLAINT'
  | 'GREETING'
  | 'UNKNOWN';

export interface IntentResult {
  intent: IntentType;
  confidence: number;
  matchedKeywords: string[];
}

const INTENT_RULES: Array<{ intent: IntentType; keywords: string[] }> = [
  {
    intent: 'COMPLAINT',
    keywords: [
      'مكسرة', 'مكسر', 'ما وصلتش', 'ما لحقتش', 'روطار', 'سلعة عيانة', 'سلعة ميتة', 'حشيتوهالي',
      'حشاوها لي', 'بدلوهالي', 'روتور', 'رجعولي دراهمي', 'نرجع دراهمي', 'ما رديتوش', 'حقار', 'سراقين', 'سرقة',
      'فضيحة', 'سلعة مفاتشة', 'ماشي كيما الفوتو', 'ماشي كيما التصويرة', 'ناقصة', 'معطوبة', 'مخدوعة',
      'خاسر', 'خربان', 'مشي مشحونة', 'ماشي مشحونة', 'ما توصلنيش',
      'reclamation', 'retour', 'casse', 'mfetcha', 'retard', 'ma wesletch', '7chawhali',
      'arnaque', 'ser9a', 'khorda', 'naqsa', 'khasser', 'khreban', 'rembourser', 'nerja3 drahmi', 'machi mchou7na', 'machi mchouhna',
    ],
  },
  {
    intent: 'ORDER',
    keywords: [
      'كوموندي', 'نكوموندي', 'كومونديلي', 'كوموندالي', 'باغي نشري', 'راني باغي', 'باغي', 'حاب نشري',
      'حبيت نشري', 'راني حاب', 'حاب', 'حبيت', 'ابعثلي', 'ابعثهالي', 'ابعثوهالي', 'احجزلي', 'حجز', 'احجز',
      'راني شاري', 'نشريها', 'نشري', 'نخلصك', 'جيبهالي', 'حاب نطلب', 'طلب شراء', 'نحتاج حبة', 'نحتاج زوج', 'نحتاج',
      'commander', 'ncommander', 'ncomondi', 'nkomondi', 'komondi', 'kumundi', 'baghi nchri', 'rani baghi', 'baghi', 'hab nchri', '7ab nchri',
      'rani hab', 'rani 7ab', 'hab', '7ab', 'habb', 'nchri', 'chrit', 'nchriha', 'nchrihoum',
      'ab3atli', 'ab3athali', 'livrili', 'livrihali', 'livreli', '7jezli', 'reserver', 'je veux acheter',
    ],
  },
  {
    intent: 'DELIVERY_INQUIRY',
    keywords: [
      'شحال التوصيل', 'كاين توصيل', 'توصلو', 'توصيل لـ', 'توصيل', 'ليفريزون', 'شحال ليفريزون', 'تاريخ التوصيل',
      'وقتاش تلحق', 'وقتاش يوصل', 'شحال تاخذ وقت', 'توصلوها', 'توصيل مجاني', 'شحال فالدار',
      'livraison', 'livrison', 'livareson', 'chhal livraison', 'toussil', 'twaslou', 'we9tach tel7a9', 'wektach telhaq',
      'chhal w9t', 'livraison gratuite', 'frais de livraison', 'delai', 'tarikh ltawsil',
      'tawsil', 'tawsel', 'tawssil', 'twasil', 'twesil', 'yousel', 'ywsal', 'livarez',
    ],
  },
  {
    intent: 'PRICE_INQUIRY',
    keywords: [
      'شحال', 'بشحال', 'بقداش', 'قداش', 'سومة', 'شحال السومة', 'شحال يدير', 'شحال دير',
      'شحال راها دير', 'بشحال هاذي', 'شحال تسوى', 'بري', 'بري تاعو', 'سعر', 'شحال السعر',
      'prix', 'bch7al', 'ch7al', 'bchhal', 'chhal', '9dach', 'qadach', 'souma', 'c combien',
      'combien', 'chhal ydir', 'chhal tdir', 'ch7al ydir', 'tarif', 'reduction', 'promo',
      'الأسعار', 'أسعار', 'الاسعار', 'اسعار', 'التمن', 'تخفيض', 'ريدوكسيون',
    ],
  },
  {
    intent: 'AVAILABILITY_INQUIRY',
    keywords: [
      'كاينة', 'كاين', 'كاينين', 'متوفرة', 'متوفر', 'مازالت', 'مازال كاين', 'مازال كاينة',
      'ديسبو', 'مازالت عندكم', 'عندكم منها', 'كاش ما بقا', 'كاش جديد', 'كاين ستوك',
      'kayen', 'kayna', 'dispo', 'disponible', 'mazal', 'mazal kayn', 'mazal kayna', '3andkom',
      'fih stock',
    ],
  },
  {
    intent: 'GREETING',
    keywords: [
      'سلام', 'سلام عليكم', 'السلام عليكم', 'صباح الخير', 'مساء الخير', 'يعطيك الصحة', 'صحيت',
      'واش راك', 'كيراك', 'كيراكم', 'شراكم', 'واش خويا', 'عيشك', 'خويا لعزيز', 'ربي يحفظك',
      'salam', 'slm', 'salam alikoum', 'sbah lkhir', 'msa lkhir', 'sahit', 'kirak', 'wach rak',
      'wach rakom', 'slt', 'salut', 'rak labas', 'labas', 'koulchi mlih', 'marhaba', 'azul', 'bonjour', 'bonsoir',
    ],
  },
];

// Info-seeking markers: bare intent verbs ('حاب', 'نحتاج', 'باغي') combined with
// one of these signal an *inquiry*, not a purchase order.
const INQUIRY_MARKERS = [
  'نعرف', 'نحب نعرف', 'تفاصيل', 'كيفاش', 'كيف', 'معلومات', 'اشرح', 'اشرحلي', 'شرّح', 'شرحلي', 'قولي', 'قوللي',
  'واش هو', 'واش هي', 'وش هو', 'وش هي', 'واش راه', 'علاش', 'raka wela',
  'kifach', 'kifesh', 'kif', 'n3ref', 'n7eb n3ref', 'detail', 'details', 'info',
  'explique', 'expliquer', 'montrer', 'montre', 'wach', 'c est quoi', "c'est quoi", 'cest quoi',
];

// Concrete purchase-action verbs. Presence of one keeps ORDER even alongside an
// inquiry marker (e.g. 'حاب نكوموندي'); only their absence lets an inquiry win.
const STRONG_ORDER_VERBS = [
  'كوموندي', 'نكوموندي', 'كومونديلي', 'كوموندالي', 'نشري', 'نطلب', 'نحجز', 'احجز', 'ابعث', 'نشريها', 'نشريهم',
  'commander', 'ncommander', 'commande', 'reserver', 'reservation', 'acheter', 'achete', 'buy', 'je veux acheter',
  'nchri', 'nchriha', 'nchrihoum', 'ab3at', '7jez', 'baghi nchri', 'hab nchri', '7ab nchri', 'chrit', 'livrili', 'livrer',
];

const KW_REGEX_CACHE = new Map<string, RegExp>();

function getKwPattern(kw: string): RegExp {
  let pat = KW_REGEX_CACHE.get(kw);
  if (pat) return pat;
  const cleanKw = kw.replace(/ـ+$/, '').trim();
  const esc = cleanKw.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  if (/[a-zA-Z]/.test(cleanKw)) {
    pat = new RegExp(`(?<![a-zA-Z0-9])${esc}(?![a-zA-Z0-9])`);
  } else {
    pat = new RegExp(`(?<![\\u0600-\\u06FFa-zA-Z0-9])(?:وال|بال|فال|ال|لل|و|ف|ب|ل)?${esc}(?![\\u0600-\\u06FFa-zA-Z0-9])`);
  }
  KW_REGEX_CACHE.set(kw, pat);
  return pat;
}

function matchesKw(kw: string, surfaces: string[]): boolean {
  const kwLow = kw.toLowerCase().replace(/ـ+$/, '').trim();
  if (!kwLow) return false;
  const kwNorm = normalize(kwLow);
  const variants = kwNorm === kwLow ? [kwLow] : [kwLow, kwNorm];
  for (const v of variants) {
    const pat = getKwPattern(v);
    for (const s of surfaces) {
      if (s.includes(v) && pat.test(s)) return true;
    }
  }
  return false;
}

const PHONETIC_INTENT_TARGETS: Array<[IntentType, string[]]> = [
  ['COMPLAINT', ['سراقين', 'حشيتوهالي', 'مكسرة', 'روطار', 'ارناك']],
  ['ORDER', ['نكوموندي', 'كوموندي', 'commander', 'احجزلي']],
  ['DELIVERY_INQUIRY', ['ليفريزون', 'توصيل', 'livraison', 'tawsil']],
  ['PRICE_INQUIRY', ['بشحال', 'شحال', 'السومة', 'souma']],
  ['AVAILABILITY_INQUIRY', ['متوفر', 'ديسبو', 'disponible']],
  ['GREETING', ['سلام', 'صباح', 'bonjour']],
];

interface IntentModel {
  classes?: string[];
  priors?: number[];
  weights?: Record<string, number[]>;
}

let _intentModelCache: IntentModel | null | undefined;
const RE_ML_TOK = /[\u0600-\u06FFa-zA-Z0-9_#]+|[\u{1F300}-\u{1FAFF}\u2600-\u27BF]/gu;
const RE_HAS_LETTER = /[a-zA-Z\u0600-\u06FF]/;
const NEG_ML = new Set(['ما', 'مش', 'ماشي', 'مشي', 'موش', 'لا', 'والو', 'غير', 'ma', 'machi', 'mechi', 'pas', 'walou', 'walo']);

function loadIntentModel(): IntentModel | null {
  if (_intentModelCache !== undefined) return _intentModelCache;
  const p = path.join(__dirname, '..', 'data', 'intent_model.json');
  if (!fs.existsSync(p)) {
    _intentModelCache = null;
    return null;
  }
  _intentModelCache = JSON.parse(fs.readFileSync(p, 'utf-8')) as IntentModel;
  return _intentModelCache;
}

function predictMlIntent(text: string): { intent: IntentType; confidence: number } | null {
  const model = loadIntentModel();
  if (!model?.weights || !model.classes || !model.priors) return null;
  const classes = model.classes;
  const priors = model.priors;
  const nCls = classes.length;
  if (priors.length !== nCls) return null;

  let t = text.toLowerCase().replace(/https?:\/\/\S+|www\.\S+/gi, ' ').replace(/[\u064B-\u065F\u0670\u0640]/g, '');
  t = t.replace(/[أإآ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي').replace(/(.)\1{2,}/g, '$1$1');
  const toks = t.match(RE_ML_TOK) || [];
  const feats: Record<string, number> = {};
  const add = (k: string, v: number) => { feats[k] = (feats[k] || 0) + v; };

  for (let i = 0; i < toks.length; i++) {
    add(toks[i], 1);
    if (i > 0 && NEG_ML.has(toks[i - 1])) add(`neg:${toks[i]}`, 1);
  }
  for (let i = 0; i < toks.length - 1; i++) add(`${toks[i]}_${toks[i + 1]}`, 1);
  for (const w of toks) {
    if (!RE_HAS_LETTER.test(w) || w.length < 3) continue;
    const pad = `<${w}>`;
    for (let j = 0; j <= pad.length - 3; j++) add(`c3:${pad.slice(j, j + 3)}`, 0.7);
    if (w.length >= 4) for (let j = 0; j <= pad.length - 4; j++) add(`c4:${pad.slice(j, j + 4)}`, 0.7);
    if (w.length >= 5) for (let j = 0; j <= pad.length - 5; j++) add(`c5:${pad.slice(j, j + 5)}`, 0.55);
  }

  const scores = [...priors];
  let normSq = 0;
  const active: Array<{ row: number[]; v: number }> = [];
  for (const [f, cnt] of Object.entries(feats)) {
    const row = model.weights[f];
    if (row && row.length > nCls) {
      const v = (1 + Math.log(cnt)) * row[nCls];
      normSq += v * v;
      active.push({ row, v });
    }
  }
  if (normSq <= 0) return null;
  const inv = 1 / Math.sqrt(normSq);
  for (const item of active) {
    const x = item.v * inv;
    for (let c = 0; c < nCls; c++) scores[c] += item.row[c] * x;
  }
  const maxS = Math.max(...scores);
  const exps = scores.map((s) => Math.exp(Math.max(-40, s - maxS)));
  const tot = exps.reduce((a, b) => a + b, 0) || 1;
  const probs = exps.map((e) => e / tot);
  let bestI = 0;
  for (let i = 1; i < nCls; i++) if (probs[i] > probs[bestI]) bestI = i;
  const bestCls = classes[bestI] as IntentType;
  if (bestCls === 'UNKNOWN' || probs[bestI] < 0.52) return null;
  return { intent: bestCls, confidence: Math.round(probs[bestI] * 10000) / 10000 };
}

export function identifyIntent(text: string): IntentResult {
  if (!text) {
    return { intent: 'UNKNOWN', confidence: 0, matchedKeywords: [] };
  }

  const lower = text.toLowerCase();
  const normText = normalize(lower);
  const collapsedText = normText.replace(/([a-zA-Z\u0621-\u065F\u0670-\u06D3\u06FA-\u06FF])\1+/g, '$1');
  const surfaces = [lower, normText, collapsedText];
  const scores: Record<IntentType, string[]> = {
    COMPLAINT: [],
    ORDER: [],
    DELIVERY_INQUIRY: [],
    PRICE_INQUIRY: [],
    AVAILABILITY_INQUIRY: [],
    GREETING: [],
    UNKNOWN: [],
  };

  for (const rule of INTENT_RULES) {
    for (const kw of rule.keywords) {
      if (matchesKw(kw, surfaces)) {
        scores[rule.intent].push(kw);
      }
    }
  }

  const inquiryMarker = INQUIRY_MARKERS.some((m) => matchesKw(m, [lower, normText]));
  const inquiryCommerce =
    scores.DELIVERY_INQUIRY.length > 0 || scores.PRICE_INQUIRY.length > 0 || scores.AVAILABILITY_INQUIRY.length > 0;
  const orderStrong = STRONG_ORDER_VERBS.some((v) => matchesKw(v, surfaces));
  const suppressOrder = inquiryMarker && inquiryCommerce && scores.ORDER.length > 0 && !orderStrong;

  const businessPriority: IntentType[] = ['COMPLAINT'];
  if (!suppressOrder) businessPriority.push('ORDER');
  businessPriority.push('DELIVERY_INQUIRY', 'PRICE_INQUIRY', 'AVAILABILITY_INQUIRY');

  let bestIntent: IntentType = 'UNKNOWN';
  let bestKeywords: string[] = [];

  for (const intent of businessPriority) {
    const kws = scores[intent];
    if (kws.length > 0) {
      bestIntent = intent;
      bestKeywords = kws;
      break;
    }
  }

  if (bestIntent === 'UNKNOWN' && scores.GREETING.length > 0) {
    bestIntent = 'GREETING';
    bestKeywords = scores.GREETING;
  }

  // Phonetic fallback
  if (bestIntent === 'UNKNOWN') {
    const toks = text.match(/[a-zA-Z0-9\u0600-\u06FF']{4,}/g) || [];
    for (const [pIntent, targets] of PHONETIC_INTENT_TARGETS) {
      let hitPh: string | null = null;
      for (const tok of toks) {
        for (const tgt of targets) {
          if (darjaSimilarity(tok, tgt) >= 0.85) {
            hitPh = `${tok}~${tgt}`;
            break;
          }
        }
        if (hitPh) break;
      }
      if (hitPh) {
        bestIntent = pIntent;
        bestKeywords = [hitPh];
        break;
      }
    }
  }

  // ML fallback
  if (bestIntent === 'UNKNOWN') {
    const mlPred = predictMlIntent(text);
    if (mlPred) {
      return { intent: mlPred.intent, confidence: mlPred.confidence, matchedKeywords: ['ml:tfidf_logreg'] };
    }
  }

  if (bestIntent === 'UNKNOWN') {
    return { intent: 'UNKNOWN', confidence: 0, matchedKeywords: [] };
  }

  const confidence = Math.min(0.99, Math.round((0.70 + bestKeywords.length * 0.1) * 100) / 100);
  return {
    intent: bestIntent,
    confidence,
    matchedKeywords: bestKeywords,
  };
}
