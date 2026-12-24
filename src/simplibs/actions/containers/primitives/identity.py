from typing import Any
# Outers
from ...creator import create_action


def identity(
    data: Any
) -> Any:

    # 1. Nothing to do
    return data


async def _identity_async(data):
    """The async path of `identity`, without a worker thread."""

    # 1. Nothing to do
    return data


# The async variant keeps the async path off the worker thread
identity = create_action(identity, _async_func=_identity_async, _log_exceptions=False)
"""
No-op — returns `data` unchanged.

Init Params:
    (none)

Main Param:
    data (Any): The value returned unchanged.

Output:
    Any: The same object passed in as `data`.

A named, explicit "do nothing" is more readable inside `branch`'s
`else_branch` / `fallback`'s `on_error` than `None`/omission, and is the
correct neutral element for `sequence`/`parallel` wherever an explicit
empty step is needed syntactically. Callable both synchronously
(`identity()(data)`) and asynchronously (`await identity().acall(data)`)
— the async path never touches a worker thread, since there is nothing
here to bridge.

Example:
    >>> identity()(42)
    42
"""


_DESIGN_NOTES = """
# identity — no-op

## Why a named function instead of "just don't use anything"
An explicit, named "do nothing" path is clearer than `None`/omission in
`branch`'s `else_branch` or `fallback`'s `on_error`, and is the correct
neutral element for `sequence`/`parallel` should a syntactically "empty"
step ever be required (both now fail fast on zero steps/branches — see
their own design notes).

## File name = class name = function name
The old hand-written version had `NoOp.py: class IdentityAction` — the
one place in the whole package where the file name and class name did
not match. The functional style unifies this automatically, since the
function's own name *is* the resulting action's name.

## Why There Is an Async Variant
The default bridge of `Action.acall` would be correct, but it would start a worker
thread for work that only returns a value.

"""
