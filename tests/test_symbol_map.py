"""Compiler symbol map tests (`cleartext map`)."""
from __future__ import annotations

import json

from cleartext.cli import main
from cleartext.symbol_map import build_map


def test_build_map_lists_compiler_symbols() -> None:
    entries = build_map("compile_source")
    assert entries
    assert any(
        entry["module"] == "compiler" and entry["name"] == "compile_source"
        for entry in entries
    )
    assert all("doc" not in entry for entry in entries)


def test_build_map_docs_include_docstrings() -> None:
    entries = build_map(None, include_docs=True)
    assert entries
    assert any(entry.get("doc") for entry in entries)


def test_cli_map_json(capsys) -> None:
    exit_code = main(["map", "toolchain", "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["command"] == "map"
    assert payload["compat"] == "map_json_v1"
    assert payload["ok"] is True
    assert payload["count"] == len(payload["entries"])
    assert any("toolchain" in entry["name"] for entry in payload["entries"])


def test_map_lists_dependencies(capsys) -> None:
    exit_code = main(["map", "compiler", "--deps", "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["ok"] is True
    assert "compiler" in payload["deps"]
    assert any(item["module"] == "hashlib" for item in payload["deps"]["compiler"])

    exit_code = main(["map", "compiler", "--deps"])
    output = capsys.readouterr().out
    assert exit_code == 0
    assert "import hashlib" in output
