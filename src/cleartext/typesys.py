from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from cleartext import ast_nodes as nodes
from cleartext.errors import (
    SourceSpan,
    type_error,
    unknown_function,
    unknown_library,
    unknown_variable,
)
from cleartext.libraries import get_library

TypeName = Literal["integer", "float", "number", "string", "boolean", "unknown"]


@dataclass(frozen=True)
class FunctionSignature:
    name: str
    parameter_types: list[str]
    return_type: str


@dataclass
class TypeChecker:
    program: nodes.Program

    def check(self) -> None:
        loaded_libraries = self._check_libraries()
        env: dict[str, str] = {}
        functions: dict[str, FunctionSignature] = {}
        for statement in self.program.statements:
            if isinstance(statement, nodes.FunctionDef):
                functions[statement.name] = FunctionSignature(
                    name=statement.name,
                    parameter_types=[expect.type_name for expect in statement.expects],
                    return_type="unknown",
                )
        for statement in self.program.statements:
            self._check_statement(statement, env, functions, loaded_libraries)

    def _check_libraries(self) -> set[str]:
        loaded: set[str] = set()
        for using in self.program.usings:
            if get_library(using.name) is None:
                raise unknown_library(using.name, using.span)
            loaded.add(using.name)
        return loaded

    def _check_statement(
        self,
        statement: nodes.Statement,
        env: dict[str, str],
        functions: dict[str, FunctionSignature],
        loaded_libraries: set[str],
    ) -> str | None:
        if isinstance(statement, nodes.SetStatement):
            env[statement.name] = self._check_expression(statement.expression, env, functions)
            return None
        if isinstance(statement, nodes.ShowStatement):
            if "io" not in loaded_libraries:
                raise type_error("`Show` requires `using io.`.", statement.span)
            self._check_expression(statement.expression, env, functions)
            return None
        if isinstance(statement, nodes.FunctionDef):
            local_env = {expect.name: expect.type_name for expect in statement.expects}
            return_type = "unknown"
            for body_statement in statement.body:
                current_return = self._check_statement(
                    body_statement,
                    local_env,
                    functions,
                    loaded_libraries,
                )
                if current_return is not None:
                    return_type = current_return
            functions[statement.name] = FunctionSignature(
                name=statement.name,
                parameter_types=[expect.type_name for expect in statement.expects],
                return_type=return_type,
            )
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
            for child in statement.then_body:
                self._check_statement(child, then_env, functions, loaded_libraries)
            otherwise_env = env.copy()
            for child in statement.otherwise_body:
                self._check_statement(child, otherwise_env, functions, loaded_libraries)
            return None
        if isinstance(statement, nodes.RepeatStatement):
            self._check_expression(statement.collection, env, functions)
            loop_env = env.copy()
            loop_env[statement.item_name] = "unknown"
            for child in statement.body:
                self._check_statement(child, loop_env, functions, loaded_libraries)
            return None
        raise AssertionError(f"Unhandled statement: {statement!r}")

    def _check_expression(
        self,
        expression: nodes.Expression,
        env: dict[str, str],
        functions: dict[str, FunctionSignature],
    ) -> str:
        if isinstance(expression, nodes.StringLiteral):
            return "string"
        if isinstance(expression, nodes.IntegerLiteral):
            return "integer"
        if isinstance(expression, nodes.FloatLiteral):
            return "float"
        if isinstance(expression, nodes.BooleanLiteral):
            return "boolean"
        if isinstance(expression, nodes.Identifier):
            if expression.name not in env:
                raise unknown_variable(expression.name, expression.span)
            return env[expression.name]
        if isinstance(expression, nodes.FunctionCall):
            signature = functions.get(expression.name)
            if signature is None:
                raise unknown_function(expression.name, expression.span)
            if len(signature.parameter_types) != len(expression.arguments):
                raise type_error(
                    f"`{expression.name}` expects {len(signature.parameter_types)} argument(s), "
                    f"but got {len(expression.arguments)}.",
                    expression.span,
                )
            for expected, argument in zip(signature.parameter_types, expression.arguments):
                actual = self._check_expression(argument, env, functions)
                self._ensure_assignable(expected, actual, argument.span)
            return signature.return_type
        if isinstance(expression, nodes.BinaryExpression):
            left = self._check_expression(expression.left, env, functions)
            right = self._check_expression(expression.right, env, functions)
            if expression.operator in {"+", "-", "*", "/"}:
                if not (_is_number(left) and _is_number(right)):
                    raise type_error("Arithmetic expressions require numbers.", expression.span)
                if "float" in {left, right} or expression.operator == "/":
                    return "float"
                return "integer"
            if expression.operator in {"==", ">", "<"}:
                if expression.operator != "==" and not (_is_number(left) and _is_number(right)):
                    raise type_error("Ordering comparisons require numbers.", expression.span)
                return "boolean"
        raise AssertionError(f"Unhandled expression: {expression!r}")

    def _ensure_assignable(self, expected: str, actual: str, span: SourceSpan) -> None:
        if expected == "number" and _is_number(actual):
            return
        if expected == actual or actual == "unknown":
            return
        raise type_error(f"Expected `{expected}` but got `{actual}`.", span)


def check_program(program: nodes.Program) -> None:
    TypeChecker(program).check()


def _is_number(type_name: str) -> bool:
    return type_name in {"integer", "float", "number", "unknown"}
