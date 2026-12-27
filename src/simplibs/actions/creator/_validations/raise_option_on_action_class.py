from typing import Any, NoReturn
from simplibs.exception import ParamError
# Outers
from ...exceptions import SimplibsActionsError


def raise_option_on_action_class(option: str, value: Any) -> NoReturn:
    """Raise the ACTIONS_CREATOR_OPTION_ON_ACTION_CLASS_ERROR card."""

    raise ParamError(
        error_name="ACTIONS_CREATOR_OPTION_ON_ACTION_CLASS_ERROR",
        label=option,
        value=value,
        problem="An Action class is returned as it is, so this option would have no effect.",
        expected="An Action class without this option, or an ordinary function.",
        how_to_fix="Give the option where the class is created.",
        exception=(SimplibsActionsError, ValueError),
    )


_DESIGN_NOTES = """
# raise_option_on_action_class

## Purpose
Single place of the ACTIONS_CREATOR_OPTION_ON_ACTION_CLASS_ERROR card.
"""
