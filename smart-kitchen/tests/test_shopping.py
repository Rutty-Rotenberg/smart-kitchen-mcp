from datetime import date
import pytest
from services import inventory_service as inv, recipe_service as rs, shopping_service as sh

TODAY = date(2026, 12, 7)


def test_skips_items_in_inventory():
    inv.add_product("eggs", 10, expiration_date="2026-12-20")
    r = sh.add_to_shopping_list("Eggs", today=TODAY)
    assert r == {"added": False, "name": "Eggs", "reason": "already in inventory"}
    assert sh.get_shopping_list() == []


def test_expired_item_can_be_bought_again():
    inv.add_product("milk", 1, expiration_date="2026-12-01")
    assert sh.add_to_shopping_list("milk", today=TODAY)["added"] is True


def test_no_duplicates_on_list_and_plural_forms():
    assert sh.add_to_shopping_list("Tomatoes", today=TODAY)["added"] is True
    r = sh.add_to_shopping_list("tomato", today=TODAY)
    assert r["added"] is False and "shopping list" in r["reason"]


def test_purchased_item_can_be_added_again():
    item = sh.add_to_shopping_list("bread", today=TODAY)
    sh.mark_as_purchased(item["id"])
    assert sh.get_shopping_list() == []
    assert len(sh.get_shopping_list(include_purchased=True)) == 1
    assert sh.add_to_shopping_list("bread", today=TODAY)["added"] is True


def test_mark_unknown_id():
    with pytest.raises(ValueError):
        sh.mark_as_purchased(999)


def test_add_missing_from_recipe_skips_what_we_have():
    inv.add_product("eggs", 10, expiration_date="2026-12-20")
    rs.save_recipe({"external_id": "2", "name": "Pancakes", "category": "x", "area": "x",
                    "instructions": "x",
                    "ingredients": [{"name": "Eggs", "measure": "2"},
                                    {"name": "Flour", "measure": "1 cup"},
                                    {"name": "Milk", "measure": "300ml"}]})
    recipe_id = rs.suggest_recipes(today=TODAY)[0]["recipe_id"]
    result = sh.add_missing_from_recipe(recipe_id, today=TODAY)
    assert result["added"] == ["Flour", "Milk"] and result["skipped"] == []
    names = [i["product_name"] for i in sh.get_shopping_list()]
    assert names == ["Flour", "Milk"] and "Eggs" not in names


def test_create_shopping_list_reports_skipped():
    inv.add_product("eggs", 10)
    result = sh.create_shopping_list(["eggs", "bread", "bread"])
    assert result["added"] == ["bread"] and len(result["skipped"]) == 2
