# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 🗄️ فایل توابع دیتابیس
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker, Session, joinedload
from sqlalchemy.exc import SQLAlchemyError
from models import (
    Base, User, Tribe, Item, Inventory, IncomeSource, 
    Announcement, ScenarioCategory, Scenario, Admin, InviteCode,
    BotState, BlackMarketListing
)
from config import (
    DATABASE_URL, TRIBES_DATA, SHOP_ITEMS, INCOME_SOURCES, 
    SCENARIO_CATEGORIES, ADMIN_PERMISSIONS, INITIAL_BUDGET, INITIAL_PLAYER_MONEY,
    MAX_TRIBE_MEMBERS
)
from datetime import datetime, timedelta
import json
import logging
import string
import random

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ایجاد انجین دیتابیس
engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine)


def _ensure_item_columns():
    """مهاجرت سبک: افزودن ستون‌های جدید items در DB قدیمی"""
    try:
        with engine.begin() as conn:
            rows = conn.exec_driver_sql("PRAGMA table_info(items)").fetchall()
            cols = {r[1] for r in rows}
            if 'subcategory' not in cols:
                conn.exec_driver_sql("ALTER TABLE items ADD COLUMN subcategory VARCHAR(50)")
            if 'power' not in cols:
                conn.exec_driver_sql("ALTER TABLE items ADD COLUMN power INTEGER DEFAULT 0")
    except Exception as e:
        logger.warning(f"⚠️ migration items columns: {e}")


def init_db():
    """مقدار دهی اولیه دیتابیس"""
    Base.metadata.create_all(bind=engine)
    _ensure_item_columns()
    logger.info("✅ دیتابیس مقدار دهی شد")
    
    session = SessionLocal()
    try:
        if session.query(Item).count() == 0:
            logger.info("🛒 در حال افزودن آیتم‌های بازارچه...")
            add_initial_items(session)
        
        if session.query(ScenarioCategory).count() == 0:
            logger.info("📂 در حال افزودن دسته‌بندی‌های سناریو...")
            add_scenario_categories(session)
        
        # همیشه قبایل رو sync کن (نه فقط وقتی خالیاند)
        logger.info("🏰 در حال همگامسازی قبایل اولیه...")
        add_initial_tribes(session)
        
        session.commit()
    except Exception as e:
        logger.error(f"❌ خطا در مقدار دهی: {e}")
        session.rollback()
    finally:
        session.close()


def add_initial_items(session: Session):
    """افزودن آیتم‌های اولیه به بازارچه"""
    for team, items in SHOP_ITEMS.items():
        for item_data in items:
            existing = session.query(Item).filter(Item.item_id == item_data["item_id"]).first()
            if existing:
                # بروزرسانی فیلدهای جدید در صورت وجود
                existing.name = item_data.get("name", existing.name)
                existing.category = item_data.get("category", existing.category)
                existing.subcategory = item_data.get("subcategory")
                existing.power = item_data.get("power", 0) or 0
                existing.price = item_data.get("price", existing.price)
                existing.description = item_data.get("description", existing.description or "")
                continue

            item = Item(
                item_id=item_data["item_id"],
                name=item_data["name"],
                team=team,
                category=item_data["category"],
                subcategory=item_data.get("subcategory"),
                power=item_data.get("power", 0) or 0,
                price=item_data["price"],
                description=item_data.get("description", "")
            )
            session.add(item)

def add_scenario_categories(session: Session):
    """افزودن/به روزرسانی دسته بندی های سناریو"""
    for cat in SCENARIO_CATEGORIES:
        existing = session.query(ScenarioCategory).filter(
            ScenarioCategory.category_id == cat["id"]
        ).first()
        if existing:
            # فقط نام بهروز میشود؛ گروه و قفل را ادمین تنظیم کرده است
            existing.name = cat["name"]
            continue
        
        category = ScenarioCategory(
            category_id=cat["id"],
            name=cat["name"],
            group_id=cat.get("group_id"),
            is_locked=cat.get("is_locked", False)
        )
        session.add(category)

def add_initial_tribes(session: Session):
    """Add/update initial tribes from config."""
    for team_key, team_data in TRIBES_DATA.items():
        for tribe_data in team_data['tribes']:
            existing = session.query(Tribe).filter(Tribe.tribe_id == tribe_data['tribe_id']).first()
            if existing:
                existing.name = tribe_data['name']
                existing.team = team_key
                existing.is_locked = tribe_data.get('is_private', True)
                existing.is_private = tribe_data.get('is_private', True)
                continue

            tribe = Tribe(
                tribe_id=tribe_data['tribe_id'],
                name=tribe_data['name'],
                team=team_key,
                is_locked=tribe_data.get('is_private', True),
                is_private=tribe_data.get('is_private', True),
                budget=INITIAL_BUDGET
            )
            session.add(tribe)

def register_user(user_id: int, username: str) -> User:
    """ثبت کاربر جدید"""
    session = SessionLocal()
    try:
        user = User(user_id=user_id, username=username, money=INITIAL_PLAYER_MONEY)
        session.add(user)
        session.commit()
        session.refresh(user)
        session.expunge(user)
        logger.info(f"✅ کاربر {username} ثبت شد")
        return user
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در ثبت کاربر: {e}")
        return None
    finally:
        session.close()


def get_user(user_id: int):
    """دریافت کاربر"""
    session = SessionLocal()
    try:
        user = (
            session.query(User)
            .options(joinedload(User.tribe))
            .filter(User.user_id == user_id)
            .first()
        )
        if user:
            session.expunge(user)
        return user
    finally:
        session.close()


def update_user_money(user_id: int, amount: float, operation: str = "add") -> bool:
    """به‌روز رسانی پول کاربر"""
    session = SessionLocal()
    try:
        user = session.query(User).filter(User.user_id == user_id).first()
        if not user:
            return False
        
        if operation == "add":
            user.money += amount
        elif operation == "remove":
            if user.money >= amount:
                user.money -= amount
            else:
                return False
        elif operation == "set":
            user.money = amount
        
        user.updated_at = datetime.now()
        session.commit()
        logger.info(f"💰 پول کاربر {user_id}: {user.money}")
        return True
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در به‌روز رسانی پول: {e}")
        return False
    finally:
        session.close()


def delete_user(user_id: int) -> bool:
    """حذف کاربر"""
    session = SessionLocal()
    try:
        user = session.query(User).filter(User.user_id == user_id).first()
        if user:
            session.delete(user)
            session.commit()
            logger.info(f"✅ کاربر {user_id} حذف شد")
            return True
        return False
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در حذف کاربر: {e}")
        return False
    finally:
        session.close()


