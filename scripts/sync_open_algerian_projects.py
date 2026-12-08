"""Integrates MIT-licensed open-source Algerian datasets (GeoAlgeria, Leblad, Kuliya) into darja-nlp-kit.

Modes:
  1) Default (bundled core):
       python scripts/sync_open_algerian_projects.py
     Fetches compact, high-value MIT slices from yasserstudio/geoalgeria (36 airports,
     74 intercity bus stations, 171 universities, 650 COD delivery stop-desks, 331 ANEM
     employment agencies, official banks) + curated emergency/USSD codes, .gov.dz portals,
     and the Algerian open-source ecosystem catalog -> data/algerian_services.json + OPEN_SOURCES.md.

  2) On-demand heavy RAG packs (up to 85,250+ records in data/packs/):
       python scripts/sync_open_algerian_projects.py --pack poste,sante,ferroviaire,pharmacies
       python scripts/sync_open_algerian_projects.py --pack all
"""
from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
GEO_BASE = "https://raw.githubusercontent.com/yasserstudio/geoalgeria/main"

EMERGENCY_AND_USSD: List[Dict[str, Any]] = [
    {"code": "14", "category": "emergency", "name_ar": "الحماية المدنية (الرقم المختصر)", "name_fr": "Protection Civile", "provider": "الدولة الجزائرية", "cost": "مجاني 24/7", "notes": "الحرائق، حوادث المرور، الإسعاف الطارئ"},
    {"code": "1021", "category": "emergency", "name_ar": "الحماية المدنية (الرقم الأخضر)", "name_fr": "Protection Civile (Numéro Vert)", "provider": "الدولة الجزائرية", "cost": "مجاني 24/7", "notes": "رقم الطوارئ الأخضر المجاني من الثابت والنقال"},
    {"code": "1548", "category": "emergency", "name_ar": "الأمن الوطني / الشرطة (الرقم الأخضر)", "name_fr": "Police Nationale (DGSN)", "provider": "المديرية العامة للأمن الوطني", "cost": "مجاني 24/7", "notes": "للتبليغ عن الجرائم، الحوادث، وطلب النجدة في الوسط الحضري"},
    {"code": "17", "category": "emergency", "name_ar": "شرطة النجدة", "name_fr": "Police Secours", "provider": "الأمن الوطني", "cost": "مجاني 24/7", "notes": "الرقم المختصر للأمن الوطني"},
    {"code": "1055", "category": "emergency", "name_ar": "الدرك الوطني (الرقم الأخضر)", "name_fr": "Gendarmerie Nationale", "provider": "قيادة الدرك الوطني", "cost": "مجاني 24/7", "notes": "الطرق السريعة، الوسط شبه الحضري والريفي، التبليغ الأمني"},
    {"code": "104", "category": "emergency", "name_ar": "الرقم الأخضر لحماية الطفولة والاختطاف", "name_fr": "Protection de l'Enfance / Alerte Enlèvement", "provider": "الأمن والدرك", "cost": "مجاني 24/7", "notes": "للتبليغ الفوري عن اختفاء أو خطر يهدد الأطفال"},
    {"code": "1111", "category": "emergency", "name_ar": "الهيئة الوطنية لحماية وترقية الطفولة (ONPPE)", "name_fr": "Protection de l'Enfance (ONPPE)", "provider": "ONPPE", "cost": "مجاني", "notes": "إخطار فوري عن أي مساس بحقوق الطفل"},
    {"code": "115", "category": "emergency", "name_ar": "الإسعاف الطبي الاستعجالي (SAMU)", "name_fr": "SAMU Urgences Médicales", "provider": "وزارة الصحة", "cost": "مجاني", "notes": "نقل واستعجالات طبية متخصصة"},
    {"code": "3303", "category": "utilities", "name_ar": "أعطاب الكهرباء والغاز (سونلغاز)", "name_fr": "Dépannage Sonelgaz (Électricité & Gaz)", "provider": "Sonelgaz", "cost": "مجاني / محلي 24/7", "notes": "التبليغ عن تسرب الغاز أو انقطاع الكهرباء"},
    {"code": "1594", "category": "utilities", "name_ar": "طوارئ وأعطاب المياه (SEAAL — العاصمة وتيبازة)", "name_fr": "SEAAL Urgences Eau", "provider": "SEAAL", "cost": "محلي 24/7", "notes": "انقطاع أو تسرب المياه في الجزائر العاصمة وتيبازة"},
    {"code": "1593", "category": "utilities", "name_ar": "الجزائرية للمياه (ADE)", "name_fr": "Algérienne des Eaux (ADE)", "provider": "ADE", "cost": "محلي", "notes": "خدمة الزبائن وأعطاب المياه عبر الولايات"},
    {"code": "12", "category": "utilities", "name_ar": "خدمة الزبائن وأعطاب اتصالات الجزائر", "name_fr": "Service Clients Algérie Télécom", "provider": "Algérie Télécom", "cost": "مجاني من الثابت", "notes": "أعطاب Idoom Fibre / ADSL والهاتف الثابت"},
    {"code": "1500", "category": "utilities", "name_ar": "التعبئة الاحتياطية لإنترنت Idoom (96 ساعة)", "name_fr": "Idoom Recharge de Secours", "provider": "Algérie Télécom", "cost": "خدمة تعبئة", "notes": "تعبئة مؤقتة 4 أيام عند انتهاء اشتراك Idoom Fibre/ADSL"},
    {"code": "1530", "category": "utilities", "name_ar": "خدمة زبائن بريد الجزائر وتجميد البطاقة الذهبية", "name_fr": "Centre d'Appel Algérie Poste", "provider": "Algérie Poste", "cost": "محلي", "notes": "تجميد فوري للبطاقة الذهبية عند الضياع والاستفسار عن CCP"},
    {"code": "1020", "category": "utilities", "name_ar": "الرقم الأخضر لوزارة التجارة وحماية المستهلك", "name_fr": "Protection du Consommateur (Commerce)", "provider": "وزارة التجارة", "cost": "مجاني", "notes": "التبليغ عن الغش، المضاربة، والمنتجات الفاسدة"},
    {"code": "3010", "category": "utilities", "name_ar": "الرقم الأخضر للضمان الاجتماعي (CNAS)", "name_fr": "Numéro Vert CNAS", "provider": "CNAS", "cost": "مجاني", "notes": "استفسارات بطاقة الشفاء والتأمين الاجتماعي"},
    {"code": "3011", "category": "utilities", "name_ar": "الرقم الأخضر للصندوق الوطني للتقاعد (CNR)", "name_fr": "Numéro Vert CNR", "provider": "CNR", "cost": "مجاني", "notes": "استفسارات ملفات ومنح التقاعد"},
    {"code": "1070", "category": "utilities", "name_ar": "الرقم الأخضر للغابات (التبليغ عن حرائق الغابات)", "name_fr": "Alerte Feux de Forêts (DGF)", "provider": "المديرية العامة للغابات", "cost": "مجاني 24/7", "notes": "تبليغ فوري عن اندلاع حرائق الغابات"},
    {"code": "1054", "category": "utilities", "name_ar": "الرقم الأخضر للجمارك الجزائرية", "name_fr": "Douanes Algériennes", "provider": "الجمارك الجزائرية", "cost": "مجاني", "notes": "استفسارات وتبليغات جمركية"},
    {"code": "*600#", "category": "ussd_mobilis", "name_ar": "قائمة عروض وإنترنت موبيليس (Mobilis)", "name_fr": "Menu Offres & Internet Mobilis", "provider": "Mobilis", "cost": "مجاني", "notes": "شراء عروض PixX / Sama / الإنترنت ومتابعة الرصيد"},
    {"code": "*222#", "category": "ussd_mobilis", "name_ar": "معرفة الرصيد في موبيليس", "name_fr": "Consultation Solde Mobilis", "provider": "Mobilis", "cost": "رمزي", "notes": "عرض الرصيد المتبقي وصلاحية الشريحة"},
    {"code": "*660#", "category": "ussd_mobilis", "name_ar": "خدمة سلفني / كلمني في موبيليس", "name_fr": "Sellekni / Kalemni Mobilis", "provider": "Mobilis", "cost": "مجاني/رمزي", "notes": "تحويل الرصيد أو طلب الاتصال"},
    {"code": "666", "category": "ussd_mobilis", "name_ar": "مصلحة الزبائن موبيليس", "name_fr": "Service Client Mobilis", "provider": "Mobilis", "cost": "محلي", "notes": "الدعم الفني والشكاوى لزبائن موبيليس"},
    {"code": "*710#", "category": "ussd_djezzy", "name_ar": "معرفة الرصيد في جيزي (Djezzy)", "name_fr": "Consultation Solde Djezzy", "provider": "Djezzy", "cost": "رمزي", "notes": "معرفة الرصيد الأساسي والإنترنت"},
    {"code": "*720#", "category": "ussd_djezzy", "name_ar": "عروض وإنترنت جيزي (Hayla / Izzy / Legend)", "name_fr": "Menu Offres & Internet Djezzy", "provider": "Djezzy", "cost": "مجاني", "notes": "تفعيل باقات الإنترنت والمكالمات"},
    {"code": "*707#", "category": "ussd_djezzy", "name_ar": "تعبئة وفليكسي وخدمات جيزي", "name_fr": "Services & Recharge Djezzy", "provider": "Djezzy", "cost": "مجاني", "notes": "خدمات التعبئة والتحويل"},
    {"code": "777", "category": "ussd_djezzy", "name_ar": "مصلحة الزبائن جيزي", "name_fr": "Service Client Djezzy", "provider": "Djezzy", "cost": "محلي", "notes": "الدعم الفني لزبائن جيزي"},
    {"code": "*200#", "category": "ussd_ooredoo", "name_ar": "معرفة الرصيد في أوريدو (Ooredoo)", "name_fr": "Consultation Solde Ooredoo", "provider": "Ooredoo", "cost": "رمزي", "notes": "عرض الرصيد والإنترنت المتبقي"},
    {"code": "*151#", "category": "ussd_ooredoo", "name_ar": "عروض وإنترنت أوريدو (Dima / N'YOOZ / Gold)", "name_fr": "Menu Offres & Internet Ooredoo", "provider": "Ooredoo", "cost": "مجاني", "notes": "تفعيل باقات الإنترنت والمكالمات في أوريدو"},
    {"code": "*113#", "category": "ussd_ooredoo", "name_ar": "معرفة رقم شريحة أوريدو", "name_fr": "Connaître son Numéro Ooredoo", "provider": "Ooredoo", "cost": "مجاني", "notes": "يعرض رقم شريحتك فوراً على الشاشة"},
    {"code": "333", "category": "ussd_ooredoo", "name_ar": "مصلحة الزبائن أوريدو", "name_fr": "Service Client Ooredoo", "provider": "Ooredoo", "cost": "محلي", "notes": "الدعم الفني لزبائن أوريدو"},
]

