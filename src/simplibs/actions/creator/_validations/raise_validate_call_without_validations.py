from typing import NoReturn
from simplibs.exception import ParamError
# Outers
from ...exceptions import SimplibsActionsError


def raise_validate_call_without_validations() -> NoReturn:
    """Raise the ACTIONS_CREATOR_VALIDATE_CALL_WITHOUT_VALIDATIONS_ERROR card."""

    raise ParamError(
        error_name="ACTIONS_CREATOR_VALIDATE_CALL_WITHOUT_VALIDATIONS_ERROR",
        label="use_validations",
        value=False,
        problem="use_validations=False would discard the @validate_call of the function.",
        expected="A function without @validate_call, or use_validations=True.",
        how_to_fix="Remove one of the two.",
        exception=(SimplibsActionsError, ValueError),
    )


_DESIGN_NOTES = """
# raise_validate_call_without_validations

## Purpose
Single place of the ACTIONS_CREATOR_VALIDATE_CALL_WITHOUT_VALIDATIONS_ERROR card.
"""
