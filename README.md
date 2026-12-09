# 🤖 SAGA Game Bot

ربات تلگرام بازی استراتژیک SAGA.

## پیش‌نیاز
- Python 3.10+
- حساب تلگرام
- ربات تلگرام (از @BotFather)

## نصب

```bash
git clone <repo>
cd saga_game_clude
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
```

## تنظیمات

فایل `.env` بساز:
```
BOT_TOKEN=توکن_ربات
CHANNEL_ID=@your_channel  # یا -1001234567890
ADMIN_IDS=123456789,987654321
DATABASE_URL=sqlite:///saga_game.db
```

⚠️ هرگز `.env` را commit نکنید.

## اجرا

```bash
python bot.py
```

## تست

```bash
python smoke_test.py
```

## ساختار پروژه
- `bot.py` — هندلرهای تلگرام
- `database.py` — لایه دیتابیس
- `models.py` — مدل‌های SQLAlchemy
- `config.py` — تنظیمات
- `smoke_test.py` — تست دود

## دستورات ربات
- `/start` — شروع و ثبت‌نام
- `/cancel` — لغو عملیات جاری
- `/help` — راهنما (اگه پیاده شد)

## لایسنس
MIT
