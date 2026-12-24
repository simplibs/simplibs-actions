from simplibs.exception import ParamError
from typing import Any
import pytest

from simplibs.actions.base_class import Action
from simplibs.actions.decorator.to_action import to_action
from simplibs.actions.testing.assert_action import assert_action


@to_action
def _double(data: int) -> int:
    return data * 2


class _SyncOnlyDouble(Action):
    """Hand-written sync action. Its async channel fails loudly, so a test that
    (wrongly) goes through `acall` is caught immediately."""

    def __call__(self, data, /):
        return data * 2

    async def acall(self, data, /):
        raise AssertionError("acall must not be used to test a sync action")


class _SyncOnlyRaising(Action):
    """Hand-written sync action raising ValueError; its async channel fails with a different error."""

    def __call__(self, data, /):
        raise ValueError("boom")

    async def acall(self, data, /):
        raise AssertionError("acall must not be used to test a sync action")


class _NativeAsyncDouble(Action):
    """Hand-written native-async action: __call__ is the misuse guard, acall does the work."""

    is_async = True

    def __call__(self, data, /):
        raise RuntimeError("use acall")

    async def acall(self, data, /):
        return data * 2


# ==============================================================================
# 1. TYPE GUARD
# ==============================================================================

def test_assert_action_rejects_non_action_target(subtests: Any) -> None:
    with pytest.raises(AssertionError):
        assert_action(subtests, 42, verbose=False)


# ==============================================================================
# 2. OUTPUT & RAISES CHECKS
# ==============================================================================

def test_assert_action_runs_output_check_when_valid_values_given(subtests: Any) -> None:
    action = _double()
    assert_action(
        subtests,
        action,
        valid_values=[1, 2],
        expected_outputs=[2, 4],
        verbose=False,
    )


def test_assert_action_requires_expected_outputs_alongside_valid_values(subtests: Any) -> None:
    action = _double()
    with pytest.raises(ParamError) as caught:
        assert_action(
            subtests,
            action,
            valid_values=[1, 2],
            verbose=False,
        )
    assert caught.value.error_name == "ACTIONS_TESTING_INVALID_USAGE_ERROR"


def test_assert_action_runs_raises_check_when_invalid_values_given(subtests: Any) -> None:
    @to_action
    def _reciprocal(data: float) -> float:
        if data == 0:
            raise ZeroDivisionError("cannot divide by zero")
        return 1 / data

    action = _reciprocal()

    # 0.0, not 0 — an int would be rejected by validate_call's own type check
    # (ValidationError) before ever reaching the ZeroDivisionError in the function body.
    assert_action(
        subtests,
        action,
        invalid_values=[0.0],
        expected_exception_type=ZeroDivisionError,
        verbose=False,
    )


# ==============================================================================
# 3. deep_check — _input_type / _output_type
# ==============================================================================

def test_assert_action_deep_check_true_passes_when_io_types_declared(subtests: Any) -> None:
    action = _double()
    assert_action(subtests, action, verbose=False)


def test_assert_action_deep_check_true_fails_when_io_types_undeclared(subtests: Any) -> None:
    @to_action(use_validations=False)
    def _loose(data):
        return data

    action = _loose()

    with pytest.raises(AssertionError):
        assert_action(subtests, action, verbose=False)


def test_assert_action_deep_check_false_skips_io_types(subtests: Any) -> None:
    @to_action(use_validations=False)
    def _loose(data):
        return data

    action = _loose()

    # Would fail under deep_check=True (no _input_type declared); must pass with deep_check=False.
    assert_action(
        subtests,
        action,
        deep_check=False,
        verbose=False,
    )


def test_assert_action_checks_expected_io_types_when_given(subtests: Any) -> None:
    assert_action(
        subtests,
        _double(),
        expected_input_type=int,
        expected_output_type=int,
        verbose=False,
    )


def test_assert_action_fails_on_wrong_expected_input_type(subtests: Any) -> None:
    with pytest.raises(AssertionError):
        assert_action(subtests, _double(), expected_input_type=str, verbose=False)


# ==============================================================================
# 4. deep_check — constructor guard
# ==============================================================================

def test_assert_action_runs_construction_check_when_opted_in(subtests: Any) -> None:
    @to_action
    def _greet(data: dict, prefix: str) -> str:
        return f"{prefix}, {data['name']}!"

    action = _greet(prefix="Hi")

    assert_action(
        subtests,
        action,
        action_class=_greet,
        invalid_init_params=[((), {"prefix": 123})],
        verbose=False,
    )


