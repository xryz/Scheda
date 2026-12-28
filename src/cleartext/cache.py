"""Content-addressed cache for repeated example runs.

Keys include the file's bytes plus a fingerprint of the installed compiler package and
the current library-dependency status, so compiler or dependency changes invalidate entries.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent


def cache_root() -> Path:
    override = os.environ.get("CLEARTEXT_CACHE_DIR")
    if override:
        return Path(override)
    return Path.home() / ".cache" / "cleartext"


def compiler_fingerprint() -> str:
    digest = hashlib.sha256()
    files = sorted(
        path
        for path in PACKAGE_ROOT.rglob("*")
        if path.is_file()
        and "__pycache__" not in path.parts
        and (path.suffix in {".py", ".toml"})
    )
    for path in files:
        digest.update(path.relative_to(PACKAGE_ROOT).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def example_key(
    source_path: Path,
    *,
    compiler: str,
    dependency_status: str,
    relative: str = "",
    strict_needs: bool = False,
) -> str:
    digest = hashlib.sha256()
    digest.update(source_path.read_bytes())
    digest.update(b"\0")
    digest.update(relative.encode("utf-8"))
    digest.update(b"\0")
    digest.update(compiler.encode("utf-8"))
    digest.update(b"\0")
    digest.update(dependency_status.encode("utf-8"))
    digest.update(b"\0")
    digest.update(b"strict_needs=1" if strict_needs else b"strict_needs=0")
    return digest.hexdigest()


def load_example_outcome(key: str) -> dict[str, object] | None:
    return _load_outcome("examples", key)


def store_example_outcome(key: str, outcome: dict[str, object]) -> None:
    _store_outcome("examples", key, outcome)


def validation_key(
    source_path: Path,
    *,
    compiler: str,
    manifest_hash: str,
    relative: str,
    strict_needs: bool = False,
) -> str:
    digest = hashlib.sha256()
    digest.update(source_path.read_bytes())
    digest.update(b"\0")
    digest.update(relative.encode("utf-8"))
    digest.update(b"\0")
    digest.update(compiler.encode("utf-8"))
    digest.update(b"\0")
    digest.update(manifest_hash.encode("utf-8"))
    digest.update(b"\0")
    digest.update(b"strict_needs=1" if strict_needs else b"strict_needs=0")
    return digest.hexdigest()


def load_validation_outcome(key: str) -> dict[str, object] | None:
    return _load_outcome("validation", key)


def store_validation_outcome(key: str, outcome: dict[str, object]) -> None:
    _store_outcome("validation", key, outcome)


def _load_outcome(kind: str, key: str) -> dict[str, object] | None:
    path = cache_root() / kind / f"{key}.json"
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    return payload


def _store_outcome(kind: str, key: str, outcome: dict[str, object]) -> None:
    directory = cache_root() / kind
    try:
        directory.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=directory, suffix=".tmp")
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(outcome, stream, sort_keys=True)
        os.replace(temporary, directory / f"{key}.json")
    except OSError:
        return


def clear_cache() -> int:
    removed = 0
    root = cache_root()
    if not root.exists():
        return 0
    for path in sorted(root.rglob("*"), reverse=True):
        try:
            if path.is_file() or path.is_symlink():
                path.unlink()
                removed += 1
            elif path.is_dir():
                path.rmdir()
        except OSError:
            continue
    return removed
