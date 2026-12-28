"""`cleartext show` compiler-symbol tests."""
from __future__ import annotations

import json

from cleartext.cli import main


def test_show_prints_symbol_source(capsys) -> None:
    exit_code = main(["show", "compile_source"])
    output = capsys.readouterr().out
    assert exit_code == 0
    assert "compiler:" in output
    assert "def compile_source(" in output


def test_show_json_includes_entry_and_source(capsys) -> None:
    exit_code = main(["show", "compile_source", "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["command"] == "show"
    assert payload["compat"] == "show_json_v1"
    assert payload["ok"] is True
    assert payload["entry"]["name"] == "compile_source"
    assert "def compile_source(" in payload["source"]


def test_show_missing_symbol_fails(capsys) -> None:
    exit_code = main(["show", "definitely_not_a_symbol", "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 1
    assert payload["ok"] is False
    assert "Symbol not found" in payload["error"]["message"]


def test_show_callers_lists_call_sites(capsys) -> None:
    exit_code = main(["show", "compile_source", "--callers", "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["ok"] is True
    assert payload["name"] == "compile_source"
    assert any(site["module"] == "transpile_python" for site in payload["callers"])


def test_show_deps_lists_imports(capsys) -> None:
    exit_code = main(["show", "compile_source", "--deps", "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["ok"] is True
    assert payload["entry"]["name"] == "compile_source"
    assert payload["count"] > 0
    assert any(item["module"] == "hashlib" for item in payload["deps"])

    exit_code = main(["show", "compile_source", "--deps"])
    output = capsys.readouterr().out
    assert exit_code == 0
    assert "import hashlib" in output
