import string
from datetime import date, timedelta

from config import EXPIRING_BONUS, EXPIRING_SOON_DAYS, STAPLES
from database.db import get_connection
from integrations import recipe_api
from services import inventory_service
from services.errors import NotFoundError


# ---------- ingredient name normalization ----------

def _singular(word: str) -> str:
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith("oes") and len(word) > 4:
        return word[:-2]
    if word.endswith(("ss", "us")) or len(word) <= 3:
        return word
    return word[:-1] if word.endswith("s") else word


def normalize_ingredient(name: str) -> str:
    """'Tomatoes ' -> 'tomato', 'Green  Onions' -> 'green onion'."""
    return " ".join(_singular(w) for w in name.lower().split())


# ---------- storing recipes ----------

def save_recipe(meal: dict) -> bool:
    """Save one parsed meal with its ingredients. Returns False if it was already stored."""
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT OR IGNORE INTO recipes (external_id, name, category, area, instructions) "
            "VALUES (?, ?, ?, ?, ?)",
            (meal["external_id"], meal["name"], meal.get("category"),
             meal.get("area"), meal.get("instructions")),
        )
        if cur.rowcount == 0:
            return False
        for ing in meal["ingredients"]:
            conn.execute(
                "INSERT INTO recipe_ingredients (recipe_id, ingredient_name, normalized_name, measure) "
                "VALUES (?, ?, ?, ?)",
                (cur.lastrowid, ing["name"], normalize_ingredient(ing["name"]), ing["measure"]),
            )
    return True


def import_recipes(max_recipes: int = 50) -> dict:
    """Pull recipes from TheMealDB and store up to max_recipes NEW ones.
    Takes recipes round-robin across the alphabet so the result is varied, not all 'A...' names.
    Recipes that are already stored are skipped, so running it again adds more."""
    by_letter = [recipe_api.search_meals_by_letter(l) for l in string.ascii_lowercase]
    added = skipped = 0
    rounds = max((len(m) for m in by_letter), default=0)
    for i in range(rounds):
        for meals in by_letter:
            if added >= max_recipes:
                break
            if i < len(meals):
                if save_recipe(meals[i]):
                    added += 1
                else:
                    skipped += 1
    return {"added": added, "already_stored": skipped, "total_recipes": count_recipes()}


def count_recipes() -> int:
    with get_connection() as conn:
        return conn.execute("SELECT COUNT(*) FROM recipes").fetchone()[0]


def search_online(ingredient: str, limit: int = 5) -> dict:
    """Search TheMealDB by ingredient and cache the results locally.
    If the API is down, fall back to the recipes already stored."""
    try:
        found = recipe_api.filter_by_ingredient(ingredient)[:limit]
        recipes = []
        for item in found:
            meal = recipe_api.lookup_meal(item["external_id"])
            if meal:
                save_recipe(meal)
                recipes.append({"name": meal["name"], "external_id": meal["external_id"]})
        return {"source": "online", "recipes": recipes}
    except recipe_api.RecipeAPIError as e:
        return {"source": "local (API unavailable)", "api_error": str(e),
                "recipes": search_local(ingredient, limit)}


def search_local(ingredient: str, limit: int = 5) -> list[dict]:
    norm = normalize_ingredient(ingredient)
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT DISTINCT r.id, r.name FROM recipes r "
            "JOIN recipe_ingredients i ON i.recipe_id = r.id "
            "WHERE i.normalized_name LIKE ? LIMIT ?",
            (f"%{norm}%", limit),
        ).fetchall()
    return [{"recipe_id": r["id"], "name": r["name"]} for r in rows]


# ---------- reading recipes ----------

def _ingredients_of(recipe_id: int) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT ingredient_name, normalized_name, measure FROM recipe_ingredients "
            "WHERE recipe_id = ?", (recipe_id,)).fetchall()
    return [dict(r) for r in rows]


def get_recipe_details(recipe_id: int) -> dict:
    with get_connection() as conn:
        recipe = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
    if recipe is None:
        raise NotFoundError(f"No recipe with id {recipe_id}")
    result = dict(recipe)
    result["ingredients"] = _ingredients_of(recipe_id)
    return result


# ---------- the matching engine ----------

def _usable_inventory(today: date, soon_days: int) -> tuple[set[str], set[str]]:
    """(names we can cook with, names among them that are close to expiring).
    Expired products and products with quantity 0 are not usable."""
    limit = today + timedelta(days=soon_days)
    usable, expiring = set(), set()
    for p in inventory_service.get_inventory():
        if p["quantity"] <= 0:
            continue
        exp = p["expiration_date"]
        if exp and date.fromisoformat(exp) < today:
            continue
        name = normalize_ingredient(p["name"])
        usable.add(name)
        if exp and date.fromisoformat(exp) <= limit:
            expiring.add(name)
    return usable, expiring


def _evaluate(recipe_id: int, usable: set[str], expiring: set[str]) -> dict:
    ingredients = [i for i in _ingredients_of(recipe_id) if i["normalized_name"] not in STAPLES]
    available = [i["ingredient_name"] for i in ingredients if i["normalized_name"] in usable]
    missing = [i["ingredient_name"] for i in ingredients if i["normalized_name"] not in usable]
    expiring_used = [i["ingredient_name"] for i in ingredients if i["normalized_name"] in expiring]
    total = len(ingredients)
    match = round(len(available) / total * 100, 1) if total else 0.0
    return {
        "match_percent": match,
        "available": available,
        "missing": missing,
        "expiring_used": expiring_used,
        "score": match + EXPIRING_BONUS * len(expiring_used),
    }


def suggest_recipes(limit: int = 5, today: date | None = None,
                    soon_days: int = EXPIRING_SOON_DAYS) -> list[dict]:
    """Rank recipes by how well they fit the inventory, boosting those that use
    products which are about to expire. Recipes sharing no ingredient with the inventory are skipped."""
    today = today or date.today()
    usable, expiring = _usable_inventory(today, soon_days)
    with get_connection() as conn:
        recipes = conn.execute("SELECT id, name FROM recipes").fetchall()
    results = []
    for r in recipes:
        ev = _evaluate(r["id"], usable, expiring)
        if ev["available"]:
            results.append({"recipe_id": r["id"], "name": r["name"], **ev})
    results.sort(key=lambda x: (-x["score"], -x["match_percent"], x["name"]))
    return results[:limit]


def find_missing_ingredients(recipe_id: int, today: date | None = None,
                             soon_days: int = EXPIRING_SOON_DAYS) -> dict:
    today = today or date.today()
    recipe = get_recipe_details(recipe_id)
    usable, expiring = _usable_inventory(today, soon_days)
    ev = _evaluate(recipe_id, usable, expiring)
    measures = {i["ingredient_name"]: i["measure"] for i in recipe["ingredients"]}
    return {
        "recipe_id": recipe_id,
        "name": recipe["name"],
        "match_percent": ev["match_percent"],
        "missing": [{"name": n, "measure": measures.get(n, "")} for n in ev["missing"]],
        "available": ev["available"],
    }


def usable_ingredient_names(today: date | None = None) -> set[str]:
    """Normalized names of inventory products we can cook with (not expired, quantity > 0)."""
    return _usable_inventory(today or date.today(), EXPIRING_SOON_DAYS)[0]
