from collections.abc import Iterator
from typing import Any
# Outers
from ..._commons import is_usage_error
from .._commons import as_action, container, raise_one_shot_iterator, raise_empty_exceptions


async def _fallback_async(data, action, on_error, exceptions):
    """The async path of `fallback`."""

    # A one-shot iterator cannot be used twice
    if isinstance(data, Iterator):
        raise_one_shot_iterator("fallback", data)

    # 1. The same steps as the sync path, awaited
    primary = as_action(action)
    secondary = None if on_error is None else as_action(on_error)
    try:
        return await primary.acall(data)
    except exceptions as exc:
        if is_usage_error(exc):
            raise
        return data if secondary is None else await secondary.acall(data)


def _check(self) -> None:
    """Turn the configured steps into actions, once; a wrong one fails here."""

    # Catching nothing would silently switch the container off
    if self.exceptions == ():
        raise_empty_exceptions()

    # 1. Store the actions, so no call has to convert them again
    self.action = as_action(self.action)
    if self.on_error is not None:
        self.on_error = as_action(self.on_error)


def _is_async(self) -> bool:
    """True if any of the two actions is async."""

    # 1. The steps are actions already
    return self.action.is_async or (self.on_error is not None and self.on_error.is_async)


@container(_async_func=_fallback_async, _check_init=_check, _is_async_getter=_is_async)
def fallback(
    data: Any,
    action: Any,
    on_error: Any | None = None,
    exceptions: type[BaseException] | tuple[type[BaseException], ...] = Exception,
) -> Any:
    """
    Tries `action` over `data`; on failure either runs `on_error` or returns
    the original `data` unchanged.

    Init Params:
        action (Action | Rule | Callable[[Any], Any]): The primary action to
            attempt.
        on_error (Action | Rule | Callable[[Any], Any] | None): Runs instead
            of `action` if it raises. If omitted, `data` is returned unchanged
            on failure.
        exceptions (type[BaseException] | tuple[type[BaseException], ...]):
            Which exception types are caught. Defaults to `Exception` — narrow
            this whenever possible so real bugs inside `action` are not
            silently swallowed as "expected failure".

    Main Param:
        data (Any): The value passed to `action` (and to `on_error`, if used).

    Output:
        Any: `action`'s result on success; `on_error`'s result, or `data`
            unchanged, on failure.

    Merges what used to be two separate containers (`Try`/`Fallback`) into
    one: `on_error=None` behaves like the old `Try` without a catch action
    (returns `data`); `on_error=<action>` behaves like the old `Fallback`,
    now with an optional `exceptions` filter for both cases at once.
    Callable both synchronously (`fallback(action=..., ...)(data)`) and
    asynchronously (`await fallback(action=..., ...).acall(data)`).

    Example:
        >>> fallback(action=risky_parse, on_error=default_value)(raw_input)
    """

    # A one-shot iterator cannot be used twice
    if isinstance(data, Iterator):
        raise_one_shot_iterator("fallback", data)

    # 1. Resolve both actions first — a broken pipeline must not look like a failed step
    primary = as_action(action)
    secondary = None if on_error is None else as_action(on_error)

    # 2. Attempt to execute the primary action over data
    try:
        return primary(data)

    # 3. Catch specified exception types, but never a usage mistake
    except exceptions as exc:
        if is_usage_error(exc):
            raise

        # 3.1 Run the fallback action, or return the original data unchanged
        return data if secondary is None else secondary(data)


_DESIGN_NOTES = """
# fallback — merges Try + Fallback

## Why one function instead of two classes
`Try` and `Fallback` were two names for the same "attempt / do something
else on failure" idea. `Fallback` could not restrict which exception
types it caught (always `except Exception`, including programmer
errors); `Try` without a catch action returned the original data.
`fallback` unifies both, with an optional `exceptions` filter shared by
both use cases.

## `except exceptions` — deliberately broad default
The default `exceptions=Exception` catches almost anything, including
programmer errors inside `action`, not just expected failures. Kept as
the default for backward-compatible `Try` behavior, but callers should
narrow `exceptions` whenever possible (`exceptions=ValueError`, etc.) so
`fallback` doesn't hide real bugs under an "expected failure" label.

## No flattening needed for `|`
Unlike `parallel`, nesting `fallback` calls behaves identically whether
grouped as `(a | b) | c` or `a | (b | c)` — sequential try/except is
naturally associative regardless of nesting depth. No compose_class
counterpart exists for this reason; there is nothing broken to fix.

## The Async Path
`_async_func` gives `create_action` a second implementation that becomes `acall`.
It mirrors the sync body and awaits each child's `.acall(...)`; the default bridge
of `Action.acall` would run everything in one worker thread and call the children
synchronously. A container that holds an async action refuses the sync call, whatever
the data is.

## Steps Are Stored as Actions
At construction the values are turned into actions and stored back, so a call converts
nothing, a wrong value fails early, and `.action` reads the same however the object was
built. `is_async` is asked once, right after. Assigning to the attribute later is
not supported: neither the conversion nor `is_async` would be repeated.

"""
