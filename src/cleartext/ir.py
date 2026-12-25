from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Union

from cleartext import ast_nodes as ast
from cleartext.errors import SourceSpan
from cleartext.libraries import resolve_library


@dataclass(frozen=True)
class FunctionTarget:
    symbol_name: str
    target_id: str
    parameter_names: tuple[str, ...]
    parameter_types: tuple[str, ...]
    required_parameter_count: int
    default_arguments: tuple[str, ...]
    return_type: str
    python_expression: str = ""


@dataclass(frozen=True)
class IRNode:
    span: SourceSpan
    node_id: str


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
    destination: IRExpression | None = None
    destination_mode: Literal["in", "on"] | None = None


@dataclass(frozen=True)
class IRCallStatement(IRNode):
    expression: IRExpression


@dataclass(frozen=True)
class IRReturn(IRNode):
    expression: IRExpression


@dataclass(frozen=True)
class IRFunction(IRNode):
    source_name: str
    symbol_name: str
    function_id: str
    parameters: list[IRParameter]
    body: list[IRStatement]
    is_async: bool = False
    decorators: list[IRExpression] = field(default_factory=list)


@dataclass(frozen=True)
class IRField(IRNode):
    name: str
    type_name: str
    default: IRExpression | None


@dataclass(frozen=True)
class IRClass(IRNode):
    name: str
    python_name: str
    fields: list[IRField]
    constructor: IRFunction | None
    methods: list[IRFunction]
    base: str | None = None
    properties: list[IRFunction] = field(default_factory=list)
    class_methods: list[IRFunction] = field(default_factory=list)
    base_expression: IRExpression | None = None
    bases: list[str | IRExpression] = field(default_factory=list)
    decorators: list[IRExpression] = field(default_factory=list)


@dataclass(frozen=True)
class IRBaseCall(IRNode):
    method_name: str | None
    arguments: tuple[IRExpression, ...]


@dataclass(frozen=True)
class IRSetProperty(IRNode):
    target: IRExpression
    property_name: str
    expression: IRExpression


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
    is_async: bool = False


@dataclass(frozen=True)
class IRWhileLoop(IRNode):
    condition: IRExpression
    body: list[IRStatement]


@dataclass(frozen=True)
class IRBreak(IRNode):
    pass


@dataclass(frozen=True)
class IRContinue(IRNode):
    pass


@dataclass(frozen=True)
class IRTryHandler(IRNode):
    type_expression: IRExpression | None
    error_name: str | None
    body: list[IRStatement]


@dataclass(frozen=True)
class IRTry(IRNode):
    try_body: list[IRStatement]
    otherwise_body: list[IRStatement]
    error_name: str | None = None
    handlers: list[IRTryHandler] = field(default_factory=list)


@dataclass(frozen=True)
class IRWith(IRNode):
    manager: IRExpression
    binding_name: str
    body: list[IRStatement]
    is_async: bool = False


IRStatement = Union[
    IRAssign,
    IRShow,
    IRCallStatement,
    IRReturn,
    IRFunction,
    IRClass,
    IRSetProperty,
    IRBaseCall,
    IRIf,
    IRRepeat,
    IRWhileLoop,
    IRBreak,
    IRContinue,
    IRTry,
    IRWith,
]


@dataclass(frozen=True)
class IRString(IRNode):
    value: str
    resolved_type: str


@dataclass(frozen=True)
class IRInteger(IRNode):
    value: int
    resolved_type: str


@dataclass(frozen=True)
class IRFloat(IRNode):
    value: float
    resolved_type: str


@dataclass(frozen=True)
class IRBoolean(IRNode):
    value: bool
    resolved_type: str


@dataclass(frozen=True)
class IRReference(IRNode):
    name: str
    resolved_type: str


@dataclass(frozen=True)
class IRFunctionReference(IRNode):
    source_name: str
    symbol_name: str
    resolved_type: str


@dataclass(frozen=True)
class IRBinary(IRNode):
    left: IRExpression
    operator: Literal["+", "-", "*", "/", "==", ">", "<"]
    right: IRExpression
    resolved_type: str


@dataclass(frozen=True)
class IRList(IRNode):
    items: list[IRExpression]
    resolved_type: str


@dataclass(frozen=True)
class IRMap(IRNode):
    entries: list[tuple[str, IRExpression]]
    resolved_type: str


@dataclass(frozen=True)
class IRMapAccess(IRNode):
    collection: IRExpression
    key: str
    resolved_type: str


