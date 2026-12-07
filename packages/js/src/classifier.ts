/**
 * Zero-dependency trainable Naive Bayes n-gram text classifier for Algerian Darja.
 * Models serialize cleanly to JSON and are 100% interoperable with Python DarjaClassifier.
 */
import * as fs from 'fs';
import { normalize } from './normalizer';

const RE_TOK = /[a-zA-Z0-9\u0621-\u064A\u0671-\u06D3]+|[\u{1F300}-\u{1FAFF}\u2600-\u27BF]+/gu;
const RE_ALPHA = /^[a-zA-Z\u0621-\u064A\u0671-\u06D3]+$/;

export interface ClassifierOptions {
  alpha?: number;
  useBigrams?: boolean;
  useSubwords?: boolean;
  useTfidf?: boolean;
}

export interface ClassificationPrediction {
  label: string;
  confidence: number;
  probabilities: Record<string, number>;
}

export interface ClassMetrics {
  precision: number;
  recall: number;
  f1: number;
  support: number;
}

export interface EvaluationResult {
  accuracy: number;
  macroF1: number;
  total: number;
  correct: number;
  perClass: Record<string, ClassMetrics>;
  confusionMatrix?: Record<string, Record<string, number>>;
}

export interface SerializedClassifier {
  version: string;
  alpha: number;
  use_bigrams: boolean;
  use_subwords: boolean;
  use_tfidf?: boolean;
  class_counts: Record<string, number>;
  class_totals: Record<string, number>;
  doc_freq?: Record<string, number>;
  token_counts: Record<string, Record<string, number>>;
}

export class DarjaClassifier {
  public alpha: number;
  public useBigrams: boolean;
  public useSubwords: boolean;
  public useTfidf: boolean;
  public classCounts: Record<string, number> = {};
  public tokenCounts: Record<string, Record<string, number>> = {};
  public classTotals: Record<string, number> = {};
  public vocab: Set<string> = new Set();
  public docFreq: Record<string, number> = {};

  constructor(options?: ClassifierOptions) {
    this.alpha = options?.alpha ?? 1.0;
    this.useBigrams = options?.useBigrams ?? true;
    this.useSubwords = options?.useSubwords ?? true;
    this.useTfidf = options?.useTfidf ?? false;
  }

  private extractFeatures(text: string): string[] {
    if (!text) return [];
    const normed = normalize(text.toLowerCase());
    const toks = normed.match(RE_TOK) || [];
    const feats: string[] = [...toks];
    if (this.useBigrams && toks.length > 1) {
      for (let i = 0; i < toks.length - 1; i++) {
        feats.push(`${toks[i]}_${toks[i + 1]}`);
      }
    }
    if (this.useSubwords) {
      for (const w of toks) {
        if (w.length >= 5 && RE_ALPHA.test(w)) {
          feats.push(`p3:${w.slice(0, 3)}`);
          feats.push(`s3:${w.slice(-3)}`);
        }
      }
    }
    return feats;
  }

  fit(texts: string[], labels: string[]): this {
    if (texts.length !== labels.length) {
      throw new Error('texts and labels must have the same length');
    }
    this.classCounts = {};
    this.tokenCounts = {};
    this.classTotals = {};
    this.vocab = new Set();
    this.docFreq = {};
    return this.partialFit(texts, labels);
  }

  partialFit(texts: string[], labels: string[]): this {
    if (texts.length !== labels.length) {
      throw new Error('texts and labels must have the same length');
    }
    for (let i = 0; i < texts.length; i++) {
      const lbl = String(labels[i]);
      if (this.classCounts[lbl] === undefined) {
        this.classCounts[lbl] = 0;
        this.tokenCounts[lbl] = {};
        this.classTotals[lbl] = 0;
      }
      this.classCounts[lbl]++;
      const feats = this.extractFeatures(texts[i]);
      const cMap = this.tokenCounts[lbl];
      for (const uf of new Set(feats)) {
        this.docFreq[uf] = (this.docFreq[uf] || 0) + 1;
      }
      for (const f of feats) {
        cMap[f] = (cMap[f] || 0) + 1;
        this.classTotals[lbl]++;
        this.vocab.add(f);
      }
    }
    return this;
  }

  private getIdf(feat: string, totalDocs: number): number {
    if (!this.useTfidf) return 1.0;
    const df = this.docFreq[feat] || 0;
    return Math.log((1.0 + totalDocs) / (1.0 + df)) + 1.0;
  }

