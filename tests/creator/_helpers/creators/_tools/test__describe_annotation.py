from simplibs.sentinels import EMPTY
from simplibs.actions.creator._helpers.creators._tools._describe_annotation import _describe_annotation


def test_describe_annotation_returns_none_for_empty() -> None:
    assert _describe_annotation(EMPTY) is None


def test_describe_annotation_uses_dunder_name_for_plain_types() -> None:
    assert _describe_annotation(int) == "int"
    assert _describe_annotation(dict) == "dict"


def test_describe_annotation_falls_back_to_str_for_nameless_constructs() -> None:
    union_annotation = int | str
    assert _describe_annotation(union_annotation) == str(union_annotation)
