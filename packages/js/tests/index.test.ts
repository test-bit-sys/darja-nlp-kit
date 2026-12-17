import { describe, it } from 'node:test';
import * as assert from 'node:assert/strict';
import * as fs from 'fs';
import * as os from 'os';
import * as path from 'path';
import { normalize } from '../src/normalizer';
import { arabiziToArabic, arabicToArabizi } from '../src/arabizi';
import {
  darjaPhoneticKey,
  damerauLevenshtein,
  darjaSimilarity,
  fuzzyMatchTerm,
} from '../src/phonetic';
import { profileCodeSwitching } from '../src/codeswitch';
import { analyzeEmotion, EMOTION_CLASSES } from '../src/emotion';
import { extractNer, redactPii } from '../src/ner';
import { extractOrderPayload } from '../src/orders';
import {
  getProceduresData,
  getServicesData,
  listProcedureCategories,
  lookupProcedure,
  getRequiredDocuments,
  findDeliveryStopdesks,
  findAlgerianServices,
} from '../src/procedures';
import {
  getLawData,
  getEncyclopediaData,
  lookupAlgerianLaw,
  searchAlgerianEncyclopedia,
  translateRegionalDarja,
  conjugateDarjaVerb,
  getWilayaProfile,
  unifiedAlgerianQuery,
} from '../src/knowledge_graph';
import { getLakeCatalog, getLakeStats, searchKnowledgeLake } from '../src/lake';
import { tokenize, removeStopwords, isStopword } from '../src/stopwords';
import { analyzeSentiment, detectSarcasm } from '../src/sentiment';
import { extractEntities, getWilayas, getWilayaByCode } from '../src/entities';
import { extractQuantities, extractProductAttributes } from '../src/quantities';
import { detectEscalation } from '../src/escalation';
import { detectDialect, getDialectMetadata } from '../src/dialect';
import { identifyIntent } from '../src/intent';
import {
  buildAgentContext,
  formatAgentSystemPrompt,
  getFewShotDialogues,
  getOpenAiToolDefinitions,
} from '../src/agent';
import {
  detectCulturalReferences,
  getCulturalData,
  getDarjaVerbsData,
  lookupDarjaVerb,
  getSlangData,
  getMemesData,
  getFrancoDarjaData,
  detectMemes,
  detectFrancoDarja,
} from '../src/cultural';
import { respondToDarja } from '../src/dialogue';
import { detectProfanity, isProfane, censorProfanity } from '../src/profanity';
import { DarjaPipeline, analyze } from '../src/pipeline';
import { DarjaClassifier } from '../src/classifier';
import { DarjaChat } from '../src/chat';
import { DarjaAIAgent, executeAgentTool } from '../src/agent';
import { handleMcpMessage } from '../src/mcp';
import { startServer } from '../src/server';
import { searchAlgerianKnowledge, DarjaRAG } from '../src/rag';
import {
  getSocietyData,
  detectTamazightTerms,
  extractSocietyEntities,
  parseAlgerianRipCcp,
  getAlgerianHolidays,
  analyzeAlgerianSociety,
  computeCcpKey,
  computeRipKey,
} from '../src/society';
import {
  resolveWilaya,
  estimateAlgerianShipping,
  convertAlgerianCurrency,
  lookupAlgerianAdminGuide,
  resolveAlgerianCommune,
} from '../src/tools_dz';
import {
  allCommunes,
  getCommunesByWilaya,
  resolveCommune,
  resolvePostalCode,
  extractCommunes,
} from '../src/communes';

describe('normalize', () => {
  it('should unify alef variants', () => {
    assert.equal(normalize('أحمد إبراهيم آمنة'), 'احمد ابراهيم امنه');
  });

  it('should convert ta marbuta to ha', () => {
    assert.equal(normalize('مدرسة جميلة'), 'مدرسه جميله');
  });

  it('should convert alef maqsura to ya', () => {
    assert.equal(normalize('على موسى'), 'علي موسي');
  });

  it('should strip tashkeel by default', () => {
    assert.equal(normalize('بِسْمِ اللَّهِ'), 'بسم الله');
  });

  it('should preserve tashkeel when option is set', () => {
    const result = normalize('بِسْمِ', { preserveTashkeel: true });
    assert.ok(result.includes('\u0650'));
  });

  it('should strip tatweel', () => {
    assert.equal(normalize('كتـــاب'), 'كتاب');
  });

  it('should reduce Arabic character elongation', () => {
    assert.equal(normalize('بزاااااف'), 'بزاف');
  });

  it('should reduce Latin character elongation', () => {
    assert.equal(normalize('haaaayel'), 'hayel');
  });

  it('should preserve valid double consonants', () => {
    const result = normalize('allahhh');
    assert.equal(result, 'allah');
  });

  it('should normalize whitespace', () => {
    assert.equal(normalize('كلمة    كلمة'), 'كلمه كلمه');
  });

  it('should normalize repeated punctuation', () => {
    assert.equal(normalize('واش!!!'), 'واش!');
  });

  it('should handle empty string', () => {
    assert.equal(normalize(''), '');
  });
});

describe('arabiziToArabic', () => {
  it('should transliterate basic Arabizi', () => {
    const result = arabiziToArabic('salam');
    assert.equal(result, 'سلام');
  });

  it('should handle number-to-letter mappings', () => {
    const result = arabiziToArabic('3lach');
    assert.ok(result.includes('ع'));
  });

  it('should handle digraphs', () => {
    const result = arabiziToArabic('chkoun');
    assert.ok(result.startsWith('ش'));
  });

  it('should preserve French words by default', () => {
    const result = arabiziToArabic('merci livraison');
    assert.ok(result.includes('merci'));
    assert.ok(result.includes('livraison'));
  });

  it('should transliterate French words when preserveFrench is false', () => {
    const result = arabiziToArabic('merci', { preserveFrench: false });
    assert.ok(!result.includes('merci'));
  });

  it('should apply irregular overrides', () => {
    assert.equal(arabiziToArabic('slm'), 'سلام');
    assert.equal(arabiziToArabic('nchallah'), 'ان شاء الله');
    assert.equal(arabiziToArabic('hamdoulah'), 'الحمد لله');
  });

  it('should NOT convert standalone numbers', () => {
    const result = arabiziToArabic('prix 4500 DA');
    assert.ok(result.includes('4500'));
  });

  it('should NOT convert phone numbers', () => {
    const result = arabiziToArabic('0550123456');
    assert.equal(result, '0550123456');
  });

  it('should handle mixed Arabizi and Arabic', () => {
    const result = arabiziToArabic('هادا hayel');
    assert.ok(result.startsWith('هادا'));
  });

  it('should handle code-switching sentence', () => {
    const result = arabiziToArabic('produit mli7 livraison rapide');
    assert.ok(result.includes('produit'));
    assert.ok(result.includes('livraison'));
    assert.ok(result.includes('rapide'));
  });

  it('should detect French words by suffix heuristics', () => {
    const result = arabiziToArabic('information');
    assert.equal(result, 'information');
  });

  it('should preserve standalone numbers while converting arabizi digits', () => {
    const resNumbers = arabiziToArabic('Prix 2500 DA w livraison l 16');
    assert.ok(resNumbers.includes('2500'));
    assert.ok(resNumbers.includes('16'));

    const resDigits = arabiziToArabic('2ana 9rib');
    assert.equal(resDigits, 'انا قريب');
  });

  it('should preserve French words containing Arabizi digraphs', () => {
    const words = [
      'achat', 'chambre', 'douche', 'marche', 'couleur',
      'bouton', 'retour', 'choix', 'chargeur', 'compte', 'boutique'
    ];
    for (const word of words) {
      assert.equal(arabiziToArabic(word), word, `Expected ${word} to be preserved`);
    }
  });

  it('should handle empty string', () => {
    assert.equal(arabiziToArabic(''), '');
  });
});

describe('tokenize', () => {
  it('should tokenize Arabic text', () => {
    const result = tokenize('هادا المنتج هايل بزاف');
    assert.ok(result.tokens.length >= 4);
  });

  it('should tokenize mixed Arabic/Latin', () => {
    const result = tokenize('هادا produit مليح');
    assert.ok(result.tokens.length >= 3);
  });

  it('should detect Arabic circumfix negation', () => {
    const result = tokenize('مافهمتش الحاجة');
    assert.ok(result.negations.length > 0);
    assert.equal(result.negations[0].negated, true);
    assert.equal(result.negations[0].root, 'فهمت');
  });

  it('should detect Arabizi circumfix negation', () => {
    const result = tokenize('mafhamtch hadik');
    assert.ok(result.negations.length > 0);
    assert.equal(result.negations[0].negated, true);
    assert.equal(result.negations[0].root, 'fhamt');
  });

  it('should handle punctuation correctly', () => {
    const result = tokenize('واش هادا? مشي مليح!');
    assert.ok(result.tokens.every((t: string) => !t.includes('?') && !t.includes('!')));
  });
});

describe('removeStopwords', () => {
  it('should remove Darja stopwords', () => {
    const result = removeStopwords('هادا المنتج تاع هايل');
    assert.ok(!result.includes('هادا'));
    assert.ok(!result.includes('تاع'));
    assert.ok(result.includes('هايل'));
  });

  it('should remove Arabizi stopwords', () => {
    const result = removeStopwords('had produit ta3 hayel');
    assert.ok(!result.includes('had'));
    assert.ok(!result.includes('ta3'));
  });

  it('should handle empty string', () => {
    assert.equal(removeStopwords(''), '');
  });
});

describe('isStopword', () => {
  it('should identify Arabic stopwords', () => {
    assert.ok(isStopword('تاع'));
    assert.ok(isStopword('واش'));
    assert.ok(isStopword('هادا'));
  });

  it('should identify Arabizi stopwords', () => {
    assert.ok(isStopword('ta3'));
    assert.ok(isStopword('wesh'));
    assert.ok(isStopword('hada'));
  });

  it('should identify non-stopwords with prefixes as not stopwords unless base is stopword', () => {
    assert.ok(isStopword('بالزربة'));
    assert.equal(removeStopwords('المنتوج هايل بالزربة'), 'المنتوج هايل');
  });

  it('should return false for non-stopwords', () => {
    assert.ok(!isStopword('هايل'));
    assert.ok(!isStopword('منتج'));
  });
});

