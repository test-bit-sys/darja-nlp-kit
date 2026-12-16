import { normalize } from './normalizer';
import { arabiziToArabic, arabicToArabizi } from './arabizi';
import { analyzeSentiment } from './sentiment';
import { analyzeEmotion } from './emotion';
import { profileCodeSwitching } from './codeswitch';
import { extractEntities, getWilayaByCode } from './entities';
import { extractNer, redactPii } from './ner';
import { extractOrderPayload } from './orders';
import {
  findAlgerianServices,
  findDeliveryStopdesks,
  getRequiredDocuments,
  lookupProcedure,
  ServiceKind,
} from './procedures';
import {
  conjugateDarjaVerb,
  getWilayaProfile,
  lookupAlgerianLaw,
  unifiedAlgerianQuery,
} from './knowledge_graph';
import { getLakeStats, searchKnowledgeLake } from './lake';
import { detectDialect } from './dialect';
import { identifyIntent } from './intent';
import { detectEscalation } from './escalation';
import { detectCulturalReferences } from './cultural';
import { respondToDarja, DialoguePersona } from './dialogue';
import { detectProfanity, censorProfanity } from './profanity';
import { DarjaChat, ChatSlots } from './chat';
import { searchAlgerianKnowledge } from './rag';
import {
  analyzeAlgerianSociety,
  getAlgerianHolidays,
  parseAlgerianRipCcp,
  SocietyAnalysisResult,
} from './society';
import {
  convertAlgerianCurrency,
  estimateAlgerianShipping,
  lookupAlgerianAdminGuide,
  resolveAlgerianCommune,
} from './tools_dz';
import { CulturalAnalysisResult, DialectRegion, EscalationResult, IntentType, SentimentLabel } from './types';
import * as path from 'path';
import * as fs from 'fs';

export interface DialogueExample {
  id: string;
  region: DialectRegion;
  intent: string;
  customerMessage: string;
  merchantResponse: string;
}

export interface AgentContext {
  storeName: string;
  rawMessage: string;
  arabicTransliterated: string;
  normalized: string;
  intent: {
    intent: IntentType;
    confidence: number;
    matchedKeywords: string[];
    guideline: string;
  };
  escalation: EscalationResult;
  dialect: {
    region: DialectRegion;
    confidence: number;
    detectedMarkers: string[];
    guideline: string;
  };
  sentiment: {
    label: SentimentLabel;
    score: number;
    tone: string;
    toneInstruction: string;
  };
  groundedFacts: {
    wilayas: string[];
    payments: string[];
    pricesDzd: string[];
    deliveryCompanies: string[];
    deliveryMode: string | null;
    phones: string[];
    quantities: string[];
    productAttributes: { colors: string[]; sizes: string[] };
    shippingEstimates?: Array<Record<string, any>>;
    currencyConversions?: Array<Record<string, any>>;
  };
  ragKnowledge?: Array<Record<string, any>>;
  fewShotExamples?: DialogueExample[];
  cultural?: CulturalAnalysisResult;
  society?: SocietyAnalysisResult;
  emotion?: {
    emotion: string;
    confidence: number;
    secondaryEmotion: string | null;
    matchedCues: string[];
  };
  codeswitch?: {
    matrixLanguage: string;
    isCodeSwitched: boolean;
    codeSwitchIndex: number;
    languageRatios: Record<string, number>;
  };
}

let _dialoguesCache: any[] | null = null;

function loadDialogues(): any[] {
  if (_dialoguesCache) {
    return _dialoguesCache;
  }
  try {
    const dataPath = path.join(__dirname, '..', 'data', 'dialogues.json');
    if (fs.existsSync(dataPath)) {
      const raw = fs.readFileSync(dataPath, 'utf-8');
      _dialoguesCache = JSON.parse(raw);
      return _dialoguesCache || [];
    }
  } catch {
    // fallback
  }
  _dialoguesCache = [];
  return _dialoguesCache;
}

export function getFewShotDialogues(
  region: DialectRegion = 'GENERAL_DARJA',
  intent?: string,
  limit = 2
): DialogueExample[] {
  const allDialogues = loadDialogues();
  if (!allDialogues || allDialogues.length === 0) {
    return [];
  }

  const regionUpper = (region || 'GENERAL_DARJA').toUpperCase();
  let regional = allDialogues.filter((d: any) => (d.region || '').toUpperCase() === regionUpper);
  if (regional.length === 0) {
    regional = allDialogues.filter((d: any) => (d.region || '').toUpperCase() === 'GENERAL_DARJA');
  }

  const selected: any[] = [];
  if (intent && intent.toUpperCase() !== 'UNKNOWN') {
    const intentUpper = intent.toUpperCase();
    const matchingIntent = regional.filter((d: any) => (d.intent || '').toUpperCase() === intentUpper);
    selected.push(...matchingIntent.slice(0, limit));
  }

  for (const d of regional) {
    if (selected.length >= limit) break;
    if (!selected.includes(d)) {
      selected.push(d);
    }
  }

  if (selected.length < limit) {
    for (const d of allDialogues) {
      if (selected.length >= limit) break;
      if (!selected.includes(d)) {
        selected.push(d);
      }
    }
  }

  return selected.slice(0, limit).map((d: any) => ({
    id: d.id,
    region: d.region,
    intent: d.intent,
    customerMessage: d.customer_message || d.customerMessage,
    merchantResponse: d.merchant_response || d.merchantResponse,
  }));
}

const INTENT_GUIDELINES: Record<IntentType, string> = {
  ORDER: '🛒 نية الزبون: طلب شراء/حجز. اطلب منه تأكيد الاسم، الولاية/البلدية، ورقم الهاتف لتسجيل طلبيته فورا.',
  PRICE_INQUIRY: '💰 نية الزبون: استفسار عن السعر. أعطه السعر بالدينار الجزائري مع توضيح مصاريف التوصيل.',
  AVAILABILITY_INQUIRY: '📦 نية الزبون: توفر السلعة. أكد التوفر وحفزه على الطلب فورا.',
  DELIVERY_INQUIRY: '🚚 نية الزبون: التوصيل والشحن. وضح سعر ومدة التوصيل لولايته (خدمة سريعة للدار أو المكتب).',
  COMPLAINT: '⚠️ نية الزبون: شكوى أو استرجاع. استوعب غضب الزبون بلطف واعتذر وقم بحل الإشكال باحترافية.',
  GREETING: '👋 نية الزبون: تحية وتواصل. رد بترحيب جزائري عفوي ومستعد للخدمة.',
  UNKNOWN: 'استفسار عام. قدم المساعدة بطريقة واضحة ومباشرة.',
};

