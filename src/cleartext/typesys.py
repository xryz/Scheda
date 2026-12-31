from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from cleartext import ast_nodes as nodes
from cleartext.errors import (
    ClearTextError,
    SourceSpan,
    duplicate_library_using,
    invalid_library_schema,
    type_error,
    unknown_function,
    unknown_library,
    unknown_type,
    unknown_variable,
)
from cleartext.libraries import (
    get_library_load_error,
    list_libraries,
    list_library_names,
    resolve_library,
)
from cleartext.libraries.contracts import LibraryContract

TypeName = Literal[
    "integer",
    "byte",
    "float",
    "number",
    "string",
    "path",
    "boolean",
    "object",
    "chart",
    "image",
    "audio_samples",
    "midi_file",
    "serial_command",
    "serial_device",
    "serial_capabilities",
    "serial_policy",
    "serial_policy_bundle",
    "serial_trust_profile",
    "serial_device_attestation",
    "serial_attestation_policy",
    "artifact_metadata",
    "dashboard_html",
    "unknown",
]
SUPPORTED_TYPE_NAMES = {
    "unknown",
    "integer",
    "byte",
    "float",
    "number",
    "string",
    "path",
    "boolean",
    "object",
    "chart",
    "image",
    "audio_samples",
    "midi_file",
    "serial_command",
    "serial_device",
    "serial_capabilities",
    "serial_policy",
    "serial_policy_bundle",
    "serial_trust_profile",
    "serial_device_attestation",
    "serial_attestation_policy",
    "artifact_metadata",
    "dashboard_html",
}
OBJECT_LIKE_TYPE_NAMES = {
    "object",
    "chart",
    "image",
    "audio_samples",
    "midi_file",
    "serial_command",
    "serial_device",
    "serial_capabilities",
    "serial_policy",
    "serial_policy_bundle",
    "serial_trust_profile",
    "serial_device_attestation",
    "serial_attestation_policy",
    "artifact_metadata",
}
STRING_LIKE_TYPE_NAMES = {"string", "path", "dashboard_html"}
ITERABLE_DECLARED_TYPE_RE = re.compile(r"iterable\[(.+)\]\Z")
_DECLARED_CLASS_NAMES: set[str] = set()
_DECLARED_CLASS_BASES: dict[str, tuple[str, ...]] = {}


@dataclass(frozen=True)
class FunctionSignature:
    name: str
    symbol_name: str
    parameter_names: list[str]
    parameter_types: list[str]
    required_parameter_count: int
    return_type: str
    accepts_any_arguments: bool = False
    capabilities: tuple[str, ...] = ()


@dataclass(frozen=True)
class TypeCheckResult:
    expression_types: dict[int, str]


def _collect_top_level_assigned_names(statements: list[nodes.Statement]) -> set[str]:
    names: set[str] = set()
    for statement in statements:
        if isinstance(statement, nodes.SetStatement):
            names.add(statement.name)
        elif isinstance(statement, nodes.IfStatement):
            names |= _collect_top_level_assigned_names(statement.then_body)
            names |= _collect_top_level_assigned_names(statement.otherwise_body)
        elif isinstance(statement, nodes.TryStatement):
            names |= _collect_top_level_assigned_names(statement.try_body)
            names |= _collect_top_level_assigned_names(statement.otherwise_body)
            for handler in statement.handlers:
                names |= _collect_top_level_assigned_names(handler.body)
        elif isinstance(statement, nodes.WithStatement):
            names |= _collect_top_level_assigned_names(statement.body)
        elif isinstance(statement, (nodes.RepeatStatement, nodes.WhileStatement)):
            names |= _collect_top_level_assigned_names(statement.body)
    return names


def _class_def_bases(class_def: nodes.ClassDef) -> list[object]:
    if class_def.bases:
        return list(class_def.bases)
    if class_def.base is not None:
        return [class_def.base]
    if class_def.base_expression is not None:
        return [class_def.base_expression]
    return []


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


def _collect_function_local_names(statements: list[nodes.Statement]) -> set[str]:
    names: set[str] = set()
    for statement in statements:
        if isinstance(statement, nodes.SetStatement):
            names.add(statement.name)
        elif isinstance(statement, (nodes.FunctionDef, nodes.ClassDef)):
            names.add(statement.name)
        elif isinstance(statement, nodes.RepeatStatement):
            names.add(statement.item_name)
            names.update(_collect_function_local_names(statement.body))
        elif isinstance(statement, nodes.WhileStatement):
            names.update(_collect_function_local_names(statement.body))
        elif isinstance(statement, nodes.IfStatement):
            names.update(_collect_function_local_names(statement.then_body))
            names.update(_collect_function_local_names(statement.otherwise_body))
        elif isinstance(statement, nodes.TryStatement):
            if statement.error_name:
                names.add(statement.error_name)
            names.update(_collect_function_local_names(statement.try_body))
            names.update(_collect_function_local_names(statement.otherwise_body))
            for handler in statement.handlers:
                if handler.error_name:
                    names.add(handler.error_name)
                names.update(_collect_function_local_names(handler.body))
        elif isinstance(statement, nodes.WithStatement):
            if statement.binding_name:
                names.add(statement.binding_name)
            names.update(_collect_function_local_names(statement.body))
    return names



