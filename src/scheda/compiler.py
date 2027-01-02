from __future__ import annotations

import dataclasses
import hashlib
import json
import re
from dataclasses import asdict, dataclass, replace
from dataclasses import field as dataclass_field
from dataclasses import fields as dataclass_fields
from pathlib import Path

from scheda import ast_nodes as nodes
from scheda import ir
from scheda.errors import SourceSpan, type_error
from scheda.ir import IRExpression, IRProgram, IRStatement
from scheda.libraries import get_library, list_libraries, resolve_library
from scheda.packages import (
    DictionaryAlias,
    load_packages_aliases,
    load_packages_config,
)
from scheda.parser import parse_source
from scheda.typesys import TypeCheckResult, check_program

_DEFAULT_RESOLVER_PRECEDENCE = (
    "local",
    "explicit_namespace",
    "project_dictionary",
    "third_party",
    "first_party",
    "core_stdlib",
)


@dataclass(frozen=True)
class ResolvedLibrarySummary:
    selector: str
    resolved_name: str
    namespace: str
    version: str


@dataclass(frozen=True)
class ValidationWarning:
    code: str
    title: str
    message: str
    span: SourceSpan
    selector: str


@dataclass(frozen=True)
class ValidationSummary:
    libraries: list[str]
    resolved_libraries: list[ResolvedLibrarySummary]
    source_sha256: str
    source_byte_count: int
    source_line_count: int
    statement_count: int
    function_count: int
    expression_count: int
    ast_fingerprint: str
    ir_fingerprint: str
    warnings: list[ValidationWarning]


def _strict_needs_from_config(source_path: Path) -> bool:
    for directory in (source_path.parent, *source_path.parent.parents):
        candidate = directory / "scheda.packages.toml"
        if candidate.is_file():
            config = load_packages_config(path=candidate)
            return bool(config.strict_needs) if config is not None else False
    config = load_packages_config(cwd=source_path.parent)
    return bool(config.strict_needs) if config is not None else False


def compile_source(source: str, *, strict_needs: bool = False) -> str:
    program = parse_source(source)
    program = _resolve_program_modules(program, None, None)
    type_info = check_program(program, strict_needs=strict_needs)
    return compile_program_to_python(program, type_info)


def compile_file(
    path: str | Path,
    *,
    entrypoint: str | None = None,
    entrypoint_from_export: bool = False,
    module_root: str | Path | None = None,
    strict_needs: bool = False,
) -> str:
    source_path = Path(path)
    source = source_path.read_text(encoding="utf-8")
    program = parse_source(source)
    program = _resolve_program_modules(program, source_path, module_root)
    program = _resolve_program_dictionary_aliases(program, source_path)
    type_info = check_program(
        program,
        strict_needs=strict_needs or _strict_needs_from_config(source_path),
    )
    entrypoint_symbol = _resolve_entrypoint_symbol(
        program,
        entrypoint=entrypoint,
        entrypoint_from_export=entrypoint_from_export,
    )
    return compile_program_to_python(program, type_info, entrypoint_symbol=entrypoint_symbol)


def validate_source(
    source: str, *, strict_needs: bool = False
) -> TypeCheckResult:
    program = parse_source(source)
    program = _resolve_program_modules(program, None, None)
    return check_program(program, strict_needs=strict_needs)


def validate_file(
    path: str | Path,
    *,
    module_root: str | Path | None = None,
    strict_needs: bool = False,
) -> TypeCheckResult:
    source_path = Path(path)
    source = source_path.read_text(encoding="utf-8")
    program = parse_source(source)
    program = _resolve_program_modules(program, source_path, module_root)
    program = _resolve_program_dictionary_aliases(program, source_path)
    return check_program(
        program,
        strict_needs=strict_needs or _strict_needs_from_config(source_path),
    )


def validate_source_with_summary(
    source: str, *, strict_needs: bool = False
) -> ValidationSummary:
    program = parse_source(source)
    program = _resolve_program_modules(program, None, None)
    type_info = check_program(program, strict_needs=strict_needs)
    ir_program = ir.lower_program(program, type_info.expression_types)
    resolved_libraries: list[ResolvedLibrarySummary] = []
    for using in program.usings:
        selector = using.name if using.version is None else f"{using.name}@{using.version}"
        resolved = resolve_library(using.name, using.version)
        if resolved is None:
            continue
        resolved_libraries.append(
            ResolvedLibrarySummary(
                selector=selector,
                resolved_name=resolved.name,
                namespace=resolved.namespace,
                version=resolved.version,
            )
        )
    statement_count, function_count, expression_count = _count_ir_nodes(ir_program)
    ast_fingerprint = _fingerprint_jsonable(asdict(program))
    ir_fingerprint = _fingerprint_jsonable(ir.serialize_program(ir_program))
    warnings = _collect_warnings(program, ir_program)
    source_sha256 = hashlib.sha256(source.encode("utf-8")).hexdigest()
    source_byte_count = len(source.encode("utf-8"))
    source_line_count = (
        0 if not source else source.count("\n") + (0 if source.endswith("\n") else 1)
    )
    return ValidationSummary(
        libraries=list(ir_program.libraries),
        resolved_libraries=resolved_libraries,
        source_sha256=source_sha256,
        source_byte_count=source_byte_count,
        source_line_count=source_line_count,
        statement_count=statement_count,
        function_count=function_count,
        expression_count=expression_count,
        ast_fingerprint=ast_fingerprint,
        ir_fingerprint=ir_fingerprint,
        warnings=warnings,
    )


def validate_file_with_summary(
    path: str | Path,
    *,
    module_root: str | Path | None = None,
    strict_needs: bool = False,
) -> ValidationSummary:
    source_path = Path(path)
    source = source_path.read_text(encoding="utf-8")
    program = parse_source(source)
    program = _resolve_program_modules(program, source_path, module_root)
    program = _resolve_program_dictionary_aliases(program, source_path)
    type_info = check_program(
        program,
        strict_needs=strict_needs or _strict_needs_from_config(source_path),
    )
    ir_program = ir.lower_program(program, type_info.expression_types)
    resolved_libraries: list[ResolvedLibrarySummary] = []
    for using in program.usings:
        selector = using.name if using.version is None else f"{using.name}@{using.version}"
        resolved = resolve_library(using.name, using.version)
        if resolved is None:
            continue
        resolved_libraries.append(
            ResolvedLibrarySummary(
                selector=selector,
                resolved_name=resolved.name,
                namespace=resolved.namespace,
                version=resolved.version,
            )
        )
    statement_count, function_count, expression_count = _count_ir_nodes(ir_program)
    ast_fingerprint = _fingerprint_jsonable(asdict(program))
    ir_fingerprint = _fingerprint_jsonable(ir.serialize_program(ir_program))
    warnings = _collect_warnings(program, ir_program)
    source_sha256 = hashlib.sha256(source.encode("utf-8")).hexdigest()
    source_byte_count = len(source.encode("utf-8"))
    source_line_count = (
        0 if not source else source.count("\n") + (0 if source.endswith("\n") else 1)
    )
    return ValidationSummary(
        libraries=list(ir_program.libraries),
        resolved_libraries=resolved_libraries,
        source_sha256=source_sha256,
        source_byte_count=source_byte_count,
        source_line_count=source_line_count,
        statement_count=statement_count,
        function_count=function_count,
        expression_count=expression_count,
        ast_fingerprint=ast_fingerprint,
        ir_fingerprint=ir_fingerprint,
        warnings=warnings,
    )


def lower_file_to_ir(
    path: str | Path,
    *,
    module_root: str | Path | None = None,
) -> IRProgram:
    source_path = Path(path)
    source = source_path.read_text(encoding="utf-8")
    program = parse_source(source)
    program = _resolve_program_modules(program, source_path, module_root)
    program = _resolve_program_dictionary_aliases(program, source_path)
    type_info = check_program(program)
    return ir.lower_program(program, type_info.expression_types)


def lower_source_to_ir(source: str) -> IRProgram:
    program = parse_source(source)
    program = _resolve_program_modules(program, None, None)
    type_info = check_program(program)
    return ir.lower_program(program, type_info.expression_types)


def compile_program_to_python(
    program,
    type_info: TypeCheckResult | None = None,
    *,
    entrypoint_symbol: str | None = None,
) -> str:
    if type_info is None:
        type_info = check_program(program)
    ir_program = ir.lower_program(program, type_info.expression_types)
    return PythonBackend().compile(ir_program, entrypoint_symbol=entrypoint_symbol)


def _resolve_entrypoint_symbol(
    program: nodes.Program,
    *,
    entrypoint: str | None,
    entrypoint_from_export: bool,
) -> str | None:
    if not entrypoint and not entrypoint_from_export:
        return None
    functions = [
        statement for statement in program.statements if isinstance(statement, nodes.FunctionDef)
    ]
    by_source_name = {function.name: function for function in functions}
    by_symbol_name = {function.python_name: function for function in functions}

    if entrypoint_from_export:
        if not program.exports:
            raise type_error(
                "Entrypoint from export requested, but no `Export ...` function is declared.",
                program.span,
            )
        export_name = program.exports[0].function_name
        exported_function = by_source_name.get(export_name)
        if exported_function is None:
            raise type_error(
                f"Exported entrypoint `{export_name}` is not defined in the program.",
                program.span,
            )
        return exported_function.python_name

    assert entrypoint is not None
    function = by_source_name.get(entrypoint)
    if function is not None:
        return function.python_name
    function = by_symbol_name.get(entrypoint)
    if function is not None:
        return function.python_name
    available = ", ".join(sorted(by_source_name.keys()))
    if not available:
        available = "(none)"
    raise type_error(
        f"Unknown entrypoint `{entrypoint}`. Available functions: {available}.",
        program.span,
    )


@dataclass(frozen=True)
class _ResolvedModule:
    module_name: str
    path: Path
    usings: list[nodes.Using]
    exported_function_names: list[str]
    functions: list[nodes.FunctionDef]
    classes: list[nodes.ClassDef] = dataclass_field(default_factory=list)
    values: list[nodes.SetStatement] = dataclass_field(default_factory=list)
    ordered: list[nodes.Statement] = dataclass_field(default_factory=list)
    extra_statements: list[nodes.Statement] = dataclass_field(default_factory=list)


def _collect_module_set_statements(
    statements: list[nodes.Statement],
) -> list[nodes.SetStatement]:
    collected: list[nodes.SetStatement] = []
    for statement in statements:
        if isinstance(statement, nodes.SetStatement):
            collected.append(statement)
        elif isinstance(statement, nodes.IfStatement):
            collected.extend(_collect_module_set_statements(statement.then_body))
            collected.extend(_collect_module_set_statements(statement.otherwise_body))
        elif isinstance(statement, nodes.RepeatStatement):
            collected.extend(_collect_module_set_statements(statement.body))
        elif isinstance(statement, nodes.WhileStatement):
            collected.extend(_collect_module_set_statements(statement.body))
        elif isinstance(statement, nodes.TryStatement):
            collected.extend(_collect_module_set_statements(statement.try_body))
            collected.extend(_collect_module_set_statements(statement.otherwise_body))
            for handler in statement.handlers:
                collected.extend(_collect_module_set_statements(handler.body))
        elif isinstance(statement, nodes.WithStatement):
            collected.extend(_collect_module_set_statements(statement.body))
    return collected


def _module_node_equivalent(left: object, right: object) -> bool:
    def strip(value: object) -> object:
        if dataclasses.is_dataclass(value) and not isinstance(value, type):
            return tuple(
                (field.name, strip(getattr(value, field.name)))
                for field in dataclass_fields(value)
                if field.name != "span"
            )
        if isinstance(value, list):
            return tuple(strip(item) for item in value)
        if isinstance(value, tuple):
            return tuple(strip(item) for item in value)
        return value

    return strip(left) == strip(right)


def _module_node_same_origin(left: object, right: object) -> bool:
    if type(left) is not type(right):
        return False
    if getattr(left, "name", None) != getattr(right, "name", None):
        return False
    left_span = getattr(left, "span", None)
    right_span = getattr(right, "span", None)
    if left_span is None or right_span is None:
        return False
    return (
        getattr(left_span, "line", None) == getattr(right_span, "line", None)
        and getattr(left_span, "column", None) == getattr(right_span, "column", None)
    )


def _extra_statement_key(statement: nodes.Statement) -> str:
    def render(value: object) -> str:
        if value is None or isinstance(value, (str, int, float, bool)):
            return repr(value)
        if isinstance(value, (list, tuple)):
            return "[" + ",".join(render(item) for item in value) + "]"
        if hasattr(value, "__dict__"):
            items = [
                f"{key}={render(val)}"
                for key, val in sorted(vars(value).items())
                if key != "ct_dataclass_marker"
            ]
            return type(value).__name__ + "(" + ",".join(items) + ")"
        return repr(value)

    return re.sub(r"__ct_dup_[A-Za-z0-9_]+?___ct_", "__ct_", render(statement))


def _collect_module_class_defs(statements: list[nodes.Statement]) -> list[nodes.ClassDef]:
    collected: list[nodes.ClassDef] = []
    for statement in statements:
        if isinstance(statement, nodes.ClassDef):
            collected.append(statement)
        elif isinstance(statement, nodes.IfStatement):
            collected.extend(_collect_module_class_defs(statement.then_body))
            collected.extend(_collect_module_class_defs(statement.otherwise_body))
        elif isinstance(statement, nodes.TryStatement):
            collected.extend(_collect_module_class_defs(statement.try_body))
            collected.extend(_collect_module_class_defs(statement.otherwise_body))
            for handler in statement.handlers:
                collected.extend(_collect_module_class_defs(handler.body))
        elif isinstance(statement, nodes.WithStatement):
            collected.extend(_collect_module_class_defs(statement.body))
    return collected


def _collect_module_defined_names(statements: list[nodes.Statement]) -> set[str]:
    names: set[str] = set()
    for statement in statements:
        if isinstance(statement, (nodes.FunctionDef, nodes.ClassDef, nodes.SetStatement)):
            names.add(statement.name)
        elif isinstance(statement, nodes.IfStatement):
            names |= _collect_module_defined_names(statement.then_body)
            names |= _collect_module_defined_names(statement.otherwise_body)
        elif isinstance(statement, nodes.RepeatStatement):
            names |= _collect_module_defined_names(statement.body)
        elif isinstance(statement, nodes.WhileStatement):
            names |= _collect_module_defined_names(statement.body)
        elif isinstance(statement, nodes.TryStatement):
            names |= _collect_module_defined_names(statement.try_body)
            names |= _collect_module_defined_names(statement.otherwise_body)
            for handler in statement.handlers:
                names |= _collect_module_defined_names(handler.body)
        elif isinstance(statement, nodes.WithStatement):
            names |= _collect_module_defined_names(statement.body)
    return names


