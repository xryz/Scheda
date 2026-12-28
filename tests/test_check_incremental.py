"""Incremental `cleartext check` tests."""
from __future__ import annotations

import json
from pathlib import Path

from cleartext.cli import main


def test_check_incremental_cache_hits_and_invalidation(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    cache_dir = tmp_path / "cache"
    monkeypatch.setenv("CLEARTEXT_CACHE_DIR", str(cache_dir))
    project = tmp_path / "project"
    project.mkdir()
    good = project / "good.ct"
    good.write_text('using core.\nusing io.\n\nShow "ok".\n', encoding="utf-8")
    bad = project / "bad.ct"
    bad.write_text('using core.\nusing io.\n\nShow missing_name.\n', encoding="utf-8")

    assert main(["check", str(project), "--json", "--cache"]) == 1
    first = json.loads(capsys.readouterr().out)
    assert first["ok"] is False
    assert first["summary"] == {"checked": 2, "passed": 1, "failed": 1, "cached": 0}

    assert main(["check", str(project), "--json", "--cache"]) == 1
    second = json.loads(capsys.readouterr().out)
    assert second["summary"] == {"checked": 2, "passed": 1, "failed": 1, "cached": 2}

    bad.write_text('using core.\nusing io.\n\nShow "fixed".\n', encoding="utf-8")
    assert main(["check", str(project), "--json", "--cache"]) == 0
    third = json.loads(capsys.readouterr().out)
    assert third["ok"] is True
    assert third["summary"] == {"checked": 2, "passed": 2, "failed": 0, "cached": 1}
