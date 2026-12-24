from typing import Any
import inspect

from simplibs.actions.creator._validations.validate_params_annotations import validate_params_annotations
from simplibs.exception.exceptions import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.actions import SimplibsActionsError


def _annotated_func(data: dict, prefix: str = "USR") -> dict:
    """Dummy function where every parameter carries a type annotation."""
    return data


def _missing_annotation_func(data, prefix: str = "USR") -> dict:
    """Dummy function whose 'data' parameter has no type annotation."""
    return data


def test_validate_params_annotations(subtests: Any) -> None:
    bad_params = list(inspect.signature(_missing_annotation_func).parameters.values())
    good_params = list(inspect.signature(_annotated_func).parameters.values())

    assert_exception_function(
        subtests,
        validate_params_annotations,
        invalid_params=(bad_params, _missing_annotation_func),
        valid_params=(good_params, _annotated_func),
        exception_type=ParamError,
        value=None,
        label="parameter 'data'",
        expected="An explicit type annotation (e.g., 'data: dict').",
        problem="does not have a type annotation defined",
        how_to_fix="Add a type annotation to parameter",
        exception=(SimplibsActionsError, TypeError),
        verbose=False,
    )
