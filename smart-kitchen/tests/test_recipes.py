from datetime import date
import pytest
from integrations import recipe_api
from services import inventory_service as inv, recipe_service as rs

TODAY = date(2026, 12, 7)


def meal(ext_id, name, *ingredients):
    return {"external_id": ext_id, "name": name, "category": "Test", "area": "Test",
            "instructions": "Cook it.",
            "ingredients": [{"name": n, "measure": "1"} for n in ingredients]}


def seed_recipes():
    rs.save_recipe(meal("1", "Tomato Omelette", "Eggs", "Tomatoes", "Salt"))
    rs.save_recipe(meal("2", "Pancakes", "Eggs", "Flour", "Milk"))
    rs.save_recipe(meal("3", "Cheese Toast", "Cottage Cheese", "Bread"))


def seed_inventory():
    inv.add_product("eggs", 10, expiration_date="2026-12-20")
    inv.add_product("tomato", 5, expiration_date="2026-12-20")
    inv.add_product("cottage cheese", 1, expiration_date="2026-12-09")


def test_normalize():
    assert rs.normalize_ingredient("Tomatoes ") == "tomato"
    assert rs.normalize_ingredient("Green  Onions") == "green onion"
    assert rs.normalize_ingredient("Eggs") == "egg"
    assert rs.normalize_ingredient("Cheese") == "cheese"


def test_parse_meal_skips_empty_ingredients():
    raw = {"idMeal": "9", "strMeal": "X", "strIngredient1": "Egg", "strMeasure1": "2",
           "strIngredient2": "", "strMeasure2": " ", "strIngredient3": None}
    parsed = recipe_api.parse_meal(raw)
    assert parsed["ingredients"] == [{"name": "Egg", "measure": "2"}]


def test_save_recipe_twice_is_ignored():
    assert rs.save_recipe(meal("1", "A", "Egg")) is True
    assert rs.save_recipe(meal("1", "A", "Egg")) is False
    assert rs.count_recipes() == 1


def test_suggestions_ranking_and_missing():
    seed_recipes(); seed_inventory()
    result = rs.suggest_recipes(today=TODAY)
    assert [r["name"] for r in result] == ["Tomato Omelette", "Cheese Toast", "Pancakes"]
    omelette = result[0]
    assert omelette["match_percent"] == 100.0     # salt is a staple, ignored
    toast = result[1]
    assert toast["match_percent"] == 50.0 and toast["expiring_used"] == ["Cottage Cheese"]
    assert toast["score"] == 65.0                 # 50 + expiring bonus
    assert result[2]["missing"] == ["Flour", "Milk"]


def test_expired_products_are_not_used():
    rs.save_recipe(meal("3", "Cheese Toast", "Cottage Cheese", "Bread"))
    inv.add_product("cottage cheese", 1, expiration_date="2026-12-01")
    assert rs.suggest_recipes(today=TODAY) == []


def test_find_missing_ingredients():
    seed_recipes(); seed_inventory()
    recipe_id = rs.suggest_recipes(today=TODAY)[2]["recipe_id"]
    result = rs.find_missing_ingredients(recipe_id, today=TODAY)
    assert [m["name"] for m in result["missing"]] == ["Flour", "Milk"]


def test_import_uses_api_and_skips_duplicates(monkeypatch):
    monkeypatch.setattr(recipe_api, "search_meals_by_letter",
                        lambda letter: [meal("1", "A", "Egg")] if letter == "a" else [])
    assert rs.import_recipes(10)["added"] == 1
    assert rs.import_recipes(10) == {"added": 0, "already_stored": 1, "total_recipes": 1}


def test_search_online_falls_back_to_local_when_api_down(monkeypatch):
    seed_recipes()

    def boom(_):
        raise recipe_api.RecipeAPIError("no internet")
    monkeypatch.setattr(recipe_api, "filter_by_ingredient", boom)
    result = rs.search_online("eggs")
    assert result["source"].startswith("local") and "no internet" in result["api_error"]
    assert {r["name"] for r in result["recipes"]} == {"Tomato Omelette", "Pancakes"}


def test_search_online_caches_results(monkeypatch):
    monkeypatch.setattr(recipe_api, "filter_by_ingredient",
                        lambda i: [{"external_id": "7", "name": "Soup"}])
    monkeypatch.setattr(recipe_api, "lookup_meal", lambda i: meal("7", "Soup", "Tomato"))
    assert rs.search_online("tomato")["source"] == "online"
    assert rs.count_recipes() == 1


def test_recipe_details_unknown_id():
    with pytest.raises(ValueError):
        rs.get_recipe_details(999)
