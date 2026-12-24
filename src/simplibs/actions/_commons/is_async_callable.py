import inspect
from functools import partial
from typing import Any


def is_async_callable(obj: Any) -> bool:
    """True if calling `obj` yields a coroutine that has to be awaited.

    Covers coroutine functions, `functools.partial` of them and objects whose
    class defines `async def __call__`.
    """

    # 1. Look through any partial application
    while isinstance(obj, partial):
        obj = obj.func

    # 2. A coroutine function or method
    if inspect.iscoroutinefunction(obj):
        return True

    # 3. A callable object with an async __call__
    return (
        callable(obj)
        and not isinstance(obj, type)
        and inspect.iscoroutinefunction(type(obj).__call__)
    )


_DESIGN_NOTES = """
# is_async_callable

## Purpose
One definition of "async" for the whole library.
"""
