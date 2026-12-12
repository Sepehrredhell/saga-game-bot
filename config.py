import os
from dotenv import load_dotenv

load_dotenv()

# ━━━━━━━━━━━━━━━━━━━━ تنظیمات اصلی ━━━━━━━━━━━━━━━━━━━━
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
TOKEN = BOT_TOKEN

def _parse_admin_ids():
    raw = os.getenv("ADMIN_IDS", "")
    ids = set()
    for part in raw.replace(";", ",").split(","):
        part = part.strip()
        if part.isdigit():
            ids.add(int(part))
    return ids

ADMIN_IDS = _parse_admin_ids()
CHANNEL_ID = os.getenv("CHANNEL_ID", "@Countries_saga")
DB_PATH = os.getenv("DB_PATH", "saga_game.db")
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DB_PATH}")

# ━━━━━━━━━━━━━━━━━━━━ تنظیمات بازی ━━━━━━━━━━━━━━━━━━━━
INITIAL_BUDGET = 50000
INITIAL_PLAYER_MONEY = 10000
DAILY_INCOME = 5000
MAX_TRIBE_MEMBERS = 50

# ━━━━━━━━━━━━━━━━━━━━ داده‌های قبایل ━━━━━━━━━━━━━━━━━━━━
# ساختار: تیم -> {color, tribes:[{name,tribe_id,is_private}]}
TRIBES_DATA = {
    "گرگینه": {
        "color": "🐺",
        "tribes": [
            {"name": "قبیله پنجهٔ خون", "tribe_id": "wolves_bloodclaw", "is_private": True},
            {"name": "قبیله زوزهٔ سایه", "tribe_id": "wolves_shadowhowl", "is_private": True},
            {"name": "قبیله چشمان سرخ", "tribe_id": "wolves_redeyes", "is_private": True},
        ]
    },
    "خون\u200cآشام": {
        "color": "🧛",
        "tribes": [
            {"name": "قبیله عهدِ خون", "tribe_id": "vampires_bloodpact", "is_private": True},
            {"name": "قبیله شبِ ابدی", "tribe_id": "vampires_eternal", "is_private": True},
            {"name": "قبیله تاجِ خون", "tribe_id": "vampires_bloodcrown", "is_private": True},
        ]
    },
    "انسان": {
        "color": "👤",
        "tribes": [
            {"name": "قبیله آخرین سپیده", "tribe_id": "humans_lastdawn", "is_private": True},
            {"name": "قبیله زخم‌های فولادی", "tribe_id": "humans_steelwound", "is_private": True},
            {"name": "قبیله ققنوس خاکستر", "tribe_id": "humans_ashphoenix", "is_private": True},
        ]
    }
}
# ━━━━━━━━━━━━━━━━━━━━ بخش نظامی کامل (۳۰ نیرو + سلاح/زره اختصاصی + مصرفی برای هر تیم) ━━━━━━━━━━━━━━━━━━━━