def get_all_users() -> list:
    """دریافت همه کاربران"""
    session = SessionLocal()
    try:
        users = session.query(User).options(joinedload(User.tribe)).all()
        result = []
        for user in users:
            try:
                _ = user.tribe
                session.expunge(user)
                result.append(user)
            except Exception:
                continue
        return result
    finally:
        session.close()

def create_tribe(tribe_id: str, name: str, team: str, is_private: bool = False, budget: float = None) -> Tribe:
    """ایجاد قبیله جدید"""
    session = SessionLocal()
    try:
        tribe = Tribe(
            tribe_id=tribe_id,
            name=name,
            team=team,
            is_private=is_private,
            budget=budget or INITIAL_BUDGET
        )
        session.add(tribe)
        session.commit()
        session.refresh(tribe)
        session.expunge(tribe)
        logger.info(f"✅ قبیله {name} ایجاد شد")
        return tribe
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در ایجاد قبیله: {e}")
        return None
    finally:
        session.close()


def get_tribe(tribe_id: str):
    """دریافت قبیله"""
    session = SessionLocal()
    try:
        tribe = (
            session.query(Tribe)
            .options(
                joinedload(Tribe.members),
                joinedload(Tribe.inventory),
                joinedload(Tribe.income_sources),
            )
            .filter(Tribe.tribe_id == tribe_id)
            .first()
        )
        if tribe:
            session.expunge(tribe)
        return tribe
    finally:
        session.close()


def _get_tribe_by_pk(pk: int):
    """[داخلی] دریافت قبیله بر اساس PK عددی — فقط استفاده داخل database.py"""
    session = SessionLocal()
    try:
        tribe = session.query(Tribe).filter(Tribe.id == pk).first()
        if tribe:
            session.expunge(tribe)
        return tribe
    finally:
        session.close()


def get_all_tribes() -> list:
    """دریافت تمام قبایل"""
    session = SessionLocal()
    try:
        tribes = session.query(Tribe).all()
        for tribe in tribes:
            session.expunge(tribe)
        return tribes
    finally:
        session.close()


def get_tribes_by_team(team: str) -> list:
    """دریافت قبایل یک تیم"""
    session = SessionLocal()
    try:
        tribes = session.query(Tribe).filter(Tribe.team == team).all()
        for tribe in tribes:
            session.expunge(tribe)
        return tribes
    finally:
        session.close()


def assign_user_to_tribe(user_id: int, tribe_id: str, invite_code: str = None, is_admin_transfer: bool = False) -> bool:
    """انتساب کاربر به قبیله"""
    session = SessionLocal()
    try:
        user = session.query(User).filter(User.user_id == user_id).first()
        tribe = session.query(Tribe).filter(Tribe.tribe_id == tribe_id).first()

        if not user or not tribe:
            return False

        # چک قفل (فقط اگر انتقال توسط ادمین نباشد)
        if tribe.is_locked and not is_admin_transfer:
            if not invite_code:
                logger.warning(f"🔒 تلاش برای ورود بدون کد به قبیله قفل {tribe.name}")
                return False
            result = validate_invite_code(invite_code)
            if not result["valid"] or result["tribe"].tribe_id != tribe_id:
                return False

        # چک ظرفیت
        from config import MAX_TRIBE_MEMBERS
        member_count = session.query(User).filter(User.tribe_id == tribe.id).count()
        if member_count >= MAX_TRIBE_MEMBERS:
            return False

        user.tribe_id = tribe.id
        user.money = INITIAL_PLAYER_MONEY
        user.updated_at = datetime.now()
        session.commit()

        # اگر کد استفاده شده، غیرفعالش کن (فقط مسیر عادی)
        if invite_code and not is_admin_transfer:
            use_invite_code(invite_code, user_id)

        logger.info(f"✅ کاربر {user_id} به قبیله {tribe.name} اضافه شد")
        return True
    except Exception as e:
        session.rollback()
        logger.error(f"❌ خطا: {e}")
        return False
    finally:
        session.close()


def update_tribe_budget(tribe_id: str, amount: float, operation: str = "add") -> bool:
    """به‌روز رسانی بودجه قبیله"""
    session = SessionLocal()
    try:
        tribe = session.query(Tribe).filter(Tribe.tribe_id == tribe_id).first()
        if not tribe:
            return False
        
        if operation == "add":
            tribe.budget += amount
        elif operation == "remove":
            if tribe.budget >= amount:
                tribe.budget -= amount
            else:
                return False
        elif operation == "set":
            tribe.budget = amount
        
        tribe.updated_at = datetime.now()
        session.commit()
        logger.info(f"💰 بودجه {tribe.name}: {tribe.budget}")
        return True
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در به‌روز رسانی بودجه: {e}")
        return False
    finally:
        session.close()


def update_tribe_name(tribe_id: str, new_name: str) -> bool:
    """به‌روز رسانی نام قبیله"""
    session = SessionLocal()
    try:
        tribe = session.query(Tribe).filter(Tribe.tribe_id == tribe_id).first()
        if not tribe:
            return False
        
        tribe.name = new_name
        tribe.updated_at = datetime.now()
        session.commit()
        logger.info(f"✅ نام قبیله به {new_name} تغییر یافت")
        return True
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در تغییر نام: {e}")
        return False
    finally:
        session.close()


def delete_tribe(tribe_id: str) -> bool:
    """حذف قبیله"""
    session = SessionLocal()
    try:
        tribe = session.query(Tribe).filter(Tribe.tribe_id == tribe_id).first()
        if tribe:
            session.delete(tribe)
            session.commit()
            logger.info(f"✅ قبیله {tribe.name} حذف شد")
            return True
        return False
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در حذف قبیله: {e}")
        return False
    finally:
        session.close()


def get_tribe_members(tribe_id: str) -> list:
    """دریافت اعضای قبیله"""
    session = SessionLocal()
    try:
        tribe = session.query(Tribe).filter(Tribe.tribe_id == tribe_id).first()
        if tribe:
            members = tribe.members
            for member in members:
                session.expunge(member)
            return members
        return []
    finally:
        session.close()


# ━━━━━━━━━━━━━━━━ توابع بازارچه ━━━━━━━━━━━━━━━━

