from typing import Any, NoReturn
from simplibs.exception import ParamError
# Outers
from ...exceptions import SimplibsActionsError


def raise_unresolvable_annotation(func: Any, cause: Exception) -> NoReturn:
    """Raise the ACTIONS_CREATOR_UNRESOLVABLE_ANNOTATION_ERROR card."""

    raise ParamError(
        error_name="ACTIONS_CREATOR_UNRESOLVABLE_ANNOTATION_ERROR",
        label="annotations",
        value=str(cause),
        problem=f"An annotation of '{func.__qualname__}()' cannot be evaluated: {cause}.",
        expected="Annotations resolvable in the module of the function.",
        how_to_fix="Import the annotated type at module level.",
        exception=(SimplibsActionsError, TypeError),
    )


_DESIGN_NOTES = """
# raise_unresolvable_annotation

## Purpose
Single place of the ACTIONS_CREATOR_UNRESOLVABLE_ANNOTATION_ERROR card.
"""