@dataclass(frozen=True)
class IRPropertyAccess(IRNode):
    collection: IRExpression
    property_name: str
    resolved_type: str


@dataclass(frozen=True)
class IRMethodCall(IRNode):
    collection: IRExpression
    method_name: str
    arguments: list[IRExpression]
    resolved_type: str
    argument_names: list[str | None] = field(default_factory=list)


@dataclass(frozen=True)
class IRCall(IRNode):
    source_name: str
    symbol_name: str
    target_id: str
    expected_parameter_types: tuple[str, ...]
    required_parameter_count: int
    default_arguments: tuple[str, ...]
    declared_return_type: str
    resolved_type: str
    python_expression: str
    arguments: list[IRExpression]


@dataclass(frozen=True)
class IRAwait(IRNode):
    expression: IRExpression
    resolved_type: str = "unknown"


@dataclass(frozen=True)
class IRYield(IRNode):
    expression: IRExpression | None
    is_from: bool = False
    resolved_type: str = "unknown"


IRExpression = Union[
    IRString,
    IRInteger,
    IRFloat,
    IRBoolean,
    IRReference,
    IRFunctionReference,
    IRBinary,
    IRList,
    IRMap,
    IRMapAccess,
    IRPropertyAccess,
    IRMethodCall,
    IRCall,
    IRAwait,
    IRYield,
]


def lower_program(
    program: ast.Program,
    expression_types: dict[int, str] | None = None,
) -> IRProgram:
    return IRLowerer().lower_program(program, expression_types)


def serialize_program(program: IRProgram) -> dict:
    return _serialize_statement_or_program(program)


