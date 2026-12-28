from typing import Any
# Outers
from ..exceptions import SimplibsActionsError


_USAGE_ERRORS = frozenset({
    "ACTIONS_CALL_REQUIRES_ACALL_ERROR",
    "ACTIONS_PREDICATE_ASYNC_ERROR",
    "ACTIONS_ONE_SHOT_ITERATOR_ERROR",
    "ACTIONS_LOG_ACTION_ASYNC_LOGGER_ERROR",
})


def is_usage_error(exc: Any) -> bool:
    """True if `exc` reports a wrong use of the library, not a failed operation."""

    return isinstance(exc, SimplibsActionsError) and getattr(exc, "error_name", None) in _USAGE_ERRORS


_DESIGN_NOTES = """
# is_usage_error

## Purpose
`fallback` and `retry` must never absorb or repeat a mistake in the pipeline itself.
"""