describe('analyzeSentiment', () => {
  it('should detect positive sentiment', () => {
    const result = analyzeSentiment('هايل');
    assert.equal(result.label, 'POSITIVE');
    assert.ok(result.score > 0);
    assert.ok(result.positiveTokens.includes('هايل'));
  });

  it('should detect negative sentiment', () => {
    const result = analyzeSentiment('عيان');
    assert.equal(result.label, 'NEGATIVE');
    assert.ok(result.score < 0);
    assert.ok(result.negativeTokens.includes('عيان'));
  });

  it('should handle negation inversion', () => {
    const result = analyzeSentiment('ماشي هايل');
    assert.ok(result.score < 0, `Expected negative score, got ${result.score}`);
    assert.equal(result.negated, true);
  });

  it('should invert negative word to POSITIVE on double negation', () => {
    const arabicRes = analyzeSentiment('ماشي عيان');
    assert.equal(arabicRes.label, 'POSITIVE');
    assert.ok(arabicRes.score > 0);
    assert.equal(arabicRes.negated, true);

    const arabiziRes = analyzeSentiment('machi 3ayan');
    assert.equal(arabiziRes.label, 'POSITIVE');
    assert.ok(arabiziRes.score > 0);
    assert.equal(arabiziRes.negated, true);
  });

  it('should detect sentiment with Arabic prefixes on nouns and adjectives', () => {
    const result = analyzeSentiment('المنتوج هايل');
    assert.equal(result.label, 'POSITIVE');
    assert.ok(result.score > 0);
  });

  it('should handle intensifier scaling', () => {
    const plain = analyzeSentiment('هايل');
    const intensified = analyzeSentiment('هايل بزاف');
    assert.ok(intensified.score >= plain.score,
      `Intensified ${intensified.score} should be >= plain ${plain.score}`);
  });

  it('should detect mixed sentiment', () => {
    const result = analyzeSentiment('هايل بصح غالي');
    assert.equal(result.label, 'MIXED');
    assert.ok(result.positiveTokens.length > 0);
    assert.ok(result.negativeTokens.length > 0);
  });

  it('should handle Arabizi sentiment words', () => {
    const result = analyzeSentiment('hayel');
    assert.equal(result.label, 'POSITIVE');
  });

  it('should handle French loanword sentiment', () => {
    const result = analyzeSentiment('parfait');
    assert.equal(result.label, 'POSITIVE');
    assert.ok(result.score > 0);
  });

  it('should handle e-commerce review with code-switching', () => {
    const result = analyzeSentiment('المنتج هايل merci');
    assert.ok(result.score > 0);
  });

  it('should handle e-commerce review with price (numbers ignored)', () => {
    const result = analyzeSentiment('المنتج مليح prix 4500 DA');
    assert.ok(result.score > 0);
  });

  it('should return NEUTRAL for empty text', () => {
    const result = analyzeSentiment('');
    assert.equal(result.label, 'NEUTRAL');
    assert.equal(result.score, 0);
  });

  it('should return NEUTRAL for text with no sentiment words', () => {
    const result = analyzeSentiment('المنتج وصل');
    assert.equal(result.label, 'NEUTRAL');
  });
});

describe('wilayas & entities', () => {
  it('should register exactly 69 wilayas according to latest reform', () => {
    const all = getWilayas();
    assert.equal(all.length, 69);
  });

  it('should find wilaya by code including new wilayas (59-69)', () => {
    const alger = getWilayaByCode(16);
    assert.equal(alger?.name_fr, 'Alger');

    const bousaada = getWilayaByCode(68);
    assert.equal(bousaada?.name_ar, 'بوسعادة');

    const elabiodh = getWilayaByCode('69');
    assert.equal(elabiodh?.name_fr, 'El Abiodh Sidi Cheikh');
  });

  it('should extract wilaya by code, name, and alias', () => {
    const res1 = extractEntities('livraison l 16');
    assert.ok(res1.wilayas.some((w) => w.code === 16));

    const res2 = extractEntities('حاب نشري في وهران و نبعث لسطيف');
    assert.ok(res2.wilayas.some((w) => w.code === 31));
    assert.ok(res2.wilayas.some((w) => w.code === 19));

    const res3 = extractEntities('توصيل لبوسعادة و البهجة');
    assert.ok(res3.wilayas.some((w) => w.code === 68));
    assert.ok(res3.wilayas.some((w) => w.code === 16));
  });

  it('should extract Algerian payment methods', () => {
    const text = 'نخلصك عبر baridimob او كاش عند الاستلام او بالذهبية';
    const res = extractEntities(text);
    assert.ok(res.payments.some((p) => p.type === 'BARIDIMOB'));
    assert.ok(res.payments.some((p) => p.type === 'COD'));
    assert.ok(res.payments.some((p) => p.type === 'EDAHABIA'));
  });

  it('should extract numeric and colloquial Darja prices', () => {
    const text1 = 'السعر 4500 DA و التوصيل بـ 500 دج';
    const res1 = extractEntities(text1);
    assert.ok(res1.prices.some((p) => p.amount === 4500));
    assert.ok(res1.prices.some((p) => p.amount === 500));

    const text2 = 'سلعة شريتها بـ زوج ملاين و بقاتلي مية الف';
    const res2 = extractEntities(text2);
    assert.ok(res2.prices.some((p) => p.amount === 20000));
    assert.ok(res2.prices.some((p) => p.amount === 1000));

    const text3 = 'سومتها 3 mlayen و سلعة ثانية 5 ملاين';
    const res3 = extractEntities(text3);
    assert.ok(res3.prices.some((p) => p.amount === 30000));
    assert.ok(res3.prices.some((p) => p.amount === 50000));
  });

  it('should extract Algerian delivery companies and modes', () => {
    const text = 'ابعثهالي مع yalidine stop desk و خلاص كاش';
    const res = extractEntities(text);
    assert.ok(res.deliveries?.some((d) => d.company === 'YALIDINE'));
    assert.equal(res.deliveryMode?.mode, 'STOP_DESK');

    const text2 = 'livraison a domicile zr express';
    const res2 = extractEntities(text2);
    assert.ok(res2.deliveries?.some((d) => d.company === 'ZR_EXPRESS'));
    assert.equal(res2.deliveryMode?.mode, 'HOME_DELIVERY');
  });

  it('should extract and normalize Algerian phone numbers', () => {
    const text = 'عيطلي في 0661234567 ولا +213 555 12 34 56';
    const res = extractEntities(text);
    assert.equal(res.phones?.length, 2);
    assert.ok(res.phones?.some((p) => p.normalized === '0661234567'));
    assert.ok(res.phones?.some((p) => p.normalized === '0555123456'));
  });

  it('should resolve Algerian communes to parent wilaya', () => {
    const res1 = extractEntities('livrili l Rouiba svp');
    assert.ok(res1.wilayas.some((w) => w.code === 16 && w.commune === 'Rouiba'));

    const res2 = extractEntities('حاب نشري سلعة في العلمة');
    assert.ok(res2.wilayas.some((w) => w.code === 19 && w.commune === 'العلمة'));

    const res3 = extractEntities('livraison l عين الترك');
    assert.ok(res3.wilayas.some((w) => w.code === 31 && w.commune === 'عين الترك'));

    const res4 = extractEntities('rani f حاسي مسعود');
    assert.ok(res4.wilayas.some((w) => w.code === 30 && w.commune === 'حاسي مسعود'));
  });

  it('should parse compound colloquial Darja prices', () => {
    const res1 = extractEntities('سومة هاذي زوج ملاين و خمسمية الف');
    assert.ok(res1.prices.some((p) => p.amount === 25000));

    const res2 = extractEntities('chrit b 3 mlayen w 500 alf');
    assert.ok(res2.prices.some((p) => p.amount === 35000));

    const res3 = extractEntities('حسابك زوج ملاين و خمسين الف');
    assert.ok(res3.prices.some((p) => p.amount === 20500));

    const res4 = extractEntities('سعرها مليون و ميتين الف');
    assert.ok(res4.prices.some((p) => p.amount === 12000));
  });
});

describe('identifyIntent', () => {
  it('should classify ORDER intent', () => {
    const res = identifyIntent('سلام خاوتي حاب نكوموندي زوج حبات ابعثهالي للدار');
    assert.equal(res.intent, 'ORDER');
    assert.ok(res.confidence >= 0.7);
  });

  it('should classify PRICE_INQUIRY intent', () => {
    const res = identifyIntent('بشحال هادي خاوة شحال السومة تاعها؟');
    assert.equal(res.intent, 'PRICE_INQUIRY');
    assert.ok(res.confidence >= 0.7);
  });

  it('should classify AVAILABILITY_INQUIRY intent', () => {
    const res = identifyIntent('سلام عليكم كاين منها هادي مازالت ديسبو عندكم؟');
    assert.equal(res.intent, 'AVAILABILITY_INQUIRY');
    assert.ok(res.confidence >= 0.7);
  });

  it('should classify DELIVERY_INQUIRY intent', () => {
    const res = identifyIntent('شحال التوصيل لوهران و وقتاش تلحق؟');
    assert.equal(res.intent, 'DELIVERY_INQUIRY');
    assert.ok(res.confidence >= 0.7);
  });

  it('should classify COMPLAINT intent', () => {
    const res = identifyIntent('سلعة مكسرة ومفاتشة حشيتوهالي رجعولي دراهمي روتور');
    assert.equal(res.intent, 'COMPLAINT');
    assert.ok(res.confidence >= 0.7);
  });

  it('should classify GREETING intent', () => {
    const res = identifyIntent('السلام عليكم واش راك خويا لعزيز');
    assert.equal(res.intent, 'GREETING');
    assert.ok(res.confidence >= 0.7);
  });

  it('should return UNKNOWN for empty or unrelated text', () => {
    const res = identifyIntent('طاولة خشبية زرقاء 123');
    assert.equal(res.intent, 'UNKNOWN');
    assert.equal(res.confidence, 0);
  });

  it('should not prematurely classify inquiries as ORDER', () => {
    assert.equal(identifyIntent('حاب نعرف شحال التوصيل للدار').intent, 'DELIVERY_INQUIRY');
    assert.equal(identifyIntent('نحتاج تفاصيل أكثر على الأسعار').intent, 'PRICE_INQUIRY');
    assert.equal(identifyIntent('كيفاش نعرف وقتاش يوصل الطلب؟').intent, 'DELIVERY_INQUIRY');
    assert.equal(identifyIntent('3afak 7ab n3ref chhal livraison l blida??').intent, 'DELIVERY_INQUIRY');
    // Strong purchase verbs stay ORDER even with an inquiry marker present
    assert.equal(identifyIntent('حاب نكوموندي زوج حبات لوهران').intent, 'ORDER');
    assert.equal(identifyIntent('7ab ncommander 2 hbat l wahran svp').intent, 'ORDER');
  });
});

describe('AI Agent Integration', () => {
  it('should build complete structured agent context', () => {
    const msg = 'salam khoya rani baghi had lproduit b 2 mlayen l Constantine wla nversilk f baridimob? num ta3i 0770112233';
    const ctx = buildAgentContext(msg);
    assert.ok(ctx.groundedFacts.wilayas.some((w) => w.includes('قسنطينة')));
    assert.ok(ctx.groundedFacts.pricesDzd.some((p) => p.includes('20,000')));
    assert.ok(ctx.groundedFacts.payments.some((p) => p.includes('BaridiMob')));
    assert.ok(ctx.groundedFacts.phones.some((p) => p.includes('0770112233')));
    assert.equal(ctx.dialect.region, 'WEST');
    assert.equal(ctx.intent.intent, 'ORDER');
    assert.ok(ctx.intent.guideline.includes('طلب شراء'));
  });

  it('should format realistic ground-truth system prompt', () => {
    const msg = 'khedma 3ayana w sil3a khorda 7chawhali';
    const ctx = buildAgentContext(msg);
    const prompt = formatAgentSystemPrompt(ctx);
    assert.ok(prompt.includes('NEGATIVE'));
    assert.ok(prompt.includes('COMPLAINT'));
    assert.ok(prompt.includes('Escalation Triggered'));
  });
});