def _resolve_program_modules(
    program: nodes.Program,
    source_path: Path | None,
    module_root_override: str | Path | None = None,
) -> nodes.Program:
    if not program.module_uses:
        return program
    if source_path is None:
        raise type_error(
            "Module imports require compiling from a file path.",
            program.module_uses[0].span,
        )

    module_cache: dict[Path, _ResolvedModule] = {}
    module_root = (
        Path(module_root_override).resolve()
        if module_root_override is not None
        else source_path.parent
    )
    imported_usings: list[nodes.Using] = []
    imported_statements: list[nodes.Statement] = []
    extra_imported_statements: list[nodes.Statement] = []
    extra_imported_representations: set[str] = set()
    known_functions: dict[str, nodes.FunctionDef] = {
        statement.name: statement
        for statement in program.statements
        if isinstance(statement, nodes.FunctionDef)
    }
    known_classes: dict[str, nodes.ClassDef] = {
        statement.name: statement
        for statement in program.statements
        if isinstance(statement, nodes.ClassDef)
    }
    known_values: dict[str, nodes.SetStatement] = {
        statement.name: statement
        for statement in program.statements
        if isinstance(statement, nodes.SetStatement)
    }
    resolved_entries: list[tuple[nodes.ModuleUse, _ResolvedModule]] = []
    for module_use in program.module_uses:
        resolved_entries.append(
            (
                module_use,
                _resolve_single_module(
                    module_use=module_use,
                    module_root=module_root,
                    module_cache=module_cache,
                    stack=[],
                ),
            )
        )
    program_names = {
        statement.name
        for statement in program.statements
        if isinstance(statement, (nodes.FunctionDef, nodes.ClassDef, nodes.SetStatement))
    }
    module_node_maps: list[dict[str, list[object]]] = []
    for _, resolved_module in resolved_entries:
        node_map: dict[str, list[object]] = {}
        for node in [*resolved_module.functions, *resolved_module.classes, *resolved_module.values]:
            node_map.setdefault(node.name, []).append(node)
        module_node_maps.append(node_map)

    def has_conflicting_foreign(name: str, node: object, entry_index: int) -> bool:
        if name in program_names and not any(
            _module_node_equivalent(node, statement)
            for statement in program.statements
            if getattr(statement, "name", None) == name
        ):
            return True
        for other_index, other_map in enumerate(module_node_maps):
            if other_index == entry_index:
                continue
            for other_node in other_map.get(name, []):
                if not _module_node_equivalent(node, other_node):
                    return True
        return False
    for entry_index, (module_use, resolved_module) in enumerate(resolved_entries):
        imported_usings.extend(resolved_module.usings)
        resolved_extra_statements = list(resolved_module.extra_statements)
        resolved_functions = list(resolved_module.functions)
        resolved_classes = list(resolved_module.classes)
        resolved_values = list(resolved_module.values)
        exported_names = set(resolved_module.exported_function_names)
        duplicate_names = {
            function.name
            for function in resolved_functions
            if function.name not in exported_names
            and not function.name.startswith("__ct")
            and has_conflicting_foreign(function.name, function, entry_index)
        }
        duplicate_value_names = {
            value.name
            for value in resolved_values
            if value.name not in exported_names
            and (
                has_conflicting_foreign(value.name, value, entry_index)
                or (
                    value.name.startswith("__ct")
                    and any(
                        value.name in other_map
                        for other_index, other_map in enumerate(module_node_maps)
                        if other_index != entry_index
                    )
                )
            )
        }
        if duplicate_names or duplicate_value_names:
            module_slug = resolved_module.module_name.replace(".", "_")
            duplicate_renames = {
                name: f"__ct_dup_{module_slug}_{entry_index}_{name}"
                for name in (duplicate_names | duplicate_value_names)
            }
            resolved_functions = [
                replace(
                    function,
                    name=duplicate_renames[function.name],
                    python_name=duplicate_renames[function.name].replace(" ", "_"),
                )
                if function.name in duplicate_renames
                else function
                for function in resolved_functions
            ]
            resolved_functions = [
                _rewrite_statement_call_names(function, duplicate_renames, set())
                for function in resolved_functions
            ]
            resolved_classes = [
                _rewrite_statement_call_names(class_def, duplicate_renames, set())
                for class_def in resolved_classes
            ]
            resolved_values = [
                _rewrite_statement_call_names(value, duplicate_renames, set())
                for value in resolved_values
            ]
            resolved_extra_statements = [
                _rewrite_statement_call_names(statement, duplicate_renames, set())
                for statement in resolved_extra_statements
            ]
        for extra_statement in resolved_extra_statements:
            extra_key = _extra_statement_key(extra_statement)
            if extra_key not in extra_imported_representations:
                extra_imported_representations.add(extra_key)
                extra_imported_statements.append(extra_statement)
        for function in resolved_functions:
            existing = known_functions.get(function.name)
            if existing is not None:
                if (existing == function
                        or _module_node_equivalent(existing, function)
                        or _module_node_same_origin(existing, function)
                        or function.name.startswith("__ct")):
                    continue
                raise type_error(
                    (
                        f"Function `{function.name}` imported from `{resolved_module.module_name}` "
                        "conflicts with an existing function."
                    ),
                    module_use.span,
                )
            known_functions[function.name] = function
            imported_statements.append(function)
        for class_def in resolved_classes:
            existing_class = known_classes.get(class_def.name)
            if existing_class is not None:
                if (existing_class == class_def
                        or _module_node_equivalent(existing_class, class_def)
                        or _module_node_same_origin(existing_class, class_def)):
                    continue
                raise type_error(
                    (
                        f"Class `{class_def.name}` imported from `{resolved_module.module_name}` "
                        "conflicts with an existing class."
                    ),
                    module_use.span,
                )
            known_classes[class_def.name] = class_def
            imported_statements.append(class_def)
        module_value_names_seen: set[str] = set()
        for value in resolved_values:
            if value.name in module_value_names_seen:
                known_values[value.name] = value
                imported_statements.append(value)
                continue
            module_value_names_seen.add(value.name)
            existing_value = known_values.get(value.name)
            if existing_value is not None:
                if (existing_value == value
                        or _module_node_equivalent(existing_value, value)
                        or _module_node_same_origin(existing_value, value)):
                    continue
                raise type_error(
                    (
                        f"Value `{value.name}` imported from `{resolved_module.module_name}` "
                        "conflicts with an existing value."
                    ),
                    module_use.span,
                )
            known_values[value.name] = value
            imported_statements.append(value)

    ordered_imports = _order_module_statements(
        [*extra_imported_statements, *imported_statements],
        program.module_uses[0].span,
    )
    return nodes.Program(
        span=program.span,
        usings=_merge_usings(program.usings, imported_usings),
        module_uses=[],
        exports=program.exports,
        statements=[*ordered_imports, *program.statements],
    )


def _resolve_single_module(
    *,
    module_use: nodes.ModuleUse,
    module_root: Path,
    module_cache: dict[Path, _ResolvedModule],
    stack: list[Path],
) -> _ResolvedModule:
    module_path = _module_path_from_use(module_use.name, module_root)
    return _resolve_module_path(
        module_name=module_use.name,
        module_path=module_path,
        module_use_span=module_use.span,
        module_root=module_root,
        module_cache=module_cache,
        stack=stack,
    )


def _resolve_module_path(
    *,
    module_name: str,
    module_path: Path,
    module_use_span: SourceSpan,
    module_root: Path,
    module_cache: dict[Path, _ResolvedModule],
    stack: list[Path],
) -> _ResolvedModule:
    normalized_path = module_path.resolve(strict=False)
    if normalized_path in module_cache:
        return module_cache[normalized_path]

    if normalized_path in stack:
        cycle = " -> ".join(path.stem for path in [*stack, normalized_path])
        raise type_error(
            f"Cyclic module import detected: {cycle}",
            module_use_span,
        )

    if not normalized_path.exists():
        raise type_error(
            f"Module `{module_name}` not found at `{normalized_path}`.",
            module_use_span,
        )

    module_source = normalized_path.read_text(encoding="utf-8")
    module_program = parse_source(module_source)
    next_stack = [*stack, normalized_path]
    imported_usings: list[nodes.Using] = []
    imported_statements: list[nodes.Statement] = []
    extra_imported_representations: set[str] = set()
    known_functions: dict[str, nodes.FunctionDef] = {
        statement.name: statement
        for statement in module_program.statements
        if isinstance(statement, nodes.FunctionDef)
    }
    known_classes: dict[str, nodes.ClassDef] = {
        statement.name: statement
        for statement in module_program.statements
        if isinstance(statement, nodes.ClassDef)
    }
    known_values: dict[str, nodes.SetStatement] = {
        statement.name: statement
        for statement in module_program.statements
        if isinstance(statement, nodes.SetStatement)
    }
    nested_entries: list[tuple[nodes.ModuleUse, _ResolvedModule]] = []
    for nested_use in module_program.module_uses:
        nested_path = _module_path_from_use(nested_use.name, module_root)
        nested_entries.append(
            (
                nested_use,
                _resolve_module_path(
                    module_name=nested_use.name,
                    module_path=nested_path,
                    module_use_span=nested_use.span,
                    module_root=module_root,
                    module_cache=module_cache,
                    stack=next_stack,
                ),
            )
        )
    own_names = {
        statement.name
        for statement in module_program.statements
        if isinstance(statement, (nodes.FunctionDef, nodes.ClassDef, nodes.SetStatement))
    }
    nested_node_maps: list[dict[str, list[object]]] = []
    for _, nested_module in nested_entries:
        node_map: dict[str, list[object]] = {}
        for node in [*nested_module.functions, *nested_module.classes, *nested_module.values]:
            node_map.setdefault(node.name, []).append(node)
        nested_node_maps.append(node_map)

    def has_conflicting_nested_foreign(
        name: str, node: object, nested_index: int
    ) -> bool:
        if name in own_names and not any(
            _module_node_equivalent(node, statement)
            for statement in module_program.statements
            if getattr(statement, "name", None) == name
        ):
            return True
        for other_index, other_map in enumerate(nested_node_maps):
            if other_index == nested_index:
                continue
            for other_node in other_map.get(name, []):
                if not _module_node_equivalent(node, other_node):
                    return True
        return False
    for nested_index, (nested_use, nested_module) in enumerate(nested_entries):
        imported_usings.extend(nested_module.usings)
        nested_extra_statements = list(nested_module.extra_statements)
        nested_functions = list(nested_module.functions)
        nested_classes = list(nested_module.classes)
        nested_values = list(nested_module.values)
        exported_names = set(nested_module.exported_function_names)
        nested_duplicate_functions = {
            function.name
            for function in nested_functions
            if function.name not in exported_names
            and not function.name.startswith("__ct")
            and has_conflicting_nested_foreign(
                function.name, function, nested_index
            )
        }
        nested_duplicate_values = {
            value.name
            for value in nested_values
            if value.name not in exported_names
            and has_conflicting_nested_foreign(value.name, value, nested_index)
        }
        if nested_duplicate_functions or nested_duplicate_values:
            nested_slug = nested_module.module_name.replace(".", "_")
            parent_slug = module_name.replace(".", "_")
            nested_renames = {
                name: f"__ct_dup_{parent_slug}_{nested_slug}_{nested_index}_{name}"
                for name in (nested_duplicate_functions | nested_duplicate_values)
            }
            nested_functions = [
                replace(
                    function,
                    name=nested_renames[function.name],
                    python_name=nested_renames[function.name].replace(" ", "_"),
                )
                if function.name in nested_renames
                else function
                for function in nested_functions
            ]
            nested_functions = [
                _rewrite_statement_call_names(function, nested_renames, set())
                for function in nested_functions
            ]
            nested_classes = [
                _rewrite_statement_call_names(class_def, nested_renames, set())
                for class_def in nested_classes
            ]
            nested_values = [
                _rewrite_statement_call_names(value, nested_renames, set())
                for value in nested_values
            ]
            nested_extra_statements = [
                _rewrite_statement_call_names(statement, nested_renames, set())
                for statement in nested_extra_statements
            ]
        for extra_statement in nested_extra_statements:
            extra_key = _extra_statement_key(extra_statement)
            if extra_key not in extra_imported_representations:
                extra_imported_representations.add(extra_key)
                imported_statements.append(extra_statement)
        for function in nested_functions:
            existing = known_functions.get(function.name)
            if existing is not None:
                if (existing == function
                        or _module_node_equivalent(existing, function)
                        or _module_node_same_origin(existing, function)
                        or function.name.startswith("__ct")):
                    continue
                raise type_error(
                    (
                        f"Function `{function.name}` imported from `{nested_module.module_name}` "
                        f"conflicts inside module `{module_name}`."
                    ),
                    nested_use.span,
                )
            known_functions[function.name] = function
            imported_statements.append(function)
        for class_def in nested_classes:
            existing_class = known_classes.get(class_def.name)
            if existing_class is not None:
                if (existing_class == class_def
                        or _module_node_equivalent(existing_class, class_def)
                        or _module_node_same_origin(existing_class, class_def)):
                    continue
                raise type_error(
                    (
                        f"Class `{class_def.name}` imported from `{nested_module.module_name}` "
                        f"conflicts inside module `{module_name}`."
                    ),
                    nested_use.span,
                )
            known_classes[class_def.name] = class_def
            imported_statements.append(class_def)
        nested_value_names_seen: set[str] = set()
        for value in nested_values:
            if value.name in nested_value_names_seen:
                known_values[value.name] = value
                imported_statements.append(value)
                continue
            nested_value_names_seen.add(value.name)
            existing_value = known_values.get(value.name)
            if existing_value is not None:
                if (existing_value == value
                        or _module_node_equivalent(existing_value, value)
                        or _module_node_same_origin(existing_value, value)):
                    continue
                raise type_error(
                    (
                        f"Value `{value.name}` imported from `{nested_module.module_name}` "
                        f"conflicts inside module `{module_name}`."
                    ),
                    nested_use.span,
                )
            known_values[value.name] = value
            imported_statements.append(value)

    merged_module = nodes.Program(
        span=module_program.span,
        usings=_merge_usings(module_program.usings, imported_usings),
        module_uses=[],
        exports=module_program.exports,
        statements=[*imported_statements, *module_program.statements],
    )
    local_functions = {
        statement.name: statement
        for statement in merged_module.statements
        if isinstance(statement, nodes.FunctionDef)
    }
    local_classes = {
        statement.name: statement
        for statement in _collect_module_class_defs(merged_module.statements)
    }
    local_values = {
        statement.name: statement
        for statement in merged_module.statements
        if isinstance(statement, nodes.SetStatement)
    }
    if not merged_module.exports:
        raise type_error(
            f"Module `{module_name}` must declare at least one `Export ...` function.",
            module_use_span,
        )
    all_exports: set[str] = set()
    for candidate in merged_module.statements:
        if (isinstance(candidate, nodes.SetStatement)
                and candidate.name.endswith("__all__")
                and isinstance(candidate.expression, nodes.ListLiteral)):
            for item in candidate.expression.items:
                if isinstance(item, nodes.StringLiteral):
                    all_exports.add(item.value)
    synthetic_export_values: list[nodes.SetStatement] = []
    exported_names: list[str] = []
    seen_exports: set[str] = set()
    for export in merged_module.exports:
        if export.function_name in seen_exports:
            raise type_error(f"Duplicate export `{export.function_name}`.", export.span)
        seen_exports.add(export.function_name)
        export_kind = getattr(export, "kind", "function")
        if export_kind == "class":
            if export.function_name not in local_classes:
                raise type_error(
                    f"Module `{module_name}` exports unknown class `{export.function_name}`.",
                    export.span,
                )
            exported_names.append(export.function_name)
            continue
        if export_kind == "value":
            if export.function_name not in local_values:
                if export.function_name not in all_exports:
                    raise type_error(
                        f"Module `{module_name}` exports unknown value `{export.function_name}`.",
                        export.span,
                    )
                synthetic_value = nodes.SetStatement(
                    span=export.span,
                    name=export.function_name,
                    expression=nodes.Identifier(span=export.span, name="nil"),
                )
                synthetic_export_values.append(synthetic_value)
                local_values[export.function_name] = synthetic_value
            exported_names.append(export.function_name)
            continue
        if export.function_name not in local_functions:
            raise type_error(
                (
                    f"Module `{module_name}` exports unknown function "
                    f"`{export.function_name}`."
                ),
                export.span,
            )
        exported_names.append(export.function_name)

    value_statement_groups: dict[str, list[nodes.SetStatement]] = {}
    for value_statement in _collect_module_set_statements(merged_module.statements):
        value_statement_groups.setdefault(value_statement.name, []).append(
            value_statement
        )
    for synthetic_value in synthetic_export_values:
        value_statement_groups.setdefault(synthetic_value.name, []).append(
            synthetic_value
        )
    reachable = _collect_reachable_module_functions(
        local_functions,
        local_classes,
        value_statement_groups,
        exported_names,
    )
    module_candidate_names = (
        set(local_functions) | set(local_classes) | set(value_statement_groups)
    )
    extra_candidates = [
        statement
        for statement in merged_module.statements
        if not isinstance(
            statement,
            (nodes.FunctionDef, nodes.ClassDef, nodes.SetStatement),
        )
    ]
    changed = True
    while changed:
        changed = False
        expanded = _collect_reachable_module_functions(
            local_functions,
            local_classes,
            value_statement_groups,
            list(reachable),
        )
        if expanded - reachable:
            reachable |= expanded
            changed = True
        for statement in extra_candidates:
            assigned_in_statement = _collect_module_defined_names([statement])
            references = _statement_reference_names(statement)
            if (assigned_in_statement & reachable) or (
                references & reachable and assigned_in_statement & module_candidate_names
            ):
                newly_reachable = (
                    (assigned_in_statement | references) & module_candidate_names
                ) - reachable
                if newly_reachable:
                    reachable |= newly_reachable
                    changed = True
    selected_statements = _order_module_statements(
        [
            statement
            for statement in merged_module.statements
            if isinstance(
                statement,
                (nodes.FunctionDef, nodes.ClassDef, nodes.SetStatement),
            )
            and statement.name in reachable
        ]
        + synthetic_export_values,
        module_use_span,
    )
    extra_statements: list[nodes.Statement] = []
    for statement in merged_module.statements:
        if isinstance(statement, (nodes.FunctionDef, nodes.ClassDef, nodes.SetStatement)):
            continue
        assigned_in_statement = _collect_module_defined_names([statement])
        if (assigned_in_statement & reachable) or (
            _statement_reference_names(statement) & reachable
            and assigned_in_statement & module_candidate_names
        ):
            extra_statements.append(statement)
    selected_functions = [
        statement
        for statement in selected_statements
        if isinstance(statement, nodes.FunctionDef)
    ]
    selected_classes = [
        statement
        for statement in selected_statements
        if isinstance(statement, nodes.ClassDef)
    ]
    selected_values = [
        statement
        for statement in selected_statements
        if isinstance(statement, nodes.SetStatement)
    ]

    resolved = _ResolvedModule(
        module_name=module_name,
        path=normalized_path,
        usings=merged_module.usings,
        exported_function_names=exported_names,
        functions=selected_functions,
        classes=selected_classes,
        values=selected_values,
        ordered=selected_statements,
        extra_statements=extra_statements,
    )
    module_cache[normalized_path] = resolved
    return resolved


