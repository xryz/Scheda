"""Measure how much of a Python tree the transpiler can lower to ClearText.

This is the measurement half of the ClearText harness gap-closing loop: scan a
directory of Python files, transpile each one, count the files that lower with no
``UnsupportedPattern`` ("clean"), compile-check every clean file (and, in project
mode, the whole import closure), and group the remaining findings by family.

Run ``python -m cleartext.coverage --help`` for the CLI. Snapshots are JSON so a
"before" and an "after" pass can be compared with ``--compare``.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import tempfile
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

EXCLUDED_PARTS = frozenset({
    ".venv", "venv", "site-packages", "node_modules", ".git", "__pycache__",
})
TEST_PARTS = frozenset({"tests", "test"})


@dataclass(frozen=True)
class CoverageOptions:
    root: Path
    include_tests: bool = False
    project: bool = False
    limit: int | None = None
    compile_check: bool = True
    max_closure: int = 25
    family: str | None = None


def normalise_message(message: str) -> str:
    message = re.sub(r"line \d+", "line N", message)
    message = re.sub(r"`[^`]*`", "`X`", message)
    return message


def wanted(path: Path, root: Path, include_tests: bool) -> bool:
    if path.suffix != ".py":
        return False
    try:
        relative_parts = path.relative_to(root).parts
    except ValueError:
        relative_parts = path.parts
    if any(part in EXCLUDED_PARTS for part in relative_parts):
        return False
    if not include_tests:
        if any(part in TEST_PARTS for part in relative_parts):
            return False
        if path.name.startswith("test_"):
            return False
    return True


def _resolve_module(root: Path, dotted: str) -> Path | None:
    parts = dotted.split(".")
    if not all(part.isidentifier() for part in parts):
        return None
    candidate = root.joinpath(*parts).with_suffix(".py")
    if candidate.is_file():
        return candidate
    package_init = root.joinpath(*parts) / "__init__.py"
    if package_init.is_file():
        return package_init
    return None


class _ImportGraph:
    """Memoised local-import graph used only to bound project compile checks."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self._imports: dict[Path, list[Path]] = {}
        self._closures: dict[Path, frozenset[Path]] = {}

    def imports(self, path: Path) -> list[Path]:
        cached = self._imports.get(path)
        if cached is not None:
            return cached
        found: list[Path] = []
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            self._imports[path] = []
            return []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    target = _resolve_module(self.root, alias.name)
                    if target is None and "." in alias.name:
                        target = _resolve_module(self.root, alias.name.split(".")[0])
                    if target is not None:
                        found.append(target)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if node.level:
                    base = path.parent
                    for _ in range(node.level - 1):
                        base = base.parent
                    try:
                        relative = base.relative_to(self.root).parts
                    except ValueError:
                        continue
                    module = ".".join([*relative, *([module] if module else [])])
                if not module:
                    continue
                target = _resolve_module(self.root, module)
                if target is not None:
                    found.append(target)
                for alias in node.names:
                    sub = _resolve_module(self.root, f"{module}.{alias.name}")
                    if sub is not None:
                        found.append(sub)
        self._imports[path] = found
        return found

    def closure_size(self, path: Path, budget: int) -> int | None:
        """Size of the import closure, or None when it exceeds ``budget``."""
        cached = self._closures.get(path)
        if cached is not None:
            return len(cached) if len(cached) <= budget else None
        seen: set[Path] = {path}
        stack = [path]
        while stack:
            for next_path in self.imports(stack.pop()):
                if next_path not in seen:
                    seen.add(next_path)
                    if len(seen) > budget:
                        return None
                    stack.append(next_path)
        result = frozenset(seen)
        if len(result) <= budget:
            self._closures[path] = result
        return len(result)


def _compile_single(cleartext: str) -> str | None:
    from cleartext.transpile_python import generated_cleartext_error

    return generated_cleartext_error(cleartext)


