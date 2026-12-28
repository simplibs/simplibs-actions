import threading
from typing import Any
from simplibs.actions.testing import assert_action
from simplibs.exception.exceptions import ValidationError
import asyncio
import pytest
from simplibs.exception.exceptions import ParamError
from simplibs.actions.containers import lambda_action


def test_lambda_action_executes_raw_callable() -> None:
    # Arrange
    strip_func = lambda s: s.strip()
    action = lambda_action(func=strip_func)

    # Act
    result = action("  hello world  ")

    # Assert
    assert result == "hello world"


def test_lambda_action_works_with_builtin_functions() -> None:
    # Arrange
    action = lambda_action(func=len)

    # Act
    result = action([1, 2, 3, 4, 5])

    # Assert
    assert result == 5


def test_lambda_action_direct_call_curried() -> None:
    # Arrange & Act
    result = lambda_action(func=str.upper)("python")

    # Assert
    assert result == "PYTHON"


def test_lambda_action_sync_call_raises_for_async_function() -> None:
    async def _async_strip(s: str) -> str:
        return s.strip()

    action = lambda_action(func=_async_strip)

    with pytest.raises(ParamError) as caught:
        action("  hello world  ")
    assert caught.value.error_name == "ACTIONS_CALL_REQUIRES_ACALL_ERROR"


def test_lambda_action_acall_supports_async_function() -> None:
    async def run() -> None:
        async def _async_strip(s: str) -> str:
            return s.strip()

        action = lambda_action(func=_async_strip)

        result = await action.acall("  hello world  ")
        assert result == "hello world"

    asyncio.run(run())


def test_lambda_action_acall_bridges_sync_function_via_thread() -> None:
    async def run() -> None:
        sync_func = lambda s: s.upper()
        action = lambda_action(func=sync_func)

        result = await action.acall("python")
        assert result == "PYTHON"

    asyncio.run(run())


def test_lambda_action_is_async_property() -> None:
    sync_action = lambda_action(func=lambda x: x)
    assert sync_action.is_async is False

    async def _async_func(x):
        return x

    async_action = lambda_action(func=_async_func)
    assert async_action.is_async is True


def test_lambda_action_contract(subtests: Any) -> None:
    assert_action(
        subtests,
        lambda_action(func=str),
        valid_values=[1, None],
        expected_outputs=["1", "None"],
        action_class=lambda_action,
        invalid_init_params=[((), {"func": 5})],
        construction_exception_type=ValidationError,
        verbose=False,
    )


def test_acall_runs_a_sync_func_in_a_worker_thread() -> None:
    ran_in = asyncio.run(lambda_action(func=lambda _: threading.get_ident()).acall(None))
    assert ran_in != threading.get_ident()


def test_repr_of_a_callable_without_a_name() -> None:
    from functools import partial

    from simplibs.actions import lambda_action

    assert repr(lambda_action(func=partial(int, base=2))) == "lambda_action"
