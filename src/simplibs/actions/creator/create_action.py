import inspect
from operator import attrgetter
from typing import Any, Callable, cast, overload, ParamSpec, Concatenate, TypeVar
from simplibs.validate import (
    validate_call,
    log_this,
    get_call_decorator_settings,
    unwrap_call_decorators,
)
# Outers
from ..base_class.Action import Action
from ..exceptions import SimplibsActionsError
from .._commons import is_async_callable
# Inners
from ._helpers.decorators import merge_exceptions, wrap_validated
from ._helpers.resolvers import (
    resolve_class_name,
    resolve_param,
)
from ._helpers.creators import (
    create_init_and_slots,
    create_call,
    create_act,
)
from ._validations import (
    validate_param_kinds,
    validate_param_names,
    raise_unresolvable_annotation,
    raise_unreadable_signature,
    raise_check_return_without_validations,
    validate_params_annotations,
    validate_return_annotations,
    raise_action_instance_error,
    raise_exception_without_effect,
    raise_empty_exception_tuple,
    raise_validate_call_without_validations,
    raise_async_generator,
    raise_option_on_action_class,
)
# Annotations
P = ParamSpec("P")
R = TypeVar("R")
DataT = TypeVar("DataT")


# ============================================================================
# Typing overloads — resolved at type-check time only, never executed.
# ============================================================================

@overload
def create_action(
    func: type[Action],
    *,
    main_param: str | None = None,
    use_validations: bool = True,
    use_logging: bool = True,
    class_name: str | None = None,
    check_return: bool = False,
    exception: type[Exception] | tuple[type[Exception], ...] | None = None,
    _validate_call: bool = True,
) -> type[Action]: ...


@overload
def create_action(
    func: Callable[Concatenate[DataT, P], R],
    *,
    main_param: str | None = None,
    use_validations: bool = True,
    use_logging: bool = True,
    class_name: str | None = None,
    check_return: bool = False,
    exception: type[Exception] | tuple[type[Exception], ...] | None = None,
    _validate_call: bool = True,
) -> Callable[P, Action]: ...


# ============================================================================
# Actual implementation
# ============================================================================

