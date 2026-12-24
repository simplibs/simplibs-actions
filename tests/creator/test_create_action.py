import asyncio
import functools
import logging
import pytest
from typing import Any
from simplibs.exception.testing import assert_exception_function
from simplibs.exception.exceptions import ParamError, ValidationError
from simplibs.actions import (
    Action,
    SimplibsActionsError,
    branch,
    constant,
    create_action,
    fallback,
    for_each,
    guard,
    identity,
    lambda_action,
    log_action,
    parallel,
    retry,
    sequence,
    tap,
    to_action,
)
from simplibs.rules import UserRule


def _greet(data: dict, prefix: str = "Hi") -> str:
    """Greet using data['name']."""
    return f"{prefix}, {data['name']}!"


# ==============================================================================
# 1. BUILDING THE CLASS
# ==============================================================================

def test_create_action_builds_working_action_class() -> None:
    Greet = create_action(_greet)

    assert issubclass(Greet, Action)

    instance = Greet(prefix="Hello")
    assert instance({"name": "Bob"}) == "Hello, Bob!"


def test_create_action_default_class_name_and_parameter_defaults() -> None:
    Greet = create_action(_greet)

    assert Greet.__name__ == "Greet"

    instance = Greet()
    assert instance({"name": "Ann"}) == "Hi, Ann!"


def test_create_action_honors_class_name_override() -> None:
    Greeting = create_action(_greet, class_name="Greeting")
    assert Greeting.__name__ == "Greeting"


def test_create_action_honors_main_param_override() -> None:
    def _combine(data: dict, note: str = "") -> str:
        return f"{note}:{data}"

    Combine = create_action(_combine, main_param="note")
    instance = Combine(data={"x": 1})
    assert instance("tag") == "tag:{'x': 1}"


def test_create_action_supports_callable_without_name_via_class_name() -> None:
    Tagged = create_action(functools.partial(_greet, prefix="Yo"), class_name="Tagged")

    assert Tagged.__name__ == "Tagged"
    assert Tagged()({"name": "Ann"}) == "Yo, Ann!"


def test_create_action_passes_through_existing_action_subclass() -> None:
    Greet = create_action(_greet)
    assert create_action(Greet) is Greet


def test_create_action_rejects_action_instance(subtests: Any) -> None:
    Greet = create_action(_greet)
    instance = Greet()

    assert_exception_function(
        subtests,
        create_action,
        invalid_params=(instance,),
        exception_type=ParamError,
        label="func",
        exception=(SimplibsActionsError, TypeError),
        verbose=False,
    )


# ==============================================================================
# 2. VALIDATIONS & TYPE INTROSPECTION
# ==============================================================================

def test_create_action_use_validations_false_skips_annotation_requirement() -> None:
    def _loose(data, note="x"):
        return data, note

    Loose = create_action(_loose, use_validations=False)

    instance = Loose(note="y")
    assert instance(1) == (1, "y")
    assert not hasattr(Loose, "_input_type")


def test_create_action_use_validations_true_requires_annotations(subtests: Any) -> None:
    def _loose(data, note: str = "x") -> tuple:
        return data, note

    assert_exception_function(
        subtests,
        create_action,
        invalid_params=(_loose,),
        exception_type=ParamError,
        label="parameter 'data'",
        exception=(SimplibsActionsError, TypeError),
        verbose=False,
    )


def test_create_action_exposes_input_output_type_introspection() -> None:
    Greet = create_action(_greet)

    assert Greet._input_type is dict
    assert Greet._output_type is str


# ==============================================================================
# 3. LOGGING (use_logging)
# ==============================================================================

def test_create_action_logs_under_the_source_functions_module(caplog) -> None:
    # Verify records go to the logger of the module the source function lives in.
    # Regression: the exec-generated `act` used to have no __module__, so log_this logged every
    # generated action under a logger literally named "unknown" — invisible to an application's own
    # logging configuration.
    Greet = create_action(_greet)

    with caplog.at_level(logging.DEBUG):
        Greet()({"name": "Bob"})

    logger_names = {record.name for record in caplog.records}
    assert _greet.__module__ in logger_names
    assert "unknown" not in logger_names


