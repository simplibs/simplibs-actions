import inspect

from simplibs.actions.creator._helpers.creators._tools.build_init_docstring import build_init_docstring


def _configured(data: dict, prefix: str = "USR", suffix=None) -> dict:
    return data


def test_build_init_docstring_lists_each_param_with_known_type() -> None:
    params = list(inspect.signature(_configured).parameters.values())[1:]  # prefix, suffix

    docstring = build_init_docstring(params)

    assert "prefix (str)" in docstring
    assert "suffix" in docstring
    assert "Args:" in docstring


def test_build_init_docstring_handles_empty_param_list() -> None:
    docstring = build_init_docstring([])

    assert docstring == "No additional configuration parameters."
