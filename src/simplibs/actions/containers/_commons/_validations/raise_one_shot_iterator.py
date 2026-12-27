from typing import Any, NoReturn
from simplibs.exception import ParamError
# Outers
from ....exceptions import SimplibsActionsError


def raise_one_shot_iterator(container: str, data: Any) -> NoReturn:
    """Raise the ACTIONS_ONE_SHOT_ITERATOR_ERROR card."""

    raise ParamError(
        error_name="ACTIONS_ONE_SHOT_ITERATOR_ERROR",
        label=f"{container} data",
        value=type(data).__name__,
        problem="A one-shot iterator would be used up by the first use, and the next one would see it empty.",
        expected="Data that can be read repeatedly, for example a list or a tuple.",
        how_to_fix="Convert the data first: tuple(data).",
        exception=(SimplibsActionsError, TypeError),
    )


_DESIGN_NOTES = """
# raise_one_shot_iterator

## Purpose
Single place of the ACTIONS_ONE_SHOT_ITERATOR_ERROR card.
"""
