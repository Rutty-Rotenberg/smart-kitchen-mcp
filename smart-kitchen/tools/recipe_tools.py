from models.recipe import (ImportRecipesIn, OnlineSearchIn, RecipeDetailsIn, RecipeIdIn, SuggestIn)
from services import recipe_service
from tools.common import run


def register(mcp):
    @mcp.tool()
    def import_recipes_from_api(max_recipes: int = 50) -> dict:
        """Download recipes from TheMealDB and store them locally; recipes already stored are skipped.

        Use when: there are no stored recipes yet, the user asks to import or add more recipes, or
        suggest_recipes returned nothing because the recipe table is empty.
        Parameters: max_recipes = number of NEW recipes to add, 1-200 (default 50).
        Returns: {"ok": true, "data": {"added", "already_stored", "total_recipes"}}.
        Errors: API_UNAVAILABLE if TheMealDB cannot be reached (stored recipes keep working); INVALID_INPUT
        for max_recipes out of range."""
        def action():
            return recipe_service.import_recipes(ImportRecipesIn(max_recipes=max_recipes).max_recipes)
        return run(action)

    @mcp.tool()
    def search_recipes_online(ingredient: str, limit: int = 5) -> dict:
        """Search TheMealDB for recipes that contain an ingredient, and save them locally.

        Use when: the user wants recipes with a specific ingredient that the stored recipes may not cover.
        For recipes that fit the current inventory use suggest_recipes.
        Parameters: ingredient in English, e.g. "chicken"; limit 1-10 (default 5).
        Returns: {"ok": true, "data": {"source": "online" or "local (API unavailable)", "recipes": [...]}};
        when the API is down it falls back to the stored recipes automatically (and adds "api_error").
        Errors: INVALID_INPUT for an empty ingredient or a limit out of range."""
        def action():
            m = OnlineSearchIn(ingredient=ingredient, limit=limit)
            return recipe_service.search_online(m.ingredient, m.limit)
        return run(action)

    @mcp.tool()
    def suggest_recipes(limit: int = 5) -> dict:
        """Rank stored recipes by how well they fit the current inventory.

        Use when: the user asks what they can cook. For a full "what should I use up / cook / buy" answer
        prefer analyze_kitchen.
        Parameters: limit 1-20 (default 5).
        Returns: {"ok": true, "data": [recipes]}; each has recipe_id, name, match_percent, available, missing,
        expiring_used, score. Salt, pepper and water are ignored; expired products do not count as available;
        recipes sharing no ingredient with the inventory are left out. An empty list can mean that no recipes
        are stored yet: use import_recipes_from_api.
        Errors: INVALID_INPUT for a limit out of range."""
        def action():
            return recipe_service.suggest_recipes(SuggestIn(limit=limit).limit)
        return run(action)

    @mcp.tool()
    def get_recipe_details(recipe_id: int, max_chars: int = 2000) -> dict:
        """Show one stored recipe: ingredients with measures, and the instructions.

        Use when: the user wants to cook a recipe or asks for its steps. Get recipe_id from suggest_recipes
        or analyze_kitchen.
        Parameters: recipe_id; max_chars = maximum length of the instructions text, 200-10000 (default 2000).
        Returns: {"ok": true, "data": {id, name, category, area, ingredients, instructions,
        instructions_truncated}}.
        Errors: NOT_FOUND (no recipe with this id; hint: use suggest_recipes); INVALID_INPUT."""
        def action():
            m = RecipeDetailsIn(recipe_id=recipe_id, max_chars=max_chars)
            details = recipe_service.get_recipe_details(m.recipe_id)
            text = details.get("instructions") or ""
            details["instructions_truncated"] = len(text) > m.max_chars
            if details["instructions_truncated"]:
                details["instructions"] = text[:m.max_chars] + "..."
            return details
        return run(action)

    @mcp.tool()
    def find_missing_ingredients(recipe_id: int) -> dict:
        """List which ingredients of a recipe are not available in the inventory.

        Use when: the user asks what they are missing for a specific recipe. To also put the missing items on
        the shopping list use add_missing_to_shopping_list.
        Parameters: recipe_id from suggest_recipes.
        Returns: {"ok": true, "data": {recipe_id, name, match_percent, missing: [{name, measure}], available}}.
        Errors: NOT_FOUND (no recipe with this id); INVALID_INPUT."""
        def action():
            return recipe_service.find_missing_ingredients(RecipeIdIn(recipe_id=recipe_id).recipe_id)
        return run(action)
