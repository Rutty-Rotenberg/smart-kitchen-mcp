"""The 'smart assistant' module: one analysis tool, plus MCP Resources and Prompts."""
import json

from config import MAX_RESOURCE_ROWS
from models.recipe import AnalyzeIn
from services import analysis_service, inventory_service, shopping_service
from tools.common import run


def register(mcp):
    @mcp.tool()
    def analyze_kitchen(max_meals: int = 3) -> dict:
        """Analyze the whole kitchen in one call.

        Use when: the user asks what to cook, what to use up first, or for a general status of the kitchen.
        It replaces calling several tools one after another. Afterwards call add_missing_to_shopping_list if
        the user wants the missing items on the shopping list.
        Parameters: max_meals = number of meals to suggest, 1-10 (default 3).
        Returns: {"ok": true, "data": {date, use_first: [products ranked by urgency, with reasons],
        expired_check_or_discard, suggested_meals, to_buy_for_best_meal, note}}; with an empty inventory data
        holds a "message" instead. Expiration dates are for prioritizing only, not a food-safety guarantee.
        Errors: INVALID_INPUT for max_meals out of range."""
        def action():
            return analysis_service.analyze_kitchen(max_meals=AnalyzeIn(max_meals=max_meals).max_meals)
        return run(action)

    # ---- Resources: read-only data the user can attach to the conversation ----
    @mcp.resource("kitchen://inventory")
    def inventory_resource() -> str:
        """The current kitchen inventory (first 200 rows)."""
        return json.dumps(inventory_service.get_inventory()[:MAX_RESOURCE_ROWS], ensure_ascii=False, indent=2)

    @mcp.resource("kitchen://shopping-list")
    def shopping_list_resource() -> str:
        """The current shopping list, items not yet purchased (first 200 rows)."""
        return json.dumps(shopping_service.get_shopping_list()[:MAX_RESOURCE_ROWS], ensure_ascii=False, indent=2)

    # ---- Prompts: ready-made requests the user can pick from a menu ----
    @mcp.prompt()
    def analyze_my_kitchen() -> str:
        """Analyze my kitchen."""
        return ("נתח את מצב המטבח שלי: השתמש ב-analyze_kitchen, ספר לי מה כדאי לנצל קודם ולמה, "
                "אילו מוצרים כבר פג תוקפם, ומה כדאי להכין. אל תוסיף כלום לרשימת הקניות בלי לשאול אותי.")

    @mcp.prompt()
    def plan_dinner() -> str:
        """Plan dinner from what I have."""
        return ("אני רוצה לתכנן ארוחת ערב. בדוק מה יש במלאי ומה עומד לפוג, הצע את המתכון הכי מתאים, "
                "והוסף לרשימת הקניות רק את מה שחסר ואינו קיים במלאי.")