class IRLowerer:
    def lower_program(
        self,
        program: ast.Program,
        expression_types: dict[int, str] | None = None,
    ) -> IRProgram:
        self._next_id = 0
        self._expression_types = expression_types or {}
        self._function_targets = self._build_function_targets(program)
        self._local_vars: set[str] = set()
        libraries: list[str] = []
        for using in program.usings:
            library = resolve_library(using.name, using.version)
            libraries.append(library.name if library is not None else using.name)
        self._local_vars = self._collect_assigned_names(program.statements)
        statements = [self._lower_statement(statement) for statement in program.statements]
        return IRProgram(
            span=program.span,
            node_id=self._new_node_id("program", program.span),
            libraries=libraries,
            statements=statements,
        )

    def _build_function_targets(self, program: ast.Program) -> dict[str, FunctionTarget]:
        targets: dict[str, FunctionTarget] = {}
        for using in program.usings:
            library = resolve_library(using.name, using.version)
            if library is None:
                continue
            for function in library.functions:
                library_id = f"{library.namespace}@{library.version}"
                target = FunctionTarget(
                    symbol_name=function.symbol_name,
                    target_id=f"{library_id}:{function.symbol_name}",
                    parameter_names=tuple(function.parameter_names),
                    parameter_types=tuple(function.parameter_types),
                    required_parameter_count=function.required_parameter_count,
                    default_arguments=tuple(function.default_arguments),
                    return_type=function.return_type,
                    python_expression=function.python_expression,
                )
                targets[function.source_name] = target
                for alias in function.aliases:
                    targets[alias] = target
        for statement in program.statements:
            if isinstance(statement, ast.FunctionDef):
                targets[statement.name] = FunctionTarget(
                    symbol_name=statement.python_name,
                    target_id=f"local:{statement.python_name}",
                    parameter_names=tuple(expect.name for expect in statement.expects),
                    parameter_types=tuple(expect.type_name for expect in statement.expects),
                    required_parameter_count=len(statement.expects),
                    default_arguments=(),
                    return_type="unknown",
                )
            elif isinstance(statement, ast.ClassDef):
                constructor_expects = (
                    statement.constructor.expects
                    if statement.constructor is not None
                    else []
                )
                targets[statement.name] = FunctionTarget(
                    symbol_name=statement.python_name,
                    target_id=f"local:{statement.python_name}",
                    parameter_names=tuple(expect.name for expect in constructor_expects),
                    parameter_types=tuple(expect.type_name for expect in constructor_expects),
                    required_parameter_count=len(constructor_expects),
                    default_arguments=(),
                    return_type=statement.name,
                    python_expression="",
                )
        return targets

    def _collect_assigned_names(self, statements: list[ast.Statement]) -> set[str]:
        names: set[str] = set()
        for statement in statements:
            if isinstance(statement, ast.SetStatement):
                names.add(statement.name)
            elif isinstance(statement, ast.RepeatStatement):
                names.add(statement.item_name)
                names.update(self._collect_assigned_names(statement.body))
            elif isinstance(statement, ast.WithStatement):
                names.add(statement.binding_name)
                names.update(self._collect_assigned_names(statement.body))
            elif isinstance(statement, ast.IfStatement):
                names.update(self._collect_assigned_names(statement.then_body))
                names.update(self._collect_assigned_names(statement.otherwise_body))
            elif isinstance(statement, ast.WhileStatement):
                names.update(self._collect_assigned_names(statement.body))
            elif isinstance(statement, ast.TryStatement):
                names.update(self._collect_assigned_names(statement.try_body))
                if statement.handlers:
                    for handler in statement.handlers:
                        names.update(self._collect_assigned_names(handler.body))
                else:
                    names.update(self._collect_assigned_names(statement.otherwise_body))
        return names

    def _new_node_id(self, kind: str, span: SourceSpan) -> str:
        self._next_id += 1
        return f"ir:{kind}:{span.line}:{span.column}:{span.length}:{self._next_id}"

    def _resolved_type(self, expression: ast.Expression, fallback: str = "unknown") -> str:
        return self._expression_types.get(id(expression), fallback)

    def _lower_class_member(
        self,
        class_def: ast.ClassDef,
        member: ast.FunctionDef,
        symbol_name: str,
    ) -> IRFunction:
        parameters = [
            IRParameter(
                name=expect.name,
                type_name=expect.type_name,
                span=expect.span,
                node_id=self._new_node_id("param", expect.span),
            )
            for expect in member.expects
        ]
        lowered_decorators = [
            self._lower_expression(decorator) for decorator in member.decorators
        ]
        saved_vars = self._local_vars
        member_vars = {"self", "cls"}
        member_vars.update(expect.name for expect in member.expects)
        member_vars.update(self._collect_assigned_names(member.body))
        self._local_vars = member_vars
        lowered_body = [self._lower_statement(child) for child in member.body]
        self._local_vars = saved_vars
        return IRFunction(
            source_name=member.name,
            symbol_name=symbol_name,
            function_id=f"local:{class_def.python_name}.{symbol_name}",
            parameters=parameters,
            body=lowered_body,
            is_async=member.is_async,
            decorators=lowered_decorators,
            span=member.span,
            node_id=self._new_node_id("function", member.span),
        )

    def _lower_statement(self, statement: ast.Statement) -> IRStatement:
        if isinstance(statement, ast.SetStatement):
            return IRAssign(
                name=statement.name,
                expression=self._lower_expression(statement.expression),
                span=statement.span,
                node_id=self._new_node_id("assign", statement.span),
            )
        if isinstance(statement, ast.ShowStatement):
            return IRShow(
                expression=self._lower_expression(statement.expression),
                destination=(
                    self._lower_expression(statement.destination)
                    if statement.destination is not None
                    else None
                ),
                destination_mode=statement.destination_mode,
                span=statement.span,
                node_id=self._new_node_id("show", statement.span),
            )
        if isinstance(statement, ast.CallStatement):
            return IRCallStatement(
                expression=self._lower_expression(statement.expression),
                span=statement.span,
                node_id=self._new_node_id("call_statement", statement.span),
            )
        if isinstance(statement, ast.ReturnStatement):
            return IRReturn(
                expression=self._lower_expression(statement.expression),
                span=statement.span,
                node_id=self._new_node_id("return", statement.span),
            )
        if isinstance(statement, ast.FunctionDef):
            parameters = [
                IRParameter(
                    name=expect.name,
                    type_name=expect.type_name,
                    span=expect.span,
                    node_id=self._new_node_id("param", expect.span),
                )
                for expect in statement.expects
            ]
            lowered_decorators = [
                self._lower_expression(decorator) for decorator in statement.decorators
            ]
            saved_vars = self._local_vars
            function_vars = {expect.name for expect in statement.expects}
            function_vars.update(self._collect_assigned_names(statement.body))
            self._local_vars = function_vars
            lowered_body = [self._lower_statement(child) for child in statement.body]
            self._local_vars = saved_vars
            return IRFunction(
                source_name=statement.name,
                symbol_name=statement.python_name,
                function_id=f"local:{statement.python_name}",
                parameters=parameters,
                body=lowered_body,
                is_async=statement.is_async,
                decorators=lowered_decorators,
                span=statement.span,
                node_id=self._new_node_id("function", statement.span),
            )
        if isinstance(statement, ast.SetPropertyStatement):
            return IRSetProperty(
                target=self._lower_expression(statement.target),
                property_name=statement.property_name,
                expression=self._lower_expression(statement.expression),
                span=statement.span,
                node_id=self._new_node_id("set_property", statement.span),
            )
        if isinstance(statement, ast.BaseCallStatement):
            return IRBaseCall(
                method_name=statement.method_name,
                arguments=tuple(
                    self._lower_expression(argument)
                    for argument in statement.arguments
                ),
                span=statement.span,
                node_id=self._new_node_id("base_call", statement.span),
            )
        if isinstance(statement, ast.ClassDef):
            fields = [
                IRField(
                    name=field.name,
                    type_name=field.type_name,
                    default=(
                        self._lower_expression(field.default)
                        if field.default is not None
                        else None
                    ),
                    span=field.span,
                    node_id=self._new_node_id("field", field.span),
                )
                for field in statement.fields
            ]
            constructor = (
                self._lower_class_member(statement, statement.constructor, "__init__")
                if statement.constructor is not None
                else None
            )
            methods = [
                self._lower_class_member(statement, method, method.python_name)
                for method in statement.methods
            ]
            properties = [
                self._lower_class_member(statement, prop, prop.python_name)
                for prop in statement.properties
            ]
            class_methods = [
                self._lower_class_member(statement, method, method.python_name)
                for method in statement.class_methods
            ]
            class_bases: list[str | IRExpression] = []
            for base in (statement.bases or (
                [statement.base] if statement.base is not None
                else ([statement.base_expression] if statement.base_expression is not None else [])
            )):
                if isinstance(base, str):
                    class_bases.append(base)
                elif base is not None:
                    class_bases.append(self._lower_expression(base))
            return IRClass(
                name=statement.name,
                python_name=statement.python_name,
                fields=fields,
                constructor=constructor,
                methods=methods,
                base=statement.base,
                base_expression=(
                    self._lower_expression(statement.base_expression)
                    if statement.base_expression is not None else None
                ),
                bases=class_bases,
                properties=properties,
                class_methods=class_methods,
                decorators=[
                    self._lower_expression(decorator)
                    for decorator in statement.decorators
                ],
                span=statement.span,
                node_id=self._new_node_id("class", statement.span),
            )
        if isinstance(statement, ast.IfStatement):
            return IRIf(
                condition=self._lower_expression(statement.condition),
                then_body=[self._lower_statement(child) for child in statement.then_body],
                otherwise_body=[
                    self._lower_statement(child) for child in statement.otherwise_body
                ],
                span=statement.span,
                node_id=self._new_node_id("if", statement.span),
            )
        if isinstance(statement, ast.WhileStatement):
            return IRWhileLoop(
                condition=self._lower_expression(statement.condition),
                body=[self._lower_statement(child) for child in statement.body],
                span=statement.span,
                node_id=self._new_node_id("while", statement.span),
            )
        if isinstance(statement, ast.BreakStatement):
            return IRBreak(
                span=statement.span,
                node_id=self._new_node_id("break", statement.span),
            )
        if isinstance(statement, ast.ContinueStatement):
            return IRContinue(
                span=statement.span,
                node_id=self._new_node_id("continue", statement.span),
            )
        if isinstance(statement, ast.RepeatStatement):
            return IRRepeat(
                item_name=statement.item_name,
                collection=self._lower_expression(statement.collection),
                body=[self._lower_statement(child) for child in statement.body],
                is_async=statement.is_async,
                span=statement.span,
                node_id=self._new_node_id("repeat", statement.span),
            )
        if isinstance(statement, ast.TryStatement):
            if statement.handlers:
                handlers = [
                    IRTryHandler(
                        type_expression=(
                            self._lower_expression(handler.type_expression)
                            if handler.type_expression is not None
                            else None
                        ),
                        error_name=handler.error_name,
                        body=[
                            self._lower_statement(child) for child in handler.body
                        ],
                        span=handler.span,
                        node_id=self._new_node_id("try_handler", handler.span),
                    )
                    for handler in statement.handlers
                ]
                return IRTry(
                    try_body=[
                        self._lower_statement(child) for child in statement.try_body
                    ],
                    otherwise_body=[],
                    error_name=None,
                    handlers=handlers,
                    span=statement.span,
                    node_id=self._new_node_id("try", statement.span),
                )
            return IRTry(
                try_body=[self._lower_statement(child) for child in statement.try_body],
                otherwise_body=[
                    self._lower_statement(child) for child in statement.otherwise_body
                ],
                error_name=statement.error_name,
                span=statement.span,
                node_id=self._new_node_id("try", statement.span),
            )
        if isinstance(statement, ast.WithStatement):
            return IRWith(
                manager=self._lower_expression(statement.manager),
                binding_name=statement.binding_name,
                body=[self._lower_statement(child) for child in statement.body],
                is_async=statement.is_async,
                span=statement.span,
                node_id=self._new_node_id("with", statement.span),
            )
        raise AssertionError(f"Unhandled AST statement: {statement!r}")

    def _lower_expression(self, expression: ast.Expression) -> IRExpression:
        if isinstance(expression, ast.StringLiteral):
            return IRString(
                value=expression.value,
                resolved_type=self._resolved_type(expression, "string"),
                span=expression.span,
                node_id=self._new_node_id("string", expression.span),
            )
        if isinstance(expression, ast.IntegerLiteral):
            return IRInteger(
                value=expression.value,
                resolved_type=self._resolved_type(expression, "integer"),
                span=expression.span,
                node_id=self._new_node_id("integer", expression.span),
            )
        if isinstance(expression, ast.FloatLiteral):
            return IRFloat(
                value=expression.value,
                resolved_type=self._resolved_type(expression, "float"),
                span=expression.span,
                node_id=self._new_node_id("float", expression.span),
            )
        if isinstance(expression, ast.BooleanLiteral):
            return IRBoolean(
                value=expression.value,
                resolved_type=self._resolved_type(expression, "boolean"),
                span=expression.span,
                node_id=self._new_node_id("boolean", expression.span),
            )
        if isinstance(expression, ast.Identifier):
            target = self._function_targets.get(expression.name)
            if (
                expression.name not in self._local_vars
                and target is not None
                and len(target.parameter_names) == 0
                and target.required_parameter_count == 0
            ):
                return IRCall(
                    source_name=expression.name,
                    symbol_name=target.symbol_name,
                    target_id=target.target_id,
                    expected_parameter_types=target.parameter_types,
                    required_parameter_count=0,
                    default_arguments=target.default_arguments,
                    declared_return_type=target.return_type,
                    resolved_type=self._resolved_type(
                        expression, target.return_type
                    ),
                    python_expression=target.python_expression,
                    arguments=[],
                    span=expression.span,
                    node_id=self._new_node_id("call", expression.span),
                )
            return IRReference(
                name=expression.name,
                resolved_type=self._resolved_type(expression, "unknown"),
                span=expression.span,
                node_id=self._new_node_id("reference", expression.span),
            )
        if isinstance(expression, ast.FunctionReference):
            return IRFunctionReference(
                source_name=expression.source_name,
                symbol_name=expression.python_name,
                resolved_type=self._resolved_type(expression, "object"),
                span=expression.span,
                node_id=self._new_node_id("function_reference", expression.span),
            )
        if isinstance(expression, ast.YieldExpression):
            return IRYield(
                expression=(
                    self._lower_expression(expression.expression)
                    if expression.expression is not None else None
                ),
                is_from=False,
                resolved_type=self._resolved_type(expression, "unknown"),
                span=expression.span,
                node_id=self._new_node_id("yield", expression.span),
            )
        if isinstance(expression, ast.YieldFromExpression):
            return IRYield(
                expression=self._lower_expression(expression.expression),
                is_from=True,
                resolved_type=self._resolved_type(expression, "unknown"),
                span=expression.span,
                node_id=self._new_node_id("yield", expression.span),
            )
        if isinstance(expression, ast.AwaitExpression):
            return IRAwait(
                expression=self._lower_expression(expression.expression),
                resolved_type=self._resolved_type(expression, "unknown"),
                span=expression.span,
                node_id=self._new_node_id("await", expression.span),
            )
        if isinstance(expression, ast.BinaryExpression):
            return IRBinary(
                left=self._lower_expression(expression.left),
                operator=expression.operator,
                right=self._lower_expression(expression.right),
                resolved_type=self._resolved_type(expression, "unknown"),
                span=expression.span,
                node_id=self._new_node_id("binary", expression.span),
            )
        if isinstance(expression, ast.ListLiteral):
            return IRList(
                items=[self._lower_expression(item) for item in expression.items],
                resolved_type=self._resolved_type(expression, "iterable[object]"),
                span=expression.span,
                node_id=self._new_node_id("list", expression.span),
            )
        if isinstance(expression, ast.MapLiteral):
            return IRMap(
                entries=[
                    (key, self._lower_expression(item))
                    for key, item in expression.entries
                ],
                resolved_type=self._resolved_type(expression, "object"),
                span=expression.span,
                node_id=self._new_node_id("map", expression.span),
            )
        if isinstance(expression, ast.MapAccess):
            return IRMapAccess(
                collection=self._lower_expression(expression.collection),
                key=expression.key,
                resolved_type=self._resolved_type(expression, "unknown"),
                span=expression.span,
                node_id=self._new_node_id("map_access", expression.span),
            )
        if isinstance(expression, ast.PropertyAccess):
            return IRPropertyAccess(
                collection=self._lower_expression(expression.collection),
                property_name=expression.property_name,
                resolved_type=self._resolved_type(expression, "unknown"),
                span=expression.span,
                node_id=self._new_node_id("property_access", expression.span),
            )
        if isinstance(expression, ast.MethodCall):
            return IRMethodCall(
                collection=self._lower_expression(expression.collection),
                method_name=expression.method_name,
                arguments=[
                    self._lower_expression(argument) for argument in expression.arguments
                ],
                resolved_type=self._resolved_type(expression, "unknown"),
                argument_names=list(expression.argument_names),
                span=expression.span,
                node_id=self._new_node_id("method_call", expression.span),
            )
        if isinstance(expression, ast.FunctionCall):
            target = self._function_targets.get(
                expression.name,
                FunctionTarget(
                    symbol_name=expression.python_name,
                    target_id=f"local:{expression.python_name}",
                    parameter_names=(),
                    parameter_types=(),
                    required_parameter_count=0,
                    default_arguments=(),
                    return_type="unknown",
                    python_expression="",
                ),
            )
            arguments = self._bind_call_arguments(expression, target)
            return IRCall(
                source_name=expression.name,
                symbol_name=target.symbol_name,
                target_id=target.target_id,
                expected_parameter_types=target.parameter_types,
                required_parameter_count=target.required_parameter_count,
                default_arguments=target.default_arguments,
                declared_return_type=target.return_type,
                resolved_type=self._resolved_type(expression, target.return_type),
                python_expression=target.python_expression,
                arguments=[self._lower_expression(arg) for arg in arguments],
                span=expression.span,
                node_id=self._new_node_id("call", expression.span),
            )
        raise AssertionError(f"Unhandled AST expression: {expression!r}")

    def _bind_call_arguments(
        self,
        expression: ast.FunctionCall,
        target: FunctionTarget,
    ) -> list[ast.Expression]:
        total = len(target.parameter_types)
        if total == 0:
            return list(expression.arguments)
        slots: list[ast.Expression | None] = [None] * total
        argument_names = (
            expression.argument_names
            if expression.argument_names
            else [None] * len(expression.arguments)
        )
        positional_index = 0
        for argument_name, argument_expression in zip(argument_names, expression.arguments):
            if argument_name is None:
                while positional_index < total and slots[positional_index] is not None:
                    positional_index += 1
                if positional_index >= total:
                    continue
                slots[positional_index] = argument_expression
                positional_index += 1
                continue
            if argument_name not in target.parameter_names:
                continue
            target_index = target.parameter_names.index(argument_name)
            slots[target_index] = argument_expression
        return [argument for argument in slots if argument is not None]


