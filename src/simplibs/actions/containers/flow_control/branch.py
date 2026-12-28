from typing import Any
# Outers
from .._commons.as_action import as_action
from .._commons.as_predicate import as_predicate
from .._commons.container import container


async def _branch_async(data, condition, then_branch, else_branch):
    """The async path of `branch`."""

    # 1. The same steps as the sync path, awaited
    predicate = as_predicate(condition)
    then_action = as_action(then_branch)
    else_action = None if else_branch is None else as_action(else_branch)
    if predicate(data):
        return await then_action.acall(data)
    return data if else_action is None else await else_action.acall(data)


def _check(self) -> None:
    """Turn the configured steps into actions, once; a wrong one fails here."""

    # 1. Store the actions, so no call has to convert them again
    as_predicate(self.condition)
    self.then_branch = as_action(self.then_branch)
    if self.else_branch is not None:
        self.else_branch = as_action(self.else_branch)


def _is_async(self) -> bool:
    """True if any of the branches is async."""

    # 1. The steps are actions already
    return self.then_branch.is_async or (self.else_branch is not None and self.else_branch.is_async)


@container(_async_func=_branch_async, _check_init=_check, _is_async_getter=_is_async)
def branch(
    data: Any,
    condition: Any,
    then_branch: Any,
    else_branch: Any | None = None,
) -> Any:
    """
    Soft conditional branching over `data`.

    Init Params:
        condition (Rule | Callable[[Any], bool]): Predicate deciding which
            branch runs.
        then_branch (Action | Rule | Callable[[Any], Any]): Runs when
            `condition` holds.
        else_branch (Action | Rule | Callable[[Any], Any] | None): Runs when
            `condition` fails. If omitted, `data` passes through unchanged.

    Main Param:
        data (Any): The value routed to one of the branches.

    Output:
        Any: Whatever the chosen branch returns, or `data` unchanged if
            `condition` fails and no `else_branch` was given.

    Unlike `guard`, a failing `condition` here is not an error — `branch`
    answers "which way should data go", `guard` answers "is data even
    allowed to continue". Two different roles, not an inconsistency between
    similarly-shaped containers. Callable both synchronously
    (`branch(...)(data)`) and asynchronously (`await branch(...).acall(data)`)
    — only the chosen branch is awaited, not the (always synchronous)
    predicate check.

    Example:
        >>> branch(condition=is_positive, then_branch=double, else_branch=zero)(5)
        10
    """

    # 1. Normalize the condition and both branches
    predicate = as_predicate(condition)
    then_action = as_action(then_branch)
    else_action = None if else_branch is None else as_action(else_branch)

    # 2. Route data; without an else branch it passes through unchanged
    if predicate(data):
        return then_action(data)
    return data if else_action is None else else_action(data)


_DESIGN_NOTES = """
# branch — soft conditional routing

## Why "soft" branching, not raising
`branch` without `else_branch` passes data through unchanged when
`condition` fails — deliberately different from `guard`, where failure
always means raising. `branch` answers "which way should data go",
`guard` answers "is data even allowed to continue" — two different
roles, not an inconsistency.

## Typing
`condition`/`then_branch`/`else_branch` are behavioral objects
(Rule/Action/Callable), not values — `Rule`/`validated_type` adds nothing
here; the check stays structural via `as_predicate`/`as_action`.

## The Async Path
`_async_func` gives `create_action` a second implementation that becomes `acall`.
It mirrors the sync body and awaits each child's `.acall(...)`; the default bridge
of `Action.acall` would run everything in one worker thread and call the children
synchronously. A container that holds an async action refuses the sync call, whatever
the data is.
Only the chosen branch is awaited; the predicate itself is always synchronous.

## Steps Are Stored as Actions
At construction the values are turned into actions and stored back, so a call converts
nothing, a wrong value fails early, and `.then_branch` reads the same however the object was
built. `is_async` is asked once, right after. Assigning to the attribute later is
not supported: neither the conversion nor `is_async` would be repeated.

"""
