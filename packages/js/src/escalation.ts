import { arabiziToArabic } from './arabizi';
import { normalize } from './normalizer';
import { darjaSimilarity } from './phonetic';

export type EscalationUrgency = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW' | 'NONE';
export type EscalationReason = 'ANGRY_CUSTOMER' | 'HUMAN_REQUESTED' | 'DISPUTE' | 'LEGAL_THREAT';

export interface EscalationResult {
  needsEscalation: boolean;
  urgency: EscalationUrgency;
  reason?: EscalationReason | null;
  matchedTriggers: string[];
  guideline: string;
}

const HUMAN_REQUEST_TRIGGERS = [
  'احكي مع بنادم', 'مع انسان', 'مع بنادم', 'كاش انسان', 'عطيني المدير', 'اعطيني المدير',
  'عطيني المسؤول', 'اعطيني المسؤول', 'مع المسؤول', 'خدمة الزبائن',
  'خدمة العملاء', 'عيطلي', 'كلمني', 'كلموني', 'حاب نهدر مع واحد', 'حاب نهضر مع واحد',
  'نهدر مع بنادم', 'نهضر مع',
  'عيطولي في الهاتف', 'واحد يفهم', 'انسان حقيقي',
  'appel moi', 'appelez moi', 'parler a un responsable', 'parler a un agent',
  'service client', 'responsable', 'humain', '3aytli', 'nahdar m3a bnadm', 'telephonez moi',
];

const ANGRY_CUSTOMER_TRIGGERS = [
  'حشيتوهالي', 'حشاوها لي', 'سراقين', 'سرقة عيني عينك', 'فضيحة', 'رجعولي دراهمي',
  'وكيلكم ربي', 'حقارين', 'الله لا يربحكم', 'بهدلتو بينا', 'سلعة ميتة ومفاتشة',
  'تندمو', 'ما تحشموش', 'خردة', 'تبهديلة', 'سراق',
  '7chawhali', 'ser9a', 'arnaqueurs', 'la pire boutique', 'fdiha', 'behdeltouna',
  'rej3oli drahmi', 'ma thechmouch', 'voleurs',
];

const DISPUTE_TRIGGERS = [
  'ما رديتوش عليا', 'ما حبيتوش تبدلو', 'روتور مبلوكي', 'سلعة غالطة وما رديتوش',
  'عندي سمانة نستنى', 'عندي شهر', 'ما وصلني والو', 'دراهمي ما رجعوش',
  'pas de reponse', 'bloque', 'bloquer', '1 mois', 'une semaine',
];

const LEGAL_THREAT_TRIGGERS = [
  'نشكي بيكم', 'لابوليس', 'حماية المستهلك', 'العدالة', 'نديرلكم شكوى', 'محكمة',
  'la police', 'lapolice', 'la poliss', 'police', 'protection du consommateur', 'plainte', 'tribunal',
  'nchki bikom', 'nechki bikom', 'nderlkom chakwa', 'shakwa',
];

const ESCALATION_FUZZY_TARGETS: Array<[EscalationReason, string]> = [
  ['LEGAL_THREAT', 'لابوليس'],
  ['LEGAL_THREAT', 'نشكي بيكم'],
  ['LEGAL_THREAT', 'محكمة'],
  ['ANGRY_CUSTOMER', 'سراقين'],
  ['ANGRY_CUSTOMER', 'حشيتوهالي'],
  ['ANGRY_CUSTOMER', 'ارناك'],
  ['HUMAN_REQUESTED', 'المدير'],
  ['HUMAN_REQUESTED', 'المسؤول'],
  ['HUMAN_REQUESTED', 'عيطلي'],
];

function matchesTrigger(trigger: string, cand: string): boolean {
  if (!cand.includes(trigger)) return false;
  const esc = trigger.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  if (/[a-zA-Z]/.test(trigger)) {
    return new RegExp(`(?<![a-zA-Z0-9])${esc}(?![a-zA-Z0-9])`).test(cand);
  }
  return new RegExp(`(?<![\\u0600-\\u06FFa-zA-Z0-9])(?:وال|بال|ال|لل|و|ف|ب|ل)?${esc}(?![\\u0600-\\u06FFa-zA-Z0-9])`).test(cand);
}

