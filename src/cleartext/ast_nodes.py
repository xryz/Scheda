from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Union

from cleartext.errors import SourceSpan


@dataclass(frozen=True)
class Node:
    span: SourceSpan


@dataclass(frozen=True)
class Program(Node):
    usings: list[Using]
    module_uses: list[ModuleUse]
    exports: list[Export]
    statements: list[Statement]


@dataclass(frozen=True)
class Using(Node):
    name: str
    version: str | None = None


@dataclass(frozen=True)
class ModuleUse(Node):
    name: str


@dataclass(frozen=True)
class Export(Node):
    function_name: str
    kind: str = "function"


@dataclass(frozen=True)
class Expect(Node):
    name: str
    type_name: str


@dataclass(frozen=True)
class SetStatement(Node):
    name: str
    expression: Expression


@dataclass(frozen=True)
class ShowStatement(Node):
    expression: Expression
    destination: Expression | None = None
    destination_mode: Literal["in", "on"] | None = None


@dataclass(frozen=True)
class CallStatement(Node):
    expression: Expression


@dataclass(frozen=True)
class ReturnStatement(Node):
    expression: Expression


@dataclass(frozen=True)
class FunctionDef(Node):
    name: str
    python_name: str
    expects: list[Expect]
    body: list[Statement]
    is_async: bool = False
    decorators: list[Expression] = field(default_factory=list)
    capabilities: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class FieldDef(Node):
    name: str
    type_name: str
    default: Expression | None = None
    override: bool = False


@dataclass(frozen=True)
class ClassDef(Node):
    name: str
    python_name: str
    fields: list[FieldDef]
    constructor: FunctionDef | None
    methods: list[FunctionDef]
    base: str | None = None
    properties: list[FunctionDef] = field(default_factory=list)
    class_methods: list[FunctionDef] = field(default_factory=list)
    base_expression: Expression | None = None
    bases: list[str | Expression] = field(default_factory=list)
    decorators: list[Expression] = field(default_factory=list)


@dataclass(frozen=True)
class BaseCallStatement(Node):
    method_name: str | None
    arguments: list[Expression]


@dataclass(frozen=True)
class SetPropertyStatement(Node):
    target: Expression
    property_name: str
    expression: Expression


@dataclass(frozen=True)
class IfStatement(Node):
    condition: Expression
    then_body: list[Statement]
    otherwise_body: list[Statement]


@dataclass(frozen=True)
class RepeatStatement(Node):
    item_name: str
    collection: Expression
    body: list[Statement]
    is_async: bool = False


@dataclass(frozen=True)
class WhileStatement(Node):
    condition: Expression
    body: list[Statement]


@dataclass(frozen=True)
class BreakStatement(Node):
    pass


@dataclass(frozen=True)
class ContinueStatement(Node):
    pass


@dataclass(frozen=True)
class TryHandler(Node):
    type_expression: Expression | None
    error_name: str | None
    body: list[Statement]


@dataclass(frozen=True)
class TryStatement(Node):
    try_body: list[Statement]
    otherwise_body: list[Statement]
    error_name: str | None = None
    handlers: list[TryHandler] = field(default_factory=list)


@dataclass(frozen=True)
class WithStatement(Node):
    manager: Expression
    binding_name: str
    body: list[Statement]
    is_async: bool = False


Statement = Union[
    SetStatement,
    ShowStatement,
    CallStatement,
    ReturnStatement,
    FunctionDef,
    IfStatement,
    RepeatStatement,
    WhileStatement,
    BreakStatement,
    ContinueStatement,
    TryStatement,
    WithStatement,
    ClassDef,
    SetPropertyStatement,
    BaseCallStatement,
]


@dataclass(frozen=True)
class StringLiteral(Node):
    value: str


@dataclass(frozen=True)
class IntegerLiteral(Node):
    value: int


@dataclass(frozen=True)
class FloatLiteral(Node):
    value: float


@dataclass(frozen=True)
class BooleanLiteral(Node):
    value: bool


@dataclass(frozen=True)
class Identifier(Node):
    name: str


@dataclass(frozen=True)
class FunctionReference(Node):
    source_name: str
    python_name: str


@dataclass(frozen=True)
class BinaryExpression(Node):
    left: Expression
    operator: Literal["+", "-", "*", "/", "==", ">", "<"]
    right: Expression


@dataclass(frozen=True)
class ListLiteral(Node):
    items: list[Expression]


@dataclass(frozen=True)
class MapLiteral(Node):
    entries: list[tuple[str, Expression]]


@dataclass(frozen=True)
class MapAccess(Node):
    collection: Expression
    key: str


@dataclass(frozen=True)
class PropertyAccess(Node):
    collection: Expression
    property_name: str


@dataclass(frozen=True)
class MethodCall(Node):
    collection: Expression
    method_name: str
    arguments: list[Expression]
    argument_names: list[str | None] = field(default_factory=list)


@dataclass(frozen=True)
class FunctionCall(Node):
    name: str
    python_name: str
    arguments: list[Expression]
    argument_names: list[str | None] = field(default_factory=list)


@dataclass(frozen=True)
class AwaitExpression(Node):
    expression: Expression


@dataclass(frozen=True)
class YieldExpression(Node):
    expression: Expression | None


@dataclass(frozen=True)
class YieldFromExpression(Node):
    expression: Expression


Expression = Union[
    StringLiteral,
    IntegerLiteral,
    FloatLiteral,
    BooleanLiteral,
    Identifier,
    FunctionReference,
    BinaryExpression,
    ListLiteral,
    MapLiteral,
    MapAccess,
    PropertyAccess,
    MethodCall,
    FunctionCall,
    AwaitExpression,
    YieldExpression,
    YieldFromExpression,
]
