from typing import Any, NoReturn
from simplibs.exception import ParamError
# Outers
from ....exceptions import SimplibsActionsError


def raise_async_predicate(condition: Any) -> NoReturn:
    """Raise the ACTIONS_PREDICATE_ASYNC_ERROR card."""

    raise ParamError(
        error_name="ACTIONS_PREDICATE_ASYNC_ERROR",
        label="condition / rule",
        value=type(condition).__name__,
        problem="An async predicate cannot gate data: its coroutine is always truthy.",
        expected="A synchronous predicate returning bool.",
        how_to_fix="Do the async work in a previous step and test its result.",
        exception=(SimplibsActionsError, TypeError),
    )


_DESIGN_NOTES = """
# raise_async_predicate

## Purpose
Single place of the ACTIONS_PREDICATE_ASYNC_ERROR card.
"""
