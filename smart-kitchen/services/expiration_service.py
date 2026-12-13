from datetime import date, timedelta
from config import EXPIRING_SOON_DAYS
from database.db import get_connection


def _with_days_left(rows, today: date) -> list[dict]:
    result = []
    for r in rows:
        item = dict(r)
        item["days_left"] = (date.fromisoformat(item["expiration_date"]) - today).days
        result.append(item)
    return result


def get_expired_products(today: date | None = None) -> list[dict]:
    """Products whose expiration date is before today."""
    today = today or date.today()
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM products WHERE expiration_date IS NOT NULL AND expiration_date < ? "
            "ORDER BY expiration_date",
            (today.isoformat(),),
        ).fetchall()
    return _with_days_left(rows, today)


def get_expiring_products(days: int = EXPIRING_SOON_DAYS, today: date | None = None) -> list[dict]:
    """Products that expire from today up to `days` days ahead (not yet expired)."""
    today = today or date.today()
    limit = today + timedelta(days=days)
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM products WHERE expiration_date IS NOT NULL "
            "AND expiration_date >= ? AND expiration_date <= ? ORDER BY expiration_date",
            (today.isoformat(), limit.isoformat()),
        ).fetchall()
    return _with_days_left(rows, today)


def get_expiration_summary(days: int = EXPIRING_SOON_DAYS, today: date | None = None) -> dict:
    today = today or date.today()
    expired = get_expired_products(today)
    expiring = get_expiring_products(days, today)
    with get_connection() as conn:
        total = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        no_date = conn.execute(
            "SELECT COUNT(*) FROM products WHERE expiration_date IS NULL"
        ).fetchone()[0]
    return {
        "today": today.isoformat(),
        "total_products": total,
        "expired_count": len(expired),
        "expiring_soon_count": len(expiring),
        "no_expiration_date_count": no_date,
        "ok_count": total - len(expired) - len(expiring) - no_date,
        "expired": [{"name": p["name"], "days_ago": -p["days_left"]} for p in expired],
        "expiring_soon": [{"name": p["name"], "days_left": p["days_left"]} for p in expiring],
        "note": "Dates are for prioritizing only and do not guarantee food safety.",
    }


def product_status(expiration_date: str | None, today: date | None = None,
                   soon_days: int = EXPIRING_SOON_DAYS) -> tuple[int | None, str]:
    """(days_left, status) where status is expired / expiring / ok / no_date."""
    if not expiration_date:
        return None, "no_date"
    today = today or date.today()
    days = (date.fromisoformat(expiration_date) - today).days
    if days < 0:
        return days, "expired"
    return days, "expiring" if days <= soon_days else "ok"
