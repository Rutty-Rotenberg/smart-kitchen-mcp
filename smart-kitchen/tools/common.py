"""Shared plumbing for every tool: the standard response envelope and error handling.

Success:  {"ok": true,  "data": ...}           (lists also carry total / returned / truncated)
Failure:  {"ok": false, "error": {"code": ..., "message": ..., "hint": ...}}
A tool never raises: whatever happens, the model gets a structured answer it can act on."""
import logging
from dataclasses import dataclass
from typing import Any, Callable

from pydantic import ValidationError

from integrations.recipe_api import RecipeAPIError
from services.errors import NotFoundError

log = logging.getLogger("smart-kitchen")


@dataclass
class Page:
    """A list cut to `limit` rows, remembering how many existed."""
    items: list
    total: int
    limit: int


def page(items: list, limit: int) -> Page:
    return Page(items[:limit], len(items), limit)


def ok(data: Any, **extra) -> dict:
    return {"ok": True, "data": data, **extra}


def fail(code: str, message: str, hint: str) -> dict:
    return {"ok": False, "error": {"code": code, "message": message, "hint": hint}}


def run(action: Callable[[], Any]) -> dict:
    """Run a tool body (validation + service call) and wrap the outcome in the envelope."""
    try:
        result = action()
        if isinstance(result, Page):
            extra = {"total": result.total, "returned": len(result.items),
                     "truncated": result.total > len(result.items)}
            if extra["truncated"]:
                extra["hint"] = (f"Showing {len(result.items)} of {result.total}. "
                                 "Raise limit (max 200) or narrow the request.")
            return ok(result.items, **extra)
        return ok(result)
    except ValidationError as e:
        problems = "; ".join(
            f'{".".join(str(p) for p in err["loc"]) or "input"}: {err["msg"]}' for err in e.errors())
        return fail("INVALID_INPUT", problems,
                    "Fix the parameters listed above and call the tool again. If a value is unknown, ask the user.")
    except NotFoundError as e:
        return fail("NOT_FOUND", str(e),
                    "Look the id up first (search_product, get_inventory, get_shopping_list or suggest_recipes).")
    except ValueError as e:
        return fail("INVALID_INPUT", str(e), "Check the parameter values and try again.")
    except RecipeAPIError as e:
        return fail("API_UNAVAILABLE", str(e),
                    "TheMealDB is unreachable. Recipes already stored still work: use suggest_recipes.")
    except Exception:  # never leak internals to the model; the details go to the log (stderr)
        log.exception("Unexpected error inside a tool")
        return fail("INTERNAL_ERROR", "Unexpected error in the Smart Kitchen server.",
                    "Try again. If it keeps failing, check the server log.")
