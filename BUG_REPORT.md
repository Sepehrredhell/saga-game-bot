# 🐛 گزارش باگ — تحلیل کد (SAGA Bot)

**تاریخ:** 2026-12-09  
**محدوده:** بررسی استاتیک `bot.py`, `database.py`, `models.py`, `config.py` + اجرای `test_all_flows.py` (mock)  
**یادداشت:** طبق دستور، باگ‌ها **فقط گزارش** شدند و اصلاح نشدند.

---

## باگ‌های بحرانی (Critical)

- [ ] **C1 — ارجاع به فیلد حذف‌شده `scenario.outcome` (کرش AttributeError)**
  - **محل:** `bot.py` حدود خطوط 3691–3693 (`admin_scenario_details`).
  - **شرح:** مدل `Scenario` در فاز ۱ بازطراحی سناریو ستون `outcome` را ندارد؛ اما جزئیات سناریو هنوز `if scenario.outcome:` و نمایش آن را دارد. باز کردن جزئیات سناریو در پنل ادمین می‌تواند خطا بدهد.
  - **شواهد:** `models.py` کلاس `Scenario` بدون `outcome`؛ `bot.py:3691-3692`.

- [ ] **C2 — `admin_tribe_full$` به هندلر اشتباه وصل شده**
  - **محل:** `bot.py` خط 4161: `CallbackQueryHandler(process_change_tribe, pattern="^admin_tribe_full$")`.
  - **شرح:** دکمه «ظرفیت پر/رزرو شده» با `callback_data="admin_tribe_full"` (بدون شناسه) ساخته می‌شود (`bot.py:3345`)، ولی به `process_change_tribe` می‌رود که انتظار `admin_change_tribe_to_<id>` دارد و `query.data.replace("admin_change_tribe_to_", "")` را اجرا می‌کند. نتیجه: رفتار غلط/عدم تغییر درست قبیله.
  - **اثر:** کلیک روی کشور پر هنگام «تغییر قبیله پلیر» مسیر اشتباه را اجرا می‌کند.

- [ ] **C3 — دکمه‌های بازگشت/لغو flow قدیمی دسته‌بندی handler ندارند (callback مرده)**
  - **محل:** callbackهای `admin_category_{category_id}` در دکمه‌های بازگشت/لغو (`bot.py:3247,3273,3303`) و pattern ثبت‌شده فقط `^admin_cat_` (`bot.py:4213`) برای `admin_category_details`.
  - **شرح:** `admin_category_...` با `admin_cat_...` مچ نمی‌شود (پیشوند متفاوت). همچنین توابع `admin_delete_category_confirm/execute` و `admin_edit_category_*` در فایل هستند اما به عنوان CallbackQueryHandler ثبت نشده‌اند (entry point ندارند)؛ stateهای ویرایش/افزودن هم در ConversationHandler هستند ولی ورود به آن‌ها از طریق دکمه‌ای وصل نیست.
  - **اثر:** دکمه‌های بازگشت/لغو در آن صفحات کار نمی‌کنند.

- [ ] **C4 — جریان رد سناریو در گروه به state اصلی نمی‌رسد (ریسک UX/کارکرد)**
  - **محل:** `scenario_reject` اکنون بیرون ConversationHandler اصلی به‌عنوان entry point یک `ConversationHandler` جدا (`reject_reason_conv`) وصل شده؛ اما پیام دلیل در **گروه** ارسال می‌شود و کاربر باید در همان چت پاسخ دهد.
  - **شرح:** گرفتن متن دلیل با `MessageHandler(filters.TEXT & ~filters.COMMAND, enter_reject_reason)` در چت گروه می‌تواند پیام‌های عادی گروه را هم بگیرد (اگر conv فعال شود) یا بسته به context/chat behavior رفتار مورد انتظار ندهد. همچنین conv اصلی هم state `ADMIN_ENTERING_REJECT_REASON` را دارد (برای `reject_scenario` قدیمی پنل ادمین).
  - **اثر:** احتمال تداخل/گرفتن پیام ناخواسته در گروه یا عدم دریافت دلیل در سناریوی واقعی (نیاز به تست تلگرامی واقعی).

