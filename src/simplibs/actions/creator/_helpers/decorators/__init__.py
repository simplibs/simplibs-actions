from .merge_exceptions import merge_exceptions
from .wrap_validated import wrap_validated


__all__ = [
    "merge_exceptions",
    "wrap_validated",
]


_DESIGN_NOTES = """
# decorators

## Purpose
Applies the settings of the decorators that `create_action` peels off its source function
to the layers it builds itself.

## Contents
| Name | Type | Description |
|---|---|---|
| `merge_exceptions` | Function | Joins the markers of the decorator and of `exception=`. |
| `wrap_validated` | Function | `validate_call` with the part of the settings that fits one generated function. |
"""
