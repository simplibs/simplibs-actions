import inspect
from typing import Any, Callable
# Outers
from ..._commons import is_async_callable
# Inners
from ._validations import raise_async_logger
from .._commons.container import container


def _check(self) -> None:
    """Refuse a wrong configuration at construction."""

    # 1. Fail at construction, not at the first call
    if is_async_callable(self.logger):
        raise_async_logger(self.logger)


@container(_check_init=_check)
def log_action(
    data: Any,
    logger: Callable[[Any], Any],
    message: str | None = None,
) -> Any:
    """
    Logs `data` at one point in a pipeline and passes it through unchanged.

    Init Params:
        logger (Callable[[Any], None]): Receives the message/data to log.
        message (str | None): Optional label prefixed to the logged value.

    Main Param:
        data (Any): The value observed and passed through.

    Output:
        Any: The same `data`, unchanged.

    Observes and logs data flowing through a specific step in a pipeline without
    modifying the data stream.

    Example:
        >>> log_action(logger=print, message="after parse")(parsed)
    """

    # 1. Log with custom message prefix if provided
    if message:
        result = logger(f"{message}: {data!r}")

    # 2. Log data directly without prefix
    else:
        result = logger(data)

    # 3. `lambda v: alog(v)` is async without looking like it
    if inspect.iscoroutine(result):
        result.close()
        raise_async_logger(logger)

    # 4. Pass original data through unchanged
    return data


_DESIGN_NOTES = """
# log_action — observes data at one pipeline point

## Purpose
`log_action` acts as a transparent observation tap inside action chains. It passes incoming
`data` through completely untouched while sending formatted output to the supplied `logger`.

## Alias
This container is also aliased as `log_step` in `wrappers/aliases/log_step.py` for pipelines
where `log_step` reads more naturally in a sequence.

## A logger that hands back a coroutine
`is_async_callable` cannot see through `lambda v: alog(v)`, so the result of the logger is
checked too. Only a coroutine is refused: a `Task` is already scheduled and does run.
"""