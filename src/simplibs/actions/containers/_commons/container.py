from typing import Any, Callable, Concatenate, ParamSpec, TypeVar, cast
# Outers
from ...base_class import Action
from ...creator import create_action
from ...exceptions import SimplibsActionsError

P = ParamSpec("P")
R = TypeVar("R")
DataT = TypeVar("DataT")


def container(
    **options: Any,
) -> Callable[[Callable[Concatenate[DataT, P], R]], Callable[P, Action]]:
    """Build a built-in container from the decorated function.

    Args:
        **options: The internal options of `create_action` the container needs.

    Returns:
        A decorator that turns the function into an `Action` class.
    """

    def decorate(func: Callable[Concatenate[DataT, P], R]) -> Callable[P, Action]:
        built = create_action(  # type: ignore[call-overload]
            func,
            exception=SimplibsActionsError,
            _log_exceptions=False,
            **options,
        )
        return cast(Callable[P, Action], built)

    return decorate


_DESIGN_NOTES = """
# container

## Purpose
The one way a built-in container is made. Its type says what `create_action` cannot say for
internal options: the class is constructed with every parameter except the first one.

## Common Settings
Every container marks its errors `SimplibsActionsError` and does not log exceptions: a
failure is often expected and handled by `fallback` or `retry` around it.
"""
