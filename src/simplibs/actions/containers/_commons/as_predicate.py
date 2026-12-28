import inspect
from typing import Any, Callable
from simplibs.rules import Rule
# Outers
from ..._commons import is_async_callable
from ...base_class.Action import Action
from ..._validations import raise_action_class_not_instance
# Inners
from ._validations import raise_async_predicate, raise_invalid_predicate


def as_predicate(condition: Any) -> Callable[[Any], bool]:
    """Normalize a Rule or a callable into a synchronous predicate.

    Args:
        condition: A `Rule` or a callable returning a truth value.

    Returns:
        The predicate.

    Raises:
        ParamError: `condition` is not callable, is async, or is an Action class.
    """

    # 1. Official Rule instance -> direct method reference (fastest path)
    if isinstance(condition, Rule):
        return condition.is_valid

    if isinstance(condition, type) and issubclass(condition, Action):
        raise_action_class_not_instance(condition)

    if not callable(condition):
        raise_invalid_predicate(condition)

    if is_async_callable(condition) or getattr(condition, "is_async", False) is True:
        raise_async_predicate(condition)

    # 2. A callable may still hand back a coroutine, which is always truthy
    def predicate(value: Any) -> Any:
        result = condition(value)
        if inspect.isawaitable(result):
            if inspect.iscoroutine(result):
                result.close()
            raise_async_predicate(condition)
        return result

    return predicate


_DESIGN_NOTES = """
# as_predicate — shared condition adapter

## Purpose
`guard` and `branch` both need the same thing: "give me a function that
returns bool for `data`", whether `condition`/`rule` arrived as a `Rule`
instance (`is_valid`) or a plain callable. Without this helper, both
containers would carry duplicate validation and resolution logic. Using an
explicit `isinstance(condition, Rule)` check ensures fast and type-safe
method binding.

## Exception Handling
When an invalid predicate (neither a `Rule` nor a callable) is passed,
`raise_invalid_predicate` is triggered to throw a structured exception,
keeping validation error formats consistent across the library.

## Why it doesn't special-case Action
`Action.__call__` is callable too, but this helper treats it like any
other callable — it falls into the `callable(condition)` branch and gets
invoked directly. The result (`Any`, not necessarily `bool`) is then
evaluated by ordinary Python truthiness in `guard`/`branch`. This works,
but gives no guarantee the return value is meaningful as a condition —
left unaddressed here on purpose; if it ever needs constraining, that
belongs in `guard`/`branch` themselves, not this shared helper.

## Relationship to as_action
Sibling in this same `_commons` package — `as_predicate` answers "is this
true?", `as_action` answers "run this over data". Split into two files,
not one file, since each serves a different group of containers,
consistent with the "one item per file" convention across the rest
of the library.
"""