WOLF_MILITARY = [
    {"item_id": "w_g1", "name": "گرگ وحشی", "category": "نیرو", "subcategory": "زمینی", "power": 1, "price": 500, "weapon": "w_g1_w", "armor": "w_g1_a"},
    {"item_id": "w_g1_w", "name": "سلاح گرگ وحشی", "category": "سلاح", "subcategory": "زمینی", "power": 1, "price": 100, "description": "سلاح اختصاصی گرگ وحشی"},
    {"item_id": "w_g1_a", "name": "زره گرگ وحشی", "category": "زره", "subcategory": "زمینی", "power": 1, "price": 100, "description": "زره اختصاصی گرگ وحشی"},
    {"item_id": "w_g2", "name": "جنگجوی گرگینه", "category": "نیرو", "subcategory": "زمینی", "power": 3, "price": 1500, "weapon": "w_g2_w", "armor": "w_g2_a"},
    {"item_id": "w_g2_w", "name": "سلاح جنگجوی گرگینه", "category": "سلاح", "subcategory": "زمینی", "power": 1, "price": 300, "description": "سلاح اختصاصی جنگجوی گرگینه"},
    {"item_id": "w_g2_a", "name": "زره جنگجوی گرگینه", "category": "زره", "subcategory": "زمینی", "power": 1, "price": 300, "description": "زره اختصاصی جنگجوی گرگینه"},
    {"item_id": "w_g3", "name": "کماندار ماهر", "category": "نیرو", "subcategory": "زمینی", "power": 4, "price": 2500, "weapon": "w_g3_w", "armor": "w_g3_a"},
    {"item_id": "w_g3_w", "name": "سلاح کماندار ماهر", "category": "سلاح", "subcategory": "زمینی", "power": 2, "price": 500, "description": "سلاح اختصاصی کماندار ماهر"},
    {"item_id": "w_g3_a", "name": "زره کماندار ماهر", "category": "زره", "subcategory": "زمینی", "power": 2, "price": 500, "description": "زره اختصاصی کماندار ماهر"},
    {"item_id": "w_g4", "name": "شمشیرزن وحشی", "category": "نیرو", "subcategory": "زمینی", "power": 5, "price": 3500, "weapon": "w_g4_w", "armor": "w_g4_a"},
    {"item_id": "w_g4_w", "name": "سلاح شمشیرزن وحشی", "category": "سلاح", "subcategory": "زمینی", "power": 2, "price": 700, "description": "سلاح اختصاصی شمشیرزن وحشی"},
    {"item_id": "w_g4_a", "name": "زره شمشیرزن وحشی", "category": "زره", "subcategory": "زمینی", "power": 2, "price": 700, "description": "زره اختصاصی شمشیرزن وحشی"},
    {"item_id": "w_g5", "name": "آلفا", "category": "نیرو", "subcategory": "زمینی", "power": 10, "price": 5000, "weapon": "w_g5_w", "armor": "w_g5_a", "is_commander": True},
    {"item_id": "w_g5_w", "name": "سلاح آلفا", "category": "سلاح", "subcategory": "زمینی", "power": 5, "price": 1000, "description": "سلاح اختصاصی آلفا"},
    {"item_id": "w_g5_a", "name": "زره آلفا", "category": "زره", "subcategory": "زمینی", "power": 5, "price": 1000, "description": "زره اختصاصی آلفا"},
    {"item_id": "w_a1", "name": "عقاب وحشی", "category": "نیرو", "subcategory": "هوایی", "power": 2, "price": 800, "weapon": "w_a1_w", "armor": "w_a1_a"},
    {"item_id": "w_a1_w", "name": "سلاح عقاب وحشی", "category": "سلاح", "subcategory": "هوایی", "power": 1, "price": 160, "description": "سلاح اختصاصی عقاب وحشی"},
    {"item_id": "w_a1_a", "name": "زره عقاب وحشی", "category": "زره", "subcategory": "هوایی", "power": 1, "price": 160, "description": "زره اختصاصی عقاب وحشی"},
    {"item_id": "w_a2", "name": "خفاش غول‌پیکر", "category": "نیرو", "subcategory": "هوایی", "power": 3, "price": 1200, "weapon": "w_a2_w", "armor": "w_a2_a"},
    {"item_id": "w_a2_w", "name": "سلاح خفاش غول‌پیکر", "category": "سلاح", "subcategory": "هوایی", "power": 1, "price": 240, "description": "سلاح اختصاصی خفاش غول‌پیکر"},
    {"item_id": "w_a2_a", "name": "زره خفاش غول‌پیکر", "category": "زره", "subcategory": "هوایی", "power": 1, "price": 240, "description": "زره اختصاصی خفاش غول‌پیکر"},
    {"item_id": "w_a3", "name": "اژدهای کوچک", "category": "نیرو", "subcategory": "هوایی", "power": 5, "price": 2500, "weapon": "w_a3_w", "armor": "w_a3_a"},
    {"item_id": "w_a3_w", "name": "سلاح اژدهای کوچک", "category": "سلاح", "subcategory": "هوایی", "power": 2, "price": 500, "description": "سلاح اختصاصی اژدهای کوچک"},
    {"item_id": "w_a3_a", "name": "زره اژدهای کوچک", "category": "زره", "subcategory": "هوایی", "power": 2, "price": 500, "description": "زره اختصاصی اژدهای کوچک"},
    {"item_id": "w_a4", "name": "پرنده شکاری", "category": "نیرو", "subcategory": "هوایی", "power": 6, "price": 3500, "weapon": "w_a4_w", "armor": "w_a4_a"},
    {"item_id": "w_a4_w", "name": "سلاح پرنده شکاری", "category": "سلاح", "subcategory": "هوایی", "power": 3, "price": 700, "description": "سلاح اختصاصی پرنده شکاری"},
    {"item_id": "w_a4_a", "name": "زره پرنده شکاری", "category": "زره", "subcategory": "هوایی", "power": 3, "price": 700, "description": "زره اختصاصی پرنده شکاری"},
    {"item_id": "w_a5", "name": "شاهین جنگی", "category": "نیرو", "subcategory": "هوایی", "power": 10, "price": 5000, "weapon": "w_a5_w", "armor": "w_a5_a", "is_commander": True},
    {"item_id": "w_a5_w", "name": "سلاح شاهین جنگی", "category": "سلاح", "subcategory": "هوایی", "power": 5, "price": 1000, "description": "سلاح اختصاصی شاهین جنگی"},
    {"item_id": "w_a5_a", "name": "زره شاهین جنگی", "category": "زره", "subcategory": "هوایی", "power": 5, "price": 1000, "description": "زره اختصاصی شاهین جنگی"},
    {"item_id": "w_s1", "name": "ماهی جنگنده", "category": "نیرو", "subcategory": "دریایی", "power": 1, "price": 500, "weapon": "w_s1_w", "armor": "w_s1_a"},
    {"item_id": "w_s1_w", "name": "سلاح ماهی جنگنده", "category": "سلاح", "subcategory": "دریایی", "power": 1, "price": 100, "description": "سلاح اختصاصی ماهی جنگنده"},
    {"item_id": "w_s1_a", "name": "زره ماهی جنگنده", "category": "زره", "subcategory": "دریایی", "power": 1, "price": 100, "description": "زره اختصاصی ماهی جنگنده"},
    {"item_id": "w_s2", "name": "کوسه وحشی", "category": "نیرو", "subcategory": "دریایی", "power": 3, "price": 1500, "weapon": "w_s2_w", "armor": "w_s2_a"},
    {"item_id": "w_s2_w", "name": "سلاح کوسه وحشی", "category": "سلاح", "subcategory": "دریایی", "power": 1, "price": 300, "description": "سلاح اختصاصی کوسه وحشی"},
    {"item_id": "w_s2_a", "name": "زره کوسه وحشی", "category": "زره", "subcategory": "دریایی", "power": 1, "price": 300, "description": "زره اختصاصی کوسه وحشی"},
    {"item_id": "w_s3", "name": "اختاپوس جنگی", "category": "نیرو", "subcategory": "دریایی", "power": 4, "price": 2500, "weapon": "w_s3_w", "armor": "w_s3_a"},
    {"item_id": "w_s3_w", "name": "سلاح اختاپوس جنگی", "category": "سلاح", "subcategory": "دریایی", "power": 2, "price": 500, "description": "سلاح اختصاصی اختاپوس جنگی"},
    {"item_id": "w_s3_a", "name": "زره اختاپوس جنگی", "category": "زره", "subcategory": "دریایی", "power": 2, "price": 500, "description": "زره اختصاصی اختاپوس جنگی"},
    {"item_id": "w_s4", "name": "نهنگ جنگی", "category": "نیرو", "subcategory": "دریایی", "power": 6, "price": 3500, "weapon": "w_s4_w", "armor": "w_s4_a"},
    {"item_id": "w_s4_w", "name": "سلاح نهنگ جنگی", "category": "سلاح", "subcategory": "دریایی", "power": 3, "price": 700, "description": "سلاح اختصاصی نهنگ جنگی"},
    {"item_id": "w_s4_a", "name": "زره نهنگ جنگی", "category": "زره", "subcategory": "دریایی", "power": 3, "price": 700, "description": "زره اختصاصی نهنگ جنگی"},
    {"item_id": "w_s5", "name": "اژدهای دریایی", "category": "نیرو", "subcategory": "دریایی", "power": 10, "price": 5000, "weapon": "w_s5_w", "armor": "w_s5_a", "is_commander": True},
    {"item_id": "w_s5_w", "name": "سلاح اژدهای دریایی", "category": "سلاح", "subcategory": "دریایی", "power": 5, "price": 1000, "description": "سلاح اختصاصی اژدهای دریایی"},
    {"item_id": "w_s5_a", "name": "زره اژدهای دریایی", "category": "زره", "subcategory": "دریایی", "power": 5, "price": 1000, "description": "زره اختصاصی اژدهای دریایی"},
    {"item_id": "w_sp1", "name": "گرگ سایه", "category": "نیرو", "subcategory": "جاسوسی", "power": 2, "price": 1000, "weapon": "w_sp1_w", "armor": "w_sp1_a"},
    {"item_id": "w_sp1_w", "name": "سلاح گرگ سایه", "category": "سلاح", "subcategory": "جاسوسی", "power": 1, "price": 200, "description": "سلاح اختصاصی گرگ سایه"},
    {"item_id": "w_sp1_a", "name": "زره گرگ سایه", "category": "زره", "subcategory": "جاسوسی", "power": 1, "price": 200, "description": "زره اختصاصی گرگ سایه"},
    {"item_id": "w_sp2", "name": "جاسوس گرگینه", "category": "نیرو", "subcategory": "جاسوسی", "power": 3, "price": 1800, "weapon": "w_sp2_w", "armor": "w_sp2_a"},
    {"item_id": "w_sp2_w", "name": "سلاح جاسوس گرگینه", "category": "سلاح", "subcategory": "جاسوسی", "power": 1, "price": 360, "description": "سلاح اختصاصی جاسوس گرگینه"},
    {"item_id": "w_sp2_a", "name": "زره جاسوس گرگینه", "category": "زره", "subcategory": "جاسوسی", "power": 1, "price": 360, "description": "زره اختصاصی جاسوس گرگینه"},
    {"item_id": "w_sp3", "name": "قاتل سایه", "category": "نیرو", "subcategory": "جاسوسی", "power": 5, "price": 3000, "weapon": "w_sp3_w", "armor": "w_sp3_a"},
    {"item_id": "w_sp3_w", "name": "سلاح قاتل سایه", "category": "سلاح", "subcategory": "جاسوسی", "power": 2, "price": 600, "description": "سلاح اختصاصی قاتل سایه"},
    {"item_id": "w_sp3_a", "name": "زره قاتل سایه", "category": "زره", "subcategory": "جاسوسی", "power": 2, "price": 600, "description": "زره اختصاصی قاتل سایه"},
    {"item_id": "w_sp4", "name": "رهبر جاسوسان", "category": "نیرو", "subcategory": "جاسوسی", "power": 7, "price": 4000, "weapon": "w_sp4_w", "armor": "w_sp4_a"},
    {"item_id": "w_sp4_w", "name": "سلاح رهبر جاسوسان", "category": "سلاح", "subcategory": "جاسوسی", "power": 3, "price": 800, "description": "سلاح اختصاصی رهبر جاسوسان"},
    {"item_id": "w_sp4_a", "name": "زره رهبر جاسوسان", "category": "زره", "subcategory": "جاسوسی", "power": 3, "price": 800, "description": "زره اختصاصی رهبر جاسوسان"},
    {"item_id": "w_sp5", "name": "استاد جاسوسی", "category": "نیرو", "subcategory": "جاسوسی", "power": 10, "price": 6000, "weapon": "w_sp5_w", "armor": "w_sp5_a", "is_commander": True},
    {"item_id": "w_sp5_w", "name": "سلاح استاد جاسوسی", "category": "سلاح", "subcategory": "جاسوسی", "power": 5, "price": 1200, "description": "سلاح اختصاصی استاد جاسوسی"},
    {"item_id": "w_sp5_a", "name": "زره استاد جاسوسی", "category": "زره", "subcategory": "جاسوسی", "power": 5, "price": 1200, "description": "زره اختصاصی استاد جاسوسی"},
    {"item_id": "w_d1", "name": "نگهبان گرگینه", "category": "نیرو", "subcategory": "حفاظتی", "power": 2, "price": 800, "weapon": "w_d1_w", "armor": "w_d1_a"},
    {"item_id": "w_d1_w", "name": "سلاح نگهبان گرگینه", "category": "سلاح", "subcategory": "حفاظتی", "power": 1, "price": 160, "description": "سلاح اختصاصی نگهبان گرگینه"},
    {"item_id": "w_d1_a", "name": "زره نگهبان گرگینه", "category": "زره", "subcategory": "حفاظتی", "power": 1, "price": 160, "description": "زره اختصاصی نگهبان گرگینه"},
    {"item_id": "w_d2", "name": "محافظ شخصی", "category": "نیرو", "subcategory": "حفاظتی", "power": 3, "price": 1500, "weapon": "w_d2_w", "armor": "w_d2_a"},
    {"item_id": "w_d2_w", "name": "سلاح محافظ شخصی", "category": "سلاح", "subcategory": "حفاظتی", "power": 1, "price": 300, "description": "سلاح اختصاصی محافظ شخصی"},
    {"item_id": "w_d2_a", "name": "زره محافظ شخصی", "category": "زره", "subcategory": "حفاظتی", "power": 1, "price": 300, "description": "زره اختصاصی محافظ شخصی"},
    {"item_id": "w_d3", "name": "سرباز زره‌پوش", "category": "نیرو", "subcategory": "حفاظتی", "power": 4, "price": 2500, "weapon": "w_d3_w", "armor": "w_d3_a"},
    {"item_id": "w_d3_w", "name": "سلاح سرباز زره‌پوش", "category": "سلاح", "subcategory": "حفاظتی", "power": 2, "price": 500, "description": "سلاح اختصاصی سرباز زره‌پوش"},
    {"item_id": "w_d3_a", "name": "زره سرباز زره‌پوش", "category": "زره", "subcategory": "حفاظتی", "power": 2, "price": 500, "description": "زره اختصاصی سرباز زره‌پوش"},
    {"item_id": "w_d4", "name": "مدافع قلعه", "category": "نیرو", "subcategory": "حفاظتی", "power": 5, "price": 3500, "weapon": "w_d4_w", "armor": "w_d4_a"},
    {"item_id": "w_d4_w", "name": "سلاح مدافع قلعه", "category": "سلاح", "subcategory": "حفاظتی", "power": 2, "price": 700, "description": "سلاح اختصاصی مدافع قلعه"},
    {"item_id": "w_d4_a", "name": "زره مدافع قلعه", "category": "زره", "subcategory": "حفاظتی", "power": 2, "price": 700, "description": "زره اختصاصی مدافع قلعه"},
    {"item_id": "w_d5", "name": "نگهبان آلفا", "category": "نیرو", "subcategory": "حفاظتی", "power": 6, "price": 4500, "weapon": "w_d5_w", "armor": "w_d5_a"},
    {"item_id": "w_d5_w", "name": "سلاح نگهبان آلفا", "category": "سلاح", "subcategory": "حفاظتی", "power": 3, "price": 900, "description": "سلاح اختصاصی نگهبان آلفا"},
    {"item_id": "w_d5_a", "name": "زره نگهبان آلفا", "category": "زره", "subcategory": "حفاظتی", "power": 3, "price": 900, "description": "زره اختصاصی نگهبان آلفا"},
    {"item_id": "w_d6", "name": "محافظ وفادار", "category": "نیرو", "subcategory": "حفاظتی", "power": 7, "price": 5500, "weapon": "w_d6_w", "armor": "w_d6_a"},
    {"item_id": "w_d6_w", "name": "سلاح محافظ وفادار", "category": "سلاح", "subcategory": "حفاظتی", "power": 3, "price": 1100, "description": "سلاح اختصاصی محافظ وفادار"},
    {"item_id": "w_d6_a", "name": "زره محافظ وفادار", "category": "زره", "subcategory": "حفاظتی", "power": 3, "price": 1100, "description": "زره اختصاصی محافظ وفادار"},
    {"item_id": "w_d7", "name": "جنگجوی زره‌پوش", "category": "نیرو", "subcategory": "حفاظتی", "power": 8, "price": 6500, "weapon": "w_d7_w", "armor": "w_d7_a"},
    {"item_id": "w_d7_w", "name": "سلاح جنگجوی زره‌پوش", "category": "سلاح", "subcategory": "حفاظتی", "power": 4, "price": 1300, "description": "سلاح اختصاصی جنگجوی زره‌پوش"},
    {"item_id": "w_d7_a", "name": "زره جنگجوی زره‌پوش", "category": "زره", "subcategory": "حفاظتی", "power": 4, "price": 1300, "description": "زره اختصاصی جنگجوی زره‌پوش"},
    {"item_id": "w_d8", "name": "مدافع افسانه‌ای", "category": "نیرو", "subcategory": "حفاظتی", "power": 9, "price": 7500, "weapon": "w_d8_w", "armor": "w_d8_a"},
    {"item_id": "w_d8_w", "name": "سلاح مدافع افسانه‌ای", "category": "سلاح", "subcategory": "حفاظتی", "power": 4, "price": 1500, "description": "سلاح اختصاصی مدافع افسانه‌ای"},
    {"item_id": "w_d8_a", "name": "زره مدافع افسانه‌ای", "category": "زره", "subcategory": "حفاظتی", "power": 4, "price": 1500, "description": "زره اختصاصی مدافع افسانه‌ای"},
    {"item_id": "w_d9", "name": "نگهبان اعظم", "category": "نیرو", "subcategory": "حفاظتی", "power": 10, "price": 8500, "weapon": "w_d9_w", "armor": "w_d9_a"},
    {"item_id": "w_d9_w", "name": "سلاح نگهبان اعظم", "category": "سلاح", "subcategory": "حفاظتی", "power": 5, "price": 1700, "description": "سلاح اختصاصی نگهبان اعظم"},
    {"item_id": "w_d9_a", "name": "زره نگهبان اعظم", "category": "زره", "subcategory": "حفاظتی", "power": 5, "price": 1700, "description": "زره اختصاصی نگهبان اعظم"},
    {"item_id": "w_d10", "name": "محافظ مقدس", "category": "نیرو", "subcategory": "حفاظتی", "power": 12, "price": 10000, "weapon": "w_d10_w", "armor": "w_d10_a", "is_commander": True},
    {"item_id": "w_d10_w", "name": "سلاح محافظ مقدس", "category": "سلاح", "subcategory": "حفاظتی", "power": 6, "price": 2000, "description": "سلاح اختصاصی محافظ مقدس"},
    {"item_id": "w_d10_a", "name": "زره محافظ مقدس", "category": "زره", "subcategory": "حفاظتی", "power": 6, "price": 2000, "description": "زره اختصاصی محافظ مقدس"},
    {"item_id": "w_c1", "name": "معجون قدرت گرگ", "category": "مصرفی", "subcategory": None, "power": 0, "price": 150, "description": "افزایش قدرت حمله"},
    {"item_id": "w_c2", "name": "طلسم محافظ گرگ", "category": "مصرفی", "subcategory": None, "power": 0, "price": 200, "description": "حفاظت موقت"},
    {"item_id": "w_c3", "name": "نقشه جنگی گرگ", "category": "مصرفی", "subcategory": None, "power": 0, "price": 100, "description": "افزایش دقت سناریو"},
]

