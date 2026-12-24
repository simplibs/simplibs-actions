from typing import Any
import pytest

from simplibs.actions.decorator.to_action import to_action
from simplibs.actions.testing.asserts.assert_action_io_types import assert_action_io_types


@to_action
def _greet(data: dict) -> str:
    return f"Hi, {data['name']}!"


def test_assert_action_io_types_passes_when_declared_and_matching(subtests: Any) -> None:
    action = _greet()
    assert_action_io_types(
        subtests,
        action,
        expected_input_type=dict,
        expected_output_type=str,
        verbose=False,
    )


def test_assert_action_io_types_passes_without_expected_types(subtests: Any) -> None:
    action = _greet()
    assert_action_io_types(
        subtests,
        action,
        verbose=False,
    )


def test_assert_action_io_types_fails_on_type_mismatch(subtests: Any) -> None:
    action = _greet()
    with pytest.raises(AssertionError):
        assert_action_io_types(
            subtests,
            action,
            expected_input_type=int,
            verbose=False,
        )


def test_assert_action_io_types_fails_when_undeclared(subtests: Any) -> None:
    @to_action(use_validations=False)
    def _loose(data):
        return data

    action = _loose()

    with pytest.raises(AssertionError):
        assert_action_io_types(
            subtests,
            action,
            verbose=False,
        )
