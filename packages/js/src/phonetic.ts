/**
 * DarjaPhonex: Script-agnostic phonetic hashing and fuzzy matching for Algerian Darja.
 *
 * Maps Arabic script, Arabizi (with digits 2/3/5/7/8/9), and Algerian French loanwords
 * into a unified consonant-skeleton phonetic key so spelling variations match reliably.
 */

const RE_TASH = /[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]/g;
const RE_ELONG = /([a-zA-Z\u0621-\u065F\u0670-\u06D3\u06FA-\u06FF])\1{2,}/g;
const RE_TOKEN = /[a-zA-Z0-9\u0600-\u06FF]+/g;

const LATIN_DIGRAPHS: ReadonlyArray<[string, string]> = [
  ['eau', 'W'],
  ['ch', 'C'],
  ['sh', 'C'],
  ['kh', 'X'],
  ['gh', 'G'],
  ['dj', 'J'],
  ['dh', 'D'],
  ['th', 'T'],
  ['ph', 'F'],
  ['qu', 'Q'],
  ['ou', 'W'],
  ['oo', 'W'],
  ['au', 'W'],
  ['aw', 'W'],
  ['ai', 'Y'],
  ['ay', 'Y'],
  ['ei', 'Y'],
  ['ey', 'Y'],
  ['ee', 'Y'],
  ['ie', 'Y'],
];

const CHAR_MAP: Record<string, string> = {
  أ: '', إ: '', آ: '', ا: '', ء: '', ؤ: 'W', ئ: 'Y', ى: 'Y',
  ب: 'B', پ: 'P',
  ت: 'T', ط: 'T', ث: 'T', ة: '',
  ج: 'J', چ: 'C',
  ح: 'H', ه: 'H',
  خ: 'X',
  د: 'D', ض: 'D', ذ: 'D', ظ: 'D',
  ر: 'R',
  ز: 'Z',
  س: 'S', ص: 'S',
  ش: 'C',
  ع: '3',
  غ: 'G',
  ف: 'F', ڤ: 'F',
  ق: 'Q', ك: 'K', گ: 'Q',
  ل: 'L',
  م: 'M',
  ن: 'N',
  و: 'W',
  ي: 'Y',
  '2': '', '3': '3', '5': 'X', '7': 'H', '8': 'G', '9': 'Q',
  b: 'B', d: 'D', f: 'F', g: 'Q', h: 'H', j: 'J', k: 'K', l: 'L', m: 'M',
  n: 'N', p: 'P', q: 'Q', r: 'R', s: 'S', t: 'T', v: 'F', w: 'W', x: 'KS', y: 'Y', z: 'Z',
  a: '', e: '', i: 'Y', o: 'W', u: 'W',
  à: '', â: '', ä: '', é: '', è: '', ê: '', ë: '',
  î: 'Y', ï: 'Y', ô: 'W', ö: 'W', ù: 'W', û: 'W', ü: 'W',
  ç: 'S',
};

export interface FuzzyMatch {
  candidate: string;
  score: number;
  phoneticMatch: boolean;
}

function cleanForPhonetic(text: string): string {
  return (text || '').toLowerCase().replace(RE_TASH, '').replace(RE_ELONG, '$1').trim();
}

function phoneticToken(tok: string, stripArticle = false): string {
  if (!tok) return '';
  if (/^\d+$/.test(tok)) return tok;

  if (stripArticle) {
    if (tok.startsWith('ال') && tok.length >= 5) {
      tok = tok.slice(2);
    } else if (tok === 'el' || tok === 'al' || tok === 'l') {
      return '';
    }
  }

  const out: string[] = [];
  let sawSep = false;
  let i = 0;
  const n = tok.length;
  while (i < n) {
    let matchedDi = false;
    for (const [di, code] of LATIN_DIGRAPHS) {
      if (tok.startsWith(di, i)) {
        if (!out.length || out[out.length - 1] !== code || sawSep) {
          out.push(code);
        }
        sawSep = false;
        i += di.length;
        matchedDi = true;
        break;
      }
    }
    if (matchedDi) continue;

    const ch = tok[i];
    let code = '';
    if (ch === 'c') {
      const nxt = i + 1 < n ? tok[i + 1] : '';
      code = 'eiyéèê'.includes(nxt) ? 'S' : 'K';
    } else if (i === 0 && 'aeاأإآ2'.includes(ch)) {
      code = 'A';
    } else {
      code = CHAR_MAP[ch] ?? '';
    }

    if (code) {
      if (!out.length || out[out.length - 1] !== code || sawSep) {
        out.push(code);
      }
      sawSep = false;
    } else {
      sawSep = true;
    }
    i += 1;
  }

  return out.join('') || tok[0].toUpperCase();
}

