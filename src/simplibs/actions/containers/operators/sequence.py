from typing import Any
from simplibs.types import tuple_not_empty
# Outers
from .._commons.as_action import as_action
from .._commons.container import container


async def _sequence_async(data, steps):
    """The async path of `sequence`."""

    # 1. The same steps as the sync path, awaited
    actions = [as_action(step) for step in steps]
    for action in actions:
        data = await action.acall(data)
    return data


def _check(self) -> None:
    """Turn the configured steps into actions, once; a wrong one fails here."""

    # 1. Store the actions, so no call has to convert them again
    self.steps = tuple(as_action(step) for step in self.steps)


def _is_async(self) -> bool:
    """True if any step is async."""

    # 1. The steps are actions already
    return any(step.is_async for step in self.steps)


@container(_async_func=_sequence_async, _check_init=_check, _is_async_getter=_is_async)
def sequence(
    data: Any,
    steps: tuple_not_empty,
) -> Any:
    """
    Chains any number of steps left to right, threading the output of each
    step into the next.

    Init Params:
        steps (tuple_not_empty[Action | Rule | Callable[[Any], Any]]): The steps to
            run in order. Must contain at least one step.

    Main Param:
        data (Any): The initial input fed to the first step.

    Output:
        Any: The final step's return value.

    For the self-flattening variant `Action.then`/`>>` actually builds under
    the hood, see `SequenceCompose` in `compose_class/`. Callable both
    synchronously (`sequence(steps=(...))(data)`) and asynchronously
    (`await sequence(steps=(...)).acall(data)`) — each step resolves to
    whichever calling convention fits it best.

    Example:
        >>> sequence(steps=(strip, upper))("  hello  ")
        'HELLO'
    """

    # 1. Resolve every step before the first one runs
    actions = [as_action(step) for step in steps]

    # 2. Feed the result of one step into the next
    for action in actions:
        data = action(data)

    return data


_DESIGN_NOTES = """
# sequence — n-ary sequential chaining

## Why a tuple parameter, not `*steps`
`create_action`'s `validate_param_kinds` rejects `VAR_POSITIONAL`
(`*args`) — a function with a variadic parameter cannot be wrapped by
`create_action`. `steps: tuple_not_empty` is the only compatible shape,
and it is meaningfully typeable (`IsTyping` handles `tuple` types
without trouble). Users still compose with `a >> b >> c` — this detail
only concerns the raw function's own call convention.

## Non-empty tuple contract via type annotation
Instead of manual `if not steps:` runtime checks inside the body, `sequence`
leverages `tuple_not_empty` from `simplibs.types`. Validation of empty step
tuples is delegated directly to the `@to_action` decorator layer.

## Relationship to SequenceCompose
This plain `sequence` container works correctly on its own but nests
when chained directly (`Sequence(steps=(a,)) >> b` would otherwise build
a `Sequence` holding another `Sequence` as one of its steps).
`SequenceCompose` (in `compose_class/`) is what `Action.then` actually
constructs, precisely to avoid that nesting. Construct `sequence`
directly only when you deliberately want a fixed, non-flattening group
of steps as a single unit.

## The Async Path
`_async_func` gives `create_action` a second implementation that becomes `acall`.
It mirrors the sync body and awaits each child's `.acall(...)`; the default bridge
of `Action.acall` would run everything in one worker thread and call the children
synchronously. A container that holds an async action refuses the sync call, whatever
the data is.

## Steps Are Stored as Actions
At construction the values are turned into actions and stored back, so a call converts
nothing, a wrong value fails early, and `.steps` reads the same however the object was
built. `is_async` is asked once, right after. Assigning to the attribute later is
not supported: neither the conversion nor `is_async` would be repeated.

## Why `SequenceCompose` needs no equivalent change of its own
`SequenceCompose` subclasses `sequence` and inherits `acall` through the
normal MRO, exactly the way it already inherits `act`/`__call__`/
`__init__`. `_sequence_acall` only ever reads `self.steps` — present on
both the plain container and the flattened `Compose` subclass alike —
so nothing about flattening (`compose()`) needs to know or care about
`acall` at all.
"""
