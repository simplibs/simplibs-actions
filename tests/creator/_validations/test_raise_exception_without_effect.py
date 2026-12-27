from typing import Any
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.actions import SimplibsActionsError
from simplibs.actions.creator._validations import raise_exception_without_effect


def test_raise_exception_without_effect_contract(subtests: Any) -> None:
    assert_exception_function(
        subtests,
        raise_exception_without_effect,
        invalid_params=(KeyError,),
        exception_type=ParamError,
        error_name="ACTIONS_CREATOR_EXCEPTION_WITHOUT_EFFECT_ERROR",
        label="exception",
        value=KeyError,
        problem="exception= would never be used: nothing is validated and no call is refused.",
        expected="exception together with use_validations=True, or an async source.",
        how_to_fix="Remove one of the two options.",
        exception=(SimplibsActionsError, ValueError),
        verbose=False,
    )
