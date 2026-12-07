/**
 * Token-level Code-Switching Profiler for Algerian Darja (Arabic, Arabizi, French, English, Tamazight).
 */
import * as fs from 'fs';
import * as path from 'path';

export type LanguageTag =
  | 'DARJA_AR'
  | 'ARABIC'
  | 'DARJA_ARABIZI'
  | 'FRENCH'
  | 'ENGLISH'
  | 'TAMAZIGHT'
  | 'NUMBER'
  | 'EMOJI'
  | 'OTHER';

export interface TokenLanguageTag {
  token: string;
  tag: LanguageTag;
  family: string | null;
  confidence: number;
}

export interface SwitchPoint {
  index: number;
  fromToken: string;
  toToken: string;
  fromLanguage: string;
  toLanguage: string;
}

export interface CodeSwitchProfile {
  matrixLanguage: string;
  isCodeSwitched: boolean;
  codeSwitchIndex: number;
  languageCounts: Record<string, number>;
  languageRatios: Record<string, number>;
  switchPoints: SwitchPoint[];
  tokens: TokenLanguageTag[];
}

const RE_TOK = /[\u2D30-\u2D7F]+|[a-zA-Z0-9\u0600-\u06FF']+|[\u{1F300}-\u{1FAFF}\u2600-\u27BF]+/gu;
const RE_ARABIC = /[\u0600-\u06FF]/;
const RE_TIFINAGH = /[\u2D30-\u2D7F]/;
const RE_LATIN = /[a-zA-Z]/;
const RE_ARABIZI_DIGIT = /(?:[a-zA-Z][2356789]|[2356789][a-zA-Z])/;
const RE_EMOJI = /^[\u{1F300}-\u{1FAFF}\u2600-\u27BF]+$/u;

const FRENCH_CORE = new Set([
  'le', 'la', 'les', 'un', 'une', 'des', 'du', 'de', 'et', 'ou', 'est', 'sont',
  'pour', 'avec', 'sans', 'dans', 'sur', 'sous', 'chez', 'vers', 'par', 'pas',
  'mais', 'donc', 'car', 'si', 'oui', 'non', 'merci', 'bonjour', 'bonsoir',
  'salut', 'svp', 'stp', 'cv', 'bien', 'tres', 'très', 'trop', 'tout', 'tous',
  'prix', 'livraison', 'commande', 'produit', 'service', 'qualite', 'qualité',
  'rapide', 'gratuit', 'gratuite', 'disponible', 'dispo', 'retour', 'client',
  'adresse', 'numero', 'numéro', 'telephone', 'téléphone', 'colis', 'bureau',
  'domicile', 'agence', 'facture', 'garantie', 'original', 'originale', 'noir',
  'blanc', 'rouge', 'bleu', 'vert', 'beige', 'gris', 'taille', 'pointure',
  'couleur', 'acheter', 'commander', 'reserver', 'réserver', 'payer', 'envoyer',
  'je', 'tu', 'il', 'elle', 'nous', 'vous', 'ils', 'mon', 'ton', 'son', 'ce',
  'cette', 'ces', 'qui', 'que', 'quoi', 'quand', 'comment', 'combien', 'estce',
  'cest', "c'est", 'voila', 'voilà', 'deja', 'déjà', 'encore', 'aussi', 'meme',
  'même', 'plus', 'moins', 'beaucoup', 'peu', 'toujours', 'jamais', 'rien',
  'probleme', 'problème', 'message', 'appel', 'appeler', 'reclamation', 'retard',
  'normal', 'super', 'parfait', 'excellent', 'impeccable', 'grave', 'vraiment',
  'tellement', 'surtout', 'acceptable', 'envoi', 'envoyé', 'stop', 'desk',
  'livrer', 'recevoir', 'confirmer', 'annuler', 'echanger', 'échanger', 'quartier',
  'appartement', 'maison', 'villa', 'etage', 'étage', 'article', 'taille', 'expedition',
  'alger', 'oran', 'constantine', 'annaba', 'blida', 'setif', 'sétif', 'bejaia', 'béjaïa',
  'tlemcen', 'batna', 'biskra', 'jijel', 'skikda', 'mostaganem', 'tiaret', 'djelfa', 'medea', 'médéa',
]);

const ENGLISH_CORE = new Set([
  'the', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had',
  'do', 'does', 'did', 'will', 'would', 'can', 'could', 'should', 'may',
  'and', 'or', 'but', 'if', 'not', 'no', 'yes', 'ok', 'okay', 'please',
  'thank', 'thanks', 'hello', 'hi', 'hey', 'good', 'bad', 'great', 'nice',
  'best', 'price', 'order', 'delivery', 'shipping', 'buy', 'sell', 'shop',
  'store', 'product', 'service', 'fast', 'free', 'new', 'old', 'how', 'much',
  'what', 'where', 'when', 'why', 'who', 'this', 'that', 'with', 'for', 'from',
  'you', 'your', 'my', 'me', 'we', 'they', 'it', 'very', 'too', 'more',
]);

const ARABIC_DARJA_CORE = new Set([
  'واش', 'وش', 'بصح', 'برك', 'تاع', 'نتاع', 'درك', 'ضرك', 'دروك', 'شحال',
  'شكون', 'علاه', 'علاش', 'بزاف', 'مليح', 'مليحة', 'غايا', 'خويا', 'خوتي',
  'ختي', 'واه', 'ايه', 'كاش', 'ماكاش', 'مكانش', 'ماكانش', 'راني', 'راك',
  'راكي', 'راهو', 'راها', 'راهم', 'حاب', 'حبيت', 'باغي', 'ندير', 'يدير',
  'صحة', 'صحا', 'صحيت', 'عيشك', 'يعيشك', 'زعما', 'شغل', 'كيما', 'باش',
  'دزاير', 'دورو', 'مليون', 'ملاين', 'سومة', 'حبة', 'حبات', 'سلعة',
  'كوموند', 'نكوموندي', 'ليفريزون', 'مريقل', 'مريڤل', 'هايل', 'هايلة',
  'واعر', 'شابة', 'شباب', 'والو', 'ديما', 'تاني', 'معليش', 'ارواح',
  'قولي', 'قالي', 'ڨاع', 'قاع', 'كولشي', 'ليوما', 'غدوة', 'شوالا',
  'قداش', 'ياسر', 'باهي', 'كفاه', 'ماشي', 'هادا', 'هادي', 'هادو',
  'شوية', 'دراهم', 'بشحال', 'وقتاش', 'وينتا', 'كيفاش', 'علاخاطر',
]);

const ARABIZI_CORE = new Set([
  'wach', 'wch', 'wesh', 'bessah', 'bsah', 'bsh', 'bark', 'brk', 'ta3', 'taa',
  'nta3', 'drk', 'dork', 'dorka', 'chhal', 'ch7al', 'bchhal', 'bch7al', 'chkoun',
  '3lah', '3lach', 'bzaf', 'bezzaf', 'bzf', 'mlih', 'mli7', 'ghaya', 'khouya',
  'khoya', 'kho', 'khti', 'khouti', 'lala', 'wah', 'eyh', 'kach', 'kayan',
  'kayen', 'kayna', 'makach', 'makaynch', 'rani', 'rak', 'raki', 'rahi',
  'raho', 'rahou', 'rahom', 'hab', '7ab', 'hbit', 'baghi', 'bghit', 'ndir',
  'saha', 'sa7a', 'sahit', 'sa7it', '3aychek', 'ya3tik', 'rabi', 'nchallah',
  'nchlh', 'inchallah', 'za3ma', 'chghol', 'kima', 'bach', '3andi', '3ando',
  'dzair', 'dz', 'melyoun', 'mlyon', 'mlayen', 'doro', 'souma', 'hba', 'hbat',
  'habba', 'sel3a', 'ncommandi', 'mrigel', 'mrigla', 'hayel', 'hayla', 'wa3er',
  'chaba', 'chbab', 'walo', 'walou', 'dima', 'tani', 'mba3d', 'ma3lich',
  'arwah', 'gouli', '9olli', 'wallah', 'wlh', 'hmdlh', 'hamdoulah', 'bsahtek',
  'bsa7tek', 'marhba', 'mrehba', 'ga3', '9a3', 'koulchi', 'kolchi', 'lyoum',
  'ghodwa', 'lbareh', '9dach', 'yaser', 'bahi', 'kifah', 'kifach', 'machi',
  'mechi', 'hada', 'hadi', 'hadou', 'chwiya', 'drahem', 'khedma', 'slm',
  'salam', 'nchri', 'ab3atli', 'livrili', 'sava', 'labas', 'kirak', 'kirakom',
  'we9tach', 'wektach', 'mazal', '3andkom', 'ya5i', '7ram', 'khorda',
]);

interface LexCache {
  frWords: Set<string>;
  frSuffixes: string[];
  arDarja: Set<string>;
  azDarja: Set<string>;
  tamWords: Set<string>;
}

let _lexCache: LexCache | null = null;

function loadLexicons(): LexCache {
  if (_lexCache) return _lexCache;
  const dataDir = path.join(__dirname, '..', 'data');

  const frWords = new Set(FRENCH_CORE);
  let frSuffixes: string[] = [];
  const arDarja = new Set(ARABIC_DARJA_CORE);
  const azDarja = new Set(ARABIZI_CORE);
  const tamWords = new Set<string>();

  const arPath = path.join(dataDir, 'arabizi_rules.json');
  if (fs.existsSync(arPath)) {
    const data = JSON.parse(fs.readFileSync(arPath, 'utf-8'));
    for (const w of data.french_whitelist || []) frWords.add(String(w).toLowerCase());
    frSuffixes = (data.french_suffixes || []).map((s: string) => String(s).toLowerCase());
    for (const k of Object.keys(data.overrides || {})) azDarja.add(k.toLowerCase());
  }

  const swPath = path.join(dataDir, 'stopwords.json');
  if (fs.existsSync(swPath)) {
    const sw = JSON.parse(fs.readFileSync(swPath, 'utf-8')) as Record<string, string[]>;
    for (const lst of Object.values(sw)) {
      for (const w of lst) {
        const low = w.toLowerCase();
        if (RE_ARABIC.test(low)) arDarja.add(low);
        else if (RE_LATIN.test(low) && !frWords.has(low)) azDarja.add(low);
      }
    }
  }

  const socPath = path.join(dataDir, 'algerian_society.json');
  if (fs.existsSync(socPath)) {
    const soc = JSON.parse(fs.readFileSync(socPath, 'utf-8'));
    for (const item of soc.tamazight_terms || []) {
      for (const k of ['term', 'latin']) {
        const v = String(item[k] || '').toLowerCase().trim();
        if (v) tamWords.add(v);
      }
    }
  }

  _lexCache = { frWords, frSuffixes, arDarja, azDarja, tamWords };
  return _lexCache;
}

function classifyToken(tok: string, lex: LexCache): TokenLanguageTag {
  if (RE_EMOJI.test(tok)) return { token: tok, tag: 'EMOJI', family: null, confidence: 1.0 };
  if (/^\d+$/.test(tok)) return { token: tok, tag: 'NUMBER', family: null, confidence: 1.0 };
  if (RE_TIFINAGH.test(tok)) return { token: tok, tag: 'TAMAZIGHT', family: 'TAMAZIGHT', confidence: 0.98 };

  const low = tok.toLowerCase();
  if (lex.tamWords.has(low)) return { token: tok, tag: 'TAMAZIGHT', family: 'TAMAZIGHT', confidence: 0.9 };

  if (RE_ARABIC.test(tok)) {
    const norm = low.replace(/\u0640/g, '').replace(/[أإآ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي');
    const isDarja =
      lex.arDarja.has(low) ||
      lex.arDarja.has(norm) ||
      tok.includes('ڤ') ||
      (norm.startsWith('ما') && (norm.endsWith('ش') || norm.endsWith('تش')) && norm.length >= 5) ||
      (['ن', 'ت', 'ي'].includes(norm[0]) && norm.length >= 4 && lex.arDarja.has(norm.slice(1)));
    return {
      token: tok,
      tag: isDarja ? 'DARJA_AR' : 'ARABIC',
      family: 'ARABIC',
      confidence: isDarja ? 0.9 : 0.75,
    };
  }

  if (RE_LATIN.test(tok)) {
    if (RE_ARABIZI_DIGIT.test(low)) {
      return { token: tok, tag: 'DARJA_ARABIZI', family: 'ARABIZI', confidence: 0.95 };
    }
    if (FRENCH_CORE.has(low)) {
      return { token: tok, tag: 'FRENCH', family: 'FRENCH', confidence: 0.92 };
    }
    if (lex.azDarja.has(low)) {
      return { token: tok, tag: 'DARJA_ARABIZI', family: 'ARABIZI', confidence: 0.9 };
    }
    if (
      lex.frWords.has(low) ||
      lex.frSuffixes.some((suf) => low.endsWith(suf) && low.length > suf.length + 2)
    ) {
      return { token: tok, tag: 'FRENCH', family: 'FRENCH', confidence: 0.9 };
    }
    if (ENGLISH_CORE.has(low)) {
      return { token: tok, tag: 'ENGLISH', family: 'ENGLISH', confidence: 0.88 };
    }
    if (['kh', 'gh', 'ch', 'dj', 'aa', 'oo', 'ou'].some((d) => low.includes(d))) {
      return { token: tok, tag: 'DARJA_ARABIZI', family: 'ARABIZI', confidence: 0.7 };
    }
    return { token: tok, tag: 'DARJA_ARABIZI', family: 'ARABIZI', confidence: 0.55 };
  }

  return { token: tok, tag: 'OTHER', family: null, confidence: 0.5 };
}

export function profileCodeSwitching(text: string): CodeSwitchProfile {
  if (!text || !text.trim()) {
    return {
      matrixLanguage: 'UNKNOWN',
      isCodeSwitched: false,
      codeSwitchIndex: 0.0,
      languageCounts: {},
      languageRatios: {},
      switchPoints: [],
      tokens: [],
    };
  }

  const lex = loadLexicons();
  const rawTokens = text.match(RE_TOK) || [];
  const tagged = rawTokens.map((t) => classifyToken(t, lex));

  const langCounts: Record<string, number> = {};
  const linguisticTokens: TokenLanguageTag[] = [];
  for (const item of tagged) {
    if (item.family) {
      langCounts[item.family] = (langCounts[item.family] || 0) + 1;
      linguisticTokens.push(item);
    }
  }

  const totalLing = linguisticTokens.length;
  if (totalLing === 0) {
    return {
      matrixLanguage: 'OTHER',
      isCodeSwitched: false,
      codeSwitchIndex: 0.0,
      languageCounts: {},
      languageRatios: {},
      switchPoints: [],
      tokens: tagged,
    };
  }

  const languageRatios: Record<string, number> = {};
  for (const [k, v] of Object.entries(langCounts)) {
    languageRatios[k] = Math.round((v / totalLing) * 10000) / 10000;
  }

  const switchPoints: SwitchPoint[] = [];
  for (let i = 1; i < totalLing; i++) {
    const prevT = linguisticTokens[i - 1];
    const curT = linguisticTokens[i];
    if (prevT.family && curT.family && prevT.family !== curT.family) {
      switchPoints.push({
        index: i,
        fromToken: prevT.token,
        toToken: curT.token,
        fromLanguage: prevT.family,
        toLanguage: curT.family,
      });
    }
  }

  const csi = totalLing > 1 ? Math.round((switchPoints.length / Math.max(1, totalLing - 1)) * 10000) / 10000 : 0.0;
  const sortedLangs = Object.entries(langCounts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  let matrixLanguage = sortedLangs[0][0];
  if (sortedLangs.length >= 2 && sortedLangs[0][1] === sortedLangs[1][1]) {
    matrixLanguage = 'MIXED';
  }

  return {
    matrixLanguage,
    isCodeSwitched: Object.keys(langCounts).length >= 2,
    codeSwitchIndex: csi,
    languageCounts: langCounts,
    languageRatios,
    switchPoints,
    tokens: tagged,
  };
}
