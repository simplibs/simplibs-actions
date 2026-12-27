from typing import Any
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.actions import SimplibsActionsError
from simplibs.actions.creator._validations import raise_async_generator


def test_raise_async_generator_contract(subtests: Any) -> None:
    assert_exception_function(
        subtests,
        raise_async_generator,
        invalid_params=(print,),
        exception_type=ParamError,
        error_name="ACTIONS_CREATOR_ASYNC_GENERATOR_ERROR",
        label="func",
        value="print",
        problem="An async generator cannot be awaited, so it cannot be an action.",
        expected="An ordinary or an `async def` function that returns a value.",
        how_to_fix="Collect the items into a list and return it.",
        exception=(SimplibsActionsError, TypeError),
        verbose=False,
    )