def test_create_action_logs_even_without_validations(caplog) -> None:
    def _loose(data, note="x"):
        return data, note

    Loose = create_action(_loose, use_validations=False)

    with caplog.at_level(logging.DEBUG):
        Loose()(1)

    logger_names = {record.name for record in caplog.records}
    assert _loose.__module__ in logger_names
    assert "unknown" not in logger_names


def test_create_action_use_logging_false_writes_no_records(caplog) -> None:
    Greet = create_action(_greet, use_logging=False)

    with caplog.at_level(logging.DEBUG):
        Greet()({"name": "Bob"})

    own_records = [r for r in caplog.records if r.name in (_greet.__module__, "unknown")]
    assert own_records == []


def test_create_action_logging_shortens_large_values(caplog) -> None:
    def _count(data: list) -> int:
        return len(data)

    Count = create_action(_count)

    with caplog.at_level(logging.DEBUG):
        assert Count()(list(range(500))) == 500

    assert "(500 items)" in caplog.text
    assert "[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, ...]" in caplog.text


@pytest.mark.parametrize(
    "flags",
    [
        {},
        {"use_logging": False},
        {"use_validations": False},
        {"use_validations": False, "use_logging": False},
    ],
)
def test_create_action_generated_act_carries_source_module(flags) -> None:
    Greet = create_action(_greet, **flags)

    assert Greet.act.__module__ == _greet.__module__


# ==============================================================================
# 4. ASYNC SOURCE
# ==============================================================================

def test_create_action_async_source_builds_async_action_class() -> None:
    async def _async_greet(data: dict, prefix: str = "Hi") -> str:
        return f"{prefix}, {data['name']}!"

    AsyncGreet = create_action(_async_greet)

    assert issubclass(AsyncGreet, Action)
    assert AsyncGreet._input_type is dict
    assert AsyncGreet._output_type is str

    instance = AsyncGreet(prefix="Hello")

    # Calling synchronously via __call__ must raise ParamError
    with pytest.raises(ParamError) as caught:
        instance({"name": "Bob"})
    assert caught.value.error_name == "ACTIONS_CALL_REQUIRES_ACALL_ERROR"


def test_create_action_async_source_executes_via_acall() -> None:
    async def run() -> None:
        async def _async_greet(data: dict, prefix: str = "Hi") -> str:
            return f"{prefix}, {data['name']}!"

        AsyncGreet = create_action(_async_greet)
        instance = AsyncGreet(prefix="Hello")

        result = await instance.acall({"name": "Bob"})
        assert result == "Hello, Bob!"

    asyncio.run(run())


def test_create_action_async_source_logs_under_the_source_functions_module(caplog) -> None:
    async def run() -> None:
        async def _async_greet(data: dict, prefix: str = "Hi") -> str:
            return f"{prefix}, {data['name']}!"

        AsyncGreet = create_action(_async_greet)

        with caplog.at_level(logging.DEBUG):
            await AsyncGreet().acall({"name": "Bob"})

        logger_names = {record.name for record in caplog.records}
        assert _async_greet.__module__ in logger_names
        assert "unknown" not in logger_names

    asyncio.run(run())


# ==============================================================================
# 5. NAMING OF THE GENERATED METHODS
# ==============================================================================

def test_create_action_methods_are_named_after_the_class() -> None:
    Greet = create_action(_greet)

    assert Greet.__init__.__qualname__ == "Greet.__init__"
    assert Greet.__call__.__qualname__ == "Greet.__call__"


def test_create_action_honors_class_name_in_method_names() -> None:
    Greeting = create_action(_greet, class_name="Greeting")

    assert Greeting.__call__.__qualname__ == "Greeting.__call__"


