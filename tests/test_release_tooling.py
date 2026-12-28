"""Release tooling tests: notes generator and installer hash gate."""
from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_release_notes_are_capped_and_marked_pre_alpha(tmp_path: Path) -> None:
    out = tmp_path / "notes.md"
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "make_release_notes.py"),
            "--version",
            "0.7.0b1",
            "--changelog",
            str(ROOT / "CHANGELOG.md"),
            "--out",
            str(out),
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    notes = out.read_text(encoding="utf-8")
    assert "pre-alpha" in notes
    assert "SECURITY.md" in notes
    assert len(notes) <= 4096


def test_release_preflight_accepts_matching_tag() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "release_preflight.py"), "--tag", "v0.7.0b1"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    mismatch = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "release_preflight.py"), "--tag", "v9.9.9"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert mismatch.returncode == 1
    assert "pyproject declares" in mismatch.stderr


def test_release_workflow_builds_from_tag() -> None:
    workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(
        encoding="utf-8"
    )
    assert "ref: ${{ inputs.tag }}" in workflow
    assert "Verify tag checkout" in workflow
    assert "Building from tag" in workflow


def test_installer_rejects_bad_checksum(tmp_path: Path) -> None:
    archive = tmp_path / "cleartext-0.7.0b1-py3-none-any.whl"
    archive.write_bytes(b"not a real wheel")
    checksums = tmp_path / "SHA256SUMS.txt"
    checksums.write_text(
        "0" * 64 + f"  {archive.name}\n",
        encoding="utf-8",
    )
    result = subprocess.run(
        [
            "sh",
            str(ROOT / "scripts" / "install.sh"),
            "--archive",
            str(archive),
            "--checksums",
            str(checksums),
            "--root",
            str(tmp_path / "root"),
            "--bin-dir",
            str(tmp_path / "bin"),
            "--python",
            sys.executable,
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode != 0
    assert "SHA-256 mismatch" in result.stderr
    assert not (tmp_path / "root").exists()
    assert hashlib.sha256(archive.read_bytes()).hexdigest() != "0" * 64