describe('detectDialect', () => {
  it('should detect Western Algerian dialect', () => {
    const res = detectDialect('شوالا راك باغي خوية غايا درك؟');
    assert.equal(res.region, 'WEST');
    assert.ok(res.confidence > 0.6);
  });

  it('should detect Eastern Algerian dialect', () => {
    const res = detectDialect('واشنهي هادا قداش يدير ياسر باهي');
    assert.equal(res.region, 'EAST');
    assert.ok(res.confidence > 0.6);
  });

  it('should detect Central Algerian dialect', () => {
    const res = detectDialect('واشنو هكداك حوايج العاصمة دروك');
    assert.equal(res.region, 'CENTER');
    assert.ok(res.confidence > 0.6);
  });

  it('should return GENERAL_DARJA when no regional markers found', () => {
    const res = detectDialect('سلام عليكم شكرا');
    assert.equal(res.region, 'GENERAL_DARJA');
  });
});

describe('Telecom Operators Detection', () => {
  it('should detect Mobilis operator, formatted number and WhatsApp URL', () => {
    const res = extractEntities('اتصل بي على 0661234567');
    assert.equal(res.phones?.length, 1);
    const ph = res.phones![0];
    assert.equal(ph.operator, 'MOBILIS');
    assert.ok(ph.operatorLabel?.includes('Mobilis'));
    assert.equal(ph.formatted, '+213 661 23 45 67');
    assert.equal(ph.whatsappUrl, 'https://wa.me/213661234567');
  });

  it('should detect Djezzy operator', () => {
    const res = extractEntities('mon numero 0770112233');
    assert.equal(res.phones?.length, 1);
    const ph = res.phones![0];
    assert.equal(ph.operator, 'DJEZZY');
    assert.ok(ph.operatorLabel?.includes('Djezzy'));
    assert.equal(ph.whatsappUrl, 'https://wa.me/213770112233');
  });

  it('should detect Ooredoo operator', () => {
    const res = extractEntities('0550998877');
    assert.equal(res.phones?.length, 1);
    const ph = res.phones![0];
    assert.equal(ph.operator, 'OOREDOO');
    assert.ok(ph.operatorLabel?.includes('Ooredoo'));
    assert.equal(ph.whatsappUrl, 'https://wa.me/213550998877');
  });

  it('should detect Algérie Télécom landline without WhatsApp URL', () => {
    const res = extractEntities('fixe 021 23 45 67');
    assert.equal(res.phones?.length, 1);
    const ph = res.phones![0];
    assert.equal(ph.operator, 'ALGERIE_TELECOM');
    assert.equal(ph.whatsappUrl, null);
  });
});

describe('Quantities and Product Attributes', () => {
  it('should extract colloquial Arabic quantities', () => {
    const quants = extractQuantities('حاب 2 حبات و 3 شكاير و دوزينة');
    assert.equal(quants.length, 3);
    assert.equal(quants[0].value, 2);
    assert.equal(quants[0].unit, 'حبة');
    assert.equal(quants[1].value, 3);
    assert.equal(quants[1].unit, 'شكارة');
    assert.equal(quants[2].value, 12);
    assert.equal(quants[2].unit, 'دوزينة');
  });

  it('should extract colloquial Arabizi quantities', () => {
    const quants = extractQuantities('zouj hbat w tlata boites w douzina');
    assert.equal(quants.length, 3);
    assert.equal(quants[0].value, 2);
    assert.equal(quants[0].unit, 'حبة');
    assert.equal(quants[1].value, 3);
    assert.equal(quants[1].unit, 'باكية');
    assert.equal(quants[2].value, 12);
    assert.equal(quants[2].unit, 'دوزينة');
  });

  it('should extract product colors and sizes', () => {
    const attrs = extractProductAttributes('بيجاما كحلة وبيضا مقاس XL وبونتير 42');
    assert.ok(attrs.colors.some((c) => c.includes('كحل')));
    assert.ok(attrs.colors.some((c) => c.includes('بيض')));
    assert.ok(attrs.sizes.includes('XL'));
    assert.ok(attrs.sizes.includes('42'));
  });
});

describe('Escalation Detection', () => {
  it('should detect legal threats as CRITICAL escalation', () => {
    const res = detectEscalation('نشكي بيكم للعدالة ولابوليس');
    assert.equal(res.needsEscalation, true);
    assert.equal(res.urgency, 'CRITICAL');
    assert.equal(res.reason, 'LEGAL_THREAT');
  });

  it('should detect angry customer as HIGH escalation', () => {
    const res = detectEscalation('سراقين حشيتوهالي رجعولي دراهمي');
    assert.equal(res.needsEscalation, true);
    assert.equal(res.urgency, 'HIGH');
    assert.equal(res.reason, 'ANGRY_CUSTOMER');
  });

  it('should detect human takeover requests as HIGH escalation', () => {
    const res = detectEscalation('حاب نهدر مع بنادم عيطولي');
    assert.equal(res.needsEscalation, true);
    assert.equal(res.urgency, 'HIGH');
    assert.equal(res.reason, 'HUMAN_REQUESTED');
  });

  it('should not escalate on normal customer inquiries', () => {
    const res = detectEscalation('سلام عليكم متوفر هذا الموديل؟');
    assert.equal(res.needsEscalation, false);
    assert.equal(res.urgency, 'NONE');
    assert.equal(res.reason, null);
  });
});

describe('Agent Context with Escalation and Attributes', () => {
  it('should include escalation and attributes in agent context', () => {
    const msg = 'حاب 2 حبات كحلة مقاس XL لوهران 0661234567';
    const ctx = buildAgentContext(msg);
    assert.equal(ctx.escalation.needsEscalation, false);
    assert.ok(ctx.groundedFacts.phones.some((p) => p.includes('Mobilis')));
    assert.ok(ctx.groundedFacts.quantities.some((q) => q.includes('2') && q.includes('حبة')));
    assert.ok(ctx.groundedFacts.productAttributes.colors.some((c) => c.includes('كحل')));
    assert.ok(ctx.groundedFacts.productAttributes.sizes.includes('XL'));
  });

  it('should include escalation notice in system prompt when triggered', () => {
    const msg = 'سراقين حشيتوهالي رجعولي دراهمي';
    const ctx = buildAgentContext(msg);
    const prompt = formatAgentSystemPrompt(ctx);
    assert.ok(prompt.includes('Escalation Triggered'));
    assert.ok(prompt.includes('ANGRY_CUSTOMER'));
  });
});

describe('Dialect Data and Few-Shot Dialogues', () => {
  it('should return dialect metadata for regional dialects', () => {
    const westMeta = getDialectMetadata('WEST');
    assert.ok(westMeta.name_ar.includes('الغرب'));
    assert.ok(westMeta.markers.length > 0);

    const eastMeta = getDialectMetadata('EAST');
    assert.ok(eastMeta.name_ar.includes('الشرق'));

    const southMeta = getDialectMetadata('SOUTH');
    assert.ok(southMeta.name_ar.includes('الجنوب'));
  });

  it('should retrieve few-shot dialogues by region and intent', () => {
    const westDialogues = getFewShotDialogues('WEST', undefined, 2);
    assert.equal(westDialogues.length, 2);
    assert.ok(westDialogues.every((d) => d.region === 'WEST'));

    const eastDialogues = getFewShotDialogues('EAST', 'ORDER', 2);
    assert.equal(eastDialogues.length, 2);
    assert.ok(eastDialogues.some((d) => d.intent === 'ORDER'));
  });

  it('should include few-shot examples in agent context and system prompt', () => {
    const msg = 'salam khoya kirak ghaya baghi nchri sberdina';
    const ctx = buildAgentContext(msg);
    assert.ok(ctx.fewShotExamples && ctx.fewShotExamples.length > 0);
    const prompt = formatAgentSystemPrompt(ctx);
    assert.ok(prompt.includes('أمثلة واقعية لنبرة الرد'));
  });
});

describe('Cultural Knowledge and Slang Detection', () => {
  it('should load cultural data successfully', () => {
    const cdata = getCulturalData();
    assert.ok(cdata.proverbs.length >= 20);
    assert.ok(cdata.memes_and_trends.length >= 10);
    assert.ok(cdata.landmarks.length >= 10);
    assert.ok(cdata.gastronomy.length >= 10);
  });

  it('should load slang data successfully', () => {
    const sdata = getSlangData();
    assert.ok(sdata.expressions.length >= 20);
  });

  it('should detect proverbs and memes', () => {
    const text = 'الحجرة في بلاصتها ثقيلة وراك فاهم يا خويا';
    const res = detectCulturalReferences(text);
    assert.equal(res.hasCulturalReference, true);
    assert.ok(res.proverbs.some((p) => p.canonicalName === 'الحجرة في بلاصتها ثقيلة'));
    assert.ok(res.memesAndTrends.some((m) => m.canonicalName === 'راك فاهم'));
  });

  it('should detect landmarks and gastronomy', () => {
    const text = 'حاب ناكل رشتة عاصمية وكرانتيكا حامية في باب الواد';
    const res = detectCulturalReferences(text);
    assert.equal(res.hasCulturalReference, true);
    assert.ok(res.gastronomy.some((f) => f.canonicalName.includes('رشتة')));
    assert.ok(res.gastronomy.some((f) => f.canonicalName.includes('الكرانتيكا')));
    assert.ok(res.landmarks.some((l) => l.canonicalName.includes('باب الواد')));
  });

  it('should detect slang expressions', () => {
    const text = 'سلعتكم كابا أصلية وسلعة لوز ماشي خردة';
    const res = detectCulturalReferences(text);
    assert.equal(res.hasCulturalReference, true);
    assert.ok(res.slangExpressions.some((s) => s.canonicalName === 'سلعة كابا' || s.matchedText === 'كابا'));
    assert.ok(res.slangExpressions.some((s) => s.canonicalName === 'خردة'));
  });

  it('should include cultural section in agent context and system prompt', () => {
    const text = 'طاح الحك وصاب غطاه، ابعثلي رشتة عاصمية لباب الواد';
    const ctx = buildAgentContext(text);
    assert.ok(ctx.cultural);
    assert.equal(ctx.cultural.hasCulturalReference, true);
    const prompt = formatAgentSystemPrompt(ctx);
    assert.ok(prompt.includes('إشارات ثقافية وشعبية'));
  });

  it('should return OpenAI tool definitions including cultural and society detection', () => {
    const tools = getOpenAiToolDefinitions();
    assert.equal(tools.length, 27);
    const toolNames = tools.map((t: any) => t.function.name);
    assert.ok(toolNames.includes('lookup_algerian_procedure'));
    assert.ok(toolNames.includes('find_algerian_services'));
    assert.ok(toolNames.includes('lookup_algerian_law'));
    assert.ok(toolNames.includes('get_wilaya_profile'));
    assert.ok(toolNames.includes('conjugate_darja_verb'));
    assert.ok(toolNames.includes('unified_algerian_query'));
    assert.ok(toolNames.includes('search_algerian_knowledge_lake'));
    assert.ok(toolNames.includes('get_algerian_lake_stats'));
    const names = tools.map((t: any) => t.function.name);
    assert.ok(names.includes('extract_order_payload'));
    assert.ok(names.includes('parse_algerian_message'));
    assert.ok(names.includes('get_wilaya_details'));
    assert.ok(names.includes('check_human_escalation'));
    assert.ok(names.includes('detect_cultural_references'));
    assert.ok(names.includes('respond_to_darja'));
    assert.ok(names.includes('moderate_darja_text'));
    assert.ok(names.includes('search_algerian_knowledge'));
    assert.ok(names.includes('lookup_algerian_admin_guide'));
    assert.ok(names.includes('estimate_algerian_shipping'));
    assert.ok(names.includes('convert_algerian_currency'));
    assert.ok(names.includes('analyze_algerian_society'));
    assert.ok(names.includes('parse_algerian_rip_ccp'));
    assert.ok(names.includes('get_algerian_holidays'));
    assert.ok(names.includes('resolve_algerian_commune'));
    assert.ok(names.includes('extract_algerian_ner'));
    assert.ok(names.includes('analyze_emotion'));
    assert.ok(names.includes('profile_code_switching'));
    assert.ok(names.includes('transliterate_darja'));
  });
});

