from typing import Any
import asyncio
from simplibs.actions.containers.operators.fallback import fallback
from simplibs.actions.testing import assert_action


def _boom(_x):
    raise ValueError("boom")


def test_fallback_returns_primary_result_on_success() -> None:
    action = fallback(action=lambda x: x * 2)

    assert action(5) == 10


def test_fallback_runs_on_error_when_action_raises() -> None:
    action = fallback(action=_boom, on_error=lambda x: f"recovered:{x}")

    assert action(7) == "recovered:7"


def test_fallback_returns_original_data_when_no_on_error_given() -> None:
    action = fallback(action=_boom)

    assert action(7) == 7


def test_fallback_only_catches_the_declared_exception_types(subtests: Any) -> None:
    def _type_error(_x):
        raise TypeError("not caught by this filter")

    action = fallback(action=_type_error, exceptions=ValueError)

    assert_action(
        subtests,
        action,
        invalid_values=[1],
        expected_exception_type=TypeError,
        verbose=False,
    )


async def _async_boom(_x):
    raise ValueError("async_boom")


def test_fallback_acall_returns_primary_result_on_success() -> None:
    async def run() -> None:
        async def async_double(x: int) -> int:
            return x * 2

        action = fallback(action=async_double)

        result = await action.acall(5)

        assert result == 10

    asyncio.run(run())


def test_fallback_acall_runs_async_on_error_when_action_raises() -> None:
    async def run() -> None:
        async def async_recovery(x: int) -> str:
            return f"async_recovered:{x}"

        action = fallback(action=_async_boom, on_error=async_recovery)

        result = await action.acall(7)

        assert result == "async_recovered:7"

    asyncio.run(run())