def test_create_action_act_keeps_source_function_name() -> None:
    Greet = create_action(_greet)

    assert Greet.act.__name__ == "_greet"


def test_create_action_async_acall_is_named_after_the_class() -> None:
    async def run() -> None:
        async def _async_greet(data: dict, prefix: str = "Hi") -> str:
            return f"{prefix}, {data['name']}!"

        AsyncGreet = create_action(_async_greet)

        assert AsyncGreet.acall.__qualname__ == "AsyncGreet.acall"

    asyncio.run(run())


def test_create_action_validation_error_names_the_action() -> None:
    Greet = create_action(_greet)

    with pytest.raises(ValidationError) as excinfo:
        Greet()(42)

    assert "Greet.__call__" in str(excinfo.value)


# ==============================================================================
# 6. create_action VALIDATES ITS OWN ARGUMENTS (@validate_call)
# ==============================================================================

def test_create_action_rejects_wrongly_typed_option() -> None:
    with pytest.raises(ValidationError):
        create_action(_greet, use_logging="no")  # type: ignore[arg-type]


def test_create_action_validation_can_be_bypassed() -> None:
    Greet = create_action(_greet, use_logging="no", _validate_call=False)  # type: ignore[arg-type]

    assert issubclass(Greet, Action)


def test_create_action_rejects_non_callable() -> None:
    with pytest.raises(ValidationError):
        create_action(42)  # type: ignore[arg-type]


############################################################################
# Cross-cutting guarantees of create_action and the containers built by it
############################################################################


async def double(x):
    return x * 2


async def no(x):
    return False


def run(awaitable):
    return asyncio.run(awaitable)


def error_name(call) -> str:
    with pytest.raises(SimplibsActionsError) as caught:
        call()
    return caught.value.error_name


# --- usage mistakes are never absorbed
@pytest.mark.parametrize("action", [
    fallback(action=double),
    fallback(action=sequence(steps=(double,))),
    retry(action=double),
    fallback(action=lambda x: double(x)),
    lambda_action(func=double) | constant(value=0),
])
def test_sync_call_of_async_step_is_reported(action) -> None:
    assert error_name(lambda: action(1)) == "ACTIONS_CALL_REQUIRES_ACALL_ERROR"


@pytest.mark.parametrize("action", [fallback, retry])
def test_async_path_reports_usage_errors_too(action) -> None:
    step = action(action=guard(rule=lambda v: double(v)))
    assert error_name(lambda: run(step.acall(1))) == "ACTIONS_PREDICATE_ASYNC_ERROR"


def test_lambda_returning_a_non_coroutine_awaitable() -> None:
    class Awaitable:
        def __await__(self):
            yield

    assert error_name(lambda: lambda_action(func=lambda x: Awaitable())(1))
    assert error_name(lambda: guard(rule=lambda x: Awaitable())(1))
    assert run(lambda_action(func=lambda x: double(x)).acall(2)) == 4