function findTriggerMatches(triggers: string[], candidates: string[]): string[] {
  const hits: string[] = [];
  for (const t of triggers) {
    const tLow = t.toLowerCase();
    const tl = normalize(tLow);
    if (candidates.some((c) => matchesTrigger(tl, c) || matchesTrigger(tLow, c))) {
      hits.push(t);
    }
  }
  return hits;
}

export function detectEscalation(text: string): EscalationResult {
  if (!text) {
    return {
      needsEscalation: false,
      urgency: 'NONE',
      reason: null,
      matchedTriggers: [],
      guideline: '',
    };
  }

  const lower = text.toLowerCase();
  const normLow = normalize(lower);
  const arConv = /[a-zA-Z]/.test(text) ? normalize(arabiziToArabic(text).toLowerCase()) : '';
  const candidates = arConv ? [lower, normLow, arConv] : [lower, normLow];

  // 1. Legal / Police Threat (CRITICAL)
  const legalMatches = findTriggerMatches(LEGAL_THREAT_TRIGGERS, candidates);
  if (legalMatches.length > 0) {
    return {
      needsEscalation: true,
      urgency: 'CRITICAL',
      reason: 'LEGAL_THREAT',
      matchedTriggers: legalMatches,
      guideline: '🚨 الزبون يهدد بمتابعة قانونية أو شكوى رسمية! يجب تحويل المحادثة فوراً للإدارة وتجنب أي جدال آلي.',
    };
  }

  // 2. Angry Customer / Severe Abuse (HIGH)
  const angryMatches = findTriggerMatches(ANGRY_CUSTOMER_TRIGGERS, candidates);
  if (angryMatches.length > 0) {
    return {
      needsEscalation: true,
      urgency: 'HIGH',
      reason: 'ANGRY_CUSTOMER',
      matchedTriggers: angryMatches,
      guideline: '⚠️ الزبون غاضب جداً ويتهم المتجر بسوء النية أو السرقة. يجب تدخل عون بشري لامتصاص الغضب وتقديم تعويض/استرجاع.',
    };
  }

  // 3. Explicit Request for Human (HIGH / MEDIUM)
  const humanMatches = findTriggerMatches(HUMAN_REQUEST_TRIGGERS, candidates);
  if (humanMatches.length > 0) {
    return {
      needsEscalation: true,
      urgency: 'HIGH',
      reason: 'HUMAN_REQUESTED',
      matchedTriggers: humanMatches,
      guideline: '👤 الزبون يطلب التحدث مع شخص حقيقي أو مسؤول. تجنب الردود الآلية الطويلة وسهّل تواصل ممثل خدمة العملاء معه.',
    };
  }

  // 4. Long-standing Dispute / No Response (MEDIUM)
  const disputeMatches = findTriggerMatches(DISPUTE_TRIGGERS, candidates);
  if (disputeMatches.length > 0) {
    return {
      needsEscalation: true,
      urgency: 'MEDIUM',
      reason: 'DISPUTE',
      matchedTriggers: disputeMatches,
      guideline: '📦 نزاع بخصوص تأخر كبير أو عدم استجابة في الاستبدال. يحتاج مراجعة بشرية لحالة الطلبية وشركة التوصيل.',
    };
  }

  // 5. DarjaPhonex fuzzy fallback
  const toks = text.match(/[a-zA-Z0-9\u0600-\u06FF']{4,}/g) || [];
  const candsToks = [...toks];
  for (let i = 0; i < toks.length - 1; i++) {
    candsToks.push(`${toks[i]} ${toks[i + 1]}`);
  }
  for (const candTok of candsToks) {
    for (const [reason, target] of ESCALATION_FUZZY_TARGETS) {
      if (candTok.includes(' ') !== target.includes(' ')) continue;
      if (darjaSimilarity(candTok, target) >= 0.86) {
        const urgency: EscalationUrgency = reason === 'LEGAL_THREAT' ? 'CRITICAL' : 'HIGH';
        return {
          needsEscalation: true,
          urgency,
          reason,
          matchedTriggers: [`${candTok}~${target}`],
          guideline: '⚠️ تنبيه تصعيد مرصود عبر المطابقة الصوتية للدارجة؛ يُنصح بتدخل عون بشري.',
        };
      }
    }
  }

  return {
    needsEscalation: false,
    urgency: 'NONE',
    reason: null,
    matchedTriggers: [],
    guideline: 'محادثة طبيعية، يمكن لوكيل الذكاء الاصطناعي الرد عليها مباشرة.',
  };
}
