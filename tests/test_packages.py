import json
from pathlib import Path

import pytest

from cleartext.cli import main
from cleartext.packages import load_packages_config


def test_load_packages_config_returns_none_when_missing(tmp_path: Path) -> None:
    assert load_packages_config(cwd=tmp_path) is None


def test_load_packages_config_parses_valid_manifest(tmp_path: Path) -> None:
    manifest_path = tmp_path / "cleartext.packages.toml"
    manifest_path.write_text(
        'schema_version = "1"\n'
        "\n"
        "[resolver]\n"
        'precedence = ["local", "explicit_namespace", "project_dictionary", "third_party", "first_party", "core_stdlib"]\n'
        'ambiguity_policy = "error"\n'
        'undefined_policy = "error"\n'
        "\n"
        "[project_dictionary]\n"
        'path = "dictionaries/project.toml"\n'
        "\n"
        "[[dictionary]]\n"
        'name = "vendor_automation_terms"\n'
        'namespace = "vendor.automation"\n'
        'kind = "third_party"\n'
        'path = "dictionaries/vendor_automation_terms.toml"\n',
        encoding="utf-8",
    )

    config = load_packages_config(path=manifest_path)

    assert config is not None
    assert config.schema_version == "1"
    assert config.resolver.ambiguity_policy == "error"
    assert config.project_dictionary_path is not None
    assert config.project_dictionary_path.as_posix().endswith("dictionaries/project.toml")
    assert len(config.dictionaries) == 1
    assert config.dictionaries[0].kind == "third_party"


def test_load_packages_config_rejects_invalid_precedence(tmp_path: Path) -> None:
    manifest_path = tmp_path / "cleartext.packages.toml"
    manifest_path.write_text(
        'schema_version = "1"\n'
        "\n"
        "[resolver]\n"
        'precedence = ["local", "bogus"]\n'
        'ambiguity_policy = "error"\n'
        'undefined_policy = "error"\n',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="invalid entries"):
        load_packages_config(path=manifest_path)


def test_cli_packages_json_reports_not_found(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)

    exit_code = main(["packages", "--json"])
    payload = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    assert payload["command"] == "packages"
    assert payload["compat"] == "packages_json_v1"
    assert payload["ok"] is True
    assert payload["found"] is False


def test_cli_packages_json_reports_manifest(tmp_path: Path, monkeypatch, capsys) -> None:
    manifest_path = tmp_path / "cleartext.packages.toml"
    manifest_path.write_text(
        'schema_version = "1"\n'
        "\n"
        "[resolver]\n"
        'precedence = ["local", "explicit_namespace", "project_dictionary", "third_party", "first_party", "core_stdlib"]\n'
        'ambiguity_policy = "error"\n'
        'undefined_policy = "error"\n'
        "\n"
        "[[dictionary]]\n"
        'name = "vendor_automation_terms"\n'
        'namespace = "vendor.automation"\n'
        'kind = "third_party"\n'
        'path = "dictionaries/vendor_automation_terms.toml"\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    exit_code = main(["packages", "--json"])
    payload = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    assert payload["ok"] is True
    assert payload["found"] is True
    assert payload["manifest"]["schema_version"] == "1"
    assert payload["summary"]["dictionary_count"] == 1
