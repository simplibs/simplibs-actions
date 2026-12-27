from typing import Any
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.actions import SimplibsActionsError
from simplibs.actions.creator._validations import raise_validate_call_without_validations


def test_raise_validate_call_without_validations_contract(subtests: Any) -> None:
    assert_exception_function(
        subtests,
        raise_validate_call_without_validations,
        invalid_params=(),
        exception_type=ParamError,
        error_name="ACTIONS_CREATOR_VALIDATE_CALL_WITHOUT_VALIDATIONS_ERROR",
        label="use_validations",
        value=False,
        problem="use_validations=False would discard the @validate_call of the function.",
        expected="A function without @validate_call, or use_validations=True.",
        how_to_fix="Remove one of the two.",
        exception=(SimplibsActionsError, ValueError),
        verbose=False,
    )
