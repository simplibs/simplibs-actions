from typing import Any
from simplibs.actions.creator._validations._verify_type_is_validatable import _verify_type_is_validatable
from simplibs.exception.exceptions import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.actions import SimplibsActionsError


def _sample_func(data: dict) -> dict:
    """Dummy function used purely as a diagnostic target."""
    return data


def test__verify_type_is_validatable_param(subtests: Any) -> None:
    assert_exception_function(
        subtests,
        _verify_type_is_validatable,
        invalid_params=(42, _sample_func, "data"),
        valid_params=(dict, _sample_func, "data"),
        exception_type=ParamError,
        value=42,
        label="parameter 'data'",
        expected="A supported Python type annotation (e.g., str, int, list[str], Union, etc.).",
        problem="is not supported",
        how_to_fix="Update the type annotation",
        exception=(SimplibsActionsError, TypeError),
        verbose=False,
    )


def test__verify_type_is_validatable_return(subtests: Any) -> None:
    assert_exception_function(
        subtests,
        _verify_type_is_validatable,
        invalid_params=(42, _sample_func),
        valid_params=(dict, _sample_func),
        exception_type=ParamError,
        value=42,
        label="return value",
        expected="A supported Python type annotation (e.g., str, int, list[str], Union, etc.).",
        problem="is not supported",
        how_to_fix="Update the type annotation",
        exception=(SimplibsActionsError, TypeError),
        verbose=False,
    )
