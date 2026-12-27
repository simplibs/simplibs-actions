import inspect
from typing import Any, Callable
from simplibs.exception import ParamError
from simplibs.validate import validate_call


def wrap_validated(func: Callable[..., Any], settings: dict[str, Any]) -> Callable[..., Any]:
    """Apply `validate_call` with the settings that concern the parameters of `func`.

    Args:
        func: A generated function, which holds all or part of the source parameters.
        settings: Keyword options of `validate_call` for the whole source function.

    Returns:
        The wrapped function.
    """

    # 1. `validate_call` refuses a name the function does not have
    names = set(inspect.signature(func).parameters) - {"self", "_validate_call"}
    options = dict(settings)
    if options.get("check") is not None:
        options["check"] = tuple(name for name in options["check"] if name in names)
    if options.get("overrides") is not None:
        options["overrides"] = {
            name: rule for name, rule in options["overrides"].items() if name in names
        }

    # 2. It also refuses `materialize_iterators` without an `Iterable[T]` parameter
    try:
        return validate_call(func, **options)
    except ParamError as error:
        if error.error_name != "VALIDATE_CALL_NO_ITERABLE_PARAM_ERROR":
            raise

    return validate_call(func, **{**options, "materialize_iterators": False})


_DESIGN_NOTES = """
# wrap_validated

## Purpose
Each generated function holds a part of the source parameters: `__init__` the settings of
the instance, `__call__` and `acall` the main one, `act` all of them. One set of
`validate_call` options is cut down to fit each.
"""
