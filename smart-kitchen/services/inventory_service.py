from datetime import date
from database.db import get_connection
from services.errors import NotFoundError


def normalize_name(name: str) -> str:
    return " ".join(name.strip().lower().split())


def add_product(name, quantity=1, unit="unit", category=None,
                expiration_date=None, location="fridge") -> dict:
    name = normalize_name(name)
    if not name:
        raise ValueError("Product name cannot be empty")
    if quantity <= 0:
        raise ValueError("Quantity must be positive")
    if expiration_date:
        date.fromisoformat(expiration_date)  # raises ValueError if invalid
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO products (name, category, quantity, unit, expiration_date, location) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (name, category, quantity, unit, expiration_date, location),
        )
        row = conn.execute("SELECT * FROM products WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)


def get_inventory() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM products ORDER BY expiration_date IS NULL, expiration_date, name"
        ).fetchall()
    return [dict(r) for r in rows]


UPDATABLE_FIELDS = {"name", "category", "quantity", "unit", "expiration_date", "location"}


def update_product(product_id: int, **fields) -> dict:
    """Update only the fields that were provided (values that are None are ignored)."""
    updates = {k: v for k, v in fields.items() if v is not None}
    unknown = set(updates) - UPDATABLE_FIELDS
    if unknown:
        raise ValueError(f"Unknown fields: {', '.join(sorted(unknown))}")
    if not updates:
        raise ValueError("Nothing to update")
    if "name" in updates:
        updates["name"] = normalize_name(updates["name"])
        if not updates["name"]:
            raise ValueError("Product name cannot be empty")
    if "quantity" in updates and updates["quantity"] < 0:
        raise ValueError("Quantity cannot be negative")
    if "expiration_date" in updates:
        date.fromisoformat(updates["expiration_date"])
    set_clause = ", ".join(f"{col} = ?" for col in updates)
    with get_connection() as conn:
        cur = conn.execute(
            f"UPDATE products SET {set_clause} WHERE id = ?",
            (*updates.values(), product_id),
        )
        if cur.rowcount == 0:
            raise NotFoundError(f"No product with id {product_id}")
        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    return dict(row)


def remove_product(product_id: int) -> dict:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        if row is None:
            raise NotFoundError(f"No product with id {product_id}")
        conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    return {"removed": dict(row)}


def search_product(query: str) -> list[dict]:
    """Search by name or category (case-insensitive, partial match)."""
    q = f"%{normalize_name(query)}%"
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM products WHERE lower(name) LIKE ? OR lower(IFNULL(category, '')) LIKE ? "
            "ORDER BY expiration_date IS NULL, expiration_date, name",
            (q, q),
        ).fetchall()
    return [dict(r) for r in rows]
