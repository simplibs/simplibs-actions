import asyncio
from typing import Any, Coroutine


async def gather_or_cancel(coroutines: list[Coroutine]) -> list[Any]:
    """`asyncio.gather` that does not leave siblings running after a failure.

    The first exception keeps its own type (no `ExceptionGroup`). The other tasks
    are cancelled and awaited. Work already running in a thread cannot be stopped.
    """

    tasks = [asyncio.ensure_future(coroutine) for coroutine in coroutines]
    try:
        return await asyncio.gather(*tasks)
    except BaseException:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise


_DESIGN_NOTES = """
# gather_or_cancel

## Purpose
No side effects after `parallel` or `for_each` has already failed.
"""
