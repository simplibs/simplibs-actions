import inspect
from typing import Any, Callable
# Outers
from ..._commons import is_async_callable, to_thread
from ..._validations import raise_async_action_requires_acall_error
from ...base_class import Action
from ..._validations import raise_action_class_not_instance
from .._commons.container import container


async def _lambda_action_async(data, func):
    """The async path of `lambda_action`."""

    # 1. A native async callable — await it directly, no thread hop
    if is_async_callable(func):
        return await func(data)

    # 2. A synchronous callable — bridge it via a worker thread
    result = await to_thread(func, data)
    return await result if inspect.isawaitable(result) else result


def _check(self) -> None:
    """Refuse a wrong configuration at construction."""

    # 1. Fail at construction, not at the first call
    # An Action class passed without parentheses. Not via as_action: that
    # would wrap a plain callable into another lambda_action, endlessly.
    if isinstance(self.func, type) and issubclass(self.func, Action):
        raise_action_class_not_instance(self.func)


def _is_async(self) -> bool:
    """True if the wrapped callable is async."""

    return is_async_callable(self.func)


@container(_async_func=_lambda_action_async, _check_init=_check, _is_async_getter=_is_async)
def lambda_action(
    data: Any,
    func: Callable[[Any], Any]
) -> Any:
    """
    Adapter that runs a raw, one-off callable as an Action.

    Init Params:
        func (Callable[[Any], Any]): Any single-argument callable — a plain
            function, or an `async def` coroutine function.

    Main Param:
        data (Any): Passed straight into `func`.

    Output:
        Any: `func`'s return value.

    This is `Action.resolve_action`'s last-resort branch for a callable that
    is neither an `Action` nor a `Rule` — typically an ad-hoc
    `lambda x: x.strip()` passed directly into `>>`/`resolve_action`, with no
    intent of being a named, independently documented action. Cheapest, no
    dynamic class synthesis needed for one-off use.

    If `func` is a coroutine function, execute this action via
    `await lambda_action(func=...).acall(data)`. Invoking synchronous `__call__`
    with an `async def` function will explicitly raise a diagnostic error
    instructing the caller to use `.acall()` instead.

    Example:
        >>> lambda_action(func=str.strip)("  hi  ")
        'hi'
    """

    # 1. Execute plain synchronous callable
    result = func(data)

    # 2. `lambda x: fetch(x)` is async without looking like it
    if inspect.isawaitable(result):
        if inspect.iscoroutine(result):
            result.close()
        raise_async_action_requires_acall_error(func)

    return result


def _repr(self) -> str:
    """Name the wrapped function, so a pipeline of raw functions stays readable."""

    name = getattr(self.func, "__name__", None)
    return f"lambda_action({name})" if name else "lambda_action"


lambda_action.__repr__ = _repr  # type: ignore[method-assign, assignment]


_DESIGN_NOTES = """
# lambda_action — adapter for a raw callable

## Why it stays separate even though `create_action` does "the same thing"
Not a duplicate of `create_action`'s general capability — it serves a
different purpose: it's the fallback branch `Action.resolve_action` uses
for a plain callable with no intention of being promoted into a named,
independently documented action. Cheapest, safest path for one-off use.

## Reflected operators and plain callables
`func & action`/`func | action`/`func >> action` work automatically
through this path (`resolve_action` -> `lambda_action`) with no special
interpretation needed — unlike `Rule` (where `guard` must invent a "gate"
meaning), `lambda_action` is a plain transformer, so it behaves exactly
like any other Action under `&`/`|`/`>>`.

## Why the Async Nature of `func` Is Asked per Instance
`func` is any callable, different on every instance, so `is_async` is decided at
construction from that instance's `func`. An async one makes the sync call refuse;
`acall` awaits it directly, while a sync one is bridged to a worker thread.

## Guard Against Un-Awaited Coroutines
An async `func` makes `is_async` True, so the generated `__call__` refuses it.
`lambda x: fetch(x)` does not look async; its result is checked in the body, the
coroutine is closed and the same card is raised.
"""
