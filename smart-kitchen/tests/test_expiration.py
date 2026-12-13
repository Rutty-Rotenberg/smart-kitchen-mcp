from datetime import date
from services import inventory_service as inv, expiration_service as exp

TODAY = date(2026, 12, 7)


def seed():
    inv.add_product("old yogurt", 1, expiration_date="2026-12-05")
    inv.add_product("cottage cheese", 1, expiration_date="2026-12-09")
    inv.add_product("expires today", 1, expiration_date="2026-12-07")
    inv.add_product("eggs", 10, expiration_date="2026-12-20")
    inv.add_product("rice", 1)  # no date


def test_expired_is_separate_from_expiring():
    seed()
    expired = [p["name"] for p in exp.get_expired_products(TODAY)]
    expiring = [p["name"] for p in exp.get_expiring_products(3, TODAY)]
    assert expired == ["old yogurt"]
    assert expiring == ["expires today", "cottage cheese"]


def test_days_left():
    seed()
    items = {p["name"]: p["days_left"] for p in exp.get_expiring_products(3, TODAY)}
    assert items["cottage cheese"] == 2 and items["expires today"] == 0


def test_summary_counts():
    seed()
    s = exp.get_expiration_summary(3, TODAY)
    assert (s["total_products"], s["expired_count"], s["expiring_soon_count"],
            s["no_expiration_date_count"], s["ok_count"]) == (5, 1, 2, 1, 1)


def test_product_status():
    assert exp.product_status(None, TODAY) == (None, "no_date")
    assert exp.product_status("2026-12-05", TODAY) == (-2, "expired")
    assert exp.product_status("2026-12-07", TODAY) == (0, "expiring")
    assert exp.product_status("2026-12-10", TODAY) == (3, "expiring")
    assert exp.product_status("2026-12-11", TODAY) == (4, "ok")
