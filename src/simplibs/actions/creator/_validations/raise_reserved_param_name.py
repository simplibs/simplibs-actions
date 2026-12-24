from typing import Any, NoReturn
from simplibs.exception import ParamError
# Outers
from ...exceptions import SimplibsActionsError


def raise_reserved_param_name(name: str, func: Any) -> NoReturn:
    """Raise the ACTIONS_CREATOR_RESERVED_PARAM_NAME_ERROR card."""

    raise ParamError(
        error_name="ACTIONS_CREATOR_RESERVED_PARAM_NAME_ERROR",
        label=f"parameter '{name}'",
        value=name,
        problem=f"Parameter '{name}' of '{func.__qualname__}()' collides with a name the generated class needs.",
        expected="A name that is not reserved.",
        how_to_fix=f"Rename the parameter '{name}'.",
        exception=(SimplibsActionsError, ValueError),
    )


_DESIGN_NOTES = """
# raise_reserved_param_name

## Purpose
Single place of the ACTIONS_CREATOR_RESERVED_PARAM_NAME_ERROR card.
"""
