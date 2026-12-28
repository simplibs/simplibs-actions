# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/),
and this project adheres to [Semantic Versioning](https://semver.org/).

---

## [1.2.0] - 2026-12-28

### ✨ Added

* **A readable `repr`.** An action prints as its composition, for example
  `sequence(strip, shout)`, without parameter values. Log records of containers use it too.

### 🐛 Fixed

* **`log_action` could log nothing without a word** when a callable handed back a coroutine
  (`lambda v: alog(v)`). It now raises `ACTIONS_LOG_ACTION_ASYNC_LOGGER_ERROR`, which `fallback`
  and `retry` do not absorb.
* Log records no longer carry `_validate_call=True` (fixed in `simplibs-validate` 1.3.1).
* Two README lists and a table of contents rendered as one line.

### 📋 Improved

* `mypy` reports no errors in the library.
* Documentation of one-shot iterators in the conditions of `guard` and `branch`.
* Requires `simplibs-exception>=1.5.1` and `simplibs-validate>=1.3.1`.

---

## [1.1.0] - 2026-12-27

### ✨ Added

* **`exception=` for `create_action` and `to_action`.** A library passes its marker class, and
  the validation errors of its actions (constructor arguments, input, return value) can be
  caught under its name. A refused sync call of an async action is caught by that class and by
  `SimplibsActionsError`.
* `ACTIONS_CREATOR_EMPTY_EXCEPTION_ERROR` and `ACTIONS_CREATOR_EXCEPTION_WITHOUT_EFFECT_ERROR`
  for an `exception=` that could never mark anything.

### 🐛 Fixed

* **An async pipeline never finished** when a sync step raised `StopIteration`. It now raises
  `ACTIONS_STOP_ITERATION_ERROR`.
* **Silently wrong results with one-shot iterators.** `retry`, `parallel`, `tap` and `fallback`
  read their input more than once; they now raise `ACTIONS_ONE_SHOT_ITERATOR_ERROR` for a
  generator, a `map`, an open file and the like.
* **Type checkers saw the containers as plain functions** and reported correct calls such as
  `identity()` as errors.
* An async generator was accepted and failed on the first call.
* `exception=` and `check_return=True` for an `Action` class, and `exceptions=()` for `retry`
  and `fallback`, were silently without effect. All are refused now.
* **Settings of `@validate_call` and `@log_this` on the source function were discarded.** Its
  `overrides` no longer checked anything and a value named in `exclude` was written to the log.
  All settings are now applied to the built action. A call that such a setting refuses now fails.
* `use_validations=False` on a function with `@validate_call` raises
  `ACTIONS_CREATOR_VALIDATE_CALL_WITHOUT_VALIDATIONS_ERROR` instead of dropping the checks.

### 🔄 Changed

* **`guard`, `lambda_action` and `log_action` no longer log exceptions,** like the other
  containers, so an error handled by `fallback` or `retry` prints no traceback. This includes
  raw functions used as pipeline steps.
* **Validation errors of the library are `SimplibsActionsError`:** wrong arguments of
  `create_action`, `to_action` and the built-in containers. Their class, `error_name` and text
  are unchanged. Code that lists `except SimplibsActionsError` before `except ValidationError`
  now takes the first branch for them.
* Requires `simplibs-exception>=1.5.0`, `simplibs-rules>=1.2.0` and `simplibs-validate>=1.3.0`.

---

## [1.0.0] - 2026-12-24

First stable release.

### ⚠️ Breaking changes

* **Error names** now have the form `ACTIONS_DOMAIN_..._ERROR`, for example
  `GUARD_CONDITION_FAILED` is `ACTIONS_GUARD_CONDITION_FAILED_ERROR` and
  `ASYNC_ACTION_REQUIRES_ACALL` is `ACTIONS_CALL_REQUIRES_ACALL_ERROR`. Code that compares
  `error_name` has to be updated; the full list is in the README.
* **A pipeline that holds an async step is run only through `acall`.** A sync call is refused before
  any step runs, also where the data would not have reached the async step (`branch`, `fallback`,
  `for_each` over an empty input).
* **Containers store actions.** `.steps`, `.branches`, `.action`, `.then_branch`, `.else_branch` and
  `.on_error` hold `Action` instances, turned into actions once at construction.

### ✨ Added

* `ACTIONS_CREATOR_UNREADABLE_SIGNATURE_ERROR` for a callable without a readable signature (`int`),
  which used to raise a bare `ValueError`.

### 🐛 Fixed

* Generated docstrings name a union as `int | str` on Python 3.14 too, not as `Union`.
* Error cards raised inside generated methods point at the line of the caller, not at `<string>`.

### 📋 Improved

* Internal folders renamed to follow the layout of the ecosystem (`_commons`, `_validations`, `_tools`).
* Tests: contracts for every container, whole cards for the raisers, coverage enforced at 100 %,
  `pytest-asyncio` is no longer needed.
* Documentation: examples run as written, code excerpts match the sources.

---

## [0.2.3] - 2026-11-18

### 🔄 Changed

* **`assert_action` raises `ValueError` for checks that would silently never run.** A test that asks
  for a check which cannot run is a mistake of the test, and used to stay green for the wrong reason.
  The call now fails before any check with a message naming the option:
  `invalid_init_params` without `action_class`; `expected_input_type`, `expected_output_type` or
  `invalid_init_params` together with `deep_check=False`; `expected_outputs` without `valid_values`.
  **Behavior change** of the testing helper: the old tests that documented the silent skip were
  rewritten to expect the `ValueError`.
* **`assert_action_alias` raises `ValueError` when only one of `sample_action` and `expected_output`
  is given** (the smoke test needs both and would silently not run). An alias is checked on identity
  alone by giving neither.
* **`assert_action_alias` subtest names** now carry the alias name, `{intro}[alias] test_alias_is_canonical`
  and `{intro}[alias] test_smoke_run`, so two calls in one test can be told apart.
* **Failure messages**: the plain `assert` statements of the testing package now say what was expected
  (pytest does not rewrite the asserts of an installed package, so they failed with an empty text).

### ✨ Added

* **Async smoke run in `assert_action_alias`**: a native-async `sample_action` is run through `acall`
  (its `__call__` is only a misuse guard).

### 📋 Improved

* **Tests**: new tests for the guards and for the alias subtest names and async smoke run; two tests
  rewritten from "silently skipped" to "raises `ValueError`".

---

## [0.2.2] - 2026-10-15

### 🐛 Fixed

* **Generated actions logged under a logger named `unknown`.** The `act` built by `create_act`
  had no `__module__` (an `exec`-built function has none), so `log_this` fell back to `"unknown"`
  for every action and the records never followed the application's own logging configuration.
  `act` now carries its source function's `__module__`, so records appear under the module where
  the source function lives.
* **`for_each` consumed generators.** `data: Iterable[Any]` made the validation walk the input
  twice, so a generator reached the body exhausted and the result was silently `[]`. The input is
  now annotated as plain `Iterable`: a generator is processed lazily item by item on the
  synchronous path, the same input `acall` already accepted.
* `create_action` no longer fails with an `AttributeError` for a source callable without a
  `__name__` (e.g. `functools.partial` together with `class_name`); the generated `act` keeps
  its own name in that case.

### 🔄 Changed

* **`create_action` now validates its own arguments** (`@validate_call`). A non-callable `func`
  or a wrongly typed option (e.g. `use_logging="no"`, previously silently truthy) raises a
  structured `ValidationError` instead of a raw `TypeError` or being ignored. `_validate_call=False`
  bypasses the check.
* Validation errors of a generated action now name the action (`Function Greet.__call__()`
  instead of `Function __call__()`): the generated `__init__`, `__call__` and `acall` carry
  `<ClassName>.<method>` as `__qualname__`. The context of errors raised by `act` also carries
  the module of the source function.

### 📚 Documentation

* Documented which logger an action logs to, and that `log_this` shortens large values.
* Corrected the exception raised when an async action is called synchronously: it is a
  `ParamError` (`ASYNC_ACTION_REQUIRES_ACALL`), not `AsyncActionRequiresAcallError`.
* `&` / `parallel`: documented that branches run concurrently only through `acall`, one after
  another when called synchronously.
* `for_each`: documented that a generator is accepted.

---

## [0.2.1] - 2026-10-14

### 🐛 Fixed

* `assert_action_output` and `assert_action_raises`: with `is_async=None` they now read
  `action.is_async` instead of `inspect.iscoroutinefunction(action.acall)`, which was true for
  every action (the base `Action.acall` is always `async def`). A sync action called directly
  through these blades was tested via the async thread bridge instead of its real `__call__`.
  (`assert_action` itself was not affected — it always passed `is_async` explicitly.)

### 🔄 Changed

* Requires `simplibs-validate>=0.3.1` and `simplibs-rules>=0.4.0`. `log_this` now shortens large
  arguments and results by default, so logged actions no longer write whole large collections.

### 📚 Documentation

* `README_ACTION.md`: aligned the "Under the hood" snippets with the code (keyword arguments in
  `compose`/`fallback`/`guard`/`lambda_action`, `acall` implementation).
* `README_TESTING_ASSERT_ACTION.md`: async auto-detection reads `action.is_async`.

---

## [0.2.0] - 2026-09-28

### ✨ Added

#### Async Execution Support (`acall`)

* Native async support via `acall` across the `Action` interface and core
  containers.
* Synchronous misuse guard: invoking `action(data)` on an async-sourced Action
  explicitly raises a structured `ParamError` (via
  `raise_async_action_requires_acall_error`) directing the user to
  `await action.acall(data)`.

#### Testing Ecosystem Updates (`simplibs.actions.testing`)

* **Sync & Native Async Dual Support**: `assert_action`, `assert_action_output`,
  and `assert_action_raises` transparently support testing both sync and async
  actions (driven via `asyncio.run(action.acall(data))`).
* **Sync-Misuse Guard Verification**: `assert_action` automatically verifies the
  `ParamError` misuse guard when `deep_check` is enabled on an async action.

---

## [0.1.0] - 2026-09-25

### ✨ Added

#### Core `Action` Class

* `Action` — abstract base class for every pipeline step; `__call__` is its sole
  abstract method
* Operator-based composition: `>>`/`then` (sequence), `&` (parallel), `|` (fallback),
  plus their reflected counterparts (`__rrshift__`, `__rand__`, `__ror__`) so a
  `simplibs-rules` `Rule` composes directly with an `Action` on either side
  (`rule >> action`, `rule & action`, ...)
* `Action.resolve_action` — the single normalization point converting an `Action`, a
  `Rule`, or any plain callable into a real `Action` instance
* `__not_rule__` hook, preventing `Rule.__and__`/`__or__` from silently absorbing an
  `Action` as a plain boolean predicate

#### Dynamic Action Construction

* `create_action()` — builds a fully-typed `Action` subclass from an ordinary function
  via `exec`-based codegen, mirroring `dataclasses`' own `__init__` synthesis technique
* `@to_action` — the decorator front door over `create_action`, usable bare
  (`@to_action`) or parametrized (`@to_action(main_param=..., class_name=..., ...)`)
* `use_validations` — wraps the generated `__init__`/`__call__`/`act` with
  `simplibs-validate`'s `validate_call`, and exposes `_input_type`/`_output_type`
  introspection on the resulting class
* `use_logging` — wraps `act` with `simplibs-validate`'s `log_this` for
  entry/exit/timing/exception logging
* `main_param` — selects any parameter (not just the first) as the pipeline's main
  input; every other parameter becomes constructor configuration
* Automatic peeling of any pre-existing `@validate_call`/`@log_this` layers on the
  source function, at any depth or interleaving order, before re-wrapping
  (`unwrap_log_this_and_validate_call`)
* Structured, `simplibs-exception`-style diagnostics for every misuse case:
  unsupported parameter kinds (`*args`/`**kwargs`/positional-only), missing or
  unsupported type annotations, an already-instantiated `Action` passed back into
  `create_action`, and an unresolvable `main_param` name

#### Built-in Containers

* **Flow control**: `guard` (hard gate), `branch` (soft conditional), `for_each`
  (per-item mapping over an iterable)
* **Operators**: `sequence`, `parallel`, `fallback`, plus their self-flattening
  variants `SequenceCompose`/`ParallelCompose` (what `>>`/`&` actually build under the
  hood, keeping chained compositions flat instead of nesting)
* **Primitives**: `identity`, `constant`
* **Wrappers**: `lambda_action`, `tap`, `retry`, `log_action`
* Descriptive aliases for every container above (`guarded_action`, `conditional_action`,
  `apply_to_each`, `run_in_sequence`, `run_in_parallel`, `try_or_fallback`,
  `pass_through`, `replace_with`, `callable_action`, `run_side_effect`,
  `retry_on_failure`, `log_step`) — each a true identity alias (`alias = canonical`),
  never a wrapper or copy

#### Testing Ecosystem

* `simplibs.actions.testing` — a dedicated testing package, mirroring
  `simplibs-exception`'s and `simplibs-rules`' own testing toolkits
* `assert_action()` — master orchestrator auditing any `Action`'s deterministic
  execution contract in one call: valid-input output correctness, invalid-input raise
  behavior, `_input_type`/`_output_type` declaration, and (opt-in) constructor
  misuse guarding
* `assert_action_output`, `assert_action_raises`, `assert_action_io_types`,
  `assert_action_construction` — the individually reusable blades behind
  `assert_action`
* `assert_action_alias()` — lightweight identity + end-to-end smoke-test verification
  for every alias in this library

#### Dependencies

* `simplibs-rules` — the `Rule` abstraction actions compose with directly, and the
  engine behind `guard`'s condition checking
* `simplibs-validate` — `validate_call`/`log_this`, applied to every generated
  `Action`
* `simplibs-exception` — structured diagnostic cards, and the testing primitives
  `assert_action` is built on
* `simplibs-types` — `tuple_not_empty`, used as the annotation on `sequence`'s
  `steps` and `parallel`'s `branches`

---

## Legend

* 🔄 **Changed** — modifications to existing functionality
* ✨ **Added** — new features and components
* 🐛 **Fixed** — bug fixes
* 📋 **Improved** — enhancements to existing features
* ⚠️ **Deprecated** — deprecated functionality (not used yet in this project)
* 🗑️ **Removed** — removed functionality (not used yet in this project)
