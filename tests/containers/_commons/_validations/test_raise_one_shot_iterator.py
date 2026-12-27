from typing import Any
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.actions import SimplibsActionsError
from simplibs.actions.containers._commons._validations import raise_one_shot_iterator


def test_raise_one_shot_iterator_contract(subtests: Any) -> None:
    assert_exception_function(
        subtests,
        raise_one_shot_iterator,
        invalid_params=("tap", 1),
        exception_type=ParamError,
        error_name="ACTIONS_ONE_SHOT_ITERATOR_ERROR",
        label="tap data",
        value="int",
        problem="A one-shot iterator would be used up by the first use, and the next one would see it empty.",
        expected="Data that can be read repeatedly, for example a list or a tuple.",
        how_to_fix="Convert the data first: tuple(data).",
        exception=(SimplibsActionsError, TypeError),
        verbose=False,
    )
