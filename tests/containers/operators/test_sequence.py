from typing import Any
import asyncio
from simplibs.actions.containers.operators.sequence import sequence
from simplibs.actions.containers.wrappers.lambda_action import lambda_action
from simplibs.actions.testing import assert_action
from simplibs.actions.testing.asserts.assert_action_construction import assert_action_construction


def test_sequence_chains_steps_left_to_right(subtests: Any) -> None:
    strip = lambda_action(func=lambda x: x.strip())
    upper = lambda_action(func=lambda x: x.upper())

    action = sequence(steps=(strip, upper))

    assert_action(
        subtests,
        action,
        valid_values=["  hello  "],
        expected_outputs=["HELLO"],
        deep_check=False,
        verbose=False,
    )


def test_sequence_accepts_plain_callables_as_steps(subtests: Any) -> None:
    action = sequence(steps=(lambda x: x + 1, lambda x: x * 2))

    assert_action(
        subtests,
        action,
        valid_values=[3],
        expected_outputs=[8],
        deep_check=False,
        verbose=False,
    )


def test_sequence_single_step_just_runs_that_step(subtests: Any) -> None:
    action = sequence(steps=(lambda x: x * 10,))

    assert_action(
        subtests,
        action,
        valid_values=[4],
        expected_outputs=[40],
        deep_check=False,
        verbose=False,
    )


def test_sequence_rejects_invalid_steps_on_construction(subtests: Any) -> None:
    assert_action_construction(
        subtests,
        sequence,
        invalid_init_params=[
            ((), {"steps": ()}),
            ((), {"steps": []}),
        ],
        verbose=False,
    )


def test_sequence_acall_chains_async_and_sync_steps() -> None:
    async def run() -> None:
        async def async_strip(x: str) -> str:
            return x.strip()

        def sync_upper(x: str) -> str:
            return x.upper()

        async def async_exclaim(x: str) -> str:
            return f"{x}!"

        action = sequence(steps=(async_strip, sync_upper, async_exclaim))

        result = await action.acall("  hello  ")

        assert result == "HELLO!"

    asyncio.run(run())


def test_sequence_acall_single_async_step() -> None:
    async def run() -> None:
        async def async_double(x: int) -> int:
            return x * 2

        action = sequence(steps=(async_double,))

        result = await action.acall(5)

        assert result == 10

    asyncio.run(run())
