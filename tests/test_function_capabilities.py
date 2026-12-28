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