OFFICIAL_PORTALS: List[Dict[str, str]] = [
    {"id": "portal_passeport", "category": "identity", "name_ar": "بوابة جواز السفر وبطاقة التعريف البيومترية", "url": "https://passeport.interieur.gov.dz", "ministry": "وزارة الداخلية"},
    {"id": "portal_etatcivil", "category": "identity", "name_ar": "الحالة المدنية أونلاين (سحب شهادة الميلاد والزواج بـ QR)", "url": "https://etatcivil.interieur.gov.dz", "ministry": "وزارة الداخلية"},
    {"id": "portal_mjustice", "category": "justice", "name_ar": "بوابة وزارة العدل (السوابق العدلية B3 والجنسية أونلاين)", "url": "https://www.mjustice.dz", "ministry": "وزارة العدل"},
    {"id": "portal_tabioucom", "category": "finance", "name_ar": "منصة طابعكم (شراء الطوابع الجبائية إلكترونياً)", "url": "https://tabioucom.mf.gov.dz", "ministry": "وزارة المالية"},
    {"id": "portal_qassimatouka", "category": "vehicles", "name_ar": "منصة قسيمتك (شراء قسيمة السيارات أونلاين)", "url": "https://qassimatouka.mf.gov.dz", "ministry": "وزارة المالية"},
    {"id": "portal_jibayatic", "category": "tax", "name_ar": "منصة جبايتك (التصريح والدفع الضريبي للشركات)", "url": "https://jibayatic.mfdgi.gov.dz", "ministry": "المديرية العامة للضرائب"},
    {"id": "portal_moussahamatic", "category": "tax", "name_ar": "منصة مساهمتك (الضرائب للخاضعين للنظام الجزافي IFU)", "url": "https://moussahamatic.mfdgi.gov.dz", "ministry": "المديرية العامة للضرائب"},
    {"id": "portal_nif", "category": "tax", "name_ar": "استخراج الرقم التعريفي الجبائي NIF عن بعد", "url": "https://nifenligne.mfdgi.gov.dz", "ministry": "المديرية العامة للضرائب"},
    {"id": "portal_sidjilcom", "category": "commerce", "name_ar": "سجل كوم (السجل التجاري الإلكتروني CNRC)", "url": "https://sidjilcom.cnrc.dz", "ministry": "المركز الوطني للسجل التجاري"},
    {"id": "portal_anae", "category": "commerce", "name_ar": "الوكالة الوطنية للمقاول الذاتي (ANAE)", "url": "https://anae.dz", "ministry": "وزارة اقتصاد المعرفة والمؤسسات الناشئة"},
    {"id": "portal_startup", "category": "commerce", "name_ar": "بوابة المؤسسات الناشئة والمشاريع المبتكرة (Startup.dz)", "url": "https://startup.dz", "ministry": "وزارة اقتصاد المعرفة والمؤسسات الناشئة"},
    {"id": "portal_nesda", "category": "commerce", "name_ar": "الوكالة الوطنية لدعم وتنمية المقاولاتية (NESDA)", "url": "https://nesda.dz", "ministry": "وزارة اقتصاد المعرفة"},
    {"id": "portal_minha", "category": "employment", "name_ar": "منصة منحة البطالة (ANEM Minha)", "url": "https://minha.anem.dz", "ministry": "وزارة العمل والتشغيل"},
    {"id": "portal_wassit", "category": "employment", "name_ar": "منصة الوسيط للبحث عن عمل وتجديد بطاقة ANEM", "url": "https://wassitonline.anem.dz", "ministry": "الوكالة الوطنية للتشغيل"},
    {"id": "portal_elhanaa", "category": "social", "name_ar": "فضاء الهناء (CNAS — الشفاء، شهادة الانتساب، العطل المرضية)", "url": "https://elhanaa.cnas.dz", "ministry": "CNAS"},
    {"id": "portal_damancom", "category": "social", "name_ar": "منصة ضمانكم (CASNOS — التجار والمقاولون الذاتيون)", "url": "https://damancom.casnos.dz", "ministry": "CASNOS"},
    {"id": "portal_cnr", "category": "social", "name_ar": "الصندوق الوطني للتقاعد (CNR — تطبيق RetraiteDz)", "url": "https://cnr.dz", "ministry": "CNR"},
    {"id": "portal_progres", "category": "education", "name_ar": "بوابة بروغريس (التسجيل الجامعي، المنحة، المعادلة)", "url": "https://progres.mesrs.dz", "ministry": "وزارة التعليم العالي"},
    {"id": "portal_onec", "category": "education", "name_ar": "الديوان الوطني للامتحانات والمسابقات (BAC / BEM)", "url": "https://bac.onec.dz", "ministry": "وزارة التربية الوطنية"},
    {"id": "portal_dgfp", "category": "employment", "name_ar": "بوابة مسابقات التوظيف في الوظيف العمومي", "url": "https://concours-fonction-publique.gov.dz", "ministry": "المديرية العامة للوظيفة العمومية"},
    {"id": "portal_eccp", "category": "post", "name_ar": "بوابة ECCP لبريد الجزائر (البطاقة الذهبية، الصكوك، الرصيد)", "url": "https://eccp.poste.dz", "ministry": "بريد الجزائر"},
    {"id": "portal_baridiweb", "category": "post", "name_ar": "بريدي واب (BaridiWeb — التحويلات عبر المتصفح)", "url": "https://baridiweb.poste.dz", "ministry": "بريد الجزائر"},
    {"id": "portal_ems", "category": "post", "name_ar": "البريد السريع EMS الجزائر وتتبع الطرود", "url": "https://www.ems.dz", "ministry": "EMS Champion Post"},
    {"id": "portal_aadl", "category": "housing", "name_ar": "الوكالة الوطنية لتحسين السكن وتطويره (AADL)", "url": "https://www.aadl.com.dz", "ministry": "وزارة السكن"},
    {"id": "portal_sonelgaz", "category": "utilities", "name_ar": "سونلغاز (دفع الفواتير وطلب العداد أونلاين)", "url": "https://www.sonelgaz.dz", "ministry": "Sonelgaz"},
    {"id": "portal_at", "category": "utilities", "name_ar": "اتصالات الجزائر (تعبئة Idoom Fibre/ADSL/4G)", "url": "https://www.algerietelecom.dz", "ministry": "Algérie Télécom"},
    {"id": "portal_douane", "category": "customs", "name_ar": "المديرية العامة للجمارك الجزائرية", "url": "https://www.douane.gov.dz", "ministry": "الجمارك الجزائرية"},
    {"id": "portal_hadj", "category": "travel", "name_ar": "البوابة الجزائرية للحج (ONPO)", "url": "https://bawabetelhadj.dz", "ministry": "الديوان الوطني للحج والعمرة"},
    {"id": "portal_sntf", "category": "transport", "name_ar": "الشركة الوطنية للنقل بالسكك الحديدية (مواقيت القطارات SNTF)", "url": "https://www.sntf.dz", "ministry": "SNTF"},
    {"id": "portal_airalgerie", "category": "transport", "name_ar": "الخطوط الجوية الجزائرية (حجز وتذاكر)", "url": "https://airalgerie.dz", "ministry": "Air Algérie"},
    {"id": "portal_joradp", "category": "law", "name_ar": "الجريدة الرسمية للجمهورية الجزائرية (الأمانة العامة للحكومة)", "url": "https://www.joradp.dz", "ministry": "الأمانة العامة للحكومة"},
    {"id": "portal_satim", "category": "finance", "name_ar": "ساتيم — الدفع الإلكتروني ببطاقة CIB في الجزائر", "url": "https://www.satim.dz", "ministry": "SATIM"},
]