@dataclass
class TypeChecker:
    program: nodes.Program
    strict_needs: bool = False

    def check(self) -> TypeCheckResult:
        self._expression_types: dict[int, str] = {}
        self._current_capabilities: set[str] = set()
        self._current_function_name: str | None = None
        self._check_exports()
        library_contracts = self._check_libraries()
        env: dict[str, str] = {}
        self._local_function_names = {
            statement.name
            for statement in self.program.statements
            if isinstance(statement, nodes.FunctionDef)
        }
        _DECLARED_CLASS_NAMES.clear()
        _DECLARED_CLASS_BASES.clear()
        self._top_level_value_names = _collect_top_level_assigned_names(self.program.statements)
        self._class_defs: dict[str, nodes.ClassDef] = {}
        self._class_fields: dict[str, dict[str, str]] = {}
        self._class_methods: dict[str, dict[str, FunctionSignature]] = {}
        self._class_constructors: dict[str, FunctionSignature] = {}
        seen_class_names: set[str] = set()
        for statement in _collect_module_class_defs(self.program.statements):
            if statement.name in SUPPORTED_TYPE_NAMES:
                raise type_error(
                    f"Class name `{statement.name}` collides with a built-in type.",
                    statement.span,
                )
            if statement.name in self._local_function_names:
                raise type_error(
                    f"Class name `{statement.name}` collides with a function name.",
                    statement.span,
                )
            if statement.name in seen_class_names:
                raise type_error(
                    f"Duplicate class `{statement.name}`.",
                    statement.span,
                )
            seen_class_names.add(statement.name)
            self._class_defs[statement.name] = statement
        _DECLARED_CLASS_NAMES.update(self._class_defs)
        for class_name, class_def in self._class_defs.items():
            base_entries = list(class_def.bases) if class_def.bases else (
                [class_def.base] if class_def.base is not None
                else ([class_def.base_expression] if class_def.base_expression is not None else [])
            )
            base_names = [entry for entry in base_entries if isinstance(entry, str)]
            base_expressions = [entry for entry in base_entries if not isinstance(entry, str)]
            for base_name in base_names:
                if base_name == class_name:
                    raise type_error(
                        f"Class `{class_name}` cannot inherit from itself.",
                        class_def.span,
                    )
                if base_name not in self._class_defs:
                    raise type_error(
                        f"Unknown base class `{base_name}` for `{class_name}`.",
                        class_def.span,
                    )
                if base_name not in _DECLARED_CLASS_BASES:
                    raise type_error(
                        f"Base class `{base_name}` must be declared before `{class_name}`.",
                        class_def.span,
                    )
            _DECLARED_CLASS_BASES[class_name] = tuple(base_names)
            inherited_fields: dict[str, str] = {}
            for base_name in base_names:
                for inherited_name, inherited_type in self._class_fields[base_name].items():
                    inherited_fields.setdefault(inherited_name, inherited_type)
            field_types: dict[str, str] = {}
            for field in class_def.fields:
                self._validate_declared_type(field.type_name, field.span)
                if field.name in field_types:
                    raise type_error(
                        f"Duplicate field `{field.name}` in class `{class_name}`.",
                        field.span,
                    )
                if field.name in inherited_fields:
                    if not field.override:
                        owner_base = next(
                            (base_name for base_name in base_names
                             if field.name in self._class_fields[base_name]),
                            base_names[0] if base_names else None,
                        )
                        raise type_error(
                            f"Field `{field.name}` in class `{class_name}` is already "
                            f"declared in base class `{owner_base}`.",
                            field.span,
                        )
                elif field.override:
                    raise type_error(
                        f"Field `{field.name}` in class `{class_name}` cannot override a field absent from its base classes.",
                        field.span,
                    )
                field_types[field.name] = field.type_name
            merged_fields = {**inherited_fields, **field_types}
            self._class_fields[class_name] = merged_fields
            constructor = class_def.constructor
            if constructor is not None:
                constructor_expects = constructor.expects
                for expect in constructor_expects:
                    self._validate_declared_type(expect.type_name, expect.span)
                self._class_constructors[class_name] = FunctionSignature(
                    name=class_name,
                    symbol_name=class_def.python_name,
                    parameter_names=[expect.name for expect in constructor_expects],
                    parameter_types=[expect.type_name for expect in constructor_expects],
                    required_parameter_count=len(constructor_expects),
                    return_type=class_name,
                )
            elif base_names:
                base_constructor = self._class_constructors[base_names[0]]
                self._class_constructors[class_name] = FunctionSignature(
                    name=class_name,
                    symbol_name=class_def.python_name,
                    parameter_names=list(base_constructor.parameter_names),
                    parameter_types=list(base_constructor.parameter_types),
                    required_parameter_count=base_constructor.required_parameter_count,
                    return_type=class_name,
                )
            elif base_expressions:
                self._class_constructors[class_name] = FunctionSignature(
                    name=class_name,
                    symbol_name=class_def.python_name,
                    parameter_names=[],
                    parameter_types=[],
                    required_parameter_count=0,
                    return_type=class_name,
                    accepts_any_arguments=True,
                )
            else:
                self._class_constructors[class_name] = FunctionSignature(
                    name=class_name,
                    symbol_name=class_def.python_name,
                    parameter_names=[],
                    parameter_types=[],
                    required_parameter_count=0,
                    return_type=class_name,
                )
            inherited_methods: dict[str, FunctionSignature] = {}
            inherited_method_base: dict[str, str] = {}
            for base_name in base_names:
                for inherited_name, inherited_signature in self._class_methods[base_name].items():
                    if inherited_name not in inherited_methods:
                        inherited_methods[inherited_name] = inherited_signature
                        inherited_method_base[inherited_name] = base_name
            methods: dict[str, FunctionSignature] = {}
            for method in [*class_def.methods, *class_def.class_methods]:
                if method.name in methods:
                    raise type_error(
                        f"Duplicate method `{method.name}` in class `{class_name}`.",
                        method.span,
                    )
                if method.name in merged_fields:
                    raise type_error(
                        f"Method `{method.name}` collides with a field in class `{class_name}`.",
                        method.span,
                    )
                for expect in method.expects:
                    self._validate_declared_type(expect.type_name, expect.span)
                method_types = [expect.type_name for expect in method.expects]
                inherited_method = inherited_methods.get(method.name)
                if (inherited_method is not None
                        and list(inherited_method.parameter_types) != method_types):
                    inherited_owner = inherited_method_base.get(
                        method.name, base_names[0] if base_names else base_name
                    )
                    raise type_error(
                        f"Method `{method.name}` in class `{class_name}` must match "
                        f"the signature of `{inherited_owner}.{method.name}`.",
                        method.span,
                    )
                methods[method.name] = FunctionSignature(
                    name=method.name,
                    symbol_name=method.python_name,
                    parameter_names=[expect.name for expect in method.expects],
                    parameter_types=method_types,
                    required_parameter_count=len(method.expects),
                    return_type="unknown",
                )
            self._class_methods[class_name] = {**inherited_methods, **methods}
            property_names: set[str] = set()
            merged_property_fields = dict(merged_fields)
            for property_member in class_def.properties:
                if property_member.name in property_names:
                    raise type_error(
                        f"Duplicate property `{property_member.name}` in class `{class_name}`.",
                        property_member.span,
                    )
                if property_member.name in self._class_methods[class_name]:
                    raise type_error(
                        f"Property `{property_member.name}` collides with a method in class `{class_name}`.",
                        property_member.span,
                    )
                property_names.add(property_member.name)
                merged_property_fields.setdefault(property_member.name, "unknown")
            self._class_fields[class_name] = merged_property_fields
        functions = self._initial_function_signatures(library_contracts)
        for statement in self.program.statements:
            if isinstance(statement, nodes.FunctionDef):
                functions[statement.name] = FunctionSignature(
                    name=statement.name,
                    symbol_name=statement.python_name,
                    parameter_names=[expect.name for expect in statement.expects],
                    parameter_types=[expect.type_name for expect in statement.expects],
                    required_parameter_count=len(statement.expects),
                    return_type="unknown",
                )
        for class_name, constructor_signature in self._class_constructors.items():
            functions[class_name] = constructor_signature
        for statement in self.program.statements:
            self._check_statement(statement, env, functions, set(library_contracts.keys()))
        return TypeCheckResult(expression_types=dict(self._expression_types))

    def _check_exports(self) -> None:
        if not self.program.exports:
            return
        local_functions = {
            statement.name: statement
            for statement in self.program.statements
            if isinstance(statement, nodes.FunctionDef)
        }
        local_classes = {
            statement.name: statement
            for statement in self.program.statements
            if isinstance(statement, nodes.ClassDef)
        }
        local_values = {
            statement.name: statement
            for statement in self.program.statements
            if isinstance(statement, nodes.SetStatement)
        }
        seen: set[str] = set()
        for export in self.program.exports:
            if export.function_name in seen:
                raise type_error(
                    f"Duplicate export for `{export.function_name}`.",
                    export.span,
                )
            seen.add(export.function_name)
            export_kind = getattr(export, "kind", "function")
            if export_kind == "class":
                if export.function_name not in local_classes:
                    raise type_error(
                        f"Unknown exported class `{export.function_name}`.",
                        export.span,
                    )
                continue
            if export_kind == "value":
                if export.function_name not in local_values:
                    raise type_error(
                        f"Unknown exported value `{export.function_name}`.",
                        export.span,
                    )
                continue
            if export.function_name not in local_functions:
                raise unknown_function(export.function_name, export.span)

    def _check_libraries(self) -> dict[str, LibraryContract]:
        loaded: dict[str, LibraryContract] = {}
        available = _format_available_libraries()
        used_ids: set[str] = set()
        for using in self.program.usings:
            selector = _format_using_selector(using.name, using.version)
            load_error = get_library_load_error(using.name)
            if load_error is not None:
                schema_name = getattr(getattr(load_error, "schema_path", None), "name", "unknown")
                raise invalid_library_schema(
                    selector,
                    f"{load_error.message} (schema: {schema_name})",
                    using.span,
                )
            library = resolve_library(using.name, using.version)
            if library is None:
                raise unknown_library(selector, using.span, available)
            library_id = f"{library.namespace}@{library.version}"
            if library_id in used_ids:
                raise duplicate_library_using(selector, using.span)
            loaded[using.name] = library
            used_ids.add(library_id)
        return loaded

    def _initial_function_signatures(
        self,
        library_contracts: dict[str, LibraryContract],
    ) -> dict[str, FunctionSignature]:
        signatures: dict[str, FunctionSignature] = {}
        for library in library_contracts.values():
            for function in library.functions:
                signature = FunctionSignature(
                    name=function.source_name,
                    symbol_name=function.symbol_name,
                    parameter_names=list(function.parameter_names),
                    parameter_types=list(function.parameter_types),
                    required_parameter_count=function.required_parameter_count,
                    return_type=function.return_type,
                    capabilities=function.capabilities,
                )
                signatures[function.source_name] = signature
                for alias in function.aliases:
                    signatures[alias] = signature
        return signatures

    def _check_statement(
        self,
        statement: nodes.Statement,
        env: dict[str, str],
        functions: dict[str, FunctionSignature],
        loaded_libraries: set[str],
    ) -> str | None:
        if isinstance(statement, nodes.SetStatement):
            if env.get(statement.name) == "byte":
                actual = self._check_expression(statement.expression, env, functions)
                self._ensure_assignable("byte", actual, statement.expression.span)
                return None
            env[statement.name] = self._check_expression(statement.expression, env, functions)
            return None
        if isinstance(statement, nodes.SetPropertyStatement):
            target_type = self._check_expression(statement.target, env, functions)
            value_type = self._check_expression(statement.expression, env, functions)
            expected_type = target_type
            if target_type in self._class_fields:
                field_type = self._class_fields[target_type].get(statement.property_name)
                if field_type is None:
                    dynamic_class = self._class_defs.get(target_type)
                    if (statement.property_name.startswith("_")
                            or (dynamic_class is not None
                                and any(not isinstance(entry, str)
                                        for entry in _class_def_bases(dynamic_class)))):
                        expected_type = "unknown"
                    else:
                        raise type_error(
                            f"`{target_type}` has no field `{statement.property_name}`.",
                            statement.span,
                        )
                else:
                    expected_type = field_type
            elif (target_type not in OBJECT_LIKE_TYPE_NAMES | {"unknown"}
                    and target_type in {
                        "integer", "number", "float", "string", "boolean",
                        "nil", "bytes", "bytearray", "path",
                    }
                    and not (target_type == "integer" and statement.property_name == "text")):
                raise type_error(
                    "Property assignment requires an object value.",
                    statement.span,
                )
            else:
                expected_type = "unknown"
            self._ensure_assignable(expected_type, value_type, statement.expression.span)
            return None
        if isinstance(statement, nodes.ShowStatement):
            if "io" not in loaded_libraries:
                raise type_error("`Show` requires `using io.`.", statement.span)
            self._check_expression(statement.expression, env, functions)
            if statement.destination is not None:
                self._check_expression(statement.destination, env, functions)
            return None
        if isinstance(statement, nodes.CallStatement):
            self._check_expression(statement.expression, env, functions)
            return None
        if isinstance(statement, nodes.BaseCallStatement):
            base_names = list(getattr(self, "_current_class_bases", []) or [])
            if not base_names:
                if getattr(self, "_current_class_has_dynamic_base", False):
                    for argument in statement.arguments:
                        self._check_expression(argument, env, functions)
                    return None
                current_class_name = getattr(self, "_current_class_name", None)
                used_as_base = current_class_name is not None and any(
                    current_class_name in [
                        *[entry for entry in cd.bases if isinstance(entry, str)],
                        *([cd.base] if isinstance(cd.base, str) else []),
                    ]
                    for other_name, cd in self._class_defs.items()
                    if other_name != current_class_name
                )
                if used_as_base:
                    for argument in statement.arguments:
                        self._check_expression(argument, env, functions)
                    return None
                raise type_error(
                    "Base class calls require a class with a base class.",
                    statement.span,
                )
            base_name = base_names[0]
            if statement.method_name is None:
                signature = self._class_constructors[base_name]
            else:
                signature = next(
                    (self._class_methods[candidate].get(statement.method_name)
                     for candidate in base_names
                     if statement.method_name in self._class_methods[candidate]),
                    None,
                )
                if signature is None:
                    raise type_error(
                        f"`{base_name}` has no method `{statement.method_name}`.",
                        statement.span,
                    )
            expected_types = list(signature.parameter_types)
            if len(statement.arguments) != len(expected_types):
                raise type_error(
                    f"`{base_name}` expects {len(expected_types)} argument(s), "
                    f"but got {len(statement.arguments)}.",
                    statement.span,
                )
            for expected_type, argument in zip(expected_types, statement.arguments):
                actual_type = self._check_expression(argument, env, functions)
                self._ensure_assignable(expected_type, actual_type, argument.span)
            return None
        if isinstance(statement, nodes.ClassDef):
            class_entries = list(statement.bases) if statement.bases else (
                [statement.base] if statement.base is not None
                else ([statement.base_expression] if statement.base_expression is not None else [])
            )
            for base_entry in class_entries:
                if not isinstance(base_entry, str):
                    self._check_expression(base_entry, env, functions)
            previous_base = getattr(self, "_current_class_bases", None)
            previous_name = getattr(self, "_current_class_name", None)
            previous_dynamic_base = getattr(self, "_current_class_has_dynamic_base", False)
            self._current_class_name = statement.name
            self._current_class_bases = [
                entry for entry in class_entries if isinstance(entry, str)
            ]
            self._current_class_has_dynamic_base = any(
                not isinstance(entry, str) for entry in class_entries
            )
            if statement.name not in functions:
                constructor_member = statement.constructor
                constructor_expects = (
                    constructor_member.expects if constructor_member is not None else []
                )
                functions[statement.name] = FunctionSignature(
                    name=statement.name,
                    symbol_name=statement.python_name,
                    parameter_names=[expect.name for expect in constructor_expects],
                    parameter_types=[expect.type_name for expect in constructor_expects],
                    required_parameter_count=len(constructor_expects),
                    return_type=statement.name,
                )
            class_method_names = {
                member.name
                for member in [
                    *statement.methods,
                    *statement.class_methods,
                    *statement.properties,
                ]
            }
            previous_class_method_env = {
                name: env.get(name) for name in class_method_names
            }
            for method_name in class_method_names:
                env[method_name] = "object"
            for field in statement.fields:
                if field.default is not None:
                    default_type = self._check_expression(field.default, env, functions)
                    self._ensure_assignable(field.type_name, default_type, field.default.span)
            previous_local_fields = self._class_fields.get(statement.name)
            if previous_local_fields is None:
                local_field_map: dict[str, str] = {}
                for base_entry in class_entries:
                    if isinstance(base_entry, str):
                        local_field_map.update(self._class_fields.get(base_entry, {}))
                for field in statement.fields:
                    local_field_map[field.name] = field.type_name
                self._class_fields[statement.name] = local_field_map
            try:
                if statement.constructor is not None:
                    self._check_class_member(
                        statement,
                        statement.constructor,
                        env,
                        functions,
                        loaded_libraries,
                        is_constructor=True,
                    )
                for method in statement.methods:
                    self._check_class_member(
                        statement,
                        method,
                        env,
                        functions,
                        loaded_libraries,
                        is_constructor=False,
                    )
                for property_member in statement.properties:
                    for decorator in property_member.decorators:
                        self._check_expression(decorator, env, functions)
                    property_env = dict(env)
                    property_env["self"] = statement.name
                    for top_name in self._top_level_value_names:
                        property_env.setdefault(top_name, "unknown")
                    for local_name in _collect_function_local_names(property_member.body):
                        property_env.setdefault(local_name, "unknown")
                    previous_capabilities = self._current_capabilities
                    previous_function_name = self._current_function_name
                    self._current_capabilities = set(property_member.capabilities)
                    self._current_function_name = property_member.name
                    try:
                        for property_statement in property_member.body:
                            self._check_statement(
                                property_statement,
                                property_env,
                                functions,
                                loaded_libraries,
                            )
                    finally:
                        self._current_capabilities = previous_capabilities
                        self._current_function_name = previous_function_name
                for class_method in statement.class_methods:
                    for decorator in class_method.decorators:
                        self._check_expression(decorator, env, functions)
                    class_method_env = dict(env)
                    class_method_env["self"] = statement.name
                    class_method_env["cls"] = "unknown"
                    for top_name in self._top_level_value_names:
                        class_method_env.setdefault(top_name, "unknown")
                    for expect in class_method.expects:
                        class_method_env[expect.name] = expect.type_name
                    for local_name in _collect_function_local_names(class_method.body):
                        class_method_env.setdefault(local_name, "unknown")
                    previous_capabilities = self._current_capabilities
                    previous_function_name = self._current_function_name
                    self._current_capabilities = set(class_method.capabilities)
                    self._current_function_name = class_method.name
                    try:
                        for class_method_statement in class_method.body:
                            self._check_statement(
                                class_method_statement,
                                class_method_env,
                                functions,
                                loaded_libraries,
                            )
                    finally:
                        self._current_capabilities = previous_capabilities
                        self._current_function_name = previous_function_name
            finally:
                self._current_class_bases = previous_base
                self._current_class_name = previous_name
                self._current_class_has_dynamic_base = previous_dynamic_base
                if previous_local_fields is None:
                    self._class_fields.pop(statement.name, None)
                for method_name, previous_value in previous_class_method_env.items():
                    if previous_value is None:
                        env.pop(method_name, None)
                    else:
                        env[method_name] = previous_value
            return None
        if isinstance(statement, nodes.FunctionDef):
            for decorator in statement.decorators:
                self._check_expression(decorator, env, functions)
            for expect in statement.expects:
                self._validate_declared_type(expect.type_name, expect.span)
            local_env = dict(env)
            local_env.update({expect.name: expect.type_name for expect in statement.expects})
            for top_name in self._top_level_value_names:
                local_env.setdefault(top_name, "unknown")
            functions[statement.name] = FunctionSignature(
                name=statement.name,
                symbol_name=statement.python_name,
                parameter_names=[expect.name for expect in statement.expects],
                parameter_types=[expect.type_name for expect in statement.expects],
                required_parameter_count=len(statement.expects),
                return_type="unknown",
            )
            self._local_function_names.add(statement.name)
            for local_name in _collect_function_local_names(statement.body):
                local_env.setdefault(local_name, "unknown")
            for nested_statement in statement.body:
                if (isinstance(nested_statement, nodes.FunctionDef)
                        and nested_statement.name not in functions):
                    nested_expects = nested_statement.expects
                    functions[nested_statement.name] = FunctionSignature(
                        name=nested_statement.name,
                        symbol_name=nested_statement.python_name,
                        parameter_names=[expect.name for expect in nested_expects],
                        parameter_types=[expect.type_name for expect in nested_expects],
                        required_parameter_count=len(nested_expects),
                        return_type="unknown",
                    )
            return_types: list[str] = []
            previous_capabilities = self._current_capabilities
            previous_function_name = self._current_function_name
            self._current_capabilities = set(statement.capabilities)
            self._current_function_name = statement.name
            try:
                for body_statement in statement.body:
                    current_return = self._check_statement(
                        body_statement,
                        local_env,
                        functions,
                        loaded_libraries,
                    )
                    if current_return is not None:
                        return_types.append(current_return)
            finally:
                self._current_capabilities = previous_capabilities
                self._current_function_name = previous_function_name
            return_type = self._resolve_return_type(return_types, statement.span)
            functions[statement.name] = FunctionSignature(
                name=statement.name,
                symbol_name=statement.python_name,
                parameter_names=[expect.name for expect in statement.expects],
                parameter_types=[expect.type_name for expect in statement.expects],
                required_parameter_count=len(statement.expects),
                return_type=return_type,
            )
            self._local_function_names.add(statement.name)
            return None
        if isinstance(statement, nodes.ReturnStatement):
            return self._check_expression(statement.expression, env, functions)
        if isinstance(statement, nodes.IfStatement):
            condition_type = self._check_expression(statement.condition, env, functions)
            if condition_type != "boolean":
                raise type_error(
                    "`If` conditions must be boolean expressions.",
                    statement.condition.span,
                )
            then_env = env.copy()
            then_return_types: list[str] = []
            for child in statement.then_body:
                current_return = self._check_statement(
                    child,
                    then_env,
                    functions,
                    loaded_libraries,
                )
                if current_return is not None:
                    then_return_types.append(current_return)
            otherwise_env = env.copy()
            otherwise_return_types: list[str] = []
            for child in statement.otherwise_body:
                current_return = self._check_statement(
                    child,
                    otherwise_env,
                    functions,
                    loaded_libraries,
                )
                if current_return is not None:
                    otherwise_return_types.append(current_return)
            self._merge_branch_envs(env, [then_env, otherwise_env])
            return self._merge_optional_return_types(
                then_return_types,
                otherwise_return_types,
                statement.span,
            )
        if isinstance(statement, nodes.RepeatStatement):
            collection_type = self._check_expression(statement.collection, env, functions)
            if (not statement.is_async
                    and collection_type not in {
                        "unknown", "object", "string", "set", "map", "list", "tuple",
                        "bytes", "bytearray",
                    }
                    and collection_type not in _DECLARED_CLASS_NAMES
                    and not _is_iterable(collection_type)):
                raise type_error(
                    "`Repeat` requires a loop source with an explicit iterable contract.",
                    statement.collection.span,
                )
            loop_env = env.copy()
            loop_env[statement.item_name] = (
                "unknown" if statement.is_async
                else (
                    "string" if collection_type == "string"
                    else (_iterable_item_type(collection_type) or "unknown")
                )
            )
            return_types: list[str] = []
            for child in statement.body:
                current_return = self._check_statement(
                    child,
                    loop_env,
                    functions,
                    loaded_libraries,
                )
                if current_return is not None:
                    return_types.append(current_return)
            self._merge_branch_envs(env, [loop_env], exclude={statement.item_name})
            if not return_types:
                return None
            return self._resolve_return_type(return_types, statement.span)
        if isinstance(statement, nodes.WhileStatement):
            condition_type = self._check_expression(statement.condition, env, functions)
            if condition_type != "boolean":
                raise type_error(
                    "`Repeat while` conditions must be boolean expressions.",
                    statement.condition.span,
                )
            loop_env = env.copy()
            return_types: list[str] = []
            for child in statement.body:
                current_return = self._check_statement(
                    child,
                    loop_env,
                    functions,
                    loaded_libraries,
                )
                if current_return is not None:
                    return_types.append(current_return)
            self._merge_branch_envs(env, [loop_env])
            if not return_types:
                return None
            return self._resolve_return_type(return_types, statement.span)
        if isinstance(statement, (nodes.BreakStatement, nodes.ContinueStatement)):
            return None
        if isinstance(statement, nodes.TryStatement):
            try_env = env.copy()
            try_return_types: list[str] = []
            for child in statement.try_body:
                current_return = self._check_statement(
                    child,
                    try_env,
                    functions,
                    loaded_libraries,
                )
                if current_return is not None:
                    try_return_types.append(current_return)
            handler_entries = (
                [
                    (handler.type_expression, handler.error_name, handler.body)
                    for handler in statement.handlers
                ]
                if statement.handlers
                else [(None, statement.error_name, statement.otherwise_body)]
            )
            branch_envs = [try_env]
            all_return_types = list(try_return_types)
            exclude: set[str] = set()
            for type_expression, error_name, handler_body in handler_entries:
                if type_expression is not None:
                    self._check_expression(type_expression, env, functions)
                handler_env = env.copy()
                if error_name is not None:
                    handler_env[error_name] = "object"
                    exclude.add(error_name)
                for child in handler_body:
                    current_return = self._check_statement(
                        child,
                        handler_env,
                        functions,
                        loaded_libraries,
                    )
                    if current_return is not None:
                        all_return_types.append(current_return)
                branch_envs.append(handler_env)
            self._merge_branch_envs(env, branch_envs, exclude=exclude)
            try:
                return self._merge_optional_return_types(
                    all_return_types,
                    [],
                    statement.span,
                )
            except ClearTextError:
                return "unknown"
        if isinstance(statement, nodes.WithStatement):
            manager_type = self._check_expression(statement.manager, env, functions)
            dynamic_context_class = False
            if manager_type in self._class_defs:
                manager_class = self._class_defs.get(manager_type)
                if manager_class is not None:
                    dynamic_context_class = any(
                        not isinstance(entry, str) for entry in _class_def_bases(manager_class)
                    )
            if (not statement.is_async
                    and manager_type not in OBJECT_LIKE_TYPE_NAMES | {"unknown"}
                    and manager_type in {
                        "integer", "number", "float", "string", "boolean",
                        "nil", "bytes", "bytearray", "path",
                    }
                    and not dynamic_context_class):
                raise type_error(
                    "`With` requires an object context manager value.",
                    statement.manager.span,
                )
            with_env = env.copy()
            with_env[statement.binding_name] = "unknown"
            return_types: list[str] = []
            for child in statement.body:
                current_return = self._check_statement(
                    child,
                    with_env,
                    functions,
                    loaded_libraries,
                )
                if current_return is not None:
                    return_types.append(current_return)
            self._merge_branch_envs(env, [with_env], exclude={statement.binding_name})
            if not return_types:
                return None
            return self._resolve_return_type(return_types, statement.span)
        raise AssertionError(f"Unhandled statement: {statement!r}")

    def _check_class_member(
        self,
        class_def: nodes.ClassDef,
        member: nodes.FunctionDef,
        env: dict[str, str],
        functions: dict[str, FunctionSignature],
        loaded_libraries: set[str],
        *,
        is_constructor: bool,
    ) -> None:
        for decorator in member.decorators:
            self._check_expression(decorator, env, functions)
        local_env = dict(env)
        local_env["self"] = class_def.name
        for top_name in self._top_level_value_names:
            local_env.setdefault(top_name, "unknown")
        for expect in member.expects:
            local_env[expect.name] = expect.type_name
        for local_name in _collect_function_local_names(member.body):
            local_env.setdefault(local_name, "unknown")
        return_types: list[str] = []
        previous_capabilities = self._current_capabilities
        previous_function_name = self._current_function_name
        self._current_capabilities = set(member.capabilities)
        self._current_function_name = member.name
        try:
            for body_statement in member.body:
                current_return = self._check_statement(
                    body_statement,
                    local_env,
                    functions,
                    loaded_libraries,
                )
                if current_return is not None:
                    return_types.append(current_return)
        finally:
            self._current_capabilities = previous_capabilities
            self._current_function_name = previous_function_name
        if is_constructor:
            for return_type in return_types:
                if return_type not in {"object", "nil", "unknown"}:
                    raise type_error(
                        "`When created:` must not return a value.",
                        member.span,
                    )
            return
        class_methods = self._class_methods.get(class_def.name)
        if class_methods is None:
            class_methods = {}
            for declared_method in [*class_def.methods, *class_def.class_methods]:
                class_methods[declared_method.name] = FunctionSignature(
                    name=declared_method.name,
                    symbol_name=declared_method.python_name,
                    parameter_names=[expect.name for expect in declared_method.expects],
                    parameter_types=[expect.type_name for expect in declared_method.expects],
                    required_parameter_count=len(declared_method.expects),
                    return_type="unknown",
                )
            self._class_methods[class_def.name] = class_methods
        signature = class_methods.get(member.name)
        if signature is None:
            signature = FunctionSignature(
                name=member.name,
                symbol_name=member.python_name,
                parameter_names=[expect.name for expect in member.expects],
                parameter_types=[expect.type_name for expect in member.expects],
                required_parameter_count=len(member.expects),
                return_type="unknown",
            )
        class_methods[member.name] = FunctionSignature(
            name=signature.name,
            symbol_name=signature.symbol_name,
            parameter_names=signature.parameter_names,
            parameter_types=signature.parameter_types,
            required_parameter_count=signature.required_parameter_count,
            return_type=self._resolve_return_type(return_types, member.span),
        )

    def _check_class_method_arguments(
        self,
        signature: FunctionSignature,
        method_name: str,
        expression: nodes.MethodCall,
        env: dict[str, str],
        functions: dict[str, FunctionSignature],
    ) -> str:
        bound_arguments, overflow_count = self._bind_call_arguments(signature, expression)
        actual_count = len(bound_arguments) + overflow_count
        min_count = signature.required_parameter_count
        max_count = len(signature.parameter_types)
        if not (min_count <= actual_count <= max_count):
            if min_count == max_count:
                expected_message = f"{max_count} argument(s)"
            else:
                expected_message = f"between {min_count} and {max_count} argument(s)"
            raise type_error(
                f"`{method_name}` expects {expected_message}, but got {actual_count}.",
                expression.span,
            )
        for expected, argument in zip(signature.parameter_types, bound_arguments):
            actual = self._check_expression(argument, env, functions)
            self._ensure_assignable(expected, actual, argument.span)
        return signature.return_type

    def _merge_branch_envs(
        self,
        env: dict[str, str],
        branch_envs: list[dict[str, str]],
        exclude: set[str] | None = None,
    ) -> None:
        excluded = exclude or set()
        names: set[str] = set()
        for branch_env in branch_envs:
            names.update(branch_env)
        for name in names:
            if name in excluded:
                continue
            types = [branch_env[name] for branch_env in branch_envs if name in branch_env]
            if not types:
                continue
            if name in env and all(type_name == env[name] for type_name in types):
                continue
            merged = types[0]
            for type_name in types[1:]:
                if type_name == merged:
                    continue
                if not _types_compatible(merged, type_name):
                    merged = "unknown"
                elif "number" in {merged, type_name}:
                    merged = "number"
                elif "float" in {merged, type_name}:
                    merged = "float"
                elif merged in {"object", "unknown"}:
                    merged = type_name
                elif type_name in {"object", "unknown"}:
                    continue
                else:
                    merged = "unknown"
            env[name] = merged

    def _check_expression(
        self,
        expression: nodes.Expression,
        env: dict[str, str],
        functions: dict[str, FunctionSignature],
    ) -> str:
        if isinstance(expression, nodes.StringLiteral):
            return self._remember_expression_type(expression, "string")
        if isinstance(expression, nodes.IntegerLiteral):
            return self._remember_expression_type(expression, "integer")
        if isinstance(expression, nodes.FloatLiteral):
            return self._remember_expression_type(expression, "float")
        if isinstance(expression, nodes.BooleanLiteral):
            return self._remember_expression_type(expression, "boolean")
        if isinstance(expression, nodes.ListLiteral):
            item_types = [
                self._check_expression(item, env, functions) for item in expression.items
            ]
            item_type = _infer_iterable_item_type(item_types)
            return self._remember_expression_type(expression, f"iterable[{item_type}]")
        if isinstance(expression, nodes.MapLiteral):
            for _, item in expression.entries:
                self._check_expression(item, env, functions)
            return self._remember_expression_type(expression, "object")
        if isinstance(expression, nodes.MapAccess):
            collection_type = self._check_expression(expression.collection, env, functions)
            dynamic_map_target = (
                collection_type in OBJECT_LIKE_TYPE_NAMES
                | {"unknown", "string", "path", "list", "tuple", "map",
                   "bytes", "bytearray"}
                or collection_type.startswith("iterable[")
            )
            if not dynamic_map_target:
                raise type_error(
                    "Map field access requires an object value.",
                    expression.collection.span,
                )
            if isinstance(expression.collection, nodes.MapLiteral):
                for key, item in expression.collection.entries:
                    if key == expression.key:
                        return self._remember_expression_type(
                            expression,
                            self._check_expression(item, env, functions),
                        )
            return self._remember_expression_type(expression, "unknown")
        if isinstance(expression, nodes.AwaitExpression):
            self._check_expression(expression.expression, env, functions)
            return self._remember_expression_type(expression, "unknown")
        if isinstance(expression, nodes.YieldExpression):
            if expression.expression is not None:
                self._check_expression(expression.expression, env, functions)
            return self._remember_expression_type(expression, "unknown")
        if isinstance(expression, nodes.YieldFromExpression):
            self._check_expression(expression.expression, env, functions)
            return self._remember_expression_type(expression, "unknown")
        if isinstance(expression, nodes.PropertyAccess):
            collection_type = self._check_expression(expression.collection, env, functions)
            if collection_type in self._class_fields:
                field_type = self._class_fields[collection_type].get(expression.property_name)
                if field_type is None:
                    if (expression.property_name.startswith("__")
                            and expression.property_name.endswith("__")):
                        return self._remember_expression_type(expression, "unknown")
                    if expression.property_name.startswith("_"):
                        return self._remember_expression_type(expression, "unknown")
                    dynamic_class = self._class_defs.get(collection_type)
                    if (dynamic_class is not None
                            and any(not isinstance(entry, str)
                                    for entry in _class_def_bases(dynamic_class))):
                        return self._remember_expression_type(expression, "unknown")
                    raise type_error(
                        f"`{collection_type}` has no field `{expression.property_name}`.",
                        expression.span,
                    )
                return self._remember_expression_type(expression, field_type)
            dynamic_property_target = (
                collection_type in OBJECT_LIKE_TYPE_NAMES | {"unknown"}
                or (collection_type in STRING_LIKE_TYPE_NAMES
                    and expression.property_name in {
                        "name", "suffix", "stem", "parent", "parents",
                    })
                or (collection_type == "integer" and expression.property_name == "text")
            )
            if not dynamic_property_target:
                raise type_error(
                    "Property access requires an object value.",
                    expression.collection.span,
                )
            return self._remember_expression_type(expression, "unknown")
        if isinstance(expression, nodes.MethodCall):
            collection_type = self._check_expression(expression.collection, env, functions)
            if collection_type in self._class_methods:
                method_signature = self._class_methods[collection_type].get(
                    expression.method_name
                )
                if method_signature is None:
                    if collection_type not in self._class_fields:
                        for argument in expression.arguments:
                            self._check_expression(argument, env, functions)
                        return self._remember_expression_type(expression, "unknown")
                    if expression.method_name in self._class_fields.get(collection_type, {}):
                        for argument in expression.arguments:
                            self._check_expression(argument, env, functions)
                        return self._remember_expression_type(expression, "unknown")
                    class_def = self._class_defs.get(collection_type)
                    if class_def is not None and any(
                        not isinstance(entry, str)
                        for entry in _class_def_bases(class_def)
                    ):
                        for argument in expression.arguments:
                            self._check_expression(argument, env, functions)
                        return self._remember_expression_type(expression, "unknown")
                    raise type_error(
                        f"`{collection_type}` has no method `{expression.method_name}`.",
                        expression.span,
                    )
                return self._remember_expression_type(
                    expression,
                    self._check_class_method_arguments(
                        method_signature,
                        f"{collection_type}.{expression.method_name}",
                        expression,
                        env,
                        functions,
                    ),
                )
            dynamic_method_target = (
                collection_type in OBJECT_LIKE_TYPE_NAMES
                | {"unknown", "map", "list", "set", "tuple", "bytes", "bytearray", "path"}
                or collection_type.startswith("iterable[")
                or (collection_type == "string"
                    and expression.method_name in {
                        "split", "mkdir", "write_bytes", "format", "decode",
                        "exists", "is_file", "is_dir", "resolve", "unlink",
                        "with_name", "with_suffix", "with_stem", "glob",
                        "rglob", "iterdir", "read_text", "read_bytes",
                        "write_text", "stat", "rename", "replace",
                        "relative_to", "joinpath", "is_symlink", "is_absolute",
                    })
                or (collection_type == "integer"
                    and expression.method_name in {"to_bytes", "get"})
                or (collection_type in {"float", "number"}
                    and expression.method_name == "is_integer")
            )
            if not dynamic_method_target:
                raise type_error(
                    "Method calls require an object value.",
                    expression.collection.span,
                )
            for argument in expression.arguments:
                self._check_expression(argument, env, functions)
            return self._remember_expression_type(expression, "unknown")
        if isinstance(expression, nodes.Identifier):
            if expression.name not in env:
                signature = functions.get(expression.name)
                if signature is not None:
                    if (
                        len(signature.parameter_types) == 0
                        and signature.required_parameter_count == 0
                    ):
                        return self._remember_expression_type(
                            expression, signature.return_type
                        )
                    return self._remember_expression_type(expression, "object")
                raise unknown_variable(expression.name, expression.span)
            return self._remember_expression_type(expression, env[expression.name])
        if isinstance(expression, nodes.FunctionReference):
            if expression.source_name not in self._local_function_names:
                raise unknown_function(expression.source_name, expression.span)
            return self._remember_expression_type(expression, "object")
        if isinstance(expression, nodes.FunctionCall):
            signature = functions.get(expression.name)
            if signature is None:
                raise unknown_function(expression.name, expression.span)
            if (
                signature.capabilities
                and self._current_function_name is not None
                and (self.strict_needs or self._current_capabilities)
            ):
                missing = sorted(
                    capability
                    for capability in signature.capabilities
                    if capability not in self._current_capabilities
                )
                if missing:
                    needed = " and ".join(missing)
                    raise type_error(
                        f"`{self._current_function_name}` calls `{expression.name}`, "
                        f"which needs capability `{needed}`; declare `Needs {needed}.` "
                        "in the function.",
                        expression.span,
                    )
            bound_arguments, overflow_count = self._bind_call_arguments(signature, expression)
            actual_count = len(bound_arguments) + overflow_count
            min_count = signature.required_parameter_count
            max_count = len(signature.parameter_types)
            if (not signature.accepts_any_arguments
                    and not (min_count <= actual_count <= max_count)):
                if min_count == max_count:
                    expected_message = f"{max_count} argument(s)"
                else:
                    expected_message = f"between {min_count} and {max_count} argument(s)"
                raise type_error(
                    f"`{expression.name}` expects {expected_message}, "
                    f"but got {actual_count}.",
                    expression.span,
                )
            for expected, argument in zip(signature.parameter_types, bound_arguments):
                actual = self._check_expression(argument, env, functions)
                self._ensure_assignable(expected, actual, argument.span)
            return self._remember_expression_type(expression, signature.return_type)
        if isinstance(expression, nodes.BinaryExpression):
            left = self._check_expression(expression.left, env, functions)
            right = self._check_expression(expression.right, env, functions)
            if expression.operator in {"+", "-", "*", "/"}:
                left_stringish = (
                    left in STRING_LIKE_TYPE_NAMES or left in {"unknown", "object"}
                )
                right_stringish = (
                    right in STRING_LIKE_TYPE_NAMES or right in {"unknown", "object"}
                )
                if (expression.operator == "+"
                        and left_stringish and right_stringish
                        and (left in STRING_LIKE_TYPE_NAMES
                             or right in STRING_LIKE_TYPE_NAMES)):
                    return self._remember_expression_type(expression, "string")
                if (expression.operator == "+"
                        and _is_iterable(left) and _is_iterable(right)):
                    left_item = _iterable_item_type(left)
                    right_item = _iterable_item_type(right)
                    if left_item is not None and right_item is not None:
                        if not _types_compatible(left_item, right_item):
                            raise type_error(
                                "Arithmetic expressions require numbers.",
                                expression.span,
                            )
                        merged_item = (
                            left_item if left_item == right_item else "unknown"
                        )
                        return self._remember_expression_type(
                            expression, f"iterable[{merged_item}]"
                        )
                if "unknown" in {left, right}:
                    return self._remember_expression_type(expression, "unknown")
                if (expression.operator == "*"
                        and ((left in STRING_LIKE_TYPE_NAMES and _is_number(right))
                             or (right in STRING_LIKE_TYPE_NAMES and _is_number(left)))):
                    return self._remember_expression_type(expression, "string")
                if (expression.operator == "/"
                        and left in (STRING_LIKE_TYPE_NAMES | {"path"})
                        and right in (STRING_LIKE_TYPE_NAMES | {"path"})):
                    return self._remember_expression_type(expression, "path")
                if not (
                    (_is_number(left) or left == "boolean")
                    and (_is_number(right) or right == "boolean")
                ):
                    raise type_error("Arithmetic expressions require numbers.", expression.span)
                if "number" in {left, right}:
                    return self._remember_expression_type(expression, "number")
                if "float" in {left, right} or expression.operator == "/":
                    return self._remember_expression_type(expression, "float")
                return self._remember_expression_type(expression, "integer")
            if expression.operator in {"==", ">", "<"}:
                if expression.operator == "==":
                    bytes_like_comparison = (
                        (left in STRING_LIKE_TYPE_NAMES and right.startswith("iterable["))
                        or (right in STRING_LIKE_TYPE_NAMES and left.startswith("iterable["))
                    )
                    boolean_comparison = "boolean" in {left, right}
                    if (not _types_compatible(left, right)
                            and not bytes_like_comparison
                            and not boolean_comparison):
                        raise type_error(
                            "Equality comparisons require matching types.",
                            expression.span,
                        )
                elif (
                    not (_is_number(left) and _is_number(right))
                    and not ({"unknown", "object"} & {left, right})
                    and not (left in STRING_LIKE_TYPE_NAMES
                             and right in STRING_LIKE_TYPE_NAMES)
                    and not (left in {"path"} and right in {"path"})
                ):
                    raise type_error("Ordering comparisons require numbers.", expression.span)
                return self._remember_expression_type(expression, "boolean")
        raise AssertionError(f"Unhandled expression: {expression!r}")

    def _remember_expression_type(self, expression: nodes.Expression, type_name: str) -> str:
        self._expression_types[id(expression)] = type_name
        return type_name

    def _ensure_assignable(self, expected: str, actual: str, span: SourceSpan) -> None:
        if _is_assignable(expected, actual):
            return
        raise type_error(f"Expected `{expected}` but got `{actual}`.", span)

    def _validate_declared_type(self, type_name: str, span: SourceSpan) -> None:
        if type_name == "unknown":
            return
        if type_name in _DECLARED_CLASS_NAMES:
            return
        if _is_supported_declared_type(type_name):
            return
        if type_name not in SUPPORTED_TYPE_NAMES:
            raise unknown_type(type_name, span)

    def _resolve_return_type(self, return_types: list[str], span: SourceSpan) -> str:
        if not return_types:
            return "unknown"
        resolved = return_types[0]
        for current in return_types[1:]:
            if _types_compatible(resolved, current):
                left_item = _iterable_item_type(resolved)
                right_item = _iterable_item_type(current)
                if (left_item is not None and right_item is not None
                        and left_item != right_item
                        and "object" in {left_item, right_item}):
                    resolved = "iterable[object]"
                    continue
                if resolved == "number" or current == "number":
                    resolved = "number"
                elif "float" in {resolved, current}:
                    resolved = "float"
                elif "byte" in {resolved, current}:
                    resolved = "integer" if resolved != current else "byte"
                elif resolved == "unknown":
                    resolved = current
                continue
            if "object" in {resolved, current}:
                resolved = "unknown"
                continue
            if (
                resolved in _DECLARED_CLASS_NAMES
                and current in _DECLARED_CLASS_NAMES
            ):
                resolved = "unknown"
                continue
            if (
                (resolved == "string" and current.startswith("iterable["))
                or (current == "string" and resolved.startswith("iterable["))
            ):
                resolved = "unknown"
                continue
            raise type_error("Function returns must use a consistent type.", span)
        return resolved

    def _merge_optional_return_types(
        self,
        left: list[str],
        right: list[str],
        span: SourceSpan,
    ) -> str | None:
        merged = left + right
        if not merged:
            return None
        return self._resolve_return_type(merged, span)

    def _bind_call_arguments(
        self,
        signature: FunctionSignature,
        expression: nodes.FunctionCall | nodes.MethodCall,
    ) -> tuple[list[nodes.Expression], int]:
        call_label = getattr(
            expression,
            "name",
            getattr(expression, "method_name", "call"),
        )
        if signature.accepts_any_arguments:
            return list(expression.arguments), 0
        total = len(signature.parameter_types)
        slots: list[nodes.Expression | None] = [None] * total
        overflow_count = 0
        argument_names = (
            expression.argument_names
            if expression.argument_names
            else [None] * len(expression.arguments)
        )
        if len(argument_names) != len(expression.arguments):
            raise type_error("Function call argument names are malformed.", expression.span)

        seen_keyword = False
        positional_index = 0
        for argument_name, argument_expression in zip(argument_names, expression.arguments):
            if argument_name is None:
                if seen_keyword:
                    raise type_error(
                        "Positional arguments cannot appear after named arguments.",
                        argument_expression.span,
                    )
                while positional_index < total and slots[positional_index] is not None:
                    positional_index += 1
                if positional_index >= total:
                    overflow_count += 1
                    continue
                slots[positional_index] = argument_expression
                positional_index += 1
                continue

            seen_keyword = True
            if argument_name not in signature.parameter_names:
                raise type_error(
                    f"`{call_label}` has no parameter named `{argument_name}`.",
                    argument_expression.span,
                )
            target_index = signature.parameter_names.index(argument_name)
            if slots[target_index] is not None:
                raise type_error(
                    f"`{call_label}` received multiple values for `{argument_name}`.",
                    argument_expression.span,
                )
            slots[target_index] = argument_expression

        for index in range(signature.required_parameter_count):
            if slots[index] is None:
                missing_name = signature.parameter_names[index]
                raise type_error(
                    f"`{call_label}` is missing required argument `{missing_name}`.",
                    expression.span,
                )

        optional_start = signature.required_parameter_count
        if optional_start < total:
            seen_missing_optional = False
            for index in range(optional_start, total):
                if slots[index] is None:
                    seen_missing_optional = True
                    continue
                if seen_missing_optional:
                    raise type_error(
                        "Optional arguments cannot be skipped before later arguments.",
                        expression.span,
                    )

        bound = [argument for argument in slots if argument is not None]
        return bound, overflow_count


