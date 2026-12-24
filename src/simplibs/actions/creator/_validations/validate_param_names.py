import inspect
from typing import Any, Callable
# Inners
from .raise_reserved_param_name import raise_reserved_param_name


# Names the generated class uses for its own members
_RESERVED = frozenset({"self", "act", "acall", "is_async", "resolve_action", "then"})


def validate_param_names(
    main_param: inspect.Parameter,
    other_params: list[inspect.Parameter],
    func: Callable[..., Any],
) -> None:
    """Reject parameter names that would break the generated class."""

    # 1. The main parameter is never stored, so only the generated signatures matter
    if main_param.name in ("self", "_validate_call") or main_param.name.startswith("__"):
        raise_reserved_param_name(main_param.name, func)

    # 2. Every other parameter becomes an instance attribute
    for param in other_params:
        if param.name in _RESERVED or param.name.startswith("_"):
            raise_reserved_param_name(param.name, func)


_DESIGN_NOTES = """
# validate_param_names

## Purpose
A collision must fail when the class is built, with the name of the parameter.
"""