VAMP_MILITARY = [
    {"item_id": "v_g1", "name": "برده خونین", "category": "نیرو", "subcategory": "زمینی", "power": 1, "price": 500, "weapon": "v_g1_w", "armor": "v_g1_a"},
    {"item_id": "v_g1_w", "name": "سلاح برده خونین", "category": "سلاح", "subcategory": "زمینی", "power": 1, "price": 100, "description": "سلاح اختصاصی برده خونین"},
    {"item_id": "v_g1_a", "name": "زره برده خونین", "category": "زره", "subcategory": "زمینی", "power": 1, "price": 100, "description": "زره اختصاصی برده خونین"},
    {"item_id": "v_g2", "name": "جنگجوی خون‌آشام", "category": "نیرو", "subcategory": "زمینی", "power": 3, "price": 1500, "weapon": "v_g2_w", "armor": "v_g2_a"},
    {"item_id": "v_g2_w", "name": "سلاح جنگجوی خون‌آشام", "category": "سلاح", "subcategory": "زمینی", "power": 1, "price": 300, "description": "سلاح اختصاصی جنگجوی خون‌آشام"},
    {"item_id": "v_g2_a", "name": "زره جنگجوی خون‌آشام", "category": "زره", "subcategory": "زمینی", "power": 1, "price": 300, "description": "زره اختصاصی جنگجوی خون‌آشام"},
    {"item_id": "v_g3", "name": "کماندار شب", "category": "نیرو", "subcategory": "زمینی", "power": 4, "price": 2500, "weapon": "v_g3_w", "armor": "v_g3_a"},
    {"item_id": "v_g3_w", "name": "سلاح کماندار شب", "category": "سلاح", "subcategory": "زمینی", "power": 2, "price": 500, "description": "سلاح اختصاصی کماندار شب"},
    {"item_id": "v_g3_a", "name": "زره کماندار شب", "category": "زره", "subcategory": "زمینی", "power": 2, "price": 500, "description": "زره اختصاصی کماندار شب"},
    {"item_id": "v_g4", "name": "شمشیرزن خونین", "category": "نیرو", "subcategory": "زمینی", "power": 5, "price": 3500, "weapon": "v_g4_w", "armor": "v_g4_a"},
    {"item_id": "v_g4_w", "name": "سلاح شمشیرزن خونین", "category": "سلاح", "subcategory": "زمینی", "power": 2, "price": 700, "description": "سلاح اختصاصی شمشیرزن خونین"},
    {"item_id": "v_g4_a", "name": "زره شمشیرزن خونین", "category": "زره", "subcategory": "زمینی", "power": 2, "price": 700, "description": "زره اختصاصی شمشیرزن خونین"},
    {"item_id": "v_g5", "name": "لرد خونین", "category": "نیرو", "subcategory": "زمینی", "power": 10, "price": 5000, "weapon": "v_g5_w", "armor": "v_g5_a", "is_commander": True},
    {"item_id": "v_g5_w", "name": "سلاح لرد خونین", "category": "سلاح", "subcategory": "زمینی", "power": 5, "price": 1000, "description": "سلاح اختصاصی لرد خونین"},
    {"item_id": "v_g5_a", "name": "زره لرد خونین", "category": "زره", "subcategory": "زمینی", "power": 5, "price": 1000, "description": "زره اختصاصی لرد خونین"},
    {"item_id": "v_a1", "name": "خفاش خونین", "category": "نیرو", "subcategory": "هوایی", "power": 2, "price": 800, "weapon": "v_a1_w", "armor": "v_a1_a"},
    {"item_id": "v_a1_w", "name": "سلاح خفاش خونین", "category": "سلاح", "subcategory": "هوایی", "power": 1, "price": 160, "description": "سلاح اختصاصی خفاش خونین"},
    {"item_id": "v_a1_a", "name": "زره خفاش خونین", "category": "زره", "subcategory": "هوایی", "power": 1, "price": 160, "description": "زره اختصاصی خفاش خونین"},
    {"item_id": "v_a2", "name": "پرنده شب", "category": "نیرو", "subcategory": "هوایی", "power": 3, "price": 1200, "weapon": "v_a2_w", "armor": "v_a2_a"},
    {"item_id": "v_a2_w", "name": "سلاح پرنده شب", "category": "سلاح", "subcategory": "هوایی", "power": 1, "price": 240, "description": "سلاح اختصاصی پرنده شب"},
    {"item_id": "v_a2_a", "name": "زره پرنده شب", "category": "زره", "subcategory": "هوایی", "power": 1, "price": 240, "description": "زره اختصاصی پرنده شب"},
    {"item_id": "v_a3", "name": "اژدهای تاریک", "category": "نیرو", "subcategory": "هوایی", "power": 5, "price": 2500, "weapon": "v_a3_w", "armor": "v_a3_a"},
    {"item_id": "v_a3_w", "name": "سلاح اژدهای تاریک", "category": "سلاح", "subcategory": "هوایی", "power": 2, "price": 500, "description": "سلاح اختصاصی اژدهای تاریک"},
    {"item_id": "v_a3_a", "name": "زره اژدهای تاریک", "category": "زره", "subcategory": "هوایی", "power": 2, "price": 500, "description": "زره اختصاصی اژدهای تاریک"},
    {"item_id": "v_a4", "name": "شکارچی آسمان", "category": "نیرو", "subcategory": "هوایی", "power": 6, "price": 3500, "weapon": "v_a4_w", "armor": "v_a4_a"},
    {"item_id": "v_a4_w", "name": "سلاح شکارچی آسمان", "category": "سلاح", "subcategory": "هوایی", "power": 3, "price": 700, "description": "سلاح اختصاصی شکارچی آسمان"},
    {"item_id": "v_a4_a", "name": "زره شکارچی آسمان", "category": "زره", "subcategory": "هوایی", "power": 3, "price": 700, "description": "زره اختصاصی شکارچی آسمان"},
    {"item_id": "v_a5", "name": "شاهین خونین", "category": "نیرو", "subcategory": "هوایی", "power": 10, "price": 5000, "weapon": "v_a5_w", "armor": "v_a5_a", "is_commander": True},
    {"item_id": "v_a5_w", "name": "سلاح شاهین خونین", "category": "سلاح", "subcategory": "هوایی", "power": 5, "price": 1000, "description": "سلاح اختصاصی شاهین خونین"},
    {"item_id": "v_a5_a", "name": "زره شاهین خونین", "category": "زره", "subcategory": "هوایی", "power": 5, "price": 1000, "description": "زره اختصاصی شاهین خونین"},
    {"item_id": "v_s1", "name": "مار دریایی", "category": "نیرو", "subcategory": "دریایی", "power": 1, "price": 500, "weapon": "v_s1_w", "armor": "v_s1_a"},
    {"item_id": "v_s1_w", "name": "سلاح مار دریایی", "category": "سلاح", "subcategory": "دریایی", "power": 1, "price": 100, "description": "سلاح اختصاصی مار دریایی"},
    {"item_id": "v_s1_a", "name": "زره مار دریایی", "category": "زره", "subcategory": "دریایی", "power": 1, "price": 100, "description": "زره اختصاصی مار دریایی"},
    {"item_id": "v_s2", "name": "کوسه خونین", "category": "نیرو", "subcategory": "دریایی", "power": 3, "price": 1500, "weapon": "v_s2_w", "armor": "v_s2_a"},
    {"item_id": "v_s2_w", "name": "سلاح کوسه خونین", "category": "سلاح", "subcategory": "دریایی", "power": 1, "price": 300, "description": "سلاح اختصاصی کوسه خونین"},
    {"item_id": "v_s2_a", "name": "زره کوسه خونین", "category": "زره", "subcategory": "دریایی", "power": 1, "price": 300, "description": "زره اختصاصی کوسه خونین"},
    {"item_id": "v_s3", "name": "هیولای آب", "category": "نیرو", "subcategory": "دریایی", "power": 4, "price": 2500, "weapon": "v_s3_w", "armor": "v_s3_a"},
    {"item_id": "v_s3_w", "name": "سلاح هیولای آب", "category": "سلاح", "subcategory": "دریایی", "power": 2, "price": 500, "description": "سلاح اختصاصی هیولای آب"},
    {"item_id": "v_s3_a", "name": "زره هیولای آب", "category": "زره", "subcategory": "دریایی", "power": 2, "price": 500, "description": "زره اختصاصی هیولای آب"},
    {"item_id": "v_s4", "name": "نهنگ تاریک", "category": "نیرو", "subcategory": "دریایی", "power": 6, "price": 3500, "weapon": "v_s4_w", "armor": "v_s4_a"},
    {"item_id": "v_s4_w", "name": "سلاح نهنگ تاریک", "category": "سلاح", "subcategory": "دریایی", "power": 3, "price": 700, "description": "سلاح اختصاصی نهنگ تاریک"},
    {"item_id": "v_s4_a", "name": "زره نهنگ تاریک", "category": "زره", "subcategory": "دریایی", "power": 3, "price": 700, "description": "زره اختصاصی نهنگ تاریک"},
    {"item_id": "v_s5", "name": "اژدهای دریایی تاریک", "category": "نیرو", "subcategory": "دریایی", "power": 10, "price": 5000, "weapon": "v_s5_w", "armor": "v_s5_a", "is_commander": True},
    {"item_id": "v_s5_w", "name": "سلاح اژدهای دریایی تاریک", "category": "سلاح", "subcategory": "دریایی", "power": 5, "price": 1000, "description": "سلاح اختصاصی اژدهای دریایی تاریک"},
    {"item_id": "v_s5_a", "name": "زره اژدهای دریایی تاریک", "category": "زره", "subcategory": "دریایی", "power": 5, "price": 1000, "description": "زره اختصاصی اژدهای دریایی تاریک"},
    {"item_id": "v_sp1", "name": "سایه شب", "category": "نیرو", "subcategory": "جاسوسی", "power": 2, "price": 1000, "weapon": "v_sp1_w", "armor": "v_sp1_a"},
    {"item_id": "v_sp1_w", "name": "سلاح سایه شب", "category": "سلاح", "subcategory": "جاسوسی", "power": 1, "price": 200, "description": "سلاح اختصاصی سایه شب"},
    {"item_id": "v_sp1_a", "name": "زره سایه شب", "category": "زره", "subcategory": "جاسوسی", "power": 1, "price": 200, "description": "زره اختصاصی سایه شب"},
    {"item_id": "v_sp2", "name": "جاسوس خونین", "category": "نیرو", "subcategory": "جاسوسی", "power": 3, "price": 1800, "weapon": "v_sp2_w", "armor": "v_sp2_a"},
    {"item_id": "v_sp2_w", "name": "سلاح جاسوس خونین", "category": "سلاح", "subcategory": "جاسوسی", "power": 1, "price": 360, "description": "سلاح اختصاصی جاسوس خونین"},
    {"item_id": "v_sp2_a", "name": "زره جاسوس خونین", "category": "زره", "subcategory": "جاسوسی", "power": 1, "price": 360, "description": "زره اختصاصی جاسوس خونین"},
    {"item_id": "v_sp3", "name": "قاتل خاموش", "category": "نیرو", "subcategory": "جاسوسی", "power": 5, "price": 3000, "weapon": "v_sp3_w", "armor": "v_sp3_a"},
    {"item_id": "v_sp3_w", "name": "سلاح قاتل خاموش", "category": "سلاح", "subcategory": "جاسوسی", "power": 2, "price": 600, "description": "سلاح اختصاصی قاتل خاموش"},
    {"item_id": "v_sp3_a", "name": "زره قاتل خاموش", "category": "زره", "subcategory": "جاسوسی", "power": 2, "price": 600, "description": "زره اختصاصی قاتل خاموش"},
    {"item_id": "v_sp4", "name": "رهبر سایه‌ها", "category": "نیرو", "subcategory": "جاسوسی", "power": 7, "price": 4000, "weapon": "v_sp4_w", "armor": "v_sp4_a"},
    {"item_id": "v_sp4_w", "name": "سلاح رهبر سایه‌ها", "category": "سلاح", "subcategory": "جاسوسی", "power": 3, "price": 800, "description": "سلاح اختصاصی رهبر سایه‌ها"},
    {"item_id": "v_sp4_a", "name": "زره رهبر سایه‌ها", "category": "زره", "subcategory": "جاسوسی", "power": 3, "price": 800, "description": "زره اختصاصی رهبر سایه‌ها"},
    {"item_id": "v_sp5", "name": "استاد شب", "category": "نیرو", "subcategory": "جاسوسی", "power": 10, "price": 6000, "weapon": "v_sp5_w", "armor": "v_sp5_a", "is_commander": True},
    {"item_id": "v_sp5_w", "name": "سلاح استاد شب", "category": "سلاح", "subcategory": "جاسوسی", "power": 5, "price": 1200, "description": "سلاح اختصاصی استاد شب"},
    {"item_id": "v_sp5_a", "name": "زره استاد شب", "category": "زره", "subcategory": "جاسوسی", "power": 5, "price": 1200, "description": "زره اختصاصی استاد شب"},
    {"item_id": "v_d1", "name": "نگهبان شب", "category": "نیرو", "subcategory": "حفاظتی", "power": 2, "price": 800, "weapon": "v_d1_w", "armor": "v_d1_a"},
    {"item_id": "v_d1_w", "name": "سلاح نگهبان شب", "category": "سلاح", "subcategory": "حفاظتی", "power": 1, "price": 160, "description": "سلاح اختصاصی نگهبان شب"},
    {"item_id": "v_d1_a", "name": "زره نگهبان شب", "category": "زره", "subcategory": "حفاظتی", "power": 1, "price": 160, "description": "زره اختصاصی نگهبان شب"},
    {"item_id": "v_d2", "name": "محافظ خونین", "category": "نیرو", "subcategory": "حفاظتی", "power": 3, "price": 1500, "weapon": "v_d2_w", "armor": "v_d2_a"},
    {"item_id": "v_d2_w", "name": "سلاح محافظ خونین", "category": "سلاح", "subcategory": "حفاظتی", "power": 1, "price": 300, "description": "سلاح اختصاصی محافظ خونین"},
    {"item_id": "v_d2_a", "name": "زره محافظ خونین", "category": "زره", "subcategory": "حفاظتی", "power": 1, "price": 300, "description": "زره اختصاصی محافظ خونین"},
    {"item_id": "v_d3", "name": "سرباز زره‌سیاه", "category": "نیرو", "subcategory": "حفاظتی", "power": 4, "price": 2500, "weapon": "v_d3_w", "armor": "v_d3_a"},
    {"item_id": "v_d3_w", "name": "سلاح سرباز زره‌سیاه", "category": "سلاح", "subcategory": "حفاظتی", "power": 2, "price": 500, "description": "سلاح اختصاصی سرباز زره‌سیاه"},
    {"item_id": "v_d3_a", "name": "زره سرباز زره‌سیاه", "category": "زره", "subcategory": "حفاظتی", "power": 2, "price": 500, "description": "زره اختصاصی سرباز زره‌سیاه"},
    {"item_id": "v_d4", "name": "مدافع قلعه تاریک", "category": "نیرو", "subcategory": "حفاظتی", "power": 5, "price": 3500, "weapon": "v_d4_w", "armor": "v_d4_a"},
    {"item_id": "v_d4_w", "name": "سلاح مدافع قلعه تاریک", "category": "سلاح", "subcategory": "حفاظتی", "power": 2, "price": 700, "description": "سلاح اختصاصی مدافع قلعه تاریک"},
    {"item_id": "v_d4_a", "name": "زره مدافع قلعه تاریک", "category": "زره", "subcategory": "حفاظتی", "power": 2, "price": 700, "description": "زره اختصاصی مدافع قلعه تاریک"},
    {"item_id": "v_d5", "name": "نگهبان لرد", "category": "نیرو", "subcategory": "حفاظتی", "power": 6, "price": 4500, "weapon": "v_d5_w", "armor": "v_d5_a"},
    {"item_id": "v_d5_w", "name": "سلاح نگهبان لرد", "category": "سلاح", "subcategory": "حفاظتی", "power": 3, "price": 900, "description": "سلاح اختصاصی نگهبان لرد"},
    {"item_id": "v_d5_a", "name": "زره نگهبان لرد", "category": "زره", "subcategory": "حفاظتی", "power": 3, "price": 900, "description": "زره اختصاصی نگهبان لرد"},
    {"item_id": "v_d6", "name": "محافظ وفادار تاریک", "category": "نیرو", "subcategory": "حفاظتی", "power": 7, "price": 5500, "weapon": "v_d6_w", "armor": "v_d6_a"},
    {"item_id": "v_d6_w", "name": "سلاح محافظ وفادار تاریک", "category": "سلاح", "subcategory": "حفاظتی", "power": 3, "price": 1100, "description": "سلاح اختصاصی محافظ وفادار تاریک"},
    {"item_id": "v_d6_a", "name": "زره محافظ وفادار تاریک", "category": "زره", "subcategory": "حفاظتی", "power": 3, "price": 1100, "description": "زره اختصاصی محافظ وفادار تاریک"},
    {"item_id": "v_d7", "name": "جنگجوی زره‌سیاه", "category": "نیرو", "subcategory": "حفاظتی", "power": 8, "price": 6500, "weapon": "v_d7_w", "armor": "v_d7_a"},
    {"item_id": "v_d7_w", "name": "سلاح جنگجوی زره‌سیاه", "category": "سلاح", "subcategory": "حفاظتی", "power": 4, "price": 1300, "description": "سلاح اختصاصی جنگجوی زره‌سیاه"},
    {"item_id": "v_d7_a", "name": "زره جنگجوی زره‌سیاه", "category": "زره", "subcategory": "حفاظتی", "power": 4, "price": 1300, "description": "زره اختصاصی جنگجوی زره‌سیاه"},
    {"item_id": "v_d8", "name": "مدافع افسانه‌ای شب", "category": "نیرو", "subcategory": "حفاظتی", "power": 9, "price": 7500, "weapon": "v_d8_w", "armor": "v_d8_a"},
    {"item_id": "v_d8_w", "name": "سلاح مدافع افسانه‌ای شب", "category": "سلاح", "subcategory": "حفاظتی", "power": 4, "price": 1500, "description": "سلاح اختصاصی مدافع افسانه‌ای شب"},
    {"item_id": "v_d8_a", "name": "زره مدافع افسانه‌ای شب", "category": "زره", "subcategory": "حفاظتی", "power": 4, "price": 1500, "description": "زره اختصاصی مدافع افسانه‌ای شب"},
    {"item_id": "v_d9", "name": "نگهبان اعظم تاریک", "category": "نیرو", "subcategory": "حفاظتی", "power": 10, "price": 8500, "weapon": "v_d9_w", "armor": "v_d9_a"},
    {"item_id": "v_d9_w", "name": "سلاح نگهبان اعظم تاریک", "category": "سلاح", "subcategory": "حفاظتی", "power": 5, "price": 1700, "description": "سلاح اختصاصی نگهبان اعظم تاریک"},
    {"item_id": "v_d9_a", "name": "زره نگهبان اعظم تاریک", "category": "زره", "subcategory": "حفاظتی", "power": 5, "price": 1700, "description": "زره اختصاصی نگهبان اعظم تاریک"},
    {"item_id": "v_d10", "name": "محافظ مقدس خونین", "category": "نیرو", "subcategory": "حفاظتی", "power": 12, "price": 10000, "weapon": "v_d10_w", "armor": "v_d10_a", "is_commander": True},
    {"item_id": "v_d10_w", "name": "سلاح محافظ مقدس خونین", "category": "سلاح", "subcategory": "حفاظتی", "power": 6, "price": 2000, "description": "سلاح اختصاصی محافظ مقدس خونین"},
    {"item_id": "v_d10_a", "name": "زره محافظ مقدس خونین", "category": "زره", "subcategory": "حفاظتی", "power": 6, "price": 2000, "description": "زره اختصاصی محافظ مقدس خونین"},
    {"item_id": "v_c1", "name": "معجون خون", "category": "مصرفی", "subcategory": None, "power": 0, "price": 150, "description": "افزایش قدرت حمله"},
    {"item_id": "v_c2", "name": "طلسم تاریک", "category": "مصرفی", "subcategory": None, "power": 0, "price": 200, "description": "حفاظت موقت"},
    {"item_id": "v_c3", "name": "نقشه شب", "category": "مصرفی", "subcategory": None, "power": 0, "price": 100, "description": "افزایش دقت سناریو"},
]

