/**
 * Zero-dependency Hybrid RAG Engine for Algerian Darja (Arabic, Arabizi & French).
 */
import * as fs from 'fs';
import * as path from 'path';
import { arabiziToArabic } from './arabizi';
import { normalize } from './normalizer';
import { darjaPhoneticKey } from './phonetic';

export interface RAGDocument {
  docId: string;
  title: string;
  content: string;
  category?: string;
  keywords?: string[];
  metadata?: Record<string, any>;
}

export interface RAGHit {
  docId: string;
  title: string;
  category: string;
  score: number;
  content: string;
  matchedTerms: string[];
  metadata: Record<string, any>;
  snippet?: string;
}

const RE_TOK = /[a-zA-Z0-9\u0600-\u06FF']+/g;
const RE_LATIN = /[a-zA-Z]/;

const RAG_STOPWORDS = new Set([
  'el', 'al', 'la', 'le', 'les', 'de', 'du', 'des', 'un', 'une', 'et', 'ou', 'en',
  'pour', 'avec', 'dans', 'sur', 'comment', 'faire', 'est', 'ce', 'que', 'qui',
  'wa', 'w', 'f', 'fi', 'fel', 'l', 'li', 'ta3', 'taa', 'men', 'mn', 'min', 'b',
  'ala', '3la', 'ya', 'kifach', 'wach', 'wch', 'chhal', 'في', 'من', 'على', 'الى',
  'إلى', 'عن', 'مع', 'و', 'او', 'أو', 'ال', 'لي', 'تاع', 'نتاع', 'ديال', 'وش',
  'واش', 'يا', 'كيفاش', 'كيف', 'باش', 'علاش', 'هو', 'هي', 'ما', 'هل',
]);

function expandTokens(text: string): string[] {
  if (!text) return [];
  const norm = normalize(text.toLowerCase());
  const rawToks = (norm.match(RE_TOK) || []).filter((t) => t.length >= 2 && !RAG_STOPWORDS.has(t));
  const seen = new Set(rawToks);
  const toks = [...rawToks];

  if (RE_LATIN.test(text)) {
    const trans = normalize(arabiziToArabic(text).toLowerCase());
    for (const t of trans.match(RE_TOK) || []) {
      if (t.length >= 2 && !RAG_STOPWORDS.has(t) && !seen.has(t)) {
        seen.add(t);
        toks.push(t);
      }
    }
  }

  for (const t of [...toks]) {
    if (t.startsWith('ال') && t.length >= 4) {
      const stem = t.slice(2);
      if (!seen.has(stem)) {
        seen.add(stem);
        toks.push(stem);
      }
    }
  }
  return toks;
}

function charNgrams(text: string, n = 3): Set<string> {
  const clean = normalize(text.toLowerCase()).replace(/\s+/g, ' ').trim();
  const out = new Set<string>();
  if (!clean) return out;
  if (clean.length < n) {
    out.add(clean);
    return out;
  }
  for (let i = 0; i <= clean.length - n; i++) {
    out.add(clean.slice(i, i + n));
  }
  return out;
}

function phoneticSet(toks: string[]): Set<string> {
  const out = new Set<string>();
  for (const t of toks) {
    if (t.length >= 3) {
      const k = darjaPhoneticKey(t, false, true);
      if (k.length >= 2) out.add(k);
    }
  }
  return out;
}

function bestSnippet(content: string, qToks: string[], maxLen = 220): string {
  if (!content) return '';
  const lines = content.split(/[\n.!؟]+/).map((s) => s.trim()).filter(Boolean);
  if (lines.length === 0) return content.slice(0, maxLen);
  const qSet = new Set(qToks);
  let best = lines[0];
  let bestOverlap = -1;
  for (const ln of lines) {
    let overlap = 0;
    for (const lt of new Set(expandTokens(ln))) {
      if (qSet.has(lt)) overlap++;
    }
    if (overlap > bestOverlap) {
      bestOverlap = overlap;
      best = ln;
    }
  }
  return best.length <= maxLen ? best : `${best.slice(0, maxLen - 3)}...`;
}

export class DarjaRAG {
  private k1: number;
  private b: number;
  public documents: RAGDocument[] = [];
  private docTokens: string[][] = [];
  private docTf: Array<Map<string, number>> = [];
  private docNgrams: Array<Set<string>> = [];
  private docPhonetic: Array<Set<string>> = [];
  private df: Map<string, number> = new Map();
  private totalTokens = 0;
  private avgLen = 1;
  public loadedOptionalPacks = 0;

  constructor(k1 = 1.5, b = 0.75) {
    this.k1 = k1;
    this.b = b;
  }

  public addDocument(doc: RAGDocument): void {
    const keywords = doc.keywords || [];
    const fullText = [
      doc.title,
      doc.title,
      doc.category || 'general',
      keywords.join(' '),
      keywords.join(' '),
      doc.content,
    ].join(' ');
    const toks = expandTokens(fullText);
    const tf = new Map<string, number>();
    for (const tok of toks) {
      tf.set(tok, (tf.get(tok) || 0) + 1);
    }
    for (const tok of tf.keys()) {
      this.df.set(tok, (this.df.get(tok) || 0) + 1);
    }

    this.documents.push(doc);
    this.docTokens.push(toks);
    this.docTf.push(tf);
    const titleKw = `${doc.title} ${keywords.join(' ')}`;
    this.docNgrams.push(charNgrams(titleKw));
    this.docPhonetic.push(phoneticSet(expandTokens(titleKw)));
    this.totalTokens += toks.length;
    this.avgLen = Math.max(1, this.totalTokens / this.docTokens.length);
  }

  public addDocuments(docs: RAGDocument[]): void {
    for (const d of docs) this.addDocument(d);
  }

  public addKbFile(kbPath: string): number {
    if (!fs.existsSync(kbPath)) return 0;
    const data = JSON.parse(fs.readFileSync(kbPath, 'utf-8'));
    let added = 0;
    for (const item of data.entries || []) {
      const steps: string[] = item.steps || [];
      const docsReq: string[] = item.documents_required || [];
      const parts = [item.content_darja || '', item.content_ar || ''];
      if (steps.length > 0) parts.push('الخطوات: ' + steps.join(' | '));
      if (docsReq.length > 0) parts.push('الوثائق المطلوبة: ' + docsReq.join('، '));
      this.addDocument({
        docId: String(item.id || `ext_${added}`),
        title: String(item.title_ar || item.title_fr || ''),
        content: parts.filter(Boolean).join('\n'),
        category: String(item.category || 'general'),
        keywords: item.keywords || [],
        metadata: {
          titleFr: item.title_fr || '',
          steps,
          documentsRequired: docsReq,
          officialNote: item.official_note || '',
          contentDarja: item.content_darja || '',
        },
      });
      added++;
    }
    return added;
  }

  public static fromDefaultKB(): DarjaRAG {
    const rag = new DarjaRAG();
    const kbPath = path.join(__dirname, '..', 'data', 'dz_knowledge_kb.json');
    rag.addKbFile(kbPath);

    // Optionally auto-load data/packs/pack_*_kb.json open-source packs when present
    // on disk (gitignored, local-only). Graceful no-op on clean CI / fresh installs.
    let packsCount = 0;
    for (const packsDir of packsDirs()) {
      if (!fs.existsSync(packsDir)) continue;
      let entries: string[] = [];
      try {
        entries = fs.readdirSync(packsDir);
      } catch {
        continue;
      }
      for (const name of entries.sort()) {
        if (name.startsWith('pack_') && name.endsWith('_kb.json')) {
          packsCount += rag.addKbFile(path.join(packsDir, name));
        }
      }
    }
    rag.loadedOptionalPacks = packsCount;
    return rag;
  }

  public query(question: string, topK = 3, category?: string, minScore = 0.05): RAGHit[] {
    if (!question || this.documents.length === 0) return [];
    const qToks = Array.from(new Set(expandTokens(question)));
    const qNgrams = charNgrams(question);
    if (RE_LATIN.test(question)) {
      for (const ng of charNgrams(arabiziToArabic(question))) qNgrams.add(ng);
    }
    const qPhon = phoneticSet(qToks);

    const nDocs = this.documents.length;
    const scored: Array<{ score: number; hit: RAGHit }> = [];

    for (let idx = 0; idx < this.documents.length; idx++) {
      const doc = this.documents[idx];
      const docCat = doc.category || 'general';
      if (category && docCat.toLowerCase() !== category.toLowerCase()) continue;

      const tf = this.docTf[idx];
      const docLen = Math.max(1, this.docTokens[idx].length);
      let bm25 = 0;
      const matched: string[] = [];

      for (const qt of qToks) {
        const freq = tf.get(qt) || 0;
        if (freq <= 0) continue;
        const df = this.df.get(qt) || 0;
        const idf = Math.log(1 + (nDocs - df + 0.5) / (df + 0.5));
        const denom = freq + this.k1 * (1 - this.b + this.b * (docLen / this.avgLen));
        bm25 += idf * ((freq * (this.k1 + 1)) / denom);
        matched.push(qt);
      }

      const dNg = this.docNgrams[idx];
      let ngramSim = 0;
      if (qNgrams.size > 0 && dNg.size > 0) {
        let inter = 0;
        for (const ng of qNgrams) if (dNg.has(ng)) inter++;
        const union = qNgrams.size + dNg.size - inter;
        ngramSim = union > 0 ? inter / union : 0;
      }

      const dPh = this.docPhonetic[idx];
      let phonSim = 0;
      if (qPhon.size > 0 && dPh && dPh.size > 0) {
        let pInter = 0;
        for (const p of qPhon) if (dPh.has(p)) pInter++;
        phonSim = pInter / qPhon.size;
      }

      const combined = bm25 + ngramSim * 3.5 + phonSim * 2.2;
      if (combined < minScore) continue;

      scored.push({
        score: combined,
        hit: {
          docId: doc.docId,
          title: doc.title,
          category: docCat,
          score: Math.round(combined * 10000) / 10000,
          content: doc.content,
          matchedTerms: matched,
          metadata: doc.metadata || {},
          snippet: bestSnippet(doc.content, qToks),
        },
      });
    }

    scored.sort((a, b) => b.score - a.score);
    return scored.slice(0, Math.max(1, topK)).map((s) => s.hit);
  }
}

let _defaultRag: DarjaRAG | null = null;

/** Return the first existing optional data/packs directory (repo-root first).
 *  data/packs/ holds locally-imported open-source packs and is gitignored, so
 *  this is usually absent (clean CI / fresh install) and returns []. */
function packsDirs(): string[] {
  for (const candidate of [
    path.join(__dirname, '..', '..', '..', 'data', 'packs'),
    path.join(__dirname, '..', 'data', 'packs'),
  ]) {
    if (fs.existsSync(candidate)) return [candidate];
  }
  return [];
}

export function getDefaultRag(): DarjaRAG {
  if (!_defaultRag) {
    _defaultRag = DarjaRAG.fromDefaultKB();
  }
  return _defaultRag;
}

export function searchAlgerianKnowledge(query: string, topK = 3, category?: string, minScore = 0.05): RAGHit[] {
  return getDefaultRag().query(query, topK, category, minScore);
}