def _compile_project(
    cleartext: str,
    source_path: Path,
    root: Path,
    modules: tuple,
) -> str | None:
    from cleartext.compiler import compile_file
    from cleartext.errors import ClearTextError

    with tempfile.TemporaryDirectory() as temporary:
        temporary_root = Path(temporary)
        for module in modules:
            target = temporary_root.joinpath(*module.name.split(".")).with_suffix(".ct")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(module.cleartext, encoding="utf-8")
        try:
            relative = source_path.relative_to(root)
        except ValueError:
            relative = Path(source_path.name)
        entry_path = temporary_root / relative.with_suffix(".ct")
        entry_path.parent.mkdir(parents=True, exist_ok=True)
        entry_path.write_text(cleartext, encoding="utf-8")
        try:
            compile_file(entry_path, module_root=temporary_root)
        except ClearTextError as exc:
            lines = [part.strip() for part in str(exc).splitlines() if part.strip()]
            return " | ".join(lines[:3])[:200] if lines else str(exc)
    return None


def scan(options: CoverageOptions, progress=None) -> dict:
    """Run one coverage pass and return a JSON-serialisable snapshot."""
    from cleartext.transpile_python import transpile_python_source

    root = options.root.resolve()
    if not root.is_dir():
        raise SystemExit(f"Not a directory: {root}")
    files = sorted(
        path for path in root.rglob("*.py")
        if wanted(path, root, options.include_tests)
    )
    if options.limit is not None:
        files = files[: options.limit]
    family_pattern = re.compile(options.family, re.IGNORECASE) if options.family else None
    graph = _ImportGraph(root) if options.project else None

    messages: Counter[str] = Counter()
    family_messages: Counter[str] = Counter()
    compile_failures: list[dict[str, str]] = []
    clean = compile_ok = skipped_module_findings = skipped_large_closure = 0
    parse_errors = 0
    findings_total = 0
    family_total = 0
    started = time.time()

    for index, path in enumerate(files, 1):
        try:
            source = path.read_text(encoding="utf-8", errors="replace")
            if options.project:
                result = transpile_python_source(
                    source,
                    source_path=path,
                    project_root=root,
                    build_modules=False,
                )
            else:
                result = transpile_python_source(source)
        except SyntaxError:
            parse_errors += 1
            continue
        except Exception:  # noqa: BLE001 - a crashing file is a parse/scan error
            parse_errors += 1
            continue
        if result.unsupported:
            for pattern in result.unsupported:
                findings_total += 1
                normalised = normalise_message(pattern.message)
                messages[normalised] += 1
                if family_pattern is not None and family_pattern.search(pattern.message):
                    family_total += 1
                    family_messages[normalised] += 1
            continue
        clean += 1
        if not options.compile_check:
            continue
        relative_label = str(path.relative_to(root))
        if options.project:
            closure_size = graph.closure_size(path, options.max_closure) if graph else 1
            if closure_size is None:
                skipped_large_closure += 1
                continue
            try:
                built = transpile_python_source(
                    source,
                    source_path=path,
                    project_root=root,
                    build_modules=True,
                )
            except Exception as exc:  # noqa: BLE001
                compile_failures.append({"file": relative_label, "error": repr(exc)})
                continue
            if built.unsupported:
                compile_failures.append(
                    {"file": relative_label, "error": built.unsupported[0].message[:200]}
                )
                continue
            if any(module.unsupported for module in built.modules):
                skipped_module_findings += 1
                continue
            try:
                error = _compile_project(built.cleartext, path, root, built.modules)
            except Exception as exc:  # noqa: BLE001 - a compiler crash is a compile failure
                error = f"{type(exc).__name__}: {exc}"
        else:
            error = _compile_single(result.cleartext)
        if error is None:
            compile_ok += 1
        else:
            compile_failures.append({"file": relative_label, "error": error})
        if progress is not None and index % 200 == 0:
            progress(f"  {index}/{len(files)} clean={clean} compile_ok={compile_ok}")

    snapshot: dict = {
        "root": str(root),
        "mode": "project" if options.project else "single",
        "files": len(files),
        "clean": clean,
        "compile_ok": compile_ok,
        "compile_failures": compile_failures[:50],
        "compile_failure_count": len(compile_failures),
        "skipped_module_findings": skipped_module_findings,
        "skipped_large_closure": skipped_large_closure,
        "parse_errors": parse_errors,
        "findings": findings_total,
        "messages": dict(messages.most_common(200)),
    }
    if family_pattern is not None:
        snapshot["family"] = options.family
        snapshot["family_findings"] = family_total
        snapshot["family_messages"] = dict(family_messages.most_common(100))
    snapshot["seconds"] = round(time.time() - started, 1)
    return snapshot


