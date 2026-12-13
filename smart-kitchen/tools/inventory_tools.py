from typing import Optional

from config import MAX_RESULTS
from models.product import (AddProductIn, LimitIn, ProductIdIn, SearchProductIn, UpdateProductIn)
from services import inventory_service
from tools.common import page, run


def register(mcp):
    @mcp.tool()
    def add_product(name: str, quantity: float = 1, unit: str = "unit",
                    category: Optional[str] = None, expiration_date: Optional[str] = None,
                    location: str = "fridge") -> dict:
        """Add one product to the kitchen inventory.

        Use when: the user bought or found a product that should be tracked. To change a product that is
        already in stock use update_product instead.
        Parameters: name = product name in English, e.g. "eggs" (if unknown, ask the user); quantity > 0
        (default 1); unit e.g. "unit", "kg", "liter"; category optional, e.g. "dairy"; expiration_date optional,
        YYYY-MM-DD; location = fridge | freezer | pantry.
        Returns: {"ok": true, "data": the saved product, including its id}.
        Errors: {"ok": false, "error": {code, message, hint}}; INVALID_INPUT for a quantity <= 0, a malformed
        or impossible date, an empty name or an unknown location."""
        def action():
            p = AddProductIn(name=name, quantity=quantity, unit=unit, category=category,
                             expiration_date=expiration_date, location=location)
            return inventory_service.add_product(**p.model_dump())
        return run(action)

    @mcp.tool()
    def get_inventory(limit: int = MAX_RESULTS) -> dict:
        """List the products currently in the kitchen inventory, soonest expiration first.

        Use when: the user asks what is in the fridge/pantry, or you need product ids. To look for one specific
        product use search_product.
        Parameters: limit = maximum rows to return, 1-200 (default 50).
        Returns: {"ok": true, "data": [products], "total", "returned", "truncated"}; each product has id, name,
        quantity, unit, category, expiration_date, location. The same product can appear several times
        (batches with different expiration dates).
        Errors: INVALID_INPUT for a limit outside 1-200."""
        def action():
            m = LimitIn(limit=limit)
            return page(inventory_service.get_inventory(), m.limit)
        return run(action)

    @mcp.tool()
    def update_product(product_id: int, name: Optional[str] = None, quantity: Optional[float] = None,
                       unit: Optional[str] = None, category: Optional[str] = None,
                       expiration_date: Optional[str] = None, location: Optional[str] = None) -> dict:
        """Change fields of an existing product, identified by id. Only the fields you pass are changed.

        Use when: the user changes a quantity, date, location or name of a product already in stock (for
        example "I used 4 eggs"). For a new purchase use add_product.
        Parameters: product_id from get_inventory or search_product (if several rows match the user's words,
        ask which one); name, quantity >= 0, unit, category, expiration_date (YYYY-MM-DD), location
        (fridge | freezer | pantry) are optional, but at least one is required.
        Returns: {"ok": true, "data": the updated product}.
        Errors: INVALID_INPUT (nothing to update, or a bad value); NOT_FOUND (no product with this id)."""
        def action():
            p = UpdateProductIn(product_id=product_id, name=name, quantity=quantity, unit=unit,
                                category=category, expiration_date=expiration_date, location=location)
            fields = p.model_dump(exclude_none=True)
            pid = fields.pop("product_id")
            return inventory_service.update_product(pid, **fields)
        return run(action)

    @mcp.tool()
    def remove_product(product_id: int) -> dict:
        """Permanently delete one product from the inventory, by id.

        Use when: the user asks to remove or throw away a product. DESTRUCTIVE: if the request is ambiguous
        (several matching rows), confirm with the user first, and never remove several batches unless asked.
        Parameters: product_id from get_inventory or search_product.
        Returns: {"ok": true, "data": {"removed": the deleted product}}.
        Errors: NOT_FOUND (no product with this id; hint: use search_product); INVALID_INPUT."""
        def action():
            return inventory_service.remove_product(ProductIdIn(product_id=product_id).product_id)
        return run(action)

    @mcp.tool()
    def search_product(query: str, limit: int = MAX_RESULTS) -> dict:
        """Find products by name or category (case-insensitive, partial match).

        Use when: the user asks whether they have something, or you need the id of a product before
        update_product or remove_product.
        Parameters: query = text to look for, in English, e.g. "cheese" or "dairy"; limit 1-200 (default 50).
        Returns: {"ok": true, "data": [matching products], "total", "returned", "truncated"}; an empty list
        means there is no such product.
        Errors: INVALID_INPUT for an empty query or a limit outside 1-200."""
        def action():
            m = SearchProductIn(query=query, limit=limit)
            return page(inventory_service.search_product(m.query), m.limit)
        return run(action)
