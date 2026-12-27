def merge_exceptions(
    first: type[Exception] | tuple[type[Exception], ...] | None,
    second: type[Exception] | tuple[type[Exception], ...] | None,
) -> type[Exception] | tuple[type[Exception], ...] | None:
    """Join two `exception=` values.

    Args:
        first: A marker class, a tuple of them, or None.
        second: A marker class, a tuple of them, or None.

    Returns:
        None, one class, or a tuple without repeats.
    """

    classes: list[type[Exception]] = []
    for value in (first, second):
        if value is not None:
            classes.extend(value if isinstance(value, tuple) else (value,))

    unique = tuple(dict.fromkeys(classes))
    if not unique:
        return None
    return unique[0] if len(unique) == 1 else unique


_DESIGN_NOTES = """
# merge_exceptions

## Purpose
A marker given on `@validate_call` and one given to `create_action` both apply.
"""
