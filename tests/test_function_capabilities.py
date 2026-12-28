"""Function-level `Needs` capability declaration tests."""
from __future__ import annotations

import pytest

from cleartext import ast_nodes as nodes
from cleartext.compiler import compile_source
from cleartext.errors import ClearTextError
from cleartext.parser import parse_source


def test_function_needs_declaration_parses_and_compiles() -> None:
    source = (
        'using core.\n'
        'using io.\n\n'
        'To read config:\n'
        '  Needs filesystem and clock.\n'
        '  expect path as string.\n'
        '  return path.\n\n'
        'Show read config using "config.txt".\n'
    )
    program = parse_source(source)
    functions = [
        statement
        for statement in program.statements
        if isinstance(statement, nodes.FunctionDef)
    ]
    assert functions
    assert functions[0].capabilities == ["filesystem", "clock"]
    python_source = compile_source(source)
    assert "def " in python_source


def test_unknown_function_capability_is_rejected() -> None:
    source = (
        'using core.\n\n'
        'To do work:\n'
        '  Needs teleportation.\n'
        '  return 1.\n'
    )
    with pytest.raises(ClearTextError) as error:
        parse_source(source)
    assert "Unknown capability" in str(error.value)


def test_function_call_requires_declared_capability() -> None:
    body = (
        'using core.\n'
        'using io.\n'
        'using stdlib.\n\n'
        'To load config:\n'
        '{needs}'
        '  expect path as string.\n'
        '  return read file as text using path.\n\n'
        'Show load config using "config.txt".\n'
    )
    with pytest.raises(ClearTextError) as error:
        compile_source(body.format(needs="  Needs clock.\n"))
    assert "needs capability `filesystem`" in str(error.value)

    compile_source(body.format(needs="  Needs filesystem and clock.\n"))


def test_strict_needs_requires_declaration_even_when_none_given() -> None:
    source = (
        'using core.\n'
        'using io.\n'
        'using stdlib.\n\n'
        'To load config:\n'
        '  expect path as string.\n'
        '  return read file as text using path.\n\n'
        'Show load config using "config.txt".\n'
    )
    compile_source(source)
    with pytest.raises(ClearTextError) as error:
        compile_source(source, strict_needs=True)
    assert "needs capability `filesystem`" in str(error.value)


def test_libraries_json_reports_function_capabilities(capsys) -> None:
    import json

    from cleartext.cli import main

    assert main(["libraries", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    stdlib = next(library for library in payload["libraries"] if library["name"] == "stdlib")
    function = next(
        item for item in stdlib["functions"] if item["source_name"] == "read file as text"
    )
    assert function["capabilities"] == ["filesystem"]


def test_transpiler_injects_needs_for_capability_calls() -> None:
    from cleartext.transpile_python import transpile_python_source

    source = (
        'import pathlib\n\n'
        'def save(path):\n'
        '    pathlib.Path(path).write_text("x", encoding="utf-8")\n\n'
        'save("x.txt")\n'
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Needs filesystem." in result.cleartext
    compile_source(result.cleartext, strict_needs=True)
