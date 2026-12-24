import asyncio
import inspect
import pytest

from simplibs.actions.creator._helpers.creators.create_call import create_call
from simplibs.exception.exceptions import ParamError


def _sample(data: dict, prefix: str = "USR") -> dict:
    return data


def test_create_call_forwards_main_param_and_bound_attributes_to_act() -> None:
    params = list(inspect.signature(_sample).parameters.values())
    main_param, other_params = params[0], params[1:]
    return_annotation = inspect.signature(_sample).return_annotation

    call, acall = create_call(main_param, other_params, return_annotation, is_async=False)
    assert acall is None

    captured = {}

    class _Dummy:
        prefix = "ADMIN"

        def act(self, **kwargs):
            captured.update(kwargs)
            return kwargs

    instance = _Dummy()
    result = call(instance, {"name": "Alice"})

    assert captured == {"data": {"name": "Alice"}, "prefix": "ADMIN", "_validate_call": True}
    assert result == captured


def test_create_call_docstring_describes_param_and_return_type() -> None:
    params = list(inspect.signature(_sample).parameters.values())
    main_param, other_params = params[0], params[1:]
    return_annotation = inspect.signature(_sample).return_annotation

    call, acall = create_call(main_param, other_params, return_annotation, is_async=False)

    assert "data" in call.__doc__
    assert "dict" in call.__doc__


def test_create_call_async_source_call_raises_param_error() -> None:
    params = list(inspect.signature(_sample).parameters.values())
    main_param, other_params = params[0], params[1:]
    return_annotation = inspect.signature(_sample).return_annotation

    call, acall = create_call(main_param, other_params, return_annotation, is_async=True)

    class _Dummy:
        prefix = "ADMIN"

    instance = _Dummy()

    with pytest.raises(ParamError) as caught:
        call(instance, {"name": "Alice"})
    assert caught.value.error_name == "ACTIONS_CALL_REQUIRES_ACALL_ERROR"


def test_create_call_async_source_acall_awaits_act() -> None:
    async def run() -> None:
        params = list(inspect.signature(_sample).parameters.values())
        main_param, other_params = params[0], params[1:]
        return_annotation = inspect.signature(_sample).return_annotation

        call, acall = create_call(main_param, other_params, return_annotation, is_async=True)
        assert acall is not None

        captured = {}

        class _Dummy:
            prefix = "ADMIN"

            async def act(self, **kwargs):
                captured.update(kwargs)
                return kwargs

        instance = _Dummy()
        result = await acall(instance, {"name": "Alice"})

        assert captured == {"data": {"name": "Alice"}, "prefix": "ADMIN", "_validate_call": True}
        assert result == captured

    asyncio.run(run())
