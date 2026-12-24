from typing import Any
import pytest
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.actions import SimplibsActionsError
from simplibs.actions.creator._helpers.resolvers._validations import raise_invalid_class_name


@pytest.mark.parametrize("name", ["<lambda>", "", None])
def test_raise_invalid_class_name_contract(subtests: Any, name: Any) -> None:
    exc = assert_exception_function(
        subtests,
        raise_invalid_class_name,
        invalid_params=(name,),
        exception_type=ParamError,
        error_name="ACTIONS_CREATOR_INVALID_CLASS_NAME_ERROR",
        label="class_name",
        value=name,
        problem=f"{name!r} is not a usable class name (a lambda or partial has none of its own).",
        expected="A valid Python identifier.",
        how_to_fix="Pass class_name=..., e.g. class_name='MyAction'.",
        exception=(SimplibsActionsError, ValueError),
        verbose=False,
    )

    assert isinstance(exc, SimplibsActionsError)
    assert isinstance(exc, ValueError)
