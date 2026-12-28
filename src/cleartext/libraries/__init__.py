from __future__ import annotations

import importlib.util
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cleartext.libraries.contracts import FunctionContract, LibraryContract, RequiredOption
from cleartext.manifest import ALLOWED_CAPABILITIES

SCHEMAS_DIR = Path(__file__).with_name("schemas")
SEMVER_RE = re.compile(r"\d+\.\d+\.\d+\Z")
MODULE_PATH_RE = re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*\Z")
IDENTIFIER_RE = re.compile(r"[A-Za-z_]\w*\Z")


@dataclass(frozen=True)
class LibrarySchemaLoadError:
    library_name: str
    schema_path: Path
    message: str


@dataclass(frozen=True)
class LibraryDependencyStatus:
    library_name: str
    library_id: str
    requires: tuple[str, ...]
    missing: tuple[str, ...]


def _load_library_contract(path: Path) -> LibraryContract:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return _parse_library_contract(data)


def _parse_library_contract(data: dict[str, Any]) -> LibraryContract:
    if not isinstance(data, dict):
        raise ValueError("Top-level schema must be a table.")

    name = _require_string(data, "name")
    description = _require_string(data, "description")
    namespace = _require_string(data, "namespace", required=False) or name
    version = _require_string(data, "version", required=False) or "1.0.0"
    reading_level = _require_string(data, "reading_level", required=False)
    assumed_knowledge = tuple(_require_string_list(data, "assumed_knowledge", required=False))
    domain_knowledge = tuple(_require_string_list(data, "domain_knowledge", required=False))
    if any(not item.strip() for item in assumed_knowledge):
        raise ValueError("`assumed_knowledge` must contain non-empty strings.")
    if any(not item.strip() for item in domain_knowledge):
        raise ValueError("`domain_knowledge` must contain non-empty strings.")
    if not SEMVER_RE.fullmatch(version):
        raise ValueError("`version` must match <major>.<minor>.<patch> (example: 1.0.0).")
    interop_module = _require_string(data, "interop_module", required=False)
    if interop_module and not MODULE_PATH_RE.fullmatch(interop_module):
        raise ValueError("`interop_module` must be a valid Python module path.")
    requires = tuple(_require_string_list(data, "requires", required=False))
    if any(not MODULE_PATH_RE.fullmatch(module_name) for module_name in requires):
        raise ValueError("`requires` must contain valid Python module paths.")
    python_imports = tuple(_require_string_list(data, "python_imports", required=False))
    python_helpers = _require_string(data, "python_helpers", required=False)

    functions = data.get("functions", [])
    if not isinstance(functions, list):
        raise ValueError("`functions` must be an array of tables.")
    function_contracts = tuple(_parse_function_contract(entry) for entry in functions)

    options = data.get("required_options", [])
    if not isinstance(options, list):
        raise ValueError("`required_options` must be an array of tables.")
    required_options = tuple(_parse_required_option(entry) for entry in options)

    return LibraryContract(
        name=name,
        description=description,
        namespace=namespace,
        version=version,
        reading_level=reading_level,
        assumed_knowledge=assumed_knowledge,
        domain_knowledge=domain_knowledge,
        interop_module=interop_module,
        requires=requires,
        python_imports=python_imports,
        python_helpers=python_helpers,
        functions=function_contracts,
        required_options=required_options,
    )