  predict(text: string): ClassificationPrediction {
    const labels = Object.keys(this.classCounts).sort();
    if (labels.length === 0) {
      throw new Error('Classifier has not been fitted yet');
    }

    const totalDocs = Object.values(this.classCounts).reduce((a, b) => a + b, 0);
    const vSize = Math.max(1, this.vocab.size);
    const feats = this.extractFeatures(text);

    const logScores: Record<string, number> = {};
    for (const lbl of labels) {
      const prior = Math.log(this.classCounts[lbl] / totalDocs);
      const denom = this.classTotals[lbl] + this.alpha * vSize;
      const cMap = this.tokenCounts[lbl];
      let score = prior;
      for (const f of feats) {
        if (this.vocab.has(f)) {
          const wt = this.getIdf(f, totalDocs);
          score += wt * Math.log(((cMap[f] || 0) + this.alpha) / denom);
        }
      }
      logScores[lbl] = score;
    }

    const maxS = Math.max(...Object.values(logScores));
    const exps: Record<string, number> = {};
    let expSum = 0;
    for (const lbl of labels) {
      const e = Math.exp(Math.max(-50, logScores[lbl] - maxS));
      exps[lbl] = e;
      expSum += e;
    }
    expSum = expSum || 1;

    const probabilities: Record<string, number> = {};
    let bestLabel = labels[0];
    for (const lbl of labels) {
      probabilities[lbl] = Math.round((exps[lbl] / expSum) * 10000) / 10000;
      if (
        probabilities[lbl] > probabilities[bestLabel] ||
        (probabilities[lbl] === probabilities[bestLabel] && logScores[lbl] > logScores[bestLabel])
      ) {
        bestLabel = lbl;
      }
    }

    return {
      label: bestLabel,
      confidence: probabilities[bestLabel],
      probabilities,
    };
  }

  predictBatch(texts: string[]): ClassificationPrediction[] {
    return texts.map((t) => this.predict(t));
  }

  evaluate(texts: string[], labels: string[]): EvaluationResult {
    if (texts.length !== labels.length) {
      throw new Error('texts and labels must have the same length');
    }
    if (texts.length === 0) {
      return { accuracy: 0, macroF1: 0, total: 0, correct: 0, perClass: {} };
    }

    const tp: Record<string, number> = {};
    const fp: Record<string, number> = {};
    const fn: Record<string, number> = {};
    let correct = 0;

    const labelSet = new Set([...labels.map(String), ...Object.keys(this.classCounts)]);
    const allLabels = Array.from(labelSet).sort();
    const confusionMatrix: Record<string, Record<string, number>> = {};
    for (const tl of allLabels) {
      confusionMatrix[tl] = {};
      for (const pl of allLabels) confusionMatrix[tl][pl] = 0;
    }

    for (let i = 0; i < texts.length; i++) {
      const trueStr = String(labels[i]);
      const pred = this.predict(texts[i]).label;
      confusionMatrix[trueStr][pred] = (confusionMatrix[trueStr][pred] || 0) + 1;
      if (pred === trueStr) {
        correct++;
        tp[trueStr] = (tp[trueStr] || 0) + 1;
      } else {
        fp[pred] = (fp[pred] || 0) + 1;
        fn[trueStr] = (fn[trueStr] || 0) + 1;
      }
    }

    const perClass: Record<string, ClassMetrics> = {};
    let f1Sum = 0;
    let presentClasses = 0;

    for (const lbl of allLabels) {
      const cTp = tp[lbl] || 0;
      const cFp = fp[lbl] || 0;
      const cFn = fn[lbl] || 0;
      const support = cTp + cFn;
      const prec = cTp + cFp > 0 ? cTp / (cTp + cFp) : 0;
      const rec = support > 0 ? cTp / support : 0;
      const f1 = prec + rec > 0 ? (2 * prec * rec) / (prec + rec) : 0;
      if (support > 0) {
        f1Sum += f1;
        presentClasses++;
      }
      perClass[lbl] = {
        precision: Math.round(prec * 10000) / 10000,
        recall: Math.round(rec * 10000) / 10000,
        f1: Math.round(f1 * 10000) / 10000,
        support,
      };
    }

    const total = texts.length;
    return {
      accuracy: Math.round((correct / total) * 10000) / 10000,
      macroF1: presentClasses > 0 ? Math.round((f1Sum / presentClasses) * 10000) / 10000 : 0,
      total,
      correct,
      perClass,
      confusionMatrix,
    };
  }

  topFeatures(label: string, topK = 15): Array<{ feature: string; logOdds: number; count: number }> {
    const lbl = String(label);
    if (this.classCounts[lbl] === undefined) return [];
    const vSize = Math.max(1, this.vocab.size);
    const lblMap = this.tokenCounts[lbl] || {};
    const lblDenom = (this.classTotals[lbl] || 0) + this.alpha * vSize;
    let otherTot = 0;
    for (const [k, v] of Object.entries(this.classTotals)) {
      if (k !== lbl) otherTot += v;
    }
    const otherDenom = otherTot + this.alpha * vSize;
    const scored: Array<{ logOdds: number; feature: string; count: number }> = [];
    for (const tok of this.vocab) {
      const cIn = lblMap[tok] || 0;
      if (cIn === 0) continue;
      let cOut = 0;
      for (const k of Object.keys(this.classCounts)) {
        if (k !== lbl) cOut += this.tokenCounts[k]?.[tok] || 0;
      }
      const lo = Math.log((cIn + this.alpha) / lblDenom) - Math.log((cOut + this.alpha) / otherDenom);
      scored.push({ feature: tok, logOdds: Math.round(lo * 10000) / 10000, count: cIn });
    }
    scored.sort((a, b) => b.logOdds - a.logOdds);
    return scored.slice(0, Math.max(1, topK));
  }

