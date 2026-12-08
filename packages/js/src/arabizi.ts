import { ArabiziOptions, ArabiziRules } from './types';
import * as path from 'path';
import * as fs from 'fs';

let _rules: ArabiziRules | null = null;
let _frenchWhitelistSet: Set<string> | null = null;
let _reverseOverrides: Record<string, string> | null = null;

const PUNCT_WRAP = /^([^\w\u0600-\u06FF]*)(.*?)([^\w\u0600-\u06FF]*)$/;
const RE_TASHKEEL = /[\u064B-\u065F\u0670\u0640]/g;
const RE_ARABIC_START = /^[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]/;
const RE_LETTER = /[a-zA-Z\u0600-\u06FF]/;

const CANONICAL_AR_TO_AZ: Record<string, string> = {
  سلام: 'salam', السلام: 'salam', عليكم: 'alikoum', صباح: 'sbah', مساء: 'msa', الخير: 'lkhir',
  صافا: 'cv', لاباس: 'labas', الحمد: 'hamdoulah', 'ان شاء الله': 'nchallah', 'ما شاء الله': 'machallah',
  بزاف: 'bezzaf', شوية: 'chwiya', خويا: 'khouya', اختي: 'khti', صاحبي: 'sahbi', خاوتي: 'khouti',
  واش: 'wach', وش: 'wch', شنو: 'chnou', واشنو: 'wachnou', شوالا: 'chwala', شحال: 'ch7al',
  بشحال: 'bch7al', قداش: '9dach', بقداش: 'b9dach', علاه: '3lah', علاش: '3lach', كيفاش: 'kifach',
  وقتاش: 'we9tach', شكون: 'chkoun', وين: 'win', مليح: 'mli7', مليحة: 'mli7a', هايل: 'hayel',
  هايلة: 'hayla', شابة: 'chaba', شباب: 'chbab', غايا: 'ghaya', باهي: 'bahi', عيان: '3ayan',
  عيانة: '3ayana', غالي: 'ghali', غالية: 'ghalya', رخيص: 'rkhis', معليش: 'ma3lich', بصح: 'bessah',
  برك: 'bark', والو: 'walou', ديما: 'dima', جامي: 'jamais', درك: 'drk', ضرك: 'drk',
  دروك: 'dork', غدوة: 'ghodwa', ليوما: 'lyoum', البارح: 'lbareh', كاين: 'kayen', كاينة: 'kayna',
  ماكاش: 'makach', مكانش: 'makach', ماشي: 'machi', راني: 'rani', راك: 'rak', راكي: 'raki',
  راهو: 'raho', راها: 'raha', حاب: '7ab', حبيت: '7abit', باغي: 'baghi', نشري: 'nchri',
  شريت: 'chrit', نكوموندي: 'ncommandi', كوموندي: 'commandi', توصيل: 'tawsil', للدار: 'ldar', دار: 'dar',
  بصحتك: 'bsa7tek', صحيت: 'sa7it', صحة: 'sa7a', عيشك: '3aychek', يعيشك: 'y3aychek', يعطيك: 'ya3tik',
  مرحبا: 'marhba', بيك: 'bik', ربي: 'rabi', يحفظك: 'ya7fdhek', يبارك: 'ybarek', والله: 'wallah',
  سومة: 'souma', السومة: 'souma', سلعة: 'sel3a', حبة: '7ba', حبات: '7bat', زوج: 'zouj',
  دراهم: 'drahem', مليون: 'melyoun', ملاين: 'mlayen', ملايين: 'mlayen', مليار: 'melyar', دورو: 'doro',
  الجزائر: 'dzayer', دزاير: 'dzayer', وهران: 'wahran', قسنطينة: 'constantine', تاع: 'ta3', نتاع: 'nta3',
  باش: 'bach', كيما: 'kima', عندي: '3andi', عندك: '3andek', عندكم: '3andkom', قولي: '9olli',
  قالي: '9ali', شوف: 'chouf', اسمع: 'asma3', ارواح: 'arwah', فهمت: 'fhamt', مافهمتش: 'mafhamtch',
  مريقل: 'mrigel', مريڤل: 'mrigel', مريقلة: 'mrigla', قاع: 'ga3', ڨاع: 'ga3', كولشي: 'koulchi',
  انا: 'ana', نتا: 'nta', نتي: 'nti', حنا: '7na', هوما: 'houma', هادا: 'hada', هادي: 'hadi', هادو: 'hadou',
  لا: 'la', ايه: 'eyh', واه: 'wah', خردة: 'khorda', سراقين: 'sera9in', حشيتوهالي: '7chawhali',
};

