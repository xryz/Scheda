from __future__ import annotations

import ast
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class UnsupportedPattern:
    line: int
    message: str


@dataclass(frozen=True)
class TranspileResult:
    cleartext: str
    unsupported: tuple[UnsupportedPattern, ...]


def transpile_python_source(source: str) -> TranspileResult:
    tree = ast.parse(source)
    lines: list[str] = ["using core.", "using io.", ""]
    unsupported: list[UnsupportedPattern] = []

    for statement in tree.body:
        rendered = _render_statement(statement, unsupported)
        if rendered is None:
            continue
        lines.append(rendered)

    cleartext = "\n".join(lines).rstrip() + "\n"
    return TranspileResult(cleartext=cleartext, unsupported=tuple(unsupported))


def _render_statement(statement: ast.stmt, unsupported: list[UnsupportedPattern]) -> str | None:
    if isinstance(statement, ast.Assign):
        if len(statement.targets) != 1 or not isinstance(statement.targets[0], ast.Name):
            _add_unsupported(
                unsupported,
                statement,
                "Only single-name assignment targets are supported.",
            )
            return None
        name = statement.targets[0].id
        expression = _render_expression(statement.value)
        if expression is None:
            _add_unsupported(
                unsupported,
                statement,
                "Assignment value is not in the supported Python subset.",
            )
            return None
        return f"Set {name} to {expression}."

    if isinstance(statement, ast.Expr):
        if isinstance(statement.value, ast.Call) and _is_print_call(statement.value):
            args = statement.value.args
            if len(args) != 1:
                _add_unsupported(
                    unsupported,
                    statement,
                    "print(...) supports exactly one argument in this transpiler subset.",
                )
                return None
            rendered = _render_expression(args[0])
            if rendered is None:
                _add_unsupported(
                    unsupported,
                    statement,
                    "print(...) argument is not in the supported Python subset.",
                )
                return None
            return f"Show {rendered}."

        _add_unsupported(
            unsupported,
            statement,
            "Only print(...) expression statements are supported.",
        )
        return None

    _add_unsupported(
        unsupported,
        statement,
        f"Unsupported statement type: {statement.__class__.__name__}.",
    )
    return None


def _render_expression(expression: ast.expr) -> str | None:
    if isinstance(expression, ast.Constant):
        if isinstance(expression.value, str):
            return json.dumps(expression.value, ensure_ascii=False)
        if isinstance(expression.value, bool):
            return "true" if expression.value else "false"
        if isinstance(expression.value, int):
            return str(expression.value)
        if isinstance(expression.value, float):
            return repr(expression.value)
        return None

    if isinstance(expression, ast.Name):
        return expression.id

    if isinstance(expression, ast.BinOp):
        left = _render_expression(expression.left)
        right = _render_expression(expression.right)
        if left is None or right is None:
            return None
        operator = _binop_word(expression.op)
        if operator is None:
            return None
        return f"{left} {operator} {right}"

    if isinstance(expression, ast.Call):
        if isinstance(expression.func, ast.Name):
            function_name = expression.func.id.replace("_", " ")
            rendered_args: list[str] = []
            for arg in expression.args:
                rendered = _render_expression(arg)
                if rendered is None:
                    return None
                rendered_args.append(rendered)
            if expression.keywords:
                for keyword in expression.keywords:
                    if keyword.arg is None:
                        return None
                    rendered = _render_expression(keyword.value)
                    if rendered is None:
                        return None
                    rendered_args.append(f"{keyword.arg} as {rendered}")
            if not rendered_args:
                return function_name
            return function_name + " using " + " and ".join(rendered_args)
        return None

    return None


def _binop_word(operator: ast.operator) -> str | None:
    if isinstance(operator, ast.Add):
        return "plus"
    if isinstance(operator, ast.Sub):
        return "minus"
    if isinstance(operator, ast.Mult):
        return "times"
    if isinstance(operator, ast.Div):
        return "divided by"
    return None


def _is_print_call(call: ast.Call) -> bool:
    return isinstance(call.func, ast.Name) and call.func.id == "print"


def _add_unsupported(
    unsupported: list[UnsupportedPattern],
    statement: ast.AST,
    message: str,
) -> None:
    unsupported.append(UnsupportedPattern(line=getattr(statement, "lineno", 1), message=message))
