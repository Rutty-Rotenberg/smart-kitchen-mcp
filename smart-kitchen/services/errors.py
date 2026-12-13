class NotFoundError(ValueError):
    """An id (product, recipe or shopping item) does not exist. It is a ValueError, so old code that catches ValueError still works."""
