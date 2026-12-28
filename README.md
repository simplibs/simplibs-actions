# 🔗 `simplibs-actions`

[![PyPI](https://img.shields.io/pypi/v/simplibs-actions)](https://pypi.org/project/simplibs-actions/)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/downloads/)
[![Licence](https://img.shields.io/badge/licence-MIT-green)](https://github.com/simplibs/simplibs-actions/blob/main/LICENSE)
[![tests](https://github.com/simplibs/simplibs-actions/actions/workflows/tests.yml/badge.svg)](https://github.com/simplibs/simplibs-actions/actions)

**Turn ordinary functions into composable pipeline steps — chain them with `>>`, `&`, and `|`.**

A lightweight Python library for building `Action` objects: single-purpose pipeline steps
that chain into sequences, run in parallel, and fall back on failure using plain Python
operators — no pipeline framework, no DSL, no boilerplate. Any function (sync or async)
becomes an `Action` with one decorator, complete with type-checked construction and calls,
native `acall` support, structured diagnostics on failure, and its own dedicated testing toolkit.

```python
from simplibs.actions import to_action

@to_action
def strip(data: str) -> str:
    return data.strip()

@to_action
def shout(data: str) -> str:
    return data.upper() + "!"

pipeline = strip() >> shout()
pipeline("  hello  ")   # -> 'HELLO!'
```

> `simplibs-actions` is the pipeline layer of the ecosystem, built directly on
> [`simplibs-rules`](https://pypi.org/project/simplibs-rules/) (conditions),
> [`simplibs-validate`](https://pypi.org/project/simplibs-validate/) (`validate_call`,
> `log_this`), and [`simplibs-exception`](https://pypi.org/project/simplibs-exception/)
> (structured diagnostics) — see [Related libraries](#-related-libraries) below.

---

## 🧭 The Core Philosophy

Most pipeline/workflow tooling forces a choice: write ad-hoc chains of `if`/`try` calls
scattered through your codebase, or adopt a heavy orchestration framework with its own
configuration language. `simplibs-actions` takes neither route. An `Action` is nothing
more than a plain function with a real signature — `create_action`/`@to_action` wraps it
once, and from then on it composes with the same three operators every function in this
library composes with:

```text
step_a >> step_b >> step_c     # sequence — thread output into the next input
step_a & step_b & step_c       # parallel — same input, every branch, one flat tuple out (concurrent via acall)
step_a | step_b                # fallback — try step_a; on failure, run step_b instead
```

Every generated `Action` keeps the function's own signature intact — its parameters are
still individually annotated, still individually type-checked at call time (via
`simplibs-validate`'s `validate_call`), and still individually documented, rather than
being flattened into an opaque `(*args, **kwargs)` wrapper. Because that generation is
itself a well-defined, mechanical process, the library ships its own testing tool
(`assert_action`) that audits the *entire* contract of any `Action` — this library's own
containers, or any `Action` a downstream library builds — with one function call.

---

## 📦 Installation

```bash
pip install simplibs-actions
```

Requires Python 3.11+. Runtime dependencies (installed automatically):  
[`simplibs-rules`](https://pypi.org/project/simplibs-rules/) (conditions that act as pipeline steps),  
[`simplibs-validate`](https://pypi.org/project/simplibs-validate/) (`validate_call` and `log_this` on every generated action),  
[`simplibs-exception`](https://pypi.org/project/simplibs-exception/) (the error cards),  
[`simplibs-types`](https://pypi.org/project/simplibs-types/) (annotations such as `tuple_not_empty`) and  
[`simplibs-sentinels`](https://pypi.org/project/simplibs-sentinels/) (the `UNSET` marker).

---

## 🚀 Quick Start in 60 Seconds

### Level 1: Turning a function into an Action

```python
from simplibs.actions import to_action

@to_action
def double(data: int) -> int:
    return data * 2

action = double()
action(21)   # -> 42
```

### Level 2: Composing Actions

```python
from simplibs.actions import constant, lambda_action, to_action

@to_action
def upper(data: str) -> str:
    return data.upper()

@to_action
def lower(data: str) -> str:
    return data.lower()

# Sequence: thread output into the next input
(upper() >> str.strip)("  hi  ")   # -> 'HI'

# Parallel: same input, every branch, one flat tuple out
(upper() & lower())("Hi")          # -> ('HI', 'hi')

# Fallback: try the left side; on failure, run the right side instead
safe = lambda_action(func=int) | constant(value=0)
safe("seven")                      # -> 0
```

### Level 3: Async steps

```python
import asyncio
from simplibs.actions import to_action

@to_action
async def fetch_user(user_id: int) -> dict:
    return {"id": user_id, "name": "Alice"}

pipeline = fetch_user() >> (lambda user: user["name"])
pipeline.is_async                   # -> True
asyncio.run(pipeline.acall(42))     # -> 'Alice'
pipeline(42)                        # -> raises: an async pipeline is run through acall
```

### Level 4: Rules as steps, and testing an Action

```python
from simplibs.actions import to_action
from simplibs.actions.testing import assert_action
from simplibs.exception import ValidationError
from simplibs.rules import is_int

@to_action
def double(data: int) -> int:
    return data * 2

(is_int >> double())(21)   # -> 42

def test_double_contract(subtests):
    assert_action(
        subtests,
        double(),
        valid_values=[21],
        expected_outputs=[42],
        invalid_values=["not-a-number"],
        expected_exception_type=ValidationError,
        verbose=False,
    )
```

One call audits the deterministic contract: valid inputs give the right output, invalid inputs
raise the right exception, and (by default) the generated class declares its input and output types.

---

## 🛠️ Architecture & Package Structure

```text
src/simplibs/actions/
├── base_class/    ◄── the abstract base class Action: operators, resolve_action
├── containers/    ◄── every built-in Action
│   ├── flow_control/   ◄── guard, branch, for_each
│   ├── operators/      ◄── sequence, parallel, fallback, compose_class/ (self-flattening)
│   ├── primitives/     ◄── identity, constant
│   └── wrappers/       ◄── lambda_action, tap, retry, log_action
├── creator/       ◄── create_action: builds Action classes from functions
├── decorator/     ◄── to_action, the decorator form of create_action
├── exceptions/    ◄── SimplibsActionsError
└── testing/       ◄── assert_action, assert_action_alias
```

The root exports the base class, the factory, the decorator, the containers and the library's
exception. The testing tools are imported from their own folder, and so are the descriptive aliases:

```python
from simplibs.actions import Action, to_action, create_action, sequence, SimplibsActionsError
from simplibs.actions.testing import assert_action
from simplibs.actions.containers.operators.aliases import run_in_sequence
```

---

## 🧩 The `Action` Class

Every action in this library — hand-written or generated — is an `Action`. It defines
the one mandatory contract (`__call__`) and provides full operator-based composition out
of the box.

```python
from abc import ABC, abstractmethod
from typing import Any

class Action(ABC):

    @abstractmethod
    def __call__(self, data: Any, /) -> Any:
        """Run this action synchronously over `data` and return the result.
        Raises ParamError (ACTIONS_CALL_REQUIRES_ACALL_ERROR) if called on an async action.
        """
        raise NotImplementedError

    async def acall(self, data: Any, /) -> Any:
        """Run this action asynchronously over `data` and return the result."""
        ...

    def then(self, next_step: Any) -> "Action":
        """Chains this action with a subsequent action, rule, or callable."""
        ...

    def __and__(self, other: Any) -> "Action":
        """Runs both actions over identical input data (concurrently only through `acall`)."""
        ...

    def __or__(self, other: Any) -> "Action":
        """Fallback handling: executes `other` if this action fails."""
        ...

    @staticmethod
    def resolve_action(obj: Any) -> "Action":
        """Convert an Action, a Rule, or a plain callable into an Action instance."""
        ...
```

Printing an action shows its composition, such as `sequence(strip, shout)`, without any
parameter values.

➡️ Full method-by-method reference: [README_ACTION](https://github.com/simplibs/simplibs-actions/blob/main/docs/README_ACTION.md)

---

## 📖 Built-in Containers

Every built-in `Action` is a generated class, constructed with its own configuration parameters
and called with one main input value. What a container is given is turned into actions once, at
construction. A container holding an async step is run only through `acall`. `retry`, `parallel`, `tap` and `fallback`
read their input more than once, so they refuse a one-shot iterator such as a generator.

| Container       | Package        | Description                                                                                                        |
|-----------------|----------------|--------------------------------------------------------------------------------------------------------------------|
| `guard`         | `flow_control` | Hard gate — passes data through, or raises, based on a `Rule`/condition.                                           |
| `branch`        | `flow_control` | Soft conditional — runs one of two actions based on a condition, no error either way.                              |
| `for_each`      | `flow_control` | Applies an action to every item of an iterable (a generator is accepted), collecting the results. Items run concurrently through `acall`. |
| `sequence`      | `operators`    | Chains any number of steps left to right. Self-flattening variant: `SequenceCompose`.                              |
| `parallel`      | `operators`    | Runs N actions over the same input, returning a flat tuple of results. Branches run one after another when called synchronously and concurrently through `acall`. Self-flattening variant: `ParallelCompose`. |
| `fallback`      | `operators`    | Tries one action; on failure, runs another or returns the original data.                                           |
| `identity`      | `primitives`   | No-op — returns data unchanged.                                                                                    |
| `constant`      | `primitives`   | Ignores data, always returns a fixed value.                                                                        |
| `lambda_action` | `wrappers`     | Adapts a raw callable into an Action.                                                                              |
| `tap`           | `wrappers`     | Runs an action for its side effect; always returns the original data.                                              |
| `retry`         | `wrappers`     | Retries an action up to N times on failure.                                                                        |
| `log_action`    | `wrappers`     | Logs the data flowing through one pipeline point, unchanged.                                                       |

Every container above also ships under a more descriptive alias (`guarded_action`,
`run_in_sequence`, `pass_through`, ...) — see the full list in the containers reference.

➡️ [README_CONTAINERS](https://github.com/simplibs/simplibs-actions/blob/main/docs/README_CONTAINERS.md)

---

## 🏗️ Creating Actions

Any function becomes an `Action` two ways: the decorator (everyday use), or the
function it wraps (when you need to build one dynamically):

```python
from simplibs.actions import to_action, create_action

@to_action
def greet(data: dict, prefix: str = "Hi") -> str:
    return f"{prefix}, {data['name']}!"

greet(prefix="Hello")({"name": "Ann"})   # -> 'Hello, Ann!'

# Without the decorator
def shout(data: str) -> str:
    return data.upper()

Shout = create_action(shout)
Shout()("hi")                             # -> 'HI'
```

`create_action` fully annotates, validates, and documents the generated class's
`__init__`/`__call__`/`acall`/`act` — nothing about the source function's own signature is lost
or flattened into `(*args, **kwargs)`. Sync functions support `__call__`, while `async def`
functions generate native `acall` methods.

Settings of `@validate_call` and `@log_this` on the function are kept by the action. A container
around an action logs its own input at `DEBUG`, also a value the action excludes — see
[Decorators on the source function](https://github.com/simplibs/simplibs-actions/blob/main/docs/README_CREATOR.md#decorators-on-the-source-function).

Generated actions log through `simplibs-validate`'s `log_this` under the module of the source
function, so the records follow your application's logging configuration; large arguments and
results are shortened. Pass `use_logging=False` to switch it off for one action.

➡️ [README_CREATOR](https://github.com/simplibs/simplibs-actions/blob/main/docs/README_CREATOR.md) — `create_action` and every internal resolver/generator it's built from  
➡️ [README_DECORATOR](https://github.com/simplibs/simplibs-actions/blob/main/docs/README_DECORATOR.md) — `to_action`, the decorator interface

---

## 🧪 Testing Utilities

`simplibs-actions` includes its own contract-testing tools, so this library's containers
— and any `Action` a downstream library builds on top of it — can be audited with one
function call instead of a hand-written test module per action:

```text
from simplibs.actions.testing import assert_action

# Full deterministic contract: valid/invalid execution, type introspection, construction guard
assert_action(
    subtests,
    my_action,
    valid_values=[...], expected_outputs=[...],
    invalid_values=[...], expected_exception_type=SomeError,
)
```

➡️ [README_TESTING_ASSERT_ACTION](https://github.com/simplibs/simplibs-actions/blob/main/docs/README_TESTING_ASSERT_ACTION.md)
➡️ [README_TESTING_ASSERT_ACTION_ALIAS](https://github.com/simplibs/simplibs-actions/blob/main/docs/README_TESTING_ASSERT_ACTION_ALIAS.md) — identity + smoke-test verification for alias objects

---

## ⚠️ Exceptions

Every error the library raises itself is a structured
[`simplibs.exception`](https://pypi.org/project/simplibs-exception/) card whose name starts with
`ACTIONS_`. Each one is also a `SimplibsActionsError`, so one `except` catches everything that came from
this library.

```python
from simplibs.actions import SimplibsActionsError, retry

try:
    retry(action=str, attempts=0)
except SimplibsActionsError as error:
    print(error.error_name)   # ACTIONS_RETRY_INVALID_ATTEMPTS_ERROR
```

| Error name | Class | Wraps | Raised when |
|------------|-------|-------|-------------|
| `ACTIONS_GUARD_CONDITION_FAILED_ERROR` | `ParamError` | `ValueError` | A plain callable given to `guard` returns a falsy value |
| `ACTIONS_CALL_REQUIRES_ACALL_ERROR` | `ParamError` | `TypeError` | An async action or pipeline is called synchronously |
| `ACTIONS_COMPOSE_INVALID_TARGET_ERROR` | `ParamError` | `TypeError` | A step is not an Action, a Rule or a callable |
| `ACTIONS_COMPOSE_CLASS_NOT_INSTANCE_ERROR` | `ParamError` | `TypeError` | An Action class is given where an instance is expected |
| `ACTIONS_PREDICATE_INVALID_TARGET_ERROR` | `ParamError` | `TypeError` | A condition is neither a Rule nor a callable |
| `ACTIONS_PREDICATE_ASYNC_ERROR` | `ParamError` | `TypeError` | A condition is async, or returns a coroutine |
| `ACTIONS_FOR_EACH_NOT_ITERABLE_ERROR` | `ParamError` | `TypeError` | `for_each` receives data that cannot be iterated |
| `ACTIONS_LOG_ACTION_ASYNC_LOGGER_ERROR` | `ParamError` | `TypeError` | `log_action` is given an async logger |
| `ACTIONS_RETRY_INVALID_ATTEMPTS_ERROR` | `ParamError` | `ValueError` | `retry` is given fewer than one attempt |
| `ACTIONS_CREATOR_INSTANCE_NOT_ALLOWED_ERROR` | `ParamError` | `TypeError` | `create_action` receives an Action instance |
| `ACTIONS_CREATOR_CHECK_RETURN_WITHOUT_VALIDATIONS_ERROR` | `ParamError` | `ValueError` | `check_return=True` with `use_validations=False` |
| `ACTIONS_CREATOR_VALIDATE_CALL_WITHOUT_VALIDATIONS_ERROR` | `ParamError` | `ValueError` | `use_validations=False` for a function with `@validate_call` |
| `ACTIONS_STOP_ITERATION_ERROR` | `ParamError` | `RuntimeError` | A sync step raises `StopIteration` under `acall` |
| `ACTIONS_ONE_SHOT_ITERATOR_ERROR` | `ParamError` | `TypeError` | A container that reads its input twice receives an iterator |
| `ACTIONS_EMPTY_EXCEPTIONS_ERROR` | `ParamError` | `ValueError` | `retry` or `fallback` is given `exceptions=()` |
| `ACTIONS_CREATOR_ASYNC_GENERATOR_ERROR` | `ParamError` | `TypeError` | `create_action` receives an async generator |
| `ACTIONS_CREATOR_OPTION_ON_ACTION_CLASS_ERROR` | `ParamError` | `ValueError` | `exception=` or `check_return=True` for an `Action` class |
| `ACTIONS_CREATOR_EMPTY_EXCEPTION_ERROR` | `ParamError` | `ValueError` | `exception=()` |
| `ACTIONS_CREATOR_EXCEPTION_WITHOUT_EFFECT_ERROR` | `ParamError` | `ValueError` | `exception=` for a sync source with `use_validations=False` |
| `ACTIONS_CREATOR_NO_PARAMETERS_ERROR` | `ParamError` | `TypeError` | The source function has no parameters |
| `ACTIONS_CREATOR_MAIN_PARAM_NOT_FOUND_ERROR` | `ParamError` | `ValueError` | `main_param` names no parameter |
| `ACTIONS_CREATOR_UNSUPPORTED_PARAM_KIND_ERROR` | `ParamError` | `TypeError` | A positional-only, `*args` or `**kwargs` parameter |
| `ACTIONS_CREATOR_RESERVED_PARAM_NAME_ERROR` | `ParamError` | `ValueError` | A parameter has a name the class needs |
| `ACTIONS_CREATOR_MISSING_PARAM_ANNOTATION_ERROR` | `ParamError` | `TypeError` | A parameter is not annotated |
| `ACTIONS_CREATOR_MISSING_RETURN_ANNOTATION_ERROR` | `ParamError` | `TypeError` | The return value is not annotated |
| `ACTIONS_CREATOR_UNSUPPORTED_ANNOTATION_ERROR` | `ParamError` | `TypeError` | An annotation cannot be validated |
| `ACTIONS_CREATOR_UNRESOLVABLE_ANNOTATION_ERROR` | `ParamError` | `TypeError` | An annotation cannot be evaluated |
| `ACTIONS_CREATOR_UNREADABLE_SIGNATURE_ERROR` | `ParamError` | `ValueError` | `inspect` cannot read the signature |
| `ACTIONS_CREATOR_INVALID_CLASS_NAME_ERROR` | `ParamError` | `ValueError` | There is no usable class name |
| `ACTIONS_TESTING_INVALID_USAGE_ERROR` | `ParamError` | `ValueError` | A testing tool is asked for a check that could not run |

A value of the wrong type given to `create_action`, `to_action` or a built-in container raises a
`ValidationError` that is a `SimplibsActionsError` too. A failing `Rule` used in `guard` raises its
own card without the marker. Exceptions of your own functions pass through unchanged.

### Marking the errors of your own actions

Pass your library's marker as `exception=`, and the validation errors of that action can be caught
under its name:

```python
from simplibs.actions import to_action

class MyLibraryError(Exception):
    """Marks the errors of my library."""

@to_action(exception=MyLibraryError)
def double(data: int) -> int:
    return data * 2

try:
    double()("x")
except MyLibraryError as error:
    print(error.error_name)   # RULES_IS_INSTANCE_ERROR
```

An action without `exception=` raises the same errors without a marker. A sync call of an async
action is caught by both `SimplibsActionsError` and your class. Details:
[README_CREATOR](https://github.com/simplibs/simplibs-actions/blob/main/docs/README_CREATOR.md#marking-errors-with-exception).

---

## 🔗 Related libraries

* **[`simplibs-rules`](https://pypi.org/project/simplibs-rules/)** — the `Rule`
  abstraction actions compose with directly (`rule >> action`, `rule & action`, ...)
  and the engine behind `guard`'s condition checking.
* **[`simplibs-validate`](https://pypi.org/project/simplibs-validate/)** —
  `validate_call`/`log_this`, applied to every generated `Action`'s `__init__`/
  `__call__`/`act`.
* **[`simplibs-exception`](https://pypi.org/project/simplibs-exception/)** — the
  structured diagnostic cards every failure in this library raises, and the testing
  primitives (`assert_function_raises`, `assert_exception_function`) `assert_action`
  is built on.
* **[`simplibs-types`](https://pypi.org/project/simplibs-types/)** — reusable
  validated types (like `tuple_not_empty`) used as annotations on several built-in
  containers (`sequence`'s `steps`, `parallel`'s `branches`).

`simplibs-actions` is, in turn, the foundation other `simplibs` libraries build their
own domain-specific actions on top of — each ships ready-made `Action`s for its own
area alongside its standalone functions.

---

## ☯️ About simplibs

All libraries in the **simplibs** (Simple Libraries) ecosystem share a common
engineering philosophy:

* **Dyslexia-friendly:**
We actively minimize cognitive load. Code is atomized into small, self-contained units,
files are named directly after the logical task they perform, and explanations describe
*why* something is designed, not just *what* it is.
* **Programmer's Zen:**
Nothing should be missing, and nothing should be superfluous. We value clean execution
paths and robust, understandable code architectures over rushed, messy feature sets.
* **Defensive Style:**
We actively anticipate edge cases and failure modes so that only safe operational paths
remain. Our code is built to degrade gracefully rather than crash unexpectedly.
* **Minimalism:**
Find the most direct path to the goal in as few operational steps as possible without
taking shortcuts on safety, readability, or completeness.
* **Code as Craft:**
Code should be pleasant to look at, readable at a glance, and evoke structural harmony.
We treat software engineering as a precision trade.

---

### 🤝 Contributing & Community

This is an **open-source project** built with love and care. We strongly believe in
community collaboration and welcome any feedback, bug reports, or feature ideas!

* **Want to contribute?** Feel free to open an Issue or submit a Pull Request.
* **Want to get in touch?** If you'd like to discuss the project further, collaborate,
  or just say hello, feel free to open a GitHub Issue or start a Discussion.

---

### 📝 License

This library is released under the **MIT License**. Build great things!

---
