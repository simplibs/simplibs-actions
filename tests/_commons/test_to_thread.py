import asyncio

import pytest
from simplibs.exception import ParamError
from simplibs.actions._commons import to_thread


def _empty(value: list) -> object:
    return next(iter(value))


def test_returns_the_result() -> None:
    assert asyncio.run(to_thread(_empty, [1])) == 1


def test_stop_iteration_ends_with_a_card_and_does_not_hang() -> None:
    with pytest.raises(ParamError) as caught:
        asyncio.run(asyncio.wait_for(to_thread(_empty, []), 5))
    assert caught.value.error_name == "ACTIONS_STOP_ITERATION_ERROR"
