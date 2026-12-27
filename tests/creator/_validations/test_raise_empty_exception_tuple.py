from typing import Any
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.actions import SimplibsActionsError
from simplibs.actions.creator._validations import raise_empty_exception_tuple


def test_raise_empty_exception_tuple_contract(subtests: Any) -> None:
    assert_exception_function(
        subtests,
        raise_empty_exception_tuple,
        invalid_params=(),
        exception_type=ParamError,
        error_name="ACTIONS_CREATOR_EMPTY_EXCEPTION_ERROR",
        label="exception",
        value=(),
        problem="exception=() holds no class, so nothing would be marked.",
        expected="An exception class, a tuple of them, or None.",
        how_to_fix="Pass your library's marker class, or leave exception out.",
        exception=(SimplibsActionsError, ValueError),
        verbose=False,
    )
