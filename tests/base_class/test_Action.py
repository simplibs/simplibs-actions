import threading
from simplibs.actions import identity, lambda_action
from simplibs.exception.exceptions import ValidationError
from typing import Any
import asyncio
import pytest

from simplibs.actions.base_class import Action
from simplibs.actions.containers.flow_control.guard import guard
from simplibs.actions.containers.operators.compose_class.ParallelCompose import ParallelCompose
from simplibs.actions.containers.operators.compose_class.SequenceCompose import SequenceCompose
from simplibs.actions.containers.wrappers.lambda_action import lambda_action
from simplibs.exception.exceptions import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.rules import is_integer
from simplibs.actions import SimplibsActionsError


def test_resolve_action_returns_action_instance_unchanged() -> None:
    instance = lambda_action(func=lambda x: x)
    assert Action.resolve_action(instance) is instance


def test_resolve_action_wraps_rule_in_guard() -> None:
    resolved = Action.resolve_action(is_integer)
    assert isinstance(resolved, guard)


def test_resolve_action_wraps_plain_callable_in_lambda_action() -> None:
    resolved = Action.resolve_action(lambda x: x + 1)
    assert isinstance(resolved, lambda_action)
    assert resolved(5) == 6


def test_resolve_action_rejects_non_callable(subtests: Any) -> None:
    assert_exception_function(
        subtests,
        Action.resolve_action,
        invalid_params=(42,),
        exception_type=ParamError,
        label="action target candidate",
        exception=(SimplibsActionsError, TypeError),
        verbose=False,
    )


def test_rshift_chains_into_flat_sequence_compose() -> None:
    double = lambda_action(func=lambda x: x * 2)
    add_one = lambda_action(func=lambda x: x + 1)

    pipeline = double >> add_one

    assert isinstance(pipeline, SequenceCompose)
    assert pipeline(5) == 11


def test_rshift_flattens_three_way_chain_into_one_sequence() -> None:
    a = lambda_action(func=lambda x: x + 1)
    b = lambda_action(func=lambda x: x * 2)
    c = lambda_action(func=lambda x: x - 3)

    pipeline = a >> b >> c

    assert isinstance(pipeline, SequenceCompose)
    assert len(pipeline.steps) == 3
    assert pipeline(5) == 9  # ((5 + 1) * 2) - 3


def test_and_runs_both_actions_in_parallel_and_flattens() -> None:
    double = lambda_action(func=lambda x: x * 2)
    square = lambda_action(func=lambda x: x * x)

    pipeline = double & square

    assert isinstance(pipeline, ParallelCompose)
    assert pipeline(3) == (6, 9)


def test_or_runs_fallback_action_on_failure() -> None:
    def _boom(_x):
        raise ValueError("boom")

    failing = lambda_action(func=_boom)
    safe = lambda_action(func=lambda x: x)

    pipeline = failing | safe

    assert pipeline(7) == 7


def test_then_is_equivalent_to_rshift() -> None:
    double = lambda_action(func=lambda x: x * 2)
    add_one = lambda_action(func=lambda x: x + 1)

    via_then = double.then(add_one)
    via_operator = double >> add_one

    assert via_then(5) == via_operator(5) == 11


def test_rrshift_supports_rule_then_action() -> None:
    add_one = lambda_action(func=lambda x: x + 1)

    pipeline = is_integer >> add_one

    assert pipeline(5) == 6
    with pytest.raises(ValidationError):
        pipeline("not-an-int")


def test_rand_supports_rule_and_action() -> None:
    double = lambda_action(func=lambda x: x * 2)

    pipeline = is_integer & double

    assert pipeline(4) == (4, 8)


def test_action_default_acall_bridges_sync_call_via_thread() -> None:
    async def run() -> None:
        double = lambda_action(func=lambda x: x * 2)

        result = await double.acall(5)

        assert result == 10

    asyncio.run(run())


def test_action_rshift_acall_chains_async_pipeline() -> None:
    async def run() -> None:
        async def async_double(x: int) -> int:
            return x * 2

        async def async_add_one(x: int) -> int:
            return x + 1

        pipeline = lambda_action(func=async_double) >> lambda_action(func=async_add_one)

        result = await pipeline.acall(5)

        assert result == 11

    asyncio.run(run())


def test_action_and_acall_runs_parallel_async_pipeline() -> None:
    async def run() -> None:
        async def async_double(x: int) -> int:
            return x * 2

        async def async_square(x: int) -> int:
            return x * x

        pipeline = lambda_action(func=async_double) & lambda_action(func=async_square)

        result = await pipeline.acall(3)

        assert result == (6, 9)

    asyncio.run(run())


def test_action_or_acall_runs_fallback_async_pipeline() -> None:
    async def run() -> None:
        async def async_failing(_x: int) -> int:
            raise ValueError("async_boom")

        async def async_safe(x: int) -> int:
            return x

        pipeline = lambda_action(func=async_failing) | lambda_action(func=async_safe)

        result = await pipeline.acall(7)

        assert result == 7

    asyncio.run(run())

def test_base_call_is_abstract_and_reflected_or_builds_a_fallback() -> None:
    import pytest
    from simplibs.actions import Action, identity

    with pytest.raises(NotImplementedError):
        Action.__call__(identity(), 1)
    assert (len | identity())([1]) == 1


def test_the_default_acall_runs_a_sync_call_in_a_worker_thread() -> None:
    seen: list[int] = []

    class Spy(Action):
        def __call__(self, data: int) -> int:
            seen.append(threading.get_ident())
            return data

    asyncio.run(Spy().acall(1))
    assert seen[0] != threading.get_ident()


def test_repr_shows_the_composition_without_values() -> None:
    from simplibs.actions import constant, identity, retry, sequence, to_action

    @to_action
    def repeat(text: str, secret: str = "") -> str:
        return text

    pipeline = repeat(secret="password") >> len

    assert repr(pipeline) == "sequence(repeat, lambda_action(len))"
    assert repr(retry(action=identity())) == "retry(identity)"
    assert repr(identity() & constant(value="password")) == "parallel(identity, constant)"
    assert repr(sequence(steps=(identity(),))) == "sequence(identity)"


def test_repr_of_a_hand_written_action_and_of_an_explicit_name() -> None:
    from simplibs.actions import Action, create_action

    class Held(Action):
        __slots__ = "inner"

        def __init__(self, inner: Action) -> None:
            self.inner = inner

        def __call__(self, data: object) -> object:
            return data

    double = create_action(lambda data: data, class_name="Double", use_validations=False)
    unnamed = create_action(lambda data: data, class_name="Kept", use_validations=False)

    assert repr(Held(double())) == "Held(Double)"
    assert repr(unnamed()) == "Kept"
