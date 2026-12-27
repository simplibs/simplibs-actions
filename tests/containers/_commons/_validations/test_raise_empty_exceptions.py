from typing import Any
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.actions import SimplibsActionsError
from simplibs.actions.containers._commons._validations import raise_empty_exceptions


def test_raise_empty_exceptions_contract(subtests: Any) -> None:
    assert_exception_function(
        subtests,
        raise_empty_exceptions,
        invalid_params=(),
        exception_type=ParamError,
        error_name="ACTIONS_EMPTY_EXCEPTIONS_ERROR",
        label="exceptions",
        value=(),
        problem="exceptions=() catches nothing, so the container could never do its job.",
        expected="An exception class or a non-empty tuple of them.",
        how_to_fix="Name the exceptions to catch, or leave the default.",
        exception=(SimplibsActionsError, ValueError),
        verbose=False,
    )
