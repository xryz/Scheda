"""`cleartext new` tests."""
from __future__ import annotations

from pathlib import Path

from cleartext.cli import main


def test_new_creates_runnable_project(tmp_path: Path, monkeypatch, capfd) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["new", "demo"]) == 0
    program = tmp_path / "demo" / "main.ct"
    assert program.is_file()
    assert main(["run", str(program)]) == 0
    assert "Hello from demo." in capfd.readouterr().out


def test_new_refuses_nonempty_directory(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    existing = tmp_path / "demo"
    existing.mkdir()
    (existing / "keep.txt").write_text("keep", encoding="utf-8")
    assert main(["new", "demo"]) == 1
