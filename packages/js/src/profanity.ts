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

const TASH_TATWEEL_SINGLE = /^[\u064B-\u065F\u0670\u0640]$/;
const TRIM_PUNCT_CHARS = new Set(['.', ',', '!', '?', ';', ':', '(', ')', '[', ']', '{', '}', '"', "'", '،', '؛', '؟']);

function deobfuscateToken(tok: string): string {
  let t = tok.toLowerCase().replace(/[\u064B-\u065F\u0670\u0640]/g, '');
  t = t.replace(/(?<=[a-z0-9\u0600-\u06FF])[\*._\-!]+(?=[a-z0-9\u0600-\u06FF])/g, '');
  t = t.replace(/@/g, 'a').replace(/\$/g, 's');
  t = t.replace(/(.)\1{2,}/g, '$1$1');
  return t;
}

function normalizeWithOffsets(text: string): { normText: string; normStarts: number[]; normEnds: number[] } {
  const s1Chars: string[] = [];
  const s1Starts: number[] = [];
  const s1Ends: number[] = [];

  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (TASH_TATWEEL_SINGLE.test(ch)) {
      if (s1Ends.length > 0) s1Ends[s1Ends.length - 1] = i + 1;
      continue;
    }
    s1Chars.push(ch.toLowerCase());
    s1Starts.push(i);
    s1Ends.push(i + 1);
  }

  const normChars: string[] = [];
  const normStarts: number[] = [];
  const normEnds: number[] = [];
  let runCh = '';
  let runLen = 0;

  for (let k = 0; k < s1Chars.length; k++) {
    const ch = s1Chars[k];
    if (ch === runCh) runLen++;
    else {
      runCh = ch;
      runLen = 1;
    }
    if (runLen <= 2) {
      normChars.push(ch);
      normStarts.push(s1Starts[k]);
      normEnds.push(s1Ends[k]);
    } else {
      normEnds[normEnds.length - 1] = s1Ends[k];
    }
  }

  return { normText: normChars.join(''), normStarts, normEnds };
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
  const { normText, normStarts, normEnds } = normalizeWithOffsets(text);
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
        const nStart = m.index;
        const nEnd = nStart + m[0].length;
        if (nStart >= nEnd || nStart >= normStarts.length) continue;
        const start = normStarts[nStart];
        const end = normEnds[Math.min(nEnd - 1, normEnds.length - 1)];
        if (matchedSpans.some(([ms, me]) => !(end <= ms || start >= me))) continue;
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
    let tStart = tm.index;
    let tEnd = tStart + tm[0].length;
    while (tStart < tEnd && TRIM_PUNCT_CHARS.has(text[tStart])) tStart++;
    while (tEnd > tStart && TRIM_PUNCT_CHARS.has(text[tEnd - 1])) tEnd--;
    if (tStart >= tEnd) continue;
    if (matchedSpans.some(([ms, me]) => !(tEnd <= ms || tStart >= me))) continue;
    const rawTok = text.slice(tStart, tEnd);
    const deobf = deobfuscateToken(rawTok);
    if (!deobf || deobf.length < 3) continue;
    const deobfSingle = deobf.replace(/(.)\1+/g, '$1');
    const probes = deobfSingle === deobf ? [deobf] : [deobf, deobfSingle];
    for (const cv of compiledVariants) {
      const rx = new RegExp(cv.pattern.source, 'i');
      if (!probes.some((pr) => pr.includes(cv.variantLow) && rx.test(pr))) continue;
      matchedSpans.push([tStart, tEnd]);
      matches.push({
        term: cv.item.term || cv.variant,
        category: cv.item.category || 'insult_street',
        severity: cv.item.severity || 'medium',
        matchedText: rawTok,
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
