from __future__ import annotations

import importlib
import inspect
import io as py_io
import os
import pathlib
import types
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import IO, Any, BinaryIO, TextIO, Union, get_args, get_origin


@dataclass(frozen=True)
class GeneratedFunction:
    source_name: str
    symbol_name: str
    parameter_names: tuple[str, ...]
    parameter_types: tuple[str, ...]
    return_type: str
    required_parameter_count: int
    default_arguments: tuple[str, ...] = ()
    python_expression: str = ""


@dataclass(frozen=True)
class StubGenerationResult:
    module: str
    functions: list[GeneratedFunction]
    skipped: int
    skipped_details: list[str]


def generate_module_stub(
    module_name: str,
    include_private: bool = False,
    max_functions: int | None = None,
    unknown_parameter_fallback: str = "unknown",
) -> StubGenerationResult:
    module = importlib.import_module(module_name)
    generated: list[GeneratedFunction] = []
    skipped = 0
    skipped_details: list[str] = []

    if unknown_parameter_fallback not in {"unknown", "number"}:
        raise ValueError("unknown_parameter_fallback must be 'unknown' or 'number'.")

    for name in sorted(dir(module)):
        if not include_private and name.startswith("_"):
            continue
        value = getattr(module, name)
        if not callable(value):
            continue
        generated_function, skip_reason = _function_from_callable(
            module_name,
            name,
            value,
            unknown_parameter_fallback=unknown_parameter_fallback,
        )
        if generated_function is None:
            skipped += 1
            if skip_reason is not None:
                skipped_details.append(f"{name}: {skip_reason}")
            continue
        generated.append(generated_function)
        if max_functions is not None and len(generated) >= max_functions:
            break
    return StubGenerationResult(
        module=module_name,
        functions=generated,
        skipped=skipped,
        skipped_details=skipped_details,
    )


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
                f"parameter_names = {_toml_string_list(function.parameter_names)}",
                f"parameter_types = {_toml_string_list(function.parameter_types)}",
                f"required_parameter_count = {function.required_parameter_count}",
                f"default_arguments = {_toml_string_list(function.default_arguments)}",
                f'return_type = "{function.return_type}"',
                (
                    f'python_expression = "{function.python_expression}"'
                    if function.python_expression
                    else ""
                ),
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
    *,
    unknown_parameter_fallback: str,
) -> tuple[GeneratedFunction | None, str | None]:
    try:
        signature = inspect.signature(value)
    except (TypeError, ValueError):
        return None, "signature is not inspectable"

    parameter_types: list[str] = []
    parameter_kinds: list[inspect._ParameterKind] = []
    parameter_names: list[str] = []
    default_arguments: list[str] = []
    saw_optional = False
    for parameter in signature.parameters.values():
        if parameter.kind in {
            inspect.Parameter.VAR_POSITIONAL,
            inspect.Parameter.VAR_KEYWORD,
        }:
            return None, "varargs/kwargs are not supported"
        if parameter.kind not in {
            inspect.Parameter.POSITIONAL_ONLY,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            inspect.Parameter.KEYWORD_ONLY,
        }:
            return None, "unsupported parameter kind"
        if parameter.default is inspect.Signature.empty:
            if saw_optional:
                return None, "required parameter appears after optional parameter"
        else:
            saw_optional = True
            serialized_default = _serialize_default_argument(parameter.default)
            if serialized_default is None:
                return (
                    None,
                    f"default value for `{parameter.name}` is not representable in schema",
                )
            default_arguments.append(serialized_default)
        parameter_types.append(
            _map_annotation(
                parameter.annotation,
                for_return=False,
                unknown_parameter_fallback=unknown_parameter_fallback,
            )
        )
        parameter_kinds.append(parameter.kind)
        parameter_names.append(parameter.name)

    required_parameter_count = len(parameter_types) - len(default_arguments)
    python_expression = ""
    if inspect.Parameter.KEYWORD_ONLY in parameter_kinds:
        call_parts: list[str] = []
        for index, (parameter_kind, parameter_name) in enumerate(
            zip(parameter_kinds, parameter_names)
        ):
            placeholder = f"{{arg{index}}}"
            if parameter_kind is inspect.Parameter.KEYWORD_ONLY:
                call_parts.append(f"{parameter_name}={placeholder}")
            else:
                call_parts.append(placeholder)
        python_expression = f"{module_name}.{name}({', '.join(call_parts)})"

    return (
        GeneratedFunction(
            source_name=name.replace("_", " "),
            symbol_name=f"{module_name}.{name}",
            parameter_names=tuple(parameter_names),
            parameter_types=tuple(parameter_types),
            return_type=_map_annotation(signature.return_annotation, for_return=True),
            required_parameter_count=required_parameter_count,
            default_arguments=tuple(default_arguments),
            python_expression=python_expression,
        ),
        None,
    )