OPEN_SOURCE_PROJECTS: List[Dict[str, Any]] = [
    {
        "name": "GeoAlgeria (@geoalgeria)",
        "repo": "https://github.com/yasserstudio/geoalgeria",
        "license": "MIT",
        "category": "geography_infrastructure",
        "records": "85,250+ records (27 packages)",
        "integrated_in_kit": True,
        "description_ar": "أكبر مشروع بيانات جغرافية ومرافق عمومية مفتوح المصدر للجزائر: المطارات، الجامعات، مكاتب التوصيل (650 Stop-Desk)، البنوك، البريد، الصحة، السكك الحديدية، ANEM والمدارس عبر 69 ولاية.",
    },
    {
        "name": "Leblad (dzcode-io/leblad)",
        "repo": "https://github.com/dzcode-io/leblad",
        "license": "MIT",
        "category": "geography_admin",
        "records": "Wilayas, Dairas, Communes & Zip Codes",
        "integrated_in_kit": True,
        "description_ar": "مكتبة مجتمع dzcode.io الشهيرة للتقسيم الإداري الجزائري، الرموز البريدية، والولايات المجاورة.",
    },
    {
        "name": "Kuliya (dzcode-io/kuliya)",
        "repo": "https://github.com/dzcode-io/kuliya",
        "license": "MIT",
        "category": "education",
        "records": "Algerian Universities & Faculties Hierarchy",
        "integrated_in_kit": True,
        "description_ar": "قاعدة بيانات مفتوحة المصدر لهيكلة الكليات والمعاهد والتخصصات في الجامعات الجزائرية (USTHB, USTO, UBMA, UMMTO...).",
    },
    {
        "name": "dzcode.io",
        "repo": "https://github.com/dzcode-io/dzcode.io",
        "license": "MIT",
        "category": "community",
        "records": "Algerian Open-Source Community Hub",
        "integrated_in_kit": False,
        "description_ar": "منصة ومجتمع المطورين الجزائريين للمشاريع مفتوحة المصدر.",
    },
    {
        "name": "Algeria-Cities (othmanus/algeria-cities)",
        "repo": "https://github.com/othmanus/algeria-cities",
        "license": "Public Community Data",
        "category": "geography_admin",
        "records": "1,541 Communes across Wilayas",
        "integrated_in_kit": True,
        "description_ar": "أشهر قاعدة بيانات عربية/لاتينية للبلديات والدوائر والولايات الجزائرية بصيغ JSON وSQL وCSV.",
    },
    {
        "name": "Algeria-GeoJSON (fr33dz/Algeria-geojson)",
        "repo": "https://github.com/fr33dz/Algeria-geojson",
        "license": "Open GeoJSON",
        "category": "geography_maps",
        "records": "Polygon Borders for Wilayas & Communes",
        "integrated_in_kit": False,
        "description_ar": "حدود وخرائط GeoJSON دقيقة للولايات والدوائر والبلديات الجزائرية للاستعمال مع Leaflet وMapbox.",
    },
    {
        "name": "ELNER-DZ",
        "repo": "https://huggingface.co/datasets/HadjerHaninebgt7878/ELNER-DZ",
        "license": "Open Research",
        "category": "nlp_ner",
        "records": "Algerian NER & Entity Linking Corpus",
        "integrated_in_kit": True,
        "description_ar": "مجموعة بيانات مفتوحة لاستخراج الكيانات المسماة (NER) وربطها باللهجة الجزائرية والأرابزي (مدعومة في import_open_algerian_sources.py).",
    },
    {
        "name": "DziriEval & MMLU Algerian Darija",
        "repo": "https://huggingface.co/datasets/algerian-nlp/DziriEval",
        "license": "Open Research",
        "category": "nlp_eval",
        "records": "Algerian LLM Reasoning Benchmarks",
        "integrated_in_kit": True,
        "description_ar": "مقاييس تقييم نماذج الذكاء الاصطناعي بالدارجة الجزائرية.",
    },
    {
        "name": "AlgerianLegalBench & Algerian Law Articles",
        "repo": "https://huggingface.co/datasets/himibraa/AlgerianLegalBench",
        "license": "Open Research",
        "category": "law_rag",
        "records": "Algerian Statutes & Family Law QA",
        "integrated_in_kit": True,
        "description_ar": "نصوص ومواد قانونية جزائرية وأسئلة قانون الأسرة قابلة للاستيراد مباشرة إلى DarjaRAG.",
    },
    {
        "name": "Tamazight-NLP (DGLAI & AmaWar)",
        "repo": "https://huggingface.co/Tamazight-NLP",
        "license": "Open Research",
        "category": "tamazight",
        "records": "Kabyle / Tamazight Parallel Corpora",
        "integrated_in_kit": True,
        "description_ar": "موارد مفتوحة للغة الأمازيغية والقبائلية مدعومة في مستورد الحزم للـ RAG.",
    },
    {
        "name": "DarjaCore (Algerian-Darja-QA & Forum Posts)",
        "repo": "https://huggingface.co/DarjaCore",
        "license": "Open Research",
        "category": "nlp_llm",
        "records": "398K QA + Millions of Forum Posts",
        "integrated_in_kit": True,
        "description_ar": "مجموعات ضخمة للأسئلة والأجوبة والمحادثات بالدارجة الجزائرية لتدريب النماذج اللغوية.",
    },
]

