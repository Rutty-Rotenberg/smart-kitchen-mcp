"""Fill the inventory with demo data. Run:  python seed_demo.py
Products that already exist (by name) are skipped. Dates are relative to today."""
from datetime import date, timedelta
import sys

from database.db import get_connection, init_db
from services import inventory_service as inv

DEMO = [  # name, quantity, unit, category, days until expiration (None = no date), location
    ("eggs", 10, "unit", "dairy", 14, "fridge"),
    ("tomato", 5, "unit", "vegetable", 6, "fridge"),
    ("cottage cheese", 1, "tub", "dairy", 2, "fridge"),
    ("milk", 1, "liter", "dairy", 3, "fridge"),
    ("butter", 1, "pack", "dairy", 30, "fridge"),
    ("chicken breast", 2, "unit", "meat", 2, "fridge"),
    ("onion", 4, "unit", "vegetable", 20, "pantry"),
    ("potato", 6, "unit", "vegetable", 25, "pantry"),
    ("flour", 1, "kg", "baking", 120, "pantry"),
    ("sugar", 1, "kg", "baking", None, "pantry"),
    ("rice", 1, "kg", "grain", None, "pantry"),
    ("garlic", 1, "unit", "vegetable", 15, "pantry"),
    ("old yogurt", 1, "unit", "dairy", -2, "fridge"),   # already expired, for the demo
]

def seed() -> list[str]:
    """Add the demo products that are not in the inventory yet. Returns the names added."""
    init_db()
    existing = {p["name"] for p in inv.get_inventory()}
    today = date.today()
    added = []
    for name, qty, unit, cat, days, loc in DEMO:
        if name in existing:
            continue
        exp = (today + timedelta(days=days)).isoformat() if days is not None else None
        inv.add_product(name, qty, unit, cat, exp, loc)
        added.append(name)
    return added


def reset() -> list[str]:
    """Delete ALL products and shopping items, then load fresh demo data with dates relative to today.
    Stored recipes are kept (so no internet is needed)."""
    init_db()
    with get_connection() as conn:
        conn.execute("DELETE FROM products")
        conn.execute("DELETE FROM shopping_items")
    return seed()


if __name__ == "__main__":
    if "--reset" in sys.argv:
        added = reset()
        print("reset done, added:", ", ".join(added))
    else:
        added = seed()
        print("added:", ", ".join(added) if added else "nothing (all demo products already exist)")
