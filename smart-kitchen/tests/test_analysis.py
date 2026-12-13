from datetime import date
from services import analysis_service as an, inventory_service as inv, recipe_service as rs

TODAY = date(2026, 12, 7)


def meal(ext_id, name, *ingredients):
    return {"external_id": ext_id, "name": name, "category": "x", "area": "x", "instructions": "x",
            "ingredients": [{"name": n, "measure": "1"} for n in ingredients]}


def seed():
    inv.add_product("cottage cheese", 1, "tub", expiration_date="2026-12-09")   # 2 days
    inv.add_product("milk", 1, "liter", expiration_date="2026-12-10")           # 3 days
    inv.add_product("eggs", 12, "unit", expiration_date="2026-12-30")           # far away, but a large quantity
    inv.add_product("tomato", 3, "unit", expiration_date="2026-12-30")
    inv.add_product("onion", 2, "unit")
    inv.add_product("potato", 2, "unit")
    inv.add_product("old yogurt", 1, "unit", expiration_date="2026-12-05")      # expired
    inv.add_product("rice", 1, "kg")                                            # no date


def test_use_first_is_ranked_by_urgency():
    seed()
    use_first, expired = an.rank_products_to_use(TODAY)
    assert [p["name"] for p in use_first] == ["cottage cheese", "milk", "eggs"]
    assert use_first[0]["reasons"] == ["expires in 2 days"]
    assert use_first[2]["reasons"] == ["large quantity (12 unit)"]
    assert use_first[0]["urgency"] > use_first[1]["urgency"] > use_first[2]["urgency"]


def test_expired_are_reported_separately():
    seed()
    _, expired = an.rank_products_to_use(TODAY)
    assert expired == [{"name": "old yogurt", "days_ago": 2}]


def test_no_bulk_flag_without_enough_products_of_same_unit():
    inv.add_product("eggs", 50, "unit")
    inv.add_product("rice", 1, "kg")
    use_first, _ = an.rank_products_to_use(TODAY)
    assert use_first == []


def test_analyze_kitchen_ranks_meals_with_priority_items():
    seed()
    rs.save_recipe(meal("1", "Cheese Toast", "Cottage Cheese", "Bread"))
    rs.save_recipe(meal("2", "Omelette", "Eggs", "Tomatoes", "Salt"))
    rs.save_recipe(meal("3", "Lasagna", "Pasta", "Beef", "Cheese"))     # nothing in stock -> not suggested
    result = an.analyze_kitchen(today=TODAY)
    names = [m["name"] for m in result["suggested_meals"]]
    assert names == ["Omelette", "Cheese Toast"]
    assert result["suggested_meals"][0]["uses_priority_items"] == ["Eggs"]
    assert result["suggested_meals"][1]["expiring_used"] == ["Cottage Cheese"]
    assert result["to_buy_for_best_meal"] == []
    assert result["expired_check_or_discard"][0]["name"] == "old yogurt"


def test_to_buy_lists_missing_for_best_meal():
    inv.add_product("cottage cheese", 1, "tub", expiration_date="2026-12-09")
    rs.save_recipe(meal("1", "Cheese Toast", "Cottage Cheese", "Bread"))
    assert an.analyze_kitchen(today=TODAY)["to_buy_for_best_meal"] == ["Bread"]


def test_empty_inventory():
    assert "empty" in an.analyze_kitchen(today=TODAY)["message"]


def test_item_expiring_soon_outweighs_a_bulk_item_in_meal_ranking():
    """Chicken (2 days left) should beat eggs (large quantity, 3 weeks left) even when the match % is a bit lower."""
    inv.add_product("chicken breast", 2, "unit", expiration_date="2026-12-09")
    inv.add_product("milk", 1, "liter", expiration_date="2026-12-10")
    inv.add_product("eggs", 16, "unit", expiration_date="2026-12-30")
    for name, qty, unit in [("onion", 4, "unit"), ("potato", 6, "unit"), ("butter", 1, "pack"), ("flour", 1, "kg")]:
        inv.add_product(name, qty, unit)
    rs.save_recipe(meal("1", "Rappie Pie", "Chicken Breast", "Onion", "Potato", "Butter", "Chicken Stock"))
    rs.save_recipe(meal("2", "Yorkshire Puddings", "Eggs", "Milk", "Flour", "Sunflower Oil"))
    meals = an.analyze_kitchen(today=TODAY)["suggested_meals"]
    assert [m["name"] for m in meals] == ["Rappie Pie", "Yorkshire Puddings"]
    assert meals[0]["match_percent"] == 80.0 and meals[1]["match_percent"] == 75.0
    assert an.analyze_kitchen(today=TODAY)["to_buy_for_best_meal"] == ["Chicken Stock"]