def _base_payload(node: IRNode) -> dict:
    return {
        "node_id": node.node_id,
        "span": {
            "line": node.span.line,
            "column": node.span.column,
            "length": node.span.length,
        },
    }


def _serialize_statement_or_program(node: IRProgram | IRStatement) -> dict:
    payload = _base_payload(node)
    if isinstance(node, IRProgram):
        payload["kind"] = "program"
        payload["libraries"] = list(node.libraries)
        payload["statements"] = [_serialize_statement_or_program(stmt) for stmt in node.statements]
        return payload
    if isinstance(node, IRAssign):
        payload["kind"] = "assign"
        payload["name"] = node.name
        payload["expression"] = _serialize_expression(node.expression)
        return payload
    if isinstance(node, IRShow):
        payload["kind"] = "show"
        payload["expression"] = _serialize_expression(node.expression)
        if node.destination is not None:
            payload["destination"] = _serialize_expression(node.destination)
        if node.destination_mode is not None:
            payload["destination_mode"] = node.destination_mode
        return payload
    if isinstance(node, IRCallStatement):
        payload["kind"] = "call_statement"
        payload["expression"] = _serialize_expression(node.expression)
        return payload
    if isinstance(node, IRReturn):
        payload["kind"] = "return"
        payload["expression"] = _serialize_expression(node.expression)
        return payload
    if isinstance(node, IRFunction):
        payload["kind"] = "function"
        payload["source_name"] = node.source_name
        payload["symbol_name"] = node.symbol_name
        payload["function_id"] = node.function_id
        payload["parameters"] = [
            {
                **_base_payload(parameter),
                "kind": "parameter",
                "name": parameter.name,
                "type_name": parameter.type_name,
            }
            for parameter in node.parameters
        ]
        payload["body"] = [_serialize_statement_or_program(stmt) for stmt in node.body]
        return payload
    if isinstance(node, IRClass):
        payload["kind"] = "class"
        payload["name"] = node.name
        payload["python_name"] = node.python_name
        if node.base is not None:
            payload["base"] = node.base
        if node.base_expression is not None:
            payload["base_expression"] = _serialize_expression(node.base_expression)
        payload["bases"] = [
            base if isinstance(base, str) else _serialize_expression(base)
            for base in node.bases
        ]
        payload["fields"] = [
            {
                "name": field.name,
                "type_name": field.type_name,
                "default": (
                    _serialize_expression(field.default)
                    if field.default is not None else None
                ),
            }
            for field in node.fields
        ]
        if node.constructor is not None:
            payload["constructor"] = _serialize_statement_or_program(node.constructor)
        payload["methods"] = [
            _serialize_statement_or_program(method) for method in node.methods
        ]
        payload["properties"] = [
            _serialize_statement_or_program(prop) for prop in node.properties
        ]
        payload["class_methods"] = [
            _serialize_statement_or_program(method) for method in node.class_methods
        ]
        payload["decorators"] = [
            _serialize_expression(decorator) for decorator in node.decorators
        ]
        return payload
    if isinstance(node, IRBaseCall):
        payload["kind"] = "base_call"
        if node.method_name is not None:
            payload["method_name"] = node.method_name
        payload["arguments"] = [
            _serialize_expression(argument) for argument in node.arguments
        ]
        return payload
    if isinstance(node, IRSetProperty):
        payload["kind"] = "set_property"
        payload["target"] = _serialize_expression(node.target)
        payload["property_name"] = node.property_name
        payload["expression"] = _serialize_expression(node.expression)
        return payload
    if isinstance(node, IRIf):
        payload["kind"] = "if"
        payload["condition"] = _serialize_expression(node.condition)
        payload["then_body"] = [_serialize_statement_or_program(stmt) for stmt in node.then_body]
        payload["otherwise_body"] = [
            _serialize_statement_or_program(stmt) for stmt in node.otherwise_body
        ]
        return payload
    if isinstance(node, IRWhileLoop):
        payload["kind"] = "while"
        payload["condition"] = _serialize_expression(node.condition)
        payload["body"] = [_serialize_statement_or_program(stmt) for stmt in node.body]
        return payload
    if isinstance(node, IRBreak):
        payload["kind"] = "break"
        return payload
    if isinstance(node, IRContinue):
        payload["kind"] = "continue"
        return payload
    if isinstance(node, IRRepeat):
        payload["kind"] = "repeat"
        payload["item_name"] = node.item_name
        payload["collection"] = _serialize_expression(node.collection)
        payload["body"] = [_serialize_statement_or_program(stmt) for stmt in node.body]
        return payload
    if isinstance(node, IRTry):
        payload["kind"] = "try"
        payload["try_body"] = [_serialize_statement_or_program(stmt) for stmt in node.try_body]
        payload["otherwise_body"] = [
            _serialize_statement_or_program(stmt) for stmt in node.otherwise_body
        ]
        if node.error_name is not None:
            payload["error_name"] = node.error_name
        if node.handlers:
            payload["handlers"] = [
                {
                    "type_expression": (
                        _serialize_expression(handler.type_expression)
                        if handler.type_expression is not None else None
                    ),
                    "error_name": handler.error_name,
                    "body": [
                        _serialize_statement_or_program(stmt)
                        for stmt in handler.body
                    ],
                }
                for handler in node.handlers
            ]
        return payload
    if isinstance(node, IRWith):
        payload["kind"] = "with"
        payload["manager"] = _serialize_expression(node.manager)
        payload["binding_name"] = node.binding_name
        payload["body"] = [_serialize_statement_or_program(stmt) for stmt in node.body]
        return payload
    raise AssertionError(f"Unhandled IR statement/program: {node!r}")