# Full mapping of GeoAlgeria package -> raw json relative path for on-demand heavy packs
GEOALGERIA_PACK_MAP: Dict[str, str] = {
    "agriculture": "packages/agriculture/data/agriculture.json",
    "aviation": "packages/aviation/data/airports.json",
    "banques": "packages/banques/data/branches.json",
    "cliniques": "packages/cliniques/data/cliniques.json",
    "culture": "packages/culture/data/culture.json",
    "djezzy": "packages/djezzy/data/stores.json",
    "emploi": "packages/emploi/data/alem.json",
    "enseignement-superieur": "packages/enseignement-superieur/data/institutions.json",
    "ferroviaire": "packages/ferroviaire/data/stations.json",
    "gares-routieres": "packages/gares-routieres/data/stations.json",
    "livraison": "packages/livraison/data/stopdesks.json",
    "ooredoo": "packages/ooredoo/data/stores.json",
    "pharmacies": "packages/pharmacies/data/pharmacies.json",
    "poste": "packages/poste/data/offices.json",
    "protection-civile": "packages/protection-civile/data/protection-civile.json",
    "sante": "packages/sante/data/sante.json",
    "tourisme": "packages/tourisme/data/tourisme.json",
}


def _fetch_json(url: str) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "darja-nlp-kit/2.5"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def _extract_list(obj: Any) -> List[Dict[str, Any]]:
    if isinstance(obj, list):
        return [x for x in obj if isinstance(x, dict)]
    if isinstance(obj, dict):
        for k in ("data", "items", "records", "stations", "airports", "banks", "institutions", "stopdesks", "carriers"):
            if isinstance(obj.get(k), list):
                return [x for x in obj[k] if isinstance(x, dict)]
        for v in obj.values():
            if isinstance(v, list) and v and isinstance(v[0], dict):
                return v
    return []