describe('AlgeriaGeo 69 Wilayas', () => {
  it('should load all 69 official wilayas', () => {
    const wilayas = getWilayas();
    assert.equal(wilayas.length, 69);
    assert.equal(wilayas[0].code, 1);
    assert.equal(wilayas[68].code, 69);
    assert.equal(wilayas[68].name_ar, 'الأبيض سيدي الشيخ');
    assert.equal(wilayas[68].name_fr, 'El Abiodh Sidi Cheikh');
  });

  it('should fetch wilaya 59 Aflou with era 69', () => {
    const w59 = getWilayaByCode(59);
    assert.ok(w59);
    assert.equal(w59.name_ar, 'أفلو');
    assert.equal(w59.name_fr, 'Aflou');
    assert.equal(w59.era, 69);
    assert.ok(w59.communes_sample && w59.communes_sample.length > 0);
  });

  it('should extract entities including new wilayas', () => {
    const text = 'حاب توصيل لبلدية بريكة في باتنة أو لأفلو ولاية 59';
    const res = extractEntities(text);
    const codes = res.wilayas.map((w) => w.code);
    assert.ok(codes.includes(59) || codes.includes(60) || codes.includes(5));
  });
});

describe('Dialogue Response Engine', () => {
  it("should respond to 'wach ya khoy' with 'we cv hamdoulah'", () => {
    const res = respondToDarja('wach ya khoy');
    assert.ok(res.reply.toLowerCase().includes('cv') || res.reply.toLowerCase().includes('hamdoulah'));
    assert.equal(res.script, 'arabizi');
    assert.equal(res.intent, 'WELLBEING_INQUIRY');
  });

  it('should respond in Arabic script when asked in Arabic', () => {
    const res = respondToDarja('واش يا خويا واش راك');
    assert.equal(res.script, 'arabic');
    assert.ok(res.reply.includes('الحمد لله') || res.reply.includes('لاباس'));
  });

  it('should handle Islamic greetings', () => {
    const res = respondToDarja('salam alaykom khoya');
    assert.ok(res.reply.toLowerCase().includes('wa alaykom'));
  });

  it('should handle merchant persona', () => {
    const res = respondToDarja('wach ya khoy', { persona: 'merchant' });
    assert.ok(res.reply.toLowerCase().includes('boutique') || res.reply.toLowerCase().includes('sel3a') || res.reply.toLowerCase().includes('cv'));
  });
});

describe('Profanity and Content Moderation', () => {
  it('should detect street insult in Arabic', () => {
    const res = detectProfanity('يا حمار راك غالط');
    assert.equal(res.isProfane, true);
    assert.ok(res.severity === 'low' || res.severity === 'medium');
    assert.ok(res.matches.some((m) => m.term === 'hmar'));
  });

  it('should detect Arabizi slur with HIGH severity', () => {
    const res = detectProfanity('nik mok ya weld l9ahba');
    assert.equal(res.isProfane, true);
    assert.equal(res.severity, 'high');
  });

  it('should censor profanity with mask', () => {
    const censored = censorProfanity('يا حمار ما تعيطش', '***');
    assert.ok(!censored.includes('حمار'));
    assert.ok(censored.includes('***'));
  });

  it('should report clean text as not profane', () => {
    const res = detectProfanity('سلعة بزاف شابة يعطيكم الصحة نزيد نكوموندي');
    assert.equal(res.isProfane, false);
    assert.equal(res.severity, 'none');
    assert.equal(isProfane('سلعة بزاف شابة'), false);
  });
});

describe('Memes and Franco-Darja Loanwords', () => {
  it('should detect viral Algerian memes', () => {
    const text = 'قالو فاك يا حشيشة و زوخ وطير و وان تو ثري فيفا لالجيري';
    const memes = detectMemes(text);
    assert.ok(memes.length >= 2);
    const phrases = memes.map((m) => m.canonicalName);
    assert.ok(phrases.includes('فاك يا حشيشة') || phrases.includes('زوخ وطير'));
  });

  it('should detect French-Darja loanwords and hybrid verbs', () => {
    const text = 'حاب نكوموندي هاد السبردينة كابا ديسبو وبوانتير 42';
    const matches = detectFrancoDarja(text);
    assert.ok(matches.length >= 3);
    const origins = matches.map((m) => m.frOrigin);
    assert.ok(origins.includes('commander'));
    assert.ok(origins.includes('disponible'));
    assert.ok(origins.includes('cabas'));
  });
});

describe('Sentiment v2 Multi-Word & 55K-Trained ML Model', () => {
  it('should match multi-word Darja sentiment phrases', () => {
    const pos = analyzeSentiment('ما شاء الله خدمة متقونة يعطيكم الصحة');
    assert.equal(pos.label, 'POSITIVE');
    assert.ok(pos.score > 0.5);

    const neg = analyzeSentiment('الله لا تربحك يا حقار');
    assert.equal(neg.label, 'NEGATIVE');
    assert.ok(neg.score < -0.5);
  });

  it('should use ML fallback on unseen Arabizi praise', () => {
    const res = analyzeSentiment('Thbliiii bravo souade');
    assert.equal(res.label, 'POSITIVE');
    assert.ok(res.score > 0);
    assert.ok(res.method === 'ml' || res.method === 'hybrid');
    assert.ok(res.probabilities);
  });

  it('should support explicit ml and lexicon modes', () => {
    const mlOnly = analyzeSentiment('حتى السعودية قاتلكم ماكمش عرب اتفوووو', { mode: 'ml' });
    assert.equal(mlOnly.label, 'NEGATIVE');
    assert.equal(mlOnly.method, 'ml');

    const lexOnly = analyzeSentiment('ماشي عيان', { mode: 'lexicon' });
    assert.equal(lexOnly.label, 'POSITIVE');
    assert.equal(lexOnly.method, 'lexicon');
  });
});

describe('Dialect Merged Markers & Doro/Melyoun Entities', () => {
  it('should detect enriched markers loaded from dialects.json', () => {
    const east = detectDialect('جيبلي السنارية و المصلحة من فضلك');
    assert.equal(east.region, 'EAST');

    const west = detectDialect('ڨارعلي عند الشرجم في تلمسان');
    assert.equal(west.region, 'WEST');
  });

  it('should extract doro and melyoun currency variants', () => {
    const res1 = extractEntities('زيدني 50 دورو ولا مية دورو');
    const amounts1 = res1.prices.map((p) => p.amount);
    assert.ok(amounts1.includes(250));
    assert.ok(amounts1.includes(500));

    const res2 = extractEntities('pc gamer 15 melyoun');
    assert.ok(res2.prices.some((p) => p.amount === 150000));
  });
});

describe('Dialogue KB Retrieval & Custom Rules', () => {
  it('should handle rule fallback gracefully without errors', () => {
    const res = respondToDarja('شحال السومة تاع السبردينة؟', { strategy: 'rules' });
    assert.ok(res.intent === 'PRICE_INQUIRY' || res.intent === 'DELIVERY_INQUIRY');
    assert.ok(res.reply.length > 0);
  });

  it('should retrieve grounded Algerian replies from DziriAlign/DziriEval KB', () => {
    const res = respondToDarja('Khoya, had sabat chhal mellekher? Ghali chwiya.', { strategy: 'retrieval' });
    assert.equal(res.source, 'kb_retrieval');
    assert.ok(res.reply.length > 10);
    assert.ok(res.confidence >= 0.7);
  });

  it('should prioritize custom rules ahead of built-in rules', () => {
    const res = respondToDarja('وقتاش تفتحو خويا؟', {
      customRules: [
        {
          intent: 'HOURS',
          patterns_arabizi: ['wa9tech taftah'],
          patterns_arabic: ['وقتاش تفتحو'],
          responses_arabizi: ['Naftahou kol youm men 9h l 21h!'],
          responses_arabic: ['نفتحو كل يوم من 9 صباحاً لـ 9 ليلاً!'],
        },
      ],
    });
    assert.equal(res.intent, 'HOURS');
    assert.equal(res.source, 'custom_rule');
  });
});

describe('DarjaPipeline Unified Facade', () => {
  it('should run one-call analyze() across all modules', () => {
    const report = analyze('salam kho hab nchri 2 hbat noir l wahran 0661234567');
    assert.equal(report.intent?.intent, 'ORDER');
    assert.ok(report.dialect && ['WEST', 'GENERAL_DARJA'].includes(report.dialect.region));
    assert.ok(report.entities?.wilayas.some((w) => w.code === 31));
    assert.ok(report.sentiment);
    assert.ok(report.reply);
  });

  it('should support fluent customization and batch analysis', () => {
    const nlp = new DarjaPipeline({ storeName: 'DzShop', persona: 'merchant' })
      .extendLexicon({ ممتازجدا: 0.95 }, { كارثي: -0.9 })
      .addStopwords(['كلمةزايدة'])
      .addProfanity(['منبوذ']);

    assert.equal(nlp.moderate('انت منبوذ').isProfane, true);
    const cleaned = nlp.clean('المنتج تاع كلمةزايدة ممتازجدا');
    assert.ok(!cleaned.includes('كلمةزايدة'));

    const batch = nlp.analyzeBatch(['wach ya khoy', 'سلعة ممتازجدا']);
    assert.equal(batch.length, 2);
    assert.equal(batch[1].sentiment?.label, 'POSITIVE');
  });
});

describe('DarjaClassifier Zero-Dep Trainer', () => {
  it('should fit, predict, evaluate, and roundtrip serialize to JSON', () => {
    const texts = [
      'سلام حاب نكوموندي حبة لوهران', 'ابعثلي زوج حبات للجزائر', 'راني باغي نشري',
      'شحال السومة تاعها', 'بشحال يدير هذا', 'شحال بري تاعو',
      'سلعة مكسرة رجعولي دراهمي', 'خردة وحشيتوهالي', 'ما وصلتش روتور',
    ];
    const labels = ['ORDER', 'ORDER', 'ORDER', 'PRICE', 'PRICE', 'PRICE', 'COMPLAINT', 'COMPLAINT', 'COMPLAINT'];
    const clf = new DarjaClassifier().fit(texts, labels);
    const pred = clf.predict('شحال السومة لوهران');
    assert.ok(pred.label === 'PRICE' || pred.label === 'ORDER');
    const probSum = Object.values(pred.probabilities).reduce((a, b) => a + b, 0);
    assert.ok(Math.abs(probSum - 1) < 0.02);

    const metrics = clf.evaluate(texts, labels);
    assert.ok(metrics.accuracy >= 0.85);

    clf.partialFit(['حاب نحجز وحدة لسطيف'], ['ORDER']);
    const restored = DarjaClassifier.fromJSON(clf.toJSON());
    assert.equal(restored.predict('حشيتوهالي خردة').label, 'COMPLAINT');
  });
});

