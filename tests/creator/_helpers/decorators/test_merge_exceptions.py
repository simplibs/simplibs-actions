from simplibs.actions.creator._helpers.decorators import merge_exceptions


def test_merge_exceptions() -> None:
    assert merge_exceptions(None, None) is None
    assert merge_exceptions(KeyError, None) is KeyError
    assert merge_exceptions(KeyError, (KeyError, OSError)) == (KeyError, OSError)
