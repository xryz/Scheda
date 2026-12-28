from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from cleartext import cache, ir
from cleartext.manifest import COMPILER_MANIFEST
from cleartext.property import PROPERTY_SCHEMA, run_properties
from cleartext.toolchain import ToolchainInstallError, install_toolchain
from cleartext.compiler import (
    compile_file,
    lower_file_to_ir,
    validate_file,
    validate_file_with_summary,
    validate_source_with_summary,
)
from cleartext.errors import ClearTextError
from cleartext.formatter import format_source
from cleartext.libraries import (
    inspect_library_dependencies,
    list_libraries,
    list_library_load_errors,
)
from cleartext.packages import (
    DictionaryAlias,
    load_packages_aliases,
    load_packages_config,
    serialize_packages_config,
)
from cleartext.stubgen import generate_module_stub, render_stub_toml, write_stub_toml
from cleartext.symbol_map import (
    build_map,
    find_callers,
    find_imports,
    find_symbols,
    render_map,
    render_symbol,
)
from cleartext.transpile_python import transpile_python_source

JSON_SCHEMA_VERSION = "1"
COMPAT_COMPILE = "compile_json_v1"
COMPAT_VALIDATE = "validate_json_v1"
COMPAT_CHECK = "check_json_v1"
COMPAT_LIBRARIES = "libraries_json_v1"
COMPAT_PACKAGES = "packages_json_v1"
COMPAT_TOOLCHAIN = "toolchain_json_v1"
COMPAT_MAP = "map_json_v1"
COMPAT_MANIFEST = "compiler_manifest_json_v1"
COMPAT_PROPERTY = "property_json_v1"
COMPAT_SHOW = "show_json_v1"
COMPAT_RESOLVE_WORD = "resolve_word_json_v1"
COMPAT_SEARCH_FUNCTIONS = "search_functions_json_v1"
COMPAT_VOCABULARY = "vocabulary_json_v1"
COMPAT_RUN_EXAMPLES = "run_examples_json_v1"
COMPAT_READABILITY = "readability_json_v1"
COMPAT_TRANSPILE_PYTHON = "transpile_python_json_v1"
DEFAULT_RESOLVER_PRECEDENCE = (
    "local",
    "explicit_namespace",
    "project_dictionary",
    "third_party",
    "first_party",
    "core_stdlib",
)


def _package_version() -> str:
    try:
        return importlib.metadata.version("cleartext")
    except importlib.metadata.PackageNotFoundError:
        return "0.7.0b1"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cleartext")
    parser.add_argument(
        "--version",
        action="version",
        version=f"cleartext {_package_version()}",
    )
    subcommands = parser.add_subparsers(dest="command", required=True)

    compile_parser = subcommands.add_parser("compile", help="Compile a .ct file to Python.")
    compile_parser.add_argument("path", type=Path)
    compile_parser.add_argument(
        "--stdout",
        action="store_true",
        help="Print Python instead of writing a file.",
    )
    compile_parser.add_argument(
        "--strict-warnings",
        action="store_true",
        help="Treat compiler warnings as a failed build.",
    )
    compile_json_group = compile_parser.add_mutually_exclusive_group()
    compile_json_group.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable compile results (success or failure).",
    )
    compile_json_group.add_argument(
        "--json-errors",
        action="store_true",
        help="Emit compiler errors as JSON.",
    )
    compile_parser.add_argument(
        "--emit-ir",
        action="store_true",
        help="Emit typed IR JSON instead of Python code.",
    )
    compile_entrypoint_group = compile_parser.add_mutually_exclusive_group()
    compile_entrypoint_group.add_argument(
        "--entrypoint",
        help=(
            "Append Python __main__ guard that calls this function "
            "(source name or generated symbol name)."
        ),
    )
    compile_entrypoint_group.add_argument(
        "--entrypoint-export",
        action="store_true",
        help="Append Python __main__ guard for first declared `Export ...` function.",
    )
    compile_parser.add_argument(
        "--module-root",
        type=Path,
        default=None,
        help=(
            "Directory that `use module.path.` imports resolve against "
            "(defaults to the source file's directory)."
        ),
    )
    compile_parser.add_argument(
        "--strict-needs",
        action="store_true",
        help="Require Needs declarations for capability-bearing library calls.",
    )

    run_parser = subcommands.add_parser(
        "run", help="Compile a .ct file and execute its generated Python."
    )
    run_parser.add_argument("path", type=Path)
    run_parser.add_argument(
        "--entrypoint",
        default=None,
        help="Optional entrypoint function to call from the generated __main__ guard.",
    )
    run_parser.add_argument(
        "--module-root",
        type=Path,
        default=None,
        help="Optional module root for project imports.",
    )
    run_parser.add_argument(
        "--strict-needs",
        action="store_true",
        help="Require Needs declarations for capability-bearing library calls.",
    )

    new_parser = subcommands.add_parser(
        "new", help="Create a small ClearText project directory with main.ct."
    )
    new_parser.add_argument("name", type=Path, help="Directory name/path to create.")

    check_parser = subcommands.add_parser(
        "check",
        help="Validate every .ct file under a path, optionally using the incremental cache.",
    )
    check_parser.add_argument(
        "path",
        nargs="?",
        default=Path("."),
        type=Path,
        help="Directory to scan. Defaults to current directory.",
    )
    check_parser.add_argument(
        "--cache",
        action="store_true",
        help="Reuse cached per-file validation outcomes keyed by source and compiler hash.",
    )
    check_parser.add_argument(
        "--json",
        action="store_true",
        help="Output check results as JSON.",
    )
    check_parser.add_argument(
        "--strict-needs",
        action="store_true",
        help="Require Needs declarations for any capability-bearing library calls in functions.",
    )

    validate_parser = subcommands.add_parser(
        "validate",
        help="Parse and type-check a .ct file without writing output files.",
    )
    validate_parser.add_argument("path", type=Path)
    validate_json_group = validate_parser.add_mutually_exclusive_group()
    validate_json_group.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable validation diagnostics.",
    )
    validate_json_group.add_argument(
        "--json-errors",
        action="store_true",
        help="Emit validation errors as JSON.",
    )
    validate_parser.add_argument(
        "--strict-warnings",
        action="store_true",
        help="Treat compiler warnings as a failed validation.",
    )
    validate_parser.add_argument(
        "--check-deps",
        action="store_true",
        help="Report missing declared schema dependencies for referenced libraries.",
    )
    validate_parser.add_argument(
        "--strict-needs",
        action="store_true",
        help="Require Needs declarations for any capability-bearing library calls in functions.",
    )

    libraries_parser = subcommands.add_parser(
        "libraries",
        help="List loaded library contracts and schema load errors.",
    )
    libraries_parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show functions and required options for each loaded library.",
    )
    libraries_parser.add_argument(
        "--json",
        action="store_true",
        help="Output libraries and load errors as JSON.",
    )
    libraries_parser.add_argument(
        "--check-deps",
        action="store_true",
        help="Check optional Python package dependencies declared by schemas.",
    )

    packages_parser = subcommands.add_parser(
        "packages",
        help="Load and validate cleartext.packages.toml project manifest.",
    )
    packages_parser.add_argument(
        "--json",
        action="store_true",
        help="Output package manifest status as JSON.",
    )
    packages_parser.add_argument(
        "--path",
        type=Path,
        help="Optional explicit path to a packages manifest file.",
    )

    toolchain_parser = subcommands.add_parser(
        "toolchain",
        help="Show or check the project toolchain pin in cleartext.packages.toml.",
    )
    toolchain_parser.add_argument(
        "action",
        nargs="?",
        choices=("show", "check", "list", "use", "install"),
        default="show",
        help="show/check the pin, list installed toolchains, use VERSION, or install VERSION.",
    )
    toolchain_parser.add_argument(
        "version",
        nargs="?",
        default=None,
        help="Installed version for `toolchain use` or version to `toolchain install`.",
    )
    toolchain_parser.add_argument(
        "--repo",
        default=None,
        help="GitHub OWNER/REPO for `toolchain install` downloads.",
    )
    toolchain_parser.add_argument(
        "--archive",
        type=Path,
        default=None,
        help="Local wheel for `toolchain install`.",
    )
    toolchain_parser.add_argument(
        "--checksums",
        type=Path,
        default=None,
        help="SHA256SUMS.txt for `toolchain install --archive`.",
    )
    toolchain_parser.add_argument(
        "--path",
        type=Path,
        help="Optional explicit path to a packages manifest file.",
    )
    toolchain_parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable toolchain status.",
    )

    map_parser = subcommands.add_parser(
        "map",
        help="List compiler modules and symbols, optionally filtered by a regex.",
    )
    map_parser.add_argument(
        "pattern",
        nargs="?",
        default=None,
        help="Optional regex over module:name.",
    )
    map_parser.add_argument(
        "--docs",
        action="store_true",
        help="Show the first docstring line for each entry.",
    )
    map_parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable map entries.",
    )
    map_parser.add_argument(
        "--deps",
        action="store_true",
        help="List top-level imports per matched module instead of symbols.",
    )

    property_parser = subcommands.add_parser(
        "property",
        help="Run deterministic format/compile property checks with replay tokens.",
    )
    property_parser.add_argument(
        "path",
        nargs="?",
        default=Path("examples"),
        type=Path,
        help="Directory containing .ct files. Defaults to ./examples",
    )
    property_parser.add_argument(
        "--seed",
        type=int,
        default=0,
        help="Deterministic shuffle seed (default 0).",
    )
    property_parser.add_argument(
        "--replay",
        default=None,
        help="Replay token printed by a failed run (ctp1_<seed>_<pathhash>).",
    )
    property_parser.add_argument(
        "--json",
        action="store_true",
        help="Output property results as JSON.",
    )

    manifest_parser = subcommands.add_parser(
        "manifest",
        help="Print the compiler package trust/capabilities declaration.",
    )
    manifest_parser.add_argument(
        "--json",
        action="store_true",
        help="Emit the manifest as machine-readable JSON.",
    )

    show_parser = subcommands.add_parser(
        "show",
        help="Show a compiler symbol's source and first docstring line.",
    )
    show_parser.add_argument("name", help="Symbol name, qualified name, or module name.")
    show_parser.add_argument(
        "--json",
        action="store_true",
        help="Emit the matching entry and source as JSON.",
    )
    show_parser.add_argument(
        "--callers",
        action="store_true",
        help="List call sites instead of printing the definition.",
    )
    show_parser.add_argument(
        "--deps",
        action="store_true",
        help="List imports of the file that defines the symbol.",
    )

    resolve_word_parser = subcommands.add_parser(
        "resolve-word",
        help="Resolve a vocabulary word using dictionary/library precedence rules.",
    )
    resolve_word_parser.add_argument("word", help="Word or phrase to resolve.")
    resolve_word_parser.add_argument(
        "--json",
        action="store_true",
        help="Output word resolution status as JSON.",
    )
    resolve_word_parser.add_argument(
        "--path",
        type=Path,
        help="Optional explicit path to a packages manifest file.",
    )

    format_parser = subcommands.add_parser(
        "format",
        help="Format a .ct file for stable readability.",
    )
    format_parser.add_argument("path", type=Path)
    format_parser.add_argument(
        "--stdout",
        action="store_true",
        help="Print formatted source instead of writing the file.",
    )
    format_parser.add_argument(
        "--chain-delimiter",
        choices=["->", "|>"],
        default="->",
        help="Preferred delimiter for multiline composition step lines.",
    )
    format_parser.add_argument(
        "--check",
        action="store_true",
        help="Return exit code 2 when formatting changes are required.",
    )

    search_parser = subcommands.add_parser(
        "search-functions",
        help="Search function vocabulary across loaded library schemas.",
    )
    search_parser.add_argument("query", help="Search query for source names, aliases, or symbols.")
    search_parser.add_argument(
        "--json",
        action="store_true",
        help="Output search results as JSON.",
    )
    search_parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Maximum number of results to return.",
    )
    search_parser.add_argument(
        "--library",
        action="append",
        default=[],
        help=(
            "Filter search to one or more libraries by name, namespace, or "
            "namespace@version (repeatable)."
        ),
    )
    search_parser.add_argument(
        "--in",
        dest="search_fields",
        action="append",
        choices=["source", "alias", "symbol", "category", "concept", "keyword", "example"],
        default=[],
        help=(
            "Restrict matching to one or more fields "
            "(repeatable: source, alias, symbol, category, concept, keyword, example)."
        ),
    )
    search_parser.add_argument(
        "--strict",
        action="store_true",
        help="Return exit code 2 when no matches are found.",
    )

    vocabulary_parser = subcommands.add_parser(
        "vocabulary",
        help="Generate intent-grouped function vocabulary from loaded library schemas.",
    )
    vocabulary_parser.add_argument(
        "--group-by",
        choices=["category", "concept"],
        default="category",
        help="Grouping strategy for vocabulary output.",
    )
    vocabulary_parser.add_argument(
        "--library",
        action="append",
        default=[],
        help=(
            "Filter output to one or more libraries by name, namespace, or "
            "namespace@version (repeatable)."
        ),
    )
    vocabulary_parser.add_argument(
        "--json",
        action="store_true",
        help="Output grouped vocabulary as JSON.",
    )
    vocabulary_parser.add_argument(
        "--markdown",
        action="store_true",
        help="Render grouped vocabulary as Markdown documentation.",
    )
    vocabulary_parser.add_argument(
        "--output",
        type=Path,
        help="Write Markdown output to a file path instead of stdout.",
    )

    run_examples_parser = subcommands.add_parser(
        "run-examples",
        help="Validate and compile example .ct files, skipping ones with missing declared deps.",
    )
    run_examples_parser.add_argument(
        "path",
        nargs="?",
        default=Path("examples"),
        type=Path,
        help="Directory containing example .ct files. Defaults to ./examples",
    )
    run_examples_parser.add_argument(
        "--json",
        action="store_true",
        help="Output run results as JSON.",
    )
    run_examples_parser.add_argument(
        "--strict-skips",
        action="store_true",
        help="Return exit code 2 when one or more examples are skipped.",
    )
    run_examples_parser.add_argument(
        "--cache",
        action="store_true",
        help="Reuse cached validate/compile outcomes keyed by source and compiler hash.",
    )
    run_examples_parser.add_argument(
        "--strict-needs",
        action="store_true",
        help="Require Needs declarations for capability-bearing library calls.",
    )

    readability_parser = subcommands.add_parser(
        "readability",
        help="Estimate reading difficulty and assumed knowledge for a .ct file.",
    )
    readability_parser.add_argument("path", type=Path)
    readability_parser.add_argument(
        "--json",
        action="store_true",
        help="Output readability profile as JSON.",
    )

    stub_parser = subcommands.add_parser(
        "generate-stub",
        help="Generate a library schema stub from a Python module.",
    )
    stub_parser.add_argument("--module", required=True, help="Python module path to inspect.")
    stub_parser.add_argument("--name", required=True, help="Library name for the generated schema.")
    stub_parser.add_argument(
        "--namespace",
        help="Library namespace for the generated schema. Defaults to cleartext.<name>.",
    )
    stub_parser.add_argument(
        "--version",
        default="1.0.0",
        help="Library version for the generated schema.",
    )
    stub_parser.add_argument(
        "--description",
        help="Description for the generated schema.",
    )
    stub_parser.add_argument(
        "--max-functions",
        type=int,
        help="Maximum number of callables to include.",
    )
    stub_parser.add_argument(
        "--include-private",
        action="store_true",
        help="Include underscore-prefixed callables.",
    )
    stub_parser.add_argument(
        "--unknown-params-as",
        choices=["unknown", "number"],
        default="unknown",
        help="Fallback type for parameters without usable annotations.",
    )
    stub_parser.add_argument(
        "--stdout",
        action="store_true",
        help="Write the generated schema to stdout instead of a file.",
    )
    stub_parser.add_argument(
        "--output",
        type=Path,
        help="Output TOML path. Defaults to src/cleartext/libraries/schemas/<name>.toml",
    )

    transpile_python_parser = subcommands.add_parser(
        "transpile-python",
        help="Transpile a supported Python subset into ClearText source.",
    )
    transpile_python_parser.add_argument("path", type=Path)
    transpile_python_parser.add_argument(
        "--to",
        choices=["cleartext"],
        default="cleartext",
        help="Output language target.",
    )
    transpile_python_parser.add_argument(
        "--stdout",
        action="store_true",
        help="Print transpiled ClearText to stdout instead of writing a file.",
    )
    transpile_python_parser.add_argument(
        "--allow-partial",
        action="store_true",
        help="Emit output even when unsupported Python patterns are found.",
    )
    transpile_python_parser.add_argument(
        "--verify",
        action="store_true",
        help="Compile the generated ClearText and report compile errors as unsupported patterns.",
    )
    transpile_python_parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable transpile output and diagnostics.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "run":
        return _run_command(
            path=args.path,
            entrypoint=args.entrypoint,
            module_root=args.module_root,
            strict_needs=args.strict_needs,
        )
    if args.command == "new":
        return _new_command(name=args.name)
    if args.command == "compile":
        return _compile_command(
            args.path,
            args.stdout,
            args.json_errors,
            args.emit_ir,
            args.json,
            args.strict_warnings,
            args.entrypoint,
            args.entrypoint_export,
            args.module_root,
            strict_needs=args.strict_needs,
        )
    if args.command == "check":
        return _check_command(
            path=args.path,
            use_cache=args.cache,
            as_json=args.json,
            strict_needs=args.strict_needs,
        )
    if args.command == "validate":
        return _validate_command(
            args.path,
            args.json,
            args.json_errors,
            args.strict_warnings,
            args.check_deps,
            strict_needs=args.strict_needs,
        )
    if args.command == "libraries":
        return _libraries_command(
            verbose=args.verbose,
            as_json=args.json,
            check_deps=args.check_deps,
        )
    if args.command == "packages":
        return _packages_command(path=args.path, as_json=args.json)
    if args.command == "toolchain":
        return _toolchain_command(
            action=args.action,
            path=args.path,
            as_json=args.json,
            version=args.version,
            repo=args.repo,
            archive=args.archive,
            checksums=args.checksums,
        )
    if args.command == "map":
        return _map_command(
            pattern=args.pattern,
            include_docs=args.docs,
            as_json=args.json,
            deps=args.deps,
        )
    if args.command == "property":
        return _property_command(
            path=args.path,
            seed=args.seed,
            replay=args.replay,
            as_json=args.json,
        )
    if args.command == "manifest":
        return _manifest_command(as_json=args.json)
    if args.command == "show":
        return _show_command(
            name=args.name,
            as_json=args.json,
            callers=args.callers,
            deps=args.deps,
        )
    if args.command == "resolve-word":
        return _resolve_word_command(word=args.word, path=args.path, as_json=args.json)
    if args.command == "format":
        return _format_command(
            path=args.path,
            stdout=args.stdout,
            chain_delimiter=args.chain_delimiter,
            check_only=args.check,
        )
    if args.command == "search-functions":
        return _search_functions_command(
            query=args.query,
            as_json=args.json,
            limit=args.limit,
            library_filters=args.library,
            search_fields=args.search_fields,
            strict=args.strict,
        )
    if args.command == "vocabulary":
        return _vocabulary_command(
            group_by=args.group_by,
            library_filters=args.library,
            as_json=args.json,
            as_markdown=args.markdown,
            output=args.output,
        )
    if args.command == "run-examples":
        return _run_examples_command(
            path=args.path,
            as_json=args.json,
            strict_skips=args.strict_skips,
            use_cache=args.cache,
            strict_needs=args.strict_needs,
        )
    if args.command == "readability":
        return _readability_command(path=args.path, as_json=args.json)
    if args.command == "generate-stub":
        return _generate_stub_command(
            module=args.module,
            name=args.name,
            namespace=args.namespace,
            version=args.version,
            description=args.description,
            max_functions=args.max_functions,
            include_private=args.include_private,
            unknown_params_as=args.unknown_params_as,
            stdout=args.stdout,
            output=args.output,
        )
    if args.command == "transpile-python":
        return _transpile_python_command(
            path=args.path,
            target=args.to,
            stdout=args.stdout,
            allow_partial=args.allow_partial,
            verify=args.verify,
            as_json=args.json,
        )
    raise AssertionError(f"Unhandled command: {args.command}")


