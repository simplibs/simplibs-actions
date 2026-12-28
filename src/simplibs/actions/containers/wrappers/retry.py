from collections.abc import Iterator
from typing import Any, cast
# Outers
from ..._commons import is_usage_error
from .._commons import as_action, container, raise_one_shot_iterator, raise_empty_exceptions
# Inners
from ._validations import raise_invalid_attempts


async def _retry_async(data, action, attempts, exceptions):
    """The async path of `retry`."""

    # A one-shot iterator cannot be used twice
    if attempts > 1 and isinstance(data, Iterator):
        raise_one_shot_iterator("retry", data)

    # 1. The same steps as the sync path, awaited
    inner = as_action(action)
    last_exception: BaseException | None = None
    for _ in range(attempts):
        try:
            return await inner.acall(data)
        except exceptions as exc:
            if is_usage_error(exc):
                raise
            last_exception = exc
    raise cast(BaseException, last_exception)


def _check(self) -> None:
    """Turn the configured steps into actions, once; a wrong one fails here."""

    # Catching nothing would silently switch the container off
    if self.exceptions == ():
        raise_empty_exceptions()

    # 1. Store the actions, so no call has to convert them again
    self.action = as_action(self.action)
    
    # 2. At least one attempt has to be made
    if self.attempts < 1:
        raise_invalid_attempts(self.attempts)


def _is_async(self) -> bool:
    """True if the wrapped action is async."""

    # 1. The steps are actions already
    return self.action.is_async


@container(_async_func=_retry_async, _check_init=_check, _is_async_getter=_is_async)
def retry(
    data: Any,
    action: Any,
    attempts: int = 3,
    exceptions: type[BaseException] | tuple[type[BaseException], ...] = Exception,
) -> Any:
    """
    Retries `action` over `data` up to `attempts` times total on failure.

    Init Params:
        action (Action | Rule | Callable[[Any], Any]): The action to retry.
        attempts (int): Total number of attempts, not extra retries beyond
            the first (`attempts=3` means 3 tries total). Must be >= 1.
        exceptions (type[BaseException] | tuple[type[BaseException], ...]):
            Which exception types trigger a retry. Defaults to `Exception` —
            narrow this whenever possible so errors meant to fail immediately
            don't get silently retried.

    Main Param:
        data (Any): The value passed to `action` on every attempt.

    Output:
        Any: `action`'s result from the first successful attempt.

    Raises the last caught exception if every attempt fails. Callable both
    synchronously (`retry(action=...)(data)`) and asynchronously
    (`await retry(action=...).acall(data)`) — each attempt awaits `action`
    via its own `.acall(...)`.

    Example:
        >>> retry(action=flaky_call, attempts=5)(payload)
    """

    # A one-shot iterator cannot be used twice
    if attempts > 1 and isinstance(data, Iterator):
        raise_one_shot_iterator("retry", data)

    inner = as_action(action)
    last_exception: BaseException | None = None

    # 1. Repeatedly attempt execution up to `attempts` limit
    for _ in range(attempts):
        try:
            return inner(data)
        except exceptions as exc:
            # A usage mistake would only repeat itself
            if is_usage_error(exc):
                raise
            last_exception = exc

    # 2. Re-raise the last caught exception when all attempts are exhausted
    raise cast(BaseException, last_exception)


_DESIGN_NOTES = """
# retry — retries an action on failure

## `attempts < 1` guard
Delegates validation to `raise_invalid_attempts`. Without an early guard,
`attempts=0` means `range(0)` never runs, `last_exception` stays `None`,
and `raise last_exception` becomes `raise None` -> `TypeError: exceptions
must derive from BaseException` — a confusing secondary error instead of
a clear diagnostic. Re-run identically at the top of `_retry_acall`,
since it's a property of the per-call body, not of construction.

## `attempts`, not `retries`
`retries=3` reads as "3 retries on top of the first attempt", but the
real meaning was always "3 attempts total" — named accordingly.

## `exceptions` filter
Without it, `retry` would retry even on errors meant to fail immediately
(a programmer error inside `action`, not a transient/expected failure).
Default stays broad (`Exception`); narrow it whenever possible, same
consideration as `fallback`.

## The Async Path
`_async_func` gives `create_action` a second implementation that becomes `acall`.
It mirrors the sync body and awaits each child's `.acall(...)`; the default bridge
of `Action.acall` would run everything in one worker thread and call the children
synchronously. A container that holds an async action refuses the sync call, whatever
the data is.

## Steps Are Stored as Actions
At construction the value is turned into an action and stored back, so a call converts
nothing, a wrong value fails early, and `.action` reads the same however the object was
built. `is_async` is asked once, right after. Assigning to the attribute later is
not supported: neither the conversion nor `is_async` would be repeated.

"""
