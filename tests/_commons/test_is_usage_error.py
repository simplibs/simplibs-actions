from simplibs.actions._commons import is_usage_error
from simplibs.actions._validations import raise_async_action_requires_acall_error


def test_usage_error_is_recognized() -> None:
    try:
        raise_async_action_requires_acall_error(len)
    except TypeError as error:
        assert is_usage_error(error)


def test_ordinary_errors_are_not() -> None:
    assert not is_usage_error(ValueError())