def _new_command(*, name: Path) -> int:
    target = Path(name)
    if target.exists():
        if not target.is_dir():
            print(f"Refusing to overwrite non-directory {target}", file=sys.stderr)
            return 1
        if any(target.iterdir()):
            print(f"Directory already exists and is not empty: {target}", file=sys.stderr)
            return 1
    try:
        target.mkdir(parents=True, exist_ok=True)
        program = target / "main.ct"
        program.write_text(
            'using core.\n'
            'using io.\n'
            '\n'
            f'Show "Hello from {target.name}.".\n',
            encoding="utf-8",
        )
    except OSError as error:
        print(f"Could not create project: {error}", file=sys.stderr)
        return 1
    print(f"Created {program}")
    print(f"Next: cleartext run {program}")
    return 0


def _run_command(
    *,
    path: Path,
    entrypoint: str | None,
    module_root: Path | None,
    strict_needs: bool = False,
) -> int:
    try:
        python_source = compile_file(
            path,
            entrypoint=entrypoint,
            module_root=module_root,
            strict_needs=strict_needs,
        )
    except (OSError, ClearTextError) as error:
        print(str(error), file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory(prefix="cleartext-run-") as temporary:
        script = Path(temporary) / "main.py"
        script.write_text(python_source, encoding="utf-8")
        env = dict(os.environ)
        package_parent = str(Path(__file__).resolve().parent.parent)
        existing = env.get("PYTHONPATH")
        env["PYTHONPATH"] = (
            package_parent if not existing else package_parent + os.pathsep + existing
        )
        try:
            completed = subprocess.run([sys.executable, str(script)], env=env)
        except KeyboardInterrupt:
            return 130
        return completed.returncode


def _compile_command(
    path: Path,
    stdout: bool,
    json_errors: bool,
    emit_ir: bool,
    as_json: bool,
    strict_warnings: bool,
    entrypoint: str | None,
    entrypoint_export: bool,
    module_root: Path | None = None,
    strict_needs: bool = False,
) -> int:
    try:
        source = path.read_text(encoding="utf-8")
        summary = (
            validate_source_with_summary(source, strict_needs=strict_needs)
            if as_json or strict_warnings
            else None
        )
        if strict_warnings and summary is not None and summary.warnings:
            if as_json:
                payload = _strict_warning_failure_payload(
                    command="compile",
                    compat=COMPAT_COMPILE,
                    path=path,
                    summary=summary,
                )
                print(json.dumps(payload, indent=2, sort_keys=True))
                return 2
            if json_errors:
                payload = _strict_warning_failure_payload(
                    command="compile",
                    compat=COMPAT_COMPILE,
                    path=path,
                    summary=summary,
                )
                print(json.dumps(payload, indent=2, sort_keys=True), file=sys.stderr)
                return 2
            warning_count = _print_warnings(summary)
            print(f"Total warnings: {warning_count}", file=sys.stderr)
            print("Warnings treated as errors (--strict-warnings).", file=sys.stderr)
            return 2
        if emit_ir:
            compiled_ir = lower_file_to_ir(path, module_root=module_root)
            ir_payload = ir.serialize_program(compiled_ir)
        else:
            python = compile_file(
                path,
                entrypoint=entrypoint,
                entrypoint_from_export=entrypoint_export,
                module_root=module_root,
                strict_needs=strict_needs,
            )
    except ClearTextError as error:
        if as_json:
            payload = _json_failure_payload(
                command="compile",
                compat=COMPAT_COMPILE,
                path=path,
                error_payload=_error_payload(error, source),
            )
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 1
        if json_errors:
            payload = _json_failure_payload(
                command="compile",
                compat=COMPAT_COMPILE,
                path=path,
                error_payload=_error_payload(error, source),
            )
            print(json.dumps(payload, indent=2, sort_keys=True), file=sys.stderr)
            return 1
        print(error.render(source) if "source" in locals() else str(error), file=sys.stderr)
        return 1
    if emit_ir:
        ir_json = json.dumps(ir_payload, indent=2, sort_keys=True)
        output_kind = "ir"
        metadata = _output_metadata(ir_json)
        if stdout:
            if as_json:
                payload = {
                    "schema_version": JSON_SCHEMA_VERSION,
                    "command": "compile",
                    "compat": COMPAT_COMPILE,
                    "ok": True,
                    "path": str(path),
                    "output_kind": output_kind,
                    "stdout": True,
                    "warnings": _warnings_payload(summary),
                    "output": ir_json,
                    "metadata": metadata,
                    "summary": _validation_summary_payload(summary),
                }
                print(json.dumps(payload, indent=2, sort_keys=True))
                return 0
            print(ir_json)
            return 0
        output_path = path.with_suffix(".ir.json")
        output_path.write_text(ir_json, encoding="utf-8")
        if as_json:
            payload = {
                "schema_version": JSON_SCHEMA_VERSION,
                "command": "compile",
                "compat": COMPAT_COMPILE,
                "ok": True,
                "path": str(path),
                "output_kind": output_kind,
                "stdout": False,
                "warnings": _warnings_payload(summary),
                "output_path": str(output_path),
                "metadata": metadata,
                "summary": _validation_summary_payload(summary),
            }
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 0
        print(f"Wrote {output_path}")
        return 0
    metadata = _output_metadata(python)
    if stdout:
        if as_json:
            payload = {
                "schema_version": JSON_SCHEMA_VERSION,
                "command": "compile",
                "compat": COMPAT_COMPILE,
                "ok": True,
                "path": str(path),
                "output_kind": "python",
                "stdout": True,
                "warnings": _warnings_payload(summary),
                "output": python,
                "metadata": metadata,
                "summary": _validation_summary_payload(summary),
            }
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 0
        print(python, end="")
        return 0
    output_path = path.with_suffix(".py")
    output_path.write_text(python, encoding="utf-8")
    if as_json:
        payload = {
            "schema_version": JSON_SCHEMA_VERSION,
            "command": "compile",
            "compat": COMPAT_COMPILE,
            "ok": True,
            "path": str(path),
            "output_kind": "python",
            "stdout": False,
            "warnings": _warnings_payload(summary),
            "output_path": str(output_path),
            "metadata": metadata,
            "summary": _validation_summary_payload(summary),
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 0
    print(f"Wrote {output_path}")
    return 0


def _property_command(
    *, path: Path, seed: int, replay: str | None, as_json: bool
) -> int:
    result = run_properties(path, seed=seed, replay=replay)
    if as_json:
        payload = {
            "schema_version": JSON_SCHEMA_VERSION,
            "command": "property",
            "compat": COMPAT_PROPERTY,
            "warnings": [],
            **result,
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
    elif result.get("ok"):
        print(f"Property checks passed ({result['checked']} files, seed {result.get('seed', seed)})")
    else:
        if result.get("error"):
            print(f"Property checks failed: {result['error']}", file=sys.stderr)
        for failure in result.get("failures", []):
            if not isinstance(failure, dict):
                continue
            print(
                f"{failure['path']}: {failure['failure']} — {failure['message']} "
                f"[{failure['replay']}]",
                file=sys.stderr,
            )
    return 0 if result.get("ok") else 1


def _manifest_command(*, as_json: bool) -> int:
    if as_json:
        print(
            json.dumps(
                {
                    "schema_version": JSON_SCHEMA_VERSION,
                    "command": "manifest",
                    "compat": COMPAT_MANIFEST,
                    "ok": True,
                    "manifest": COMPILER_MANIFEST,
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0
    print(f"name: {COMPILER_MANIFEST['name']}")
    print(f"trust: {COMPILER_MANIFEST['trust']}")
    capabilities = COMPILER_MANIFEST.get("capabilities")
    if isinstance(capabilities, list):
        print("capabilities: " + ", ".join(str(item) for item in capabilities))
    else:
        print("capabilities: none")
    dependencies = COMPILER_MANIFEST.get("dependencies")
    if isinstance(dependencies, list) and dependencies:
        print("dependencies: " + ", ".join(str(item) for item in dependencies))
    else:
        print("dependencies: none")
    return 0


def _show_command(
    *, name: str, as_json: bool, callers: bool = False, deps: bool = False
) -> int:
    if callers:
        sites = find_callers(name)
        if as_json:
            print(
                json.dumps(
                    {
                        "schema_version": JSON_SCHEMA_VERSION,
                        "command": "show",
                        "compat": COMPAT_SHOW,
                        "ok": True,
                        "name": name,
                        "count": len(sites),
                        "callers": sites,
                    },
                    indent=2,
                    sort_keys=True,
                )
            )
            return 0
        if not sites:
            print(f"No callers found for {name}")
            return 0
        for site in sites:
            print(f"{site['module']}:{site['line']}  {site['name']}")
        return 0
    matches = find_symbols(name)
    if not matches:
        if as_json:
            print(
                json.dumps(
                    {
                        "schema_version": JSON_SCHEMA_VERSION,
                        "command": "show",
                        "compat": COMPAT_SHOW,
                        "ok": False,
                        "error": {"code": "CTM1001", "message": f"Symbol not found: {name}"},
                    },
                    indent=2,
                    sort_keys=True,
                )
            )
        else:
            print(f"Symbol not found: {name}", file=sys.stderr)
        return 1
    if len(matches) > 1:
        names = ", ".join(
            f"{entry['module']}:{entry['name']}" for entry in matches[:20]
        )
        if as_json:
            print(
                json.dumps(
                    {
                        "schema_version": JSON_SCHEMA_VERSION,
                        "command": "show",
                        "compat": COMPAT_SHOW,
                        "ok": False,
                        "error": {
                            "code": "CTM1002",
                            "message": f"Ambiguous symbol {name}: {names}",
                        },
                    },
                    indent=2,
                    sort_keys=True,
                )
            )
        else:
            print(f"Ambiguous symbol {name}: {names}", file=sys.stderr)
        return 1
    entry = matches[0]
    if deps:
        imports = find_imports(entry)
        if as_json:
            print(
                json.dumps(
                    {
                        "schema_version": JSON_SCHEMA_VERSION,
                        "command": "show",
                        "compat": COMPAT_SHOW,
                        "ok": True,
                        "entry": entry,
                        "count": len(imports),
                        "deps": imports,
                    },
                    indent=2,
                    sort_keys=True,
                )
            )
            return 0
        for item in imports:
            if item["kind"] == "from":
                raw_names = item["names"]
                if isinstance(raw_names, list):
                    names = ", ".join(str(part) for part in raw_names)
                else:
                    names = str(raw_names)
                print(f"{item['line']}  from {item['module']} import {names}")
            else:
                print(f"{item['line']}  import {item['module']}")
        return 0
    source = render_symbol(entry)
    if as_json:
        print(
            json.dumps(
                {
                    "schema_version": JSON_SCHEMA_VERSION,
                    "command": "show",
                    "compat": COMPAT_SHOW,
                    "ok": True,
                    "entry": entry,
                    "source": source,
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0
    print(source)
    return 0


def _map_command(
    *, pattern: str | None, include_docs: bool, as_json: bool, deps: bool = False
) -> int:
    try:
        entries = build_map(pattern, include_docs=include_docs)
    except re.error as error:
        print(f"Invalid map pattern: {error}", file=sys.stderr)
        return 1
    if deps:
        dependency_map: dict[str, list[dict[str, object]]] = {}
        for entry in entries:
            module_name = str(entry["module"])
            if module_name in dependency_map:
                continue
            dependency_map[module_name] = find_imports(entry)
        if as_json:
            print(
                json.dumps(
                    {
                        "schema_version": JSON_SCHEMA_VERSION,
                        "command": "map",
                        "compat": COMPAT_MAP,
                        "ok": True,
                        "count": len(dependency_map),
                        "deps": dependency_map,
                    },
                    indent=2,
                    sort_keys=True,
                )
            )
            return 0
        for module_name in sorted(dependency_map):
            parts: list[str] = []
            for item in dependency_map[module_name]:
                if item["kind"] == "from":
                    raw_names = item["names"]
                    if isinstance(raw_names, list):
                        names = ", ".join(str(part) for part in raw_names)
                    else:
                        names = str(raw_names)
                    parts.append(f"from {item['module']} import {names}")
                else:
                    parts.append(f"import {item['module']}")
            print(f"{module_name}: " + "; ".join(parts))
        return 0
    if as_json:
        print(
            json.dumps(
                {
                    "schema_version": JSON_SCHEMA_VERSION,
                    "command": "map",
                    "compat": COMPAT_MAP,
                    "ok": True,
                    "count": len(entries),
                    "entries": entries,
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0
    if entries:
        print(render_map(entries, include_docs=include_docs))
    return 0


def _toolchain_home() -> Path:
    return Path(os.environ.get("CLEARTEXT_HOME", Path.home() / ".cleartext"))


def _toolchain_bin_dir() -> Path:
    return Path(os.environ.get("CLEARTEXT_BIN_DIR", Path.home() / ".local" / "bin"))


def _installed_toolchains(home: Path) -> list[str]:
    venvs = home / "venvs"
    if not venvs.is_dir():
        return []
    return sorted(
        entry.name
        for entry in venvs.iterdir()
        if entry.is_dir() and (entry / "bin" / "cleartext").is_file()
    )


def _toolchain_command(
    *,
    action: str,
    path: Path | None,
    as_json: bool,
    version: str | None = None,
    repo: str | None = None,
    archive: Path | None = None,
    checksums: Path | None = None,
) -> int:
    if action == "install":
        if not version:
            print("toolchain install requires a VERSION", file=sys.stderr)
            return 1
        try:
            venv_dir = install_toolchain(
                version=version,
                repo=repo,
                archive=archive,
                checksums=checksums,
                root=_toolchain_home(),
                python=None,
            )
        except ToolchainInstallError as error:
            print(f"toolchain install failed: {error}", file=sys.stderr)
            return 1
        if as_json:
            print(
                json.dumps(
                    {
                        "schema_version": JSON_SCHEMA_VERSION,
                        "command": "toolchain",
                        "compat": COMPAT_TOOLCHAIN,
                        "ok": True,
                        "action": "install",
                        "version": version,
                        "venv": str(venv_dir),
                    },
                    indent=2,
                    sort_keys=True,
                )
            )
        else:
            print(f"Installed ClearText {version} at {venv_dir}")
            print(f"Next: cleartext toolchain use {version}")
        return 0
    if action == "list":
        home = _toolchain_home()
        installed = _installed_toolchains(home)
        bin_link = _toolchain_bin_dir() / "cleartext"
        active = str(bin_link.resolve()) if bin_link.exists() else None
        if as_json:
            print(
                json.dumps(
                    {
                        "schema_version": JSON_SCHEMA_VERSION,
                        "command": "toolchain",
                        "compat": COMPAT_TOOLCHAIN,
                        "ok": True,
                        "action": "list",
                        "home": str(home),
                        "installed": installed,
                        "active": active,
                    },
                    indent=2,
                    sort_keys=True,
                )
            )
            return 0
        print(f"Toolchain home: {home}")
        print("Installed: " + (", ".join(installed) if installed else "none"))
        print(f"Active binary: {active if active is not None else 'none'}")
        return 0
    if action == "use":
        if not version:
            print("toolchain use requires a VERSION", file=sys.stderr)
            return 1
        home = _toolchain_home()
        binary = home / "venvs" / version / "bin" / "cleartext"
        if not binary.is_file():
            print(
                f"Toolchain {version} is not installed under {home}/venvs",
                file=sys.stderr,
            )
            return 1
        bin_dir = _toolchain_bin_dir()
        bin_dir.mkdir(parents=True, exist_ok=True)
        link = bin_dir / "cleartext"
        if link.exists() and not link.is_symlink():
            print(f"Refusing to overwrite non-symlink {link}", file=sys.stderr)
            return 1
        link.unlink(missing_ok=True)
        link.symlink_to(binary)
        if as_json:
            print(
                json.dumps(
                    {
                        "schema_version": JSON_SCHEMA_VERSION,
                        "command": "toolchain",
                        "compat": COMPAT_TOOLCHAIN,
                        "ok": True,
                        "action": "use",
                        "version": version,
                        "link": str(link),
                        "target": str(binary),
                    },
                    indent=2,
                    sort_keys=True,
                )
            )
        else:
            print(f"Using ClearText {version} at {link}")
        return 0
    current = _package_version()
    try:
        config = load_packages_config(path=path)
    except (OSError, ValueError) as error:
        if as_json:
            print(
                json.dumps(
                    {
                        "schema_version": JSON_SCHEMA_VERSION,
                        "command": "toolchain",
                        "compat": COMPAT_TOOLCHAIN,
                        "ok": False,
                        "action": action,
                        "current": current,
                        "pinned": None,
                        "error": {
                            "code": "CTP1001",
                            "title": "Invalid packages manifest",
                            "message": str(error),
                        },
                    },
                    indent=2,
                    sort_keys=True,
                )
            )
            return 1
        print(f"Invalid packages manifest: {error}", file=sys.stderr)
        return 1
    pinned = config.toolchain if config is not None else None
    mismatch = action == "check" and pinned is not None and pinned != current
    if as_json:
        print(
            json.dumps(
                {
                    "schema_version": JSON_SCHEMA_VERSION,
                    "command": "toolchain",
                    "compat": COMPAT_TOOLCHAIN,
                    "ok": not mismatch,
                    "action": action,
                    "current": current,
                    "pinned": pinned,
                    "found": config is not None,
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 1 if mismatch else 0
    print(f"Current ClearText: {current}")
    print(f"Pinned toolchain: {pinned if pinned is not None else 'none'}")
    if mismatch:
        print(
            f"Toolchain mismatch: manifest pins {pinned}, running {current}.",
            file=sys.stderr,
        )
        return 1
    return 0


def _packages_command(path: Path | None, as_json: bool) -> int:
    try:
        config = load_packages_config(path=path)
    except (OSError, ValueError) as error:
        resolved_path = str(path.resolve(strict=False)) if path is not None else None
        if as_json:
            payload = {
                "schema_version": JSON_SCHEMA_VERSION,
                "command": "packages",
                "compat": COMPAT_PACKAGES,
                "ok": False,
                "path": resolved_path,
                "warnings": [],
                "error": {
                    "code": "CTP1001",
                    "title": "Invalid packages manifest",
                    "message": str(error),
                },
            }
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 1
        location = resolved_path or "cleartext.packages.toml"
        print(f"Invalid packages manifest at {location}: {error}", file=sys.stderr)
        return 1

    if config is None:
        resolved_path = str(path.resolve(strict=False)) if path is not None else None
        if as_json:
            payload = {
                "schema_version": JSON_SCHEMA_VERSION,
                "command": "packages",
                "compat": COMPAT_PACKAGES,
                "ok": True,
                "found": False,
                "path": resolved_path,
                "warnings": [],
                "summary": {
                    "dictionary_count": 0,
                    "found": False,
                },
            }
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 0
        print("No cleartext.packages.toml found.")
        return 0

    manifest = serialize_packages_config(config)
    if as_json:
        payload = {
            "schema_version": JSON_SCHEMA_VERSION,
            "command": "packages",
            "compat": COMPAT_PACKAGES,
            "ok": True,
            "found": True,
            "path": manifest["source_path"],
            "warnings": [],
            "summary": {
                "dictionary_count": len(manifest["dictionaries"]),
                "found": True,
                "resolver_step_count": len(manifest["resolver"]["precedence"]),
            },
            "manifest": manifest,
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 0

    print(f"Packages manifest: {manifest['source_path']}")
    print(f"- schema version: {manifest['schema_version']}")
    print("- resolver precedence: " + ", ".join(manifest["resolver"]["precedence"]))
    print(f"- ambiguity policy: {manifest['resolver']['ambiguity_policy']}")
    print(f"- undefined policy: {manifest['resolver']['undefined_policy']}")
    if manifest["project_dictionary_path"]:
        print(f"- project dictionary: {manifest['project_dictionary_path']}")
    else:
        print("- project dictionary: none")
    if manifest["dictionaries"]:
        print("- dictionaries:")
        for entry in manifest["dictionaries"]:
            print(
                f"  - {entry['name']} ({entry['namespace']}, {entry['kind']}): {entry['path']}"
            )
    else:
        print("- dictionaries: none")
    return 0


def _resolve_word_command(word: str, path: Path | None, as_json: bool) -> int:
    query = word.strip()
    if not query:
        if as_json:
            payload = {
                "schema_version": JSON_SCHEMA_VERSION,
                "command": "resolve-word",
                "compat": COMPAT_RESOLVE_WORD,
                "ok": False,
                "word": word,
                "warnings": [],
                "error": {
                    "code": "CTP1103",
                    "title": "Undefined word",
                    "message": "Word must be a non-empty string.",
                },
            }
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 1
        print("Word must be a non-empty string.", file=sys.stderr)
        return 1

    config = None
    resolved_manifest_path = str(path.resolve(strict=False)) if path is not None else None
    aliases_by_step: dict[str, tuple[DictionaryAlias, ...]] = {
        "project_dictionary": (),
        "third_party": (),
        "first_party": (),
    }
    precedence = DEFAULT_RESOLVER_PRECEDENCE
    try:
        config = load_packages_config(path=path)
        if config is not None:
            resolved_manifest_path = str(config.source_path)
            precedence = config.resolver.precedence
            aliases_by_step = load_packages_aliases(config)
    except (OSError, ValueError) as error:
        if as_json:
            payload = {
                "schema_version": JSON_SCHEMA_VERSION,
                "command": "resolve-word",
                "compat": COMPAT_RESOLVE_WORD,
                "ok": False,
                "word": query,
                "path": resolved_manifest_path,
                "warnings": [],
                "error": {
                    "code": "CTP1101",
                    "title": "Invalid packages manifest",
                    "message": str(error),
                },
            }
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 1
        location = resolved_manifest_path or "cleartext.packages.toml"
        print(f"Invalid packages manifest at {location}: {error}", file=sys.stderr)
        return 1

    namespace, base_name = _split_namespace_qualified_word(query)
    resolution, error_payload = _resolve_word_from_precedence(
        query=query,
        base_name=base_name,
        namespace=namespace,
        precedence=precedence,
        aliases_by_step=aliases_by_step,
    )
    if error_payload is not None:
        if as_json:
            payload = {
                "schema_version": JSON_SCHEMA_VERSION,
                "command": "resolve-word",
                "compat": COMPAT_RESOLVE_WORD,
                "ok": False,
                "word": query,
                "path": resolved_manifest_path,
                "warnings": [],
                "error": error_payload,
            }
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 1
        print(error_payload["message"], file=sys.stderr)
        suggestions = error_payload.get("suggestions")
        if isinstance(suggestions, list) and suggestions:
            print("Suggestions:", file=sys.stderr)
            for suggestion in suggestions:
                print(f"  - {suggestion}", file=sys.stderr)
        return 1

    assert resolution is not None
    if as_json:
        payload = {
            "schema_version": JSON_SCHEMA_VERSION,
            "command": "resolve-word",
            "compat": COMPAT_RESOLVE_WORD,
            "ok": True,
            "word": query,
            "path": resolved_manifest_path,
            "warnings": [],
            "summary": {
                "resolved": True,
                "step": resolution["step"],
            },
            "resolution": resolution,
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 0

    print(f"Resolved word: {query}")
    print(f"- step: {resolution['step']}")
    print(f"- target: {resolution['target_name']}")
    if resolution["target_namespace"]:
        print(f"- namespace: {resolution['target_namespace']}")
    if resolution["source_kind"] == "dictionary":
        print(f"- source: dictionary `{resolution['dictionary_name']}`")
    else:
        print(f"- source: library `{resolution['library_id']}`")
        print(f"- symbol: {resolution['symbol_name']}")
    return 0


def _resolve_word_from_precedence(
    *,
    query: str,
    base_name: str,
    namespace: str | None,
    precedence: tuple[str, ...],
    aliases_by_step: dict[str, tuple[DictionaryAlias, ...]],
) -> tuple[dict[str, object] | None, dict[str, object] | None]:
    for step in precedence:
        if step == "local":
            continue
        if step == "explicit_namespace":
            continue
        if step in {"project_dictionary", "third_party", "first_party"}:
            dictionary_resolution, dictionary_error = _resolve_word_from_dictionary_step(
                query=query,
                base_name=base_name,
                namespace=namespace,
                step=step,
                aliases=aliases_by_step.get(step, ()),
            )
            if dictionary_error is not None:
                return None, dictionary_error
            if dictionary_resolution is not None:
                return dictionary_resolution, None
            continue
        if step == "core_stdlib":
            library_resolution, library_error = _resolve_word_from_library_step(
                query=query,
                base_name=base_name,
                namespace=namespace,
            )
            if library_error is not None:
                return None, library_error
            if library_resolution is not None:
                return library_resolution, None
            continue

    if namespace is not None:
        suggestions = _collect_namespace_suggestions(
            base_name=base_name,
            aliases_by_step=aliases_by_step,
        )
        return None, {
            "code": "CTP1104",
            "title": "Unknown namespace-qualified word",
            "message": (
                f"Unknown namespace-qualified word `{query}`. "
                "Define it in a dictionary or loaded library."
            ),
            "suggestions": suggestions,
        }
    suggestions = _collect_namespace_suggestions(
        base_name=base_name,
        aliases_by_step=aliases_by_step,
    )
    return None, {
        "code": "CTP1103",
        "title": "Undefined word",
        "message": (
            f"Undefined word `{query}`. "
            "Define it in local scope, libraries, or declared dictionaries."
        ),
        "suggestions": suggestions,
    }


def _resolve_word_from_dictionary_step(
    *,
    query: str,
    base_name: str,
    namespace: str | None,
    step: str,
    aliases: tuple[DictionaryAlias, ...],
) -> tuple[dict[str, object] | None, dict[str, object] | None]:
    matches = [
        entry
        for entry in aliases
        if entry.source_name == base_name and (namespace is None or entry.namespace == namespace)
    ]
    if not matches:
        return None, None

    unique_targets = {(entry.target_name, entry.namespace or "") for entry in matches}
    if len(unique_targets) > 1:
        choices = ", ".join(
            sorted(
                {
                    f"{name} ({target_namespace or 'no-namespace'})"
                    for name, target_namespace in unique_targets
                }
            )
        )
        suggestions = sorted(
            {f"{entry.namespace}::{base_name}" for entry in matches if entry.namespace}
        )
        return None, {
            "code": "CTP1102",
            "title": "Ambiguous word",
            "message": (
                f"Dictionary word `{query}` is ambiguous in precedence step `{step}`: "
                f"{choices}. Qualify the word with namespace."
            ),
            "suggestions": suggestions,
        }

    target_name, target_namespace = next(iter(unique_targets))
    selected = matches[0]
    return {
        "step": step,
        "source_kind": "dictionary",
        "target_name": target_name,
        "target_namespace": target_namespace,
        "dictionary_name": selected.dictionary_name,
        "dictionary_path": str(selected.source_path),
    }, None


def _resolve_word_from_library_step(
    *,
    query: str,
    base_name: str,
    namespace: str | None,
) -> tuple[dict[str, object] | None, dict[str, object] | None]:
    matches: list[dict[str, object]] = []
    for library in list_libraries():
        if namespace is not None and library.namespace != namespace:
            continue
        library_id = f"{library.namespace}@{library.version}"
        for function in library.functions:
            names = (function.source_name, *function.aliases)
            if base_name not in names:
                continue
            matches.append(
                {
                    "step": "core_stdlib",
                    "source_kind": "library",
                    "target_name": function.source_name,
                    "target_namespace": library.namespace,
                    "library_name": library.name,
                    "library_id": library_id,
                    "symbol_name": function.symbol_name,
                }
            )

    unique_matches = {
        (
            match["target_name"],
            match["target_namespace"],
            match["library_id"],
            match["symbol_name"],
        ): match
        for match in matches
    }
    if not unique_matches:
        return None, None
    if len(unique_matches) > 1:
        choices = ", ".join(
            sorted(
                {
                    f"{item['target_name']} ({item['library_id']})"
                    for item in unique_matches.values()
                }
            )
        )
        suggestions = sorted(
            {f"{item['target_namespace']}::{base_name}" for item in unique_matches.values()}
        )
        return None, {
            "code": "CTP1102",
            "title": "Ambiguous word",
            "message": (
                f"Word `{query}` is ambiguous across loaded libraries: "
                f"{choices}. Qualify the word with namespace."
            ),
            "suggestions": suggestions,
        }
    return next(iter(unique_matches.values())), None


def _split_namespace_qualified_word(word: str) -> tuple[str | None, str]:
    if "::" not in word:
        return None, word.strip()
    namespace, base_name = word.split("::", 1)
    return namespace.strip(), base_name.strip()


def _collect_namespace_suggestions(
    *,
    base_name: str,
    aliases_by_step: dict[str, tuple[DictionaryAlias, ...]],
) -> list[str]:
    suggestions: set[str] = set()
    for step in ("project_dictionary", "third_party", "first_party"):
        for entry in aliases_by_step.get(step, ()):
            if entry.source_name != base_name:
                continue
            if entry.namespace:
                suggestions.add(f"{entry.namespace}::{base_name}")
    for library in list_libraries():
        for function in library.functions:
            names = (function.source_name, *function.aliases)
            if base_name in names:
                suggestions.add(f"{library.namespace}::{base_name}")
    return sorted(suggestions)


def _format_command(
    path: Path,
    stdout: bool,
    chain_delimiter: str,
    check_only: bool,
) -> int:
    if stdout and check_only:
        print("`--stdout` cannot be combined with `--check`.", file=sys.stderr)
        return 1
    if path.is_dir():
        if stdout:
            print("`--stdout` supports files only, not directories.", file=sys.stderr)
            return 1
        candidates = sorted(
            (entry for entry in path.rglob("*.ct") if entry.is_file()),
            key=lambda item: str(item).lower(),
        )
        changed_paths: list[Path] = []
        for candidate in candidates:
            try:
                source = candidate.read_text(encoding="utf-8")
            except OSError as error:
                print(str(error), file=sys.stderr)
                return 1
            formatted = format_source(source, chain_delimiter=chain_delimiter)
            if formatted == source:
                continue
            changed_paths.append(candidate)
            if not check_only:
                candidate.write_text(formatted, encoding="utf-8")

        if check_only:
            if not changed_paths:
                print(f"Formatting is clean for {path} (0 files need changes)")
                return 0
            print(
                f"Formatting changes required for {path} "
                f"({len(changed_paths)} files need changes)"
            )
            for changed in changed_paths:
                print(f"  - {changed}")
            return 2

        if not changed_paths:
            print(f"No formatting changes for {path} (0 files changed)")
            return 0
        print(f"Formatted {len(changed_paths)} files under {path}")
        for changed in changed_paths:
            print(f"  - {changed}")
        return 0

    try:
        source = path.read_text(encoding="utf-8")
    except OSError as error:
        print(str(error), file=sys.stderr)
        return 1

    formatted = format_source(source, chain_delimiter=chain_delimiter)
    if stdout:
        print(formatted, end="")
        return 0

    if check_only:
        if formatted == source:
            print(f"Formatting is clean for {path}")
            return 0
        print(f"Formatting changes required for {path}")
        return 2

    if formatted == source:
        print(f"No formatting changes for {path}")
        return 0

    path.write_text(formatted, encoding="utf-8")
    print(f"Formatted {path}")
    return 0


def _transpile_python_command(
    *,
    path: Path,
    target: str,
    stdout: bool,
    allow_partial: bool,
    verify: bool = False,
    as_json: bool,
) -> int:
    if target != "cleartext":
        if as_json:
            payload = {
                "schema_version": JSON_SCHEMA_VERSION,
                "command": "transpile-python",
                "compat": COMPAT_TRANSPILE_PYTHON,
                "ok": False,
                "path": str(path),
                "warnings": [],
                "error": {
                    "code": "CTP2001",
                    "title": "Unsupported transpile target",
                    "message": f"Unsupported target `{target}`.",
                },
            }
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 1
        print(f"Unsupported target: {target}", file=sys.stderr)
        return 1

    try:
        source = path.read_text(encoding="utf-8")
    except OSError as error:
        if as_json:
            payload = {
                "schema_version": JSON_SCHEMA_VERSION,
                "command": "transpile-python",
                "compat": COMPAT_TRANSPILE_PYTHON,
                "ok": False,
                "path": str(path),
                "warnings": [],
                "error": {
                    "code": "CTP2002",
                    "title": "Python source read failure",
                    "message": str(error),
                },
            }
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 1
        print(str(error), file=sys.stderr)
        return 1

    result = transpile_python_source(source, verify=verify)
    unsupported_payload = [
        {"line": item.line, "message": item.message} for item in result.unsupported
    ]
    has_unsupported = bool(result.unsupported)
    if has_unsupported and not allow_partial:
        if as_json:
            payload = {
                "schema_version": JSON_SCHEMA_VERSION,
                "command": "transpile-python",
                "compat": COMPAT_TRANSPILE_PYTHON,
                "ok": False,
                "path": str(path),
                "warnings": [],
                "unsupported": unsupported_payload,
                "error": {
                    "code": "CTP2003",
                    "title": "Unsupported Python patterns",
                    "message": (
                        "Transpilation encountered unsupported Python patterns. "
                        "Use --allow-partial to emit partial ClearText output."
                    ),
                },
            }
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 1
        print(
            "Transpilation encountered unsupported Python patterns. "
            "Use --allow-partial to emit output.",
            file=sys.stderr,
        )
        for item in unsupported_payload:
            print(f"  line {item['line']}: {item['message']}", file=sys.stderr)
        return 1

    output_text = result.cleartext
    output_path = path.with_suffix(".ct")
    if stdout:
        if as_json:
            payload = {
                "schema_version": JSON_SCHEMA_VERSION,
                "command": "transpile-python",
                "compat": COMPAT_TRANSPILE_PYTHON,
                "ok": True,
                "path": str(path),
                "warnings": [],
                "unsupported": unsupported_payload,
                "stdout": True,
                "output": output_text,
            }
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 0
        print(output_text, end="")
        return 0

    output_path.write_text(output_text, encoding="utf-8")
    if as_json:
        payload = {
            "schema_version": JSON_SCHEMA_VERSION,
            "command": "transpile-python",
            "compat": COMPAT_TRANSPILE_PYTHON,
            "ok": True,
            "path": str(path),
            "warnings": [],
            "unsupported": unsupported_payload,
            "stdout": False,
            "output_path": str(output_path),
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 0
    print(f"Wrote {output_path}")
    if unsupported_payload:
        print("Unsupported patterns were skipped:")
        for item in unsupported_payload:
            print(f"- line {item['line']}: {item['message']}")
    return 0


def _check_command(
    *, path: Path, use_cache: bool, as_json: bool, strict_needs: bool = False
) -> int:
    root = path
    if not root.exists() or not root.is_dir():
        print(f"Path is not a directory: {root}", file=sys.stderr)
        return 1
    files = sorted(root.rglob("*.ct"))
    manifest_path = Path.cwd() / "cleartext.packages.toml"
    manifest_hash = ""
    if manifest_path.is_file():
        manifest_hash = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    compiler_hash = cache.compiler_fingerprint() if use_cache else ""
    results: list[dict[str, object]] = []
    passed = 0
    failed = 0
    cached_count = 0
    for source_path in files:
        relative = source_path.relative_to(root).as_posix()
        cache_key = ""
        if use_cache:
            cache_key = cache.validation_key(
                source_path,
                compiler=compiler_hash,
                manifest_hash=manifest_hash,
                relative=relative,
                strict_needs=strict_needs,
            )
            cached = cache.load_validation_outcome(cache_key)
            if cached is not None:
                hit = dict(cached)
                hit["cached"] = True
                cached_count += 1
                if hit.get("ok"):
                    passed += 1
                else:
                    failed += 1
                results.append(hit)
                continue
        try:
            summary = validate_file_with_summary(source_path, strict_needs=strict_needs)
            outcome: dict[str, object] = {
                "path": relative,
                "ok": True,
                "warnings": _warnings_payload(summary),
            }
            passed += 1
        except ClearTextError as error:
            source_text = source_path.read_text(encoding="utf-8", errors="replace")
            outcome = {
                "path": relative,
                "ok": False,
                "error": _error_payload(error, source_text),
            }
            failed += 1
        if use_cache and cache_key:
            cache.store_validation_outcome(cache_key, outcome)
        results.append(outcome)
    payload = {
        "schema_version": JSON_SCHEMA_VERSION,
        "command": "check",
        "compat": COMPAT_CHECK,
        "ok": failed == 0,
        "path": str(root),
        "warnings": [],
        "summary": {
            "checked": len(files),
            "passed": passed,
            "failed": failed,
            "cached": cached_count,
        },
        "results": results,
    }
    if as_json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(
            f"Checked {len(files)} files: {passed} passed, {failed} failed"
            + (f", {cached_count} cached" if cached_count else "")
        )
        for item in results:
            if not item.get("ok"):
                error = item.get("error")
                message = error.get("message") if isinstance(error, dict) else "failed"
                print(f"{item.get('path')}: {message}", file=sys.stderr)
    return 0 if failed == 0 else 1


def _validate_command(
    path: Path,
    as_json: bool,
    json_errors: bool,
    strict_warnings: bool,
    check_deps: bool = False,
    strict_needs: bool = False,
) -> int:
    try:
        source = path.read_text(encoding="utf-8")
        if as_json or strict_warnings or check_deps or strict_needs:
            summary = validate_file_with_summary(path, strict_needs=strict_needs)
        else:
            validate_file(path, strict_needs=strict_needs)
            summary = None
        dependency_issues = _collect_dependency_issues(summary) if check_deps else []
        has_warnings = summary is not None and bool(summary.warnings)
        has_dependency_issues = bool(dependency_issues)
        if strict_warnings and (has_warnings or has_dependency_issues):
            if as_json:
                payload = _strict_warning_failure_payload(
                    command="validate",
                    compat=COMPAT_VALIDATE,
                    path=path,
                    summary=summary,
                    dependency_issues=dependency_issues,
                )
                print(json.dumps(payload, indent=2, sort_keys=True))
                return 2
            if json_errors:
                payload = _strict_warning_failure_payload(
                    command="validate",
                    compat=COMPAT_VALIDATE,
                    path=path,
                    summary=summary,
                    dependency_issues=dependency_issues,
                )
                print(json.dumps(payload, indent=2, sort_keys=True), file=sys.stderr)
                return 2
            warning_count = _print_warnings(summary)
            warning_count += _print_dependency_issues(dependency_issues)
            print(f"Total warnings: {warning_count}", file=sys.stderr)
            print("Warnings treated as errors (--strict-warnings).", file=sys.stderr)
            return 2
    except ClearTextError as error:
        if as_json:
            payload = _json_failure_payload(
                command="validate",
                compat=COMPAT_VALIDATE,
                path=path,
                error_payload=_error_payload(error, source),
            )
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 1
        if json_errors:
            payload = _json_failure_payload(
                command="validate",
                compat=COMPAT_VALIDATE,
                path=path,
                error_payload=_error_payload(error, source),
            )
            print(json.dumps(payload, indent=2, sort_keys=True), file=sys.stderr)
            return 1
        print(error.render(source) if "source" in locals() else str(error), file=sys.stderr)
        return 1
    if as_json:
        payload = {
            "schema_version": JSON_SCHEMA_VERSION,
            "command": "validate",
            "compat": COMPAT_VALIDATE,
            "ok": True,
            "path": str(path),
            "warnings": _warnings_payload(summary),
            "dependency_issues": dependency_issues,
            "summary": _validation_summary_payload(summary),
        }
        payload["summary"]["dependency_issue_count"] = len(dependency_issues)
        print(json.dumps(payload, indent=2, sort_keys=True))
    elif not json_errors:
        print(f"Validated {path}")
        if dependency_issues:
            _print_dependency_issues(dependency_issues)
    return 0


def _print_warnings(summary) -> int:
    warnings = _warnings_payload(summary)
    for warning in warnings:
        span = warning["span"]
        print(
            f"{warning['code']} at line {span['line']}, column {span['column']}: "
            f"{warning['message']}",
            file=sys.stderr,
        )
    return len(warnings)


def _strict_warning_failure_payload(
    command: str,
    compat: str,
    path: Path,
    summary,
    dependency_issues: list[dict] | None = None,
) -> dict:
    issues = list(dependency_issues or [])
    summary_payload = _validation_summary_payload(summary)
    summary_payload["dependency_issue_count"] = len(issues)
    return {
        "schema_version": JSON_SCHEMA_VERSION,
        "command": command,
        "compat": compat,
        "ok": False,
        "path": str(path),
        "warnings": _warnings_payload(summary),
        "dependency_issues": issues,
        "summary": summary_payload,
        "error": _strict_warning_error_payload(command),
    }


def _strict_warning_error_payload(command: str) -> dict:
    return {
        "code": "CTW0001",
        "title": "Warnings treated as errors",
        "message": (
            f"{command.capitalize()} produced warnings while --strict-warnings was enabled."
        ),
    }


def _json_failure_payload(
    command: str,
    compat: str,
    path: Path,
    error_payload: dict,
) -> dict:
    return {
        "schema_version": JSON_SCHEMA_VERSION,
        "command": command,
        "compat": compat,
        "ok": False,
        "path": str(path),
        "warnings": [],
        "error": error_payload,
    }


def _libraries_command(verbose: bool, as_json: bool, check_deps: bool = False) -> int:
    libraries = list_libraries()
    load_errors = list_library_load_errors()
    dependency_status = inspect_library_dependencies() if check_deps else []
    if as_json:
        library_entries = [
            {
                "name": library.name,
                "description": library.description,
                "namespace": library.namespace,
                "version": library.version,
                "reading_level": library.reading_level,
                "assumed_knowledge": list(library.assumed_knowledge),
                "domain_knowledge": list(library.domain_knowledge),
                "interop_module": library.interop_module,
                "requires": list(library.requires),
                "python_imports": list(library.python_imports),
                "functions": [
                    {
                        "source_name": function.source_name,
                        "aliases": list(function.aliases),
                        "category": function.category,
                        "capabilities": list(function.capabilities),
                        "concepts": list(function.concepts),
                        "keywords": list(function.keywords),
                        "examples": list(function.examples),
                        "symbol_name": function.symbol_name,
                        "parameter_names": list(function.parameter_names),
                        "parameter_types": list(function.parameter_types),
                        "required_parameter_count": function.required_parameter_count,
                        "default_arguments": list(function.default_arguments),
                        "return_type": function.return_type,
                        "python_expression": function.python_expression,
                    }
                    for function in library.functions
                ],
                "required_options": [
                    {
                        "name": option.name,
                        "expected_values": list(option.expected_values),
                    }
                    for option in library.required_options
                ],
            }
            for library in libraries
        ]
        schema_error_entries = [
            {
                "library_name": error.library_name,
                "schema_path": str(error.schema_path),
                "message": error.message,
            }
            for error in load_errors
        ]
        payload_root = {
            "dependency_checks": [
                {
                    "library_name": status.library_name,
                    "library_id": status.library_id,
                    "requires": list(status.requires),
                    "missing": list(status.missing),
                }
                for status in dependency_status
            ],
            "libraries": library_entries,
            "schema_load_errors": schema_error_entries,
        }
        function_count = sum(len(entry["functions"]) for entry in library_entries)
        required_option_count = sum(len(entry["required_options"]) for entry in library_entries)
        missing_dependency_count = sum(len(status.missing) for status in dependency_status)
        libraries_with_missing_dependencies = sum(
            1 for status in dependency_status if status.missing
        )
        payload = {
            "schema_version": JSON_SCHEMA_VERSION,
            "command": "libraries",
            "compat": COMPAT_LIBRARIES,
            "warnings": [],
            "summary": {
                "library_count": len(library_entries),
                "function_count": function_count,
                "required_option_count": required_option_count,
                "schema_error_count": len(schema_error_entries),
                "missing_dependency_count": missing_dependency_count,
                "libraries_with_missing_dependencies": libraries_with_missing_dependencies,
                "registry_fingerprint": _fingerprint_jsonable(payload_root),
            },
            **payload_root,
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 1 if load_errors else 0

    if libraries:
        print("Loaded libraries:")
        for library in libraries:
            print(
                f"- {library.name} ({library.namespace}@{library.version}): "
                f"{library.description}"
            )
            if verbose:
                if library.reading_level:
                    print(f"  reading level: {library.reading_level}")
                if library.assumed_knowledge:
                    print(f"  assumed knowledge: {', '.join(library.assumed_knowledge)}")
                if library.domain_knowledge:
                    print(f"  domain knowledge: {', '.join(library.domain_knowledge)}")
                if library.interop_module:
                    print(f"  interop module: {library.interop_module}")
                if library.requires:
                    print(f"  requires: {', '.join(library.requires)}")
                if library.functions:
                    print("  functions:")
                    for function in library.functions:
                        params = ", ".join(function.parameter_types)
                        print(
                            f"    - {function.source_name} -> {function.symbol_name} "
                            f"({params}) -> {function.return_type}"
                        )
                        if function.required_parameter_count < len(function.parameter_types):
                            optional_count = (
                                len(function.parameter_types) - function.required_parameter_count
                            )
                            print(
                                f"      optional trailing args: {optional_count}"
                            )
                        if function.default_arguments:
                            print(
                                f"      default arguments: {', '.join(function.default_arguments)}"
                            )
                        if function.aliases:
                            print(f"      aliases: {', '.join(function.aliases)}")
                        if function.category:
                            print(f"      category: {function.category}")
                        if function.capabilities:
                            print(f"      capabilities: {', '.join(function.capabilities)}")
                        if function.concepts:
                            print(f"      concepts: {', '.join(function.concepts)}")
                        if function.keywords:
                            print(f"      keywords: {', '.join(function.keywords)}")
                        if function.examples:
                            print("      examples:")
                            for example in function.examples:
                                print(f"        - {example}")
                        if function.python_expression:
                            print(f"      python expression: {function.python_expression}")
                if library.required_options:
                    print("  required options:")
                    for option in library.required_options:
                        values = ", ".join(option.expected_values)
                        print(f"    - {option.name}: {values}")
    else:
        print("Loaded libraries: none")

    if dependency_status:
        print("\nDependency checks:")
        missing_any = False
        for status in dependency_status:
            if status.missing:
                missing_any = True
                print(
                    f"- {status.library_name} ({status.library_id}): "
                    f"missing {', '.join(status.missing)}"
                )
            else:
                print(f"- {status.library_name} ({status.library_id}): ok")
        if not missing_any:
            print("All declared dependencies are available.")

    if load_errors:
        print("\nSchema load errors:")
        for error in load_errors:
            print(f"- {error.library_name} ({error.schema_path.name}): {error.message}")
        return 1

    print("\nSchema load errors: none")
    return 0


def _search_functions_command(
    query: str,
    as_json: bool,
    limit: int,
    library_filters: list[str] | None = None,
    search_fields: list[str] | None = None,
    strict: bool = False,
) -> int:
    normalized_query = query.strip().lower()
    libraries = list_libraries()
    load_errors = list_library_load_errors()
    filters = [item.strip().lower() for item in (library_filters or []) if item.strip()]
    field_filters = [item.strip().lower() for item in (search_fields or []) if item.strip()]
    ranked_results: list[dict] = []

    for library in libraries:
        library_id = f"{library.namespace}@{library.version}"
        if filters and not _library_matches_filters(library, library_id, filters):
            continue
        for function in library.functions:
            score, matched_fields = _function_match_score(
                function,
                normalized_query,
                set(field_filters) if field_filters else None,
            )
            if score <= 0:
                continue
            ranked_results.append(
                {
                    "score": score,
                    "matched_fields": matched_fields,
                    "library_name": library.name,
                    "namespace": library.namespace,
                    "version": library.version,
                    "library_id": library_id,
                    "source_name": function.source_name,
                    "aliases": list(function.aliases),
                    "category": function.category,
                    "concepts": list(function.concepts),
                    "keywords": list(function.keywords),
                    "examples": list(function.examples),
                    "symbol_name": function.symbol_name,
                    "parameter_names": list(function.parameter_names),
                    "parameter_types": list(function.parameter_types),
                    "required_parameter_count": function.required_parameter_count,
                    "default_arguments": list(function.default_arguments),
                    "return_type": function.return_type,
                    "python_expression": function.python_expression,
                }
            )

    ranked_results.sort(
        key=lambda item: (
            -item["score"],
            item["source_name"],
            item["symbol_name"],
            item["library_id"],
        )
    )
    limited = ranked_results[: max(limit, 0)]

    if as_json:
        strict_error = None
        ok = True
        exit_code = 1 if load_errors else 0
        if strict and not limited:
            ok = False
            exit_code = 2
            strict_error = {
                "code": "CTS0001",
                "title": "No search results",
                "message": "No functions matched the query while --strict was enabled.",
            }
        payload_root = {
            "query": query,
            "library_filters": list(library_filters or []),
            "search_fields": list(search_fields or []),
            "strict": strict,
            "results": limited,
            "schema_load_errors": [
                {
                    "library_name": error.library_name,
                    "schema_path": str(error.schema_path),
                    "message": error.message,
                }
                for error in load_errors
            ],
        }
        payload = {
            "schema_version": JSON_SCHEMA_VERSION,
            "command": "search-functions",
            "compat": COMPAT_SEARCH_FUNCTIONS,
            "ok": ok,
            "warnings": [],
            "summary": {
                "result_count": len(limited),
                "schema_error_count": len(load_errors),
                "registry_fingerprint": _fingerprint_jsonable(payload_root),
            },
            **payload_root,
        }
        if strict_error is not None:
            payload["error"] = strict_error
        print(json.dumps(payload, indent=2, sort_keys=True))
        return exit_code

    line = f'Search results for "{query}"'
    if filters:
        line += f' in libraries: {", ".join(library_filters or [])}'
    if field_filters:
        line += f' using fields: {", ".join(search_fields or [])}'
    print(line + ":")
    if limited:
        for item in limited:
            print(
                f"- {item['source_name']} ({item['library_id']}) -> {item['symbol_name']}"
            )
            if item["aliases"]:
                print(f"  aliases: {', '.join(item['aliases'])}")
            print(f"  match: {', '.join(item['matched_fields'])}")
    else:
        print("- none")

    if load_errors:
        print("\nSchema load errors:")
        for error in load_errors:
            print(f"- {error.library_name} ({error.schema_path.name}): {error.message}")
        return 1

    if strict and not limited:
        print("No search results (strict mode).", file=sys.stderr)
        return 2

    return 0


def _function_match_score(
    function,
    query: str,
    fields: set[str] | None = None,
) -> tuple[int, list[str]]:
    if not query:
        return 0, []
    score = 0
    matched_fields: list[str] = []
    source = function.source_name.lower()
    symbol = function.symbol_name.lower()
    aliases = [alias.lower() for alias in function.aliases]
    keywords = [keyword.lower() for keyword in function.keywords]
    concepts = [concept.lower() for concept in function.concepts]
    category = function.category.lower()
    examples = [example.lower() for example in function.examples]

    def enabled(name: str) -> bool:
        return fields is None or name in fields

    if enabled("source") and source == query:
        score += 100
        matched_fields.append("source_name_exact")
    elif enabled("source") and query in source:
        score += 60
        matched_fields.append("source_name")

    if enabled("symbol") and symbol == query:
        score += 90
        matched_fields.append("symbol_exact")
    elif enabled("symbol") and query in symbol:
        score += 35
        matched_fields.append("symbol_name")

    alias_exact = enabled("alias") and any(alias == query for alias in aliases)
    alias_contains = enabled("alias") and any(query in alias for alias in aliases)
    if alias_exact:
        score += 95
        matched_fields.append("alias_exact")
    elif alias_contains:
        score += 70
        matched_fields.append("alias")

    query_tokens = [token for token in query.split() if token]
    if query_tokens:
        haystacks: list[str] = []
        if enabled("source"):
            haystacks.append(source)
        if enabled("symbol"):
            haystacks.append(symbol)
        if enabled("category"):
            haystacks.append(category)
        if enabled("alias"):
            haystacks.extend(aliases)
        if enabled("concept"):
            haystacks.extend(concepts)
        if enabled("keyword"):
            haystacks.extend(keywords)
        if enabled("example"):
            haystacks.extend(examples)
        if all(any(token in haystack for haystack in haystacks) for token in query_tokens):
            score += 10
            matched_fields.append("token_coverage")

    if enabled("category") and category:
        if category == query:
            score += 40
            matched_fields.append("category_exact")
        elif query in category:
            score += 20
            matched_fields.append("category")

    concept_exact = enabled("concept") and any(concept == query for concept in concepts)
    concept_contains = enabled("concept") and any(query in concept for concept in concepts)
    if concept_exact:
        score += 50
        matched_fields.append("concept_exact")
    elif concept_contains:
        score += 26
        matched_fields.append("concept")

    keyword_exact = enabled("keyword") and any(keyword == query for keyword in keywords)
    keyword_contains = enabled("keyword") and any(query in keyword for keyword in keywords)
    if keyword_exact:
        score += 55
        matched_fields.append("keyword_exact")
    elif keyword_contains:
        score += 28
        matched_fields.append("keyword")

    example_contains = enabled("example") and any(query in example for example in examples)
    if example_contains:
        score += 18
        matched_fields.append("example")

    return score, matched_fields


def _library_matches_filters(library, library_id: str, filters: list[str]) -> bool:
    candidates = {
        library.name.lower(),
        library.namespace.lower(),
        library_id.lower(),
    }
    return any(filter_value in candidates for filter_value in filters)


def _vocabulary_command(
    *,
    group_by: str,
    library_filters: list[str] | None = None,
    as_json: bool = False,
    as_markdown: bool = False,
    output: Path | None = None,
) -> int:
    if as_json and as_markdown:
        print("`vocabulary` cannot use --json and --markdown together.", file=sys.stderr)
        return 1
    if output is not None and not as_markdown:
        print("`vocabulary --output` requires --markdown.", file=sys.stderr)
        return 1

    libraries = list_libraries()
    load_errors = list_library_load_errors()
    filters = [item.strip().lower() for item in (library_filters or []) if item.strip()]
    grouped: dict[str, list[dict]] = {}

    for library in libraries:
        library_id = f"{library.namespace}@{library.version}"
        if filters and not _library_matches_filters(library, library_id, filters):
            continue
        for function in library.functions:
            entry = {
                "library_name": library.name,
                "namespace": library.namespace,
                "version": library.version,
                "library_id": library_id,
                "source_name": function.source_name,
                "aliases": list(function.aliases),
                "category": function.category,
                "concepts": list(function.concepts),
                "keywords": list(function.keywords),
                "examples": list(function.examples),
                "symbol_name": function.symbol_name,
                "parameter_names": list(function.parameter_names),
                "parameter_types": list(function.parameter_types),
                "required_parameter_count": function.required_parameter_count,
                "default_arguments": list(function.default_arguments),
                "return_type": function.return_type,
                "python_expression": function.python_expression,
            }
            if group_by == "concept":
                keys = tuple(function.concepts) if function.concepts else ("uncategorized",)
            else:
                category = function.category.strip()
                keys = (category,) if category else ("uncategorized",)
            for key in keys:
                grouped.setdefault(key, []).append(entry)

    group_names = sorted(grouped.keys(), key=lambda name: (name == "uncategorized", name))
    groups = [
        {
            "group": name,
            "functions": sorted(
                grouped[name],
                key=lambda item: (
                    item["source_name"],
                    item["symbol_name"],
                    item["library_id"],
                ),
            ),
        }
        for name in group_names
    ]

    if as_json:
        payload_root = {
            "group_by": group_by,
            "library_filters": list(library_filters or []),
            "groups": groups,
            "schema_load_errors": [
                {
                    "library_name": error.library_name,
                    "schema_path": str(error.schema_path),
                    "message": error.message,
                }
                for error in load_errors
            ],
        }
        payload = {
            "schema_version": JSON_SCHEMA_VERSION,
            "command": "vocabulary",
            "compat": COMPAT_VOCABULARY,
            "ok": not load_errors,
            "warnings": [],
            "summary": {
                "group_count": len(groups),
                "function_count": sum(len(group["functions"]) for group in groups),
                "schema_error_count": len(load_errors),
                "registry_fingerprint": _fingerprint_jsonable(payload_root),
            },
            **payload_root,
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 1 if load_errors else 0

    if as_markdown:
        markdown = _render_vocabulary_markdown(
            group_by=group_by,
            groups=groups,
            library_filters=list(library_filters or []),
        )
        if output is not None:
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(markdown, encoding="utf-8")
            print(f"Wrote {output}")
        else:
            print(markdown, end="")
        if load_errors:
            print("\nSchema load errors:")
            for error in load_errors:
                print(f"- {error.library_name} ({error.schema_path.name}): {error.message}")
            return 1
        return 0

    label = f"Vocabulary grouped by {group_by}"
    if filters:
        label += f" in libraries: {', '.join(library_filters or [])}"
    print(label + ":")
    if groups:
        for group in groups:
            print(f"- {group['group']}:")
            for item in group["functions"]:
                print(
                    f"  - {item['source_name']} ({item['library_id']}) -> {item['symbol_name']}"
                )
                if item["aliases"]:
                    print(f"    aliases: {', '.join(item['aliases'])}")
    else:
        print("- none")

    if load_errors:
        print("\nSchema load errors:")
        for error in load_errors:
            print(f"- {error.library_name} ({error.schema_path.name}): {error.message}")
        return 1

    return 0


def _render_vocabulary_markdown(
    *,
    group_by: str,
    groups: list[dict],
    library_filters: list[str],
) -> str:
    lines = ["# ClearText Vocabulary", ""]
    subtitle = f"Grouped by {group_by}"
    if library_filters:
        subtitle += f" | libraries: {', '.join(library_filters)}"
    lines.extend([subtitle, ""])
    if not groups:
        lines.append("_No vocabulary entries found._")
        lines.append("")
        return "\n".join(lines)
    for group in groups:
        lines.append(f"## {group['group']}")
        lines.append("")
        for item in group["functions"]:
            lines.append(f"- `{item['source_name']}` -> `{item['symbol_name']}`")
            lines.append(f"  - Library: `{item['library_id']}`")
            lines.append(
                "  - Parameters: "
                f"`{', '.join(item['parameter_types']) if item['parameter_types'] else '(none)'}`"
            )
            lines.append(f"  - Return: `{item['return_type']}`")
            if item["aliases"]:
                lines.append(f"  - Aliases: `{', '.join(item['aliases'])}`")
            if item["examples"]:
                lines.append("  - Examples:")
                for example in item["examples"]:
                    lines.append(f"    - `{example}`")
        lines.append("")
    return "\n".join(lines)


def _run_examples_command(
    path: Path,
    as_json: bool,
    strict_skips: bool,
    use_cache: bool = False,
    strict_needs: bool = False,
) -> int:
    root = path
    if not root.exists() or not root.is_dir():
        if as_json:
            payload = {
                "schema_version": JSON_SCHEMA_VERSION,
                "command": "run-examples",
                "compat": COMPAT_RUN_EXAMPLES,
                "ok": False,
                "path": str(root),
                "warnings": [],
                "error": {
                    "code": "CTX0001",
                    "title": "Example directory not found",
                    "message": f"Example directory does not exist: {root}",
                },
            }
            print(json.dumps(payload, indent=2, sort_keys=True))
        else:
            print(f"Example directory does not exist: {root}", file=sys.stderr)
        return 1

    files = sorted(root.rglob("*.ct"))
    dependency_status = inspect_library_dependencies()
    compiler_hash = cache.compiler_fingerprint() if use_cache else ""
    dependency_hash = (
        hashlib.sha256(repr(dependency_status).encode("utf-8")).hexdigest()
        if use_cache
        else ""
    )
    outcomes: list[dict] = []
    passed = 0
    skipped = 0
    failed = 0
    for source_path in files:
        relative = source_path.relative_to(root).as_posix()
        cache_key = ""
        if use_cache:
            cache_key = cache.example_key(
                source_path,
                compiler=compiler_hash,
                dependency_status=dependency_hash,
                relative=relative,
                strict_needs=strict_needs,
            )
            cached = cache.load_example_outcome(cache_key)
            if cached is not None:
                status = cached.get("status")
                if status == "passed":
                    passed += 1
                elif status == "skipped":
                    skipped += 1
                else:
                    failed += 1
                hit = dict(cached)
                hit["cached"] = True
                outcomes.append(hit)
                continue
        outcome: dict[str, object]
        try:
            summary = validate_file_with_summary(source_path, strict_needs=strict_needs)
            dependency_issues = _collect_dependency_issues(summary, dependency_status)
            if dependency_issues:
                outcome = {
                    "path": relative,
                    "status": "skipped",
                    "reason": "missing dependencies",
                    "dependency_issues": dependency_issues,
                }
                skipped += 1
            else:
                compile_file(source_path, strict_needs=strict_needs)
                outcome = {"path": relative, "status": "passed"}
                passed += 1
        except ClearTextError as error:
            outcome = {
                "path": relative,
                "status": "failed",
                "error": _error_payload(error, source_path.read_text(encoding="utf-8")),
            }
            failed += 1
        if use_cache and cache_key:
            cache.store_example_outcome(cache_key, outcome)
        outcomes.append(outcome)

    exit_code = 1 if failed > 0 else 0
    if strict_skips and skipped > 0 and exit_code == 0:
        exit_code = 2

    if as_json:
        payload_root = {
            "path": str(root),
            "strict_skips": strict_skips,
            "results": outcomes,
            "schema_load_errors": [
                {
                    "library_name": error.library_name,
                    "schema_path": str(error.schema_path),
                    "message": error.message,
                }
                for error in list_library_load_errors()
            ],
        }
        payload = {
            "schema_version": JSON_SCHEMA_VERSION,
            "command": "run-examples",
            "compat": COMPAT_RUN_EXAMPLES,
            "ok": failed == 0 and not (strict_skips and skipped > 0),
            "warnings": [],
            "summary": {
                "example_count": len(files),
                "passed_count": passed,
                "skipped_count": skipped,
                "failed_count": failed,
                "schema_error_count": len(payload_root["schema_load_errors"]),
                "registry_fingerprint": _fingerprint_jsonable(payload_root),
            },
            **payload_root,
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
        if payload_root["schema_load_errors"]:
            return 1
        return exit_code

    print(f"Example run ({root}):")
    if not outcomes:
        print("- none")
    for item in outcomes:
        if item["status"] == "passed":
            print(f"- PASS {item['path']}")
            continue
        if item["status"] == "skipped":
            missing_bits: list[str] = []
            for issue in item["dependency_issues"]:
                missing_bits.append(
                    f"{issue['selector']}: {', '.join(issue['missing'])}"
                )
            print(f"- SKIP {item['path']} (missing deps: {'; '.join(missing_bits)})")
            continue
        print(f"- FAIL {item['path']}")
        error = item["error"]
        print(f"  {error['code']}: {error['message']}")

    print(f"Summary: {passed} passed, {skipped} skipped, {failed} failed")

    load_errors = list_library_load_errors()
    if load_errors:
        print("\nSchema load errors:")
        for error in load_errors:
            print(f"- {error.library_name} ({error.schema_path.name}): {error.message}")
        return 1
    return exit_code


def _readability_command(path: Path, as_json: bool) -> int:
    try:
        source = path.read_text(encoding="utf-8")
        summary = validate_file_with_summary(path)
    except ClearTextError as error:
        if as_json:
            payload = _json_failure_payload(
                command="readability",
                compat=COMPAT_READABILITY,
                path=path,
                error_payload=_error_payload(error, source if "source" in locals() else None),
            )
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 1
        print(error.render(source) if "source" in locals() else str(error), file=sys.stderr)
        return 1

    by_id = {
        f"{library.namespace}@{library.version}": library
        for library in list_libraries()
    }
    library_profiles: list[dict] = []
    assumed_knowledge: set[str] = set()
    domain_knowledge: set[str] = set()
    reading_level_hints: list[str] = []
    for resolved in summary.resolved_libraries:
        library_id = f"{resolved.namespace}@{resolved.version}"
        contract = by_id.get(library_id)
        if contract is None:
            continue
        if contract.reading_level:
            reading_level_hints.append(contract.reading_level)
        assumed_knowledge.update(contract.assumed_knowledge)
        domain_knowledge.update(contract.domain_knowledge)
        library_profiles.append(
            {
                "library_name": contract.name,
                "library_id": library_id,
                "reading_level": contract.reading_level,
                "assumed_knowledge": list(contract.assumed_knowledge),
                "domain_knowledge": list(contract.domain_knowledge),
            }
        )

    score = _readability_score(summary, reading_level_hints)
    level, grade_band = _readability_level(score)
    payload = {
        "schema_version": JSON_SCHEMA_VERSION,
        "command": "readability",
        "compat": COMPAT_READABILITY,
        "ok": True,
        "path": str(path),
        "warnings": _warnings_payload(summary),
        "summary": _validation_summary_payload(summary),
        "readability": {
            "score": score,
            "level": level,
            "grade_band": grade_band,
            "library_profiles": sorted(library_profiles, key=lambda item: item["library_id"]),
            "assumed_knowledge": sorted(assumed_knowledge),
            "domain_knowledge": sorted(domain_knowledge),
        },
    }
    if as_json:
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 0

    print(f"Readability profile for {path}:")
    print(f"- level: {level} ({grade_band})")
    print(f"- score: {score} (1=light, 8=dense)")
    if library_profiles:
        print("- library reading hints:")
        for item in sorted(library_profiles, key=lambda row: row["library_id"]):
            if item["reading_level"]:
                print(f"  - {item['library_id']}: {item['reading_level']}")
            else:
                print(f"  - {item['library_id']}: (no reading level declared)")
    if assumed_knowledge:
        print(f"- assumed knowledge: {', '.join(sorted(assumed_knowledge))}")
    if domain_knowledge:
        print(f"- domain knowledge: {', '.join(sorted(domain_knowledge))}")
    return 0


def _readability_score(summary, reading_level_hints: list[str]) -> int:
    score = 1
    if summary.statement_count > 10:
        score += 1
    if summary.statement_count > 25:
        score += 1
    if summary.function_count > 0:
        score += 1
    if summary.function_count > 3:
        score += 1
    if summary.expression_count > 25:
        score += 1
    if summary.expression_count > 60:
        score += 1
    hint_text = " ".join(reading_level_hints).lower()
    if "technical" in hint_text or "statistics" in hint_text:
        score += 1
    if "advanced" in hint_text:
        score += 1
    return min(score, 8)


def _readability_level(score: int) -> tuple[str, str]:
    if score <= 2:
        return "introductory", "Grade 6-8"
    if score <= 4:
        return "intermediate", "Grade 9-10"
    if score <= 6:
        return "advanced", "Grade 11-12"
    return "specialized", "Post-secondary"


def _generate_stub_command(
    *,
    module: str,
    name: str,
    namespace: str | None,
    version: str,
    description: str | None,
    max_functions: int | None,
    include_private: bool,
    unknown_params_as: str,
    stdout: bool,
    output: Path | None,
) -> int:
    try:
        result = generate_module_stub(
            module_name=module,
            include_private=include_private,
            max_functions=max_functions,
            unknown_parameter_fallback=unknown_params_as,
        )
    except Exception as error:
        print(f"Failed to inspect module `{module}`: {error}", file=sys.stderr)
        return 1

    resolved_namespace = namespace or f"cleartext.{name}"
    resolved_description = description or f"Python interop bindings for module `{module}`."
    stub_text = render_stub_toml(
        library_name=name,
        namespace=resolved_namespace,
        version=version,
        description=resolved_description,
        interop_module=module,
        functions=result.functions,
    )
    if stdout:
        print(stub_text, end="")
        _print_stubgen_skips(result)
        return 0

    output_path = output or Path("src/cleartext/libraries/schemas") / f"{name}.toml"
    write_stub_toml(output_path, stub_text)
    print(
        f"Wrote {output_path} ({len(result.functions)} function(s), {result.skipped} skipped)."
    )
    _print_stubgen_skips(result)
    return 0


def _print_stubgen_skips(result) -> None:
    if not getattr(result, "skipped_details", None):
        return
    print("Skipped callables:", file=sys.stderr)
    for detail in result.skipped_details:
        print(f"- {detail}", file=sys.stderr)


def _error_payload(error: ClearTextError, source: str | None = None) -> dict:
    payload = {
        "code": error.code,
        "title": error.title,
        "message": error.message,
        "span": {
            "line": error.span.line,
            "column": error.span.column,
            "length": error.span.length,
        },
        "possible_fixes": error.possible_fixes,
    }
    if source is not None:
        payload["source_excerpt"] = _source_excerpt(
            source,
            error.span.line,
            error.span.column,
            error.span.length,
        )
    return payload


def _source_excerpt(source: str, line: int, column: int, length: int) -> dict:
    lines = source.splitlines()
    line_text = lines[line - 1] if 1 <= line <= len(lines) else ""
    caret_start = max(column, 1)
    caret_len = max(length, 1)
    return {
        "line": line,
        "line_text": line_text,
        "caret": (" " * (caret_start - 1)) + ("^" * caret_len),
    }


def _output_metadata(output: str) -> dict:
    encoded = output.encode("utf-8")
    line_count = 0 if not output else output.count("\n") + (0 if output.endswith("\n") else 1)
    return {
        "sha256": hashlib.sha256(encoded).hexdigest(),
        "byte_count": len(encoded),
        "line_count": line_count,
    }


def _fingerprint_jsonable(payload: object) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _validation_summary_payload(summary) -> dict:
    if summary is None:
        return {}
    return {
        "libraries": summary.libraries,
        "resolved_libraries": [
            {
                "selector": item.selector,
                "resolved_name": item.resolved_name,
                "namespace": item.namespace,
                "version": item.version,
            }
            for item in summary.resolved_libraries
        ],
        "source_sha256": summary.source_sha256,
        "source_byte_count": summary.source_byte_count,
        "source_line_count": summary.source_line_count,
        "statement_count": summary.statement_count,
        "function_count": summary.function_count,
        "expression_count": summary.expression_count,
        "ast_fingerprint": summary.ast_fingerprint,
        "ir_fingerprint": summary.ir_fingerprint,
        "warning_count": len(summary.warnings),
    }


def _warnings_payload(summary) -> list[dict]:
    if summary is None:
        return []
    return [
        {
            "code": warning.code,
            "title": warning.title,
            "message": warning.message,
            "selector": warning.selector,
            "span": {
                "line": warning.span.line,
                "column": warning.span.column,
                "length": warning.span.length,
            },
        }
        for warning in summary.warnings
    ]


def _collect_dependency_issues(summary, dependency_status: list | None = None) -> list[dict]:
    if summary is None:
        return []
    dependency_by_library_id = {
        status.library_id: status
        for status in (dependency_status or inspect_library_dependencies())
        if status.missing
    }
    issues: list[dict] = []
    for resolved in summary.resolved_libraries:
        library_id = f"{resolved.namespace}@{resolved.version}"
        status = dependency_by_library_id.get(library_id)
        if status is None:
            continue
        issues.append(
            {
                "selector": resolved.selector,
                "library_name": resolved.resolved_name,
                "library_id": library_id,
                "missing": list(status.missing),
            }
        )
    issues.sort(key=lambda item: (item["selector"], item["library_id"]))
    return issues


def _print_dependency_issues(issues: list[dict]) -> int:
    for issue in issues:
        missing = ", ".join(issue["missing"])
        print(
            f"CTW2001 [{issue['selector']}] Missing declared dependency modules: {missing}",
            file=sys.stderr,
        )
    return len(issues)


if __name__ == "__main__":
    raise SystemExit(main())
