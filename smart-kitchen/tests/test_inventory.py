import pytest
from services import inventory_service as inv


def test_add_and_get():
    inv.add_product("  Eggs ", 10, "unit", "dairy", "2026-12-20")
    items = inv.get_inventory()
    assert len(items) == 1 and items[0]["name"] == "eggs"


def test_add_rejects_bad_quantity_and_date():
    with pytest.raises(ValueError):
        inv.add_product("milk", -1)
    with pytest.raises(ValueError):
        inv.add_product("milk", 1, expiration_date="banana")


def test_same_product_different_batches():
    inv.add_product("milk", 1, expiration_date="2026-12-10")
    inv.add_product("milk", 2, expiration_date="2026-12-20")
    assert len(inv.search_product("milk")) == 2


def test_update_only_given_fields():
    p = inv.add_product("eggs", 10)
    updated = inv.update_product(p["id"], quantity=6)
    assert updated["quantity"] == 6 and updated["name"] == "eggs"


def test_update_errors():
    with pytest.raises(ValueError):
        inv.update_product(999, quantity=1)
    p = inv.add_product("eggs", 10)
    with pytest.raises(ValueError):
        inv.update_product(p["id"])


def test_remove():
    p = inv.add_product("eggs", 10)
    inv.remove_product(p["id"])
    assert inv.get_inventory() == []
    with pytest.raises(ValueError):
        inv.remove_product(p["id"])


def test_search_by_name_and_category():
    inv.add_product("cottage cheese", 1, category="dairy")
    inv.add_product("tomato", 5, category="vegetable")
    assert [p["name"] for p in inv.search_product("COTTAGE")] == ["cottage cheese"]
    assert [p["name"] for p in inv.search_product("veg")] == ["tomato"]
