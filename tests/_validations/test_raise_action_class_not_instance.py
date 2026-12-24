from typing import Any
import pytest
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.actions import SimplibsActionsError
from simplibs.actions._validations import raise_action_class_not_instance


@pytest.mark.parametrize("cls", [int, str])
def test_raise_action_class_not_instance_contract(subtests: Any, cls: Any) -> None:
    exc = assert_exception_function(
        subtests,
        raise_action_class_not_instance,
        invalid_params=(cls,),
        exception_type=ParamError,
        error_name="ACTIONS_COMPOSE_CLASS_NOT_INSTANCE_ERROR",
        label="action target candidate",
        value=cls.__name__,
        problem=f"Received the Action class '{cls.__name__}' itself, not an instance of it.",
        expected="An Action instance.",
        how_to_fix=f"Add the parentheses: use `{cls.__name__}(...)` instead of `{cls.__name__}`.",
        exception=(SimplibsActionsError, TypeError),
        verbose=False,
    )

    assert isinstance(exc, SimplibsActionsError)
    assert isinstance(exc, TypeError)
