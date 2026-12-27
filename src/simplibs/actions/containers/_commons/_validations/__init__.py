from .raise_async_predicate import raise_async_predicate
from .raise_invalid_predicate import raise_invalid_predicate
from .raise_one_shot_iterator import raise_one_shot_iterator
from .raise_empty_exceptions import raise_empty_exceptions


_DESIGN_NOTES = """
# Action Container Helper Validations Sub-Package

## Purpose
Internal structured exception emission helpers dedicated to validating condition
and predicate inputs used by container helper functions.

## Internal Components Registry

| Component                 | Type     | Description                                                                     |
| :------------------------ | :------- | :------------------------------------------------------------------------------ |
| `raise_empty_exceptions` | Function | The ACTIONS_EMPTY_EXCEPTIONS_ERROR card. |
| `raise_one_shot_iterator` | Function | The ACTIONS_ONE_SHOT_ITERATOR_ERROR card. |
| `raise_invalid_predicate` | Function | Raises a structured `ParamError` when an input is neither a `Rule` nor callable.|
| `raise_async_predicate` | Function | The card for an async predicate. |
"""