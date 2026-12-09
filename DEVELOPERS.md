ص# 📚 راهنمای توسعه‌دهندگان - بازی SAGA

## 📖 معرفی کلی

این ربات بازی SAGA یک سیستم مدیریت بازی چند‌نفره است که در تلگرام اجرا می‌شود. بازی شامل:
- ۳ تیم اصلی (گرگینه، خونآشام، انسان)
- قبایل متعلق به هر تیم
- سیستم اقتصادی (سکه، بودجه، درآمد)
- سیستم سناریوهای جنگی
- پنل مدیریت کامل برای ادمین‌ها

---

## 🏗️ معماری کد

### ساختار کلی

```
bot/
├── bot.py          # لاجیک اصلی ربات و تمام هندلرها
├── database.py    # توابع دیتابیس (CRUD operations)
├── models.py      # مدل‌های SQLAlchemy
├── config.py      # تنظیمات و داده‌های بازی
└── requirements.txt # وابستگی‌ها
```

### جریان کار (Workflow)

```
شروع
  ↓
ثبت‌نام کاربر
  ↓
انتخاب تیم
  ↓
انتخاب قبیله
  ↓
منوی اصلی
  ├─ 🎒 خزانه
  ├─ 🛒 بازارچه
  ├─ 💎 معادن
  ├─ 📢 بیانیه
  ├─ ⚔️ سناریو
  ├─ 🔄 کاروان
  └─ ⚙️ ادمین
```

---

## 🗄️ دیتابیس

### مدل‌های اصلی

#### 1. User (کاربران)
```python
{
    id: int,              # آیدی داخلی
    user_id: int,         # آیدی تلگرام
    username: str,        # نام کاربری
    tribe_id: int,        # قبیله‌ای که متعلق است
    money: float,         # پول شخصی
    is_admin: bool,       # آیا ادمین است
    created_at: datetime,
    updated_at: datetime
}
```

#### 2. Tribe (قبایل)
```python
{
    id: int,
    tribe_id: str,        # شناسه منحصر‌به‌فرد
    name: str,            # نام قبیله
    team: str,            # تیم تعلق (گرگینه/خونآشام/انسان)
    budget: float,        # بودجه قبیله
    is_private: bool,     # آیا خصوصی است
    invite_code: str,     # کد دعوت (اگر خصوصی باشد)
    members: [User],      # اعضای قبیله
    inventory: [Inventory],
    income_sources: [IncomeSource],
    scenarios: [Scenario]
}
```

#### 3. Item (آیتم‌های بازارچه)
```python
{
    id: int,
    item_id: str,         # شناسه منحصر‌به‌فرد
    name: str,            # نام آیتم
    team: str,            # تیم مالک
    category: str,        # دسته (سلاح/زره/مصرفی/نیرو)
    price: float,         # قیمت
    description: str      # توضیح
}
```

#### 4. Inventory (انبار)
```python
{
    id: int,
    tribe_id: int,        # قبیله مالک
    item_id: int,         # آیتم
    quantity: int         # تعداد
}
```

#### 5. IncomeSource (منابع درآمد)
```python
{
    id: int,
    tribe_id: int,        # قبیله مالک
    source_name: str,     # نام منبع (معدن سونایی، ...)
    source_id: str,       # شناسه منبع
    level: int,           # سطح (هر ارتقا درآمد را ۵۰% افزایش می‌دهد)
    base_income: float,   # درآمد اساسی
    last_claimed: datetime # آخرین بار دریافت
}
```

#### 6. Scenario (سناریوهای جنگی)
```python
{
    id: int,
    tribe_id: int,        # قبیله سازنده
    creator_id: int,      # کاربر سازنده
    category_id: int,     # جبهه جنگ
    operation_type: str,  # نوع عملیات (حمله/دفاع/...)
    forces: JSON,         # نیروهای انتخاب شده
    description: str,     # توضیح کامل عملیات
    status: str,          # وضعیت (pending/approved/rejected/executed)
    outcome: str,         # نتیجه (genocide/retreat/draw)
    created_at: datetime,
    updated_at: datetime
}
```

---

## 🔧 توابع دیتابیس

### قبیل‌ها

```python
# ایجاد قبیله جدید
create_tribe(tribe_id, name, team, is_private, budget)

# دریافت قبیله
get_tribe(tribe_id)
get_all_tribes()
get_tribes_by_team(team)

# به‌روز رسانی
update_tribe_budget(tribe_id, amount, operation)
update_tribe_name(tribe_id, new_name)

# حذف
delete_tribe(tribe_id)
```

### کاربران

```python
# ثبت‌نام
register_user(user_id, username)

# دریافت
get_user(user_id)
get_all_users()

# به‌روز رسانی
update_user_money(user_id, amount, operation)
assign_user_to_tribe(user_id, tribe_id)

# حذف
delete_user(user_id)
```

