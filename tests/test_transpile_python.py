import json
from pathlib import Path

from cleartext.cli import main
from cleartext.transpile_python import transpile_python_source


def test_transpile_python_source_supported_subset() -> None:
    result = transpile_python_source(
        "name = 'Kris'\n"
        "count = 2 + 3\n"
        "print(name)\n"
    )

    assert result.unsupported == ()
    assert "using core." in result.cleartext
    assert "using io." in result.cleartext
    assert 'Set name to "Kris".' in result.cleartext
    assert "Set count to 2 plus 3." in result.cleartext
    assert "Show name." in result.cleartext


def test_transpile_python_source_reports_unsupported() -> None:
    result = transpile_python_source(
        "for item in [1, 2, 3]:\n"
        "    print(item)\n"
    )

    assert result.unsupported
    assert result.unsupported[0].line == 1


def test_cli_transpile_python_json_reports_unsupported_when_partial_disallowed(
    tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "input.py"
    source_path.write_text(
        "for item in [1, 2, 3]:\n"
        "    print(item)\n",
        encoding="utf-8",
    )

    exit_code = main(["transpile-python", str(source_path), "--json"])
    payload = json.loads(capsys.readouterr().out)

    assert exit_code == 1
    assert payload["ok"] is False
    assert payload["error"]["code"] == "CTP2003"
    assert payload["unsupported"]


def test_cli_transpile_python_writes_output_with_allow_partial(tmp_path: Path) -> None:
    source_path = tmp_path / "input.py"
    source_path.write_text(
        "name = 'Kris'\n"
        "for item in [1, 2, 3]:\n"
        "    print(item)\n",
        encoding="utf-8",
    )

    exit_code = main(["transpile-python", str(source_path), "--allow-partial"])
    output_path = source_path.with_suffix(".ct")

    assert exit_code == 0
    assert output_path.exists()
    output = output_path.read_text(encoding="utf-8")
    assert 'Set name to "Kris".' in output