---

## باگ‌های متوسط (Medium)

- [ ] **M1 — وضعیت سناریو قدیمی (`approved`) هنوز در UI جزئیات استفاده می‌شود**
  - **محل:** `bot.py:3700-3703`.
  - **شرح:** وضعیت‌های جدید `pending/reviewed/completed/rejected` هستند؛ شرط `scenario.status == "approved"` دیگر رخ نمی‌دهد. دکمه «ثبت نتیجه» قدیمی (`outcome_scenario_`) هم به flow قدیمی `record_outcome/set_outcome` وصل است که با مدل/منطق جدید هم‌راستا نیست.

- [ ] **M2 — handlerهای قدیمی سناریو هنوز در کد/وایرینگ باقی مانده‌اند (dead/legacy paths)**
  - **محل:** توابع `new_scenario`, `scenario_select_operation`, `scenario_select_forces`, `add_force_to_scenario`, `enter_force_quantity`, `scenario_ask_description`, `notify_admins_new_scenario` (بدون ارجاع واقعی)؛ همچنین `record_outcome`/`set_outcome` هنوز wired.
  - **اثر:** پیچیدگی و احتمال استفاده اشتباه/نگهداری سخت.

- [ ] **M3 — `admin_manage_categories` دکمه «➕ افزودن دسته» ندارد ولی flow افزودن/ویرایش/حذف دسته در کد هست**
  - **محل:** `admin_manage_categories` فقط لیست و بازگشت می‌سازد؛ اما stateهای `ADMIN_ADD_CATEGORY_*` و `ADMIN_EDIT_CATEGORY_*` و توابع مربوطه وجود دارند.
  - **اثر:** flow نیمه‌کاره/غیرقابل دسترس.

- [ ] **M4 — دوبار ثبت handler مشابه**
  - **محل:** `admin_create_tribe_private_` هم در `MAIN_MENU` (`bot.py:4168`) و هم در state `ADMIN_ENTERING_TRIBE_PRIVATE` (`4292`) ثبت شده. `scenario_continue_desc`/`scenario_back_forces`/`add_force_` در `MAIN_MENU` و stateهای سناریو تکرار شده‌اند (بخشی عمدی برای fallback).
  - **اثر:** ابهام نگهداری؛ در بعضی موارد اجرای دوباره/رفتار غیرمنتظره.

- [ ] **M5 — `admin_tribe_full_` دو بار match می‌شود**
  - **محل:** `pattern="^admin_tribe_full_"` قبل از `pattern="^admin_tribe_"` (`4162-4163`) ثبت شده؛ دومی هم همان handler را صدا می‌زند.
  - **اثر:** تکراری ولی بی‌خطر (handler یکسان است).

- [ ] **M6 — بررسی دسترسی ادمین در handlerهای ادمین گروه/پنل ناقص/نامنظم**
  - **محل:** `scenario_review/complete/reject` چک `is_admin` دارند (خوب). اما بسیاری handlerهای پنل ادمین (مثل `admin_lock_cat`, `admin_set_group`, `admin_enter_group_id` و ...) چک ادمین ندارند و فقط به ورود از منوی ادمین متکی‌اند.
  - **اثر:** اگر callback/data لو برود یا کاربر غیرادمین دکمه را ارسال کند، عملیات انجام می‌شود.

- [ ] **M7 — استفاده از `datetime.utcnow()` منسوخ**
  - **محل:** `database.py` (`validate_invite_code`, `create_invite_code`, cleanup کدهای منقضی).
  - **اثر:** در نسخه‌های جدید Python/SQLAlchemy هشدار/رفتار ناسازگار زمانی.

---

## باگ‌های جزئی (Minor)

