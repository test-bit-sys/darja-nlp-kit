/**
 * Algerian Darja Emotion Classifier (10 Plutchik/Twifil classes + Arabizi/Emoji cues).
 */
import * as fs from 'fs';
import * as path from 'path';
import { arabiziToArabic } from './arabizi';

export type EmotionLabel =
  | 'NEUTRAL'
  | 'JOY'
  | 'SADNESS'
  | 'ANGER'
  | 'OPTIMISM'
  | 'LOVE'
  | 'DISGUST'
  | 'SURPRISE'
  | 'FEAR'
  | 'TRUST';

export interface EmotionResult {
  emotion: EmotionLabel;
  confidence: number;
  scores: Record<string, number>;
  secondaryEmotion: string | null;
  matchedCues: string[];
  sentimentHint: 'POSITIVE' | 'NEGATIVE' | 'NEUTRAL';
}

export const EMOTION_CLASSES: EmotionLabel[] = [
  'NEUTRAL', 'JOY', 'SADNESS', 'ANGER', 'OPTIMISM',
  'LOVE', 'DISGUST', 'SURPRISE', 'FEAR', 'TRUST',
];

const RE_URL = /https?:\/\/\S+|www\.\S+/gi;
const RE_MENTION = /@\w+/g;
const RE_TASHKEEL = /[\u064B-\u065F\u0670\u0640]/g;
const RE_ALEF = /[أإآ]/g;
const RE_ELONG = /(.)\1{2,}/g;
const RE_TOK = /[\u0600-\u06FFa-zA-Z0-9_#]+|[\u{1F300}-\u{1FAFF}\u2600-\u27BF]/gu;
const RE_LETTER = /[a-zA-Z\u0600-\u06FF]/;
const RE_LATIN_ANY = /[a-zA-Z]/;

const NEG_MARKERS = new Set([
  'ما', 'مش', 'ماشي', 'مشي', 'موش', 'ماش', 'لا', 'والو', 'غير', 'بدون', 'بلا', 'لم', 'لن',
  'ma', 'machi', 'mechi', 'mchi', 'non', 'pas', 'jamais', 'rien', 'sans', 'wala', 'walou', 'walo',
]);

const EMO_GROUPS: Record<string, string> = {
  '😂': 'emo:laugh', '🤣': 'emo:laugh', '😆': 'emo:laugh', '😁': 'emo:pos', '😊': 'emo:pos',
  '😍': 'emo:love', '❤️': 'emo:love', '♥': 'emo:love', '💕': 'emo:love', '💖': 'emo:love', '💘': 'emo:love',
  '🌹': 'emo:pos', '👏': 'emo:pos', '👍': 'emo:pos', '🔥': 'emo:pos', '🎉': 'emo:pos', '💯': 'emo:pos',
  '😔': 'emo:sad', '😞': 'emo:sad', '😢': 'emo:sad', '😭': 'emo:sad', '💔': 'emo:sad',
  '😡': 'emo:angry', '🤬': 'emo:angry', '👎': 'emo:neg', '😒': 'emo:neg', '🙄': 'emo:neg', '🤮': 'emo:neg',
  '😱': 'emo:fear', '😨': 'emo:fear', '😰': 'emo:fear', '😲': 'emo:surprise', '😮': 'emo:surprise',
};

const EMOTION_CUES: Record<string, string[]> = {
  JOY: ['فرحان', 'فرحانة', 'فرحت', 'فرحتوني', 'مبروك', 'هايلة', 'هايل', 'هههه', 'ضحك', 'برافو', 'farhan', 'farhana', 'hayla', 'mebrouk', 'haha', '😂', '🤣', '🎉'],
  SADNESS: ['حزين', 'حزينة', 'نبكي', 'تبكي', 'دموع', 'فراق', 'يرحمه', 'يرحمها', 'مسكين', 'واجعني', 'خسارة', 'غاضني', '7zin', 'nebki', 'khesara', '😔', '😢', '😭', '💔'],
  ANGER: ['زعفان', 'زعفانة', 'مقلق', 'كرهت', 'غضب', 'حشومة', 'سرقة', 'نصاب', 'حقرة', 'تبا', 'عيب عليكم', 'z3fan', 'zafan', 'kraht', '7agra', 'ser9a', '😡', '🤬'],
  OPTIMISM: ['ان شاء الله', 'إن شاء الله', 'يرزقك', 'يسهل', 'يفرج', 'دير النية', 'آمين', 'امين', 'موفق', 'nchallah', 'inchallah', 'rabi ysahel', 'amine', '🤲'],
  LOVE: ['نحبك', 'نحبكم', 'نموت عليك', 'يعيشك', 'ربي يحفظك', 'عجبني بزاف', 'عشق', 'قلبي', 'n7ebek', 'nabghik', '3ach9', 'habibi', '😍', '❤️', '💕', '💖', '💘'],
  DISGUST: ['يعيف', 'مقرف', 'تفو', 'خردة', 'مسخرة', 'تبهديلة', 'حاشا', 'عفن', 'تافه', 'tfou', 'khorda', 'm9aref', '5ra', '🤮'],
  SURPRISE: ['غريبة', 'مدهوش', 'سبحان الله', 'واوو', 'مصدوم', 'ما توقعتش', 'مانيش مصدق', 'من نيتك', 'waaaw', 'ghriba', 'serieux', '😲', '😮'],
  FEAR: ['خايف', 'خايفة', 'مرعوب', 'نخاف', 'رعب', 'مخلوع', 'يستر', 'خطر', 'khayef', 'khayfa', 'mkhlo3', 'rabi yostor', '😱', '😨', '😰'],
  TRUST: ['واثق', 'ثقة', 'مضمون', 'مصداقية', 'احترافية', 'صادق', 'أمين', 'ti9a', 'thika', 'serieux', 'fiable', 'confiance'],
};

interface EmotionModel {
  classes?: string[];
  priors?: number[];
  weights?: Record<string, number[]>;
}

let _modelCache: EmotionModel | null | undefined;

function loadEmotionModel(): EmotionModel | null {
  if (_modelCache !== undefined) return _modelCache;
  const p = path.join(__dirname, '..', 'data', 'emotion_model.json');
  if (!fs.existsSync(p)) {
    _modelCache = null;
    return null;
  }
  _modelCache = JSON.parse(fs.readFileSync(p, 'utf-8')) as EmotionModel;
  return _modelCache;
}

function extractEmotionFeatures(text: string): Record<string, number> {
  let t = text.toLowerCase();
  t = t.replace(RE_URL, ' ').replace(RE_MENTION, ' ');
  t = t.replace(RE_TASHKEEL, '');
  t = t.replace(RE_ALEF, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي');
  t = t.replace(RE_ELONG, '$1$1');
  const toks = t.match(RE_TOK) || [];
  const feats: Record<string, number> = {};
  const add = (k: string, v: number) => {
    feats[k] = (feats[k] || 0) + v;
  };

  for (let i = 0; i < toks.length; i++) {
    const tok = toks[i];
    add(tok, 1);
    if (EMO_GROUPS[tok]) add(EMO_GROUPS[tok], 1.2);
    if (i > 0 && NEG_MARKERS.has(toks[i - 1])) add(`neg:${tok}`, 1);
    if (i > 1 && NEG_MARKERS.has(toks[i - 2])) add(`neg:${tok}`, 0.6);
    if (tok.startsWith('ما') && (tok.endsWith('ش') || tok.endsWith('تش')) && tok.length >= 5) {
      add(`neg:${tok.slice(2, -1)}`, 1);
    }
    if (tok.startsWith('ma') && tok.endsWith('ch') && tok.length >= 5) {
      add(`neg:${tok.slice(2, -2)}`, 1);
    }
  }

  for (let i = 0; i < toks.length - 1; i++) {
    add(`${toks[i]}_${toks[i + 1]}`, 1);
  }

  if (RE_LATIN_ANY.test(t)) {
    let arTxt = arabiziToArabic(text).toLowerCase();
    arTxt = arTxt.replace(RE_URL, ' ').replace(RE_MENTION, ' ').replace(RE_TASHKEEL, '');
    arTxt = arTxt.replace(RE_ALEF, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي');
    const arToks = (arTxt.match(RE_TOK) || []).filter((x) => /[\u0600-\u06FF]/.test(x));
    for (let i = 0; i < arToks.length; i++) {
      const tok = arToks[i];
      if (!(tok in feats)) add(tok, 0.65);
      if (i > 0 && NEG_MARKERS.has(arToks[i - 1])) add(`neg:${tok}`, 0.65);
    }
  }

  for (const w of toks) {
    if (!RE_LETTER.test(w)) continue;
    const lw = w.length;
    if (lw >= 3) {
      const pad = `<${w}>`;
      for (let j = 0; j <= pad.length - 3; j++) add(`c3:${pad.slice(j, j + 3)}`, 0.7);
      if (lw >= 4) for (let j = 0; j <= pad.length - 4; j++) add(`c4:${pad.slice(j, j + 4)}`, 0.7);
      if (lw >= 5) for (let j = 0; j <= pad.length - 5; j++) add(`c5:${pad.slice(j, j + 5)}`, 0.55);
    }
  }
  return feats;
}

export function analyzeEmotion(text: string): EmotionResult {
  if (!text || !text.trim()) {
    const scores: Record<string, number> = {};
    for (const c of EMOTION_CLASSES) scores[c] = c === 'NEUTRAL' ? 1 : 0;
    return {
      emotion: 'NEUTRAL',
      confidence: 1,
      scores,
      secondaryEmotion: null,
      matchedCues: [],
      sentimentHint: 'NEUTRAL',
    };
  }

  const model = loadEmotionModel();
  const classes = (model?.classes as EmotionLabel[] | undefined) || EMOTION_CLASSES;
  const nCls = classes.length;
  const logits = model?.priors ? [...model.priors] : new Array(nCls).fill(0);
  if (!model) logits[0] = 0.8;

  let hasMlSignal = false;
  if (model?.weights) {
    const weights = model.weights;
    const feats = extractEmotionFeatures(text);
    const active: Array<{ row: number[]; v: number }> = [];
    let normSq = 0;
    for (const [f, cnt] of Object.entries(feats)) {
      const row = weights[f];
      if (row && row.length > nCls) {
        const v = (1 + Math.log(cnt)) * row[nCls];
        normSq += v * v;
        active.push({ row, v });
      }
    }
    if (normSq > 0) {
      hasMlSignal = true;
      const inv = 1 / Math.sqrt(normSq);
      for (const item of active) {
        const x = item.v * inv;
        for (let c = 0; c < nCls; c++) {
          logits[c] += item.row[c] * x;
        }
      }
    }
  }

  let normTxt = text.toLowerCase().replace(RE_TASHKEEL, '');
  normTxt = normTxt.replace(RE_ALEF, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي');
  const matchedCues: string[] = [];
  for (let idx = 0; idx < classes.length; idx++) {
    const cues = EMOTION_CUES[classes[idx]] || [];
    for (const cue of cues) {
      const cNorm = cue.toLowerCase().replace(RE_TASHKEEL, '').replace(RE_ALEF, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي');
      if (!normTxt.includes(cNorm)) continue;
      let isHit = false;
      const esc = cNorm.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      if (!RE_LETTER.test(cNorm) || cNorm === 'هههه' || cNorm === 'haha') {
        isHit = true;
      } else if (/[a-zA-Z]/.test(cNorm)) {
        isHit = new RegExp(`(?<![a-zA-Z0-9])${esc}(?![a-zA-Z0-9])`).test(normTxt);
      } else {
        isHit = new RegExp(`(?<![\\u0600-\\u06FFa-zA-Z0-9])(?:وال|بال|ال|و|ف|ب)?${esc}(?![\\u0600-\\u06FFa-zA-Z0-9])`).test(normTxt);
      }
      if (isHit) {
        matchedCues.push(cue);
        logits[idx] += 1.65;
      }
    }
  }

  if (!hasMlSignal && matchedCues.length === 0) {
    const emptyScores: Record<string, number> = {};
    for (const c of classes) emptyScores[c] = c === 'NEUTRAL' ? 1 : 0;
    return {
      emotion: 'NEUTRAL',
      confidence: 1,
      scores: emptyScores,
      secondaryEmotion: null,
      matchedCues: [],
      sentimentHint: 'NEUTRAL',
    };
  }

  const maxL = Math.max(...logits);
  const exps = logits.map((l) => Math.exp(Math.max(-40, l - maxL)));
  const tot = exps.reduce((a, b) => a + b, 0) || 1;
  const probs = exps.map((e) => e / tot);
  const scores: Record<string, number> = {};
  for (let i = 0; i < nCls; i++) {
    scores[classes[i]] = Math.round(probs[i] * 10000) / 10000;
  }

  const ranked = Array.from({ length: nCls }, (_, i) => i).sort((a, b) => probs[b] - probs[a]);
  const bestI = ranked[0];
  const bestEmotion = classes[bestI] as EmotionLabel;
  const secondEmotion = ranked.length > 1 && probs[ranked[1]] >= 0.15 ? classes[ranked[1]] : null;

  let hint: 'POSITIVE' | 'NEGATIVE' | 'NEUTRAL' = 'NEUTRAL';
  if (bestEmotion === 'JOY' || bestEmotion === 'LOVE' || bestEmotion === 'OPTIMISM' || bestEmotion === 'TRUST') {
    hint = 'POSITIVE';
  } else if (bestEmotion === 'SADNESS' || bestEmotion === 'ANGER' || bestEmotion === 'DISGUST' || bestEmotion === 'FEAR') {
    hint = 'NEGATIVE';
  }

  return {
    emotion: bestEmotion,
    confidence: Math.round(probs[bestI] * 10000) / 10000,
    scores,
    secondaryEmotion: secondEmotion,
    matchedCues: matchedCues.slice(0, 8),
    sentimentHint: hint,
  };
}
