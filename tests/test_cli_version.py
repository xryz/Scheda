"""CLI metadata smoke tests."""
from __future__ import annotations

import pytest

from cleartext import cli


def test_version_flag_prints_package_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["--version"])
    assert excinfo.value.code == 0
    output = capsys.readouterr().out.strip()
    assert output.startswith("cleartext ")
    assert output.endswith("0.7.0b1")
