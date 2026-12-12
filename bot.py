# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 🤖 ربات تلگرام بازی SAGA - بخش اول
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, 
    MessageHandler, filters, ContextTypes, ConversationHandler, TypeHandler, ApplicationHandlerStop
)
from telegram.error import TelegramError
import logging
from datetime import datetime
import json
import socket
from html import escape as html_escape

# Force IPv4 — VPN فقط IPv4 را تونل می‌کند
_original_getaddrinfo = socket.getaddrinfo
def _ipv4_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
    return _original_getaddrinfo(host, port, socket.AF_INET, type, proto, flags)
socket.getaddrinfo = _ipv4_getaddrinfo

from config import (
    TOKEN, ADMIN_IDS, CHANNEL_ID, TRIBES_DATA, SHOP_ITEMS,
    INCOME_SOURCES, SCENARIO_CATEGORIES, MAX_TRIBE_MEMBERS
)
from database import (
    init_db, register_user, get_user, get_tribe, get_all_tribes,
    assign_user_to_tribe, is_admin, get_tribe_members, get_inventory,
    get_shop_items, get_item, update_user_money, get_income_sources,
    claim_daily_income, get_all_users, add_to_inventory, remove_from_inventory,
    save_announcement, delete_announcement, save_scenario, get_scenario,
    get_pending_scenarios, update_scenario_status, delete_scenario,
    get_scenario_categories, get_scenario_category, update_tribe_name,
    update_tribe_budget, get_tribes_by_team,
    has_permission, validate_invite_code, use_invite_code,
    lock_tribe, unlock_tribe, generate_invite_code, get_active_invite_codes,
    delete_invite_code, revoke_all_invite_codes,
    get_all_scenarios, record_scenario_outcome, delete_income_source,
    get_item_by_db_id, buy_income_source as db_buy_income_source,
    upgrade_income_source, create_tribe, delete_tribe, add_shop_item, delete_shop_item,
    update_shop_item_price, get_all_shop_items, is_item_in_inventory,
    get_all_income_sources, get_income_source_by_id,
    set_admin, add_admin, remove_admin,
    clear_inventory, add_scenario_category, update_scenario_category, safe_delete_scenario_category,
    get_scenario_category_by_id, update_scenario_category_group,
    lock_scenario_category, unlock_scenario_category,
    update_scenario_status_v2, set_scenario_group_message,
    get_user_active_listings, get_active_black_market_listings, add_black_market_listing,
    cancel_black_market_listing, buy_black_market_listing
)

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ━━━━━━━━━━━━━━━━━━━━ متغیرهای ضد اسپم ━━━━━━━━━━━━━━━━━━━━
import time

user_last_click_time = {}
user_last_text_time = {}
user_spam_warnings = {}
user_ban_until = {}

CLICK_TIMEOUT = 1.5     # محدودیت کلیک (ثانیه)
TEXT_TIMEOUT = 3.0      # محدودیت پیام (ثانیه)
BAN_DURATION = 600      # مدت زمان بن (۱۰ دقیقه = ۶۰۰ ثانیه)
MAX_WARNINGS = 3        # حداکثر اخطار قبل از بن
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def safe_html(value) -> str:
    """Escape متن داینامیک برای parse_mode=HTML"""
    return html_escape(str(value), quote=False)


def get_team_info(team):
    """lookup مقاوم برای TRIBES_DATA[team] (تحمل ZWNJ/ZWJ و فاصله)"""
    import unicodedata
    def _norm(s):
        return unicodedata.normalize('NFC', s.replace('\u200c', '').replace('\u200d', '').replace(' ', ''))
    for key, info in TRIBES_DATA.items():
        if _norm(key) == _norm(team):
            return info
    return None


# ━━━━━━━━━━━━━━━━━━ حالات مکالمه ━━━━━━━━━━━━━━━━━━
(
    SELECTING_TEAM, SELECTING_TRIBE, ENTERING_INVITE_CODE,
    MAIN_MENU, SHOP_ENTERING_QUANTITY,
    SCENARIO_SELECT_FORCES, SCENARIO_ENTERING_DESCRIPTION,
    ANNOUNCEMENT_ENTERING_TITLE, ANNOUNCEMENT_ENTERING_CONTENT,
    TRANSFER_SELECT_QUANTITY, ADMIN_BROADCAST,
    SCENARIO_ENTERING_FORCE_QTY, ADMIN_ENTERING_MONEY, ADMIN_ENTERING_REJECT_REASON,
    ADMIN_ENTERING_TRIBE_NAME, ADMIN_ENTERING_TRIBE_PRIVATE, ADMIN_ENTERING_BUDGET,
    ADMIN_ENTERING_ITEM_ID, ADMIN_ENTERING_ITEM_NAME,
    ADMIN_ENTERING_ITEM_CATEGORY, ADMIN_ENTERING_ITEM_PRICE, ADMIN_ENTERING_ITEM_DESC,
    ADMIN_ENTERING_PRICE, ADMIN_ENTERING_ADMIN_ID,
    ADMIN_ADD_CATEGORY_ID, ADMIN_ADD_CATEGORY_NAME, ADMIN_ADD_CATEGORY_LINK,
    ADMIN_EDIT_CATEGORY_NAME, ADMIN_EDIT_CATEGORY_LINK,
    INCOME_ENTERING_QUANTITY, ADMIN_ENTERING_GROUP_ID,
    BM_ENTERING_QTY, BM_ENTERING_PRICE
) = range(33)

# متغیر برای ذخیره وضعیت سناریو
user_scenario_state = {}


# ━━━━━━━━━━━━━━━━━━ توابع کمکی ━━━━━━━━━━━━━━━━━━

def get_main_keyboard():
    """منوی اصلی (شامل آموزش)"""
    keyboard = [
        [
            InlineKeyboardButton("🎒 خزانه", callback_data="inventory"),
            InlineKeyboardButton("🛒 بازارچه", callback_data="shop")
        ],
        [
            InlineKeyboardButton("💎 معادن", callback_data="income"),
            InlineKeyboardButton("📢 بیانیه", callback_data="announcement")
        ],
        [
            InlineKeyboardButton("⚔️ سناریو", callback_data="scenario"),
            InlineKeyboardButton("🔄 کاروان", callback_data="transfer")
        ],
        [
            InlineKeyboardButton("👤 پروفایل", callback_data="profile"),
            InlineKeyboardButton("📖 آموزش", callback_data="tutorial")
        ],
        [
            InlineKeyboardButton("🕶️ بازار سیاه", callback_data="black_market")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_back_keyboard(previous_menu="main"):
    """صفحه کلید برگشت"""
    keyboard = [[InlineKeyboardButton("◀️ بازگشت", callback_data=f"back_{previous_menu}")]]
    return InlineKeyboardMarkup(keyboard)


async def send_notification(context: ContextTypes.DEFAULT_TYPE, user_id: int, message: str):
    """ارسال اطلاع رسانی به کاربر"""
    try:
        await context.bot.send_message(user_id, message)
    except TelegramError as e:
        logger.error(f"❌ خطا در ارسال پیام: {e}")


async def send_tribe_notification(context: ContextTypes.DEFAULT_TYPE, tribe_id: str, message: str):
    """ارسال اطلاع رسانی به اعضای قبیله"""
    tribe = get_tribe(tribe_id)
    if tribe:
        members = get_tribe_members(tribe_id)
        for member in members:
            await send_notification(context, member.user_id, message)


# ━━━━━━━━━━━━━━━━━━ هندلرهای شروع و ثبت‌نام ━━━━━━━━━━━━━━━━━━


async def _safe_edit_text(query, text, reply_markup=None, parse_mode='HTML'):
    """ویرایش امن پیام - اگر پیام عکس‌دار/غیرقابل‌ویرایش بود، پیام جدید می‌فرستد."""
    try:
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode=parse_mode)
    except Exception as e:
        error_str = str(e)
        if "There is no text in the message to edit" in error_str or "message can't be edited" in error_str or "Message to edit not found" in error_str:
            try:
                await query.message.reply_text(text, reply_markup=reply_markup, parse_mode=parse_mode)
            except Exception as e2:
                logger.exception(f"خطا در ارسال پیام جدید: {e2}")
        elif "Message is not modified" in error_str:
            pass
        else:
            raise

async def anti_spam_middleware(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """ضد اسپم و بن موقت"""
    from telegram.ext import ApplicationHandlerStop
    
    user_id = None
    if update.effective_user:
        user_id = update.effective_user.id
    elif update.callback_query and update.callback_query.from_user:
        user_id = update.callback_query.from_user.id
        
    if not user_id:
        return

    # ادمین‌ها معاف هستند
    if is_admin(user_id):
        return

    current_time = time.time()

    # ۱. چک کردن بن
    if user_id in user_ban_until and current_time < user_ban_until[user_id]:
        remaining = int((user_ban_until[user_id] - current_time) / 60)
        msg = f"🚫 شما به دلیل اسپم تا {remaining} دقیقه دیگر مسدود هستید."
        if update.callback_query:
            try: await update.callback_query.answer(msg, show_alert=True)
            except: pass
        elif update.message:
            await update.message.reply_text(msg)
        raise ApplicationHandlerStop

    # ۲. تشخیص اسپم
    is_spam = False
    if update.callback_query:
        last_time = user_last_click_time.get(user_id, 0)
        if current_time - last_time < CLICK_TIMEOUT:
            is_spam = True
        user_last_click_time[user_id] = current_time
        
    elif update.message and update.message.text:
        # 👇 این دو خط جدید: اگر پیام توی گروه بود، محدودیت پیام رو اعمال نکن
        if update.message.chat.type != 'private':
            return

        state = context.user_data.get('_current_state')
        if state and str(state).startswith(('BM_', 'SHOP_', 'SCENARIO_', 'ADMIN_')):
            return
        last_time = user_last_text_time.get(user_id, 0)
        if current_time - last_time < TEXT_TIMEOUT:
            is_spam = True
        user_last_text_time[user_id] = current_time

    # ۳. اعمال محدودیت و بن
    if is_spam:
        warnings = user_spam_warnings.get(user_id, 0) + 1
        user_spam_warnings[user_id] = warnings

        if warnings >= MAX_WARNINGS:
            user_ban_until[user_id] = current_time + BAN_DURATION
            user_spam_warnings[user_id] = 0
            msg = "🚫 شما به دلیل اسپم بیش از حد، برای ۱۰ دقیقه مسدود شدید."
            if update.callback_query:
                await update.callback_query.answer(msg, show_alert=True)
            elif update.message:
                await update.message.reply_text(msg)
        else:
            msg = f"⚠️ لطفاً آرام‌تر! (اخطار {warnings} از {MAX_WARNINGS})"
            if update.callback_query:
                await update.callback_query.answer(msg, show_alert=True)
            elif update.message:
                await update.message.reply_text(msg)
                
        raise ApplicationHandlerStop


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """هندلر دستور شروع — خوشامدگویی جدید"""
    user = update.effective_user
    existing_user = get_user(user.id)
    is_admin_user = is_admin(user.id)

    first_name = user.first_name or "جنگجو"

    # ─── حالت ۱: کاربر با قبیله ───
    if existing_user and existing_user.tribe_id:
        tribe = existing_user.tribe
        team_info = get_team_info(tribe.team)
        team_emoji = team_info.get('color', '') if team_info else ''

        from config import TEAM_COLORS
        team_color = TEAM_COLORS.get(tribe.team, {})
        color_emoji = team_color.get("color_emoji", "⚪")
        color_name = team_color.get("color_name", "نامشخص")

        text = (
            f"🌑 <b>خوش برگشتی، {safe_html(first_name)}</b>\n\n"
            f"🏰 قبیله: {safe_html(tribe.name)} {team_emoji}\n"
            f"{color_emoji} رنگ تیم: {color_name}\n"
            f"💰 موجودی: {existing_user.money:,.0f} سکه\n\n"
            f"سرزمینت منتظر توست..."
        )

        keyboard = list(get_main_keyboard().inline_keyboard)
        if is_admin_user:
            keyboard.append([InlineKeyboardButton("⚫ پنل ادمین", callback_data="admin_panel")])

        await context.bot.send_message(
            user.id,
            text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='HTML'
        )
        return MAIN_MENU

    # ─── حالت ۲ و ۳: کاربر بدون قبیله (جدید یا ثبت‌نام‌شده) ───
    if not existing_user:
        register_user(user.id, user.first_name)

    text = (
        f"🌑 <b>به دنیای Zero Game خوش آمدی، {safe_html(first_name)}</b>\n\n"
        f"در سرزمینی که جنگ همه چیز را بلعیده،\n"
        f"سه تیم برای بقا می‌جنگند:\n\n"
        f"🐺 <b>گرگینه‌ها</b> — وحشی، سریع، بی‌رحم\n"
        f"🧛 <b>خون‌آشام‌ها</b> — قدیمی، مرموز، تشنه\n"
        f"👤 <b>انسان‌ها</b> — ضعیف ولی متحد\n\n"
        f"⚔️ <b>انتخاب با توست...</b>\n"
        f"اما یادت باشه: هر انتخابی، بهایی دارد."
    )

    keyboard = [
        [InlineKeyboardButton("🟣 شروع بازی (انتخاب تیم)", callback_data="start_game")],
        [InlineKeyboardButton("📖 آموزش بازی", callback_data="tutorial")],
    ]

    if is_admin_user:
        keyboard.append([InlineKeyboardButton("⚫ پنل ادمین", callback_data="admin_panel")])

    # ارسال عکس خوشامدگویی از فایل فیزیکی (با fallback به متن)
    import os
    from config import WELCOME_BANNER_PATH
    if os.path.exists(WELCOME_BANNER_PATH):
        try:
            with open(WELCOME_BANNER_PATH, 'rb') as photo:
                await context.bot.send_photo(
                    chat_id=user.id,
                    photo=photo,
                    caption=text,
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode='HTML'
                )
        except Exception as e:
            logger.error(f"خطا در ارسال عکس خوشامدگویی: {e}")
            await context.bot.send_message(
                chat_id=user.id,
                text=text,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='HTML'
            )
    else:
        await context.bot.send_message(
            chat_id=user.id,
            text=text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='HTML'
        )

    return MAIN_MENU


async def start_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """شروع جریان انتخاب تیم"""
    query = update.callback_query
    await query.answer()
    
    keyboard = []
    for team_name, team_info in TRIBES_DATA.items():
        keyboard.append([InlineKeyboardButton(
            f"{team_info['color']} {team_name}",
            callback_data=f"team_{team_name}"
        )])
    
    await _safe_edit_text(query, 
        "🎮 لطفاً یک تیم انتخاب کنید:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return SELECTING_TEAM


async def _show_team_tribes(query, context, team_name: str):
    """نمایش لیست کشورهای یک تیم (با رنگ)"""
    try:
        import unicodedata
        def _norm(s):
            return unicodedata.normalize('NFC', s.replace('\u200c', '').replace('\u200d', '').replace(' ', ''))

        team_info = None
        actual_key = None
        for key in TRIBES_DATA:
            if _norm(key) == _norm(team_name):
                team_info = TRIBES_DATA[key]
                actual_key = key
                break

        if not team_info:
            await query.answer("❌ تیم یافت نشد!", show_alert=True)
            return SELECTING_TEAM

        context.user_data['team'] = actual_key

        from config import TEAM_COLORS
        team_color = TEAM_COLORS.get(actual_key, {})
        color_emoji = team_color.get("color_emoji", "⚪")
        color_name = team_color.get("color_name", "")

        keyboard = []
        for tribe_data in team_info['tribes']:
            tribe_obj = get_tribe(tribe_data['tribe_id'])
            display_name = tribe_obj.name if tribe_obj else tribe_data['name']
            lock_icon = " 🔒" if (tribe_obj and tribe_obj.is_locked) else ""
            keyboard.append([InlineKeyboardButton(
                f"{color_emoji} {display_name}{lock_icon}",
                callback_data=f"tribe_{tribe_data['tribe_id']}"
            )])
        keyboard.append([InlineKeyboardButton("◀️ بازگشت", callback_data="back_team")])

        await _safe_edit_text(query, 
            f"{team_info['color']} <b>تیم {safe_html(actual_key)}</b> {color_emoji}\n"
            f"رنگ تیم: {color_name}\n\n"
            f"لطفاً یک کشور انتخاب کنید:",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='HTML'
        )
        return SELECTING_TRIBE
    except Exception as e:
        logger.exception(f"❌ _show_team_tribes error: {e}")
        return SELECTING_TEAM


async def select_team(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """انتخاب تیم"""
    query = update.callback_query
    await query.answer()
    logger.info(f"📥 select_team: {query.data} | user={query.from_user.id}")
    
    team = query.data.replace("team_", "")
    return await _show_team_tribes(query, context, team)


async def select_tribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """انتخاب قبیله"""
    query = update.callback_query
    await query.answer()
    logger.info(f"📥 select_tribe: {query.data} | user={query.from_user.id}")
    
    try:
        tribe_id = query.data.replace("tribe_", "")
        tribe = get_tribe(tribe_id)
        
        if not tribe:
            await query.answer("❌ کشور یافت نشد!", show_alert=True)
            return SELECTING_TRIBE
        
        team_info = get_team_info(tribe.team)
        if not team_info:
            await query.answer("❌ تیم یافت نشد!", show_alert=True)
            return SELECTING_TRIBE
        
        members = get_tribe_members(tribe_id)
        if len(members) >= 1:
            await query.answer("❌ این کشور قبلاً انتخاب شده است!", show_alert=True)
            return SELECTING_TRIBE
        
        if tribe.is_locked:
            context.user_data['selected_tribe'] = tribe_id
            await _safe_edit_text(query, 
                f"🔒 <b>این کشور رزرو شده است</b>\n\n"
                f"🏰 {safe_html(tribe.name)} {team_info['color']}\n\n"
                f"برای ورود، کد دعوت را وارد کنید:\n"
                f"(کد را از ادمین دریافت کنید)",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("◀️ بازگشت", callback_data="back_tribe")
                ]]),
                parse_mode='HTML'
            )
            return ENTERING_INVITE_CODE
        
        # کشور آزاد → مستقیم عضو
        success = assign_user_to_tribe(query.from_user.id, tribe_id)
        
        if success:
            await _safe_edit_text(query, 
                f"✅ شما به کشور {safe_html(tribe.name)} {team_info['color']} وارد شدید!\n\n"
                f"💰 بودجه شروعی: 5000 سکه\n\nمنوی اصلی:",
                reply_markup=get_main_keyboard(),
                parse_mode='HTML'
            )
            logger.info(f"✅ کاربر {query.from_user.id} به {tribe_id} اضافه شد")
            return MAIN_MENU
        else:
            await query.answer("❌ خطا در ورود!", show_alert=True)
            return SELECTING_TRIBE
    except Exception as e:
        logger.exception(f"❌ select_tribe error: {e}")
        await query.answer("❌ خطای داخلی", show_alert=True)
        return SELECTING_TRIBE


async def enter_invite_code(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """ورود کد دعوت"""
    if not update.message:
        return ENTERING_INVITE_CODE
    
    code = update.message.text.strip().upper()
    tribe_id = context.user_data.get('selected_tribe')
    
    logger.info(f"📥 enter_invite_code: {code} | tribe={tribe_id} | user={update.effective_user.id}")
    
    if not tribe_id:
        await update.message.reply_text(
            "❌ خطا! دوباره تلاش کنید.",
            reply_markup=get_main_keyboard()
        )
        return MAIN_MENU
    
    try:
        result = validate_invite_code(code)
        
        if not result["valid"]:
            await update.message.reply_text(
                f"❌ کد نامعتبر!\n\nدلیل: {safe_html(result['reason'])}\n\nدوباره وارد کنید:",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("◀️ بازگشت", callback_data="back_tribe")
                ]]),
                parse_mode='HTML'
            )
            return ENTERING_INVITE_CODE
        
        tribe = result["tribe"]
        if tribe.tribe_id != tribe_id:
            await update.message.reply_text(
                f"❌ این کد برای کشور «{safe_html(tribe.name)}» است، نه کشور انتخابی شما!\n\nدوباره وارد کنید:",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("◀️ بازگشت", callback_data="back_tribe")
                ]]),
                parse_mode='HTML'
            )
            return ENTERING_INVITE_CODE
        
        success = assign_user_to_tribe(update.effective_user.id, tribe_id, invite_code=code)
        
        if success:
            team_info = get_team_info(tribe.team)
            team_color = team_info['color'] if team_info else ''
            
            await update.message.reply_text(
                f"✅ <b>خوش آمدید!</b>\n\n"
                f"🏰 شما به کشور {safe_html(tribe.name)} {team_color} وارد شدید!\n"
                f"💰 بودجه شروعی: 5000 سکه\n\nمنوی اصلی:",
                reply_markup=get_main_keyboard(),
                parse_mode='HTML'
            )
            logger.info(f"✅ کاربر {update.effective_user.id} با کد {code} به {tribe.name} وارد شد")
            context.user_data.pop('selected_tribe', None)
            return MAIN_MENU
        else:
            await update.message.reply_text(
                "❌ خطا در ورود! ممکن است کشور پر شده باشد یا کد قبلاً استفاده شده باشد.",
                reply_markup=get_main_keyboard()
            )
            return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ enter_invite_code error: {e}")
        await update.message.reply_text("❌ خطای داخلی", reply_markup=get_main_keyboard())
        return MAIN_MENU


# ━━━━━━━━━━━━━━━━━━ منوی اصلی ━━━━━━━━━━━━━━━━━━