- [ ] **m1 — importهای استفاده‌نشده در `bot.py`**
  - **نمونه:** `filters` دوبار import شده (`telegram.ext.filters` و دوباره داخل همان خط/بخش)، `get_tribe_members` import شده ولی استفاده نشده، `update_scenario_status` import شده ولی flow جدید از `update_scenario_status_v2` استفاده می‌کند (فقط legacy path).

- [ ] **m2 — `models.py` از `declarative_base()` قدیمی SQLAlchemy استفاده می‌کند**
  - **شواهد:** warning pytest: `MovedIn20Warning`.

- [ ] **m3 — `create_tribe()` مقدار پیش‌فرض بودجه را `100000` می‌گذارد ولی config `INITIAL_BUDGET=10000` است**
  - **محل:** `database.py:create_tribe` امضای پیش‌فرض `budget=100000`.

- [ ] **m4 — پوشش لاگ/answer کامل نیست**
  - برخی handlerها `query.answer()` ندارند یا در شاخه‌های خطا answer نمی‌کنند (اکثر مسیرهای اصلی ok هستند).

- [ ] **m5 — کامنت mojibake در `main()`**
  - **محل:** `bot.py` حوالی اضافه شدن handlerهای گروه (کامنت فارسی خراب نمایش داده شده).

---

## نکات بهبود

- یک source of truth برای statusهای سناریو (enum/constant) و حذف flow قدیمی outcome/approved.
- افزودن چک `is_admin` مرکزی برای همه callbackهای `admin_*`.
- حذف/علامت‌گذاری dead codeهای سناریوی قدیمی.
- یکپارچه‌سازی callback prefix دسته‌بندی (`admin_cat_` vs `admin_category_`).
- تست واقعی تلگرامی برای flow گروه (رد سناریو + دریافت دلیل) چون mock کامل رفتار ConversationHandler در گروه را پوشش نمی‌دهد.

---

## callback_data های بدون handler (بر اساس اسکن استاتیک)

- `admin_tribe_full` (بدون شناسه) — به pattern `^admin_tribe_full$` وصل شده اما handler مقصد (`process_change_tribe`) برای این callback نامناسب است.
- `admin_category_{category_id}` — دکمه بازگشت/لغو flow قدیمی؛ با `^admin_cat_` مچ نمی‌شود.
- `admin_delete_cat_execute_{category_id}` — تابع وجود دارد ولی handler ثبت نشده.
- `scenario_front_{cat.category_id}` — flow قدیمی (بدون handler ثبت‌شده).
- `scenario_op_{op_type}` — flow قدیمی.
- `scenario_continue_forces` — flow قدیمی.

## Pattern های تداخل‌دار / مشکوک

- `^admin_tribe_full$` → `process_change_tribe` (**اشتباه**)
- `^admin_tribe_full_` و سپس `^admin_tribe_` (تکراری، handler یکسان)
- `^outcome_scenario_` و `^outcome_` (legacy) کنار status جدید سناریو
- تکرار ثبت: `^admin_create_tribe_private_`، `^buy_income$`، `^scenario_continue_desc$`، `^scenario_back_forces$`، `^add_force_`، `^back_main$`، `^back_` و ...
- `admin_cat_` ثبت شده ولی دکمه‌ها `admin_category_` تولید می‌کنند

## توابع dead code (کاندید)

- `add_force_to_scenario`
- `admin_add_category` (تابع هست، entry-point callback ندارد)
- `admin_delete_category_confirm` / `admin_delete_category_execute` (تابع هست، handler ثبت نشده)
- `admin_edit_category_name` / `admin_edit_category_link` (تابع هست، entry-point callback ندارد)
- `enter_force_quantity`
- `new_scenario`
- `notify_admins_new_scenario`
- `scenario_ask_description`
- `scenario_select_operation`

## نتیجه تست mock

`pytest test_all_flows.py -v` → **9 passed, 1 warning** (warning مربوط به `declarative_base()` در SQLAlchemy 2.x).  
تست‌ها مسیرهای خوش‌بینانه اصلی را پوشش دادند؛ باگ‌های بالا عمدتاً با تحلیل استاتیک/تطابق callback-handler پیدا شدند.