const DIALECT_GUIDELINES: Record<DialectRegion, string> = {
  WEST: 'لهجة الغرب الجزائري (وهران وتلمسان): استعمل كلمات خفيفة مثل (درك، غايا، مرحبا بيك خويا، ما تقلقش روحك).',
  EAST: 'لهجة الشرق الجزائري (قسنطينة وسطيف وعنابة): استعمل كلمات دافئة مثل (عيشك، ضرك، وشبيك، على عيني، ما كاش مشكل).',
  CENTER: 'لهجة الوسط والعاصمة (الجزائر والبليدة): استعمل أسلوب العاصمة السلس (واش خويا، مرحبا بيك، رانا هنا، كاش ما تسحق).',
  SOUTH: 'لهجة الجنوب الجزائري الكريمة: استعمل كلمات الترحيب والأصالة (مرحبا بيك، ربي يحفظك، على راسنا وعينينا).',
  GENERAL_DARJA: 'دارجة جزائرية عامة ومفهومة ومحترمة تجمع بين العفوية واللباقة المهنية.',
};

export function buildAgentContext(message: string, storeName = 'Bazar El Djazair'): AgentContext {
  const rawMessage = message || '';
  const arabicTrans = arabiziToArabic(rawMessage);
  const normalized = normalize(rawMessage);

  const intent = identifyIntent(rawMessage);
  const escalation = detectEscalation(rawMessage);
  const dialect = detectDialect(rawMessage);
  const sentiment = analyzeSentiment(rawMessage);
  const entities = extractEntities(rawMessage);
  const cultural = detectCulturalReferences(rawMessage);
  const society = analyzeAlgerianSociety(rawMessage, true);

  let tone = 'PROFESSIONAL_HELPFUL';
  let toneInstruction = '🤝 الزبون يستفسر. أجب بوضوح وسرعة ومهنية جزائرية عفوية.';

  if (escalation.needsEscalation) {
    tone = 'CRITICAL_ESCALATION';
    toneInstruction = `🚨 تصعيد فوري: ${escalation.guideline}`;
  } else if (sentiment.label === 'NEGATIVE') {
    tone = 'APOLOGETIC_AND_REASSURING';
    toneInstruction = '⚠️ الزبون غاضب أو يشتكي! ابدأ بتطييب الخاطر والاعتذار (\'حقك علينا خويا، ما تقلقش، المشكل نحلوه درك\'). تجنب الجفاف والردود الآلية.';
  } else if (sentiment.label === 'POSITIVE') {
    tone = 'WARM_AND_CELEBRATING';
    toneInstruction = '😊 الزبون مسرور وراضٍ. رد بابتماس وترحاب حار (\'ربي يحفظك، شهادة نعتزوا بيها، سلعة لوز لزبائننا\').';
  }

  const wilayasSummary = entities.wilayas.map((w) => {
    const communeInfo = w.commune ? ` - بلدية ${w.commune}` : '';
    return `${w.nameAr} (${w.codeStr})${communeInfo}`;
  });
  const paymentsSummary = entities.payments.map((p) => p.label);
  const pricesSummary = entities.prices
    .filter((p) => p.amount !== null)
    .map((p) => `${p.amount?.toLocaleString()} دج (${p.raw})`);
  const deliveriesSummary = (entities.deliveries || []).map((d) => d.label);
  const deliveryModeSummary = entities.deliveryMode?.label || null;
  const phonesSummary = (entities.phones || []).map((ph) => {
    const op = ph.operatorLabel ? ` (${ph.operatorLabel})` : '';
    return `${ph.normalized}${op}`;
  });
  const quantitiesSummary = (entities.quantities || []).map((q) => `${q.value} ${q.unit} (${q.raw})`);
  const productAttributesSummary = {
    colors: entities.attributes?.colors || [],
    sizes: entities.attributes?.sizes || [],
  };

  const ragHits = searchAlgerianKnowledge(rawMessage, 2, undefined, 1.1);
  const ragKnowledge = ragHits.map((h) => ({
    id: h.docId,
    title: h.title,
    category: h.category,
    score: h.score,
    contentDarja: h.metadata.contentDarja || h.content,
    steps: h.metadata.steps || [],
  }));

  const shippingEstimates: Array<Record<string, any>> = [];
  if (
    entities.wilayas.length > 0 &&
    (['DELIVERY_INQUIRY', 'PRICE_INQUIRY', 'ORDER'].includes(intent.intent) ||
      (entities.deliveries || []).length > 0 ||
      Boolean(entities.deliveryMode))
  ) {
    const modeArg = entities.deliveryMode?.mode === 'STOP_DESK' ? 'stop_desk' : 'home';
    const carrierArg = entities.deliveries?.[0]?.company?.toLowerCase() || 'yalidine';
    const est = estimateAlgerianShipping({ toWilaya: entities.wilayas[0].code, mode: modeArg, carrier: carrierArg });
    if (!est.error) shippingEstimates.push(est);
  }

  const currencyConversions = entities.prices
    .filter((p) => p.amount !== null)
    .map((p) => convertAlgerianCurrency(p.raw))
    .filter((c) => !c.error);
  const emotionRes = analyzeEmotion(rawMessage);
  const codeswitchRes = profileCodeSwitching(rawMessage);

  return {
    storeName,
    rawMessage,
    arabicTransliterated: arabicTrans,
    normalized,
    emotion: {
      emotion: emotionRes.emotion,
      confidence: emotionRes.confidence,
      secondaryEmotion: emotionRes.secondaryEmotion,
      matchedCues: emotionRes.matchedCues,
    },
    codeswitch: {
      matrixLanguage: codeswitchRes.matrixLanguage,
      isCodeSwitched: codeswitchRes.isCodeSwitched,
      codeSwitchIndex: codeswitchRes.codeSwitchIndex,
      languageRatios: codeswitchRes.languageRatios,
    },
    intent: {
      intent: intent.intent,
      confidence: intent.confidence,
      matchedKeywords: intent.matchedKeywords,
      guideline: INTENT_GUIDELINES[intent.intent] || INTENT_GUIDELINES.UNKNOWN,
    },
    escalation,
    dialect: {
      region: dialect.region,
      confidence: dialect.confidence,
      detectedMarkers: dialect.detectedMarkers,
      guideline: DIALECT_GUIDELINES[dialect.region] || DIALECT_GUIDELINES.GENERAL_DARJA,
    },
    sentiment: {
      label: sentiment.label,
      score: sentiment.score,
      tone,
      toneInstruction,
    },
    groundedFacts: {
      wilayas: wilayasSummary,
      payments: paymentsSummary,
      pricesDzd: pricesSummary,
      deliveryCompanies: deliveriesSummary,
      deliveryMode: deliveryModeSummary,
      phones: phonesSummary,
      quantities: quantitiesSummary,
      productAttributes: productAttributesSummary,
      shippingEstimates,
      currencyConversions,
    },
    ragKnowledge,
    fewShotExamples: getFewShotDialogues(dialect.region, intent.intent, 2),
    cultural,
    society,
  };
}

