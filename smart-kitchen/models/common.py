import re
from datetime import date

_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def blank_to_none(value):
    """Strip text; an empty string becomes None (a model may send "" for 'no value')."""
    if isinstance(value, str):
        value = value.strip()
        return value or None
    return value


def check_iso_date(value):
    """Accept None or a real calendar date written as YYYY-MM-DD."""
    if value is None:
        return value
    if not _ISO_DATE.match(value):
        raise ValueError("expiration_date must be written as YYYY-MM-DD, e.g. 2026-12-31")
    try:
        date.fromisoformat(value)
    except ValueError:
        raise ValueError("expiration_date is not a real calendar date") from None
    return value
