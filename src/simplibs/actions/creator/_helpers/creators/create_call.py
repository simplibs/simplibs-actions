import inspect
from functools import partial
from typing import Any, Callable
from simplibs.sentinels import EMPTY
# Outers
from ...._commons import to_thread
from ...._validations import raise_async_action_requires_acall_error
# Inners
from ._tools import build_call_docstring


def create_call(
    main_param: inspect.Parameter,
    other_params: list[inspect.Parameter],
    return_annotation: Any,
    is_async: bool,
    has_async_variant: bool = False,
    is_dynamic: bool = False,
    exception: type[Exception] | tuple[type[Exception], ...] | None = None,
) -> tuple[Callable[..., Any], Callable[..., Any] | None]:
    """Generate `__call__` and, where the class needs its own, `acall`.

    Args:
        main_param: The parameter receiving the pipeline input.
        other_params: The parameters bound on the instance.
        return_annotation: The source function's return annotation.
        is_async: The source function is async, so `__call__` only raises.
        has_async_variant: A second, async implementation is available as `self._aact`.
        is_dynamic: Each instance knows in `self.is_async` whether it holds an async step.
        exception: The action owner's marker for the refusal of a sync call.

    Returns:
        `__call__` and `acall` (None when `Action.acall` is enough).
    """

    # 1. Prepare accumulators shared by both generated entry points
    namespace: dict[str, Any] = {"__name__": "simplibs.actions._generated", "_to_thread": partial(to_thread, exception=exception)}
    main_name = main_param.name
    call_param = main_name
    act_arguments = [f"{main_name}={main_name}"]

    # 2. Prepare the main parameter, keeping its annotation and default
    if main_param.annotation is not EMPTY:
        namespace["_main_annotation"] = main_param.annotation
        call_param += ": _main_annotation"
    has_default = main_param.default is not EMPTY
    if has_default:
        namespace["_main_default"] = main_param.default
        call_param += " = _main_default"

    # 3. Add the parameters already bound on the instance
    for param in other_params:
        act_arguments.append(f"{param.name}=self.{param.name}")

    # 4. Forward the validation bypass flag
    act_arguments.append("_validate_call=_validate_call")
    arguments = ", ".join(act_arguments)

    # 5. Prepare the return annotation
    call_return = ""
    if return_annotation is not EMPTY:
        namespace["_return_annotation"] = return_annotation
        call_return = " -> _return_annotation"

    # 6. Generate the shared docstring text once
    docstring = build_call_docstring(main_param, return_annotation)
    signature = f"(self, {call_param}, *, _validate_call: bool = True){call_return}:\n"

    def build(source: str, name: str, doc: str, extra: dict[str, Any] | None = None) -> Callable[..., Any]:
        scope = {**namespace, **(extra or {})}
        exec(source, scope)
        generated = scope[name]
        generated.__doc__ = doc
        return generated

    # 7. Synchronous entry point — an async source can only refuse it
    refuse = partial(raise_async_action_requires_acall_error, exception=exception)
    if is_async:
        call = build(
            f"def __call__{signature}    return _refuse(self)",
            "__call__",
            f"{docstring}\n\nRaises:\n    This action wraps an async source function — use `await acall(...)` instead.",
            {"_refuse": refuse},
        )
    elif is_dynamic:
        call = build(
            f"def __call__{signature}"
            f"    if self.is_async:\n        return _refuse(self)\n"
            f"    return self.act({arguments})",
            "__call__",
            docstring,
            {"_refuse": refuse},
        )
    else:
        call = build(f"def __call__{signature}    return self.act({arguments})", "__call__", docstring)

    # 8. Asynchronous entry point
    acall = None
    if is_async or has_async_variant:
        target = "act" if is_async else "_aact"
        acall = build(f"async def acall{signature}    return await self.{target}({arguments})", "acall", docstring)
    elif has_default or exception is not None:
        # Action.acall requires the argument and knows no marker, so both need their own bridge
        acall = build(
            f"async def acall{signature}"
            f"    return await _to_thread(self.__call__, {main_name}, _validate_call=_validate_call)",
            "acall",
            docstring,
        )

    return call, acall


_DESIGN_NOTES = """
# create_call — synthesizing __call__ (and acall, for async sources)

## Why __call__/acall only take `main_param`, never the other parameters
Those other parameters were already bound onto `self` by the generated
`__init__` at construction time. Both entry points read them back off
`self` and forward them into `self.act(...)` alongside `main_param`, so
the caller only ever has to supply the one value that actually changes
per invocation.

## `_validate_call` is forwarded here, not consumed
Both generated entry points accept `_validate_call` and pass it straight
through into `self.act(..., _validate_call=_validate_call)` — neither
decides anything with it itself. See `create_act.py`'s own design notes
for what happens to the flag once it arrives there.

## Why this is `__call__`, not `execute`
`Action.__call__` is the sole abstract entry point — for an Action, being
callable IS the whole point. Generating `__call__` directly here means a
`create_action`-built class satisfies `Action`'s contract with no extra
indirection.

## Why an async-sourced action's `__call__` raises, rather than returning a coroutine
`act` for an async source is itself `async def` (see `create_act.py`).
If `__call__` simply did `return self.act(...)`, calling `action(data)`
would silently hand back an un-awaited coroutine object instead of the
real result — no exception, just a value that compares unequal to
everything and eventually triggers a distant, confusing "coroutine was
never awaited" warning at garbage-collection time, far from the actual
mistake. Raising immediately, via the dedicated
`raise_async_action_requires_acall_error`, turns that into one clear
diagnostic exactly at the call site that got it wrong — the same
philosophy this whole ecosystem applies everywhere else a misuse is
detectable up front instead of left to surface confusingly downstream.

## Three Shapes of `__call__`
An async source always refuses. A container (`is_dynamic`) refuses when the instance
holds an async step, so the same call behaves the same whatever the data is and no
step runs before the refusal. Everything else calls `act`.

## One Namespace per Generated Function
Each function gets its own copy of the shared names. The copy carries `__name__` of
a `simplibs` module, so an error card skips the generated frame and points at the
caller.

## Where the generated docstring comes from
`build_call_docstring` (in `creators/_tools/`) does the actual work —
see its own design notes for why this docstring is authored fresh rather
than copied from `func`, unlike `act` (see `create_act.py`'s notes for
that contrast). For an async source, the same generated text is reused
for both `__call__` (with an appended note pointing at `acall`) and
`acall` itself — the parameter/return description is identical either
way; only the calling convention differs.
"""