def get_shop_items(team: str) -> list:
    """دریافت آیتم‌های بازارچه یک تیم"""
    session = SessionLocal()
    try:
        items = session.query(Item).filter(Item.team == team).all()
        for item in items:
            session.expunge(item)
        return items
    finally:
        session.close()


def get_all_shop_items() -> list:
    """دریافت همه آیتم‌های بازارچه"""
    session = SessionLocal()
    try:
        items = session.query(Item).all()
        for item in items:
            session.expunge(item)
        return items
    finally:
        session.close()


def is_item_in_inventory(item_id: str) -> bool:
    """بررسی استفاده آیتم در انبار قبایل"""
    session = SessionLocal()
    try:
        item = session.query(Item).filter(Item.item_id == item_id).first()
        if not item:
            return False
        count = session.query(Inventory).filter(Inventory.item_id == item.id).count()
        return count > 0
    finally:
        session.close()


def get_item(item_id: str) -> Item:
    """دریافت یک آیتم"""
    session = SessionLocal()
    try:
        item = session.query(Item).filter(Item.item_id == item_id).first()
        if item:
            session.expunge(item)
        return item
    finally:
        session.close()


def get_item_by_db_id(item_id: int) -> Item:
    """دریافت آیتم بر اساس آیدی دیتابیس"""
    session = SessionLocal()
    try:
        item = session.query(Item).filter(Item.id == item_id).first()
        if item:
            session.expunge(item)
        return item
    finally:
        session.close()


def add_shop_item(item_id: str, name: str, team: str, category: str, price: float, description: str) -> bool:
    """افزودن آیتم به بازارچه"""
    session = SessionLocal()
    try:
        item = Item(
            item_id=item_id,
            name=name,
            team=team,
            category=category,
            price=price,
            description=description
        )
        session.add(item)
        session.commit()
        logger.info(f"✅ آیتم {name} افزوده شد")
        return True
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در افزودن آیتم: {e}")
        return False
    finally:
        session.close()


def delete_shop_item(item_id: str) -> bool:
    """حذف آیتم از بازارچه"""
    session = SessionLocal()
    try:
        item = session.query(Item).filter(Item.item_id == item_id).first()
        if item:
            session.delete(item)
            session.commit()
            logger.info(f"✅ آیتم {item.name} حذف شد")
            return True
        return False
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در حذف آیتم: {e}")
        return False
    finally:
        session.close()


def update_shop_item_price(item_id: str, new_price: float) -> bool:
    """به‌روزرسانی قیمت آیتم بازارچه"""
    session = SessionLocal()
    try:
        item = session.query(Item).filter(Item.item_id == item_id).first()
        if not item:
            return False
        item.price = new_price
        session.commit()
        logger.info(f"✅ قیمت آیتم {item.name} به {new_price} تغییر یافت")
        return True
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در تغییر قیمت آیتم: {e}")
        return False
    finally:
        session.close()


# ━━━━━━━━━━━━━━━━ توابع انبار ━━━━━━━━━━━━━━━━

def get_inventory(tribe_id: str):
    """دریافت انبار قبیله"""
    session = SessionLocal()
    try:
        tribe = (
            session.query(Tribe)
            .options(joinedload(Tribe.inventory).joinedload(Inventory.item))
            .filter(Tribe.tribe_id == tribe_id)
            .first()
        )
        if not tribe:
            return []
        items = tribe.inventory
        result = []
        for inv_item in items:
            try:
                _ = inv_item.item
                session.expunge(inv_item)
                result.append(inv_item)
            except Exception:
                continue
        return result
    finally:
        session.close()

def add_to_inventory(tribe_id: str, item_id: str, quantity: int) -> bool:
    """افزودن به انبار"""
    session = SessionLocal()
    try:
        tribe = session.query(Tribe).filter(Tribe.tribe_id == tribe_id).first()
        item = session.query(Item).filter(Item.item_id == item_id).first()
        
        if not tribe or not item:
            return False
        
        inv = session.query(Inventory).filter(
            Inventory.tribe_id == tribe.id,
            Inventory.item_id == item.id
        ).first()
        
        if inv:
            inv.quantity += quantity
        else:
            inv = Inventory(tribe_id=tribe.id, item_id=item.id, quantity=quantity)
            session.add(inv)
        
        session.commit()
        logger.info(f"✅ {quantity} عدد {item.name} به انبار اضافه شد")
        return True
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در افزودن به انبار: {e}")
        return False
    finally:
        session.close()


def remove_from_inventory(tribe_id: str, item_id: str, quantity: int) -> bool:
    """حذف از انبار"""
    session = SessionLocal()
    try:
        tribe = session.query(Tribe).filter(Tribe.tribe_id == tribe_id).first()
        item = session.query(Item).filter(Item.item_id == item_id).first()
        
        if not tribe or not item:
            return False
        
        inv = session.query(Inventory).filter(
            Inventory.tribe_id == tribe.id,
            Inventory.item_id == item.id
        ).first()
        
        if not inv or inv.quantity < quantity:
            return False
        
        inv.quantity -= quantity
        if inv.quantity <= 0:
            session.delete(inv)
        
        session.commit()
        logger.info(f"✅ {quantity} عدد {item.name} از انبار حذف شد")
        return True
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در حذف از انبار: {e}")
        return False
    finally:
        session.close()


def clear_inventory(tribe_id: str) -> bool:
    """پاک کردن کل انبار"""
    session = SessionLocal()
    try:
        tribe = session.query(Tribe).filter(Tribe.tribe_id == tribe_id).first()
        if tribe:
            session.query(Inventory).filter(Inventory.tribe_id == tribe.id).delete()
            session.commit()
            logger.info(f"✅ انبار {tribe.name} پاک شد")
            return True
        return False
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در پاک کردن انبار: {e}")
        return False
    finally:
        session.close()


# ━━━━━━━━━━━━━━━━ توابع درآمد ━━━━━━━━━━━━━━━━

def buy_income_source(tribe_id: str, source_id: str, source_name: str, base_income: float) -> bool:
    """خریدن منبع درآمد"""
    session = SessionLocal()
    try:
        tribe = session.query(Tribe).filter(Tribe.tribe_id == tribe_id).first()
        if not tribe:
            return False
        
        source = IncomeSource(
            tribe_id=tribe.id,
            source_id=source_id,
            source_name=source_name,
            base_income=base_income,
            level=1
        )
        session.add(source)
        session.commit()
        logger.info(f"✅ {source_name} برای {tribe.name} خریداری شد")
        return True
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در خریدن منبع درآمد: {e}")
        return False
    finally:
        session.close()