def _wcode(val: Any) -> int | None:
    if val is None:
        return None
    s = str(val).strip()
    return int(s) if s.isdigit() else None


def build_core_services() -> Path:
    print("[1/6] Fetching MIT @geoalgeria/aviation (36 airports)...")
    airports_raw = _extract_list(_fetch_json(f"{GEO_BASE}/packages/aviation/data/airports.json"))
    airports = [
        {
            "id": a.get("id"),
            "name": a.get("name"),
            "wilaya_code": _wcode(a.get("wilaya_code")),
            "iata": (a.get("refs") or {}).get("iata"),
            "icao": (a.get("refs") or {}).get("icao"),
            "lat": round(float(a["lat"]), 4) if a.get("lat") is not None else None,
            "lng": round(float(a["lng"]), 4) if a.get("lng") is not None else None,
        }
        for a in airports_raw
    ]

    print("[2/6] Fetching MIT @geoalgeria/gares-routieres (74 intercity bus stations)...")
    bus_raw = _extract_list(_fetch_json(f"{GEO_BASE}/packages/gares-routieres/data/stations.json"))
    bus_stations = [
        {
            "id": b.get("id"),
            "name": b.get("name"),
            "name_ar": b.get("name_ar"),
            "wilaya_code": _wcode(b.get("wilaya_code")),
            "commune": b.get("commune"),
            "lat": round(float(b["lat"]), 4) if b.get("lat") is not None else None,
            "lng": round(float(b["lng"]), 4) if b.get("lng") is not None else None,
        }
        for b in bus_raw
    ]

    print("[3/6] Fetching MIT @geoalgeria/enseignement-superieur (171 universities & institutes)...")
    uni_raw = _extract_list(_fetch_json(f"{GEO_BASE}/packages/enseignement-superieur/data/institutions.json"))
    universities = [
        {
            "id": u.get("id"),
            "name": u.get("name"),
            "name_ar": u.get("name_ar"),
            "wilaya_code": _wcode(u.get("wilaya_code")),
            "commune": u.get("commune"),
            "type": u.get("type") or u.get("category"),
            "website": u.get("website"),
        }
        for u in uni_raw
    ]

    print("[4/6] Fetching MIT @geoalgeria/livraison (carriers + 650 real COD stop-desks)...")
    carriers_raw = _extract_list(_fetch_json(f"{GEO_BASE}/packages/livraison/data/carriers.json"))
    carriers = [
        {
            "id": c.get("id"),
            "name": c.get("name"),
            "website": c.get("website"),
            "cod": bool(c.get("cod", True)),
            "type": c.get("type"),
        }
        for c in carriers_raw
    ]
    desks_raw = _extract_list(_fetch_json(f"{GEO_BASE}/packages/livraison/data/stopdesks.json"))
    stopdesks = [
        {
            "id": d.get("id"),
            "carrier": d.get("carrier") or d.get("carrier_id") or d.get("operator"),
            "name": d.get("name"),
            "wilaya_code": _wcode(d.get("wilaya_code")),
            "commune": d.get("commune"),
            "address": (d.get("address") or "")[:90] or None,
        }
        for d in desks_raw
    ]

    print("[5/6] Fetching MIT @geoalgeria/emploi (331 ANEM employment agencies)...")
    awem_raw = _extract_list(_fetch_json(f"{GEO_BASE}/packages/emploi/data/awem.json"))
    alem_raw = _extract_list(_fetch_json(f"{GEO_BASE}/packages/emploi/data/alem.json"))
    anem_agencies = [
        {
            "id": a.get("id"),
            "name": a.get("name"),
            "type": a.get("type") or "ALEM",
            "wilaya_code": _wcode(a.get("wilaya_code")),
            "address": (a.get("address") or "")[:90] or None,
        }
        for a in (awem_raw + alem_raw)
    ]

    print("[6/6] Fetching MIT @geoalgeria/banques (official Algerian banks directory)...")
    banks_raw = _extract_list(_fetch_json(f"{GEO_BASE}/packages/banques/data/banks.json"))
    banks = [
        {
            "id": b.get("id") or b.get("code"),
            "code": b.get("code") or b.get("bank_code"),
            "name": b.get("name") or b.get("short_name"),
            "name_ar": b.get("name_ar"),
            "type": b.get("type") or b.get("ownership") or b.get("category"),
            "swift": b.get("swift") or b.get("bic"),
            "website": b.get("website"),
        }
        for b in banks_raw
    ]

    payload = {
        "version": "1.0.0",
        "description": "Integrated MIT-licensed Algerian public infrastructure (GeoAlgeria) + official portals, banks, emergency/USSD codes, and open-source ecosystem catalog.",
        "attribution": {
            "geoalgeria": "https://github.com/yasserstudio/geoalgeria (MIT License; factual public institutional listings)",
            "leblad": "https://github.com/dzcode-io/leblad (MIT License)",
            "kuliya": "https://github.com/dzcode-io/kuliya (MIT License)",
        },
        "counts": {
            "airports": len(airports),
            "bus_stations": len(bus_stations),
            "higher_education": len(universities),
            "delivery_carriers": len(carriers),
            "delivery_stopdesks": len(stopdesks),
            "anem_agencies": len(anem_agencies),
            "banks": len(banks),
            "emergency_and_ussd": len(EMERGENCY_AND_USSD),
            "official_portals": len(OFFICIAL_PORTALS),
            "open_source_projects": len(OPEN_SOURCE_PROJECTS),
        },
        "airports": airports,
        "bus_stations": bus_stations,
        "higher_education": universities,
        "delivery_carriers": carriers,
        "delivery_stopdesks": stopdesks,
        "anem_agencies": anem_agencies,
        "banks": banks,
        "emergency_and_ussd": EMERGENCY_AND_USSD,
        "official_portals": OFFICIAL_PORTALS,
        "open_source_projects": OPEN_SOURCE_PROJECTS,
    }

    out = ROOT / "data" / "algerian_services.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[DONE] Wrote {out} ({out.stat().st_size / 1024:.1f} KB) | counts={payload['counts']}")

    write_open_sources_md(payload["counts"])
    return out