def _module_path_from_use(module_name: str, module_root: Path) -> Path:
    return module_root / f"{module_name.replace('.', '/')}.ct"


def _merge_usings(base: list[nodes.Using], extra: list[nodes.Using]) -> list[nodes.Using]:
    merged: list[nodes.Using] = list(base)
    seen: set[str] = set()
    for using in base:
        seen.add(_using_key(using))
    for using in extra:
        key = _using_key(using)
        if key in seen:
            continue
        seen.add(key)
        merged.append(using)
    return merged


def _using_key(using: nodes.Using) -> str:
    resolved = resolve_library(using.name, using.version)
    if resolved is None:
        return f"{using.name}@{using.version or ''}"
    return f"{resolved.namespace}@{resolved.version}"


def _collect_reachable_module_functions(
    functions: dict[str, nodes.FunctionDef],
    classes: dict[str, nodes.ClassDef] | None = None,
    values: dict[str, object] | None = None,
    exported_names: list[str] | None = None,
) -> set[str]:
    class_defs = classes or {}
    value_statements = values or {}
    names = list(exported_names or list(functions.keys()))
    reachable: set[str] = set()
    queue: list[str] = names
    while queue:
        current = queue.pop(0)
        if current in reachable:
            continue
        reachable.add(current)
        referenced: set[str] = set()
        function = functions.get(current)
        if function is not None:
            referenced = _collect_called_function_names(function.body)
            _collect_type_name_identifiers(function.expects, referenced)
        elif current in class_defs:
            referenced = _collect_class_references(class_defs[current])
        elif current in value_statements:
            value_entry = value_statements[current]
            value_list = value_entry if isinstance(value_entry, list) else [value_entry]
            for value_statement in value_list:
                _collect_called_names_in_expression(
                    value_statement.expression, referenced
                )
        else:
            continue
        for called_name in referenced:
            if called_name in reachable:
                continue
            if (called_name in functions
                    or called_name in class_defs
                    or called_name in value_statements):
                queue.append(called_name)
    return reachable


def _statement_reference_names(statement: nodes.Statement) -> set[str]:
    names: set[str] = set()
    if isinstance(statement, nodes.FunctionDef):
        names.update(_collect_called_function_names(statement.body))
        _collect_type_name_identifiers(statement.expects, names)
        return names
    if isinstance(statement, nodes.ClassDef):
        names.update(_collect_class_references(statement))
        return names
    if isinstance(statement, nodes.SetStatement):
        _collect_called_names_in_expression(statement.expression, names)
        return names
    _collect_called_names_in_statement(statement, names)
    return names


def _order_module_statements(
    statements: list[nodes.Statement],
    span: SourceSpan,
) -> list[nodes.Statement]:
    value_names = {
        statement.name
        for statement in statements
        if isinstance(statement, nodes.SetStatement)
    }
    statement_names = {
        statement.name
        for statement in statements
        if isinstance(statement, (nodes.FunctionDef, nodes.ClassDef, nodes.SetStatement))
    }
    pending = list(statements)
    pending_deps: dict[int, set[str]] = {}
    for index, statement in enumerate(pending):
        references = _statement_reference_names(statement)
        if isinstance(statement, nodes.SetStatement):
            pending_deps[index] = {
                name for name in references if name in statement_names
            }
        elif isinstance(statement, nodes.ClassDef):
            base_names = {
                base for base in _class_def_bases(statement) if isinstance(base, str)
            }
            pending_deps[index] = {
                name for name in references
                if name in value_names or name in base_names
            }
        else:
            pending_deps[index] = {
                name for name in references if name in value_names
            }
    ordered: list[nodes.Statement] = []
    emitted_names: set[str] = set()
    while pending:
        progressed = False
        for index, statement in enumerate(pending):
            if pending_deps[index] <= emitted_names:
                ordered.append(statement)
                statement_name = getattr(statement, "name", None)
                if statement_name is not None:
                    emitted_names.add(statement_name)
                pending.pop(index)
                pending_deps = {
                    (key if key < index else key - 1): value
                    for key, value in pending_deps.items()
                    if key != index
                }
                progressed = True
                break
        if not progressed:
            stuck = ", ".join(
                getattr(statement, "name", type(statement).__name__)
                for statement in pending
            )
            raise type_error(
                f"Cyclic module initialization between: {stuck}.",
                span,
            )
    return ordered


