# 🔍 یادداشت‌های بازسازی — مرحله A

> این سند فقط «مستندسازی» است. در این مرحله هیچ منطق بازی تغییر نکرده و هیچ باگ منطقی fix نشده است.

## ۱. Import Issues — `bot.py`

### تکراری‌ها (حذف شدند)
- `get_scenario` — دو بار در بلوک `from database import (...)` آمده بود (یک‌بار در خط import اصلی و یک‌بار تکراری). تکراری حذف شد.
- `add_to_inventory as db_add_to_inventory` — alias تکراری بود؛ `add_to_inventory` مستقیم هم import شده بود و alias در کد استفاده نشده بود. حذف شد.
- `remove_from_inventory as db_remove_from_inventory` — alias تکراری و بدون استفاده. حذف شد.

### import شده‌اند ولی در `database.py` وجود ندارند (باید بررسی شوند)
- موردی یافت نشد. همه نام‌های import شده در بلوک top-level `bot.py` در `database.py` تعریف شده‌اند.

### در `database.py` هستند، در `bot.py` استفاده شده‌اند، ولی import نشده‌اند (top-level)
- `delete_user` — در `bot.py:1364` به‌صورت local import (`from database import delete_user`) داخل `confirm_delete_player` آمده و در `bot.py:1365` استفاده شده. در top-level import نیست.

### import شده‌اند ولی در بدنه `bot.py` استفاده نشده‌اند (نیاز به بررسی)
این‌ها در `database.py` وجود دارند و در top-level import شده‌اند، اما خارج از بلوک import در `bot.py` استفاده نشده‌اند:
- `save_scenario` (`bot.py` import)
- `delete_announcement` (`bot.py` import)
- `upgrade_income_source` (`bot.py` import)
- `get_tribe_by_id` (`bot.py` import)
- `update_tribe_name` (`bot.py` import)

> نکته: عدم استفاده ممکن است به‌دلیل ناقص بودن جریان‌ها (مثلاً سناریو/ادمین) باشد، نه لزوماً کد مرده قطعی.

## ۲. تناقض‌های مدل دیتابیس

### ۲.۱ — Tribe: دو شناسه
مدل `Tribe` هم `id` (int, PK) دارد هم `tribe_id` (str, unique) (`models.py:37-38`).
- `get_tribe(tribe_id: str)` — با `Tribe.tribe_id` (رشته) جستجو می‌کند (`database.py:200-209`).
- `get_tribe_by_id(tribe_id: int)` — با `Tribe.id` (عدد) جستجو می‌کند (`database.py:212-221`). نام پارامتر `tribe_id` گمراه‌کننده است چون در واقع PK عددی را می‌گیرد.

**لیست تمام جاهایی که هر کدام صدا زده شده‌اند:**
- `get_tribe(...)` در:
  - `bot.py:97` — `send_tribe_notification`
  - `bot.py:199` — `select_tribe`
  - `bot.py:1083` — `confirm_transfer`
  - `database.py:200` — تعریف تابع
- `get_tribe_by_id(...)` در:
  - `database.py:212` — تعریف تابع
  - `bot.py:32` — فقط import شده، در بدنه استفاده نشده

**پیشنهاد (فقط پیشنهاد، اجرا نکن):** نام‌گذاری را شفاف کنیم، مثلاً `get_tribe_by_code`/`get_tribe_by_pk` یا تغییر نام پارامتر `get_tribe_by_id(id: int)`.

### ۲.۲ — MAX_TRIBE_MEMBERS
مقدار `MAX_TRIBE_MEMBERS = 1` در `config.py:122` تعریف شده.
- **آیا در کد استفاده شده؟** خیر. جستجو در `*.py` فقط تعریف در `config.py` را نشان می‌دهد؛ هیچ import یا استفاده‌ای در `bot.py`/`database.py` نیست.
- **سازگاری با منطق `send_tribe_notification`:** `send_tribe_notification` (`bot.py:96-102`) به همه اعضای قبیله پیام می‌فرستد (loop روی `get_tribe_members`). با `MAX_TRIBE_MEMBERS=1` عملاً همیشه 0 یا 1 عضو دارد، پس تناقض منطقی فوری ایجاد نمی‌کند، اما نام/ساختار تابع «اعضای متعدد» را فرض کرده است. اگر در آینده ظرفیت افزایش یابد، باید نرخ/محدودیت ارسال تلگرام هم بررسی شود.

### ۲.۳ — DetachedInstanceError (ریسک)
در `database.py` از الگوی `session.expunge(obj)` استفاده می‌شود و session بسته می‌شود.
- **آیا در `bot.py` جاهایی هست که بعد از `get_user()` به `user.tribe...` دسترسی می‌گیرد؟** بله. نمونه‌ها (از grep):
  - `bot.py:111` — `existing_user.tribe_id` (ستون ساده، معمولاً امن)
  - `bot.py:116` — `existing_user.tribe.name` ⚠️ (relationship lazy)
  - `bot.py:280,281,282` — `user.tribe` / `tribe.team` / `tribe.name` ⚠️
  - `bot.py:321-333` — `user.tribe` و فیلدهای آن ⚠️
  - `bot.py:350-356` — `user.tribe` ⚠️
  - `bot.py:395-399` — `user.tribe` ⚠️
  - `bot.py:538-540` — `user.tribe` ⚠️
  - `bot.py:568-573` — `user.tribe` ⚠️
  - `bot.py:631-633` — `user.tribe` ⚠️
  - `bot.py:668-670` — `user.tribe` ⚠️
  - `bot.py:703-706` — `user.tribe` ⚠️
  - `bot.py:738-739` — `user.tribe` ⚠️
  - `bot.py:820-823` — `user.tribe` ⚠️
  - `bot.py:900-902` — `user.tribe` ⚠️
  - `bot.py:981-983` — `user.tribe` ⚠️
  - `bot.py:1043-1048` — `user.tribe` ⚠️
  - `bot.py:1082-1084` — `from_user.tribe` ⚠️
  - `bot.py:1231` — `user.tribe.name if user.tribe else ...` ⚠️
  - `bot.py:1255` — `user.tribe.name if user.tribe else ...` ⚠️
- **ریسک:** `user.tribe` یک relationship lazy است. بعد از `expunge` و close شدن session، دسترسی به آن می‌تواند `DetachedInstanceError` بدهد.
- **پیشنهاد (اجرا نکن):** استفاده از `joinedload(User.tribe)` در کوئری‌های خواندن کاربر، یا برگرداندن DTO/dict، یا اکسپانج با load کردن رابطه قبل از بستن session.

## ۳. تناقض‌های ConversationHandler

`ConversationHandler` در `bot.py:1643-1725` تعریف شده و فقط یک handler به اپ اضافه شده (`registration_conv`, `bot.py:1727`).

### ۳.۱ — State های بدون handler
این state ها در `range(29)` تعریف شده‌اند (`bot.py:42-52`) ولی در `states={...}` ورودی ندارند:
- `INVENTORY_MENU`
- `SHOP_MENU`
- `SHOP_SELECTING_ITEM`
- `INCOME_MENU`
- `SCENARIO_MENU`
- `SCENARIO_SELECT_FRONT`
- `SCENARIO_SELECT_OPERATION`
- `SCENARIO_SELECT_FORCES`
- `SCENARIO_ENTERING_DESCRIPTION`
- `TRANSFER_SELECT_ITEM`
- `TRANSFER_SELECT_TRIBE`
- `ADMIN_MENU`
- `ADMIN_MANAGE_PLAYERS`
- `ADMIN_MANAGE_TRIBES`
- `ADMIN_MANAGE_SHOP`
- `ADMIN_MANAGE_INVENTORY`
- `ADMIN_MANAGE_INCOME`
- `ADMIN_MANAGE_SCENARIOS`
- `ADMIN_MANAGE_CATEGORIES`
- `ADMIN_MANAGE_ADMINS`

