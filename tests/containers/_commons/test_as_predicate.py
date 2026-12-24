import gc
import warnings
from simplibs.exception import ParamError
import pytest
from simplibs.rules import Rule
from simplibs.actions.containers._commons.as_predicate import as_predicate


class DummyRule(Rule):
    def is_valid(self, data: int) -> bool:
        return data > 0

    def build_exception(self, data, context=""):
        return ValueError(f"Rule failed for {data}: {context}")


def test_as_predicate_extracts_is_valid_from_rule_instance() -> None:
    # Arrange
    rule = DummyRule()

    # Act
    predicate = as_predicate(rule)

    # Assert
    assert predicate(10) is True
    assert predicate(-5) is False
    assert predicate == rule.is_valid


def test_as_predicate_wraps_plain_callable() -> None:
    # Arrange
    is_even = lambda x: x % 2 == 0

    # Act
    predicate = as_predicate(is_even)

    # Assert
    assert predicate(4) is True
    assert predicate(5) is False
    assert predicate(5) == is_even(5)


def test_as_predicate_raises_exception_for_invalid_predicate() -> None:
    # Arrange
    invalid_predicate = "not_a_callable_or_rule"

    # Act & Assert
    with pytest.raises(ParamError) as caught:
        as_predicate(invalid_predicate)
    assert caught.value.error_name == "ACTIONS_PREDICATE_INVALID_TARGET_ERROR"


def test_the_coroutine_of_a_hidden_async_predicate_is_closed() -> None:
    async def answer() -> bool:
        return True

    predicate = as_predicate(lambda value: answer())
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        with pytest.raises(ParamError):
            predicate(1)
        gc.collect()
    assert not [w for w in caught if "never awaited" in str(w.message)]