def check_program(
    program: nodes.Program, *, strict_needs: bool = False
) -> TypeCheckResult:
    return TypeChecker(program, strict_needs=strict_needs).check()


def _is_number(type_name: str) -> bool:
    return type_name in {"integer", "byte", "float", "number", "unknown"}


def _is_iterable(type_name: str) -> bool:
    return type_name.startswith("iterable[")


def _is_supported_declared_type(type_name: str) -> bool:
    if type_name in SUPPORTED_TYPE_NAMES:
        return True
    match = ITERABLE_DECLARED_TYPE_RE.fullmatch(type_name)
    if not match:
        return False
    return match.group(1) in SUPPORTED_TYPE_NAMES


def _types_compatible(left: str, right: str) -> bool:
    if "unknown" in {left, right} or "object" in {left, right}:
        return True
    if left == right:
        return True
    if _is_number(left) and _is_number(right):
        return True
    if left in {"integer", "number", "float"} and right == "boolean":
        return True
    left_item = _iterable_item_type(left)
    right_item = _iterable_item_type(right)
    if left_item is not None and right_item is not None:
        return _types_compatible(left_item, right_item)
    return False


def _is_assignable(expected: str, actual: str) -> bool:
    if expected == "unknown":
        return True
    if actual == "unknown":
        return True
    if expected == actual:
        return True
    if expected == "number" and _is_number(actual):
        return True
    if expected == "integer" and _is_number(actual):
        return True
    if expected == "byte" and actual in {"byte", "integer"}:
        return True
    if expected == "integer" and actual == "byte":
        return True
    if expected == "string" and (actual in STRING_LIKE_TYPE_NAMES or actual == "object"):
        return True
    if expected == "path" and actual in {"path", "string"}:
        return True
    if expected == "dashboard_html" and actual in {"dashboard_html", "string"}:
        return True
    if expected in OBJECT_LIKE_TYPE_NAMES and actual in OBJECT_LIKE_TYPE_NAMES:
        return True
    if expected in OBJECT_LIKE_TYPE_NAMES and actual in _DECLARED_CLASS_NAMES:
        return True
    if expected in _DECLARED_CLASS_NAMES and actual in _DECLARED_CLASS_NAMES:
        pending = list(_DECLARED_CLASS_BASES.get(actual, ()))
        seen_bases: set[str] = set()
        while pending:
            current_base = pending.pop(0)
            if current_base == expected:
                return True
            if current_base in seen_bases:
                continue
            seen_bases.add(current_base)
            pending.extend(_DECLARED_CLASS_BASES.get(current_base, ()))

    expected_item = _iterable_item_type(expected)
    actual_item = _iterable_item_type(actual)
    if expected_item is not None and actual_item is not None:
        if expected_item == actual_item:
            return True
        if expected_item == "number" and _is_number(actual_item):
            return True
        if _is_assignable(expected_item, actual_item):
            return True
    return False


def _iterable_item_type(type_name: str) -> str | None:
    match = ITERABLE_DECLARED_TYPE_RE.fullmatch(type_name)
    if not match:
        return None
    return match.group(1)


def _infer_iterable_item_type(item_types: list[str]) -> str:
    if not item_types:
        return "object"
    resolved = item_types[0]
    for current in item_types[1:]:
        if _types_compatible(resolved, current):
            if (_is_number(resolved) and _is_number(current)
                    and "unknown" not in {resolved, current}):
                resolved = "number"
            elif resolved == "unknown":
                resolved = current
            elif current == "unknown":
                continue
            elif resolved != current:
                resolved = "object"
        else:
            return "object"
    if resolved in SUPPORTED_TYPE_NAMES:
        return resolved
    if resolved == "unknown":
        return "object"
    return "object"


def _format_available_libraries() -> list[str]:
    libraries = list_libraries()
    if not libraries:
        return list_library_names()
    return sorted(
        f"{library.name} ({library.namespace}@{library.version})" for library in libraries
    )


def _format_using_selector(name: str, version: str | None) -> str:
    if version is None:
        return name
    return f"{name}@{version}"
