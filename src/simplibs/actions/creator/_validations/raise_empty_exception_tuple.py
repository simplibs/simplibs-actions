from typing import NoReturn
from simplibs.exception import ParamError
# Outers
from ...exceptions import SimplibsActionsError


def raise_empty_exception_tuple() -> NoReturn:
    """Raise the ACTIONS_CREATOR_EMPTY_EXCEPTION_ERROR card."""

    raise ParamError(
        error_name="ACTIONS_CREATOR_EMPTY_EXCEPTION_ERROR",
        label="exception",
        value=(),
        problem="exception=() holds no class, so nothing would be marked.",
        expected="An exception class, a tuple of them, or None.",
        how_to_fix="Pass your library's marker class, or leave exception out.",
        exception=(SimplibsActionsError, ValueError),
    )


_DESIGN_NOTES = """
# raise_empty_exception_tuple

## Purpose
Single place of the ACTIONS_CREATOR_EMPTY_EXCEPTION_ERROR card.
"""
