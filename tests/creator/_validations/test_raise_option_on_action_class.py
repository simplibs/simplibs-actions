from typing import Any
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.actions import SimplibsActionsError
from simplibs.actions.creator._validations import raise_option_on_action_class


def test_raise_option_on_action_class_contract(subtests: Any) -> None:
    assert_exception_function(
        subtests,
        raise_option_on_action_class,
        invalid_params=("exception", KeyError),
        exception_type=ParamError,
        error_name="ACTIONS_CREATOR_OPTION_ON_ACTION_CLASS_ERROR",
        label="exception",
        value=KeyError,
        problem="An Action class is returned as it is, so this option would have no effect.",
        expected="An Action class without this option, or an ordinary function.",
        how_to_fix="Give the option where the class is created.",
        exception=(SimplibsActionsError, ValueError),
        verbose=False,
    )