def get_income_sources(tribe_id: str) -> list:
    """دریافت منابع درآمد قبیله"""
    session = SessionLocal()
    try:
        tribe = session.query(Tribe).filter(Tribe.tribe_id == tribe_id).first()
        if tribe:
            sources = session.query(IncomeSource).filter(IncomeSource.tribe_id == tribe.id).all()
            for source in sources:
                session.expunge(source)
            return sources
        return []
    finally:
        session.close()


def get_all_income_sources() -> list:
    """دریافت همه منابع درآمد همه قبایل (با eager load)"""
    session = SessionLocal()
    try:
        sources = (
            session.query(IncomeSource)
            .options(joinedload(IncomeSource.tribe))
            .all()
        )
        result = []
        for src in sources:
            try:
                # اطمینان از load شدن tribe
                _ = src.tribe
                session.expunge(src)
                result.append(src)
            except Exception:
                continue
        return result
    finally:
        session.close()

def get_income_source_by_id(source_id: int):
    """دریافت منبع درآمد با شناسه ID"""
    session = SessionLocal()
    try:
        source = (
            session.query(IncomeSource)
            .options(joinedload(IncomeSource.tribe))
            .filter(IncomeSource.id == source_id)
            .first()
        )
        if source:
            try:
                _ = source.tribe
                session.expunge(source)
            except Exception as e:
                logger.warning(f"⚠️ خطا در expunge منبع درآمد {source_id}: {e}")
                return None
        return source
    finally:
        session.close()

def upgrade_income_source(tribe_id: str, source_id: int) -> bool:
    """ارتقا منبع درآمد"""
    session = SessionLocal()
    try:
        source = session.query(IncomeSource).filter(IncomeSource.id == source_id).first()
        if source:
            source.level += 1
            source.base_income = source.base_income * 1.5
            session.commit()
            logger.info(f"✅ منبع درآمد ارتقا یافت - سطح {source.level}")
            return True
        return False
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در ارتقا: {e}")
        return False
    finally:
        session.close()


def claim_daily_income(tribe_id: str) -> float:
    """دریافت درآمد روزانه"""
    session = SessionLocal()
    try:
        tribe = session.query(Tribe).filter(Tribe.tribe_id == tribe_id).first()
        if not tribe:
            return 0
        
        sources = session.query(IncomeSource).filter(IncomeSource.tribe_id == tribe.id).all()
        total_income = 0
        
        for source in sources:
            total_income += source.base_income
            source.last_claimed = datetime.now()
        
        tribe.budget += total_income
        session.commit()
        logger.info(f"💰 درآمد {tribe.name}: +{total_income}")
        return total_income
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در دریافت درآمد: {e}")
        return 0
    finally:
        session.close()


def delete_income_source(source_id: int) -> bool:
    """حذف منبع درآمد"""
    session = SessionLocal()
    try:
        source = session.query(IncomeSource).filter(IncomeSource.id == source_id).first()
        if source:
            session.delete(source)
            session.commit()
            logger.info(f"✅ منبع درآمد حذف شد")
            return True
        return False
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در حذف منبع درآمد: {e}")
        return False
    finally:
        session.close()


# ━━━━━━━━━━━━━━━━ توابع بیانیه ━━━━━━━━━━━━━━━━

def save_announcement(user_id: int, tribe_id: str, content: str, image_file_id: str = None, title: str = None) -> Announcement:
    """ذخیره بیانیه"""
    session = SessionLocal()
    try:
        tribe = session.query(Tribe).filter(Tribe.tribe_id == tribe_id).first()
        if not tribe:
            return None
        
        announcement = Announcement(
            user_id=None,
            tribe_id=tribe.id,
            title=title,
            content=content,
            image_file_id=image_file_id
        )
        
        # پیدا کردن کاربر برای تخصیص
        user = session.query(User).filter(User.user_id == user_id).first()
        if user:
            announcement.user_id = user.id
        
        session.add(announcement)
        session.commit()
        session.expunge(announcement)
        logger.info(f"✅ بیانیه برای {tribe.name} ذخیره شد")
        return announcement
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در ذخیره بیانیه: {e}")
        return None
    finally:
        session.close()


def get_announcement(announcement_id: int) -> Announcement:
    """دریافت بیانیه"""
    session = SessionLocal()
    try:
        announcement = session.query(Announcement).filter(Announcement.id == announcement_id).first()
        if announcement:
            session.expunge(announcement)
        return announcement
    finally:
        session.close()


def delete_announcement(announcement_id: int) -> bool:
    """حذف بیانیه"""
    session = SessionLocal()
    try:
        announcement = session.query(Announcement).filter(Announcement.id == announcement_id).first()
        if announcement:
            session.delete(announcement)
            session.commit()
            logger.info(f"✅ بیانیه حذف شد")
            return True
        return False
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در حذف بیانیه: {e}")
        return False
    finally:
        session.close()


# ━━━━━━━━━━━━━━━━ توابع سناریو ━━━━━━━━━━━━━━━━

def save_scenario(tribe_id: str, creator_id: int, category_id: str,
                  operation_type: str, forces: dict, description: str):
    """ذخیره سناریو + رزرو نیروها (کم کردن از انبار)"""
    session = SessionLocal()
    try:
        tribe = session.query(Tribe).filter(Tribe.tribe_id == tribe_id).first()
        category = session.query(ScenarioCategory).filter(
            ScenarioCategory.category_id == category_id
        ).first()
        user = session.query(User).filter(User.user_id == creator_id).first()
        
        if not tribe or not category or not user:
            return None
        
        scenario = Scenario(
            tribe_id=tribe.id,
            creator_id=user.id,
            category_id=category.id,
            operation_type=operation_type,
            forces=json.dumps(forces),
            description=description,
            status="pending"
        )
        session.add(scenario)
        
        # رزرو نیروها (کم کردن از انبار قبیله)
        for item_id, quantity in forces.items():
            item = session.query(Item).filter(Item.item_id == item_id).first()
            if not item:
                continue
            inv = session.query(Inventory).filter(
                Inventory.tribe_id == tribe.id,
                Inventory.item_id == item.id
            ).first()
            if inv:
                inv.quantity -= quantity
                if inv.quantity <= 0:
                    session.delete(inv)
        
        session.commit()
        session.refresh(scenario)
        session.expunge(scenario)
        logger.info(f"✅ سناریو برای {tribe.name} ذخیره شد + نیروها رزرو شدند")
        return scenario
    except Exception as e:
        session.rollback()
        logger.error(f"❌ خطا: {e}")
        return None
    finally:
        session.close()


