from typing import Any
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.actions import SimplibsActionsError
from simplibs.actions.containers.wrappers._validations import raise_async_logger


def test_raise_async_logger_contract(subtests: Any) -> None:
    exc = assert_exception_function(
        subtests,
        raise_async_logger,
        invalid_params=(len,),
        exception_type=ParamError,
        error_name="ACTIONS_LOG_ACTION_ASYNC_LOGGER_ERROR",
        label="logger",
        value="builtin_function_or_method",
        problem="log_action never awaits its logger, so an async logger would log nothing.",
        expected="A synchronous callable.",
        how_to_fix="Pass a synchronous logger, or use tap() with an async action.",
        exception=(SimplibsActionsError, TypeError),
        verbose=False,
    )

    assert isinstance(exc, SimplibsActionsError)
    assert isinstance(exc, TypeError)
