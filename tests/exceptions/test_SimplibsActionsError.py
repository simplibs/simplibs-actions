import re
from pathlib import Path

import simplibs.actions
from simplibs.actions import SimplibsActionsError


def test_is_a_plain_marker() -> None:
    assert SimplibsActionsError.__bases__ == (Exception,)


def test_every_card_carries_the_marker_first() -> None:
    root = Path(simplibs.actions.__file__).parent
    bare = [
        str(path.relative_to(root))
        for path in root.rglob("*.py")
        if re.search(
            r"^\s+exception=(?!\(SimplibsActionsError, |SimplibsActionsError\b|exception\b)",
            path.read_text(encoding="utf-8").split("_DESIGN_NOTES =")[0],
            re.MULTILINE,
        )
    ]
    assert bare == []
