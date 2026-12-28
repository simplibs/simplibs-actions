# 📦 `containers` — Composable Action Containers

The `containers` package holds every built-in `Action` — the ready-made pipeline steps
that ship with this library, from single-purpose primitives (`identity`, `constant`) to
the composed containers `Action`'s own operators (`>>`, `&`, `|`) build under the hood
(`SequenceCompose`, `ParallelCompose`, `fallback`). Nearly all containers are generated from a plain function by `create_action`, through the
internal `@container` decorator; `SequenceCompose` and `ParallelCompose` are subclasses of two
of them.

## One-shot iterators

`retry` (with more than one attempt), `parallel` (with more than one branch), `tap` and
`fallback` use the input more than once. A generator, a `map` or an open file would be empty the
second time, so they refuse it with `ACTIONS_ONE_SHOT_ITERATOR_ERROR`. Pass `tuple(data)`.

`guard` and `branch` do not refuse an iterator, because a condition may not read it at all. A
condition that does read it, such as `any(...)`, passes what is left to the next step, without
any error. Pass `tuple(data)` here too.

## Running through `acall`

* `for_each` and `parallel` run all items or branches at once; there is no concurrency limit.
* When one of them fails, the other tasks are cancelled. A synchronous step that already runs in
  a worker thread is not stopped and finishes on its own.
* A synchronous step that raises `StopIteration` ends with `ACTIONS_STOP_ITERATION_ERROR`.

## Errors of the containers

Every container is built with `exception=SimplibsActionsError`, so a wrong argument of its
constructor raises a `ValidationError` that is also a `SimplibsActionsError`.

## A note on the `as_action` / `as_predicate` helpers

Every container that accepts "an action, a rule, or a callable" as one of its own
parameters routes that value through one of two small shared helpers rather than
duck-typing it inline:

