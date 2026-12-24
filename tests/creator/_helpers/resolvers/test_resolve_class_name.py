from simplibs.actions.creator._helpers.resolvers.resolve_class_name import resolve_class_name


def _process_user_data():
    return None


def test_resolve_class_name_derives_pascal_case_from_snake_case() -> None:
    assert resolve_class_name(_process_user_data, None) == "ProcessUserData"


def test_resolve_class_name_single_word() -> None:
    def parallel():
        return None

    assert resolve_class_name(parallel, None) == "Parallel"


def test_resolve_class_name_honors_explicit_override() -> None:
    assert resolve_class_name(_process_user_data, "CustomName") == "CustomName"
