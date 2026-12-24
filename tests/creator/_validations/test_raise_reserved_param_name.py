from typing import Any
import pytest
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.actions import SimplibsActionsError
from simplibs.actions.creator._validations import raise_reserved_param_name


@pytest.mark.parametrize("name", ["then", "_hidden"])
def test_raise_reserved_param_name_contract(subtests: Any, name: Any) -> None:
    exc = assert_exception_function(
        subtests,
        raise_reserved_param_name,
        invalid_params=(name, len),
        exception_type=ParamError,
        error_name="ACTIONS_CREATOR_RESERVED_PARAM_NAME_ERROR",
        label=f"parameter '{name}'",
        value=name,
        problem=f"Parameter '{name}' of 'len()' collides with a name the generated class needs.",
        expected="A name that is not reserved.",
        how_to_fix=f"Rename the parameter '{name}'.",
        exception=(SimplibsActionsError, ValueError),
        verbose=False,
    )

    assert isinstance(exc, SimplibsActionsError)
    assert isinstance(exc, ValueError)