def _collect_type_name_identifiers(expects: list[nodes.Expect], names: set[str]) -> None:
    for expect in expects:
        names.update(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", expect.type_name))


def _class_def_bases(class_def: nodes.ClassDef) -> list[object]:
    if class_def.bases:
        return list(class_def.bases)
    if class_def.base is not None:
        return [class_def.base]
    if class_def.base_expression is not None:
        return [class_def.base_expression]
    return []


def _collect_class_references(class_def: nodes.ClassDef) -> set[str]:
    referenced: set[str] = set()
    for base in _class_def_bases(class_def):
        if isinstance(base, str):
            referenced.add(base)
        else:
            _collect_called_names_in_expression(base, referenced)
    for field in class_def.fields:
        referenced.update(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", field.type_name))
        if field.default is not None:
            _collect_called_names_in_expression(field.default, referenced)
    for member in [
        *([class_def.constructor] if class_def.constructor is not None else []),
        *class_def.methods,
        *class_def.class_methods,
        *class_def.properties,
    ]:
        _collect_type_name_identifiers(member.expects, referenced)
        for child in member.body:
            _collect_called_names_in_statement(child, referenced)
    return referenced


def _collect_called_function_names(statements: list[nodes.Statement]) -> set[str]:
    called: set[str] = set()
    for statement in statements:
        _collect_called_names_in_statement(statement, called)
    return called


def _collect_called_names_in_statement(statement: nodes.Statement, called: set[str]) -> None:
    if isinstance(statement, nodes.SetStatement):
        _collect_called_names_in_expression(statement.expression, called)
        return
    if isinstance(statement, nodes.ShowStatement):
        _collect_called_names_in_expression(statement.expression, called)
        if statement.destination is not None:
            _collect_called_names_in_expression(statement.destination, called)
        return
    if isinstance(statement, nodes.CallStatement):
        _collect_called_names_in_expression(statement.expression, called)
        return
    if isinstance(statement, nodes.ReturnStatement):
        _collect_called_names_in_expression(statement.expression, called)
        return
    if isinstance(statement, nodes.FunctionDef):
        _collect_type_name_identifiers(statement.expects, called)
        for child in statement.body:
            _collect_called_names_in_statement(child, called)
        return
    if isinstance(statement, nodes.ClassDef):
        called.update(_collect_class_references(statement))
        return
    if isinstance(statement, nodes.SetPropertyStatement):
        _collect_called_names_in_expression(statement.target, called)
        _collect_called_names_in_expression(statement.expression, called)
        return
    if isinstance(statement, nodes.BaseCallStatement):
        for argument in statement.arguments:
            _collect_called_names_in_expression(argument, called)
        return
    if isinstance(statement, nodes.IfStatement):
        _collect_called_names_in_expression(statement.condition, called)
        for child in statement.then_body:
            _collect_called_names_in_statement(child, called)
        for child in statement.otherwise_body:
            _collect_called_names_in_statement(child, called)
        return
    if isinstance(statement, nodes.RepeatStatement):
        _collect_called_names_in_expression(statement.collection, called)
        for child in statement.body:
            _collect_called_names_in_statement(child, called)
        return
    if isinstance(statement, nodes.WhileStatement):
        _collect_called_names_in_expression(statement.condition, called)
        for child in statement.body:
            _collect_called_names_in_statement(child, called)
        return
    if isinstance(statement, (nodes.BreakStatement, nodes.ContinueStatement)):
        return
    if isinstance(statement, nodes.TryStatement):
        for child in statement.try_body:
            _collect_called_names_in_statement(child, called)
        if statement.handlers:
            for handler in statement.handlers:
                if handler.type_expression is not None:
                    _collect_called_names_in_expression(handler.type_expression, called)
                for child in handler.body:
                    _collect_called_names_in_statement(child, called)
        else:
            for child in statement.otherwise_body:
                _collect_called_names_in_statement(child, called)
        return
    if isinstance(statement, nodes.WithStatement):
        _collect_called_names_in_expression(statement.manager, called)
        if isinstance(statement.manager, nodes.Identifier):
            called.add(statement.manager.name)
        for child in statement.body:
            _collect_called_names_in_statement(child, called)
        return
    raise AssertionError(f"Unhandled AST statement for module resolution: {statement!r}")


def _collect_called_names_in_expression(expression: nodes.Expression, called: set[str]) -> None:
    if isinstance(expression, nodes.FunctionCall):
        called.add(expression.name)
        for argument in expression.arguments:
            _collect_called_names_in_expression(argument, called)
        return
    if isinstance(expression, nodes.FunctionReference):
        called.add(expression.source_name)
        return
    if isinstance(expression, nodes.BinaryExpression):
        _collect_called_names_in_expression(expression.left, called)
        _collect_called_names_in_expression(expression.right, called)
        return
    if isinstance(expression, nodes.ListLiteral):
        for item in expression.items:
            _collect_called_names_in_expression(item, called)
        return
    if isinstance(expression, nodes.MapLiteral):
        for _, item in expression.entries:
            _collect_called_names_in_expression(item, called)
        return
    if isinstance(expression, nodes.MapAccess):
        _collect_called_names_in_expression(expression.collection, called)
        return
    if isinstance(expression, nodes.PropertyAccess):
        _collect_called_names_in_expression(expression.collection, called)
        return
    if isinstance(expression, nodes.MethodCall):
        _collect_called_names_in_expression(expression.collection, called)
        for argument in expression.arguments:
            _collect_called_names_in_expression(argument, called)
        return
    if isinstance(expression, nodes.Identifier):
        called.add(expression.name)
        return
    if isinstance(expression, (nodes.YieldExpression, nodes.YieldFromExpression, nodes.AwaitExpression)):
        if expression.expression is not None:
            _collect_called_names_in_expression(expression.expression, called)
        return
    if isinstance(
        expression,
        (
            nodes.StringLiteral,
            nodes.IntegerLiteral,
            nodes.FloatLiteral,
            nodes.BooleanLiteral,
        ),
    ):
        return
    raise AssertionError(f"Unhandled AST expression for module resolution: {expression!r}")


def _resolve_program_dictionary_aliases(
    program: nodes.Program,
    source_path: Path | None,
) -> nodes.Program:
    if source_path is None:
        return program
    config = load_packages_config(cwd=source_path.parent)
    if config is None:
        return program

    try:
        aliases_by_step = load_packages_aliases(config)
    except (OSError, ValueError) as error:
        raise type_error(
            f"Invalid dictionary/packages configuration: {error}",
            program.span,
        ) from error
    precedence = config.resolver.precedence or _DEFAULT_RESOLVER_PRECEDENCE

    local_function_names = {
        statement.name
        for statement in program.statements
        if isinstance(statement, nodes.FunctionDef)
    }
    library_name_index = _build_library_function_index()
    library_namespace_index = _build_library_namespace_function_index()
    direct_library_names = _collect_direct_library_function_names(program.usings)
    direct_library_name_set = {name for name in direct_library_names}

    unresolved_calls = _collect_program_call_names(program.statements) - local_function_names
    unresolved_calls -= direct_library_name_set
    rewrite_map: dict[str, str] = {}
    call_library_hint: dict[str, str] = {}
    for call_name in sorted(unresolved_calls):
        namespace, base_name = _split_namespace_qualified_call_name(call_name)
        resolved = _resolve_alias_for_call(
            call_name=call_name,
            base_name=base_name,
            namespace=namespace,
            aliases_by_step=aliases_by_step,
            precedence=precedence,
            library_namespace_index=library_namespace_index,
            span=program.span,
        )
        if resolved is None:
            continue
        target_name, target_namespace = resolved
        rewrite_map[call_name] = target_name
        if target_namespace:
            library_key = f"{target_namespace}::{target_name}"
            call_library_hint[call_name] = library_key

    if not rewrite_map:
        return program

    needed_usings: list[nodes.Using] = []
    active_using_keys = {_using_key(using) for using in program.usings}
    for call_name, target_name in sorted(rewrite_map.items()):
        if target_name in local_function_names:
            continue
        hinted = call_library_hint.get(call_name)
        libraries = _resolve_target_libraries(
            target_name=target_name,
            hinted=hinted,
            library_name_index=library_name_index,
            library_namespace_index=library_namespace_index,
        )
        if not libraries:
            raise type_error(
                (
                    f"Dictionary alias `{call_name}` maps to `{target_name}`, but no library "
                    "contract defines that word."
                ),
                program.span,
            )
        if len(libraries) > 1:
            library_list = ", ".join(
                sorted({f"{name} ({namespace})" for name, namespace, _ in libraries})
            )
            raise type_error(
                (
                    f"Dictionary alias `{call_name}` maps to `{target_name}`, which is "
                    f"ambiguous across libraries: {library_list}."
                ),
                program.span,
            )
        selector = libraries[0][0]
        using = nodes.Using(name=selector, version=None, span=program.span)
        key = _using_key(using)
        if key in active_using_keys:
            continue
        active_using_keys.add(key)
        needed_usings.append(using)

    rewritten_statements = [
        _rewrite_statement_call_names(statement, rewrite_map, local_function_names)
        for statement in program.statements
    ]
    return nodes.Program(
        span=program.span,
        usings=_merge_usings(program.usings, needed_usings),
        module_uses=program.module_uses,
        exports=program.exports,
        statements=rewritten_statements,
    )


def _build_library_function_index() -> dict[str, list[tuple[str, str, str]]]:
    index: dict[str, list[tuple[str, str, str]]] = {}
    for library in list_libraries():
        for function in library.functions:
            index.setdefault(function.source_name, []).append(
                (library.name, library.namespace, function.source_name)
            )
            for alias in function.aliases:
                index.setdefault(alias, []).append(
                    (library.name, library.namespace, function.source_name)
                )
    return index


def _build_library_namespace_function_index() -> dict[str, dict[str, tuple[str, str]]]:
    index: dict[str, dict[str, tuple[str, str]]] = {}
    for library in list_libraries():
        by_name = index.setdefault(library.namespace, {})
        for function in library.functions:
            by_name[function.source_name] = (library.name, function.source_name)
            for alias in function.aliases:
                by_name[alias] = (library.name, function.source_name)
    return index


def _collect_direct_library_function_names(usings: list[nodes.Using]) -> dict[str, set[str]]:
    names: dict[str, set[str]] = {}
    for using in usings:
        library = resolve_library(using.name, using.version)
        if library is None:
            continue
        for function in library.functions:
            names.setdefault(function.source_name, set()).add(library.namespace)
            for alias in function.aliases:
                names.setdefault(alias, set()).add(library.namespace)
    return names


def _collect_program_call_names(statements: list[nodes.Statement]) -> set[str]:
    names: set[str] = set()
    for statement in statements:
        _collect_call_names_in_statement(statement, names)
    return names


def _collect_call_names_in_statement(statement: nodes.Statement, names: set[str]) -> None:
    if isinstance(statement, nodes.SetStatement):
        _collect_call_names_in_expression(statement.expression, names)
        return
    if isinstance(statement, nodes.ShowStatement):
        _collect_call_names_in_expression(statement.expression, names)
        if statement.destination is not None:
            _collect_call_names_in_expression(statement.destination, names)
        return
    if isinstance(statement, nodes.CallStatement):
        _collect_call_names_in_expression(statement.expression, names)
        return
    if isinstance(statement, nodes.ReturnStatement):
        _collect_call_names_in_expression(statement.expression, names)
        return
    if isinstance(statement, nodes.FunctionDef):
        for child in statement.body:
            _collect_call_names_in_statement(child, names)
        return
    if isinstance(statement, nodes.IfStatement):
        _collect_call_names_in_expression(statement.condition, names)
        for child in statement.then_body:
            _collect_call_names_in_statement(child, names)
        for child in statement.otherwise_body:
            _collect_call_names_in_statement(child, names)
        return
    if isinstance(statement, nodes.RepeatStatement):
        _collect_call_names_in_expression(statement.collection, names)
        for child in statement.body:
            _collect_call_names_in_statement(child, names)
        return
    if isinstance(statement, nodes.WhileStatement):
        _collect_call_names_in_expression(statement.condition, names)
        for child in statement.body:
            _collect_call_names_in_statement(child, names)
        return
    if isinstance(statement, (nodes.BreakStatement, nodes.ContinueStatement)):
        return
    if isinstance(statement, nodes.TryStatement):
        for child in statement.try_body:
            _collect_call_names_in_statement(child, names)
        if statement.handlers:
            for handler in statement.handlers:
                if handler.type_expression is not None:
                    _collect_call_names_in_expression(handler.type_expression, names)
                for child in handler.body:
                    _collect_call_names_in_statement(child, names)
        else:
            for child in statement.otherwise_body:
                _collect_call_names_in_statement(child, names)
        return
    if isinstance(statement, nodes.WithStatement):
        _collect_call_names_in_expression(statement.manager, names)
        for child in statement.body:
            _collect_call_names_in_statement(child, names)
        return
    raise AssertionError(f"Unhandled AST statement for dictionary resolution: {statement!r}")


def _collect_call_names_in_expression(expression: nodes.Expression, names: set[str]) -> None:
    if isinstance(expression, nodes.FunctionCall):
        names.add(expression.name)
        for argument in expression.arguments:
            _collect_call_names_in_expression(argument, names)
        return
    if isinstance(expression, nodes.FunctionReference):
        return
    if isinstance(expression, nodes.BinaryExpression):
        _collect_call_names_in_expression(expression.left, names)
        _collect_call_names_in_expression(expression.right, names)
        return
    if isinstance(expression, nodes.ListLiteral):
        for item in expression.items:
            _collect_call_names_in_expression(item, names)
        return
    if isinstance(expression, nodes.MapLiteral):
        for _, item in expression.entries:
            _collect_call_names_in_expression(item, names)
        return
    if isinstance(expression, nodes.MapAccess):
        _collect_call_names_in_expression(expression.collection, names)
        return
    if isinstance(expression, nodes.PropertyAccess):
        _collect_call_names_in_expression(expression.collection, names)
        return
    if isinstance(expression, nodes.MethodCall):
        _collect_call_names_in_expression(expression.collection, names)
        for argument in expression.arguments:
            _collect_call_names_in_expression(argument, names)
        return
    if isinstance(expression, (nodes.YieldExpression, nodes.YieldFromExpression)):
        if expression.expression is not None:
            _collect_call_names_in_expression(expression.expression, names)
        return
    if isinstance(
        expression,
        (
            nodes.StringLiteral,
            nodes.IntegerLiteral,
            nodes.FloatLiteral,
            nodes.BooleanLiteral,
            nodes.Identifier,
        ),
    ):
        return
    raise AssertionError(f"Unhandled AST expression for dictionary resolution: {expression!r}")


def _resolve_alias_for_call(
    *,
    call_name: str,
    base_name: str,
    namespace: str | None,
    aliases_by_step: dict[str, tuple[DictionaryAlias, ...]],
    precedence: tuple[str, ...],
    library_namespace_index: dict[str, dict[str, tuple[str, str]]],
    span: SourceSpan,
) -> tuple[str, str] | None:
    if namespace is not None:
        resolved = _resolve_alias_by_precedence(
            base_name=base_name,
            namespace=namespace,
            aliases_by_step=aliases_by_step,
            precedence=precedence,
            span=span,
            call_name=call_name,
        )
        if resolved is not None:
            return resolved
        library_matches = library_namespace_index.get(namespace, {})
        direct = library_matches.get(base_name)
        if direct is not None:
            _library_name, canonical_source_name = direct
            return canonical_source_name, namespace
        raise type_error(
            (
                f"Unknown namespace-qualified word `{call_name}`. "
                "Define it in a dictionary or loaded library."
            ),
            span,
        )

    return _resolve_alias_by_precedence(
        base_name=base_name,
        namespace=None,
        aliases_by_step=aliases_by_step,
        precedence=precedence,
        span=span,
        call_name=call_name,
    )


def _resolve_alias_by_precedence(
    *,
    base_name: str,
    namespace: str | None,
    aliases_by_step: dict[str, tuple[DictionaryAlias, ...]],
    precedence: tuple[str, ...],
    span: SourceSpan,
    call_name: str,
) -> tuple[str, str] | None:
    for step in precedence:
        if step not in {"project_dictionary", "third_party", "first_party"}:
            continue
        candidates = [
            item
            for item in aliases_by_step.get(step, ())
            if item.source_name == base_name
            and (namespace is None or item.namespace == namespace)
        ]
        if not candidates:
            continue
        unique_targets = {(item.target_name, item.namespace) for item in candidates}
        if len(unique_targets) > 1:
            choice_text = ", ".join(
                sorted(
                    {
                        f"{name} ({namespace or 'no-namespace'})"
                        for name, namespace in unique_targets
                    }
                )
            )
            raise type_error(
                (
                    f"Dictionary word `{call_name}` is ambiguous in precedence step `{step}`: "
                    f"{choice_text}. Qualify the word with namespace."
                ),
                span,
            )
        only = next(iter(unique_targets))
        return only[0], ""
    return None


def _split_namespace_qualified_call_name(call_name: str) -> tuple[str | None, str]:
    if "::" not in call_name:
        return None, call_name
    namespace, base_name = call_name.split("::", 1)
    return namespace.strip(), base_name.strip()


def _resolve_target_libraries(
    *,
    target_name: str,
    hinted: str | None,
    library_name_index: dict[str, list[tuple[str, str, str]]],
    library_namespace_index: dict[str, dict[str, tuple[str, str]]],
) -> list[tuple[str, str, str]]:
    if hinted:
        namespace, name = hinted.split("::", 1)
        by_namespace = library_namespace_index.get(namespace, {})
        match = by_namespace.get(name)
        if match is None:
            return []
        library_name, canonical_source_name = match
        return [(library_name, namespace, canonical_source_name)]
    return library_name_index.get(target_name, [])


def _rewrite_statement_call_names(
    statement: nodes.Statement,
    rewrite_map: dict[str, str],
    local_function_names: set[str],
) -> nodes.Statement:
    if isinstance(statement, nodes.SetStatement):
        return nodes.SetStatement(
            name=rewrite_map.get(statement.name, statement.name),
            expression=_rewrite_expression_call_names(
                statement.expression, rewrite_map, local_function_names
            ),
            span=statement.span,
        )
    if isinstance(statement, nodes.ShowStatement):
        return nodes.ShowStatement(
            expression=_rewrite_expression_call_names(
                statement.expression, rewrite_map, local_function_names
            ),
            destination=(
                _rewrite_expression_call_names(
                    statement.destination,
                    rewrite_map,
                    local_function_names,
                )
                if statement.destination is not None
                else None
            ),
            destination_mode=statement.destination_mode,
            span=statement.span,
        )
    if isinstance(statement, nodes.CallStatement):
        return nodes.CallStatement(
            expression=_rewrite_expression_call_names(
                statement.expression, rewrite_map, local_function_names
            ),
            span=statement.span,
        )
    if isinstance(statement, nodes.ReturnStatement):
        return nodes.ReturnStatement(
            expression=_rewrite_expression_call_names(
                statement.expression, rewrite_map, local_function_names
            ),
            span=statement.span,
        )
    if isinstance(statement, nodes.SetPropertyStatement):
        return nodes.SetPropertyStatement(
            target=_rewrite_expression_call_names(
                statement.target, rewrite_map, local_function_names
            ),
            property_name=statement.property_name,
            expression=_rewrite_expression_call_names(
                statement.expression, rewrite_map, local_function_names
            ),
            span=statement.span,
        )
    if isinstance(statement, nodes.BaseCallStatement):
        return nodes.BaseCallStatement(
            method_name=statement.method_name,
            arguments=[
                _rewrite_expression_call_names(
                    argument, rewrite_map, local_function_names
                )
                for argument in statement.arguments
            ],
            span=statement.span,
        )
    if isinstance(statement, nodes.FunctionDef):
        return replace(
            statement,
            body=[
                _rewrite_statement_call_names(child, rewrite_map, local_function_names)
                for child in statement.body
            ],
        )
    if isinstance(statement, nodes.ClassDef):
        rewritten_fields = [
            replace(
                field,
                default=(
                    _rewrite_expression_call_names(
                        field.default, rewrite_map, local_function_names
                    )
                    if field.default is not None
                    else None
                ),
            )
            if field.default is not None
            else field
            for field in statement.fields
        ]
        rewritten_bases = [
            _rewrite_expression_call_names(base, rewrite_map, local_function_names)
            if isinstance(base, nodes.Expression)
            else base
            for base in statement.bases
        ]
        return replace(
            statement,
            fields=rewritten_fields,
            constructor=(
                _rewrite_statement_call_names(
                    statement.constructor, rewrite_map, local_function_names
                )
                if statement.constructor is not None
                else None
            ),
            methods=[
                _rewrite_statement_call_names(method, rewrite_map, local_function_names)
                for method in statement.methods
            ],
            properties=[
                _rewrite_statement_call_names(prop, rewrite_map, local_function_names)
                for prop in statement.properties
            ],
            class_methods=[
                _rewrite_statement_call_names(method, rewrite_map, local_function_names)
                for method in statement.class_methods
            ],
            base_expression=(
                _rewrite_expression_call_names(
                    statement.base_expression, rewrite_map, local_function_names
                )
                if statement.base_expression is not None
                else None
            ),
            bases=rewritten_bases,
            decorators=[
                _rewrite_expression_call_names(
                    decorator, rewrite_map, local_function_names
                )
                for decorator in statement.decorators
            ],
        )
    if isinstance(statement, nodes.IfStatement):
        return nodes.IfStatement(
            condition=_rewrite_expression_call_names(
                statement.condition, rewrite_map, local_function_names
            ),
            then_body=[
                _rewrite_statement_call_names(child, rewrite_map, local_function_names)
                for child in statement.then_body
            ],
            otherwise_body=[
                _rewrite_statement_call_names(child, rewrite_map, local_function_names)
                for child in statement.otherwise_body
            ],
            span=statement.span,
        )
    if isinstance(statement, nodes.RepeatStatement):
        return nodes.RepeatStatement(
            item_name=statement.item_name,
            collection=_rewrite_expression_call_names(
                statement.collection, rewrite_map, local_function_names
            ),
            body=[
                _rewrite_statement_call_names(child, rewrite_map, local_function_names)
                for child in statement.body
            ],
            span=statement.span,
        )
    if isinstance(statement, nodes.WhileStatement):
        return nodes.WhileStatement(
            condition=_rewrite_expression_call_names(
                statement.condition, rewrite_map, local_function_names
            ),
            body=[
                _rewrite_statement_call_names(child, rewrite_map, local_function_names)
                for child in statement.body
            ],
            span=statement.span,
        )
    if isinstance(statement, (nodes.BreakStatement, nodes.ContinueStatement)):
        return statement
    if isinstance(statement, nodes.TryStatement):
        return nodes.TryStatement(
            try_body=[
                _rewrite_statement_call_names(child, rewrite_map, local_function_names)
                for child in statement.try_body
            ],
            otherwise_body=[
                _rewrite_statement_call_names(child, rewrite_map, local_function_names)
                for child in statement.otherwise_body
            ],
            span=statement.span,
            error_name=statement.error_name,
            handlers=[
                nodes.TryHandler(
                    type_expression=(
                        _rewrite_expression_call_names(
                            handler.type_expression, rewrite_map, local_function_names
                        )
                        if handler.type_expression is not None
                        else None
                    ),
                    error_name=handler.error_name,
                    body=[
                        _rewrite_statement_call_names(
                            child, rewrite_map, local_function_names
                        )
                        for child in handler.body
                    ],
                    span=handler.span,
                )
                for handler in statement.handlers
            ],
        )
    if isinstance(statement, nodes.WithStatement):
        return nodes.WithStatement(
            manager=_rewrite_expression_call_names(
                statement.manager, rewrite_map, local_function_names
            ),
            binding_name=statement.binding_name,
            body=[
                _rewrite_statement_call_names(child, rewrite_map, local_function_names)
                for child in statement.body
            ],
            span=statement.span,
        )
    raise AssertionError(f"Unhandled AST statement for dictionary rewrite: {statement!r}")


def _rewrite_expression_call_names(
    expression: nodes.Expression,
    rewrite_map: dict[str, str],
    local_function_names: set[str],
) -> nodes.Expression:
    if isinstance(expression, nodes.FunctionCall):
        rewritten_arguments = [
            _rewrite_expression_call_names(argument, rewrite_map, local_function_names)
            for argument in expression.arguments
        ]
        target_name = expression.name
        if target_name not in local_function_names and target_name in rewrite_map:
            target_name = rewrite_map[target_name]
        return nodes.FunctionCall(
            name=target_name,
            python_name=target_name.replace(" ", "_"),
            arguments=rewritten_arguments,
            argument_names=expression.argument_names,
            span=expression.span,
        )
    if isinstance(expression, nodes.BinaryExpression):
        return nodes.BinaryExpression(
            left=_rewrite_expression_call_names(
                expression.left,
                rewrite_map,
                local_function_names,
            ),
            operator=expression.operator,
            right=_rewrite_expression_call_names(
                expression.right,
                rewrite_map,
                local_function_names,
            ),
            span=expression.span,
        )
    if isinstance(expression, nodes.ListLiteral):
        return nodes.ListLiteral(
            items=[
                _rewrite_expression_call_names(item, rewrite_map, local_function_names)
                for item in expression.items
            ],
            span=expression.span,
        )
    if isinstance(expression, nodes.MapLiteral):
        return nodes.MapLiteral(
            entries=[
                (
                    key,
                    _rewrite_expression_call_names(item, rewrite_map, local_function_names),
                )
                for key, item in expression.entries
            ],
            span=expression.span,
        )
    if isinstance(expression, nodes.MapAccess):
        return nodes.MapAccess(
            collection=_rewrite_expression_call_names(
                expression.collection,
                rewrite_map,
                local_function_names,
            ),
            key=expression.key,
            span=expression.span,
        )
    if isinstance(expression, nodes.PropertyAccess):
        return nodes.PropertyAccess(
            collection=_rewrite_expression_call_names(
                expression.collection,
                rewrite_map,
                local_function_names,
            ),
            property_name=expression.property_name,
            span=expression.span,
        )
    if isinstance(expression, nodes.MethodCall):
        return nodes.MethodCall(
            collection=_rewrite_expression_call_names(
                expression.collection,
                rewrite_map,
                local_function_names,
            ),
            method_name=expression.method_name,
            arguments=[
                _rewrite_expression_call_names(argument, rewrite_map, local_function_names)
                for argument in expression.arguments
            ],
            argument_names=list(expression.argument_names),
            span=expression.span,
        )
    if isinstance(expression, nodes.Identifier):
        target_name = expression.name
        if target_name in rewrite_map:
            return nodes.Identifier(
                name=rewrite_map[target_name], span=expression.span
            )
        return expression
    if isinstance(expression, nodes.FunctionReference):
        target_name = expression.source_name
        if target_name in rewrite_map:
            target_name = rewrite_map[target_name]
            return replace(
                expression,
                source_name=target_name,
                python_name=target_name.replace(" ", "_"),
            )
        return expression
    return expression


class PythonBackend:
    _CORE_HELPERS: dict[str, list[str]] = {
        "range_numbers": [
            "def range_numbers(start, end):",
            "    return range(int(start), int(end) + 1)",
        ],
    }
    _BYTE_CHECK_HELPER: list[str] = [
        "def _ct_byte(value, name, function_name, line):",
        "    if isinstance(value, bool) or not isinstance(value, int) or value < 0 or value > 255:",
        "        raise RuntimeError(",
        '            f"Scheda runtime error in {function_name} at line {line}: "',
        '            f"`{name}` value {value!r} is not a byte (0..255)"',
        "        )",
        "    return value",
    ]
    _ERROR_TEXT_HELPER: list[str] = [
        "class _CTErrorText(str):",
        "    def __new__(cls, error):",
        "        text = super().__new__(cls, str(error))",
        "        text._scheda_error = error",
        "        return text",
        "    def __getattr__(self, name):",
        "        error = object.__getattribute__(self, \"_scheda_error\")",
        "        return getattr(error, name)",
        "",
        "def _ct_error_text(error):",
        "    return _CTErrorText(error)",
    ]
    _INTEROP_GUARD_HELPER: list[str] = [
        "def _scheda_interop_guard(label, thunk):",
        "    try:",
        "        return thunk()",
        "    except (StopIteration, StopAsyncIteration):",
        "        raise",
        "    except Exception as exc:",
        "        raise RuntimeError(",
        "            f\"Scheda interop call failed ({label}): {exc}\"",
        "        ) from exc",
    ]

    def compile(
        self,
        program: IRProgram,
        *,
        entrypoint_symbol: str | None = None,
    ) -> str:
        lines = [
            "# Generated by Scheda. Do not edit by hand unless you intend to fork the output.",
            "",
        ]
        lines.extend(self._emit_main_library_imports(program))
        lines.append("from scheda.runtime import *")
        lines.append("")
        self._byte_vars: set[str] = set()
        self._current_function = ""
        self._returns_byte = False
        for statement in program.statements:
            lines.extend(self._compile_statement(statement, indent=0))
        if entrypoint_symbol:
            lines.extend(
                [
                    "",
                    'if __name__ == "__main__":',
                    f"    {entrypoint_symbol}()",
                ]
            )
        return "\n".join(lines).rstrip() + "\n"

    def _emit_main_library_imports(self, program: IRProgram) -> list[str]:
        """Emit only library imports not already provided by scheda.runtime."""
        runtime_imports: set[str] = set()
        stdlib = get_library("stdlib")
        if stdlib is not None:
            runtime_imports.update(stdlib.python_imports)
            if stdlib.interop_module:
                runtime_imports.add(f"import {stdlib.interop_module}")
        imports: set[str] = set()
        for library_name in program.libraries:
            library = get_library(library_name)
            if library is None:
                continue
            if library.interop_module:
                line = f"import {library.interop_module}"
                if line not in runtime_imports:
                    imports.add(line)
            for line in library.python_imports:
                if line not in runtime_imports:
                    imports.add(line)
        if not imports:
            return []
        lines = [line for line in sorted(imports)]
        lines.append("")
        return lines

    def _emit_library_imports(self, program: IRProgram) -> list[str]:
        imports: set[str] = set()
        for library_name in program.libraries:
            library = get_library(library_name)
            if library is None:
                continue
            if library.interop_module:
                imports.add(f"import {library.interop_module}")
            imports.update(library.python_imports)
        if not imports:
            return []
        lines = [line for line in sorted(imports)]
        lines.append("")
        return lines

    def _emit_library_helpers(self, program: IRProgram) -> list[str]:
        helper_lines: list[str] = []
        used_symbols = self._collect_used_call_symbols(program.statements)
        if "core" in program.libraries:
            for symbol in sorted(used_symbols):
                helper = self._CORE_HELPERS.get(symbol)
                if helper is None:
                    continue
                helper_lines.extend(helper)
                helper_lines.append("")
        if "core" in program.libraries:
            helper_lines.extend(self._BYTE_CHECK_HELPER)
            helper_lines.append("")
        if self._uses_error_text(program.statements):
            helper_lines.extend(self._ERROR_TEXT_HELPER)
            helper_lines.append("")
        if self._uses_interop_guard(program.statements):
            helper_lines.extend(self._INTEROP_GUARD_HELPER)
            helper_lines.append("")
        for library_name in program.libraries:
            library = get_library(library_name)
            if library is not None and library.python_helpers.strip():
                helper_lines.extend(library.python_helpers.strip().splitlines())
                helper_lines.append("")
        return helper_lines

    def _body_returns_byte(self, body: list[IRStatement]) -> bool:
        returns: list = []

        def walk(statements) -> None:
            for statement in statements:
                if isinstance(statement, ir.IRReturn):
                    returns.append(statement)
                elif isinstance(statement, ir.IRIf):
                    walk(statement.then_body)
                    walk(statement.otherwise_body)
                elif isinstance(statement, (ir.IRWhileLoop,)):
                    walk(statement.body)
                elif isinstance(statement, ir.IRRepeat):
                    walk(statement.body)
                elif isinstance(statement, ir.IRTry):
                    walk(statement.try_body)
                    if statement.handlers:
                        for handler in statement.handlers:
                            walk(handler.body)
                    else:
                        walk(statement.otherwise_body)
                elif isinstance(statement, ir.IRWith):
                    walk(statement.body)

        walk(body)
        return bool(returns) and all(
            getattr(return_statement.expression, "resolved_type", "") == "byte"
            for return_statement in returns
        )

    def _collect_used_call_symbols(self, statements: list[IRStatement]) -> set[str]:
        used: set[str] = set()
        for statement in statements:
            self._collect_statement_symbols(statement, used)
        return used

    def _collect_statement_symbols(self, statement: IRStatement, used: set[str]) -> None:
        if isinstance(statement, ir.IRAssign):
            self._collect_expression_symbols(statement.expression, used)
            return
        if isinstance(statement, ir.IRShow):
            self._collect_expression_symbols(statement.expression, used)
            if statement.destination is not None:
                self._collect_expression_symbols(statement.destination, used)
            return
        if isinstance(statement, ir.IRCallStatement):
            self._collect_expression_symbols(statement.expression, used)
            return
        if isinstance(statement, ir.IRReturn):
            self._collect_expression_symbols(statement.expression, used)
            return
        if isinstance(statement, ir.IRFunction):
            for decorator in statement.decorators:
                self._collect_expression_symbols(decorator, used)
            for child in statement.body:
                self._collect_statement_symbols(child, used)
            return
        if isinstance(statement, ir.IRSetProperty):
            self._collect_expression_symbols(statement.target, used)
            self._collect_expression_symbols(statement.expression, used)
            return
        if isinstance(statement, ir.IRBaseCall):
            for argument in statement.arguments:
                self._collect_expression_symbols(argument, used)
            return
        if isinstance(statement, ir.IRClass):
            for decorator in statement.decorators:
                self._collect_expression_symbols(decorator, used)
            if statement.base_expression is not None:
                self._collect_expression_symbols(statement.base_expression, used)
            for field in statement.fields:
                if field.default is not None:
                    self._collect_expression_symbols(field.default, used)
            if statement.constructor is not None:
                for decorator in statement.constructor.decorators:
                    self._collect_expression_symbols(decorator, used)
                for child in statement.constructor.body:
                    self._collect_statement_symbols(child, used)
            for method in statement.methods:
                for decorator in method.decorators:
                    self._collect_expression_symbols(decorator, used)
                for child in method.body:
                    self._collect_statement_symbols(child, used)
            for prop in statement.properties:
                for decorator in prop.decorators:
                    self._collect_expression_symbols(decorator, used)
                for child in prop.body:
                    self._collect_statement_symbols(child, used)
            for class_method in statement.class_methods:
                for decorator in class_method.decorators:
                    self._collect_expression_symbols(decorator, used)
                for child in class_method.body:
                    self._collect_statement_symbols(child, used)
            return
        if isinstance(statement, ir.IRIf):
            self._collect_expression_symbols(statement.condition, used)
            for child in statement.then_body:
                self._collect_statement_symbols(child, used)
            for child in statement.otherwise_body:
                self._collect_statement_symbols(child, used)
            return
        if isinstance(statement, ir.IRRepeat):
            self._collect_expression_symbols(statement.collection, used)
            for child in statement.body:
                self._collect_statement_symbols(child, used)
            return
        if isinstance(statement, ir.IRWhileLoop):
            self._collect_expression_symbols(statement.condition, used)
            for child in statement.body:
                self._collect_statement_symbols(child, used)
            return
        if isinstance(statement, (ir.IRBreak, ir.IRContinue)):
            return
        if isinstance(statement, ir.IRTry):
            for child in statement.try_body:
                self._collect_statement_symbols(child, used)
            if statement.handlers:
                for handler in statement.handlers:
                    if handler.type_expression is not None:
                        self._collect_expression_symbols(
                            handler.type_expression, used
                        )
                    for child in handler.body:
                        self._collect_statement_symbols(child, used)
            else:
                for child in statement.otherwise_body:
                    self._collect_statement_symbols(child, used)
            return
        if isinstance(statement, ir.IRWith):
            self._collect_expression_symbols(statement.manager, used)
            for child in statement.body:
                self._collect_statement_symbols(child, used)
            return
        raise AssertionError(f"Unhandled IR statement: {statement!r}")

    def _collect_expression_symbols(self, expression: IRExpression, used: set[str]) -> None:
        if isinstance(expression, ir.IRCall):
            used.add(expression.symbol_name)
            for arg in expression.arguments:
                self._collect_expression_symbols(arg, used)
            return
        if isinstance(expression, ir.IRAwait):
            self._collect_expression_symbols(expression.expression, used)
            return
        if isinstance(expression, ir.IRYield):
            if expression.expression is not None:
                self._collect_expression_symbols(expression.expression, used)
            return
        if isinstance(expression, ir.IRBinary):
            self._collect_expression_symbols(expression.left, used)
            self._collect_expression_symbols(expression.right, used)
            return
        if isinstance(expression, ir.IRList):
            for item in expression.items:
                self._collect_expression_symbols(item, used)
            return
        if isinstance(expression, ir.IRMap):
            for _, item in expression.entries:
                self._collect_expression_symbols(item, used)
            return
        if isinstance(expression, ir.IRMapAccess):
            self._collect_expression_symbols(expression.collection, used)
            return
        if isinstance(expression, ir.IRPropertyAccess):
            self._collect_expression_symbols(expression.collection, used)
            return
        if isinstance(expression, ir.IRMethodCall):
            self._collect_expression_symbols(expression.collection, used)
            for argument in expression.arguments:
                self._collect_expression_symbols(argument, used)
            return
        if isinstance(
            expression,
            (
                ir.IRString,
                ir.IRInteger,
                ir.IRFloat,
                ir.IRBoolean,
                ir.IRReference,
                ir.IRFunctionReference,
            ),
        ):
            return
        raise AssertionError(f"Unhandled IR expression: {expression!r}")

    def _compile_statement(self, statement: IRStatement, indent: int) -> list[str]:
        prefix = " " * indent
        if isinstance(statement, ir.IRAssign):
            value = self._compile_expression(statement.expression)
            if statement.name in self._byte_vars or getattr(
                    statement.expression, "resolved_type", "") == "byte":
                self._byte_vars.add(statement.name)
                return [
                    f"{prefix}{statement.name} = _ct_byte({value}, {statement.name!r}, "
                    f"{self._current_function!r}, {statement.span.line})"
                ]
            return [f"{prefix}{statement.name} = {value}"]
        if isinstance(statement, ir.IRShow):
            if (
                statement.destination is not None
                and not _is_console_destination_expression(statement.destination)
            ):
                return [
                    f"{prefix}print("
                    f"{self._compile_expression(statement.expression)}, "
                    f"file={self._compile_expression(statement.destination)})"
                ]
            return [f"{prefix}print({self._compile_expression(statement.expression)})"]
        if isinstance(statement, ir.IRCallStatement):
            return [f"{prefix}{self._compile_expression(statement.expression)}"]
        if isinstance(statement, ir.IRReturn):
            value = self._compile_expression(statement.expression)
            if self._returns_byte:
                value = (f"_ct_byte({value}, \"return\", {self._current_function!r}, "
                         f"{statement.span.line})")
            return [f"{prefix}return {value}"]
        if isinstance(statement, ir.IRFunction):
            return self._compile_callable(
                def_name=statement.symbol_name,
                parameters=statement.parameters,
                body=statement.body,
                indent=indent,
                label=statement.symbol_name,
                span=statement.span,
                is_async=statement.is_async,
                decorators=statement.decorators,
            )
        if isinstance(statement, ir.IRSetProperty):
            target_text = self._compile_expression(statement.target)
            value_text = self._compile_expression(statement.expression)
            return [f"{prefix}{target_text}.{statement.property_name} = {value_text}"]
        if isinstance(statement, ir.IRBaseCall):
            arguments_text = ", ".join(
                self._compile_expression(argument)
                for argument in statement.arguments
            )
            if statement.method_name is None:
                return [f"{prefix}super().__init__({arguments_text})"]
            return [f"{prefix}super().{statement.method_name}({arguments_text})"]
        if isinstance(statement, ir.IRClass):
            body_indent = indent + 4
            body_prefix = " " * body_indent
            class_header = f"{prefix}class {statement.python_name}"
            class_base_texts: list[str] = []
            for base in (statement.bases or (
                [statement.base] if statement.base is not None
                else ([statement.base_expression] if statement.base_expression is not None else [])
            )):
                if isinstance(base, str):
                    class_base_texts.append(base)
                elif base is not None:
                    class_base_texts.append(self._compile_expression(base))
            if class_base_texts:
                class_header += "(" + ", ".join(class_base_texts) + ")"
            lines = [
                *[
                    f"{prefix}@{self._compile_expression(decorator)}"
                    for decorator in statement.decorators
                ],
                f"{class_header}:",
            ]
            emitted_any = False
            for field in statement.fields:
                if field.default is not None:
                    lines.append(
                        f"{body_prefix}{field.name} = "
                        f"{self._compile_expression(field.default)}"
                    )
                    emitted_any = True
            members: list[tuple[str, ir.IRFunction, str]] = []
            if statement.constructor is not None:
                members.append(("__init__", statement.constructor, "method"))
            for method in statement.methods:
                members.append((method.symbol_name, method, "method"))
            for prop in statement.properties:
                members.append((prop.symbol_name, prop, "property"))
            for class_method in statement.class_methods:
                members.append((class_method.symbol_name, class_method, "classmethod"))
            for def_name, member, member_kind in members:
                self_parameter = ir.IRParameter(
                    name="cls" if member_kind == "classmethod" else "self",
                    type_name=statement.name,
                    span=member.span,
                    node_id=f"{member.node_id}:self",
                )
                if member_kind == "property":
                    lines.append(f"{body_prefix}@property")
                elif member_kind == "classmethod":
                    lines.append(f"{body_prefix}@classmethod")
                lines.extend(
                    self._compile_callable(
                        def_name=def_name,
                        parameters=[self_parameter, *member.parameters],
                        body=member.body,
                        indent=body_indent,
                        label=f"{statement.python_name}.{def_name}",
                        span=member.span,
                        is_async=member.is_async,
                        decorators=member.decorators,
                    )
                )
                emitted_any = True
            if not emitted_any:
                lines.append(f"{body_prefix}pass")
            return lines
        if isinstance(statement, ir.IRIf):
            lines = [f"{prefix}if {self._compile_expression(statement.condition)}:"]
            lines.extend(self._compile_block(statement.then_body, indent + 4))
            if statement.otherwise_body:
                lines.append(f"{prefix}else:")
                lines.extend(self._compile_block(statement.otherwise_body, indent + 4))
            return lines
        if isinstance(statement, ir.IRRepeat):
            for_prefix = "async for" if statement.is_async else "for"
            lines = [
                f"{prefix}{for_prefix} {statement.item_name} in "
                f"{self._compile_expression(statement.collection)}:"
            ]
            lines.extend(self._compile_block(statement.body, indent + 4))
            return lines
        if isinstance(statement, ir.IRWhileLoop):
            lines = [
                f"{prefix}while {self._compile_expression(statement.condition)}:"
            ]
            lines.extend(self._compile_block(statement.body, indent + 4))
            return lines
        if isinstance(statement, ir.IRBreak):
            return [f"{prefix}break"]
        if isinstance(statement, ir.IRContinue):
            return [f"{prefix}continue"]
        if isinstance(statement, ir.IRTry):
            lines = [f"{prefix}try:"]
            lines.extend(self._compile_block(statement.try_body, indent + 4))
            if statement.handlers:
                for handler in statement.handlers:
                    if handler.type_expression is not None:
                        exception_type = self._compile_expression(
                            handler.type_expression
                        )
                        if handler.error_name:
                            lines.append(
                                f"{prefix}except {exception_type} as __ct_error:"
                            )
                            lines.append(
                                f"{prefix}    {handler.error_name} = _ct_error_text(__ct_error)"
                            )
                        else:
                            lines.append(f"{prefix}except {exception_type}:")
                    elif handler.error_name:
                        lines.append(f"{prefix}except Exception as __ct_error:")
                        lines.append(
                            f"{prefix}    {handler.error_name} = _ct_error_text(__ct_error)"
                        )
                    else:
                        lines.append(f"{prefix}except Exception:")
                    lines.extend(
                        self._compile_block(handler.body, indent + 4)
                    )
            else:
                if statement.error_name:
                    lines.append(f"{prefix}except Exception as __ct_error:")
                    lines.append(
                        f"{prefix}    {statement.error_name} = _ct_error_text(__ct_error)"
                    )
                else:
                    lines.append(f"{prefix}except Exception:")
                lines.extend(self._compile_block(statement.otherwise_body, indent + 4))
            return lines
        if isinstance(statement, ir.IRWith):
            with_prefix = "async with" if statement.is_async else "with"
            lines = [
                f"{prefix}{with_prefix} {self._compile_expression(statement.manager)} as "
                f"{statement.binding_name}:"
            ]
            lines.extend(self._compile_block(statement.body, indent + 4))
            return lines
        raise AssertionError(f"Unhandled IR statement: {statement!r}")

    def _compile_callable(
        self,
        *,
        def_name: str,
        parameters: list[ir.IRParameter],
        body: list[IRStatement],
        indent: int,
        label: str,
        span: SourceSpan,
        is_async: bool = False,
        decorators: list[ir.IRExpression] | None = None,
    ) -> list[str]:
        prefix = " " * indent
        saved_state = (self._byte_vars, self._current_function, self._returns_byte)
        self._byte_vars = {
            parameter.name for parameter in parameters
            if parameter.type_name == "byte"
        }
        self._current_function = label
        self._returns_byte = self._body_returns_byte(body)
        parameters_text = ", ".join(parameter.name for parameter in parameters)
        def_prefix = "async def" if is_async else "def"
        lines = []
        for decorator in decorators or []:
            lines.append(f"{prefix}@{self._compile_expression(decorator)}")
        lines.append(f"{prefix}{def_prefix} {def_name}({parameters_text}):")
        lines.append(f"{prefix}    try:")
        for parameter in parameters:
            if parameter.type_name == "byte":
                lines.append(
                    f"{prefix}        {parameter.name} = _ct_byte("
                    f"{parameter.name}, {parameter.name!r}, "
                    f"{label!r}, {parameter.span.line})"
                )
        for child in body:
            lines.extend(self._compile_statement(child, indent + 8))
        lines.append(f"{prefix}    except Exception as __ct_exc:")
        lines.append(
            f"{prefix}        if isinstance(__ct_exc, (StopIteration, StopAsyncIteration)):"
        )
        lines.append(f"{prefix}            raise")
        lines.append(
            f"{prefix}        if isinstance(__ct_exc, RuntimeError) and "
            f"str(__ct_exc).startswith(\"Scheda runtime error\"):"
        )
        lines.append(f"{prefix}            raise")
        lines.append(
            f"{prefix}        raise RuntimeError("
            f"f\"Scheda runtime error in {label} at line "
            f"{span.line}: {{__ct_exc}}\") from __ct_exc"
        )
        self._byte_vars, self._current_function, self._returns_byte = saved_state
        return lines

    def _compile_block(self, statements: list[IRStatement], indent: int) -> list[str]:
        if not statements:
            return [" " * indent + "pass"]
        lines: list[str] = []
        for statement in statements:
            lines.extend(self._compile_statement(statement, indent))
        return lines

    def _compile_expression(self, expression: IRExpression) -> str:
        if isinstance(expression, ir.IRString):
            return repr(expression.value)
        if isinstance(expression, ir.IRInteger):
            return str(expression.value)
        if isinstance(expression, ir.IRFloat):
            return repr(expression.value)
        if isinstance(expression, ir.IRBoolean):
            return "True" if expression.value else "False"
        if isinstance(expression, ir.IRReference):
            return expression.name
        if isinstance(expression, ir.IRFunctionReference):
            return expression.symbol_name
        if isinstance(expression, ir.IRCall):
            if expression.python_expression:
                rendered = self._compile_python_expression_template(expression)
                if self._should_wrap_interop_call(expression):
                    label = (
                        f"{expression.target_id} at line "
                        f"{expression.span.line}:{expression.span.column}"
                    )
                    return (
                        f"_scheda_interop_guard("
                        f"{repr(label)}, "
                        f"lambda: {rendered})"
                    )
                return rendered
            args = ", ".join(self._compile_expression(arg) for arg in expression.arguments)
            return f"{expression.symbol_name}({args})"
        if isinstance(expression, ir.IRAwait):
            return f"await ({self._compile_expression(expression.expression)})"
        if isinstance(expression, ir.IRYield):
            if expression.is_from:
                return f"yield from ({self._compile_expression(expression.expression)})"
            if expression.expression is None:
                return "yield"
            return f"yield ({self._compile_expression(expression.expression)})"
        if isinstance(expression, ir.IRBinary):
            left = self._compile_expression(expression.left)
            right = self._compile_expression(expression.right)
            return f"({left} {expression.operator} {right})"
        if isinstance(expression, ir.IRList):
            items = ", ".join(self._compile_expression(item) for item in expression.items)
            return f"[{items}]"
        if isinstance(expression, ir.IRMap):
            entries = ", ".join(
                f"{repr(key)}: {self._compile_expression(value)}"
                for key, value in expression.entries
            )
            return "{" + entries + "}"
        if isinstance(expression, ir.IRMapAccess):
            return (
                f"{self._compile_expression(expression.collection)}"
                f"[{repr(expression.key)}]"
            )
        if isinstance(expression, ir.IRPropertyAccess):
            return (
                f"{self._compile_expression(expression.collection)}"
                f".{expression.property_name}"
            )
        if isinstance(expression, ir.IRMethodCall):
            names = expression.argument_names or [None] * len(expression.arguments)
            pieces: list[str] = []
            for index, argument in enumerate(expression.arguments):
                rendered = self._compile_expression(argument)
                name = names[index] if index < len(names) else None
                pieces.append(f"{name}={rendered}" if name else rendered)
            args = ", ".join(pieces)
            return (
                f"{self._compile_expression(expression.collection)}"
                f".{expression.method_name}({args})"
            )
        raise AssertionError(f"Unhandled IR expression: {expression!r}")

    def _compile_python_expression_template(self, expression: ir.IRCall) -> str:
        rendered = expression.python_expression
        for index, argument in enumerate(expression.arguments):
            rendered = rendered.replace(
                f"{{arg{index}}}",
                self._compile_expression(argument),
            )
        total_params = len(expression.expected_parameter_types)
        provided = len(expression.arguments)
        missing = total_params - provided
        if missing > 0:
            trailing_defaults = expression.default_arguments[-missing:]
            for offset, default_value in enumerate(trailing_defaults):
                rendered = rendered.replace(
                    f"{{arg{provided + offset}}}",
                    default_value,
                )
        return rendered

    def _uses_error_text(self, statements: list[IRStatement]) -> bool:
        for statement in statements:
            if isinstance(statement, ir.IRTry):
                if statement.error_name:
                    return True
                if any(handler.error_name for handler in statement.handlers):
                    return True
                for child in [
                    *statement.try_body,
                    *statement.otherwise_body,
                    *[
                        child_statement
                        for handler in statement.handlers
                        for child_statement in handler.body
                    ],
                ]:
                    if self._uses_error_text([child]):
                        return True
            elif isinstance(statement, ir.IRIf):
                if self._uses_error_text(statement.then_body) or self._uses_error_text(
                    statement.otherwise_body
                ):
                    return True
            elif isinstance(statement, (ir.IRWhileLoop, ir.IRRepeat)):
                if self._uses_error_text(statement.body):
                    return True
            elif isinstance(statement, ir.IRWith):
                if self._uses_error_text(statement.body):
                    return True
            elif isinstance(statement, ir.IRFunction):
                if self._uses_error_text(statement.body):
                    return True
            elif isinstance(statement, ir.IRClass):
                class_functions = [
                    statement.constructor,
                    *statement.methods,
                    *statement.properties,
                    *statement.class_methods,
                ]
                if any(
                    function is not None and self._uses_error_text(function.body)
                    for function in class_functions
                ):
                    return True
        return False

    def _uses_interop_guard(self, statements: list[IRStatement]) -> bool:
        return any(self._statement_uses_interop_guard(statement) for statement in statements)

    def _statement_uses_interop_guard(self, statement: IRStatement) -> bool:
        if isinstance(statement, ir.IRAssign):
            return self._expression_uses_interop_guard(statement.expression)
        if isinstance(statement, ir.IRShow):
            if self._expression_uses_interop_guard(statement.expression):
                return True
            if statement.destination is not None:
                return self._expression_uses_interop_guard(statement.destination)
            return False
        if isinstance(statement, ir.IRCallStatement):
            return self._expression_uses_interop_guard(statement.expression)
        if isinstance(statement, ir.IRReturn):
            return self._expression_uses_interop_guard(statement.expression)
        if isinstance(statement, ir.IRFunction):
            if any(
                self._expression_uses_interop_guard(decorator)
                for decorator in statement.decorators
            ):
                return True
            return any(self._statement_uses_interop_guard(child) for child in statement.body)
        if isinstance(statement, ir.IRSetProperty):
            return (
                self._expression_uses_interop_guard(statement.target)
                or self._expression_uses_interop_guard(statement.expression)
            )
        if isinstance(statement, ir.IRBaseCall):
            return any(
                self._expression_uses_interop_guard(argument)
                for argument in statement.arguments
            )
        if isinstance(statement, ir.IRClass):
            if any(
                self._expression_uses_interop_guard(decorator)
                for decorator in statement.decorators
            ):
                return True
            if any(
                not isinstance(base, str)
                and self._expression_uses_interop_guard(base)
                for base in (statement.bases or (
                    [statement.base] if statement.base is not None
                    else ([statement.base_expression] if statement.base_expression is not None else [])
                ))
            ):
                return True
            if any(
                field.default is not None
                and self._expression_uses_interop_guard(field.default)
                for field in statement.fields
            ):
                return True
            for member in ([statement.constructor] if statement.constructor else []) + list(
                statement.methods
            ) + list(statement.properties) + list(statement.class_methods):
                if any(
                    self._expression_uses_interop_guard(decorator)
                    for decorator in member.decorators
                ):
                    return True
                if any(self._statement_uses_interop_guard(child) for child in member.body):
                    return True
            return False
        if isinstance(statement, ir.IRIf):
            if self._expression_uses_interop_guard(statement.condition):
                return True
            if any(self._statement_uses_interop_guard(child) for child in statement.then_body):
                return True
            return any(
                self._statement_uses_interop_guard(child)
                for child in statement.otherwise_body
            )
        if isinstance(statement, ir.IRRepeat):
            if self._expression_uses_interop_guard(statement.collection):
                return True
            return any(self._statement_uses_interop_guard(child) for child in statement.body)
        if isinstance(statement, ir.IRWhileLoop):
            if self._expression_uses_interop_guard(statement.condition):
                return True
            return any(self._statement_uses_interop_guard(child) for child in statement.body)
        if isinstance(statement, (ir.IRBreak, ir.IRContinue)):
            return False
        if isinstance(statement, ir.IRTry):
            if any(self._statement_uses_interop_guard(child) for child in statement.try_body):
                return True
            if statement.handlers:
                for handler in statement.handlers:
                    if (handler.type_expression is not None
                            and self._expression_uses_interop_guard(
                                handler.type_expression
                            )):
                        return True
                    if any(
                        self._statement_uses_interop_guard(child)
                        for child in handler.body
                    ):
                        return True
                return False
            return any(
                self._statement_uses_interop_guard(child)
                for child in statement.otherwise_body
            )
        if isinstance(statement, ir.IRWith):
            if self._expression_uses_interop_guard(statement.manager):
                return True
            return any(self._statement_uses_interop_guard(child) for child in statement.body)
        raise AssertionError(f"Unhandled IR statement: {statement!r}")

    def _expression_uses_interop_guard(self, expression: IRExpression) -> bool:
        if isinstance(expression, ir.IRCall):
            if self._should_wrap_interop_call(expression):
                return True
            return any(self._expression_uses_interop_guard(arg) for arg in expression.arguments)
        if isinstance(expression, ir.IRAwait):
            return self._expression_uses_interop_guard(expression.expression)
        if isinstance(expression, ir.IRYield):
            return (
                expression.expression is not None
                and self._expression_uses_interop_guard(expression.expression)
            )
        if isinstance(expression, ir.IRBinary):
            return (
                self._expression_uses_interop_guard(expression.left)
                or self._expression_uses_interop_guard(expression.right)
            )
        if isinstance(expression, ir.IRList):
            return any(self._expression_uses_interop_guard(item) for item in expression.items)
        if isinstance(expression, ir.IRMap):
            return any(
                self._expression_uses_interop_guard(item)
                for _, item in expression.entries
            )
        if isinstance(expression, ir.IRMapAccess):
            return self._expression_uses_interop_guard(expression.collection)
        if isinstance(expression, ir.IRPropertyAccess):
            return self._expression_uses_interop_guard(expression.collection)
        if isinstance(expression, ir.IRMethodCall):
            if self._expression_uses_interop_guard(expression.collection):
                return True
            return any(
                self._expression_uses_interop_guard(argument)
                for argument in expression.arguments
            )
        if isinstance(
            expression,
            (
                ir.IRString,
                ir.IRInteger,
                ir.IRFloat,
                ir.IRBoolean,
                ir.IRReference,
                ir.IRFunctionReference,
            ),
        ):
            return False
        raise AssertionError(f"Unhandled IR expression: {expression!r}")

    def _should_wrap_interop_call(self, expression: ir.IRCall) -> bool:
        return bool(
            expression.python_expression
            and ":" in expression.target_id
            and not expression.target_id.startswith("local:")
        )


def _count_ir_nodes(program: IRProgram) -> tuple[int, int, int]:
    statement_count = 0
    function_count = 0
    expression_count = 0

    def visit_statement(statement: IRStatement) -> None:
        nonlocal statement_count, function_count, expression_count
        statement_count += 1
        if isinstance(statement, ir.IRAssign):
            visit_expression(statement.expression)
            return
        if isinstance(statement, ir.IRShow):
            visit_expression(statement.expression)
            if statement.destination is not None:
                visit_expression(statement.destination)
            return
        if isinstance(statement, ir.IRCallStatement):
            visit_expression(statement.expression)
            return
        if isinstance(statement, ir.IRReturn):
            visit_expression(statement.expression)
            return
        if isinstance(statement, ir.IRFunction):
            function_count += 1
            for decorator in statement.decorators:
                visit_expression(decorator)
            for child in statement.body:
                visit_statement(child)
            return
        if isinstance(statement, ir.IRClass):
            if statement.base_expression is not None:
                visit_expression(statement.base_expression)
            for base in statement.bases:
                if not isinstance(base, str):
                    visit_expression(base)
            for decorator in statement.decorators:
                visit_expression(decorator)
            for field in statement.fields:
                if field.default is not None:
                    visit_expression(field.default)
            if statement.constructor is not None:
                visit_statement(statement.constructor)
            for method in [*statement.methods, *statement.properties, *statement.class_methods]:
                visit_statement(method)
            return
        if isinstance(statement, ir.IRBaseCall):
            for argument in statement.arguments:
                visit_expression(argument)
            return
        if isinstance(statement, ir.IRSetProperty):
            visit_expression(statement.target)
            visit_expression(statement.expression)
            return
        if isinstance(statement, ir.IRIf):
            visit_expression(statement.condition)
            for child in statement.then_body:
                visit_statement(child)
            for child in statement.otherwise_body:
                visit_statement(child)
            return
        if isinstance(statement, ir.IRRepeat):
            visit_expression(statement.collection)
            for child in statement.body:
                visit_statement(child)
            return
        if isinstance(statement, ir.IRWhileLoop):
            visit_expression(statement.condition)
            for child in statement.body:
                visit_statement(child)
            return
        if isinstance(statement, (ir.IRBreak, ir.IRContinue)):
            return
        if isinstance(statement, ir.IRTry):
            for child in statement.try_body:
                visit_statement(child)
            if statement.handlers:
                for handler in statement.handlers:
                    if handler.type_expression is not None:
                        visit_expression(handler.type_expression)
                    for child in handler.body:
                        visit_statement(child)
            else:
                for child in statement.otherwise_body:
                    visit_statement(child)
            return
        if isinstance(statement, ir.IRWith):
            visit_expression(statement.manager)
            for child in statement.body:
                visit_statement(child)
            return
        raise AssertionError(f"Unhandled IR statement: {statement!r}")

    def visit_expression(expression: IRExpression) -> None:
        nonlocal expression_count
        expression_count += 1
        if isinstance(expression, ir.IRCall):
            for argument in expression.arguments:
                visit_expression(argument)
            return
        if isinstance(expression, ir.IRBinary):
            visit_expression(expression.left)
            visit_expression(expression.right)
            return
        if isinstance(expression, ir.IRAwait):
            visit_expression(expression.expression)
            return
        if isinstance(expression, ir.IRYield):
            if expression.expression is not None:
                visit_expression(expression.expression)
            return
        if isinstance(expression, ir.IRList):
            for item in expression.items:
                visit_expression(item)
            return
        if isinstance(expression, ir.IRMap):
            for _, item in expression.entries:
                visit_expression(item)
            return
        if isinstance(expression, ir.IRMapAccess):
            visit_expression(expression.collection)
            return
        if isinstance(expression, ir.IRPropertyAccess):
            visit_expression(expression.collection)
            return
        if isinstance(expression, ir.IRMethodCall):
            visit_expression(expression.collection)
            for argument in expression.arguments:
                visit_expression(argument)
            return
        if isinstance(
            expression,
            (
                ir.IRString,
                ir.IRInteger,
                ir.IRFloat,
                ir.IRBoolean,
                ir.IRReference,
                ir.IRFunctionReference,
            ),
        ):
            return
        raise AssertionError(f"Unhandled IR expression: {expression!r}")

    for statement in program.statements:
        visit_statement(statement)

    return statement_count, function_count, expression_count


def _fingerprint_jsonable(payload: object) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _collect_warnings(program: nodes.Program, ir_program: IRProgram) -> list[ValidationWarning]:
    warnings: list[ValidationWarning] = []
    warnings.extend(_collect_unused_library_warnings(program, ir_program))
    warnings.extend(_collect_unused_variable_warnings(program))
    warnings.extend(_collect_unused_function_warnings(program))
    warnings.extend(_collect_unused_parameter_warnings(program))
    warnings.sort(
        key=lambda warning: (
            warning.span.line,
            warning.span.column,
            warning.span.length,
            warning.code,
            warning.selector,
        )
    )
    return warnings


def _collect_unused_library_warnings(
    program: nodes.Program,
    ir_program: IRProgram,
) -> list[ValidationWarning]:
    used_library_ids, uses_show = _collect_library_usage(ir_program)
    warnings: list[ValidationWarning] = []
    for using in program.usings:
        selector = using.name if using.version is None else f"{using.name}@{using.version}"
        library = resolve_library(using.name, using.version)
        if library is None:
            continue
        if library.name == "core":
            continue
        library_id = f"{library.namespace}@{library.version}"
        used = library_id in used_library_ids or (library.name == "io" and uses_show)
        if used:
            continue
        warnings.append(
            ValidationWarning(
                code="CTW1001",
                title="Unused library",
                message=(
                    f"The library `{selector}` is declared but no statement uses its contract."
                ),
                span=using.span,
                selector=selector,
            )
        )
    return warnings


def _collect_unused_variable_warnings(program: nodes.Program) -> list[ValidationWarning]:
    assigned: dict[str, SourceSpan] = {}
    for statement in program.statements:
        if isinstance(statement, nodes.SetStatement):
            assigned.setdefault(statement.name, statement.span)

    if not assigned:
        return []

    referenced: set[str] = set()
    for statement in program.statements:
        _collect_statement_references(statement, referenced)

    warnings: list[ValidationWarning] = []
    for name, span in assigned.items():
        if name in referenced:
            continue
        warnings.append(
            ValidationWarning(
                code="CTW1002",
                title="Unused variable",
                message=f"The variable `{name}` is set but never referenced.",
                span=span,
                selector=name,
            )
        )
    return warnings


def _collect_unused_function_warnings(program: nodes.Program) -> list[ValidationWarning]:
    declared: dict[str, SourceSpan] = {}
    for statement in program.statements:
        if isinstance(statement, nodes.FunctionDef):
            declared.setdefault(statement.name, statement.span)

    if not declared:
        return []

    called: set[str] = set()
    for statement in program.statements:
        _collect_called_functions(statement, called)

    warnings: list[ValidationWarning] = []
    for name, span in declared.items():
        if name in called:
            continue
        warnings.append(
            ValidationWarning(
                code="CTW1003",
                title="Unused function",
                message=f"The function `{name}` is defined but never called.",
                span=span,
                selector=name,
            )
        )
    return warnings


def _collect_unused_parameter_warnings(program: nodes.Program) -> list[ValidationWarning]:
    warnings: list[ValidationWarning] = []
    for statement in program.statements:
        if not isinstance(statement, nodes.FunctionDef):
            continue
        referenced: set[str] = set()
        for child in statement.body:
            _collect_statement_references(child, referenced)
        for expect in statement.expects:
            if expect.name in referenced:
                continue
            warnings.append(
                ValidationWarning(
                    code="CTW1004",
                    title="Unused function parameter",
                    message=(
                        f"The parameter `{expect.name}` in function `{statement.name}` "
                        "is never referenced."
                    ),
                    span=expect.span,
                    selector=f"{statement.name}.{expect.name}",
                )
            )
    return warnings


def _collect_statement_references(statement: nodes.Statement, referenced: set[str]) -> None:
    if isinstance(statement, nodes.SetStatement):
        _collect_expression_references(statement.expression, referenced)
        return
    if isinstance(statement, nodes.ShowStatement):
        _collect_expression_references(statement.expression, referenced)
        if statement.destination is not None:
            _collect_expression_references(statement.destination, referenced)
        return
    if isinstance(statement, nodes.CallStatement):
        _collect_expression_references(statement.expression, referenced)
        return
    if isinstance(statement, nodes.ReturnStatement):
        _collect_expression_references(statement.expression, referenced)
        return
    if isinstance(statement, nodes.FunctionDef):
        return
    if isinstance(statement, nodes.SetPropertyStatement):
        _collect_expression_references(statement.target, referenced)
        _collect_expression_references(statement.expression, referenced)
        return
    if isinstance(statement, nodes.ClassDef):
        for base in _class_def_bases(statement):
            if not isinstance(base, str):
                _collect_expression_references(base, referenced)
        for field in statement.fields:
            if field.default is not None:
                _collect_expression_references(field.default, referenced)
        members = ([statement.constructor] if statement.constructor else []) + list(
            statement.methods
        )
        for member in members:
            for child in member.body:
                _collect_statement_references(child, referenced)
        return
    if isinstance(statement, nodes.IfStatement):
        _collect_expression_references(statement.condition, referenced)
        for child in statement.then_body:
            _collect_statement_references(child, referenced)
        for child in statement.otherwise_body:
            _collect_statement_references(child, referenced)
        return
    if isinstance(statement, nodes.RepeatStatement):
        _collect_expression_references(statement.collection, referenced)
        for child in statement.body:
            _collect_statement_references(child, referenced)
        return
    if isinstance(statement, nodes.WhileStatement):
        _collect_expression_references(statement.condition, referenced)
        for child in statement.body:
            _collect_statement_references(child, referenced)
        return
    if isinstance(statement, (nodes.BreakStatement, nodes.ContinueStatement)):
        return
    if isinstance(statement, nodes.TryStatement):
        for child in statement.try_body:
            _collect_statement_references(child, referenced)
        if statement.handlers:
            for handler in statement.handlers:
                if handler.type_expression is not None:
                    _collect_expression_references(handler.type_expression, referenced)
                for child in handler.body:
                    _collect_statement_references(child, referenced)
        else:
            for child in statement.otherwise_body:
                _collect_statement_references(child, referenced)
        return
    if isinstance(statement, nodes.WithStatement):
        _collect_expression_references(statement.manager, referenced)
        for child in statement.body:
            _collect_statement_references(child, referenced)
        return
    raise AssertionError(f"Unhandled AST statement for warnings: {statement!r}")


def _collect_called_functions(statement: nodes.Statement, called: set[str]) -> None:
    if isinstance(statement, nodes.SetStatement):
        _collect_called_functions_in_expression(statement.expression, called)
        return
    if isinstance(statement, nodes.ShowStatement):
        _collect_called_functions_in_expression(statement.expression, called)
        if statement.destination is not None:
            _collect_called_functions_in_expression(statement.destination, called)
        return
    if isinstance(statement, nodes.CallStatement):
        _collect_called_functions_in_expression(statement.expression, called)
        return
    if isinstance(statement, nodes.ReturnStatement):
        _collect_called_functions_in_expression(statement.expression, called)
        return
    if isinstance(statement, nodes.FunctionDef):
        for child in statement.body:
            _collect_called_functions(child, called)
        return
    if isinstance(statement, nodes.SetPropertyStatement):
        _collect_called_functions_in_expression(statement.target, called)
        _collect_called_functions_in_expression(statement.expression, called)
        return
    if isinstance(statement, nodes.ClassDef):
        for base in _class_def_bases(statement):
            if not isinstance(base, str):
                _collect_called_functions_in_expression(base, called)
        for field in statement.fields:
            if field.default is not None:
                _collect_called_functions_in_expression(field.default, called)
        members = ([statement.constructor] if statement.constructor else []) + list(
            statement.methods
        )
        for member in members:
            for child in member.body:
                _collect_called_functions(child, called)
        return
    if isinstance(statement, nodes.IfStatement):
        _collect_called_functions_in_expression(statement.condition, called)
        for child in statement.then_body:
            _collect_called_functions(child, called)
        for child in statement.otherwise_body:
            _collect_called_functions(child, called)
        return
    if isinstance(statement, nodes.RepeatStatement):
        _collect_called_functions_in_expression(statement.collection, called)
        for child in statement.body:
            _collect_called_functions(child, called)
        return
    if isinstance(statement, nodes.WhileStatement):
        _collect_called_functions_in_expression(statement.condition, called)
        for child in statement.body:
            _collect_called_functions(child, called)
        return
    if isinstance(statement, (nodes.BreakStatement, nodes.ContinueStatement)):
        return
    if isinstance(statement, nodes.TryStatement):
        for child in statement.try_body:
            _collect_called_functions(child, called)
        if statement.handlers:
            for handler in statement.handlers:
                if handler.type_expression is not None:
                    _collect_called_functions_in_expression(
                        handler.type_expression, called
                    )
                for child in handler.body:
                    _collect_called_functions(child, called)
        else:
            for child in statement.otherwise_body:
                _collect_called_functions(child, called)
        return
    if isinstance(statement, nodes.WithStatement):
        _collect_called_functions_in_expression(statement.manager, called)
        for child in statement.body:
            _collect_called_functions(child, called)
        return
    raise AssertionError(f"Unhandled AST statement for function usage: {statement!r}")


def _collect_expression_references(expression: nodes.Expression, referenced: set[str]) -> None:
    if isinstance(expression, nodes.Identifier):
        referenced.add(expression.name)
        return
    if isinstance(expression, nodes.FunctionReference):
        return
    if isinstance(expression, nodes.BinaryExpression):
        _collect_expression_references(expression.left, referenced)
        _collect_expression_references(expression.right, referenced)
        return
    if isinstance(expression, nodes.ListLiteral):
        for item in expression.items:
            _collect_expression_references(item, referenced)
        return
    if isinstance(expression, nodes.MapLiteral):
        for _, item in expression.entries:
            _collect_expression_references(item, referenced)
        return
    if isinstance(expression, nodes.MapAccess):
        _collect_expression_references(expression.collection, referenced)
        return
    if isinstance(expression, nodes.PropertyAccess):
        _collect_expression_references(expression.collection, referenced)
        return
    if isinstance(expression, nodes.MethodCall):
        _collect_expression_references(expression.collection, referenced)
        for argument in expression.arguments:
            _collect_expression_references(argument, referenced)
        return
    if isinstance(expression, nodes.FunctionCall):
        for argument in expression.arguments:
            _collect_expression_references(argument, referenced)
        return
    if isinstance(
        expression,
        (
            nodes.StringLiteral,
            nodes.IntegerLiteral,
            nodes.FloatLiteral,
            nodes.BooleanLiteral,
        ),
    ):
        return
    raise AssertionError(f"Unhandled AST expression for warnings: {expression!r}")


def _collect_called_functions_in_expression(
    expression: nodes.Expression,
    called: set[str],
) -> None:
    if isinstance(expression, nodes.FunctionCall):
        called.add(expression.name)
        for argument in expression.arguments:
            _collect_called_functions_in_expression(argument, called)
        return
    if isinstance(expression, nodes.FunctionReference):
        called.add(expression.source_name)
        return
    if isinstance(expression, nodes.BinaryExpression):
        _collect_called_functions_in_expression(expression.left, called)
        _collect_called_functions_in_expression(expression.right, called)
        return
    if isinstance(expression, nodes.ListLiteral):
        for item in expression.items:
            _collect_called_functions_in_expression(item, called)
        return
    if isinstance(expression, nodes.MapLiteral):
        for _, item in expression.entries:
            _collect_called_functions_in_expression(item, called)
        return
    if isinstance(expression, nodes.MapAccess):
        _collect_called_functions_in_expression(expression.collection, called)
        return
    if isinstance(expression, nodes.PropertyAccess):
        _collect_called_functions_in_expression(expression.collection, called)
        return
    if isinstance(expression, nodes.MethodCall):
        _collect_called_functions_in_expression(expression.collection, called)
        for argument in expression.arguments:
            _collect_called_functions_in_expression(argument, called)
        return
    if isinstance(expression, nodes.Identifier):
        called.add(expression.name)
        return
    if isinstance(
        expression,
        (
            nodes.StringLiteral,
            nodes.IntegerLiteral,
            nodes.FloatLiteral,
            nodes.BooleanLiteral,
        ),
    ):
        return
    raise AssertionError(f"Unhandled AST expression for function usage: {expression!r}")


def _collect_library_usage(program: IRProgram) -> tuple[set[str], bool]:
    library_ids: set[str] = set()
    uses_show = False

    def visit_statement(statement: IRStatement) -> None:
        nonlocal uses_show
        if isinstance(statement, ir.IRAssign):
            visit_expression(statement.expression)
            return
        if isinstance(statement, ir.IRShow):
            uses_show = True
            visit_expression(statement.expression)
            if statement.destination is not None:
                visit_expression(statement.destination)
            return
        if isinstance(statement, ir.IRCallStatement):
            visit_expression(statement.expression)
            return
        if isinstance(statement, ir.IRReturn):
            visit_expression(statement.expression)
            return
        if isinstance(statement, ir.IRFunction):
            for decorator in statement.decorators:
                visit_expression(decorator)
            for child in statement.body:
                visit_statement(child)
            return
        if isinstance(statement, ir.IRClass):
            if statement.base_expression is not None:
                visit_expression(statement.base_expression)
            for base in statement.bases:
                if not isinstance(base, str):
                    visit_expression(base)
            for decorator in statement.decorators:
                visit_expression(decorator)
            for field in statement.fields:
                if field.default is not None:
                    visit_expression(field.default)
            if statement.constructor is not None:
                visit_statement(statement.constructor)
            for method in [*statement.methods, *statement.properties, *statement.class_methods]:
                visit_statement(method)
            return
        if isinstance(statement, ir.IRBaseCall):
            for argument in statement.arguments:
                visit_expression(argument)
            return
        if isinstance(statement, ir.IRSetProperty):
            visit_expression(statement.target)
            visit_expression(statement.expression)
            return
        if isinstance(statement, ir.IRIf):
            visit_expression(statement.condition)
            for child in statement.then_body:
                visit_statement(child)
            for child in statement.otherwise_body:
                visit_statement(child)
            return
        if isinstance(statement, ir.IRRepeat):
            visit_expression(statement.collection)
            for child in statement.body:
                visit_statement(child)
            return
        if isinstance(statement, ir.IRWhileLoop):
            visit_expression(statement.condition)
            for child in statement.body:
                visit_statement(child)
            return
        if isinstance(statement, (ir.IRBreak, ir.IRContinue)):
            return
        if isinstance(statement, ir.IRTry):
            for child in statement.try_body:
                visit_statement(child)
            if statement.handlers:
                for handler in statement.handlers:
                    if handler.type_expression is not None:
                        visit_expression(handler.type_expression)
                    for child in handler.body:
                        visit_statement(child)
            else:
                for child in statement.otherwise_body:
                    visit_statement(child)
            return
        if isinstance(statement, ir.IRWith):
            visit_expression(statement.manager)
            for child in statement.body:
                visit_statement(child)
            return
        raise AssertionError(f"Unhandled IR statement: {statement!r}")

    def visit_expression(expression: IRExpression) -> None:
        if isinstance(expression, ir.IRCall):
            if ":" in expression.target_id and not expression.target_id.startswith("local:"):
                library_ids.add(expression.target_id.split(":", 1)[0])
            for argument in expression.arguments:
                visit_expression(argument)
            return
        if isinstance(expression, ir.IRBinary):
            visit_expression(expression.left)
            visit_expression(expression.right)
            return
        if isinstance(expression, ir.IRAwait):
            visit_expression(expression.expression)
            return
        if isinstance(expression, ir.IRYield):
            if expression.expression is not None:
                visit_expression(expression.expression)
            return
        if isinstance(expression, ir.IRList):
            for item in expression.items:
                visit_expression(item)
            return
        if isinstance(expression, ir.IRMap):
            for _, item in expression.entries:
                visit_expression(item)
            return
        if isinstance(expression, ir.IRMapAccess):
            visit_expression(expression.collection)
            return
        if isinstance(expression, ir.IRPropertyAccess):
            visit_expression(expression.collection)
            return
        if isinstance(expression, ir.IRMethodCall):
            visit_expression(expression.collection)
            for argument in expression.arguments:
                visit_expression(argument)
            return
        if isinstance(
            expression,
            (
                ir.IRString,
                ir.IRInteger,
                ir.IRFloat,
                ir.IRBoolean,
                ir.IRReference,
                ir.IRFunctionReference,
            ),
        ):
            return
        raise AssertionError(f"Unhandled IR expression: {expression!r}")

    for statement in program.statements:
        visit_statement(statement)
    return library_ids, uses_show


def _is_console_destination_expression(expression: IRExpression) -> bool:
    if isinstance(expression, ir.IRReference):
        return expression.name in {"console", "terminal"}
    if isinstance(expression, ir.IRString):
        return expression.value in {"console", "terminal"}
    return False
