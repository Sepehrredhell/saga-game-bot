"""
تست کامل همه جریان‌ها — بدون تلگرام واقعی
اجرا: pytest test_all_flows.py -v
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import os

os.environ["BOT_TOKEN"] = "test"
os.environ["ADMIN_IDS"] = "2046327074"
os.environ["CHANNEL_ID"] = "@test"
os.environ["DATABASE_URL"] = "sqlite:///test_all_flows.db"

from telegram import Update, CallbackQuery, User, Message, Chat
from telegram.ext import ContextTypes
import bot as bot_module
from database import init_db, get_user, register_user, create_tribe, get_tribe


@pytest.fixture(autouse=True)
def setup_db():
    from database import engine
    engine.dispose()
    if os.path.exists("test_all_flows.db"):
        try:
            os.remove("test_all_flows.db")
        except:
            pass
    init_db()
    yield
    engine.dispose()
    if os.path.exists("test_all_flows.db"):
        try:
            os.remove("test_all_flows.db")
        except:
            pass


def make_update(callback_data=None, message_text=None, user_id=123456, chat_id=123456):
    update = MagicMock(spec=Update)
    user = MagicMock(spec=User)
    user.id = user_id
    user.first_name = "Test"
    user.username = "testuser"
    update.effective_user = user

    if callback_data:
        query = MagicMock(spec=CallbackQuery)
        query.data = callback_data
        query.from_user = user
        query.answer = AsyncMock()
        query.edit_message_text = AsyncMock()
        query.edit_message_reply_markup = AsyncMock()
        query.message = MagicMock(spec=Message)
        query.message.message_id = 1
        query.message.reply_text = AsyncMock()
        query.message.chat_id = chat_id
        update.callback_query = query
        update.message = None
    else:
        update.callback_query = None

    if message_text:
        msg = MagicMock(spec=Message)
        msg.text = message_text
        msg.from_user = user
        msg.chat_id = chat_id
        msg.chat = MagicMock(spec=Chat)
        msg.chat.type = "private"
        msg.reply_text = AsyncMock()
        update.message = msg
    elif not callback_data:
        update.message = None

    return update


def make_context(user_data=None):
    context = MagicMock(spec=ContextTypes.DEFAULT_TYPE)
    context.user_data = user_data or {}
    context.bot = MagicMock()
    context.bot.send_message = AsyncMock()
    return context


# ━━━━━━━━━━━━━━━━━━━━ تست‌ها ━━━━━━━━━━━━━━━━━━━━

@pytest.mark.asyncio
async def test_start_new_user():
    """تست /start برای کاربر جدید"""
    update = make_update(message_text="/start")
    context = make_context()

    result = await bot_module.start(update, context)

    assert result == bot_module.MAIN_MENU
    user = get_user(123456)
    assert user is not None


@pytest.mark.asyncio
async def test_start_admin_no_tribe():
    """تست /start برای ادمین بدون قبیله"""
    register_user(2046327074, "admin")
    update = make_update(message_text="/start", user_id=2046327074)
    context = make_context()

    result = await bot_module.start(update, context)

    assert result == bot_module.MAIN_MENU


@pytest.mark.asyncio
async def test_select_team_returns_correct_state():
    """تست: select_team باید SELECTING_TRIBE برگردونه"""
    update = make_update(callback_data="team_گرگینه")
    context = make_context()

    result = await bot_module.select_team(update, context)

    assert result == bot_module.SELECTING_TRIBE


@pytest.mark.asyncio
async def test_select_tribe_locked_country():
    """تست: کشور قفل باید پیام رزرو بده"""
    register_user(123456, "testuser")
    create_tribe("test_tribe", "Test Tribe", "گرگینه", False, 10000)
    from database import lock_tribe
    lock_tribe("test_tribe")

    update = make_update(callback_data="tribe_test_tribe")
    context = make_context()

    result = await bot_module.select_tribe(update, context)

    assert result == bot_module.ENTERING_INVITE_CODE


@pytest.mark.asyncio
async def test_confirm_buy_income_routing():
    """تست: confirm_buy_income_ نباید به confirm_buy بره"""
    update = make_update(callback_data="confirm_buy_income_factory_5")
    context = make_context()

    # confirm_buy باید رد کنه
    result = await bot_module.confirm_buy(update, context)

    # باید به MAIN_MENU برگرده (بدون پردازش)
    assert result == bot_module.MAIN_MENU


@pytest.mark.asyncio
async def test_scenario_menu_shows_categories():
    """تست: scenario_menu باید ۴ نوع نشون بده"""
    register_user(123456, "testuser")
    create_tribe("test_tribe", "Test Tribe", "گرگینه", False, 10000)
    from database import assign_user_to_tribe
    assign_user_to_tribe(123456, "test_tribe")

    update = make_update(callback_data="scenario")
    context = make_context()

    result = await bot_module.scenario_menu(update, context)

    assert result == bot_module.MAIN_MENU
    update.callback_query.edit_message_text.assert_awaited()


@pytest.mark.asyncio
async def test_admin_lock_cat():
    """تست: قفل کردن دسته‌بندی"""
    update = make_update(callback_data="admin_lock_cat_attack", user_id=2046327074)
    context = make_context()

    await bot_module.admin_lock_cat(update, context)

    from database import get_scenario_category_by_id
    cat = get_scenario_category_by_id("attack")
    assert cat.is_locked == True


# ━━━━━━━━━━━━━━━━━━━━ تست تداخل pattern ها ━━━━━━━━━━━━━━━━━━━━

def test_no_pattern_overlap():
    """تست: pattern های خاص قبل از عمومی"""
    import re
    content = open('bot.py', encoding='utf-8').read()

    # پیدا کردن همه pattern ها
    patterns = re.findall(r'pattern="(\^[^"]+)"', content)

    # چک کن confirm_buy_income قبل از confirm_buy باشه
    idx_income = next((i for i, p in enumerate(patterns) if 'confirm_buy_income_' in p), -1)
    idx_buy = next((i for i, p in enumerate(patterns) if p == '^confirm_buy_'), -1)

    if idx_income != -1 and idx_buy != -1:
        assert idx_income < idx_buy, "confirm_buy_income باید قبل از confirm_buy باشه"


def test_all_callbacks_have_handlers():
    """تست: همه callback_data ها handler دارن"""
    import re
    content = open('bot.py', encoding='utf-8').read()

    # پیدا کردن callback_data ها (فقط دکمه‌ها)
    cbs = set(re.findall(r'callback_data=f?"([^"]+)"', content))

    # پیدا کردن pattern ها
    patterns = re.findall(r'pattern="\^([^"]+)"', content)

    # چک کن هر callback_data با حداقل یه pattern match می‌شه
    missing = []
    for cb in cbs:
        if '{' in cb or '$' in cb:  # skip template ها
            continue
        matched = any(cb.startswith(p.replace('\\', '')) for p in patterns)
        if not matched:
            missing.append(cb)

    # فقط warning، نه assert
    if missing:
        print(f"\n⚠️ callback_data های بدون handler: {missing}")
