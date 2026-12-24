from typing import Any, NoReturn
from simplibs.exception import ParamError
# Outers
from ...exceptions import SimplibsActionsError


def raise_invalid_assert_usage(
    label: str,
    problem: str,
    how_to_fix: str,
    value: Any = None,
) -> NoReturn:
    """Raise the card for an `assert_action*` call that would check nothing or cannot run."""

    raise ParamError(
        error_name="ACTIONS_TESTING_INVALID_USAGE_ERROR",
        label=label,
        value=value,
        problem=problem,
        expected="Arguments that describe checks which can actually run.",
        how_to_fix=how_to_fix,
        exception=(SimplibsActionsError, ValueError),
    )


_DESIGN_NOTES = """
# raise_invalid_assert_usage

## Purpose
A mistake in a test must not pass silently.
"""
