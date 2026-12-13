"""Pydantic input validation (the business-validation layer in front of the services)."""
import pytest
from pydantic import ValidationError

from models.product import AddProductIn, DaysLimitIn, LimitIn, SearchProductIn, UpdateProductIn
from models.recipe import RecipeDetailsIn, SuggestIn
from models.shopping_item import AddShoppingItemIn, CreateListIn


def test_add_product_normalizes_input():
    p = AddProductIn(name="  Eggs ", quantity=10, location="Fridge", category="  ", expiration_date="2026-12-20")
    assert p.name == "Eggs" and p.location == "fridge" and p.category is None


@pytest.mark.parametrize("bad", [
    {"name": "   "},                                   # blank name
    {"name": "x", "quantity": 0},                      # quantity must be positive
    {"name": "x", "quantity": -3},
    {"name": "x", "location": "garage"},               # unknown location
    {"name": "x", "expiration_date": "banana"},        # not a date
    {"name": "x", "expiration_date": "09/12/2026"},    # wrong format
    {"name": "x", "expiration_date": "2026-13-45"},    # impossible date
    {"name": "x" * 101},                               # too long
    {"name": "x", "unexpected": 1},                    # unknown parameter
])
def test_add_product_rejects_bad_input(bad):
    with pytest.raises(ValidationError):
        AddProductIn(**bad)


def test_update_needs_at_least_one_field():
    with pytest.raises(ValidationError):
        UpdateProductIn(product_id=1)
    assert UpdateProductIn(product_id=1, quantity=0).quantity == 0     # 0 is allowed when updating


def test_update_rejects_bad_values():
    with pytest.raises(ValidationError):
        UpdateProductIn(product_id=0, quantity=1)
    with pytest.raises(ValidationError):
        UpdateProductIn(product_id=1, quantity=-1)
    with pytest.raises(ValidationError):
        UpdateProductIn(product_id=1, expiration_date="soon")


def test_limits_are_bounded():
    for bad in (0, 201):
        with pytest.raises(ValidationError):
            LimitIn(limit=bad)
    with pytest.raises(ValidationError):
        DaysLimitIn(days=0)
    with pytest.raises(ValidationError):
        SuggestIn(limit=21)
    with pytest.raises(ValidationError):
        RecipeDetailsIn(recipe_id=1, max_chars=50)
    with pytest.raises(ValidationError):
        SearchProductIn(query="   ")


def test_shopping_models():
    assert CreateListIn(items=["  bread ", "milk"]).items == ["bread", "milk"]
    for bad in ([], ["bread", "  "], ["x"] * 51):
        with pytest.raises(ValidationError):
            CreateListIn(items=bad)
    with pytest.raises(ValidationError):
        AddShoppingItemIn(product_name="bread", quantity=0)