export function formatAgentSystemPrompt(context: AgentContext): string {
  const store = context.storeName || 'المتجر';
  const intent = context.intent;
  const escalation = context.escalation;
  const dialect = context.dialect;
  const sentiment = context.sentiment;
  const facts = context.groundedFacts;

  const escalationNotice = escalation.needsEscalation
    ? `\n🚨 [تنبيه تصعيد عاجل - Escalation Triggered]:\n- السبب: ${escalation.reason} (درجة الإلحاح: ${escalation.urgency})\n- الإجراء: ${escalation.guideline}\n`
    : '';

  const quantitiesStr = facts.quantities.length > 0 ? facts.quantities.join(', ') : 'غير محددة';
  const colorsStr = facts.productAttributes.colors.length > 0 ? facts.productAttributes.colors.join(', ') : 'غير محدد';
  const sizesStr = facts.productAttributes.sizes.length > 0 ? facts.productAttributes.sizes.join(', ') : 'غير محدد';

  const fewShots = context.fewShotExamples || [];
  let fewShotsSection = '';
  if (fewShots.length > 0) {
    fewShotsSection = '\n[أمثلة واقعية لنبرة الرد بالدارجة الجزائرية المستهدفة]:\n';
    fewShots.forEach((ex, idx) => {
      fewShotsSection += `${idx + 1}. رسالة الزبون: "${ex.customerMessage}"\n   رد التاجر الطبيعي: "${ex.merchantResponse}"\n`;
    });
  }

  let culturalSection = '';
  if (context.cultural?.hasCulturalReference) {
    culturalSection = `\n[إشارات ثقافية وشعبية مرصودة في رسالة الزبون]:\n- الدلالات الشعبية: ${context.cultural.culturalSummary}\n👉 إرشاد الرد: أظهر فهماً ذكياً وتفاعلاً طيباً مع المثل الشعبي أو الأكلة أو المعلم المذكور بروح جزائرية أصيلة.\n`;
  }

  let societySection = '';
  if (context.society?.hasSocietySignals) {
    const scamNote = context.society.scamWarning
      ? '\n🚨 تحذير أمني: لا تطلب ولا تقبل مشاركة رمز OTP أو الرقم السري لبطاقة الذهبية/بريدي موب!'
      : '';
    societySection = `\n[إشارات المجتمع الجزائري والبريد والأمازيغية]:\n- الملخص: ${context.society.summary}${scamNote}\n`;
  }

  const shippingEsts = facts.shippingEstimates || [];
  const currencyConvs = facts.currencyConversions || [];
  let commerceSection = '';
  if (shippingEsts.length > 0 || currencyConvs.length > 0) {
    const lines: string[] = [];
    for (const s of shippingEsts) lines.push(`- تقدير الشحن المرجعي: ${s.summary_ar || ''}`);
    for (const c of currencyConvs) lines.push(`- تحويل العملة الدقيق: ${c.summary_ar || ''}`);
    commerceSection = `\n[حسابات التجارة والعملة الدقيقة (ممنوع تغيير الأرقام)]:\n${lines.join('\n')}\n`;
  }

  const ragItems = context.ragKnowledge || [];
  let ragSection = '';
  if (ragItems.length > 0) {
    const ragLines = ragItems.slice(0, 2).map((r) => `- ${r.title || ''}: ${r.contentDarja || ''}`);
    ragSection = `\n[معارف جزائرية مسترجعة عبر RAG (اعتمد عليها في الإجابة)]:\n${ragLines.join('\n')}\n`;
  }

  return `أنت مساعد خدمة عملاء ذكي وبشري جداً لمتجر إلكتروني جزائري '${store}'.
مهمتك الرد على الزبون الجزائري بدارجة واقعية ومتقنة 100%، كأنك تاجر جزائري محترف ولطيف.${escalationNotice}
[السياق المستخرج من رسالة الزبون]:
- الرسالة: "${context.rawMessage}"
- الترجمة التفسيرية (إذا كانت عربيزي): "${context.arabicTransliterated}"
- النية الأساسية (Intent): ${intent.intent} (${intent.guideline})
- المنطقة الجغرافية للهجة: ${dialect.region} (${dialect.guideline})
- حالة الزبون النفسية: ${sentiment.label} (الدرجة: ${sentiment.score})
- إرشادات النبرة: ${sentiment.toneInstruction}
- الولايات والبلديات: ${facts.wilayas.length > 0 ? facts.wilayas.join(', ') : 'غير محددة'}
- الكمية المطلوبة: ${quantitiesStr}
- مواصفات المنتج (ألوان/مقاسات): ألوان: ${colorsStr} | مقاسات: ${sizesStr}
- المبالغ المذكورة بالدينار: ${facts.pricesDzd.length > 0 ? facts.pricesDzd.join(', ') : 'غير محددة'}
- وسائل الدفع المرصودة: ${facts.payments.length > 0 ? facts.payments.join(', ') : 'غير محددة'}
- شركات التوصيل: ${facts.deliveryCompanies.length > 0 ? facts.deliveryCompanies.join(', ') : 'غير محددة'}
- نمط التوصيل: ${facts.deliveryMode || 'غير محدد'}
- أرقام الهاتف: ${facts.phones.length > 0 ? facts.phones.join(', ') : 'غير متوفرة'}
${commerceSection}${ragSection}${culturalSection}${societySection}
${fewShotsSection}
[قواعد صارمة للرد]:
1. تحدث بدارجة جزائرية عفوية ومحترمة (لا تستخدم فصحى معربة أو لهجات مشرقية إطلاقاً).
2. طابق نبرة ولهجة الزبون (${dialect.region}) لتبني الثقة والقرب.
3. التزم بالحقائق المستخرجة أعلاه (خاصة الأسعار بالدينار والولايات) دون أي هلوسة.
4. اجعل الرد مختصراً وبشرياً (1 إلى 3 أسطر).
`;
}

