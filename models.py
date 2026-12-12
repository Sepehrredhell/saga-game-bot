# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 📊 فایل مدل‌های دیتابیس
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class User(Base):
    """مدل کاربران"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, unique=True, nullable=False)  # آیدی تلگرام
    username = Column(String(100))
    tribe_id = Column(Integer, ForeignKey("tribes.id"))
    money = Column(Float, default=5000)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # روابط
    tribe = relationship("Tribe", back_populates="members")
    scenarios = relationship("Scenario", back_populates="creator")
    announcements = relationship("Announcement", back_populates="creator")
    admin_profile = relationship("Admin", back_populates="user", uselist=False)


class Tribe(Base):
    """مدل قبایل"""
    __tablename__ = "tribes"
    
    id = Column(Integer, primary_key=True)
    tribe_id = Column(String(50), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    team = Column(String(50), nullable=False)  # گرگینه، خونآشام، انسان
    budget = Column(Float, default=10000)
    is_private = Column(Boolean, default=False)  # برای سازگاری نگه داشته شده
    is_locked = Column(Boolean, default=False)  # جدید
    invite_code = Column(String(20), unique=True, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # روابط
    members = relationship("User", back_populates="tribe")
    inventory = relationship("Inventory", back_populates="tribe", cascade="all, delete-orphan")
    income_sources = relationship("IncomeSource", back_populates="tribe", cascade="all, delete-orphan")
    scenarios = relationship("Scenario", back_populates="tribe")


class Item(Base):
    __tablename__ = "items"
    
    id = Column(Integer, primary_key=True)
    item_id = Column(String(50), unique=True, nullable=False)  # شناسه منحصربه‌فرد
    name = Column(String(100), nullable=False)
    team = Column(String(50), nullable=False)  # گرگینه، خون‌آشام، انسان
    category = Column(String(50), nullable=False)  # نیرو، سلاح، زره، مصرفی
    subcategory = Column(String(50), nullable=True)  # زمینی، هوایی، دریایی، جاسوسی، حفاظتی
    power = Column(Integer, default=0)  # قدرت (برای نیروها/سلاح/زره)
    price = Column(Float, nullable=False)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    
    # روابط
    inventory_items = relationship("Inventory", back_populates="item")


class Inventory(Base):
    """مدل انبار قبایل"""
    __tablename__ = "inventory"
    
    id = Column(Integer, primary_key=True)
    tribe_id = Column(Integer, ForeignKey("tribes.id"), nullable=False)
    item_id = Column(Integer, ForeignKey("items.id"), nullable=False)
    quantity = Column(Integer, default=0)
    
    # روابط
    tribe = relationship("Tribe", back_populates="inventory")
    item = relationship("Item", back_populates="inventory_items")


class IncomeSource(Base):
    """مدل منابع درآمد (معادن و ...)"""
    __tablename__ = "income_sources"
    
    id = Column(Integer, primary_key=True)
    tribe_id = Column(Integer, ForeignKey("tribes.id"), nullable=False)
    source_name = Column(String(100), nullable=False)
    source_id = Column(String(50), nullable=False)
    level = Column(Integer, default=1)
    base_income = Column(Float, nullable=False)
    last_claimed = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    
    # روابط
    tribe = relationship("Tribe", back_populates="income_sources")


class Announcement(Base):
    """مدل بیانیه‌ها"""
    __tablename__ = "announcements"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    tribe_id = Column(Integer, ForeignKey("tribes.id"))
    title = Column(String(200))
    content = Column(Text, nullable=False)
    image_file_id = Column(String(200), nullable=True)  # برای ذخیره فایل‌آیدی تصویر
    message_id = Column(Integer, nullable=True)  # آیدی پیام ارسال شده در کانال
    created_at = Column(DateTime, default=datetime.now)
    
    # روابط
    creator = relationship("User", back_populates="announcements")


class ScenarioCategory(Base):
    """مدل دسته بندی های سناریو (نوع عملیات)"""
    __tablename__ = "scenario_categories"
    
    id = Column(Integer, primary_key=True)
    category_id = Column(String(50), unique=True, nullable=False)  # "attack", "defense", ...
    name = Column(String(100), nullable=False)  # "حمله", "دفاع", ...
    group_id = Column(String(50), nullable=True)  # آیدی گروه تلگرام
    is_locked = Column(Boolean, default=False)  # قفل/باز
    created_at = Column(DateTime, default=datetime.now)
    
    # روابط
    scenarios = relationship("Scenario", back_populates="category")


class Scenario(Base):
    """مدل سناریوهای جنگی"""
    __tablename__ = "scenarios"
    
    id = Column(Integer, primary_key=True)
    tribe_id = Column(Integer, ForeignKey("tribes.id"))
    creator_id = Column(Integer, ForeignKey("users.id"))
    category_id = Column(Integer, ForeignKey("scenario_categories.id"))
    operation_type = Column(String(50))  # حمله/دفاع/... (از category_id میاد)
    forces = Column(JSON)  # {"item_id": quantity, ...}
    description = Column(Text, nullable=False)
    status = Column(String(20), default="pending")  # pending/reviewed/completed/rejected
    group_message_id = Column(Integer, nullable=True)  # آیدی پیام توی گروه
    admin_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # روابط
    tribe = relationship("Tribe", back_populates="scenarios")
    creator = relationship("User", back_populates="scenarios")
    category = relationship("ScenarioCategory", back_populates="scenarios")


class Admin(Base):
    """مدل ادمین‌ها"""
    __tablename__ = "admins"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    level = Column(Integer, default=1)  # سطح دسترسی
    permissions = Column(JSON)  # JSON حاوی دسترسی‌های مختلف
    created_at = Column(DateTime, default=datetime.now)
    
    # روابط
    user = relationship("User", back_populates="admin_profile")


class TransferLog(Base):
    """مدل گزارش انتقالات نیرو"""
    __tablename__ = "transfer_logs"
    
    id = Column(Integer, primary_key=True)
    from_tribe_id = Column(Integer, ForeignKey("tribes.id"))
    to_tribe_id = Column(Integer, ForeignKey("tribes.id"))
    item_id = Column(Integer, ForeignKey("items.id"))
    quantity = Column(Integer)
    transferred_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.now)


class InviteCode(Base):
    """مدل کدهای دعوت"""
    __tablename__ = "invite_codes"
    
    id = Column(Integer, primary_key=True)
    code = Column(String(20), unique=True, nullable=False)
    tribe_id = Column(Integer, ForeignKey("tribes.id"))
    is_active = Column(Boolean, default=True)
    used_by = Column(Integer, nullable=True)  # آیدی کاربری که استفاده کرده
    created_at = Column(DateTime, default=datetime.now)
    expires_at = Column(DateTime, nullable=True)  # جدید


class BotState(Base):
    """وضعیت ربات (روشن / تعمیر)"""
    __tablename__ = "bot_state"

    id = Column(Integer, primary_key=True)
    is_maintenance = Column(Boolean, default=False)
    maintenance_message = Column(Text, default="🛠️ ربات در حال تعمیر است. لطفاً بعداً تلاش کنید.")
    updated_by = Column(Integer, nullable=True)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class BlackMarketListing(Base):
    """آگهی بازار سیاه"""
    __tablename__ = "black_market_listings"

    id = Column(Integer, primary_key=True)
    seller_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    item_id = Column(Integer, ForeignKey("items.id"), nullable=False)
    quantity = Column(Integer, default=1)
    price_per_unit = Column(Float, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)

    seller = relationship("User")
    item = relationship("Item")
