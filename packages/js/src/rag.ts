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

  const latinToks = toks.filter((t) => RE_LATIN.test(t));
  if (latinToks.length > 0) {
    const trans = normalize(arabiziToArabic(latinToks.join(' ')).toLowerCase());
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
  private docLens: number[] = [];
  private docTf: Array<Map<string, number>> = [];
  private docNgrams: Array<Set<string>> = [];
  private docNgramLens: number[] = [];
  private docPhonetic: Array<Set<string>> = [];
  private df: Map<string, number> = new Map();
  private tokenPostings: Map<string, number[]> = new Map();
  private ngramPostings: Map<string, number[]> = new Map();
  private phonPostings: Map<string, number[]> = new Map();
  private totalTokens = 0;
  private avgLen = 1;
  public loadedOptionalPacks = 0;

  constructor(k1 = 1.5, b = 0.75) {
    this.k1 = k1;
    this.b = b;
  }

  public addDocument(doc: RAGDocument): void {
    const docIdx = this.documents.length;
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
      const list = this.tokenPostings.get(tok);
      if (list) list.push(docIdx);
      else this.tokenPostings.set(tok, [docIdx]);
    }

    this.documents.push(doc);
    this.docTokens.push(toks);
    this.docLens.push(Math.max(1, toks.length));
    this.docTf.push(tf);
    const titleKw = `${doc.title} ${keywords.join(' ')}`;
    const ngrams = charNgrams(titleKw);
    const phon = phoneticSet(expandTokens(titleKw));
    this.docNgrams.push(ngrams);
    this.docNgramLens.push(ngrams.size);
    this.docPhonetic.push(phon);
    for (const ng of ngrams) {
      const list = this.ngramPostings.get(ng);
      if (list) list.push(docIdx);
      else this.ngramPostings.set(ng, [docIdx]);
    }
    for (const ph of phon) {
      const list = this.phonPostings.get(ph);
      if (list) list.push(docIdx);
      else this.phonPostings.set(ph, [docIdx]);
    }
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
    const catLow = category ? category.toLowerCase() : null;

    const bm25Map = new Map<number, number>();
    const matchedMap = new Map<number, string[]>();
    for (const qt of qToks) {
      const postings = this.tokenPostings.get(qt);
      if (!postings) continue;
      const df = this.df.get(qt) || 0;
      const idf = Math.log(1 + (nDocs - df + 0.5) / (df + 0.5));
      for (const idx of postings) {
        const freq = this.docTf[idx].get(qt) || 0;
        const denom = freq + this.k1 * (1 - this.b + this.b * (this.docLens[idx] / this.avgLen));
        bm25Map.set(idx, (bm25Map.get(idx) || 0) + idf * ((freq * (this.k1 + 1)) / denom));
        const mList = matchedMap.get(idx);
        if (mList) mList.push(qt);
        else matchedMap.set(idx, [qt]);
      }
    }

    const ngramHits = new Map<number, number>();
    for (const ng of qNgrams) {
      const postings = this.ngramPostings.get(ng);
      if (postings) {
        for (const idx of postings) {
          ngramHits.set(idx, (ngramHits.get(idx) || 0) + 1);
        }
      }
    }

    const phonHits = new Map<number, number>();
    for (const ph of qPhon) {
      const postings = this.phonPostings.get(ph);
      if (postings) {
        for (const idx of postings) {
          phonHits.set(idx, (phonHits.get(idx) || 0) + 1);
        }
      }
    }

    const candidateIds = new Set<number>();
    for (const idx of bm25Map.keys()) candidateIds.add(idx);
    for (const idx of phonHits.keys()) candidateIds.add(idx);
    for (const idx of ngramHits.keys()) candidateIds.add(idx);
    if (minScore <= 0) {
      for (let i = 0; i < nDocs; i++) candidateIds.add(i);
    }

    const scoredRaw: Array<{ score: number; idx: number; matched: string[] }> = [];

    for (const idx of candidateIds) {
      const doc = this.documents[idx];
      const docCat = doc.category || 'general';
      if (catLow && docCat.toLowerCase() !== catLow) continue;

      const bm25 = bm25Map.get(idx) || 0;
      const ngInter = ngramHits.get(idx) || 0;
      let ngramSim = 0;
      if (ngInter > 0 && qNgrams.size > 0) {
        const union = qNgrams.size + this.docNgramLens[idx] - ngInter;
        ngramSim = union > 0 ? ngInter / union : 0;
      }

      const phInter = phonHits.get(idx) || 0;
      const phonSim = phInter > 0 && qPhon.size > 0 ? phInter / qPhon.size : 0;

      const combined = bm25 + ngramSim * 3.5 + phonSim * 2.2;
      if (combined < minScore) continue;

      scoredRaw.push({ score: combined, idx, matched: matchedMap.get(idx) || [] });
    }

    scoredRaw.sort((a, b) => (b.score !== a.score ? b.score - a.score : a.idx - b.idx));
    return scoredRaw.slice(0, Math.max(1, topK)).map(({ score, idx, matched }) => {
      const doc = this.documents[idx];
      const docCat = doc.category || 'general';
      return {
        docId: doc.docId,
        title: doc.title,
        category: docCat,
        score: Math.round(score * 10000) / 10000,
        content: doc.content,
        matchedTerms: matched,
        metadata: doc.metadata || {},
        snippet: bestSnippet(doc.content, qToks),
      };
    });
  }
}

let _defaultRag: DarjaRAG | null = null;

/** Return existing optional data/packs directories safely. */
function packsDirs(): string[] {
  const envDir = process.env.DARJA_PACKS_DIR;
  if (envDir && fs.existsSync(envDir)) return [envDir];
  const pkgPacks = path.join(__dirname, '..', 'data', 'packs');
  if (fs.existsSync(pkgPacks)) return [pkgPacks];
  const repoRoot = path.join(__dirname, '..', '..', '..');
  if (fs.existsSync(path.join(repoRoot, 'scripts', 'sync_data.py'))) {
    const repoPacks = path.join(repoRoot, 'data', 'packs');
    if (fs.existsSync(repoPacks)) return [repoPacks];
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
