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
    relative_file = path.relative_to(root).as_posix()
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return [
            {
                "module": module,
                "kind": "module",
                "name": module,
                "line": 1,
                "end_line": 1,
                "file": relative_file,
                "doc": "",
            }
        ]
    entries: list[dict[str, object]] = [
        {
            "module": module,
            "kind": "module",
            "name": module,
            "line": 1,
            "end_line": max(len(path.read_text(encoding="utf-8", errors="replace").splitlines()), 1),
            "file": relative_file,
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
                    "end_line": node.end_lineno or node.lineno,
                    "file": relative_file,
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
                    "end_line": node.end_lineno or node.lineno,
                    "file": relative_file,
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
                            "end_line": child.end_lineno or child.lineno,
                            "file": relative_file,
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


def find_symbols(name: str, *, root: Path | None = None) -> list[dict[str, object]]:
    entries = build_map(None, root=root, include_docs=True)
    exact = [
        entry
        for entry in entries
        if entry["name"] == name
        or entry["module"] == name
        or f"{entry['module']}.{entry['name']}" == name
    ]
    if exact:
        return exact
    return [
        entry
        for entry in entries
        if str(entry["name"]).endswith(f".{name}")
    ]


def find_callers(name: str, *, root: Path | None = None) -> list[dict[str, object]]:
    """Find call sites for a compiler symbol (approximate AST call matching)."""
    base = (root or PACKAGE_ROOT).resolve()
    short = name.rsplit(".", 1)[-1]
    callers: list[dict[str, object]] = []
    seen: set[tuple[str, str, int]] = set()
    for path in sorted(base.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue
        module = _module_name(path, base)
        relative_file = path.relative_to(base).as_posix()
        parents: dict[int, ast.AST] = {}
        for parent in ast.walk(tree):
            for child in ast.iter_child_nodes(parent):
                parents[id(child)] = parent
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if isinstance(func, ast.Name):
                callee = func.id
            elif isinstance(func, ast.Attribute):
                callee = func.attr
            else:
                continue
            if callee != short:
                continue
            enclosing = parents.get(id(node))
            while enclosing is not None and not isinstance(
                enclosing, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
            ):
                enclosing = parents.get(id(enclosing))
            caller_name = enclosing.name if enclosing is not None else "<module>"
            key = (module, caller_name, node.lineno)
            if key in seen:
                continue
            seen.add(key)
            callers.append(
                {
                    "module": module,
                    "name": caller_name,
                    "line": node.lineno,
                    "file": relative_file,
                }
            )
    return callers


def find_imports(entry: dict[str, object], *, root: Path | None = None) -> list[dict[str, object]]:
    """List import statements in the file that defines *entry*."""
    base = (root or PACKAGE_ROOT).resolve()
    path = base / str(entry["file"])
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return []
    imports: list[dict[str, object]] = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            imports.append(
                {
                    "line": node.lineno,
                    "kind": "import",
                    "module": ",".join(alias.name for alias in node.names),
                    "names": [alias.name for alias in node.names],
                }
            )
        elif isinstance(node, ast.ImportFrom):
            imports.append(
                {
                    "line": node.lineno,
                    "kind": "from",
                    "module": node.module or "",
                    "names": [alias.name for alias in node.names],
                }
            )
    return imports


def render_symbol(entry: dict[str, object], *, root: Path | None = None) -> str:
    base = (root or PACKAGE_ROOT).resolve()
    path = base / str(entry["file"])
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    start = int(str(entry["line"]))
    end = int(str(entry["end_line"]))
    shown = lines[start - 1 : end]
    truncated = False
    if len(shown) > 160:
        shown = shown[:160]
        truncated = True
    header = f"{entry['module']}:{start}  {entry['kind']} {entry['name']}"
    body = "\n".join(shown)
    if truncated:
        body += "\n# … truncated; use the file directly for the rest"
    return f"{header}\n{body}"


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
