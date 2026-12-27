from typing import NoReturn
from simplibs.exception import ParamError
# Outers
from ....exceptions import SimplibsActionsError


def raise_empty_exceptions() -> NoReturn:
    """Raise the ACTIONS_EMPTY_EXCEPTIONS_ERROR card."""

    raise ParamError(
        error_name="ACTIONS_EMPTY_EXCEPTIONS_ERROR",
        label="exceptions",
        value=(),
        problem="exceptions=() catches nothing, so the container could never do its job.",
        expected="An exception class or a non-empty tuple of them.",
        how_to_fix="Name the exceptions to catch, or leave the default.",
        exception=(SimplibsActionsError, ValueError),
    )


_DESIGN_NOTES = """
# raise_empty_exceptions

## Purpose
Single place of the ACTIONS_EMPTY_EXCEPTIONS_ERROR card.
"""
