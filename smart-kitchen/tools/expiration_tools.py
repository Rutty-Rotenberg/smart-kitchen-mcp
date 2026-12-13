from config import EXPIRING_SOON_DAYS, MAX_RESULTS, MAX_SUMMARY_ITEMS
from models.product import DaysLimitIn, LimitIn
from services import expiration_service
from tools.common import page, run


def register(mcp):
    @mcp.tool()
    def get_expiring_products(days: int = EXPIRING_SOON_DAYS, limit: int = MAX_RESULTS) -> dict:
        """List products that will expire from today up to N days ahead (not yet expired).

        Use when: the user asks what is about to expire or what to use soon. For products already past their
        date use get_expired_products; for a general overview use get_expiration_summary.
        Parameters: days = how many days ahead to look, 1-365 (default 3); limit 1-200 (default 50).
        Returns: {"ok": true, "data": [products with days_left], "total", "returned", "truncated"}, soonest first.
        Errors: INVALID_INPUT for days or limit out of range."""
        def action():
            m = DaysLimitIn(days=days, limit=limit)
            return page(expiration_service.get_expiring_products(m.days), m.limit)
        return run(action)

    @mcp.tool()
    def get_expired_products(limit: int = MAX_RESULTS) -> dict:
        """List products whose expiration date has already passed.

        Use when: the user asks what has expired or should be thrown away or checked. Products that are only
        close to their date are returned by get_expiring_products.
        Parameters: limit 1-200 (default 50).
        Returns: {"ok": true, "data": [products with days_left, a negative number], "total", "returned",
        "truncated"}. Dates are for prioritizing only, not a food-safety guarantee.
        Errors: INVALID_INPUT for a limit out of range."""
        def action():
            m = LimitIn(limit=limit)
            return page(expiration_service.get_expired_products(), m.limit)
        return run(action)

    @mcp.tool()
    def get_expiration_summary(days: int = EXPIRING_SOON_DAYS) -> dict:
        """Summarize the expiration state of the whole inventory: counts plus names.

        Use when: the user wants a quick overview of what is fine, expiring or expired.
        Parameters: days = window for "expiring soon", 1-365 (default 3).
        Returns: {"ok": true, "data": {today, total_products, expired_count, expiring_soon_count, ok_count,
        no_expiration_date_count, expired: [...], expiring_soon: [...], note}}. The two name lists are cut to
        20 entries (lists_truncated tells you); the counts are always complete.
        Errors: INVALID_INPUT for days out of range."""
        def action():
            m = DaysLimitIn(days=days)
            s = expiration_service.get_expiration_summary(m.days)
            s["lists_truncated"] = (len(s["expired"]) > MAX_SUMMARY_ITEMS
                                    or len(s["expiring_soon"]) > MAX_SUMMARY_ITEMS)
            s["expired"] = s["expired"][:MAX_SUMMARY_ITEMS]
            s["expiring_soon"] = s["expiring_soon"][:MAX_SUMMARY_ITEMS]
            return s
        return run(action)
