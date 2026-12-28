"""Compiler trust/capabilities manifest tests."""
from __future__ import annotations

import json

from cleartext.cli import main


def test_manifest_json_reports_trust_and_capabilities(capsys) -> None:
    exit_code = main(["manifest", "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["ok"] is True
    assert payload["compat"] == "compiler_manifest_json_v1"
    manifest = payload["manifest"]
    assert manifest["name"] == "cleartext"
    assert manifest["trust"] == "compiler"
    assert "filesystem" in manifest["capabilities"]
    assert isinstance(manifest["dependencies"], list)


def test_manifest_text_lists_capabilities(capsys) -> None:
    exit_code = main(["manifest"])
    output = capsys.readouterr().out
    assert exit_code == 0
    assert "trust: compiler" in output
    assert "capabilities: filesystem" in output
