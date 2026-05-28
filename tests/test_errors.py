import pytest

import cleartext.typesys as typesys
from cleartext.compiler import compile_file, compile_source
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


def test_library_function_requires_declared_library() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source("using io.\n\nSet items to range numbers using 1 and 3.\n")

    assert error.value.code == "CT1003"


def test_unknown_library_is_compile_error() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source("using magic.\n\nSet value to 1.\n")

    assert error.value.code == "CT2001"
    assert "core (cleartext.core@1.0.0)" in error.value.possible_fixes[0]


def test_unknown_library_uses_dynamic_available_list(monkeypatch) -> None:
    monkeypatch.setattr(typesys, "list_libraries", lambda: [])
    monkeypatch.setattr(typesys, "list_library_names", lambda: ["alpha", "beta"])
    monkeypatch.setattr(typesys, "resolve_library", lambda _selector, _version=None: None)

    with pytest.raises(ClearTextError) as error:
        compile_source("using mystery.\n\nSet value to 1.\n")

    assert error.value.code == "CT2001"
    assert "alpha, beta" in error.value.possible_fixes[0]


def test_duplicate_using_is_compile_error() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source("using core.\nusing core.\n\nSet value to 1.\n")

    assert error.value.code == "CT2005"
    assert "declared more than once" in error.value.message


def test_duplicate_using_by_namespace_version_is_compile_error() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source("using core.\nusing cleartext.core@1.0.0.\n\nSet value to 1.\n")

    assert error.value.code == "CT2005"


def test_unknown_library_version_is_compile_error() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source("using core@9.9.9.\n\nSet value to 1.\n")

    assert error.value.code == "CT2001"
    assert "core (cleartext.core@1.0.0)" in error.value.possible_fixes[0]


def test_invalid_library_schema_is_compile_error(monkeypatch) -> None:
    monkeypatch.setattr(typesys, "resolve_library", lambda _selector, _version=None: None)
    load_error = type("E", (), {"message": "missing name"})()
    monkeypatch.setattr(typesys, "get_library_load_error", lambda _name: load_error)
    monkeypatch.setattr(typesys, "list_library_names", lambda: [])

    with pytest.raises(ClearTextError) as error:
        compile_source("using broken.\n\nSet value to 1.\n")

    assert error.value.code == "CT2004"
    assert "missing name" in error.value.message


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


def test_expect_rejects_unknown_declared_type() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source(
            "using core.\n\n"
            "To build label:\n"
            "  expect value as text.\n"
            '  return "ok".\n'
        )

    assert error.value.code == "CT2003"
    assert "The type `text` is not supported." in error.value.message


def test_function_returns_must_be_consistent() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source(
            "using core.\n"
            "using io.\n\n"
            "To choose value:\n"
            "  If true:\n"
            "    return 1.\n"
            '  return "one".\n'
        )

    assert error.value.code == "CT2002"
    assert "Function returns must use a consistent type." in error.value.message


def test_equality_requires_compatible_types() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source(
            "using core.\n"
            "using io.\n\n"
            'If 1 is equal to "1":\n'
            "  Show 1.\n"
        )

    assert error.value.code == "CT2002"
    assert "Equality comparisons require matching types." in error.value.message


def test_repeat_requires_explicit_iterable_contract() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source(
            "using core.\n"
            "using io.\n\n"
            "Set items to 1.\n"
            "Repeat for each item in items:\n"
            "  Show item.\n"
        )

    assert error.value.code == "CT2002"
    assert (
        "`Repeat` requires a loop source with an explicit iterable contract."
        in error.value.message
    )


def test_contract_composition_rejects_incompatible_composed_argument() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source(
            "using core.\n"
            "using io.\n\n"
            "To make label:\n"
            "  expect value as number.\n"
            '  return "x".\n\n'
            "To increment:\n"
            "  expect value as number.\n"
            "  return value plus 1.\n\n"
            "Set label to make label using 1.\n"
            "Set result to increment using label.\n"
        )

    assert error.value.code == "CT2002"
    assert "Expected `number` but got `string`." in error.value.message