def test_assert_action_rejects_init_params_without_action_class(subtests: Any) -> None:
    action = _double()

    with pytest.raises(ParamError) as caught:
        assert_action(
            subtests,
            action,
            invalid_init_params=[((), {"bogus": 1})],
            verbose=False,
        )
    assert caught.value.error_name == "ACTIONS_TESTING_INVALID_USAGE_ERROR"


def test_assert_action_rejects_init_params_with_deep_check_false(subtests: Any) -> None:
    # Verify that the construction sweep is never silently skipped by deep_check=False: ValueError.
    # The 'invalid' init params below are in fact valid, so a sweep that ran would fail; the call must
    # be rejected before that, because the sweep would otherwise never run and the test look green.

    @to_action
    def _greet(data: dict, prefix: str) -> str:
        return f"{prefix}, {data['name']}!"

    with pytest.raises(ParamError) as caught:
        assert_action(
            subtests,
            _greet(prefix="Hi"),
            action_class=_greet,
            invalid_init_params=[((), {"prefix": "perfectly-valid"})],
            deep_check=False,
            verbose=False,
        )
    assert caught.value.error_name == "ACTIONS_TESTING_INVALID_USAGE_ERROR"


# ==============================================================================
# 5. ASYNC
# ==============================================================================

def test_assert_action_supports_async_action(subtests: Any) -> None:
    @to_action
    async def _async_double(data: int) -> int:
        return data * 2

    action = _async_double()

    assert_action(
        subtests,
        action,
        valid_values=[1, 2],
        expected_outputs=[2, 4],
        verbose=False,
    )


def test_assert_action_respects_explicit_is_async(subtests: Any) -> None:
    @to_action
    async def _async_double(data: int) -> int:
        return data * 2

    assert_action(
        subtests,
        _async_double(),
        valid_values=[1],
        expected_outputs=[2],
        is_async=True,
        verbose=False,
    )


def test_assert_action_async_deep_check_verifies_sync_misuse_guard(subtests: Any) -> None:
    @to_action
    async def _async_greet(data: str) -> str:
        return f"Hello {data}"

    action = _async_greet()

    # deep_check=True + valid_values will invoke action("World") synchronously inside assert_action,
    # which triggers raise_async_action_requires_acall_error (ParamError) and passes the check.
    assert_action(
        subtests,
        action,
        valid_values=["World"],
        expected_outputs=["Hello World"],
        deep_check=True,
        verbose=False,
    )


def test_assert_action_uses_sync_channel_for_sync_action(subtests: Any) -> None:
    # Verify a sync action is tested through __call__, both for outputs and for raises.
    # Regression: async detection must read `action.is_async`; `iscoroutinefunction(action.acall)`
    # is True for every action (the base `Action.acall` is always `async def`).
    assert_action(
        subtests,
        _SyncOnlyDouble(),
        valid_values=[1, 2],
        expected_outputs=[2, 4],
        deep_check=False,
        verbose=False,
    )
    assert_action(
        subtests,
        _SyncOnlyRaising(),
        invalid_values=[1],
        expected_exception_type=ValueError,
        deep_check=False,
        verbose=False,
    )


def test_assert_action_uses_async_channel_for_flagged_action(subtests: Any) -> None:
    assert_action(
        subtests,
        _NativeAsyncDouble(),
        valid_values=[1, 2],
        expected_outputs=[2, 4],
        deep_check=False,   # hand-written: no _input_type / sync-misuse ParamError to check
        verbose=False,
    )


# --- guards against silent skips
from contextlib import contextmanager

import pytest

from simplibs.actions.base_class import Action
from simplibs.actions.containers import sequence
from simplibs.actions.decorator.to_action import to_action
from simplibs.actions.testing.assert_action import assert_action
from simplibs.actions.testing.assert_action_alias import assert_action_alias


@to_action
def _double(data: int) -> int:
    return data * 2


class _NativeAsyncDouble(Action):
    """Native-async action: __call__ is the misuse guard, acall does the work."""

    is_async = True

    def __call__(self, data, /):
        raise RuntimeError("use acall")

    async def acall(self, data, /):
        return data * 2


class _RecordingSubtests:
    """Records the names of the subtests."""

    def __init__(self) -> None:
        self.names: list[str] = []

    @contextmanager
    def test(self, name: str):
        self.names.append(name)
        yield