HUMAN_MILITARY = [
    {"item_id": "h_g1", "name": "سرباز پیاده", "category": "نیرو", "subcategory": "زمینی", "power": 1, "price": 500, "weapon": "h_g1_w", "armor": "h_g1_a"},
    {"item_id": "h_g1_w", "name": "سلاح سرباز پیاده", "category": "سلاح", "subcategory": "زمینی", "power": 1, "price": 100, "description": "سلاح اختصاصی سرباز پیاده"},
    {"item_id": "h_g1_a", "name": "زره سرباز پیاده", "category": "زره", "subcategory": "زمینی", "power": 1, "price": 100, "description": "زره اختصاصی سرباز پیاده"},
    {"item_id": "h_g2", "name": "جنگجوی آموزش‌دیده", "category": "نیرو", "subcategory": "زمینی", "power": 3, "price": 1500, "weapon": "h_g2_w", "armor": "h_g2_a"},
    {"item_id": "h_g2_w", "name": "سلاح جنگجوی آموزش‌دیده", "category": "سلاح", "subcategory": "زمینی", "power": 1, "price": 300, "description": "سلاح اختصاصی جنگجوی آموزش‌دیده"},
    {"item_id": "h_g2_a", "name": "زره جنگجوی آموزش‌دیده", "category": "زره", "subcategory": "زمینی", "power": 1, "price": 300, "description": "زره اختصاصی جنگجوی آموزش‌دیده"},
    {"item_id": "h_g3", "name": "کماندار سلطنتی", "category": "نیرو", "subcategory": "زمینی", "power": 4, "price": 2500, "weapon": "h_g3_w", "armor": "h_g3_a"},
    {"item_id": "h_g3_w", "name": "سلاح کماندار سلطنتی", "category": "سلاح", "subcategory": "زمینی", "power": 2, "price": 500, "description": "سلاح اختصاصی کماندار سلطنتی"},
    {"item_id": "h_g3_a", "name": "زره کماندار سلطنتی", "category": "زره", "subcategory": "زمینی", "power": 2, "price": 500, "description": "زره اختصاصی کماندار سلطنتی"},
    {"item_id": "h_g4", "name": "شمشیرزن نخبه", "category": "نیرو", "subcategory": "زمینی", "power": 5, "price": 3500, "weapon": "h_g4_w", "armor": "h_g4_a"},
    {"item_id": "h_g4_w", "name": "سلاح شمشیرزن نخبه", "category": "سلاح", "subcategory": "زمینی", "power": 2, "price": 700, "description": "سلاح اختصاصی شمشیرزن نخبه"},
    {"item_id": "h_g4_a", "name": "زره شمشیرزن نخبه", "category": "زره", "subcategory": "زمینی", "power": 2, "price": 700, "description": "زره اختصاصی شمشیرزن نخبه"},
    {"item_id": "h_g5", "name": "فرمانده انسان", "category": "نیرو", "subcategory": "زمینی", "power": 10, "price": 5000, "weapon": "h_g5_w", "armor": "h_g5_a", "is_commander": True},
    {"item_id": "h_g5_w", "name": "سلاح فرمانده انسان", "category": "سلاح", "subcategory": "زمینی", "power": 5, "price": 1000, "description": "سلاح اختصاصی فرمانده انسان"},
    {"item_id": "h_g5_a", "name": "زره فرمانده انسان", "category": "زره", "subcategory": "زمینی", "power": 5, "price": 1000, "description": "زره اختصاصی فرمانده انسان"},
    {"item_id": "h_a1", "name": "بالون دیده‌بانی", "category": "نیرو", "subcategory": "هوایی", "power": 2, "price": 800, "weapon": "h_a1_w", "armor": "h_a1_a"},
    {"item_id": "h_a1_w", "name": "سلاح بالون دیده‌بانی", "category": "سلاح", "subcategory": "هوایی", "power": 1, "price": 160, "description": "سلاح اختصاصی بالون دیده‌بانی"},
    {"item_id": "h_a1_a", "name": "زره بالون دیده‌بانی", "category": "زره", "subcategory": "هوایی", "power": 1, "price": 160, "description": "زره اختصاصی بالون دیده‌بانی"},
    {"item_id": "h_a2", "name": "عقاب آموزش‌دیده", "category": "نیرو", "subcategory": "هوایی", "power": 3, "price": 1200, "weapon": "h_a2_w", "armor": "h_a2_a"},
    {"item_id": "h_a2_w", "name": "سلاح عقاب آموزش‌دیده", "category": "سلاح", "subcategory": "هوایی", "power": 1, "price": 240, "description": "سلاح اختصاصی عقاب آموزش‌دیده"},
    {"item_id": "h_a2_a", "name": "زره عقاب آموزش‌دیده", "category": "زره", "subcategory": "هوایی", "power": 1, "price": 240, "description": "زره اختصاصی عقاب آموزش‌دیده"},
    {"item_id": "h_a3", "name": "بالگرد سبک", "category": "نیرو", "subcategory": "هوایی", "power": 5, "price": 2500, "weapon": "h_a3_w", "armor": "h_a3_a"},
    {"item_id": "h_a3_w", "name": "سلاح بالگرد سبک", "category": "سلاح", "subcategory": "هوایی", "power": 2, "price": 500, "description": "سلاح اختصاصی بالگرد سبک"},
    {"item_id": "h_a3_a", "name": "زره بالگرد سبک", "category": "زره", "subcategory": "هوایی", "power": 2, "price": 500, "description": "زره اختصاصی بالگرد سبک"},
    {"item_id": "h_a4", "name": "جنگنده هوایی", "category": "نیرو", "subcategory": "هوایی", "power": 6, "price": 3500, "weapon": "h_a4_w", "armor": "h_a4_a"},
    {"item_id": "h_a4_w", "name": "سلاح جنگنده هوایی", "category": "سلاح", "subcategory": "هوایی", "power": 3, "price": 700, "description": "سلاح اختصاصی جنگنده هوایی"},
    {"item_id": "h_a4_a", "name": "زره جنگنده هوایی", "category": "زره", "subcategory": "هوایی", "power": 3, "price": 700, "description": "زره اختصاصی جنگنده هوایی"},
    {"item_id": "h_a5", "name": "فرمانده آسمان", "category": "نیرو", "subcategory": "هوایی", "power": 10, "price": 5000, "weapon": "h_a5_w", "armor": "h_a5_a", "is_commander": True},
    {"item_id": "h_a5_w", "name": "سلاح فرمانده آسمان", "category": "سلاح", "subcategory": "هوایی", "power": 5, "price": 1000, "description": "سلاح اختصاصی فرمانده آسمان"},
    {"item_id": "h_a5_a", "name": "زره فرمانده آسمان", "category": "زره", "subcategory": "هوایی", "power": 5, "price": 1000, "description": "زره اختصاصی فرمانده آسمان"},
    {"item_id": "h_s1", "name": "قایق جنگی", "category": "نیرو", "subcategory": "دریایی", "power": 1, "price": 500, "weapon": "h_s1_w", "armor": "h_s1_a"},
    {"item_id": "h_s1_w", "name": "سلاح قایق جنگی", "category": "سلاح", "subcategory": "دریایی", "power": 1, "price": 100, "description": "سلاح اختصاصی قایق جنگی"},
    {"item_id": "h_s1_a", "name": "زره قایق جنگی", "category": "زره", "subcategory": "دریایی", "power": 1, "price": 100, "description": "زره اختصاصی قایق جنگی"},
    {"item_id": "h_s2", "name": "کشتی تندرو", "category": "نیرو", "subcategory": "دریایی", "power": 3, "price": 1500, "weapon": "h_s2_w", "armor": "h_s2_a"},
    {"item_id": "h_s2_w", "name": "سلاح کشتی تندرو", "category": "سلاح", "subcategory": "دریایی", "power": 1, "price": 300, "description": "سلاح اختصاصی کشتی تندرو"},
    {"item_id": "h_s2_a", "name": "زره کشتی تندرو", "category": "زره", "subcategory": "دریایی", "power": 1, "price": 300, "description": "زره اختصاصی کشتی تندرو"},
    {"item_id": "h_s3", "name": "ناوچه جنگی", "category": "نیرو", "subcategory": "دریایی", "power": 4, "price": 2500, "weapon": "h_s3_w", "armor": "h_s3_a"},
    {"item_id": "h_s3_w", "name": "سلاح ناوچه جنگی", "category": "سلاح", "subcategory": "دریایی", "power": 2, "price": 500, "description": "سلاح اختصاصی ناوچه جنگی"},
    {"item_id": "h_s3_a", "name": "زره ناوچه جنگی", "category": "زره", "subcategory": "دریایی", "power": 2, "price": 500, "description": "زره اختصاصی ناوچه جنگی"},
    {"item_id": "h_s4", "name": "ناوشکن", "category": "نیرو", "subcategory": "دریایی", "power": 6, "price": 3500, "weapon": "h_s4_w", "armor": "h_s4_a"},
    {"item_id": "h_s4_w", "name": "سلاح ناوشکن", "category": "سلاح", "subcategory": "دریایی", "power": 3, "price": 700, "description": "سلاح اختصاصی ناوشکن"},
    {"item_id": "h_s4_a", "name": "زره ناوشکن", "category": "زره", "subcategory": "دریایی", "power": 3, "price": 700, "description": "زره اختصاصی ناوشکن"},
    {"item_id": "h_s5", "name": "ناو فرماندهی", "category": "نیرو", "subcategory": "دریایی", "power": 10, "price": 5000, "weapon": "h_s5_w", "armor": "h_s5_a", "is_commander": True},
    {"item_id": "h_s5_w", "name": "سلاح ناو فرماندهی", "category": "سلاح", "subcategory": "دریایی", "power": 5, "price": 1000, "description": "سلاح اختصاصی ناو فرماندهی"},
    {"item_id": "h_s5_a", "name": "زره ناو فرماندهی", "category": "زره", "subcategory": "دریایی", "power": 5, "price": 1000, "description": "زره اختصاصی ناو فرماندهی"},
    {"item_id": "h_sp1", "name": "دیده‌بان", "category": "نیرو", "subcategory": "جاسوسی", "power": 2, "price": 1000, "weapon": "h_sp1_w", "armor": "h_sp1_a"},
    {"item_id": "h_sp1_w", "name": "سلاح دیده‌بان", "category": "سلاح", "subcategory": "جاسوسی", "power": 1, "price": 200, "description": "سلاح اختصاصی دیده‌بان"},
    {"item_id": "h_sp1_a", "name": "زره دیده‌بان", "category": "زره", "subcategory": "جاسوسی", "power": 1, "price": 200, "description": "زره اختصاصی دیده‌بان"},
    {"item_id": "h_sp2", "name": "جاسوس میدانی", "category": "نیرو", "subcategory": "جاسوسی", "power": 3, "price": 1800, "weapon": "h_sp2_w", "armor": "h_sp2_a"},
    {"item_id": "h_sp2_w", "name": "سلاح جاسوس میدانی", "category": "سلاح", "subcategory": "جاسوسی", "power": 1, "price": 360, "description": "سلاح اختصاصی جاسوس میدانی"},
    {"item_id": "h_sp2_a", "name": "زره جاسوس میدانی", "category": "زره", "subcategory": "جاسوسی", "power": 1, "price": 360, "description": "زره اختصاصی جاسوس میدانی"},
    {"item_id": "h_sp3", "name": "مأمور نفوذی", "category": "نیرو", "subcategory": "جاسوسی", "power": 5, "price": 3000, "weapon": "h_sp3_w", "armor": "h_sp3_a"},
    {"item_id": "h_sp3_w", "name": "سلاح مأمور نفوذی", "category": "سلاح", "subcategory": "جاسوسی", "power": 2, "price": 600, "description": "سلاح اختصاصی مأمور نفوذی"},
    {"item_id": "h_sp3_a", "name": "زره مأمور نفوذی", "category": "زره", "subcategory": "جاسوسی", "power": 2, "price": 600, "description": "زره اختصاصی مأمور نفوذی"},
    {"item_id": "h_sp4", "name": "رهبر اطلاعات", "category": "نیرو", "subcategory": "جاسوسی", "power": 7, "price": 4000, "weapon": "h_sp4_w", "armor": "h_sp4_a"},
    {"item_id": "h_sp4_w", "name": "سلاح رهبر اطلاعات", "category": "سلاح", "subcategory": "جاسوسی", "power": 3, "price": 800, "description": "سلاح اختصاصی رهبر اطلاعات"},
    {"item_id": "h_sp4_a", "name": "زره رهبر اطلاعات", "category": "زره", "subcategory": "جاسوسی", "power": 3, "price": 800, "description": "زره اختصاصی رهبر اطلاعات"},
    {"item_id": "h_sp5", "name": "استاد جاسوسی", "category": "نیرو", "subcategory": "جاسوسی", "power": 10, "price": 6000, "weapon": "h_sp5_w", "armor": "h_sp5_a", "is_commander": True},
    {"item_id": "h_sp5_w", "name": "سلاح استاد جاسوسی", "category": "سلاح", "subcategory": "جاسوسی", "power": 5, "price": 1200, "description": "سلاح اختصاصی استاد جاسوسی"},
    {"item_id": "h_sp5_a", "name": "زره استاد جاسوسی", "category": "زره", "subcategory": "جاسوسی", "power": 5, "price": 1200, "description": "زره اختصاصی استاد جاسوسی"},
    {"item_id": "h_d1", "name": "نگهبان شهر", "category": "نیرو", "subcategory": "حفاظتی", "power": 2, "price": 800, "weapon": "h_d1_w", "armor": "h_d1_a"},
    {"item_id": "h_d1_w", "name": "سلاح نگهبان شهر", "category": "سلاح", "subcategory": "حفاظتی", "power": 1, "price": 160, "description": "سلاح اختصاصی نگهبان شهر"},
    {"item_id": "h_d1_a", "name": "زره نگهبان شهر", "category": "زره", "subcategory": "حفاظتی", "power": 1, "price": 160, "description": "زره اختصاصی نگهبان شهر"},
    {"item_id": "h_d2", "name": "محافظ سلطنتی", "category": "نیرو", "subcategory": "حفاظتی", "power": 3, "price": 1500, "weapon": "h_d2_w", "armor": "h_d2_a"},
    {"item_id": "h_d2_w", "name": "سلاح محافظ سلطنتی", "category": "سلاح", "subcategory": "حفاظتی", "power": 1, "price": 300, "description": "سلاح اختصاصی محافظ سلطنتی"},
    {"item_id": "h_d2_a", "name": "زره محافظ سلطنتی", "category": "زره", "subcategory": "حفاظتی", "power": 1, "price": 300, "description": "زره اختصاصی محافظ سلطنتی"},
    {"item_id": "h_d3", "name": "سرباز زرهی", "category": "نیرو", "subcategory": "حفاظتی", "power": 4, "price": 2500, "weapon": "h_d3_w", "armor": "h_d3_a"},
    {"item_id": "h_d3_w", "name": "سلاح سرباز زرهی", "category": "سلاح", "subcategory": "حفاظتی", "power": 2, "price": 500, "description": "سلاح اختصاصی سرباز زرهی"},
    {"item_id": "h_d3_a", "name": "زره سرباز زرهی", "category": "زره", "subcategory": "حفاظتی", "power": 2, "price": 500, "description": "زره اختصاصی سرباز زرهی"},
    {"item_id": "h_d4", "name": "مدافع قلعه", "category": "نیرو", "subcategory": "حفاظتی", "power": 5, "price": 3500, "weapon": "h_d4_w", "armor": "h_d4_a"},
    {"item_id": "h_d4_w", "name": "سلاح مدافع قلعه", "category": "سلاح", "subcategory": "حفاظتی", "power": 2, "price": 700, "description": "سلاح اختصاصی مدافع قلعه"},
    {"item_id": "h_d4_a", "name": "زره مدافع قلعه", "category": "زره", "subcategory": "حفاظتی", "power": 2, "price": 700, "description": "زره اختصاصی مدافع قلعه"},
    {"item_id": "h_d5", "name": "نگهبان فرمانده", "category": "نیرو", "subcategory": "حفاظتی", "power": 6, "price": 4500, "weapon": "h_d5_w", "armor": "h_d5_a"},
    {"item_id": "h_d5_w", "name": "سلاح نگهبان فرمانده", "category": "سلاح", "subcategory": "حفاظتی", "power": 3, "price": 900, "description": "سلاح اختصاصی نگهبان فرمانده"},
    {"item_id": "h_d5_a", "name": "زره نگهبان فرمانده", "category": "زره", "subcategory": "حفاظتی", "power": 3, "price": 900, "description": "زره اختصاصی نگهبان فرمانده"},
    {"item_id": "h_d6", "name": "محافظ ویژه", "category": "نیرو", "subcategory": "حفاظتی", "power": 7, "price": 5500, "weapon": "h_d6_w", "armor": "h_d6_a"},
    {"item_id": "h_d6_w", "name": "سلاح محافظ ویژه", "category": "سلاح", "subcategory": "حفاظتی", "power": 3, "price": 1100, "description": "سلاح اختصاصی محافظ ویژه"},
    {"item_id": "h_d6_a", "name": "زره محافظ ویژه", "category": "زره", "subcategory": "حفاظتی", "power": 3, "price": 1100, "description": "زره اختصاصی محافظ ویژه"},
    {"item_id": "h_d7", "name": "جنگجوی سنگین", "category": "نیرو", "subcategory": "حفاظتی", "power": 8, "price": 6500, "weapon": "h_d7_w", "armor": "h_d7_a"},
    {"item_id": "h_d7_w", "name": "سلاح جنگجوی سنگین", "category": "سلاح", "subcategory": "حفاظتی", "power": 4, "price": 1300, "description": "سلاح اختصاصی جنگجوی سنگین"},
    {"item_id": "h_d7_a", "name": "زره جنگجوی سنگین", "category": "زره", "subcategory": "حفاظتی", "power": 4, "price": 1300, "description": "زره اختصاصی جنگجوی سنگین"},
    {"item_id": "h_d8", "name": "مدافع افسانه‌ای", "category": "نیرو", "subcategory": "حفاظتی", "power": 9, "price": 7500, "weapon": "h_d8_w", "armor": "h_d8_a"},
    {"item_id": "h_d8_w", "name": "سلاح مدافع افسانه‌ای", "category": "سلاح", "subcategory": "حفاظتی", "power": 4, "price": 1500, "description": "سلاح اختصاصی مدافع افسانه‌ای"},
    {"item_id": "h_d8_a", "name": "زره مدافع افسانه‌ای", "category": "زره", "subcategory": "حفاظتی", "power": 4, "price": 1500, "description": "زره اختصاصی مدافع افسانه‌ای"},
    {"item_id": "h_d9", "name": "نگهبان اعظم", "category": "نیرو", "subcategory": "حفاظتی", "power": 10, "price": 8500, "weapon": "h_d9_w", "armor": "h_d9_a"},
    {"item_id": "h_d9_w", "name": "سلاح نگهبان اعظم", "category": "سلاح", "subcategory": "حفاظتی", "power": 5, "price": 1700, "description": "سلاح اختصاصی نگهبان اعظم"},
    {"item_id": "h_d9_a", "name": "زره نگهبان اعظم", "category": "زره", "subcategory": "حفاظتی", "power": 5, "price": 1700, "description": "زره اختصاصی نگهبان اعظم"},
    {"item_id": "h_d10", "name": "محافظ پایتخت", "category": "نیرو", "subcategory": "حفاظتی", "power": 12, "price": 10000, "weapon": "h_d10_w", "armor": "h_d10_a", "is_commander": True},
    {"item_id": "h_d10_w", "name": "سلاح محافظ پایتخت", "category": "سلاح", "subcategory": "حفاظتی", "power": 6, "price": 2000, "description": "سلاح اختصاصی محافظ پایتخت"},
    {"item_id": "h_d10_a", "name": "زره محافظ پایتخت", "category": "زره", "subcategory": "حفاظتی", "power": 6, "price": 2000, "description": "زره اختصاصی محافظ پایتخت"},
    {"item_id": "h_c1", "name": "داروی قدرت", "category": "مصرفی", "subcategory": None, "power": 0, "price": 150, "description": "افزایش قدرت حمله"},
    {"item_id": "h_c2", "name": "طلسم محافظ", "category": "مصرفی", "subcategory": None, "power": 0, "price": 200, "description": "حفاظت موقت"},
    {"item_id": "h_c3", "name": "نقشه جنگی", "category": "مصرفی", "subcategory": None, "power": 0, "price": 100, "description": "افزایش دقت سناریو"},
]

