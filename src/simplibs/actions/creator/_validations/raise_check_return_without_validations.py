from typing import Any, NoReturn
from simplibs.exception import ParamError
# Outers
from ...exceptions import SimplibsActionsError


def raise_check_return_without_validations() -> NoReturn:
    """Raise the ACTIONS_CREATOR_CHECK_RETURN_WITHOUT_VALIDATIONS_ERROR card."""

    raise ParamError(
        error_name="ACTIONS_CREATOR_CHECK_RETURN_WITHOUT_VALIDATIONS_ERROR",
        label="check_return",
        value=True,
        problem="check_return=True would never run with use_validations=False.",
        expected="check_return together with use_validations=True.",
        how_to_fix="Remove one of the two options.",
        exception=(SimplibsActionsError, ValueError),
    )


_DESIGN_NOTES = """
# raise_check_return_without_validations

## Purpose
Single place of the ACTIONS_CREATOR_CHECK_RETURN_WITHOUT_VALIDATIONS_ERROR card.
"""
