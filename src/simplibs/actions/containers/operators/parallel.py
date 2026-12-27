from collections.abc import Iterator
from typing import Any
from simplibs.types import tuple_not_empty
# Outers
from .._commons import as_action, gather_or_cancel, container, raise_one_shot_iterator


async def _parallel_async(data, branches):
    """The async path of `parallel`; the branches run concurrently."""

    # A one-shot iterator cannot be used twice
    if len(branches) > 1 and isinstance(data, Iterator):
        raise_one_shot_iterator("parallel", data)

    # 1. The same steps as the sync path, awaited
    actions = [as_action(branch) for branch in branches]
    return tuple(await gather_or_cancel([action.acall(data) for action in actions]))


def _check(self) -> None:
    """Turn the configured steps into actions, once; a wrong one fails here."""

    # 1. Store the actions, so no call has to convert them again
    self.branches = tuple(as_action(branch) for branch in self.branches)


def _is_async(self) -> bool:
    """True if any branch is async."""

    # 1. The steps are actions already
    return any(branch.is_async for branch in self.branches)


@container(_async_func=_parallel_async, _check_init=_check, _is_async_getter=_is_async)
def parallel(
    data: Any,
    branches: tuple_not_empty,
) -> tuple[Any, ...]:
    """
    Runs N actions over the same `data`, returning a tuple of results.

    Init Params:
        branches (tuple_not_empty[Action | Rule | Callable[[Any], Any]]): The
            actions to run, in order. Must contain at least one branch.

    Main Param:
        data (Any): The value passed unchanged to every branch.

    Output:
        tuple[Any, ...]: One result per branch, in the same order as `branches`.

    For the self-flattening variant `Action.__and__`/`&` actually builds
    under the hood, see `ParallelCompose` in `compose_class/`. Callable both
    synchronously (`parallel(branches=(...))(data)`, branches run one after
    another) and asynchronously (`await parallel(branches=(...)).acall(data)`,
    branches run CONCURRENTLY via `asyncio.gather`).

    Example:
        >>> parallel(branches=(upper, lower))("Hi")
        ('HI', 'hi')
    """

    # A one-shot iterator cannot be used twice
    if len(branches) > 1 and isinstance(data, Iterator):
        raise_one_shot_iterator("parallel", data)

    # 1. Resolve every branch, then run them one after another over the same data
    actions = [as_action(branch) for branch in branches]
    return tuple(action(data) for action in actions)


_DESIGN_NOTES = """
# parallel — n-ary parallel run

## Why a tuple parameter, not `*branches`
Same reason as `sequence` — `create_action`'s `validate_param_kinds`
rejects `VAR_POSITIONAL`. `branches: tuple_not_empty[Any]` is compatible and
still meaningfully typeable.

## Non-empty tuple contract via type annotation
Instead of manual `if not branches:` runtime checks inside the body, `parallel`
leverages `tuple_not_empty[Any]` from `simplibs.types`. Validation of empty branch
tuples is delegated directly to the `@to_action` decorator layer.

## Relationship to ParallelCompose
This plain `parallel` container works correctly on its own, but nesting
it directly changes the *shape* of the result — `Parallel(branches=(a,)) & b`
without flattening would produce a tuple containing a tuple, not one
flat tuple. `ParallelCompose` (in `compose_class/`) is what
`Action.__and__` actually constructs, precisely to prevent that. Construct
`parallel` directly only when you deliberately want a fixed,
non-flattening group of branches as a single unit.

## The Async Path
`_async_func` gives `create_action` a second implementation that becomes `acall`.
It mirrors the sync body and awaits each child's `.acall(...)`; the default bridge
of `Action.acall` would run everything in one worker thread and call the children
synchronously. A container that holds an async action refuses the sync call, whatever
the data is.
`asyncio.gather` runs the branches concurrently, which the sync `&` cannot.

## Steps Are Stored as Actions
At construction the values are turned into actions and stored back, so a call converts
nothing, a wrong value fails early, and `.branches` reads the same however the object was
built. `is_async` is asked once, right after. Assigning to the attribute later is
not supported: neither the conversion nor `is_async` would be repeated.

## Why `ParallelCompose` needs no equivalent change of its own
Same as `SequenceCompose` — inherits `acall` through the normal MRO,
since `_parallel_acall` only ever reads `self.branches`, present
identically on both the plain container and its flattened subclass.
"""
