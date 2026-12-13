"""The MCP tool layer: response envelope, structured errors, result limits and the course requirements."""
import ast
import re
from pathlib import Path

import pytest

from integrations import recipe_api
from services import inventory_service as inv, recipe_service as rs
from tools import assistant_tools, expiration_tools, inventory_tools, recipe_tools, shopping_tools

ROOT = Path(__file__).resolve().parent.parent


class FakeMCP:
    """Records what register() wires up, so tools can be called like plain functions."""
    def __init__(self):
        self.tools, self.resources, self.prompts = {}, {}, {}

    def tool(self):
        return lambda f: self.tools.setdefault(f.__name__, f)

    def resource(self, uri):
        return lambda f: self.resources.setdefault(uri, f)

    def prompt(self):
        return lambda f: self.prompts.setdefault(f.__name__, f)


@pytest.fixture
def tools():
    mcp = FakeMCP()
    for module in (inventory_tools, expiration_tools, recipe_tools, shopping_tools, assistant_tools):
        module.register(mcp)
    return mcp


def error_of(result):
    assert result["ok"] is False
    err = result["error"]
    assert set(err) == {"code", "message", "hint"} and err["message"] and err["hint"]
    return err


def test_success_envelope(tools):
    r = tools.tools["add_product"](name="eggs", quantity=10, expiration_date="2026-12-20")
    assert r["ok"] is True and r["data"]["id"] == 1 and r["data"]["name"] == "eggs"


def test_invalid_input_is_a_structured_error(tools):
    assert error_of(tools.tools["add_product"](name="milk", quantity=-1))["code"] == "INVALID_INPUT"
    assert error_of(tools.tools["add_product"](name="milk", expiration_date="banana"))["code"] == "INVALID_INPUT"
    assert error_of(tools.tools["update_product"](product_id=1))["code"] == "INVALID_INPUT"
    assert error_of(tools.tools["get_inventory"](limit=0))["code"] == "INVALID_INPUT"


def test_not_found_has_a_hint(tools):
    err = error_of(tools.tools["remove_product"](product_id=999))
    assert err["code"] == "NOT_FOUND" and "search_product" in err["hint"]
    assert error_of(tools.tools["get_recipe_details"](recipe_id=999))["code"] == "NOT_FOUND"
    assert error_of(tools.tools["mark_as_purchased"](item_id=999))["code"] == "NOT_FOUND"


def test_list_results_are_limited(tools):
    for i in range(5):
        inv.add_product(f"item {i}", 1)
    r = tools.tools["get_inventory"](limit=2)
    assert r["ok"] and len(r["data"]) == 2
    assert (r["total"], r["returned"], r["truncated"]) == (5, 2, True) and "hint" in r
    full = tools.tools["get_inventory"]()
    assert full["truncated"] is False and len(full["data"]) == 5


def test_recipe_instructions_are_cut(tools):
    rs.save_recipe({"external_id": "1", "name": "Long", "category": "x", "area": "x",
                    "instructions": "step " * 1000, "ingredients": [{"name": "Egg", "measure": "1"}]})
    r = tools.tools["get_recipe_details"](recipe_id=1, max_chars=300)
    assert r["ok"] and r["data"]["instructions_truncated"] is True
    assert len(r["data"]["instructions"]) <= 303
    short = tools.tools["get_recipe_details"](recipe_id=1, max_chars=10000)
    assert short["data"]["instructions_truncated"] is False


def test_api_down_is_a_structured_error(tools, monkeypatch):
    def boom(letter):
        raise recipe_api.RecipeAPIError("no internet")
    monkeypatch.setattr(recipe_api, "search_meals_by_letter", boom)
    assert error_of(tools.tools["import_recipes_from_api"]())["code"] == "API_UNAVAILABLE"


def test_unexpected_error_does_not_leak_internals(tools, monkeypatch):
    def boom():
        raise RuntimeError("secret internal detail")
    monkeypatch.setattr(inv, "get_inventory", boom)
    err = error_of(tools.tools["get_inventory"]())
    assert err["code"] == "INTERNAL_ERROR" and "secret" not in err["message"]


def test_skipped_shopping_item_is_not_an_error(tools):
    inv.add_product("eggs", 10)
    r = tools.tools["add_to_shopping_list"](product_name="eggs")
    assert r["ok"] is True and r["data"]["added"] is False


# ---- course requirements, checked automatically ----

def test_every_tool_has_a_full_description(tools):
    assert len(tools.tools) >= 3
    for name, fn in tools.tools.items():
        doc = fn.__doc__ or ""
        for part in ("Use when", "Parameters", "Returns", "Errors"):
            assert part in doc, f"{name}: description is missing '{part}'"


def test_every_tool_has_type_hints_and_a_clear_name(tools):
    import inspect
    for name, fn in tools.tools.items():
        assert re.fullmatch(r"[a-z]+(_[a-z]+)+", name), f"{name} is not verb_noun"
        sig = inspect.signature(fn)
        assert sig.return_annotation is dict
        for p in sig.parameters.values():
            assert p.annotation is not inspect.Parameter.empty, f"{name}.{p.name} has no type hint"


def test_no_print_in_server_code():
    """stdout is the protocol channel: print() would break the connection."""
    files = [ROOT / "server.py", ROOT / "config.py"]
    for folder in ("tools", "services", "models", "integrations", "database"):
        files += list((ROOT / folder).glob("*.py"))
    for f in files:
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "print":
                pytest.fail(f"print() found in {f.name}, line {node.lineno}")