def get_scenario(scenario_id: int):
    """دریافت سناریو (با eager load)"""
    session = SessionLocal()
    try:
        scenario = (
            session.query(Scenario)
            .options(
                joinedload(Scenario.tribe),
                joinedload(Scenario.creator),
                joinedload(Scenario.category),
            )
            .filter(Scenario.id == scenario_id)
            .first()
        )
        if scenario:
            try:
                _ = scenario.tribe
                _ = scenario.creator
                _ = scenario.category
                session.expunge(scenario)
            except Exception as e:
                logger.warning(f"⚠️ خطا در expunge سناریو {scenario_id}: {e}")
                return None
        return scenario
    finally:
        session.close()

def get_pending_scenarios() -> list:
    """دریافت سناریوهای در انتظار (با eager load)"""
    session = SessionLocal()
    try:
        scenarios = (
            session.query(Scenario)
            .options(
                joinedload(Scenario.tribe),
                joinedload(Scenario.creator),
                joinedload(Scenario.category),
            )
            .filter(Scenario.status == "pending")
            .all()
        )
        result = []
        for scenario in scenarios:
            try:
                # اطمینان از load شدن relationship ها
                _ = scenario.tribe
                _ = scenario.creator
                _ = scenario.category
                session.expunge(scenario)
                result.append(scenario)
            except Exception as e:
                logger.warning(f"⚠️ خطا در expunge سناریو {scenario.id}: {e}")
                continue
        return result
    finally:
        session.close()

def get_all_scenarios() -> list:
    """دریافت همه سناریوها (با eager load)"""
    session = SessionLocal()
    try:
        scenarios = (
            session.query(Scenario)
            .options(
                joinedload(Scenario.tribe),
                joinedload(Scenario.creator),
                joinedload(Scenario.category),
            )
            .all()
        )
        result = []
        for scenario in scenarios:
            try:
                _ = scenario.tribe
                _ = scenario.creator
                _ = scenario.category
                session.expunge(scenario)
                result.append(scenario)
            except Exception as e:
                logger.warning(f"⚠️ خطا در expunge سناریو {scenario.id}: {e}")
                continue
        return result
    finally:
        session.close()

def update_scenario_status(scenario_id: int, status: str, notes: str = None) -> bool:
    """به‌روز رسانی وضعیت سناریو"""
    session = SessionLocal()
    try:
        scenario = session.query(Scenario).filter(Scenario.id == scenario_id).first()
        if scenario:
            scenario.status = status
            if notes:
                scenario.admin_notes = notes
            scenario.updated_at = datetime.now()
            session.commit()
            logger.info(f"✅ وضعیت سناریو به {status} تغییر یافت")
            return True
        return False
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در به‌روز رسانی: {e}")
        return False
    finally:
        session.close()


def update_scenario_status_v2(scenario_id: int, status: str, notes: str = None) -> bool:
    """به روزرسانی وضعیت سناریو (pending/reviewed/completed/rejected)"""
    session = SessionLocal()
    try:
        scenario = session.query(Scenario).filter(Scenario.id == scenario_id).first()
        if not scenario:
            return False
        scenario.status = status
        if notes:
            scenario.admin_notes = notes
        scenario.updated_at = datetime.now()
        session.commit()
        logger.info(f"✅ سناریو {scenario_id} → {status}")
        return True
    finally:
        session.close()


def set_scenario_group_message(scenario_id: int, message_id: int) -> bool:
    """ذخیره آیدی پیام گروه برای ویرایش بعدی"""
    session = SessionLocal()
    try:
        scenario = session.query(Scenario).filter(Scenario.id == scenario_id).first()
        if not scenario:
            return False
        scenario.group_message_id = message_id
        session.commit()
        return True
    finally:
        session.close()


def record_scenario_outcome(scenario_id: int, outcome: str) -> bool:
    """ثبت نتیجه سناریو (سازگاری با نسخه قدیم - ستون outcome حذف شد)"""
    return update_scenario_status_v2(
        scenario_id, "completed", notes=f"نتیجه: {outcome}"
    )


def delete_scenario(scenario_id: int) -> bool:
    """حذف سناریو"""
    session = SessionLocal()
    try:
        scenario = session.query(Scenario).filter(Scenario.id == scenario_id).first()
        if scenario:
            session.delete(scenario)
            session.commit()
            logger.info(f"✅ سناریو حذف شد")
            return True
        return False
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در حذف سناریو: {e}")
        return False
    finally:
        session.close()


# ━━━━━━━━━━━━━━━━ توابع دسته‌بندی سناریو ━━━━━━━━━━━━━━━━

def get_scenario_categories() -> list:
    """دریافت دسته‌بندی‌های سناریو"""
    session = SessionLocal()
    try:
        categories = session.query(ScenarioCategory).all()
        for cat in categories:
            session.expunge(cat)
        return categories
    finally:
        session.close()


def get_scenario_category(category_id: str) -> ScenarioCategory:
    """دریافت دسته‌بندی"""
    session = SessionLocal()
    try:
        category = session.query(ScenarioCategory).filter(ScenarioCategory.category_id == category_id).first()
        if category:
            session.expunge(category)
        return category
    finally:
        session.close()


def get_scenario_category_by_id(category_id: str):
    """دریافت دسته بندی با category_id رشته ای"""
    session = SessionLocal()
    try:
        cat = session.query(ScenarioCategory).filter(
            ScenarioCategory.category_id == category_id
        ).first()
        if cat:
            session.expunge(cat)
        return cat
    finally:
        session.close()


def update_scenario_category_group(category_id: str, group_id: str) -> bool:
    """تنظیم گروه متصل به دسته بندی"""
    session = SessionLocal()
    try:
        cat = session.query(ScenarioCategory).filter(
            ScenarioCategory.category_id == category_id
        ).first()
        if not cat:
            return False
        cat.group_id = group_id
        session.commit()
        logger.info(f"✅ گروه {group_id} به {cat.name} متصل شد")
        return True
    finally:
        session.close()


def lock_scenario_category(category_id: str) -> bool:
    """قفل کردن دسته بندی سناریو"""
    session = SessionLocal()
    try:
        cat = session.query(ScenarioCategory).filter(
            ScenarioCategory.category_id == category_id
        ).first()
        if not cat:
            return False
        cat.is_locked = True
        session.commit()
        logger.info(f"🔒 {cat.name} قفل شد")
        return True
    finally:
        session.close()


