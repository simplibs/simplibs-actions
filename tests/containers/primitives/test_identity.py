from typing import Any
from simplibs.actions.testing import assert_action
import asyncio
from simplibs.actions.containers import identity


def test_identity_returns_input_data_unchanged() -> None:
    # Arrange
    action = identity()

    # Act
    result_int = action(42)
    result_str = action("hello")
    result_list = action([1, 2, 3])

    # Assert
    assert result_int == 42
    assert result_str == "hello"
    assert result_list == [1, 2, 3]


def test_identity_preserves_object_identity() -> None:
    # Arrange
    action = identity()
    complex_object = {"key": "value"}

    # Act
    result = action(complex_object)

    # Assert
    assert result is complex_object


def test_identity_direct_call_curried() -> None:
    # Arrange & Act
    result = identity()("test_value")

    # Assert
    assert result == "test_value"


def test_identity_acall_returns_input_data_unchanged() -> None:
    async def run() -> None:
        action = identity()

        result_int = await action.acall(42)
        result_str = await action.acall("hello")
        complex_object = {"key": "value"}
        result_obj = await action.acall(complex_object)

        assert result_int == 42
        assert result_str == "hello"
        assert result_obj is complex_object

    asyncio.run(run())


def test_identity_contract(subtests: Any) -> None:
    assert_action(
        subtests,
        identity(),
        valid_values=[1, None],
        expected_outputs=[1, None],
        deep_check=False,
        verbose=False,
    )
