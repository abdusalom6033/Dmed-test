# Test yodlash + Quiz Telegram boti

19 ta punkt (457 savol, 25 tadan). Ikki rejim: **Test yodlash** (kartochkalar + progress) va **Test ishlash** (quiz).

## Vercel'ga joylash
1. Telegram'da @BotFather → `/newbot` → **token** oling.
2. vercel.com → *Add New → Project* → shu GitHub repoyni tanlang → Deploy.
3. Project → **Storage** → *Upstash Redis* (Marketplace) ni yarating va shu projectga ulang (bepul). Bu `KV_REST_API_URL`/`KV_REST_API_TOKEN` ni o'zi qo'shadi.
4. Project → **Settings → Environment Variables**:
   - `BOT_TOKEN` = BotFather tokeni
   - `WEBHOOK_SECRET` = istalgan uzun tasodifiy matn (faqat harf/raqam)
5. **Redeploy** qiling.
6. Webhookni ulash — brauzerga yozing (o'zingiznikini qo'yib):
   `https://api.telegram.org/bot<TOKEN>/setWebhook?url=https://<PROJECT>.vercel.app/api/webhook&secret_token=<WEBHOOK_SECRET>`
   `{"ok":true,...}` chiqsa tayyor.

## Lokal ishga tushirish (polling)
```bash
pip install -r requirements.txt
export BOT_TOKEN=...
python bot.py
```
Lokal rejimda progress xotirada turadi (qayta ishga tushganda o'chadi).

## Savollar
`python build_questions.py kitob.pdf` (`pip install -r requirements-build.txt` kerak) PDFdan savollarni `data/questions.json` ga o'tkazadi.