State هایی که handler دارند: `SELECTING_TEAM`, `SELECTING_TRIBE`, `ENTERING_INVITE_CODE`, `MAIN_MENU`, `ANNOUNCEMENT_ENTERING_TITLE`, `ANNOUNCEMENT_ENTERING_CONTENT`, `SHOP_ENTERING_QUANTITY`, `TRANSFER_SELECT_QUANTITY`, `ADMIN_BROADCAST`.

### ۳.۲ — Callback های بدون هندلر در `MAIN_MENU`
دکمه‌هایی که callback تولید می‌کنند ولی در `MAIN_MENU` handler متناظر ندارند (یا مسیرشان ناقص است):
- `admin_tribes`, `admin_shop`, `admin_inventory`, `admin_income`, `admin_categories`, `admin_admins` — دکمه‌ها در `admin_panel` (`bot.py:1188-1203`) هستند، اما در `MAIN_MENU` فقط `admin_players`, `admin_scenarios`, `admin_broadcast` هندلر دارند.
- `add_force_{item.id}` — دکمه در `scenario_select_forces` (`bot.py:924-926`) ساخته می‌شود، اما هیچ `CallbackQueryHandler` برای `^add_force_` در ConversationHandler نیست. تابع `add_force_to_scenario` وجود دارد ولی وصل نشده.
- `scenario_continue_forces` — دکمه در `bot.py:932` هست، هندلری برای آن پیدا نشد.
- `outcome_*` الگوی کلی: در `MAIN_MENU` هم `^outcome_scenario_` (برای `record_outcome`) و هم `^outcome_` (برای `set_outcome`) ثبت شده (`bot.py:1693-1694`). چون ترتیب مهم است، `^outcome_` عمومی‌تر است و ممکن است قبل از رسیدن به `set_outcome` با `outcome_scenario_` تداخل مفهومی داشته باشد؛ نیاز به بررسی ترتیب/الگو.

### ۳.۳ — توابع بدون اتصال (dead/unwired code)
توابع تعریف‌شده که در `ConversationHandler` یا `app.add_handler` وصل نشده‌اند (یا فقط تعریف شده‌اند):
- `add_force_to_scenario` (`bot.py:940`) — تعریف شده، وصل نشده.
- `enter_reject_reason` (`bot.py:1497`) — تعریف شده، وصل نشده؛ `reject_scenario` پیام می‌خواهد دلیل را بگیرد ولی state/handler متنی ندارد.
- `process_money_change` (`bot.py:1298`) — تعریف شده، وصل نشده؛ `admin_change_money` فقط prompt نشان می‌دهد و به `MAIN_MENU` برمی‌گردد.
- `enter_broadcast_message` — **وصل است** (`ADMIN_BROADCAST` -> `MessageHandler`, `bot.py:1716`)، اما در پرامپت به‌عنوان مورد بررسی ذکر شده بود؛ وضعیت: wired.

سایر موارد مشکوک:
- `scenario_select_forces` از دکمه `scenario_op_` وصل است اما پس از انتخاب نیروها جریان تکمیل/ذخیره سناریو ناقص است.
- `admin_change_tribe_{player_id}` دکمه دارد (`bot.py:1267`) ولی handler ندارد.
- `admin_all_scenarios` دکمه دارد (`bot.py:1403`) ولی handler ندارد.
- `delete_scenario_{scenario_id}` دکمه دارد (`bot.py:1440`) ولی handler ندارد.

## ۴. تناقض‌های منطق سناریو

- `save_scenario(...)` در `database.py:723` تعریف شده — **در `bot.py` صدا زده نمی‌شود** (فقط import شده).
- **جریان ساخت سناریو فعلی:**
  1. `scenario_menu` (`bot.py:694`) دکمه «سناریو جدید» را نشان می‌دهد.
  2. `new_scenario` (`bot.py:839`) دسته‌بندی‌ها را می‌گیرد و دکمه `scenario_front_{category_id}` می‌سازد.
  3. `scenario_select_operation` (`bot.py:866`) برای `scenario_front_` وصل است، نوع عملیات را می‌گیرد و دکمه `scenario_op_` می‌سازد.
  4. `scenario_select_forces` (`bot.py:892`) برای `scenario_op_` وصل است، نیروها را نشان می‌دهد و دکمه‌های `add_force_{item.id}` و `scenario_continue_forces` می‌سازد.
  5. `add_force_to_scenario` (`bot.py:940`) تعریف شده اما **وصل نیست**؛ همچنین تعداد نیرو را از کاربر می‌خواهد ولی state مناسب برای دریافت متن آن در ConversationHandler وجود ندارد.
  6. هیچ مرحله‌ای برای ورود توضیح (`SCENARIO_ENTERING_DESCRIPTION` state هست ولی handler ندارد) و هیچ فراخوانی `save_scenario(...)` وجود ندارد.
- **آیا `user_scenario_state` بعد از ذخیره پاک می‌شود؟** خیر، چون ذخیره انجام نمی‌شود. همچنین پاکسازی صریح در جریان فعلی دیده نشد.

## ۵. سایر ریسک‌ها

- **Import داخل تابع:** `confirm_delete_player` در `bot.py:1364` از local import استفاده می‌کند (`from database import delete_user`). inconsistency سبک؛ همچنین اگر top-level import نباشد، پیدا کردن وابستگی‌ها سخت‌تر می‌شود.
- **الگوی تکراری CommandHandler("start", start):** هم به‌عنوان entry point ConversationHandler (`bot.py:1644`) و هم به‌صورت handler جداگانه (`bot.py:1640`) اضافه شده. ممکن است رفتار غیرمنتظره/پاسخ دوبل ایجاد کند؛ نیاز به بررسی.
- **`show_profile` و `main_menu` به `user.tribe` اعتماد می‌کنند:** با توجه به ریسک DetachedInstanceError، بسیاری از مسیرهای اصلی ممکن است در runtime fail کنند.
- **اعتبارسنجی ورودی‌ها ناقص است:** مثلا در انتقال/خرید تعداد منفی/بزرگ یا overflow بررسی محدودی دارد؛ این‌ها باگ منطقی نیستند که الان fix شوند، اما ریسک عملیاتی هستند.
- **`send_tribe_notification` فقط `member.user_id` را می‌خواند:** این فیلد ستون ساده است و بعد از expunge معمولاً مشکل ندارد، اما الگوی کلی expunge+relationship در کل پروژه ریسک‌آفرین است.
- **توکن لو رفته در تاریخچه git/لاگ‌ها:** حذف از فایل‌های فعلی انجام شد، اما اگر این توکن قبلاً commit/push شده باشد، باید در BotFather revoke و rotate شود. (خارج از اسکوپ کد این مرحله، ولی حیاتی.)
- **`.gitignore` فقط در `saga_game_clude/` ساخته شد:** در ریشه workspace `.gitignore` پروژه‌ای دیده نشد (فقط `.venv/.gitignore` وجود داشت). اگر ریشه repo متفاوت باشد، باید بررسی شود.
- **فایل‌های `bot_part2.py`/`bot_part3.py` در کامنت‌ها ذکر شده‌اند** (`bot.py:686-688`, `1163-1166`) ولی در دایرکتوری وجود ندارند؛ احتمالاً اثر refactor قدیمی/کامنت باقی‌مانده است.

## ۶. نیاز به بررسی (Ambiguities)