* **`as_action(obj)`** — `Action.resolve_action` under another name (`as_action =
  Action.resolve_action`), used by every container that needs to *run* the value it
  was given (`sequence`'s steps, `parallel`'s branches, `fallback`'s `action`/
  `on_error`, `for_each`'s `action`, `branch`'s `then_branch`/`else_branch`, `retry`'s
  `action`, `tap`'s `action`).
* **`as_predicate(condition)`** — normalizes a `Rule` instance or a plain callable
  into a single bool-returning call (`condition.is_valid` for a `Rule`, `condition`
  itself for a plain callable), used by containers that need to *evaluate* a
  condition rather than run it (`guard`'s `rule`, `branch`'s `condition`). Raises a
  structured `ParamError` (`raise_invalid_predicate`) for anything that is neither.

Every container documented below relies on one or both of these internally; they are
not part of this package's own public surface.

## A note on async steps and stored actions

A container turns what it is given into actions **once, at construction**, so `.steps`,
`.branches`, `.action`, `.then_branch` and the others always hold `Action` instances, and a wrong
value fails when the pipeline is built. Do not assign to them afterwards.

A container that holds an async step is async as a whole: `is_async` is `True`, it is run with
`await pipeline.acall(data)`, and a sync call raises `ACTIONS_CALL_REQUIRES_ACALL_ERROR` before any
step runs, whatever the data is.

```python
import asyncio
from simplibs.actions import sequence

async def fetch(data):
    return data + 1

pipeline = sequence(steps=(fetch,))
pipeline.is_async                  # -> True
asyncio.run(pipeline.acall(1))     # -> 2
pipeline(1)                        # -> raises: use acall
```

---

## 🧭 Table of Contents

* **Flow control**
  * [`guard`](#guard)
  * [`branch`](#branch)
  * [`for_each`](#for_each)
* **Operators**
  * [`sequence`](#sequence)
  * [`parallel`](#parallel)
  * [`fallback`](#fallback)
  * [`SequenceCompose`](#sequencecompose)
  * [`ParallelCompose`](#parallelcompose)
* **Primitives**
  * [`identity`](#identity)
  * [`constant`](#constant)
* **Wrappers**
  * [`lambda_action`](#lambda_action)
  * [`tap`](#tap)
  * [`retry`](#retry)
  * [`log_action`](#log_action)
* **Aliases**
  * [`Aliases`](#aliases)

[⬅️ Back to main README](../README.md#-built-in-containers)

---

## Flow control

### `guard`

Hard gate: passes `data` through unchanged if `rule` holds; raises otherwise. The one
container `Action.resolve_action` itself constructs whenever a plain `Rule` is used
anywhere an `Action` is expected — this is how `is_integer >> next_step` becomes a
real pipeline step.

**Init Params:**

* `rule` (*Rule | Callable[[Any], bool]*): The condition `data` must satisfy.

**Main Param:**

* `data` (*Any*): The value to check.

**Output:**

* `Any`: `data`, unchanged, if `rule` holds.

**Raises:**

* Whatever `rule.build_exception(data, ...)` constructs, if `rule` is a `Rule`
  instance (a proper diagnostic card, matching what `rule.validate(data)` would raise
  directly).
* A structured `ParamError` (`ACTIONS_GUARD_CONDITION_FAILED_ERROR`), if `rule` is a plain callable
  with no `build_exception` of its own to delegate to.

**Example usage:**

```python
from simplibs.actions import guard
from simplibs.rules import greater_than

guard(rule=greater_than(0))(5)    # -> 5
guard(rule=greater_than(0))(-5)   # -> raises: the rule does not hold
```

**Under the hood:**

```python
def _check(self) -> None:
    # 1. Fail at construction, not at the first call
    as_predicate(self.rule)


@container(_check_init=_check)
def guard(
    data: Any,
    rule: Any,
) -> Any:
    # 1. Normalize rule into a bool-returning predicate
    predicate = as_predicate(rule)

    # 2. Pass data through unchanged if condition holds
    if predicate(data):
        return data

    # 3. Raise custom exception if rule supports build_exception interface
    if hasattr(rule, "build_exception"):
        raise rule.build_exception(data, context="Guard evaluation failed")

    # 4. Raise standard structured exception on guard failure
    raise_guard_failed(data)
```

[▲ Back to top](#-table-of-contents)

---

### `branch`

Soft conditional branching: runs `then_branch` if `condition` holds, otherwise
`else_branch` (or passes `data` through unchanged if no `else_branch` is given).
Unlike `guard`, a failing condition here is never an error — it's simply the other
path.

**Init Params:**

* `condition` (*Rule | Callable[[Any], bool]*): The predicate to evaluate.
* `then_branch` (*Action | Rule | Callable[[Any], Any]*): Runs when `condition` holds.
* `else_branch` (*Action | Rule | Callable[[Any], Any] | None*): Runs when it doesn't.
  If omitted, `data` passes through unchanged instead.

**Main Param:**

* `data` (*Any*): The value to branch on.

**Output:**

* `Any`: `then_branch(data)`, `else_branch(data)`, or `data` unchanged. 
  Supports both synchronous execution (`branch(...)(data)`) and asynchronous execution 
  (`await branch(...).acall(data)`), awaiting only the chosen branch.

**Example usage:**

```python
from simplibs.actions import branch

double = lambda x: x * 2
branch(condition=lambda x: x > 0, then_branch=double, else_branch=abs)(5)   # -> 10
branch(condition=lambda x: x > 0, then_branch=double)(-5)                   # -> -5
```

**Under the hood:**

```python
async def _branch_async(data, condition, then_branch, else_branch):
    # 1. The same steps as the sync path, awaited
    predicate = as_predicate(condition)
    then_action = as_action(then_branch)
    else_action = None if else_branch is None else as_action(else_branch)
    if predicate(data):
        return await then_action.acall(data)
    return data if else_action is None else await else_action.acall(data)


def _check(self) -> None:
    # 1. Store the actions, so no call has to convert them again
    as_predicate(self.condition)
    self.then_branch = as_action(self.then_branch)
    if self.else_branch is not None:
        self.else_branch = as_action(self.else_branch)


def _is_async(self) -> bool:
    # 1. The steps are actions already
    return self.then_branch.is_async or (self.else_branch is not None and self.else_branch.is_async)


@container(_async_func=_branch_async, _check_init=_check, _is_async_getter=_is_async)
def branch(
    data: Any,
    condition: Any,
    then_branch: Any,
    else_branch: Any | None = None,
) -> Any:
    # 1. Normalize the condition and both branches
    predicate = as_predicate(condition)
    then_action = as_action(then_branch)
    else_action = None if else_branch is None else as_action(else_branch)

    # 2. Route data; without an else branch it passes through unchanged
    if predicate(data):
        return then_action(data)
    return data if else_action is None else else_action(data)
```

[▲ Back to top](#-table-of-contents)

---

### `for_each`

Applies `action` to every item of an iterable `data`, collecting the results into a
list.

**Init Params:**

* `action` (*Action | Rule | Callable[[Any], Any]*): Runs once per item.

**Main Param:**

* `data` (*Iterable*): The collection to iterate. A generator is accepted: the
  synchronous path reads it lazily, `acall` materializes it first.

**Output:**

* `list[Any]`: One result per item, in iteration order. 
  Callable both synchronously (`for_each(...)(data)`) and asynchronously 
  (`await for_each(...).acall(data)`). In async mode, all items are processed 
  **concurrently** via `asyncio.gather`.

**Raises:**

* A structured `ParamError` (`ACTIONS_FOR_EACH_NOT_ITERABLE_ERROR`) if `data` doesn't support iteration
  at all — reported as a diagnostic, not a bare `TypeError` from a failed `iter()`
  call.

**Example usage:**

```python
from simplibs.actions import for_each

for_each(action=lambda x: x * 2)([1, 2, 3])   # -> [2, 4, 6]
```

**Under the hood:**

```python
async def _for_each_async(data, action):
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
    # 1. Store the actions, so no call has to convert them again
    self.action = as_action(self.action)


def _is_async(self) -> bool:
    # 1. The steps are actions already
    return self.action.is_async


@container(_async_func=_for_each_async, _check_init=_check, _is_async_getter=_is_async)
def for_each(
    data: Iterable,
    action: Any,
) -> list[Any]:
    # 1. Only obtaining the iterator may report "not iterable"
    try:
        items = iter(data)
    except TypeError:
        raise_not_iterable(data)

    # 2. Apply the inner action to every item
    inner = as_action(action)
    return [inner(item) for item in items]
```

[▲ Back to top](#-table-of-contents)

---

## Operators

### `sequence`

Chains any number of steps left to right, threading the output of each into the next.
Plain `sequence` works correctly on its own but nests when chained directly
(`sequence(steps=(a,)) >> b` would build a `sequence` holding another `sequence`) —
that's exactly what [`SequenceCompose`](#sequencecompose) exists to avoid. Construct
`sequence` directly only when you deliberately want a fixed, non-flattening group of
steps as one unit; use `>>` for everything else.

**Init Params:**

* `steps` (*tuple_not_empty[Action | Rule | Callable[[Any], Any]]*): The steps to run
  in order. Must be non-empty.

**Main Param:**

* `data` (*Any*): The initial input fed to the first step.

**Output:**

* `Any`: The final step's return value. Supports both synchronous execution 
  (`sequence(...)(data)`) and asynchronous execution (`await sequence(...).acall(data)`), 
  properly awaiting each inner step in order.

**Example usage:**

```python
from simplibs.actions import sequence

sequence(steps=(str.strip, str.upper))("  hello  ")   # -> 'HELLO'
```

**Under the hood:**

```python
async def _sequence_async(data, steps):
    # 1. The same steps as the sync path, awaited
    actions = [as_action(step) for step in steps]
    for action in actions:
        data = await action.acall(data)
    return data


def _check(self) -> None:
    # 1. Store the actions, so no call has to convert them again
    self.steps = tuple(as_action(step) for step in self.steps)


def _is_async(self) -> bool:
    # 1. The steps are actions already
    return any(step.is_async for step in self.steps)


@container(_async_func=_sequence_async, _check_init=_check, _is_async_getter=_is_async)
def sequence(
    data: Any,
    steps: tuple_not_empty,
) -> Any:
    # 1. Resolve every step before the first one runs
    actions = [as_action(step) for step in steps]

    # 2. Feed the result of one step into the next
    for action in actions:
        data = action(data)

    return data
```

[▲ Back to top](#-table-of-contents)

---

### `parallel`

Runs N actions over the **same** `data`, returning one result per branch as a tuple,
in order. Same relationship to [`ParallelCompose`](#parallelcompose) as `sequence` has
to `SequenceCompose` — plain `parallel` nests when chained directly, changing the
*shape* of the result, not just its introspectability.

**Init Params:**

* `branches` (*tuple_not_empty[Action | Rule | Callable[[Any], Any]]*): The actions to
  run. Must be non-empty.

**Main Param:**

* `data` (*Any*): The value passed unchanged to every branch.

**Output:**

* `tuple[Any, ...]`: One result per branch, in the same order as `branches`.
  Called synchronously (`parallel(...)(data)`), the branches run one after another;
  through `acall` (`await parallel(...).acall(data)`) they run **concurrently** via
  `asyncio.gather`.

**Example usage:**

```python
from simplibs.actions import parallel

parallel(branches=(str.upper, str.lower))("Hi")   # -> ('HI', 'hi')
```

**Under the hood:**

```python
async def _parallel_async(data, branches):
    # A one-shot iterator cannot be used twice
    if len(branches) > 1 and isinstance(data, Iterator):
        raise_one_shot_iterator("parallel", data)

    # 1. The same steps as the sync path, awaited
    actions = [as_action(branch) for branch in branches]
    return tuple(await gather_or_cancel([action.acall(data) for action in actions]))


def _check(self) -> None:
    # 1. Store the actions, so no call has to convert them again
    self.branches = tuple(as_action(branch) for branch in self.branches)


def _is_async(self) -> bool:
    # 1. The steps are actions already
    return any(branch.is_async for branch in self.branches)


@container(_async_func=_parallel_async, _check_init=_check, _is_async_getter=_is_async)
def parallel(
    data: Any,
    branches: tuple_not_empty,
) -> tuple[Any, ...]:
    # A one-shot iterator cannot be used twice
    if len(branches) > 1 and isinstance(data, Iterator):
        raise_one_shot_iterator("parallel", data)

    # 1. Resolve every branch, then run them one after another over the same data
    actions = [as_action(branch) for branch in branches]
    return tuple(action(data) for action in actions)
```

[▲ Back to top](#-table-of-contents)

---

### `fallback`

Tries `action` over `data`; on failure either runs `on_error` or returns the original
`data` unchanged. Merges what used to be two separate containers (`Try`/`Fallback`)
into one: `on_error=None` behaves like the old `Try` (returns `data` on failure);
`on_error=<action>` behaves like the old `Fallback`, now with an optional `exceptions`
filter shared by both.

**Init Params:**

* `action` (*Action | Rule | Callable[[Any], Any]*): The primary action to attempt.
* `on_error` (*Action | Rule | Callable[[Any], Any] | None*): Runs instead of `action`
  if it raises. If omitted, `data` is returned unchanged on failure.
* `exceptions` (*type[BaseException] | tuple[type[BaseException], ...]*): Which
  exception types are caught. Defaults to `Exception` — deliberately broad for
  backward-compatible `Try` behavior, but narrow this whenever possible
  (`exceptions=ValueError`, ...) so real bugs inside `action` aren't silently
  swallowed as "expected failure".

**Main Param:**

* `data` (*Any*): The value passed to `action` (and to `on_error`, if used).

**Output:**

* `Any`: `action`'s result on success; `on_error`'s result, or `data` unchanged, on
  failure. Supports both synchronous execution (`fallback(...)(data)`) and asynchronous 
  execution (`await fallback(...).acall(data)`).

**Example usage:**

```python
from simplibs.actions import fallback

fallback(action=int, on_error=len)("7")       # -> 7
fallback(action=int, on_error=len)("seven")   # -> 5
fallback(action=int)("seven")                 # -> 'seven'
```

**Under the hood:**

```python
async def _fallback_async(data, action, on_error, exceptions):
    # A one-shot iterator cannot be used twice
    if isinstance(data, Iterator):
        raise_one_shot_iterator("fallback", data)

    # 1. The same steps as the sync path, awaited
    primary = as_action(action)
    secondary = None if on_error is None else as_action(on_error)
    try:
        return await primary.acall(data)
    except exceptions as exc:
        if is_usage_error(exc):
            raise
        return data if secondary is None else await secondary.acall(data)


def _check(self) -> None:
    # Catching nothing would silently switch the container off
    if self.exceptions == ():
        raise_empty_exceptions()

    # 1. Store the actions, so no call has to convert them again
    self.action = as_action(self.action)
    if self.on_error is not None:
        self.on_error = as_action(self.on_error)


def _is_async(self) -> bool:
    # 1. The steps are actions already
    return self.action.is_async or (self.on_error is not None and self.on_error.is_async)


@container(_async_func=_fallback_async, _check_init=_check, _is_async_getter=_is_async)
def fallback(
    data: Any,
    action: Any,
    on_error: Any | None = None,
    exceptions: type[BaseException] | tuple[type[BaseException], ...] = Exception,
) -> Any:
    # A one-shot iterator cannot be used twice
    if isinstance(data, Iterator):
        raise_one_shot_iterator("fallback", data)

    # 1. Resolve both actions first — a broken pipeline must not look like a failed step
    primary = as_action(action)
    secondary = None if on_error is None else as_action(on_error)

    # 2. Attempt to execute the primary action over data
    try:
        return primary(data)

    # 3. Catch specified exception types, but never a usage mistake
    except exceptions as exc:
        if is_usage_error(exc):
            raise

        # 3.1 Run the fallback action, or return the original data unchanged
        return data if secondary is None else secondary(data)
```

**No flattening needed for `|`** — unlike `parallel`, nesting `fallback` calls behaves
identically whether grouped as `(a | b) | c` or `a | (b | c)`; sequential try/except is
naturally associative regardless of nesting depth. No compose-class counterpart exists
for this reason.

[▲ Back to top](#-table-of-contents)

---

### `SequenceCompose`

Self-flattening variant of [`sequence`](#sequence), used internally by `Action.then`/
`>>`. Composing two actions via `>>` should never nest a sequence inside another
sequence — `compose` unwraps either side that's already a `SequenceCompose` instead of
wrapping it as a single step. Constructed the same way as `sequence` itself
(`SequenceCompose(steps=(...))`); the only addition is `compose`.

**Parameters** *(of `compose`, a classmethod)*:

* `first` (*Action*): The left-hand operand.
* `second` (*Action*): The right-hand operand.

**Returns:**

* `SequenceCompose`: One flat instance — `a >> b >> c` produces a single
  `SequenceCompose` with three steps, never a `SequenceCompose` nested inside another.

**Example usage:**

```python
from simplibs.actions import to_action

@to_action
def strip(data: str) -> str:
    return data.strip()

@to_action
def upper(data: str) -> str:
    return data.upper()

from simplibs.actions.containers.operators.compose_class import SequenceCompose

pipeline = strip() >> upper() >> str.split
isinstance(pipeline, SequenceCompose)   # -> True
len(pipeline.steps)                     # -> 3
```

**Under the hood:**

```python
class SequenceCompose(sequence):  # type: ignore[misc, valid-type]

    __slots__ = ()

    @classmethod
    def compose(
        cls,
        first: Action,
        second: Action,
    ) -> "SequenceCompose":
        # 1. Extract existing steps if an operand is already SequenceCompose, otherwise wrap as single step
        first_steps = first.steps if isinstance(first, cls) else (first,)
        second_steps = second.steps if isinstance(second, cls) else (second,)

        # 2. Return new flattened SequenceCompose instance combining all steps
        return cls(steps=first_steps + second_steps)
```

> `Action.then` calls `SequenceCompose.compose(self, resolve_action(next_step))`
> regardless of whether `self` is already a `SequenceCompose` — flattening is
> symmetric on both sides with no operator override needed on this class itself.

[▲ Back to top](#-table-of-contents)

---

### `ParallelCompose`

Self-flattening variant of [`parallel`](#parallel), used internally by
`Action.__and__`/`&`. Without flattening, `a & b & c` (left-associative `&`) would
build `parallel(parallel(a, b), c)`, whose result is the nested tuple `((r_a, r_b),
r_c)` instead of the flat `(r_a, r_b, r_c)` — a genuinely different, wrong output
*shape*, not just a readability concern. This is the container where flattening is a
necessity.

**Parameters** *(of `compose`, a classmethod)*:

* `first` (*Action*): The left-hand operand.
* `second` (*Action*): The right-hand operand.

**Returns:**

* `ParallelCompose`: One flat instance whose call result is always a single flat
  tuple, regardless of how the `&` chain was grouped.

**Example usage:**

```python
from simplibs.actions import to_action
from simplibs.actions.containers.operators.compose_class import ParallelCompose

@to_action
def double(data: int) -> int:
    return data * 2

@to_action
def square(data: int) -> int:
    return data * data

pipeline = double() & square() & (lambda x: -x)
isinstance(pipeline, ParallelCompose)   # -> True
pipeline(3)                             # -> (6, 9, -3)
```

**Under the hood:**

```python
class ParallelCompose(parallel):  # type: ignore[misc, valid-type]

    __slots__ = ()

    @classmethod
    def compose(
        cls,
        first: Action,
        second: Action,
    ) -> "ParallelCompose":
        # 1. Extract existing branches if an operand is already ParallelCompose, otherwise wrap as single branch
        first_branches = first.branches if isinstance(first, cls) else (first,)
        second_branches = second.branches if isinstance(second, cls) else (second,)

        # 2. Return new flattened ParallelCompose instance combining all branches
        return cls(branches=first_branches + second_branches)
```

[▲ Back to top](#-table-of-contents)

---

## Primitives

### `identity`

No-op — returns `data` unchanged. The building block underneath `guard`/`branch`'s
"pass data through" fallback paths, and useful on its own wherever a pipeline slot
needs to exist but do nothing.

**Main Param:**

* `data` (*Any*): Anything.

**Output:**

* `Any`: `data`, unchanged. Callable both synchronously (`identity()(data)`) and 
  asynchronously (`await identity().acall(data)`) without thread pool overhead.

**Under the hood:**

```python
async def _identity_async(data):
    # 1. Nothing to do
    return data


@container(_async_func=_identity_async)
def identity(
    data: Any
) -> Any:
    # 1. Nothing to do
    return data
```

[▲ Back to top](#-table-of-contents)

---

### `constant`

Ignores `data`, always returns `value`.

**Init Params:**

* `value` (*Any*): The value to return, regardless of input.

**Main Param:**

* `data` (*Any*): Ignored.

**Output:**

* `Any`: `value`. Callable both synchronously (`constant(...)(data)`) and 
  asynchronously (`await constant(...).acall(data)`) without thread pool overhead.

**Under the hood:**

```python
async def _constant_async(data, value):
    # 1. The input is ignored
    return value


@container(_async_func=_constant_async)
def constant(
    data: Any,
    value: Any
) -> Any:
    # 1. The input is ignored
    return value
```

[▲ Back to top](#-table-of-contents)

---

## Wrappers

### `lambda_action`

Adapter for a raw callable that didn't originate from `to_action` — the container
`Action.resolve_action` itself constructs for any plain callable used anywhere an
`Action` is expected.

If `func` is an asynchronous callable (`async def` or a function returning a coroutine),
`lambda_action` automatically routes execution through `acall`. Calling it synchronously
via `__call__` will raise a structured `ParamError` (`ACTIONS_CALL_REQUIRES_ACALL_ERROR`),
preventing un-awaited coroutine leaks.

**Init Params:**

* `func` (*Callable[[Any], Any]*): The synchronous or asynchronous callable to run.

**Main Param:**

* `data` (*Any*): Passed straight into `func`.

**Output:**

* `Any`: `func(data)` for synchronous callables, or an awaited result via `acall` for async callables.

**Under the hood:**

```python
async def _lambda_action_async(data, func):
    # 1. A native async callable — await it directly, no thread hop
    if is_async_callable(func):
        return await func(data)

    # 2. A synchronous callable — bridge it via a worker thread
    result = await to_thread(func, data)
    return await result if inspect.isawaitable(result) else result


def _check(self) -> None:
    # 1. Fail at construction, not at the first call
    # An Action class passed without parentheses. Not via as_action: that
    # would wrap a plain callable into another lambda_action, endlessly.
    if isinstance(self.func, type) and issubclass(self.func, Action):
        raise_action_class_not_instance(self.func)


def _is_async(self) -> bool:
    return is_async_callable(self.func)


@container(_async_func=_lambda_action_async, _check_init=_check, _is_async_getter=_is_async)
def lambda_action(
    data: Any,
    func: Callable[[Any], Any]
) -> Any:
    # 1. Execute plain synchronous callable
    result = func(data)

    # 2. `lambda x: fetch(x)` is async without looking like it
    if inspect.isawaitable(result):
        if inspect.iscoroutine(result):
            result.close()
        raise_async_action_requires_acall_error(func)

    return result
```

[▲ Back to top](#-table-of-contents)

---

### `tap`

Runs `action` as a side effect, but always returns the **original** `data` unchanged
— regardless of what `action` returns. For side effects (logging, metrics, writes)
that shouldn't alter the pipeline's data flow.

**Init Params:**

* `action` (*Action | Rule | Callable[[Any], Any]*): Runs for its side effect only;
  its return value is discarded.

**Main Param:**

* `data` (*Any*): Passed to `action`, and returned unchanged afterward.

**Output:**

* `Any`: `data`, unchanged. Supports both synchronous execution (`tap(...)(data)`) and 
  asynchronous execution (`await tap(...).acall(data)`), awaiting the side effect.

**Under the hood:**

```python
async def _tap_async(data, action):
    # A one-shot iterator cannot be used twice
    if isinstance(data, Iterator):
        raise_one_shot_iterator("tap", data)

    # 1. The same steps as the sync path, awaited
    await as_action(action).acall(data)
    return data


def _check(self) -> None:
    # 1. Store the actions, so no call has to convert them again
    self.action = as_action(self.action)


def _is_async(self) -> bool:
    # 1. The steps are actions already
    return self.action.is_async


@container(_async_func=_tap_async, _check_init=_check, _is_async_getter=_is_async)
def tap(
    data: Any,
    action: Any,
) -> Any:
    # A one-shot iterator cannot be used twice
    if isinstance(data, Iterator):
        raise_one_shot_iterator("tap", data)

    # 1. Execute action as a side effect, return the original data
    as_action(action)(data)
    return data
```

[▲ Back to top](#-table-of-contents)

---

### `retry`

Retries `action` up to `attempts` times total on failure, re-raising the last caught
exception if every attempt is exhausted.

**Init Params:**

* `action` (*Action | Rule | Callable[[Any], Any]*): The action to attempt.
* `attempts` (*int*): Total attempts, including the first. Defaults to `3`. Must be
  `>= 1`.
* `exceptions` (*type[BaseException] | tuple[type[BaseException], ...]*): Which
  exception types trigger a retry. Defaults to `Exception`.

**Main Param:**

* `data` (*Any*): Passed to `action` on every attempt.

**Output:**

* `Any`: `action(data)`'s result, from whichever attempt first succeeds. 
  Supports both synchronous execution (`retry(...)(data)`) and asynchronous execution 
  (`await retry(...).acall(data)`), awaiting each retry attempt.

**Raises:**

* A structured `ParamError` (`ACTIONS_RETRY_INVALID_ATTEMPTS_ERROR`) if `attempts < 1`.
* The last caught exception, unchanged, if every attempt fails.

**Example usage:**

```python
from simplibs.actions import retry

attempts = []

def flaky(data):
    attempts.append(data)
    if len(attempts) < 3:
        raise ConnectionError("try again")
    return data

retry(action=flaky, attempts=3)("payload")   # -> 'payload'
len(attempts)                                # -> 3
```

**Under the hood:**

```python
async def _retry_async(data, action, attempts, exceptions):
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
    # Catching nothing would silently switch the container off
    if self.exceptions == ():
        raise_empty_exceptions()

    # 1. Store the actions, so no call has to convert them again
    self.action = as_action(self.action)
    
    # 2. At least one attempt has to be made
    if self.attempts < 1:
        raise_invalid_attempts(self.attempts)


def _is_async(self) -> bool:
    # 1. The steps are actions already
    return self.action.is_async


@container(_async_func=_retry_async, _check_init=_check, _is_async_getter=_is_async)
def retry(
    data: Any,
    action: Any,
    attempts: int = 3,
    exceptions: type[BaseException] | tuple[type[BaseException], ...] = Exception,
) -> Any:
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
```

[▲ Back to top](#-table-of-contents)

---

### `log_action`

Logs the data flowing through one pipeline point, then passes it through unchanged —
`tap`'s specialization for the single most common side effect.

**Init Params:**

* `logger` (*Callable[[Any], None]*): The logging callable (e.g. `print`, a `Logger`
  method).
* `message` (*str | None*): Optional prefix. If given, logs `f"{message}: {data!r}"`;
  otherwise logs `data` directly.

**Main Param:**

* `data` (*Any*): Logged, then returned unchanged.

**Output:**

* `Any`: `data`, unchanged.

An async logger is refused with `ACTIONS_LOG_ACTION_ASYNC_LOGGER_ERROR`: an `async def` at
construction, a callable that hands back a coroutine (`lambda v: alog(v)`) when it is called.
`fallback` and `retry` do not absorb it.

**Under the hood:**

```python
def _check(self) -> None:
    # 1. Fail at construction, not at the first call
    if is_async_callable(self.logger):
        raise_async_logger(self.logger)


@container(_check_init=_check)
def log_action(
    data: Any,
    logger: Callable[[Any], Any],
    message: str | None = None,
) -> Any:
    # 1. Log with custom message prefix if provided
    if message:
        result = logger(f"{message}: {data!r}")

    # 2. Log data directly without prefix
    else:
        result = logger(data)

    # 3. `lambda v: alog(v)` is async without looking like it
    if inspect.iscoroutine(result):
        result.close()
        raise_async_logger(logger)

    # 4. Pass original data through unchanged
    return data
```

[▲ Back to top](#-table-of-contents)

---

## Aliases

Every alias below is a pure identity assignment (`alias = canonical`) — not a copy, not
a wrapper, the exact same object in memory. See
[`README_TESTING_ASSERT_ACTION_ALIAS.md`](README_TESTING_ASSERT_ACTION_ALIAS.md) for
how these are tested.

| Alias | Canonical | Package |
|---|---|---|
| `guarded_action` | [`guard`](#guard) | `flow_control/aliases` |
| `conditional_action` | [`branch`](#branch) | `flow_control/aliases` |
| `apply_to_each` | [`for_each`](#for_each) | `flow_control/aliases` |
| `run_in_sequence` | [`sequence`](#sequence) | `operators/aliases` |
| `run_in_parallel` | [`parallel`](#parallel) | `operators/aliases` |
| `try_or_fallback` | [`fallback`](#fallback) | `operators/aliases` |
| `pass_through` | [`identity`](#identity) | `primitives/aliases` |
| `replace_with` | [`constant`](#constant) | `primitives/aliases` |
| `callable_action` | [`lambda_action`](#lambda_action) | `wrappers/aliases` |
| `run_side_effect` | [`tap`](#tap) | `wrappers/aliases` |
| `retry_on_failure` | [`retry`](#retry) | `wrappers/aliases` |
| `log_step` | [`log_action`](#log_action) | `wrappers/aliases` |

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../README.md#-built-in-containers)