def _serialize_expression(expression: IRExpression) -> dict:
    payload = _base_payload(expression)
    if isinstance(expression, IRString):
        payload["kind"] = "string"
        payload["value"] = expression.value
        payload["resolved_type"] = expression.resolved_type
        return payload
    if isinstance(expression, IRInteger):
        payload["kind"] = "integer"
        payload["value"] = expression.value
        payload["resolved_type"] = expression.resolved_type
        return payload
    if isinstance(expression, IRFloat):
        payload["kind"] = "float"
        payload["value"] = expression.value
        payload["resolved_type"] = expression.resolved_type
        return payload
    if isinstance(expression, IRBoolean):
        payload["kind"] = "boolean"
        payload["value"] = expression.value
        payload["resolved_type"] = expression.resolved_type
        return payload
    if isinstance(expression, IRReference):
        payload["kind"] = "reference"
        payload["name"] = expression.name
        payload["resolved_type"] = expression.resolved_type
        return payload
    if isinstance(expression, IRFunctionReference):
        payload["kind"] = "function_reference"
        payload["source_name"] = expression.source_name
        payload["symbol_name"] = expression.symbol_name
        payload["resolved_type"] = expression.resolved_type
        return payload
    if isinstance(expression, IRBinary):
        payload["kind"] = "binary"
        payload["operator"] = expression.operator
        payload["resolved_type"] = expression.resolved_type
        payload["left"] = _serialize_expression(expression.left)
        payload["right"] = _serialize_expression(expression.right)
        return payload
    if isinstance(expression, IRList):
        payload["kind"] = "list"
        payload["resolved_type"] = expression.resolved_type
        payload["items"] = [_serialize_expression(item) for item in expression.items]
        return payload
    if isinstance(expression, IRMap):
        payload["kind"] = "map"
        payload["resolved_type"] = expression.resolved_type
        payload["entries"] = [
            {"key": key, "value": _serialize_expression(value)}
            for key, value in expression.entries
        ]
        return payload
    if isinstance(expression, IRMapAccess):
        payload["kind"] = "map_access"
        payload["resolved_type"] = expression.resolved_type
        payload["collection"] = _serialize_expression(expression.collection)
        payload["key"] = expression.key
        return payload
    if isinstance(expression, IRPropertyAccess):
        payload["kind"] = "property_access"
        payload["resolved_type"] = expression.resolved_type
        payload["collection"] = _serialize_expression(expression.collection)
        payload["property_name"] = expression.property_name
        return payload
    if isinstance(expression, IRMethodCall):
        payload["kind"] = "method_call"
        payload["resolved_type"] = expression.resolved_type
        payload["collection"] = _serialize_expression(expression.collection)
        payload["method_name"] = expression.method_name
        payload["arguments"] = [
            _serialize_expression(argument) for argument in expression.arguments
        ]
        if expression.argument_names:
            payload["argument_names"] = list(expression.argument_names)
        return payload
    if isinstance(expression, IRAwait):
        payload["kind"] = "await"
        payload["resolved_type"] = expression.resolved_type
        payload["expression"] = _serialize_expression(expression.expression)
        return payload
    if isinstance(expression, IRYield):
        payload["kind"] = "yield"
        payload["resolved_type"] = expression.resolved_type
        payload["is_from"] = expression.is_from
        if expression.expression is not None:
            payload["expression"] = _serialize_expression(expression.expression)
        return payload
    if isinstance(expression, IRCall):
        payload["kind"] = "call"
        payload["source_name"] = expression.source_name
        payload["symbol_name"] = expression.symbol_name
        payload["target_id"] = expression.target_id
        payload["expected_parameter_types"] = list(expression.expected_parameter_types)
        payload["required_parameter_count"] = expression.required_parameter_count
        if expression.default_arguments:
            payload["default_arguments"] = list(expression.default_arguments)
        payload["declared_return_type"] = expression.declared_return_type
        payload["resolved_type"] = expression.resolved_type
        if expression.python_expression:
            payload["python_expression"] = expression.python_expression
        payload["arguments"] = [
            _serialize_expression(argument) for argument in expression.arguments
        ]
        return payload
    raise AssertionError(f"Unhandled IR expression: {expression!r}")
