"""Tests for darja-nlp-kit Python package."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from darja_nlp.normalizer import normalize, NormalizeOptions
from darja_nlp.arabizi import arabizi_to_arabic, ArabiziOptions
from darja_nlp.stopwords import tokenize, remove_stopwords, is_stopword
from darja_nlp.sentiment import analyze_sentiment
from darja_nlp.entities import extract_entities, get_wilayas, get_wilaya_by_code
from darja_nlp.dialect import detect_dialect, get_dialect_metadata
from darja_nlp.intent import identify_intent
from darja_nlp.quantities import extract_quantities, extract_product_attributes
from darja_nlp.escalation import detect_escalation
from darja_nlp.agent import (
    build_agent_context,
    format_agent_system_prompt,
    get_few_shot_dialogues,
    get_openai_tool_definitions,
)
from darja_nlp.cultural import detect_cultural_references, get_cultural_data, get_slang_data
from darja_nlp.dialogue import respond_to_darja
from darja_nlp.profanity import detect_profanity, is_profane, censor_profanity
from darja_nlp import (
    arabic_to_arabizi,
    darja_phonetic_key,
    damerau_levenshtein,
    darja_similarity,
    fuzzy_match_term,
    profile_code_switching,
    analyze_emotion,
    EMOTION_CLASSES,
    extract_ner,
    redact_pii,
    DarjaClassifier,
    DarjaPipeline,
    DarjaRAG,
    execute_agent_tool,
    handle_mcp_message,
)
from darja_nlp.server import DarjaRequestHandler


class TestNormalize:

    def test_unify_alef_variants(self) -> None:
        assert normalize('أحمد إبراهيم آمنة') == 'احمد ابراهيم امنه'

    def test_ta_marbuta_to_ha(self) -> None:
        assert normalize('مدرسة جميلة') == 'مدرسه جميله'

    def test_alef_maqsura_to_ya(self) -> None:
        assert normalize('على موسى') == 'علي موسي'

    def test_strip_tashkeel(self) -> None:
        assert normalize('بِسْمِ اللَّهِ') == 'بسم الله'

    def test_preserve_tashkeel(self) -> None:
        opts = NormalizeOptions(preserve_tashkeel=True)
        result = normalize('بِسْمِ', opts)
        assert '\u0650' in result

    def test_strip_tatweel(self) -> None:
        assert normalize('كتـــاب') == 'كتاب'

    def test_reduce_arabic_elongation(self) -> None:
        assert normalize('بزاااااف') == 'بزاف'

    def test_reduce_latin_elongation(self) -> None:
        assert normalize('haaaayel') == 'hayel'

    def test_preserve_valid_doubles(self) -> None:
        result = normalize('allahhh')
        assert result == 'allah'

    def test_normalize_whitespace(self) -> None:
        assert normalize('كلمة    كلمة') == 'كلمه كلمه'

    def test_normalize_punctuation(self) -> None:
        assert normalize('واش!!!') == 'واش!'

    def test_empty_string(self) -> None:
        assert normalize('') == ''


class TestArabiziToArabic:

    def test_basic_transliteration(self) -> None:
        result = arabizi_to_arabic('salam')
        assert result == 'سلام'

    def test_number_mappings(self) -> None:
        result = arabizi_to_arabic('3lach')
        assert 'ع' in result

    def test_digraphs(self) -> None:
        result = arabizi_to_arabic('chkoun')
        assert result.startswith('ش')

    def test_preserve_french_by_default(self) -> None:
        result = arabizi_to_arabic('merci livraison')
        assert 'merci' in result
        assert 'livraison' in result

    def test_transliterate_french_when_disabled(self) -> None:
        opts = ArabiziOptions(preserve_french=False)
        result = arabizi_to_arabic('merci', opts)
        assert 'merci' not in result

    def test_irregular_overrides(self) -> None:
        assert arabizi_to_arabic('slm') == 'سلام'
        assert arabizi_to_arabic('nchallah') == 'ان شاء الله'
        assert arabizi_to_arabic('hamdoulah') == 'الحمد لله'

    def test_standalone_numbers_preserved(self) -> None:
        result = arabizi_to_arabic('prix 4500 DA')
        assert '4500' in result

    def test_phone_numbers_preserved(self) -> None:
        result = arabizi_to_arabic('0550123456')
        assert result == '0550123456'

    def test_mixed_arabizi_and_arabic(self) -> None:
        result = arabizi_to_arabic('هادا hayel')
        assert result.startswith('هادا')

    def test_code_switching_sentence(self) -> None:
        result = arabizi_to_arabic('produit mli7 livraison rapide')
        assert 'produit' in result
        assert 'livraison' in result
        assert 'rapide' in result

    def test_french_suffix_heuristics(self) -> None:
        result = arabizi_to_arabic('information')
        assert result == 'information'

    def test_preserve_standalone_numbers_while_converting_digits(self) -> None:
        res_numbers = arabizi_to_arabic('Prix 2500 DA w livraison l 16')
        assert '2500' in res_numbers
        assert '16' in res_numbers

        res_digits = arabizi_to_arabic('2ana 9rib')
        assert res_digits == 'انا قريب'

    def test_preserve_french_words_containing_digraphs(self) -> None:
        words = [
            'achat', 'chambre', 'douche', 'marche', 'couleur',
            'bouton', 'retour', 'choix', 'chargeur', 'compte', 'boutique'
        ]
        for word in words:
            assert arabizi_to_arabic(word) == word, f'Expected {word} to be preserved'

    def test_empty_string(self) -> None:
        assert arabizi_to_arabic('') == ''


class TestTokenize:

    def test_arabic_text(self) -> None:
        result = tokenize('هادا المنتج هايل بزاف')
        assert len(result.tokens) >= 4

    def test_mixed_arabic_latin(self) -> None:
        result = tokenize('هادا produit مليح')
        assert len(result.tokens) >= 3

    def test_arabic_circumfix_negation(self) -> None:
        result = tokenize('مافهمتش الحاجة')
        assert len(result.negations) > 0
        assert result.negations[0].negated is True
        assert result.negations[0].root == 'فهمت'

    def test_arabizi_circumfix_negation(self) -> None:
        result = tokenize('mafhamtch hadik')
        assert len(result.negations) > 0
        assert result.negations[0].negated is True
        assert result.negations[0].root == 'fhamt'

    def test_punctuation_stripped(self) -> None:
        result = tokenize('واش هادا? مشي مليح!')
        for token in result.tokens:
            assert '?' not in token and '!' not in token


class TestRemoveStopwords:

    def test_remove_arabic_stopwords(self) -> None:
        result = remove_stopwords('هادا المنتج تاع هايل')
        assert 'هادا' not in result
        assert 'تاع' not in result
        assert 'هايل' in result

    def test_remove_arabizi_stopwords(self) -> None:
        result = remove_stopwords('had produit ta3 hayel')
        assert 'had' not in result
        assert 'ta3' not in result

    def test_empty_string(self) -> None:
        assert remove_stopwords('') == ''


class TestIsStopword:

    def test_arabic_stopwords(self) -> None:
        assert is_stopword('تاع')
        assert is_stopword('واش')
        assert is_stopword('هادا')

    def test_arabizi_stopwords(self) -> None:
        assert is_stopword('ta3')
        assert is_stopword('wesh')
        assert is_stopword('hada')

    def test_prefix_stopword_detection(self) -> None:
        assert is_stopword('بالزربة')
        assert remove_stopwords('المنتوج هايل بالزربة') == 'المنتوج هايل'

    def test_non_stopwords(self) -> None:
        assert not is_stopword('هايل')
        assert not is_stopword('منتج')


class TestAnalyzeSentiment:

    def test_positive_sentiment(self) -> None:
        result = analyze_sentiment('هايل')
        assert result.label == 'POSITIVE'
        assert result.score > 0
        assert 'هايل' in result.positive_tokens

    def test_negative_sentiment(self) -> None:
        result = analyze_sentiment('عيان')
        assert result.label == 'NEGATIVE'
        assert result.score < 0
        assert 'عيان' in result.negative_tokens

    def test_negation_inversion(self) -> None:
        result = analyze_sentiment('ماشي هايل')
        assert result.score < 0, f'Expected negative score, got {result.score}'
        assert result.negated is True

    def test_double_negation_inversion_to_positive(self) -> None:
        arabic_res = analyze_sentiment('ماشي عيان')
        assert arabic_res.label == 'POSITIVE'
        assert arabic_res.score > 0
        assert arabic_res.negated is True

        arabizi_res = analyze_sentiment('machi 3ayan')
        assert arabizi_res.label == 'POSITIVE'
        assert arabizi_res.score > 0
        assert arabizi_res.negated is True

    def test_arabic_prefix_sentiment(self) -> None:
        result = analyze_sentiment('المنتوج هايل')
        assert result.label == 'POSITIVE'
        assert result.score > 0

    def test_intensifier_scaling(self) -> None:
        plain = analyze_sentiment('هايل')
        intensified = analyze_sentiment('هايل بزاف')
        assert intensified.score >= plain.score, (
            f'Intensified {intensified.score} should be >= plain {plain.score}'
        )

    def test_mixed_sentiment(self) -> None:
        result = analyze_sentiment('هايل بصح غالي')
        assert result.label == 'MIXED'
        assert len(result.positive_tokens) > 0
        assert len(result.negative_tokens) > 0

    def test_arabizi_sentiment(self) -> None:
        result = analyze_sentiment('hayel')
        assert result.label == 'POSITIVE'

    def test_french_loanword_sentiment(self) -> None:
        result = analyze_sentiment('parfait')
        assert result.label == 'POSITIVE'
        assert result.score > 0

    def test_ecommerce_code_switching(self) -> None:
        result = analyze_sentiment('المنتج هايل merci')
        assert result.score > 0

    def test_ecommerce_with_price(self) -> None:
        result = analyze_sentiment('المنتج مليح prix 4500 DA')
        assert result.score > 0

    def test_empty_text_neutral(self) -> None:
        result = analyze_sentiment('')
        assert result.label == 'NEUTRAL'
        assert result.score == 0.0

    def test_no_sentiment_words(self) -> None:
        result = analyze_sentiment('المنتج وصل')
        assert result.label == 'NEUTRAL'


class TestEntities:

    def test_register_69_wilayas(self) -> None:
        wilayas = get_wilayas()
        assert len(wilayas) == 69

    def test_find_wilaya_by_code(self) -> None:
        alger = get_wilaya_by_code(16)
        assert alger is not None
        assert alger['name_fr'] == 'Alger'

        bousaada = get_wilaya_by_code(68)
        assert bousaada is not None
        assert bousaada['name_ar'] == 'بوسعادة'

        elabiodh = get_wilaya_by_code('69')
        assert elabiodh is not None
        assert elabiodh['name_fr'] == 'El Abiodh Sidi Cheikh'

    def test_extract_wilaya_entities(self) -> None:
        res1 = extract_entities('livraison l 16')
        assert any(w.code == 16 for w in res1.wilayas)

        res2 = extract_entities('حاب نشري في وهران و نبعث لسطيف')
        assert any(w.code == 31 for w in res2.wilayas)
        assert any(w.code == 19 for w in res2.wilayas)

        res3 = extract_entities('توصيل لبوسعادة و البهجة')
        assert any(w.code == 68 for w in res3.wilayas)
        assert any(w.code == 16 for w in res3.wilayas)

    def test_extract_payment_methods(self) -> None:
        text = 'نخلصك عبر baridimob او كاش عند الاستلام او بالذهبية'
        res = extract_entities(text)
        assert any(p.type == 'BARIDIMOB' for p in res.payments)
        assert any(p.type == 'COD' for p in res.payments)
        assert any(p.type == 'EDAHABIA' for p in res.payments)

    def test_extract_prices(self) -> None:
        text1 = 'السعر 4500 DA و التوصيل بـ 500 دج'
        res1 = extract_entities(text1)
        assert any(p.amount == 4500.0 for p in res1.prices)
        assert any(p.amount == 500.0 for p in res1.prices)

        text2 = 'سلعة شريتها بـ زوج ملاين و بقاتلي مية الف'
        res2 = extract_entities(text2)
        assert any(p.amount == 20000.0 for p in res2.prices)
        assert any(p.amount == 1000.0 for p in res2.prices)

        text3 = 'سومتها 3 mlayen و سلعة ثانية 5 ملاين'
        res3 = extract_entities(text3)
        assert any(p.amount == 30000.0 for p in res3.prices)
        assert any(p.amount == 50000.0 for p in res3.prices)

    def test_extract_delivery_companies_and_mode(self) -> None:
        text = 'ابعثهالي مع yalidine stop desk و خلاص كاش'
        res = extract_entities(text)
        assert any(d.company == 'YALIDINE' for d in res.deliveries)
        assert res.delivery_mode is not None
        assert res.delivery_mode.mode == 'STOP_DESK'

        text2 = 'livraison a domicile zr express'
        res2 = extract_entities(text2)
        assert any(d.company == 'ZR_EXPRESS' for d in res2.deliveries)
        assert res2.delivery_mode is not None
        assert res2.delivery_mode.mode == 'HOME_DELIVERY'

    def test_extract_algerian_phones(self) -> None:
        text = 'عيطلي في 0661234567 ولا +213 555 12 34 56'
        res = extract_entities(text)
        assert len(res.phones) == 2
        assert any(p.normalized == '0661234567' for p in res.phones)
        assert any(p.normalized == '0555123456' for p in res.phones)

    def test_resolve_algerian_communes(self) -> None:
        res1 = extract_entities('livrili l Rouiba svp')
        assert any(w.code == 16 and w.commune == 'Rouiba' for w in res1.wilayas)

        res2 = extract_entities('حاب نشري سلعة في العلمة')
        assert any(w.code == 19 and w.commune == 'العلمة' for w in res2.wilayas)

        res3 = extract_entities('livraison l عين الترك')
        assert any(w.code == 31 and w.commune == 'عين الترك' for w in res3.wilayas)

        res4 = extract_entities('rani f حاسي مسعود')
        assert any(w.code == 30 and w.commune == 'حاسي مسعود' for w in res4.wilayas)

    def test_compound_darja_prices(self) -> None:
        res1 = extract_entities('سومة هاذي زوج ملاين و خمسمية الف')
        assert any(p.amount == 25000 for p in res1.prices)

        res2 = extract_entities('chrit b 3 mlayen w 500 alf')
        assert any(p.amount == 35000 for p in res2.prices)

        res3 = extract_entities('حسابك زوج ملاين و خمسين الف')
        assert any(p.amount == 20500 for p in res3.prices)

        res4 = extract_entities('سعرها مليون و ميتين الف')
        assert any(p.amount == 12000 for p in res4.prices)


class TestIntent:

    def test_order_intent(self) -> None:
        res = identify_intent('سلام خاوتي حاب نكوموندي زوج حبات ابعثهالي للدار')
        assert res.intent == 'ORDER'
        assert res.confidence >= 0.7

    def test_price_inquiry_intent(self) -> None:
        res = identify_intent('بشحال هادي خاوة شحال السومة تاعها؟')
        assert res.intent == 'PRICE_INQUIRY'
        assert res.confidence >= 0.7

    def test_availability_inquiry_intent(self) -> None:
        res = identify_intent('سلام عليكم كاين منها هادي مازالت ديسبو عندكم؟')
        assert res.intent == 'AVAILABILITY_INQUIRY'
        assert res.confidence >= 0.7

    def test_delivery_inquiry_intent(self) -> None:
        res = identify_intent('شحال التوصيل لوهران و وقتاش تلحق؟')
        assert res.intent == 'DELIVERY_INQUIRY'
        assert res.confidence >= 0.7

    def test_complaint_intent(self) -> None:
        res = identify_intent('سلعة مكسرة ومفاتشة حشيتوهالي رجعولي دراهمي روتور')
        assert res.intent == 'COMPLAINT'
        assert res.confidence >= 0.7

    def test_greeting_intent(self) -> None:
        res = identify_intent('السلام عليكم واش راك خويا لعزيز')
        assert res.intent == 'GREETING'
        assert res.confidence >= 0.7

    def test_unknown_intent(self) -> None:
        res = identify_intent('طاولة خشبية زرقاء 123')
        assert res.intent == 'UNKNOWN'
        assert res.confidence == 0.0

    def test_inquiry_not_premature_order(self) -> None:
        # Inquiry verbs paired with delivery/price/availability inquiries must NOT classify as ORDER,
        # while concrete purchase verbs (كوموندي/نشري/commander/...) still win.
        assert identify_intent('حاب نعرف شحال التوصيل للدار').intent == 'DELIVERY_INQUIRY'
        assert identify_intent('نحتاج تفاصيل أكثر على الأسعار').intent == 'PRICE_INQUIRY'
        assert identify_intent('كيفاش نعرف وقتاش يوصل الطلب؟').intent == 'DELIVERY_INQUIRY'
        assert identify_intent('3afak 7ab n3ref chhal livraison l blida??').intent == 'DELIVERY_INQUIRY'
        # Strong purchase verbs stay ORDER even with an inquiry marker present
        assert identify_intent('حاب نكوموندي زوج حبات لوهران').intent == 'ORDER'
        assert identify_intent('7ab ncommander 2 hbat l wahran svp').intent == 'ORDER'


class TestAIAgent:

    def test_build_agent_context(self) -> None:
        msg = 'salam khoya rani baghi had lproduit b 2 mlayen l Constantine wla nversilk f baridimob? num ta3i 0770112233'
        ctx = build_agent_context(msg)
        assert any('قسنطينة' in w for w in ctx['grounded_facts']['wilayas'])
        assert any('20,000' in p for p in ctx['grounded_facts']['prices_dzd'])
        assert any('BaridiMob' in p for p in ctx['grounded_facts']['payments'])
        assert any('0770112233' in p for p in ctx['grounded_facts']['phones'])
        assert ctx['dialect']['region'] == 'WEST'
        assert ctx['intent']['intent'] == 'ORDER'
        assert 'طلب شراء' in ctx['intent']['guideline']

    def test_format_system_prompt(self) -> None:
        msg = 'khedma 3ayana w sil3a khorda 7chawhali'
        ctx = build_agent_context(msg)
        prompt = format_agent_system_prompt(ctx)
        assert 'NEGATIVE' in prompt
        assert 'COMPLAINT' in prompt
        assert 'Escalation Triggered' in prompt


class TestDialect:

    def test_western_dialect(self) -> None:
        res = detect_dialect('شوالا راك باغي خوية غايا درك؟')
        assert res.region == 'WEST'
        assert res.confidence > 0.6

    def test_eastern_dialect(self) -> None:
        res = detect_dialect('واشنهي هادا قداش يدير ياسر باهي')
        assert res.region == 'EAST'
        assert res.confidence > 0.6

    def test_central_dialect(self) -> None:
        res = detect_dialect('واشنو هكداك حوايج العاصمة دروك')
        assert res.region == 'CENTER'
        assert res.confidence > 0.6

    def test_general_dialect(self) -> None:
        res = detect_dialect('سلام عليكم شكرا')
        assert res.region == 'GENERAL_DARJA'


class TestTelecomOperators:

    def test_mobilis_detection(self) -> None:
        res = extract_entities('اتصل بي على 0661234567')
        assert len(res.phones) == 1
        ph = res.phones[0]
        assert ph.operator == 'MOBILIS'
        assert 'Mobilis' in ph.operator_label
        assert ph.formatted == '+213 661 23 45 67'
        assert ph.whatsapp_url == 'https://wa.me/213661234567'

    def test_djezzy_detection(self) -> None:
        res = extract_entities('mon numero 0770112233')
        assert len(res.phones) == 1
        ph = res.phones[0]
        assert ph.operator == 'DJEZZY'
        assert 'Djezzy' in ph.operator_label
        assert ph.whatsapp_url == 'https://wa.me/213770112233'

    def test_ooredoo_detection(self) -> None:
        res = extract_entities('0550998877')
        assert len(res.phones) == 1
        ph = res.phones[0]
        assert ph.operator == 'OOREDOO'
        assert 'Ooredoo' in ph.operator_label
        assert ph.whatsapp_url == 'https://wa.me/213550998877'

    def test_landline_algerie_telecom(self) -> None:
        res = extract_entities('fixe 021 23 45 67')
        assert len(res.phones) == 1
        ph = res.phones[0]
        assert ph.operator == 'ALGERIE_TELECOM'
        assert ph.whatsapp_url is None


class TestQuantitiesAndAttributes:

    def test_colloquial_arabic_quantities(self) -> None:
        quants = extract_quantities('حاب 2 حبات و 3 شكاير و دوزينة')
        assert len(quants) == 3
        assert quants[0].value == 2 and quants[0].unit == 'حبة'
        assert quants[1].value == 3 and quants[1].unit == 'شكارة'
        assert quants[2].value == 12 and quants[2].unit == 'دوزينة'

    def test_colloquial_arabizi_quantities(self) -> None:
        quants = extract_quantities('zouj hbat w tlata boites w douzina')
        assert len(quants) == 3
        assert quants[0].value == 2 and quants[0].unit == 'حبة'
        assert quants[1].value == 3 and quants[1].unit == 'باكية'
        assert quants[2].value == 12 and quants[2].unit == 'دوزينة'

    def test_product_attributes_colors_and_sizes(self) -> None:
        attrs = extract_product_attributes('بيجاما كحلة وبيضا مقاس XL وبونتير 42')
        assert any('كحل' in c for c in attrs.colors)
        assert any('بيض' in c for c in attrs.colors)
        assert 'XL' in attrs.sizes
        assert '42' in attrs.sizes


class TestEscalationDetection:

    def test_legal_threat_escalation(self) -> None:
        res = detect_escalation('نشكي بيكم للعدالة ولابوليس')
        assert res.needs_escalation is True
        assert res.urgency == 'CRITICAL'
        assert res.reason == 'LEGAL_THREAT'

    def test_angry_customer_escalation(self) -> None:
        res = detect_escalation('سراقين حشيتوهالي رجعولي دراهمي')
        assert res.needs_escalation is True
        assert res.urgency == 'HIGH'
        assert res.reason == 'ANGRY_CUSTOMER'

    def test_human_requested_escalation(self) -> None:
        res = detect_escalation('حاب نهدر مع بنادم عيطولي')
        assert res.needs_escalation is True
        assert res.urgency == 'HIGH'
        assert res.reason == 'HUMAN_REQUESTED'

    def test_no_escalation_on_normal_message(self) -> None:
        res = detect_escalation('سلام عليكم متوفر هذا الموديل؟')
        assert res.needs_escalation is False
        assert res.urgency == 'NONE'
        assert res.reason is None


class TestAgentContextWithEscalation:

    def test_agent_context_includes_new_features(self) -> None:
        msg = 'حاب 2 حبات كحلة مقاس XL لوهران 0661234567'
        ctx = build_agent_context(msg)
        assert 'escalation' in ctx
        assert ctx['escalation']['needs_escalation'] is False
        assert any('Mobilis' in p for p in ctx['grounded_facts']['phones'])
        assert any('2' in q and 'حبة' in q for q in ctx['grounded_facts']['quantities'])
        assert any('كحل' in c for c in ctx['grounded_facts']['product_attributes']['colors'])
        assert 'XL' in ctx['grounded_facts']['product_attributes']['sizes']

    def test_system_prompt_escalation_alert(self) -> None:
        msg = 'سراقين حشيتوهالي رجعولي دراهمي'
        ctx = build_agent_context(msg)
        prompt = format_agent_system_prompt(ctx)
        assert 'Escalation Triggered' in prompt
        assert 'ANGRY_CUSTOMER' in prompt


class TestDialectDataAndFewShot:

    def test_get_dialect_metadata(self) -> None:
        west_meta = get_dialect_metadata('WEST')
        assert 'الغرب' in west_meta['name_ar']
        assert len(west_meta['markers']) > 0

        east_meta = get_dialect_metadata('EAST')
        assert 'الشرق' in east_meta['name_ar']

        south_meta = get_dialect_metadata('SOUTH')
        assert 'الجنوب' in south_meta['name_ar']

    def test_get_few_shot_dialogues(self) -> None:
        west_dialogues = get_few_shot_dialogues('WEST', limit=2)
        assert len(west_dialogues) == 2
        assert all(d['region'] == 'WEST' for d in west_dialogues)

        east_dialogues = get_few_shot_dialogues('EAST', intent='ORDER', limit=2)
        assert len(east_dialogues) == 2
        assert any(d['intent'] == 'ORDER' for d in east_dialogues)

    def test_agent_context_includes_few_shots(self) -> None:
        msg = 'salam khoya kirak ghaya baghi nchri sberdina'
        ctx = build_agent_context(msg)
        assert 'few_shot_examples' in ctx
        assert len(ctx['few_shot_examples']) > 0
        prompt = format_agent_system_prompt(ctx)
        assert 'أمثلة واقعية لنبرة الرد' in prompt


class TestCulturalKnowledge:

    def test_cultural_data_loaded(self) -> None:
        cdata = get_cultural_data()
        assert len(cdata['proverbs']) >= 20
        assert len(cdata['memes_and_trends']) >= 10
        assert len(cdata['landmarks']) >= 10
        assert len(cdata['gastronomy']) >= 10

    def test_slang_data_loaded(self) -> None:
        sdata = get_slang_data()
        assert len(sdata['expressions']) >= 20

    def test_detect_proverbs_and_memes(self) -> None:
        text = 'الحجرة في بلاصتها ثقيلة وراك فاهم يا خويا'
        res = detect_cultural_references(text)
        assert res.has_cultural_reference is True
        assert any(p.canonical_name == 'الحجرة في بلاصتها ثقيلة' for p in res.proverbs)
        assert any(m.canonical_name == 'راك فاهم' for m in res.memes_and_trends)

    def test_detect_landmarks_and_gastronomy(self) -> None:
        text = 'حاب ناكل رشتة عاصمية وكرانتيكا حامية في باب الواد'
        res = detect_cultural_references(text)
        assert res.has_cultural_reference is True
        assert any('رشتة' in f.canonical_name for f in res.gastronomy)
        assert any('كرانتيكا' in f.canonical_name for f in res.gastronomy)
        assert any('باب الواد' in l.canonical_name for l in res.landmarks)

    def test_detect_slang(self) -> None:
        text = 'سلعتكم كابا أصلية وسلعة لوز ماشي خردة'
        res = detect_cultural_references(text)
        assert res.has_cultural_reference is True
        assert any('سلعة كابا' in s.canonical_name for s in res.slang_expressions)
        assert any('خردة' in s.canonical_name for s in res.slang_expressions)

    def test_agent_context_includes_cultural_section(self) -> None:
        text = 'طاح الحك وصاب غطاه، ابعثلي رشتة عاصمية لباب الواد'
        ctx = build_agent_context(text)
        assert 'cultural' in ctx
        assert ctx['cultural']['has_cultural_reference'] is True
        prompt = format_agent_system_prompt(ctx)
        assert 'إشارات ثقافية وشعبية' in prompt

    def test_openai_tool_definitions(self) -> None:
        tools = get_openai_tool_definitions()
        assert len(tools) == 27
        names = [t["function"]["name"] for t in tools]
        assert "search_algerian_knowledge_lake" in names
        assert "get_algerian_lake_stats" in names
        assert "extract_order_payload" in names
        assert "lookup_algerian_procedure" in names
        assert "find_algerian_services" in names
        assert "lookup_algerian_law" in names
        assert "get_wilaya_profile" in names
        assert "conjugate_darja_verb" in names
        assert "unified_algerian_query" in names
        assert "parse_algerian_message" in names
        assert "get_wilaya_details" in names
        assert "check_human_escalation" in names
        assert "detect_cultural_references" in names
        assert "respond_to_darja" in names
        assert "moderate_darja_text" in names
        assert "search_algerian_knowledge" in names
        assert "lookup_algerian_admin_guide" in names
        assert "estimate_algerian_shipping" in names
        assert "convert_algerian_currency" in names
        assert "analyze_algerian_society" in names
        assert "parse_algerian_rip_ccp" in names
        assert "get_algerian_holidays" in names
        assert "resolve_algerian_commune" in names
        assert "extract_algerian_ner" in names
        assert "analyze_emotion" in names
        assert "profile_code_switching" in names
        assert "transliterate_darja" in names


class TestAlgeriaGeo69Wilayas:

    def test_all_69_wilayas_loaded(self) -> None:
        wilayas = get_wilayas()
        assert len(wilayas) == 69
        assert wilayas[0]["code"] == 1
        assert wilayas[-1]["code"] == 69
        assert wilayas[-1]["name_ar"] == "الأبيض سيدي الشيخ"
        assert wilayas[-1]["name_fr"] == "El Abiodh Sidi Cheikh"

    def test_wilaya_59_aflou(self) -> None:
        w59 = get_wilaya_by_code(59)
        assert w59 is not None
        assert w59["name_ar"] == "أفلو"
        assert w59["name_fr"] == "Aflou"
        assert w59["era"] == 69
        assert len(w59["communes_sample"]) > 0

    def test_extract_entities_with_new_wilayas(self) -> None:
        text = "حاب توصيل لبلدية بريكة في باتنة أو لأفلو ولاية 59"
        res = extract_entities(text)
        codes = [w.code for w in res.wilayas]
        assert 59 in codes or 60 in codes or 5 in codes


class TestDialogueResponseEngine:

    def test_wach_ya_khoy_arabizi_reply(self) -> None:
        res = respond_to_darja("wach ya khoy")
        assert "cv" in res.reply.lower() or "hamdoulah" in res.reply.lower()
        assert res.script == "arabizi"
        assert res.intent == "WELLBEING_INQUIRY"

    def test_wach_rak_arabic_reply(self) -> None:
        res = respond_to_darja("واش يا خويا واش راك")
        assert res.script == "arabic"
        assert "الحمد لله" in res.reply or "لاباس" in res.reply

    def test_salam_alaykom_greeting(self) -> None:
        res = respond_to_darja("salam alaykom khoya")
        assert "wa alaykom" in res.reply.lower()

    def test_merchant_persona(self) -> None:
        res = respond_to_darja("wach ya khoy", persona="merchant")
        assert "boutique" in res.reply.lower() or "sel3a" in res.reply.lower() or "cv" in res.reply.lower()


class TestProfanityAndModeration:

    def test_detect_profanity_street_insult(self) -> None:
        res = detect_profanity("يا حمار راك غالط")
        assert res.is_profane is True
        assert res.severity in ("low", "medium")
        assert any(m.term == "hmar" for m in res.matches)

    def test_detect_profanity_arabizi_slur(self) -> None:
        res = detect_profanity("nik mok ya weld l9ahba")
        assert res.is_profane is True
        assert res.severity == "high"

    def test_censor_profanity(self) -> None:
        censored = censor_profanity("يا حمار ما تعيطش")
        assert "حمار" not in censored
        assert "***" in censored

    def test_clean_text_is_not_profane(self) -> None:
        res = detect_profanity("سلعة بزاف شابة يعطيكم الصحة نزيد نكوموندي")
        assert res.is_profane is False
        assert res.severity == "none"
        assert is_profane("سلعة بزاف شابة") is False


class TestMemesAndFrancoDarja:

    def test_detect_viral_memes(self) -> None:
        from darja_nlp.cultural import detect_memes
        text = "قالو فاك يا حشيشة و زوخ وطير و وان تو ثري فيفا لالجيري"
        memes = detect_memes(text)
        assert len(memes) >= 2
        phrases = [m.canonical_name for m in memes]
        assert "فاك يا حشيشة" in phrases or "زوخ وطير" in phrases

    def test_detect_franco_darja_loanwords(self) -> None:
        from darja_nlp.cultural import detect_franco_darja
        text = "حاب نكوموندي هاد السبردينة كابا ديسبو وبوانتير 42"
        matches = detect_franco_darja(text)
        assert len(matches) >= 3
        origins = [m["fr_origin"] for m in matches]
        assert "commander" in origins
        assert "disponible" in origins
        assert "cabas" in origins


class TestSentimentV2AndML:

    def test_multiword_lexicon_phrases(self) -> None:
        pos = analyze_sentiment("ما شاء الله خدمة متقونة يعطيكم الصحة")
        assert pos.label == "POSITIVE"
        assert pos.score > 0.5
        neg = analyze_sentiment("الله لا تربحك يا حقار")
        assert neg.label == "NEGATIVE"
        assert neg.score < -0.5

    def test_ml_fallback_on_unseen_arabizi(self) -> None:
        res = analyze_sentiment("Thbliiii bravo souade")
        assert res.label == "POSITIVE"
        assert res.score > 0
        assert res.method in ("ml", "hybrid")
        assert res.probabilities is not None

    def test_ml_and_lexicon_modes(self) -> None:
        ml_only = analyze_sentiment("حتى السعودية قاتلكم ماكمش عرب اتفوووو", mode="ml")
        assert ml_only.label == "NEGATIVE"
        assert ml_only.method == "ml"

        lex_only = analyze_sentiment("ماشي عيان", mode="lexicon")
        assert lex_only.label == "POSITIVE"
        assert lex_only.method == "lexicon"


class TestDialectAndEntitiesV2:

    def test_merged_dialects_json_markers(self) -> None:
        east = detect_dialect("جيبلي السنارية و المصلحة من فضلك")
        assert east.region == "EAST"
        west = detect_dialect("ڨارعلي عند الشرجم في تلمسان")
        assert west.region == "WEST"

    def test_doro_and_melyoun_prices(self) -> None:
        res1 = extract_entities("زيدني 50 دورو ولا مية دورو")
        amounts1 = [p.amount for p in res1.prices]
        assert 250.0 in amounts1
        assert 500.0 in amounts1

        res2 = extract_entities("pc gamer 15 melyoun")
        assert any(p.amount == 150000.0 for p in res2.prices)


class TestDialogueKBRetrieval:

    def test_intent_fallback_no_crash(self) -> None:
        res = respond_to_darja("شحال السومة تاع السبردينة؟", strategy="rules")
        assert res.intent in ("PRICE_INQUIRY", "DELIVERY_INQUIRY")
        assert len(res.reply) > 0

    def test_kb_retrieval_from_real_corpora(self) -> None:
        res = respond_to_darja("Khoya, had sabat chhal mellekher? Ghali chwiya.", strategy="retrieval")
        assert res.source == "kb_retrieval"
        assert len(res.reply) > 10
        assert res.confidence >= 0.7

    def test_vary_and_custom_rules(self) -> None:
        custom = [{
            "intent": "HOURS",
            "patterns_arabizi": ["wa9tech taftah"],
            "patterns_arabic": ["وقتاش تفتحو"],
            "responses_arabizi": ["Naftahou kol youm men 9h l 21h!"],
            "responses_arabic": ["نفتحو كل يوم من 9 صباحاً لـ 9 ليلاً!"],
        }]
        res = respond_to_darja("وقتاش تفتحو خويا؟", custom_rules=custom)
        assert res.intent == "HOURS"
        assert res.source == "custom_rule"


class TestDarjaPipelineUnified:

    def test_analyze_shortcut_and_to_dict(self) -> None:
        from darja_nlp import analyze
        report = analyze("salam kho hab nchri 2 hbat noir l wahran 0661234567")
        assert report.intent is not None and report.intent.intent == "ORDER"
        assert report.dialect is not None and report.dialect.region in ("WEST", "GENERAL_DARJA")
        assert report.entities is not None and any(w.code == 31 for w in report.entities.wilayas)
        d = report.to_dict()
        assert d["raw_text"].startswith("salam")
        assert "sentiment" in d and "entities" in d

    def test_custom_pipeline_configuration(self) -> None:
        from darja_nlp import DarjaPipeline
        nlp = DarjaPipeline(store_name="DzShop", persona="merchant")
        nlp.extend_lexicon(positive={"ممتازجدا": 0.95}, negative={"كارثي": -0.9})
        nlp.add_stopwords(["كلمةزايدة"])
        nlp.add_profanity(["منبوذ"])

        assert nlp.moderate("انت منبوذ").is_profane is True
        cleaned = nlp.clean("المنتج تاع كلمةزايدة ممتازجدا")
        assert "كلمةزايدة" not in cleaned
        batch = nlp.analyze_batch(["wach ya khoy", "سلعة ممتازجدا"])
        assert len(batch) == 2
        assert batch[1].sentiment is not None and batch[1].sentiment.label == "POSITIVE"


class TestDarjaClassifier:

    def test_fit_predict_evaluate_and_json_roundtrip(self) -> None:
        from darja_nlp import DarjaClassifier
        texts = [
            "سلام حاب نكوموندي حبة لوهران", "ابعثلي زوج حبات للجزائر", "راني باغي نشري",
            "شحال السومة تاعها", "بشحال يدير هذا", "شحال بري تاعو",
            "سلعة مكسرة رجعولي دراهمي", "خردة وحشيتوهالي", "ما وصلتش روتور",
        ]
        labels = ["ORDER", "ORDER", "ORDER", "PRICE", "PRICE", "PRICE", "COMPLAINT", "COMPLAINT", "COMPLAINT"]
        clf = DarjaClassifier().fit(texts, labels)
        pred = clf.predict("شحال السومة لوهران")
        assert pred.label in ("PRICE", "ORDER")
        assert abs(sum(pred.probabilities.values()) - 1.0) < 0.02

        metrics = clf.evaluate(texts, labels)
        assert metrics.accuracy >= 0.85

        clf.partial_fit(["حاب نحجز وحدة لسطيف"], ["ORDER"])
        restored = DarjaClassifier.from_dict(clf.to_dict())
        assert restored.predict("حشيتوهالي خردة").label == "COMPLAINT"


class TestDarjaChatSession:

    def test_multi_turn_slot_filling_and_confirmation(self) -> None:
        from darja_nlp import DarjaChat
        chat = DarjaChat(store_name="DzStore", persona="merchant")

        t1 = chat.send("salam kho hab nchri 2 hbat noir XL")
        assert t1.ready_to_confirm is False
        assert "wilaya" in t1.missing_slots and "phone" in t1.missing_slots

        t2 = chat.send("l wahran")
        assert t2.ready_to_confirm is False
        assert t2.missing_slots == ["phone"]
        assert any(w["code"] == 31 for w in t2.extracted_slots["wilayas"])

        t3 = chat.send("0661234567")
        assert t3.ready_to_confirm is True
        assert t3.missing_slots == []
        assert t3.intent == "ORDER_CONFIRMED"
        assert "0661234567" in t3.reply

        chat.reset()
        assert len(chat.history) == 0


class TestHTTPServerIntegration:

    def test_server_endpoints_and_fixes(self) -> None:
        import json
        import threading
        import urllib.request
        from http.server import HTTPServer
        from darja_nlp.server import DarjaRequestHandler

        httpd = HTTPServer(("127.0.0.1", 0), DarjaRequestHandler)
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/wilayas/16", timeout=5) as resp:
                w16 = json.loads(resp.read().decode("utf-8"))
                assert w16["code"] == 16 and w16["name_fr"] == "Alger"

            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/analyze",
                data=json.dumps({"text": "حاب نكوموندي لسطيف بسومة 2000 دج 0661234567"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                assert body["intent"]["intent"] == "ORDER"
                assert any(w["code"] == 19 for w in body["entities"]["wilayas"])
        finally:
            httpd.shutdown()
            httpd.server_close()
class TestDarjaAIAgentAndMCP:

    def test_execute_agent_tools_and_offline_agent(self) -> None:
        from darja_nlp import DarjaAIAgent, execute_agent_tool

        parsed = execute_agent_tool("parse_algerian_message", {"text": "hab nchri b 500 doro aflou 0661234567"})
        assert any(w["code"] == 59 for w in parsed["wilayas"])
        assert any(p["amount"] == 2500.0 for p in parsed["prices_dzd"])

        wil = execute_agent_tool("get_wilaya_details", {"code": 59})
        assert wil["name_fr"] == "Aflou"

        analyzed = execute_agent_tool("analyze_darja_message", {"text": "wach ya khoy"})
        assert "reply" in analyzed and "sentiment" in analyzed

        bot = DarjaAIAgent(store_name="DzTest")
        r1 = bot.ask("hab nchri 2 hbat noir l aflou")
        assert r1.provider == "offline"
        assert r1.ready_to_confirm is False
        assert "phone" in r1.missing_slots

        r2 = bot.ask("0661234567")
        assert r2.ready_to_confirm is True
        assert r2.intent == "ORDER_CONFIRMED"
        assert "mcpServers" in DarjaAIAgent.get_mcp_config()

    def test_mcp_jsonrpc_lifecycle(self) -> None:
        import json
        from darja_nlp import handle_mcp_message

        init_resp = handle_mcp_message({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        assert init_resp is not None
        assert init_resp["result"]["serverInfo"]["name"] == "darja-nlp-kit"

        notif_resp = handle_mcp_message({"jsonrpc": "2.0", "method": "notifications/initialized"})
        assert notif_resp is None

        list_resp = handle_mcp_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        assert list_resp is not None
        tool_names = [t["name"] for t in list_resp["result"]["tools"]]
        assert "analyze_darja_message" in tool_names
        assert "parse_algerian_message" in tool_names

        call_resp = handle_mcp_message({
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "get_wilaya_details", "arguments": {"code": 16}},
        })
        assert call_resp is not None and call_resp["result"]["isError"] is False
        payload = json.loads(call_resp["result"]["content"][0]["text"])
        assert payload["name_fr"] == "Alger"


class TestHybridRAGAndDZTools:

    def test_rag_arabic_arabizi_and_custom_docs(self) -> None:
        from darja_nlp import DarjaRAG, RAGDocument, search_algerian_knowledge

        hits_az = search_algerian_knowledge("kifach ndir carte auto entrepreneur anae", top_k=2)
        assert hits_az and hits_az[0].doc_id == "dz_admin_auto_entrepreneur"

        hits_ar = search_algerian_knowledge("تحويل الدراهم في بريدي موب برقم RIP", top_k=2)
        assert hits_ar and hits_ar[0].doc_id == "dz_finance_baridimob"

        custom_rag = DarjaRAG()
        custom_rag.add_document(RAGDocument(
            doc_id="store_warranty",
            title="ضمان المتجر الجزائري",
            content="المتجر يقدم ضمان عام كامل على جميع الهواتف مع استبدال مجاني.",
            category="store_policy",
            keywords=["garantie", "ضمان", "استبدال"],
        ))
        res = custom_rag.query("garantie هاتف", top_k=1)
        assert res and res[0].doc_id == "store_warranty"

    def test_shipping_currency_admin_and_agent_grounding(self) -> None:
        from darja_nlp import (
            DarjaAIAgent,
            build_agent_context,
            convert_algerian_currency,
            estimate_algerian_shipping,
            execute_agent_tool,
            lookup_algerian_admin_guide,
            resolve_wilaya,
        )

        assert resolve_wilaya("أفلو")["code"] == 59  # type: ignore[index]
        ship_home = estimate_algerian_shipping(to_wilaya=59, from_wilaya=16, mode="home")
        ship_desk = estimate_algerian_shipping(to_wilaya=59, from_wilaya=16, mode="stop_desk")
        assert ship_home["estimated_price_dzd"] > ship_desk["estimated_price_dzd"]
        assert ship_home["to_wilaya"]["code"] == 59

        conv = convert_algerian_currency("500 دورو")
        assert conv["dzd"] == 2500 and conv["centimes"] == 250000 and conv["doro"] == 500

        guide = lookup_algerian_admin_guide("جواز السفر البيومتري باسبور")
        assert guide["count"] >= 1 and guide["results"][0]["id"] == "dz_admin_passport"

        ctx = build_agent_context("500 دورو شحال تساوي؟ وشحال التوصيل لأفلو 59 ستوب ديسك؟")
        assert ctx["grounded_facts"]["currency_conversions"]
        assert ctx["grounded_facts"]["shipping_estimates"]

        tool_curr = execute_agent_tool("convert_algerian_currency", {"amount_or_text": "2 مليون"})
        assert tool_curr["dzd"] == 20000

        bot = DarjaAIAgent(provider="offline")
        r_curr = bot.ask("500 دورو شحال تساوي بالدينار؟")
        assert "2,500" in r_curr.reply
        assert "convert_algerian_currency" in r_curr.tool_calls_executed

        r_rag = bot.ask("كيفاش ندير بطاقة المقاول الذاتي auto entrepreneur؟")
        assert "المقاول الذاتي" in r_rag.reply
        assert "search_algerian_knowledge" in r_rag.tool_calls_executed

    def test_new_server_endpoints_and_benchmark_suite(self) -> None:
        import json
        import threading
        import urllib.request
        from http.server import HTTPServer
        from darja_nlp.benchmark import run_core_nlp_benchmark, run_rag_and_tools_benchmark
        from darja_nlp.server import DarjaRequestHandler

        httpd = HTTPServer(("127.0.0.1", 0), DarjaRequestHandler)
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            for endpoint, payload, check_fn in [
                ("/api/rag", {"query": "baridimob rip"}, lambda d: d["count"] >= 1 and d["results"][0]["id"] == "dz_finance_baridimob"),
                ("/api/tools/shipping", {"to_wilaya": 68, "mode": "stop_desk"}, lambda d: d["to_wilaya"]["code"] == 68 and d["estimated_price_dzd"] > 0),
                ("/api/tools/currency", {"amount_or_text": "500 دورو"}, lambda d: d["dzd"] == 2500),
                ("/api/tools/admin", {"query": "السجل التجاري CNRC"}, lambda d: d["results"][0]["id"] == "dz_admin_cnrc_ecommerce"),
            ]:
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}{endpoint}",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                    assert check_fn(body), f"Check failed for {endpoint}: {body}"
        finally:
            httpd.shutdown()
            httpd.server_close()
    def test_streaming_corpus_cleaner_filters(self) -> None:
        sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
        from build_clean_algerian_corpus import (
            _load_extra_algerian_markers,
            chunk_long_text,
            evaluate_algerian_text,
            sanitize_text,
            text_hash64,
        )

        ar_m, lat_m = _load_extra_algerian_markers()
        ok_dz, _, meta_dz = evaluate_algerian_text(
            sanitize_text("واش خويا راني حاب نكوموندي هاد السلعة لولاية وهران"), ar_m, lat_m
        )
        assert ok_dz and meta_dz["tier"] == "gold"

        ok_it, reason_it, _ = evaluate_algerian_text(
            sanitize_text("Una delle cose più belle sentire il Coran"), ar_m, lat_m
        )
        assert not ok_it and reason_it == "non_algerian_latin"

        ok_ma, reason_ma, _ = evaluate_algerian_text(
            sanitize_text("واخا خويا دابا عافاك كايدير هادشي مزيان"), ar_m, lat_m
        )
        assert not ok_ma and reason_ma == "foreign_arabic_dialect"

        assert sanitize_text("سومة 4000 دج بزاااااف") == "سومة 4000 دج بزااف"
        chunks = list(chunk_long_text("واش خويا رانا هنا. " * 60, min_chars=100, max_chars=250))
        assert len(chunks) >= 3 and all(len(c) <= 250 for c in chunks)
        assert text_hash64("سلام   خويا") == text_hash64("سلام خويا")


class TestAlgerianSocietyAndOpenPacks:

    def test_tamazight_institutions_universities_clubs_and_holidays(self) -> None:
        from darja_nlp import (
            analyze_algerian_society,
            detect_tamazight_terms,
            extract_society_entities,
            get_algerian_holidays,
            parse_algerian_rip_ccp,
        )

        tam = detect_tamazight_terms("Azul خويا tanemmirt على تويزة في تيزي")
        terms_ar = {t.term for t in tam}
        assert {"أزول", "ثانميرث", "تويزة", "تيزي"}.issubset(terms_ar)

        ents = extract_society_entities("راني نقرا في باب الزوار USTHB ونشجع USMA ونسقسي على CNAS و AADL")
        assert any(e.code == "USTHB" for e in ents["universities"])
        assert any(e.code == "USMA" for e in ents["football_clubs"])
        assert {"CNAS", "AADL"}.issubset({e.code for e in ents["institutions"]})

        rip = parse_algerian_rip_ccp("RIP: 00799999001234567891 و CCP 987654 clé 12 عطيني كود التفعيل OTP بريدي موب", mask=True)
        assert rip["scam_warning"] is True
        assert len(rip["accounts"]) == 2
        assert rip["accounts"][0].is_algerie_poste_rip is True
        assert "******" in rip["accounts"][0].masked
        assert rip["accounts"][1].kind == "CCP" and rip["accounts"][1].key == "12"

        hol_jul = get_algerian_holidays(7, 5)
        assert hol_jul["matched_fixed_holiday"]["name_ar"] == "عيد الاستقلال والشباب"
        hol_yan = get_algerian_holidays(1, 12)
        assert "يناير" in hol_yan["matched_fixed_holiday"]["name_ar"]
        assert len(hol_yan["lunar_holidays_info"]) >= 4

        soc = analyze_algerian_society("أزول خويا، جامعة بجاية وعيد الاستقلال في بريد الجزائر RIP 00799999001234567891", mask_postal=True)
        assert soc.has_society_signals is True
        assert "أمازيغية:" in soc.summary

    def test_society_agent_tools_http_endpoints_and_open_pack_importer(self) -> None:
        import json
        import tempfile
        import threading
        import urllib.request
        from http.server import HTTPServer
        from darja_nlp import DarjaAIAgent, DarjaRAG, build_agent_context, execute_agent_tool, format_agent_system_prompt
        from darja_nlp.server import DarjaRequestHandler

        ctx = build_agent_context("Azul خويا ابعثلي OTP تاع بريدي موب RIP 00799999001234567891")
        assert ctx["society"]["has_society_signals"] is True
        assert ctx["society"]["scam_warning"] is True
        prompt = format_agent_system_prompt(ctx)
        assert "إشارات المجتمع الجزائري والبريد والأمازيغية" in prompt
        assert "OTP" in prompt

        bot = DarjaAIAgent(provider="offline")
        reply = bot.ask("ابعثلي كود التفعيل OTP تاع بريدي موب")
        assert "OTP" in reply.reply and "parse_algerian_rip_ccp" in reply.tool_calls_executed

        t_soc = execute_agent_tool("analyze_algerian_society", {"text": "شبيبة القبائل JSK و CNAS"})
        assert t_soc["has_society_signals"] is True
        t_rip = execute_agent_tool("parse_algerian_rip_ccp", {"text": "00799999001234567891", "mask": True})
        assert "******" in t_rip["accounts"][0]["masked"]
        t_hol = execute_agent_tool("get_algerian_holidays", {"month": 11, "day": 1})
        assert t_hol["matched_fixed_holiday"]["day"] == 1
        t_com = execute_agent_tool("resolve_algerian_commune", {"query": "16008"})
        assert t_com["wilaya_code"] == 16 and t_com["commune_name_fr"] == "Bab El Oued"

        httpd = HTTPServer(("127.0.0.1", 0), DarjaRequestHandler)
        port = httpd.server_address[1]
        th = threading.Thread(target=httpd.serve_forever, daemon=True)
        th.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/holidays?month=7&day=5", timeout=5) as resp:
                h_body = json.loads(resp.read().decode("utf-8"))
                assert h_body["matched_fixed_holiday"]["month"] == 7

            for endpoint, payload, fn in [
                ("/api/society", {"text": "جامعة باب الزوار USTHB"}, lambda d: len(d["universities"]) == 1),
                ("/api/tools/rip", {"text": "00799999001234567891 otp baridimob", "mask": True}, lambda d: d["scam_warning"] is True and len(d["accounts"]) == 1),
                ("/api/tools/commune", {"query": "باب الوادي"}, lambda d: d["wilaya_code"] == 16 and d["postal_code"] == "16008"),
            ]:
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}{endpoint}",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                    assert fn(body), f"Failed {endpoint}: {body}"
        finally:
            httpd.shutdown()
            httpd.server_close()
    def test_communes_and_postal_resolution(self) -> None:
        from darja_nlp import (
            all_communes,
            get_communes_by_wilaya,
            resolve_commune,
            resolve_postal_code,
            extract_communes,
            resolve_algerian_commune,
            resolve_wilaya,
            extract_entities,
        )

        comms = all_communes()
        assert len(comms) == 1541
        assert len({c.wilaya_code for c in comms}) == 69
        assert len(get_communes_by_wilaya(16)) == 57

        # Resolve by Arabic name, French/ASCII name, and Algerie Poste postal code
        ar = resolve_commune("باب الوادي")
        assert ar is not None and ar.wilaya_code == 16 and ar.postal_code == "16008"
        fr = resolve_commune("Tizi Ouzou")
        assert fr is not None and fr.wilaya_code == 15
        pc = resolve_postal_code("31019")
        assert pc is not None and pc.wilaya_code == 31 and pc.name_fr == "Mers El Kebir"

        # resolve_algerian_commune tool (unified snake_case payload)
        tool = resolve_algerian_commune("باب الوادي")
        assert tool["commune_name_fr"] == "Bab El Oued"
        assert tool["wilaya_code"] == 16 and tool["postal_code"] == "16008"
        assert resolve_algerian_commune("garbagexyz123").get("error")

        # resolve_wilaya by commune name and postal code
        assert resolve_wilaya("باب الوادي")["code"] == 16
        assert resolve_wilaya("31019")["code"] == 31

        # Free-text extraction: exact commune, no nested false-positive wilaya
        ex = extract_communes("commande livraison vers Bab El Oued avec Yalidine")
        codes = {c.wilaya_code for c in ex}
        assert 16 in codes and 39 not in codes  # 'El Oued' must NOT shadow 'Bab El Oued'

        # Entity extraction resolves a full commune -> wilaya WITHOUT nested false positives
        ent = extract_entities("commande livraison vers Bab El Oued avec Yalidine")
        ent_codes = [w.code for w in ent.wilayas]
        assert 16 in ent_codes and 39 not in ent_codes

    def test_rag_auto_loads_optional_packs_gracefully(self) -> None:
        from darja_nlp import DarjaRAG
        # Clean CI has no data/packs/ -> from_default_kb still works and indexes core docs
        rag = DarjaRAG.from_default_kb()
        assert isinstance(rag._loaded_optional_packs, int)
        assert len(rag.documents) >= 27
        assert len(rag.query("كيفاش نخرج جواز السفر البيومتري", top_k=3)) >= 1
        # add_kb_file on a missing path is a graceful no-op
        assert rag.add_kb_file(Path("/nonexistent/pack_absent_kb.json")) == 0

    def test_sentiment_v3_and_non_commerce_order_guard(self) -> None:
        from darja_nlp import DarjaAIAgent, DarjaChat, analyze_sentiment

        # Non-commerce RAG inquiry starting with 'ابعثلي' should NOT fall into ORDER_SLOT_FILLING
        bot = DarjaAIAgent(provider="offline")
        rag_reply = bot.ask("ابعثلي خطوات استخراج جواز السفر البيومتري باسبور")
        assert rag_reply.intent != "ORDER_SLOT_FILLING"
        assert "search_algerian_knowledge" in rag_reply.tool_calls_executed
        assert bot.chat_session.active_intent == "UNKNOWN"

        # Non-merchant DarjaChat should not enter order slot-filling
        casual_chat = DarjaChat(persona="casual")
        c_turn = casual_chat.send("ابعثلي الميساج")
        assert c_turn.intent != "ORDER_SLOT_FILLING"

        # Sentiment v3 TF-IDF LogReg + calibrated hybrid fusion
        ml_pos = analyze_sentiment("خدمة هايلة بزاف يعطيكم الصحة 👍", mode="ml")
        assert ml_pos.label == "POSITIVE" and ml_pos.probabilities is not None
        hyb_neg = analyze_sentiment("ماشي هايل خلاص الخدمة ناقصة", mode="hybrid")
        assert hyb_neg.score < 0 and hyb_neg.negated is True

    def test_dzcrowd_collection_privacy_voting_exports_and_http(self) -> None:
        import json
        import tempfile
        import threading
        import urllib.request
        from http.server import HTTPServer
        from darja_nlp import DarjaCrowdStore, DarjaRAG
        from darja_nlp.server import DarjaRequestHandler

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            db_path = td_path / "test_crowd.db"
            store = DarjaCrowdStore(db_path=db_path, verify_threshold=2)

            # 1. Consent gate
            no_consent = store.submit(category="dialect_phrase", text="راني جاي", consent=False)
            assert no_consent.accepted is False

            # 2. Profanity gate
            prof = store.submit(category="dialect_phrase", text="يا كلب يا حمار", consent=True)
            assert prof.accepted is False

            # 3. PII redaction + auto-wilaya resolution + dedup
            ok1 = store.submit(
                category="admin_real_life",
                text="لتجديد بطاقة الشفاء في باب الوادي اتصل على 0661234567 أو RIP 00799999001234567891",
                meaning="احضر شهادة العمل ونسخة من بطاقة التعريف البيومترية",
                consent=True,
            )
            assert ok1.accepted is True and ok1.id is not None
            assert ok1.status == "pending"
            assert ok1.pii_redacted_count >= 2
            assert "0661234567" not in ok1.sanitized_text
            assert "00799999001234567891" not in ok1.sanitized_text
            assert ok1.wilaya_code == 16

            # Duplicate check
            dup = store.submit(
                category="admin_real_life",
                text="لتجديد بطاقة الشفاء في باب الوادي اتصل على 0661234567 أو RIP 00799999001234567891",
                meaning="تكرار",
                consent=True,
            )
            assert dup.accepted is False

            # 4. Peer voting (prevent double voting + promote pending -> verified at +2)
            assert len(store.list_next_pending(limit=5)) == 1
            v1 = store.vote(ok1.id, "up", voter_id="u1")
            assert v1["status"] == "pending"
            v_dup = store.vote(ok1.id, "up", voter_id="u1")
            assert "error" in v_dup
            v2 = store.vote(ok1.id, "up", voter_id="u2")
            assert v2["status"] == "verified"

            # 5. Export RAG pack & SFT JSONL and verify DarjaRAG can ingest it
            rag_path = td_path / "pack_crowd_verified_kb.json"
            sft_path = td_path / "crowd_sft_train.jsonl"
            rag_pack = store.export_verified_rag_pack(rag_path)
            sft_rows = store.export_verified_sft_jsonl(sft_path)
            assert rag_pack["count"] == 1 and len(sft_rows) == 1
            assert sft_path.exists()

            rag = DarjaRAG()
            assert rag.add_kb_file(rag_path) == 1
            assert len(rag.query("تجديد بطاقة الشفاء باب الوادي", top_k=1)) == 1

            # 6. HTTP /crowd UI & /api/crowd/* integration
            httpd = HTTPServer(("127.0.0.1", 0), DarjaRequestHandler)
            httpd.crowd_store = store  # type: ignore[attr-defined]
            port = httpd.server_address[1]
            th = threading.Thread(target=httpd.serve_forever, daemon=True)
            th.start()
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/crowd", timeout=5) as resp:
                    html = resp.read().decode("utf-8")
                    assert "تحدي دزاير" in html and "game-stage" in html

                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/crowd/game-deck?limit=5", timeout=5) as resp:
                    deck_json = json.loads(resp.read().decode("utf-8"))
                    assert len(deck_json["deck"]) == 5

                b_req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/crowd/battle-vote",
                    data=json.dumps({
                        "quest_id": "ab_test_1",
                        "prompt": "شحال توصّل لباب الوادي؟",
                        "option_a": "ولاية الوادي",
                        "option_b": "باب الوادي، الجزائر العاصمة 16",
                        "choice": "b",
                        "wilaya_code": 16,
                        "voter_id": "player_1",
                    }).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(b_req, timeout=5) as resp:
                    b_json = json.loads(resp.read().decode("utf-8"))
                    assert b_json["accepted"] is True and b_json["xp_earned"] == 10

                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/crowd/export?format=dpo", timeout=5) as resp:
                    dpo_lines = [l for l in resp.read().decode("utf-8").splitlines() if l.strip()]
                    assert len(dpo_lines) == 1
                    assert json.loads(dpo_lines[0])["chosen"] == "باب الوادي، الجزائر العاصمة 16"

                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/crowd/submit",
                    data=json.dumps({
                        "category": "dialect_phrase",
                        "text": "كيراك غاية خويا",
                        "meaning": "كيف حالك هل أنت بخير يا أخي",
                        "wilaya_code": 31,
                        "consent": True,
                    }).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    sub_json = json.loads(resp.read().decode("utf-8"))
                    assert sub_json["accepted"] is True and sub_json["wilaya_code"] == 31

                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/crowd/stats", timeout=5) as resp:
                    st = json.loads(resp.read().decode("utf-8"))
                    assert st["total"] == 2 and st["verified"] == 1 and st["wilayas_covered"] == 2 and st["preferences_count"] == 1
            finally:
                httpd.shutdown()
                httpd.server_close()


class TestV4InnovationsAndParity:

    def test_darja_phonex_cross_script_and_fuzzy(self) -> None:
        assert darja_phonetic_key("بزاف") == darja_phonetic_key("bezzaf")
        assert darja_similarity("بزاف", "bezzaf") >= 0.85
        assert darja_similarity("babl ouad", "bab el oued") >= 0.70
        assert damerau_levenshtein("bab", "bba") == 1
        m = fuzzy_match_term("babl ouad", ["Oran", "Bab El Oued", "Setif"], threshold=0.7)
        assert m is not None and m.candidate == "Bab El Oued" and m.score >= 0.7

    def test_code_switching_profiler(self) -> None:
        mixed = profile_code_switching("salam khouya svp livrer l oran")
        assert mixed.is_code_switched is True
        assert mixed.code_switch_index > 0.0
        assert len(mixed.switch_points) >= 1
        assert mixed.language_counts.get("FRENCH", 0) >= 2
        tam = profile_code_switching("Azul fellawen خويا اليوم الخدمة هايلة")
        assert tam.matrix_language == "ARABIC" and tam.language_counts.get("TAMAZIGHT", 0) >= 1
        fr_only = profile_code_switching("bonjour livraison rapide pour alger svp")
        assert fr_only.matrix_language == "FRENCH" and fr_only.is_code_switched is False

    def test_bidirectional_arabic_to_arabizi(self) -> None:
        out1 = arabic_to_arabizi("ان شاء الله خير خويا")
        assert "nchallah" in out1.lower()
        assert not any("\u0600" <= c <= "\u06FF" for c in out1)
        out2 = arabic_to_arabizi("قداش بزاف مليح")
        assert "9dach" in out2.lower() and "bezzaf" in out2.lower() and "mli7" in out2.lower()

    def test_ner_10_classes_and_pii_redaction(self) -> None:
        txt = (
            "السيد كريم منصوري من باب الوادي رقم 0661234567 طلب شقة F3 بسعر 2 مليار "
            "بموجب المادة 333 تابعة لموبيليس سيارة 12345-123-16 RIP 00799999001234567891 عدد 2 حبات"
        )
        res = extract_ner(txt)
        labels = {e.label for e in res.entities}
        expected = {
            "PERSON", "LOCATION", "PHONE", "REAL_ESTATE", "PRICE_DZD",
            "LAW_ARTICLE", "ORGANIZATION", "VEHICLE_PLATE", "POSTAL_ACCOUNT", "QUANTITY",
        }
        assert expected.issubset(labels), f"Missing labels: {expected - labels}"
        for ent in res.entities:
            assert txt[ent.start:ent.end] == ent.text

        # Ascii boundary check: surname 'Mansouri' must not trigger commune 'Sour' / Mostaganem
        no_false_wilaya = extract_entities("Monsieur Karim Mansouri 0661234567")
        assert not any(w.code == 27 for w in no_false_wilaya.wilayas)

        redacted = redact_pii(txt)
        assert "0661234567" not in redacted
        assert "00799999001234567891" not in redacted
        assert "12345-123-16" not in redacted
        assert "[PHONE]" in redacted and "[POSTAL_ACCOUNT]" in redacted and "[VEHICLE_PLATE]" in redacted

    def test_emotion_10_classes_and_guards(self) -> None:
        assert len(EMOTION_CLASSES) == 10
        joy = analyze_emotion("فرحان بزاف اليوم ماشاء الله روعة 🎉")
        anger = analyze_emotion("زعفان بزاف كرهت من هاد الحقرة عيب عليكم 😡")
        fear = analyze_emotion("خايف بزاف ربي يسترنا من الخطر 😱")
        assert joy.emotion == "JOY" and joy.sentiment_hint == "POSITIVE"
        assert anger.emotion == "ANGER" and anger.sentiment_hint == "NEGATIVE"
        assert fear.emotion == "FEAR"

        # Obfuscated profanity & Arabizi escalation guards
        obf = detect_profanity("n*k mok ya k.h.r.a")
        assert obf.is_profane is True and obf.censored_text != "n*k mok ya k.h.r.a"
        esc = detect_escalation("nchki bikom l la police hada ser9a")
        assert esc.needs_escalation is True

    def test_classifier_tfidf_cv_and_pipeline_v4(self) -> None:
        texts = [
            "المنتوج هايل بزاف يعطيك الصحة", "سلعة هايلة التوصيل سريع بزاف",
            "خدمة ممتازة هايل روعة بزاف", "بزاف مليح ممتاز يعطيك الصحة",
            "خاسر ومكسر خردة بزاف", "خدمة كارثية خردة عيب عليكم",
            "سلعة خاسرة ومكسر رديء", "رديء كارثية ما عجبنيش خاسر",
        ]
        labels = ["POS", "POS", "POS", "POS", "NEG", "NEG", "NEG", "NEG"]
        clf = DarjaClassifier(use_tfidf=True).fit(texts, labels)
        ev = clf.evaluate(texts, labels)
        assert ev.confusion_matrix is not None
        assert len(clf.top_features("POS", top_k=5)) > 0
        cv = DarjaClassifier.cross_validate(texts, labels, k=2, use_tfidf=True)
        assert cv["k"] == 2 and cv["mean_accuracy"] >= 0.75

        pipe = DarjaPipeline().analyze("فرحان بزاف خويا كريم في babl ouad svp livrer")
        assert pipe.emotion is not None and pipe.codeswitch is not None and pipe.ner is not None

        rag = DarjaRAG.from_default_kb()
        hits = rag.query("جواز السفر البيومتري", top_k=1)
        assert hits and hits[0].snippet

    def test_v4_agent_mcp_and_http_endpoints(self) -> None:
        import json
        import threading
        import urllib.request
        from http.server import HTTPServer

        ner_t = execute_agent_tool("extract_algerian_ner", {"text": "السيد كريم رقم 0661234567 في باب الوادي", "redact_pii": True})
        assert ner_t["counts"]["PHONE"] == 1 and "0661234567" not in ner_t["redacted_text"]
        em_t = execute_agent_tool("analyze_emotion", {"text": "فرحان بزاف 🎉"})
        assert em_t["emotion"] == "JOY"
        cs_t = execute_agent_tool("profile_code_switching", {"text": "salam khouya svp livrer"})
        assert cs_t["is_code_switched"] is True
        az_t = execute_agent_tool("transliterate_darja", {"text": "ان شاء الله خير", "direction": "to_arabizi"})
        assert "nchallah" in az_t["output"].lower()

        mcp_resp = handle_mcp_message({"jsonrpc": "2.0", "id": 99, "method": "tools/list", "params": {}})
        tool_names = [t["name"] for t in mcp_resp["result"]["tools"]]
        assert {"extract_algerian_ner", "analyze_emotion", "profile_code_switching", "transliterate_darja"}.issubset(set(tool_names))

        httpd = HTTPServer(("127.0.0.1", 0), DarjaRequestHandler)
        port = httpd.server_address[1]
        th = threading.Thread(target=httpd.serve_forever, daemon=True)
        th.start()
        try:
            def post_json(route: str, payload: dict) -> dict:
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}{route}",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    return json.loads(resp.read().decode("utf-8"))

            ner_r = post_json("/api/ner", {"text": "كريم 0661234567 باب الوادي", "redact": True})
            assert "0661234567" not in ner_r["redacted_text"]
            em_r = post_json("/api/emotion", {"text": "فرحان بزاف اليوم 🎉"})
            assert em_r["emotion"] == "JOY"
            cs_r = post_json("/api/codeswitch", {"text": "salam khouya svp livrer"})
            assert cs_r["is_code_switched"] is True
            phx_r = post_json("/api/phonetic", {"text": "بزاف", "other": "bezzaf"})
            assert phx_r["similarity"] >= 0.85
            az_r = post_json("/api/to-arabizi", {"text": "ان شاء الله خير"})
            assert "nchallah" in az_r["arabizi"].lower()
        finally:
            httpd.shutdown()
            httpd.server_close()
class TestHardeningAndRegressionFixes:
    """Regression & parity tests for Phase 1-4 linguistic, CCP/RIP, RAG, and server hardening fixes."""

    def test_normalizer_preserves_digits_and_valid_latin_doubles(self) -> None:
        assert normalize("السعر 10000 دج ورقمي 0555111222") == "السعر 10000 دج ورقمي 0555111222"
        assert normalize("boooook alllller haaaayel") == "book aller hayel"

    def test_word_boundary_guards_across_modules(self) -> None:
        assert identify_intent("had la robe chaba").intent != "ORDER"
        assert identify_intent("نخلصك ببريدي موب").intent != "PRICE_INQUIRY"
        assert analyze_emotion("نحتاج فيتامين مع شوية انتباه").matched_cues == []
        assert extract_product_attributes("livrili l wahran b 40 alf").sizes == []
        assert [w.code for w in extract_entities("2 mlayen w 50 alf").wilayas] == []
        assert [w.code for w in extract_entities("سلعة جميلة بزاف").wilayas] == []
        assert [w.code for w in extract_entities("التوصيل لبلدية جميلة").wilayas] == [19]
        assert censor_profanity("ياااا حمار") == "ياااا ***"
        assert detect_profanity("ياااا حمار").censored_text == "ياااا ****"

    def test_algerie_poste_ccp_and_rip_mathematical_checksums(self) -> None:
        from darja_nlp.society import compute_ccp_key, compute_rip_key, parse_algerian_rip_ccp

        ccp_acct = "12345678"
        valid_ccp_key = compute_ccp_key(ccp_acct)
        valid_rip_key = compute_rip_key(ccp_acct)
        assert len(valid_ccp_key) == 2 and valid_ccp_key.isdigit()
        assert len(valid_rip_key) == 2 and valid_rip_key.isdigit()

        valid_rip = f"00799999{ccp_acct.zfill(10)}{valid_rip_key}"
        bad_rip_key = f"{(int(valid_rip_key) + 1) % 97:02d}"
        invalid_rip = f"00799999{ccp_acct.zfill(10)}{bad_rip_key}"

        res_ok = parse_algerian_rip_ccp(f"RIP {valid_rip}")
        assert res_ok["accounts"][0].checksum_valid is True
        assert res_ok["accounts"][0].expected_key == valid_rip_key

        res_bad = parse_algerian_rip_ccp(f"RIP {invalid_rip}")
        assert res_bad["accounts"][0].is_valid_structure is True
        assert res_bad["accounts"][0].checksum_valid is False

        res_ccp = parse_algerian_rip_ccp(f"CCP {ccp_acct} clé {valid_ccp_key}")
        assert res_ccp["accounts"][0].checksum_valid is True

        ner_res = extract_ner(f"حسابي {valid_rip}")
        postal_ents = [e for e in ner_res.entities if e.label == "POSTAL_ACCOUNT"]
        assert postal_ents and postal_ents[0].metadata.get("checksum_valid") is True

    def test_server_payload_limit_health_and_stateful_chat_session(self) -> None:
        import json
        import threading
        import urllib.error
        import urllib.request
        from http.server import ThreadingHTTPServer
        from darja_nlp.server import MAX_BODY_BYTES

        httpd = ThreadingHTTPServer(("127.0.0.1", 0), DarjaRequestHandler)
        port = httpd.server_address[1]
        th = threading.Thread(target=httpd.serve_forever, daemon=True)
        th.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=5) as r:
                health = json.loads(r.read().decode("utf-8"))
            assert health["max_body_bytes"] == MAX_BODY_BYTES
            assert "POST /api/ner" in health["endpoints"]
            assert "POST /api/emotion" in health["endpoints"]

            # Stateful session_id chat across 2 turns
            def post_json(route: str, payload: dict) -> dict:
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}{route}",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    return json.loads(resp.read().decode("utf-8"))

            t1 = post_json("/api/chat", {"text": "salam hab nchri 2 hbat noir", "session_id": "test-sess-1"})
            assert t1["source"] == "session"
            t2 = post_json("/api/chat", {"text": "l wahran 0661234567", "session_id": "test-sess-1"})
            assert t2["source"] == "session"
            assert any(w["code"] == 31 for w in t2["extracted_slots"]["wilayas"])

            # 413 Payload Too Large guard (use HTTPConnection to avoid Linux TCP EPIPE race on early 413)
            import http.client
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            try:
                conn.putrequest("POST", "/api/normalize")
                conn.putheader("Content-Type", "application/json")
                conn.putheader("Content-Length", str(MAX_BODY_BYTES + 10))
                conn.endheaders()
                resp_big = conn.getresponse()
                assert resp_big.status == 413
            finally:
                conn.close()
        finally:
            httpd.shutdown()
            httpd.server_close()

    def test_extract_order_payload_carriers_risk_and_connectors(self) -> None:
        from darja_nlp import extract_order_payload

        # Complete valid COD order with commune, street address, phone, carrier & price
        msg = "السيد كريم حاب 2 حبات كحل مقاس XL حي 500 مسكن باب الزوار الجزائر ياليدين 0661234567"
        ord_ok = extract_order_payload(msg, product_price_dzd=2500, product_name="Veste")
        assert ord_ok.ready_for_dispatch is True
        assert ord_ok.risk_level == "LOW"
        assert ord_ok.phone == "0661234567"
        assert ord_ok.wilaya and ord_ok.wilaya["code"] == 16
        assert ord_ok.commune and ord_ok.commune["name_fr"] == "Bab Ezzouar"
        assert ord_ok.street_address and "500" in ord_ok.street_address
        assert ord_ok.carrier == "yalidine"
        assert ord_ok.total_units == 2
        assert ord_ok.cod_total_dzd and ord_ok.cod_total_dzd >= 5000
        assert ord_ok.carrier_payloads["yalidine"]["contact_phone"] == "0661234567"
        assert ord_ok.carrier_payloads["zr_express"]["IDWilaya"] == 16
        assert ord_ok.carrier_payloads["maystro"]["wilaya"] == 16
        assert ord_ok.carrier_payloads["guepex"]["to_commune_name"] == "Bab Ezzouar"

        # Fake repeated digits phone -> HIGH risk, blocked from dispatch
        ord_fake = extract_order_payload("ابعثلي حبة لوهران 0666666666")
        assert ord_fake.ready_for_dispatch is False
        assert ord_fake.risk_level == "HIGH"
        assert "FAKE_REPEATED_DIGITS_PHONE" in ord_fake.risk_flags

        # Agent/MCP tool execution
        tool_out = execute_agent_tool("extract_order_payload", {"text": msg, "product_price_dzd": 2500})
        assert tool_out["ready_for_dispatch"] is True
        assert tool_out["carrier_payloads"]["yalidine"]["to_commune_name"] == "Bab Ezzouar"

    def test_sarcasm_detection_and_emotion_url_fallback(self) -> None:
        from darja_nlp import detect_sarcasm

        s1 = detect_sarcasm("يعطيكم الصحة خليتونا نستناو شهر 😂")
        assert s1.is_sarcastic is True and s1.reason == "PRAISE_FAILURE_CONTRAST"
        r1 = analyze_sentiment("يعطيكم الصحة خليتونا نستناو شهر 😂")
        assert r1.label == "NEGATIVE" and r1.sarcastic is True and r1.score <= -0.65

        r2 = analyze_sentiment("ما شاء الله عليكم السيرفيس زيرو")
        assert r2.label == "NEGATIVE" and r2.sarcastic is True

        # Non-sarcastic mixed and positive reviews must NOT false-positive
        r_mix = analyze_sentiment("هايل بصح غالي")
        assert r_mix.label == "MIXED" and r_mix.sarcastic is False
        r_pos = analyze_sentiment("يعطيكم الصحة سلعة هايلة بزاف")
        assert r_pos.label == "POSITIVE" and r_pos.sarcastic is False

        # Pure URL tweet should reliably fall back to NEUTRAL emotion
        assert analyze_emotion("https://t.co/EL7yJKPo5k").emotion == "NEUTRAL"

    def test_enriched_datasets_darja_verbs_traditions_and_dzcrowd_v2(self, tmp_path) -> None:
        from darja_nlp import (
            DarjaCrowdStore,
            get_cultural_data,
            get_darja_verbs_data,
            get_franco_darja_data,
            get_memes_data,
            get_slang_data,
            get_society_data,
            lookup_darja_verb,
        )
        from darja_nlp.crowd_ui import CROWD_HTML

        # Enriched dataset volume floors
        verbs_data = get_darja_verbs_data()
        assert len(verbs_data.get("verbs", [])) >= 100
        culture_data = get_cultural_data()
        assert len(culture_data.get("proverbs", [])) >= 80
        assert len(culture_data.get("landmarks", [])) >= 60
        assert len(culture_data.get("gastronomy", [])) >= 50
        assert len(culture_data.get("traditions", [])) >= 40
        assert len(get_slang_data().get("expressions", [])) >= 120
        assert len(get_franco_darja_data().get("words", [])) >= 140
        assert len(get_memes_data().get("memes", [])) >= 50
        assert len(get_society_data().get("tamazight_terms", [])) >= 75

        # Verb conjugator lookups (Arabic, Arabizi, French)
        v_ar = lookup_darja_verb("راح")
        assert v_ar and v_ar[0]["present_ana"] == "نروح" and "ما" in v_ar[0]["negation_present"]
        v_az = lookup_darja_verb("rah")
        assert any(v["verb_ar"] == "راح" for v in v_az)
        v_fr = lookup_darja_verb("aller")
        assert any(v["verb_ar"] == "راح" for v in v_fr)

        # Cultural traditions & UNESCO detection
        c_res = detect_cultural_references("الشدة التلمسانية والكاراكو العاصمي وعادة التويزة في الجزائر")
        assert c_res.has_cultural_reference is True
        assert len(c_res.traditions) >= 2
        assert any("الشدة التلمسانية" in m.canonical_name for m in c_res.traditions)

        # Upgraded DzCrowd 8-category pipeline & SFT export
        store = DarjaCrowdStore(tmp_path / "crowd_v2.db")
        for cat, text, meaning in [
            ("darja_verb", "قارع — راني نقارعلك قدام المحطة", "انتظر | ماضي: قارعت | مضارع: نقارع"),
            ("tradition_custom", "عادة التويزة في القرى الجزائرية", "تعاون جماعي تطوعي بين الجيران"),
            ("place_landmark", "قصبة دلس العتيقة ببومرداس", "مدينة تاريخية مطلة على البحر"),
            ("emotion_sarcasm", "برافو عليكم الكونيكسيون طيارة ما فتحش حتى غوغل", "سخرية وغضب من ضعف الإنترنت"),
        ]:
            sub = store.submit(category=cat, text=text, meaning=meaning, wilaya_code=16, consent=True, contributor_id="u_seed")
            assert sub.accepted is True and sub.id is not None
            store.vote(sub.id, "up", "v_1")
            store.vote(sub.id, "up", "v_2")

        sft_lines = store.export_verified_sft_jsonl()
        assert len(sft_lines) == 4
        deck = store.get_game_deck(limit=6)
        assert len(deck) >= 4
        assert "تحدي دزاير" in CROWD_HTML and "game-stage" in CROWD_HTML and "darja_verb" in CROWD_HTML

    def test_algerian_procedures_and_geoalgeria_services_integration(self) -> None:
        from darja_nlp import (
            find_algerian_services,
            find_delivery_stopdesks,
            get_procedures_data,
            get_required_documents,
            get_services_data,
            list_procedure_categories,
            lookup_procedure,
        )

        # 80+ administrative procedures across 11 categories
        pdata = get_procedures_data()
        assert len(pdata.get("procedures", [])) >= 80
        assert len(list_procedure_categories()) == 11

        p_pass = get_required_documents("باسبور قاصر")
        assert p_pass["found"] is True and p_pass["id"] == "proc_passport_minor"
        assert len(p_pass["documents_required"]) >= 5

        p_cg = lookup_procedure("carte grise سيارة مستعملة", top_k=2)
        assert p_cg and p_cg[0]["id"] == "proc_carte_grise_used"

        p_minha = get_required_documents("منحة البطالة")
        assert p_minha["found"] is True and p_minha["online_portal"] == "https://minha.anem.dz"

        # MIT GeoAlgeria integrated infrastructure + USSD + portals + OSS registry
        sdata = get_services_data()
        assert len(sdata.get("delivery_stopdesks", [])) >= 600
        assert len(sdata.get("anem_agencies", [])) >= 300
        assert len(sdata.get("higher_education", [])) >= 150
        assert len(sdata.get("airports", [])) >= 30
        assert len(sdata.get("banks", [])) >= 20

        desks_16 = find_delivery_stopdesks(wilaya_code=16, limit=10)
        assert len(desks_16) >= 1 and all(d["wilaya_code"] == 16 for d in desks_16)

        ussd = find_algerian_services("emergency_and_ussd", query="*600#")
        assert ussd and ussd[0]["provider"] == "Mobilis"

        oss = find_algerian_services("open_source_projects", query="geoalgeria")
        assert oss and oss[0]["license"] == "MIT"

        # Agent / MCP tools parity
        t_proc = execute_agent_tool("lookup_algerian_procedure", {"query": "بطاقة المقاول الذاتي", "top_k": 1})
        assert t_proc["found"] is True and t_proc["id"] == "proc_auto_entrepreneur"
        t_srv = execute_agent_tool("find_algerian_services", {"kind": "airports", "wilaya_code": 16})
        assert t_srv["count"] >= 1

    def test_sovereign_knowledge_graph_law_encyclopedia_conjugator_and_super_rag(self) -> None:
        from darja_nlp import (
            conjugate_darja_verb,
            get_encyclopedia_data,
            get_law_data,
            get_wilaya_profile,
            lookup_algerian_law,
            search_algerian_encyclopedia,
            translate_regional_darja,
            unified_algerian_query,
        )

        # Law (42 entries across 7 domains)
        ldata = get_law_data()
        assert len(ldata.get("entries", [])) >= 40
        l_ecom = lookup_algerian_law("قانون التجارة الالكترونية 18-05", top_k=2)
        assert l_ecom and l_ecom[0]["id"] == "law_ecom_18_05"
        l_priv = lookup_algerian_law("حماية المعطيات 18-07", top_k=2)
        assert l_priv and l_priv[0]["id"] == "law_digital_18_07"

        # Encyclopedia (history, geography, regional equivalents, medical Darja)
        edata = get_encyclopedia_data()
        assert len(edata.get("history_timeline", [])) >= 20
        assert len(edata.get("regional_equivalents", [])) >= 35
        assert len(edata.get("medical_darja", [])) >= 25
        reg = translate_regional_darja("ياسر")
        assert reg and "بزاف" in reg[0].get("center", "")
        med = search_algerian_encyclopedia("الشقيقة", section="medical_darja")
        assert med and "Migraine" in med[0].get("medical_fr", "")

        # 8-pronoun verb conjugator (curated + morphological fallback)
        c1 = conjugate_darja_verb("راح")
        assert c1["source"] == "curated_dictionary"
        assert c1["present"]["أنا"] == "نروح" and c1["negation_present"]["حنا"] == "ما نروحوش"
        assert len(c1["present"]) == 8 and len(c1["past"]) == 8
        c2 = conjugate_darja_verb("بارطاجا")
        assert c2["source"] == "morphological_rules"
        assert c2["present"]["أنا"].startswith("ن") and len(c2["present"]) == 8

        # Unified Wilaya Knowledge Graph
        w16 = get_wilaya_profile(16)
        assert w16["found"] is True and w16["counts"]["communes"] >= 50
        assert w16["counts"]["delivery_stopdesks"] >= 1 and w16["counts"]["universities"] >= 1

        # Unified Super-RAG query + Agent tools
        uq = unified_algerian_query("وش نحتاج باش نخرج باسبور قاصر في وهران؟", top_k=4)
        assert uq["wilaya_profile"] and uq["wilaya_profile"]["code"] == 31
        assert uq["ranking_algorithm"] == "weighted_rrf"
        assert uq["sources"] and uq["top_answer"]
        assert execute_agent_tool("conjugate_darja_verb", {"verb": "راح"})["present"]["أنا"] == "نروح"
        assert execute_agent_tool("get_wilaya_profile", {"wilaya": "31"})["code"] == 31

    def test_69_wilayas_landmarks_tamazight_figures_and_knowledge_lake_rrf(self, tmp_path) -> None:
        import sqlite3
        from darja_nlp import (
            AlgerianKnowledgeLake,
            get_cultural_data,
            get_encyclopedia_data,
            get_society_data,
            search_algerian_encyclopedia,
            unified_algerian_query,
            execute_agent_tool,
        )
        from darja_nlp.lake import init_lake_schema
        from darja_nlp.phonetic import darja_phonetic_key

        # 1. All 69/69 wilayas have verified landmarks
        lms = get_cultural_data().get("landmarks", [])
        covered = {lm.get("wilaya_code") for lm in lms if lm.get("wilaya_code") is not None}
        assert len(covered) == 69, f"Expected 69/69 wilayas covered, got {len(covered)}"
        assert 59 in covered and 69 in covered

        # 2. Balanced multi-variety Tamazight + Tifinagh
        tz_terms = get_society_data().get("tamazight_terms", [])
        variants = {t.get("variant", "") for t in tz_terms}
        assert len(tz_terms) >= 110
        assert any("Chaoui" in v for v in variants)
        assert any("Mozabite" in v for v in variants)
        assert any("Tuareg" in v for v in variants)
        assert any("Chenoui" in v for v in variants)
        assert any("Zenati" in v for v in variants)
        assert any(t.get("tifinagh") for t in tz_terms)

        # 3. Algerian Figures encyclopedia search
        figs = get_encyclopedia_data().get("algerian_figures", [])
        assert len(figs) >= 20
        haba = search_algerian_encyclopedia("بلقاسم حبة", section="algerian_figures")
        assert haba and "بلقاسم حبة" in haba[0]["name_ar"]

        # 4. SQLite FTS5 + BM25 + DarjaPhonex + RRF Knowledge Lake (self-contained temp DB)
        db_file = tmp_path / "test_lake.db"
        conn = sqlite3.connect(str(db_file))
        init_lake_schema(conn)
        sample_docs = [
            ("d1", "مستشفى مصطفى باشا الجامعي", "CHU Mustapha Pacha Alger", "health_medicine", "hospital", "geoalgeria/sante", "MIT", 16, "سيدي امحمد", "ar", 0.95, "gold", "المستشفى الجامعي الرئيسي في الجزائر العاصمة مصلحة الاستعجالات والجراحة", "{}"),
            ("d2", "القانون المدني الجزائري المادة 124", "Code Civil Art 124", "law_legislation", "code_civil", "algerian_code_civil", "MIT", None, "", "ar", 0.98, "gold", "كل فعل أيا كان يرتكبه الشخص بخطئه ويسبب ضررا للغير يلزم من كان سببا في حدوثه بالتعويض", "{}"),
            ("d3", "دواء باراسيتامول Doliprane 1000mg", "Paracetamol Doliprane", "health_medicine", "nomenclature_medicaments", "nomenclature_dz", "Public", None, "", "latin_fr", 0.96, "gold", "مسكن للألم وخافض للحرارة مسجل في النومونكلاتور الوطني الجزائري للأدوية", "{}"),
            ("d4", "آثار تيمقاد الرومانية", "Timgad Batna UNESCO", "culture_heritage", "landmark_69", "darja_nlp_culture", "MIT", 5, "تيمقاد", "ar", 0.97, "gold", "مدينة أثرية رومانية في ولاية باتنة مصنفة تراثا عالميا لليونسكو", "{}"),
        ]
        conn.executemany(
            "INSERT INTO docs (id,title,title_alt,domain,subdomain,source,license,wilaya_code,commune,lang,quality_score,tier,content,metadata_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            sample_docs,
        )
        conn.execute("INSERT INTO docs_fts(docs_fts) VALUES('rebuild');")
        for rid, title, alt, comm in conn.execute("SELECT rowid, title, title_alt, commune FROM docs").fetchall():
            for tok in f"{title} {alt} {comm}".split():
                if len(tok) >= 3:
                    pk = darja_phonetic_key(tok, strip_articles=True)
                    if len(pk) >= 2:
                        conn.execute("INSERT INTO phonetic_idx(phon_key, doc_rowid) VALUES (?, ?)", (pk, rid))
        conn.commit()
        conn.close()

        lake = AlgerianKnowledgeLake(db_path=db_file)
        assert lake.available is True
        st = lake.stats()
        assert st["total_docs"] == 4 and st["wilayas_covered"] == 2
        hits_ar = lake.search("مستشفى مصطفى باشا", top_k=3, domain="health_medicine", wilaya_code=16)
        assert hits_ar and hits_ar[0].doc_id == "d1"
        hits_law = lake.search("المادة 124 تعويض ضرر", top_k=3, domain="law_legislation")
        assert hits_law and hits_law[0].doc_id == "d2"
        hits_az = lake.search("Doliprane paracetamol", top_k=3)
        assert hits_az and hits_az[0].doc_id == "d3"
        w5_sum = lake.wilaya_summary(5)
        assert w5_sum["total_records"] == 1
        lake.close()

        # 5. Super-RAG RRF & MCP Lake tools execute cleanly
        uq = unified_algerian_query("بلقاسم حبة", top_k=3)
        assert uq["ranking_algorithm"] == "weighted_rrf" and uq["sources"]
        assert "available" in execute_agent_tool("get_algerian_lake_stats", {})
        assert "results" in execute_agent_tool("search_algerian_knowledge_lake", {"query": "الجزائر", "top_k": 2})

        # 6. Core v3 expansion thresholds (procedures, law, verbs, encyclopedia, figures, society)
        from darja_nlp.procedures import get_procedures_data
        from darja_nlp.knowledge_graph import get_law_data, get_encyclopedia_data
        from darja_nlp.society import get_society_data
        from darja_nlp.cultural import get_darja_verbs_data

        assert len(get_procedures_data().get("procedures", [])) >= 115
        assert len(get_law_data().get("entries", [])) >= 65
        assert len(get_darja_verbs_data().get("verbs", [])) >= 180
        enc = get_encyclopedia_data()
        assert len(enc.get("history_timeline", [])) >= 35
        assert len(enc.get("geography_economy", [])) >= 25
        assert len(enc.get("regional_equivalents", [])) >= 70
        assert len(enc.get("medical_darja", [])) >= 60
        assert len(enc.get("algerian_figures", [])) >= 45
        soc = get_society_data()
        assert len(soc.get("tamazight_terms", [])) >= 150
        assert len(soc.get("institutions", [])) >= 65
        assert len(soc.get("football_clubs", [])) >= 45

    def test_v4_wilaya_numbers_fractional_prices_scam_guard_and_core_expansion(self) -> None:
        from darja_nlp import (
            convert_algerian_currency,
            extract_entities,
            extract_order_payload,
            resolve_wilaya,
            analyze_emotion,
        )
        from darja_nlp.procedures import get_procedures_data
        from darja_nlp.knowledge_graph import get_law_data
        from darja_nlp.society import get_society_data

        # 1. Wilaya-by-number in natural Arabic & French sentences (Law 26-06)
        w69 = resolve_wilaya("ما هي الولاية رقم 69 في الجزائر؟")
        assert w69 is not None and w69["code"] == 69
        w59 = extract_entities("توصيل إلى ولاية رقم 59")
        assert any(w.code == 59 for w in w59.wilayas)
        w68 = extract_entities("livraison wilaya n° 68")
        assert any(w.code == 68 for w in w68.wilayas)

        # 2. Fractional Algerian Darja currency expressions (مليون ونص، 3 ملاين ونص، نص مليون، 2 ملاير ونص)
        assert convert_algerian_currency("3 ملاين ونص")["dzd"] == 35000
        assert convert_algerian_currency("مليون ونص")["dzd"] == 15000
        assert convert_algerian_currency("زوج ملاين ونص")["dzd"] == 25000
        assert convert_algerian_currency("مليون وربع")["dzd"] == 12500
        assert convert_algerian_currency("نص مليون")["dzd"] == 5000
        assert convert_algerian_currency("2 ملاير ونص")["dzd"] == 25000000
        assert convert_algerian_currency("نص مليار")["dzd"] == 5000000
        assert convert_algerian_currency("3 mlayen w noss")["dzd"] == 35000

        # 3. Algerian BaridiMob / Edahabia OTP Scam & Phishing Guard
        scam_order = extract_order_payload("ابعثلي الكود اللي جاك في SMS تاع بريدي موب 0550112233 وهران")
        assert "SCAM_PHISHING_SIGNAL" in scam_order.risk_flags
        assert scam_order.risk_level == "HIGH"
        assert scam_order.ready_for_dispatch is False

        # 4. Emotion Arabizi shadow & factual neutral guard
        assert analyze_emotion("وصل الطرد اليوم على الساعة الثالثة مساءً").emotion == "NEUTRAL"
        assert analyze_emotion("far7an bezzaf lyoum 🎉").emotion == "JOY"

        # 5. Core v4 dataset counts & 5-variety Tamazight coverage
        assert len(get_procedures_data().get("procedures", [])) >= 130
        assert len(get_law_data().get("entries", [])) >= 75
        tz = get_society_data().get("tamazight_terms", [])
        assert any("Chenoui" in str(t.get("variant", "")) for t in tz)
        assert any("Tamasheq" in str(t.get("variant", "")) or "Tuareg" in str(t.get("variant", "")) for t in tz)














