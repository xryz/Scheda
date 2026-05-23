from __future__ import annotations

import importlib
import inspect
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, get_args, get_origin


@dataclass(frozen=True)
class GeneratedFunction:
    source_name: str
    symbol_name: str
    parameter_types: tuple[str, ...]
    return_type: str


@dataclass(frozen=True)
class StubGenerationResult:
    module: str
    functions: list[GeneratedFunction]
    skipped: int


def generate_module_stub(
    module_name: str,
    include_private: bool = False,
    max_functions: int | None = None,
) -> StubGenerationResult:
    module = importlib.import_module(module_name)
    generated: list[GeneratedFunction] = []
    skipped = 0

    for name in sorted(dir(module)):
        if not include_private and name.startswith("_"):
            continue
        value = getattr(module, name)
        if not callable(value):
            continue
        generated_function = _function_from_callable(module_name, name, value)
        if generated_function is None:
            skipped += 1
            continue
        generated.append(generated_function)
        if max_functions is not None and len(generated) >= max_functions:
            break
    return StubGenerationResult(module=module_name, functions=generated, skipped=skipped)


def render_stub_toml(
    *,
    library_name: str,
    namespace: str,
    version: str,
    description: str,
    interop_module: str,
    functions: list[GeneratedFunction],
) -> str:
    lines = [
        f'name = "{library_name}"',
        f'namespace = "{namespace}"',
        f'version = "{version}"',
        f'description = "{description}"',
        f'interop_module = "{interop_module}"',
        "python_imports = []",
        "",
    ]
    for function in functions:
        lines.extend(
            [
                "[[functions]]",
                f'source_name = "{function.source_name}"',
                f'symbol_name = "{function.symbol_name}"',
                f"parameter_types = {_toml_string_list(function.parameter_types)}",
                f'return_type = "{function.return_type}"',
                "",
            ]
        )
    return "\n".join(lines).rstrip() + "\n"


def write_stub_toml(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _function_from_callable(
    module_name: str,
    name: str,
    value: Callable[..., Any],
) -> GeneratedFunction | None:
    try:
        signature = inspect.signature(value)
    except (TypeError, ValueError):
        return None

    parameter_types: list[str] = []
    for parameter in signature.parameters.values():
        if parameter.kind in {
            inspect.Parameter.VAR_POSITIONAL,
            inspect.Parameter.VAR_KEYWORD,
        }:
            return None
        parameter_types.append(_map_annotation(parameter.annotation, for_return=False))

    return GeneratedFunction(
        source_name=name.replace("_", " "),
        symbol_name=f"{module_name}.{name}",
        parameter_types=tuple(parameter_types),
        return_type=_map_annotation(signature.return_annotation, for_return=True),
    )


def _map_annotation(annotation: Any, *, for_return: bool) -> str:
    if annotation is inspect.Signature.empty or annotation is Any:
        return "unknown" if for_return else "number"

    if annotation is bool:
        return "boolean"
    if annotation is int:
        return "integer"
    if annotation is float:
        return "float"
    if annotation is str:
        return "string"

    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin in {list, tuple, set} and args:
        item = _map_annotation(args[0], for_return=False)
        if item in {"integer", "float"}:
            item = "number"
        if item not in {"number", "string", "boolean"}:
            item = "number"
        return f"iterable[{item}]"

    return "unknown" if for_return else "number"


def _toml_string_list(values: tuple[str, ...]) -> str:
    quoted = ", ".join(f'"{value}"' for value in values)
    return f"[{quoted}]"