describe('DarjaChat Multi-Turn Stateful Session', () => {
  it('should accumulate slots across turns and confirm order', () => {
    const chat = new DarjaChat({ storeName: 'DzStore', persona: 'merchant' });

    const t1 = chat.send('salam kho hab nchri 2 hbat noir XL');
    assert.equal(t1.readyToConfirm, false);
    assert.ok(t1.missingSlots.includes('wilaya') && t1.missingSlots.includes('phone'));

    const t2 = chat.send('l wahran');
    assert.equal(t2.readyToConfirm, false);
    assert.deepEqual(t2.missingSlots, ['phone']);
    assert.ok(t2.extractedSlots.wilayas.some((w) => w.code === 31));

    const t3 = chat.send('0661234567');
    assert.equal(t3.readyToConfirm, true);
    assert.deepEqual(t3.missingSlots, []);
    assert.equal(t3.intent, 'ORDER_CONFIRMED');
    assert.ok(t3.reply.includes('0661234567'));

    chat.reset();
    assert.equal(chat.history.length, 0);
  });
});

describe('HTTP Microservice Integration', () => {
  it('should serve /api/wilayas/:code and /api/analyze endpoints cleanly', async () => {
    const server = startServer({ host: '127.0.0.1', port: 0 });
    await new Promise<void>((resolve) => server.once('listening', () => resolve()));
    const addr = server.address();
    const port = typeof addr === 'object' && addr ? addr.port : 0;
    assert.ok(port > 0 && port !== 8080);

    try {
      const wRes = await fetch(`http://127.0.0.1:${port}/api/wilayas/16`);
      assert.equal(wRes.status, 200);
      const w16: any = await wRes.json();
      assert.equal(w16.code, 16);
      assert.equal(w16.name_fr, 'Alger');

      const aRes = await fetch(`http://127.0.0.1:${port}/api/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: 'حاب نكوموندي لسطيف بسومة 2000 دج 0661234567' }),
      });
      assert.equal(aRes.status, 200);
      const body: any = await aRes.json();
      assert.equal(body.intent.intent, 'ORDER');
      assert.ok(body.entities.wilayas.some((w: any) => w.code === 19));
    } finally {
      (server as any).closeAllConnections?.();
      await new Promise<void>((resolve) => server.close(() => resolve()));
    }
  });
});

describe('DarjaAIAgent & MCP Server', () => {
  it('should execute agent tools and run multi-turn offline DarjaAIAgent', async () => {
    const parsed = executeAgentTool('parse_algerian_message', {
      text: 'hab nchri b 500 doro aflou 0661234567',
    });
    assert.ok(parsed.wilayas.some((w: any) => w.code === 59));
    assert.ok(parsed.prices_dzd.some((p: any) => p.amount === 2500));

    const wil = executeAgentTool('get_wilaya_details', { code: 59 });
    assert.equal(wil.name_fr, 'Aflou');

    const analyzed = executeAgentTool('analyze_darja_message', { text: 'wach ya khoy' });
    assert.ok(analyzed.reply && analyzed.sentiment);

    const bot = new DarjaAIAgent({ storeName: 'DzTest' });
    const r1 = await bot.ask('hab nchri 2 hbat noir l aflou');
    assert.equal(r1.provider, 'offline');
    assert.equal(r1.readyToConfirm, false);
    assert.ok(r1.missingSlots.includes('phone'));

    const r2 = await bot.ask('0661234567');
    assert.equal(r2.readyToConfirm, true);
    assert.equal(r2.intent, 'ORDER_CONFIRMED');
    assert.ok('mcpServers' in DarjaAIAgent.getMcpConfig('node'));
  });

  it('should handle MCP JSON-RPC 2.0 initialize, tools/list, and tools/call', () => {
    const initResp = handleMcpMessage({ jsonrpc: '2.0', id: 1, method: 'initialize' });
    assert.equal(initResp?.result.serverInfo.name, 'darja-nlp-kit');

    const notifResp = handleMcpMessage({ jsonrpc: '2.0', method: 'notifications/initialized' });
    assert.equal(notifResp, null);

    const listResp = handleMcpMessage({ jsonrpc: '2.0', id: 2, method: 'tools/list' });
    const names = listResp?.result.tools.map((t: any) => t.name) || [];
    assert.ok(names.includes('analyze_darja_message'));
    assert.ok(names.includes('parse_algerian_message'));

    const callResp = handleMcpMessage({
      jsonrpc: '2.0',
      id: 3,
      method: 'tools/call',
      params: { name: 'get_wilaya_details', arguments: { code: 16 } },
    });
    assert.equal(callResp?.result.isError, false);
    const payload = JSON.parse(callResp?.result.content[0].text);
    assert.equal(payload.name_fr, 'Alger');
  });
});

describe('Hybrid RAG & Algerian Commerce/Admin Tools', () => {
  it('should retrieve Algerian admin/finance guides across Arabic and Arabizi', () => {
    const hitsAz = searchAlgerianKnowledge('kifach ndir carte auto entrepreneur anae', 2);
    assert.ok(hitsAz.length > 0 && hitsAz[0].docId === 'dz_admin_auto_entrepreneur');

    const hitsAr = searchAlgerianKnowledge('تحويل الدراهم في بريدي موب برقم RIP', 2);
    assert.ok(hitsAr.length > 0 && hitsAr[0].docId === 'dz_finance_baridimob');

    const custom = new DarjaRAG();
    custom.addDocument({
      docId: 'custom_1',
      title: 'ضمان المتجر',
      content: 'ضمان لمدة سنة كاملة مع استبدال مجاني',
      keywords: ['garantie', 'ضمان'],
    });
    const res = custom.query('garantie', 1);
    assert.equal(res[0].docId, 'custom_1');
  });

  it('should compute 69-wilaya shipping, convert doro/centimes, and ground offline agent', async () => {
    assert.equal(resolveWilaya('أفلو')?.code, 59);
    const home59 = estimateAlgerianShipping({ toWilaya: 59, fromWilaya: 16, mode: 'home' });
    const desk59 = estimateAlgerianShipping({ toWilaya: 59, fromWilaya: 16, mode: 'stop_desk' });
    assert.ok(home59.estimated_price_dzd > desk59.estimated_price_dzd);

    const conv = convertAlgerianCurrency('500 دورو');
    assert.equal(conv.dzd, 2500);
    assert.equal(conv.centimes, 250000);

    const guide = lookupAlgerianAdminGuide('جواز السفر البيومتري باسبور');
    assert.ok(guide.count >= 1 && guide.results[0].id === 'dz_admin_passport');

    const toolRes = executeAgentTool('convert_algerian_currency', { amount_or_text: '2 مليون' });
    assert.equal(toolRes.dzd, 20000);

    const bot = new DarjaAIAgent({ provider: 'offline' });
    const r1 = await bot.ask('500 دورو شحال تساوي بالدينار؟');
    assert.ok(r1.reply.includes('2,500'));
    assert.ok(r1.toolCallsExecuted.includes('convert_algerian_currency'));
  });
});

describe('Algerian Society, Tamazight, RIP/CCP, Holidays & HTTP Endpoints', () => {
  it('should detect Tamazight terms, institutions, universities, clubs, holidays & RIP/CCP with scam guard', () => {
    const tam = detectTamazightTerms('Azul خويا tanemmirt على تويزة في تيزي');
    const terms = tam.map((t) => t.term);
    assert.ok(terms.includes('أزول') && terms.includes('ثانميرث') && terms.includes('تويزة') && terms.includes('تيزي'));

    const ents = extractSocietyEntities('راني نقرا في باب الزوار USTHB ونشجع USMA ونسقسي على CNAS و AADL');
    assert.ok(ents.universities.some((u) => u.code === 'USTHB'));
    assert.ok(ents.footballClubs.some((c) => c.code === 'USMA'));
    assert.ok(ents.institutions.some((i) => i.code === 'CNAS'));
    assert.ok(ents.institutions.some((i) => i.code === 'AADL'));

    const rip = parseAlgerianRipCcp('RIP: 00799999001234567891 و CCP 987654 clé 12 عطيني كود التفعيل OTP بريدي موب', true);
    assert.equal(rip.scamWarning, true);
    assert.equal(rip.accounts.length, 2);
    assert.equal(rip.accounts[0].isAlgeriePosteRip, true);
    assert.ok(rip.accounts[0].masked.includes('******'));
    assert.equal(rip.accounts[1].kind, 'CCP');
    assert.equal(rip.accounts[1].key, '12');

    const hol = getAlgerianHolidays(7, 5);
    assert.equal(hol.matched_fixed_holiday.name_ar, 'عيد الاستقلال والشباب');
    assert.ok(Array.isArray(hol.lunar_holidays_info) && hol.lunar_holidays_info.length >= 4);

    const soc = analyzeAlgerianSociety('أزول خويا، جامعة بجاية وعيد الاستقلال RIP 00799999001234567891', true);
    assert.equal(soc.hasSocietySignals, true);
    assert.ok(soc.summary.includes('أمازيغية:'));
  });

  it('should integrate society into agent context, tools, DarjaRAG addKbFile, and HTTP server', async () => {
    const ctx = buildAgentContext('Azul خويا ابعثلي OTP تاع بريدي موب RIP 00799999001234567891');
    assert.equal(ctx.society?.hasSocietySignals, true);
    assert.equal(ctx.society?.scamWarning, true);
    const prompt = formatAgentSystemPrompt(ctx);
    assert.ok(prompt.includes('إشارات المجتمع الجزائري والبريد والأمازيغية'));
    assert.ok(prompt.includes('OTP'));

    const bot = new DarjaAIAgent({ provider: 'offline' });
    const scamReply = await bot.ask('ابعثلي كود التفعيل OTP تاع بريدي موب');
    assert.ok(scamReply.reply.includes('OTP'));
    assert.ok(scamReply.toolCallsExecuted.includes('parse_algerian_rip_ccp'));

    const tSoc = executeAgentTool('analyze_algerian_society', { text: 'شبيبة القبائل JSK و CNAS' });
    assert.equal(tSoc.hasSocietySignals, true);
    const tRip = executeAgentTool('parse_algerian_rip_ccp', { text: '00799999001234567891', mask: true });
    assert.ok(tRip.accounts[0].masked.includes('******'));
    const tHol = executeAgentTool('get_algerian_holidays', { month: 1, day: 12 });
    assert.ok(tHol.matched_fixed_holiday.name_ar.includes('يناير'));

    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'darja-kb-'));
    try {
      const kbFile = path.join(tmpDir, 'pack_law.json');
      fs.writeFileSync(
        kbFile,
        JSON.stringify({
          entries: [
            {
              id: 'law_pack_1',
              category: 'law_and_rights',
              title_ar: 'مدة عقد الإيجار السكني في الجزائر',
              keywords: ['عقد', 'الايجار', 'السكني'],
              content_ar: 'يحرر عقد الإيجار السكني كتابيا في الجزائر.',
              content_darja: 'عقد الكراء السكني يتكتب عند الموثق وفق القانون المدني الجزائري.',
            },
          ],
        }),
        'utf-8'
      );
      const customRag = new DarjaRAG();
      const added = customRag.addKbFile(kbFile);
      assert.equal(added, 1);
      const hits = customRag.query('عقد الإيجار السكني', 1);
      assert.equal(hits[0].docId, 'law_pack_1');
    } finally {
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }

    const server = startServer({ host: '127.0.0.1', port: 0 });
    await new Promise<void>((resolve) => server.once('listening', () => resolve()));
    const addr = server.address();
    const port = typeof addr === 'object' && addr ? addr.port : 0;
    assert.ok(port > 0 && port !== 8080);
    try {
      const hRes = await fetch(`http://127.0.0.1:${port}/api/holidays?month=7&day=5`);
      assert.equal(hRes.status, 200);
      const hJson: any = await hRes.json();
      assert.equal(hJson.matched_fixed_holiday.month, 7);

      const sRes = await fetch(`http://127.0.0.1:${port}/api/society`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: 'جامعة باب الزوار USTHB' }),
      });
      assert.equal(sRes.status, 200);
      const sJson: any = await sRes.json();
      assert.equal(sJson.has_society_signals, true);
      assert.equal(sJson.universities.length, 1);
      assert.ok(sJson.universities[0].name_ar && sJson.universities[0].matched_text);

      const pRes = await fetch(`http://127.0.0.1:${port}/api/parse`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: 'نخلص عبر baridimob' }),
      });
      assert.equal(pRes.status, 200);
      const pJson: any = await pRes.json();
      assert.equal(pJson.payments[0].type, 'BARIDIMOB');

      const rRes = await fetch(`http://127.0.0.1:${port}/api/tools/rip`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: '00799999001234567891 otp baridimob', mask: true }),
      });
      assert.equal(rRes.status, 200);
      const rJson: any = await rRes.json();
      assert.equal(rJson.scam_warning, true);
      assert.equal(rJson.accounts.length, 1);
      assert.equal(rJson.accounts[0].is_algerie_poste_rip, true);

      const cRes = await fetch(`http://127.0.0.1:${port}/api/tools/commune`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: '16008' }),
      });
      assert.equal(cRes.status, 200);
      const cJson: any = await cRes.json();
      assert.equal(cJson.wilaya_code, 16);
      assert.equal(cJson.commune_name_fr, 'Bab El Oued');

      const toolCommune = executeAgentTool('resolve_algerian_commune', { query: 'باب الوادي' });
      assert.equal(toolCommune.postal_code, '16008');
    } finally {
      (server as any).closeAllConnections?.();
      await new Promise<void>((resolve) => server.close(() => resolve()));
    }

    const ragBot = new DarjaAIAgent({ provider: 'offline' });
    const ragTurn = await ragBot.ask('ابعثلي خطوات استخراج جواز السفر البيومتري باسبور');
    assert.notEqual(ragTurn.intent, 'ORDER_SLOT_FILLING');
    assert.ok(ragTurn.toolCallsExecuted.includes('search_algerian_knowledge'));
    assert.equal(ragBot.chatSession.activeIntent, 'UNKNOWN');

    const casualChat = new DarjaChat({ persona: 'casual' });
    const cTurn = casualChat.send('ابعثلي الميساج');
    assert.notEqual(cTurn.intent, 'ORDER_SLOT_FILLING');

    const mlPos = analyzeSentiment('خدمة هايلة بزاف يعطيكم الصحة 👍', { mode: 'ml' });
    assert.equal(mlPos.label, 'POSITIVE');
    assert.ok(mlPos.probabilities);
  });
});

