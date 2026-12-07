/**
 * Algerian Darja profanity, vulgarity, and toxic language detection and censorship.
 */
import * as path from 'path';
import * as fs from 'fs';

export type ProfanitySeverity = 'none' | 'low' | 'medium' | 'high';

export interface ProfanityMatch {
  term: string;
  category: string;
  severity: ProfanitySeverity;
  matchedText: string;
  start: number;
  end: number;
}

export interface ProfanityResult {
  isProfane: boolean;
  severity: ProfanitySeverity;
  matches: ProfanityMatch[];
  censoredText: string;
}

interface ProfanityTermItem {
  term: string;
  ar: string;
  arabizi: string[];
  category: string;
  severity: ProfanitySeverity;
}

interface ProfanityDataset {
  terms: ProfanityTermItem[];
}

let profanityData: ProfanityDataset | null = null;

function loadProfanityData(): ProfanityDataset {
  if (profanityData) return profanityData;

  const dataPath = path.resolve(__dirname, '../data/profanity.json');
  const raw = fs.readFileSync(dataPath, 'utf-8');
  profanityData = JSON.parse(raw) as ProfanityDataset;
  return profanityData;
}

function deobfuscateToken(tok: string): string {
  let t = tok.toLowerCase().replace(/[\u064B-\u065F\u0670\u0640]/g, '');
  t = t.replace(/(?<=[a-z0-9\u0600-\u06FF])[\*._\-!]+(?=[a-z0-9\u0600-\u06FF])/g, '');
  t = t.replace(/@/g, 'a').replace(/\$/g, 's');
  t = t.replace(/(.)\1{2,}/g, '$1$1');
  return t;
}

function normalizeForMatching(text: string): string {
  let t = text.toLowerCase();
  // Strip tashkeel and tatweel
  t = t.replace(/[\u064B-\u065F\u0670\u0640]/g, '');
  // Collapse repetitive chars (3+ down to 2)
  t = t.replace(/(.)\1{2,}/g, '$1$1');
  return t;
}

export interface ProfanityOptions {
  customTerms?: string[];
}

export function detectProfanity(text: string, options?: ProfanityOptions): ProfanityResult {
  if (!text || !text.trim()) {
    return {
      isProfane: false,
      severity: 'none',
      matches: [],
      censoredText: text
    };
  }

  const data = loadProfanityData();
  const termsList = [...(data.terms || [])];
  if (options?.customTerms) {
    for (const ct of options.customTerms) {
      if (ct && ct.trim()) {
        termsList.push({
          term: ct.trim(),
          ar: ct.trim(),
          arabizi: [ct.trim()],
          category: 'custom',
          severity: 'medium',
        });
      }
    }
  }
  const matches: ProfanityMatch[] = [];
  const matchedSpans: Array<[number, number]> = [];
  const normText = normalizeForMatching(text);
  const censoredChars = text.split('');

  const severityOrder: Record<ProfanitySeverity, number> = {
    none: 0,
    low: 1,
    medium: 2,
    high: 3
  };

  let highestSeverity: ProfanitySeverity = 'none';
  const compiledVariants: Array<{
    item: ProfanityTermItem;
    variant: string;
    variantLow: string;
    pattern: RegExp;
  }> = [];

  for (const item of termsList) {
    const variants: string[] = [];
    if (item.ar) variants.push(item.ar);
    if (item.arabizi) variants.push(...item.arabizi);

    for (const v of variants) {
      if (!v) continue;
      const escaped = v.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      const pattern = new RegExp(`(?<![\\w\\u0600-\\u06FF])${escaped}(?![\\w\\u0600-\\u06FF])`, 'gi');
      compiledVariants.push({ item, variant: v, variantLow: v.toLowerCase(), pattern });

      let m: RegExpExecArray | null;
      while ((m = pattern.exec(normText)) !== null) {
        const start = m.index;
        const end = start + m[0].length;
        const matchedText = text.slice(start, end);
        matchedSpans.push([start, end]);

        matches.push({
          term: item.term || v,
          category: item.category || 'insult_street',
          severity: item.severity || 'medium',
          matchedText,
          start,
          end
        });

        if (severityOrder[item.severity] > severityOrder[highestSeverity]) {
          highestSeverity = item.severity;
        }

        for (let i = start; i < Math.min(end, censoredChars.length); i++) {
          censoredChars[i] = '*';
        }
      }
    }
  }

  // Second pass: obfuscated/leet/elongated tokens preserving original spans
  const tokRegex = /\S+/g;
  let tm: RegExpExecArray | null;
  while ((tm = tokRegex.exec(text)) !== null) {
    const tStart = tm.index;
    const tEnd = tStart + tm[0].length;
    if (matchedSpans.some(([ms, me]) => !(tEnd <= ms || tStart >= me))) continue;
    const deobf = deobfuscateToken(tm[0]);
    if (!deobf || deobf.length < 3) continue;
    for (const cv of compiledVariants) {
      if (!deobf.includes(cv.variantLow)) continue;
      const rx = new RegExp(cv.pattern.source, 'i');
      if (rx.test(deobf)) {
        matchedSpans.push([tStart, tEnd]);
        matches.push({
          term: cv.item.term || cv.variant,
          category: cv.item.category || 'insult_street',
          severity: cv.item.severity || 'medium',
          matchedText: tm[0],
          start: tStart,
          end: tEnd,
        });
        if (severityOrder[cv.item.severity] > severityOrder[highestSeverity]) {
          highestSeverity = cv.item.severity;
        }
        for (let i = tStart; i < Math.min(tEnd, censoredChars.length); i++) {
          censoredChars[i] = '*';
        }
        break;
      }
    }
  }

  const isProfane = matches.length > 0;
  return {
    isProfane,
    severity: isProfane ? highestSeverity : 'none',
    matches,
    censoredText: censoredChars.join('')
  };
}

export function isProfane(text: string, options?: ProfanityOptions): boolean {
  return detectProfanity(text, options).isProfane;
}

export function censorProfanity(text: string, mask: string = '***', options?: ProfanityOptions): string {
  const result = detectProfanity(text, options);
  if (!result.isProfane) return text;
  return result.censoredText.replace(/\*+/g, mask);
}
