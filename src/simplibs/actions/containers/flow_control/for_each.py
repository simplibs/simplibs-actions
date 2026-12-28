from typing import Any, Iterable
# Outers
from .._commons.as_action import as_action
from .._commons import gather_or_cancel
from .._commons.container import container
# Inners
from ._validations import raise_not_iterable


async def _for_each_async(data, action):
    """The async path of `for_each`; the items run concurrently."""

    # 1. The same steps as the sync path, awaited
    try:
        items = iter(data)
    except TypeError:
        raise_not_iterable(data)

    # Materialized outside the try, so a TypeError from the person's own
    # generator keeps its own message
    items = list(items)
    inner = as_action(action)
    return await gather_or_cancel([inner.acall(item) for item in items])


def _check(self) -> None:
    """Turn the configured steps into actions, once; a wrong one fails here."""

    # 1. Store the actions, so no call has to convert them again
    self.action = as_action(self.action)


def _is_async(self) -> bool:
    """True if the wrapped action is async."""

    # 1. The steps are actions already
    return self.action.is_async


@container(_async_func=_for_each_async, _check_init=_check, _is_async_getter=_is_async)
def for_each(
    data: Iterable,
    action: Any,
) -> list[Any]:
    """
    Applies `action` to every item of an iterable input.

    Init Params:
        action (Action | Rule | Callable[[Any], Any]): Runs once per item.

    Main Param:
        data (Iterable): The collection whose items are processed. A generator (or any
            other one-shot iterator) is accepted: the synchronous path reads it lazily,
            one item at a time; `acall` materializes it first.

    Output:
        list[Any]: One result per input item, in order.

    Callable both synchronously (`for_each(action=...)(items)`, items
    processed one after another) and asynchronously
    (`await for_each(action=...).acall(items)`, items processed
    CONCURRENTLY via `asyncio.gather`).

    Example:
        >>> for_each(action=double)([1, 2, 3])
        [2, 4, 6]
    """

    # 1. Only obtaining the iterator may report "not iterable"
    try:
        items = iter(data)
    except TypeError:
        raise_not_iterable(data)

    # 2. Apply the inner action to every item
    inner = as_action(action)
    return [inner(item) for item in items]


_DESIGN_NOTES = """
# for_each — apply an action to every item of an iterable

## Main parameter has a real data contract
Unlike most containers (where the main parameter is `Any`, because the
container itself doesn't care about the data's shape), `for_each` has a
genuine contract on `data` — it must be iterable. It is annotated as plain
`Iterable`, not `Iterable[Any]`: the plain form checks exactly that
(`isinstance(data, Iterable)`) and touches no item, so `create_action` gives
`for_each` its type check ahead of the `iter()` call without walking the data.

## Why not `Iterable[Any]`
`Iterable[Any]` constrains nothing about the items (they are `Any`), but its
decomposition still walks the whole value to check them — and walks it twice,
once in the generated `__call__` and once in `act`. For a generator that meant
the validation consumed it and the body received an exhausted iterator: the
result was silently `[]`. Since `simplibs-rules` 0.4.0 `Iterable[T]` rejects
one-shot iterators outright, which would make the synchronous path refuse the
very input `for_each` is designed to stream through (and disagree with `acall`,
which is not validated and accepts it). Plain `Iterable` keeps both paths
consistent: lists and other re-iterable containers are processed as before, a
generator reaches the body untouched and is read lazily, a non-iterable value is
rejected by the type check.

## The Async Path
`_async_func` gives `create_action` a second implementation that becomes `acall`.
It mirrors the sync body and awaits each child's `.acall(...)`; the default bridge
of `Action.acall` would run everything in one worker thread and call the children
synchronously. A container that holds an async action refuses the sync call, whatever
the data is.
`asyncio.gather` processes the items concurrently. The sync call is refused even
for an empty input.

## Steps Are Stored as Actions
At construction the value is turned into an action and stored back, so a call converts
nothing, a wrong value fails early, and `.action` reads the same however the object was
built. `is_async` is asked once, right after. Assigning to the attribute later is
not supported: neither the conversion nor `is_async` would be repeated.

## Why the Async Path Materializes the Data
The sync body streams through an iterator one item at a time. `gather` needs every
coroutine up front, so the async path reads the whole input first. Only `iter(data)`
stands in the `try`, so a `TypeError` raised inside a generator keeps its own text.

"""