@validate_call(exception=SimplibsActionsError)
def create_action(
    func: Callable[..., Any],
    *,
    main_param: str | None = None,
    use_validations: bool = True,
    use_logging: bool = True,
    class_name: str | None = None,
    check_return: bool = False,
    exception: type[Exception] | tuple[type[Exception], ...] | None = None,
    _validate_call: bool = True,
    _async_func: Callable[..., Any] | None = None,
    _check_init: Callable[[Any], None] | None = None,
    _is_async_getter: Callable[[Any], bool] | None = None,
    _log_exceptions: bool = True,
) -> Any:
    """Dynamically build an Action subclass from an ordinary function.

    Args:
        func: The source function to wrap into an Action class. Its
            first parameter (or `main_param`, if given) becomes the
            Action's main pipeline input (`__call__`/`acall`); every
            other parameter becomes a constructor (`__init__`)
            parameter. If `func` is already an `Action` subclass, it is
            returned unchanged; if it is an `Action` instance, a
            diagnostic error is raised instead. If `func` already
            carries `@validate_call` and/or `@log_this` layers (in any
            order or depth), they are peeled off first — see the design
            notes below. If `func` is a native `async def`, the
            resulting class is async-native too — see the design notes
            for exactly what that changes.
        main_param: Name of the parameter to use as the main
            pipeline input. Defaults to `None`, meaning "the first
            parameter".
        use_validations: If `True`, requires `func` to be fully annotated
            (every parameter and the return value) and wraps
            `act`/`__init__`/`__call__` (and `acall`, for an async
            source) with `validate_call`; the resulting class also
            carries `_input_type`/`_output_type` introspection
            attributes. If `False`, no annotation is required and no
            validation is applied — a fast, low-friction path for
            prototypes.
        use_logging: If `True`, wraps `act` with `log_this` on top of
            `validate_call` (entry/exit/timing/exception logging).
            Records go to the logger of the module the source function
            lives in (`func.__module__`), and `log_this` shortens large
            arguments and results, so logging a list-returning action is
            safe. Pass `False` to turn logging off for this action.
        class_name: Explicit name for the generated class.
            Defaults to `func.__name__` converted from `snake_case` to
            `PascalCase`. Required for callables with no usable
            `__name__` (lambdas, `functools.partial`).
        check_return: Also validate what `func` returns against its return
            annotation. Needs `use_validations=True`.
        exception: An exception class, or a tuple of them, that the
            errors of the built action can also be caught as, typically the
            marker class of your library. It is added to every failed
            validation of its arguments, input and return value, and to the
            refusal of a sync call of an async action. The error keeps its
            own class and builtin. Errors raised by `func` itself are not
            changed.
        _validate_call: Internal bypass switch for the `@validate_call`
            decorator applied to `create_action` itself — not part of
            the function's own behavior.

    Returns:
        A new `Action` subclass whose instances are constructed with
        every parameter of `func` except the main one
        (`MyAction(other_param=...)`), and called with the main
        parameter alone — synchronously (`instance(main_value)`) for a
        `def` source, or via `await instance.acall(main_value)` for an
        `async def` source (whose synchronous `__call__` raises instead
        — see the design notes).

    Raises:
        ParamError: `func` cannot become an Action (unsupported or reserved
            parameters, missing or unsupported annotations, unreadable
            signature, no usable class name), or the options contradict
            each other.
        ValidationError: An argument of `create_action` has a wrong type.
            Like every `ParamError` here it is a `SimplibsActionsError`.
    """

    # 1. Pass an already-built Action class straight through
    if isinstance(func, type) and issubclass(func, Action):
        if exception is not None:
            raise_option_on_action_class("exception", exception)
        if check_return:
            raise_option_on_action_class("check_return", check_return)
        return func

    # 2. Reject an Action instance with a clear, dedicated diagnostic
    if isinstance(func, Action):
        raise_action_instance_error(func)

    # 2.1 Refuse an option that could never take effect
    if check_return and not use_validations:
        raise_check_return_without_validations()

    # 2.2 An empty tuple would mark nothing
    if exception == ():
        raise_empty_exception_tuple()

    # 3. Peel off any pre-existing @validate_call/@log_this layers
    _settings = get_call_decorator_settings(func)
    _func = unwrap_call_decorators(func)

    # 3.1 What the peeled layers asked for is applied to the new ones
    if _settings.validate_call is not None and not use_validations:
        raise_validate_call_without_validations()
    _validation = dict(_settings.validate_call or {})
    _exception = merge_exceptions(_validation.pop("exception", None), exception)
    _check_return = _validation.pop("check_return", False) or check_return
    _validation["exception"] = _exception

    # 3.2 An async generator has no result to await
    if inspect.isasyncgenfunction(_func):
        raise_async_generator(_func)

    # 4. Retrieve the signature and its parameters
    try:
        _signature = inspect.signature(_func, eval_str=True)
    except (NameError, AttributeError, SyntaxError) as error:
        raise_unresolvable_annotation(_func, error)
    except ValueError as error:
        raise_unreadable_signature(_func, error)
    _params = list(_signature.parameters.values())

    # 5. Reject unsupported parameter kinds
    validate_param_kinds(_params, _func)

    # 6. Prepare the data
    _class_name = resolve_class_name(_func, class_name)
    _main_param, _other_params = resolve_param(_params, main_param, _func)
    validate_param_names(_main_param, _other_params, _func)
    _return_annotation = _signature.return_annotation
    _is_async = is_async_callable(_func)

    # 6.1 Without validations only the refusal of a sync call can carry the marker
    if exception is not None and not use_validations and not (_is_async or _is_async_getter):
        raise_exception_without_effect(exception)

    # 7. Validate the received annotations, if requested
    if use_validations:
        validate_params_annotations(_params, _func)
        validate_return_annotations(_return_annotation, _func)

    # 8. Build the pieces of the class dict
    init, slots = create_init_and_slots(_other_params, _check_init, _is_async_getter)
    if _is_async_getter:
        slots += ("_holds_async",)
    call, acall = create_call(
        _main_param, _other_params, _return_annotation, _is_async, _async_func is not None,
        _is_async_getter is not None, _exception,
    )
    act = create_act(_main_param, _other_params, _return_annotation, _func)
    aact = None
    if _async_func is not None:
        aact = create_act(_main_param, _other_params, _return_annotation, _async_func)
        aact.__name__ = act.__name__
        aact.__qualname__ = act.__qualname__

    # 9. Name the generated methods after the class, so diagnostics say which action
    #    failed. Must stay BEFORE validate_call (step 10): functools.wraps copies
    #    __qualname__ at wrap time, and validate_call builds its error context from it.
    init.__qualname__ = f"{_class_name}.__init__"
    call.__qualname__ = f"{_class_name}.__call__"
    if acall is not None:
        acall.__qualname__ = f"{_class_name}.acall"

    # 10. Apply validation to the generated methods. A bridging acall of a sync
    #     source is left alone: the __call__ it delegates to already validates.
    if use_validations:
        init = wrap_validated(init, _validation)
        call = wrap_validated(call, _validation)
        if _is_async or aact is not None:
            acall = wrap_validated(cast(Callable[..., Any], acall), _validation)

    # 11. Wrap the act variants, sync and async, in exactly the same layers
    def wrap(target: Callable[..., Any]) -> staticmethod:
        if use_validations:
            target = wrap_validated(target, {**_validation, "check_return": _check_return})
        if use_logging:
            logging_options = _settings.log_this or {"log_exceptions": _log_exceptions}
            target = log_this(target, **logging_options)
        return staticmethod(target)

    # 12. Keep the module of the source, so logs and reprs name the right place
    _module = getattr(_func, "__module__", None) or __name__

    # 12.1 `repr` shows the name the author knows; a lambda only has the class name
    _source_name = getattr(_func, "__name__", "")
    _repr_name = class_name or (_source_name if _source_name.isidentifier() else _class_name)

    # 13. Assemble the class dict
    attrs: dict[str, Any] = {
        "__doc__": _func.__doc__,
        "__module__": _module,
        "__slots__": slots,
        "__init__": init,
        "__call__": call,
        "act": wrap(act),
        "is_async": property(attrgetter("_holds_async")) if _is_async_getter else _is_async,
        "_main_name": _main_param.name,
        "_repr_name": _repr_name,
    }
    if aact is not None:
        attrs["_aact"] = wrap(aact)

    # 14. Without an acall of its own the class inherits Action's to-thread bridge
    if acall is not None:
        attrs["acall"] = acall

    # 15. Add I/O type introspection attributes, only when validated
    if use_validations:
        attrs["_input_type"] = _main_param.annotation
        attrs["_output_type"] = _return_annotation

    # 16. Build the class
    # noinspection PyTypeChecker
    return type(
        _class_name,
        (Action,),
        attrs
    )


