from typing import Any
from simplibs.actions.testing import assert_action
from simplibs.exception.exceptions import ParamError
import asyncio
from simplibs.actions.containers import tap


def test_tap_executes_side_effect_and_returns_original_data() -> None:
    # Arrange
    side_effect_store = []

    def record_side_effect(data):
        side_effect_store.append(f"processed_{data}")

    action = tap(action=record_side_effect)

    # Act
    result = action("my_data")

    # Assert
    assert result == "my_data"
    assert side_effect_store == ["processed_my_data"]


def test_tap_discards_return_value_of_inner_action() -> None:
    # Arrange
    transform_func = lambda x: x * 999
    action = tap(action=transform_func)

    # Act
    result = action(10)

    # Assert
    assert result == 10


def test_tap_direct_call_curried() -> None:
    # Arrange
    captured = []
    capture_func = lambda x: captured.append(x)

    # Act
    result = tap(action=capture_func)("payload")

    # Assert
    assert result == "payload"
    assert captured == ["payload"]


def test_tap_acall_executes_async_side_effect_and_returns_original_data() -> None:
    async def run() -> None:
        side_effect_store = []

        async def record_async_side_effect(data):
            side_effect_store.append(f"async_processed_{data}")

        action = tap(action=record_async_side_effect)

        # Act
        result = await action.acall("my_async_data")

        # Assert
        assert result == "my_async_data"
        assert side_effect_store == ["async_processed_my_async_data"]

    asyncio.run(run())


def test_tap_contract(subtests: Any) -> None:
    assert_action(
        subtests,
        tap(action=str),
        valid_values=[1, None],
        expected_outputs=[1, None],
        action_class=tap,
        invalid_init_params=[((), {"action": 5})],
        construction_exception_type=ParamError,
        verbose=False,
    )