# ==============================================================================
# assert_action
# ==============================================================================

def test_assert_action_rejects_expected_outputs_without_valid_values(subtests: Any) -> None:
    with pytest.raises(ParamError) as caught:
        assert_action(subtests, _double(), expected_outputs=[2], verbose=False)
    assert caught.value.error_name == "ACTIONS_TESTING_INVALID_USAGE_ERROR"


def test_assert_action_rejects_expected_input_type_with_deep_check_false(subtests: Any) -> None:
    with pytest.raises(ParamError) as caught:
        assert_action(subtests, _double(), expected_input_type=int, deep_check=False, verbose=False)
    assert caught.value.error_name == "ACTIONS_TESTING_INVALID_USAGE_ERROR"


def test_assert_action_rejects_expected_output_type_with_deep_check_false(subtests: Any) -> None:
    with pytest.raises(ParamError) as caught:
        assert_action(subtests, _double(), expected_output_type=int, deep_check=False, verbose=False)
    assert caught.value.error_name == "ACTIONS_TESTING_INVALID_USAGE_ERROR"


def test_assert_action_deep_check_false_alone_is_still_valid(subtests: Any) -> None:
    assert_action(subtests, _double(), valid_values=[2], expected_outputs=[4], deep_check=False, verbose=False)


# ==============================================================================
# assert_action_alias
# ==============================================================================

def test_alias_rejects_sample_action_without_expected_output(subtests: Any) -> None:
    with pytest.raises(ParamError) as caught:
        assert_action_alias(subtests, alias=sequence, canonical=sequence, sample_action=_double(), verbose=False)
    assert caught.value.error_name == "ACTIONS_TESTING_INVALID_USAGE_ERROR"


def test_alias_rejects_expected_output_without_sample_action(subtests: Any) -> None:
    with pytest.raises(ParamError) as caught:
        assert_action_alias(subtests, alias=sequence, canonical=sequence, expected_output=4, verbose=False)
    assert caught.value.error_name == "ACTIONS_TESTING_INVALID_USAGE_ERROR"


def test_alias_identity_only_is_still_valid(subtests: Any) -> None:
    assert_action_alias(subtests, alias=sequence, canonical=sequence, verbose=False)


def test_alias_smoke_run_goes_through_acall_for_an_async_action() -> None:
    assert_action_alias(
        _RecordingSubtests(),
        alias=sequence,
        canonical=sequence,
        sample_action=_NativeAsyncDouble(),
        sample_input=5,
        expected_output=10,
        verbose=False,
    )


def test_alias_subtest_names_carry_the_alias_name_and_intro() -> None:
    subtests = _RecordingSubtests()

    assert_action_alias(
        subtests,
        alias=sequence,
        canonical=sequence,
        sample_action=_double(),
        sample_input=3,
        expected_output=6,
        intro="case 1: ",
        verbose=True,
    )

    name = getattr(sequence, "__name__", type(sequence).__name__)
    assert subtests.names == [
        f"case 1: [{name}] test_alias_is_canonical",
        f"case 1: [{name}] test_smoke_run",
    ]

from simplibs.actions import Action, SimplibsActionsError, identity


@pytest.mark.parametrize("kwargs", [
    {"expected_exception_type": TypeError},
    {"action_class": Action},
    {"invalid_init_params": [((), {})]},
])
def test_assert_action_refuses_half_given_checks(subtests: Any, kwargs) -> None:
    with pytest.raises(SimplibsActionsError) as caught:
        assert_action(subtests, identity(), **kwargs, verbose=False)
    assert caught.value.error_name == "ACTIONS_TESTING_INVALID_USAGE_ERROR"


class _AsyncThatAllowsSync(Action):
    is_async = True
    _input_type = int
    _output_type = int

    def __call__(self, data: int, /) -> int:
        return data

    async def acall(self, data: int, /) -> int:
        return data


def test_an_async_action_that_answers_a_sync_call_fails_the_contract(subtests: Any) -> None:
    with pytest.raises(pytest.fail.Exception):
        assert_action(
            subtests,
            _AsyncThatAllowsSync(),
            valid_values=[1],
            expected_outputs=[1],
            verbose=False,
        )


def test_assert_action_fails_on_wrong_expected_output_type(subtests: Any) -> None:
    with pytest.raises(AssertionError):
        assert_action(subtests, _double(), expected_output_type=str, verbose=False)
