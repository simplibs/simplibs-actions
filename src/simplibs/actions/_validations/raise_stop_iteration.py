from typing import NoReturn, cast
from simplibs.exception import ParamError
# Outers
from ..exceptions import SimplibsActionsError


def raise_stop_iteration(error: StopIteration,
    exception: type[Exception] | tuple[type[Exception], ...] | None = None,
) -> NoReturn:
    """Raise the ACTIONS_STOP_ITERATION_ERROR card."""

    card = ParamError(
        error_name="ACTIONS_STOP_ITERATION_ERROR",
        label="acall",
        value=type(error).__name__,
        problem="A step raised StopIteration, which asyncio cannot carry out of a worker thread.",
        expected="A step that returns a value or raises another exception.",
        how_to_fix="Handle the empty iterator in the step, for example next(iterator, None).",
        exception=(SimplibsActionsError, RuntimeError),
    )

    # The owner of the action can catch it too
    if exception is not None:
        card = cast(ParamError, card.with_exception(exception))  # type: ignore[misc]

    raise card from error


_DESIGN_NOTES = """
# raise_stop_iteration

## Purpose
Single place of the ACTIONS_STOP_ITERATION_ERROR card.
"""
