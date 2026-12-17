# المصادر والمشاريع الجزائرية المفتوحة المصدر المدمجة — Open-Source Attribution

يعتمد مشروع **darja-nlp-kit** وبحيرة المعرفة الجزائرية (**Algerian Knowledge Lake v4 & AI Data Factory v4**) على مبدأ التكامل المفتوح مع منظومة المطورين والباحثين والجامعات الجزائرية، مع احترام كامل للتراخيص ونسب الفضل لكل مصدر.

---

## 1. البيانات المدمجة مباشرة داخل نواة المشروع (`packages/python` & `packages/js` — `4.83 MB` بصفر تبعيات)

| المشروع | الترخيص | البيانات المدمجة في النواة | الرابط |
|---|---|---|---|
| **GeoAlgeria (`@geoalgeria`)** | MIT License | `650` مكتب توصيل COD • `331` وكالة تشغيل ANEM • `171` جامعة ومعهد • `74` محطة برية • `36` مطاراً • `21` بنكاً | [yasserstudio/geoalgeria](https://github.com/yasserstudio/geoalgeria) |
| **Leblad (`dzcode-io/leblad`)** | MIT License | التقسيم الإداري للولايات والدوائر والرموز البريدية | [dzcode-io/leblad](https://github.com/dzcode-io/leblad) |
| **Kuliya (`dzcode-io/kuliya`)** | MIT License | هيكلة الكليات والمعاهد والتخصصات في الجامعات الجزائرية | [dzcode-io/kuliya](https://github.com/dzcode-io/kuliya) |
| **Algeria-Cities** | Community Data | 1,541 بلدية عبر الـ 69 ولاية الجزائرية (القانون 26-06) | [othmanus/algeria-cities](https://github.com/othmanus/algeria-cities) |
| **25 مشروعاً جزائرياً مفتوح المصدر** | MIT / CC-BY / CC0 | مسجلة ومفهرسة في `data/algerian_services.json` (تضم UpGrowth-dz، DZOpenSource، izirento، hartemyaakoub، dzship، dibabdelkrimyt98...) | [algerian_services.json](data/algerian_services.json) |

---

## 2. بحيرة المعرفة الجزائرية الضخمة v4 (`algerian_knowledge_lake.db` — SQLite FTS5 + DarjaPhonex + RRF)

تُبنى محلياً عبر `scripts/collect_mega_algerian_sources.py` و`scripts/build_algerian_knowledge_lake.py` (على قرص منفصل `D:/darja_ai_lake` أو `DARJA_LAKE_DIR`) وتدمج **346,062 سجلاً جزائرياً مهيكلاً وموثقاً** (`579.15 MB` قاعدة SQLite FTS5 + **`1,837,096` مفتاحاً صوتياً `DarjaPhonex`**) عبر **69/69 ولاية** و**16 مجالاً نقياً**:

| المجال | المشروع / المصدر المفتوح | الترخيص | المحتوى المفهرس |
|---|---|---|---|
| **العقار والسكن (`110,105`)** | [callioua/algerian-real-estate](https://huggingface.co/datasets/callioua/algerian-real-estate) • [izirento/izirento-algeria-rent-index](https://github.com/izirento/izirento-algeria-rent-index) | Open Community / CC-BY-4.0 | **110,000** إعلان عقاري جزائري منقّى من البيانات الشخصية (قانون 18-07) + قواعد الكراء القانونية (القانون 07-05) |
| **القانون والدستور والجريدة الرسمية (`67,815`)** | [Local-RAG-for-Algerian-Law](https://github.com/nisbenz/Local-RAG-for-Algerian-Law) • [plf-2027-dz](https://github.com/monaam/plf-2027-dz) • [UpGrowth-dz/algeria-open-data](https://github.com/UpGrowth-dz/algeria-open-data) • [justicedao/ipfs_algeria_laws_ir](https://huggingface.co/datasets/justicedao/ipfs_algeria_laws_ir) • [zeynou09 (articles / traffic_law_v2 / family_law_v3)](https://huggingface.co/zeynou09) • [AlgerianLegalBench](https://huggingface.co/datasets/himibraa/AlgerianLegalBench) | MIT / CC-BY-4.0 / Open Legal | القانون المدني (`1,915`) • الدستور (`232`) • PLF-2027 (`28`) • `54,920` فقرة ومادة من الجريدة الرسمية JORADP • أرشيف `5,288` عدداً من الجريدة الرسمية (1962–2026) • `1,320` مادة وسؤال قانوني للأسرة والعقوبات والمرور |
| **الأمازيغية والقبائلية وتيفيناغ (`31,745`)** | [taqbaylit (kabyle-verbs / kabyle-toponyms / Kabyle_Road_Traffic_Code)](https://huggingface.co/taqbaylit) • [Tamazight-NLP (1002-Proverbs / DGLAI / AmaWar)](https://huggingface.co/Tamazight-NLP) • [Agurzil-Amazigh/tafsut-lexique-mathematiques-kabyle](https://huggingface.co/datasets/Agurzil-Amazigh/tafsut-lexique-mathematiques-kabyle) • [ffatty/plaintext-wikipedia-full-kabyle](https://huggingface.co/datasets/ffatty/plaintext-wikipedia-full-kabyle) | CC-BY-4.0 / CC-BY-SA-4.0 / ODbL | **`8,849`** اسم مكان أمازيغي جزائري • **`6,166`** فعل قبائلي مصرّف • **`5,000`** مصطلح رياضيات بالقبائلية • **`4,979`** مقال ويكيبيديا قبائلية كاملة • `1,830` DGLAI • `1,254` AmaWar • `1,002` مثل أمازيغي • `204` قاعدة لقانون المرور بالقبائلية |
| **البنية التحتية والجغرافيا (`27,057`)** | [yasserstudio/geoalgeria](https://github.com/yasserstudio/geoalgeria) (44 ملفاً MIT) | MIT License | `20,759` مسجداً • `11,847` مدرسة • `12,180` نقطة موبيليس + شبكات 5G • `5,229` منشأة رياضية • `2,334` دار شباب • `1,963` مركز تكوين مهني CFPA • `1,599` محطة حافلات • `880` حماية مدنية • `691` محطة قطار • `4,258` معلماً وموقعاً سياحياً وحماماً معدنياً |
| **الصحة والأدوية (`24,078`)** | [Nomenclature des Médicaments Algérie (MIPH)](https://github.com/mahmoudBens/Nomenclature-des-medicaments-en-algerie) • [OSM Algeria Health Facilities](https://huggingface.co/datasets/electricsheepafrica/africa-health-facilities-algeria) • GeoAlgeria (`sante`, `cliniques`, `pharmacies`) | Official Public / ODbL / MIT | **`4,627`** دواءً مسجلاً في النومونكلاتور الوطني للأدوية • **`6,168`** مرفقاً صحياً من OpenStreetMap • `3,808` صيدلية • `1,902` عيادة • `659` مستشفى |
| **التعليم والبحث العلمي (`19,700`)** | [DarjaCore/asjp-cerist](https://huggingface.co/datasets/DarjaCore/asjp-cerist) • [dzcode-io/kuliya](https://github.com/dzcode-io/kuliya) • [dibabdelkrimyt98/json-files-data-algeria](https://github.com/dibabdelkrimyt98/json-files-data-algeria) • [tkawen/algeria-training-catalogue](https://huggingface.co/datasets/tkawen/algeria-training-catalogue) | ASJP Open / MIT / CC-BY-4.0 | **`21,503`** ورقة علمية محكّمة (ASJP — CERIST) • `205` جامعة وكلية • `115` إقامة جامعية ONOU • `15` ميداناً وشعبة جامعية • `66` دورة تكوينية |
| **الاقتصاد والأعمال والمحاسبة (`16,532`)** | [UpGrowth-dz/algeria-open-data](https://github.com/UpGrowth-dz/algeria-open-data) • [DZOpenSource/open-datasets](https://github.com/DZOpenSource/open-datasets) • [World Bank Algeria](https://huggingface.co/datasets/electricsheepafrica/africa-world-bank-combined-indicators-for-algeria) • [Algeria Ports](https://huggingface.co/datasets/electricsheepafrica/africa-ports-algeria) • [WFP Algeria Food Prices](https://huggingface.co/datasets/electricsheepafrica/africa-wfp-food-prices-for-algeria) | CC-BY-4.0 / MIT | **`2,136`** رمز سجل تجاري CNRC 2026 • **`1,564`** رمز مقاول ذاتي ANAE 2026 • **`641`** حساب نظام محاسبي SCF • **`2,263`** مؤشراً اقتصادياً للبنك الدولي • `239` سلسلة أسعار غذاء WFP • `72` سجل نشاط موانئ الجزائر • `5,929` مكتب بريد وDAB • `1,704` فرعاً بنكياً |
| **الموسوعة والأعلام والدارجة والتوصيل** | Wikipedia (`ar` • `kab` • `fr` • `en`) • Wikidata CC0 (`algeria`) • [awras/algerian-darija-dictionary-v1](https://huggingface.co/datasets/awras/algerian-darija-dictionary-v1) • [hartemyaakoub/algeria-cod-shipping-tariff](https://github.com/hartemyaakoub/algeria-cod-shipping-tariff) • [DZBuild-com/dzship](https://github.com/DZBuild-com/dzship) | CC-BY-SA 4.0 / CC0-1.0 / MIT | **`9,434`** مقال ويكيبيديا • **`6,788`** كيان Wikidata جزائري (أعلام، مدن، مؤسسات، أندية) • **`4,636`** مدخلاً في قاموس أوراس للدارجة • تسعيرات COD لـ **69 ولاية** + `102` شركة توصيل |

---

## 3. مصنع بيانات تدريب الذكاء الاصطناعي v4 (`build_ai_training_factory.py` — `3,674,963` صفاً / `~136.4M` توكن)

يعالج المصنع بأمان كامل (**Constant-RAM Bloom-Banded MinHash LSH** بذاكرة ثابتة `256 MB` أزال `281,965` مكرراً قريباً و`822,038` مكرراً مطابقاً + **13-gram Decontamination** ضد `18,519` سؤالاً مرجعياً عبر **12 اختباراً** أزال `1,820` تسرباً + **Law 18-07 PII Scrubber** حجب `8,209` معلومة شخصية + **حجر مكافحة التلوث** عزل `398,014` ترجمة آلية رديئة و`17,775` صفاً مغربياً و`7,647` مشرقياً و`75,298` نصاً طبياً مبتوراً):

- **التدريب المسبق (`Pretrain`):** **`2,607,683` صفاً نظيفاً (`~96.57M` توكن)** مقسّمة إلى `Tier-1 Gold` و`Tier-2 Silver` عبر 16 مجالاً (ZSTD Parquet) — تضم `awras/lahja-dataset-v1` (`+500,000`), `DarjaCore Telegram` (`+450,000`), `DarjaCore Forums` (`+250,000`), `Hillal Kabyle` (`+450,007`), `Imsidag UMMTO/HCA/UBouira + Taqbaylit + Kabyle Wiki` (`+559,833`), `asce3 Chat` (`+129,180`), `ayoubkirouane/Algerian-Darija` (`+144,970`), `Official Laws` (`+43,830`), `ASJP CERIST` (`+21,453`), `Algerian Podcast Corpus` (`+5,459`), `Wikipedia AR/KAB/FR/EN` (`+4,411`), `ashabrawy/did-Algiers` (`+1,516`)
- **ضبط التعليمات والوكلاء (`SFT Gold + Silver`):** **`220,257` صفاً (`~21.52M` توكن)** — تضم `awras/lahja-it-dataset-v1` (`+75,444` منظفة من هوية النماذج الخارجية مع فصل split التقييم), `81melody/algerian-realestate-intent` (`+9,877`), `CNRC + ANAE Business QA` (`+3,700`), `MCP 27-Tool-Use Trajectories` (`+1,917`), `MIPH Pharma QA` (`+4,610`), `Medical & Rehab QA` (`+21,506`), `Real-Estate NER` (`+6,430`), `EN↔DZ` (`+47,791`), `Kabyle↔FR` (`+19,845`), `Tifinagh↔AR` (`+24,883`), `Legal & Traffic/Family QA` (`+872`), `69-Wilaya Geo QA` (`+1,609`)
- **محاذاة التفضيل (`Gold DPO`):** **`1,706` زوجاً مقارناً** (`DziriAlign` + أزواج مضادة للهلوسة وحماية قانون 18-07 ومنع السكام)
- **الترجمة المتوازية (`Parallel`):** **`845,317` زوجاً** (`601,274` أمازيغية/قبائلية/تيفيناغ/تماشق [TAWNZA، Sifal، Taqbaylit، NLLB Tamasheq، Kabyle-Latin↔Tifinagh] • `207,805` دارجة↔إنجليزية [touati-kamel، asce3، awras] • `36,238` أرابزي↔عربية [arbml، medievalo، akhanafer، elkababi2 المصفى جزائرياً])

---

## 4. أوامر التشغيل وإعادة البناء والتدريب (Phase 1 + Phase 2 `DzQwen-7B`)

```bash
# 1. جمع المصادر المفتوحة الضخمة (5 ركائز، قابل للاستكمال التلقائي — يُخزَّن في D:/darja_open_sources)
python scripts/collect_mega_algerian_sources.py --pillars geoalgeria github wiki wikidata hf

# 2. بناء بحيرة المعرفة الجزائرية المفهرسة v4 (SQLite FTS5 + DarjaPhonex + Parquet)
python scripts/build_algerian_knowledge_lake.py

# 3. بناء مصنع بيانات تدريب AI المنقّاة والمقسمة حسب الجودة والتخصص (Parquet + Dataset Card)
python scripts/build_ai_training_factory.py

# 4. تصدير خلطات تدريب Qwen2.5-7B (CPT + SFT + DPO بصيغة ChatML مع SHA-256 manifest)
python scripts/prepare_qwen_training_mix.py --out-dir D:/darja_ai_lake/qwen_mix --cpt-target 200000 --sft-target 100000

# 5. فحص وتدريب DzQwen-7B بـ QLoRA / DPO والتقييم الموحد
python examples/fine_tune_dzqwen_qlora.py --stage sft --config-check
python scripts/eval_dz_llm.py --offline-baseline

# 6. البحث الفوري من سطر الأوامر (CLI)
darja-nlp lake-stats
darja-nlp lake-search "رمز المقاول الذاتي ANAE" --domain economy_finance
```