describe('communes & postal resolution', () => {
  it('should resolve all 1,541 communes across 69 wilayas', () => {
    const comms = allCommunes();
    assert.equal(comms.length, 1541);
    const codes = new Set(comms.map((c) => c.wilayaCode));
    assert.equal(codes.size, 69);
    assert.equal(getCommunesByWilaya(16).length, 57);
  });

  it('should resolve commune by Arabic name, French name, and postal code', () => {
    const ar = resolveCommune('باب الوادي');
    assert.ok(ar && ar.wilayaCode === 16 && ar.postalCode === '16008');
    const fr = resolveCommune('Tizi Ouzou');
    assert.ok(fr && fr.wilayaCode === 15);
    const pc = resolvePostalCode('31019');
    assert.ok(pc && pc.wilayaCode === 31 && pc.nameFr === 'Mers El Kebir');
  });

  it('should expose resolveAlgerianCommune tool with snake_case payload', () => {
    const tool = resolveAlgerianCommune('باب الوادي');
    assert.equal(tool.commune_name_fr, 'Bab El Oued');
    assert.equal(tool.wilaya_code, 16);
    assert.equal(tool.postal_code, '16008');
    assert.ok(resolveAlgerianCommune('garbagexyz123').error);
  });

  it('should resolve wilaya by commune name and postal code', () => {
    assert.equal(resolveWilaya('باب الوادي')?.code, 16);
    assert.equal(resolveWilaya('31019')?.code, 31);
  });

  it('should extract communes from free text without nested false positives', () => {
    const ex = extractCommunes('commande livraison vers Bab El Oued avec Yalidine');
    const codes = ex.map((c) => c.wilayaCode);
    assert.ok(codes.includes(16));
    assert.ok(!codes.includes(39)); // 'El Oued' must NOT shadow 'Bab El Oued'
    const ent = extractEntities('commande livraison vers Bab El Oued avec Yalidine');
    const entCodes = ent.wilayas.map((w) => w.code);
    assert.ok(entCodes.includes(16));
    assert.ok(!entCodes.includes(39)); // 'El Oued' must NOT shadow 'Bab El Oued'
  });

  it('should auto-load optional RAG packs gracefully (no-op on clean checkout)', () => {
    const rag = DarjaRAG.fromDefaultKB();
    assert.equal(typeof rag.loadedOptionalPacks, 'number');
    assert.ok(rag.documents.length >= 27);
    const hits = rag.query('كيفاش نخرج جواز السفر البيومتري', 3);
    assert.ok(hits.length >= 1);
    assert.ok(typeof hits[0].snippet === 'string' && hits[0].snippet.length > 0);
  });
});

describe('v4 innovations: DarjaPhonex, CodeSwitch, Bidirectional Arabizi, NER, Emotion & Parity', () => {
  it('should match DarjaPhonex cross-script terms and fuzzy spelling', () => {
    assert.equal(darjaPhoneticKey('بزاف'), darjaPhoneticKey('bezzaf'));
    assert.ok(darjaSimilarity('بزاف', 'bezzaf') >= 0.85);
    assert.ok(darjaSimilarity('babl ouad', 'bab el oued') >= 0.70);
    assert.equal(damerauLevenshtein('bab', 'bba'), 1);
    const m = fuzzyMatchTerm('babl ouad', ['Oran', 'Bab El Oued', 'Setif'], 0.7);
    assert.ok(m && m.candidate === 'Bab El Oued' && m.score >= 0.7);
  });

  it('should profile token-level code switching accurately', () => {
    const mixed = profileCodeSwitching('salam khouya svp livrer l oran');
    assert.equal(mixed.isCodeSwitched, true);
    assert.ok(mixed.codeSwitchIndex > 0);
    assert.ok(mixed.switchPoints.length >= 1);
    assert.ok((mixed.languageCounts.FRENCH || 0) >= 2);
    const tam = profileCodeSwitching('Azul fellawen خويا اليوم الخدمة هايلة');
    assert.equal(tam.matrixLanguage, 'ARABIC');
    assert.ok((tam.languageCounts.TAMAZIGHT || 0) >= 1);
    const fr = profileCodeSwitching('bonjour livraison rapide pour alger svp');
    assert.equal(fr.matrixLanguage, 'FRENCH');
    assert.equal(fr.isCodeSwitched, false);
  });

  it('should transliterate Arabic Darja to Arabizi cleanly', () => {
    const out1 = arabicToArabizi('ان شاء الله خير خويا');
    assert.ok(out1.toLowerCase().includes('nchallah'));
    assert.ok(!/[\u0600-\u06FF]/.test(out1));
    const out2 = arabicToArabizi('قداش بزاف مليح');
    const low = out2.toLowerCase();
    assert.ok(low.includes('9dach') && low.includes('bezzaf') && low.includes('mli7'));
  });

  it('should extract all 10 Algerian NER classes, parse مليار, and redact PII', () => {
    const txt =
      'السيد كريم منصوري من باب الوادي رقم 0661234567 طلب شقة F3 بسعر 2 مليار ' +
      'بموجب المادة 333 تابعة لموبيليس سيارة 12345-123-16 RIP 00799999001234567891 عدد 2 حبات';
    const res = extractNer(txt);
    const labels = new Set(res.entities.map((e) => e.label));
    for (const req of [
      'PERSON', 'LOCATION', 'PHONE', 'REAL_ESTATE', 'PRICE_DZD',
      'LAW_ARTICLE', 'ORGANIZATION', 'VEHICLE_PLATE', 'POSTAL_ACCOUNT', 'QUANTITY',
    ]) {
      assert.ok(labels.has(req as any), `Missing NER label ${req}`);
    }
    for (const ent of res.entities) {
      assert.equal(txt.slice(ent.start, ent.end), ent.text);
    }

    const noFalseWilaya = extractEntities('Monsieur Karim Mansouri 0661234567');
    assert.ok(!noFalseWilaya.wilayas.some((w) => w.code === 27));

    const redacted = redactPii(txt);
    assert.ok(!redacted.includes('0661234567'));
    assert.ok(!redacted.includes('00799999001234567891'));
    assert.ok(!redacted.includes('12345-123-16'));
    assert.ok(redacted.includes('[PHONE]') && redacted.includes('[POSTAL_ACCOUNT]') && redacted.includes('[VEHICLE_PLATE]'));
  });

  it('should classify 10 emotions and enforce obfuscated profanity/escalation guards', () => {
    assert.equal(EMOTION_CLASSES.length, 10);
    const joy = analyzeEmotion('فرحان بزاف اليوم ماشاء الله روعة 🎉');
    const anger = analyzeEmotion('زعفان بزاف كرهت من هاد الحقرة عيب عليكم 😡');
    const fear = analyzeEmotion('خايف بزاف ربي يسترنا من الخطر 😱');
    assert.equal(joy.emotion, 'JOY');
    assert.equal(joy.sentimentHint, 'POSITIVE');
    assert.equal(anger.emotion, 'ANGER');
    assert.equal(anger.sentimentHint, 'NEGATIVE');
    assert.equal(fear.emotion, 'FEAR');

    const obf = detectProfanity('n*k mok ya k.h.r.a');
    assert.equal(obf.isProfane, true);
    assert.notEqual(obf.censoredText, 'n*k mok ya k.h.r.a');
    const esc = detectEscalation('nchki bikom l la police hada ser9a');
    assert.equal(esc.needsEscalation, true);
  });

  it('should support TF-IDF Classifier CV, v4 Pipeline tasks, Agent/MCP tools, and HTTP endpoints', async () => {
    const texts = [
      'المنتوج هايل بزاف يعطيك الصحة', 'سلعة هايلة التوصيل سريع بزاف',
      'خدمة ممتازة هايل روعة بزاف', 'بزاف مليح ممتاز يعطيك الصحة',
      'خاسر ومكسر خردة بزاف', 'خدمة كارثية خردة عيب عليكم',
      'سلعة خاسرة ومكسر رديء', 'رديء كارثية ما عجبنيش خاسر',
    ];
    const labels = ['POS', 'POS', 'POS', 'POS', 'NEG', 'NEG', 'NEG', 'NEG'];
    const clf = new DarjaClassifier({ useTfidf: true }).fit(texts, labels);
    const ev = clf.evaluate(texts, labels);
    assert.ok(ev.confusionMatrix);
    assert.ok(clf.topFeatures('POS', 5).length > 0);
    const cv = DarjaClassifier.crossValidate(texts, labels, { k: 2, useTfidf: true });
    assert.equal(cv.k, 2);
    assert.ok(cv.meanAccuracy >= 0.75);

    const pipe = new DarjaPipeline().analyze('فرحان بزاف خويا كريم في babl ouad svp livrer');
    assert.ok(pipe.emotion && pipe.codeswitch && pipe.ner);

    const nerTool = executeAgentTool('extract_algerian_ner', { text: 'السيد كريم 0661234567 في باب الوادي', redact_pii: true });
    assert.equal(nerTool.counts.PHONE, 1);
    assert.ok(!nerTool.redacted_text.includes('0661234567'));
    const emTool = executeAgentTool('analyze_emotion', { text: 'فرحان بزاف 🎉' });
    assert.equal(emTool.emotion, 'JOY');
    const csTool = executeAgentTool('profile_code_switching', { text: 'salam khouya svp livrer' });
    assert.equal(csTool.is_code_switched, true);
    const azTool = executeAgentTool('transliterate_darja', { text: 'ان شاء الله خير', direction: 'to_arabizi' });
    assert.ok(String(azTool.output).toLowerCase().includes('nchallah'));

    const mcpResp = handleMcpMessage({ jsonrpc: '2.0', id: 99, method: 'tools/list', params: {} });
    const mcpNames = new Set((mcpResp?.result?.tools || []).map((t: any) => t.name));
    for (const nm of ['extract_algerian_ner', 'analyze_emotion', 'profile_code_switching', 'transliterate_darja']) {
      assert.ok(mcpNames.has(nm));
    }

    const server = startServer({ port: 0, host: '127.0.0.1' });
    try {
      await new Promise<void>((resolve) => (server.listening ? resolve() : server.once('listening', resolve)));
      const addr = server.address() as { port: number };
      const post = async (route: string, body: Record<string, any>): Promise<any> => {
        const res = await fetch(`http://127.0.0.1:${addr.port}${route}`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        });
        assert.equal(res.status, 200);
        return res.json();
      };
      const nerR = await post('/api/ner', { text: 'كريم 0661234567 باب الوادي', redact: true });
      assert.ok(!nerR.redacted_text.includes('0661234567'));
      const emR = await post('/api/emotion', { text: 'فرحان بزاف اليوم 🎉' });
      assert.equal(emR.emotion, 'JOY');
      const csR = await post('/api/codeswitch', { text: 'salam khouya svp livrer' });
      assert.equal(csR.isCodeSwitched, true);
      const phxR = await post('/api/phonetic', { text: 'بزاف', other: 'bezzaf' });
      assert.ok(phxR.similarity >= 0.85);
      const azR = await post('/api/to-arabizi', { text: 'ان شاء الله خير' });
      assert.ok(azR.arabizi.toLowerCase().includes('nchallah'));
    } finally {
      (server as any).closeAllConnections?.();
      await new Promise<void>((resolve) => server.close(() => resolve()));
    }
  });
});

