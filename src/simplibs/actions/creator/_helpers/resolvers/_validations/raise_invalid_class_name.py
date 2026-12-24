from typing import Any, NoReturn
from simplibs.exception import ParamError
# Outers
from .....exceptions import SimplibsActionsError


def raise_invalid_class_name(name: Any) -> NoReturn:
    """Raise the ACTIONS_CREATOR_INVALID_CLASS_NAME_ERROR card."""

    raise ParamError(
        error_name="ACTIONS_CREATOR_INVALID_CLASS_NAME_ERROR",
        label="class_name",
        value=name,
        problem=f"{name!r} is not a usable class name (a lambda or partial has none of its own).",
        expected="A valid Python identifier.",
        how_to_fix="Pass class_name=..., e.g. class_name='MyAction'.",
        exception=(SimplibsActionsError, ValueError),
    )


_DESIGN_NOTES = """
# raise_invalid_class_name

## Purpose
Single place of the ACTIONS_CREATOR_INVALID_CLASS_NAME_ERROR card.
"""