- آیا `database.py` و `models.py` در این مرحله باید برای import/style تغییر کنند؟ (طبق محدودیت‌ها: «فقط برای import ها تغییر بده»؛ در این مرحله تغییری لازم نشد.)
- محل canonical پروژه: پرامپت مسیر `D:\open code projeckt\saga bot` را گفت، اما فایل‌ها در `D:\open code projeckt\saga bot\saga_game_clude` هستند. تغییرات روی فایل‌های `saga_game_clude` اعمال شد.
- رفتار مورد انتظار برای state های تعریف‌شده اما بی‌handler: در مرحله B باید تصمیم گرفته شود که وصل شوند، حذف شوند، یا طراحی جریان عوض شود.
- سیاست secret rotation: آیا توکن لو رفته باید فوراً revoke شود؟ (توصیه اکید: بله.)
## مرحله B — تغییرات انجام‌شده

### حل DetachedInstanceError
- `database.py`: `joinedload` اضافه شد و توابع زیر با eager loading بازنویسی شدند:
  - `get_user` → `joinedload(User.tribe)`
  - `get_tribe` → `joinedload(Tribe.members)`, `joinedload(Tribe.inventory)`, `joinedload(Tribe.income_sources)`
  - `get_inventory` → `joinedload(Tribe.inventory).joinedload(Inventory.item)` و بازگشت آیتم‌های انبار با expunge
  - `get_all_users` → `joinedload(User.tribe)` (برای جلوگیری از ریسک در پنل ادمین)
  - `get_scenario`, `get_pending_scenarios`, `get_all_scenarios` → `joinedload(Scenario.tribe/creator/category)`
- ریسک باقی‌مانده (هنوز expunge بدون eager load کامل):
  - `get_tribe_members` (Userها؛ فعلاً فقط `member.user_id` ستون استفاده می‌شود)
  - توابع بازگرداننده Item/Inventory/IncomeSource/Announcement/Category در صورت دسترسی به relationship های lazy
  - `get_tribe` inventory را eager می‌کند اما `Inventory.item` را نه؛ اگر جایی `tribe.inventory[i].item` خوانده شود ریسک دارد (مسیر امن فعلی: استفاده از `get_inventory`)

### شناسه قبیله
- `get_tribe_by_id(tribe_id:int)` در `database.py` به `_get_tribe_by_pk(pk:int)` تغییر نام یافت (private).
- استفاده‌های خارجی: هیچ. import آن از `bot.py` حذف شد.

### ادمین
- دکمه‌های ناقص از `admin_panel` حذف شدند: `admin_tribes`, `admin_shop`, `admin_inventory`, `admin_income`, `admin_categories`, `admin_admins`.
- دکمه `🚧 بخش‌های در حال ساخت` با `callback_data="admin_todo"` اضافه شد؛ handler آن `show_alert` می‌دهد.
- برای مرحله C: پیاده‌سازی/اتصال `admin_tribes`, `admin_shop`, `admin_inventory`, `admin_income`, `admin_categories`, `admin_admins`, `admin_change_tribe`, `admin_all_scenarios`, `delete_scenario`.

### جریان سناریو
- State های جدید اضافه شدند: `SCENARIO_ENTERING_FORCE_QTY`, `ADMIN_ENTERING_MONEY`, `ADMIN_ENTERING_REJECT_REASON` (range به 32 رسید).
- `SCENARIO_SELECT_FORCES`, `SCENARIO_ENTERING_FORCE_QTY`, `SCENARIO_ENTERING_DESCRIPTION` در ConversationHandler وصل شدند.
- `scenario_select_forces` حالا state را با `category_id/operation_type/selected_forces/message_id` نگه می‌دارد و `SCENARIO_SELECT_FORCES` برمی‌گرداند.
- `add_force_to_scenario` تعداد می‌پرسد و به `SCENARIO_ENTERING_FORCE_QTY` می‌رود؛ `enter_force_quantity` موجودی را چک، نیرو را در state ذخیره، و نمای انتخاب نیروها را دوباره نشان می‌دهد.
- `scenario_ask_description` حداقل یک نیرو را چک می‌کند و به `SCENARIO_ENTERING_DESCRIPTION` می‌رود.
- `enter_scenario_description` `save_scenario(...)` را صدا می‌زند؛ در موفقیت `user_scenario_state` پاک می‌شود، در خطا state نگه داشته می‌شود.
- `cancel` حالا `user_scenario_state` را هم پاک می‌کند.

### Dead code / اتصال‌های باقی‌مانده (برای مرحله C)
- دکمه/handler های بدون پیاده‌سازی: `admin_change_tribe_{player_id}`, `admin_all_scenarios`, `delete_scenario_{scenario_id}`.
- تابع‌های db که هنوز در bot استفاده عملیاتی ندارند یا جریان ناقص دارند: `upgrade_income_source`, `update_tribe_name`, `delete_announcement`, `add_shop_item`, `delete_shop_item`, `clear_inventory`, `generate_invite_code`, `deactivate_invite_code`, `add_admin`, `remove_admin`, `set_admin`, `create_tribe`, `delete_tribe`, `add_scenario_category`, `update_scenario_category`, `delete_scenario_category`.
- State های تعریف‌شده اما همچنان بدون handler/جریان کامل: `INVENTORY_MENU, SHOP_MENU, SHOP_SELECTING_ITEM, INCOME_MENU, SCENARIO_MENU, SCENARIO_SELECT_FRONT, SCENARIO_SELECT_OPERATION, TRANSFER_SELECT_ITEM, TRANSFER_SELECT_TRIBE, ADMIN_MENU, ADMIN_MANAGE_PLAYERS, ADMIN_MANAGE_TRIBES, ADMIN_MANAGE_SHOP, ADMIN_MANAGE_INVENTORY, ADMIN_MANAGE_INCOME, ADMIN_MANAGE_SCENARIOS, ADMIN_MANAGE_CATEGORIES, ADMIN_MANAGE_ADMINS`.
- رفتار دوبل احتمالی `CommandHandler("start", start)` (هم handler جدا و هم entry point ConversationHandler) همچنان نیاز به بررسی دارد.

## مرحله C — تغییرات انجام‌شده

### اطلاع‌رسانی سناریو
- `notify_admins_new_scenario` به `bot.py` اضافه شد (DM به همه `ADMIN_IDS` با `try/except` جداگانه برای هر ادمین).
- در `enter_scenario_description` بعد از `save_scenario` موفق صدا زده می‌شود.
- تابع اعلان سناریو را با `get_scenario(...)"` دوباره eager-load می‌کند تا از DetachedInstance روی relationshipها جلوگیری شود.

### پنل ادمین
- مدیریت سناریوها تکمیل شد: لیست pending (تا 10)، `admin_all_scenarios`، جزئیات با parse امن forces، تأیید/رد با دلیل/ثبت نتیجه/حذف با تأیید، و اطلاع‌رسانی DM به نویسنده.
- مدیریت پلیرها محدود تکمیل شد: تغییر پول (اعتبارسنجی، جلوگیری از منفی بیشتر از موجودی، پاکسازی state، برگشت به پلیر) و حذف با تأیید + تلاش برای اطلاع‌رسانی به کاربر.
- `admin_change_tribe` از UI حذف شد → به مرحله D منتقل شد.

### باگ دوبل start
- `app.add_handler(CommandHandler("start", start))` جداگانه حذف شد.
- فقط `entry_points=[CommandHandler("start", start)]` در ConversationHandler باقی مانده است.