describe('Hardening, NLP Boundary Fixes, CCP/RIP Checksums & Server Guards', () => {
  it('should preserve digits and valid Latin double letters in normalize()', () => {
    assert.equal(normalize('السعر 10000 دج ورقمي 0555111222'), 'السعر 10000 دج ورقمي 0555111222');
    assert.equal(normalize('boooook alllller haaaayel'), 'book aller hayel');
  });

  it('should enforce strict word/clitic boundaries across intent, emotion, quantities, entities & profanity', () => {
    assert.notEqual(identifyIntent('had la robe chaba').intent, 'ORDER');
    assert.notEqual(identifyIntent('نخلصك ببريدي موب').intent, 'PRICE_INQUIRY');
    assert.deepEqual(analyzeEmotion('نحتاج فيتامين مع شوية انتباه').matchedCues, []);
    assert.deepEqual(extractProductAttributes('livrili l wahran b 40 alf').sizes, []);
    assert.deepEqual(extractEntities('2 mlayen w 50 alf').wilayas.map((w) => w.code), []);
    assert.deepEqual(extractEntities('سلعة جميلة بزاف').wilayas.map((w) => w.code), []);
    assert.deepEqual(extractEntities('التوصيل لبلدية جميلة').wilayas.map((w) => w.code), [19]);
    assert.equal(censorProfanity('ياااا حمار'), 'ياااا ***');
    assert.equal(detectProfanity('ياااا حمار').censoredText, 'ياااا ****');
  });

  it('should validate Algérie Poste CCP and RIP mathematical checksums', () => {
    const acct = '12345678';
    const validCcpKey = computeCcpKey(acct);
    const validRipKey = computeRipKey(acct);
    assert.match(validCcpKey, /^\d{2}$/);
    assert.match(validRipKey, /^\d{2}$/);

    const validRip = `00799999${acct.padStart(10, '0')}${validRipKey}`;
    const badRipKey = String((parseInt(validRipKey, 10) + 1) % 97).padStart(2, '0');
    const invalidRip = `00799999${acct.padStart(10, '0')}${badRipKey}`;

    const okRes = parseAlgerianRipCcp(`RIP ${validRip}`);
    assert.equal(okRes.accounts[0].checksumValid, true);
    assert.equal(okRes.accounts[0].expectedKey, validRipKey);

    const badRes = parseAlgerianRipCcp(`RIP ${invalidRip}`);
    assert.equal(badRes.accounts[0].isValidStructure, true);
    assert.equal(badRes.accounts[0].checksumValid, false);

    const ccpRes = parseAlgerianRipCcp(`CCP ${acct} clé ${validCcpKey}`);
    assert.equal(ccpRes.accounts[0].checksumValid, true);

    const nerRes = extractNer(`حسابي ${validRip}`);
    const postal = nerRes.entities.filter((e) => e.label === 'POSTAL_ACCOUNT');
    assert.ok(postal.length > 0 && postal[0].metadata.checksumValid === true);
  });

  it('should enforce server payload limit, complete health endpoints, and stateful session_id chat', async () => {
    const server = startServer({ port: 0, host: '127.0.0.1' });
    try {
      await new Promise<void>((resolve) => (server.listening ? resolve() : server.once('listening', resolve)));
      const addr = server.address() as { port: number };
      const base = `http://127.0.0.1:${addr.port}`;

      const healthRes = await fetch(`${base}/api/health`);
      assert.equal(healthRes.status, 200);
      const health: any = await healthRes.json();
      assert.equal(health.max_body_bytes, 1_048_576);
      assert.ok(health.endpoints.includes('POST /api/ner'));
      assert.ok(health.endpoints.includes('POST /api/emotion'));

      const t1Res = await fetch(`${base}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: 'salam hab nchri 2 hbat noir', session_id: 'js-sess-1' }),
      });
      const t1: any = await t1Res.json();
      assert.equal(t1.source, 'session');

      const t2Res = await fetch(`${base}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: 'l wahran 0661234567', session_id: 'js-sess-1' }),
      });
      const t2: any = await t2Res.json();
      assert.equal(t2.source, 'session');
      assert.ok(t2.extracted_slots.wilayas.some((w: any) => w.code === 31));

      const bigStatus = await new Promise<number>((resolve, reject) => {
        const httpMod = require('http');
        const req = httpMod.request(
          {
            hostname: '127.0.0.1',
            port: addr.port,
            path: '/api/normalize',
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              'Content-Length': String(1_048_576 + 10),
            },
          },
          (res: any) => {
            res.resume();
            resolve(res.statusCode || 0);
          },
        );
        req.on('error', reject);
        req.flushHeaders();
      });
      assert.equal(bigStatus, 413);

      const ordRes = await fetch(`${base}/api/order`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text: 'السيد كريم حاب 2 حبات كحل مقاس XL حي 500 مسكن باب الزوار الجزائر ياليدين 0661234567',
          product_price_dzd: 2500,
          product_name: 'Veste',
        }),
      });
      assert.equal(ordRes.status, 200);
      const ordJson: any = await ordRes.json();
      assert.equal(ordJson.ready_for_dispatch, true);
      assert.equal(ordJson.risk_level, 'LOW');
      assert.equal(ordJson.carrier_payloads.yalidine.to_commune_name, 'Bab Ezzouar');
    } finally {
      (server as any).closeAllConnections?.();
      await new Promise<void>((resolve) => server.close(() => resolve()));
    }
  });

  it('should extract Algerian COD order payloads, carrier JSONs, and fake-phone retour risk', () => {
    const msg = 'السيد كريم حاب 2 حبات كحل مقاس XL حي 500 مسكن باب الزوار الجزائر ياليدين 0661234567';
    const ord = extractOrderPayload(msg, { productPriceDzd: 2500, productName: 'Veste' });
    assert.equal(ord.readyForDispatch, true);
    assert.equal(ord.riskLevel, 'LOW');
    assert.equal(ord.phone, '0661234567');
    assert.equal(ord.wilaya?.code, 16);
    assert.equal(ord.commune?.nameFr, 'Bab Ezzouar');
    assert.ok(ord.streetAddress && ord.streetAddress.includes('500'));
    assert.equal(ord.carrier, 'yalidine');
    assert.equal(ord.totalUnits, 2);
    assert.ok(ord.codTotalDzd !== null && ord.codTotalDzd >= 5000);
    assert.equal(ord.carrierPayloads.zr_express.IDWilaya, 16);
    assert.equal(ord.carrierPayloads.maystro.wilaya, 16);

    const fakeOrd = extractOrderPayload('ابعثلي حبة لوهران 0666666666');
    assert.equal(fakeOrd.readyForDispatch, false);
    assert.equal(fakeOrd.riskLevel, 'HIGH');
    assert.ok(fakeOrd.riskFlags.includes('FAKE_REPEATED_DIGITS_PHONE'));

    const toolRes = executeAgentTool('extract_order_payload', { text: msg, product_price_dzd: 2500 });
    assert.equal(toolRes.ready_for_dispatch, true);
    assert.equal(toolRes.carrier_payloads.yalidine.to_commune_name, 'Bab Ezzouar');
  });

  it('should detect Algerian Darja sarcasm without false positives and keep URL-only emotion NEUTRAL', () => {
    const s1 = detectSarcasm('يعطيكم الصحة خليتونا نستناو شهر 😂');
    assert.equal(s1.isSarcastic, true);
    assert.equal(s1.reason, 'PRAISE_FAILURE_CONTRAST');

    const r1 = analyzeSentiment('يعطيكم الصحة خليتونا نستناو شهر 😂');
    assert.equal(r1.label, 'NEGATIVE');
    assert.equal(r1.sarcastic, true);
    assert.ok(r1.score <= -0.65);

    const r2 = analyzeSentiment('ما شاء الله عليكم السيرفيس زيرو');
    assert.equal(r2.label, 'NEGATIVE');
    assert.equal(r2.sarcastic, true);

    const rMix = analyzeSentiment('هايل بصح غالي');
    assert.equal(rMix.label, 'MIXED');
    assert.ok(!rMix.sarcastic);

    const rPos = analyzeSentiment('يعطيكم الصحة سلعة هايلة بزاف');
    assert.equal(rPos.label, 'POSITIVE');
    assert.ok(!rPos.sarcastic);

    assert.equal(analyzeEmotion('https://t.co/EL7yJKPo5k').emotion, 'NEUTRAL');
  });

  it('should expose enriched datasets, 100 Darja verbs conjugations, and Algerian traditions', () => {
    const verbsData = getDarjaVerbsData();
    assert.ok((verbsData.verbs || []).length >= 100);

    const culture = getCulturalData();
    assert.ok((culture.proverbs || []).length >= 80);
    assert.ok((culture.landmarks || []).length >= 60);
    assert.ok((culture.gastronomy || []).length >= 50);
    assert.ok((culture.traditions || []).length >= 40);
    assert.ok((getSlangData().expressions || []).length >= 120);
    assert.ok((getFrancoDarjaData().words || []).length >= 140);
    assert.ok((getMemesData().memes || []).length >= 50);
    assert.ok((getSocietyData().tamazight_terms || []).length >= 75);

    const vAr = lookupDarjaVerb('راح');
    assert.ok(vAr.length >= 1 && vAr[0].present_ana === 'نروح');
    const vAz = lookupDarjaVerb('rah');
    assert.ok(vAz.some((v: any) => v.verb_ar === 'راح'));
    const vFr = lookupDarjaVerb('aller');
    assert.ok(vFr.some((v: any) => v.verb_ar === 'راح'));

    const cRes = detectCulturalReferences('الشدة التلمسانية والكاراكو العاصمي وعادة التويزة في الجزائر');
    assert.equal(cRes.hasCulturalReference, true);
    assert.ok((cRes.traditions || []).length >= 2);
    assert.ok((cRes.traditions || []).some((m) => m.canonicalName.includes('الشدة التلمسانية')));
  });

  it('should lookup 85+ Algerian administrative procedures and integrated MIT GeoAlgeria services', () => {
    const pdata = getProceduresData();
    assert.ok((pdata.procedures || []).length >= 80);
    assert.equal(Object.keys(listProcedureCategories()).length, 11);

    const pPass = getRequiredDocuments('باسبور قاصر');
    assert.equal(pPass.found, true);
    assert.equal(pPass.id, 'proc_passport_minor');
    assert.ok(pPass.documents_required.length >= 5);

    const pCg = lookupProcedure('carte grise سيارة مستعملة', { topK: 2 });
    assert.ok(pCg.length >= 1 && pCg[0].id === 'proc_carte_grise_used');

    const pMinha = getRequiredDocuments('منحة البطالة');
    assert.equal(pMinha.found, true);
    assert.equal(pMinha.online_portal, 'https://minha.anem.dz');

    const sdata = getServicesData();
    assert.ok((sdata.delivery_stopdesks || []).length >= 600);
    assert.ok((sdata.anem_agencies || []).length >= 300);
    assert.ok((sdata.higher_education || []).length >= 150);
    assert.ok((sdata.airports || []).length >= 30);
    assert.ok((sdata.banks || []).length >= 20);

    const desks16 = findDeliveryStopdesks({ wilayaCode: 16, limit: 10 });
    assert.ok(desks16.length >= 1 && desks16.every((d) => d.wilaya_code === 16));

    const ussd = findAlgerianServices('emergency_and_ussd', { query: '*600#' });
    assert.ok(ussd.length >= 1 && ussd[0].provider === 'Mobilis');

    const oss = findAlgerianServices('open_source_projects', { query: 'geoalgeria' });
    assert.ok(oss.length >= 1 && oss[0].license === 'MIT');

    const tProc = executeAgentTool('lookup_algerian_procedure', { query: 'بطاقة المقاول الذاتي', top_k: 1 });
    assert.equal(tProc.found, true);
    assert.equal(tProc.id, 'proc_auto_entrepreneur');

    const tSrv = executeAgentTool('find_algerian_services', { kind: 'airports', wilaya_code: 16 });
    assert.ok(tSrv.count >= 1);
  });

  it('should query Algerian law, encyclopedia, regional dialects, 8-pronoun conjugator, wilaya graph & Super-RAG', () => {
    assert.ok((getLawData().entries || []).length >= 40);
    const lEcom = lookupAlgerianLaw('قانون التجارة الالكترونية 18-05', { topK: 2 });
    assert.ok(lEcom.length >= 1 && lEcom[0].id === 'law_ecom_18_05');
    const lPriv = lookupAlgerianLaw('حماية المعطيات 18-07', { topK: 2 });
    assert.ok(lPriv.length >= 1 && lPriv[0].id === 'law_digital_18_07');

    const edata = getEncyclopediaData();
    assert.ok((edata.history_timeline || []).length >= 20);
    assert.ok((edata.regional_equivalents || []).length >= 35);
    assert.ok((edata.medical_darja || []).length >= 25);
    const reg = translateRegionalDarja('ياسر');
    assert.ok(reg.length >= 1 && String(reg[0].center || '').includes('بزاف'));
    const med = searchAlgerianEncyclopedia('الشقيقة', { section: 'medical_darja' });
    assert.ok(med.length >= 1 && String(med[0].medical_fr || '').includes('Migraine'));

    const c1 = conjugateDarjaVerb('راح');
    assert.equal(c1.source, 'curated_dictionary');
    assert.equal(c1.present['أنا'], 'نروح');
    assert.equal(c1.negation_present['حنا'], 'ما نروحوش');
    assert.equal(Object.keys(c1.present).length, 8);
    const c2 = conjugateDarjaVerb('بارطاجا');
    assert.equal(c2.source, 'morphological_rules');
    assert.equal(Object.keys(c2.present).length, 8);

    const w16 = getWilayaProfile(16);
    assert.equal(w16.found, true);
    assert.ok(w16.counts.communes >= 50 && w16.counts.delivery_stopdesks >= 1);

    const uq = unifiedAlgerianQuery('وش نحتاج باش نخرج باسبور قاصر في وهران؟', 4);
    assert.equal(uq.wilaya_profile?.code, 31);
    assert.equal(uq.ranking_algorithm, 'weighted_rrf');
    assert.ok(uq.sources.length >= 1 && uq.top_answer);
    assert.equal(executeAgentTool('conjugate_darja_verb', { verb: 'راح' }).present['أنا'], 'نروح');
    assert.equal(executeAgentTool('get_wilaya_profile', { wilaya: '31' }).code, 31);
  });

  it('should cover 69/69 wilayas landmarks, balanced Tamazight/Tifinagh, and Algerian figures in RRF Super-RAG', () => {
    const lms = getCulturalData().landmarks || [];
    const covered = new Set(lms.map((l: any) => l.wilaya_code).filter((c: any) => c !== null && c !== undefined));
    assert.equal(covered.size, 69);
    assert.ok(covered.has(59) && covered.has(69));

    const tzTerms = getSocietyData().tamazight_terms || [];
    assert.ok(tzTerms.length >= 110);
    assert.ok(tzTerms.some((t: any) => String(t.variant || '').includes('Chaoui')));
    assert.ok(tzTerms.some((t: any) => String(t.variant || '').includes('Mozabite')));
    assert.ok(tzTerms.some((t: any) => String(t.variant || '').includes('Tuareg')));
    assert.ok(tzTerms.some((t: any) => Boolean(t.tifinagh)));

    const figHits = searchAlgerianEncyclopedia('بلقاسم حبة', { section: 'algerian_figures' });
    assert.ok(figHits.length >= 1 && String(figHits[0].name_ar || '').includes('بلقاسم حبة'));
    const uqFig = unifiedAlgerianQuery('بلقاسم حبة', 3);
    assert.equal(uqFig.ranking_algorithm, 'weighted_rrf');
    assert.ok(uqFig.sources.length >= 1);
  });

  it('should provide v3 expanded datasets and 100% Python-TS parity for 27 MCP/OpenAI tools & Knowledge Lake', () => {
    assert.ok((getProceduresData().procedures || []).length >= 115);
    assert.ok((getLawData().entries || []).length >= 65);
    assert.ok((getDarjaVerbsData().verbs || []).length >= 180);
    const enc = getEncyclopediaData();
    assert.ok((enc.history_timeline || []).length >= 35);
    assert.ok((enc.geography_economy || []).length >= 25);
    assert.ok((enc.regional_equivalents || []).length >= 70);
    assert.ok((enc.medical_darja || []).length >= 60);
    assert.ok((enc.algerian_figures || []).length >= 45);
    const soc = getSocietyData();
    assert.ok((soc.tamazight_terms || []).length >= 135);
    assert.ok((soc.institutions || []).length >= 65);
    assert.ok((soc.football_clubs || []).length >= 45);

    const tools = getOpenAiToolDefinitions();
    assert.equal(tools.length, 27);
    const toolNames = tools.map((t: any) => t.function.name);
    assert.ok(toolNames.includes('search_algerian_knowledge_lake'));
    assert.ok(toolNames.includes('get_algerian_lake_stats'));

    const lakeStats = getLakeStats();
    assert.equal(lakeStats.available, true);
    assert.equal(lakeStats.wilayas_covered, 69);
    const cat = getLakeCatalog();
    assert.ok(cat && typeof cat === 'object');

    const hits = searchKnowledgeLake('قانون الاستثمار 22-18', { topK: 4 });
    assert.ok(hits.length >= 1);
    assert.equal(hits[0].domain, 'law_legislation');

    const tStats = executeAgentTool('get_algerian_lake_stats', {});
    assert.equal(tStats.available, true);
    const tSearch = executeAgentTool('search_algerian_knowledge_lake', { query: 'فريضة الميراث', top_k: 3 });
    assert.ok(tSearch.count >= 1);
  });

  it('should support v4 wilaya-by-number, fractional Darja currency, BaridiMob scam guard, and v4 core datasets', () => {
    // 1. Wilaya-by-number in natural Arabic & French sentences
    assert.equal(resolveWilaya('ما هي الولاية رقم 69 في الجزائر؟')?.code, 69);
    assert.ok(extractEntities('توصيل إلى ولاية رقم 59').wilayas.some((w) => w.code === 59));
    assert.ok(extractEntities('livraison wilaya n° 68').wilayas.some((w) => w.code === 68));

    // 2. Fractional Algerian Darja currency expressions
    assert.equal(convertAlgerianCurrency('3 ملاين ونص').dzd, 35000);
    assert.equal(convertAlgerianCurrency('مليون ونص').dzd, 15000);
    assert.equal(convertAlgerianCurrency('زوج ملاين ونص').dzd, 25000);
    assert.equal(convertAlgerianCurrency('مليون وربع').dzd, 12500);
    assert.equal(convertAlgerianCurrency('نص مليون').dzd, 5000);
    assert.equal(convertAlgerianCurrency('2 ملاير ونص').dzd, 25000000);
    assert.equal(convertAlgerianCurrency('نص مليار').dzd, 5000000);
    assert.equal(convertAlgerianCurrency('3 mlayen w noss').dzd, 35000);

    // 3. BaridiMob / Edahabia phishing scam guard
    const scamOrd = extractOrderPayload('ابعثلي الكود اللي جاك في SMS تاع بريدي موب 0550112233 وهران');
    assert.ok(scamOrd.riskFlags.includes('SCAM_PHISHING_SIGNAL'));
    assert.equal(scamOrd.riskLevel, 'HIGH');
    assert.equal(scamOrd.readyForDispatch, false);

    // 4. Emotion factual neutral & Arabizi shadow
    assert.equal(analyzeEmotion('وصل الطرد اليوم على الساعة الثالثة مساءً').emotion, 'NEUTRAL');
    assert.equal(analyzeEmotion('far7an bezzaf lyoum 🎉').emotion, 'JOY');

    // 5. Core v4 expanded counts & 5-variety Tamazight
    assert.ok((getProceduresData().procedures || []).length >= 130);
    assert.ok((getLawData().entries || []).length >= 75);
    const tz = getSocietyData().tamazight_terms || [];
    assert.ok(tz.length >= 150);
    assert.ok(tz.some((t: any) => String(t.variant || '').includes('Chenoui')));
  });
});