  static crossValidate(
    texts: string[],
    labels: string[],
    options?: ClassifierOptions & { k?: number; seed?: number }
  ): { k: number; total: number; meanAccuracy: number; meanMacroF1: number; foldAccuracies: number[]; foldMacroF1s: number[] } {
    const k = options?.k ?? 5;
    const n = texts.length;
    if (n !== labels.length) throw new Error('texts and labels must have the same length');
    if (k < 2 || k > n) throw new Error('k must satisfy 2 <= k <= texts.length');

    // Deterministic stratified LCG shuffle preserving class balance across folds
    let state = (options?.seed ?? 42) >>> 0;
    const byLbl: Record<string, number[]> = {};
    for (let i = 0; i < n; i++) {
      const l = String(labels[i]);
      if (!byLbl[l]) byLbl[l] = [];
      byLbl[l].push(i);
    }
    const folds: number[][] = Array.from({ length: k }, () => []);
    let cursor = 0;
    for (const l of Object.keys(byLbl).sort()) {
      const grp = [...byLbl[l]];
      for (let i = grp.length - 1; i > 0; i--) {
        state = (state * 1664525 + 1013904223) >>> 0;
        const j = state % (i + 1);
        [grp[i], grp[j]] = [grp[j], grp[i]];
      }
      for (const idx of grp) {
        folds[cursor % k].push(idx);
        cursor++;
      }
    }

    const foldAccuracies: number[] = [];
    const foldMacroF1s: number[] = [];
    for (let fi = 0; fi < k; fi++) {
      const valSet = new Set(folds[fi]);
      const trX: string[] = [];
      const trY: string[] = [];
      const vaX: string[] = [];
      const vaY: string[] = [];
      for (let j = 0; j < n; j++) {
        if (valSet.has(j)) { vaX.push(texts[j]); vaY.push(labels[j]); }
        else { trX.push(texts[j]); trY.push(labels[j]); }
      }
      const clf = new DarjaClassifier(options);
      clf.fit(trX, trY);
      const ev = clf.evaluate(vaX, vaY);
      foldAccuracies.push(ev.accuracy);
      foldMacroF1s.push(ev.macroF1);
    }
    return {
      k,
      total: n,
      meanAccuracy: Math.round((foldAccuracies.reduce((a, b) => a + b, 0) / k) * 10000) / 10000,
      meanMacroF1: Math.round((foldMacroF1s.reduce((a, b) => a + b, 0) / k) * 10000) / 10000,
      foldAccuracies,
      foldMacroF1s,
    };
  }

  toJSON(): SerializedClassifier {
    return {
      version: '2.0.0',
      alpha: this.alpha,
      use_bigrams: this.useBigrams,
      use_subwords: this.useSubwords,
      use_tfidf: this.useTfidf,
      class_counts: this.classCounts,
      class_totals: this.classTotals,
      doc_freq: this.docFreq,
      token_counts: this.tokenCounts,
    };
  }

  static fromJSON(data: SerializedClassifier): DarjaClassifier {
    const clf = new DarjaClassifier({
      alpha: data.alpha ?? 1.0,
      useBigrams: data.use_bigrams ?? true,
      useSubwords: data.use_subwords ?? true,
      useTfidf: data.use_tfidf ?? false,
    });
    clf.classCounts = { ...(data.class_counts || {}) };
    clf.classTotals = { ...(data.class_totals || {}) };
    clf.docFreq = { ...(data.doc_freq || {}) };
    clf.tokenCounts = {};
    clf.vocab = new Set();
    for (const [lbl, tmap] of Object.entries(data.token_counts || {})) {
      clf.tokenCounts[lbl] = { ...tmap };
      for (const tok of Object.keys(tmap)) {
        clf.vocab.add(tok);
      }
    }
    return clf;
  }

  save(filepath: string): void {
    fs.writeFileSync(filepath, JSON.stringify(this.toJSON(), null, 2), 'utf-8');
  }

  static load(filepath: string): DarjaClassifier {
    const raw = fs.readFileSync(filepath, 'utf-8');
    return DarjaClassifier.fromJSON(JSON.parse(raw) as SerializedClassifier);
  }
}
