# 🏗️ `creator` — Dynamically Building Action Classes from Functions

`create_action` is the engine underneath `@to_action` (see
[`README_DECORATOR.md`](README_DECORATOR.md)) and underneath every built-in container
in this library — `guard`, `sequence`, `fallback`, and nearly everything else in
[`README_CONTAINERS.md`](README_CONTAINERS.md) is a plain function turned into an
`Action` subclass by this exact function. It is deliberately thin: it orchestrates,
it does not implement. Each real piece of work lives in its own helper, documented
below in the order `create_action` actually calls them.

```python
from typing import Any, Callable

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
    # plus four internal hooks of the built-in containers (see README_CONTAINERS)
) -> Any:
    ...
```

---

## 🧭 Table of Contents

• Orchestrator  
  • [`create_action`](#create_action)  
• Resolvers  
  • [`resolve_param`](#resolve_param)  
  • [`resolve_class_name`](#resolve_class_name)  
• Creators  
  • [`create_init_and_slots`](#create_init_and_slots)  
  • [`create_call`](#create_call)  
  • [`create_act`](#create_act)  
• Creator helpers  
  • [`build_init_docstring`](#build_init_docstring)  
  • [`build_call_docstring`](#build_call_docstring)  
  • [`_describe_annotation`](#_describe_annotation)  
• Validations  
  • [`validate_param_kinds`](#validate_param_kinds)  
  • [`validate_param_names`](#validate_param_names)  
  • [`validate_params_annotations`](#validate_params_annotations)  
  • [`validate_return_annotations`](#validate_return_annotations)  
  • [`_verify_type_is_validatable`](#_verify_type_is_validatable)  
• Diagnostic raisers  
  • [`raise_action_instance_error`](#raise_action_instance_error)  
  • [`raise_no_parameters`](#raise_no_parameters)  
  • [`raise_main_param_not_found`](#raise_main_param_not_found)  
  • [Other diagnostic cards](#other-diagnostic-cards)

[⬅️ Back to main README](../README.md#-creating-actions)

---

### `create_action`

The public orchestrator. Given an ordinary function, builds and returns a new `Action`
subclass whose instances are constructed with every parameter of `func` except the
main one (`MyAction(other_param=...)`), and called with the main parameter alone
(`instance(main_value)`).

**Parameters:**

* `func` (*Callable[..., Any]*): The source function to wrap into an Action class.
  Its first parameter (or `main_param`, if given) becomes the Action's main pipeline
  input (`__call__`/`acall`); every other parameter becomes a constructor (`__init__`)
  parameter. If `func` is already an `Action` subclass, it is returned unchanged;
  if it is an `Action` instance, `raise_action_instance_error` is raised instead.
  If `func` already carries `@validate_call` and/or `@log_this` layers, their settings are
  read and the layers are rebuilt — see
  [Decorators on the source function](#decorators-on-the-source-function). If `func` is a native
  `async def`, the resulting class is async-native too.
* `main_param` (*str | None*): Name of the parameter to use as the main pipeline
  input. Defaults to `None`, meaning "the first parameter".
* `use_validations` (*bool*): If `True` (default), requires `func` to be fully
  annotated and wraps `act`/`__init__`/`__call__` (and `acall`, for an async source)
  with `validate_call`; the resulting class also carries `_input_type`/`_output_type`
  introspection attributes. If `False`, no annotation is required and no validation is
  applied — a fast, low-friction path for prototypes.
* `use_logging` (*bool*): If `True` (default), wraps `act` with `log_this` on top of
  `validate_call` (entry/exit/timing/exception logging). Records go to the logger of the
  module the source function lives in, and `log_this` shortens large arguments and results
  (so logging a list-returning action is safe). `False` turns logging off for this action.
* `class_name` (*str | None*): Explicit name for the generated class. Defaults to
  `func.__name__` converted from `snake_case` to `PascalCase`. Required for callables
  with no usable `__name__` (lambdas, `functools.partial`).
* `check_return` (*bool*): Also validate what `func` returns against its return annotation.
  Needs `use_validations=True`. Defaults to `False`.
* `exception` (*type[Exception] | tuple[type[Exception], ...] | None*): Classes the errors
  of the built action can also be caught as — see [Marking errors](#marking-errors-with-exception).
* `_validate_call` (*bool*): Internal bypass switch for the `@validate_call` decorator
  applied to `create_action` itself.

**Returns:**

* `type[Action]`: A new `Action` subclass whose instances are constructed with every
  parameter of `func` except the main one (`MyAction(other_param=...)`), and called
  with the main parameter alone — synchronously (`instance(main_value)`) for a `def`
  source, or via `await instance.acall(main_value)` for an `async def` source.

**Raises:**

* `ParamError`: `func` cannot become an Action (unsupported or reserved parameters,
  missing or unsupported annotations, unreadable signature, no usable class name), or the
  options contradict each other. Each of these is also a `SimplibsActionsError`.
* `ValidationError`: an argument of `create_action` itself has a wrong type. It is a
  `SimplibsActionsError` too.

**Example usage:**

```python
from simplibs.actions import create_action

def greet(data: dict, prefix: str = "Hi") -> str:
    return f"{prefix}, {data['name']}!"

Greet = create_action(greet)
Greet(prefix="Hello")({"name": "Ann"})   # -> "Hello, Ann!"
```

#### Limits

* An async generator is refused: an action returns one value.
* Actions cannot be pickled, because their classes are built at run time. `copy` works. For
  `multiprocessing`, build the action inside the worker process.

#### Decorators on the source function

```python
from simplibs.actions import to_action
from simplibs.validate import validate_call, log_this

@to_action
@log_this(exclude=("password",))
@validate_call(overrides={"attempts": lambda value: value > 0})
def login(user: str, password: str = "", attempts: int = 1) -> str:
    return user

login(password="secret")("ann")   # -> "ann", the password is not logged
```

| Setting | What happens |
|---|---|
| `check`, `overrides` | Applied to the constructor, the input and `act`, each for its own parameters. An override therefore runs twice, so keep it free of side effects. |
| `materialize_iterators` | Applied where there is an `Iterable[T]` parameter. |
| `check_return` | On when the decorator or `create_action` asks for it. |
| `exception` | Joined with `exception=` of `create_action`. |
| Every `log_this` option | Used for the logging around `act`. `use_logging=False` turns logging off. |

`use_validations=False` on a function with `@validate_call` is refused. A decorator of your own
between them and the function is a boundary: layers under it stay as they are.

`exclude` masks the records of the action itself. A container around it, such as `sequence`
(also built by `>>`), logs its own input at `DEBUG`. Do not enable `DEBUG` for
`simplibs.actions` where the pipeline input is secret.

#### Marking errors with `exception=`

A library that builds its own actions passes its marker class, and its users catch the
errors of those actions under the library's name:

```python
from simplibs.actions import to_action

class MyLibraryError(Exception):
    """Marks the errors of my library."""

@to_action(exception=MyLibraryError)
def repeat(text: str, times: int = 2) -> str:
    return text * times

try:
    repeat()(5)
except MyLibraryError as error:
    print(error.error_name)   # RULES_IS_INSTANCE_ERROR
```

| Failure | Caught as |
|---|---|
| Wrong argument of `create_action` / `to_action` | `SimplibsActionsError` |
| Wrong argument of a built-in container | `SimplibsActionsError` |
| Wrong constructor argument, input or return value of an action with `exception=` | your classes |
| Sync call of an async action with `exception=` | your classes and `SimplibsActionsError` |
| Wrong argument, input or return value of an action without `exception=` | no marker |

* The error keeps its own class and builtin; the marker is added to them.
* Exceptions raised by your function are not changed. Mark them where you raise them.
* A custom `Rule` that raises a plain exception (not a card) passes through unchanged.
* A marker on a `@validate_call` of the function is added to the one given here.
* A container that calls your async action synchronously refuses in its own name, with
  `SimplibsActionsError` only.
* An `Action` subclass given as `func` is returned as it is, so `exception=` and
  `check_return=True` are refused.
* `exception=()` is refused, and so is `exception=` for a sync source with
  `use_validations=False`, because it could never be used.

**Under the hood** *(the orchestration steps, each delegated to its own helper below)*:

```python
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
```

**Why the generated methods are named here, not inside their creators:** `__init__`,
`__call__` and `acall` get `<ClassName>.<method>` as `__qualname__` in step 9. Left alone,
an `exec`-built function is called just `__call__`, so `validate_call`'s error context reads
`Function __call__()` — identical for every action in a pipeline, with nothing to say which
step received bad data. Only `create_action` knows the class name; `create_call` and
`create_init_and_slots` work from parameters alone, so the naming happens here rather than
widening their signatures. `act` is deliberately different: `create_act` gives it `func`'s own
name and module, because `act` is `func` in a thin coat. Only `__qualname__` is set, never
`__module__` — a module prefix would claim the class lives where the source function does.

**Why `create_action` carries `@validate_call` itself:** nothing else checks its own
arguments. Without it, `create_action(42)` fails with a raw `TypeError` from
`inspect.signature` and `use_logging="no"` is silently treated as truthy; with it, both are
structured `ValidationError` cards, marked `SimplibsActionsError`. `_validate_call=False` bypasses that check.

[▲ Back to top](#-table-of-contents)

---

## Resolvers

### `resolve_param`

Splits `func`'s parameters into the one main pipeline input and everything else —
the single place that decision gets made, so `create_action` itself never has to
reason about "which parameter is main" more than once.

**Parameters:**

* `params` (*list[inspect.Parameter]*): `func`'s full parameter list.
* `main_name` (*str | None*): The name to treat as main; `None` means "the first
  parameter" (the fast path — a plain slice, no loop needed).
* `func` (*Callable*): Used only for diagnostic messages.

**Returns:**

* `tuple[inspect.Parameter, list[inspect.Parameter]]`: `(main_param, other_params)`.

**Raises:**

* `raise_no_parameters` if `params` is empty.
* `raise_main_param_not_found` if `main_name` was given but matches nothing.

**Under the hood:**

```python
def resolve_param(
    params: list[inspect.Parameter],
    main_name: str | None,
    func: Callable,
) -> tuple[inspect.Parameter, list[inspect.Parameter]]:
    # 1. Ensure at least one parameter is defined on the function
    if not params:
        raise_no_parameters(func)

    # 2. Default resolution: use the first positional parameter as main
    if main_name is None:
        return params[0], params[1:]

    # 3. Initialize parameter mapping containers
    main_param = None
    other_params = []

    # 4. Separate the main parameter (matching main_name) from the rest
    for param in params:
        if param.name == main_name:
            main_param = param
        else:
            other_params.append(param)

    # 5. Verify that the requested main parameter name was actually found
    if main_param is None:
        raise_main_param_not_found(main_name, func)

    # 6. Return the resolved main parameter and the remaining ones
    # noinspection PyTypeChecker
    return main_param, other_params
```

[▲ Back to top](#-table-of-contents)

---

### `resolve_class_name`

Determines the generated class's name — `func.__name__` converted `snake_case` ->
`PascalCase`, unless `class_name` is given explicitly.

**Parameters:**

* `func` (*Callable[..., Any]*): The source function.
* `class_name` (*str | None*): An explicit override.

**Returns:**

* `str`: The resolved class name.

**Why `class_name` exists at all:** it breaks down for anything without a meaningful
`__name__` — a lambda's `__name__` is the literal string `"<lambda>"` (not even valid
syntax as a class name), and `functools.partial` has no `__name__` at all.
`class_name` isn't a convenience for those cases — it's the only way `create_action`
can be used with them.

**Under the hood:**

```python
def resolve_class_name(
    func: Callable[..., Any],
    class_name: str | None,
) -> str:
    # 1. Use the override class name if explicitly provided
    name = class_name

    # 2. Otherwise derive a PascalCase name from the snake_case function name
    if name is None:
        name = "".join(
            part.capitalize()
            for part in getattr(func, "__name__", "").split("_")
        )

    # 3. A lambda, a partial or a callable object yields no usable name
    if not name.isidentifier():
        raise_invalid_class_name(name)

    return name
```

[▲ Back to top](#-table-of-contents)

---

## Creators

Each function below builds one real member of the generated class via `exec`-based
codegen — the same technique `dataclasses` uses to synthesize `__init__`. Every generated
function is told that it belongs to a module of `simplibs`, so an error card skips its frame
and points at the line of the caller. `act` and
`__init__` take their parameters **keyword-only** (after a bare `*`): they are never
called positionally anywhere in this architecture, and keyword-only avoids a
`SyntaxError` whenever a parameter with a default ends up ahead of one without (e.g.
when `main_param` is picked from the middle of `func`'s own signature). `__call__`
takes the main parameter positionally and only `_validate_call` keyword-only.

`EMPTY` in the snippets below is the shared sentinel from `simplibs.sentinels` meaning
"no annotation / no default given" — it keeps those two cases apart from a real `None`.

### `create_init_and_slots`

Synthesizes `__init__` with a real signature matching the "other" parameters, plus the
matching `__slots__` tuple.

**Parameters:**

* `params` (*list[inspect.Parameter]*): The non-main parameters — everything the
  generated constructor should accept.
* `check_init` (*Callable | None*): Runs at the end of `__init__`; checks the stored
  configuration and may normalize it (the containers turn their steps into actions here).
* `is_async_getter` (*Callable | None*): Asked once, after `check_init`, whether this
  instance holds an async step. The answer is what `is_async` returns.

**Returns:**

* `tuple[Callable, tuple[str, ...]]`: `(init, slots)`.

**Under the hood:**

```python
def create_init_and_slots(
    params: list[inspect.Parameter],
    check_init: Callable[[Any], None] | None = None,
    is_async_getter: Callable[[Any], bool] | None = None,
) -> tuple[Callable, tuple[str, ...]]:
    # 1. Prepare accumulators
    namespace: dict[str, Any] = {"__name__": "simplibs.actions._generated"}
    params_entry: list[str] = ["self"]
    if params:
        params_entry.append("*")
    slot_names: list[str] = []
    assignments: list[str] = []

    # 2. Walk through the parameters
    for index, param in enumerate(params):
        # 2.1 Prepare working variables
        param_name = param.name
        param_entry = param_name

        # 2.2 Add the annotation to the exec namespace, if present
        if param.annotation is not EMPTY:
            annotation_name = f"_annotation_{index}"
            namespace[annotation_name] = param.annotation
            param_entry += f": {annotation_name}"

        # 2.3 Add the default value to the exec namespace, if present
        if param.default is not EMPTY:
            default_name = f"_default_{index}"
            namespace[default_name] = param.default
            param_entry += f" = {default_name}"

        # 2.4 Record the parameter across all three accumulators
        params_entry.append(param_entry)
        slot_names.append(param_name)
        assignments.append(f"    self.{param_name} = {param_name}")

    # 2.5 Let the class check its own configuration once it is stored
    if check_init is not None:
        namespace["_check_init"] = check_init
        assignments.append("    _check_init(self)")
    # 2.6 Ask once, after the steps are resolved, whether any of them is async
    if is_async_getter is not None:
        namespace["_is_async_getter"] = is_async_getter
        assignments.append("    self._holds_async = _is_async_getter(self)")

    # 3. Build the source text
    source = (
        f"def __init__({', '.join(params_entry)}):\n"
        + ("\n".join(assignments) or "    pass")
    )

    # 4. Compile the function
    exec(source, namespace)
    generated_init = namespace["__init__"]

    # 5. Attach a generated docstring listing each configuration parameter
    generated_init.__doc__ = build_init_docstring(params)

    # 6. Return the generated objects
    return generated_init, tuple(slot_names)
```

> The `("\n".join(assignments) or "    pass")` fallback guarantees the generated body
> is always syntactically valid — without it, a parameterless action (e.g.
> `identity`) would synthesize a body with nothing indented underneath, an
> `IndentationError` at `exec` time.

[▲ Back to top](#-table-of-contents)

---

### `create_call`

Synthesizes `__call__` — and, for an async-sourced action, `acall` too.

**Parameters:**

* `main_param` (*inspect.Parameter*): The parameter that becomes the sole real argument
  (besides `self`) on both generated entry points.
* `other_params` (*list[inspect.Parameter]*): Read off `self` (already bound there by
  `__init__`) and forwarded into `self.act(...)`.
* `return_annotation` (*Any*): Used to annotate both generated methods' return type
  and docstring.
* `is_async` (*bool*): Whether `act` is a native `async def`. Determines entry point
  generation and `__call__` behavior.
* `has_async_variant` (*bool*): A second, async implementation exists, so `acall` is
  generated for it.
* `is_dynamic` (*bool*): Each instance knows in `self.is_async` whether it holds an async
  step; if it does, `__call__` refuses.
* `exception` (*type[Exception] | tuple[type[Exception], ...] | None*): The action owner's
  marker, added to the refusal of a sync call.

**Returns:**

* `tuple[Callable[..., Any], Callable[..., Any] | None]`: A `(call, acall)` tuple.
  For synchronous sources (`is_async=False`), `acall` is `None`. For async sources
  (`is_async=True`), `call` raises a `ParamError` (`ACTIONS_CALL_REQUIRES_ACALL_ERROR`)
  immediately, and `acall` is the generated coroutine function. A container that holds an
  async step refuses the sync call in the same way, before any step runs.

**Under the hood:**

```python
def create_call(
    main_param: inspect.Parameter,
    other_params: list[inspect.Parameter],
    return_annotation: Any,
    is_async: bool,
    has_async_variant: bool = False,
    is_dynamic: bool = False,
    exception: type[Exception] | tuple[type[Exception], ...] | None = None,
) -> tuple[Callable[..., Any], Callable[..., Any] | None]:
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
```

> `create_call` generates `__call__` directly, so the class satisfies `Action`'s 
> abstract contract with no extra indirection.

[▲ Back to top](#-table-of-contents)

---

### `create_act`

Synthesizes `act` — a thin wrapper carrying `func`'s **own real signature**, plus one
added keyword-only `_validate_call: bool = True` parameter that's accepted and
silently dropped, never forwarded into `func` itself. `func` never sees
`_validate_call` — it's the caller's own business logic, understood with no knowledge
of the validation bypass mechanism.

**Parameters:**

* `main_param` (*inspect.Parameter*): `func`'s main parameter.
* `other_params` (*list[inspect.Parameter]*): `func`'s remaining parameters.
* `return_annotation` (*Any*): `func`'s return annotation.
* `func` (*Callable[..., Any]*): The source function `act` ultimately calls.

**Returns:**

* `Callable[..., Any]`: A real function with `func`'s exact parameter names,
  annotations, docstring, `__name__`, `__module__`, and defaults, plus the one added bypass
  parameter. If `func` is a native `async def`, `act` is generated as `async def` too.

**Under the hood:**

```python
def create_act(
    main_param: inspect.Parameter,
    other_params: list[inspect.Parameter],
    return_annotation: Any,
    func: Callable[..., Any],
) -> Callable[..., Any]:
    # 1. Prepare accumulators
    namespace: dict[str, Any] = {"__name__": "simplibs.actions._generated", "__func__": func}
    all_params = [main_param, *other_params]
    params_entry: list[str] = []
    call_args: list[str] = []

    # 2. Walk through the parameters
    for index, param in enumerate(all_params):
        # 2.1 Prepare working variables
        param_name = param.name
        param_entry = param_name

        # 2.2 Add the annotation to the exec namespace, if present
        if param.annotation is not EMPTY:
            annotation_name = f"_annotation_{index}"
            namespace[annotation_name] = param.annotation
            param_entry += f": {annotation_name}"

        # 2.3 Add the default value to the exec namespace, if present
        if param.default is not EMPTY:
            default_name = f"_default_{index}"
            namespace[default_name] = param.default
            param_entry += f" = {default_name}"

        # 2.4 Record the parameter across both accumulators
        params_entry.append(param_entry)
        call_args.append(f"{param_name}={param_name}")

    # 3. Prepare the return annotation
    return_src = ""
    if return_annotation is not EMPTY:
        namespace["_return_annotation"] = return_annotation
        return_src = " -> _return_annotation"

    # 4. Detect whether func is a native coroutine function — determines
    #    `def` vs `async def`, and whether calling __func__ needs `await`.
    is_async = is_async_callable(func)
    def_keyword = "async def" if is_async else "def"
    call_prefix = "await " if is_async else ""

    # 5. Build the source text
    source = (
        f"{def_keyword} act(*, {', '.join(params_entry)}, _validate_call: bool = True)"
        f"{return_src}:\n"
        f"    return {call_prefix}__func__({', '.join(call_args)})"
    )

    # 6. Compile the function
    exec(source, namespace)
    generated_act = namespace["act"]

    # 7. Carry the source function's own docstring over onto act — act is
    #    just func wearing a thin validation/logging coat, so func's own
    #    documentation is the most accurate description available.
    generated_act.__doc__ = func.__doc__

    # 8. Carry the source function's own __name__ over onto act too —
    #    see design notes for why this matters and why "act" itself
    #    never appears here. A callable without a __name__ (functools.partial)
    #    keeps the generated name instead of failing.
    func_name = getattr(func, "__name__", None)
    if func_name:
        generated_act.__name__ = func_name
        generated_act.__qualname__ = func_name

    # 9. Carry the source function's own __module__ over onto act as well —
    #    exec leaves it None, see design notes for what depends on it.
    generated_act.__module__ = getattr(func, "__module__", None)

    # 10. Return the generated object
    return generated_act
```

**Why `act.__name__`/`__qualname__` are `func.__name__`, never `"act"`:** without
this, every generated `act` — regardless of which source function it wraps — would
report the literal name `"act"` in `inspect.signature()`, `repr()`, and tracebacks. A
stack trace through a `guard`, a `retry`, and a `sequence` would show three frames all
named `act`, with nothing to distinguish which action actually raised. This also
makes `log_this`'s own output correctly say `guard(...)`/`retry(...)` instead of
`act(...)` for every generated action, since `log_this` derives its logger name and
call-repr from the function it wraps.

This naming is specific to `act`. The generated `__init__`, `__call__` and `acall` are named
after the *class* instead (see `create_action`, step 9).

**Why `act.__module__` is `func.__module__`:** a function built by `exec` has no module
(`__module__` is `None`), and `log_this` takes its logger from it — it would fall back to a
logger literally named `"unknown"`, so every generated action would log where no application
configures anything. Carrying the source function's module makes the records appear under the
module where the function lives.

**A source callable without a `__name__`** (e.g. `functools.partial`, used with `class_name`)
keeps the generated name `"act"` instead of failing.

[▲ Back to top](#-table-of-contents)

---

## Creator helpers

### `build_init_docstring`

Authors a fresh docstring for the generated `__init__`, listing every configuration
parameter with its type when known.

**Parameters:**

* `params` (*list[inspect.Parameter]*): The constructor's own parameters.

**Returns:**

* `str`: `"No additional configuration parameters."` if `params` is empty; otherwise
  an `Args:`-style listing, one line per parameter.

[▲ Back to top](#-table-of-contents)

---

### `build_call_docstring`

Authors a fresh docstring for the generated `__call__`, describing its one parameter
and return type.

**Parameters:**

* `main_param` (*inspect.Parameter*): `__call__`'s only real parameter.
* `return_annotation` (*Any*): `EMPTY` omits the `Returns:` section entirely.

**Returns:**

* `str`: A short docstring naming the parameter's type and, if known, the return type.

> Unlike `act` (whose docstring is `func.__doc__`, verbatim — see `create_act`'s own
> notes), `__call__` and `__init__`'s docstrings are authored fresh here, because
> *their* signatures genuinely differ from `func`'s own.

[▲ Back to top](#-table-of-contents)

---

### `_describe_annotation`

Best-effort human-readable naming of a raw annotation, shared by both docstring
builders above.

**Parameters:**

* `annotation` (*Any*): A raw annotation value, possibly `EMPTY`.

**Returns:**

* `str | None`: `None` for `EMPTY`; `annotation.__name__` for a plain type (`int` ->
  `"int"`); `str(annotation)` for a `X | Y` union and for anything without `__name__`.

[▲ Back to top](#-table-of-contents)

---

## Validations

### `validate_param_kinds`

Rejects unsupported parameter kinds before anything else runs — positional-only
(before `/`), `*args`, and `**kwargs` are all incompatible with the fixed
main-param/other-params split this architecture relies on.

**Parameters:**

* `params` (*list[inspect.Parameter]*): The full parameter list to check.
* `func` (*Callable[..., Any]*): Used only for diagnostic messages.

**Raises:**

* A structured `ParamError` (`ACTIONS_CREATOR_UNSUPPORTED_PARAM_KIND_ERROR`, wrapping `TypeError`) naming the
  first offending parameter.

[▲ Back to top](#-table-of-contents)

---

### `validate_params_annotations`

Requires every parameter to carry an explicit, validatable type annotation. Only
called when `use_validations=True`.

**Parameters:**

* `params` (*list[inspect.Parameter]*): The parameters to check.
* `func` (*Callable[..., Any]*): Used only for diagnostic messages.

**Raises:**

* A structured `ParamError` (`ACTIONS_CREATOR_MISSING_PARAM_ANNOTATION_ERROR`, wrapping `TypeError`) if any
  parameter has no annotation at all.
* Whatever `_verify_type_is_validatable` raises, for any annotation present but
  unsupported.

[▲ Back to top](#-table-of-contents)

---

### `validate_return_annotations`

The return-value counterpart to `validate_params_annotations`.

**Parameters:**

* `return_annotation` (*Any*): `func`'s return annotation.
* `func` (*Callable[..., Any]*): Used only for diagnostic messages.

**Raises:**

* A structured `ParamError` (`ACTIONS_CREATOR_MISSING_RETURN_ANNOTATION_ERROR`, wrapping `TypeError`) if
  there's no return annotation at all.
* Whatever `_verify_type_is_validatable` raises, if the return annotation is present
  but unsupported.

[▲ Back to top](#-table-of-contents)

---

### `_verify_type_is_validatable`

Shared final check behind both annotation validators above: confirms an annotation
can actually be decomposed by `simplibs-rules`' own typing engine, not just that it
exists.

**Parameters:**

* `annotated_type` (*Any*): The annotation to check.
* `func` (*Callable[..., Any]*): Used only for diagnostic messages.
* `param_name` (*str | None*): The parameter's name, for labeling; `None` means "this
  is the return annotation".

**Raises:**

* A structured `ParamError` (`ACTIONS_CREATOR_UNSUPPORTED_ANNOTATION_ERROR`, wrapping `TypeError`) if
  `simplibs.rules.is_supported_annotation(annotated_type)` returns `False`.

[▲ Back to top](#-table-of-contents)

---

### `validate_param_names`

Refuses parameter names the generated class needs for itself (`self`, `act`, `acall`,
`is_async`, `resolve_action`, `then`, and configuration names starting with `_`).

**Raises:**

* A structured `ParamError` (`ACTIONS_CREATOR_RESERVED_PARAM_NAME_ERROR`, wrapping
  `ValueError`).

[▲ Back to top](#-table-of-contents)

---

## Diagnostic raisers

Three small, single-purpose functions — each raises exactly one structured
`ParamError`, called from exactly the one place named below. Kept separate rather than
inlined so every failure path in `create_action`'s pipeline has its own clearly named,
independently readable diagnostic.

### `raise_action_instance_error`

Called by `create_action` (step 2) when `func` is an already-instantiated `Action`.
`error_name="ACTIONS_CREATOR_INSTANCE_NOT_ALLOWED_ERROR"`, wraps `TypeError`.

### `raise_no_parameters`

Called by `resolve_param` when `func` has no parameters at all.
`error_name="ACTIONS_CREATOR_NO_PARAMETERS_ERROR"`, wraps `TypeError`.

### `raise_main_param_not_found`

Called by `resolve_param` when an explicit `main_param` name matches nothing in
`func`'s signature. `error_name="ACTIONS_CREATOR_MAIN_PARAM_NOT_FOUND_ERROR"`, wraps `ValueError`.

[▲ Back to top](#-table-of-contents)

---

### Other diagnostic cards

| Function | Error name | Wraps | Raised when |
|---|---|---|---|
| `raise_check_return_without_validations` | `ACTIONS_CREATOR_CHECK_RETURN_WITHOUT_VALIDATIONS_ERROR` | `ValueError` | `check_return=True` with `use_validations=False` |
| `raise_validate_call_without_validations` | `ACTIONS_CREATOR_VALIDATE_CALL_WITHOUT_VALIDATIONS_ERROR` | `ValueError` | `use_validations=False` for a function with `@validate_call` |
| `raise_async_generator` | `ACTIONS_CREATOR_ASYNC_GENERATOR_ERROR` | `TypeError` | `func` is an async generator |
| `raise_option_on_action_class` | `ACTIONS_CREATOR_OPTION_ON_ACTION_CLASS_ERROR` | `ValueError` | `exception=` or `check_return=True` for an `Action` class |
| `raise_empty_exception_tuple` | `ACTIONS_CREATOR_EMPTY_EXCEPTION_ERROR` | `ValueError` | `exception=()` |
| `raise_exception_without_effect` | `ACTIONS_CREATOR_EXCEPTION_WITHOUT_EFFECT_ERROR` | `ValueError` | `exception=` for a sync source with `use_validations=False` |
| `raise_reserved_param_name` | `ACTIONS_CREATOR_RESERVED_PARAM_NAME_ERROR` | `ValueError` | A parameter has a reserved name |
| `raise_unresolvable_annotation` | `ACTIONS_CREATOR_UNRESOLVABLE_ANNOTATION_ERROR` | `TypeError` | An annotation cannot be evaluated |
| `raise_unreadable_signature` | `ACTIONS_CREATOR_UNREADABLE_SIGNATURE_ERROR` | `ValueError` | `inspect` cannot read the signature (`int`, many C callables) |
| `raise_invalid_class_name` | `ACTIONS_CREATOR_INVALID_CLASS_NAME_ERROR` | `ValueError` | No usable class name (a lambda or partial without `class_name`) |

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../README.md#-creating-actions)