def _map_annotation(
    annotation: Any,
    *,
    for_return: bool,
    unknown_parameter_fallback: str = "unknown",
) -> str:
    if annotation is inspect.Signature.empty or annotation is Any:
        return "unknown" if for_return else unknown_parameter_fallback

    if _is_path_like_annotation(annotation):
        return "string"
    if _is_file_like_annotation(annotation):
        return "string"

    if annotation is bool:
        return "boolean"
    if annotation is int:
        return "integer"
    if annotation is float:
        return "float"
    if annotation is str:
        return "string"
    if inspect.isclass(annotation):
        return "object"

    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin in {Union, types.UnionType} and args:
        return _map_union_annotation(
            args,
            for_return=for_return,
            unknown_parameter_fallback=unknown_parameter_fallback,
        )
    if origin in {list, tuple, set} and args:
        item = _map_annotation(
            args[0],
            for_return=False,
            unknown_parameter_fallback=unknown_parameter_fallback,
        )
        if item in {"integer", "float"}:
            item = "number"
        if item not in {"number", "string", "boolean"}:
            item = "number"
        return f"iterable[{item}]"

    return "unknown" if for_return else unknown_parameter_fallback


def _map_union_annotation(
    args: tuple[Any, ...],
    *,
    for_return: bool,
    unknown_parameter_fallback: str,
) -> str:
    non_none = tuple(arg for arg in args if arg is not type(None))
    if not non_none:
        return "unknown" if for_return else unknown_parameter_fallback
    mapped = {
        _map_annotation(
            arg,
            for_return=for_return,
            unknown_parameter_fallback=unknown_parameter_fallback,
        )
        for arg in non_none
    }
    if len(mapped) == 1:
        return next(iter(mapped))
    if mapped <= {"integer", "float", "number"}:
        return "number"
    return "unknown" if for_return else unknown_parameter_fallback


def _is_path_like_annotation(annotation: Any) -> bool:
    origin = get_origin(annotation)
    candidate = origin or annotation
    if candidate in {str, pathlib.Path, pathlib.PurePath, os.PathLike}:
        return True
    if inspect.isclass(candidate):
        try:
            if issubclass(candidate, pathlib.PurePath):
                return True
            if issubclass(candidate, os.PathLike):
                return True
        except TypeError:
            return False
    return False


def _is_file_like_annotation(annotation: Any) -> bool:
    origin = get_origin(annotation)
    candidate = origin or annotation
    if candidate in {IO, TextIO, BinaryIO, py_io.IOBase, py_io.TextIOBase, py_io.BufferedIOBase}:
        return True
    if inspect.isclass(candidate):
        try:
            return issubclass(candidate, py_io.IOBase)
        except TypeError:
            return False
    return False


def _toml_string_list(values: tuple[str, ...]) -> str:
    quoted = ", ".join(f'"{value}"' for value in values)
    return f"[{quoted}]"


def _serialize_default_argument(value: Any) -> str | None:
    if isinstance(value, (str, int, float, bool)) or value is None:
        return repr(value)
    return None
