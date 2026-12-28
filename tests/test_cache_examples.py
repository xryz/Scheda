"""Incremental cache tests for `run-examples --cache`."""
from __future__ import annotations

import json
from pathlib import Path

from cleartext.cli import main


def test_run_examples_cache_reuses_and_invalidates(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    cache_dir = tmp_path / "cache"
    monkeypatch.setenv("CLEARTEXT_CACHE_DIR", str(cache_dir))
    examples = tmp_path / "examples"
    examples.mkdir()
    program = examples / "hello.ct"
    program.write_text(
        'using core.\nusing io.\n\nShow "hello".\n', encoding="utf-8"
    )

    assert main(["run-examples", str(examples), "--json", "--cache"]) == 0
    first = json.loads(capsys.readouterr().out)
    assert first["summary"]["passed_count"] == 1
    assert not first["results"][0].get("cached")

    assert main(["run-examples", str(examples), "--json", "--cache"]) == 0
    second = json.loads(capsys.readouterr().out)
    assert second["results"][0].get("cached") is True
    assert list((cache_dir / "examples").glob("*.json"))

    program.write_text(
        'using core.\nusing io.\n\nShow "changed".\n', encoding="utf-8"
    )
    assert main(["run-examples", str(examples), "--json", "--cache"]) == 0
    third = json.loads(capsys.readouterr().out)
    assert not third["results"][0].get("cached")
