"""Install a ClearText version into the per-user toolchain directory.

Mirrors scripts/install.sh in Python so `cleartext toolchain install` works from an
installed wheel: download a wheel and SHA256SUMS.txt from a GitHub release (or take
local --archive/--checksums), verify fail-closed, create ~/.cleartext/venvs/<version>,
and pip-install the wheel there.
"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.request
import venv
from pathlib import Path

from cleartext.packages import TOOLCHAIN_PATTERN


class ToolchainInstallError(RuntimeError):
    pass


def _expected_hash(checksums_path: Path, filename: str) -> str:
    pattern = f" {filename}"
    for line in checksums_path.read_text(encoding="utf-8", errors="replace").splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        parts = stripped.split()
        if len(parts) < 2:
            continue
        digest, name = parts[0].lower(), parts[-1].lstrip("*")
        if name == filename and len(digest) == 64:
            return digest
    raise ToolchainInstallError(f"no checksum found for {filename} in {checksums_path}")


def _download(url: str, destination: Path) -> None:
    try:
        with urllib.request.urlopen(url, timeout=120) as response:  # noqa: S310
            destination.write_bytes(response.read())
    except (urllib.error.URLError, OSError) as error:
        raise ToolchainInstallError(f"download failed: {url}: {error}") from error


def _install_archive(
    *,
    version: str,
    archive: Path,
    checksums: Path,
    root: Path,
    python: str | None,
) -> Path:
    if not archive.is_file():
        raise ToolchainInstallError(f"archive not found: {archive}")
    if not checksums.is_file():
        raise ToolchainInstallError(f"checksums file not found: {checksums}")
    expected = _expected_hash(checksums, archive.name)
    actual = hashlib.sha256(archive.read_bytes()).hexdigest()
    if actual != expected:
        raise ToolchainInstallError(
            f"SHA-256 mismatch for {archive.name}: expected {expected}, got {actual}"
        )
    venv_dir = root / "venvs" / version
    if venv_dir.exists():
        raise ToolchainInstallError(f"toolchain {version} already exists at {venv_dir}")
    try:
        venv.EnvBuilder(with_pip=True, clear=False).create(str(venv_dir))
    except (OSError, subprocess.CalledProcessError) as error:
        raise ToolchainInstallError(f"could not create venv: {error}") from error
    venv_python = venv_dir / "bin" / "python"
    if not venv_python.is_file():
        raise ToolchainInstallError(f"venv Python missing at {venv_python}")
    completed = subprocess.run(
        [str(venv_python), "-m", "pip", "install", "--quiet", "--no-deps", str(archive)],
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        shutil.rmtree(venv_dir, ignore_errors=True)
        raise ToolchainInstallError(
            "pip install failed: " + (completed.stderr or completed.stdout).strip()
        )
    if not (venv_dir / "bin" / "cleartext").is_file():
        shutil.rmtree(venv_dir, ignore_errors=True)
        raise ToolchainInstallError("installed wheel did not create bin/cleartext")
    return venv_dir


def install_toolchain(
    *,
    version: str,
    repo: str | None,
    archive: Path | None,
    checksums: Path | None,
    root: Path,
    python: str | None,
) -> Path:
    if not TOOLCHAIN_PATTERN.match(version):
        raise ToolchainInstallError(f"invalid version: {version}")
    if archive is not None:
        if checksums is None:
            raise ToolchainInstallError("--checksums is required with --archive")
        return _install_archive(
            version=version,
            archive=archive,
            checksums=checksums,
            root=root,
            python=python,
        )
    if not repo:
        raise ToolchainInstallError(
            "--repo OWNER/REPO is required when downloading (or use --archive)"
        )
    wheel_name = f"cleartext-{version}-py3-none-any.whl"
    base = f"https://github.com/{repo}/releases/download/v{version}"
    with tempfile.TemporaryDirectory(prefix="cleartext-toolchain-") as temporary:
        work = Path(temporary)
        wheel = work / wheel_name
        sums = work / "SHA256SUMS.txt"
        _download(f"{base}/{wheel_name}", wheel)
        _download(f"{base}/SHA256SUMS.txt", sums)
        return _install_archive(
            version=version,
            archive=wheel,
            checksums=sums,
            root=root,
            python=python,
        )
