from typing import Any, NoReturn
from simplibs.exception import ParamError
# Outers
from ..exceptions import SimplibsActionsError


def raise_action_class_not_instance(cls: type) -> NoReturn:
    """Raise the ACTIONS_COMPOSE_CLASS_NOT_INSTANCE_ERROR card."""

    raise ParamError(
        error_name="ACTIONS_COMPOSE_CLASS_NOT_INSTANCE_ERROR",
        label="action target candidate",
        value=cls.__name__,
        problem=f"Received the Action class '{cls.__name__}' itself, not an instance of it.",
        expected="An Action instance.",
        how_to_fix=f"Add the parentheses: use `{cls.__name__}(...)` instead of `{cls.__name__}`.",
        exception=(SimplibsActionsError, TypeError),
    )


_DESIGN_NOTES = """
# raise_action_class_not_instance

## Purpose
Single place of the ACTIONS_COMPOSE_CLASS_NOT_INSTANCE_ERROR card.
"""
