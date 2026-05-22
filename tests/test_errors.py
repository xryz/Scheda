import pytest

from cleartext.compiler import compile_source
from cleartext.errors import ClearTextError


def test_unknown_variable_error_has_span_and_possible_fixes() -> None:
    source = "using core.\nusing io.\n\nShow total.\n"

    with pytest.raises(ClearTextError) as error:
        compile_source(source)

    rendered = error.value.render(source)
    assert error.value.code == "CT1002"
    assert "Unknown variable" in rendered
    assert "^^^^^" in rendered
    assert "Set total before using it." in rendered


def test_unknown_function_is_compile_error() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source("using core.\n\nSet tax to calculate sales tax using 24.99 and 0.06.\n")

    assert error.value.code == "CT1003"


def test_unknown_library_is_compile_error() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source("using magic.\n\nSet value to 1.\n")

    assert error.value.code == "CT2001"


def test_show_requires_io_library() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source("using core.\n\nSet value to 1.\nShow value.\n")

    assert error.value.code == "CT2002"
    assert "`Show` requires `using io.`." in error.value.message


def test_if_condition_must_be_boolean() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source(
            "using core.\n"
            "using io.\n\n"
            "Set value to 1.\n"
            "If value:\n"
            "  Show value.\n"
        )

    assert error.value.code == "CT2002"
    assert "`If` conditions must be boolean expressions." in error.value.message