def write_open_sources_md(counts: Dict[str, int]) -> None:
    md = f"""# المصادر والمشاريع الجزائرية المفتوحة المصدر المدمجة — Open-Source Attribution

يعتمد مشروع **darja-nlp-kit** على مبدأ التكامل المفتوح مع منظومة المطورين والباحثين الجزائريين، مع احترام كامل للتراخيص ونسب الفضل لأصحابه.

## 1. البيانات المدمجة مباشرة داخل نواة المشروع (MIT / بيانات عمومية)

| المشروع | الترخيص | البيانات المدمجة في `darja-nlp-kit` | الرابط |
|---|---|---|---|
| **GeoAlgeria (`@geoalgeria`)** | MIT License | `{counts['delivery_stopdesks']}` مكتب توصيل COD (`livraison`) • `{counts['anem_agencies']}` وكالة تشغيل (`emploi`) • `{counts['higher_education']}` جامعة ومعهد (`enseignement-superieur`) • `{counts['bus_stations']}` محطة برية (`gares-routieres`) • `{counts['airports']}` مطاراً (`aviation`) • `{counts['banks']}` بنكاً (`banques`) | [yasserstudio/geoalgeria](https://github.com/yasserstudio/geoalgeria) |
| **Leblad (`dzcode-io/leblad`)** | MIT License | التقسيم الإداري للولايات والدوائر والرموز البريدية | [dzcode-io/leblad](https://github.com/dzcode-io/leblad) |
| **Kuliya (`dzcode-io/kuliya`)** | MIT License | هيكلة الكليات والجامعات الجزائرية | [dzcode-io/kuliya](https://github.com/dzcode-io/kuliya) |
| **Algeria-Cities** | Community Data | 1,541 بلدية عبر الـ 69 ولاية الجزائرية | [othmanus/algeria-cities](https://github.com/othmanus/algeria-cities) |

## 2. مزامنة الحزم الضخمة الاختيارية (+85,000 سجل إضافي في `data/packs/`)

للحفاظ على سرعة وخفة حزمة `PyPI` و `npm`، يمكنك تحميل أي من حزم **GeoAlgeria** الكاملة (البريد `5,930`، الصيدليات `3,810`، المستشفيات `659`، القطارات `691`، الحماية المدنية `880`، التراث `1,083`، السياحة `4,321`...) وإدماجها تلقائياً في محرك `DarjaRAG` بأمر واحد:

```bash
# تحميل حزم مختارة:
python scripts/sync_open_algerian_projects.py --pack poste,sante,ferroviaire,pharmacies,culture

# أو تحميل جميع الحزم المتاحة:
python scripts/sync_open_algerian_projects.py --pack all
```

ولاستيراد مجموعات NLP والقانون والأمازيغية من Hugging Face (`ELNER-DZ`, `AlgerianLegalBench`, `Tamazight-NLP`, `DarjaCore`):
```bash
python scripts/collect_open_datasets.py --profile core
python scripts/import_open_algerian_sources.py --help
```
"""
    (ROOT / "OPEN_SOURCES.md").write_text(md, encoding="utf-8")
    print("[DONE] Wrote OPEN_SOURCES.md")


