# المصادر والمشاريع الجزائرية المفتوحة المصدر المدمجة — Open-Source Attribution

يعتمد مشروع **darja-nlp-kit** على مبدأ التكامل المفتوح مع منظومة المطورين والباحثين الجزائريين، مع احترام كامل للتراخيص ونسب الفضل لأصحابه.

## 1. البيانات المدمجة مباشرة داخل نواة المشروع (MIT / بيانات عمومية)

| المشروع | الترخيص | البيانات المدمجة في `darja-nlp-kit` | الرابط |
|---|---|---|---|
| **GeoAlgeria (`@geoalgeria`)** | MIT License | `650` مكتب توصيل COD (`livraison`) • `331` وكالة تشغيل (`emploi`) • `171` جامعة ومعهد (`enseignement-superieur`) • `74` محطة برية (`gares-routieres`) • `36` مطاراً (`aviation`) • `21` بنكاً (`banques`) | [yasserstudio/geoalgeria](https://github.com/yasserstudio/geoalgeria) |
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