def unlock_scenario_category(category_id: str) -> bool:
    """باز کردن قفل دسته بندی سناریو"""
    session = SessionLocal()
    try:
        cat = session.query(ScenarioCategory).filter(
            ScenarioCategory.category_id == category_id
        ).first()
        if not cat:
            return False
        cat.is_locked = False
        session.commit()
        logger.info(f"🔓 {cat.name} باز شد")
        return True
    finally:
        session.close()


def add_scenario_category(category_id: str, name: str, link: str = None) -> bool:
    """افزودن دسته بندی سناریو (پارامتر link برای سازگاری نگه داشته شده و نادیده گرفته میشود)"""
    session = SessionLocal()
    try:
        category = ScenarioCategory(category_id=category_id, name=name)
        session.add(category)
        session.commit()
        logger.info(f"✅ دسته بندی {name} افزوده شد")
        return True
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در افزودن دسته بندی: {e}")
        return False
    finally:
        session.close()


def update_scenario_category(category_id: str, name: str = None, link: str = None) -> bool:
    """به‌روز رسانی دسته‌بندی"""
    session = SessionLocal()
    try:
        category = session.query(ScenarioCategory).filter(ScenarioCategory.category_id == category_id).first()
        if category:
            if name:
                category.name = name
            session.commit()
            logger.info(f"✅ دسته‌بندی به‌روز شد")
            return True
        return False
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در به‌روز رسانی: {e}")
        return False
    finally:
        session.close()


def delete_scenario_category(category_id: str) -> bool:
    """حذف دسته‌بندی سناریو (قدیمی - cascade)"""
    session = SessionLocal()
    try:
        category = session.query(ScenarioCategory).filter(ScenarioCategory.category_id == category_id).first()
        if category:
            # حذف سناریوهای مربوطه
            session.query(Scenario).filter(Scenario.category_id == category.id).delete()
            session.delete(category)
            session.commit()
            logger.info(f"✅ دسته‌بندی حذف شد")
            return True
        return False
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در حذف: {e}")
        return False
    finally:
        session.close()


def safe_delete_scenario_category(category_id: str) -> tuple[bool, str]:
    """حذف امن دسته‌بندی سناریو - در صورت وجود سناریو وابسته حذف نمی‌کند"""
    session = SessionLocal()
    try:
        category = session.query(ScenarioCategory).filter(ScenarioCategory.category_id == category_id).first()
        if not category:
            return (False, "دسته‌بندی یافت نشد")
        count = session.query(Scenario).filter(Scenario.category_id == category.id).count()
        if count > 0:
            return (False, f"این دسته‌بندی {count} سناریو دارد")
        session.delete(category)
        session.commit()
        logger.info(f"✅ دسته‌بندی {category_id} حذف شد")
        return (True, "حذف شد")
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا در حذف دسته‌بندی: {e}")
        return (False, "خطا در حذف")
    finally:
        session.close()


# ━━━━━━━━━━━━━━━━ توابع ادمین ━━━━━━━━━━━━━━━━

def is_admin(user_id: int) -> bool:
    """بررسی ادمین بودن — env اولویت دارد"""
    from config import ADMIN_IDS
    if user_id in ADMIN_IDS:
        return True
    user = get_user(user_id)
    return bool(user and user.is_admin)


def set_admin(user_id: int, is_admin_flag: bool = True) -> bool:
    """تنظیم ادمین بودن کاربر"""
    session = SessionLocal()
    try:
        user = session.query(User).filter(User.user_id == user_id).first()
        if user:
            user.is_admin = is_admin_flag
            session.commit()
            logger.info(f"✅ وضعیت ادمین {user_id} تغییر یافت")
            return True
        return False
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا: {e}")
        return False
    finally:
        session.close()


def add_admin(user_id: int, permissions: dict) -> bool:
    """افزودن ادمین جدید"""
    session = SessionLocal()
    try:
        user = session.query(User).filter(User.user_id == user_id).first()
        if not user:
            return False
        
        admin = session.query(Admin).filter(Admin.user_id == user.id).first()
        if admin:
            return False  # ادمین قبلاً وجود دارد
        
        user.is_admin = True
        admin = Admin(
            user_id=user.id,
            permissions=json.dumps(permissions),
            level=1
        )
        session.add(admin)
        session.commit()
        logger.info(f"✅ ادمین {user_id} افزوده شد")
        return True
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا: {e}")
        return False
    finally:
        session.close()


def remove_admin(user_id: int) -> bool:
    """حذف ادمین"""
    session = SessionLocal()
    try:
        user = session.query(User).filter(User.user_id == user_id).first()
        if not user:
            return False
        
        admin = session.query(Admin).filter(Admin.user_id == user.id).first()
        if admin:
            session.delete(admin)
            user.is_admin = False
            session.commit()
            logger.info(f"✅ ادمین {user_id} حذف شد")
            return True
        return False
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"❌ خطا: {e}")
        return False
    finally:
        session.close()


def has_permission(user_id: int, permission: str) -> bool:
    """بررسی اینکه آیا ادمین دسترسی دارد"""
    session = SessionLocal()
    try:
        user = session.query(User).filter(User.user_id == user_id).first()
        if not user or not user.is_admin:
            return False
        
        admin = session.query(Admin).filter(Admin.user_id == user.id).first()
        if not admin:
            return False
        
        permissions = json.loads(admin.permissions) if admin.permissions else {}
        return permissions.get(permission, False)
    finally:
        session.close()


# ━━━━━━━━━━━━━━━━ توابع قفل قبیله و کدهای دعوت ━━━━━━━━━━━━━━━━

def lock_tribe(tribe_id: str) -> bool:
    session = SessionLocal()
    try:
        tribe = session.query(Tribe).filter(Tribe.tribe_id == tribe_id).first()
        if not tribe:
            return False
        tribe.is_locked = True
        session.commit()
        logger.info(f"🔒 قبیله {tribe.name} قفل شد")
        return True
    finally:
        session.close()


def unlock_tribe(tribe_id: str) -> bool:
    session = SessionLocal()
    try:
        tribe = session.query(Tribe).filter(Tribe.tribe_id == tribe_id).first()
        if not tribe:
            return False
        tribe.is_locked = False
        session.commit()
        logger.info(f"🔓 قبیله {tribe.name} باز شد")
        return True
    finally:
        session.close()


