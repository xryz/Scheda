#!/usr/bin/env python3
"""Regenerate src/cleartext/runtime.py from the compiler helpers and stdlib schema.

Usage:
  .venv/bin/python scripts/generate_runtime_prelude.py
  .venv/bin/python scripts/generate_runtime_prelude.py --check
"""
from __future__ import annotations

import argparse
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from cleartext.compiler import PythonBackend  # noqa: E402
from cleartext.libraries import get_library  # noqa: E402


def build_runtime_source() -> str:
    stdlib = get_library("stdlib")
    if stdlib is None:
        raise RuntimeError("stdlib library contract is not available")
    lines = [
        "# ClearText shared runtime prelude. Generated from the stdlib schema and core helpers.",
        "# Imported by generated main files via: from cleartext.runtime import *",
        "",
    ]
    for imp in sorted(set(stdlib.python_imports)):
        lines.append(imp)
    lines.append("")
    lines.append("")
    for helper in list(PythonBackend._CORE_HELPERS.values()):
        lines.extend(helper)
        lines.append("")
    lines.extend(PythonBackend._BYTE_CHECK_HELPER)
    lines.append("")
    lines.extend(PythonBackend._ERROR_TEXT_HELPER)
    lines.append("")
    lines.extend(PythonBackend._INTEROP_GUARD_HELPER)
    lines.append("")
    lines.extend(stdlib.python_helpers.strip().splitlines())
    lines.append("")
    source = "\n".join(lines).rstrip() + "\n"
    tree = ast.parse(source)
    names: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.append((alias.asname or alias.name).split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                names.append(alias.asname or alias.name)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.append(node.name)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names.append(target.id)
    names = sorted(set(name for name in names if name and not name.startswith("__")))
    source += "\n__all__ = [\n" + "".join(f"    {name!r},\n" for name in names) + "]\n"
    return source


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    target = ROOT / "src" / "cleartext" / "runtime.py"
    source = build_runtime_source()
    current = target.read_text(encoding="utf-8")
    if args.check:
        if current == source:
            print(f"{target} is current ({len(source.splitlines())} lines)")
            return 0
        print(f"{target} is stale; run scripts/generate_runtime_prelude.py", file=sys.stderr)
        return 1
    target.write_text(source, encoding="utf-8")
    print(f"wrote {target} ({len(source.splitlines())} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
