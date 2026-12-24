from typing import Any
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.actions import SimplibsActionsError
from simplibs.actions.testing._validations import raise_invalid_assert_usage


def test_raise_invalid_assert_usage_contract(subtests: Any) -> None:
    exc = assert_exception_function(
        subtests,
        raise_invalid_assert_usage,
        invalid_params=("a", "b", "c", 5),
        exception_type=ParamError,
        error_name="ACTIONS_TESTING_INVALID_USAGE_ERROR",
        label="a",
        value=5,
        problem="b",
        expected="Arguments that describe checks which can actually run.",
        how_to_fix="c",
        exception=(SimplibsActionsError, ValueError),
        verbose=False,
    )

    assert isinstance(exc, SimplibsActionsError)
    assert isinstance(exc, ValueError)
