import json
from pathlib import Path

from cleartext import coverage
from cleartext.coverage import CoverageOptions


def test_coverage_scan_counts_clean_findings_and_compiles(tmp_path: Path) -> None:
    (tmp_path / "good.py").write_text("def run():\n    return 1\n", encoding="utf-8")
    (tmp_path / "bad.py").write_text(
        "import logging\n\n\ndef run():\n    return logging\n", encoding="utf-8"
    )

    snapshot = coverage.scan(CoverageOptions(root=tmp_path))

    assert snapshot["files"] == 2
    assert snapshot["clean"] == 1
    assert snapshot["compile_ok"] == 1
    assert snapshot["compile_failure_count"] == 0
    assert snapshot["findings"] >= 1
    assert any("logging" in message for message in snapshot["messages"])


def test_coverage_family_filter_counts_matching_findings(tmp_path: Path) -> None:
    (tmp_path / "bad.py").write_text(
        "import logging\n\n\ndef run():\n    return logging\n", encoding="utf-8"
    )

    snapshot = coverage.scan(CoverageOptions(root=tmp_path, family="import"))

    assert snapshot["family_findings"] == snapshot["findings"]
    assert all("import" in message.lower() for message in snapshot["family_messages"])


def test_coverage_project_mode_compile_checks_closure(tmp_path: Path) -> None:
    package = tmp_path / "pkg"
    package.mkdir()
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "util.py").write_text("def helper(x):\n    return x + 1\n", encoding="utf-8")
    (package / "main.py").write_text(
        "from pkg.util import helper\n\n\ndef run():\n    return helper(1)\n",
        encoding="utf-8",
    )

    snapshot = coverage.scan(CoverageOptions(root=tmp_path, project=True))

    assert snapshot["clean"] == 3
    assert snapshot["compile_ok"] == 3
    assert snapshot["compile_failure_count"] == 0
    assert snapshot["skipped_large_closure"] == 0


def test_coverage_compare_reports_deltas() -> None:
    before = {
        "files": 10,
        "clean": 2,
        "compile_ok": 2,
        "findings": 50,
        "messages": {"Unsupported import module: logging.": 20, "Other.": 30},
    }
    after = {
        "files": 10,
        "clean": 4,
        "compile_ok": 4,
        "findings": 12,
        "messages": {"Unsupported import module: logging.": 2, "Other.": 10},
    }

    report = "\n".join(coverage.compare(before, after))

    assert "clean:        2 -> 4 (+2)" in report
    assert "compile_ok:   2 -> 4 (+2)" in report
    assert "findings:     50 -> 12 (-38)" in report


def test_coverage_cli_writes_snapshot_and_compares(tmp_path: Path, capsys) -> None:
    (tmp_path / "good.py").write_text("def run():\n    return 1\n", encoding="utf-8")
    snapshot_path = tmp_path / "after.json"
    before_path = tmp_path / "before.json"
    before_path.write_text(
        json.dumps({"files": 1, "clean": 0, "compile_ok": 0, "findings": 9, "messages": {}}),
        encoding="utf-8",
    )

    exit_code = coverage.main([
        "--root", str(tmp_path),
        "--json-out", str(snapshot_path),
        "--compare", str(before_path),
    ])

    assert exit_code == 0
    written = json.loads(snapshot_path.read_text(encoding="utf-8"))
    assert written["clean"] == 1
    output = capsys.readouterr().out
    assert "clean:        0 -> 1 (+1)" in output


def test_coverage_skips_tests_by_default(tmp_path: Path) -> None:
    (tmp_path / "good.py").write_text("def run():\n    return 1\n", encoding="utf-8")
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_good.py").write_text("def test_it():\n    assert True\n", encoding="utf-8")

    default_snapshot = coverage.scan(CoverageOptions(root=tmp_path))
    with_tests = coverage.scan(CoverageOptions(root=tmp_path, include_tests=True))

    assert default_snapshot["files"] == 1
    assert with_tests["files"] == 2
