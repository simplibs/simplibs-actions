from typing import Any
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.actions import SimplibsActionsError
from simplibs.actions.creator._validations import raise_check_return_without_validations


def test_raise_check_return_without_validations_contract(subtests: Any) -> None:
    exc = assert_exception_function(
        subtests,
        raise_check_return_without_validations,
        invalid_params=(),
        exception_type=ParamError,
        error_name="ACTIONS_CREATOR_CHECK_RETURN_WITHOUT_VALIDATIONS_ERROR",
        label="check_return",
        value=True,
        problem="check_return=True would never run with use_validations=False.",
        expected="check_return together with use_validations=True.",
        how_to_fix="Remove one of the two options.",
        exception=(SimplibsActionsError, ValueError),
        verbose=False,
    )

    assert isinstance(exc, SimplibsActionsError)
    assert isinstance(exc, ValueError)
