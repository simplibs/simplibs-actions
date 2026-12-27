from collections.abc import Iterator
from typing import Any
# Outers
from .._commons import as_action, container, raise_one_shot_iterator


async def _tap_async(data, action):
    """The async path of `tap`."""

    # A one-shot iterator cannot be used twice
    if isinstance(data, Iterator):
        raise_one_shot_iterator("tap", data)

    # 1. The same steps as the sync path, awaited
    await as_action(action).acall(data)
    return data


def _check(self) -> None:
    """Turn the configured steps into actions, once; a wrong one fails here."""

    # 1. Store the actions, so no call has to convert them again
    self.action = as_action(self.action)


def _is_async(self) -> bool:
    """True if the wrapped action is async."""

    # 1. The steps are actions already
    return self.action.is_async


@container(_async_func=_tap_async, _check_init=_check, _is_async_getter=_is_async)
def tap(
    data: Any,
    action: Any,
) -> Any:
    """
    Runs `action` as a side effect over `data`, returns `data` unchanged.

    Init Params:
        action (Action | Rule | Callable[[Any], Any]): Runs for its side
            effect; its return value is discarded.

    Main Param:
        data (Any): The value observed by `action` and returned unchanged.

    Output:
        Any: The same `data`, unchanged.

    `data & action` (via `parallel`) would also run `action` alongside the
    original data, but returns a tuple `(data, action_result)` — the caller
    would have to pick the first element to get a clean "side effect, data
    unchanged" behavior. `tap` does this directly, as a named, readable
    intent. Callable both synchronously (`tap(action=...)(data)`) and
    asynchronously (`await tap(action=...).acall(data)`) — useful for a side
    effect that is itself I/O-bound (e.g. writing a log line to a file)
    without blocking the surrounding pipeline's event loop.

    Example:
        >>> tap(action=log_to_file)(record)
    """

    # A one-shot iterator cannot be used twice
    if isinstance(data, Iterator):
        raise_one_shot_iterator("tap", data)

    # 1. Execute action as a side effect, return the original data
    as_action(action)(data)
    return data


_DESIGN_NOTES = """
# tap — side effect without affecting data

## Why `tap`, not composing from `parallel`
`data & action` would also run `action` alongside the original data but
returns `(data, action_result)` — the caller must pick the first element
to get "side effect, data unchanged" behavior. `tap` does this directly
as a named, readable intent rather than a derivation from a more general
tool.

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