const AR_CHAR_TO_AZ: Record<string, string> = {
  أ: 'a', إ: 'i', آ: 'a', ا: 'a', ء: '2', ؤ: 'w', ئ: 'y', ى: 'a',
  ب: 'b', پ: 'p', ت: 't', ة: 'a', ث: 'th', ج: 'dj', چ: 'tch',
  ح: '7', خ: 'kh', د: 'd', ذ: 'dh', ر: 'r', ز: 'z',
  س: 's', ش: 'ch', ص: 's', ض: 'd', ط: 't', ظ: 'dh',
  ع: '3', غ: 'gh', ف: 'f', ڤ: 'g', گ: 'g', ق: '9', ك: 'k',
  ل: 'l', م: 'm', ن: 'n', ه: 'h', و: 'ou', ي: 'i',
};

function loadRules(): ArabiziRules {
  if (_rules) {
    return _rules;
  }
  const dataPath = path.join(__dirname, '..', 'data', 'arabizi_rules.json');
  const raw = fs.readFileSync(dataPath, 'utf-8');
  _rules = JSON.parse(raw) as ArabiziRules;
  _frenchWhitelistSet = new Set(_rules.french_whitelist || []);
  return _rules;
}

function loadReverseOverrides(): Record<string, string> {
  if (_reverseOverrides) return _reverseOverrides;
  const rev: Record<string, string> = { ...CANONICAL_AR_TO_AZ };
  const rules = loadRules();
  for (const [az, ar] of Object.entries(rules.overrides || {})) {
    if (ar.includes(' ')) continue;
    const normAr = ar.replace(/[أإآ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي');
    if (!(ar in rev)) rev[ar] = az;
    if (!(normAr in rev)) rev[normAr] = az;
  }
  _reverseOverrides = rev;
  return _reverseOverrides;
}

function isFrenchWord(word: string, rules: ArabiziRules): boolean {
  const lower = word.toLowerCase();
  if (_frenchWhitelistSet ? _frenchWhitelistSet.has(lower) : rules.french_whitelist.includes(lower)) {
    return true;
  }
  for (const suffix of rules.french_suffixes) {
    if (lower.endsWith(suffix) && lower.length > suffix.length + 2) {
      return true;
    }
  }
  return false;
}

function isStandaloneNumber(token: string): boolean {
  return /^\d+$/.test(token);
}

function hasAdjacentLetter(text: string, index: number): boolean {
  const before = index > 0 ? text[index - 1] : '';
  const after = index < text.length - 1 ? text[index + 1] : '';
  return RE_LETTER.test(before) || RE_LETTER.test(after);
}

function transliterateToken(token: string, rules: ArabiziRules): string {
  if (isStandaloneNumber(token)) {
    return token;
  }

  const lowerToken = token.toLowerCase();

  if (rules.overrides[lowerToken]) {
    return rules.overrides[lowerToken];
  }

  let result = '';
  let i = 0;

  while (i < lowerToken.length) {
    let matched = false;

    if (i + 1 < lowerToken.length) {
      const digraph = lowerToken.substring(i, i + 2);
      if (rules.digraphs[digraph]) {
        result += rules.digraphs[digraph];
        i += 2;
        matched = true;
      }
    }

    if (!matched) {
      const char = lowerToken[i];

      if (/[0-9]/.test(char) && rules.numbers[char]) {
        if (hasAdjacentLetter(lowerToken, i)) {
          result += rules.numbers[char];
        } else {
          result += char;
        }
        i++;
      } else if (rules.singles[char]) {
        result += rules.singles[char];
        i++;
      } else {
        result += char;
        i++;
      }
    }
  }

  return result;
}

export function arabiziToArabic(text: string, options?: ArabiziOptions): string {
  if (!text) {
    return '';
  }

  const rules = loadRules();
  const preserveFrench = options?.preserveFrench ?? true;
  const tokens = text.split(/(\s+)/);
  const result: string[] = [];

  for (const token of tokens) {
    if (/^\s+$/.test(token)) {
      result.push(token);
      continue;
    }

    if (!token) {
      continue;
    }

    const m = token.match(PUNCT_WRAP);
    const lead = m ? m[1] : '';
    const core = m ? m[2] : token;
    const trail = m ? m[3] : '';
    if (!core) {
      result.push(token);
      continue;
    }

    if (RE_ARABIC_START.test(core)) {
      result.push(token);
      continue;
    }

    if (preserveFrench && isFrenchWord(core, rules)) {
      result.push(token);
      continue;
    }

    result.push(`${lead}${transliterateToken(core, rules)}${trail}`);
  }

  return result.join('');
}

function transliterateArabicWord(word: string, revOverrides: Record<string, string>): string {
  const clean = word.replace(RE_TASHKEEL, '');
  if (!clean) return '';
  if (revOverrides[clean]) return revOverrides[clean];
  const norm = clean.replace(/[أإآ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي');
  if (revOverrides[norm]) return revOverrides[norm];

  const out: string[] = [];
  let startIdx = 0;
  if (clean.startsWith('ال') && clean.length >= 4) {
    out.push('el');
    startIdx = 2;
  }

  const n = clean.length;
  for (let i = startIdx; i < n; i++) {
    const ch = clean[i];
    if (ch === 'و') {
      out.push(i === startIdx || i === n - 1 ? 'w' : 'ou');
    } else if (ch === 'ي') {
      out.push(i === startIdx ? 'y' : 'i');
    } else if (ch === 'ا' && i === startIdx) {
      out.push('a');
    } else {
      out.push(AR_CHAR_TO_AZ[ch] ?? ch);
    }
  }
  return out.join('');
}

const AR_PHRASE_TO_AZ: ReadonlyArray<[string, string]> = [
  ['إن شاء الله', 'nchallah'],
  ['ان شاء الله', 'nchallah'],
  ['ما شاء الله', 'machallah'],
  ['الحمد لله', 'hamdoulah'],
  ['يعطيكم الصحة', 'ya3tikom sa7a'],
  ['يعطيك الصحة', 'ya3tik sa7a'],
  ['السلام عليكم', 'salam alaykom'],
  ['واش راكم', 'wach rakom'],
  ['واش راك', 'wach rak'],
  ['بارك الله فيك', 'baraka allah fik'],
  ['الله يبارك', 'allah ybarek'],
  ['عندك الحق', '3andek l7a9'],
];

export function arabicToArabizi(text: string): string {
  if (!text) return '';
  let pre = text.replace(RE_TASHKEEL, '');
  for (const [arPhr, azPhr] of AR_PHRASE_TO_AZ) {
    if (pre.includes(arPhr)) pre = pre.split(arPhr).join(azPhr);
  }
  const revOverrides = loadReverseOverrides();
  const tokens = pre.split(/(\s+)/);
  const result: string[] = [];

  for (const token of tokens) {
    if (/^\s+$/.test(token)) {
      result.push(token);
      continue;
    }
    if (!token) continue;

    const m = token.match(PUNCT_WRAP);
    const lead = m ? m[1] : '';
    const core = m ? m[2] : token;
    const trail = m ? m[3] : '';
    if (!core || !RE_ARABIC_START.test(core)) {
      result.push(token);
      continue;
    }
    result.push(`${lead}${transliterateArabicWord(core, revOverrides)}${trail}`);
  }
  return result.join('');
}

export { loadRules, isFrenchWord };