### انبار

```python
# دریافت
get_inventory(tribe_id)

# افزودن/حذف
add_to_inventory(tribe_id, item_id, quantity)
remove_from_inventory(tribe_id, item_id, quantity)

# پاک کردن کامل
clear_inventory(tribe_id)
```

### درآمد

```python
# خرید معدن
buy_income_source(tribe_id, source_id, source_name, base_income)

# دریافت منابع
get_income_sources(tribe_id)

# ارتقا
upgrade_income_source(tribe_id, source_id)

# دریافت درآمد
claim_daily_income(tribe_id)
```

### سناریو

```python
# ذخیره
save_scenario(tribe_id, creator_id, category_id, operation_type, forces, description)

# دریافت
get_scenario(scenario_id)
get_pending_scenarios()
get_all_scenarios()

# به‌روز رسانی
update_scenario_status(scenario_id, status, notes)
record_scenario_outcome(scenario_id, outcome)

# حذف
delete_scenario(scenario_id)
```

---

## 🎮 بخش‌های بازی

### 1. خزانه (🎒)
**فایل:** `bot.py` - تابع `show_inventory()`

**کارکرد:**
- نمایش موجودی پول شخصی
- نمایش بودجه قبیله
- نمایش تمام آیتم‌های انبار (دسته‌بندی شده)

**مثال:**
```
🎒 خزانه قبیله‌ی سیاه

💰 موجودی: 5,000 سکه
🏦 بودجه قبیله: 50,000 سکه

سلاح:
  • شمشیر فولادی: 2 عدد

زره:
  • زره چرمی: 1 عدد
```

---

### 2. بازارچه (🛒)
**فایل:** `bot.py` - توابع `show_shop()`, `confirm_buy()`

**کارکرد:**
- نمایش آیتم‌های قابل خرید (متناسب با تیم)
- خرید آیتم‌های متعدد
- بررسی موجودی

**جریان:**
1. انتخاب آیتم
2. ورود تعداد
3. نمایش قیمت کل
4. تأیید خرید
5. اضافه شدن به انبار و کم شدن موجودی

---

### 3. معادن (💎)
**فایل:** `bot.py` - توابع `show_income_menu()`, `claim_income()`

**کارکرد:**
- نمایش معادن و درآمد روزانه
- خرید معادن جدید
- ارتقا معادن
- دریافت درآمد

**قیمت خرید معدن:** درآمد × 5

**ارتقا:** هر سطح، درآمد × 1.5 افزایش می‌یابد

**مثال:**
```
معدن سونایی
  📊 سطح: 2
  💰 درآمد روزانه: 750 سکه
```

---

### 4. بیانیه (📢)
**فایل:** `bot.py` - توابع `announcement_menu()`, `enter_announcement_content()`

**کارکرد:**
- ارسال بیانیه‌های عمومی
- اختیار ارسال عکس همراه
- انتشار در کانال

**نکات:**
- شامل نام قبیله و نام فرستنده
- قابل حذف توسط فرستنده

---

### 5. سناریو (⚔️)
**فایل:** `bot.py` - توابع مربوطه

**مراحل:**
1. **انتخاب جبهه:** انتخاب منطقه جنگی
2. **انتخاب عملیات:** حمله/دفاع/نفوذ/خرابکاری
3. **انتخاب نیروها:** انتخاب از آیتم‌های نیرویی در انبار
4. **نوشتن توضیح:** شرح کامل عملیات
5. **ارسال:** ارسال برای تأیید ادمین

**وضعیت‌ها:**
- pending: در انتظار تأیید
- approved: تأیید شده
- rejected: رد شده
- executed: اجرا شده

---

### 6. کاروان (🔄)
**فایل:** `bot.py` - توابع `transfer_menu()`, `confirm_transfer()`

**کارکرد:**
- انتقال تجهیزات بین قبایل هم‌تیم
- انتخاب آیتم و تعداد
- انتخاب قبیله مقصد

**محدودیت:** فقط بین قبایل هم‌تیم

---

## 👑 پنل ادمین

### بخش‌های مدیریتی

#### 1. مدیریت پلیرها
```python
# توابع اصلی
admin_manage_players()      # لیست کاربران
admin_player_options()      # گزینه‌های هر کاربر
admin_change_money()        # تغییر پول
admin_delete_player()       # حذف کاربر
```

**امکانات:**
- مشاهده لیست کاربران
- تغییر پول (+/-)
- انتقال به قبیله دیگر
- حذف کاربر

---

#### 2. مدیریت سناریوها
```python
admin_manage_scenarios()     # لیست سناریوها
admin_scenario_details()     # جزئیات
approve_scenario()           # تأیید
reject_scenario()            # رد
record_outcome()            # ثبت نتیجه
```

