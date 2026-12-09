"""
تست خودکار ConversationHandler — بدون نیاز به تلگرام واقعی
اجرا: pytest test_conversation.py -v
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from telegram import Update, CallbackQuery, User, Message, Chat
from telegram.ext import ContextTypes

import os
os.environ["BOT_TOKEN"] = "test"
os.environ["ADMIN_IDS"] = "1"
os.environ["CHANNEL_ID"] = "@test"
os.environ["DATABASE_URL"] = "sqlite:///test_conv.db"

from database import init_db, get_user
import bot as bot_module


@pytest.fixture(autouse=True)
def setup_db():
    if os.path.exists("test_conv.db"):
        os.remove("test_conv.db")
    init_db()
    yield
    if os.path.exists("test_conv.db"):
        os.remove("test_conv.db")


@pytest.mark.asyncio
async def test_select_team_returns_tribe_state():
    """تست: select_team باید SELECTING_TRIBE برگردونه"""
    update = MagicMock(spec=Update)
    update.callback_query = MagicMock(spec=CallbackQuery)
    update.callback_query.data = "team_گرگینه"
    update.callback_query.from_user = MagicMock(spec=User)
    update.callback_query.from_user.id = 123
    update.callback_query.answer = AsyncMock()
    update.callback_query.edit_message_text = AsyncMock()
    
    context = MagicMock(spec=ContextTypes.DEFAULT_TYPE)
    context.user_data = {}
    
    result = await bot_module.select_team(update, context)
    
    assert result == bot_module.SELECTING_TRIBE, f"Expected SELECTING_TRIBE, got {result}"
    assert context.user_data['team'] == "گرگینه"


@pytest.mark.asyncio
async def test_select_tribe_returns_main_menu():
    """تست: select_tribe باید MAIN_MENU برگردونه"""
    # ابتدا یه قبیله توی DB بساز
    from database import create_tribe, register_user
    create_tribe("test_tribe", "Test Tribe", "گرگینه", False, 10000)
    register_user(123, "test_user")
    
    update = MagicMock(spec=Update)
    update.callback_query = MagicMock(spec=CallbackQuery)
    update.callback_query.data = "tribe_test_tribe"
    update.callback_query.from_user = MagicMock(spec=User)
    update.callback_query.from_user.id = 123
    update.callback_query.answer = AsyncMock()
    update.callback_query.edit_message_text = AsyncMock()
    
    context = MagicMock(spec=ContextTypes.DEFAULT_TYPE)
    context.user_data = {}
    
    result = await bot_module.select_tribe(update, context)
    
    assert result == bot_module.MAIN_MENU, f"Expected MAIN_MENU, got {result}"


@pytest.mark.asyncio
async def test_go_back_returns_correct_state():
    """تست: go_back با back_team باید SELECTING_TEAM برگردونه"""
    update = MagicMock(spec=Update)
    update.callback_query = MagicMock(spec=CallbackQuery)
    update.callback_query.data = "back_team"
    update.callback_query.from_user = MagicMock(spec=User)
    update.callback_query.from_user.id = 123
    update.callback_query.answer = AsyncMock()
    update.callback_query.edit_message_text = AsyncMock()
    
    context = MagicMock(spec=ContextTypes.DEFAULT_TYPE)
    context.user_data = {}
    
    result = await bot_module.go_back(update, context)
    
    assert result == bot_module.SELECTING_TEAM, f"Expected SELECTING_TEAM, got {result}"
