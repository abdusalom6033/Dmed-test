# Test yodlash + Quiz Telegram boti

17 ta punkt, har birida 25 tadan test. Ikki rejim:
1. **Test yodlash** — progress paneli (✅/raqam), kartochkalar, «Yodladim» / «Yana takrorlash».
2. **Test ishlash (Quiz)** — 4 variantli, aralashtirilgan savollar, natija va xatolar ro'yxati.

## Ishga tushirish
```bash
pip install -r requirements.txt
export BOT_TOKEN=...        # @BotFather dan olingan token
python bot.py
```

## Savollarni kiritish
`python build_questions.py kitob.pdf` ARGOS PDF dan 457 savolni `data/questions.json` ga o‘tkazadi (25 tadan punktlarga bo‘ladi). Qo‘lda tahrirlash ham mumkin:
```json
{"q": "Savol matni", "options": ["A", "B", "C", "D"], "answer": 0}
```
`answer` — to'g'ri variantning indeksi (0 = birinchi). Variantlar quizda avtomatik aralashtiriladi.
Foydalanuvchi progressi `progress.db` (SQLite) da saqlanadi.