def _family_total_from_snapshot(snapshot: dict, family: str | None) -> int | None:
    if family is None:
        return None
    pattern = re.compile(family, re.IGNORECASE)
    messages = dict(snapshot.get("messages", {}))
    return sum(count for message, count in messages.items() if pattern.search(message))


def compare(before: dict, after: dict, family: str | None = None, top: int = 15) -> list[str]:
    """Return report lines describing ``before`` -> ``after``."""

    def delta(key: str) -> str:
        old = before.get(key, 0)
        new = after.get(key, 0)
        return f"{old} -> {new} ({new - old:+d})"

    lines = [
        f"files:        {after.get('files', 0)}",
        f"clean:        {delta('clean')}",
        f"compile_ok:   {delta('compile_ok')}",
        f"findings:     {delta('findings')}",
    ]
    family_used = family or after.get("family") or before.get("family")
    if family_used:
        old_family = _family_total_from_snapshot(before, family_used)
        new_family = _family_total_from_snapshot(after, family_used)
        if old_family is not None and new_family is not None:
            change = new_family - old_family
            lines.append(f"family ({family_used}): {old_family} -> {new_family} ({change:+d})")
    old_messages = before.get("messages", {})
    new_messages = after.get("messages", {})
    changes = sorted(
        (
            (new_messages.get(message, 0) - old_messages.get(message, 0), message)
            for message in set(old_messages) | set(new_messages)
        ),
        key=lambda item: item[0],
    )
    lines.append(f"top reduced families (top {top}):")
    for change, message in changes[:top]:
        lines.append(f"  {change:+7d}  {message}")
    lines.append(f"top grown families (top {top}):")
    for change, message in reversed(changes[-top:]):
        if change > 0:
            lines.append(f"  {change:+7d}  {message}")
    return lines


def _print_snapshot(snapshot: dict, top: int) -> None:
    print(json.dumps({
        key: snapshot[key]
        for key in (
            "root", "mode", "files", "clean", "compile_ok",
            "compile_failure_count", "skipped_module_findings",
            "skipped_large_closure", "parse_errors", "findings",
            "family_findings", "seconds",
        )
        if key in snapshot
    }, indent=1))
    for failure in snapshot.get("compile_failures", [])[:10]:
        print(f"FAIL {failure['file']}: {failure['error']}")
    print(f"TOP {top}:")
    for message, count in Counter(snapshot.get("messages", {})).most_common(top):
        print(f"{count:7d}  {message}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cleartext-coverage",
        description="Measure ClearText transpile coverage over a Python directory.",
    )
    parser.add_argument("--root", type=Path, required=True, help="Python tree to scan.")
    parser.add_argument(
        "--include-tests", action="store_true", help="Include tests/ and test_*.py files."
    )
    parser.add_argument(
        "--project", action="store_true",
        help="Resolve project-local imports through source_path and compile-check the project.",
    )
    parser.add_argument("--limit", type=int, default=None, help="Scan only the first N files.")
    parser.add_argument("--no-compile", action="store_true", help="Skip compile checks.")
    parser.add_argument(
        "--max-closure", type=int, default=25,
        help="Project mode: only compile-check files whose import closure is at most N modules.",
    )
    parser.add_argument(
        "--family", default=None,
        help="Regex (case-insensitive) selecting a finding family to count separately.",
    )
    parser.add_argument("--json-out", type=Path, default=None, help="Write the snapshot JSON here.")
    parser.add_argument(
        "--compare", type=Path, default=None, help="Compare against a snapshot JSON."
    )
    parser.add_argument("--top", type=int, default=40, help="Number of top findings to print.")
    parser.add_argument("--quiet", action="store_true", help="Print only the comparison report.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    options = CoverageOptions(
        root=args.root,
        include_tests=args.include_tests,
        project=args.project,
        limit=args.limit,
        compile_check=not args.no_compile,
        max_closure=args.max_closure,
        family=args.family,
    )
    snapshot = scan(options)
    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(snapshot, indent=1), encoding="utf-8")
    if args.compare is not None:
        before = json.loads(args.compare.read_text(encoding="utf-8"))
        for line in compare(before, snapshot, family=args.family):
            print(line)
    if not args.quiet:
        _print_snapshot(snapshot, args.top)
    return 0


if __name__ == "__main__":
    sys.exit(main())
