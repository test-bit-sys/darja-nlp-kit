# DzCrowd Serverless Data Engine (Cloudflare Workers + D1 SQLite)

محرّك جمع بيانات مجاني بالكامل (حتى **100,000 طلب يومياً** و**5 GB** قاعدة بيانات SQLite D1 على الخطة المجانية لـ Cloudflare) يربط موقع GitHub Pages (`docs/index.html`) بقاعدة بيانات حية لـ **تحدي الـ 69 ولاية**.

## الضمانات الأمنية والقانونية
- **تطهير تلقائي قبل التخزين (قانون 18-07):** حجب الهواتف الجزائرية، البريد الإلكتروني، أرقام `RIP/CCP`، لوحات الترقيم، و`NIN` قبل دخول أي صف للقاعدة.
- **مكافحة السبام والشتائم والتكرار:** بصمة `SHA-256` لمنع التكرار + فلتر ألفاظ مسيئة + موافقة صريحة (`consent_open_mit`).
- **تحقق مجتمعي (Peer Verification):** تصويت `up/down` يرقّي المساهمة تلقائياً إلى `verified` عند صافي `+2`.
- **تصدير مباشر لتدريب الـ AI:** تصدير `SFT JSONL` و`DPO JSONL` عبر مفتاح `ADMIN_EXPORT_KEY` لاستعماله مباشرة مع `scripts/train_fine_tuning.py`.

## النشر في 3 أوامر (دقيقتان)

```bash
cd deploy/crowd-worker

# 1. إنشاء قاعدة بيانات D1 مجانية (انسخ database_id وضعه في wrangler.toml)
npx wrangler d1 create dzcrowd-db

# 2. تهيئة الجداول ومفتاح التصدير السري
npx wrangler d1 execute dzcrowd-db --remote --file=./schema.sql
npx wrangler secret put ADMIN_EXPORT_KEY

# 3. نشر الـ API الحي
npx wrangler deploy
```

بعد النشر ستحصل على رابط مثل: `https://darja-dzcrowd-api.<your-subdomain>.workers.dev`.
يمكنك ربطه بالموقع مباشرة بضبط `DEFAULT_CROWD_API` في `scripts/build_playground.py` (أو اختباره فوراً بإضافة `?crowd_api=https://...` لرابط الموقع).

## تصدير البيانات الموثّقة للتدريب
```bash
# تصدير ShareGPT SFT JSONL
curl -H "X-Admin-Key: YOUR_SECRET" "https://darja-dzcrowd-api.<sub >.workers.dev/api/crowd/export?format=sft" -o dzcrowd_sft.jsonl

# تصدير DPO Preference JSONL
curl -H "X-Admin-Key: YOUR_SECRET" "https://darja-dzcrowd-api.<sub >.workers.dev/api/crowd/export?format=dpo" -o dzcrowd_dpo.jsonl
```
