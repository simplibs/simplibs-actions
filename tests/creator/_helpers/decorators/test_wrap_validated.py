import pytest
from simplibs.exception import ParamError, ValidationError
from simplibs.actions.creator._helpers.decorators import wrap_validated


def _function(data: int) -> int:
    return data


def test_names_of_other_parameters_are_left_out() -> None:
    wrapped = wrap_validated(_function, {"check": ("data", "other"), "overrides": {"other": bool}})
    with pytest.raises(ValidationError):
        wrapped("x")


def test_materialize_iterators_is_dropped_without_an_iterable_parameter() -> None:
    assert wrap_validated(_function, {"materialize_iterators": True})(1) == 1


def test_other_configuration_errors_pass_through() -> None:
    with pytest.raises(ParamError):
        wrap_validated(_function, {"check_return": "yes"})