def generate_invite_code(tribe_id: str, expires_hours: int = None) -> str:
    import secrets
    import string
    from datetime import datetime, timedelta
    
    session = SessionLocal()
    try:
        tribe = session.query(Tribe).filter(Tribe.tribe_id == tribe_id).first()
        if not tribe:
            return None
        
        alphabet = string.ascii_uppercase + string.digits
        code = ''.join(secrets.choice(alphabet) for _ in range(8))
        
        expires_at = None
        if expires_hours:
            expires_at = datetime.now() + timedelta(hours=expires_hours)
        
        invite = InviteCode(
            code=code,
            tribe_id=tribe.id,
            is_active=True,
            expires_at=expires_at
        )
        session.add(invite)
        session.commit()
        logger.info(f"🔑 کد {code} برای {tribe.name} تولید شد")
        return code
    except Exception as e:
        session.rollback()
        logger.error(f"❌ خطا: {e}")
        return None
    finally:
        session.close()


def validate_invite_code(code: str) -> dict:
    from datetime import datetime
    
    session = SessionLocal()
    try:
        invite = session.query(InviteCode).filter(InviteCode.code == code).first()
        if not invite:
            return {"valid": False, "reason": "کد یافت نشد"}
        if not invite.is_active:
            return {"valid": False, "reason": "کد غیرفعال است"}
        if invite.expires_at and invite.expires_at < datetime.now():
            return {"valid": False, "reason": "کد منقضی شده"}
        
        tribe = session.query(Tribe).filter(Tribe.id == invite.tribe_id).first()
        if not tribe:
            return {"valid": False, "reason": "قبیله یافت نشد"}
        
        session.expunge(invite)
        session.expunge(tribe)
        return {"valid": True, "invite": invite, "tribe": tribe}
    finally:
        session.close()


def use_invite_code(code: str, user_id: int) -> bool:
    session = SessionLocal()
    try:
        invite = session.query(InviteCode).filter(InviteCode.code == code).first()
        if not invite or not invite.is_active:
            return False
        
        invite.is_active = False
        invite.used_by = user_id
        session.commit()
        logger.info(f"✅ کد {code} توسط {user_id} استفاده شد")
        return True
    finally:
        session.close()


def get_active_invite_codes(tribe_id: str) -> list:
    from datetime import datetime
    
    session = SessionLocal()
    try:
        tribe = session.query(Tribe).filter(Tribe.tribe_id == tribe_id).first()
        if not tribe:
            return []
        
        invites = session.query(InviteCode).filter(
            InviteCode.tribe_id == tribe.id,
            InviteCode.is_active == True
        ).all()
        
        result = []
        for inv in invites:
            if inv.expires_at and inv.expires_at < datetime.now():
                continue
            session.expunge(inv)
            result.append(inv)
        return result
    finally:
        session.close()


def delete_invite_code(code: str) -> bool:
    session = SessionLocal()
    try:
        invite = session.query(InviteCode).filter(InviteCode.code == code).first()
        if not invite:
            return False
        session.delete(invite)
        session.commit()
        logger.info(f"🗑️ کد {code} حذف شد")
        return True
    finally:
        session.close()


def revoke_all_invite_codes(tribe_id: str) -> int:
    session = SessionLocal()
    try:
        tribe = session.query(Tribe).filter(Tribe.tribe_id == tribe_id).first()
        if not tribe:
            return 0
        
        count = session.query(InviteCode).filter(
            InviteCode.tribe_id == tribe.id,
            InviteCode.is_active == True
        ).update({"is_active": False})
        
        session.commit()
        logger.info(f"🗑️ {count} کد برای {tribe.name} غیرفعال شد")
        return count
    finally:
        session.close()


def deactivate_invite_code(code: str) -> bool:
    """سازگاری با کدهای قدیمی"""
    session = SessionLocal()
    try:
        invite = session.query(InviteCode).filter(InviteCode.code == code).first()
        if invite:
            invite.is_active = False
            session.commit()
            logger.info(f"✅ کد {code} غیرفعال شد")
            return True
        return False
    finally:
        session.close()


# ━━━━━━━━━━━━━━━━━━━━ Bot State (maintenance) ━━━━━━━━━━━━━━━━━━━━

def get_bot_state():
    """Get bot maintenance state."""
    session = SessionLocal()
    try:
        state = session.query(BotState).first()
        if not state:
            state = BotState(is_maintenance=False)
            session.add(state)
            session.commit()
            session.refresh(state)
        session.expunge(state)
        return state
    finally:
        session.close()


def set_maintenance(is_maintenance: bool, updated_by: int = None, message: str = None) -> bool:
    """Set maintenance mode."""
    session = SessionLocal()
    try:
        state = session.query(BotState).first()
        if not state:
            state = BotState()
            session.add(state)

        state.is_maintenance = is_maintenance
        state.updated_by = updated_by
        if message:
            state.maintenance_message = message
        state.updated_at = datetime.now()

        session.commit()
        logger.info(f"Bot maintenance mode: {'ON' if is_maintenance else 'OFF'}")
        return True
    except Exception as e:
        session.rollback()
        logger.error(f"Error setting maintenance mode: {e}")
        return False
    finally:
        session.close()


# ━━━━━━━━━━━━━━━━━━━━ Black Market ━━━━━━━━━━━━━━━━━━━━


def get_user_active_listings(user_id: int) -> list:
    """Active listings for a telegram user (eager-loaded)."""
    session = SessionLocal()
    try:
        user = session.query(User).filter(User.user_id == user_id).first()
        if not user:
            return []
        listings = (
            session.query(BlackMarketListing)
            .options(
                joinedload(BlackMarketListing.seller).joinedload(User.tribe),
                joinedload(BlackMarketListing.item),
            )
            .filter(BlackMarketListing.seller_id == user.id, BlackMarketListing.is_active == True)
            .order_by(BlackMarketListing.created_at.desc())
            .all()
        )
        result = []
        for listing in listings:
            try:
                _ = listing.seller
                if listing.seller:
                    _ = listing.seller.tribe
                _ = listing.item
                session.expunge(listing)
                result.append(listing)
            except Exception as e:
                logger.warning(f"⚠️ خطا در expunge listing {getattr(listing,'id',None)}: {e}")
                continue
        return result
    finally:
        session.close()


