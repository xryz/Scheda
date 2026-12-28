"""Deterministic property checks with replay tokens.

Properties:
- `format_source` is idempotent on every `.ct` file under the chosen path.
- If the original source compiles, the formatted source also compiles.

A seeded failure prints a `ctp1_<seed>_<pathhex>` token so the exact file can be replayed.
"""
from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path

from cleartext.compiler import compile_source
from cleartext.errors import ClearTextError
from cleartext.formatter import format_source

PROPERTY_SCHEMA = "property_json_v1"


def make_replay_token(seed: int, path: str) -> str:
    path_hash = hashlib.sha256(path.encode("utf-8")).hexdigest()[:12]
    return f"ctp1_{seed}_{path_hash}"


def parse_replay_token(token: str) -> tuple[int, str]:
    parts = token.split("_")
    if len(parts) != 3 or parts[0] != "ctp1":
        raise ValueError("replay token must look like ctp1_<seed>_<12 hex chars>")
    try:
        seed = int(parts[1])
    except ValueError as error:
        raise ValueError("replay token seed is not an integer") from error
    path_hash = parts[2]
    if len(path_hash) != 12:
        raise ValueError("replay token path hash must be 12 hex characters")
    return seed, path_hash


def _check_file(path: Path, relative: str) -> dict[str, object] | None:
    source = path.read_text(encoding="utf-8")
    try:
        formatted = format_source(source)
        again = format_source(formatted)
    except Exception as error:  # formatter should not crash on a valid file
        return {
            "path": relative,
            "failure": "formatter_error",
            "message": str(error),
        }
    if again != formatted:
        return {
            "path": relative,
            "failure": "format_not_idempotent",
            "message": "format_source changed output on a second pass",
        }
    try:
        compile_source(source)
        original_compiles = True
    except ClearTextError:
        original_compiles = False
    if original_compiles:
        try:
            compile_source(formatted)
        except ClearTextError as error:
            return {
                "path": relative,
                "failure": "format_changed_compilation",
                "message": str(error),
            }
    return None


def run_properties(
    path: Path,
    *,
    seed: int = 0,
    replay: str | None = None,
) -> dict[str, object]:
    root = path
    if not root.exists() or not root.is_dir():
        return {
            "ok": False,
            "error": f"path is not a directory: {root}",
            "checked": 0,
            "failures": [],
        }
    files = sorted(root.rglob("*.ct"))
    if replay is not None:
        try:
            seed, path_hash = parse_replay_token(replay)
        except ValueError as error:
            return {
                "ok": False,
                "error": str(error),
                "checked": 0,
                "failures": [],
            }
        files = [
            item
            for item in files
            if hashlib.sha256(item.relative_to(root).as_posix().encode("utf-8"))
            .hexdigest()[:12]
            == path_hash
        ]
    random.Random(seed).shuffle(files)
    failures: list[dict[str, object]] = []
    for item in files:
        relative = item.relative_to(root).as_posix()
        failure = _check_file(item, relative)
        if failure is not None:
            failure["replay"] = make_replay_token(seed, relative)
            failures.append(failure)
    return {
        "ok": not failures,
        "seed": seed,
        "path": str(root),
        "checked": len(files),
        "failures": failures,
    }
