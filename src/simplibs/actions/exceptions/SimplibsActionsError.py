class SimplibsActionsError(Exception):
    """Marks every exception raised by simplibs-actions.

    It is mixed into each error card the library raises, so a caller can catch
    everything that came from this library with one `except SimplibsActionsError`,
    next to the card's own class (`ParamError`) and the builtin it wraps
    (`TypeError` / `ValueError`).
    """


_DESIGN_NOTES = """
# SimplibsActionsError — Origin Marker of simplibs-actions

## Purpose
A label, not a card. Always the first element of a card's `exception=` tuple.
Exceptions raised by a `Rule` or by the person's own code do not carry it.
"""
