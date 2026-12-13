from datetime import date
from database.db import get_connection
from services import recipe_service
from services.recipe_service import normalize_ingredient
from services.errors import NotFoundError


def _open_item_names() -> set[str]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT normalized_name FROM shopping_items WHERE is_purchased = 0").fetchall()
    return {r["normalized_name"] for r in rows}


def add_to_shopping_list(product_name: str, quantity: float = 1, unit: str = "unit",
                         note: str | None = None, source_recipe_id: int | None = None,
                         today: date | None = None) -> dict:
    """Add one item unless it is already in stock or already waiting on the list."""
    name = " ".join(product_name.strip().split())
    if not name:
        raise ValueError("Product name cannot be empty")
    if quantity <= 0:
        raise ValueError("Quantity must be positive")
    norm = normalize_ingredient(name)
    if norm in recipe_service.usable_ingredient_names(today):
        return {"added": False, "name": name, "reason": "already in inventory"}
    if norm in _open_item_names():
        return {"added": False, "name": name, "reason": "already on the shopping list"}
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO shopping_items (product_name, normalized_name, quantity, unit, note, source_recipe_id) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (name, norm, quantity, unit, note, source_recipe_id))
    return {"added": True, "id": cur.lastrowid, "name": name}


def create_shopping_list(items: list[str], today: date | None = None) -> dict:
    """Add several items at once; reports which were added and which were skipped and why."""
    added, skipped = [], []
    for name in items:
        try:
            r = add_to_shopping_list(name, today=today)
        except ValueError as e:
            r = {"added": False, "name": name, "reason": str(e)}
        (added if r["added"] else skipped).append(r)
    return {"added": [r["name"] for r in added],
            "skipped": [{"name": r["name"], "reason": r["reason"]} for r in skipped]}


def add_missing_from_recipe(recipe_id: int, today: date | None = None) -> dict:
    """Add every ingredient of the recipe that is not in stock (the chained demo scenario)."""
    info = recipe_service.find_missing_ingredients(recipe_id, today=today)
    added, skipped = [], []
    for m in info["missing"]:
        r = add_to_shopping_list(m["name"], note=m["measure"] or None,
                                 source_recipe_id=recipe_id, today=today)
        (added if r["added"] else skipped).append(r)
    return {"recipe": info["name"],
            "added": [r["name"] for r in added],
            "skipped": [{"name": r["name"], "reason": r["reason"]} for r in skipped]}


def get_shopping_list(include_purchased: bool = False) -> list[dict]:
    query = "SELECT id, product_name, quantity, unit, note, is_purchased FROM shopping_items"
    if not include_purchased:
        query += " WHERE is_purchased = 0"
    with get_connection() as conn:
        rows = conn.execute(query + " ORDER BY id").fetchall()
    return [dict(r) for r in rows]


def mark_as_purchased(item_id: int) -> dict:
    with get_connection() as conn:
        cur = conn.execute("UPDATE shopping_items SET is_purchased = 1 WHERE id = ?", (item_id,))
        if cur.rowcount == 0:
            raise NotFoundError(f"No shopping item with id {item_id}")
        row = conn.execute("SELECT id, product_name, is_purchased FROM shopping_items WHERE id = ?",
                           (item_id,)).fetchone()
    return dict(row)
