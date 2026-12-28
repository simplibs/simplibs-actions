import asyncio
from typing import Any

import pytest
from simplibs.actions.testing import assert_action
from simplibs.exception.exceptions import ValidationError
from simplibs.actions.containers import fallback, log_action, retry
from simplibs.actions.exceptions import SimplibsActionsError


def test_log_action_logs_data_without_prefix_and_returns_unchanged() -> None:
    # Arrange
    logged_messages = []
    logger = lambda msg: logged_messages.append(msg)
    action = log_action(logger=logger)

    # Act
    result = action({"key": "value"})

    # Assert
    assert result == {"key": "value"}
    assert logged_messages == [{"key": "value"}]


def test_log_action_logs_data_with_custom_message_prefix() -> None:
    # Arrange
    logged_messages = []
    logger = lambda msg: logged_messages.append(msg)
    action = log_action(logger=logger, message="Processing step")

    # Act
    result = action(42)

    # Assert
    assert result == 42
    assert logged_messages == ["Processing step: 42"]


def test_log_action_direct_call_curried() -> None:
    # Arrange
    logged_messages = []
    logger = lambda msg: logged_messages.append(msg)

    # Act
    result = log_action(logger=logger, message="Direct call")("data_stream")

    # Assert
    assert result == "data_stream"
    assert logged_messages == ["Direct call: 'data_stream'"]


def test_log_action_contract(subtests: Any) -> None:
    assert_action(
        subtests,
        log_action(logger=str),
        valid_values=[1, None],
        expected_outputs=[1, None],
        action_class=log_action,
        invalid_init_params=[((), {"logger": 5})],
        construction_exception_type=ValidationError,
        verbose=False,
    )


async def _alog(value: Any) -> None:
    pass


def test_log_action_refuses_a_coroutine_handed_back_by_the_logger() -> None:
    action = log_action(logger=lambda value: _alog(value))

    with pytest.raises(SimplibsActionsError) as sync_error:
        action(1)
    with pytest.raises(SimplibsActionsError):
        asyncio.run(action.acall(1))

    assert sync_error.value.error_name == "ACTIONS_LOG_ACTION_ASYNC_LOGGER_ERROR"


def test_the_refusal_is_not_absorbed_by_fallback_or_retry() -> None:
    broken = log_action(logger=lambda value: _alog(value))

    for action in (fallback(action=broken), retry(action=broken)):
        with pytest.raises(SimplibsActionsError):
            action(1)
