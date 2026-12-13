"""analyze_kitchen: the smart part. Combines inventory, expiration and recipes into one recommendation."""
import statistics
from datetime import date

from config import (BULK_BONUS, BULK_FACTOR, MAX_PRIORITY_ITEMS, URGENCY_WEIGHT,
                    URGENCY_WINDOW_DAYS)
from services import expiration_service, inventory_service, recipe_service
from services.recipe_service import normalize_ingredient


def rank_products_to_use(today: date) -> tuple[list[dict], list[dict]]:
    """Returns (products to use first, ranked by urgency; expired products).

    urgency = expiration pressure (0-100, higher the closer the date is)
            + BULK_BONUS if the quantity is at least BULK_FACTOR x the median of products with the same unit.
    """
    live, expired = [], []
    for p in inventory_service.get_inventory():
        if p["quantity"] <= 0:
            continue
        days, status = expiration_service.product_status(p["expiration_date"], today)
        item = {**p, "days_left": days}
        (expired if status == "expired" else live).append(item)

    quantities_by_unit: dict[str, list[float]] = {}
    for p in live:
        quantities_by_unit.setdefault(p["unit"], []).append(p["quantity"])
    # a median only means something with a few products of the same unit
    medians = {u: statistics.median(q) for u, q in quantities_by_unit.items() if len(q) >= 3}

    ranked = []
    for p in live:
        score, reasons = 0.0, []
        days = p["days_left"]
        if days is not None and days < URGENCY_WINDOW_DAYS:
            score += (URGENCY_WINDOW_DAYS - days) / URGENCY_WINDOW_DAYS * 100
            reasons.append("expires today" if days == 0
                           else f"expires in {days} day{'s' if days != 1 else ''}")
        median = medians.get(p["unit"])
        if median and p["quantity"] >= BULK_FACTOR * median:
            score += BULK_BONUS
            reasons.append(f"large quantity ({p['quantity']:g} {p['unit']})")
        if score > 0:
            ranked.append({"name": p["name"], "quantity": p["quantity"], "unit": p["unit"],
                           "expiration_date": p["expiration_date"], "days_left": days,
                           "urgency": round(score, 1), "reasons": reasons})
    ranked.sort(key=lambda x: (-x["urgency"], x["name"]))
    expired_out = [{"name": p["name"], "days_ago": -p["days_left"]} for p in expired]
    return ranked, expired_out


def analyze_kitchen(today: date | None = None, max_meals: int = 3) -> dict:
    today = today or date.today()
    if not inventory_service.get_inventory():
        return {"message": "The inventory is empty, so there is nothing to analyze yet."}

    ranked, expired = rank_products_to_use(today)
    use_first = ranked[:MAX_PRIORITY_ITEMS]
    # name -> urgency, for every product that has some urgency (not only the top few shown)
    urgency_of: dict[str, float] = {}
    for p in ranked:
        key = normalize_ingredient(p["name"])
        urgency_of[key] = max(urgency_of.get(key, 0), p["urgency"])

    meals = recipe_service.suggest_recipes(limit=500, today=today)
    for m in meals:
        m["uses_priority_items"] = [a for a in m["available"] if normalize_ingredient(a) in urgency_of]
        # score = how well the recipe fits + a reward proportional to how urgent the products it uses are
        m["score"] = round(m["match_percent"] + URGENCY_WEIGHT * sum(
            urgency_of[normalize_ingredient(a)] for a in m["uses_priority_items"]), 1)
    meals.sort(key=lambda m: (-m["score"], -m["match_percent"], m["name"]))
    meals = meals[:max_meals]

    return {
        "date": today.isoformat(),
        "use_first": use_first,
        "expired_check_or_discard": expired,
        "suggested_meals": meals,
        "to_buy_for_best_meal": meals[0]["missing"] if meals else [],
        "note": "Expiration dates are for prioritizing only and do not guarantee food safety.",
    }