_DESIGN_NOTES = """
# create_action — synthesizing Action classes from functions

## Structure of the Factory
This function orchestrates; the work lies in separate files:
* `_helpers/resolvers/` — `resolve_param` and `resolve_class_name`.
* `_helpers/creators/` — `create_init_and_slots`, `create_call`, `create_act`, the
  `exec`-based generators, with their docstring builders in `_tools/`.
* `_validations/` — the checks of the source function and their cards.

## The two Action-input cases, and why they are handled differently
`func` already being an `Action` **class** is a legitimate, idempotent
case — returning it unchanged mirrors a common Python idiom
(`pathlib.Path(Path(x))` being a safe no-op).

`func` being an `Action` **instance** is different — its configuration is
already bound, so `raise_action_instance_error` turns that into a clear,
actionable error instead of silently misreading the instance's generated
`__call__` signature as fresh constructor configuration.

## Why step 3 is now a single call, not inline logic
The unwrap-until-stable loop previously lived directly in this function's
body. Moved to its own file (`resolvers/unwrap_log_this_and_validate_call.py`)
for two reasons: it keeps this function reading as a clean, linear
pipeline (each step is one clearly-named call), and it gives that logic
room for its own, deeper design notes (the interleaved-stacking argument
for why a fixed-point loop is needed, rather than one pass of each
unwrap function) without bloating this file's own notes with something
that isn't really about `create_action`'s own orchestration.

## `is_async` — Fixed per Class or per Instance
A plain source function decides it once for the whole class. A container passes
`_is_async_getter`; its answer is stored on the instance at construction, after the
steps have been turned into actions, and is read by `is_async` and by `__call__`.

## What Differs for an Async Source
* `act` is `async def` and awaits `__func__`.
* `__call__` exists, as `Action` requires, but raises.
* `acall` is generated; a sync source inherits the bridge of `Action.acall`.
* `use_validations` and `use_logging` apply to both paths alike.

## `_input_type`/`_output_type` — conditional on `use_validations`
These are only ever set inside the `if use_validations:` branch, after
`validate_params_annotations`/`validate_return_annotations` have already
guaranteed every annotation is real and supported. Unaffected by whether
the source is sync or async — the main parameter's annotation and the
return annotation mean the same thing either way.

## Logging — which logger, and what is written
`use_logging=True` wraps `act` with `log_this`, which logs through
`logging.getLogger(<module of the wrapped function>)`. `create_act` copies
the source function's `__module__` onto the generated `act` (an `exec`-built
function has none, and `log_this` would fall back to a logger named
`"unknown"`), so records appear under the module where the source function
lives and follow the application's own logging configuration. `log_this`
also shortens large arguments and results by default (see its own
`max_items`), which is why list-returning actions no longer need
`use_logging=False`. `use_logging=False` remains the switch for an action
that must not be logged at all (sensitive data, extremely frequent calls).

## Why the generated methods are named here, not inside their creators
`__init__`, `__call__` and `acall` are named `<ClassName>.<method>` in step 9. Left
alone, an exec-built function is called just `__call__`, so `validate_call`'s error
context reads `Function __call__()` — identical for every action in a pipeline, with
nothing to say which step received bad data. Only this function knows the class name
(`resolve_class_name`); `create_call`/`create_init_and_slots` work from parameters
alone, so naming happens here rather than widening their signatures.

`act` is deliberately different: `create_act` gives it `func`'s own name and module,
because `act` IS `func` in a thin coat (see its design notes), and `log_this` reads
its output from those. Two sources of truth, two places: `act` mirrors the function,
the entry points mirror the class.

Only `__qualname__` is set, never `__module__`: a module prefix would claim the class
lives where the source function does, which it does not.

## `exception=` — the Marker of the Action's Owner
The factory builds both this library's containers and the actions of other code, so the
marker follows the owner of the action, not the factory:
* the containers pass `SimplibsActionsError`;
* another library passes its own class;
* without `exception=` the validation errors of an action carry no marker.
The arguments of `create_action` itself are always marked `SimplibsActionsError`, by the
decorator above it. The value goes to every generated `validate_call` layer and to the
refusal of a sync call. A marker on a `@validate_call` of `func` is added to it.

## Settings of the Peeled Layers
Step 3 reads the settings of `@validate_call` and `@log_this` before it peels them off:
* `check` and `overrides` are cut to the parameters of each generated function, so an
  override runs at construction or call time and again in `act`;
* `check_return` is on when either side asks for it, and markers are joined;
* the `log_this` settings go to the one logging layer, around `act`; `use_logging=False`
  still turns logging off;
* `use_validations=False` with a `validate_call` layer is refused.

## Why `create_action` decorates itself with `@validate_call`
Dogfooding — `create_action`'s own parameters are exactly the kind of
plain, fully-typed parameters `validate_call` is meant to check.
`_validate_call` on `create_action` itself is the same bypass hook every
other `validate_call`-decorated function in this ecosystem carries.

## What this file deliberately leaves to containers themselves
`create_action` gives an async-sourced action's own `act`/`acall` a
correct, efficient async path. It does NOT — and structurally cannot —
make a container like `sequence`/`parallel`/`fallback` correctly await
its OWN child steps concurrently or without unnecessary thread hops;
that requires knowing what those containers actually do with their
children, which is bespoke per container. See `sequence.py`/
`parallel.py`/`fallback.py`'s own design notes for their hand-written
`acall` overrides, and `Action.py`'s design notes for why its own
default `acall` is deliberately not asked to handle that case either.
"""