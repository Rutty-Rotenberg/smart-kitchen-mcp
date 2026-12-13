import seed_demo
from services import inventory_service as inv, recipe_service as rs, shopping_service as sh


def test_seed_adds_demo_products_once():
    first = seed_demo.seed()
    assert len(first) == len(seed_demo.DEMO) and seed_demo.seed() == []


def test_reset_refreshes_products_and_shopping_but_keeps_recipes():
    rs.save_recipe({"external_id": "1", "name": "Keep me", "category": "x", "area": "x", "instructions": "x",
                    "ingredients": [{"name": "Egg", "measure": "1"}]})
    inv.add_product("my private item", 1)
    sh.add_to_shopping_list("bread")
    added = seed_demo.reset()
    names = {p["name"] for p in inv.get_inventory()}
    assert "my private item" not in names and len(added) == len(seed_demo.DEMO)
    assert sh.get_shopping_list() == []
    assert rs.count_recipes() == 1