def _parse_function_contract(data: dict[str, Any]) -> FunctionContract:
    if not isinstance(data, dict):
        raise ValueError("Each function entry must be a table.")
    aliases = tuple(_require_string_list(data, "aliases", required=False))
    concepts = tuple(_require_string_list(data, "concepts", required=False))
    keywords = tuple(_require_string_list(data, "keywords", required=False))
    examples = tuple(_require_string_list(data, "examples", required=False))
    capabilities = tuple(_require_string_list(data, "capabilities", required=False))
    for capability in capabilities:
        if capability not in ALLOWED_CAPABILITIES:
            raise ValueError(
                f"`capabilities` contains unknown capability `{capability}` "
                f"for function `{_require_string(data, 'source_name')}`."
            )
    default_arguments = tuple(_require_string_list(data, "default_arguments", required=False))
    category = _require_string(data, "category", required=False)
    if any(not alias.strip() for alias in aliases):
        raise ValueError("`aliases` must contain non-empty strings.")
    if any(not concept.strip() for concept in concepts):
        raise ValueError("`concepts` must contain non-empty strings.")
    if any(not keyword.strip() for keyword in keywords):
        raise ValueError("`keywords` must contain non-empty strings.")
    if any(not example.strip() for example in examples):
        raise ValueError("`examples` must contain non-empty strings.")
    source_name = _require_string(data, "source_name")
    parameter_types = tuple(_require_string_list(data, "parameter_types", required=True))
    parameter_names_raw = tuple(_require_string_list(data, "parameter_names", required=False))
    if parameter_names_raw:
        parameter_names = parameter_names_raw
    else:
        parameter_names = tuple(f"arg{index}" for index in range(len(parameter_types)))
    if len(parameter_names) != len(parameter_types):
        raise ValueError(
            f"`parameter_names` must contain exactly {len(parameter_types)} entries for "
            f"function `{source_name}`."
        )
    if any(not IDENTIFIER_RE.fullmatch(name) for name in parameter_names):
        raise ValueError("`parameter_names` must contain valid identifier names.")
    if len(set(parameter_names)) != len(parameter_names):
        raise ValueError("`parameter_names` entries must be unique.")
    required_parameter_count = _require_int(
        data,
        "required_parameter_count",
        required=False,
        default=len(parameter_types),
    )
    if required_parameter_count < 0 or required_parameter_count > len(parameter_types):
        raise ValueError(
            "`required_parameter_count` must be between 0 and "
            f"{len(parameter_types)} for function `{source_name}`."
        )
    expected_default_count = len(parameter_types) - required_parameter_count
    if expected_default_count != len(default_arguments):
        raise ValueError(
            f"`default_arguments` must provide exactly {expected_default_count} trailing "
            f"default value(s) for function `{source_name}`."
        )
    if source_name in aliases:
        raise ValueError("`aliases` cannot contain the same phrase as `source_name`.")
    lowered_concepts = {concept.lower() for concept in concepts}
    lowered_aliases = {alias.lower() for alias in aliases}
    lowered_keywords = {keyword.lower() for keyword in keywords}
    if lowered_aliases & lowered_concepts:
        raise ValueError("`aliases` and `concepts` must not duplicate each other.")
    if lowered_concepts & lowered_keywords:
        raise ValueError("`concepts` and `keywords` must not duplicate each other.")
    if lowered_aliases & lowered_keywords:
        raise ValueError("`aliases` and `keywords` must not duplicate each other.")
    return FunctionContract(
        source_name=source_name,
        symbol_name=_require_string(data, "symbol_name"),
        parameter_types=parameter_types,
        return_type=_require_string(data, "return_type"),
        parameter_names=parameter_names,
        required_parameter_count=required_parameter_count,
        default_arguments=default_arguments,
        python_expression=_require_string(data, "python_expression", required=False),
        aliases=aliases,
        category=category,
        concepts=concepts,
        keywords=keywords,
        examples=examples,
        capabilities=capabilities,
    )


def _parse_required_option(data: dict[str, Any]) -> RequiredOption:
    if not isinstance(data, dict):
        raise ValueError("Each required option entry must be a table.")
    return RequiredOption(
        name=_require_string(data, "name"),
        expected_values=tuple(_require_string_list(data, "expected_values", required=True)),
    )


def _require_string(data: dict[str, Any], key: str, required: bool = True) -> str:
    if key not in data:
        if required:
            raise ValueError(f"`{key}` must be a non-empty string.")
        return ""
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        if required:
            raise ValueError(f"`{key}` must be a non-empty string.")
        return ""
    return value


def _require_string_list(data: dict[str, Any], key: str, required: bool) -> list[str]:
    if key not in data:
        if required:
            raise ValueError(f"`{key}` is required.")
        return []
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise ValueError(f"`{key}` must be an array of strings.")
    return value


def _require_int(data: dict[str, Any], key: str, required: bool, default: int) -> int:
    if key not in data:
        if required:
            raise ValueError(f"`{key}` is required.")
        return default
    value = data[key]
    if not isinstance(value, int):
        raise ValueError(f"`{key}` must be an integer.")
    return value


