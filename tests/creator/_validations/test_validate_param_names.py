import inspect

import pytest
from simplibs.actions import SimplibsActionsError
from simplibs.actions.creator._validations import validate_param_names


def parameter(name):
    return inspect.Parameter(name, inspect.Parameter.KEYWORD_ONLY)


@pytest.mark.parametrize("name", ["self", "act", "acall", "is_async", "resolve_action", "then", "_x"])
def test_reserved_config_names(name) -> None:
    with pytest.raises(SimplibsActionsError) as caught:
        validate_param_names(parameter("data"), [parameter(name)], len)
    assert caught.value.error_name == "ACTIONS_CREATOR_RESERVED_PARAM_NAME_ERROR"


@pytest.mark.parametrize("name", ["self", "_validate_call", "__func__"])
def test_reserved_main_names(name) -> None:
    with pytest.raises(SimplibsActionsError) as caught:
        validate_param_names(parameter(name), [], len)
    assert caught.value.error_name == "ACTIONS_CREATOR_RESERVED_PARAM_NAME_ERROR"


def test_ordinary_names_pass() -> None:
    validate_param_names(parameter("_data"), [parameter("value")], len)
