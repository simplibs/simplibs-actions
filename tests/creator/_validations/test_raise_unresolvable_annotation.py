from typing import Any
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.actions import SimplibsActionsError
from simplibs.actions.creator._validations import raise_unresolvable_annotation


def test_raise_unresolvable_annotation_contract(subtests: Any) -> None:
    exc = assert_exception_function(
        subtests,
        raise_unresolvable_annotation,
        invalid_params=(len, NameError("x")),
        exception_type=ParamError,
        error_name="ACTIONS_CREATOR_UNRESOLVABLE_ANNOTATION_ERROR",
        label="annotations",
        value="x",
        problem="An annotation of 'len()' cannot be evaluated: x.",
        expected="Annotations resolvable in the module of the function.",
        how_to_fix="Import the annotated type at module level.",
        exception=(SimplibsActionsError, TypeError),
        verbose=False,
    )

    assert isinstance(exc, SimplibsActionsError)
    assert isinstance(exc, TypeError)
