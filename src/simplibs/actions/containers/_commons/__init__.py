from .as_action import as_action
from .as_predicate import as_predicate
from .gather_or_cancel import gather_or_cancel
from .container import container
from ._validations import raise_one_shot_iterator, raise_empty_exceptions


_DESIGN_NOTES = """
# Action Container Helpers Sub-Package

## Purpose
Internal resolution and adaptation helpers used across action containers to normalize
arbitrary runnables into unified `Action` instances and condition inputs into executable predicates.

## Internal Components Registry

| Component      | Type     | Description                                                                     |
| :------------- | :------- | :------------------------------------------------------------------------------ |
| `container` | Function | Builds a built-in container from a function. |
| `raise_one_shot_iterator` | Function | The card for a one-shot iterator used twice. |
| `raise_empty_exceptions` | Function | The card for `exceptions=()`. |
| `as_action`    | Alias    | Direct shorthand for `Action.resolve_action` to normalize runnables to Actions. |
| `as_predicate` | Function | Normalizes `Rule` instances or callables into unified boolean-returning methods.|
| `_validations` | Folder | The error cards of this folder. |
| `gather_or_cancel` | Function | `asyncio.gather` that cancels the other tasks when one fails. |
"""