### باقی‌مانده برای مرحله D
- مدیریت قبایل / بازارچه / دارایی‌ها / معادن / دسته‌بندی‌ها / ادمین‌ها
- `admin_change_tribe` (انتقال کاربر بین قبایل)
- تکمیل/اتصال: `upgrade_income_source`, `add_shop_item`, `delete_shop_item`, `create_tribe`, `delete_tribe`, `generate_invite_code`, `add_admin`, `remove_admin`, `set_admin`, `add_scenario_category`, `update_scenario_category`, `delete_scenario_category`, `clear_inventory`, `deactivate_invite_code`
- State های بدون جریان کامل: `INVENTORY_MENU, SHOP_MENU, SHOP_SELECTING_ITEM, INCOME_MENU, SCENARIO_MENU, SCENARIO_SELECT_FRONT, SCENARIO_SELECT_OPERATION, TRANSFER_SELECT_ITEM, TRANSFER_SELECT_TRIBE, ADMIN_MENU, ADMIN_MANAGE_PLAYERS, ADMIN_MANAGE_TRIBES, ADMIN_MANAGE_SHOP, ADMIN_MANAGE_INVENTORY, ADMIN_MANAGE_INCOME, ADMIN_MANAGE_SCENARIOS, ADMIN_MANAGE_CATEGORIES, ADMIN_MANAGE_ADMINS`
- بررسی سیاست عمومی DetachedInstance برای readهای باقی‌مانده.

## مرحله D — تغییرات انجام‌شده

### پنل ادمین (کامل شد)
- مدیریت قبایل: لیست، جزئیات، تغییر نام، تنظیم بودجه (+/-/set)، ساخت (تیم/نام/عمومی-خصوصی)، حذف با تأیید (فقط اگر عضو ندارد).
- مدیریت بازارچه: لیست، جزئیات، افزودن آیتم (جریان چندمرحله‌ای)، تغییر قیمت، حذف با تأیید (مسدود اگر آیتم در Inventory استفاده شده).
- مدیریت معادن: لیست همه منابع درآمد قبایل، جزئیات، ارتقا، حذف با تأیید.
- مدیریت ادمین‌ها: نمایش env-adminها (غیرقابل حذف) + DB-adminها، افزودن ادمین (set_admin + add_admin)، حذف فقط DB-admin با تأیید.
- مدیریت دارایی‌ها: فقط مشاهده انبار قبایل (بدون clear/ویرایش).
- مدیریت دسته‌بندی‌ها: فقط مشاهده.
- `admin_change_tribe`: به `admin_player_options` برگشت؛ انتقال پلیر با چک ظرفیت `MAX_TRIBE_MEMBERS`، بدون تغییر پول/انبار/سناریوها، اطلاع‌رسانی DM به کاربر.
- `admin_todo` از UI، handler و wiring حذف شد.

### `is_admin()` جدید
- `ADMIN_IDS` env اولویت دارد؛ سپس وضعیت `user.is_admin` در DB بررسی می‌شود.

### `assign_user_to_tribe` بازنویسی شد
- ظرفیت از `MAX_TRIBE_MEMBERS` در `config` خوانده می‌شود (نه hardcode).

### توابع جدید/به‌روزشده در `database.py`
- `update_shop_itemقیمت(item_id, newقیمت)`
- `get_all_shop_items()`
- `is_item_in_inventory(item_id)`
- `get_all_income_sources()` (با `joinedload(IncomeSource.tribe)`)
- `get_income_source_by_id(source_id)`

### State های جدید
- `ADMIN_ENTERING_TRIBE_NAME`, `ADMIN_ENTERING_TRIBE_PRIVATE`, `ADMIN_ENTERING_BUDGET`
- `ADMIN_ENTERING_ITEM_ID`, `ADMIN_ENTERING_ITEM_NAME`, `ADMIN_ENTERING_ITEM_CATEGORY`, `ADMIN_ENTERING_ITEM_PRICE`, `ADMIN_ENTERING_ITEM_DESC`
- `ADMIN_ENTERING_PRICE`
- `ADMIN_ENTERING_ADMIN_ID`
- `range()` به `range(44)` به‌روز شد.

### باقی‌مانده برای مرحله E
- `admin_clear_inventory` (اختیاری، با تأیید و محدودیت دسترسی)
- CRUD کامل دسته‌بندی‌های سناریو (اختیاری)
- تست جریان‌های end-to-end و رفع باگ‌های باقیمانده
- بازبینی policy عمومی DetachedInstance برای readهای باقی‌مانده
- پاکسازی stateهای تعریف‌شده اما بدون جریان کامل / تصمیم نهایی برای آنها


## مرحله E — تغییرات نهایی

### تکمیل‌شده
- **admin_clear_inventory:** دکمه پاک کردن انبار در نمای انبار قبیله، تأیید دو مرحله‌ای، `clear_inventory`، `logger.info` با `admin_id` و `tribe_id/نام قبیله`، و `send_tribe_notification` برای اعضای قبیله.
- **CRUD دسته‌بندی سناریو:** لیست + افزودن (category_id/name/link اختیاری با `/skip`) + جزئیات + ویرایش نام/link (نه `category_id`) + حذف دو مرحله‌ای.
- **safe_delete_scenario_category:** در `database.py` اضافه شد؛ اگر سناریو وابسته وجود داشته باشد حذف نمی‌کند و `(False, msg)` برمی‌گرداند (بدون cascade). `delete_scenario_category` قدیمی cascade حفظ شد اما UI از نسخه امن استفاده می‌کند.
- **حذف state های بدون جریان:** از tuple state و `ConversationHandler` حذف شدند و `range()` به `range(29)` کاهش یافت.
  - `INVENTORY_MENU, SHOP_MENU, SHOP_SELECTING_ITEM, INCOME_MENU, SCENARIO_MENU, SCENARIO_SELECT_FRONT, SCENARIO_SELECT_OPERATION, TRANSFER_SELECT_ITEM, TRANSFER_SELECT_TRIBE, ADMIN_MENU, ADMIN_MANAGE_PLAYERS, ADMIN_MANAGE_TRIBES, ADMIN_MANAGE_SHOP, ADMIN_MANAGE_INVENTORY, ADMIN_MANAGE_INCOME, ADMIN_MANAGE_SCENARIOS, ADMIN_MANAGE_CATEGORIES, ADMIN_MANAGE_ADMINS, ADMIN_ENTERING_ITEM_TEAM`
- **DetachedInstance pass (UI-touched reads):**
  - `get_all_users`: expunge `user.tribe` همزمان با user.
  - `get_inventory`: expunge `inv_item.item` و `inv_item` و `tribe`.
  - `get_scenario`, `get_pending_scenarios`, `get_all_scenarios`: expunge `tribe/creator/category`.
  - `get_all_income_sources`, `get_income_source_by_id`: expunge `source.tribe`.
  - اصلاح write-return: `register_user`, `create_tribe`, `save_scenario` قبل از `expunge`، `refresh` می‌شوند تا attributeهای ستون پس از commit detached نشوند.
- **smoke_test.py:** ساخته شد (`sqlite:///smoke_test.db`, پاکسازی در پایان، exit 0/1). نتیجه اجرا: **29 passed, 0 failed, EXIT=0**. اصلاح کوچک سازگاری ویندوز: تنظیم `sys.stdout/stderr` به UTF-8 و `engine.dispose()` قبل از حذف فایل DB.

### آماده برای deploy
- همه بخش‌های پنل ادمین طبق فازهای D/E سیم‌کشی شده‌اند.
- `admin_todo` باقی نمانده است.
- smoke test پاس می‌شود.
- محدودیت‌ها رعایت شد: `git commit`/`python bot.py`/`pip install` اجرا نشد.