# --- configuration is checked at construction
@pytest.mark.parametrize("build, name", [
    (lambda: tap(action=5), "ACTIONS_COMPOSE_INVALID_TARGET_ERROR"),
    (lambda: for_each(action=5), "ACTIONS_COMPOSE_INVALID_TARGET_ERROR"),
    (lambda: fallback(action=identity(), on_error=5), "ACTIONS_COMPOSE_INVALID_TARGET_ERROR"),
    (lambda: branch(condition=bool, then_branch=identity(), else_branch=5), "ACTIONS_COMPOSE_INVALID_TARGET_ERROR"),
    (lambda: sequence(steps=(5,)), "ACTIONS_COMPOSE_INVALID_TARGET_ERROR"),
    (lambda: parallel(branches=(5,)), "ACTIONS_COMPOSE_INVALID_TARGET_ERROR"),
    (lambda: retry(action=identity(), attempts=0), "ACTIONS_RETRY_INVALID_ATTEMPTS_ERROR"),
    (lambda: guard(rule=no), "ACTIONS_PREDICATE_ASYNC_ERROR"),
    (lambda: guard(rule=5), "ACTIONS_PREDICATE_INVALID_TARGET_ERROR"),
    (lambda: branch(condition=identity, then_branch=identity()), "ACTIONS_COMPOSE_CLASS_NOT_INSTANCE_ERROR"),
    (lambda: branch(condition=lambda_action(func=double), then_branch=identity()), "ACTIONS_PREDICATE_ASYNC_ERROR"),
    (lambda: log_action(logger=double), "ACTIONS_LOG_ACTION_ASYNC_LOGGER_ERROR"),
    (lambda: lambda_action(func=identity), "ACTIONS_COMPOSE_CLASS_NOT_INSTANCE_ERROR"),
    (lambda: identity() >> identity, "ACTIONS_COMPOSE_CLASS_NOT_INSTANCE_ERROR"),
    (lambda: identity() | identity, "ACTIONS_COMPOSE_CLASS_NOT_INSTANCE_ERROR"),
])
def test_broken_configuration_fails_early(build, name) -> None:
    assert error_name(build) == name


# --- is_async of composed pipelines
def test_is_async_follows_the_children() -> None:
    step = lambda_action(func=double)
    for action in (
        identity() >> step, identity() & step, fallback(action=identity(), on_error=step),
        branch(condition=bool, then_branch=identity(), else_branch=step),
        tap(action=step), retry(action=step), for_each(action=step),
    ):
        assert action.is_async
    for action in (identity() >> identity(), fallback(action=identity()), guard(rule=bool)):
        assert not action.is_async


def test_async_containers_validate_and_log_like_sync_ones(caplog) -> None:
    action = sequence(steps=(identity(),))
    with caplog.at_level(logging.DEBUG):
        run(action.acall(1))
    assert "sequence" in caplog.text
    with pytest.raises(ValidationError):
        run(for_each(action=identity()).acall(5))
    assert error_name(lambda: run(for_each(action=identity()).acall(5, _validate_call=False))) == "ACTIONS_FOR_EACH_NOT_ITERABLE_ERROR"
    assert error_name(lambda: for_each(action=identity())(5, _validate_call=False)) == "ACTIONS_FOR_EACH_NOT_ITERABLE_ERROR"


@pytest.mark.parametrize("use_async", [False, True])
def test_type_error_of_a_generator_keeps_its_message(use_async) -> None:
    def broken():
        yield 1
        raise TypeError("mine")

    action = for_each(action=identity())
    with pytest.raises(TypeError, match="mine"):
        run(action.acall(broken())) if use_async else action(broken())


# --- factory
def test_main_param_default_is_kept() -> None:
    @to_action
    def plain(data: int = 7) -> int:
        return data

    @to_action
    async def native(data: int = 8) -> int:
        return data

    assert plain()() == 7
    assert run(plain().acall()) == 7
    assert run(plain().acall(1)) == 1
    assert run(native().acall()) == 8


def test_return_value_is_checked_only_on_request() -> None:
    def wrong(data: int) -> str:
        return data

    assert create_action(wrong)()(1) == 1
    with pytest.raises(ValidationError):
        create_action(wrong, check_return=True)()(1)
    assert error_name(lambda: create_action(wrong, check_return=True, use_validations=False))


def test_string_annotations_are_resolved() -> None:
    def postponed(data: "int") -> "int":
        return data

    assert create_action(postponed)._input_type is int

    def unknown(data: "Missing") -> int:
        return 1

    assert error_name(lambda: create_action(unknown)) == "ACTIONS_CREATOR_UNRESOLVABLE_ANNOTATION_ERROR"


def test_callable_object_with_async_call_is_async() -> None:
    class Job:
        async def __call__(self, data: int) -> int:
            return data

    action = create_action(Job(), class_name="Job", use_validations=False)()
    assert action.is_async
    assert run(action.acall(3)) == 3