export function getOpenAiToolDefinitions(): Array<Record<string, unknown>> {
  return [
    {
      type: 'function',
      function: {
        name: 'parse_algerian_message',
        description: 'Parse and extract Algerian entities (Wilayas, colloquial prices in DZD, payments, carriers, phones with telecom operator, quantities, product attributes) and dialect from customer text.',
        parameters: {
          type: 'object',
          properties: {
            text: {
              type: 'string',
              description: "The customer's message in Arabic, Arabizi, or French code-switching.",
            },
          },
          required: ['text'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'get_wilaya_details',
        description: 'Get official Algerian Wilaya information (Arabic/French name, postal code 01-69, region).',
        parameters: {
          type: 'object',
          properties: {
            code: {
              type: 'integer',
              description: 'The wilaya numeric code (1 to 69).',
            },
          },
          required: ['code'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'check_human_escalation',
        description: 'Detect if customer is furious, making legal threats, or explicitly asking for a human agent.',
        parameters: {
          type: 'object',
          properties: {
            text: {
              type: 'string',
              description: "The customer's message text.",
            },
          },
          required: ['text'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'detect_cultural_references',
        description: 'Detect Algerian cultural references, proverbs, viral memes, landmarks, gastronomy, and slang in customer text.',
        parameters: {
          type: 'object',
          properties: {
            text: {
              type: 'string',
              description: "The customer's message text in Arabic or Arabizi.",
            },
          },
          required: ['text'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'respond_to_darja',
        description: "Generate an authentic Algerian colloquial response (supporting 'wach ya khoy' -> 'we cv', greetings, and order inquiries).",
        parameters: {
          type: 'object',
          properties: {
            text: {
              type: 'string',
              description: 'The customer message to reply to.',
            },
            persona: {
              type: 'string',
              enum: ['casual', 'merchant', 'assistant'],
              description: 'Persona tone of the reply.',
            },
          },
          required: ['text'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'moderate_darja_text',
        description: 'Check text for Algerian profanity, vulgar expressions, slurs, and toxic language in Arabic script and Arabizi.',
        parameters: {
          type: 'object',
          properties: {
            text: {
              type: 'string',
              description: 'The message to check and sanitize.',
            },
          },
          required: ['text'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'search_algerian_knowledge',
        description: 'Search Algerian Hybrid RAG knowledge base (administration, BaridiMob/CCP, commerce, telecom, emergency numbers) in Arabic, Arabizi, or French.',
        parameters: {
          type: 'object',
          properties: {
            query: { type: 'string', description: 'User question in Darja, Arabic, Arabizi, or French.' },
            category: { type: 'string', description: 'Optional filter: administration, finance_payments, commerce_logistics, telecom_digital.' },
            top_k: { type: 'integer', description: 'Number of passages to return (default 3).' },
          },
          required: ['query'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'lookup_algerian_admin_guide',
        description: 'Look up step-by-step Algerian administrative and civic document guides (CNIB, biometric passport, Auto-Entrepreneur, CNRC, CNAS/CASNOS, ANEM, Casier B3).',
        parameters: {
          type: 'object',
          properties: {
            query: { type: 'string', description: 'Document or administrative topic query.' },
            top_k: { type: 'integer', description: 'Maximum number of guides to return.' },
          },
          required: ['query'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'estimate_algerian_shipping',
        description: 'Estimate indicative Algerian e-commerce shipping cost (DZD/centimes) and delivery hours across all 69 wilayas (home or stop_desk).',
        parameters: {
          type: 'object',
          properties: {
            to_wilaya: { type: 'string', description: 'Destination wilaya code (1-69) or Arabic/French name.' },
            from_wilaya: { type: 'string', description: 'Origin wilaya code or name (default: 16 Alger).' },
            mode: { type: 'string', enum: ['home', 'stop_desk'], description: 'Delivery mode.' },
            carrier: { type: 'string', description: 'Carrier name (yalidine, zr_express, maystro, guepex, ems).' },
            weight_kg: { type: 'number', description: 'Parcel weight in kg (default 1.0).' },
          },
          required: ['to_wilaya'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'convert_algerian_currency',
        description: 'Convert accurately between Algerian Dinars (DZD), Centimes, Millions, and Doro (1 doro = 5 DZD).',
        parameters: {
          type: 'object',
          properties: {
            amount_or_text: { type: 'string', description: "Darja price expression (e.g. '500 دورو', '2 مليون') or numeric DZD amount." },
          },
          required: ['amount_or_text'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'analyze_algerian_society',
        description: 'Detect Algerian Tamazight terms, public institutions (CNAS, CASNOS, ANEM, CNRC, Sonelgaz, DGSN), universities, football clubs, and Algérie Poste RIP/CCP accounts with phishing warnings.',
        parameters: {
          type: 'object',
          properties: {
            text: { type: 'string', description: 'Algerian Arabic, Arabizi, French, or Tamazight message.' },
            mask_postal: { type: 'boolean', description: 'Mask sensitive RIP/CCP digits (default false).' },
          },
          required: ['text'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'parse_algerian_rip_ccp',
        description: 'Extract and structurally validate 20-digit Algérie Poste RIP (00799999...) or CCP account + clé numbers, and detect BaridiMob/Edahabia OTP phishing risk.',
        parameters: {
          type: 'object',
          properties: {
            text: { type: 'string', description: 'Message containing a RIP, CCP number, or BaridiMob instructions.' },
            mask: { type: 'boolean', description: 'Whether to mask sensitive account digits (default false).' },
          },
          required: ['text'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'get_algerian_holidays',
        description: 'Look up official Algerian fixed and religious public holidays, optionally checking a specific month and day.',
        parameters: {
          type: 'object',
          properties: {
            month: { type: 'integer', description: 'Optional Gregorian month (1-12).' },
            day: { type: 'integer', description: 'Optional day of month (1-31).' },
          },
          required: [],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'resolve_algerian_commune',
        description: 'Resolve any of the 1,541 Algerian communes or official Algerie Poste 5-digit postal codes into its commune name (AR/FR), daira, wilaya code, and postal code.',
        parameters: {
          type: 'object',
          properties: {
            query: { type: 'string', description: "Commune name in Arabic/French/Darja or 5-digit Algerian postal code (e.g., 'باب الوادي', 'Bab El Oued', '16008')." },
          },
          required: ['query'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'extract_algerian_ner',
        description: 'Extract structured 10-class Algerian named entities (PERSON, LOCATION, ORGANIZATION, VEHICLE_PLATE, REAL_ESTATE, LAW_ARTICLE, POSTAL_ACCOUNT, PHONE, PRICE_DZD, QUANTITY) with character offsets and optional PII redaction.',
        parameters: {
          type: 'object',
          properties: {
            text: { type: 'string', description: 'Algerian Arabic, Arabizi, or French text.' },
            redact_pii: { type: 'boolean', description: 'Return a PII-redacted version of the text (default false).' },
          },
          required: ['text'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'analyze_emotion',
        description: 'Classify Algerian Darja emotion across 10 Plutchik/Twifil categories (NEUTRAL, JOY, SADNESS, ANGER, OPTIMISM, LOVE, DISGUST, SURPRISE, FEAR, TRUST) plus confidence and cues.',
        parameters: {
          type: 'object',
          properties: {
            text: { type: 'string', description: 'Algerian Darja, Arabic, or Arabizi text.' },
          },
          required: ['text'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'profile_code_switching',
        description: 'Analyze token-level code-switching across Arabic Darja, Arabizi, French, English, and Tamazight, returning matrix language and Code-Switching Index (CSI).',
        parameters: {
          type: 'object',
          properties: {
            text: { type: 'string', description: 'Multilingual or code-switched Algerian message.' },
          },
          required: ['text'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'transliterate_darja',
        description: "Bidirectional Darja transliteration: convert Arabizi ('slm cv 9rib') to Arabic or convert Arabic Darja to Latin Arabizi.",
        parameters: {
          type: 'object',
          properties: {
            text: { type: 'string', description: 'Text to transliterate.' },
            direction: { type: 'string', enum: ['arabizi_to_arabic', 'arabic_to_arabizi'], description: 'Conversion direction.' },
          },
          required: ['text'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'extract_order_payload',
        description:
          'Extract a validated, carrier-ready Algerian COD e-commerce order payload (Yalidine, ZR Express, Maystro, Guepex) with completeness & fake-order retour risk scoring.',
        parameters: {
          type: 'object',
          properties: {
            text: { type: 'string', description: 'Raw Algerian Darja/Arabizi/French customer order message.' },
            from_wilaya: { type: 'string', description: "Origin wilaya code or name (default: '16')." },
            default_carrier: { type: 'string', description: "Fallback carrier if not mentioned (default: 'yalidine')." },
            product_price_dzd: { type: 'number', description: 'Optional unit product price in DZD to compute COD total.' },
            product_name: { type: 'string', description: 'Optional product title for carrier parcel labels.' },
          },
          required: ['text'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'lookup_algerian_procedure',
        description:
          'Look up required documents, fees/timbres, official .gov.dz portal, and Darja steps for any Algerian administrative procedure (passport, CNIB, carte grise, minha, CNRC, AADL, Schengen visa, Chifa, etc.).',
        parameters: {
          type: 'object',
          properties: {
            query: { type: 'string', description: 'Procedure or document name in Arabic, Darja, Arabizi, or French.' },
            category: { type: 'string', description: 'Optional category filter.' },
            top_k: { type: 'integer', description: 'Max procedures to return (default 3).' },
          },
          required: ['query'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'find_algerian_services',
        description:
          'Search integrated MIT GeoAlgeria Algerian infrastructure & services: delivery_stopdesks (650 COD agencies), airports (36), higher_education (171), bus_stations (74), anem_agencies (331), banks (21), emergency_and_ussd (31), official_portals (32), open_source_projects.',
        parameters: {
          type: 'object',
          properties: {
            kind: { type: 'string', description: 'Service type (e.g. delivery_stopdesks, airports, higher_education, anem_agencies, banks, emergency_and_ussd, official_portals).' },
            wilaya_code: { type: 'integer', description: 'Optional Algerian wilaya code (1..69).' },
            query: { type: 'string', description: 'Optional text search filter.' },
            limit: { type: 'integer', description: 'Maximum results (default 10).' },
          },
          required: ['kind'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'lookup_algerian_law',
        description:
          'Search Algerian legal & citizen-rights guides (labor law, family law, traffic fines, e-commerce 18-05, personal data 18-07, housing leases, taxes).',
        parameters: {
          type: 'object',
          properties: {
            query: { type: 'string', description: 'Legal question in Arabic, Darja, Arabizi, or French.' },
            domain: { type: 'string', description: 'Optional domain filter.' },
            top_k: { type: 'integer', description: 'Max entries to return (default 3).' },
          },
          required: ['query'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'get_wilaya_profile',
        description:
          'Return a unified Knowledge Graph profile for any of the 69 Algerian wilayas (communes, landmarks, COD stop-desks, universities, ANEM agencies, airports, bus stations).',
        parameters: {
          type: 'object',
          properties: {
            wilaya: { type: 'string', description: 'Wilaya code (1..69) or name in Arabic/French/Darja.' },
          },
          required: ['wilaya'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'conjugate_darja_verb',
        description: 'Conjugate any Algerian Darja verb across all 8 pronouns (past, present, imperative, and ما...ش negation).',
        parameters: {
          type: 'object',
          properties: {
            verb: { type: 'string', description: 'Algerian Darja verb in Arabic or Arabizi (e.g. راح, قارع, كتب, nroh).' },
          },
          required: ['verb'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'unified_algerian_query',
        description:
          'Unified Super-RAG query across ALL Algerian knowledge layers (procedures, law, history, geography, regional dialects, medical Darja, wilaya profiles, USSD codes, verbs) for grounded zero-hallucination answers.',
        parameters: {
          type: 'object',
          properties: {
            query: { type: 'string', description: 'Any citizen question in Darja, Arabic, Arabizi, or French.' },
            top_k: { type: 'integer', description: 'Max grounded sources (default 5).' },
          },
          required: ['query'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'search_algerian_knowledge_lake',
        description:
          'Search the Algerian Knowledge Lake across 16 sovereign domains (GeoAlgeria, JORADP Law, Official Medicines, ASJP CERIST Science, Wikipedia AR/KAB/FR, Tamazight, Procedures, Figures) with Darja synonym expansion and Weighted RRF.',
        parameters: {
          type: 'object',
          properties: {
            query: { type: 'string', description: 'Search query in Darja, Arabic, Arabizi, Tamazight, or French.' },
            top_k: { type: 'integer', description: 'Maximum ranked hits to return (default 8).' },
            domain: { type: 'string', description: 'Optional canonical domain filter (e.g. law_legislation, health_medicine, admin_procedures, tamazight_amazigh).' },
            wilaya_code: { type: 'integer', description: 'Optional Algerian wilaya code (1..69).' },
          },
          required: ['query'],
        },
      },
    },
    {
      type: 'function',
      function: {
        name: 'get_algerian_lake_stats',
        description:
          'Return live Algerian Knowledge Lake & AI Training Data Factory inventory stats (domains, total records, training tokens, quality & Law 18-07 PII guarantees).',
        parameters: {
          type: 'object',
          properties: {},
          required: [],
        },
      },
    },
  ];
}

export const LLM_PROVIDERS: Record<string, { baseUrl: string; defaultModel: string }> = {
  openai: { baseUrl: 'https://api.openai.com/v1', defaultModel: 'gpt-4o-mini' },
  gemini: { baseUrl: 'https://generativelanguage.googleapis.com/v1beta/openai', defaultModel: 'gemini-2.5-flash' },
  groq: { baseUrl: 'https://api.groq.com/openai/v1', defaultModel: 'llama-3.3-70b-versatile' },
  deepseek: { baseUrl: 'https://api.deepseek.com/v1', defaultModel: 'deepseek-chat' },
  openrouter: { baseUrl: 'https://openrouter.ai/api/v1', defaultModel: 'meta-llama/llama-3.3-70b-instruct' },
  ollama: { baseUrl: 'http://127.0.0.1:11434/v1', defaultModel: 'qwen2.5:7b' },
};

export function executeAgentTool(name: string, args: Record<string, any> = {}): Record<string, any> {
  if (name === 'parse_algerian_message') {
    const text = String(args.text || '');
    const ent = extractEntities(text);
    const dia = detectDialect(text);
    return {
      dialect: { region: dia.region, confidence: dia.confidence, markers: dia.detectedMarkers },
      wilayas: ent.wilayas.map((w) => ({
        code: w.code,
        name_ar: w.nameAr,
        name_fr: w.nameFr,
        commune: w.commune ?? null,
      })),
      prices_dzd: ent.prices.filter((p) => p.amount !== null).map((p) => ({ amount: p.amount, raw: p.raw })),
      payments: ent.payments.map((p) => p.type),
      deliveries: (ent.deliveries || []).map((d) => d.company),
      delivery_mode: ent.deliveryMode ? ent.deliveryMode.mode : null,
      phones: (ent.phones || []).map((ph) => ({
        normalized: ph.normalized,
        operator: ph.operator ?? null,
        whatsapp_url: ph.whatsappUrl ?? null,
      })),
      quantities: (ent.quantities || []).map((q) => ({ value: q.value, unit: q.unit, raw: q.raw })),
      attributes: ent.attributes || { colors: [], sizes: [] },
    };
  }

  if (name === 'get_wilaya_details') {
    const code = parseInt(String(args.code ?? '0'), 10) || 0;
    const w = getWilayaByCode(code);
    return w ? (w as unknown as Record<string, any>) : { error: `Wilaya code ${code} not found (valid range: 1..69)` };
  }

  if (name === 'check_human_escalation') {
    const text = String(args.text || '');
    const esc = detectEscalation(text);
    return {
      needs_escalation: esc.needsEscalation,
      reason: esc.reason,
      urgency: esc.urgency,
      matched_triggers: esc.matchedTriggers,
      guideline: esc.guideline,
    };
  }

  if (name === 'detect_cultural_references') {
    const text = String(args.text || '');
    const cult = detectCulturalReferences(text);
    return {
      has_cultural_reference: cult.hasCulturalReference,
      cultural_summary: cult.culturalSummary,
      proverbs: cult.proverbs.map((p) => p.canonicalName),
      memes_and_trends: cult.memesAndTrends.map((m) => m.canonicalName),
      landmarks: cult.landmarks.map((lm) => lm.canonicalName),
      gastronomy: cult.gastronomy.map((g) => g.canonicalName),
      slang_expressions: cult.slangExpressions.map((s) => s.canonicalName),
    };
  }

  if (name === 'respond_to_darja') {
    const text = String(args.text || '');
    const persona = (args.persona || 'casual') as DialoguePersona;
    return respondToDarja(text, { persona }) as unknown as Record<string, any>;
  }

  if (name === 'moderate_darja_text') {
    const text = String(args.text || '');
    const prof = detectProfanity(text);
    return {
      is_profane: prof.isProfane,
      severity: prof.severity,
      matches: prof.matches.map((m) => ({ term: m.term, category: m.category, severity: m.severity })),
      censored_text: censorProfanity(text),
    };
  }

  if (name === 'analyze_darja_message') {
    const { analyze } = require('./pipeline');
    const text = String(args.text || '');
    return analyze(text, {
      persona: (args.persona || 'merchant') as DialoguePersona,
      sentimentMode: args.sentiment_mode || 'hybrid',
    });
  }

  if (name === 'build_agent_prompt') {
    const text = String(args.text || '');
    const store = String(args.store_name || 'Bazar El Djazair');
    const ctx = buildAgentContext(text, store);
    return { context: ctx, system_prompt: formatAgentSystemPrompt(ctx) };
  }

  if (name === 'search_algerian_knowledge') {
    const query = String(args.query || '');
    const category = args.category ? String(args.category) : undefined;
    const topK = Number(args.top_k || 3);
    const hits = searchAlgerianKnowledge(query, topK, category);
    return {
      query,
      count: hits.length,
      results: hits.map((h) => ({
        id: h.docId,
        title: h.title,
        category: h.category,
        score: h.score,
        content: h.content,
        matched_terms: h.matchedTerms,
      })),
    };
  }

  if (name === 'lookup_algerian_admin_guide') {
    const query = String(args.query || '');
    const topK = Number(args.top_k || 3);
    return lookupAlgerianAdminGuide(query, args.category ? String(args.category) : undefined, topK);
  }

  if (name === 'estimate_algerian_shipping') {
    return estimateAlgerianShipping({
      toWilaya: args.to_wilaya ?? '',
      fromWilaya: args.from_wilaya ?? 16,
      mode: String(args.mode || 'home'),
      carrier: String(args.carrier || 'yalidine'),
      weightKg: Number(args.weight_kg ?? 1.0),
    });
  }

  if (name === 'convert_algerian_currency') {
    return convertAlgerianCurrency(args.amount_or_text ?? '');
  }

  if (name === 'analyze_algerian_society') {
    return analyzeAlgerianSociety(String(args.text || ''), Boolean(args.mask_postal));
  }

  if (name === 'parse_algerian_rip_ccp') {
    return parseAlgerianRipCcp(String(args.text || ''), Boolean(args.mask));
  }

  if (name === 'get_algerian_holidays') {
    const month = args.month !== undefined && args.month !== null ? Number(args.month) : undefined;
    const day = args.day !== undefined && args.day !== null ? Number(args.day) : undefined;
    return getAlgerianHolidays(month, day);
  }

  if (name === 'resolve_algerian_commune') {
    return resolveAlgerianCommune(String(args.query || args.text || ''));
  }

  if (name === 'extract_algerian_ner') {
    const txt = String(args.text || '');
    const res = extractNer(txt);
    const payload: Record<string, any> = {
      text: res.text,
      entities: res.entities,
      by_type: res.byType,
      counts: res.counts,
    };
    if (args.redact_pii || args.redact) payload.redacted_text = redactPii(txt);
    return payload;
  }

  if (name === 'analyze_emotion') {
    const em = analyzeEmotion(String(args.text || ''));
    return {
      emotion: em.emotion,
      confidence: em.confidence,
      scores: em.scores,
      secondary_emotion: em.secondaryEmotion,
      matched_cues: em.matchedCues,
      sentiment_hint: em.sentimentHint,
    };
  }

  if (name === 'profile_code_switching') {
    const cs = profileCodeSwitching(String(args.text || ''));
    return {
      matrix_language: cs.matrixLanguage,
      is_code_switched: cs.isCodeSwitched,
      code_switch_index: cs.codeSwitchIndex,
      language_counts: cs.languageCounts,
      language_ratios: cs.languageRatios,
      switch_points: cs.switchPoints,
      tokens: cs.tokens,
    };
  }

  if (name === 'transliterate_darja') {
    const txt = String(args.text || '');
    const direction = String(args.direction || 'arabizi_to_arabic').toLowerCase();
    const output =
      direction === 'arabic_to_arabizi' || direction === 'to_arabizi'
        ? arabicToArabizi(txt)
        : arabiziToArabic(txt);
    return { input: txt, direction, output };
  }

  if (name === 'extract_order_payload') {
    const ord = extractOrderPayload(String(args.text || ''), {
      fromWilaya: args.from_wilaya ?? 16,
      defaultCarrier: String(args.default_carrier || 'yalidine'),
      productPriceDzd: args.product_price_dzd !== undefined && args.product_price_dzd !== null ? Number(args.product_price_dzd) : undefined,
      productName: String(args.product_name || ''),
    });
    return {
      raw_text: ord.rawText,
      intent: ord.intent,
      customer_name: ord.customerName,
      phone: ord.phone,
      phone_operator: ord.phoneOperator,
      whatsapp_url: ord.whatsappUrl,
      is_valid_mobile: ord.isValidMobile,
      wilaya: ord.wilaya
        ? { code: ord.wilaya.code, code_str: ord.wilaya.codeStr, name_ar: ord.wilaya.nameAr, name_fr: ord.wilaya.nameFr }
        : null,
      commune: ord.commune
        ? { name_ar: ord.commune.nameAr, name_fr: ord.commune.nameFr, postal_code: ord.commune.postalCode, daira: ord.commune.daira }
        : null,
      street_address: ord.streetAddress,
      delivery_mode: ord.deliveryMode,
      delivery_mode_explicit: ord.deliveryModeExplicit,
      carrier: ord.carrier,
      payment_method: ord.paymentMethod,
      quantities: ord.quantities,
      total_units: ord.totalUnits,
      colors: ord.colors,
      sizes: ord.sizes,
      mentioned_price_dzd: ord.mentionedPriceDzd,
      shipping_estimate_dzd: ord.shippingEstimateDzd,
      cod_total_dzd: ord.codTotalDzd,
      completeness_score: ord.completenessScore,
      missing_fields: ord.missingFields,
      ready_for_dispatch: ord.readyForDispatch,
      risk_level: ord.riskLevel,
      risk_score: ord.riskScore,
      risk_flags: ord.riskFlags,
      carrier_payloads: ord.carrierPayloads,
    };
  }

  if (name === 'lookup_algerian_procedure') {
    const q = String(args.query || args.text || '');
    const cat = args.category ? String(args.category) : undefined;
    const topK = args.top_k !== undefined ? Number(args.top_k) : 3;
    if (topK === 1 && !cat) {
      return getRequiredDocuments(q) as unknown as Record<string, any>;
    }
    const matches = lookupProcedure(q, { topK, category: cat });
    return { query: q, count: matches.length, procedures: matches };
  }

  if (name === 'find_algerian_services') {
    const kind = String(args.kind || 'delivery_stopdesks') as ServiceKind;
    const wilayaCode = args.wilaya_code !== undefined && args.wilaya_code !== null ? Number(args.wilaya_code) : undefined;
    const query = args.query ? String(args.query) : undefined;
    const limit = args.limit !== undefined ? Number(args.limit) : 10;
    const results =
      kind === 'delivery_stopdesks' && args.carrier
        ? findDeliveryStopdesks({ wilayaCode, carrier: String(args.carrier), query, limit })
        : findAlgerianServices(kind, { wilayaCode, query, limit });
    return { kind, count: results.length, results };
  }

  if (name === 'lookup_algerian_law') {
    const q = String(args.query || args.text || '');
    const domain = args.domain ? String(args.domain) : undefined;
    const topK = args.top_k !== undefined ? Number(args.top_k) : 3;
    const entries = lookupAlgerianLaw(q, { topK, domain });
    return { query: q, count: entries.length, entries };
  }

  if (name === 'get_wilaya_profile') {
    return getWilayaProfile(args.wilaya ?? args.code ?? '');
  }

  if (name === 'conjugate_darja_verb') {
    return conjugateDarjaVerb(String(args.verb || args.text || ''));
  }

  if (name === 'unified_algerian_query') {
    return unifiedAlgerianQuery(String(args.query || args.text || ''), args.top_k !== undefined ? Number(args.top_k) : 5);
  }

  if (name === 'search_algerian_knowledge_lake') {
    const q = String(args.query || args.text || '');
    const topK = args.top_k !== undefined ? Number(args.top_k) : 8;
    const domain = args.domain ? String(args.domain) : undefined;
    const wilayaCode = args.wilaya_code !== undefined && args.wilaya_code !== null ? Number(args.wilaya_code) : undefined;
    const hits = searchKnowledgeLake(q, { topK, domain, wilayaCode });
    return { query: q, count: hits.length, hits };
  }

  if (name === 'get_algerian_lake_stats') {
    return getLakeStats() as unknown as Record<string, any>;
  }

  return { error: `Unknown darja-nlp tool: ${name}` };
}

export function getMcpToolDefinitions(): Array<Record<string, any>> {
  const mcpTools = getOpenAiToolDefinitions().map((item: any) => ({
    name: item.function.name,
    description: item.function.description,
    inputSchema: item.function.parameters,
  }));
  mcpTools.push(
    {
      name: 'analyze_darja_message',
      description: 'Run complete unified Algerian Darja analysis (sentiment, intent, dialect, entities, moderation, cultural references, and grounded reply).',
      inputSchema: {
        type: 'object',
        properties: {
          text: { type: 'string', description: 'Algerian Darja, Arabic, or Arabizi text.' },
          persona: { type: 'string', enum: ['casual', 'merchant', 'assistant'], description: 'Response persona.' },
          sentiment_mode: { type: 'string', enum: ['hybrid', 'ml', 'lexicon'], description: 'Sentiment engine mode.' },
        },
        required: ['text'],
      },
    },
    {
      name: 'build_agent_prompt',
      description: 'Extract structured grounded facts and generate an anti-hallucination Algerian Darja system prompt for an LLM.',
      inputSchema: {
        type: 'object',
        properties: {
          text: { type: 'string', description: 'Customer message.' },
          store_name: { type: 'string', description: 'Optional store name.' },
        },
        required: ['text'],
      },
    }
  );
  return mcpTools;
}

export interface AgentOptions {
  storeName?: string;
  persona?: DialoguePersona;
  provider?: string;
  apiKey?: string;
  model?: string;
  baseUrl?: string;
  timeoutMs?: number;
}

export interface AgentReply {
  reply: string;
  provider: string;
  model: string;
  intent: string;
  dialect: DialectRegion;
  needsEscalation: boolean;
  slots: ChatSlots;
  readyToConfirm: boolean;
  missingSlots: string[];
  context: AgentContext;
  toolCallsExecuted: string[];
}

export class DarjaAIAgent {
  public storeName: string;
  public persona: DialoguePersona;
  public provider: string;
  public apiKey?: string;
  public baseUrl: string;
  public model: string;
  public timeoutMs: number;
  public chatSession: DarjaChat;
  public conversationHistory: Array<Record<string, any>> = [];

  constructor(options?: AgentOptions) {
    this.storeName = options?.storeName ?? 'Bazar El Djazair';
    this.persona = options?.persona ?? 'merchant';
    this.apiKey = options?.apiKey || process.env.DARJA_API_KEY || process.env.OPENAI_API_KEY;
    if (options?.provider) {
      this.provider = options.provider.toLowerCase();
    } else if (this.apiKey || options?.baseUrl) {
      this.provider = 'openai';
    } else {
      this.provider = 'offline';
    }

    const cfg = LLM_PROVIDERS[this.provider] || {};
    this.baseUrl = (options?.baseUrl || cfg.baseUrl || '').replace(/\/+$/, '');
    this.model = options?.model || cfg.defaultModel || 'local-darja-rules';
    this.timeoutMs = options?.timeoutMs ?? 30000;
    this.chatSession = new DarjaChat({ storeName: this.storeName, persona: this.persona });
  }

  get slots(): ChatSlots {
    return this.chatSession.slots;
  }

  reset(): void {
    this.chatSession.reset();
    this.conversationHistory = [];
  }

  askOffline(message: string): AgentReply {
    const turn = this.chatSession.send(message);
    const ctx = buildAgentContext(message, this.storeName);
    let replyText = turn.reply;
    let replyIntent = turn.intent;
    const executed: string[] = [];
    if (!turn.escalation.needsEscalation) {
      const currencyConvs = ctx.groundedFacts.currencyConversions || [];
      const shippingEsts = ctx.groundedFacts.shippingEstimates || [];
      const ragDocs = ctx.ragKnowledge || [];
      const low = message.toLowerCase();
      const buyVerbs = ['نكوموندي', 'كوموندي', 'نشري', 'احجز', 'طلب شراء', 'commander', 'ncommander', 'nchri', '7jez', 'reserver', 'acheter'];
      const hasBuyVerb = buyVerbs.some((k) => low.includes(k));
      const hasCommerceAttrs =
        ctx.groundedFacts.quantities.length > 0 ||
        ctx.groundedFacts.productAttributes.colors.length > 0 ||
        ctx.groundedFacts.productAttributes.sizes.length > 0;

      if (ctx.society?.scamWarning) {
        replyText = '⚠️ تنبيه أمني (بريدي موب / الذهبية): لا تشارك رمز OTP أو الرقم السري مع أي شخص؛ بريد الجزائر لا يطلبها أبداً عبر الرسائل أو الروابط.';
        executed.push('parse_algerian_rip_ccp');
        this.chatSession.activeIntent = 'UNKNOWN';
        replyIntent = 'SECURITY_WARNING';
      } else if (
        turn.intent !== 'ORDER_CONFIRMED' &&
        currencyConvs.length > 0 &&
        ['دورو', 'doro', 'سنتيم', 'centime', 'مليون', 'melyoun', 'تساوي', 'تسوى'].some((k) => low.includes(k))
      ) {
        replyText = String(currencyConvs[0].summary_ar || replyText);
        executed.push('convert_algerian_currency');
      } else if (
        turn.intent !== 'ORDER_CONFIRMED' &&
        shippingEsts.length > 0 &&
        ['DELIVERY_INQUIRY', 'PRICE_INQUIRY'].includes(turn.intent) &&
        !hasBuyVerb
      ) {
        replyText = String(shippingEsts[0].summary_ar || replyText);
        executed.push('estimate_algerian_shipping');
      } else if (
        turn.intent !== 'ORDER_CONFIRMED' &&
        ragDocs.length > 0 &&
        Number(ragDocs[0].score || 0) >= 1.8 &&
        !hasBuyVerb &&
        !hasCommerceAttrs
      ) {
        replyText = `${ragDocs[0].title}:\n${ragDocs[0].contentDarja}`;
        executed.push('search_algerian_knowledge');
        this.chatSession.activeIntent = 'UNKNOWN';
        replyIntent = 'KNOWLEDGE_LOOKUP';
      } else if (
        turn.intent !== 'ORDER_CONFIRMED' &&
        turn.intent !== 'ORDER_SLOT_FILLING' &&
        ragDocs.length > 0 &&
        Number(ragDocs[0].score || 0) >= 2.0
      ) {
        replyText = `${ragDocs[0].title}:\n${ragDocs[0].contentDarja}`;
        executed.push('search_algerian_knowledge');
      }
    }
    this.conversationHistory.push({ role: 'user', content: message });
    this.conversationHistory.push({ role: 'assistant', content: replyText });
    return {
      reply: replyText,
      provider: 'offline',
      model: 'offline-darja-kb',
      intent: replyIntent,
      dialect: turn.dialect,
      needsEscalation: turn.escalation.needsEscalation,
      slots: turn.extractedSlots,
      readyToConfirm: turn.readyToConfirm,
      missingSlots: turn.missingSlots,
      context: ctx,
      toolCallsExecuted: executed,
    };
  }

  async ask(message: string): Promise<AgentReply> {
    if (this.provider === 'offline') {
      return this.askOffline(message);
    }
    const turn = this.chatSession.send(message);
    const ctx = buildAgentContext(message, this.storeName);
    if (turn.escalation.needsEscalation) {
      return {
        reply: turn.reply,
        provider: 'offline',
        model: 'offline-darja-kb',
        intent: turn.intent,
        dialect: turn.dialect,
        needsEscalation: true,
        slots: turn.extractedSlots,
        readyToConfirm: turn.readyToConfirm,
        missingSlots: turn.missingSlots,
        context: ctx,
        toolCallsExecuted: [],
      };
    }
    if (this.provider !== 'ollama' && !this.apiKey) {
      throw new Error(`API key is required for provider '${this.provider}'. Set apiKey or DARJA_API_KEY, or use provider='offline'.`);
    }

    const systemPrompt = formatAgentSystemPrompt(ctx);
    const messages: Array<Record<string, any>> = [
      { role: 'system', content: systemPrompt },
      ...this.conversationHistory.slice(-8),
      { role: 'user', content: message },
    ];
    const tools = getOpenAiToolDefinitions();
    const executed: string[] = [];

    for (let hop = 0; hop < 3; hop++) {
      const resp = await fetch(`${this.baseUrl}/chat/completions`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${this.apiKey || 'ollama'}`,
        },
        body: JSON.stringify({ model: this.model, messages, tools, tool_choice: 'auto', temperature: 0.4 }),
        signal: AbortSignal.timeout(this.timeoutMs),
      });
      if (!resp.ok) {
        throw new Error(`LLM HTTP ${resp.status}: ${await resp.text()}`);
      }
      const data: any = await resp.json();
      const msg = data.choices?.[0]?.message || {};
      const toolCalls = msg.tool_calls || [];
      if (!toolCalls.length) {
        const replyText = String(msg.content || '').trim();
        this.conversationHistory.push({ role: 'user', content: message });
        this.conversationHistory.push({ role: 'assistant', content: replyText });
        return {
          reply: replyText,
          provider: this.provider,
          model: this.model,
          intent: turn.intent,
          dialect: turn.dialect,
          needsEscalation: false,
          slots: turn.extractedSlots,
          readyToConfirm: turn.readyToConfirm,
          missingSlots: turn.missingSlots,
          context: ctx,
          toolCallsExecuted: executed,
        };
      }

      messages.push(msg);
      for (const tc of toolCalls) {
        const tName = tc.function?.name || '';
        let tArgs: Record<string, any> = {};
        try {
          tArgs = JSON.parse(tc.function?.arguments || '{}');
        } catch {
          tArgs = {};
        }
        const tRes = executeAgentTool(tName, tArgs);
        executed.push(tName);
        messages.push({ role: 'tool', tool_call_id: tc.id || tName, content: JSON.stringify(tRes) });
      }
    }

    return this.askOffline(message);
  }

  static getMcpConfig(runtime: 'python' | 'node' = 'python'): Record<string, any> {
    if (runtime === 'node') {
      return { mcpServers: { 'darja-nlp': { command: 'npx', args: ['-y', '@dz-open-suite/darja-nlp-kit', 'mcp'] } } };
    }
    return { mcpServers: { 'darja-nlp': { command: 'python', args: ['-m', 'darja_nlp.cli', 'mcp'] } } };
  }
}