async def tutorial(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """نمایش لیست موضوعات آموزش"""
    query = update.callback_query
    if query:
        await query.answer()

    try:
        from config import TUTORIAL_TOPICS

        text = (
            "📖 <b>آموزش بازی SAGA</b>\n\n"
            "لطفاً یک موضوع را انتخاب کنید:\n\n"
            "<blockquote>"
            "📚 هر بخش رو با جزئیات کامل توضیح دادیم.\n"
            "روی هر دکمه بزن تا آموزش کاملش رو ببینی."
            "</blockquote>"
        )

        keyboard = []
        for topic_key, topic_data in TUTORIAL_TOPICS.items():
            keyboard.append([InlineKeyboardButton(
                f"{topic_data['emoji']} {topic_data['title']}",
                callback_data=f"tut_{topic_key}"
            )])

        keyboard.append([InlineKeyboardButton("◀️ بازگشت", callback_data="back_main")])

        if query:
            await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        else:
            await update.effective_chat.send_message(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')

        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ tutorial error: {e}")
        return MAIN_MENU


async def tutorial_topic(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """نمایش آموزش یک موضوع خاص"""
    query = update.callback_query
    await query.answer()

    try:
        from config import TUTORIAL_TOPICS

        topic_key = query.data.replace("tut_", "")
        topic = TUTORIAL_TOPICS.get(topic_key)

        if not topic:
            await query.answer("❌ موضوع یافت نشد", show_alert=True)
            return MAIN_MENU

        text = topic['content']

        keyboard = [[InlineKeyboardButton("◀️ بازگشت به آموزش", callback_data="tutorial")]]

        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ tutorial_topic error: {e}")
        return MAIN_MENU

async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """منوی اصلی"""
    query = update.callback_query
    if query:
        await query.answer()
    logger.info(f"📥 main_menu: {query.data} | user={query.from_user.id}")
    
    user = get_user(update.effective_user.id)
    if not user or not user.tribe_id:
        return await start(update, context)
    
    tribe = user.tribe
    team_info = get_team_info(tribe.team)
    team_color = team_info['color'] if team_info else ''
    
    text = (
        f"🎮 <b>منوی اصلی</b>\n\n"
        f"👤 نام: {update.effective_user.first_name}\n"
        f"🏰 قبیله: {tribe.name} {team_color}\n"
        f"💰 موجودی: {user.money:,.0f} سکه\n"
        f"👥 تیم: {tribe.team}\n\n"
        f"برای دسترسی به بخش‌های مختلف دکمه‌های زیر را بزنید:"
    )
    
    if query:
        await _safe_edit_text(query, text, reply_markup=get_main_keyboard(), parse_mode='HTML')
    else:
        await update.effective_chat.send_message(text, reply_markup=get_main_keyboard(), parse_mode='HTML')
    
    # بررسی اینکه آیا کاربر ادمین است
    if is_admin(update.effective_user.id):
        keyboard = list(get_main_keyboard().inline_keyboard)
        keyboard.append([InlineKeyboardButton("⚙️ پنل ادمین", callback_data="admin_panel")])
        new_markup = InlineKeyboardMarkup(keyboard)
        
        if query:
            await query.edit_message_reply_markup(reply_markup=new_markup)
        else:
            await update.effective_chat.edit_message_reply_markup(reply_markup=new_markup)
    
    return MAIN_MENU


async def show_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """نمایش پروفایل کاربر"""
    query = update.callback_query
    await query.answer()
    
    user = get_user(query.from_user.id)
    if not user:
        await query.answer("❌ کاربر یافت نشد!")
        return MAIN_MENU
    
    tribe = user.tribe
    team_info = get_team_info(tribe.team)
    team_color = team_info['color'] if team_info else ''
    
    text = (
        f"📋 <b>پروفایل</b>\n\n"
        f"👤 نام: {query.from_user.first_name}\n"
        f"🆔 آیدی: {user.user_id}\n"
        f"🏰 قبیله: {tribe.name} {team_color}\n"
        f"👥 تیم: {tribe.team}\n"
        f"💰 موجودی: {user.money:,.0f} سکه\n"
        f"📅 تاریخ پیوستن: {user.created_at.strftime('%Y-%m-%d')}\n"
    )
    
    await _safe_edit_text(query, text, reply_markup=get_back_keyboard("main"), parse_mode='HTML')
    return MAIN_MENU


# ━━━━━━━━━━━━━━━━━━ بخش خزانه ━━━━━━━━━━━━━━━━━━

async def show_inventory(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """نمایش انبار/خزانه (گروه‌بندی نیروها بر اساس subcategory)"""
    query = update.callback_query
    await query.answer()
    try:
        user = get_user(update.effective_user.id)
        if not user or not user.tribe_id:
            await _safe_edit_text(query, "❌ شما به قبیله‌ای تعلق ندارید", parse_mode='HTML')
            return MAIN_MENU

        inventory = get_inventory(user.tribe.tribe_id)
        if not inventory:
            text = "📦 <b>خزانه شما خالی است!</b>"
            keyboard = [[InlineKeyboardButton("◀️ بازگشت", callback_data="back_main")]]
            await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
            return MAIN_MENU

        # گروه‌بندی
        forces = {}
        others = {}
        for inv in inventory:
            item = inv.item
            if not item:
                continue
            if item.category == "نیرو":
                sub = item.subcategory or "سایر"
                forces.setdefault(sub, []).append(inv)
            else:
                others.setdefault(item.category, []).append(inv)

        text = f"📦 <b>خزانه قبیله {safe_html(user.tribe.name)}</b>\n\n"

        order = ["زمینی", "هوایی", "دریایی", "جاسوسی", "حفاظتی", "سایر"]
        for sub in order:
            items = forces.get(sub, [])
            if not items:
                continue
            text += f"<b>🔹 نیروهای {sub}:</b>\n"
            for inv in items:
                pwr = getattr(inv.item, 'power', 0) or 0
                text += f"  • {safe_html(inv.item.name)} (قدرت {pwr}) × {inv.quantity}\n"
            text += "\n"

        for cat, items in others.items():
            text += f"<b>🔸 {safe_html(cat)}:</b>\n"
            for inv in items:
                text += f"  • {safe_html(inv.item.name)} × {inv.quantity}\n"
            text += "\n"

        keyboard = [[InlineKeyboardButton("◀️ بازگشت", callback_data="back_main")]]
        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ show_inventory error: {e}")
        return MAIN_MENU

async def show_shop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """نمایش منوی فیلتر بازارچه"""
    query = update.callback_query
    if query:
        await query.answer()

    try:
        user = get_user(update.effective_user.id)
        if not user or not user.tribe_id:
            if query:
                await _safe_edit_text(query, "❌ شما به قبیله‌ای تعلق ندارید", parse_mode='HTML')
            return MAIN_MENU

        tribe = user.tribe
        items = get_shop_items(tribe.team)  # فقط آیتم‌های تیم خودش

        def count_cat(cat, sub=None):
            return len([i for i in items if i.category == cat and (sub is None or i.subcategory == sub)])

        counts = {
            "زمینی": count_cat("نیرو", "زمینی"),
            "هوایی": count_cat("نیرو", "هوایی"),
            "دریایی": count_cat("نیرو", "دریایی"),
            "جاسوسی": count_cat("نیرو", "جاسوسی"),
            "حفاظتی": count_cat("نیرو", "حفاظتی"),
            "سلاح": count_cat("سلاح"),
            "زره": count_cat("زره"),
            "مصرفی": count_cat("مصرفی"),
        }

        text = (
            f"🛒 <b>بازارچه {safe_html(tribe.team)}</b>\n\n"
            f"💰 موجودی: {user.money:,.0f} سکه\n\n"
            f"لطفاً یک دسته را انتخاب کنید:"
        )

        keyboard = [
            [InlineKeyboardButton(f"🏞️ زمینی ({counts['زمینی']})", callback_data="shop_cat_زمینی")],
            [InlineKeyboardButton(f"🦅 هوایی ({counts['هوایی']})", callback_data="shop_cat_هوایی")],
            [InlineKeyboardButton(f"🌊 دریایی ({counts['دریایی']})", callback_data="shop_cat_دریایی")],
            [InlineKeyboardButton(f"🕵️ جاسوسی ({counts['جاسوسی']})", callback_data="shop_cat_جاسوسی")],
            [InlineKeyboardButton(f"🛡️ حفاظتی ({counts['حفاظتی']})", callback_data="shop_cat_حفاظتی")],
            [InlineKeyboardButton(f"🗡️ سلاح ({counts['سلاح']})", callback_data="shop_cat_سلاح")],
            [InlineKeyboardButton(f"🛡️ زره ({counts['زره']})", callback_data="shop_cat_زره")],
            [InlineKeyboardButton(f"💊 مصرفی ({counts['مصرفی']})", callback_data="shop_cat_مصرفی")],
            [InlineKeyboardButton("◀️ بازگشت", callback_data="back_main")]
        ]

        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ show_shop error: {e}")
        return MAIN_MENU

async def show_shop_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """نمایش آیتم‌های یک دسته خاص (با Pagination برای > 5 و Blockquote)"""
    query = update.callback_query
    if query:
        await query.answer()

    try:
        # استخراج دسته (با پشتیبانی از صفحه)
        data = query.data
        if data.startswith("shop_cat_page_"):
            # فرمت: shop_cat_page_{category}_{page}
            parts = data.replace("shop_cat_page_", "").rsplit("_", 1)
            category_name = parts[0]
            page = int(parts[1])
        else:
            category_name = data.replace("shop_cat_", "")
            page = context.user_data.get(f'shop_page_{category_name}', 0)

        user = get_user(query.from_user.id)
        if not user or not user.tribe_id:
            await query.answer("❌ شما به قبیله‌ای تعلق ندارید!", show_alert=True)
            return MAIN_MENU
        items = get_shop_items(user.tribe.team)

        # فیلتر
        if category_name in ("مصرفی", "سلاح", "زره"):
            cat_items = [i for i in items if i.category == category_name]
        else:
            cat_items = [i for i in items if i.category == "نیرو" and i.subcategory == category_name]

        # تعیین تعداد در صفحه
        ITEMS_PER_PAGE = 5
        total_items = len(cat_items)
        use_pagination = total_items > ITEMS_PER_PAGE

        if use_pagination:
            total_pages = (total_items + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
            if page < 0:
                page = 0
            if page >= total_pages:
                page = total_pages - 1

            start_idx = page * ITEMS_PER_PAGE
            end_idx = start_idx + ITEMS_PER_PAGE
            page_items = cat_items[start_idx:end_idx]
            start_num = start_idx + 1
        else:
            total_pages = 1
            page = 0
            page_items = cat_items
            start_num = 1

        # ساخت متن
        text = f"🛒 <b>بازارچه: {safe_html(category_name)}</b>\n"
        text += f"💰 موجودی: {user.money:,.0f} سکه\n"
        if use_pagination:
            text += f"📄 صفحه {page + 1} از {total_pages}\n"
        text += "━━━━━━━━━━━━━━━━━━━\n\n"

        keyboard = []

        for idx, item in enumerate(page_items, start=start_num):
            text += "<blockquote>"
            text += f"<b>{idx}. {safe_html(item.name)}</b>\n"

            if item.category == "نیرو":
                text += f"⚡ قدرت: {getattr(item, 'power', 0) or 0}"
                sub = getattr(item, 'subcategory', None)
                if sub:
                    text += f" | 📍 {safe_html(sub)}"
                text += "\n"

            text += f"💵 قیمت: {item.price:,.0f} سکه\n"
            if item.description:
                text += f"📝 {safe_html(item.description)}\n"
            text += "</blockquote>\n"

            keyboard.append([InlineKeyboardButton(
                f"🛒 {idx}. {item.name} — {item.price:,.0f}",
                callback_data=f"shop_item_{item.item_id}"
            )])

        if not cat_items:
            text += "❌ آیتمی در این دسته یافت نشد.\n"

        # دکمه‌های Pagination (فقط اگه لازم بود)
        if use_pagination:
            nav_buttons = []
            if page > 0:
                nav_buttons.append(InlineKeyboardButton(
                    "⬅️ قبلی",
                    callback_data=f"shop_cat_page_{category_name}_{page - 1}"
                ))

            nav_buttons.append(InlineKeyboardButton(
                f"📄 {page + 1}/{total_pages}",
                callback_data="shop_noop"
            ))

            if page < total_pages - 1:
                nav_buttons.append(InlineKeyboardButton(
                    "بعدی ➡️",
                    callback_data=f"shop_cat_page_{category_name}_{page + 1}"
                ))

            keyboard.append(nav_buttons)

        keyboard.append([InlineKeyboardButton("◀️ بازگشت به دسته‌ها", callback_data="shop")])

        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ show_shop_category error: {e}")
        return MAIN_MENU


async def shop_noop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """دکمه غیرفعال (شماره صفحه)"""
    query = update.callback_query
    await query.answer()
    return MAIN_MENU

async def shop_item_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """انتخاب آیتم برای خرید"""
    query = update.callback_query
    await query.answer()

    try:
        item_id = query.data.replace("shop_item_", "")
        item = get_item(item_id)

        if not item:
            await query.answer("❌ آیتم یافت نشد!", show_alert=True)
            return MAIN_MENU

        context.user_data['selected_item'] = item_id
        context.user_data['selected_item_name'] = item.name
        context.user_data['selected_item_price'] = item.price

        text = f"🛒 <b>خرید {safe_html(item.name)}</b>\n\n"
        text += "<blockquote>"
        if item.category == "نیرو":
            text += f"⚡ قدرت: {getattr(item, 'power', 0) or 0}\n"
            text += f"📍 دسته: {safe_html(getattr(item, 'subcategory', None) or 'نامشخص')}\n"
        text += f"💵 قیمت واحد: {item.price:,.0f} سکه\n"
        if item.description:
            text += f"📝 {safe_html(item.description)}\n"
        text += "</blockquote>\n\n"
        text += "چند عدد می‌خواهید؟ (عدد را وارد کنید)"

        back_cat = getattr(item, 'subcategory', None) or item.category
        await _safe_edit_text(
            query, text,
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("◀️ بازگشت", callback_data=f"shop_cat_{back_cat}")
            ]]),
            parse_mode='HTML'
        )
        return SHOP_ENTERING_QUANTITY
    except Exception as e:
        logger.exception(f"❌ shop_item_selected error: {e}")
        return MAIN_MENU

async def enter_shop_quantity(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """ورود تعداد خرید"""
    if update.message:
        try:
            quantity = int(update.message.text)
            if quantity <= 0:
                await update.message.reply_text("❌ تعداد باید بیشتر از 0 باشد!")
                return SHOP_ENTERING_QUANTITY
            
            item_id = context.user_data.get('selected_item')
            item_name = context.user_data.get('selected_item_name')
            item_price = context.user_data.get('selected_item_price')
            
            user = get_user(update.effective_user.id)
            total_price = item_price * quantity
            
            if user.money < total_price:
                await update.message.reply_text(
                    f"❌ موجودی ناکافی!\n\n"
                    f"💰 موجودی: {user.money:,.0f} سکه\n"
                    f"💵 قیمت کل: {total_price:,.0f} سکه"
                )
                return MAIN_MENU
            
            # نمایش تأیید خرید
            text = (
                f"✅ <b>تأیید خرید</b>\n\n"
                f"📦 آیتم: {item_name}\n"
                f"🔢 تعداد: {quantity}\n"
                f"💵 قیمت کل: {total_price:,.0f} سکه\n\n"
                f"آیا اطمینان دارید؟"
            )
            
            keyboard = [
                [
                    InlineKeyboardButton("✅ تأیید", callback_data=f"confirm_buy_{item_id}_{quantity}"),
                    InlineKeyboardButton("❌ لغو", callback_data="back_main")
                ]
            ]
            
            await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
            return MAIN_MENU
            
        except ValueError:
            await update.message.reply_text("❌ لطفاً یک عدد صحیح وارد کنید!")
            return SHOP_ENTERING_QUANTITY


async def confirm_buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تأیید خرید"""
    query = update.callback_query
    
    # محافظ: اگر مربوط به معادن است، رد کن (confirm_buy_income آنرا هندل میکند)
    if query.data.startswith("confirm_buy_income_"):
        return MAIN_MENU
    
    await query.answer()
    logger.info(f"📥 confirm_buy: {query.data} | user={query.from_user.id}")
    
    try:
        # فرمت: confirm_buy_{item_id}_{quantity}
        # item_id می\u200cتواند شامل _ باشد، پس از انتها parse می\u200cکنیم
        raw = query.data.replace("confirm_buy_", "")
        # آخرین بخش بعد از _ تعداد است
        parts = raw.rsplit("_", 1)
        if len(parts) != 2:
            await query.answer("❌ داده نامعتبر", show_alert=True)
            return MAIN_MENU
        
        item_id = parts[0]
        quantity = int(parts[1])
        
        user = get_user(query.from_user.id)
        item = get_item(item_id)
        
        if not user or not item:
            await query.answer("❌ خطا!", show_alert=True)
            return MAIN_MENU
        
        total_price = item.price * quantity
        
        if user.money < total_price:
            await query.answer("❌ موجودی ناکافی!", show_alert=True)
            return MAIN_MENU
        
        tribe = user.tribe
        success = add_to_inventory(tribe.tribe_id, item_id, quantity)
        
        if success:
            update_user_money(user.user_id, total_price, "remove")
            await _safe_edit_text(query, 
                f"✅ خرید موفق!\n\n"
                f"📦 {quantity} عدد {item.name} به انبار اضافه شد.\n"
                f"💰 موجودی جدید: {user.money - total_price:,.0f} سکه",
                reply_markup=get_main_keyboard()
            )
            logger.info(f"✅ کاربر {user.user_id} {quantity}x {item_id} خریداری کرد")
        else:
            await query.answer("❌ خطا در خرید!", show_alert=True)
        
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ confirm_buy error: {e}")
        await query.answer("❌ خطای داخلی", show_alert=True)
        return MAIN_MENU





# ━━━━━━━━━━━━━━━━━━ بخش معادن ━━━━━━━━━━━━━━━━━━

async def show_income_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """نمایش منوی معادن (تجمیع شده)"""
    query = update.callback_query
    if query:
        await query.answer()

    try:
        user = get_user(update.effective_user.id)
        if not user or not user.tribe_id:
            if query:
                await _safe_edit_text(query, "❌ شما به قبیله‌ای تعلق ندارید", parse_mode='HTML')
            return MAIN_MENU

        tribe = user.tribe
        sources = get_income_sources(tribe.tribe_id)

        text = f"💎 <b>معادن و درآمد {safe_html(tribe.name)}</b>\n\n"
        text += f"🏦 بودجه قبیله: {tribe.budget:,.0f} سکه\n"

        if not sources:
            text += "\n📦 معدن فعالی وجود ندارد.\n"
        else:
            # تجمیع بر اساس source_id
            aggregated = {}
            for src in sources:
                key = getattr(src, 'source_id', None) or src.source_name
                if key not in aggregated:
                    aggregated[key] = {
                        'name': src.source_name,
                        'base_income': src.base_income or 0,
                        'count': 0,
                        'total_income': 0
                    }
                aggregated[key]['count'] += 1
                aggregated[key]['total_income'] += (src.base_income or 0)

            text += "\n"
            for key, data in aggregated.items():
                text += "<blockquote>"
                text += f"<b>{safe_html(data['name'])}</b> × {data['count']}\n"
                text += f"📊 درآمد هر معدن: {data['base_income']:,.0f} سکه/روز\n"
                text += f"💰 درآمد کل: {data['total_income']:,.0f} سکه/روز\n"
                text += "</blockquote>\n"

        keyboard = [
            [InlineKeyboardButton("🆕 خرید معدن جدید", callback_data="buy_income")],
            [InlineKeyboardButton("◀️ بازگشت", callback_data="back_main")]
        ]

        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ show_income_menu error: {e}")
        return MAIN_MENU

async def buy_income(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """خرید معدن جدید"""
    query = update.callback_query
    await query.answer()
    logger.info(f"📥 buy_income: {query.data} | user={query.from_user.id}")
    
    try:
        user = get_user(query.from_user.id)
        if not user:
            return MAIN_MENU
        
        tribe = user.tribe
        text = f"💎 <b>خرید معدن</b>\n\n🏦 بودجه قبیله: {tribe.budget:,.0f} سکه\n\n"
        keyboard = []
        
        for source_name, source_info in INCOME_SOURCES.items():
            price = source_info['base_income'] * 5
            text += f"• {source_name}: {price:,.0f} سکه (درآمد: {source_info['base_income']}/روز)\n"
            cb_name = source_name.replace(" ", "_")
            keyboard.append([InlineKeyboardButton(
                f"{source_name} ({price:,.0f})",
                callback_data=f"buy_income_select_{source_info['id']}_{cb_name}"
            )])
        
        keyboard.append([InlineKeyboardButton("◀️ بازگشت", callback_data="income")])
        
        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ buy_income error: {e}")
        await query.answer("❌ خطا", show_alert=True)
        return MAIN_MENU


async def buy_income_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """انتخاب معدن و پرسیدن تعداد"""
    query = update.callback_query
    await query.answer()
    logger.info(f"📥 buy_income_select: {query.data}")
    
    try:
        raw = query.data.replace("buy_income_select_", "")
        
        # source_id می‌تواند شامل "_" باشد (مثل mine_gold)، پس با شناسایی
        # پیشوند معتبر از INCOME_SOURCES جدا میکنیم.
        source_id = None
        source_name = None
        source_info = None
        for name, info in INCOME_SOURCES.items():
            prefix = f"{info['id']}_"
            if raw.startswith(prefix):
                source_id = info['id']
                source_name = raw[len(prefix):].replace("_", " ")
                source_info = info
                break
        
        if not source_id or not source_info:
            await query.answer("❌ معدن یافت نشد", show_alert=True)
            return MAIN_MENU
        
        price = source_info['base_income'] * 5
        context.user_data['buy_income_source_id'] = source_id
        context.user_data['buy_income_source_name'] = source_name
        
        await _safe_edit_text(query, 
            f"💎 <b>خرید {source_name}</b>\n\n"
            f"💵 قیمت هر عدد: {price:,.0f} سکه\n\n"
            f"چند عدد می\u200cخواهید؟\n(عدد را وارد کنید)",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("◀️ بازگشت", callback_data="buy_income")
            ]]),
            parse_mode='HTML'
        )
        return INCOME_ENTERING_QUANTITY
    except Exception as e:
        logger.exception(f"❌ buy_income_select error: {e}")
        await query.answer("❌ خطا", show_alert=True)
        return MAIN_MENU


async def enter_income_quantity(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """پردازش تعداد خرید معدن"""
    if not update.message:
        return INCOME_ENTERING_QUANTITY
    
    try:
        quantity = int(update.message.text.strip())
        if quantity <= 0:
            await update.message.reply_text("❌ تعداد باید بیشتر از 0 باشد!")
            return INCOME_ENTERING_QUANTITY
        
        source_id = context.user_data.get('buy_income_source_id')
        source_name = context.user_data.get('buy_income_source_name')
        source_info = INCOME_SOURCES.get(source_name)
        
        if not source_info:
            await update.message.reply_text("❌ خطا!", reply_markup=get_main_keyboard())
            return MAIN_MENU
        
        price_per_unit = source_info['base_income'] * 5
        total_price = price_per_unit * quantity
        
        user = get_user(update.effective_user.id)
        tribe = user.tribe
        
        if tribe.budget < total_price:
            await update.message.reply_text(
                f"⚠️ <b>بودجه کافی نیست!</b>\n\n"
                f"🏦 بودجه قبیله: {tribe.budget:,.0f} سکه\n"
                f"💵 قیمت کل: {total_price:,.0f} سکه\n"
                f"❌ کمبود: {total_price - tribe.budget:,.0f} سکه",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("◀️ بازگشت", callback_data="income")
                ]]),
                parse_mode='HTML'
            )
            return MAIN_MENU
        
        text = (
            f"✅ <b>تأیید خرید معدن</b>\n\n"
            f"📛 معدن: {source_name}\n"
            f"🔢 تعداد: {quantity}\n"
            f"💵 قیمت هر عدد: {price_per_unit:,.0f} سکه\n"
            f"💵 قیمت کل: {total_price:,.0f} سکه\n"
            f"🏦 بودجه فعلی: {tribe.budget:,.0f} سکه\n"
            f"🏦 بودجه بعد از خرید: {tribe.budget - total_price:,.0f} سکه\n\n"
            f"آیا مطمئنید؟"
        )
        
        keyboard = [
            [
                InlineKeyboardButton("✅ تأیید", callback_data=f"confirm_buy_income_{source_id}_{quantity}"),
                InlineKeyboardButton("❌ لغو", callback_data="income")
            ]
        ]
        
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except ValueError:
        await update.message.reply_text("❌ لطفاً یک عدد صحیح وارد کنید!")
        return INCOME_ENTERING_QUANTITY


async def confirm_buy_income(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """خرید نهایی معدن با تعداد"""
    query = update.callback_query
    await query.answer()
    logger.info(f"📥 confirm_buy_income: {query.data}")
    
    try:
        raw = query.data.replace("confirm_buy_income_", "")
        parts = raw.rsplit("_", 1)
        if len(parts) != 2:
            await query.answer("❌ داده نامعتبر", show_alert=True)
            return MAIN_MENU
        
        source_id = parts[0]
        quantity = int(parts[1])
        
        user = get_user(query.from_user.id)
        tribe = user.tribe
        
        source_name = None
        source_info = None
        for name, info in INCOME_SOURCES.items():
            if info['id'] == source_id:
                source_name = name
                source_info = info
                break
        
        if not source_info:
            await query.answer("❌ معدن یافت نشد", show_alert=True)
            return MAIN_MENU
        
        total_price = source_info['base_income'] * 5 * quantity
        
        if tribe.budget < total_price:
            await query.answer(f"❌ بودجه کافی نیست! ({tribe.budget:,.0f} / {total_price:,.0f})", show_alert=True)
            return MAIN_MENU
        
        success_count = 0
        for _ in range(quantity):
            if db_buy_income_source(tribe.tribe_id, source_id, source_name, source_info['base_income']):
                success_count += 1
        
        if success_count > 0:
            actual_price = source_info['base_income'] * 5 * success_count
            update_tribe_budget(tribe.tribe_id, actual_price, "remove")
            await _safe_edit_text(query, 
                f"✅ <b>خرید موفق!</b>\n\n"
                f"📛 معدن: {source_name}\n"
                f"🔢 تعداد: {success_count}\n"
                f"🏦 بودجه جدید: {tribe.budget - actual_price:,.0f} سکه",
                reply_markup=get_main_keyboard(),
                parse_mode='HTML'
            )
            logger.info(f"✅ {success_count}x {source_name} برای {tribe.name} خریداری شد")
        else:
            await query.answer("❌ خطا در خرید!", show_alert=True)
        
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ confirm_buy_income error: {e}")
        await query.answer("❌ خطای داخلی", show_alert=True)
        return MAIN_MENU


async def claim_income(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """دریافت درآمد روزانه (نگه\u200cداشته\u200cشده برای سازگاری؛ از UI حذف شد)"""
    query = update.callback_query
    await query.answer()
    logger.info(f"📥 claim_income: {query.data} | user={query.from_user.id}")
    
    user = get_user(query.from_user.id)
    tribe = user.tribe
    
    income = claim_daily_income(tribe.tribe_id)
    
    if income > 0:
        await _safe_edit_text(query, 
            f"💰 <b>درآمد دریافت شد!</b>\n\n"
            f"💵 مبلغ: {income:,.0f} سکه\n"
            f"🏦 بودجه جدید: {tribe.budget + income:,.0f} سکه",
            reply_markup=get_main_keyboard()
        )
        logger.info(f"💰 درآمد {tribe.name}: {income}")
    else:
        await query.answer("❌ منبع درآمدی موجود نیست!")
    
    return MAIN_MENU
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 🤖 ربات تلگرام بازی SAGA - بخش دوم (ادامه)
# (این فایل به bot_part1.py متصل است)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# ادامه کدهای مربوط به بخش‌های: بیانیه، سناریو، کاروان، ادمین

# ━━━━━━━━━━━━━━━━━━ بخش بیانیه ━━━━━━━━━━━━━━━━━━

async def announcement_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """منوی بیانیه"""
    query = update.callback_query
    if query:
        await query.answer()
    
    user = get_user(update.effective_user.id)
    if not user:
        return MAIN_MENU
    
    tribe = user.tribe
    
    text = f"📢 <b>منوی بیانیه {tribe.name}</b>\n\n"
    text += "برای ارسال بیانیه عمومی، عنوان یا متن خود را بنویسید:\n"
    
    keyboard = [[InlineKeyboardButton("◀️ بازگشت", callback_data="back_main")]]
    
    if query:
        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    else:
        await update.effective_chat.send_message(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    
    return ANNOUNCEMENT_ENTERING_TITLE


async def enter_announcement_title(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """ورود عنوان بیانیه"""
    if update.message:
        title = update.message.text
        context.user_data['announcement_title'] = title
        
        await update.message.reply_text(
            "📝 <b>حالا متن بیانیه را بنویسید:</b>\n\n"
            "(می‌توانید عکس هم ارسال کنید)",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("◀️ بازگشت", callback_data="back_main")
            ]])
        )
        
        return ANNOUNCEMENT_ENTERING_CONTENT


async def enter_announcement_content(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """ورود محتوای بیانیه"""
    user = get_user(update.effective_user.id)
    tribe = user.tribe
    
    image_file_id = None
    content = None
    
    if update.message.photo:
        image_file_id = update.message.photo[-1].file_id
        content = update.message.caption or "📢 بیانیه"
    elif update.message.text:
        content = update.message.text
    else:
        await update.message.reply_text("❌ لطفاً متن یا عکس ارسال کنید!")
        return ANNOUNCEMENT_ENTERING_CONTENT
    
    title = context.user_data.get('announcement_title', '📢 بیانیه')
    
    # ذخیره بیانیه
    announcement = save_announcement(
        user.user_id,
        tribe.tribe_id,
        content,
        image_file_id,
        title
    )
    
    if announcement:
        # ارسال به کانال
        try:
            message_text = (
                f"📢 <b>{title}</b>\n\n"
                f"🏰 قبیله: {tribe.name} ({tribe.team})\n"
                f"👤 نویسنده: {update.effective_user.first_name}\n\n"
                f"{content}"
            )
            
            if image_file_id:
                msg = await context.bot.send_photo(
                    CHANNEL_ID,
                    photo=image_file_id,
                    caption=message_text,
                    parse_mode='HTML'
                )
            else:
                msg = await context.bot.send_message(
                    CHANNEL_ID,
                    message_text,
                    parse_mode='HTML'
                )
            
            await update.message.reply_text(
                "✅ بیانیه شما منتشر شد!\n\n"
                f"📢 عنوان: {title}",
                reply_markup=get_main_keyboard()
            )
            logger.info(f"✅ بیانیه از {tribe.name} منتشر شد")
        except TelegramError as e:
            logger.error(f"❌ خطا در انتشار: {e}")
            await update.message.reply_text(
                "⚠️ خطا در انتشار بیانیه!",
                reply_markup=get_main_keyboard()
            )
    else:
        await update.message.reply_text(
            "❌ خطا در ذخیره بیانیه!",
            reply_markup=get_main_keyboard()
        )
    
    return MAIN_MENU


# ━━━━━━━━━━━━━━━━━━ بخش سناریو ━━━━━━━━━━━━━━━━━━

async def scenario_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """منوی ارسال سناریو - نمایش انواع سناریو"""
    query = update.callback_query
    await query.answer()
    
    try:
        user = get_user(query.from_user.id)
        if not user or not user.tribe:
            await query.answer("❌ ابتدا به یک کشور بپیوندید!", show_alert=True)
            return MAIN_MENU
        
        cats = get_scenario_categories()
        
        text = "⚔️ <b>ارسال سناریو</b>\n\nلطفاً نوع سناریو را انتخاب کنید:"
        
        keyboard = []
        for cat in cats:
            if cat.is_locked:
                keyboard.append([InlineKeyboardButton(
                    f"🔒 {cat.name} (بسته)",
                    callback_data=f"scenario_locked_{cat.category_id}"
                )])
            else:
                keyboard.append([InlineKeyboardButton(
                    f"✅ {cat.name}",
                    callback_data=f"scenario_type_{cat.category_id}"
                )])
        
        keyboard.append([InlineKeyboardButton("◀️ بازگشت", callback_data="back_main")])
        
        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ scenario_menu error: {e}")
        return MAIN_MENU


async def scenario_locked(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """اطلاعرسانی بسته بودن نوع سناریو"""
    query = update.callback_query
    await query.answer("🔒 این بخش توسط ادمین بسته شده است", show_alert=True)
    return MAIN_MENU


async def new_scenario(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """سناریو جدید - انتخاب جبهه"""
    query = update.callback_query
    if query:
        await query.answer()
    
    categories = get_scenario_categories()
    
    text = "⚔️ <b>سناریو جدید - مرحله ۱</b>\n\n"
    text += "لطفاً جبهه (دسته) را انتخاب کنید:\n"
    
    keyboard = []
    for cat in categories:
        keyboard.append([InlineKeyboardButton(
            cat.name,
            callback_data=f"scenario_front_{cat.category_id}"
        )])
    keyboard.append([InlineKeyboardButton("◀️ بازگشت", callback_data="back_main")])
    
    if query:
        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    else:
        await update.effective_chat.send_message(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    
    return MAIN_MENU


async def scenario_select_operation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """انتخاب نوع عملیات"""
    query = update.callback_query
    await query.answer()
    
    category_id = query.data.replace("scenario_front_", "")
    context.user_data['scenario_category'] = category_id
    
    category = get_scenario_category(category_id)
    
    text = f"⚔️ <b>سناریو جدید - مرحله ۲</b>\n\n"
    text += f"جبهه: {category.name}\n\n"
    text += "نوع عملیات را انتخاب کنید:\n"
    
    keyboard = []
    for op_type in [c["name"] for c in SCENARIO_CATEGORIES]:
        keyboard.append([InlineKeyboardButton(
            op_type,
            callback_data=f"scenario_op_{op_type}"
        )])
    keyboard.append([InlineKeyboardButton("◀️ بازگشت", callback_data="back_main")])
    
    await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    return MAIN_MENU


async def scenario_select_forces(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """انتخاب نیروها"""
    query = update.callback_query
    if query:
        await query.answer()

    user_id = update.effective_user.id
    op_type = context.user_data.get('scenario_operation')
    category_id = context.user_data.get('scenario_category')

    if query and query.data.startswith("scenario_op_"):
        op_type = query.data.replace("scenario_op_", "")
        context.user_data['scenario_operation'] = op_type

    user = get_user(user_id)
    tribe = user.tribe
    inventory = get_inventory(tribe.tribe_id)

    if not inventory:
        if query:
            await query.answer("❌ هیچ نیروی موجود نیست!", show_alert=True)
        return MAIN_MENU

    category = get_scenario_category(category_id) if category_id else None

    state = user_scenario_state.get(user_id, {})
    selected_forces = state.get('selected_forces', {})
    user_scenario_state[user_id] = {
        'category_id': category_id,
        'operation_type': op_type,
        'selected_forces': selected_forces,
        'message_id': query.message.message_id if query else state.get('message_id'),
    }

    text = f"⚔️ <b>سناریو جدید - مرحله ۳</b>\n\n"
    text += f"جبهه: {category.name if category else 'نامشخص'}\n"
    text += f"عملیات: {op_type}\n\n"
    text += "نیروهای موجود:\n"

    keyboard = []
    force_items = []
    for inv_item in inventory:
        item = inv_item.item
        if item.category == "نیرو":
            force_items.append((item, inv_item.quantity))
            text += f"  • {item.name}: {inv_item.quantity} موجود\n"
            keyboard.append([InlineKeyboardButton(
                f"➕ {item.name}",
                callback_data=f"add_force_{item.id}"
            )])

    text += "\nنیروهای انتخاب شده:\n"
    if selected_forces:
        for force_item_id, qty in selected_forces.items():
            item_obj = get_item_by_db_id(int(force_item_id))
            item_name = item_obj.name if item_obj else str(force_item_id)
            text += f"  • {item_name}: {qty}\n"
    else:
        text += "  - هنوز نیرویی انتخاب نشده\n"

    if not force_items:
        text += "\n❌ نیرویی در انبار شما نیست."

    keyboard.append([
        InlineKeyboardButton("✅ ادامه", callback_data="scenario_continue_forces"),
        InlineKeyboardButton("❌ لغو", callback_data="back_main")
    ])

    markup = InlineKeyboardMarkup(keyboard)
    if query:
        await _safe_edit_text(query, text, reply_markup=markup, parse_mode='HTML')
    else:
        await update.effective_chat.send_message(text, reply_markup=markup, parse_mode='HTML')
    return SCENARIO_SELECT_FORCES


async def add_force_to_scenario(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """افزودن نیرو به سناریو - درخواست تعداد"""
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    item_id = int(query.data.replace("add_force_", ""))
    item = get_item_by_db_id(item_id)

    if not item:
        await query.answer("❌ آیتم یافت نشد!", show_alert=True)
        return SCENARIO_SELECT_FORCES

    if user_id not in user_scenario_state:
        user_scenario_state[user_id] = {
            'category_id': context.user_data.get('scenario_category'),
            'operation_type': context.user_data.get('scenario_operation'),
            'selected_forces': {},
        }

    context.user_data['adding_force_item_id'] = item_id
    await _safe_edit_text(query, 
        f"چند عدد {item.name} را می‌خواهید انتخاب کنید؟\n"
        f"(عدد را وارد کنید)",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("◀️ بازگشت", callback_data="back_forces")
        ]])
    )
    return SCENARIO_ENTERING_FORCE_QTY


async def enter_force_quantity(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """ورود تعداد نیرو برای سناریو"""
    if not update.message:
        return SCENARIO_ENTERING_FORCE_QTY

    user_id = update.effective_user.id
    try:
        qty = int(update.message.text.strip())
    except (ValueError, AttributeError):
        await update.message.reply_text("❌ لطفاً یک عدد صحیح وارد کنید.")
        return SCENARIO_ENTERING_FORCE_QTY

    if qty <= 0:
        await update.message.reply_text("❌ تعداد باید بیشتر از 0 باشد.")
        return SCENARIO_ENTERING_FORCE_QTY

    item_id = context.user_data.get('adding_force_item_id')
    if not item_id:
        await update.message.reply_text("❌ خطا: آیتم انتخاب نشده است.", reply_markup=get_main_keyboard())
        return MAIN_MENU

    item = get_item_by_db_id(int(item_id))
    user = get_user(user_id)
    tribe = user.tribe
    inventory = get_inventory(tribe.tribe_id)
    inv_item = next((i for i in inventory if i.item.id == int(item_id)), None)
    available = inv_item.quantity if inv_item else 0

    if qty > available:
        await update.message.reply_text(
            f"❌ تعداد بیشتر از موجودی است. موجودی: {available}\nدوباره عدد را وارد کنید:"
        )
        return SCENARIO_ENTERING_FORCE_QTY

    state = user_scenario_state.setdefault(user_id, {
        'category_id': context.user_data.get('scenario_category'),
        'operation_type': context.user_data.get('scenario_operation'),
        'selected_forces': {},
    })
    state.setdefault('selected_forces', {})[str(item_id)] = qty
    user_scenario_state[user_id] = state

    # نمایش دوباره انتخاب نیروها
    category_id = state.get('category_id')
    op_type = state.get('operation_type')
    category = get_scenario_category(category_id) if category_id else None

    text = f"⚔️ <b>سناریو جدید - مرحله ۳</b>\n\n"
    text += f"جبهه: {category.name if category else 'نامشخص'}\n"
    text += f"عملیات: {op_type}\n\n"
    text += "نیروهای موجود:\n"

    keyboard = []
    for inv in inventory:
        inv_it = inv.item
        if inv_it.category == "نیرو":
            text += f"  • {inv_it.name}: {inv.quantity} موجود\n"
            keyboard.append([InlineKeyboardButton(
                f"➕ {inv_it.name}",
                callback_data=f"add_force_{inv_it.id}"
            )])

    text += "\nنیروهای انتخاب شده:\n"
    for force_item_id, selected_qty in state['selected_forces'].items():
        it = get_item_by_db_id(int(force_item_id))
        text += f"  • {it.name if it else force_item_id}: {selected_qty}\n"

    keyboard.append([
        InlineKeyboardButton("✅ ادامه", callback_data="scenario_continue_forces"),
        InlineKeyboardButton("❌ لغو", callback_data="back_main")
    ])

    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    return SCENARIO_SELECT_FORCES


async def scenario_type_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """انتخاب نوع سناریو و ورود به مرحله انتخاب نیروها"""
    query = update.callback_query
    await query.answer()
    
    try:
        category_id = query.data.replace("scenario_type_", "")
        cat = get_scenario_category_by_id(category_id)
        
        if not cat:
            await query.answer("❌ نوع سناریو یافت نشد", show_alert=True)
            return MAIN_MENU
        
        if cat.is_locked:
            await query.answer("🔒 این بخش بسته است", show_alert=True)
            return MAIN_MENU
        
        user = get_user(query.from_user.id)
        if not user or not user.tribe:
            await query.answer("❌ ابتدا به یک کشور بپیوندید!", show_alert=True)
            return MAIN_MENU
        
        user_scenario_state[query.from_user.id] = {
            'category_id': category_id,
            'category_name': cat.name,
            'selected_forces': {},
        }
        
        return await _show_forces_selection(query, context, query.from_user.id)
    except Exception as e:
        logger.exception(f"❌ scenario_type_selected error: {e}")
        await query.answer("❌ خطا", show_alert=True)
        return MAIN_MENU


async def _show_forces_selection(query, context, user_id):
    """نمایش لیست نیروهای موجود + انتخاب‌شده‌ها (بر اساس subcategory)"""
    try:
        state = user_scenario_state.get(user_id, {})
        selected = state.get('selected_forces', {})

        user = get_user(user_id)
        tribe = user.tribe
        inventory = get_inventory(tribe.tribe_id)

        # فیلتر: فقط نیروها
        force_items = [inv for inv in inventory if inv.item and inv.item.category == "نیرو"]

        # گروه‌بندی بر اساس subcategory
        groups = {
            "زمینی": [],
            "هوایی": [],
            "دریایی": [],
            "جاسوسی": [],
            "حفاظتی": [],
            "سایر": [],
        }

        for inv in force_items:
            subcat = inv.item.subcategory or "سایر"
            if subcat not in groups:
                groups[subcat] = []
            groups[subcat].append(inv)

        text = f"⚔️ <b>سناریو: {safe_html(state.get('category_name', ''))}</b>\n\n"
        text += f"💰 بودجه: {user.money:,.0f} سکه\n\n"

        has_any = False
        for subcat_name, items in groups.items():
            available = []
            for inv in items:
                selected_qty = selected.get(inv.item.item_id, 0)
                remaining = inv.quantity - selected_qty
                if remaining > 0:
                    available.append((inv, remaining, selected_qty))
            if not available:
                continue
            has_any = True
            text += f"<b>🔹 {subcat_name}:</b>\n"
            for inv, remaining, selected_qty in available:
                pwr = getattr(inv.item, 'power', 0) or 0
                text += f"  • {safe_html(inv.item.name)} (قدرت {pwr}): {remaining} (انتخاب‌شده: {selected_qty})\n"
            text += "\n"

        if not has_any and not selected:
            text += "❌ نیرویی در انبار شما موجود نیست.\n"

        if selected:
            text += "<b>نیروهای انتخاب‌شده:</b>\n"
            total_power = 0
            for item_id, qty in selected.items():
                item = get_item(item_id)
                if item:
                    power = getattr(item, 'power', 0) or 0
                    total_power += power * qty
                    text += f"  • {safe_html(item.name)} x{qty} (قدرت {power*qty})\n"
            text += f"\n⚡ <b>قدرت کل: {total_power}</b>\n"

        # کیبورد: دکمه برای هر نیرو
        keyboard = []
        for subcat_name, items in groups.items():
            for inv in items:
                selected_qty = selected.get(inv.item.item_id, 0)
                remaining = inv.quantity - selected_qty
                if remaining > 0:
                    pwr = getattr(inv.item, 'power', 0) or 0
                    keyboard.append([InlineKeyboardButton(
                        f"➕ {inv.item.name} ({pwr}) | {remaining}",
                        callback_data=f"add_force_{inv.item.item_id}"
                    )])

        if selected:
            keyboard.append([InlineKeyboardButton("✅ ادامه (نوشتن متن)", callback_data="scenario_continue_desc")])
        keyboard.append([InlineKeyboardButton("❌ لغو", callback_data="back_main")])

        await _safe_edit_text(
            query,
            text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='HTML'
        )
        return SCENARIO_SELECT_FORCES
    except Exception as e:
        logger.exception(f"❌ _show_forces_selection error: {e}")
        return MAIN_MENU

async def add_force(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """درخواست تعداد نیروی انتخابشده"""
    query = update.callback_query
    await query.answer()
    
    try:
        item_id = query.data.replace("add_force_", "")
        item = get_item(item_id)
        
        if not item:
            await query.answer("❌ نیرو یافت نشد", show_alert=True)
            return MAIN_MENU
        
        context.user_data['adding_force_item_id'] = item_id
        
        await _safe_edit_text(query, 
            f"➕ <b>افزودن {safe_html(item.name)}</b>\n\n"
            f"چند عدد میخواهید؟ (عدد وارد کنید)",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("◀️ بازگشت", callback_data="scenario_back_forces")
            ]]),
            parse_mode='HTML'
        )
        return SCENARIO_ENTERING_FORCE_QTY
    except Exception as e:
        logger.exception(f"❌ add_force error: {e}")
        return MAIN_MENU


async def enter_force_qty(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """ذخیره تعداد نیروی واردشده"""
    if not update.message:
        return SCENARIO_ENTERING_FORCE_QTY
    
    try:
        qty = int(update.message.text.strip())
        if qty <= 0:
            await update.message.reply_text("❌ تعداد باید بیشتر از 0 باشد")
            return SCENARIO_ENTERING_FORCE_QTY
        
        item_id = context.user_data.get('adding_force_item_id')
        if not item_id:
            await update.message.reply_text("❌ خطا!", reply_markup=get_main_keyboard())
            return MAIN_MENU
        
        user_id = update.effective_user.id
        state = user_scenario_state.get(user_id, {})
        selected = state.get('selected_forces', {})
        
        user = get_user(user_id)
        tribe = user.tribe
        inventory = get_inventory(tribe.tribe_id)
        inv = next((i for i in inventory if i.item.item_id == item_id), None)
        
        if not inv:
            await update.message.reply_text("❌ نیرو یافت نشد", reply_markup=get_main_keyboard())
            return MAIN_MENU
        
        current_selected = selected.get(item_id, 0)
        available = inv.quantity - current_selected
        
        if qty > available:
            await update.message.reply_text(
                f"❌ فقط {available} عدد موجود است!",
                reply_markup=get_main_keyboard()
            )
            return SCENARIO_ENTERING_FORCE_QTY
        
        selected[item_id] = current_selected + qty
        state['selected_forces'] = selected
        user_scenario_state[user_id] = state
        
        await update.message.reply_text(
            f"✅ {qty} عدد {safe_html(inv.item.name)} اضافه شد.\n\nبرای ادامه، دکمه را بزنید:",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("✅ ادامه (نوشتن متن)", callback_data="scenario_continue_desc"),
                InlineKeyboardButton("◀️ بازگشت به نیروها", callback_data="scenario_back_forces")
            ]]),
            parse_mode='HTML'
        )
        context.user_data.pop('adding_force_item_id', None)
        return MAIN_MENU
    except ValueError:
        await update.message.reply_text("❌ لطفاً یک عدد صحیح وارد کنید")
        return SCENARIO_ENTERING_FORCE_QTY
    except Exception as e:
        logger.exception(f"❌ enter_force_qty error: {e}")
        await update.message.reply_text("❌ خطای داخلی", reply_markup=get_main_keyboard())
        return MAIN_MENU


async def scenario_continue_desc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """درخواست متن سناریو"""
    query = update.callback_query
    await query.answer()
    
    try:
        user_id = query.from_user.id
        state = user_scenario_state.get(user_id, {})
        selected = state.get('selected_forces', {})
        
        if not selected:
            await query.answer("❌ حداقل یک نیرو انتخاب کنید", show_alert=True)
            return MAIN_MENU
        
        await _safe_edit_text(query, 
            f"📝 <b>متن سناریو</b>\n\n"
            f"لطفاً متن سناریو را بنویسید:\n"
            f"(حداکثر ۴۰۰۰ کاراکتر)",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("◀️ بازگشت", callback_data="scenario_back_forces")
            ]]),
            parse_mode='HTML'
        )
        return SCENARIO_ENTERING_DESCRIPTION
    except Exception as e:
        logger.exception(f"❌ scenario_continue_desc error: {e}")
        return MAIN_MENU


async def scenario_back_forces(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """برگشت به لیست نیروها"""
    query = update.callback_query
    await query.answer()
    return await _show_forces_selection(query, context, query.from_user.id)


async def notify_admins_new_scenario(context: ContextTypes.DEFAULT_TYPE, scenario):
    """اطلاع‌رسانی سناریوی جدید به همه ادمین‌ها (DM)"""
    from config import ADMIN_IDS
    import json as _json

    try:
        # refetch با eager load برای جلوگیری از DetachedInstanceError
        full = get_scenario(scenario.id) if scenario else None
        sc = full or scenario
        if not sc:
            return

        tribe = sc.tribe
        creator = sc.creator
        category = sc.category

        forces_raw = sc.forces
        if isinstance(forces_raw, str):
            forces = _json.loads(forces_raw) if forces_raw else {}
        else:
            forces = forces_raw or {}

        forces_text = "، ".join(f"{k}: {v}" for k, v in forces.items()) or "—"
        desc = sc.description or ""

        text = (
            f"📜 <b>سناریوی جدید در انتظار تأیید</b>\n\n"
            f"🏰 قبیله: {tribe.name if tribe else '?'} ({tribe.team if tribe else '?'})\n"
            f"👤 نویسنده: {creator.username if creator else '?'}\n"
            f"📍 جبهه: {category.name if category else '?'}\n"
            f"⚔️ عملیات: {sc.operation_type}\n"
            f"👥 نیروها: {forces_text}\n"
            f"📝 توضیح: {desc[:200]}{'...' if len(desc) > 200 else ''}"
        )

        keyboard = InlineKeyboardMarkup([[
            InlineKeyboardButton("🔍 مشاهده و تأیید", callback_data=f"admin_scenario_{sc.id}")
        ]])

        for admin_id in ADMIN_IDS:
            try:
                await context.bot.send_message(
                    admin_id, text,
                    reply_markup=keyboard,
                    parse_mode='HTML'
                )
            except TelegramError as e:
                logger.warning(f"⚠️ ارسال به ادمین {admin_id} ناموفق: {e}")
    except Exception as e:
        logger.error(f"❌ خطا در اطلاع‌رسانی سناریو: {e}")


async def scenario_ask_description(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """درخواست توضیح سناریو"""
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    state = user_scenario_state.get(user_id)
    if not state or not state.get('selected_forces'):
        await query.answer("❌ حداقل یک نیرو انتخاب کنید.", show_alert=True)
        return SCENARIO_SELECT_FORCES

    await _safe_edit_text(query, 
        "📝 توضیح عملیات رو بنویس:",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("❌ لغو", callback_data="back_main")
        ]])
    )
    return SCENARIO_ENTERING_DESCRIPTION


async def enter_scenario_description(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """ذخیره سناریو و ارسال آن به گروه متصل"""
    if not update.message:
        return SCENARIO_ENTERING_DESCRIPTION
    
    user_id = update.effective_user.id
    state = user_scenario_state.get(user_id, {})
    
    try:
        description = update.message.text
        if not description or len(description) > 4000:
            await update.message.reply_text("❌ متن نامعتبر (حداکثر ۴۰۰۰ کاراکتر)")
            return SCENARIO_ENTERING_DESCRIPTION
        
        user = get_user(user_id)
        tribe = user.tribe
        category_id = state.get('category_id')
        category_name = state.get('category_name')
        selected = state.get('selected_forces', {})
        
        cat = get_scenario_category_by_id(category_id)
        
        if not cat or not cat.group_id:
            await update.message.reply_text(
                "❌ گروه سناریو تنظیم نشده. با ادمین تماس بگیرید.",
                reply_markup=get_main_keyboard()
            )
            return MAIN_MENU
        
        scenario = save_scenario(
            tribe_id=tribe.tribe_id,
            creator_id=user_id,
            category_id=category_id,
            operation_type=category_name,
            forces=selected,
            description=description
        )
        
        if not scenario:
            await update.message.reply_text("❌ خطا در ذخیره", reply_markup=get_main_keyboard())
            return MAIN_MENU
        
        # ارسال به گروه
        try:
            group_id_int = int(cat.group_id)
        except (ValueError, TypeError):
            await update.message.reply_text(
                "❌ آیدی گروه نامعتبر است. با ادمین تماس بگیرید.",
                reply_markup=get_main_keyboard()
            )
            return MAIN_MENU

        try:
            # ساخت متن نیروها + محاسبه قدرت
            forces_parts = []
            total_power = 0
            for item_id, qty in selected.items():
                item = get_item(item_id)
                if item:
                    power = getattr(item, 'power', 0) or 0
                    name_l = (item.name or '')
                    if 'فرمانده' in name_l or 'آلفا' in name_l or 'لرد' in name_l or 'استاد' in name_l:
                        power = power * 1.2
                    line_power = power * qty
                    total_power += line_power
                    forces_parts.append(f"{safe_html(item.name)} x{qty} (قدرت {line_power:.0f})")
            forces_text = "\n".join(forces_parts) if forces_parts else "—"

            group_text = (
                f"📜 <b>سناریوی جدید - نیازمند بررسی</b>\n\n"
                f"🏰 قبیله: {safe_html(tribe.name)}\n"
                f"👤 ارسال‌کننده: {safe_html(update.effective_user.first_name or '')}\n"
                f"📂 نوع: {safe_html(category_name)}\n"
                f"⚔️ نیروها:\n{forces_text}\n"
                f"⚡ <b>قدرت کل: {total_power:.0f}</b>\n\n"
                f"📝 <b>متن سناریو:</b>\n{safe_html(description)}\n\n"
                f"🆔 شناسه: <code>{scenario.id}</code>"
            )

            keyboard = [
                [
                    InlineKeyboardButton("👁️ بررسی شد", callback_data=f"scenario_review_{scenario.id}"),
                    InlineKeyboardButton("✅ انجام شد", callback_data=f"scenario_complete_{scenario.id}"),
                ],
                [InlineKeyboardButton("❌ رد شد", callback_data=f"scenario_reject_{scenario.id}")],
            ]

            msg = await context.bot.send_message(
                group_id_int,
                group_text,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='HTML'
            )

            set_scenario_group_message(scenario.id, msg.message_id)

            await update.message.reply_text(
                f"✅ <b>سناریو ارسال شد!</b>\n\n"
                f"📋 شناسه: #{scenario.id}\n"
                f"📂 نوع: {safe_html(category_name)}\n\n"
                f"منتظر بررسی ادمین باشید.",
                reply_markup=get_main_keyboard(),
                parse_mode='HTML'
            )

            user_scenario_state.pop(user_id, None)
            logger.info(f"✅ سناریو #{scenario.id} به گروه {cat.group_id} ارسال شد")
            return MAIN_MENU
        except Exception as e:
            logger.exception(f"❌ خطا در ارسال به گروه {cat.group_id}: {e}")
            error_str = str(e)

            if "Chat not found" in error_str:
                help_text = (
                    "⚠️ <b>گروه پیدا نشد!</b>\n\n"
                    "دلایل احتمالی:\n"
                    "1️⃣ ربات به گروه اضافه نشده\n"
                    "2️⃣ آیدی گروه اشتباه است\n"
                    "3️⃣ ربات ادمین گروه نیست\n"
                    "4️⃣ گروه خصوصی است و ربات عضو نیست\n\n"
                    "📌 <b>راه‌حل:</b>\n"
                    "• ربات را به گروه اضافه کنید\n"
                    "• ربات را ادمین کنید (دسترسی ارسال پیام)\n"
                    "• آیدی درست را از @getidsbot بگیرید\n\n"
                    "با ادمین تماس بگیرید."
                )
            elif "bot was blocked" in error_str or "bot can't send" in error_str or "Forbidden" in error_str:
                help_text = (
                    "⚠️ <b>ربات نمی‌تواند پیام بفرستد!</b>\n\n"
                    "احتمالاً ربات در گروه نیست یا ادمین نیست.\n"
                    "با ادمین تماس بگیرید."
                )
            else:
                help_text = f"⚠️ خطا در ارسال: <code>{safe_html(error_str)}</code>"

            await update.message.reply_text(
                help_text,
                reply_markup=get_main_keyboard(),
                parse_mode='HTML'
            )
            return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ enter_scenario_description error: {e}")
        await update.message.reply_text("❌ خطای داخلی", reply_markup=get_main_keyboard())
        return MAIN_MENU


# ━━━━━━━━━━━━━━━━━━ بخش کاروان انتقال نیرو ━━━━━━━━━━━━━━━━━━

async def transfer_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """منوی کاروان انتقال نیرو"""
    query = update.callback_query
    if query:
        await query.answer()
    
    user = get_user(update.effective_user.id)
    if not user:
        return MAIN_MENU
    
    tribe = user.tribe
    inventory = get_inventory(tribe.tribe_id)
    
    if not inventory:
        text = f"🔄 <b>کاروان انتقال نیرو</b>\n\n"
        text += "📦 انبار خالی است."
        keyboard = [[InlineKeyboardButton("◀️ بازگشت", callback_data="back_main")]]
    else:
        text = f"🔄 <b>کاروان انتقال نیرو</b>\n\n"
        text += "آیتمی را برای انتقال انتخاب کنید:\n"
        
        keyboard = []
        for inv_item in inventory:
            keyboard.append([InlineKeyboardButton(
                f"{inv_item.item.name} ({inv_item.quantity})",
                callback_data=f"transfer_item_{inv_item.item.item_id}"
            )])
        keyboard.append([InlineKeyboardButton("◀️ بازگشت", callback_data="back_main")])
    
    if query:
        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    else:
        await update.effective_chat.send_message(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    
    return MAIN_MENU


async def transfer_select_quantity(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """انتخاب تعداد برای انتقال"""
    query = update.callback_query
    await query.answer()
    
    item_id = query.data.replace("transfer_item_", "")
    context.user_data['transfer_item_id'] = item_id
    
    item = get_item(item_id)
    
    text = (
        f"🔄 <b>انتقال {item.name}</b>\n\n"
        f"چند عدد می‌خواهید انتقال دهید؟\n"
        f"(عدد را وارد کنید)"
    )
    
    await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup([[
        InlineKeyboardButton("◀️ بازگشت", callback_data="back_transfer")
    ]]), parse_mode='HTML')
    
    return TRANSFER_SELECT_QUANTITY


async def enter_transfer_quantity(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """ورود تعداد برای انتقال"""
    if update.message:
        try:
            quantity = int(update.message.text)
            if quantity <= 0:
                await update.message.reply_text("❌ تعداد باید بیشتر از 0 باشد!")
                return TRANSFER_SELECT_QUANTITY
            
            context.user_data['transfer_quantity'] = quantity
            
            user = get_user(update.effective_user.id)
            tribe = user.tribe
            other_tribes = get_tribes_by_team(tribe.team)
            
            # فیلتر کردن قبایل دیگر
            other_tribes = [t for t in other_tribes if t.id != tribe.id]
            
            if not other_tribes:
                await update.message.reply_text(
                    "❌ هیچ قبیله دیگری در تیم وجود ندارد!",
                    reply_markup=get_main_keyboard()
                )
                return MAIN_MENU
            
            text = "🔄 <b>انتخاب قبیله مقصد</b>\n\n"
            text += "قبیله مقصد را انتخاب کنید:\n"
            
            keyboard = []
            for other_tribe in other_tribes:
                keyboard.append([InlineKeyboardButton(
                    f"{other_tribe.name}",
                    callback_data=f"transfer_to_{other_tribe.tribe_id}"
                )])
            keyboard.append([InlineKeyboardButton("◀️ بازگشت", callback_data="back_main")])
            
            await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
            return MAIN_MENU
            
        except ValueError:
            await update.message.reply_text("❌ لطفاً یک عدد صحیح وارد کنید!")
            return TRANSFER_SELECT_QUANTITY


async def confirm_transfer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تأیید انتقال نیرو"""
    query = update.callback_query
    await query.answer()
    
    to_tribe_id = query.data.replace("transfer_to_", "")
    from_user = get_user(query.from_user.id)
    from_tribe = from_user.tribe
    to_tribe = get_tribe(to_tribe_id)
    
    item_id = context.user_data.get('transfer_item_id')
    quantity = context.user_data.get('transfer_quantity')
    
    item = get_item(item_id)
    
    # بررسی موجودی
    inventory = get_inventory(from_tribe.tribe_id)
    item_in_inv = next((i for i in inventory if i.item.item_id == item_id), None)
    
    if not item_in_inv or item_in_inv.quantity < quantity:
        await query.answer("❌ موجودی ناکافی!")
        return MAIN_MENU
    
    # انجام انتقال
    success = remove_from_inventory(from_tribe.tribe_id, item_id, quantity)
    if success:
        success = add_to_inventory(to_tribe_id, item_id, quantity)
        
        if success:
            text = (
                f"✅ <b>انتقال موفق</b>\n\n"
                f"📦 آیتم: {item.name}\n"
                f"🔢 تعداد: {quantity}\n"
                f"📍 از: {from_tribe.name}\n"
                f"📍 به: {to_tribe.name}"
            )
            
            await _safe_edit_text(query, text, reply_markup=get_main_keyboard())
            
            # اطلاع رسانی به قبیله مقصد
            await send_tribe_notification(
                context,
                to_tribe_id,
                f"📬 <b>دریافت کاروان</b>\n\n"
                f"📦 {quantity}x {item.name}\n"
                f"📍 از: {from_tribe.name}"
            )
            
            logger.info(f"✅ انتقال {quantity}x {item_id} از {from_tribe.name} به {to_tribe.name}")
            return MAIN_MENU
    
    await query.answer("❌ خطا در انتقال!")
    return MAIN_MENU


# ━━━━━━━━━━━━━━━━━━ توابع برگشت ━━━━━━━━━━━━━━━━━━

async def go_back(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """بازگشت به منوی قبلی"""
    query = update.callback_query
    await query.answer()
    
    try:
        menu = query.data.replace("back_", "")
        logger.info(f"🔙 go_back: {menu} | user={query.from_user.id}")
        
        context.user_data.pop('selected_tribe', None)
        
        if menu == "main":
            # اگه ادمین بود، به پنل ادمین برگرد
            if is_admin(query.from_user.id):
                return await _back_to_admin(update, context)
            user = get_user(query.from_user.id)
            if user and user.tribe_id:
                return await main_menu(update, context)
            return await start(update, context)
        elif menu == "team":
            return await start_game(update, context)
        elif menu == "tribe":
            team = context.user_data.get('team')
            if team:
                return await _show_team_tribes(query, context, team)
            return await start_game(update, context)
        elif menu == "shop":
            return await show_shop(update, context)
        elif menu == "transfer":
            return await transfer_menu(update, context)
        elif menu == "forces":
            return await scenario_select_forces(update, context)
        else:
            return await main_menu(update, context)
    except Exception as e:
        logger.exception(f"❌ go_back error: {e}")
        try:
            await query.answer("❌ خطا در بازگشت", show_alert=True)
        except Exception:
            pass
        return MAIN_MENU


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """لغو عملیات"""
    user = update.effective_user
    if user:
        user_scenario_state.pop(user.id, None)

    if update.message:
        await update.message.reply_text(
            "❌ عملیات لغو شد.",
            reply_markup=get_main_keyboard()
        )
    elif update.callback_query:
        await update.callback_query.answer("❌ عملیات لغو شد.", show_alert=True)

    return MAIN_MENU
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 🤖 ربات تلگرام بازی SAGA - بخش سوم (پنل ادمین)
# (این فایل به bot_part1.py و bot_part2.py متصل است)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# ━━━━━━━━━━━━━━━━━━ پنل ادمین ━━━━━━━━━━━━━━━━━━


async def _require_admin(update: Update):
    """بررسی دسترسی ادمین؛ در صورت عدم دسترسی پیام می‌دهد و False برمی‌گرداند."""
    query = update.callback_query
    user = update.effective_user
    user_id = user.id if user else None
    if user_id and is_admin(user_id):
        return True, query
    try:
        if query:
            await query.answer("❌ دسترسی غیرمجاز", show_alert=True)
        elif update.message:
            await update.message.reply_text("❌ دسترسی غیرمجاز")
    except Exception:
        pass
    return False, query

async def _back_to_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """برگشت به پنل ادمین"""
    query = update.callback_query
    if query:
        try:
            await query.answer()
        except Exception:
            pass
        return await admin_panel(update, context)
    else:
        user_id = update.effective_user.id if update.effective_user else None
        if not user_id or not is_admin(user_id):
            return MAIN_MENU
        text = "⚙️ <b>پنل مدیریت</b>\n\nبخش مدیریتی را انتخاب کنید:"
        keyboard = [
            [InlineKeyboardButton("👥 پلیرها", callback_data="admin_players"), InlineKeyboardButton("🏰 قبایل", callback_data="admin_tribes")],
            [InlineKeyboardButton("🛒 بازارچه", callback_data="admin_shop"), InlineKeyboardButton("📦 دارایی‌ها", callback_data="admin_inventory")],
            [InlineKeyboardButton("🕶️ بازار سیاه", callback_data="admin_black_market")],
            [InlineKeyboardButton("💰 معادن", callback_data="admin_income"), InlineKeyboardButton("📜 سناریوها", callback_data="admin_scenarios")],
            [InlineKeyboardButton("📂 دسته‌بندی‌ها", callback_data="admin_categories"), InlineKeyboardButton("👑 ادمین‌ها", callback_data="admin_admins")],
            [InlineKeyboardButton("💬 پیام سراسری", callback_data="admin_broadcast"), InlineKeyboardButton("◀️ بازگشت", callback_data="back_main")]
        ]
        if update.message:
            await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """پنل ادمین"""
    query = update.callback_query

    try:
        if query:
            await query.answer()
            user_id = query.from_user.id
        else:
            user_id = update.effective_user.id

        if not is_admin(user_id):
            if query:
                await query.answer("❌ دسترسی غیرمجاز", show_alert=True)
            elif update.message:
                await update.message.reply_text("❌ دسترسی غیرمجاز")
            return MAIN_MENU

        text = "⚙️ <b>پنل مدیریت</b>\n\nبخش مدیریتی را انتخاب کنید:"

        keyboard = [
            [InlineKeyboardButton("👥 پلیرها", callback_data="admin_players"),
             InlineKeyboardButton("🏰 قبایل", callback_data="admin_tribes")],
            [InlineKeyboardButton("🛒 بازارچه", callback_data="admin_shop"),
             InlineKeyboardButton("📦 دارایی‌ها", callback_data="admin_inventory")],
            [InlineKeyboardButton("🕶️ بازار سیاه", callback_data="admin_black_market")],
            [InlineKeyboardButton("💰 معادن", callback_data="admin_income"),
             InlineKeyboardButton("📜 سناریوها", callback_data="admin_scenarios")],
            [InlineKeyboardButton("📂 دسته‌بندی‌ها", callback_data="admin_categories"),
             InlineKeyboardButton("👑 ادمین‌ها", callback_data="admin_admins")],
            [InlineKeyboardButton("💬 پیام سراسری", callback_data="admin_broadcast"),
             InlineKeyboardButton("◀️ بازگشت", callback_data="back_main")]
        ]

        markup = InlineKeyboardMarkup(keyboard)

        if query:
            await _safe_edit_text(query, text, reply_markup=markup, parse_mode='HTML')
        elif update.message:
            await update.message.reply_text(text, reply_markup=markup, parse_mode='HTML')

        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ admin_panel error: {e}")
        return MAIN_MENU




def _build_team_select_keyboard(callback_prefix: str, back_callback: str = "admin_panel"):
    keyboard = [
        [InlineKeyboardButton("🐺 گرگینه", callback_data=f"{callback_prefix}_team_گرگینه")],
        [InlineKeyboardButton("🧛 خون‌آشام", callback_data=f"{callback_prefix}_team_خون‌آشام")],
        [InlineKeyboardButton("👤 انسان", callback_data=f"{callback_prefix}_team_انسان")],
        [InlineKeyboardButton("◀️ بازگشت به پنل", callback_data=back_callback)]
    ]
    return InlineKeyboardMarkup(keyboard)


def _parse_team_page(data: str):
    # expects ..._team_{team} or ..._team_{team}_page_{n}
    team = None
    page = 0
    if "_team_" in (data or ""):
        after = data.split("_team_", 1)[1]
        if "_page_" in after:
            team_part, page_part = after.rsplit("_page_", 1)
            team = team_part
            try:
                page = int(page_part)
            except ValueError:
                page = 0
        else:
            team = after
    return team, page

def _admin_parse_page(data: str, prefix: str) -> int:
    if data and data.startswith(prefix):
        raw = data.replace(prefix, "", 1)
        try:
            return int(raw)
        except ValueError:
            return 0
    return 0


def _admin_paginate(items, page: int, per_page: int = 10):
    total = len(items)
    total_pages = (total + per_page - 1) // per_page
    if total_pages <= 0:
        total_pages = 1
        page = 0
    if page < 0:
        page = 0
    if page >= total_pages:
        page = total_pages - 1
    start = page * per_page
    end = start + per_page
    return items[start:end], page, total_pages, total, start


def _admin_build_keyboard(buttons, page: int, total_pages: int, page_prefix: str, back_callback: str, back_text: str = "◀️ بازگشت"):
    keyboard = []
    row = []
    for btn in buttons:
        row.append(btn)
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)

    if total_pages > 1:
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton("⬅️ قبلی", callback_data=f"{page_prefix}{page-1}"))
        nav.append(InlineKeyboardButton(f"📄 {page+1}/{total_pages}", callback_data="admin_noop"))
        if page < total_pages - 1:
            nav.append(InlineKeyboardButton("بعدی ➡️", callback_data=f"{page_prefix}{page+1}"))
        keyboard.append(nav)

    keyboard.append([InlineKeyboardButton(back_text, callback_data=back_callback)])
    return InlineKeyboardMarkup(keyboard)

async def admin_manage_tribes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    if query:
        await query.answer()
    try:
        data = query.data if query else ""

        if "_team_" not in data:
            text = "🏰 <b>مدیریت قبایل</b>\n\n<blockquote>لطفاً ابتدا یک تیم را انتخاب کنید:</blockquote>"
            await _safe_edit_text(query, text, reply_markup=_build_team_select_keyboard("admin_tribes"), parse_mode='HTML')
            return MAIN_MENU

        team, page = _parse_team_page(data)
        tribes = get_all_tribes() or []
        tribes = [t for t in tribes if getattr(t, 'team', None) == team]
        page_items, page, total_pages, total, start_idx = _admin_paginate(tribes, page, 10)

        text = f"🏰 <b>قبایل - تیم {safe_html(team)}</b>\n"
        if total_pages > 1:
            text += f"📄 صفحه {page + 1} از {total_pages}\n"
        text += f"📊 تعداد کل: {total}\n\n"
        if not page_items:
            text += "<blockquote>قبیله‌ای برای این تیم یافت نشد.</blockquote>\n"

        buttons = []
        for idx, t in enumerate(page_items, start=start_idx + 1):
            members = get_tribe_members(t.tribe_id)
            lock_icon = "🔒" if getattr(t, 'is_locked', False) else "🔓"
            text += "<blockquote>"
            text += f"<b>{idx}. {safe_html(t.name)}</b>\n"
            text += f"🆔 <code>{safe_html(t.tribe_id)}</code>\n"
            text += f"👥 {len(members)} | 💰 {t.budget:,.0f} | {lock_icon}\n"
            text += "</blockquote>\n"
            buttons.append(InlineKeyboardButton(f"{idx}. {t.name[:14]}", callback_data=f"admin_tribe_full_{t.tribe_id}"))

        keyboard = []
        row = []
        for btn in buttons:
            row.append(btn)
            if len(row) == 2:
                keyboard.append(row); row = []
        if row:
            keyboard.append(row)
        if total_pages > 1:
            nav = []
            if page > 0:
                nav.append(InlineKeyboardButton("⬅️ قبلی", callback_data=f"admin_tribes_team_{team}_page_{page-1}"))
            nav.append(InlineKeyboardButton(f"📄 {page+1}/{total_pages}", callback_data="admin_noop"))
            if page < total_pages - 1:
                nav.append(InlineKeyboardButton("بعدی ➡️", callback_data=f"admin_tribes_team_{team}_page_{page+1}"))
            keyboard.append(nav)
        keyboard.append([InlineKeyboardButton("➕ ایجاد قبیله جدید", callback_data="admin_create_tribe")])
        keyboard.append([InlineKeyboardButton("◀️ بازگشت به انتخاب تیم", callback_data="admin_tribes")])

        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ admin_manage_tribes error: {e}")
        return MAIN_MENU


async def _show_tribe_details(query, tribe_id: str):
    """نمایش جزئیات قبیله (کمکی برای admin_tribe_details و lock/unlock)"""
    tribe = get_tribe(tribe_id)
    
    if not tribe:
        await query.answer("❌ قبیله یافت نشد!", show_alert=True)
        return
    
    members = get_tribe_members(tribe_id)
    lock_status = "🔒 قفل" if tribe.is_locked else "🔓 باز"
    
    text = (
        f"🏰 <b>جزئیات قبیله</b>\n\n"
        f"📛 نام: {safe_html(tribe.name)}\n"
        f"🆔 شناسه: {safe_html(tribe.tribe_id)}\n"
        f"👥 تیم: {safe_html(tribe.team)}\n"
        f"💰 بودجه: {tribe.budget:,.0f} سکه\n"
        f"👤 اعضا: {len(members)}\n"
        f"🔐 وضعیت: {lock_status}\n"
    )
    
    keyboard = [
        [
            InlineKeyboardButton("✏️ تغییر نام", callback_data=f"admin_rename_tribe_{tribe_id}"),
            InlineKeyboardButton("💰 تنظیم بودجه", callback_data=f"admin_set_budget_{tribe_id}")
        ],
    ]
    
    if tribe.is_locked:
        keyboard.append([InlineKeyboardButton("🔓 باز کردن قفل", callback_data=f"admin_unlock_tribe_{tribe_id}")])
    else:
        keyboard.append([InlineKeyboardButton("🔒 قفل کردن", callback_data=f"admin_lock_tribe_{tribe_id}")])
    
    if tribe.is_locked:
        keyboard.append([InlineKeyboardButton("🔑 تولید کد دعوت", callback_data=f"admin_gen_invite_{tribe_id}")])
        keyboard.append([InlineKeyboardButton("📋 لیست کدهای فعال", callback_data=f"admin_list_invites_{tribe_id}")])
    
    keyboard.append([
        InlineKeyboardButton("🗑️ حذف", callback_data=f"admin_delete_tribe_confirm_{tribe_id}"),
        InlineKeyboardButton("◀️ بازگشت", callback_data="admin_tribes")
    ])
    
    await _safe_edit_text(query, 
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='HTML'
    )


async def admin_tribe_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    """جزئیات قبیله"""
    query = update.callback_query
    await query.answer()
    logger.info(f"📥 admin_tribe_details: {query.data}")
    
    try:
        tribe_id = query.data.replace("admin_tribe_full_", "")
        await _show_tribe_details(query, tribe_id)
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ admin_tribe_details error: {e}")
        await query.answer("❌ خطا", show_alert=True)
        return MAIN_MENU


async def admin_lock_tribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    
    try:
        tribe_id = query.data.replace("admin_lock_tribe_", "")
        if lock_tribe(tribe_id):
            await query.answer("🔒 قبیله قفل شد", show_alert=True)
            await _show_tribe_details(query, tribe_id)
        else:
            await query.answer("❌ خطا در قفل کردن", show_alert=True)
        return await _back_to_admin(update, context)
    except Exception as e:
        logger.exception(f"❌ admin_lock_tribe error: {e}")
        await query.answer("❌ خطای داخلی", show_alert=True)
        return await _back_to_admin(update, context)


async def admin_unlock_tribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    
    try:
        tribe_id = query.data.replace("admin_unlock_tribe_", "")
        if unlock_tribe(tribe_id):
            await query.answer("🔓 قبیله باز شد", show_alert=True)
            await _show_tribe_details(query, tribe_id)
        else:
            await query.answer("❌ خطا در باز کردن", show_alert=True)
        return await _back_to_admin(update, context)
    except Exception as e:
        logger.exception(f"❌ admin_unlock_tribe error: {e}")
        await query.answer("❌ خطای داخلی", show_alert=True)
        return await _back_to_admin(update, context)


async def admin_gen_invite(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    
    try:
        tribe_id = query.data.replace("admin_gen_invite_", "")
        tribe = get_tribe(tribe_id)
        
        context.user_data['invite_tribe_id'] = tribe_id
        
        keyboard = [
            [InlineKeyboardButton("⏰ ۲۴ ساعت", callback_data=f"admin_invite_expiry_{tribe_id}_24")],
            [InlineKeyboardButton("⏰ ۷ روز", callback_data=f"admin_invite_expiry_{tribe_id}_168")],
            [InlineKeyboardButton("♾️ بدون انقضا", callback_data=f"admin_invite_expiry_{tribe_id}_0")],
            [InlineKeyboardButton("◀️ بازگشت", callback_data=f"admin_tribe_full_{tribe_id}")],
        ]
        
        await _safe_edit_text(query, 
            f"🔑 <b>تولید کد دعوت</b>\n\n"
            f"🏰 قبیله: {safe_html(tribe.name)}\n\n"
            f"کد چند ساعت معتبر باشد؟",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='HTML'
        )
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ admin_gen_invite error: {e}")
        return MAIN_MENU


async def admin_invite_expiry(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تولید کد دعوت و نمایش آن"""
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    if query:
        await query.answer()

    try:
        raw = query.data.replace("admin_invite_expiry_", "")
        parts = raw.rsplit("_", 1)
        tribe_id = parts[0]
        hours = int(parts[1])

        expires_hours = hours if hours > 0 else None
        code = generate_invite_code(tribe_id, expires_hours)

        if code:
            tribe = get_tribe(tribe_id)
            expiry_text = f"{hours} ساعت" if hours > 0 else "بدون انقضا"

            text = (
                "✅ <b>کد دعوت تولید شد</b>\n\n"
                f"🏰 قبیله: {safe_html(tribe.name if tribe else tribe_id)}\n"
                f"🔑 کد: <code>{safe_html(code)}</code>\n"
                f"⏰ اعتبار: {expiry_text}\n\n"
                "این کد را به بازیکن مورد نظر بدهید."
            )
            keyboard = [[InlineKeyboardButton("◀️ بازگشت به قبیله", callback_data=f"admin_tribe_full_{tribe_id}")]]
            # نمایش واضح کد (بدون برگشت به پنل ادمین)
            await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
            logger.info(f"🔑 کد {code} برای {tribe_id} تولید شد")
            return MAIN_MENU
        else:
            if query:
                await query.answer("❌ خطا در تولید کد", show_alert=True)
            return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ admin_invite_expiry error: {e}")
        return MAIN_MENU


async def admin_list_invites(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    
    try:
        tribe_id = query.data.replace("admin_list_invites_", "")
        tribe = get_tribe(tribe_id)
        codes = get_active_invite_codes(tribe_id)
        
        if not codes:
            text = f"📋 <b>کدهای فعال {safe_html(tribe.name)}</b>\n\nهیچ کد فعالی وجود ندارد."
            keyboard = [[InlineKeyboardButton("◀️ بازگشت", callback_data=f"admin_tribe_full_{tribe_id}")]]
        else:
            text = f"📋 <b>کدهای فعال {safe_html(tribe.name)}</b>\n\n"
            keyboard = []
            for inv in codes:
                expiry = inv.expires_at.strftime('%Y-%m-%d %H:%M') if inv.expires_at else 'بدون انقضا'
                text += f"• <code>{safe_html(inv.code)}</code> — انقضا: {expiry}\n"
                keyboard.append([InlineKeyboardButton(
                    f"🗑️ حذف {inv.code}",
                    callback_data=f"admin_delete_invite_{inv.code}"
                )])
            keyboard.append([InlineKeyboardButton("◀️ بازگشت", callback_data=f"admin_tribe_full_{tribe_id}")])
        
        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ admin_list_invites error: {e}")
        return MAIN_MENU


async def admin_delete_invite(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    
    try:
        code = query.data.replace("admin_delete_invite_", "")
        if delete_invite_code(code):
            await query.answer(f"🗑️ کد {code} حذف شد", show_alert=True)
        else:
            await query.answer("❌ خطا", show_alert=True)
        return await _back_to_admin(update, context)
    except Exception as e:
        logger.exception(f"❌ admin_delete_invite error: {e}")
        return await _back_to_admin(update, context)


async def admin_rename_tribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    tribe_id = query.data.replace("admin_rename_tribe_", "")
    context.user_data['admin_tribe_id'] = tribe_id
    await _safe_edit_text(query, 
        "✏️ نام جدید قبیله را وارد کنید:",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data=f"admin_tribe_full_{tribe_id}")]])
    )
    return ADMIN_ENTERING_TRIBE_NAME


async def process_rename_tribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    if not update.message:
        return ADMIN_ENTERING_TRIBE_NAME
    tribe_id = context.user_data.get('admin_tribe_id')
    new_name = update.message.text.strip()
    if not tribe_id or not new_name:
        await update.message.reply_text("❌ ورودی نامعتبر.", reply_markup=get_main_keyboard())
        return await _back_to_admin(update, context)
    ok = update_tribe_name(tribe_id, new_name)
    context.user_data.pop('admin_tribe_id', None)
    if ok:
        await update.message.reply_text(
            f"✅ نام قبیله به {new_name} تغییر کرد.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت به قبایل", callback_data="admin_tribes")]])
        )
    else:
        await update.message.reply_text("❌ خطا در تغییر نام.", reply_markup=get_main_keyboard())
    return await _back_to_admin(update, context)


async def admin_set_budget(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    tribe_id = query.data.replace("admin_set_budget_", "")
    context.user_data['admin_tribe_id'] = tribe_id
    await _safe_edit_text(query, 
        "💰 مبلغ بودجه را وارد کنید (+برای اضافه، -برای کم کردن، یا عدد برای set):",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data=f"admin_tribe_full_{tribe_id}")]])
    )
    return ADMIN_ENTERING_BUDGET


async def process_set_budget(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    if not update.message:
        return ADMIN_ENTERING_BUDGET
    tribe_id = context.user_data.get('admin_tribe_id')
    txt = update.message.text.strip().replace(',', '')
    try:
        if txt.startswith('+'):
            amount = float(txt[1:])
            ok = update_tribe_budget(tribe_id, amount, "add")
        elif txt.startswith('-'):
            amount = float(txt[1:])
            ok = update_tribe_budget(tribe_id, amount, "remove")
        else:
            amount = float(txt)
            ok = update_tribe_budget(tribe_id, amount, "set")
    except ValueError:
        await update.message.reply_text("❌ عدد نامعتبر. دوباره وارد کنید.")
        return ADMIN_ENTERING_BUDGET
    context.user_data.pop('admin_tribe_id', None)
    await update.message.reply_text(
        "✅ بودجه به‌روز شد." if ok else "❌ خطا در به‌روزرسانی بودجه.",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت به قبایل", callback_data="admin_tribes")]])
    )
    return await _back_to_admin(update, context)


async def admin_create_tribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    context.user_data['admin_new_tribe'] = {}
    keyboard = [
        [InlineKeyboardButton("🐺 گرگینه", callback_data="admin_create_tribe_team_گرگینه")],
        [InlineKeyboardButton("🧛 خونآشام", callback_data="admin_create_tribe_team_خونآشام")],
        [InlineKeyboardButton("👤 انسان", callback_data="admin_create_tribe_team_انسان")],
        [InlineKeyboardButton("◀️ بازگشت", callback_data="admin_tribes")]
    ]
    await _safe_edit_text(query, "تیم قبیله جدید را انتخاب کنید:", reply_markup=InlineKeyboardMarkup(keyboard))
    return MAIN_MENU


async def admin_create_tribe_team(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    team = query.data.replace("admin_create_tribe_team_", "")
    context.user_data.setdefault('admin_new_tribe', {})['team'] = team
    await _safe_edit_text(query, 
        f"تیم: {team}\nنام قبیله جدید را وارد کنید:",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data="admin_tribes")]])
    )
    return ADMIN_ENTERING_TRIBE_NAME


async def process_create_tribe_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    if not update.message:
        return ADMIN_ENTERING_TRIBE_NAME
    name = update.message.text.strip()
    data = context.user_data.setdefault('admin_new_tribe', {})
    # اگر در حالت rename هستیم، process_rename_tribe باید صدا بخورد - اما state مشترک است
    if context.user_data.get('admin_tribe_id'):
        return await process_rename_tribe(update, context)
    data['name'] = name
    keyboard = [
        [InlineKeyboardButton("عمومی", callback_data="admin_create_tribe_private_no"),
         InlineKeyboardButton("خصوصی", callback_data="admin_create_tribe_private_yes")],
        [InlineKeyboardButton("◀️ بازگشت", callback_data="admin_tribes")]
    ]
    await update.message.reply_text("نوع قبیله را انتخاب کنید:", reply_markup=InlineKeyboardMarkup(keyboard))
    return ADMIN_ENTERING_TRIBE_PRIVATE


async def admin_create_tribe_private(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    is_private = query.data.endswith('_yes')
    data = context.user_data.get('admin_new_tribe', {})
    team = data.get('team')
    name = data.get('name')
    if not team or not name:
        await _safe_edit_text(query, "❌ اطلاعات ناقص است.", reply_markup=get_main_keyboard())
        return await _back_to_admin(update, context)
    slug = ''.join(c.lower() if c.isalnum() else '_' for c in name).strip('_')[:30] or 'tribe'
    tribe_id = f"{slug}_{int(datetime.now().timestamp())}"
    tribe = create_tribe(tribe_id, name, team, is_private=is_private)
    context.user_data.pop('admin_new_tribe', None)
    if tribe:
        await _safe_edit_text(query, 
            f"✅ قبیله {name} ساخته شد.\nشناسه: {tribe_id}",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت به قبایل", callback_data="admin_tribes")]])
        )
    else:
        await _safe_edit_text(query, "❌ خطا در ساخت قبیله.", reply_markup=get_main_keyboard())
    return await _back_to_admin(update, context)


async def admin_delete_tribe_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    tribe_id = query.data.replace("admin_delete_tribe_confirm_", "")
    tribe = get_tribe(tribe_id)
    if not tribe:
        await query.answer("❌ قبیله یافت نشد!", show_alert=True)
        return MAIN_MENU
    members = get_tribe_members(tribe_id)
    if members:
        await query.answer("❌ قبیله عضو دارد و قابل حذف نیست.", show_alert=True)
        return MAIN_MENU
    keyboard = [
        [InlineKeyboardButton("✅ بله، حذف شود", callback_data=f"admin_delete_tribe_execute_{tribe_id}")],
        [InlineKeyboardButton("❌ لغو", callback_data=f"admin_tribe_full_{tribe_id}")]
    ]
    await _safe_edit_text(query, f"🗑️ حذف قبیله {tribe.name}؟", reply_markup=InlineKeyboardMarkup(keyboard))
    return MAIN_MENU


async def admin_delete_tribe_execute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    tribe_id = query.data.replace("admin_delete_tribe_execute_", "")
    tribe = get_tribe(tribe_id)
    if tribe and get_tribe_members(tribe_id):
        await query.answer("❌ قبیله عضو دارد.", show_alert=True)
        return await _back_to_admin(update, context)
    ok = delete_tribe(tribe_id)
    await _safe_edit_text(query, 
        "✅ قبیله حذف شد." if ok else "❌ خطا در حذف قبیله.",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت به قبایل", callback_data="admin_tribes")]])
    )
    return await _back_to_admin(update, context)


# ━━━━━━━━━━━━━ مدیریت بازارچه ━━━━━━━━━━━━

async def admin_manage_shop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    if query:
        await query.answer()
    try:
        data = query.data if query else ""

        if "_team_" not in data:
            text = "🛒 <b>مدیریت بازارچه</b>\n\n<blockquote>لطفاً ابتدا یک تیم را انتخاب کنید:</blockquote>"
            await _safe_edit_text(query, text, reply_markup=_build_team_select_keyboard("admin_shop"), parse_mode='HTML')
            return MAIN_MENU

        team, page = _parse_team_page(data)
        all_items = get_all_shop_items() or []
        items = [i for i in all_items if getattr(i, 'team', None) == team]
        page_items, page, total_pages, total, start_idx = _admin_paginate(items, page, 10)

        text = f"🛒 <b>بازارچه - تیم {safe_html(team)}</b>\n"
        if total_pages > 1:
            text += f"📄 صفحه {page + 1} از {total_pages}\n"
        text += f"📊 تعداد آیتم‌ها: {total}\n\n"
        if not page_items:
            text += "<blockquote>آیتمی برای این تیم یافت نشد.</blockquote>\n"

        buttons = []
        for idx, item in enumerate(page_items, start=start_idx + 1):
            text += "<blockquote>"
            text += f"<b>{idx}. {safe_html(item.name)}</b> — {item.price:,.0f} سکه\n"
            text += f"📦 {safe_html(getattr(item,'category','-'))}"
            sub = getattr(item, 'subcategory', None)
            if sub:
                text += f" | {safe_html(sub)}"
            if getattr(item, 'category', None) == "نیرو":
                text += f"\n⚡ قدرت: {getattr(item,'power',0) or 0}"
            text += "\n</blockquote>\n"
            buttons.append(InlineKeyboardButton(f"{idx}", callback_data=f"admin_item_{item.item_id}"))

        keyboard = []
        row = []
        for btn in buttons:
            row.append(btn)
            if len(row) == 2:
                keyboard.append(row); row = []
        if row:
            keyboard.append(row)
        if total_pages > 1:
            nav = []
            if page > 0:
                nav.append(InlineKeyboardButton("⬅️ قبلی", callback_data=f"admin_shop_team_{team}_page_{page-1}"))
            nav.append(InlineKeyboardButton(f"📄 {page+1}/{total_pages}", callback_data="admin_noop"))
            if page < total_pages - 1:
                nav.append(InlineKeyboardButton("بعدی ➡️", callback_data=f"admin_shop_team_{team}_page_{page+1}"))
            keyboard.append(nav)
        keyboard.append([InlineKeyboardButton("➕ افزودن آیتم", callback_data="admin_add_item")])
        keyboard.append([InlineKeyboardButton("◀️ بازگشت به انتخاب تیم", callback_data="admin_shop")])

        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ admin_manage_shop error: {e}")
        return MAIN_MENU


async def admin_item_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    item_id = query.data.replace("admin_item_", "")
    item = get_item(item_id)
    if not item:
        await query.answer("❌ آیتم یافت نشد!", show_alert=True)
        return MAIN_MENU
    text = (
        f"📦 <b>جزئیات آیتم</b>\n\n"
        f"ID: {item.item_id}\n"
        f"نام: {item.name}\n"
        f"تیم: {item.team}\n"
        f"دسته: {item.category}\n"
        f"قیمت: {item.price:,.0f}\n"
        f"توضیح: {item.description or '-'}\n"
    )
    keyboard = [
        [InlineKeyboardButton("💰 تغییر قیمت", callback_data=f"admin_change_price_{item.item_id}")],
        [InlineKeyboardButton("🗑️ حذف", callback_data=f"admin_delete_item_confirm_{item.item_id}")],
        [InlineKeyboardButton("◀️ بازگشت", callback_data="admin_shop")]
    ]
    await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    return MAIN_MENU


async def admin_add_item(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    context.user_data['admin_new_item'] = {}
    keyboard = [
        [InlineKeyboardButton("🐺 گرگینه", callback_data="admin_add_item_team_گرگینه")],
        [InlineKeyboardButton("🧛 خونآشام", callback_data="admin_add_item_team_خونآشام")],
        [InlineKeyboardButton("👤 انسان", callback_data="admin_add_item_team_انسان")],
        [InlineKeyboardButton("◀️ بازگشت", callback_data="admin_shop")]
    ]
    await _safe_edit_text(query, "تیم آیتم را انتخاب کنید:", reply_markup=InlineKeyboardMarkup(keyboard))
    return MAIN_MENU


async def admin_add_item_team(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    team = query.data.replace("admin_add_item_team_", "")
    context.user_data.setdefault('admin_new_item', {})['team'] = team
    await _safe_edit_text(query, "item_id را وارد کنید (انگلیسی، یکتا):",
                                  reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data="admin_shop")]]))
    return ADMIN_ENTERING_ITEM_ID


async def process_add_item_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    if not update.message:
        return ADMIN_ENTERING_ITEM_ID
    context.user_data.setdefault('admin_new_item', {})['item_id'] = update.message.text.strip()
    await update.message.reply_text("نام آیتم را وارد کنید:")
    return ADMIN_ENTERING_ITEM_NAME


async def process_add_item_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    if not update.message:
        return ADMIN_ENTERING_ITEM_NAME
    context.user_data.setdefault('admin_new_item', {})['name'] = update.message.text.strip()
    await update.message.reply_text("دسته آیتم را وارد کنید (مثلاً سلاح/زره/مصرفی/نیرو):")
    return ADMIN_ENTERING_ITEM_CATEGORY


async def process_add_item_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    if not update.message:
        return ADMIN_ENTERING_ITEM_CATEGORY
    context.user_data.setdefault('admin_new_item', {})['category'] = update.message.text.strip()
    await update.message.reply_text("قیمت آیتم را وارد کنید (عدد):")
    return ADMIN_ENTERING_ITEM_PRICE


async def process_add_item_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    if not update.message:
        return ADMIN_ENTERING_ITEM_PRICE
    try:
        price = float(update.message.text.strip().replace(',', ''))
    except ValueError:
        await update.message.reply_text("❌ عدد نامعتبر. دوباره وارد کنید:")
        return ADMIN_ENTERING_ITEM_PRICE
    context.user_data.setdefault('admin_new_item', {})['price'] = price
    await update.message.reply_text("توضیح آیتم را وارد کنید:")
    return ADMIN_ENTERING_ITEM_DESC


async def process_add_item_desc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    if not update.message:
        return ADMIN_ENTERING_ITEM_DESC
    data = context.user_data.setdefault('admin_new_item', {})
    data['description'] = update.message.text.strip()
    ok = add_shop_item(
        data.get('item_id'), data.get('name'), data.get('team'),
        data.get('category'), data.get('price'), data.get('description')
    )
    context.user_data.pop('admin_new_item', None)
    await update.message.reply_text(
        "✅ آیتم اضافه شد." if ok else "❌ خطا در افزودن آیتم (ممکن است item_id تکراری باشد).",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت به بازارچه", callback_data="admin_shop")]])
    )
    return await _back_to_admin(update, context)


async def admin_change_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    item_id = query.data.replace("admin_change_price_", "")
    context.user_data['admin_item_id'] = item_id
    await _safe_edit_text(query, 
        "💰 قیمت جدید را وارد کنید:",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data=f"admin_item_{item_id}")]])
    )
    return ADMIN_ENTERING_PRICE


async def process_change_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    if not update.message:
        return ADMIN_ENTERING_PRICE
    item_id = context.user_data.get('admin_item_id')
    try:
        new_price = float(update.message.text.strip().replace(',', ''))
    except ValueError:
        await update.message.reply_text("❌ عدد نامعتبر. دوباره وارد کنید:")
        return ADMIN_ENTERING_PRICE
    ok = update_shop_item_price(item_id, new_price)
    context.user_data.pop('admin_item_id', None)
    await update.message.reply_text(
        "✅ قیمت تغییر کرد." if ok else "❌ خطا در تغییر قیمت.",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت به بازارچه", callback_data="admin_shop")]])
    )
    return await _back_to_admin(update, context)


async def admin_delete_item_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    item_id = query.data.replace("admin_delete_item_confirm_", "")
    if is_item_in_inventory(item_id):
        await query.answer("❌ این آیتم در انبار قبیله‌ها استفاده شده و قابل حذف نیست.", show_alert=True)
        return MAIN_MENU
    keyboard = [
        [InlineKeyboardButton("✅ بله، حذف شود", callback_data=f"admin_delete_item_execute_{item_id}")],
        [InlineKeyboardButton("❌ لغو", callback_data=f"admin_item_{item_id}")]
    ]
    await _safe_edit_text(query, "🗑️ حذف این آیتم؟", reply_markup=InlineKeyboardMarkup(keyboard))
    return MAIN_MENU


async def admin_delete_item_execute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    item_id = query.data.replace("admin_delete_item_execute_", "")
    if is_item_in_inventory(item_id):
        await query.answer("❌ آیتم در انبار استفاده شده است.", show_alert=True)
        return await _back_to_admin(update, context)
    ok = delete_shop_item(item_id)
    await _safe_edit_text(query, 
        "✅ آیتم حذف شد." if ok else "❌ خطا در حذف آیتم.",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت به بازارچه", callback_data="admin_shop")]])
    )
    return await _back_to_admin(update, context)


# ━━━━━━━━━━━━━ مدیریت معادن ━━━━━━━━━━━━

async def admin_manage_income(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    if query:
        await query.answer()
    try:
        from database import get_all_income_sources
        data = query.data if query else ""

        if "_team_" not in data:
            text = "💎 <b>مدیریت معادن / منابع درآمد</b>\n\n<blockquote>لطفاً ابتدا یک تیم را انتخاب کنید:</blockquote>"
            await _safe_edit_text(query, text, reply_markup=_build_team_select_keyboard("admin_income"), parse_mode='HTML')
            return MAIN_MENU

        team, page = _parse_team_page(data)
        all_sources = get_all_income_sources() or []
        sources = [s for s in all_sources if getattr(s, 'tribe', None) and getattr(s.tribe, 'team', None) == team]
        page_items, page, total_pages, total, start_idx = _admin_paginate(sources, page, 10)

        text = f"💎 <b>معادن - تیم {safe_html(team)}</b>\n"
        if total_pages > 1:
            text += f"📄 صفحه {page + 1} از {total_pages}\n"
        text += f"📊 تعداد کل: {total}\n\n"
        if not page_items:
            text += "<blockquote>معدنی برای این تیم یافت نشد.</blockquote>\n"

        for idx, src in enumerate(page_items, start=start_idx + 1):
            tribe_name = src.tribe.name if getattr(src, 'tribe', None) else str(getattr(src, 'tribe_id', '-'))
            text += "<blockquote>"
            text += f"<b>{idx}. {safe_html(getattr(src,'source_name','-'))}</b>\n"
            text += f"🏰 {safe_html(tribe_name)} | 💰 {getattr(src,'base_income',0):,.0f}/روز\n"
            text += "</blockquote>\n"

        keyboard = []
        if total_pages > 1:
            nav = []
            if page > 0:
                nav.append(InlineKeyboardButton("⬅️ قبلی", callback_data=f"admin_income_team_{team}_page_{page-1}"))
            nav.append(InlineKeyboardButton(f"📄 {page+1}/{total_pages}", callback_data="admin_noop"))
            if page < total_pages - 1:
                nav.append(InlineKeyboardButton("بعدی ➡️", callback_data=f"admin_income_team_{team}_page_{page+1}"))
            keyboard.append(nav)
        keyboard.append([InlineKeyboardButton("📤 ارسال درآمد روزانه به همه", callback_data="admin_send_income_all")])
        keyboard.append([InlineKeyboardButton("◀️ بازگشت به انتخاب تیم", callback_data="admin_income")])

        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ admin_manage_income error: {e}")
        if query:
            await query.answer("❌ خطا", show_alert=True)
        return MAIN_MENU


async def admin_send_income_all(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """ارسال درآمد روزانه به همه قبایل"""
    query = update.callback_query
    await query.answer()
    logger.info(f"📥 admin_send_income_all | user={query.from_user.id}")
    
    if not is_admin(query.from_user.id):
        await query.answer("❌ دسترسی غیرمجاز", show_alert=True)
        return MAIN_MENU
    
    try:
        from database import get_all_tribes, claim_daily_income, get_tribe_members
        
        tribes = get_all_tribes()
        total_sent = 0
        success_count = 0
        failed_count = 0
        
        for tribe in tribes:
            income = claim_daily_income(tribe.tribe_id)
            if income > 0:
                total_sent += income
                success_count += 1
                
                members = get_tribe_members(tribe.tribe_id)
                for member in members:
                    try:
                        await context.bot.send_message(
                            member.user_id,
                            f"💰 <b>درآمد روزانه</b>\n\n"
                            f"⏰ ۲۴ ساعت از روز بازی گذشت.\n"
                            f"🏦 درآمد شما به بانک قبیله اضافه شد.\n\n"
                            f"💵 مبلغ: {income:,.0f} سکه\n"
                            f"🏦 بودجه جدید: {tribe.budget:,.0f} سکه",
                            parse_mode='HTML'
                        )
                    except Exception as e:
                        logger.warning(f"⚠️ ارسال به {member.user_id} ناموفق: {e}")
            else:
                failed_count += 1
        
        await _safe_edit_text(query, 
            f"✅ <b>ارسال درآمد انجام شد</b>\n\n"
            f"🏰 قبایل موفق: {success_count}\n"
            f"❌ قبایل بدون معدن: {failed_count}\n"
            f"💰 مجموع ارسال: {total_sent:,.0f} سکه",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("◀️ بازگشت", callback_data="admin_income")
            ]]),
            parse_mode='HTML'
        )
        logger.info(f"✅ درآمد روزانه ارسال شد: {success_count} قبیله، {total_sent} سکه")
        return await _back_to_admin(update, context)
    except Exception as e:
        logger.exception(f"❌ admin_send_income_all error: {e}")
        await query.answer("❌ خطا", show_alert=True)
        return await _back_to_admin(update, context)


async def admin_income_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    source_id = int(query.data.replace("admin_income_detail_", ""))
    source = get_income_source_by_id(source_id)
    if not source:
        await query.answer("❌ منبع یافت نشد!", show_alert=True)
        return MAIN_MENU
    tribe = source.tribe
    text = (
        f"💎 <b>جزئیات منبع درآمد</b>\n\n"
        f"قبیله: {tribe.name if tribe else '?'}\n"
        f"نام: {source.source_name}\n"
        f"سطح: {source.level}\n"
        f"درآمد پایه: {source.base_income:,.0f}\n"
        f"آخرین دریافت: {source.last_claimed}\n"
    )
    keyboard = [
        [InlineKeyboardButton("⬆️ ارتقا", callback_data=f"admin_upgrade_income_{source.id}")],
        [InlineKeyboardButton("🗑️ حذف", callback_data=f"admin_delete_income_confirm_{source.id}")],
        [InlineKeyboardButton("◀️ بازگشت", callback_data="admin_income")]
    ]
    await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    return MAIN_MENU


async def admin_upgrade_income(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    source_id = int(query.data.replace("admin_upgrade_income_", ""))
    source = get_income_source_by_id(source_id)
    if not source or not source.tribe:
        await query.answer("❌ منبع یافت نشد!", show_alert=True)
        return await _back_to_admin(update, context)
    ok = upgrade_income_source(source.tribe.tribe_id, source_id)
    await _safe_edit_text(query, 
        "✅ منبع ارتقا یافت." if ok else "❌ خطا در ارتقا.",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data=f"admin_income_detail_{source_id}")]])
    )
    return await _back_to_admin(update, context)


async def admin_delete_income_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    source_id = int(query.data.replace("admin_delete_income_confirm_", ""))
    keyboard = [
        [InlineKeyboardButton("✅ بله، حذف شود", callback_data=f"admin_delete_income_execute_{source_id}")],
        [InlineKeyboardButton("❌ لغو", callback_data=f"admin_income_detail_{source_id}")]
    ]
    await _safe_edit_text(query, "🗑️ حذف این منبع درآمد؟", reply_markup=InlineKeyboardMarkup(keyboard))
    return MAIN_MENU


async def admin_delete_income_execute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    source_id = int(query.data.replace("admin_delete_income_execute_", ""))
    ok = delete_income_source(source_id)
    await _safe_edit_text(query, 
        "✅ منبع حذف شد." if ok else "❌ خطا در حذف.",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت به معادن", callback_data="admin_income")]])
    )
    return await _back_to_admin(update, context)


# ━━━━━━━━━━━━━ مدیریت ادمین‌ها ━━━━━━━━━━━━

async def admin_manage_admins(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    if query:
        await query.answer()
    try:
        data = query.data if query else ""
        page = _admin_parse_page(data, "admin_admins_page_")
        users = get_all_users() or []
        env_admins = set(ADMIN_IDS)
        db_admins = [u for u in users if getattr(u, 'is_admin', False) and u.user_id not in env_admins]
        # show env admins in text (small), paginate DB admins
        page_items, page, total_pages, total, start_idx = _admin_paginate(db_admins, page, 10)

        text = "👑 <b>مدیریت ادمین‌ها</b>\n"
        text += f"📊 ادمین‌های DB: {total}\n"
        if total_pages > 1:
            text += f"📄 صفحه {page + 1} از {total_pages}\n"
        text += "\n<b>ادمین‌های env (غیرقابل حذف):</b>\n"
        if env_admins:
            for aid in sorted(env_admins):
                text += f"<blockquote>🆔 <code>{aid}</code></blockquote>\n"
        else:
            text += "<blockquote>—</blockquote>\n"
        text += "\n<b>ادمین‌های DB:</b>\n"
        if not page_items:
            text += "<blockquote>موردی نیست.</blockquote>\n"

        buttons = []
        for idx, u in enumerate(page_items, start=start_idx + 1):
            uname = u.username or f"id:{u.user_id}"
            text += "<blockquote>"
            text += f"<b>{idx}. {safe_html(uname)}</b>\n"
            text += f"🆔 <code>{u.user_id}</code>\n"
            text += "</blockquote>\n"
            buttons.append(InlineKeyboardButton(f"{idx}. {uname[:18]}", callback_data=f"admin_remove_admin_confirm_{u.user_id}"))

        keyboard = []
        row = []
        for btn in buttons:
            row.append(btn)
            if len(row) == 2:
                keyboard.append(row); row=[]
        if row: keyboard.append(row)
        if total_pages > 1:
            nav = []
            if page > 0: nav.append(InlineKeyboardButton("⬅️ قبلی", callback_data=f"admin_admins_page_{page-1}"))
            nav.append(InlineKeyboardButton(f"📄 {page+1}/{total_pages}", callback_data="admin_noop"))
            if page < total_pages - 1: nav.append(InlineKeyboardButton("بعدی ➡️", callback_data=f"admin_admins_page_{page+1}"))
            keyboard.append(nav)
        keyboard.append([InlineKeyboardButton("➕ افزودن ادمین", callback_data="admin_add_admin")])
        keyboard.append([InlineKeyboardButton("◀️ بازگشت", callback_data="admin_panel")])

        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ admin_manage_admins error: {e}")
        return MAIN_MENU


async def admin_add_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    await _safe_edit_text(query, 
        "آیدی عددی کاربر را برای ادمین کردن وارد کنید:",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data="admin_admins")]])
    )
    return ADMIN_ENTERING_ADMIN_ID


async def process_add_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    if not update.message:
        return ADMIN_ENTERING_ADMIN_ID
    try:
        uid = int(update.message.text.strip())
    except ValueError:
        await update.message.reply_text("❌ آیدی عددی نامعتبر است.")
        return ADMIN_ENTERING_ADMIN_ID
    if uid in ADMIN_IDS:
        await update.message.reply_text("این کاربر از قبل ادمین env است.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data="admin_admins")]]))
        return await _back_to_admin(update, context)
    ok = set_admin(uid, True)
    add_admin(uid, permissions={})
    await update.message.reply_text(
        "✅ ادمین اضافه شد." if ok else "❌ خطا (ممکن است کاربر در DB وجود نداشته باشد).",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data="admin_admins")]])
    )
    return await _back_to_admin(update, context)


async def admin_remove_admin_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    uid = int(query.data.replace("admin_remove_admin_confirm_", ""))
    if uid in ADMIN_IDS:
        await query.answer("این ادمین از env است و قابل حذف نیست.", show_alert=True)
        return MAIN_MENU
    keyboard = [
        [InlineKeyboardButton("✅ بله، حذف شود", callback_data=f"admin_remove_admin_execute_{uid}")],
        [InlineKeyboardButton("❌ لغو", callback_data="admin_admins")]
    ]
    await _safe_edit_text(query, f"حذف ادمین {uid}؟", reply_markup=InlineKeyboardMarkup(keyboard))
    return MAIN_MENU


async def admin_remove_admin_execute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    uid = int(query.data.replace("admin_remove_admin_execute_", ""))
    if uid in ADMIN_IDS:
        await query.answer("این ادمین از env است و قابل حذف نیست.", show_alert=True)
        return await _back_to_admin(update, context)
    ok = remove_admin(uid)
    await _safe_edit_text(query, 
        "✅ ادمین حذف شد." if ok else "❌ خطا در حذف ادمین.",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data="admin_admins")]])
    )
    return await _back_to_admin(update, context)


# ━━━━━━━━━━━━━ مشاهده دارایی‌ها و دسته‌بندی‌ها ━━━━━━━━━━━━

async def admin_manage_inventory(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    if query:
        await query.answer()
    try:
        data = query.data if query else ""

        if "_team_" not in data:
            text = "🎒 <b>مدیریت دارایی‌ها (خزانه قبایل)</b>\n\n<blockquote>لطفاً ابتدا یک تیم را انتخاب کنید:</blockquote>"
            await _safe_edit_text(query, text, reply_markup=_build_team_select_keyboard("admin_inventory"), parse_mode='HTML')
            return MAIN_MENU

        team, page = _parse_team_page(data)
        tribes = get_all_tribes() or []
        tribes = [t for t in tribes if getattr(t, 'team', None) == team]
        page_items, page, total_pages, total, start_idx = _admin_paginate(tribes, page, 10)

        text = f"🎒 <b>دارایی‌ها - تیم {safe_html(team)}</b>\n"
        if total_pages > 1:
            text += f"📄 صفحه {page + 1} از {total_pages}\n"
        text += f"📊 تعداد قبایل: {total}\n\n"
        if not page_items:
            text += "<blockquote>قبیله‌ای برای این تیم یافت نشد.</blockquote>\n"

        buttons = []
        for idx, t in enumerate(page_items, start=start_idx + 1):
            text += "<blockquote>"
            text += f"<b>{idx}. {safe_html(t.name)}</b>\n"
            text += f"🆔 <code>{safe_html(t.tribe_id)}</code>\n"
            text += "</blockquote>\n"
            buttons.append(InlineKeyboardButton(f"{idx}. {t.name[:14]}", callback_data=f"admin_inventory_view_{t.tribe_id}"))

        keyboard = []
        row = []
        for btn in buttons:
            row.append(btn)
            if len(row) == 2:
                keyboard.append(row); row = []
        if row:
            keyboard.append(row)
        if total_pages > 1:
            nav = []
            if page > 0:
                nav.append(InlineKeyboardButton("⬅️ قبلی", callback_data=f"admin_inventory_team_{team}_page_{page-1}"))
            nav.append(InlineKeyboardButton(f"📄 {page+1}/{total_pages}", callback_data="admin_noop"))
            if page < total_pages - 1:
                nav.append(InlineKeyboardButton("بعدی ➡️", callback_data=f"admin_inventory_team_{team}_page_{page+1}"))
            keyboard.append(nav)
        keyboard.append([InlineKeyboardButton("◀️ بازگشت به انتخاب تیم", callback_data="admin_inventory")])

        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ admin_manage_inventory error: {e}")
        return MAIN_MENU


async def admin_inventory_view(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    tribe_id = query.data.replace("admin_inventory_view_", "")
    tribe = get_tribe(tribe_id)
    if not tribe:
        await query.answer("❌ قبیله یافت نشد!", show_alert=True)
        return MAIN_MENU
    inv = get_inventory(tribe_id)
    text = f"📦 <b>انبار {tribe.name}</b>\n\n"
    if not inv:
        text += "خالی است.\n"
    else:
        for it in inv:
            name = it.item.name if it.item else "?"
            text += f"• {name}: {it.quantity}\n"
    keyboard = [
        [InlineKeyboardButton("🗑️ پاک کردن انبار", callback_data=f"admin_clear_inventory_confirm_{tribe.tribe_id}")],
        [InlineKeyboardButton("◀️ بازگشت", callback_data="admin_inventory")]
    ]
    await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    return MAIN_MENU


async def admin_clear_inventory_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    tribe_id = query.data.replace("admin_clear_inventory_confirm_", "")
    tribe = get_tribe(tribe_id)
    if not tribe:
        await query.answer("❌ قبیله یافت نشد!", show_alert=True)
        return MAIN_MENU
    keyboard = [
        [InlineKeyboardButton("✅ بله، پاک شود", callback_data=f"admin_clear_inventory_execute_{tribe_id}")],
        [InlineKeyboardButton("❌ لغو", callback_data=f"admin_inventory_view_{tribe_id}")]
    ]
    await _safe_edit_text(query, 
        f"🗑️ <b>پاک کردن انبار</b>\n\nآیا از پاک کردن انبار {tribe.name} مطمئن هستید؟",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='HTML'
    )
    return MAIN_MENU


async def admin_clear_inventory_execute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    tribe_id = query.data.replace("admin_clear_inventory_execute_", "")
    tribe = get_tribe(tribe_id)
    if not tribe:
        await query.answer("❌ قبیله یافت نشد!", show_alert=True)
        return await _back_to_admin(update, context)
    ok = clear_inventory(tribe_id)
    if ok:
        admin_id = query.from_user.id
        logger.info(f"🗑️ ادمین {admin_id} انبار {tribe.name} ({tribe_id}) را پاک کرد")
        await send_tribe_notification(context, tribe_id, f"⚠️ انبار قبیله {tribe.name} توسط ادمین پاک شد.")
        await _safe_edit_text(query, 
            "✅ انبار قبیله پاک شد.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data="admin_inventory")]])
        )
    else:
        await query.answer("❌ خطا در پاک کردن انبار!", show_alert=True)
    return await _back_to_admin(update, context)


async def admin_manage_categories(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    if query:
        await query.answer()
    try:
        data = query.data if query else ""
        page = _admin_parse_page(data, "admin_categories_page_")
        cats = get_scenario_categories() or []
        page_items, page, total_pages, total, start_idx = _admin_paginate(cats, page, 10)

        text = "📂 <b>مدیریت دسته‌بندی سناریو</b>\n"
        if total_pages > 1:
            text += f"📄 صفحه {page + 1} از {total_pages}\n"
        text += f"📊 تعداد کل: {total}\n\n"

        buttons = []
        for idx, cat in enumerate(page_items, start=start_idx + 1):
            lock_status = "🔒" if cat.is_locked else "🔓"
            group_status = "✅" if cat.group_id else "❌"
            text += "<blockquote>"
            text += f"<b>{idx}. {safe_html(cat.name)}</b>\n"
            text += f"وضعیت: {lock_status} | گروه: {group_status}\n"
            text += f"🆔 <code>{safe_html(cat.category_id)}</code>\n"
            text += "</blockquote>\n"
            buttons.append(InlineKeyboardButton(f"{idx}. {cat.name[:18]}", callback_data=f"admin_cat_{cat.category_id}"))

        keyboard = []
        row = []
        for btn in buttons:
            row.append(btn)
            if len(row) == 2:
                keyboard.append(row); row=[]
        if row: keyboard.append(row)
        if total_pages > 1:
            nav = []
            if page > 0: nav.append(InlineKeyboardButton("⬅️ قبلی", callback_data=f"admin_categories_page_{page-1}"))
            nav.append(InlineKeyboardButton(f"📄 {page+1}/{total_pages}", callback_data="admin_noop"))
            if page < total_pages - 1: nav.append(InlineKeyboardButton("بعدی ➡️", callback_data=f"admin_categories_page_{page+1}"))
            keyboard.append(nav)
        keyboard.append([InlineKeyboardButton("◀️ بازگشت", callback_data="admin_panel")])

        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ admin_manage_categories error: {e}")
        return MAIN_MENU


async def _show_category_details(query, context, category_id: str):
    """نمایش جزئیات دستهبندی بدون تغییر query.data (غیرقابل تغییر در PTB)"""
    try:
        cat = get_scenario_category_by_id(category_id)
        if not cat:
            await query.answer("❌ دستهبندی یافت نشد", show_alert=True)
            return MAIN_MENU
        
        lock_status = "🔒 قفل" if cat.is_locked else "🔓 باز"
        group_text = f"<code>{safe_html(cat.group_id)}</code>" if cat.group_id else "متصل نشده"
        
        text = (
            f"📂 <b>{safe_html(cat.name)}</b>\n\n"
            f"🔐 وضعیت: {lock_status}\n"
            f"👥 گروه: {group_text}\n"
        )
        
        keyboard = []
        if cat.is_locked:
            keyboard.append([InlineKeyboardButton("🔓 باز کردن", callback_data=f"admin_unlock_cat_{category_id}")])
        else:
            keyboard.append([InlineKeyboardButton("🔒 قفل کردن", callback_data=f"admin_lock_cat_{category_id}")])
        
        keyboard.append([InlineKeyboardButton("👥 اتصال به گروه", callback_data=f"admin_set_group_{category_id}")])
        if cat.group_id:
            keyboard.append([InlineKeyboardButton("🗑️ حذف اتصال گروه", callback_data=f"admin_remove_group_{category_id}")])
        
        keyboard.append([InlineKeyboardButton("◀️ بازگشت", callback_data="admin_categories")])
        
        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ _show_category_details error: {e}")
        return MAIN_MENU


async def admin_category_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    """جزئیات نوع سناریو"""
    query = update.callback_query
    await query.answer()
    
    try:
        category_id = query.data.replace("admin_cat_", "")
        return await _show_category_details(query, context, category_id)
    except Exception as e:
        logger.exception(f"❌ admin_category_details error: {e}")
        return MAIN_MENU


async def admin_lock_cat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    """قفل کردن نوع سناریو"""
    query = update.callback_query
    category_id = query.data.replace("admin_lock_cat_", "")
    if lock_scenario_category(category_id):
        await query.answer("🔒 قفل شد", show_alert=True)
        return await _show_category_details(query, context, category_id)
    await query.answer("❌ خطا", show_alert=True)
    return await _back_to_admin(update, context)


async def admin_unlock_cat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    """باز کردن قفل نوع سناریو"""
    query = update.callback_query
    category_id = query.data.replace("admin_unlock_cat_", "")
    if unlock_scenario_category(category_id):
        await query.answer("🔓 باز شد", show_alert=True)
        return await _show_category_details(query, context, category_id)
    await query.answer("❌ خطا", show_alert=True)
    return await _back_to_admin(update, context)


async def admin_set_group(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    """درخواست آیدی گروه تلگرام"""
    query = update.callback_query
    await query.answer()
    category_id = query.data.replace("admin_set_group_", "")
    context.user_data['set_group_category'] = category_id
    
    await _safe_edit_text(query, 
        f"👥 <b>اتصال به گروه</b>\n\n"
        f"آیدی گروه را وارد کنید:\n"
        f"(مثال: <code>-1001234567890</code>)\n\n"
        f"⚠️ ربات باید ادمین گروه باشه.",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("◀️ بازگشت", callback_data=f"admin_cat_{category_id}")
        ]]),
        parse_mode='HTML'
    )
    return ADMIN_ENTERING_GROUP_ID


async def admin_enter_group_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    """ذخیره آیدی گروه واردشده (با تست اتصال)"""
    if not update.message:
        return ADMIN_ENTERING_GROUP_ID
    
    group_id = update.message.text.strip()
    category_id = context.user_data.get('set_group_category')
    
    if not category_id:
        await update.message.reply_text("❌ خطا!", reply_markup=get_main_keyboard())
        return await _back_to_admin(update, context)
    
    # اعتبارسنجی
    if not group_id.lstrip("-").isdigit():
        await update.message.reply_text(
            "❌ آیدی نامعتبر! باید عددی باشد.\n\nآیدی درست را دوباره بفرستید:",
            reply_markup=get_main_keyboard()
        )
        return ADMIN_ENTERING_GROUP_ID
    
    # تست ارسال
    try:
        test_msg = await context.bot.send_message(
            int(group_id),
            "✅ تست اتصال گروه — این پیام باید در گروه دیده شود.",
            parse_mode='HTML'
        )
        try:
            await test_msg.delete()
        except Exception:
            pass
    except Exception as e:
        error_str = str(e)
        if "Chat not found" in error_str:
            await update.message.reply_text(
                f"❌ <b>گروه پیدا نشد!</b>\n\n"
                f"📌 راه‌حل:\n"
                f"1️⃣ ربات را به گروه اضافه کنید\n"
                f"2️⃣ ربات را ادمین کنید (دسترسی ارسال پیام)\n"
                f"3️⃣ آیدی درست را از @getidsbot بگیرید\n\n"
                f"آیدی درست را دوباره بفرستید:",
                reply_markup=get_main_keyboard(),
                parse_mode='HTML'
            )
        else:
            await update.message.reply_text(
                f"❌ اتصال ناموفق!\n\n"
                f"خطا: <code>{safe_html(error_str)}</code>\n\n"
                f"دوباره تلاش کنید:",
                reply_markup=get_main_keyboard(),
                parse_mode='HTML'
            )
        return ADMIN_ENTERING_GROUP_ID
    
    if update_scenario_category_group(category_id, group_id):
        await update.message.reply_text(
            f"✅ گروه <code>{safe_html(group_id)}</code> متصل شد.",
            reply_markup=get_main_keyboard(),
            parse_mode='HTML'
        )
        logger.info(f"✅ گروه {group_id} به {category_id} متصل شد")
    else:
        await update.message.reply_text("❌ خطا در اتصال", reply_markup=get_main_keyboard())
    
    context.user_data.pop('set_group_category', None)
    return await _back_to_admin(update, context)


async def admin_remove_group(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    """حذف اتصال گروه"""
    query = update.callback_query
    category_id = query.data.replace("admin_remove_group_", "")
    if update_scenario_category_group(category_id, None):
        await query.answer("🗑️ اتصال حذف شد", show_alert=True)
        return await _show_category_details(query, context, category_id)
    await query.answer("❌ خطا", show_alert=True)
    return await _back_to_admin(update, context)


async def admin_add_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    context.user_data['admin_new_category'] = {}
    await _safe_edit_text(query, 
        "category_id را وارد کنید (انگلیسی/یکتا):",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data="admin_categories")]])
    )
    return ADMIN_ADD_CATEGORY_ID


async def process_add_category_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    if not update.message:
        return ADMIN_ADD_CATEGORY_ID
    context.user_data.setdefault('admin_new_category', {})['category_id'] = update.message.text.strip()
    await update.message.reply_text("نام دسته‌بندی را وارد کنید:")
    return ADMIN_ADD_CATEGORY_NAME


async def process_add_category_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    if not update.message:
        return ADMIN_ADD_CATEGORY_NAME
    context.user_data.setdefault('admin_new_category', {})['name'] = update.message.text.strip()
    await update.message.reply_text("لینک دسته‌بندی را وارد کنید (اختیاری - برای رد شدن /skip):")
    return ADMIN_ADD_CATEGORY_LINK


async def process_add_category_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    if not update.message:
        return ADMIN_ADD_CATEGORY_LINK
    txt = update.message.text.strip()
    link = None if txt.lower() == '/skip' or txt == '' else txt
    data = context.user_data.setdefault('admin_new_category', {})
    data['link'] = link
    ok = add_scenario_category(data.get('category_id'), data.get('name'), link)
    context.user_data.pop('admin_new_category', None)
    await update.message.reply_text(
        "✅ دسته‌بندی اضافه شد." if ok else "❌ خطا در افزودن دسته‌بندی (ممکن است category_id تکراری باشد).",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data="admin_categories")]])
    )
    return await _back_to_admin(update, context)


async def admin_edit_category_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    category_id = query.data.replace("admin_edit_cat_name_", "")
    context.user_data['admin_category_id'] = category_id
    await _safe_edit_text(query, 
        "نام جدید دسته‌بندی را وارد کنید:",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data=f"admin_cat_{category_id}")]])
    )
    return ADMIN_EDIT_CATEGORY_NAME


async def process_edit_category_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    if not update.message:
        return ADMIN_EDIT_CATEGORY_NAME
    category_id = context.user_data.get('admin_category_id')
    new_name = update.message.text.strip()
    ok = update_scenario_category(category_id, name=new_name)
    context.user_data.pop('admin_category_id', None)
    await update.message.reply_text(
        "✅ نام دسته‌بندی به‌روز شد." if ok else "❌ خطا در به‌روزرسانی.",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data="admin_categories")]])
    )
    return await _back_to_admin(update, context)


async def admin_edit_category_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    category_id = query.data.replace("admin_edit_cat_link_", "")
    context.user_data['admin_category_id'] = category_id
    await _safe_edit_text(query, 
        "لینک جدید را وارد کنید (برای حذف لینک /skip):",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data=f"admin_cat_{category_id}")]])
    )
    return ADMIN_EDIT_CATEGORY_LINK


async def process_edit_category_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    if not update.message:
        return ADMIN_EDIT_CATEGORY_LINK
    category_id = context.user_data.get('admin_category_id')
    txt = update.message.text.strip()
    new_link = None if txt.lower() == '/skip' else txt
    ok = update_scenario_category(category_id, link=new_link)
    context.user_data.pop('admin_category_id', None)
    await update.message.reply_text(
        "✅ لینک دسته‌بندی به‌روز شد." if ok else "❌ خطا در به‌روزرسانی.",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data="admin_categories")]])
    )
    return await _back_to_admin(update, context)


async def admin_delete_category_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    category_id = query.data.replace("admin_delete_cat_confirm_", "")
    cat = get_scenario_category(category_id)
    if not cat:
        await query.answer("❌ دسته‌بندی یافت نشد!", show_alert=True)
        return MAIN_MENU
    keyboard = [
        [InlineKeyboardButton("✅ بله، حذف شود", callback_data=f"admin_delete_cat_execute_{category_id}")],
        [InlineKeyboardButton("❌ لغو", callback_data=f"admin_cat_{category_id}")]
    ]
    await _safe_edit_text(query, f"🗑️ حذف دسته‌بندی {cat.name}؟", reply_markup=InlineKeyboardMarkup(keyboard))
    return MAIN_MENU


async def admin_delete_category_execute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    category_id = query.data.replace("admin_delete_cat_execute_", "")
    ok, msg = safe_delete_scenario_category(category_id)
    if ok:
        await _safe_edit_text(query, 
            "✅ دسته‌بندی حذف شد.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data="admin_categories")]])
        )
    else:
        await query.answer(f"❌ {msg}", show_alert=True)
    return await _back_to_admin(update, context)


# ━━━━━━━━━━━━━ انتقال پلیر ━━━━━━━━━━━━

async def admin_change_tribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    player_id = int(query.data.replace("admin_change_tribe_", ""))
    user = get_user(player_id)
    if not user or not user.tribe_id:
        await query.answer("❌ کاربر باید عضو یک قبیله باشد.", show_alert=True)
        return MAIN_MENU
    context.user_data['admin_change_tribe_user_id'] = player_id
    tribes = get_all_tribes()
    keyboard = []
    for t in tribes:
        if user.tribe and t.id == user.tribe.id:
            continue
        members = get_tribe_members(t.tribe_id)
        full = len(members) >= MAX_TRIBE_MEMBERS
        label = f"🏰 {t.name} ({t.team}) - {len(members)}/{MAX_TRIBE_MEMBERS}"
        if full:
            label += " (پر)"
            keyboard.append([InlineKeyboardButton(label, callback_data="admin_tribes")])
        else:
            keyboard.append([InlineKeyboardButton(label, callback_data=f"admin_change_tribe_to_{t.tribe_id}")])
    keyboard.append([InlineKeyboardButton("◀️ بازگشت", callback_data=f"admin_player_{player_id}")])
    await _safe_edit_text(query, "قبیله مقصد را انتخاب کنید:", reply_markup=InlineKeyboardMarkup(keyboard))
    return MAIN_MENU


async def process_change_tribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    await query.answer()
    if query.data == "admin_tribe_full":
        await query.answer("❌ این قبیله پر است.", show_alert=True)
        return MAIN_MENU
    new_tribe_id = query.data.replace("admin_change_tribe_to_", "")
    player_id = context.user_data.get('admin_change_tribe_user_id')
    if not player_id:
        await query.answer("❌ خطا: کاربر انتخاب نشده.", show_alert=True)
        return MAIN_MENU
    ok = assign_user_to_tribe(player_id, new_tribe_id, is_admin_transfer=True)
    context.user_data.pop('admin_change_tribe_user_id', None)
    if ok:
        tribe = get_tribe(new_tribe_id)
        await send_notification(context, player_id, f"🔁 شما به قبیله {tribe.name if tribe else new_tribe_id} منتقل شدید.")
        await _safe_edit_text(query, 
            "✅ انتقال پلیر انجام شد.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت به پلیر", callback_data=f"admin_player_{player_id}")]])
        )
    else:
        await query.answer("❌ انتقال انجام نشد (ظرفیت یا خطا).", show_alert=True)
    return MAIN_MENU


# ━━━━━━━━━━━━━ مدیریت پلیرها ━━━━━━━━━━━━

async def admin_manage_players(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    if query:
        await query.answer()

    try:
        from database import get_all_users
        data = query.data if query else ""

        if "_team_" not in data:
            text = "👥 <b>مدیریت پلیرها</b>\n\n<blockquote>لطفاً ابتدا یک تیم را انتخاب کنید:</blockquote>"
            await _safe_edit_text(query, text, reply_markup=_build_team_select_keyboard("admin_players"), parse_mode='HTML')
            return MAIN_MENU

        team, page = _parse_team_page(data)
        users = get_all_users() or []
        users = [u for u in users if u.tribe and getattr(u.tribe, 'team', None) == team]
        page_items, page, total_pages, total, start_idx = _admin_paginate(users, page, 10)

        text = f"👥 <b>پلیرها - تیم {safe_html(team)}</b>\n"
        if total_pages > 1:
            text += f"📄 صفحه {page + 1} از {total_pages}\n"
        text += f"📊 تعداد کل: {total}\n\n"
        if not page_items:
            text += "<blockquote>پلیری برای این تیم یافت نشد.</blockquote>\n"

        buttons = []
        for idx, user in enumerate(page_items, start=start_idx + 1):
            tribe_name = user.tribe.name if user.tribe else "بدون کشور"
            username = user.username or "بدون نام"
            text += "<blockquote>"
            text += f"<b>{idx}. {safe_html(username)}</b>\n"
            text += f"🆔 <code>{user.user_id}</code> | 🏰 {safe_html(tribe_name)} | 💰 {user.money:,.0f}\n"
            text += "</blockquote>\n"
            buttons.append(InlineKeyboardButton(f"{idx}. {username[:14]}", callback_data=f"admin_player_{user.user_id}"))

        keyboard = []
        row = []
        for btn in buttons:
            row.append(btn)
            if len(row) == 2:
                keyboard.append(row); row = []
        if row:
            keyboard.append(row)
        if total_pages > 1:
            nav = []
            if page > 0:
                nav.append(InlineKeyboardButton("⬅️ قبلی", callback_data=f"admin_players_team_{team}_page_{page-1}"))
            nav.append(InlineKeyboardButton(f"📄 {page+1}/{total_pages}", callback_data="admin_noop"))
            if page < total_pages - 1:
                nav.append(InlineKeyboardButton("بعدی ➡️", callback_data=f"admin_players_team_{team}_page_{page+1}"))
            keyboard.append(nav)
        keyboard.append([InlineKeyboardButton("◀️ بازگشت به انتخاب تیم", callback_data="admin_players")])

        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ admin_manage_players error: {e}")
        if query:
            await query.answer("❌ خطا", show_alert=True)
        return MAIN_MENU


async def admin_player_options(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    if query:
        await query.answer()

    try:
        player_id = int(query.data.replace("admin_player_", ""))
        user = get_user(player_id)

        if not user:
            if query:
                await query.answer("❌ پلیر یافت نشد!", show_alert=True)
            return MAIN_MENU

        tribe_name = user.tribe.name if user.tribe else "بدون کشور"
        team_name = user.tribe.team if (user.tribe and getattr(user.tribe, 'team', None)) else "نامشخص"
        created_at = user.created_at.strftime('%Y-%m-%d') if getattr(user, 'created_at', None) else 'نامشخص'

        text = "👤 <b>جزئیات پلیر</b>\n\n"
        text += "<blockquote>"
        text += f"📛 نام: {safe_html(user.username or 'بدون نام')}\n"
        text += f"🆔 آیدی: <code>{user.user_id}</code>\n"
        text += f"🏰 قبیله: {safe_html(tribe_name)} ({safe_html(team_name)})\n"
        text += f"💰 موجودی: {user.money:,.0f} سکه\n"
        text += f"📅 عضویت: {created_at}\n"
        text += "</blockquote>"

        keyboard = [
            [InlineKeyboardButton("💰 تغییر پول", callback_data=f"admin_change_money_{player_id}")],
            [InlineKeyboardButton("🏰 تغییر قبیله", callback_data=f"admin_change_tribe_{player_id}")],
            [InlineKeyboardButton("❌ حذف پلیر", callback_data=f"admin_delete_player_{player_id}")],
            [InlineKeyboardButton("◀️ بازگشت به لیست", callback_data="admin_players")]
        ]

        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ admin_player_options error: {e}")
        if query:
            await query.answer("❌ خطا", show_alert=True)
        return MAIN_MENU


async def admin_noop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()
    return MAIN_MENU

async def admin_change_money(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    """تغییر پول کاربر"""
    query = update.callback_query
    await query.answer()
    
    player_id = int(query.data.replace("admin_change_money_", ""))
    context.user_data['admin_player_id'] = player_id
    
    text = "💰 <b>تغییر پول</b>\n\n"
    text += "عدد را وارد کنید (+ برای اضافه کردن، - برای کم کردن):\n"
    text += "مثال: +1000 یا -500"
    
    await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup([[
        InlineKeyboardButton("◀️ بازگشت", callback_data="admin_players")
    ]]), parse_mode='HTML')
    
    return ADMIN_ENTERING_MONEY


async def process_money_change(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    """پردازش تغییر پول"""
    if not update.message:
        return ADMIN_ENTERING_MONEY

    try:
        amount_str = update.message.text.strip()
        amount = float(amount_str)
    except ValueError:
        await update.message.reply_text("❌ عدد نامعتبر! مثال: +1000 یا -500")
        return ADMIN_ENTERING_MONEY

    player_id = context.user_data.get('admin_player_id')
    if not player_id:
        await update.message.reply_text("❌ خطا: پلیر انتخاب نشده.", reply_markup=get_main_keyboard())
        return await _back_to_admin(update, context)

    user = get_user(player_id)
    if not user:
        context.user_data.pop('admin_player_id', None)
        await update.message.reply_text("❌ پلیر یافت نشد.", reply_markup=get_main_keyboard())
        return await _back_to_admin(update, context)

    if amount == 0:
        await update.message.reply_text("❌ مقدار باید غیر صفر باشد.")
        return ADMIN_ENTERING_MONEY

    if amount > 0:
        success = update_user_money(player_id, amount, "add")
        delta_text = f"{amount:,.0f} سکه اضافه شد"
        new_balance = user.money + amount
    else:
        if abs(amount) > user.money:
            await update.message.reply_text(
                f"❌ مقدار منفی بیشتر از موجودی است.\nموجودی فعلی: {user.money:,.0f}"
            )
            return ADMIN_ENTERING_MONEY
        success = update_user_money(player_id, abs(amount), "remove")
        delta_text = f"{abs(amount):,.0f} سکه کم شد"
        new_balance = user.money - abs(amount)

    if not success:
        await update.message.reply_text("❌ خطا در تغییر پول.", reply_markup=get_main_keyboard())
        return await _back_to_admin(update, context)

    context.user_data.pop('admin_player_id', None)
    logger.info(f"💰 پول {user.username} تغییر یافت: {amount}")
    await update.message.reply_text(
        f"✅ {delta_text}.\n👤 {user.username}\n💰 موجودی جدید: {new_balance:,.0f}",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("👤 بازگشت به پلیر", callback_data=f"admin_player_{player_id}")],
            [InlineKeyboardButton("◀️ لیست پلیرها", callback_data="admin_players")]
        ])
    )
    return await _back_to_admin(update, context)


async def admin_delete_player(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    """حذف پلیر"""
    query = update.callback_query
    await query.answer()
    
    player_id = int(query.data.replace("admin_delete_player_", ""))
    user = get_user(player_id)
    
    text = f"❌ <b>حذف پلیر</b>\n\n"
    text += f"آیا مطمئن هستید می‌خواهید {user.username} را حذف کنید؟"
    
    keyboard = [
        [
            InlineKeyboardButton("✅ حذف", callback_data=f"confirm_delete_{player_id}"),
            InlineKeyboardButton("❌ لغو", callback_data="admin_players")
        ]
    ]
    
    await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    return MAIN_MENU


async def confirm_delete_player(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تأیید حذف پلیر"""
    query = update.callback_query
    await query.answer()

    player_id = int(query.data.replace("confirm_delete_", ""))
    user = get_user(player_id)

    from database import delete_user
    success = delete_user(player_id)

    if success:
        if user:
            try:
                await context.bot.send_message(player_id, "⚠️ حساب شما توسط ادمین حذف شد.")
            except TelegramError:
                pass
        await _safe_edit_text(query, 
            "✅ پلیر حذف شد!",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("◀️ بازگشت به لیست", callback_data="admin_players")
            ]])
        )
    else:
        await query.answer("❌ خطا در حذف پلیر!", show_alert=True)

    return await _back_to_admin(update, context)


# ━━━━━━━━━━━━ مدیریت سناریوها ━━━━━━━━━━━━

async def admin_manage_scenarios(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    if query:
        await query.answer()
    try:
        data = query.data if query else ""

        if "_team_" not in data:
            text = "⚔️ <b>مدیریت سناریوها (در انتظار)</b>\n\n<blockquote>لطفاً ابتدا یک تیم را انتخاب کنید:</blockquote>"
            await _safe_edit_text(query, text, reply_markup=_build_team_select_keyboard("admin_scenarios"), parse_mode='HTML')
            return MAIN_MENU

        team, page = _parse_team_page(data)
        pending_scenarios = get_pending_scenarios() or []
        pending_scenarios = [sc for sc in pending_scenarios if getattr(sc, 'tribe', None) and getattr(sc.tribe, 'team', None) == team]
        page_items, page, total_pages, total, start_idx = _admin_paginate(pending_scenarios, page, 10)

        text = f"⚔️ <b>سناریوها (در انتظار) - تیم {safe_html(team)}</b>\n"
        if total_pages > 1:
            text += f"📄 صفحه {page + 1} از {total_pages}\n"
        text += f"📊 تعداد کل: {total}\n\n"
        if not page_items:
            text += "<blockquote>سناریوی در انتظاری برای این تیم نیست.</blockquote>\n"

        buttons = []
        for idx, scenario in enumerate(page_items, start=start_idx + 1):
            tribe_name = scenario.tribe.name if scenario.tribe else "?"
            text += "<blockquote>"
            text += f"<b>{idx}. {safe_html(tribe_name)}</b>\n"
            text += f"🎭 {safe_html(getattr(scenario,'operation_type','-'))} | 🆔 <code>{scenario.id}</code>\n"
            text += "</blockquote>\n"
            buttons.append(InlineKeyboardButton(f"{idx}. {tribe_name[:14]}", callback_data=f"admin_scenario_{scenario.id}"))

        keyboard = []
        row = []
        for btn in buttons:
            row.append(btn)
            if len(row) == 2:
                keyboard.append(row); row = []
        if row:
            keyboard.append(row)
        if total_pages > 1:
            nav = []
            if page > 0:
                nav.append(InlineKeyboardButton("⬅️ قبلی", callback_data=f"admin_scenarios_team_{team}_page_{page-1}"))
            nav.append(InlineKeyboardButton(f"📄 {page+1}/{total_pages}", callback_data="admin_noop"))
            if page < total_pages - 1:
                nav.append(InlineKeyboardButton("بعدی ➡️", callback_data=f"admin_scenarios_team_{team}_page_{page+1}"))
            keyboard.append(nav)
        keyboard.append([InlineKeyboardButton("📋 همه سناریوها", callback_data="admin_all_scenarios")])
        keyboard.append([InlineKeyboardButton("◀️ بازگشت به انتخاب تیم", callback_data="admin_scenarios")])

        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ admin_manage_scenarios error: {e}")
        return MAIN_MENU


async def admin_all_scenarios(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    query = update.callback_query
    if query:
        await query.answer()
    try:
        data = query.data if query else ""
        page = _admin_parse_page(data, "admin_all_scenarios_page_")
        scenarios = get_all_scenarios() or []
        page_items, page, total_pages, total, start_idx = _admin_paginate(scenarios, page, 10)

        text = "📋 <b>همه سناریوها</b>\n"
        if total_pages > 1:
            text += f"📄 صفحه {page + 1} از {total_pages}\n"
        text += f"📊 تعداد کل: {total}\n\n"

        buttons = []
        if not page_items:
            text += "سناریویی وجود ندارد.\n"
        for idx, sc in enumerate(page_items, start=start_idx + 1):
            tribe_name = sc.tribe.name if sc.tribe else "?"
            status = sc.status or "?"
            text += "<blockquote>"
            text += f"<b>{idx}. {safe_html(tribe_name)}</b>\n"
            text += f"🎭 {safe_html(getattr(sc,'operation_type','-'))} | 📌 {safe_html(status)}\n"
            text += f"🆔 <code>{sc.id}</code>\n"
            text += "</blockquote>\n"
            buttons.append(InlineKeyboardButton(f"{idx}. {tribe_name[:14]}", callback_data=f"admin_scenario_{sc.id}"))

        keyboard = []
        row = []
        for btn in buttons:
            row.append(btn)
            if len(row) == 2:
                keyboard.append(row); row=[]
        if row: keyboard.append(row)
        if total_pages > 1:
            nav = []
            if page > 0: nav.append(InlineKeyboardButton("⬅️ قبلی", callback_data=f"admin_all_scenarios_page_{page-1}"))
            nav.append(InlineKeyboardButton(f"📄 {page+1}/{total_pages}", callback_data="admin_noop"))
            if page < total_pages - 1: nav.append(InlineKeyboardButton("بعدی ➡️", callback_data=f"admin_all_scenarios_page_{page+1}"))
            keyboard.append(nav)
        keyboard.append([InlineKeyboardButton("◀️ بازگشت", callback_data="admin_scenarios")])

        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ admin_all_scenarios error: {e}")
        return MAIN_MENU


async def admin_scenario_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """جزئیات سناریو"""
    query = update.callback_query
    await query.answer()

    if not is_admin(query.from_user.id):
        await query.answer("❌ دسترسی غیرمجاز", show_alert=True)
        return MAIN_MENU

    try:
        scenario_id = int(query.data.replace("admin_scenario_", ""))
        scenario = get_scenario(scenario_id)

        if not scenario:
            await query.answer("❌ سناریو یافت نشد!", show_alert=True)
            return MAIN_MENU

        forces_raw = scenario.forces
        if isinstance(forces_raw, str):
            try:
                forces = json.loads(forces_raw) if forces_raw else {}
            except Exception:
                forces = {}
        else:
            forces = forces_raw or {}

        forces_text = "، ".join(f"{k}: {v}" for k, v in forces.items()) or "—"

        status_text = {
            "pending": "⏳ در انتظار",
            "reviewed": "👁️ بررسی شده",
            "completed": "✅ انجام شده",
            "rejected": "❌ رد شده",
        }.get(scenario.status, scenario.status)

        text = (
            f"📜 <b>جزئیات سناریو #{scenario.id}</b>\n\n"
            f"🏰 کشور: {safe_html(scenario.tribe.name if scenario.tribe else '?')}\n"
            f"👤 نویسنده: {safe_html(scenario.creator.username if scenario.creator else '?')}\n"
            f"📂 نوع: {safe_html(scenario.category.name if scenario.category else '?')}\n"
            f"📊 وضعیت: {status_text}\n"
            f"👥 نیروها: {safe_html(forces_text)}\n\n"
            f"📝 متن:\n{safe_html(scenario.description or '')}\n"
        )

        if scenario.admin_notes:
            text += f"\n📋 یادداشت ادمین: {safe_html(scenario.admin_notes)}"

        keyboard = []
        if scenario.status == "pending":
            keyboard.append([
                InlineKeyboardButton("👁️ بررسی شد", callback_data=f"scenario_review_{scenario.id}"),
                InlineKeyboardButton("❌ رد شد", callback_data=f"scenario_reject_{scenario.id}"),
            ])
        elif scenario.status == "reviewed":
            keyboard.append([
                InlineKeyboardButton("✅ انجام شد", callback_data=f"scenario_complete_{scenario.id}"),
                InlineKeyboardButton("❌ رد شد", callback_data=f"scenario_reject_{scenario.id}"),
            ])

        keyboard.append([
            InlineKeyboardButton("🗑️ حذف", callback_data=f"delete_scenario_confirm_{scenario.id}"),
            InlineKeyboardButton("◀️ بازگشت", callback_data="admin_scenarios"),
        ])

        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ admin_scenario_details error: {e}")
        await query.answer("❌ خطا", show_alert=True)
        return MAIN_MENU


async def approve_scenario(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تأیید سناریو"""
    query = update.callback_query
    await query.answer()

    scenario_id = int(query.data.replace("approve_scenario_", ""))
    success = update_scenario_status(scenario_id, "approved", "تأیید شده توسط ادمین")

    if success:
        scenario = get_scenario(scenario_id)
        if scenario and scenario.creator:
            await send_notification(
                context,
                scenario.creator.user_id,
                f"✅ <b>سناریو شما تأیید شد!</b>\n\n"
                f"⚔️ عملیات: {scenario.operation_type}\n"
                f"📍 جبهه: {scenario.category.name if scenario.category else '?'}"
            )

        await _safe_edit_text(query, 
            "✅ سناریو تأیید شد!",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("◀️ بازگشت به لیست", callback_data="admin_scenarios")
            ]])
        )
    else:
        await query.answer("❌ خطا در تأیید سناریو!", show_alert=True)

    return MAIN_MENU


async def scenario_review(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """ادمین: بررسی شد (گروه)"""
    query = update.callback_query

    try:
        await query.answer()
        logger.info(f"📥 scenario_review: {query.data} | user={query.from_user.id}")

        if not is_admin(query.from_user.id):
            await query.answer("❌ دسترسی غیرمجاز", show_alert=True)
            return

        scenario_id = int(query.data.replace("scenario_review_", ""))
        if update_scenario_status_v2(scenario_id, "reviewed", "بررسی اولیه توسط ادمین"):
            await query.answer("👁️ علامتگذاری شد", show_alert=True)
            await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("✅ انجام شد", callback_data=f"scenario_complete_{scenario_id}")],
                [InlineKeyboardButton("❌ رد شد", callback_data=f"scenario_reject_{scenario_id}")],
            ]))
            scenario = get_scenario(scenario_id)
            if scenario:
                try:
                    await context.bot.send_message(
                        scenario.creator.user_id,
                        f"👁️ <b>سناریو #{scenario_id} بررسی شد</b>\n\nمنتظر نتیجه نهایی باشید.",
                        parse_mode='HTML'
                    )
                except Exception as e:
                    logger.warning(f"⚠️ ارسال به کاربر ناموفق: {e}")
        else:
            await query.answer("❌ خطا", show_alert=True)
    except Exception as e:
        logger.exception(f"❌ scenario_review error: {e}")
        try:
            await query.answer("❌ خطای داخلی", show_alert=True)
        except Exception:
            pass


async def scenario_complete(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """ادمین: انجام شد (گروه)"""
    query = update.callback_query

    try:
        await query.answer()
        logger.info(f"📥 scenario_complete: {query.data} | user={query.from_user.id}")

        if not is_admin(query.from_user.id):
            await query.answer("❌ دسترسی غیرمجاز", show_alert=True)
            return

        scenario_id = int(query.data.replace("scenario_complete_", ""))
        if update_scenario_status_v2(scenario_id, "completed", "تأیید نهایی توسط ادمین"):
            await query.answer("✅ انجام شد", show_alert=True)
            await query.edit_message_reply_markup(reply_markup=None)
            scenario = get_scenario(scenario_id)
            if scenario:
                try:
                    await context.bot.send_message(
                        scenario.creator.user_id,
                        f"✅ <b>سناریو #{scenario_id} انجام شد!</b>\n\nنیروها مصرف شدند.",
                        parse_mode='HTML'
                    )
                except Exception as e:
                    logger.warning(f"⚠️ ارسال به کاربر ناموفق: {e}")
        else:
            await query.answer("❌ خطا", show_alert=True)
    except Exception as e:
        logger.exception(f"❌ scenario_complete error: {e}")
        try:
            await query.answer("❌ خطای داخلی", show_alert=True)
        except Exception:
            pass


async def scenario_reject(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """ادمین: رد شد — سوال دلیل (گروه)"""
    query = update.callback_query

    try:
        await query.answer()
        logger.info(f"📥 scenario_reject: {query.data} | user={query.from_user.id}")

        if not is_admin(query.from_user.id):
            await query.answer("❌ دسترسی غیرمجاز", show_alert=True)
            return

        scenario_id = int(query.data.replace("scenario_reject_", ""))

        context.user_data['reject_scenario_id'] = scenario_id
        await query.message.reply_text(
            f"❌ <b>رد سناریو #{scenario_id}</b>\n\nدلیل رد را بنویسید:",
            parse_mode='HTML'
        )
        return ADMIN_ENTERING_REJECT_REASON
    except Exception as e:
        logger.exception(f"❌ scenario_reject error: {e}")
        try:
            await query.answer("❌ خطای داخلی", show_alert=True)
        except Exception:
            pass
        return ConversationHandler.END


async def reject_scenario(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """رد سناریو"""
    query = update.callback_query
    await query.answer()
    
    scenario_id = int(query.data.replace("reject_scenario_", ""))
    
    text = "❌ <b>رد سناریو</b>\n\n"
    text += "دلیل رد را بنویسید:"
    
    context.user_data['reject_scenario_id'] = scenario_id
    
    await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup([[
        InlineKeyboardButton("◀️ بازگشت", callback_data="admin_scenarios")
    ]]), parse_mode='HTML')
    
    return ADMIN_ENTERING_REJECT_REASON


async def enter_reject_reason(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    """ورود دلیل رد سناریو"""
    if not update.message:
        return ADMIN_ENTERING_REJECT_REASON
    
    try:
        reason = update.message.text
        scenario_id = context.user_data.get('reject_scenario_id')
        
        if not scenario_id:
            await update.message.reply_text("❌ خطا", reply_markup=get_main_keyboard())
            return MAIN_MENU
        
        if update_scenario_status_v2(scenario_id, "rejected", reason):
            scenario = get_scenario(scenario_id)
            if scenario:
                try:
                    await context.bot.send_message(
                        scenario.creator.user_id,
                        f"❌ <b>سناریو #{scenario_id} رد شد</b>\n\n"
                        f"📝 دلیل: {safe_html(reason)}",
                        parse_mode='HTML'
                    )
                except Exception:
                    pass
            await update.message.reply_text(
                f"✅ سناریو #{scenario_id} رد شد.",
                reply_markup=get_main_keyboard()
            )
        
        context.user_data.pop('reject_scenario_id', None)
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ enter_reject_reason error: {e}")
        return MAIN_MENU


async def record_outcome(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """ثبت نتیجه سناریو"""
    query = update.callback_query
    await query.answer()
    
    scenario_id = int(query.data.replace("outcome_scenario_", ""))
    
    text = "📊 <b>ثبت نتیجه سناریو</b>\n\n"
    text += "نتیجه را انتخاب کنید:"
    
    keyboard = [
        [InlineKeyboardButton("⚔️ قتل عام", callback_data=f"outcome_genocide_{scenario_id}")],
        [InlineKeyboardButton("🏃 عقب‌نشینی", callback_data=f"outcome_retreat_{scenario_id}")],
        [InlineKeyboardButton("🤝 تساوی", callback_data=f"outcome_draw_{scenario_id}")],
        [InlineKeyboardButton("◀️ بازگشت", callback_data="admin_scenarios")]
    ]
    
    await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    return MAIN_MENU


async def set_outcome(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تنظیم نتیجه"""
    query = update.callback_query
    await query.answer()
    
    data = query.data.split("_")
    outcome = data[1]
    scenario_id = int(data[2])
    
    success = record_scenario_outcome(scenario_id, outcome)
    
    if success:
        scenario = get_scenario(scenario_id)
        outcome_text = {
            "genocide": "⚔️ قتل عام",
            "retreat": "🏃 عقب‌نشینی",
            "draw": "🤝 تساوی"
        }.get(outcome, outcome)
        
        await send_notification(
            context,
            scenario.creator.user_id,
            f"📊 <b>نتیجه سناریو: {outcome_text}</b>"
        )
        
        await _safe_edit_text(query, 
            f"✅ نتیجه ثبت شد: {outcome_text}",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("◀️ بازگشت", callback_data="admin_scenarios")
            ]])
        )
    
    return MAIN_MENU


async def delete_scenario_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تأیید حذف سناریو"""
    query = update.callback_query
    await query.answer()

    scenario_id = int(query.data.replace("delete_scenario_confirm_", ""))
    scenario = get_scenario(scenario_id)
    if not scenario:
        await query.answer("❌ سناریو یافت نشد!", show_alert=True)
        return MAIN_MENU

    tribe_name = scenario.tribe.name if scenario.tribe else "?"
    text = (
        f"🗑️ <b>حذف سناریو</b>\n\n"
        f"آیا از حذف سناریو {tribe_name} ({scenario.operation_type}) مطمئن هستید؟"
    )
    keyboard = [
        [
            InlineKeyboardButton("✅ بله، حذف شود", callback_data=f"delete_scenario_execute_{scenario_id}"),
            InlineKeyboardButton("❌ لغو", callback_data=f"admin_scenario_{scenario_id}")
        ]
    ]
    await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    return MAIN_MENU


async def delete_scenario_execute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """اجرای حذف سناریو"""
    query = update.callback_query
    await query.answer()

    scenario_id = int(query.data.replace("delete_scenario_execute_", ""))
    scenario = get_scenario(scenario_id)
    creator_user_id = scenario.creator.user_id if scenario and scenario.creator else None
    op_type = scenario.operation_type if scenario else "?"

    success = delete_scenario(scenario_id)
    if success:
        if creator_user_id:
            await send_notification(context, creator_user_id, f"🗑️ سناریوی شما ({op_type}) توسط ادمین حذف شد.")
        await _safe_edit_text(query, 
            "✅ سناریو حذف شد.",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("◀️ بازگشت به لیست", callback_data="admin_scenarios")
            ]])
        )
    else:
        await query.answer("❌ خطا در حذف سناریو!", show_alert=True)

    return MAIN_MENU


# ━━━━━━━━━━━━ ارسال پیام سراسری ━━━━━━━━━━━━

async def broadcast_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok_admin, _q = await _require_admin(update)
    if not ok_admin:
        return MAIN_MENU
    """منوی ارسال پیام سراسری"""
    query = update.callback_query
    await query.answer()
    
    text = "💬 <b>ارسال پیام سراسری</b>\n\n"
    text += "پیام خود را بنویسید:"
    
    await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup([[
        InlineKeyboardButton("◀️ بازگشت", callback_data="admin_panel")
    ]]), parse_mode='HTML')
    
    return ADMIN_BROADCAST


async def enter_broadcast_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """ارسال پیام سراسری"""
    if not update.message:
        return ADMIN_BROADCAST

    try:
        message = update.message.text
        if not message:
            await update.message.reply_text("❌ پیام خالی است", reply_markup=get_main_keyboard())
            return await _back_to_admin(update, context)

        users = get_all_users()

        success_count = 0
        failed_count = 0
        for user in users:
            try:
                await context.bot.send_message(
                    user.user_id,
                    f"📢 <b>پیام ادمین</b>\n\n{safe_html(message)}",
                    parse_mode='HTML'
                )
                success_count += 1
            except Exception as e:
                logger.warning(f"⚠️ ارسال به {user.user_id} ناموفق: {e}")
                failed_count += 1

        await update.message.reply_text(
            f"✅ پیام به {success_count} کاربر ارسال شد!\n"
            f"❌ ناموفق: {failed_count}",
            parse_mode='HTML'
        )

        logger.info(f"📢 پیام سراسری: {success_count} موفق، {failed_count} ناموفق")
        return await _back_to_admin(update, context)
    except Exception as e:
        logger.exception(f"❌ enter_broadcast_message error: {e}")
        return await _back_to_admin(update, context)

async def log_all_updates(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.callback_query:
        logger.info(f"🔔 CALLBACK: {update.callback_query.data} | user={update.callback_query.from_user.id}")
    elif update.message:
        if update.message.photo:
            file_id = update.message.photo[-1].file_id
            logger.info(f"📷 PHOTO: file_id={file_id} | user={update.message.from_user.id}")
        else:
            text = update.message.text or "[no text]"
            logger.info(f"💬 MESSAGE: {text} | user={update.message.from_user.id} | chat_id={update.message.chat_id} | chat_type={update.message.chat.type}")


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.error(f"❌ Exception: {context.error}", exc_info=context.error)
    if update and update.callback_query:
        try:
            await update.callback_query.answer("❌ خطای داخلی", show_alert=True)
        except:
            pass



# ━━━━━━━━━━━━━━━━━━ تابع اصلی ━━━━━━━━━━━━━━━━━━



# ━━━━━━━━━━━━━━━━━━━━ Maintenance / Admin commands ━━━━━━━━━━━━━━━━━━━━

async def check_maintenance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Block non-admin users when maintenance mode is ON."""
    from telegram.ext import ApplicationHandlerStop
    try:
        from database import get_bot_state, is_admin

        state = get_bot_state()
        if not state or not state.is_maintenance:
            return

        user_id = None
        if update.callback_query:
            user_id = update.callback_query.from_user.id
        elif update.effective_user:
            user_id = update.effective_user.id

        # Admins can still use the bot
        if user_id and is_admin(user_id):
            return

        text = getattr(state, 'maintenance_message', None) or "🛠️ ربات در حال تعمیر است. لطفاً بعداً تلاش کنید."

        if update.callback_query:
            try:
                await update.callback_query.answer(text, show_alert=True)
            except Exception:
                pass
        elif update.message:
            try:
                await update.message.reply_text(text)
            except Exception:
                pass

        raise ApplicationHandlerStop
    except ApplicationHandlerStop:
        raise
    except Exception as e:
        logger.exception(f"❌ check_maintenance error: {e}")


async def cmd_ping(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: bot status check."""
    user = update.effective_user
    if not user or not is_admin(user.id):
        if update.message:
            await update.message.reply_text("❌ دسترسی غیرمجاز")
        return

    import time
    from database import get_bot_state, get_all_users, get_all_tribes

    start = time.time()
    state = get_bot_state()
    users_count = len(get_all_users() or [])
    tribes_count = len(get_all_tribes() or [])
    latency = (time.time() - start) * 1000

    status = "🛠️ حالت تعمیر" if (state and state.is_maintenance) else "✅ روشن"
    text = (
        "🏓 <b>Pong!</b>\n\n"
        f"📊 وضعیت: {status}\n"
        f"⏱️ زمان پاسخ: {latency:.0f} ms\n"
        f"👥 کاربران: {users_count}\n"
        f"🏰 قبایل: {tribes_count}\n"
        f"🕐 زمان سرور: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    )

    await update.message.reply_text(text, parse_mode='HTML')


async def cmd_off(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: enable maintenance mode."""
    user = update.effective_user
    if not user or not is_admin(user.id):
        if update.message:
            await update.message.reply_text("❌ دسترسی غیرمجاز")
        return

    from database import get_bot_state, set_maintenance

    state = get_bot_state()
    if state and state.is_maintenance:
        await update.message.reply_text(
            "🛠️ ربات از قبل در حالت تعمیر است.\nبرای برگشت به حالت عادی: /on"
        )
        return

    # Optional custom message: /off پیام دلخواه
    message = " ".join(context.args).strip() if context.args else None
    if not message:
        message = "🛠️ ربات در حال تعمیر است. لطفاً بعداً تلاش کنید."

    ok = set_maintenance(True, updated_by=user.id, message=message)
    if ok:
        await update.message.reply_text(
            "🛠️ <b>ربات به حالت تعمیر رفت</b>\n\n"
            "📌 کاربران عادی نمی‌تونن استفاده کنن.\n"
            "📌 ادمین‌ها می‌تونن.\n\n"
            f"📝 پیام: {safe_html(message)}\n\n"
            "🔓 برای برگشت: /on\n"
            "📊 برای چک: /ping",
            parse_mode='HTML'
        )
    else:
        await update.message.reply_text("❌ خطا در تنظیم حالت تعمیر")


async def cmd_on(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: disable maintenance mode."""
    user = update.effective_user
    if not user or not is_admin(user.id):
        if update.message:
            await update.message.reply_text("❌ دسترسی غیرمجاز")
        return

    from database import get_bot_state, set_maintenance

    state = get_bot_state()
    if not state or not state.is_maintenance:
        await update.message.reply_text(
            "✅ ربات از قبل روشن است.\nبرای حالت تعمیر: /off"
        )
        return

    ok = set_maintenance(False, updated_by=user.id)
    if ok:
        await update.message.reply_text(
            "✅ <b>ربات به حالت عادی برگشت</b>\n\n"
            "📌 همه کاربران می‌تونن استفاده کنن.\n\n"
            "📊 برای چک: /ping",
            parse_mode='HTML'
        )
    else:
        await update.message.reply_text("❌ خطا در برگشت به حالت عادی")

# ━━━━━━━━━━━━━━━━━━━━ بازار سیاه ━━━━━━━━━━━━━━━━━━━━

async def black_market_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()
    user = get_user(update.effective_user.id)
    if not user or not user.tribe_id:
        if query:
            await _safe_edit_text(query, "❌ ابتدا باید عضو یک قبیله باشید.", reply_markup=get_main_keyboard(), parse_mode='HTML')
        return MAIN_MENU

    text = (
        "🕶️ <b>بازار سیاه</b>\n\n"
        "<blockquote>"
        "اینجا می‌تونی آیتم‌های خزانه‌ات رو به پلیرهای دیگه بفروشی یا ازشون بخری.\n"
        "• حداکثر ۵ آگهی فعال برای هر پلیر\n"
        "• آیتم هنگام ثبت آگهی از خزانه کم می‌شود\n"
        "• لغو آگهی = برگشت آیتم به خزانه"
        "</blockquote>"
    )
    keyboard = [
        [InlineKeyboardButton("🛒 خرید", callback_data="bm_browse"),
         InlineKeyboardButton("💰 فروش", callback_data="bm_sell")],
        [InlineKeyboardButton("📋 آگهی‌های من", callback_data="bm_my")],
        [InlineKeyboardButton("◀️ بازگشت", callback_data="back_main")]
    ]
    if query:
        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    else:
        await update.effective_chat.send_message(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    return MAIN_MENU


async def bm_sell_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """نمایش آیتم‌های خزانه برای فروش در بازار سیاه"""
    query = update.callback_query
    if query:
        await query.answer()

    try:
        user = get_user(update.effective_user.id)
        if not user or not user.tribe_id:
            if query:
                await query.answer("❌ ابتدا به یک کشور بپیوندید!", show_alert=True)
            return MAIN_MENU

        tribe = user.tribe
        inventory = get_inventory(tribe.tribe_id) or []
        valid_items = [inv for inv in inventory if (inv.quantity or 0) > 0 and inv.item]

        text = "💰 <b>فروش آیتم در بازار سیاه</b>\n\n"
        text += "<blockquote>آیتمی که می‌خواهید بفروشید را انتخاب کنید:</blockquote>\n\n"

        if not valid_items:
            text += "📦 خزانه شما خالی است. ابتدا از بازارچه خرید کنید."
            keyboard = [[InlineKeyboardButton("◀️ بازگشت", callback_data="black_market")]]
            await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
            return MAIN_MENU

        groups = {}
        for inv in valid_items:
            cat = getattr(inv.item, 'category', None) or "سایر"
            groups.setdefault(cat, []).append(inv)

        for cat, items in groups.items():
            text += f"<b>🔹 {safe_html(cat)}:</b>\n"
            for inv in items:
                text += f"<blockquote>• {safe_html(inv.item.name)}: {inv.quantity} عدد</blockquote>\n"
            text += "\n"

        # کیبورد ۲ ستونی (از id عددی آیتم استفاده می‌کنیم تا با جریان خرید/ثبت سازگار بماند)
        keyboard = []
        row = []
        for idx, inv in enumerate(valid_items, 1):
            short_name = inv.item.name[:10] + "..." if len(inv.item.name) > 10 else inv.item.name
            row.append(InlineKeyboardButton(
                f"{idx}. {short_name} ({inv.quantity})",
                callback_data=f"bm_sell_item_{inv.item.id}"
            ))
            if len(row) == 2:
                keyboard.append(row)
                row = []
        if row:
            keyboard.append(row)

        keyboard.append([InlineKeyboardButton("◀️ بازگشت", callback_data="black_market")])

        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ bm_sell_menu error: {e}")
        return MAIN_MENU


async def bm_sell_select_item(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()

    try:
        try:
            item_db_id = int(query.data.replace("bm_sell_item_", ""))
        except Exception:
            if query:
                await query.answer("❌ داده نامعتبر", show_alert=True)
            return MAIN_MENU

        user = get_user(update.effective_user.id)
        if not user or not user.tribe_id:
            if query:
                await query.answer("❌ ابتدا به یک کشور بپیوندید!", show_alert=True)
            return MAIN_MENU

        tribe = user.tribe
        inventory = get_inventory(tribe.tribe_id) or []
        inv = next((i for i in inventory if i.item and getattr(i.item, 'id', None) == item_db_id), None)

        if not inv or (inv.quantity or 0) <= 0:
            if query:
                await query.answer("❌ شما این آیتم را در خزانه ندارید!", show_alert=True)
            return MAIN_MENU

        item = inv.item
        context.user_data['bm_item_db_id'] = item.id
        context.user_data['bm_item_name'] = item.name
        context.user_data['bm_have'] = inv.quantity

        text = f"💰 <b>فروش {safe_html(item.name)}</b>\n\n"
        text += "<blockquote>"
        text += f"📦 موجودی شما: {inv.quantity} عدد\n"
        text += "</blockquote>\n\n"
        text += "چند عدد می‌خواهید بفروشید؟ (عدد را وارد کنید)"

        await _safe_edit_text(
            query, text,
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("◀️ بازگشت", callback_data="bm_sell")
            ]]),
            parse_mode='HTML'
        )
        return BM_ENTERING_QTY
    except Exception as e:
        logger.exception(f"❌ bm_sell_select_item error: {e}")
        return MAIN_MENU


async def bm_receive_qty(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    if not msg:
        return BM_ENTERING_QTY
    try:
        qty = int((msg.text or "").strip())
    except Exception:
        await msg.reply_text("❌ عدد معتبر وارد کنید.")
        return BM_ENTERING_QTY
    have = int(context.user_data.get('bm_have', 0))
    if qty <= 0 or qty > have:
        await msg.reply_text(f"❌ تعداد نامعتبر است. (موجودی: {have})")
        return BM_ENTERING_QTY
    context.user_data['bm_qty'] = qty
    await msg.reply_text("✅ تعداد ثبت شد.\n\n💵 قیمت هر واحد را وارد کنید (سکه):\nمثال: 500")
    return BM_ENTERING_PRICE


async def bm_receive_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    if not msg:
        return BM_ENTERING_PRICE
    try:
        price = float((msg.text or "").strip().replace(',', ''))
    except Exception:
        await msg.reply_text("❌ قیمت نامعتبر است. عدد وارد کنید.")
        return BM_ENTERING_PRICE
    if price <= 0:
        await msg.reply_text("❌ قیمت باید بیشتر از 0 باشد.")
        return BM_ENTERING_PRICE

    user = get_user(update.effective_user.id)
    if not user or not user.tribe_id:
        await msg.reply_text("❌ ابتدا باید عضو قبیله باشید.")
        return MAIN_MENU

    item_db_id = context.user_data.get('bm_item_db_id')
    qty = int(context.user_data.get('bm_qty', 0))
    item_name = context.user_data.get('bm_item_name', 'آیتم')
    if not item_db_id or qty <= 0:
        await msg.reply_text("❌ اطلاعات فروش ناقص است. دوباره تلاش کنید.")
        return MAIN_MENU

    my_listings = get_user_active_listings(update.effective_user.id) or []
    try:
        from config import BLACK_MARKET_MAX_LISTINGS
        max_listings = int(BLACK_MARKET_MAX_LISTINGS)
    except Exception:
        max_listings = 5
    if len(my_listings) >= max_listings:
        await msg.reply_text("❌ شما به حد مجاز ۵ آگهی رسیده‌اید. لطفاً ابتدا یکی از آگهی‌های خود را از بخش «آگهی‌های من» حذف کنید.")
        return MAIN_MENU

    res = add_black_market_listing(update.effective_user.id, int(item_db_id), qty, price)
    if not res or not res[0]:
        err = res[1] if res and len(res) > 1 else "خطا"
        await msg.reply_text(f"❌ {safe_html(err)}", parse_mode='HTML')
        return MAIN_MENU

    total = qty * price
    await msg.reply_text(
        f"✅ <b>آگهی ثبت شد</b>\n\n"
        f"<blockquote>📦 {safe_html(item_name)}\n🔢 تعداد: {qty}\n💵 قیمت واحد: {price:,.0f}\n💰 کل: {total:,.0f}</blockquote>",
        parse_mode='HTML'
    )

    # post to channel
    try:
        import os
        from config import BLACK_MARKET_BANNER_PATH, CHANNEL_ID
        seller_name = update.effective_user.username or update.effective_user.full_name or str(update.effective_user.id)
        tribe_name = user.tribe.name if user.tribe else "-"
        caption = (
            "🕶️ <b>آگهی جدید بازار سیاه</b>\n\n"
            f"<blockquote>"
            f"👤 فروشنده: {safe_html(seller_name)}\n"
            f"🏰 قبیله: {safe_html(tribe_name)}\n"
            f"📦 آیتم: {safe_html(item_name)}\n"
            f"🔢 تعداد: {qty}\n"
            f"💵 قیمت واحد: {price:,.0f} سکه\n"
            f"💰 قیمت کل: {total:,.0f} سکه"
            f"</blockquote>"
        )
        if os.path.exists(BLACK_MARKET_BANNER_PATH):
            with open(BLACK_MARKET_BANNER_PATH, 'rb') as photo:
                await context.bot.send_photo(
                    chat_id=CHANNEL_ID,
                    photo=photo,
                    caption=caption,
                    parse_mode='HTML'
                )
        else:
            await context.bot.send_message(chat_id=CHANNEL_ID, text=caption, parse_mode='HTML')
    except Exception as e:
        logger.warning(f"BM channel post failed: {e}")

    for k in ['bm_item_db_id', 'bm_item_name', 'bm_have', 'bm_qty']:
        context.user_data.pop(k, None)
    return MAIN_MENU


async def bm_my_listings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()
    listings = get_user_active_listings(update.effective_user.id) or []
    text = "📋 <b>آگهی‌های من</b>\n\n"
    if not listings:
        text += "<blockquote>آگهی فعالی ندارید.</blockquote>"
    buttons = []
    for idx, l in enumerate(listings, start=1):
        iname = l.item.name if l.item else "?"
        total = (l.price_per_unit or 0) * (l.quantity or 0)
        text += (
            f"<blockquote><b>{idx}. {safe_html(iname)}</b>\n"
            f"🔢 {l.quantity} | 💵 واحد: {l.price_per_unit:,.0f} | 💰 کل: {total:,.0f}</blockquote>\n"
        )
        buttons.append(InlineKeyboardButton(f"🗑️ حذف {idx}", callback_data=f"bm_cancel_{l.id}"))
    keyboard = []
    row = []
    for b in buttons:
        row.append(b)
        if len(row) == 2:
            keyboard.append(row); row = []
    if row:
        keyboard.append(row)
    keyboard.append([InlineKeyboardButton("◀️ بازگشت", callback_data="black_market")])
    await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    return MAIN_MENU


async def bm_cancel_listing_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()
    try:
        listing_id = int(query.data.replace("bm_cancel_", ""))
    except ValueError:
        return MAIN_MENU
    ok, msg = cancel_black_market_listing(listing_id, update.effective_user.id)
    if query:
        await query.answer(msg, show_alert=True)
    return await bm_my_listings(update, context)


async def bm_browse_listings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()
    listings = get_active_black_market_listings(exclude_user_id=update.effective_user.id) or []
    text = "🛒 <b>خرید از بازار سیاه</b>\n\n"
    if not listings:
        text += "<blockquote>آگهی فعالی وجود ندارد.</blockquote>"
    buttons = []
    for idx, l in enumerate(listings[:20], start=1):
        iname = l.item.name if l.item else "?"
        try:
            seller_tribe = l.seller.tribe.name if l.seller and l.seller.tribe else None
            seller_name = seller_tribe or (l.seller.username if l.seller and l.seller.username else (str(l.seller.user_id) if l.seller else "?"))
        except Exception:
            seller_name = (l.seller.username if getattr(l, 'seller', None) and l.seller.username else (str(getattr(l.seller,'user_id','?')) if getattr(l,'seller',None) else "?"))
        total = (l.price_per_unit or 0) * (l.quantity or 0)
        text += (
            f"<blockquote><b>{idx}. {safe_html(iname)}</b>\n"
            f"👤 {safe_html(seller_name)} | 🔢 {l.quantity}\n"
            f"💵 واحد: {l.price_per_unit:,.0f} | 💰 کل: {total:,.0f}</blockquote>\n"
        )
        buttons.append(InlineKeyboardButton(f"{idx}. {iname[:12]}", callback_data=f"bm_buy_{l.id}"))
    keyboard = []
    row = []
    for b in buttons:
        row.append(b)
        if len(row) == 2:
            keyboard.append(row); row = []
    if row:
        keyboard.append(row)
    keyboard.append([InlineKeyboardButton("◀️ بازگشت", callback_data="black_market")])
    await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    return MAIN_MENU


async def bm_buy_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()
    try:
        listing_id = int(query.data.replace("bm_buy_", ""))
    except ValueError:
        return MAIN_MENU
    listings = get_active_black_market_listings() or []
    listing = next((l for l in listings if l.id == listing_id), None)
    if not listing:
        await _safe_edit_text(query, "❌ این آگهی دیگر فعال نیست.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data="bm_browse")]]), parse_mode='HTML')
        return MAIN_MENU
    iname = listing.item.name if listing.item else "?"
    total = (listing.price_per_unit or 0) * (listing.quantity or 0)
    text = (
        f"🛒 <b>تأیید خرید</b>\n\n"
        f"<blockquote>📦 {safe_html(iname)}\n🔢 تعداد: {listing.quantity}\n💰 قیمت کل: {total:,.0f} سکه</blockquote>"
    )
    keyboard = [
        [InlineKeyboardButton("✅ تأیید خرید", callback_data=f"bm_buyok_{listing_id}")],
        [InlineKeyboardButton("❌ انصراف", callback_data="bm_browse")]
    ]
    await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    return MAIN_MENU


async def bm_buy_execute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()
    try:
        listing_id = int(query.data.replace("bm_buyok_", ""))
    except ValueError:
        return MAIN_MENU
    res = buy_black_market_listing(listing_id, update.effective_user.id)
    ok = bool(res and res[0])
    msg = res[1] if res and len(res) > 1 else ""
    meta = res[2] if res and len(res) > 2 and isinstance(res[2], dict) else {}
    if not ok:
        await _safe_edit_text(query, f"❌ {safe_html(msg)}", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت", callback_data="bm_browse")]]), parse_mode='HTML')
        return MAIN_MENU

    text = (
        "✅ <b>خرید انجام شد</b>\n\n"
        f"<blockquote>📦 {safe_html(meta.get('item_name','آیتم'))}\n"
        f"🔢 {meta.get('quantity',0)}\n"
        f"💰 {float(meta.get('total_price',0)):,.0f} سکه</blockquote>"
    )
    await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ بازگشت به بازار سیاه", callback_data="black_market")]]), parse_mode='HTML')

    seller_id = meta.get('seller_user_id')
    if seller_id:
        try:
            buyer_name = update.effective_user.username or update.effective_user.full_name or str(update.effective_user.id)
            await context.bot.send_message(
                chat_id=seller_id,
                text=(
                    "🕶️ <b>آگهی بازار سیاه شما خرید شد!</b>\n\n"
                    f"<blockquote>📦 {safe_html(meta.get('item_name','آیتم'))}\n"
                    f"🔢 {meta.get('quantity',0)}\n"
                    f"💰 {float(meta.get('total_price',0)):,.0f} سکه\n"
                    f"👤 خریدار: {safe_html(buyer_name)}</blockquote>"
                ),
                parse_mode='HTML'
            )
        except Exception as e:
            logger.warning(f"BM seller notify failed: {e}")
    return MAIN_MENU

# ━━━━━━━━━━━━━━━━━━━━ Admin Black Market ━━━━━━━━━━━━━━━━━━━━

async def admin_black_market(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()

    if not is_admin(query.from_user.id):
        if query:
            await query.answer("❌ دسترسی غیرمجاز", show_alert=True)
        return MAIN_MENU

    try:
        data = query.data if query else ""
        page = 0
        if data.startswith("admin_bm_page_"):
            try:
                page = int(data.replace("admin_bm_page_", ""))
            except ValueError:
                page = 0

        from database import get_active_black_market_listings
        listings = get_active_black_market_listings() or []
        total = len(listings)

        ITEMS_PER_PAGE = 10
        total_pages = (total + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
        if total_pages <= 0:
            total_pages = 1
            page = 0
        if page < 0:
            page = 0
        if page >= total_pages:
            page = total_pages - 1

        start_idx = page * ITEMS_PER_PAGE
        end_idx = start_idx + ITEMS_PER_PAGE
        page_items = listings[start_idx:end_idx]

        text = "🕶️ <b>مدیریت بازار سیاه</b>\n"
        if total_pages > 1:
            text += f"📄 صفحه {page + 1} از {total_pages}\n"
        text += f"📊 تعداد کل آگهی‌ها: {total}\n\n"

        if not page_items:
            text += "<blockquote>هیچ آگهی فعالی وجود ندارد.</blockquote>"

        keyboard = []
        row = []

        for idx, listing in enumerate(page_items, start=start_idx + 1):
            try:
                seller_tribe = listing.seller.tribe.name if listing.seller and listing.seller.tribe else None
                seller_name = seller_tribe or (listing.seller.username if listing.seller else "نامشخص")
            except Exception:
                seller_name = listing.seller.username if getattr(listing, 'seller', None) else "نامشخص"
            item_name = listing.item.name if listing.item else "نامشخص"
            total_price = (listing.price_per_unit or 0) * (listing.quantity or 0)

            text += "<blockquote>"
            text += f"<b>{idx}. {safe_html(item_name)}</b> (تعداد: {listing.quantity})\n"
            text += f"👤 فروشنده: {safe_html(seller_name)}\n"
            text += f"💵 قیمت واحد: {listing.price_per_unit:,.0f} | کل: {total_price:,.0f}\n"
            text += "</blockquote>\n"

            row.append(InlineKeyboardButton(f"❌ حذف {idx}", callback_data=f"admin_bm_del_{listing.id}"))
            if len(row) == 2:
                keyboard.append(row)
                row = []

        if row:
            keyboard.append(row)

        if total_pages > 1:
            nav = []
            if page > 0:
                nav.append(InlineKeyboardButton("⬅️ قبلی", callback_data=f"admin_bm_page_{page-1}"))
            nav.append(InlineKeyboardButton(f"📄 {page+1}/{total_pages}", callback_data="admin_noop"))
            if page < total_pages - 1:
                nav.append(InlineKeyboardButton("بعدی ➡️", callback_data=f"admin_bm_page_{page+1}"))
            keyboard.append(nav)

        keyboard.append([InlineKeyboardButton("◀️ بازگشت به پنل", callback_data="admin_panel")])

        await _safe_edit_text(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
        return MAIN_MENU
    except Exception as e:
        logger.exception(f"❌ admin_black_market error: {e}")
        return MAIN_MENU


async def admin_bm_delete(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()

    if not is_admin(query.from_user.id):
        if query:
            await query.answer("❌ دسترسی غیرمجاز", show_alert=True)
        return MAIN_MENU

    try:
        listing_id = int(query.data.replace("admin_bm_del_", ""))

        # Admin delete: return item to seller tribe inventory, then deactivate listing.
        from database import SessionLocal
        from models import BlackMarketListing, Inventory, User
        session = SessionLocal()
        try:
            listing = session.query(BlackMarketListing).filter(
                BlackMarketListing.id == listing_id,
                BlackMarketListing.is_active == True
            ).first()
            if not listing:
                if query:
                    await query.answer("❌ آگهی یافت نشد/فعال نیست", show_alert=True)
                return await admin_black_market(update, context)

            seller = session.query(User).filter(User.id == listing.seller_id).first()
            if seller and seller.tribe_id:
                inv = session.query(Inventory).filter(
                    Inventory.tribe_id == seller.tribe_id,
                    Inventory.item_id == listing.item_id
                ).first()
                if inv:
                    inv.quantity += listing.quantity
                else:
                    session.add(Inventory(tribe_id=seller.tribe_id, item_id=listing.item_id, quantity=listing.quantity))

            listing.is_active = False
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

        if query:
            await query.answer("✅ آگهی حذف شد و آیتم به خزانه فروشنده برگشت.", show_alert=True)

        # refresh page 0
        query.data = "admin_bm_page_0"
        return await admin_black_market(update, context)
    except Exception as e:
        logger.exception(f"❌ admin_bm_delete error: {e}")
        return MAIN_MENU
def main():
    """تابع اصلی برای راه‌اندازی ربات"""
    
    # مقدار دهی دیتابیس
    init_db()
    
    # ایجاد برنامه
    builder = (
        Application.builder()
        .token(TOKEN)
        .connect_timeout(30.0)
        .read_timeout(30.0)
        .write_timeout(30.0)
        .pool_timeout(30.0)
    )
    # اگه PROXY_URL توی config هست (از قبل)، شرطی نگه دار
    try:
        from config import PROXY_URL
        if PROXY_URL:
            builder = builder.proxy(PROXY_URL).get_updates_proxy(PROXY_URL)
    except ImportError:
        pass
    app = builder.build()
    
    # لاگ همه آپدیت‌ها قبل از هر handler
    # middleware: maintenance mode (blocks non-admins)
    app.add_handler(TypeHandler(Update, check_maintenance), group=-100)
    app.add_handler(TypeHandler(Update, anti_spam_middleware), group=-50)

    app.add_handler(TypeHandler(Update, log_all_updates), group=-1)

    # conversation handler برای گردش‌کارهای چندمرحله‌ای
    # Admin commands (private + groups)
    app.add_handler(CommandHandler("ping", cmd_ping, filters=filters.ChatType.PRIVATE | filters.ChatType.GROUPS))
    app.add_handler(CommandHandler("off", cmd_off, filters=filters.ChatType.PRIVATE | filters.ChatType.GROUPS))
    app.add_handler(CommandHandler("on", cmd_on, filters=filters.ChatType.PRIVATE | filters.ChatType.GROUPS))

    registration_conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            SELECTING_TEAM: [
                CallbackQueryHandler(select_team, pattern="^team_"),
                CallbackQueryHandler(go_back, pattern="^back_")
            ],
            SELECTING_TRIBE: [
                CallbackQueryHandler(select_tribe, pattern="^tribe_"),
                CallbackQueryHandler(go_back, pattern="^back_")
            ],
            ENTERING_INVITE_CODE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, enter_invite_code),
                CallbackQueryHandler(go_back, pattern="^back_tribe$")
            ],
            MAIN_MENU: [
                CallbackQueryHandler(start_game, pattern="^start_game$"),
                CallbackQueryHandler(show_inventory, pattern="^inventory$"),
                CallbackQueryHandler(show_shop, pattern="^shop$"),
                CallbackQueryHandler(show_income_menu, pattern="^income$"),
                CallbackQueryHandler(announcement_menu, pattern="^announcement$"),
                CallbackQueryHandler(scenario_menu, pattern="^scenario$"),
                CallbackQueryHandler(scenario_locked, pattern="^scenario_locked_"),
                CallbackQueryHandler(transfer_menu, pattern="^transfer$"),
                CallbackQueryHandler(show_profile, pattern="^profile$"),
                CallbackQueryHandler(black_market_menu, pattern="^black_market$"),
                CallbackQueryHandler(bm_sell_menu, pattern="^bm_sell$"),
                CallbackQueryHandler(bm_sell_select_item, pattern="^bm_sell_item_"),
                CallbackQueryHandler(bm_my_listings, pattern="^bm_my$"),
                CallbackQueryHandler(bm_cancel_listing_handler, pattern="^bm_cancel_"),
                CallbackQueryHandler(bm_browse_listings, pattern="^bm_browse$"),
                CallbackQueryHandler(bm_buy_execute, pattern="^bm_buyok_"),
                CallbackQueryHandler(bm_buy_confirm, pattern="^bm_buy_"),
                CallbackQueryHandler(tutorial, pattern="^tutorial$"),
                CallbackQueryHandler(tutorial_topic, pattern="^tut_"),
                CallbackQueryHandler(admin_panel, pattern="^admin_panel$"),

                # سناریو
                CallbackQueryHandler(scenario_type_selected, pattern="^scenario_type_"),
                CallbackQueryHandler(scenario_continue_desc, pattern="^scenario_continue_desc$"),
                CallbackQueryHandler(scenario_back_forces, pattern="^scenario_back_forces$"),
                CallbackQueryHandler(add_force, pattern="^add_force_"),

                # بازارچه (pattern خاصتر قبل از عمومیتر)
                CallbackQueryHandler(show_shop_category, pattern="^shop_cat_page_"),
                CallbackQueryHandler(show_shop_category, pattern="^shop_cat_"),
                CallbackQueryHandler(shop_noop, pattern="^shop_noop$"),
                CallbackQueryHandler(shop_item_selected, pattern="^shop_item_"),
                # confirm_buy_income خاصتر است و باید قبل confirm_buy بیاید
                CallbackQueryHandler(confirm_buy_income, pattern="^confirm_buy_income_"),
                CallbackQueryHandler(confirm_buy, pattern="^confirm_buy_"),

                # درآمد
                CallbackQueryHandler(buy_income, pattern="^buy_income$"),
                CallbackQueryHandler(buy_income_select, pattern="^buy_income_select_"),

                # انتقال
                CallbackQueryHandler(transfer_select_quantity, pattern="^transfer_item_"),
                CallbackQueryHandler(confirm_transfer, pattern="^transfer_to_"),

                # ادمین - قبایل
                CallbackQueryHandler(admin_manage_tribes, pattern="^admin_tribes_team_"),
                CallbackQueryHandler(admin_manage_tribes, pattern="^admin_tribes_page_"),
                CallbackQueryHandler(admin_manage_tribes, pattern="^admin_tribes$"),
                CallbackQueryHandler(admin_tribe_details, pattern="^admin_tribe_full_"),
                CallbackQueryHandler(admin_tribe_details, pattern="^admin_tribe_"),
                CallbackQueryHandler(admin_rename_tribe, pattern="^admin_rename_tribe_"),
                CallbackQueryHandler(admin_set_budget, pattern="^admin_set_budget_"),
                CallbackQueryHandler(admin_create_tribe, pattern="^admin_create_tribe$"),
                CallbackQueryHandler(admin_create_tribe_team, pattern="^admin_create_tribe_team_"),
                CallbackQueryHandler(admin_create_tribe_private, pattern="^admin_create_tribe_private_"),
                CallbackQueryHandler(admin_delete_tribe_confirm, pattern="^admin_delete_tribe_confirm_"),
                CallbackQueryHandler(admin_delete_tribe_execute, pattern="^admin_delete_tribe_execute_"),

                # ادمین - قفل قبیله و کد دعوت
                CallbackQueryHandler(admin_lock_tribe, pattern="^admin_lock_tribe_"),
                CallbackQueryHandler(admin_unlock_tribe, pattern="^admin_unlock_tribe_"),
                CallbackQueryHandler(admin_gen_invite, pattern="^admin_gen_invite_"),
                CallbackQueryHandler(admin_invite_expiry, pattern="^admin_invite_expiry_"),
                CallbackQueryHandler(admin_list_invites, pattern="^admin_list_invites_"),
                CallbackQueryHandler(admin_delete_invite, pattern="^admin_delete_invite_"),

                # ادمین - بازارچه
                CallbackQueryHandler(admin_manage_shop, pattern="^admin_shop_team_"),
                CallbackQueryHandler(admin_manage_shop, pattern="^admin_shop_page_"),
                CallbackQueryHandler(admin_manage_shop, pattern="^admin_shop$"),
                CallbackQueryHandler(admin_black_market, pattern="^admin_bm_page_"),
                CallbackQueryHandler(admin_bm_delete, pattern="^admin_bm_del_"),
                CallbackQueryHandler(admin_black_market, pattern="^admin_black_market$"),
                CallbackQueryHandler(admin_item_details, pattern="^admin_item_"),
                CallbackQueryHandler(admin_add_item, pattern="^admin_add_item$"),
                CallbackQueryHandler(admin_add_item_team, pattern="^admin_add_item_team_"),
                CallbackQueryHandler(admin_change_price, pattern="^admin_change_price_"),
                CallbackQueryHandler(admin_delete_item_confirm, pattern="^admin_delete_item_confirm_"),
                CallbackQueryHandler(admin_delete_item_execute, pattern="^admin_delete_item_execute_"),

                # ادمین - معادن
                CallbackQueryHandler(admin_manage_income, pattern="^admin_income_team_"),
                CallbackQueryHandler(admin_manage_income, pattern="^admin_income_page_"),
                CallbackQueryHandler(admin_manage_income, pattern="^admin_income$"),
                CallbackQueryHandler(admin_send_income_all, pattern="^admin_send_income_all$"),
                CallbackQueryHandler(admin_income_details, pattern="^admin_income_detail_"),
                CallbackQueryHandler(admin_upgrade_income, pattern="^admin_upgrade_income_"),
                CallbackQueryHandler(admin_delete_income_confirm, pattern="^admin_delete_income_confirm_"),
                CallbackQueryHandler(admin_delete_income_execute, pattern="^admin_delete_income_execute_"),

                # ادمین - ادمین‌ها
                CallbackQueryHandler(admin_manage_admins, pattern="^admin_admins_page_"),
                CallbackQueryHandler(admin_manage_admins, pattern="^admin_admins$"),
                CallbackQueryHandler(admin_add_admin, pattern="^admin_add_admin$"),
                CallbackQueryHandler(admin_remove_admin_confirm, pattern="^admin_remove_admin_confirm_"),
                CallbackQueryHandler(admin_remove_admin_execute, pattern="^admin_remove_admin_execute_"),

                # ادمین - دارایی/دسته‌بندی
                CallbackQueryHandler(admin_manage_inventory, pattern="^admin_inventory_team_"),
                CallbackQueryHandler(admin_manage_inventory, pattern="^admin_inventory$"),
                CallbackQueryHandler(admin_inventory_view, pattern="^admin_inventory_view_"),
                CallbackQueryHandler(admin_clear_inventory_confirm, pattern="^admin_clear_inventory_confirm_"),
                CallbackQueryHandler(admin_clear_inventory_execute, pattern="^admin_clear_inventory_execute_"),
                # ادمین - انواع سناریو (خاصترها قبل از عمومیترها)
                CallbackQueryHandler(admin_lock_cat, pattern="^admin_lock_cat_"),
                CallbackQueryHandler(admin_unlock_cat, pattern="^admin_unlock_cat_"),
                CallbackQueryHandler(admin_set_group, pattern="^admin_set_group_"),
                CallbackQueryHandler(admin_remove_group, pattern="^admin_remove_group_"),
                CallbackQueryHandler(admin_delete_category_confirm, pattern="^admin_delete_cat_confirm_"),
                CallbackQueryHandler(admin_delete_category_execute, pattern="^admin_delete_cat_execute_"),
                CallbackQueryHandler(admin_category_details, pattern="^admin_cat_"),
                CallbackQueryHandler(admin_manage_categories, pattern="^admin_categories_page_"),
                CallbackQueryHandler(admin_manage_categories, pattern="^admin_categories$"),

                # ادمین - پلیرها/سناریوها
                CallbackQueryHandler(admin_manage_players, pattern="^admin_players_team_"),
                CallbackQueryHandler(admin_manage_players, pattern="^admin_players_page_"),
                CallbackQueryHandler(admin_manage_players, pattern="^admin_players$"),
                CallbackQueryHandler(process_change_tribe, pattern="^admin_change_tribe_to_"),
                CallbackQueryHandler(admin_change_tribe, pattern="^admin_change_tribe_"),
                CallbackQueryHandler(admin_player_options, pattern="^admin_player_"),
                CallbackQueryHandler(admin_noop, pattern="^admin_noop$"),
                CallbackQueryHandler(admin_change_money, pattern="^admin_change_money_"),
                CallbackQueryHandler(admin_delete_player, pattern="^admin_delete_player_"),
                CallbackQueryHandler(confirm_delete_player, pattern="^confirm_delete_"),
                CallbackQueryHandler(admin_manage_scenarios, pattern="^admin_scenarios_team_"),
                CallbackQueryHandler(admin_manage_scenarios, pattern="^admin_scenarios_page_"),
                CallbackQueryHandler(admin_manage_scenarios, pattern="^admin_scenarios$"),
                CallbackQueryHandler(admin_all_scenarios, pattern="^admin_all_scenarios_page_"),
                CallbackQueryHandler(admin_all_scenarios, pattern="^admin_all_scenarios$"),
                CallbackQueryHandler(admin_scenario_details, pattern="^admin_scenario_"),
                CallbackQueryHandler(approve_scenario, pattern="^approve_scenario_"),
                CallbackQueryHandler(reject_scenario, pattern="^reject_scenario_"),
                CallbackQueryHandler(record_outcome, pattern="^outcome_scenario_"),
                CallbackQueryHandler(set_outcome, pattern="^outcome_"),
                CallbackQueryHandler(delete_scenario_confirm, pattern="^delete_scenario_confirm_"),
                CallbackQueryHandler(delete_scenario_execute, pattern="^delete_scenario_execute_"),
                CallbackQueryHandler(broadcast_menu, pattern="^admin_broadcast$"),

                CallbackQueryHandler(go_back, pattern="^back_"),
                CallbackQueryHandler(main_menu, pattern="^main_menu$"),
            ],
            SCENARIO_SELECT_FORCES: [
                CallbackQueryHandler(scenario_continue_desc, pattern="^scenario_continue_desc$"),
                CallbackQueryHandler(scenario_back_forces, pattern="^scenario_back_forces$"),
                CallbackQueryHandler(add_force, pattern="^add_force_"),
                CallbackQueryHandler(go_back, pattern="^back_"),
            ],
            SCENARIO_ENTERING_FORCE_QTY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, enter_force_qty),
                CallbackQueryHandler(scenario_back_forces, pattern="^scenario_back_forces$"),
                CallbackQueryHandler(go_back, pattern="^back_"),
            ],
            SCENARIO_ENTERING_DESCRIPTION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, enter_scenario_description),
                CallbackQueryHandler(scenario_back_forces, pattern="^scenario_back_forces$"),
                CallbackQueryHandler(go_back, pattern="^back_"),
            ],
            ANNOUNCEMENT_ENTERING_TITLE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, enter_announcement_title),
                CallbackQueryHandler(go_back, pattern="^back_main$")
            ],
            ANNOUNCEMENT_ENTERING_CONTENT: [
                MessageHandler((filters.TEXT | filters.PHOTO) & ~filters.COMMAND, enter_announcement_content),
                CallbackQueryHandler(go_back, pattern="^back_main$")
            ],
            SHOP_ENTERING_QUANTITY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, enter_shop_quantity),
                CallbackQueryHandler(go_back, pattern="^back_shop$")
            ],
            INCOME_ENTERING_QUANTITY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, enter_income_quantity),
                CallbackQueryHandler(buy_income, pattern="^buy_income$"),
                CallbackQueryHandler(go_back, pattern="^back_")
            ],
            TRANSFER_SELECT_QUANTITY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, enter_transfer_quantity),
                CallbackQueryHandler(go_back, pattern="^back_transfer$")
            ],
            ADMIN_BROADCAST: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, enter_broadcast_message),
                CallbackQueryHandler(go_back, pattern="^back_main$")
            ],
            ADMIN_ENTERING_MONEY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_money_change),
                CallbackQueryHandler(go_back, pattern="^admin_players$"),
            ],
            BM_ENTERING_QTY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, bm_receive_qty),
                CallbackQueryHandler(black_market_menu, pattern="^black_market$")
            ],
            BM_ENTERING_PRICE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, bm_receive_price),
                CallbackQueryHandler(black_market_menu, pattern="^black_market$")
            ],
            ADMIN_ENTERING_REJECT_REASON: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, enter_reject_reason),
                CallbackQueryHandler(go_back, pattern="^back_"),
            ],
            ADMIN_ENTERING_TRIBE_NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_create_tribe_name),
                CallbackQueryHandler(go_back, pattern="^admin_tribes$"),
            ],
            ADMIN_ENTERING_TRIBE_PRIVATE: [
                CallbackQueryHandler(admin_create_tribe_private, pattern="^admin_create_tribe_private_"),
                CallbackQueryHandler(go_back, pattern="^admin_tribes$"),
            ],
            ADMIN_ENTERING_BUDGET: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_set_budget),
                CallbackQueryHandler(go_back, pattern="^admin_tribes$"),
            ],
            ADMIN_ENTERING_ITEM_ID: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_add_item_id),
                CallbackQueryHandler(go_back, pattern="^admin_shop$"),
            ],
            ADMIN_ENTERING_ITEM_NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_add_item_name),
                CallbackQueryHandler(go_back, pattern="^admin_shop$"),
            ],
            ADMIN_ENTERING_ITEM_CATEGORY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_add_item_category),
                CallbackQueryHandler(go_back, pattern="^admin_shop$"),
            ],
            ADMIN_ENTERING_ITEM_PRICE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_add_item_price),
                CallbackQueryHandler(go_back, pattern="^admin_shop$"),
            ],
            ADMIN_ENTERING_ITEM_DESC: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_add_item_desc),
                CallbackQueryHandler(go_back, pattern="^admin_shop$"),
            ],
            ADMIN_ENTERING_PRICE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_change_price),
                CallbackQueryHandler(go_back, pattern="^admin_shop$"),
            ],
            ADMIN_ENTERING_ADMIN_ID: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_add_admin),
                CallbackQueryHandler(go_back, pattern="^admin_admins$"),
            ],
            ADMIN_ADD_CATEGORY_ID: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_add_category_id),
                CallbackQueryHandler(go_back, pattern="^admin_categories$"),
            ],
            ADMIN_ADD_CATEGORY_NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_add_category_name),
                CallbackQueryHandler(go_back, pattern="^admin_categories$"),
            ],
            ADMIN_ADD_CATEGORY_LINK: [
                MessageHandler(filters.TEXT | filters.COMMAND, process_add_category_link),
                CallbackQueryHandler(go_back, pattern="^admin_categories$"),
            ],
            ADMIN_EDIT_CATEGORY_NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_edit_category_name),
                CallbackQueryHandler(go_back, pattern="^admin_categories$"),
            ],
            ADMIN_EDIT_CATEGORY_LINK: [
                MessageHandler(filters.TEXT | filters.COMMAND, process_edit_category_link),
                CallbackQueryHandler(go_back, pattern="^admin_categories$"),
            ],
            ADMIN_ENTERING_GROUP_ID: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, admin_enter_group_id),
                CallbackQueryHandler(go_back, pattern="^back_"),
            ],
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            CallbackQueryHandler(go_back, pattern="^back_main$"),
        ],
        allow_reentry=True
    )
    
    app.add_handler(registration_conv)

    # هندلرهای دکمه‌های ادمین در گروه (بیرون از ConversationHandler)
    app.add_handler(CallbackQueryHandler(scenario_review, pattern="^scenario_review_"))
    app.add_handler(CallbackQueryHandler(scenario_complete, pattern="^scenario_complete_"))

    # رد سناریو از گروه: ConversationHandler جداگانه برای دریافت دلیل
    reject_reason_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(scenario_reject, pattern="^scenario_reject_")],
        states={
            ADMIN_ENTERING_REJECT_REASON: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, enter_reject_reason),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        per_message=False,
        allow_reentry=True,
    )
    app.add_handler(reject_reason_conv)
    
    # معالج خطا
    app.add_error_handler(error_handler)
    
    # راه‌اندازی ربات
    logger.info("🤖 ربات SAGA شروع شد...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
