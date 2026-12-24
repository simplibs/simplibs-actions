from typing import Any, NoReturn
from simplibs.exception import ParamError
# Outers
from ....exceptions import SimplibsActionsError


def raise_async_logger(logger: Any) -> NoReturn:
    """Raise the ACTIONS_LOG_ACTION_ASYNC_LOGGER_ERROR card."""

    raise ParamError(
        error_name="ACTIONS_LOG_ACTION_ASYNC_LOGGER_ERROR",
        label="logger",
        value=type(logger).__name__,
        problem="log_action never awaits its logger, so an async logger would log nothing.",
        expected="A synchronous callable.",
        how_to_fix="Pass a synchronous logger, or use tap() with an async action.",
        exception=(SimplibsActionsError, TypeError),
    )


_DESIGN_NOTES = """
# raise_async_logger

## Purpose
Single place of the ACTIONS_LOG_ACTION_ASYNC_LOGGER_ERROR card.
"""