**امکانات:**
- مشاهده سناریوهای منتظر تأیید
- تأیید/رد سناریو
- ثبت نتیجه (قتل عام/عقب‌نشینی/تساوی)

---

#### 3. مدیریت بازارچه
```python
admin_manage_shop()         # مدیریت آیتم‌ها
add_shop_item()             # اضافه کردن
delete_shop_item()          # حذف
```

---

#### 4. ارسال پیام سراسری
```python
broadcast_menu()            # منوی ارسال
enter_broadcast_message()   # ورود پیغام
```

**امکانات:**
- ارسال پیام به تمام کاربران

---

## 🔐 دسترسی ادمین

### تنظیم دسترسی

```python
ADMIN_PERMISSIONS = {
    "manager_players": "مدیریت پلیرها",
    "manager_tribes": "مدیریت قبایل",
    "manager_shop": "مدیریت بازارچه",
    "manager_inventory": "مدیریت دارایی‌ها",
    "manager_income": "مدیریت معادن",
    "manager_scenarios": "مدیریت سناریوها",
    "manager_categories": "مدیریت دسته‌بندی‌ها",
    "manager_invites": "مدیریت کدهای دعوت",
    "manager_admins": "مدیریت ادمین‌ها",
    "send_broadcast": "ارسال پیام سراسری",
}
```

### چگونگی ادمین شدن

```python
# در config.py
ADMIN_IDS = [123456789, 987654321]  # آیدی‌های ادمین
```

---

## 📝 نمونه‌های کد

### خرید آیتم

```python
# دریافت کاربر
user = get_user(user_id)
tribe = user.tribe

# دریافت قیمت آیتم
item = get_item(item_id)
total_price = item.price * quantity

# بررسی موجودی
if user.money >= total_price:
    # انجام خرید
    add_to_inventory(tribe.tribe_id, item_id, quantity)
    update_user_money(user_id, total_price, "remove")
```

### ذخیره سناریو

```python
forces = {
    "warriors": 5,
    "mages": 2,
    "archers": 10
}

scenario = save_scenario(
    tribe_id="tribe_1",
    creator_id=123456789,
    category_id="front_north",
    operation_type="حمله",
    forces=forces,
    description="توضیح عملیات..."
)
```

### اطلاع‌رسانی به قبیله

```python
await send_tribe_notification(
    context,
    tribe_id="tribe_1",
    message="📢 پیام برای تمام اعضای قبیله"
)
```

---

## 🚨 مدیریت خطا

### Exception Handling

```python
try:
    # عملیات دیتابیسی
    result = some_db_operation()
except SQLAlchemyError as e:
    logger.error(f"❌ خطا دیتابیسی: {e}")
    # بازگشت خطا یا مقدار پیش‌فرض
except TelegramError as e:
    logger.error(f"❌ خطا تلگرام: {e}")
    # مدیریت خطای ارسال پیام
```

---

## 🔍 دیباگ و لاگ‌ها

### فعال‌سازی لاگ‌های تفصیلی

```python
import logging

logging.basicConfig(
    level=logging.DEBUG,  # DEBUG, INFO, WARNING, ERROR
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

### نمونه لاگ‌ها

```
2024-01-15 10:30:45 - bot - INFO - ✅ کاربر 123456789 ثبت شد
2024-01-15 10:31:20 - bot - INFO - ✅ کاربر 123456789 به قبیله tribe_1 اضافه شد
2024-01-15 10:32:10 - database - INFO - 💰 پول کاربر 123456789: 7500
```

---

## 📈 توسعه آینده

### بهبوری‌های پیشنهادی

1. **سیستم تعاریف:** تعاریف میان قبایل
2. **جنگ‌های تماسی:** نبردهای آنلاین میان کاربران
3. **سیستم مسیر:** سفر میان مناطق مختلف
4. **تکالیف و ماموریت‌ها:** ماموریت‌های خاص برای کسب پاداش
5. **سیستم ردپای:** ردپایی قبایل دیگر
6. **بازار سهام:** تجارت بین‌قبایلی

---

## 🤝 مشارکت

برای مشارکت در پروژه:
1. کد تمیز و منظم بنویسید
2. داکومنتیشن اضافه کنید
3. تست کنید
4. Pull Request ایجاد کنید

---

## 📞 تماس و پشتیبانی

برای سؤالات و مشکلات:
- Issues را باز کنید
- راه‌حل‌های مختلف را تست کنید
- تجربیات خود را به اشتراک بگذارید

---

**ساخت شده توسط:** SAGA Development Team
**نسخه:** 1.0.0
**آخرین بروزرسانی:** 2024