## Fix timeout — IPv4 force + timeout افزایش

### علت
- `curl https://api.telegram.org/bot<TOKEN>/getMe` سالم بود، ولی `python-telegram-bot` (httpx) در `getMe()` با `ConnectTimeout` کرش می‌کرد.
- محیط: ویندوز + VPN سیستمی (tun0) + Python 3.12 + python-telegram-bot 21.6.
- احتمال اصلی: تلاش httpx روی IPv6 (تونل‌نشده توسط VPN) یا timeout پیش‌فرض کوتاه.

### تغییرات
- `bot.py`: بعد از importها، monkeypatch برای `socket.getaddrinfo` اضافه شد تا فقط `AF_INET` (IPv4) برگردد.
- `bot.py` در `main()`: `Application.builder()` با timeoutهای 30 ثانیه (`connect/read/write/pool`) ساخته می‌شود.
- `bot.py` در `main()`: پشتیبانی شرطی `PROXY_URL` از `config` حفظ/اضافه شد (`proxy` + `get_updates_proxy` در صورت تعریف).
- تست اجرا نشده طبق محدودیت: `python bot.py` اجرا نشد؛ `git commit` انجام نشد.


## ادمین مستقل از بازی

### تغییرات
- `start`: برای ادمین‌ها دکمه `⚙️ پنل ادمین` اضافه شد؛ کاربران بدون قبیله به جای ورود مستقیم به انتخاب تیم، گزینه `🎮 شروع بازی (انتخاب تیم)` و در صورت ادمین بودن پنل ادمین را می‌بینند.
- `start_game` (جدید): ورود به جریان انتخاب تیم از منوی MAIN_MENU.
- `admin_panel`: بدون نیاز به قبیله برای ادمین کار می‌کند؛ برای callback/non-callback پاسخ مناسب می‌دهد.
- `go_back` (`back_main`): اگر کاربر قبیله ندارد ولی ادمین است، به `start` برمی‌گردد (نه گیر در جریان بازی).
- `ConversationHandler`: `start_game` با pattern `^start_game$` در `MAIN_MENU` سیم‌کشی شد.
- ریزفیکس: `start` در صورت وجود `callback_query` آن را answer می‌کند تا loading دکمه باقی نماند.

## تست خودکار ConversationHandler

### تغییرات
- `bot.py`: `TypeHandler(Update, log_all_updates)` با `group=-1` قبل از `registration_conv` اضافه شد تا همه آپدیت‌ها (callback/message/inline) قبل از هندلرها لاگ شوند.
- `bot.py`: `error_handler` بازنویسی شد؛ خطا با `exc_info=context.error` لاگ می‌شود و در صورت وجود callback، پاسخ alert «❌ خطای داخلی» ارسال می‌شود (با try/except).
- `test_conversation.py`: تست خودکار ConversationHandler با `pytest`/`pytest-asyncio` و mock تلگرام (بدون نیاز به تلگرام واقعی) اضافه شد؛ DB تست: `sqlite:///test_conv.db`.
- `requirements.txt`: `pytest==8.3.3`, `pytest-asyncio==0.24.0` اضافه شد.

### تست‌های پوشش‌داده‌شده
- `test_select_team_returns_tribe_state`: `select_team` باید `SELECTING_TRIBE` برگرداند و `context.user_data['team']` ست شود.
- `test_select_tribe_returns_main_menu`: `select_tribe` با قبیله/کاربر mock باید `MAIN_MENU` برگرداند.
- `test_go_back_returns_correct_state`: `go_back` با `back_team` باید `SELECTING_TEAM` برگرداند.

### اجرای تست
```powershell
$env:BOT_TOKEN='test'; $env:ADMIN_IDS='1'; $env:CHANNEL_ID='@test'
& "D:\open code projeckt\saga bot\.venv\Scripts\python.exe" -m pytest test_conversation.py -v
```

## Fix دو باگ: confirm_buy + select_team

### باگ‌ها
- `confirm_buy`: `callback_data="confirm_buy_w_armor_5"` با `split("_")` باعث می\(shd)`item_id` ناقص (`armor`) و `int("armor")` خطا می\u200cداد.
- `select_team`: `callback_data="team_خون\u200cآشام"` (با ZWNJ) با کلید `TRIBES_DATA["خونآشام"]` (بدون ZWNJ) مطابقت نداشت و `KeyError` می\u200cداد.

### تغییرات
- `bot.py` / `confirm_buy`: بازنویسی شد و `raw.rsplit("_", 1)` استفاده می\u200cکند تا `item_id` شامل `_` به\u200cدرستی parse شود (`w_armor`) و تعداد از انتها خوانده شود. تمام مسیرها پاسخ callback و `try/except` دارند.
- `bot.py` / `start_game`: دکمه\u200cها مستقیماً از `TRIBES_DATA` ساخته می\u200cشوند؛ بنابراین `callback_data` دقیقاً همان کلید واقعی تیم (شامل `\u200c`) است.
- `bot.py` / `select_team`: بازنویسی شد؛ نرمال\u200cسازی NFC + حذف ZWNJ/ZWJ/space/جهت\u200cها، جستجوی مقاوم در `TRIBES_DATA`، ذخیره `actual_key` در `context.user_data['team']`، لاگ کلیدها و خطای داخلی امن.
- `bot.py` / `shop_item_selected`: بررسی شد که از `replace("shop_item_", "")` استفاده می\u200cکند (سازگار با `item_id` دارای `_`) و تغییری نیاز نداشت.
- `config.py`: کلیدهای `TRIBES_DATA` و `SHOP_ITEMS` برای تیم دوم به `خون\u200cآشام` تغییر کردند (با `\u200c`).

## Fix معادن: ارسال درآمد از ادمین + خرید با تعداد

### تغییرات
- `show_income_menu`: دکمه `💸 دریافت درآمد` حذف شد؛ منوی معادن فقط «خرید معدن جدید» و «بازگشت» دارد.
- `buy_income`: بازنویسی شد و علاوه بر لیست معادن، بودجه قبیله را نمایش میدهد. callback هر معدن بهجای `buy_income_confirm_` از `buy_income_select_{source_id}_{name}` استفاده میکند.
- `buy_income_select` (جدید): نام معدن را از callback استخراج کرده، قیمت را حساب کرده و وارد state `INCOME_ENTERING_QUANTITY` میشود.
- `enter_income_quantity` (جدید): تعداد را میگیرد، قیمت کل را با بودجه قبیله چک میکند، پیام تأیید با `confirm_buy_income_{source_id}_{quantity}` نمایش میدهد و در صورت کمبود بودجه هشدار میدهد.
- `confirm_buy_income` (جایگزین `buy_income_confirm`): خرید نهایی را بر اساس تعداد انجام میدهد، بودجه را `quantity × قیمت واحد` کسر میکند و نتیجه را لاگ میکند.
- `claim_income`: برای سازگاری نگه داشته شد ولی از UI و ConversationHandler حذف شد.
- `admin_manage_income`: بازنویسی شد و دکمه `💸 ارسال درآمد روزانه به همه` اضافه کرد.
- `admin_send_income_all` (جدید): فقط ادمینها میتوانند درآمد روزانه را بههمه قبایل ارسال کنند؛ پیام شخصی به اعضای هر قبیله ارسال میشود و شمارش موفق/ناموفق لاگ میگردد.
- state جدید `INCOME_ENTERING_QUANTITY` به tuple states اضافه شد و `range(29)` به `range(30)` بهروز شد.
- `ConversationHandler`: handler های `buy_income_select`، `confirm_buy_income`، `admin_send_income_all` و state `INCOME_ENTERING_QUANTITY` اضافه شدند؛ `claim_income` و `buy_income_confirm` از wiring حذف شدند.