def get_active_black_market_listings(exclude_user_id: int = None) -> list:
    """All active listings (optionally exclude seller telegram id), eager-loaded."""
    session = SessionLocal()
    try:
        listings = (
            session.query(BlackMarketListing)
            .options(
                joinedload(BlackMarketListing.seller).joinedload(User.tribe),
                joinedload(BlackMarketListing.item),
            )
            .filter(BlackMarketListing.is_active == True)
            .order_by(BlackMarketListing.created_at.desc())
            .all()
        )
        result = []
        for listing in listings:
            try:
                if exclude_user_id and listing.seller and listing.seller.user_id == exclude_user_id:
                    continue
                _ = listing.seller
                if listing.seller:
                    _ = listing.seller.tribe
                _ = listing.item
                session.expunge(listing)
                result.append(listing)
            except Exception as e:
                logger.warning(f"⚠️ خطا در expunge listing {getattr(listing,'id',None)}: {e}")
                continue
        return result
    finally:
        session.close()
def add_black_market_listing(seller_user_id: int, item_numeric_id: int, quantity: int, price: float):
    """Create listing: remove items from seller inventory and list them."""
    session = SessionLocal()
    try:
        from config import BLACK_MARKET_MAX_LISTINGS
        user = session.query(User).filter(User.user_id == seller_user_id).first()
        if not user:
            return (False, "کاربر یافت نشد")
        if not user.tribe_id:
            return (False, "ابتدا باید عضو قبیله باشید")

        qty = int(quantity)
        price = float(price)
        if qty <= 0:
            return (False, "تعداد نامعتبر است")
        if price <= 0:
            return (False, "قیمت نامعتبر است")

        active_count = (session.query(BlackMarketListing)
                        .filter(BlackMarketListing.seller_id == user.id,
                                BlackMarketListing.is_active == True)
                        .count())
        if active_count >= int(BLACK_MARKET_MAX_LISTINGS):
            return (False, f"شما به محدودیت {int(BLACK_MARKET_MAX_LISTINGS)} آگهی فعال رسیده‌اید.")

        item = session.query(Item).filter(Item.id == item_numeric_id).first()
        if not item:
            return (False, "آیتم یافت نشد")

        inv = (session.query(Inventory)
               .filter(Inventory.tribe_id == user.tribe_id, Inventory.item_id == item.id)
               .first())
        if not inv or inv.quantity < qty:
            have = inv.quantity if inv else 0
            return (False, f"موجودی کافی نیست (موجودی: {have})")

        inv.quantity -= qty
        if inv.quantity <= 0:
            session.delete(inv)

        listing = BlackMarketListing(
            seller_id=user.id,
            item_id=item.id,
            quantity=qty,
            price_per_unit=price,
            is_active=True
        )
        session.add(listing)
        session.commit()
        session.refresh(listing)
        listing_id = listing.id
        item_name = item.name
        return (True, "ok", {"listing_id": listing_id, "item_name": item_name, "quantity": qty, "price": price})
    except Exception as e:
        session.rollback()
        logger.error(f"add_black_market_listing error: {e}")
        return (False, "خطای داخلی")
    finally:
        session.close()


def cancel_black_market_listing(listing_id: int, seller_user_id: int):
    """Cancel listing and return items to seller tribe inventory."""
    session = SessionLocal()
    try:
        user = session.query(User).filter(User.user_id == seller_user_id).first()
        if not user:
            return (False, "کاربر یافت نشد")
        listing = (session.query(BlackMarketListing)
                   .options(joinedload(BlackMarketListing.item))
                   .filter(BlackMarketListing.id == listing_id, BlackMarketListing.is_active == True)
                   .first())
        if not listing:
            return (False, "آگهی یافت نشد")
        if listing.seller_id != user.id:
            return (False, "این آگهی متعلق به شما نیست")
        if not user.tribe_id:
            return (False, "شما قبیله ندارید")

        inv = (session.query(Inventory)
               .filter(Inventory.tribe_id == user.tribe_id, Inventory.item_id == listing.item_id)
               .first())
        if inv:
            inv.quantity += listing.quantity
        else:
            session.add(Inventory(tribe_id=user.tribe_id, item_id=listing.item_id, quantity=listing.quantity))

        listing.is_active = False
        session.commit()
        return (True, "آگهی لغو شد و آیتم به خزانه برگشت")
    except Exception as e:
        session.rollback()
        logger.error(f"cancel_black_market_listing error: {e}")
        return (False, "خطای داخلی")
    finally:
        session.close()


def buy_black_market_listing(listing_id: int, buyer_user_id: int):
    """Buy a listing: transfer money seller<-buyer and item to buyer tribe."""
    session = SessionLocal()
    try:
        buyer = session.query(User).filter(User.user_id == buyer_user_id).first()
        if not buyer:
            return (False, "کاربر یافت نشد")
        if not buyer.tribe_id:
            return (False, "ابتدا باید عضو قبیله باشید")

        listing = (session.query(BlackMarketListing)
                   .options(joinedload(BlackMarketListing.item), joinedload(BlackMarketListing.seller))
                   .filter(BlackMarketListing.id == listing_id, BlackMarketListing.is_active == True)
                   .first())
        if not listing:
            return (False, "این آگهی دیگر فعال نیست")
        if listing.seller and listing.seller.user_id == buyer_user_id:
            return (False, "نمی‌توانید آگهی خودتان را بخرید")

        total_price = float(listing.price_per_unit) * int(listing.quantity)
        if (buyer.money or 0) < total_price:
            return (False, f"پول کافی ندارید (نیاز: {total_price:,.0f})")

        seller = session.query(User).filter(User.id == listing.seller_id).first()
        if not seller:
            return (False, "فروشنده یافت نشد")

        buyer.money = (buyer.money or 0) - total_price
        seller.money = (seller.money or 0) + total_price

        inv = (session.query(Inventory)
               .filter(Inventory.tribe_id == buyer.tribe_id, Inventory.item_id == listing.item_id)
               .first())
        if inv:
            inv.quantity += listing.quantity
        else:
            session.add(Inventory(tribe_id=buyer.tribe_id, item_id=listing.item_id, quantity=listing.quantity))

        listing.is_active = False
        item_name = listing.item.name if listing.item else "آیتم"
        qty = listing.quantity
        seller_tg_id = seller.user_id
        session.commit()
        return (True, "خرید انجام شد", {"item_name": item_name, "quantity": qty, "total_price": total_price, "seller_user_id": seller_tg_id})
    except Exception as e:
        session.rollback()
        logger.error(f"buy_black_market_listing error: {e}")
        return (False, "خطای داخلی")
    finally:
        session.close()