def test_contract_composition_rejects_non_iterable_argument() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source(
            "using core.\n"
            "using io.\n\n"
            "To count items:\n"
            "  expect items as iterable[number].\n"
            "  return 1.\n\n"
            "Set count to count items using 5.\n"
        )

    assert error.value.code == "CT2002"
    assert "Expected `iterable[number]` but got `integer`." in error.value.message


def test_then_composition_requires_single_argument_function() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source(
            "using core.\n"
            "using io.\n\n"
            "To add numbers:\n"
            "  expect left as number.\n"
            "  expect right as number.\n"
            "  return left plus right.\n\n"
            "Set result to 3 then add numbers.\n"
    )

    assert error.value.code == "CT2002"
    assert "`add numbers` is missing required argument `right`." in error.value.message


def test_then_composition_requires_function_name_segment() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source(
            "using core.\n"
            "using io.\n\n"
            "Set result to 3 then 4.\n"
        )

    assert error.value.code == "CT1001"
    assert "Expected a function name in composition chain." in error.value.message
    assert "Use a function name after each chain step." in error.value.message


def test_arrow_composition_requires_function_name_segment_with_hint() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source(
            "using core.\n"
            "using io.\n\n"
            "Set result to 3 -> -> square.\n"
        )

    assert error.value.code == "CT1001"
    assert "Expected a function name in composition chain." in error.value.message
    assert "Use a function name after each chain step." in error.value.message


def test_semicolon_composition_requires_function_name_segment_with_hint() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source(
            "using core.\n"
            "using io.\n\n"
            "Set result to 3; ; square.\n"
        )

    assert error.value.code == "CT1001"
    assert "Expected a function name in composition chain." in error.value.message
    assert "Use a function name after each chain step." in error.value.message


def test_pipe_composition_requires_function_name_segment_with_hint() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source(
            "using core.\n"
            "using io.\n\n"
            "Set result to 3 |> |> square.\n"
        )

    assert error.value.code == "CT1001"
    assert "Expected a function name in composition chain." in error.value.message
    assert "Use a function name after each chain step." in error.value.message


def test_colon_composition_requires_function_name_segment_with_hint() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source(
            "using core.\n"
            "using io.\n\n"
            "Set result to 3: , square.\n"
        )

    assert error.value.code == "CT1001"
    assert "Expected a function name in composition chain." in error.value.message
    assert "Use a function name after each chain step." in error.value.message


def test_use_requires_file_path_context() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source(
            "using core.\n"
            "using io.\n"
            "use helpers.math.\n\n"
            "Set result to increment using 1.\n"
        )

    assert error.value.code == "CT2002"
    assert "Module imports require compiling from a file path." in error.value.message


def test_module_requires_exported_functions(tmp_path) -> None:
    module_dir = tmp_path / "helpers"
    module_dir.mkdir(parents=True, exist_ok=True)
    (module_dir / "math.ct").write_text(
        "using core.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n",
        encoding="utf-8",
    )
    main_path = tmp_path / "main.ct"
    main_path.write_text(
        "using core.\n"
        "using io.\n"
        "use helpers.math.\n\n"
        "Set result to increment using 1.\n",
        encoding="utf-8",
    )

    with pytest.raises(ClearTextError) as error:
        compile_file(main_path)

    assert error.value.code == "CT2002"
    assert "must declare at least one `Export ...` function." in error.value.message