### تست دستی پیشنهادی
- `💎 معادن` → `🆕 خرید معدن جدید` → `معدن سونایی` → تعداد `2` → تأیید → بررسی کسر بودجه.
- بودجه کمتر از قیمت کل → پیام هشدار بودجه.
- `⚙️ پنل ادمین` → `💰 معادن` → `💸 ارسال درآمد روزانه` → بررسی ارسال پیام به اعضا.

## Fix KeyError نیمفاصله در select_tribe + sync دیتابیس

### علت
- `TRIBES_DATA` در `config.py` کلید `خون\u200cآشام` (با ZWNJ) دارد.
- قبایل قدیمی در دیتابیس توسط `add_initial_tribes` نسخه قبلی ساخته شدهاند و مقدار `team` آنها `خونآشام` (بدون ZWNJ) است.
- در `select_tribe`، دسترسی `TRIBES_DATA[tribe.team]` منجر به `KeyError` میشد.

### تغییرات
- `database.py` / `add_initial_tribes`: بازنویسی شد و هنگام همگامسازی، قبایل موجود را بر اساس `tribe_id` پیدا کرده و مقدار `team` آنها را به کلید واقعی `TRIBES_DATA` بهروز میکند.
- `database.py` / `init_db`: بهجای اضافه کردن قبایل تنها هنگام خالی بودن جدول، `add_initial_tribes` همیشه فراخوانی میشود تا teamهای قدیمی sync شوند.
- `bot.py` / `get_team_info` (جدید): helper مقاوم برای lookup در `TRIBES_DATA` با نرمالسازی NFC و حذف ZWNJ/ZWJ و فاصله.
- `bot.py` / `select_tribe`: بازنویسی شد و از `get_team_info(tribe.team)` استفاده میکند؛ در صورت پیدا نشدن تیم، لاگ کلیدها و `tribe.team` + پاسخ امن ارسال میشود.
- `bot.py` / `enter_invite_code`، `main_menu`، `show_profile`: دسترسی مستقیم `TRIBES_DATA[tribe.team]['color']` به `get_team_info(tribe.team)` جایگزین شد.

### تست پیشنهادی
```powershell
Remove-Item -Force saga_game.db
$env:BOT_TOKEN='test'; $env:ADMIN_IDS='1'; $env:CHANNEL_ID='@test'
& "D:\open code projeckt\saga bot\.venv\Scripts\python.exe" -c "from database import init_db; init_db(); print('OK')"
```

## قفل قبیله — مرحله ۱

### تغییرات
- `models.py` / `Tribe`: فیلد جدید `is_locked = Column(Boolean, default=False)` اضافه شد؛ `is_private` برای سازگاری نگه داشته شد.
- `models.py` / `InviteCode`: فیلد قدیمی `expired_at` به `expires_at = Column(DateTime, nullable=True)` تغییر کرد.
- `database.py`: توابع `lock_tribe`، `unlock_tribe`، `generate_invite_code` (با `expires_hours`)، `validate_invite_code` (بازگشتی `dict`)، `use_invite_code`، `get_active_invite_codes`، `delete_invite_code` و `revoke_all_invite_codes` اضافه/بازنویسی شدند.
- `database.py` / `assign_user_to_tribe`: پارامتر اختیاری `invite_code` اضافه شد؛ ورود به قبیله قفلشده بدون کددعوت مسدود میشود، کد معتبر بوده و متعلق به همان قبیله باشد، ظرفیت `MAX_TRIBE_MEMBERS` چک میشود و در نهایت کددعوت مصرف میگردد.
- `database.py` / `add_initial_tribes`: هنگام sync، مقدار `is_locked` از `is_private` موجود در `TRIBES_DATA` تنظیم میشود.
- `deactivate_invite_code` برای سازگاری با کدهای قدیمی نگه داشته شد.

### تست پیشنهادی
```powershell
Remove-Item -Force saga_game.db -ErrorAction SilentlyContinue
$env:BOT_TOKEN='test'; $env:ADMIN_IDS='1'; $env:CHANNEL_ID='@test'
& "D:\open code projeckt\saga bot\.venv\Scripts\python.exe" -c "from database import init_db; init_db(); print('OK')"
& "D:\open code projeckt\saga bot\.venv\Scripts\python.exe" -c "from database import get_tribe; t=get_tribe('wolves_white'); print('is_locked:', t.is_locked if t else None)"
```

## قفل قبیله — مرحله ۲ (پنل ادمین)

### تغییرات
- `bot.py`: توابع `lock_tribe`، `unlock_tribe`، `generate_invite_code`، `get_active_invite_codes`، `delete_invite_code` و `revoke_all_invite_codes` وارد شدند.
- `admin_tribe_details`: بازنویسی شد و وضعیت `🔒 قفل` / `🔓 باز` را نشان میدهد؛ دکمه‌های قفل/باز کردن، تولید کد دعوت و لیست کدهای فعال تنها زمانی که قبیله قفل است نمایش داده میشوند.
- توابع جدید: `admin_lock_tribe`، `admin_unlock_tribe`، `admin_gen_invite`، `admin_invite_expiry`، `admin_list_invites`، `admin_delete_invite`.
- `admin_gen_invite`: سه گزینه اعتبار `24 ساعت`، `7 روز` و `بدون انقضا` ارائه میدهد.
- `admin_invite_expiry`: کد را با `expires_hours` مربوطه تولید کرده و کد، قبیله و مدت اعتبار را نمایش میدهد.
- `admin_list_invites`: کدهای فعال غیرمنقضی را همراه با تاریخ انقضا لیست میکند و دکمه حذف برای هر کد دارد.
- تمام callback_data های جزئیات قبیله از `admin_tribe_{id}` به `admin_tribe_full_{id}` یکسانسازی شدند تا با handler اختصاصی جدید هماهنگ باشند.
- `ConversationHandler`: handler های قفل و کد دعوت در `MAIN_MENU` اضافه شدند.
- `enter_invite_code` و `select_tribe` دست نخوردهاند (طبق برنامه در مرحله ۳ اصلاح میشوند).

## Fix Can't parse entities — تغییر به HTML

