"""Small compiler-symbol map, inspired by Blood's `blood map` discovery command."""
from __future__ import annotations

import ast
import re
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent


def _module_name(path: Path, root: Path) -> str:
    relative = path.relative_to(root).with_suffix("")
    parts = list(relative.parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts) or "__init__"


def _doc_first_line(
    node: ast.Module | ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef,
) -> str:
    doc = ast.get_docstring(node) or ""
    return doc.strip().splitlines()[0] if doc.strip() else ""


def _entries_for_file(path: Path, root: Path) -> list[dict[str, object]]:
    module = _module_name(path, root)
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return [{"module": module, "kind": "module", "name": module, "line": 1, "doc": ""}]
    entries: list[dict[str, object]] = [
        {
            "module": module,
            "kind": "module",
            "name": module,
            "line": 1,
            "doc": _doc_first_line(tree),
        }
    ]
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            entries.append(
                {
                    "module": module,
                    "kind": "async function" if isinstance(node, ast.AsyncFunctionDef) else "function",
                    "name": node.name,
                    "line": node.lineno,
                    "doc": _doc_first_line(node),
                }
            )
        elif isinstance(node, ast.ClassDef):
            entries.append(
                {
                    "module": module,
                    "kind": "class",
                    "name": node.name,
                    "line": node.lineno,
                    "doc": _doc_first_line(node),
                }
            )
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    entries.append(
                        {
                            "module": module,
                            "kind": "method",
                            "name": f"{node.name}.{child.name}",
                            "line": child.lineno,
                            "doc": _doc_first_line(child),
                        }
                    )
    return entries


def build_map(
    pattern: str | None = None,
    *,
    root: Path | None = None,
    include_docs: bool = False,
) -> list[dict[str, object]]:
    base = (root or PACKAGE_ROOT).resolve()
    entries: list[dict[str, object]] = []
    for path in sorted(base.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        entries.extend(_entries_for_file(path, base))
    if pattern:
        regex = re.compile(pattern, re.IGNORECASE)
        entries = [
            entry
            for entry in entries
            if regex.search(f"{entry['module']}:{entry['name']}")
        ]
    if not include_docs:
        for entry in entries:
            entry.pop("doc", None)
    return entries


def render_map(entries: list[dict[str, object]], *, include_docs: bool = False) -> str:
    lines: list[str] = []
    for entry in entries:
        line = (
            f"{entry['module']}:{entry['line']}  {entry['kind']:<12} {entry['name']}"
        )
        if include_docs and entry.get("doc"):
            line += f" — {entry['doc']}"
        lines.append(line)
    return "\n".join(lines)
