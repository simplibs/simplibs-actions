from functools import partial

import pytest
from simplibs.actions._commons import is_async_callable


async def native(x):
    return x


class AsyncObject:
    async def __call__(self, x):
        return x


@pytest.mark.parametrize("target", [native, partial(native, 1), AsyncObject(), partial(AsyncObject())])
def test_async_callables(target) -> None:
    assert is_async_callable(target)


@pytest.mark.parametrize("target", [len, AsyncObject, int, 5, partial(len)])
def test_everything_else(target) -> None:
    assert not is_async_callable(target)
