from typing import Optional

from config import MAX_RESULTS
from models.recipe import RecipeIdIn
from models.shopping_item import AddShoppingItemIn, CreateListIn, ItemIdIn, ShoppingListIn
from services import shopping_service
from tools.common import page, run


def register(mcp):
    @mcp.tool()
    def create_shopping_list(items: list[str]) -> dict:
        """Add several items to the shopping list at once.

        Use when: the user dictates a list of things to buy. For a single item use add_to_shopping_list.
        Parameters: items = a list of 1-50 product names in English.
        Returns: {"ok": true, "data": {"added": [names], "skipped": [{name, reason}]}}; items already in the
        inventory or already on the list are skipped, with the reason (a skip is not an error).
        Errors: INVALID_INPUT for an empty list or an empty name."""
        def action():
            return shopping_service.create_shopping_list(CreateListIn(items=items).items)
        return run(action)

    @mcp.tool()
    def add_to_shopping_list(product_name: str, quantity: float = 1, unit: str = "unit",
                             note: Optional[str] = None) -> dict:
        """Add one item to the shopping list, unless it is already in stock or already on the list.

        Use when: the user wants to buy one specific product. To add everything a recipe lacks use
        add_missing_to_shopping_list.
        Parameters: product_name in English; quantity > 0 (default 1); unit (default "unit"); note optional,
        e.g. "2 tbsp".
        Returns: {"ok": true, "data": {"added": true, "id", "name"}}, or {"added": false, "name", "reason"}
        when it was skipped (a skip is not an error).
        Errors: INVALID_INPUT for an empty name or a quantity <= 0."""
        def action():
            m = AddShoppingItemIn(product_name=product_name, quantity=quantity, unit=unit, note=note)
            return shopping_service.add_to_shopping_list(m.product_name, m.quantity, m.unit, m.note)
        return run(action)

    @mcp.tool()
    def add_missing_to_shopping_list(recipe_id: int) -> dict:
        """Add every ingredient of a recipe that is missing from the inventory to the shopping list.

        Use when: the user decided to cook a recipe and wants to buy what they lack. Products already in
        stock are never added.
        Parameters: recipe_id from suggest_recipes or analyze_kitchen.
        Returns: {"ok": true, "data": {"recipe", "added": [names], "skipped": [{name, reason}]}}.
        Errors: NOT_FOUND (no recipe with this id); INVALID_INPUT."""
        def action():
            return shopping_service.add_missing_from_recipe(RecipeIdIn(recipe_id=recipe_id).recipe_id)
        return run(action)

    @mcp.tool()
    def get_shopping_list(include_purchased: bool = False, limit: int = MAX_RESULTS) -> dict:
        """Show the shopping list.

        Use when: the user asks what to buy, or you need item ids for mark_as_purchased.
        Parameters: include_purchased (default false); limit 1-200 (default 50).
        Returns: {"ok": true, "data": [items: id, product_name, quantity, unit, note, is_purchased], "total",
        "returned", "truncated"}.
        Errors: INVALID_INPUT for a limit out of range."""
        def action():
            m = ShoppingListIn(include_purchased=include_purchased, limit=limit)
            return page(shopping_service.get_shopping_list(m.include_purchased), m.limit)
        return run(action)

    @mcp.tool()
    def mark_as_purchased(item_id: int) -> dict:
        """Mark a shopping list item as bought. It leaves the default list but stays in the history.

        Use when: the user says they bought something. This does not add it to the inventory: use add_product
        for that.
        Parameters: item_id from get_shopping_list.
        Returns: {"ok": true, "data": {id, product_name, is_purchased}}.
        Errors: NOT_FOUND (no item with this id; hint: use get_shopping_list); INVALID_INPUT."""
        def action():
            return shopping_service.mark_as_purchased(ItemIdIn(item_id=item_id).item_id)
        return run(action)