### علت
- `admin_tribe_details` و چندین پیام دیگر با `parse_mode='Markdown'` ارسال میشدند.
- مقادیر داینامیکی مانند نام قبیله، تیم، نام کاربر یا آیتم میتوانستند شامل کاراکترهای خاص Markdown (`_`, `*`, `[`, `]`, `` ` ``) باشند و تلگرام با خطای `Can't parse entities` پیام را رد میکرد.

### تغییرات
- تمام `parse_mode='Markdown'` در `bot.py` به `parse_mode='HTML'` تغییر کرد.
- تمام الگوهای `**متن**` به `<b>متن</b>` تبدیل شدند.
- helper جدید `safe_html(value)` اضافه شد که با `html.escape(..., quote=False)` مقادیر داینامیک را برای HTML ایمن میکند.
- `admin_tribe_details`: نام، شناسه و تیم قبیله با `safe_html` ایمن شدند.
- `admin_manage_tribes`، `admin_gen_invite`، `admin_invite_expiry`، `admin_list_invites` و `admin_manage_categories`: مقادیر داینامیک ایمن و کدها/dستهها در `<code>` نمایش داده میشوند.
- `enter_invite_code` و `select_tribe` دست نخوردهاند (مرحله ۳).

### نتیجه
- خطای `Can't parse entities` ناشی از کاراکترهای Markdown در مقادیر داینامیک برطرف شد.
- قالببندی bold پیامها حفظ شد (اکنون با تگ `<b>`).

## Fix AttributeError — query.data immutable

### علت
- `admin_lock_tribe` و `admin_unlock_tribe` سعی میکردند `query.data` را تغییر داده و سپس `admin_tribe_details` را دوباره صدا بزنند.
- `CallbackQuery.data` فقطخواندنی است و این کار منجر به `AttributeError` میشد.

### تغییرات
- helper جدید `_show_tribe_details(query, tribe_id)` اضافه شد که تنها مسئول نمایش جزئیات قبیله است.
- `admin_tribe_details` بازنویسی شد و تنها `tribe_id` را استخراج کرده و از helper استفاده میکند.
- `admin_lock_tribe` و `admin_unlock_tribe` بازنویسی شدند و بهجای تغییر `query.data`، مستقیماً `_show_tribe_details` را صدا میزنند.
- پیامهای خطا در دو تابع قفل/باز مشخصتر شدند و در صورت خطای داخلی، `show_alert=True` ارسال میشود.

## Fix: اسم قبیله از دیتابیس، پیام قفل، لیست پلیرها

### تغییرات
- `select_team`: نام قبایل را بهجای `TRIBES_DATA` از دیتابیس میخواند (`get_tribe`) و قبایل قفلشده را با نماد 🔒 مشخص میکند. کلید تیم بهطور مقاوم نرمالسازی میشود و پیام با `parse_mode='HTML'` ارسال میگردد.
- `select_tribe`: پیام قفل به «این کشور رزرو شده است» تغییر کرد، از `tribe.name` دیتابیس استفاده میکند و ورود به کشور آزاد مستقیم انجام میشود. مقادیر داینامیک با `safe_html` ایمن شدند.
- `admin_manage_players`: بهجای ۱۰ پلیر، تا ۵۰ پلیر نمایش میدهد؛ تعداد کل، یوزرنیم/آیدی، قبیله و بودجه هر پلیر را نشان میدهد و در صورت وجود بیش از ۵۰ پلیر هشدار میدهد.
- `database.py` / `get_all_users` و `get_user`: بررسی شد و همانطور که از فاز B وجود دارد، از `joinedload(User.tribe)` استفاده میکند؛ نیازی به تغییر نبود.

## قفل قبیله — مرحله ۳ (enter_invite_code)

### تغییرات
- `enter_invite_code`: بازنویسی شد و با ساختار جدید `validate_invite_code` شامل `{"valid", "reason", "invite", "tribe"}` سازگار گردید.
- کد واردشده به حروف بزرگ تبدیل میشود؛ کد نامعتبر، کد متعلق به کشور دیگه و خطای داخلی هرکدام پیام جداگانه با `parse_mode='HTML'` دارند.
- ورود موفق از طریق `assign_user_to_tribe(user_id, tribe_id, invite_code=code)` انجام میشود تا کد دعوت بهطور اتمیک مصرف شود و `selected_tribe` از `context.user_data` پاک میگردد.
- helper جدید `_show_team_tribes(query, context, team_name)`: لیست کشورهای یک تیم را از دیتابیس میخواند، قفلها را با 🔒 نشان میدهد و نیازی به تغییر `query.data` ندارد.
- `select_team`: ساده شد و تنها `_show_team_tribes` را صدا میزند تا کد تکراری حذف شود.
- `go_back`: بازنگری شد؛ هنگام برگشت `selected_tribe` پاک میشود و `back_tribe` با `_show_team_tribes` به لیست کشورها برمیگردد.

## Fix تداخل pattern confirm_buy

### زمینه
`callback_data = "confirm_buy_income_factory_5"` توسط `confirm_buy` (خرید بازارچه) هندل میشد، چون pattern عمومی `^confirm_buy_` قبل از pattern خاص `^confirm_buy_income_` قرار داشت و هر callback با پیشوند `confirm_buy_` را میگرفت.

### تغییرات
- `MAIN_MENU` / `ConversationHandler`: `CallbackQueryHandler(confirm_buy_income, pattern="^confirm_buy_income_")` به قبل از `CallbackQueryHandler(confirm_buy, pattern="^confirm_buy_")` منتقل شد (قانون: pattern خاصتر/طولانیتر قبل از عمومیتر).
- `confirm_buy`: محافظی در ابتدای تابع (قبل از `await query.answer()`) اضافه شد که اگر `query.data` با `confirm_buy_income_` شروع شود، بدون پاسخدهی `return MAIN_MENU` میکند تا callback به `confirm_buy_income` واگذار شود.

### بررسی(pattern های مشابه)
اسکن تمام الگوها نشان داد تنها تداخل واقعی همین مورد بود. موارد زیر از قبل بهدرستی مرتب شدهاند و تغییری نکردند:
- `admin_tribe_full_` قبل از `admin_tribe_`
- `outcome_scenario_` قبل از `outcome_`
- `admin_change_tribe_to_` قبل از `admin_change_tribe_`

تمام الگوهای `$` (مانند `^shop$`, `^transfer$`, `^buy_income$`, `^admin_tribes$`) تطابق دقیق (exact) هستند و نمیتوانند callback دادههای بلندتر را بگیرند، بنابراین تداخلی ایجاد نمیکنند.

### تست
- `confirm_buy_income_factory_5` → `confirm_buy_income` (نه `confirm_buy`)
- `confirm_buy_w_armor_5` → `confirm_buy` (نه `confirm_buy_income`)

## بازطراحی سناریو — مرحله ۱ (دیتابیس)

### مدل ها (`models.py`)
- `ScenarioCategory`: `group_id` از `Integer` به `String(50)` تغییر کرد (آیدی گروه تلگرام مانند `-1001234567890`)؛ ستون	`is_locked` اضافه شد؛ ستون قدیمی `link` حذف شد.
- `Scenario`: مقادیر مجاز `status` به `pending/reviewed/completed/rejected` تغییر کرد؛ ستون	`group_message_id` (برای ویرایش پیام گروه) اضافه شد؛ ستون `outcome` حذف شد.

### تنظیمات (`config.py`)
- `SCENARIO_CATEGORIES` بازنویسی شد: `attack` (حمله)، `defense` (دفاع)، `sabotage` (خرابکاری)، `construction` (ساخت\u200cساز) — هرکدام با `group_id=None` و `is_locked=False`.
- `OPERATION_TYPES` قدیمی حذف شد (نوع عملیات اکنون از دسته\u200cبندیها میآید).

### توابع (`database.py`)
- `add_scenario_categories`: بازنویسی شد و الگوی upsert را دنبال میکند؛ نام دسته\u200cبندی موجود بهروز میشود ولی `group_id` و `is_locked` دستنخورده میمانند (توسط ادمین تنظیم میشوند).
- `save_scenario`: بازنویسی شد و نیروها را رزرو میکند (کم کردن `Inventory` و حذف ردیف صفر).
- توابع جدید: `get_scenario_category_by_id`, `update_scenario_category_group`, `lock_scenario_category`, `unlock_scenario_category`, `update_scenario_status_v2`, `set_scenario_group_message`.
- `record_scenario_outcome` به عنوان wrapper سازگاری حفظ شد (چون ستون `outcome` حذف شده، نتیجه را به صورت `admin_notes` با وضعیت `completed` ذخیره میکند).
- `add_scenario_category` / `update_scenario_category`: پارامتر `link` فقط برای سازگاری امضا نگه داشته شد و نادیده گرفته میشود.

### نکته مهم (مرحله بعد)
- `bot.py` فعلاً `OPERATION_TYPES` را ایمپورت میکند و از `cat.link` / `scenario.outcome` استفاده میکند. با حذف این موارد، ایمپورت/اجرای `bot.py` تا مرحله ۲ نیاز به بهروزرسانی دارد (در این مرحله طبق محدودیت تغییر نکرد).

### تست
- دیتابیس تازه (`DATABASE_URL=sqlite:///saga_game_phase1_test.db`) → `init_db()` موفق و چهار دسته\u200cبندی با `is_locked=False` ایجاد شد.
- تست عملکردی: تنظیم گروه، قفل/باز کردن، ذخیره سناریو + رزرو ۳ نیرو (۱۰ → ۷)، بهروزرسانی وضعیت، ذخیره `group_message_id` و wrapper قدیمی — همه موفق.

## بازطراحی سناریو — مرحله ۲ (پنل ادمین)

### Fix import
- `OPERATION_TYPES` از بلوک `from config import (...)` حذف شد و تنها استفاده باقیمانده در `scenario_select_operation` با لیستی از نامهای `SCENARIO_CATEGORIES` جایگزین گردید. با این کار `ImportError` هنگام ایمپورت `bot.py` برطرف شد.

### ایمپورتهای جدید از `database.py`
`get_scenario_category_by_id`, `update_scenario_category_group`, `lock_scenario_category`, `unlock_scenario_category`, `update_scenario_status_v2`, `set_scenario_group_message`

### توابع بازنویسی/جدید
- `admin_manage_categories`: نمایش ۴ نوع سناریو همراه وضعیت قفل (🔒/🔓) و اتصال گروه (✅/❌).
- `admin_category_details` + helper `_show_category_details`: جزئیات نوع سناریو، دکمههای قفل/باز، اتصال/حذف گروه.
- `admin_lock_cat`, `admin_unlock_cat`, `admin_set_group`, `admin_enter_group_id`, `admin_remove_group`: عملیات ادمین بر روی دستهبندی.
- `scenario_menu`: بازنویسی شد و انواع سناریو را از دیتابیس میخواند؛ انواع قفلشده دکمه `scenario_locked_` میگیرند.
- `scenario_locked`: هشدار «این بخش توسط ادمین بسته شده است».

### نکته پیادهسازی
- برخلاف کد پیشنهادی، `query.data` دستکاری نشد (در PTB غیرقابل تغییر است). بهجای آن helper `_show_category_details(query, context, category_id)` جزئیات را مستقیماً رندر میکند.
- تعاریف قدیمی `admin_category_details` و هندلرهای قدیمی دستهبندی (`admin_add_category`, `admin_edit_cat_*`, `admin_delete_cat_*`) حذف/غیرفعال شدند.

### State و wiring
-.state جدید `ADMIN_ENTERING_GROUP_ID` (مقدار ۳۰) اضافه شد و `range(30)` → `range(31)`.
- ترتیب هندلرها: `admin_lock_cat`, `admin_unlock_cat`, `admin_set_group`, `admin_remove_group`, `admin_category_details` (`^admin_cat_`) قبل از `admin_manage_categories` (`^admin_categories$`).
- `scenario_locked` (`^scenario_locked_`) در MAIN_MENU وصل شد. (`scenario_type_` طبق برنامه به مرحله ۳ موکول شد.)

### تست
- `py_compile` و `import bot` موفق (IMPORT_OK, ADMIN_ENTERING_GROUP_ID=30).
- تست mocked: لیست ۴ نوع، جزئیات، قفل/باز، تنظیم/حذف گروه، منوی بازیکن با نوع قفلشده و هشدار قفل — همه موفق.

## بازطراحی سناریو — مرحله ۳ (جریان بازیکن)

### توابع جدید (`bot.py`)
- `scenario_type_selected`: نوع سناریو را از `scenario_type_` میخواند، قفل بودن دسته را بررسی میکند، وضعیت کاربر (`user_scenario_state`) را مقداردهی میکند و وارد مرحله انتخاب نیرو میشود.
- `_show_forces_selection`: موجودی قبیله را فیلتر میکند (`category == "نیرو"`)، تعداد انتخابشده/باقیمانده را نشان میدهد و دکمه `add_force_` + «ادامه» (در صورت وجود انتخاب) + «لغو» میسازد.
- `add_force`, `enter_force_qty`: انتخاب نیرو و اعتبارسنجی تعداد (عدد صحیح، > 0، محدود به موجودی باقیمانده)؛ نتیجه در `selected_forces` ذخیره میشود.
- `scenario_continue_desc`, `scenario_back_forces`: رفتن به مرحله متن و برگشت به لیست نیروها.
- `scenario_review`, `scenario_complete`, `scenario_reject`: دکمههای ادمین در پیام گروه، با بررسی `is_admin`، بهروزرسانی وضعیت و اطلاعرسانی به نویسنده سناریو.

### توابع بازنویسیشده (در همان محل، بدون تعریف duplicate)
- `enter_scenario_description`: متن را اعتبارسنجی میکند، سناریو را ذخیره میکند (رزرو نیروها)، پیام گروه را با ۳ دکمه ادمین ارسال و `group_message_id` را ثبت میکند، به کاربر تأیید میفرستد و وضعیت را پاک میکند. در صورت خطای ارسال به گروه، سناریو ذخیرهشده باقی میماند و هشدار داده میشود.
- `enter_reject_reason`: دلیل رد را ذخیره (`rejected` + `admin_notes`) و همراه متن ایمنشده (HTML) به کاربر اطلاع میدهد.

### State و wiring
- `MAIN_MENU`: هندلرهای قدیمی (`scenario_front_`, `scenario_op_`, `scenario_continue_forces`) با هندلرهای جدید جایگزین شدند.
- `SCENARIO_SELECT_FORCES` / `SCENARIO_ENTERING_FORCE_QTY` / `SCENARIO_ENTERING_DESCRIPTION` به توابع جدید وصل شدند.
- `ADMIN_ENTERING_REJECT_REASON` اکنون از `go_back` با الگوی `^back_` پشتیبانی میکند.
- ترتیب هندلرها: `scenario_continue_desc` و `scenario_back_forces` قبل از `add_force_` قرار گرفتند.

### نکته پیادهسازی
- در کد پیشنهادی `user = get_user(...)` / `tribe = user.tribe` در `scenario_type_selected` بدون استفاده باقی مانده بود؛ در پیادهسازی نهایی فقط بهعنوان بررسی «ابتدا به یک کشور بپیوندید» استفاده میشود.
- تمام پیامها با `parse_mode='HTML'` و `safe_html()` ارسال میشوند (متن سناریو و دلیل رد ایمن میشوند).

### تست
- `py_compile bot.py database.py models.py config.py` و `import bot` موفق.
- تست mocked جریان کامل با دیتابیس تازه (`DATABASE_URL=sqlite:///saga_game_phase3_test.db`): ۴۸/۴۸ بررسی موفق — قفل، انتخاب نیرو، اعتبارسنجی تعداد، متن، ارسال به گروه + ۳ دکمه، بررسی/انجام/رد توسط ادمین، عدم دسترسی غیرمجاز، و اطلاعرسانی به کاربر.


## تست کامل + گزارش باگ (بدون تغییر منطق)

- فایل `test_all_flows.py` (pytest + mock، بدون تلگرام واقعی) اضافه شد.
- اجرای `pytest test_all_flows.py -v` با Python venv پروژه: **9 passed, 1 warning**.
- تحلیل استاتیک `bot.py/database.py/models.py/config.py` انجام شد و نتیجه در `BUG_REPORT.md` ثبت شد.
- طبق محدودیت مأموریت، باگ‌ها **رفع نشدند** (فقط گزارش شدند)؛ `git commit` و `python bot.py` اجرا نشد.