def sync_heavy_packs(pack_names: List[str]) -> None:
    packs_dir = ROOT / "data" / "packs"
    packs_dir.mkdir(parents=True, exist_ok=True)
    targets = list(GEOALGERIA_PACK_MAP.keys()) if "all" in pack_names else [p for p in pack_names if p in GEOALGERIA_PACK_MAP]
    for name in targets:
        rel = GEOALGERIA_PACK_MAP[name]
        print(f"[PACK] Downloading @geoalgeria/{name} ...")
        try:
            raw = _extract_list(_fetch_json(f"{GEO_BASE}/{rel}"))
        except Exception as exc:
            print(f"  [WARN] Skipped {name}: {exc}")
            continue
        entries = []
        for idx, row in enumerate(raw):
            title = str(row.get("name_ar") or row.get("name") or f"{name} #{idx + 1}").strip()
            w = row.get("wilaya_code") or ""
            comm = row.get("commune") or ""
            addr = row.get("address") or ""
            entries.append({
                "id": f"geo_{name}_{idx + 1:05d}",
                "category": f"geoalgeria_{name}",
                "title_ar": title,
                "keywords": [k for k in [name, str(w), str(comm), str(row.get("name") or "")] if k],
                "content_ar": f"{title} — الولاية: {w} | البلدية: {comm} | العنوان: {addr}".strip(" |—"),
            })
        out = packs_dir / f"pack_geoalgeria_{name}.json"
        out.write_text(json.dumps({"source": f"@geoalgeria/{name}", "license": "MIT", "entries": entries}, ensure_ascii=False), encoding="utf-8")
        print(f"  [OK] {out.name}: {len(entries)} records")


def main() -> None:
    ap = argparse.ArgumentParser(description="Sync MIT open-source Algerian datasets into darja-nlp-kit")
    ap.add_argument("--pack", help="Comma-separated heavy GeoAlgeria packs to build into data/packs/ (or 'all')")
    args = ap.parse_args()
    if args.pack:
        sync_heavy_packs([p.strip() for p in args.pack.split(",") if p.strip()])
    else:
        build_core_services()


if __name__ == "__main__":
    main()
