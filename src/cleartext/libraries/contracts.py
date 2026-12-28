from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FunctionContract:
    source_name: str
    symbol_name: str
    parameter_types: tuple[str, ...]
    return_type: str
    parameter_names: tuple[str, ...] = ()
    required_parameter_count: int = 0
    default_arguments: tuple[str, ...] = ()
    python_expression: str = ""
    aliases: tuple[str, ...] = ()
    category: str = ""
    concepts: tuple[str, ...] = ()
    keywords: tuple[str, ...] = ()
    examples: tuple[str, ...] = ()
    capabilities: tuple[str, ...] = ()


@dataclass(frozen=True)
class RequiredOption:
    name: str
    expected_values: tuple[str, ...]


@dataclass(frozen=True)
class LibraryContract:
    name: str
    description: str
    namespace: str = ""
    version: str = "1.0.0"
    reading_level: str = ""
    assumed_knowledge: tuple[str, ...] = ()
    domain_knowledge: tuple[str, ...] = ()
    interop_module: str = ""
    requires: tuple[str, ...] = ()
    python_imports: tuple[str, ...] = ()
    python_helpers: str = ""
    functions: tuple[FunctionContract, ...] = ()
    required_options: tuple[RequiredOption, ...] = ()
