from typing import Any
import pytest
from simplibs.exception import ValidationError

from simplibs.actions.decorator.to_action import to_action
from simplibs.actions.testing.asserts.assert_action_construction import assert_action_construction


@to_action
def _greet(data: dict, prefix: str) -> str:
    return f"{prefix}, {data['name']}!"


def test_assert_action_construction_passes_for_actually_invalid_params(subtests: Any) -> None:
    assert_action_construction(
        subtests,
        _greet,
        invalid_init_params=[((), {"prefix": 123})],
        verbose=False,
    )


def test_assert_action_construction_fails_for_valid_params(subtests: Any) -> None:
    with pytest.raises(pytest.fail.Exception):
        assert_action_construction(
            subtests,
            _greet,
            invalid_init_params=[((), {"prefix": "Hi"})],
            verbose=False,
        )


def test_assert_action_construction_sweeps_multiple_entries(subtests: Any) -> None:
    assert_action_construction(
        subtests,
        _greet,
        invalid_init_params=[
            ((), {"prefix": 123}),
            ((), {"prefix": 4.5}),
        ],
        verbose=False,
    )


def test_assert_action_construction_honors_explicit_exception_type(subtests: Any) -> None:
    assert_action_construction(
        subtests,
        _greet,
        invalid_init_params=[((), {"prefix": 123})],
        expected_exception_type=ValidationError,
        verbose=False,
    )


def test_exception_types_must_match_the_number_of_calls(subtests: Any) -> None:
    import pytest
    from simplibs.actions import SimplibsActionsError, identity
    from simplibs.actions.testing import assert_action_construction

    with pytest.raises(SimplibsActionsError) as caught:
        assert_action_construction(subtests, type(identity()), [], expected_exception_type=[TypeError], verbose=False)
    assert caught.value.error_name == "ACTIONS_TESTING_INVALID_USAGE_ERROR"


def test_a_wrong_construction_exception_type_fails(subtests: Any) -> None:
    with pytest.raises(pytest.fail.Exception):
        assert_action_construction(
            subtests,
            _greet,
            invalid_init_params=[((), {"prefix": 123})],
            expected_exception_type=KeyError,
            verbose=False,
        )
