"""Thin client for TheMealDB. Only talks to the network; no business logic here."""
import json
import urllib.error
import urllib.parse
import urllib.request

from config import RECIPE_API_BASE, RECIPE_API_TIMEOUT


class RecipeAPIError(Exception):
    """Raised when the recipe API is unreachable or returns something unusable."""


def _get(path: str, params: dict) -> dict:
    url = f"{RECIPE_API_BASE}/{path}?{urllib.parse.urlencode(params)}"
    try:
        with urllib.request.urlopen(url, timeout=RECIPE_API_TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as e:
        raise RecipeAPIError(f"Recipe API request failed: {e}") from e


def parse_meal(raw: dict) -> dict:
    """Turn TheMealDB's strIngredient1..20 / strMeasure1..20 into a clean structure."""
    ingredients = []
    for i in range(1, 21):
        name = (raw.get(f"strIngredient{i}") or "").strip()
        if name:
            ingredients.append({"name": name, "measure": (raw.get(f"strMeasure{i}") or "").strip()})
    return {
        "external_id": raw["idMeal"],
        "name": raw["strMeal"],
        "category": raw.get("strCategory"),
        "area": raw.get("strArea"),
        "instructions": raw.get("strInstructions"),
        "ingredients": ingredients,
    }


def search_meals_by_letter(letter: str) -> list[dict]:
    data = _get("search.php", {"f": letter})
    return [parse_meal(m) for m in (data.get("meals") or [])]


def filter_by_ingredient(ingredient: str) -> list[dict]:
    """Returns only ids and names; use lookup_meal for the full recipe."""
    data = _get("filter.php", {"i": ingredient.strip().replace(" ", "_")})
    return [{"external_id": m["idMeal"], "name": m["strMeal"]} for m in (data.get("meals") or [])]


def lookup_meal(external_id: str) -> dict | None:
    data = _get("lookup.php", {"i": external_id})
    meals = data.get("meals") or []
    return parse_meal(meals[0]) if meals else None
