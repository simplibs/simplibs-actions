# 🧪 `assert_action_alias`

**Identity & Smoke-Test Verification for Alias Objects**

`assert_action_alias` is the dedicated helper for testing the many pure aliases this
library ships (`run_in_sequence`, `run_in_parallel`, `try_or_fallback`,
`guarded_action`, `pass_through`, ...). An alias here is never a wrapper, decorator, or
proxy — it's a direct reference assignment (`run_in_sequence = sequence`) — so testing
one requires verifying only two narrow facts, not re-running the canonical
implementation's own full contract battery.

## 💡 Table of Contents:
> * [⚙️ Architectural Principles](#-architectural-principles)
> * [🔍 Quick Usage Examples](#-quick-usage-examples)
> * [🛠️ Configuration & Parameters](#-configuration--parameters)
> * [📖 Real-World Example](#-real-world-example)

[⬅️ Back to main README](../README.md#-testing-utilities)

---

## ⚙️ Architectural Principles

* **The Two Invariants of an Alias:**
  1. **Memory identity** (`alias is canonical`) — proves zero overhead, zero
     wrapping, and 100% behavioral identity. If this passes, any test covering
     `canonical` transitively covers `alias`.
  2. **End-to-end smoke test** — one execution path confirming the alias module is
     cleanly importable, correctly exposed, and callable in a real pipeline context.
* **Atomic, Deliberately Lightweight:** This function does not test edge cases,
  invalid inputs, or pipeline combinations — those belong exclusively to the
  canonical implementation's own test file (e.g. `sequence`'s full contract lives in
  `test_sequence.py`, not here).
* **Optional Smoke Test:** The identity check always runs. The execution smoke test
  only runs when both `sample_action` and `expected_output` are supplied — an alias
  whose canonical form needs no construction arguments to demonstrate (rare in this
  library) can be checked on identity alone.

[▲ Back to Top](#-assert_action_alias)

---

## 🔍 Quick Usage Examples

```python
from simplibs.actions.containers.operators import sequence
from simplibs.actions.containers.operators.aliases import run_in_sequence
from simplibs.actions.testing import assert_action_alias
from simplibs.actions.containers.primitives import identity
from simplibs.actions.containers.primitives.aliases import pass_through

def test_quick_usage(subtests):
    # 1. Identity and smoke test
    assert_action_alias(
        subtests,
        run_in_sequence, sequence,
        sample_action=run_in_sequence(steps=(str.strip, str.upper)),
        sample_input="  hi  ",
        expected_output="HI",
        verbose=False,
    )

    # 2. Identity only
    assert_action_alias(subtests, pass_through, identity, verbose=False)
```

[▲ Back to Top](#-assert_action_alias)

---

## 🛠️ Configuration & Parameters

### Mandatory Parameters

* **`subtests`** (`Any`): The native pytest subtests fixture manager instance.
* **`alias`** (`Any`): The alias object under test (e.g. `run_in_sequence`).
* **`canonical`** (`Any`): The canonical implementation it should be identical to
  (e.g. `sequence`).

### Optional Parameters

* **`sample_action`** (`Action | None`): An `Action` constructed via `alias`, used for
  the smoke test.
* **`sample_input`** (`Any`): Data passed to `sample_action` during the smoke test.
* **`expected_output`** (`Any`, default `UNSET`): Expected result of
  `sample_action(sample_input)`. The smoke test only runs when this **and**
  `sample_action` are both given.
  Giving only one of the two raises a `ParamError` that is also a `ValueError` (the smoke test would silently not run).
* **`verbose`** (`bool`, default `True`): Registers each check as an isolated pytest
  subtest.
* **`intro`** (`str`, default `""`): Prefix for generated subtest names. They read
  `{intro}[alias name] test_alias_is_canonical` and `{intro}[alias name] test_smoke_run`.

```python
from typing import Any
from simplibs.sentinels import UNSET
from simplibs.actions import Action

def assert_action_alias(
    subtests: Any,
    alias: Any,
    canonical: Any,
    *,
    sample_action: Action | None = None,
    sample_input: Any = None,
    expected_output: Any = UNSET,
    verbose: bool = True,
    intro: str = "",
) -> None: ...
```

**Under the hood:**

```python
    alias_name = getattr(alias, "__name__", type(alias).__name__)
    canonical_name = getattr(canonical, "__name__", type(canonical).__name__)
    prefix = f"{intro}[{alias_name}] "

    # 1. Structural Identity Check (alias is canonical)
    with maybe_subtest(
        subtests,
        name=f"{prefix}test_alias_is_canonical",
        verbose=verbose,
    ):
        assert alias is canonical, (
            f"Alias '{alias_name}' is not the exact same object as '{canonical_name}'."
        )

    # 2. End-to-End Behavioral Smoke Test (only when sample_action and expected_output are given)
    if sample_action is not None:
        with maybe_subtest(
            subtests,
            name=f"{prefix}test_smoke_run",
            verbose=verbose,
        ):
            if getattr(sample_action, "is_async", False):
                result = asyncio.run(sample_action.acall(sample_input))
            else:
                result = sample_action(sample_input)
            assert result == expected_output, (
                f"Alias action result {result!r} did not match expected output {expected_output!r}."
            )
```

[▲ Back to Top](#-assert_action_alias)

---

## 📖 Real-World Example

```python
from simplibs.actions.containers.operators import sequence
from simplibs.actions.containers.operators.aliases import run_in_sequence
from simplibs.actions.testing import assert_action_alias

def test_run_in_sequence_is_a_true_alias(subtests):
    assert_action_alias(
        subtests,
        run_in_sequence, sequence,
        sample_action=run_in_sequence(steps=(str.strip, str.upper)),
        sample_input="  hi  ",
        expected_output="HI",
        verbose=False,
    )
```

One call, per alias, replaces a hand-written `is` assertion plus a separate smoke
test — repeated across every alias this library (or a downstream user) exposes, it's
what keeps every alias provably in sync with its canonical implementation.

[▲ Back to Top](#-assert_action_alias)

---

[⬅️ Back to main README](../README.md#-testing-utilities)
