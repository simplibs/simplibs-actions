from typing import Any, NoReturn
from simplibs.exception import ParamError
# Outers
from ...exceptions import SimplibsActionsError


def raise_exception_without_effect(value: Any) -> NoReturn:
    """Raise the ACTIONS_CREATOR_EXCEPTION_WITHOUT_EFFECT_ERROR card."""

    raise ParamError(
        error_name="ACTIONS_CREATOR_EXCEPTION_WITHOUT_EFFECT_ERROR",
        label="exception",
        value=value,
        problem="exception= would never be used: nothing is validated and no call is refused.",
        expected="exception together with use_validations=True, or an async source.",
        how_to_fix="Remove one of the two options.",
        exception=(SimplibsActionsError, ValueError),
    )


_DESIGN_NOTES = """
# raise_exception_without_effect

## Purpose
Single place of the ACTIONS_CREATOR_EXCEPTION_WITHOUT_EFFECT_ERROR card.
"""
