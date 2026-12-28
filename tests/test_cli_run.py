"""`cleartext run` tests: compile and execute a .ct file."""
from __future__ import annotations

from pathlib import Path

from cleartext.cli import main


def test_run_executes_program(tmp_path: Path, capfd) -> None:
    program = tmp_path / "hello.ct"
    program.write_text(
        'using core.\nusing io.\n\nShow "hello from run".\n',
        encoding="utf-8",
    )
    exit_code = main(["run", str(program)])
    captured = capfd.readouterr()
    assert exit_code == 0
    assert "hello from run" in captured.out


def test_run_reports_compile_error(tmp_path: Path, capsys) -> None:
    program = tmp_path / "broken.ct"
    program.write_text("using core.\nusing io.\n\nShow missing_name.\n", encoding="utf-8")
    exit_code = main(["run", str(program)])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.err