# سازگاری با نام‌های قدیمی
SHOP_ITEMS = {
    "گرگینه": WOLF_MILITARY,
    "خون\u200cآشام": VAMP_MILITARY,
    "انسان": HUMAN_MILITARY,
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


# ─── عکس بنر خوشامدگویی ───
# آیدی فایل عکس (بعد از آپلود در تلگرام، file_id را بگیر)
WELCOME_BANNER_FILE_ID = "AgACAgQAAxkBAAIFY2sZJ2jXaoYt3ZZ5c8zQw95fdrDgAAKlEGsbQ6PIUINrg90ifMSTAQADAgADeQADPQQ"  # ← باید با file_id واقعی جایگزین شود

# ─── رنگ تیم‌ها ───
TEAM_COLORS = {
    "گرگینه": {"emoji": "🐺", "color_emoji": "🔘", "color_name": "نقره‌ای", "hex": "#808080"},
    "خون‌آشام": {"emoji": "🧛", "color_emoji": "🔴", "color_name": "قرمز", "hex": "#8B0000"},
    "انسان": {"emoji": "👤", "color_emoji": "🔵", "color_name": "آبی", "hex": "#4169E1"},
}

# ─── متن آموزش ───
GAME_TUTORIAL = """
📖 <b>آموزش بازی SAGA</b>

🌑 <b>داستان</b>
در سرزمینی که جنگ همه چیز را بلعیده، سه تیم برای بقا می‌جنگند:
🐺 <b>گرگینه‌ها</b> — وحشی، سریع، بی‌رحم
🧛 <b>خون‌آشام‌ها</b> — قدیمی، مرموز، تشنه
👤 <b>انسان‌ها</b> — ضعیف ولی متحد

🎯 <b>هدف</b>
کشورت را از خاکستر بلند کن، ارتش بساز، و سرزمین را تصاحب کن.

⚙️ <b>مکانیک‌های اصلی</b>

💰 <b>اقتصاد</b>
• از بازارچه نیرو و تجهیزات بخر
• معدن بساز تا درآمد روزانه داشته باشی
• بودجه قبیله را مدیریت کن

⚔️ <b>سناریو</b>
• از خزانه نیرو انتخاب کن
• سناریوی حمله/دفاع/خرابکاری/ساخت‌ساز بنویس
• ادمین سناریو را بررسی و تأیید می‌کند

🔄 <b>کاروان</b>
• تجهیزات را بین قبایل هم‌تیم انتقال بده
• با تیم‌های دیگر تجارت کن

📢 <b>بیانیه</b>
• بیانیه عمومی منتشر کن
• در کانال @Countries_saga دیده می‌شود

🏆 <b>پیروزی</b>
• قبیله‌ای که بیشترین سرزمین و منابع را داشته باشد، برنده است
• اتحادها موقتی هستند — مراقب خنجر پشتت باش

━━━━━━━━━━━━━━━━━━━
🎮 آماده‌ای؟ روی «شروع بازی» بزن.
"""


# ─── آموزش تعاملی (موضوعی) ───
TUTORIAL_TOPICS = {
    "start": {
        "title": "شروع بازی",
        "emoji": "🎮",
        "content": """
<b>🎮 شروع بازی</b>

<blockquote>
1️⃣ روی «شروع بازی» بزن.
2️⃣ یه تیم انتخاب کن (🐺 گرگینه / 🧛 خون‌آشام / 👤 انسان).
3️⃣ یه کشور از اون تیم انتخاب کن.
4️⃣ حالا توی منوی اصلی هستی!

⚠️ بعضی کشورها قفل هستن. برای ورود بهشون باید از ادمین کد دعوت بگیری.
</blockquote>
"""
    },
    "inventory": {
        "title": "خزانه",
        "emoji": "🎒",
        "content": """
<b>🎒 خزانه</b>

<blockquote>
خزانه محل نگهداری <b>نیروها، سلاح‌ها، زره‌ها و آیتم‌های مصرفی</b> قبیله‌ت هست.

📌 <b>چطور استفاده کنی؟</b>
• نیروها و تجهیزاتت رو اینجا می‌بینی.
• قدرت کل ارتشت رو چک می‌کنی.
• برای سناریو، نیروها رو از اینجا انتخاب می‌کنی.

💡 <b>نکته:</b>
هر آیتمی که بخری، اول میره توی خزانه. بعد می‌تونی توی سناریو استفاده کنی.
</blockquote>
"""
    },
    "shop": {
        "title": "بازارچه",
        "emoji": "🛒",
        "content": """
<b>🛒 بازارچه</b>

<blockquote>
اینجا می‌تونی <b>نیرو، سلاح، زره و آیتم مصرفی</b> بخری.

📂 <b>دسته‌بندی‌ها:</b>
• 🏞️ <b>زمینی:</b> نیروهای حمله زمینی
• 🦅 <b>هوایی:</b> نیروهای حمله هوایی
• 🌊 <b>دریایی:</b> نیروهای حمله دریایی
• 🕵️ <b>جاسوسی:</b> نیروهای اطلاعاتی
• 🛡️ <b>حفاظتی:</b> نیروهای دفاعی
• 🗡️ <b>سلاح:</b> برای تقویت نیروها
• 🛡️ <b>زره:</b> برای محافظت
• 💊 <b>مصرفی:</b> برای بونوس موقت

💡 <b>نکته:</b>
هر آیتمی که می‌خری، اول میره توی خزانه. بعد می‌تونی توی سناریو استفاده کنی.
</blockquote>
"""
    },
    "income": {
        "title": "معادن",
        "emoji": "💎",
        "content": """
<b>💎 معادن</b>

<blockquote>
اینجا می‌تونی <b>معدن</b> بخری تا درآمد روزانه داشته باشی.

📌 <b>چطور کار می‌کنه؟</b>
• معدن می‌خری → درآمد روزانه به بودجه قبیله اضافه می‌شه.
• هر معدن سطح داره. با ارتقا، درآمدش بیشتر می‌شه.

💡 <b>نکته:</b>
درآمدها <b>فقط توسط ادمین</b> ارسال می‌شن. وقتی ادمین دکمه «ارسال درآمد» رو بزنه، به همه قبایل پیام می‌ره.
</blockquote>
"""
    },
    "announcement": {
        "title": "بیانیه",
        "emoji": "📢",
        "content": """
<b>📢 بیانیه</b>

<blockquote>
اینجا می‌تونی <b>بیانیه عمومی</b> بفرستی.

📌 <b>چطور کار می‌کنه؟</b>
1️⃣ عنوان بیانیه رو بنویس.
2️⃣ متن بیانیه رو بنویس (می‌تونی عکس هم بفرستی).
3️⃣ بیانیه توی کانال <code>@Countries_saga</code> منتشر می‌شه.

💡 <b>نکته:</b>
بیانیه برای اعلام جنگ، اتحاد یا هر پیام عمومیه.
</blockquote>
"""
    },
    "scenario": {
        "title": "سناریو",
        "emoji": "⚔️",
        "content": """
<b>⚔️ سناریو</b>

<blockquote>
اینجا می‌تونی <b>سناریوی جنگی</b> بنویسی.

📂 <b>انواع سناریو:</b>
• ⚔️ <b>حمله:</b> به کشور دیگه
• 🛡️ <b>دفاع:</b> در برابر حمله
• 🕵️ <b>خرابکاری:</b> خراب کردن منابع دشمن
• 🏗️ <b>ساخت‌ساز:</b> ساخت تجهیزات

📌 <b>چطور کار می‌کنه؟</b>
1️⃣ نوع سناریو رو انتخاب کن.
2️⃣ نیروها رو از خزانه انتخاب کن (از انبار کم می‌شه).
3️⃣ متن سناریو رو بنویس (حداکثر ۴۰۰۰ کاراکتر).
4️⃣ سناریو به گروه ارسال می‌شه.
5️⃣ ادمین بررسی می‌کنه: تأیید / رد / انجام.

💡 <b>نکته:</b>
قدرت کل سناریو = مجموع (تعداد × قدرت) هر نیرو.
اگه فرمانده داشته باشی، ۲۰٪ بونوس می‌گیری!
</blockquote>
"""
    },
    "transfer": {
        "title": "کاروان",
        "emoji": "🔄",
        "content": """
<b>🔄 کاروان</b>

<blockquote>
اینجا می‌تونی <b>تجهیزات</b> رو بین قبایل هم‌تیم انتقال بدی.

📌 <b>چطور کار می‌کنه؟</b>
1️⃣ آیتم رو انتخاب کن.
2️⃣ تعداد رو وارد کن.
3️⃣ قبیله مقصد رو انتخاب کن.
4️⃣ تجهیزات منتقل می‌شه.

⚠️ <b>محدودیت:</b>
فقط بین قبایل <b>هم‌تیم</b> (مثلاً گرگینه به گرگینه).
</blockquote>
"""
    },
    "profile": {
        "title": "پروفایل",
        "emoji": "👤",
        "content": """
<b>👤 پروفایل</b>

<blockquote>
اینجا اطلاعات <b>شخصی</b> و <b>قبیله‌ت</b> رو می‌بینی.

📌 <b>اطلاعات:</b>
• نام کاربری
• آیدی تلگرام
• قبیله و تیم
• موجودی سکه
• تاریخ پیوستن

💡 <b>نکته:</b>
موجودی سکه = پول شخصی تو (برای خرید از بازارچه)
بودجه قبیله = پول مشترک قبیله (برای خرید معدن)
</blockquote>
"""
    },
    "weapons": {
        "title": "سلاح‌ها",
        "emoji": "🗡️",
        "content": """
<b>🗡️ سلاح‌ها</b>

<blockquote>
سلاح‌ها برای <b>تقویت نیروها</b> توی سناریو استفاده می‌شن.

📌 <b>چطور کار می‌کنه؟</b>
• هر نیرو یه سلاح مخصوص خودش داره.
• سلاح قدرت نیرو رو بیشتر می‌کنه.
• سلاح‌ها توی خزانه نگهداری می‌شن.

💡 <b>مثال:</b>
گرگ وحشی + دندان‌های تیز = قدرت ۲ (به‌جای ۱)
</blockquote>
"""
    },
    "armors": {
        "title": "زره‌ها",
        "emoji": "🛡️",
        "content": """
<b>🛡️ زره‌ها</b>

<blockquote>
زره‌ها برای <b>محافظت از نیروها</b> توی سناریو استفاده می‌شن.

📌 <b>چطور کار می‌کنه؟</b>
• هر نیرو یه زره مخصوص خودش داره.
• زره مقاومت نیرو رو بیشتر می‌کنه.
• زره‌ها توی خزانه نگهداری می‌شن.

💡 <b>مثال:</b>
گرگ وحشی + پوست ضخیم = مقاومت بیشتر در برابر حمله
</blockquote>
"""
    },
    "consumables": {
        "title": "مصرفی‌ها",
        "emoji": "💊",
        "content": """
<b>💊 مصرفی‌ها</b>

<blockquote>
آیتم‌های مصرفی برای <b>بونوس موقت</b> توی سناریو استفاده می‌شن.

📌 <b>انواع:</b>
• 💊 <b>معجون قدرت:</b> قدرت +۲ برای یک حمله
• 🛡️ <b>طلسم محافظ:</b> دفاع +۲ برای یک دفاع
• 🗺️ <b>نقشه جنگی:</b> افشای نقشه دشمن

💡 <b>نکته:</b>
مصرفی‌ها فقط یه بار استفاده می‌شن (بعد از حمله از بین می‌رن).
</blockquote>
"""
    },
    "tribes": {
        "title": "قبایل و قفل",
        "emoji": "🏰",
        "content": """
<b>🏰 قبایل و قفل</b>

<blockquote>
هر تیم (گرگینه، خون‌آشام، انسان) <b>۳ قبیله</b> داره.

📌 <b>قفل قبیله:</b>
• بعضی قبایل <b>قفل</b> هستن (🔒).
• برای ورود، باید از ادمین <b>کد دعوت</b> بگیری.
• ادمین می‌تونه قبیله رو قفل/باز کنه.

📌 <b>ظرفیت:</b>
هر قبیله فقط <b>۱ نفر</b> می‌تونه داشته باشه.

💡 <b>نکته:</b>
اگه قبیله‌ت رو دوست نداری، می‌تونی از ادمین بخوای انتقالت بده.
</blockquote>
"""
    },
}


# ─── بازار سیاه ───
BLACK_MARKET_BANNER_FILE_ID = "AgACAgQAAxkBAAIGA2sZvODo5GBB2J5h38HGDfNGCMOFAALPEWsbQ6PIUNTs8jEGCJ96AQADAgADeQADPQQ"  # file_id عکس بازار سیاه (اختیاری)
BLACK_MARKET_MAX_LISTINGS = 5
