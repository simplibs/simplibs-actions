from typing import Any, NoReturn
from simplibs.exception import ParamError
# Outers
from ...exceptions import SimplibsActionsError


def raise_unreadable_signature(func: Any, cause: Exception) -> NoReturn:
    """Raise the card for a callable whose signature `inspect` cannot read.

    Args:
        func: The source callable.
        cause: The error `inspect.signature` raised.
    """

    # 1. Raise the card, keeping the original reason in the text
    raise ParamError(
        error_name="ACTIONS_CREATOR_UNREADABLE_SIGNATURE_ERROR",
        label="func",
        value=getattr(func, "__name__", type(func).__name__),
        problem=f"The signature of this callable cannot be read: {cause}.",
        expected="A callable with a readable signature, such as a plain function.",
        how_to_fix="Wrap the callable in an annotated function and pass that function instead.",
        exception=(SimplibsActionsError, ValueError),
    )


_DESIGN_NOTES = """
# raise_unreadable_signature — A Callable With No Signature

## Purpose
Many builtins and C callables (`int`, `dict.get` variants) give `inspect` nothing
to read, so no class can be generated from them. Raised by `create_action`, so
the person sees a card of this library and not a bare `ValueError`.
"""