@pytest.mark.parametrize("source", [lambda x: x, len])
def test_unusable_names_are_refused(source) -> None:
    if source is len:
        assert error_name(lambda: create_action(source, class_name="not valid", use_validations=False))
    else:
        assert error_name(lambda: create_action(source, use_validations=False)) == "ACTIONS_CREATOR_INVALID_CLASS_NAME_ERROR"


def test_generated_class_has_slots_and_the_source_module() -> None:
    action = constant(value=1)
    assert not hasattr(action, "__dict__")

    @to_action
    def mine(data: int) -> int:
        return data

    assert mine.__module__ == __name__


def test_guard_with_a_rule_keeps_the_rules_error() -> None:
    with pytest.raises(ValidationError) as caught:
        guard(rule=UserRule(lambda v: False))(1)
    assert not isinstance(caught.value, SimplibsActionsError)


# ----------------------------------------------------------------------
# Signatures, error locations and async pipelines
# ----------------------------------------------------------------------
def test_a_callable_without_a_signature_gets_a_card_of_the_library() -> None:
    with pytest.raises(SimplibsActionsError) as caught:
        create_action(int, class_name="ToInt")
    assert caught.value.error_name == "ACTIONS_CREATOR_UNREADABLE_SIGNATURE_ERROR"


@pytest.mark.parametrize("failing", [
    lambda: guard(rule=bool)(0),
    lambda: tap(action=5),
])
def test_an_error_card_points_at_the_caller_and_not_at_generated_code(failing) -> None:
    with pytest.raises(SimplibsActionsError) as caught:
        failing()
    assert "test_create_action.py" in str(caught.value)
    assert "<string>" not in str(caught.value)


async def _async_step(value):
    return value


@pytest.mark.parametrize("build, data", [
    (lambda: branch(condition=bool, then_branch=_async_step), 0),
    (lambda: fallback(action=int, on_error=_async_step), "1"),
    (lambda: for_each(action=_async_step), []),
])
def test_a_pipeline_with_an_async_step_refuses_every_sync_call(build, data) -> None:
    with pytest.raises(SimplibsActionsError) as caught:
        build()(data)
    assert caught.value.error_name == "ACTIONS_CALL_REQUIRES_ACALL_ERROR"


def test_nothing_runs_before_a_sync_call_is_refused() -> None:
    seen: list[int] = []
    pipeline = sequence(steps=(seen.append, _async_step))
    with pytest.raises(SimplibsActionsError) as caught:
        pipeline(1)
    assert caught.value.error_name == "ACTIONS_CALL_REQUIRES_ACALL_ERROR"
    assert seen == []


@pytest.mark.parametrize("build, attribute", [
    (lambda: sequence(steps=(str,)), "steps"),
    (lambda: parallel(branches=(str,)), "branches"),
])
def test_the_steps_are_stored_as_actions(build, attribute) -> None:
    assert all(isinstance(step, Action) for step in getattr(build(), attribute))


@pytest.mark.parametrize("build, failed_steps", [
    (lambda: sequence(steps=(int,)), 1),
    (lambda: parallel(branches=(int,)), 1),
    (lambda: fallback(action=int, on_error=int), 2),
    (lambda: branch(condition=bool, then_branch=int), 1),
    (lambda: for_each(action=int), 1),
    (lambda: retry(action=int), 3),
])
def test_a_composing_container_leaves_the_logging_to_the_steps(build, failed_steps: int, caplog) -> None:
    with caplog.at_level(logging.ERROR), pytest.raises((ValueError, ValidationError)):
        build()("x")
    assert len(caplog.records) == failed_steps


def test_the_action_carries_the_docstring_of_its_source() -> None:
    def source(data: int) -> int:
        """Return the number."""
        return data

    assert create_action(source).__doc__ == "Return the number."
