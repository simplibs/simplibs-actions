from typing import Any
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.actions import SimplibsActionsError
from simplibs.actions.creator._validations import raise_unreadable_signature


def test_raise_unreadable_signature_contract(subtests: Any) -> None:
    exc = assert_exception_function(
        subtests,
        raise_unreadable_signature,
        invalid_params=(int, ValueError("no signature")),
        exception_type=ParamError,
        error_name="ACTIONS_CREATOR_UNREADABLE_SIGNATURE_ERROR",
        label="func",
        value="int",
        problem="The signature of this callable cannot be read: no signature.",
        expected="A callable with a readable signature, such as a plain function.",
        how_to_fix="Wrap the callable in an annotated function and pass that function instead.",
        exception=(SimplibsActionsError, ValueError),
        verbose=False,
    )

    assert isinstance(exc, SimplibsActionsError)
    assert isinstance(exc, ValueError)
