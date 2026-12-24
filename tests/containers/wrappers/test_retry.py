from typing import Any
from simplibs.actions.testing import assert_action
from simplibs.exception import ParamError
import asyncio
import pytest
from simplibs.actions import SimplibsActionsError, branch
from simplibs.actions.containers import retry


def test_retry_succeeds_on_first_attempt() -> None:
    # Arrange
    calls = 0

    def successful_action(data):
        nonlocal calls
        calls += 1
        return data * 2

    action = retry(action=successful_action, attempts=3)

    # Act
    result = action(5)

    # Assert
    assert result == 10
    assert calls == 1


def test_retry_succeeds_after_transient_failures() -> None:
    # Arrange
    attempts_count = 0

    def flaky_action(data):
        nonlocal attempts_count
        attempts_count += 1
        if attempts_count < 3:
            raise ValueError("Temporary failure")
        return f"success_{data}"

    action = retry(action=flaky_action, attempts=3, exceptions=(ValueError,))

    # Act
    result = action("test")

    # Assert
    assert result == "success_test"
    assert attempts_count == 3


def test_retry_raises_last_exception_when_all_attempts_fail() -> None:
    # Arrange
    attempts_count = 0

    def always_fails(data):
        nonlocal attempts_count
        attempts_count += 1
        raise KeyError(f"Failed attempt {attempts_count}")

    action = retry(action=always_fails, attempts=3, exceptions=(KeyError,))

    # Act & Assert
    with pytest.raises(KeyError) as exc_info:
        action("payload")

    assert "Failed attempt 3" in str(exc_info.value)
    assert attempts_count == 3


def test_retry_raises_for_invalid_attempts_value() -> None:
    # Act & Assert
    with pytest.raises(ParamError) as caught:
        retry(action=lambda x: x, attempts=0)("any_data")
    assert caught.value.error_name == "ACTIONS_RETRY_INVALID_ATTEMPTS_ERROR"


def test_retry_direct_call_curried() -> None:
    # Arrange & Act
    result = retry(action=lambda x: x + 1, attempts=2)(10)

    # Assert
    assert result == 11


def test_retry_acall_succeeds_after_transient_failures() -> None:
    async def run() -> None:
        attempts_count = 0

        async def flaky_async_action(data):
            nonlocal attempts_count
            attempts_count += 1
            if attempts_count < 3:
                raise ValueError("Async temporary failure")
            return f"async_success_{data}"

        action = retry(action=flaky_async_action, attempts=3, exceptions=(ValueError,))

        # Act
        result = await action.acall("test")

        # Assert
        assert result == "async_success_test"
        assert attempts_count == 3

    asyncio.run(run())


def test_retry_acall_raises_last_exception_when_all_attempts_fail() -> None:
    async def run() -> None:
        attempts_count = 0

        async def always_fails_async(data):
            nonlocal attempts_count
            attempts_count += 1
            raise KeyError(f"Async failed attempt {attempts_count}")

        action = retry(action=always_fails_async, attempts=3, exceptions=(KeyError,))

        # Act & Assert
        with pytest.raises(KeyError) as exc_info:
            await action.acall("payload")

        assert "Async failed attempt 3" in str(exc_info.value)
        assert attempts_count == 3

    asyncio.run(run())

def test_a_usage_mistake_found_while_running_is_not_retried() -> None:
    seen: list[int] = []

    async def answer(value):
        return True

    def condition(value):
        seen.append(value)
        return answer(value)

    with pytest.raises(SimplibsActionsError) as caught:
        retry(action=branch(condition=condition, then_branch=str))(1)
    assert caught.value.error_name == "ACTIONS_PREDICATE_ASYNC_ERROR"
    assert seen == [1]


def test_retry_contract(subtests: Any) -> None:
    assert_action(
        subtests,
        retry(action=int),
        valid_values=["1"],
        expected_outputs=[1],
        invalid_values=["x"],
        expected_exception_type=ValueError,
        action_class=retry,
        invalid_init_params=[((), {"action": 5}), ((), {"action": int, "attempts": 0})],
        construction_exception_type=ParamError,
        verbose=False,
    )
