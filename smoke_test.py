"""
Smoke test for SAGA bot — tests DB layer and basic flows.
Run: python smoke_test.py
"""
import os
import sys

# Ensure Unicode output on Windows consoles
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# Override env for testing
os.environ["BOT_TOKEN"] = "test"
os.environ["ADMIN_IDS"] = "1"
os.environ["CHANNEL_ID"] = "@test"
os.environ["DATABASE_URL"] = "sqlite:///smoke_test.db"

# Delete old test DB
if os.path.exists("smoke_test.db"):
    os.remove("smoke_test.db")

from database import (
    init_db, register_user, get_user, get_all_users,
    create_tribe, get_tribe, get_all_tribes, assign_user_to_tribe,
    add_initial_items, add_scenario_categories,
    get_shop_items, get_item, add_to_inventory, get_inventory,
    buy_income_source, get_income_sources, claim_daily_income,
    save_scenario, get_scenario, get_pending_scenarios,
    update_scenario_status, record_scenario_outcome,
    is_admin, set_admin,
    update_shop_item_price, is_item_in_inventory,
    safe_delete_scenario_category,
)

PASS = 0
FAIL = 0


def check(name, condition):
    global PASS, FAIL
    if condition:
        print(f"✅ {name}")
        PASS += 1
    else:
        print(f"❌ {name}")
        FAIL += 1


def main():
    print("=" * 60)
    print("🧪 SAGA Bot — Smoke Test")
    print("=" * 60)

    # ۱. Init DB
    init_db()
    check("init_db()", True)

    # ۲. Register user
    user = register_user(1, "test_user")
    check("register_user", user is not None and user.user_id == 1)

    # ۳. Get user
    fetched = get_user(1)
    check("get_user", fetched is not None and fetched.username == "test_user")

    # ۴. Create tribe
    tribe = create_tribe("test_tribe", "Test Tribe", "انسان", False, 10000)
    check("create_tribe", tribe is not None and tribe.tribe_id == "test_tribe")

    # ۵. Get tribe
    t = get_tribe("test_tribe")
    check("get_tribe", t is not None and t.name == "Test Tribe")

    # ۶. Assign user
    ok = assign_user_to_tribe(1, "test_tribe")
    check("assign_user_to_tribe", ok)

    # ۷. User after assign
    u = get_user(1)
    check("user.tribe after assign", u.tribe is not None and u.tribe.tribe_id == "test_tribe")

    # ۸. Shop items
    items = get_shop_items("انسان")
    check("get_shop_items", len(items) > 0)

    if items:
        item = items[0]
        # ۹. Add to inventory
        ok = add_to_inventory("test_tribe", item.item_id, 5)
        check("add_to_inventory", ok)

        # ۱۰. Get inventory
        inv = get_inventory("test_tribe")
        check("get_inventory", len(inv) > 0 and inv[0].item is not None)

        # ۱۱. is_item_in_inventory
        check("is_item_in_inventory", is_item_in_inventory(item.item_id))

        # ۱۲. Update price
        ok = update_shop_item_price(item.item_id, 999)
        check("update_shop_item_price", ok)
        check("price updated", get_item(item.item_id).price == 999)

    # ۱۳. Income
    ok = buy_income_source("test_tribe", "mine_gold", "معدن سونایی", 500)
    check("buy_income_source", ok)

    sources = get_income_sources("test_tribe")
    check("get_income_sources", len(sources) > 0)

    income = claim_daily_income("test_tribe")
    check("claim_daily_income", income > 0)

    # ۱۴. Scenario
    scenario = save_scenario(
        tribe_id="test_tribe",
        creator_id=1,
        category_id="front_north",
        operation_type="حمله",
        forces={"w_sword": 3},
        description="Test scenario",
    )
    check("save_scenario", scenario is not None)

    if scenario:
        s = get_scenario(scenario.id)
        check("get_scenario", s is not None and s.operation_type == "حمله")
        check("get_scenario.tribe", s.tribe is not None)
        check("get_scenario.creator", s.creator is not None)
        check("get_scenario.category", s.category is not None)

        pending = get_pending_scenarios()
        check("get_pending_scenarios", any(x.id == scenario.id for x in pending))

        ok = update_scenario_status(scenario.id, "approved")
        check("update_scenario_status", ok)

        ok = record_scenario_outcome(scenario.id, "draw")
        check("record_scenario_outcome", ok)

    # ۱۵. Admin
    check("is_admin non-admin", not is_admin(999))
    set_admin(1, True)
    check("is_admin after set", is_admin(1))

    # ۱۶. Category delete protection
    # front_north has a scenario, should fail
    ok, msg = safe_delete_scenario_category("front_north")
    check("safe_delete_scenario_category blocks", not ok and "سناریو" in msg)

    # ۱۷. Get all users
    users = get_all_users()
    check("get_all_users", len(users) >= 1)

    # ۱۸. Get all tribes
    tribes = get_all_tribes()
    check("get_all_tribes", len(tribes) >= 1)

    # Cleanup
    print("\n🧹 Cleaning up test DB...")
    try:
        from database import engine
        engine.dispose()
    except Exception:
        pass
    try:
        if os.path.exists("smoke_test.db"):
            os.remove("smoke_test.db")
            print("✅ smoke_test.db removed")
    except Exception as e:
        print(f"⚠️ Could not remove smoke_test.db: {e}")
    print("=" * 60)

    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
