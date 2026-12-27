from simplibs.actions import Action, SimplibsActionsError
from simplibs.actions.containers._commons import container


def test_container_builds_an_action_of_the_library() -> None:
    @container()
    def add(data: int, step: int = 1) -> int:
        return data + step

    action = add(step=2)
    assert isinstance(action, Action)
    assert action(1) == 3
    try:
        action("x")
    except SimplibsActionsError:
        pass
    else:
        raise AssertionError("not refused")
