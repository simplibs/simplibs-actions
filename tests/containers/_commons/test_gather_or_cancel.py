import asyncio

import pytest
from simplibs.actions.containers._commons import gather_or_cancel


def test_keeps_order() -> None:
    async def run() -> None:
        async def value(x):
            return x

        assert await gather_or_cancel([value(1), value(2)]) == [1, 2]

    asyncio.run(run())


def test_failure_cancels_the_siblings_and_keeps_its_type() -> None:
    async def run() -> None:
        ran = []

        async def slow():
            await asyncio.sleep(0.05)
            ran.append("slow")

        async def bad():
            raise ValueError("boom")

        with pytest.raises(ValueError):
            await gather_or_cancel([slow(), bad()])
        await asyncio.sleep(0.1)
        assert ran == []

    asyncio.run(run())