export function darjaPhoneticKey(text: string, joinTokens = false, stripArticles = false): string {
  const cleaned = cleanForPhonetic(text);
  if (!cleaned) return '';
  const toks = cleaned.match(RE_TOKEN) || [];
  const keys = toks.map((t) => phoneticToken(t, stripArticles)).filter(Boolean);
  return joinTokens ? keys.join('') : keys.join(' ');
}

export function damerauLevenshtein(a: string, b: string): number {
  const la = a.length;
  const lb = b.length;
  if (la === 0) return lb;
  if (lb === 0) return la;

  const dp: number[][] = Array.from({ length: la + 1 }, () => new Array<number>(lb + 1).fill(0));
  for (let i = 0; i <= la; i++) dp[i][0] = i;
  for (let j = 0; j <= lb; j++) dp[0][j] = j;

  for (let i = 1; i <= la; i++) {
    const ai = a[i - 1];
    for (let j = 1; j <= lb; j++) {
      const cost = ai === b[j - 1] ? 0 : 1;
      let val = Math.min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost);
      if (i > 1 && j > 1 && ai === b[j - 2] && a[i - 2] === b[j - 1]) {
        val = Math.min(val, dp[i - 2][j - 2] + 1);
      }
      dp[i][j] = val;
    }
  }
  return dp[la][lb];
}

function editSim(a: string, b: string): number {
  if (!a && !b) return 1.0;
  if (!a || !b) return 0.0;
  if (a === b) return 1.0;
  const maxLen = Math.max(a.length, b.length);
  return Math.max(0.0, 1.0 - damerauLevenshtein(a, b) / maxLen);
}

function stripOptionalVowels(key: string): string {
  if (key.length <= 2) return key;
  return key[0] + key.slice(1).replace(/[YW]/g, '');
}

export function darjaSimilarity(a: string, b: string): number {
  const ca = cleanForPhonetic(a);
  const cb = cleanForPhonetic(b);
  if (!ca || !cb) return 0.0;
  if (ca === cb) return 1.0;

  const ka = darjaPhoneticKey(ca, true);
  const kb = darjaPhoneticKey(cb, true);
  if (ka && kb && ka === kb) return 0.96;

  const sa = stripOptionalVowels(ka);
  const sb = stripOptionalVowels(kb);
  if (sa && sb && sa === sb) return 0.92;

  const kaa = darjaPhoneticKey(ca, true, true);
  const kbb = darjaPhoneticKey(cb, true, true);
  if (kaa && kbb && kaa === kbb) return 0.93;

  const surfSim = editSim(ca, cb);
  const phonSim = Math.max(editSim(ka, kb), editSim(kaa, kbb));
  const skelSim = Math.max(editSim(sa, sb), editSim(stripOptionalVowels(kaa), stripOptionalVowels(kbb)));
  const best = Math.max(surfSim, 0.72 * phonSim + 0.28 * surfSim, 0.68 * skelSim + 0.32 * phonSim);
  return Math.round(Math.min(1.0, best) * 10000) / 10000;
}

export function fuzzyMatchTerm(
  query: string,
  candidates: string[],
  threshold = 0.78
): FuzzyMatch | null {
  if (!query || !candidates.length) return null;
  const qKey = darjaPhoneticKey(query, true);
  let best: FuzzyMatch | null = null;
  for (const cand of candidates) {
    if (!cand) continue;
    const score = darjaSimilarity(query, cand);
    if (score >= threshold && (!best || score > best.score)) {
      const cKey = darjaPhoneticKey(cand, true);
      best = {
        candidate: cand,
        score,
        phoneticMatch: Boolean(qKey && cKey && qKey === cKey),
      };
    }
  }
  return best;
}
