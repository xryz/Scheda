from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Union

from cleartext import ast_nodes as ast
from cleartext.errors import SourceSpan
from cleartext.libraries import get_library


@dataclass(frozen=True)
class IRNode:
    span: SourceSpan


@dataclass(frozen=True)
class IRProgram(IRNode):
    libraries: list[str]
    statements: list[IRStatement]


@dataclass(frozen=True)
class IRParameter(IRNode):
    name: str
    type_name: str


@dataclass(frozen=True)
class IRAssign(IRNode):
    name: str
    expression: IRExpression


@dataclass(frozen=True)
class IRShow(IRNode):
    expression: IRExpression


@dataclass(frozen=True)
class IRReturn(IRNode):
    expression: IRExpression


@dataclass(frozen=True)
class IRFunction(IRNode):
    source_name: str
    symbol_name: str
    parameters: list[IRParameter]
    body: list[IRStatement]


@dataclass(frozen=True)
class IRIf(IRNode):
    condition: IRExpression
    then_body: list[IRStatement]
    otherwise_body: list[IRStatement]


@dataclass(frozen=True)
class IRRepeat(IRNode):
    item_name: str
    collection: IRExpression
    body: list[IRStatement]


IRStatement = Union[IRAssign, IRShow, IRReturn, IRFunction, IRIf, IRRepeat]


@dataclass(frozen=True)
class IRString(IRNode):
    value: str


@dataclass(frozen=True)
class IRInteger(IRNode):
    value: int


@dataclass(frozen=True)
class IRFloat(IRNode):
    value: float


@dataclass(frozen=True)
class IRBoolean(IRNode):
    value: bool


@dataclass(frozen=True)
class IRReference(IRNode):
    name: str


@dataclass(frozen=True)
class IRBinary(IRNode):
    left: IRExpression
    operator: Literal["+", "-", "*", "/", "==", ">", "<"]
    right: IRExpression


@dataclass(frozen=True)
class IRCall(IRNode):
    source_name: str
    symbol_name: str
    arguments: list[IRExpression]


IRExpression = Union[
    IRString,
    IRInteger,
    IRFloat,
    IRBoolean,
    IRReference,
    IRBinary,
    IRCall,
]


def lower_program(program: ast.Program) -> IRProgram:
    return IRLowerer().lower_program(program)


class IRLowerer:
    def lower_program(self, program: ast.Program) -> IRProgram:
        self._function_symbols = self._build_function_symbols(program)
        libraries = [using.name for using in program.usings]
        statements = [self._lower_statement(statement) for statement in program.statements]
        return IRProgram(span=program.span, libraries=libraries, statements=statements)

    def _build_function_symbols(self, program: ast.Program) -> dict[str, str]:
        symbols: dict[str, str] = {}
        for using in program.usings:
            library = get_library(using.name)
            if library is None:
                continue
            for function in library.functions:
                symbols[function.source_name] = function.symbol_name
        for statement in program.statements:
            if isinstance(statement, ast.FunctionDef):
                symbols[statement.name] = statement.python_name
        return symbols

    def _lower_statement(self, statement: ast.Statement) -> IRStatement:
        if isinstance(statement, ast.SetStatement):
            return IRAssign(
                name=statement.name,
                expression=self._lower_expression(statement.expression),
                span=statement.span,
            )
        if isinstance(statement, ast.ShowStatement):
            return IRShow(
                expression=self._lower_expression(statement.expression),
                span=statement.span,
            )
        if isinstance(statement, ast.ReturnStatement):
            return IRReturn(
                expression=self._lower_expression(statement.expression),
                span=statement.span,
            )
        if isinstance(statement, ast.FunctionDef):
            parameters = [
                IRParameter(
                    name=expect.name,
                    type_name=expect.type_name,
                    span=expect.span,
                )
                for expect in statement.expects
            ]
            return IRFunction(
                source_name=statement.name,
                symbol_name=statement.python_name,
                parameters=parameters,
                body=[self._lower_statement(child) for child in statement.body],
                span=statement.span,
            )
        if isinstance(statement, ast.IfStatement):
            return IRIf(
                condition=self._lower_expression(statement.condition),
                then_body=[self._lower_statement(child) for child in statement.then_body],
                otherwise_body=[
                    self._lower_statement(child) for child in statement.otherwise_body
                ],
                span=statement.span,
            )
        if isinstance(statement, ast.RepeatStatement):
            return IRRepeat(
                item_name=statement.item_name,
                collection=self._lower_expression(statement.collection),
                body=[self._lower_statement(child) for child in statement.body],
                span=statement.span,
            )
        raise AssertionError(f"Unhandled AST statement: {statement!r}")

    def _lower_expression(self, expression: ast.Expression) -> IRExpression:
        if isinstance(expression, ast.StringLiteral):
            return IRString(value=expression.value, span=expression.span)
        if isinstance(expression, ast.IntegerLiteral):
            return IRInteger(value=expression.value, span=expression.span)
        if isinstance(expression, ast.FloatLiteral):
            return IRFloat(value=expression.value, span=expression.span)
        if isinstance(expression, ast.BooleanLiteral):
            return IRBoolean(value=expression.value, span=expression.span)
        if isinstance(expression, ast.Identifier):
            return IRReference(name=expression.name, span=expression.span)
        if isinstance(expression, ast.BinaryExpression):
            return IRBinary(
                left=self._lower_expression(expression.left),
                operator=expression.operator,
                right=self._lower_expression(expression.right),
                span=expression.span,
            )
        if isinstance(expression, ast.FunctionCall):
            symbol_name = self._function_symbols.get(expression.name, expression.python_name)
            return IRCall(
                source_name=expression.name,
                symbol_name=symbol_name,
                arguments=[self._lower_expression(arg) for arg in expression.arguments],
                span=expression.span,
            )
        raise AssertionError(f"Unhandled AST expression: {expression!r}")
