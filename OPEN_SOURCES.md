# المصادر والمشاريع الجزائرية المفتوحة المصدر المدمجة — Open-Source Attribution

يعتمد مشروع **darja-nlp-kit** وبحيرة المعرفة الجزائرية (**Algerian Knowledge Lake & AI Data Factory**) على مبدأ التكامل المفتوح مع منظومة المطورين والباحثين والجامعات الجزائرية، مع احترام كامل للتراخيص ونسب الفضل لكل مصدر.

---

## 1. البيانات المدمجة مباشرة داخل نواة المشروع (`packages/python` & `packages/js` — <5 MB)

| المشروع | الترخيص | البيانات المدمجة في النواة | الرابط |
|---|---|---|---|
| **GeoAlgeria (`@geoalgeria`)** | MIT License | `650` مكتب توصيل COD • `331` وكالة تشغيل ANEM • `171` جامعة ومعهد • `74` محطة برية • `36` مطاراً • `21` بنكاً | [yasserstudio/geoalgeria](https://github.com/yasserstudio/geoalgeria) |
| **Leblad (`dzcode-io/leblad`)** | MIT License | التقسيم الإداري للولايات والدوائر والرموز البريدية | [dzcode-io/leblad](https://github.com/dzcode-io/leblad) |
| **Kuliya (`dzcode-io/kuliya`)** | MIT License | هيكلة الكليات والمعاهد والتخصصات في الجامعات الجزائرية | [dzcode-io/kuliya](https://github.com/dzcode-io/kuliya) |
| **Algeria-Cities** | Community Data | 1,541 بلدية عبر الـ 69 ولاية الجزائرية (القانون 26-06) | [othmanus/algeria-cities](https://github.com/othmanus/algeria-cities) |

---

## 2. بحيرة المعرفة الجزائرية الضخمة (`algerian_knowledge_lake.db` — SQLite FTS5 + DarjaPhonex + RRF)

تُبنى محلياً عبر `scripts/collect_mega_algerian_sources.py` و `scripts/build_algerian_knowledge_lake.py` (على قرص منفصل `D:/darja_ai_lake` أو `DARJA_LAKE_DIR`) وتدمج **184,882 سجلاً جزائرياً مهيكلاً وموثقاً** (`350.66 MB` قاعدة SQLite FTS5 + DarjaPhonex) عبر 69/69 ولاية:

| المجال | المشروع / المصدر المفتوح | الترخيص | المحتوى |
|---|---|---|---|
| **البنية التحتية (31 قطاعاً)** | [yasserstudio/geoalgeria](https://github.com/yasserstudio/geoalgeria) (44 ملفاً) | MIT License | 20,759 مسجداً • 11,847 مدرسة • 5,229 منشأة رياضية • 5,929 مكتب بريد وDAB • 3,808 صيدلية • 2,334 دار شباب • 1,963 مركز تكوين مهني CFPA • 1,902 عيادة • 1,704 فرع بنكي • 1,599 محطة حافلات • 4,258 معلم وموقع سياحي وحمام معدني • 1,081 مرفق ثقافي • 880 حماية مدنية • 691 محطة قطار • 659 مستشفى • 196 مرفقاً فلاحياً • شبكات 5G ونقاط موبيليس/جيزي/أوريدو |
| **الأدوية والصيدلة الرسمية** | [Nomenclature des Médicaments Algérie](https://github.com/mahmoudBens/Nomenclature-des-medicaments-en-algerie) | Public Official Data (MIPH) | 4,627 دواءً مسجلاً في النومونكلاتور الوطني للأدوية في الجزائر (DCI، العلامة، الجرعة، المخبر، السعر المرجعي، التعويض) |
| **القانون والدستور والمالية** | [Local-RAG-for-Algerian-Law](https://github.com/nisbenz/Local-RAG-for-Algerian-Law) • [plf-2027-dz](https://github.com/monaam/plf-2027-dz) • [algerian-law-articles](https://huggingface.co/datasets/zeynou09/algerian-law-articles) • [AlgerianLegalBench](https://huggingface.co/datasets/himibraa/AlgerianLegalBench) • [ipfs_algeria_laws_ir](https://huggingface.co/datasets/justicedao/ipfs_algeria_laws_ir) | MIT / Open Legal | **52,115 سجلاً قانونياً**: القانون المدني الجزائري الكامل (`1,915`) • الدستور الجزائري (`232`) • مشروع قانون المالية (15 فصلاً) • 907 مواد من قوانين الأسرة والعقوبات والمرور • سجل النصوص التشريعية لـ AlgerianLegalBench • 45,000 مادة ونص من الجريدة الرسمية JORADP |
| **البحث العلمي الجزائري** | [DarjaCore/asjp-cerist](https://huggingface.co/datasets/DarjaCore/asjp-cerist) | ASJP Open Academic | **21,503** ورقة وبحث علمي محكّم من البوابة الجزائرية للمجلات العلمية (ASJP — CERIST) |
| **الموسوعة الجزائرية** | Wikipedia (`ar` • `kab` • `fr`) | CC-BY-SA 4.0 | **3,118** مقالاً موسوعياً عن ولايات وتاريخ وثقافة واقتصاد وأعلام الجزائر (`945` بالعربية • `1,967` بالقبائلية • `206` بالفرنسية) |
| **التوصيل والجامعات** | [DZBuild-com/dzship](https://github.com/DZBuild-com/dzship) • [dzcode-io/kuliya](https://github.com/dzcode-io/kuliya) | MIT License | 102 شركة توصيل جزائرية + 205 جامعة وكلية وقسم جامعي |
| **الدارجة والأمازيغية** | [awras/algerian-darija-dictionary-v1](https://huggingface.co/datasets/awras/algerian-darija-dictionary-v1) • [taqbaylit/kabyle-verbs](https://huggingface.co/datasets/taqbaylit/kabyle-verbs) • [1002-Amazigh-Proverbs](https://huggingface.co/datasets/Tamazight-NLP/1002-Amazigh-Proverbs) • [tafsut-lexique-mathematiques-kabyle](https://huggingface.co/datasets/Agurzil-Amazigh/tafsut-lexique-mathematiques-kabyle) • [TAWNZA](https://huggingface.co/datasets/Tamazight-NLP/TAWNZA_TIFINAGH_ARABIC_DATASET) • [DGLAI & AmaWar](https://huggingface.co/Tamazight-NLP) | CC-BY-4.0 / Apache-2.0 | **4,636** مدخلاً في قاموس الدارجة أوراس • **6,166** فعل قبائلي مصرّف • **1,002** مثل أمازيغي • **5,000** مصطلح رياضيات بالقبائلية • **1,830** DGLAI • **1,254** AmaWar • **124,244** زوج تيفيناغ↔عربي (في المصنع المتوازي) |

---

## 3. مصنع بيانات تدريب الذكاء الاصطناعي (`build_ai_training_factory.py` — 1,973,102 صفاً / ~104.0M توكن)

يجمع ويعالج بأمان (MinHash LSH أزال `541,498` مكرراً + 13-gram Decontamination ضد `17,009` سؤالاً مرجعياً + Law 18-07 PII Scrubber حجب `2,771` معلومة شخصية + حجر مكافحة التلوث) المصادر الضخمة التالية:
- **التدريب المسبق (Pretrain):** `1,379,071` صفاً نظيفاً (`~84.11M` توكن) مقسّمة إلى `Tier-1 Gold` و`Tier-2 Silver` عبر 16 مجالاً (ZSTD Parquet)
- **ضبط التعليمات والوكلاء (SFT + 27 MCP Tools):** `120,223` صفاً (`~8.69M` توكن)
- **محاذاة التفضيل (Gold DPO):** `1,019` زوجاً مقارناً (DziriAlign + أزواج مضادة للهلوسة)
- **الترجمة المتوازية (Parallel):** `472,789` زوجاً (`Arabizi↔AR` • `EN↔DZ` • `Kabyle↔FR` • `Tifinagh↔AR`)
- `DarjaCore/algerian-darja-forum-posts` (MIT) • `DarjaCore/algerian-darja-sample` (MIT) • `asce3/algerian-chat-messages` (MIT)
- `ayoubkirouane/Algerian-Darija` (CC-BY-4.0) • `touati-kamel/TinyStories-Algerian-Darija` (MIT) • `touati-kamel/algerian-arabic-english-translation-50k` (Apache-2.0)
- `asce3/darja-english` • `Hillal-titouh/tamazight-kabyle-text` • `Sifal/Kabyle-French` • `algerian-nlp/DziriAlign` • `81melody/algerian-realestate-ner-dataset` • `arbml/Arabizi_Transliteration` • `Algerian Podcast Corpus`

### أوامر التشغيل وإعادة البناء الكاملة
```bash
# 1. جمع المصادر المفتوحة الضخمة (قابل للاستكمال التلقائي — يُخزَّن في D:/darja_open_sources)
python scripts/collect_mega_algerian_sources.py --pillars geoalgeria github wiki hf

# 2. بناء بحيرة المعرفة الجزائرية المفهرسة (SQLite FTS5 + DarjaPhonex + Parquet)
python scripts/build_algerian_knowledge_lake.py

# 3. بناء مصنع بيانات تدريب AI المنقّاة والمقسمة حسب الجودة والتخصص (Parquet + Dataset Card)
python scripts/build_ai_training_factory.py

# 4. البحث الفوري من سطر الأوامر (CLI)
darja-nlp lake-stats
darja-nlp lake-search "مستشفى مصطفى باشا" --domain health_medicine --wilaya 16
```