def test_module_import_cycle_is_compile_error(tmp_path) -> None:
    module_dir = tmp_path / "helpers"
    module_dir.mkdir(parents=True, exist_ok=True)
    (module_dir / "a.ct").write_text(
        "using core.\n"
        "use helpers.b.\n\n"
        "To alpha:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "Export alpha.\n",
        encoding="utf-8",
    )
    (module_dir / "b.ct").write_text(
        "using core.\n"
        "use helpers.a.\n\n"
        "To beta:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "Export beta.\n",
        encoding="utf-8",
    )
    main_path = tmp_path / "main.ct"
    main_path.write_text(
        "using core.\n"
        "using io.\n"
        "use helpers.a.\n\n"
        "Set result to alpha using 1.\n",
        encoding="utf-8",
    )

    with pytest.raises(ClearTextError) as error:
        compile_file(main_path)

    assert error.value.code == "CT2002"
    assert "Cyclic module import detected:" in error.value.message


def test_packages_dictionary_ambiguity_in_same_step_is_compile_error(tmp_path) -> None:
    (tmp_path / "cleartext.packages.toml").write_text(
        'schema_version = "1"\n'
        "\n"
        "[resolver]\n"
        'precedence = ["local", "explicit_namespace", "project_dictionary", "third_party", "first_party", "core_stdlib"]\n'
        'ambiguity_policy = "error"\n'
        'undefined_policy = "error"\n'
        "\n"
        "[[dictionary]]\n"
        'name = "vendor_terms_a"\n'
        'namespace = "vendor.a"\n'
        'kind = "third_party"\n'
        'path = "dictionaries/vendor_a.toml"\n'
        "\n"
        "[[dictionary]]\n"
        'name = "vendor_terms_b"\n'
        'namespace = "vendor.b"\n'
        'kind = "third_party"\n'
        'path = "dictionaries/vendor_b.toml"\n',
        encoding="utf-8",
    )
    dictionary_dir = tmp_path / "dictionaries"
    dictionary_dir.mkdir(parents=True, exist_ok=True)
    (dictionary_dir / "vendor_a.toml").write_text(
        "[[entry]]\n"
        'source_name = "gaussian score"\n'
        'target_name = "normal distribution cdf"\n',
        encoding="utf-8",
    )
    (dictionary_dir / "vendor_b.toml").write_text(
        "[[entry]]\n"
        'source_name = "gaussian score"\n'
        'target_name = "mean of csv column"\n',
        encoding="utf-8",
    )
    source_path = tmp_path / "main.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "Set value to gaussian score using 0.\n"
        "Show value.\n",
        encoding="utf-8",
    )

    with pytest.raises(ClearTextError) as error:
        compile_file(source_path)

    assert error.value.code == "CT2002"
    assert "Dictionary word `gaussian score` is ambiguous" in error.value.message


def test_unknown_namespace_qualified_word_is_compile_error(tmp_path) -> None:
    (tmp_path / "cleartext.packages.toml").write_text(
        'schema_version = "1"\n'
        "\n"
        "[resolver]\n"
        'precedence = ["local", "explicit_namespace", "project_dictionary", "third_party", "first_party", "core_stdlib"]\n'
        'ambiguity_policy = "error"\n'
        'undefined_policy = "error"\n',
        encoding="utf-8",
    )
    source_path = tmp_path / "main.ct"
    source_path.write_text(
        "using core.\n"
        "using io.\n\n"
        "Set value to vendor.missing::gaussian score using 0.\n"
        "Show value.\n",
        encoding="utf-8",
    )

    with pytest.raises(ClearTextError) as error:
        compile_file(source_path)

    assert error.value.code == "CT2002"
    assert "Unknown namespace-qualified word `vendor.missing::gaussian score`." in error.value.message


def test_composition_block_steps_require_terminal_period() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source(
            "using core.\n"
            "using io.\n\n"
            "To increment:\n"
            "  expect value as number.\n"
            "  return value plus 1.\n\n"
            "Set result to 3:\n"
            "  increment\n"
        )

    assert error.value.code == "CT1001"
    assert "Composition block steps must end with `.`." in error.value.message


def test_composition_block_steps_require_function_name() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source(
            "using core.\n"
            "using io.\n\n"
            "Set result to 3:\n"
            "  result plus 1.\n"
        )

    assert error.value.code == "CT1001"
    assert "Composition block steps must be function names." in error.value.message
