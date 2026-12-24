from typing import Any
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.actions import SimplibsActionsError
from simplibs.actions.containers._commons._validations import raise_async_predicate


def test_raise_async_predicate_contract(subtests: Any) -> None:
    exc = assert_exception_function(
        subtests,
        raise_async_predicate,
        invalid_params=(len,),
        exception_type=ParamError,
        error_name="ACTIONS_PREDICATE_ASYNC_ERROR",
        label="condition / rule",
        value="builtin_function_or_method",
        problem="An async predicate cannot gate data: its coroutine is always truthy.",
        expected="A synchronous predicate returning bool.",
        how_to_fix="Do the async work in a previous step and test its result.",
        exception=(SimplibsActionsError, TypeError),
        verbose=False,
    )

    assert isinstance(exc, SimplibsActionsError)
    assert isinstance(exc, TypeError)
