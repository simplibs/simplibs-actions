from typing import Any, NoReturn
from simplibs.exception import ParamError
# Outers
from ...exceptions import SimplibsActionsError


def raise_async_generator(func: Any) -> NoReturn:
    """Raise the ACTIONS_CREATOR_ASYNC_GENERATOR_ERROR card."""

    raise ParamError(
        error_name="ACTIONS_CREATOR_ASYNC_GENERATOR_ERROR",
        label="func",
        value=getattr(func, "__name__", type(func).__name__),
        problem="An async generator cannot be awaited, so it cannot be an action.",
        expected="An ordinary or an `async def` function that returns a value.",
        how_to_fix="Collect the items into a list and return it.",
        exception=(SimplibsActionsError, TypeError),
    )


_DESIGN_NOTES = """
# raise_async_generator

## Purpose
Single place of the ACTIONS_CREATOR_ASYNC_GENERATOR_ERROR card.
"""
