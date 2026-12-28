"""Project toolchain pin tests (cleartext.packages.toml toolchain field)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from cleartext.cli import main
from cleartext.packages import load_packages_config

MANIFEST = (
    'schema_version = "1"\n'
    'toolchain = "{version}"\n'
    "\n"
    "[resolver]\n"
    'precedence = ["local", "explicit_namespace", "project_dictionary", "third_party", '
    '"first_party", "core_stdlib"]\n'
    'ambiguity_policy = "error"\n'
    'undefined_policy = "error"\n'
)


def _write_manifest(directory: Path, version: str) -> Path:
    path = directory / "cleartext.packages.toml"
    path.write_text(MANIFEST.format(version=version), encoding="utf-8")
    return path


def test_manifest_parses_toolchain(tmp_path: Path) -> None:
    config = load_packages_config(path=_write_manifest(tmp_path, "0.7.0b1"))
    assert config is not None
    assert config.toolchain == "0.7.0b1"


def test_manifest_rejects_bad_toolchain(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not a valid version"):
        load_packages_config(path=_write_manifest(tmp_path, "latest"))


def test_cli_toolchain_show_and_check(tmp_path: Path, monkeypatch, capsys) -> None:
    _write_manifest(tmp_path, "0.7.0b1")
    monkeypatch.chdir(tmp_path)

    exit_code = main(["toolchain", "show", "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["command"] == "toolchain"
    assert payload["compat"] == "toolchain_json_v1"
    assert payload["pinned"] == "0.7.0b1"
    assert payload["current"] == "0.7.0b1"

    exit_code = main(["toolchain", "check"])
    assert exit_code == 0
    capsys.readouterr()

    _write_manifest(tmp_path, "9.9.9")
    exit_code = main(["toolchain", "check", "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 1
    assert payload["ok"] is False
    assert payload["pinned"] == "9.9.9"


def test_cli_toolchain_list_and_use(tmp_path: Path, monkeypatch, capsys) -> None:
    home = tmp_path / "home"
    bin_dir = tmp_path / "bin"
    binary = home / "venvs" / "0.7.0b1" / "bin" / "cleartext"
    binary.parent.mkdir(parents=True)
    binary.write_text("#!/bin/sh\necho cleartext 0.7.0b1\n", encoding="utf-8")
    binary.chmod(0o755)
    monkeypatch.setenv("CLEARTEXT_HOME", str(home))
    monkeypatch.setenv("CLEARTEXT_BIN_DIR", str(bin_dir))

    assert main(["toolchain", "list", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["installed"] == ["0.7.0b1"]

    assert main(["toolchain", "use", "0.7.0b1"]) == 0
    capsys.readouterr()
    link = bin_dir / "cleartext"
    assert link.is_symlink()
    assert link.resolve() == binary.resolve()

    assert main(["toolchain", "use", "9.9.9"]) == 1