def _validate_contract_collisions(contract: LibraryContract) -> str | None:
    key = (contract.namespace, contract.version)
    existing_library = _LIBRARY_IDENTITY_OWNERS.get(key)
    if existing_library is not None:
        return (
            f"Library `{contract.name}` uses namespace/version "
            f"`{contract.namespace}@{contract.version}` which conflicts with "
            f"`{existing_library}`."
        )
    _LIBRARY_IDENTITY_OWNERS[key] = contract.name

    seen_sources: set[str] = set()
    seen_symbols: set[str] = set()
    for function in contract.functions:
        if function.source_name in seen_sources:
            return (
                f"Duplicate function source name `{function.source_name}` "
                f"in library `{contract.name}`."
            )
        for alias in function.aliases:
            if alias in seen_sources:
                return (
                    f"Duplicate function alias `{alias}` in library "
                    f"`{contract.name}`."
                )
        if function.symbol_name in seen_symbols:
            return (
                f"Duplicate function symbol name `{function.symbol_name}` "
                f"in library `{contract.name}`."
            )
        seen_sources.add(function.source_name)
        seen_sources.update(function.aliases)
        seen_symbols.add(function.symbol_name)

        existing_source_owner = _FUNCTION_SOURCE_OWNERS.get(function.source_name)
        if existing_source_owner is not None:
            return (
                f"Function source name `{function.source_name}` in `{contract.name}` "
                f"conflicts with `{existing_source_owner}`."
            )
        existing_symbol_owner = _FUNCTION_SYMBOL_OWNERS.get(function.symbol_name)
        if existing_symbol_owner is not None:
            return (
                f"Function symbol name `{function.symbol_name}` in `{contract.name}` "
                f"conflicts with `{existing_symbol_owner}`."
            )
        for alias in function.aliases:
            existing_alias_owner = _FUNCTION_SOURCE_OWNERS.get(alias)
            if existing_alias_owner is not None:
                return (
                    f"Function alias `{alias}` in `{contract.name}` conflicts with "
                    f"`{existing_alias_owner}`."
                )

        _FUNCTION_SOURCE_OWNERS[function.source_name] = contract.name
        for alias in function.aliases:
            _FUNCTION_SOURCE_OWNERS[alias] = contract.name
        _FUNCTION_SYMBOL_OWNERS[function.symbol_name] = contract.name

    return None


REGISTRY: dict[str, LibraryContract] = {}
LOAD_ERRORS: dict[str, LibrarySchemaLoadError] = {}
_FUNCTION_SOURCE_OWNERS: dict[str, str] = {}
_FUNCTION_SYMBOL_OWNERS: dict[str, str] = {}
_LIBRARY_IDENTITY_OWNERS: dict[tuple[str, str], str] = {}
for schema_path in sorted(SCHEMAS_DIR.glob("*.toml")):
    schema_name = schema_path.stem
    try:
        contract = _load_library_contract(schema_path)
    except (tomllib.TOMLDecodeError, OSError, TypeError, ValueError) as exc:
        LOAD_ERRORS[schema_name] = LibrarySchemaLoadError(
            library_name=schema_name,
            schema_path=schema_path,
            message=str(exc),
        )
        continue
    duplicate_error = _validate_contract_collisions(contract)
    if duplicate_error is not None:
        LOAD_ERRORS[schema_name] = LibrarySchemaLoadError(
            library_name=schema_name,
            schema_path=schema_path,
            message=duplicate_error,
        )
        continue
    REGISTRY[contract.name] = contract


def get_library(name: str) -> LibraryContract | None:
    return REGISTRY.get(name)


def resolve_library(selector: str, version: str | None = None) -> LibraryContract | None:
    candidates: list[LibraryContract]
    if "." in selector:
        candidates = [library for library in REGISTRY.values() if library.namespace == selector]
    else:
        candidates = [library for library in REGISTRY.values() if library.name == selector]
    if version is not None:
        candidates = [library for library in candidates if library.version == version]
    if len(candidates) != 1:
        return None
    return candidates[0]


def get_library_load_error(name: str) -> LibrarySchemaLoadError | None:
    return LOAD_ERRORS.get(name)


def list_library_names() -> list[str]:
    return sorted(REGISTRY.keys())


def list_libraries() -> list[LibraryContract]:
    return [REGISTRY[name] for name in list_library_names()]


def list_library_load_errors() -> list[LibrarySchemaLoadError]:
    return [LOAD_ERRORS[name] for name in sorted(LOAD_ERRORS.keys())]


def inspect_library_dependencies() -> list[LibraryDependencyStatus]:
    statuses: list[LibraryDependencyStatus] = []
    for library in list_libraries():
        library_id = f"{library.namespace}@{library.version}"
        missing = tuple(
            module_name for module_name in library.requires if not _is_module_available(module_name)
        )
        statuses.append(
            LibraryDependencyStatus(
                library_name=library.name,
                library_id=library_id,
                requires=library.requires,
                missing=missing,
            )
        )
    return statuses


def _is_module_available(module_name: str) -> bool:
    try:
        return importlib.util.find_spec(module_name) is not None
    except (ImportError, ModuleNotFoundError, ValueError):
        return False
