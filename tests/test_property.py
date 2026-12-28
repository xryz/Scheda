"""Property-check CLI and replay-token tests."""
from __future__ import annotations

import json
from pathlib import Path

from cleartext.cli import main
from cleartext.property import make_replay_token, parse_replay_token


def test_property_checks_pass_on_example(tmp_path: Path, capsys) -> None:
    (tmp_path / "hello.ct").write_text(
        'using core.\nusing io.\n\nShow "hello".\n', encoding="utf-8"
    )
    assert main(["property", str(tmp_path), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["checked"] == 1
    assert payload["failures"] == []


def test_property_replay_token_roundtrip(tmp_path: Path, capsys) -> None:
    (tmp_path / "hello.ct").write_text(
        'using core.\nusing io.\n\nShow "hello".\n', encoding="utf-8"
    )
    token = make_replay_token(3, "hello.ct")
    assert token.startswith("ctp1_3_")
    assert parse_replay_token(token) == (3, token.rsplit("_", 1)[1])
    assert main(["property", str(tmp_path), "--replay", token, "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["checked"] == 1


def test_property_rejects_bad_replay_token(tmp_path: Path, capsys) -> None:
    assert main(["property", str(tmp_path), "--replay", "bad"]) == 1
    assert "replay token" in capsys.readouterr().err
