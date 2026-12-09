# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 📌 فایل کانفیگ - تنظیمات بازی SAGA
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

import os
from dotenv import load_dotenv

load_dotenv()

# ⚙️ تنظیمات ربات
TOKEN = os.getenv("BOT_TOKEN")
if not TOKEN:
    raise SystemExit(
        "❌ BOT_TOKEN در فایل .env تنظیم نشده است.\n"
        "یک فایل .env در ریشه پروژه بساز و مقدار BOT_TOKEN را در آن قرار بده.\n"
        "نمونه در .env.example موجود است."
    )

_admin_ids_raw = os.getenv("ADMIN_IDS", "")
ADMIN_IDS = [int(x.strip()) for x in _admin_ids_raw.split(",") if x.strip()]
if not ADMIN_IDS:
    raise SystemExit("❌ ADMIN_IDS در .env تنظیم نشده است.")

_channel_raw = os.getenv("CHANNEL_ID", "").strip()
if not _channel_raw:
    raise SystemExit("❌ CHANNEL_ID در .env تنظیم نشده است.")
CHANNEL_ID = int(_channel_raw) if _channel_raw.lstrip("-").isdigit() else _channel_raw

# 💰 تنظیمات مالی
INITIAL_BUDGET = 10000  # بودجه اولیه هر قبیله
INITIAL_PLAYER_MONEY = 5000  # پول اولیه هر کاربر

# 🏰 داده‌های قبایل
TRIBES_DATA = {
    "گرگینه": {  # تیم اول
        "color": "🐺",
        "tribes": [
            {"name": "قبیله سیاه", "tribe_id": "wolves_black", "is_private": False},
            {"name": "قبیله خاکستری", "tribe_id": "wolves_grey", "is_private": False},
            {"name": "قبیله سفید", "tribe_id": "wolves_white", "is_private": True},
        ]
    },
    "خون\u200cآشام": {  # تیم دوم
        "color": "🧛",
        "tribes": [
            {"name": "قبیله قدیم", "tribe_id": "vampires_ancient", "is_private": False},
            {"name": "قبیله نوظهور", "tribe_id": "vampires_modern", "is_private": False},
            {"name": "قبیله اختصاص", "tribe_id": "vampires_elite", "is_private": True},
        ]
    },
    "انسان": {  # تیم سوم
        "color": "👤",
        "tribes": [
            {"name": "سربازان آزاد", "tribe_id": "humans_free", "is_private": False},
            {"name": "شهر تاریک", "tribe_id": "humans_city", "is_private": False},
            {"name": "قبیله محرم", "tribe_id": "humans_secret", "is_private": True},
        ]
    }
}

# 🛒 آیتم‌های بازارچه
SHOP_ITEMS = {
    "گرگینه": [
        {"item_id": "w_sword", "name": "شمشیر فولادی", "category": "سلاح", "price": 500, "description": "سلاحی قدرتمند"},
        {"item_id": "w_bow", "name": "کمان جادویی", "category": "سلاح", "price": 700, "description": "کمانی با دقت عالی"},
        {"item_id": "w_armor", "name": "زره چرمی", "category": "زره", "price": 600, "description": "حفاظت بدن"},
        {"item_id": "w_scroll", "name": "طومار علم", "category": "مصرفی", "price": 300, "description": "افزایش مهارت موقتی"},
        {"item_id": "w_soldier", "name": "سرباز متخصص", "category": "نیرو", "price": 1000, "description": "نیروی جنگی قوی"},
    ],
    "خون\u200cآشام": [
        {"item_id": "v_claws", "name": "شکار چنگال", "category": "سلاح", "price": 550, "description": "ابزار طبیعی"},
        {"item_id": "v_venom", "name": "زهر قدیم", "category": "مصرفی", "price": 400, "description": "زهری مرگبار"},
        {"item_id": "v_armor", "name": "ردای شب", "category": "زره", "price": 650, "description": "ناپدید شدن"},
        {"item_id": "v_thrall", "name": "غلام وفادار", "category": "نیرو", "price": 1200, "description": "نیروی تحت کنترل"},
    ],
    "انسان": [
        {"item_id": "h_rifle", "name": "تفنگ مدرن", "category": "سلاح", "price": 800, "description": "سلاح فناوری"},
        {"item_id": "h_suit", "name": "تکتیک‌های نظامی", "category": "زره", "price": 700, "description": "آموزش پیشرفته"},
        {"item_id": "h_potion", "name": "دوا معجزه", "category": "مصرفی", "price": 350, "description": "دوا درمانی"},
        {"item_id": "h_tactician", "name": "تاکتیسین ماهر", "category": "نیرو", "price": 1100, "description": "استراتژیست متخصص"},
    ]
}

# 💎 منابع درآمد
INCOME_SOURCES = {
    "معدن سونایی": {"id": "mine_gold", "base_income": 500, "upgrade_multiplier": 1.5},
    "معدن سیلور": {"id": "mine_silver", "base_income": 300, "upgrade_multiplier": 1.5},
    "دهکده کشاورزی": {"id": "farm", "base_income": 200, "upgrade_multiplier": 1.5},
    "کارخانه صنایع": {"id": "factory", "base_income": 400, "upgrade_multiplier": 1.5},
}

# 📂 دسته بندی های سناریو (نوع عملیات)
SCENARIO_CATEGORIES = [
    {"id": "attack", "name": "حمله", "group_id": None, "is_locked": False},
    {"id": "defense", "name": "دفاع", "group_id": None, "is_locked": False},
    {"id": "sabotage", "name": "خرابکاری", "group_id": None, "is_locked": False},
    {"id": "construction", "name": "ساخت‌ساز", "group_id": None, "is_locked": False},
]

# 📊 سطح های دسترسی ادمین
ADMIN_PERMISSIONS = {
    "manager_players": "مدیریت پلیرها",
    "manager_tribes": "مدیریت قبایل",
    "manager_shop": "مدیریت بازارچه",
    "manager_inventory": "مدیریت دارایی‌ها",
    "manager_income": "مدیریت معادن و درآمد",
    "manager_scenarios": "مدیریت سناریوها",
    "manager_categories": "مدیریت دسته‌بندی‌ها",
    "manager_invites": "مدیریت کدهای دعوت",
    "manager_admins": "مدیریت ادمین‌ها",
    "send_broadcast": "ارسال پیام سراسری",
}

# 🗄️ تنظیمات دیتابیس
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///saga_game.db")

# 🎮 تنظیمات بازی
MAX_TRIBE_MEMBERS = 1  # هر قبیله فقط 1 نفر
MAX_INVENTORY_ITEMS = 1000  # حداکثر تعداد آیتم در انبار
DAILY_INCOME_HOUR = 12  # ساعت واریز درآمد روزانه
