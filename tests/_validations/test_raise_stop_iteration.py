import pytest
from simplibs.exception import ParamError
from simplibs.actions import SimplibsActionsError
from simplibs.actions._validations import raise_stop_iteration


class LibraryError(Exception):
    pass


@pytest.mark.parametrize("marker", [None, LibraryError])
def test_raise_stop_iteration(marker: type[Exception] | None) -> None:
    cause = StopIteration()
    with pytest.raises(ParamError) as caught:
        raise_stop_iteration(cause, exception=marker)
    assert caught.value.error_name == "ACTIONS_STOP_ITERATION_ERROR"
    assert isinstance(caught.value, SimplibsActionsError)
    assert isinstance(caught.value, RuntimeError)
    assert caught.value.__cause__ is cause
    assert isinstance(caught.value, LibraryError) is (marker is not None)
