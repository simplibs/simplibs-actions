import asyncio
from typing import Any, Callable, TypeVar
# Outers
from .._validations import raise_stop_iteration

R = TypeVar("R")


async def to_thread(
    func: Callable[..., R],
    value: Any,
    *,
    exception: type[Exception] | tuple[type[Exception], ...] | None = None,
    **options: Any,
) -> R:
    """Run `func(value, **options)` in a worker thread, safely for `StopIteration`.

    Args:
        func: A synchronous callable.
        value: Its main argument.
        exception: The action owner's marker for the error card.
        **options: Further keyword arguments of `func`.

    Returns:
        What `func` returns.

    Raises:
        ParamError: `func` raised `StopIteration`, which a future cannot hold.
    """

    def run() -> tuple[bool, Any]:
        try:
            return True, func(value, **options)
        except StopIteration as error:
            return False, error

    succeeded, result = await asyncio.to_thread(run)
    if not succeeded:
        raise_stop_iteration(result, exception=exception)
    return result


_DESIGN_NOTES = """
# to_thread

## Purpose
`asyncio.to_thread` never finishes when the function raises `StopIteration`: the future
refuses the exception and the awaiting task waits forever. Every bridge of the library to a
worker thread goes through here.
"""
