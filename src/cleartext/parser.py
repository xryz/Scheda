from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass, replace

from cleartext import ast_nodes as nodes
from cleartext.errors import SourceSpan, syntax_error
from cleartext.lexer import LexedLine, lex_lines
from cleartext.manifest import ALLOWED_CAPABILITIES

_IDENTIFIER_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
_FUNCTION_NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?: [A-Za-z_][A-Za-z0-9_]*)*\Z")
_FUNCTION_REF_RE = re.compile(
    r"(?:[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*::)?"
    r"[A-Za-z_][A-Za-z0-9_]*(?: [A-Za-z_][A-Za-z0-9_]*)*\Z"
)
_COMPOSITION_NAME_HINT = (
    "Expected a function name in composition chain. "
    "Use a function name after each chain step."
)


@dataclass
class Parser:
    source: str

    def __post_init__(self) -> None:
        self.lines = lex_lines(self.source)
        self.index = 0
        self._loop_depth = 0

    def parse(self) -> nodes.Program:
        usings: list[nodes.Using] = []
        module_uses: list[nodes.ModuleUse] = []
        exports: list[nodes.Export] = []
        statements: list[nodes.Statement] = []
        while not self._at_end():
            line = self._peek()
            if line.indent != 0:
                raise syntax_error("Top-level statements must not be indented.", line.span)
            if line.text.startswith("using "):
                if statements:
                    raise syntax_error(
                        "Library declarations must appear before statements.",
                        line.span,
                    )
                usings.append(self._parse_using(self._advance()))
            elif line.text.startswith("use "):
                if statements:
                    raise syntax_error(
                        "Module imports must appear before statements.",
                        line.span,
                    )
                module_uses.append(self._parse_module_use(self._advance()))
            elif line.text.startswith("Export "):
                exports.append(self._parse_export(self._advance()))
            else:
                statements.append(self._parse_statement(indent=0))
        span = usings[0].span if usings else SourceSpan(1, 1)
        return nodes.Program(
            span=span,
            usings=usings,
            module_uses=module_uses,
            exports=exports,
            statements=statements,
        )

    def _parse_block(self, indent: int) -> list[nodes.Statement]:
        body: list[nodes.Statement] = []
        while not self._at_end() and self._peek().indent == indent:
            if self._peek().text == "Otherwise:":
                break
            body.append(self._parse_statement(indent))
        if not body:
            raise syntax_error("Expected an indented block.", self._previous().span)
        return body

    def _parse_statement(self, indent: int) -> nodes.Statement:
        line = self._peek()
        if line.indent != indent:
            raise syntax_error("Unexpected indentation.", line.span)
        if line.text.startswith("Set property "):
            return self._parse_set_property(self._advance())
        if line.text.startswith("Set "):
            return self._parse_set(self._advance())
        if line.text.startswith("Show "):
            return self._parse_show(self._advance())
        if line.text.startswith("Print "):
            return self._parse_print(self._advance())
        if line.text.startswith("Call base constructor on self") or line.text.startswith("Call base method "):
            return self._parse_base_call(self._advance())
        if line.text.startswith("Call "):
            return self._parse_call(self._advance())
        if line.text.startswith("Decorate "):
            decorators = self._collect_decorators(indent)
            if (self._at_end() or self._peek().indent != indent
                    or not (self._peek().text.startswith("To ")
                            or self._peek().text.startswith("Async to ")
                            or self._peek().text.startswith("Class "))):
                raise syntax_error(
                    "Expected a function or class definition after `Decorate`.",
                    line.span,
                )
            if self._peek().text.startswith("Class "):
                return replace(
                    self._parse_class(indent),
                    decorators=decorators,
                )
            return replace(
                self._parse_function(indent),
                decorators=decorators,
            )
        if line.text.startswith("To ") or line.text.startswith("Async to "):
            return self._parse_function(indent)
        if line.text.startswith("Class "):
            return self._parse_class(indent)
        if line.text.startswith("expect "):
            return self._parse_expect_as_statement(self._advance())
        if line.text.startswith("return "):
            return self._parse_return(self._advance())
        if line.text.startswith("If "):
            return self._parse_if(indent)
        if line.text == "Try:":
            return self._parse_try(indent)
        if line.text.startswith("With ") or line.text.startswith("Async with "):
            return self._parse_with(indent)
        if line.text.startswith("Repeat for each ") or line.text.startswith("Async repeat for each "):
            return self._parse_repeat(indent)
        if line.text.startswith("Repeat while "):
            return self._parse_while(indent)
        if line.text == "break.":
            self._advance()
            if self._loop_depth == 0:
                raise syntax_error("`break.` is only valid inside a Repeat block.", line.span)
            return nodes.BreakStatement(span=line.span)
        if line.text == "continue.":
            self._advance()
            if self._loop_depth == 0:
                raise syntax_error("`continue.` is only valid inside a Repeat block.", line.span)
            return nodes.ContinueStatement(span=line.span)
        raise syntax_error("This line does not match ClearText grammar.", line.span)

    def _collect_decorators(self, indent: int) -> list[nodes.Expression]:
        decorators: list[nodes.Expression] = []
        while (not self._at_end()
               and self._peek().indent == indent
               and self._peek().text.startswith("Decorate ")):
            line = self._advance()
            match = re.fullmatch(r"Decorate (.+)\.", line.text)
            if not match:
                raise syntax_error("Expected `Decorate expression.`.", line.span)
            expression_text = match.group(1)
            decorators.append(
                self._parse_expression(
                    expression_text,
                    self._span_for(line, expression_text),
                )
            )
        return decorators

    def _parse_using(self, line: LexedLine) -> nodes.Using:
        match = re.fullmatch(
            r"using "
            r"([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)"
            r"(?:@(\d+\.\d+\.\d+))?.",
            line.text,
        )
        if not match:
            raise syntax_error("Expected `using library.`.", line.span)
        selector = match.group(1)
        version = match.group(2)
        selector_text = selector if version is None else f"{selector}@{version}"
        return nodes.Using(
            name=selector,
            version=version,
            span=self._span_for(line, selector_text),
        )

    def _parse_set(self, line: LexedLine) -> nodes.SetStatement:
        inline_match = re.fullmatch(r"Set ([A-Za-z_][A-Za-z0-9_]*) to (.+)\.", line.text)
        if inline_match:
            name = inline_match.group(1)
            expression_text = inline_match.group(2)
            return nodes.SetStatement(
                name=name,
                expression=self._parse_expression(
                    expression_text,
                    self._span_for(line, expression_text),
                ),
                span=line.span,
            )

        block_match = re.fullmatch(r"Set ([A-Za-z_][A-Za-z0-9_]*) to (.+):", line.text)
        if block_match:
            name = block_match.group(1)
            expression_text = block_match.group(2)
            body_indent = self._require_child_indent(line.indent, line)
            current_expression = self._parse_expression(
                expression_text,
                self._span_for(line, expression_text),
            )
            parsed_steps = 0
            while not self._at_end() and self._peek().indent == body_indent:
                step_line = self._advance()
                step_name = _parse_composition_step_name(step_line)
                current_expression = nodes.FunctionCall(
                    name=step_name,
                    python_name=_python_name(step_name),
                    arguments=[current_expression],
                    argument_names=[None],
                    span=step_line.span,
                )
                parsed_steps += 1
            if parsed_steps == 0:
                raise syntax_error("Expected at least one composition step in block.", line.span)
            return nodes.SetStatement(
                name=name,
                expression=current_expression,
                span=line.span,
            )

        raise syntax_error("Expected `Set name to expression.`.", line.span)

    def _parse_set_property(self, line: LexedLine) -> nodes.SetPropertyStatement:
        match = re.fullmatch(
            r"Set property ([A-Za-z_][A-Za-z0-9_]*) on (.+?) to (.+)\.",
            line.text,
        )
        if not match:
            raise syntax_error(
                "Expected `Set property name on object to expression.`.",
                line.span,
            )
        target_text = match.group(2)
        value_text = match.group(3)
        return nodes.SetPropertyStatement(
            target=self._parse_expression(
                target_text,
                self._span_for(line, target_text),
            ),
            property_name=match.group(1),
            expression=self._parse_expression(
                value_text,
                self._span_for(line, value_text),
            ),
            span=line.span,
        )

    def _parse_class(self, indent: int) -> nodes.ClassDef:
        line = self._advance()
        match = re.fullmatch(
            r"Class ([A-Za-z_][A-Za-z0-9_]*)(?: from (.+))?:",
            line.text,
        )
        if not match:
            raise syntax_error(
                "Expected `Class Name:` or `Class Name from Base:`.",
                line.span,
            )
        name = match.group(1)
        base_text = match.group(2)
        base_name = None
        base_expression = None
        bases: list[object] = []
        if base_text is not None:
            base_text = base_text.strip()
            parts: list[str] = []
            depth = 0
            quote: str | None = None
            current: list[str] = []
            for character in base_text:
                if quote is not None:
                    current.append(character)
                    if character == quote:
                        quote = None
                    continue
                if character in {"'", '"'}:
                    quote = character
                    current.append(character)
                elif character in "([{":
                    depth += 1
                    current.append(character)
                elif character in ")]}":
                    depth -= 1
                    current.append(character)
                elif character == "," and depth == 0:
                    parts.append("".join(current).strip())
                    current = []
                else:
                    current.append(character)
            parts.append("".join(current).strip())
            if any(not part for part in parts):
                raise syntax_error(
                    "Expected base class names or expressions separated by commas.",
                    line.span,
                )
            for part in parts:
                if _IDENTIFIER_RE.fullmatch(part):
                    bases.append(part)
                else:
                    bases.append(self._parse_expression(
                        part,
                        self._span_for(line, part),
                    ))
            if bases and isinstance(bases[0], str):
                base_name = bases[0]
            elif bases:
                base_expression = bases[0]
        if self._at_end() or self._peek().indent <= indent:
            body_indent: int | None = None
        else:
            body_indent = self._require_child_indent(indent, line)
        fields: list[nodes.FieldDef] = []
        constructor: nodes.FunctionDef | None = None
        methods: list[nodes.FunctionDef] = []
        properties: list[nodes.FunctionDef] = []
        class_methods: list[nodes.FunctionDef] = []
        while (
            body_indent is not None
            and not self._at_end()
            and self._peek().indent == body_indent
        ):
            member_line = self._peek()
            if member_line.text.startswith("Decorate "):
                decorators = self._collect_decorators(body_indent)
                if self._at_end() or self._peek().indent != body_indent:
                    raise syntax_error(
                        "Expected a method or property after `Decorate`.",
                        member_line.span,
                    )
                decorated_line = self._advance()
                if (decorated_line.text.startswith("To ")
                        or decorated_line.text.startswith("Async to ")):
                    methods.append(replace(
                        self._parse_method(decorated_line),
                        decorators=decorators,
                    ))
                elif decorated_line.text.startswith("Class method "):
                    class_method_match = re.fullmatch(
                        r"Class method ([A-Za-z_][A-Za-z0-9_]*):",
                        decorated_line.text,
                    )
                    if not class_method_match:
                        raise syntax_error(
                            "Expected `Class method name:`. Method names must be one word.",
                            decorated_line.span,
                        )
                    class_method_name = class_method_match.group(1)
                    class_methods.append(replace(
                        self._parse_class_callable(
                            decorated_line, class_method_name, class_method_name
                        ),
                        decorators=decorators,
                    ))
                elif decorated_line.text.startswith("Property "):
                    property_match = re.fullmatch(
                        r"Property ([A-Za-z_][A-Za-z0-9_]*):",
                        decorated_line.text,
                    )
                    if not property_match:
                        raise syntax_error(
                            "Expected `Property name:`. Property names must be one word.",
                            decorated_line.span,
                        )
                    property_name = property_match.group(1)
                    property_member = replace(
                        self._parse_class_callable(
                            decorated_line, property_name, property_name
                        ),
                        decorators=decorators,
                    )
                    if property_member.expects:
                        raise syntax_error(
                            "Property getters take no parameters.",
                            decorated_line.span,
                        )
                    properties.append(property_member)
                elif decorated_line.text == "When created:":
                    constructor = replace(
                        self._parse_class_callable(
                            decorated_line, "created", "__init__"
                        ),
                        decorators=decorators,
                    )
                else:
                    raise syntax_error(
                        "Expected `To`, `Async to`, `Class method`, `Property`, "
                        "or `When created:` after `Decorate`.",
                        decorated_line.span,
                    )
            elif member_line.text.startswith("Field "):
                fields.append(self._parse_field(self._advance()))
            elif member_line.text == "When created:":
                if constructor is not None:
                    raise syntax_error(
                        "A class may define `When created:` only once.",
                        member_line.span,
                    )
                constructor = self._parse_when_created(self._advance())
            elif member_line.text.startswith("To ") or member_line.text.startswith("Async to "):
                methods.append(self._parse_method(self._advance()))
            elif member_line.text.startswith("Class method "):
                class_method_line = self._advance()
                class_method_match = re.fullmatch(
                    r"Class method ([A-Za-z_][A-Za-z0-9_]*):",
                    class_method_line.text,
                )
                if not class_method_match:
                    raise syntax_error(
                        "Expected `Class method name:`. Method names must be one word.",
                        class_method_line.span,
                    )
                class_method_name = class_method_match.group(1)
                class_methods.append(
                    self._parse_class_callable(
                        class_method_line, class_method_name, class_method_name
                    )
                )
            elif member_line.text.startswith("Property "):
                property_line = self._advance()
                property_match = re.fullmatch(
                    r"Property ([A-Za-z_][A-Za-z0-9_]*):", property_line.text
                )
                if not property_match:
                    raise syntax_error(
                        "Expected `Property name:`. Property names must be one word.",
                        property_line.span,
                    )
                property_name = property_match.group(1)
                property_member = self._parse_class_callable(
                    property_line, property_name, property_name
                )
                if property_member.expects:
                    raise syntax_error(
                        "Property getters take no parameters.", property_line.span
                    )
                properties.append(property_member)
            else:
                raise syntax_error(
                    "Expected `Field`, `When created:` or `To` inside a class.",
                    member_line.span,
                )
        return nodes.ClassDef(
            name=name,
            python_name=_python_name(name),
            fields=fields,
            constructor=constructor,
            methods=methods,
            base=base_name,
            properties=properties,
            class_methods=class_methods,
            base_expression=base_expression,
            bases=bases,
            span=line.span,
        )

    def _parse_field(self, line: LexedLine) -> nodes.FieldDef:
        match = re.fullmatch(
            r"Field ([A-Za-z_][A-Za-z0-9_]*) as "
            r"([A-Za-z_][A-Za-z0-9_]*(?:\[[A-Za-z_][A-Za-z0-9_]*\])?)"
            r"(?:, override true)?"
            r"(?:, default (.+))?\.",
            line.text,
        )
        if not match:
            raise syntax_error(
                "Expected `Field name as type.` or `Field name as type, default expression.`.",
                line.span,
            )
        default_text = match.group(3)
        return nodes.FieldDef(
            name=match.group(1),
            type_name=match.group(2),
            default=(
                self._parse_expression(
                    default_text,
                    self._span_for(line, default_text),
                )
                if default_text is not None
                else None
            ),
            override=", override true" in line.text,
            span=line.span,
        )

    def _parse_when_created(self, line: LexedLine) -> nodes.FunctionDef:
        return self._parse_class_callable(line, "created", "__init__")

    def _parse_method(self, line: LexedLine) -> nodes.FunctionDef:
        is_async = line.text.startswith("Async to ")
        match = re.fullmatch(r"(?:Async to|To) ([A-Za-z_][A-Za-z0-9_]*):", line.text)
        if not match:
            raise syntax_error(
                "Expected `To method_name:` or `Async to method_name:`. Method names must be one word.",
                line.span,
            )
        method_name = match.group(1)
        return self._parse_class_callable(line, method_name, method_name, is_async=is_async)

    def _parse_class_callable(
        self,
        line: LexedLine,
        name: str,
        python_name: str,
        *,
        is_async: bool = False,
    ) -> nodes.FunctionDef:
        body_indent = self._require_child_indent(line.indent, line)
        expects: list[nodes.Expect] = []
        capabilities: list[str] = []
        body: list[nodes.Statement] = []
        while not self._at_end() and self._peek().indent == body_indent:
            current = self._peek()
            if current.text.startswith("expect "):
                expects.append(self._parse_expect(self._advance()))
            elif current.text.startswith("Needs "):
                capabilities.extend(self._parse_needs(self._advance()))
            else:
                body.append(self._parse_statement(body_indent))
        if not body:
            raise syntax_error(
                "Class members must contain at least one statement.",
                line.span,
            )
        return nodes.FunctionDef(
            name=name,
            python_name=python_name,
            expects=expects,
            body=body,
            is_async=is_async,
            capabilities=capabilities,
            span=line.span,
        )

    def _parse_module_use(self, line: LexedLine) -> nodes.ModuleUse:
        match = re.fullmatch(
            r"use ([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)\.",
            line.text,
        )
        if not match:
            raise syntax_error("Expected `use module.path.`.", line.span)
        name = match.group(1)
        return nodes.ModuleUse(name=name, span=self._span_for(line, name))

    def _parse_export(self, line: LexedLine) -> nodes.Export:
        class_match = re.fullmatch(
            r"Export class ([A-Za-z_][A-Za-z0-9_]*)\.",
            line.text,
        )
        if class_match:
            class_name = class_match.group(1)
            return nodes.Export(
                function_name=class_name,
                kind="class",
                span=self._span_for(line, class_name),
            )
        value_match = re.fullmatch(
            r"Export value ([A-Za-z_][A-Za-z0-9_]*)\.",
            line.text,
        )
        if value_match:
            value_name = value_match.group(1)
            return nodes.Export(
                function_name=value_name,
                kind="value",
                span=self._span_for(line, value_name),
            )
        match = re.fullmatch(
            r"Export ([A-Za-z_][A-Za-z0-9_]*(?: [A-Za-z_][A-Za-z0-9_]*)*)\.",
            line.text,
        )
        if not match:
            raise syntax_error(
                "Expected `Export function name.`, `Export class Name.` or "
                "`Export value name.`.",
                line.span,
            )
        function_name = match.group(1)
        return nodes.Export(
            function_name=function_name,
            kind="function",
            span=self._span_for(line, function_name),
        )

    def _parse_show(self, line: LexedLine) -> nodes.ShowStatement:
        match = re.fullmatch(r"Show (.+).", line.text)
        if not match:
            raise syntax_error("Expected `Show expression.`.", line.span)
        expression_text = match.group(1)
        for phrase, mode in [(" in ", "in"), (" on ", "on")]:
            split = _split_last_outside_string(expression_text, phrase)
            if split is None:
                continue
            value_text, destination_text = split
            destination_expression: nodes.Expression
            if destination_text in {"console", "terminal"}:
                destination_expression = nodes.StringLiteral(
                    value=destination_text,
                    span=self._span_for(line, destination_text),
                )
            else:
                destination_expression = self._parse_expression(
                    destination_text,
                    self._span_for(line, destination_text),
                )
            return nodes.ShowStatement(
                expression=self._parse_expression(
                    value_text,
                    self._span_for(line, value_text),
                ),
                destination=destination_expression,
                destination_mode=mode,
                span=line.span,
            )
        return nodes.ShowStatement(
            expression=self._parse_expression(
                expression_text,
                self._span_for(line, expression_text),
            ),
            span=line.span,
        )

    def _parse_base_call(self, line: LexedLine) -> nodes.BaseCallStatement:
        constructor_match = re.fullmatch(
            r"Call base constructor on self(?: with (.+))?\.", line.text
        )
        if constructor_match is not None:
            arguments_text = constructor_match.group(1)
            arguments = [
                self._parse_expression(part, self._span_for(line, part))
                for part in (_split_arguments(arguments_text) if arguments_text else [])
            ]
            return nodes.BaseCallStatement(
                method_name=None,
                arguments=arguments,
                span=line.span,
            )
        method_match = re.fullmatch(
            r"Call base method ([A-Za-z_][A-Za-z0-9_]*) on self(?: with (.+))?\.",
            line.text,
        )
        if method_match is None:
            raise syntax_error(
                "Expected `Call base constructor on self [with arguments].` or "
                "`Call base method name on self [with arguments].`.",
                line.span,
            )
        arguments_text = method_match.group(2)
        arguments = [
            self._parse_expression(part, self._span_for(line, part))
            for part in (_split_arguments(arguments_text) if arguments_text else [])
        ]
        return nodes.BaseCallStatement(
            method_name=method_match.group(1),
            arguments=arguments,
            span=line.span,
        )

    def _parse_call(self, line: LexedLine) -> nodes.CallStatement:
        match = re.fullmatch(r"Call (.+).", line.text)
        if not match:
            raise syntax_error("Expected `Call expression.`.", line.span)
        expression_text = match.group(1)
        return nodes.CallStatement(
            expression=self._parse_expression(
                expression_text,
                self._span_for(line, expression_text),
            ),
            span=line.span,
        )

    def _parse_print(self, line: LexedLine) -> nodes.ShowStatement:
        match = re.fullmatch(r"Print (.+).", line.text)
        if not match:
            raise syntax_error("Expected `Print expression.`.", line.span)
        expression_text = match.group(1)
        return nodes.ShowStatement(
            expression=self._parse_expression(
                expression_text,
                self._span_for(line, expression_text),
            ),
            destination=nodes.StringLiteral(
                value="console",
                span=self._span_for(line, "Print"),
            ),
            destination_mode="in",
            span=line.span,
        )

    def _parse_function(self, indent: int) -> nodes.FunctionDef:
        line = self._advance()
        is_async = line.text.startswith("Async to ")
        match = re.fullmatch(r"(?:Async to|To) (.+):", line.text)
        if not match:
            raise syntax_error("Expected `To function name:` or `Async to function name:`.", line.span)
        name = match.group(1)
        if not _FUNCTION_NAME_RE.fullmatch(name):
            raise syntax_error(
                "Function names must contain only words separated by single spaces.",
                line.span,
            )
        body_indent = self._require_child_indent(indent, line)
        expects: list[nodes.Expect] = []
        capabilities: list[str] = []
        body: list[nodes.Statement] = []
        while not self._at_end() and self._peek().indent == body_indent:
            current = self._peek()
            if current.text.startswith("expect "):
                expects.append(self._parse_expect(self._advance()))
            elif current.text.startswith("Needs "):
                capabilities.extend(self._parse_needs(self._advance()))
            else:
                body.append(self._parse_statement(body_indent))
        if not body:
            raise syntax_error("Function definitions must contain at least one statement.", line.span)
        return nodes.FunctionDef(
            name=name,
            python_name=_python_name(name),
            expects=expects,
            body=body,
            is_async=is_async,
            capabilities=capabilities,
            span=line.span,
        )

    def _parse_needs(self, line: LexedLine) -> list[str]:
        match = re.fullmatch(r"Needs (.+)\.", line.text)
        if not match:
            raise syntax_error("Expected `Needs capability.` or `Needs a and b.`.", line.span)
        raw = match.group(1).strip()
        if not raw:
            raise syntax_error("`Needs` requires at least one capability.", line.span)
        capabilities: list[str] = []
        for part in raw.split(" and "):
            name = part.strip()
            if name not in ALLOWED_CAPABILITIES:
                raise syntax_error(
                    "Unknown capability `" + name + "`. Allowed: "
                    + ", ".join(ALLOWED_CAPABILITIES)
                    + ".",
                    line.span,
                )
            if name not in capabilities:
                capabilities.append(name)
        return capabilities

    def _parse_expect(self, line: LexedLine) -> nodes.Expect:
        match = re.fullmatch(
            r"expect ([A-Za-z_][A-Za-z0-9_]*) as "
            r"([A-Za-z_][A-Za-z0-9_]*(?:\[[A-Za-z_][A-Za-z0-9_]*\])?).",
            line.text,
        )
        if not match:
            raise syntax_error("Expected `expect name as type.`.", line.span)
        return nodes.Expect(name=match.group(1), type_name=match.group(2), span=line.span)

    def _parse_expect_as_statement(self, line: LexedLine) -> nodes.Statement:
        raise syntax_error("`expect` is only valid inside a function definition.", line.span)

    def _parse_return(self, line: LexedLine) -> nodes.ReturnStatement:
        match = re.fullmatch(r"return (.+).", line.text)
        if not match:
            raise syntax_error("Expected `return expression.`.", line.span)
        expression_text = match.group(1)
        return nodes.ReturnStatement(
            expression=self._parse_expression(
                expression_text,
                self._span_for(line, expression_text),
            ),
            span=line.span,
        )

    def _parse_if(self, indent: int) -> nodes.IfStatement:
        line = self._advance()
        match = re.fullmatch(r"If (.+):", line.text)
        if not match:
            raise syntax_error("Expected `If expression:`.", line.span)
        body_indent = self._require_child_indent(indent, line)
        then_body = self._parse_block(body_indent)
        otherwise_body: list[nodes.Statement] = []
        if (
            not self._at_end()
            and self._peek().indent == indent
            and self._peek().text == "Otherwise:"
        ):
            otherwise_line = self._advance()
            otherwise_indent = self._require_child_indent(indent, otherwise_line)
            otherwise_body = self._parse_block(otherwise_indent)
        expression_text = match.group(1)
        return nodes.IfStatement(
            condition=self._parse_expression(
                expression_text,
                self._span_for(line, expression_text),
            ),
            then_body=then_body,
            otherwise_body=otherwise_body,
            span=line.span,
        )

    def _parse_repeat(self, indent: int) -> nodes.RepeatStatement:
        line = self._advance()
        is_async = line.text.startswith("Async repeat for each ")
        match = re.fullmatch(
            r"(?:Async repeat|Repeat) for each ([A-Za-z_][A-Za-z0-9_]*) in (.+):",
            line.text,
        )
        if not match:
            raise syntax_error("Expected `Repeat for each item in collection:`.", line.span)
        body_indent = self._require_child_indent(indent, line)
        self._loop_depth += 1
        try:
            body = self._parse_block(body_indent)
        finally:
            self._loop_depth -= 1
        collection_text = match.group(2)
        return nodes.RepeatStatement(
            item_name=match.group(1),
            collection=self._parse_expression(
                collection_text,
                self._span_for(line, collection_text),
            ),
            body=body,
            is_async=is_async,
            span=line.span,
        )

    def _parse_while(self, indent: int) -> nodes.WhileStatement:
        line = self._advance()
        match = re.fullmatch(r"Repeat while (.+):", line.text)
        if not match:
            raise syntax_error("Expected `Repeat while condition:`.", line.span)
        body_indent = self._require_child_indent(indent, line)
        self._loop_depth += 1
        try:
            body = self._parse_block(body_indent)
        finally:
            self._loop_depth -= 1
        condition_text = match.group(1)
        return nodes.WhileStatement(
            condition=self._parse_expression(
                condition_text,
                self._span_for(line, condition_text),
            ),
            body=body,
            span=line.span,
        )

    def _parse_try(self, indent: int) -> nodes.TryStatement:
        line = self._advance()
        if line.text != "Try:":
            raise syntax_error("Expected `Try:`.", line.span)
        try_indent = self._require_child_indent(indent, line)
        try_body = self._parse_block(try_indent)
        hand_line_re = re.compile(
            r"Otherwise(?: on .+| with [A-Za-z_][A-Za-z0-9_]*)?:"
        )
        if (
            self._at_end()
            or self._peek().indent != indent
            or hand_line_re.fullmatch(self._peek().text) is None
        ):
            raise syntax_error("`Try` requires an `Otherwise:` block.", line.span)
        handlers: list[nodes.TryHandler] = []
        while (
            not self._at_end()
            and self._peek().indent == indent
            and hand_line_re.fullmatch(self._peek().text) is not None
        ):
            otherwise_line = self._advance()
            type_expression = None
            error_name = None
            generic_match = re.fullmatch(
                r"Otherwise(?: with ([A-Za-z_][A-Za-z0-9_]*))?:",
                otherwise_line.text,
            )
            if generic_match:
                error_name = generic_match.group(1)
            else:
                named_match = re.fullmatch(
                    r"Otherwise on (.+) with ([A-Za-z_][A-Za-z0-9_]*):",
                    otherwise_line.text,
                )
                plain_match = re.fullmatch(
                    r"Otherwise on (.+):",
                    otherwise_line.text,
                )
                if named_match:
                    type_text = named_match.group(1)
                    error_name = named_match.group(2)
                elif plain_match:
                    type_text = plain_match.group(1)
                else:
                    raise syntax_error(
                        "Expected `Otherwise:`, `Otherwise with name:`, "
                        "`Otherwise on type:`, or `Otherwise on type with name:`.",
                        otherwise_line.span,
                    )
                type_expression = self._parse_expression(
                    type_text,
                    self._span_for(otherwise_line, type_text),
                )
            otherwise_indent = self._require_child_indent(indent, otherwise_line)
            otherwise_body = self._parse_block(otherwise_indent)
            handlers.append(
                nodes.TryHandler(
                    type_expression=type_expression,
                    error_name=error_name,
                    body=otherwise_body,
                    span=otherwise_line.span,
                )
            )
        if len(handlers) == 1 and handlers[0].type_expression is None:
            return nodes.TryStatement(
                try_body=try_body,
                otherwise_body=handlers[0].body,
                span=line.span,
                error_name=handlers[0].error_name,
            )
        return nodes.TryStatement(
            try_body=try_body,
            otherwise_body=[],
            span=line.span,
            error_name=None,
            handlers=handlers,
        )

    def _parse_with(self, indent: int) -> nodes.WithStatement:
        line = self._advance()
        is_async = line.text.startswith("Async with ")
        match = re.fullmatch(
            r"(?:Async with|With) (.+) as ([A-Za-z_][A-Za-z0-9_]*):", line.text
        )
        if not match:
            raise syntax_error("Expected `With expression as name:`.", line.span)
        body_indent = self._require_child_indent(indent, line)
        body = self._parse_block(body_indent)
        manager_text = match.group(1)
        binding_name = match.group(2)
        return nodes.WithStatement(
            manager=self._parse_expression(
                manager_text,
                self._span_for(line, manager_text),
            ),
            binding_name=binding_name,
            body=body,
            is_async=is_async,
            span=line.span,
        )

    def _parse_expression(self, text: str, span: SourceSpan) -> nodes.Expression:
        text = text.strip()
        arrow_parts = _split_arrow_composition_chain(text)
        if len(arrow_parts) > 1:
            if not _is_valid_composition_shorthand(text, arrow_parts):
                raise syntax_error(_COMPOSITION_NAME_HINT, span)
            chain_parts = arrow_parts
        else:
            pipe_parts = _split_pipe_composition_chain(text)
            if len(pipe_parts) > 1:
                if not _is_valid_composition_shorthand(text, pipe_parts):
                    raise syntax_error(_COMPOSITION_NAME_HINT, span)
                chain_parts = pipe_parts
            else:
                chain_parts = _split_composition_chain(text)
                if len(chain_parts) == 1:
                    colon_parts = _split_colon_composition_chain(text)
                    if len(colon_parts) > 1:
                        if not _is_valid_composition_shorthand(text, colon_parts):
                            raise syntax_error(_COMPOSITION_NAME_HINT, span)
                        chain_parts = colon_parts
                    else:
                        semicolon_parts = _split_semicolon_composition_chain(text)
                        if len(semicolon_parts) > 1:
                            if not _is_valid_composition_shorthand(text, semicolon_parts):
                                raise syntax_error(_COMPOSITION_NAME_HINT, span)
                            chain_parts = semicolon_parts
                        else:
                            shorthand_parts = _split_composition_chain_without_then(text)
                            if _is_valid_composition_shorthand(text, shorthand_parts):
                                chain_parts = shorthand_parts
        if len(chain_parts) > 1:
            offsets = _part_offsets(text, chain_parts)
            current = self._parse_expression(
                chain_parts[0],
                _offset_span(span, offsets[0]),
            )
            for part, offset in zip(chain_parts[1:], offsets[1:]):
                normalized_part = _strip_leading_composition_joiner(part)
                if not _FUNCTION_NAME_RE.fullmatch(normalized_part):
                    raise syntax_error(
                        _COMPOSITION_NAME_HINT,
                        _offset_span(span, offset),
                    )
                current = nodes.FunctionCall(
                    name=normalized_part,
                    python_name=_python_name(normalized_part),
                    arguments=[current],
                    argument_names=[None],
                    span=_offset_span(span, offset),
                )
            return current
        for phrase, operator in [
            (" is equal to ", "=="),
            (" is greater than ", ">"),
            (" is less than ", "<"),
        ]:
            split = _split_last_outside_string(text, phrase)
            if split:
                left, right = split
                return nodes.BinaryExpression(
                    left=self._parse_expression(left, span),
                    operator=operator,
                    right=self._parse_expression(
                        right,
                        _offset_span(span, len(left) + len(phrase)),
                    ),
                    span=span,
                )
        for phrase, operator in [(" plus ", "+"), (" minus ", "-")]:
            split = _split_last_outside_string(text, phrase)
            if split:
                left, right = split
                return nodes.BinaryExpression(
                    left=self._parse_expression(left, span),
                    operator=operator,
                    right=self._parse_expression(
                        right,
                        _offset_span(span, len(left) + len(phrase)),
                    ),
                    span=span,
                )
        for phrase, operator in [(" times ", "*"), (" divided by ", "/")]:
            split = _split_last_outside_string(text, phrase)
            if split:
                left, right = split
                return nodes.BinaryExpression(
                    left=self._parse_expression(left, span),
                    operator=operator,
                    right=self._parse_expression(
                        right,
                        _offset_span(span, len(left) + len(phrase)),
                    ),
                    span=span,
                )
        if text.startswith("yield all from "):
            inner_text = text[len("yield all from "):]
            return nodes.YieldFromExpression(
                expression=self._parse_expression(
                    inner_text,
                    _offset_span(span, len("yield all from ")),
                ),
                span=span,
            )
        if text == "yield nothing":
            return nodes.YieldExpression(expression=None, span=span)
        if text.startswith("yield value "):
            inner_text = text[len("yield value "):]
            return nodes.YieldExpression(
                expression=self._parse_expression(
                    inner_text,
                    _offset_span(span, len("yield value ")),
                ),
                span=span,
            )
        if text.startswith("await value "):
            inner_text = text[len("await value "):]
            return nodes.AwaitExpression(
                expression=self._parse_expression(
                    inner_text,
                    _offset_span(span, len("await value ")),
                ),
                span=span,
            )
        property_match = re.fullmatch(r"property ([A-Za-z_][A-Za-z0-9_]*) on (.+)", text)
        if property_match:
            property_name = property_match.group(1)
            collection_text = property_match.group(2)
            if not _IDENTIFIER_RE.fullmatch(property_name):
                raise syntax_error("Expected `property name on object`.", span)
            collection_offset = text.index(collection_text)
            return nodes.PropertyAccess(
                collection=self._parse_expression(
                    collection_text,
                    _offset_span(span, collection_offset),
                ),
                property_name=property_name,
                span=span,
            )
        method_match = re.fullmatch(r"method ([A-Za-z_][A-Za-z0-9_]*) on (.+)", text)
        if method_match:
            method_name = method_match.group(1)
            collection_and_args = method_match.group(2)
            split_method_args = _split_last_outside_string(collection_and_args, " with ")
            if split_method_args is None:
                collection_text = collection_and_args
                argument_text = None
            else:
                collection_text, argument_text = split_method_args
            collection_offset = text.index(collection_text)
            arguments: list[nodes.Expression] = []
            argument_names: list[str | None] = []
            if argument_text is not None:
                search_start = collection_offset + len(collection_text)
                for raw_argument in _split_arguments(argument_text):
                    argument = raw_argument.strip()
                    offset = text.index(argument, search_start)
                    argument_span = _offset_span(span, offset)
                    named = _split_named_argument(argument)
                    if named is None:
                        arguments.append(self._parse_expression(argument, argument_span))
                        argument_names.append(None)
                    else:
                        arg_name, arg_value = named
                        arguments.append(self._parse_expression(arg_value, argument_span))
                        argument_names.append(arg_name)
                    search_start = offset + len(argument)
            return nodes.MethodCall(
                collection=self._parse_expression(
                    collection_text,
                    _offset_span(span, collection_offset),
                ),
                method_name=method_name,
                arguments=arguments,
                argument_names=argument_names,
                span=span,
            )
        call = _split_last_outside_string(text, " using ")
        if call:
            name, argument_text = call
            if not _FUNCTION_REF_RE.fullmatch(name):
                raise syntax_error("Function call names must contain only words.", span)
            arguments: list[nodes.Expression] = []
            argument_names: list[str | None] = []
            for raw_argument in _split_arguments(argument_text):
                argument = raw_argument.strip()
                offset = text.index(argument)
                argument_span = _offset_span(span, offset)
                named = _split_named_argument(argument)
                if named is None:
                    arguments.append(self._parse_expression(argument, argument_span))
                    argument_names.append(None)
                    continue
                arg_name, arg_value = named
                arguments.append(self._parse_expression(arg_value, argument_span))
                argument_names.append(arg_name)
            return nodes.FunctionCall(
                name=name,
                python_name=_python_name(name),
                arguments=arguments,
                argument_names=argument_names,
                span=span,
            )
        if text.startswith("[") and text.endswith("]"):
            return self._parse_collection_literal(text, span)
        if text.startswith("{") and text.endswith("}"):
            return self._parse_collection_literal(text, span)
        map_access = _split_trailing_map_access(text)
        if map_access is not None:
            collection_text, key_text = map_access
            try:
                key_value = ast.literal_eval(key_text)
            except (SyntaxError, ValueError) as exc:
                raise syntax_error(
                    "Map field access keys must be string literals.",
                    span,
                ) from exc
            if not isinstance(key_value, str):
                raise syntax_error(
                    "Map field access keys must be string literals.",
                    span,
                )
            return nodes.MapAccess(
                collection=self._parse_expression(collection_text, span),
                key=key_value,
                span=span,
            )
        if text.startswith('"'):
            try:
                value = ast.literal_eval(text)
            except (SyntaxError, ValueError) as exc:
                raise syntax_error("Invalid string literal.", span) from exc
            if not isinstance(value, str):
                raise syntax_error("Expected a string literal.", span)
            return nodes.StringLiteral(value=value, span=span)
        if text in {"true", "false"}:
            return nodes.BooleanLiteral(value=text == "true", span=span)
        if re.fullmatch(r"\d+", text):
            return nodes.IntegerLiteral(value=int(text), span=span)
        if re.fullmatch(r"\d+\.\d+", text):
            return nodes.FloatLiteral(value=float(text), span=span)
        callback_match = re.fullmatch(r"callback (.+)", text)
        if callback_match:
            function_name = callback_match.group(1)
            if not _FUNCTION_NAME_RE.fullmatch(function_name):
                raise syntax_error("Expected `callback function name`.", span)
            return nodes.FunctionReference(
                source_name=function_name,
                python_name=_python_name(function_name),
                span=span,
            )
        if _IDENTIFIER_RE.fullmatch(text):
            return nodes.Identifier(name=text, span=span)
        if _FUNCTION_NAME_RE.fullmatch(text):
            return nodes.FunctionCall(
                name=text,
                python_name=_python_name(text),
                arguments=[],
                argument_names=[],
                span=span,
            )
        raise syntax_error("This expression does not match ClearText grammar.", span)

    def _parse_collection_literal(self, text: str, span: SourceSpan) -> nodes.Expression:
        try:
            value = json.loads(text)
        except json.JSONDecodeError as exc:
            if text.startswith("[") and text.endswith("]"):
                list_literal = self._parse_list_literal(text, span)
                if list_literal is not None:
                    return list_literal
            if text.startswith("{") and text.endswith("}"):
                record_literal = self._parse_record_literal(text, span)
                if record_literal is not None:
                    return record_literal
            raise syntax_error("Invalid collection literal.", span) from exc
        expression = _json_value_to_expression(value, span)
        if expression is None:
            raise syntax_error("Collection literals must use JSON-compatible values.", span)
        return expression

    def _parse_list_literal(
        self,
        text: str,
        span: SourceSpan,
    ) -> nodes.ListLiteral | None:
        inner = text[1:-1].strip()
        if not inner:
            return nodes.ListLiteral(items=[], span=span)
        raw_items = _split_map_entries(inner)
        if raw_items is None:
            return None
        items: list[nodes.Expression] = []
        for raw_item in raw_items:
            item = raw_item.strip()
            if not item:
                return None
            items.append(self._parse_expression(item, span))
        return nodes.ListLiteral(items=items, span=span)

    def _parse_record_literal(
        self,
        text: str,
        span: SourceSpan,
    ) -> nodes.MapLiteral | None:
        inner = text[1:-1].strip()
        if not inner:
            return nodes.MapLiteral(entries=[], span=span)
        entries: list[tuple[str, nodes.Expression]] = []
        raw_entries = _split_map_entries(inner)
        if raw_entries is None:
            return None
        for raw_entry in raw_entries:
            entry = _split_map_entry(raw_entry)
            if entry is None:
                return None
            key_text, value_text = entry
            key = _parse_map_key_token(key_text)
            if key is None or not value_text:
                return None
            entries.append((key, self._parse_expression(value_text, span)))
        return nodes.MapLiteral(entries=entries, span=span)

    def _require_child_indent(self, parent_indent: int, line: LexedLine) -> int:
        if self._at_end() or self._peek().indent <= parent_indent:
            raise syntax_error("Expected an indented block.", line.span)
        return self._peek().indent

    def _span_for(self, line: LexedLine, text: str) -> SourceSpan:
        offset = line.text.index(text)
        return SourceSpan(line.line_no, line.column + offset, len(text))

    def _peek(self) -> LexedLine:
        return self.lines[self.index]

    def _previous(self) -> LexedLine:
        return self.lines[self.index - 1]

    def _advance(self) -> LexedLine:
        line = self.lines[self.index]
        self.index += 1
        return line

    def _at_end(self) -> bool:
        return self.index >= len(self.lines)


def parse_source(source: str) -> nodes.Program:
    return Parser(source).parse()


def _python_name(name: str) -> str:
    return name.replace(" ", "_")


def _offset_span(span: SourceSpan, offset: int) -> SourceSpan:
    return SourceSpan(span.line, span.column + offset, max(span.length - offset, 1))


def _split_last_outside_string(text: str, phrase: str) -> tuple[str, str] | None:
    in_string = False
    escaped = False
    matches: list[int] = []
    depth = 0
    index = 0
    while index < len(text):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
            continue
        if char == '"':
            in_string = True
            index += 1
            continue
        if char in "([{":
            depth += 1
            index += 1
            continue
        if char in ")]}":
            depth = max(depth - 1, 0)
            index += 1
            continue
        if depth == 0 and text.startswith(phrase, index):
            matches.append(index)
            index += len(phrase)
            continue
        index += 1
    if not matches:
        return None
    split_at = matches[-1]
    return text[:split_at].strip(), text[split_at + len(phrase) :].strip()


def _split_arguments(text: str) -> list[str]:
    args: list[str] = []
    start = 0
    in_string = False
    escaped = False
    depth = 0
    index = 0
    while index < len(text):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
            continue
        if char == '"':
            in_string = True
            index += 1
            continue
        if char in "[{":
            depth += 1
            index += 1
            continue
        if char in "]}":
            depth = max(depth - 1, 0)
            index += 1
            continue
        if depth == 0 and char == ",":
            args.append(text[start:index].strip())
            index += 1
            start = index
            continue
        if depth == 0 and text.startswith(" and ", index) and text[start:index].strip():
            args.append(text[start:index].strip())
            index += 5
            start = index
            continue
        index += 1
    args.append(_strip_leading_argument_joiner(text[start:].strip()))
    args = [_strip_leading_argument_joiner(arg) for arg in args]
    if any(not arg for arg in args):
        raise syntax_error("Function call arguments cannot be empty.", SourceSpan(1, 1))
    return args


def _split_named_argument(text: str) -> tuple[str, str] | None:
    split = _split_last_outside_string(text, " as ")
    if split is None:
        return None
    name, value = split
    if not _IDENTIFIER_RE.fullmatch(name):
        return None
    if not value:
        raise syntax_error("Named arguments require a value expression.", SourceSpan(1, 1))
    return name, value


def _split_map_entries(text: str) -> list[str] | None:
    entries: list[str] = []
    start = 0
    in_string = False
    escaped = False
    depth = 0
    index = 0
    while index < len(text):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
            continue
        if char == '"':
            in_string = True
            index += 1
            continue
        if char in "[{":
            depth += 1
            index += 1
            continue
        if char in "]}":
            depth = max(depth - 1, 0)
            index += 1
            continue
        if depth == 0 and char == ",":
            current = text[start:index].strip()
            if not current:
                return None
            entries.append(current)
            index += 1
            start = index
            continue
        index += 1
    current = text[start:].strip()
    if not current:
        return None
    entries.append(current)
    return entries


def _split_map_entry(text: str) -> tuple[str, str] | None:
    in_string = False
    escaped = False
    depth = 0
    for index, char in enumerate(text):
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
            continue
        if char in "[{":
            depth += 1
            continue
        if char in "]}":
            depth = max(depth - 1, 0)
            continue
        if depth == 0 and char == ":":
            return text[:index].strip(), text[index + 1 :].strip()
    return None


def _parse_map_key_token(token: str) -> str | None:
    if _IDENTIFIER_RE.fullmatch(token):
        return token
    if token.startswith('"'):
        try:
            value = ast.literal_eval(token)
        except (SyntaxError, ValueError):
            return None
        if isinstance(value, str):
            return value
    return None


def _json_value_to_expression(value, span: SourceSpan) -> nodes.Expression | None:
    if isinstance(value, str):
        return nodes.StringLiteral(value=value, span=span)
    if isinstance(value, bool):
        return nodes.BooleanLiteral(value=value, span=span)
    if isinstance(value, int):
        return nodes.IntegerLiteral(value=value, span=span)
    if isinstance(value, float):
        return nodes.FloatLiteral(value=value, span=span)
    if isinstance(value, list):
        items: list[nodes.Expression] = []
        for item in value:
            converted = _json_value_to_expression(item, span)
            if converted is None:
                return None
            items.append(converted)
        return nodes.ListLiteral(items=items, span=span)
    if isinstance(value, dict):
        entries: list[tuple[str, nodes.Expression]] = []
        for key, item in value.items():
            if not isinstance(key, str):
                return None
            converted = _json_value_to_expression(item, span)
            if converted is None:
                return None
            entries.append((key, converted))
        return nodes.MapLiteral(entries=entries, span=span)
    return None


def _strip_leading_argument_joiner(text: str) -> str:
    if text.startswith("and "):
        return text[4:].strip()
    return text


def _strip_leading_composition_joiner(text: str) -> str:
    if text.startswith("and "):
        return text[4:].strip()
    return text


def _parse_composition_step_name(line: LexedLine) -> str:
    text = line.text.strip()
    if text.startswith("- "):
        text = text[2:].strip()
    elif text.startswith("* "):
        text = text[2:].strip()
    elif text.startswith("-> "):
        text = text[3:].strip()
    elif text.startswith("|> "):
        text = text[3:].strip()
    if not text.endswith("."):
        raise syntax_error("Composition block steps must end with `.`.", line.span)
    text = text[:-1].strip()
    text = _strip_leading_composition_joiner(text)
    if not _FUNCTION_NAME_RE.fullmatch(text):
        raise syntax_error("Composition block steps must be function names.", line.span)
    return text


def _split_trailing_map_access(text: str) -> tuple[str, str] | None:
    if not text.endswith("]"):
        return None
    in_string = False
    escaped = False
    depth = 0
    for index in range(len(text) - 1, -1, -1):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
            continue
        if char == "]":
            depth += 1
            continue
        if char == "[":
            depth -= 1
            if depth == 0:
                collection_text = text[:index].strip()
                key_text = text[index + 1 : -1].strip()
                if collection_text and key_text:
                    return collection_text, key_text
                return None
    return None


def _split_composition_chain(text: str) -> list[str]:
    pieces: list[str] = []
    start = 0
    in_string = False
    escaped = False
    depth = 0
    saw_explicit_then = False
    index = 0
    while index < len(text):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
            continue
        if char == '"':
            in_string = True
            index += 1
            continue
        if char in "[{":
            depth += 1
            index += 1
            continue
        if char in "]}":
            depth = max(depth - 1, 0)
            index += 1
            continue
        if depth == 0 and text.startswith(", then ", index):
            pieces.append(text[start:index].strip())
            index += 7
            start = index
            saw_explicit_then = True
            continue
        if depth == 0 and text.startswith(" then ", index):
            pieces.append(text[start:index].strip())
            index += 6
            start = index
            saw_explicit_then = True
            continue
        if depth == 0 and saw_explicit_then and char == ",":
            pieces.append(text[start:index].strip())
            index += 1
            start = index
            continue
        index += 1
    pieces.append(text[start:].strip())
    return pieces


def _split_composition_chain_without_then(text: str) -> list[str]:
    pieces: list[str] = []
    start = 0
    in_string = False
    escaped = False
    depth = 0
    index = 0
    while index < len(text):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
            continue
        if char == '"':
            in_string = True
            index += 1
            continue
        if char in "[{":
            depth += 1
            index += 1
            continue
        if char in "]}":
            depth = max(depth - 1, 0)
            index += 1
            continue
        if depth == 0 and char == ",":
            pieces.append(text[start:index].strip())
            index += 1
            start = index
            continue
        index += 1
    pieces.append(text[start:].strip())
    return pieces


def _split_arrow_composition_chain(text: str) -> list[str]:
    pieces: list[str] = []
    start = 0
    in_string = False
    escaped = False
    depth = 0
    index = 0
    while index < len(text):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
            continue
        if char == '"':
            in_string = True
            index += 1
            continue
        if char in "[{":
            depth += 1
            index += 1
            continue
        if char in "]}":
            depth = max(depth - 1, 0)
            index += 1
            continue
        if depth == 0 and text.startswith("->", index):
            pieces.append(text[start:index].strip())
            index += 2
            start = index
            continue
        index += 1
    pieces.append(text[start:].strip())
    return pieces


def _split_pipe_composition_chain(text: str) -> list[str]:
    pieces: list[str] = []
    start = 0
    in_string = False
    escaped = False
    depth = 0
    index = 0
    while index < len(text):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
            continue
        if char == '"':
            in_string = True
            index += 1
            continue
        if char in "[{":
            depth += 1
            index += 1
            continue
        if char in "]}":
            depth = max(depth - 1, 0)
            index += 1
            continue
        if depth == 0 and text.startswith("|>", index):
            pieces.append(text[start:index].strip())
            index += 2
            start = index
            continue
        index += 1
    pieces.append(text[start:].strip())
    return pieces


def _split_colon_composition_chain(text: str) -> list[str]:
    in_string = False
    escaped = False
    depth = 0
    index = 0
    while index < len(text):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
            continue
        if char == '"':
            in_string = True
            index += 1
            continue
        if char in "[{":
            depth += 1
            index += 1
            continue
        if char in "]}":
            depth = max(depth - 1, 0)
            index += 1
            continue
        if depth == 0 and char == ":":
            if (index > 0 and text[index - 1] == ":") or (
                index + 1 < len(text) and text[index + 1] == ":"
            ):
                index += 1
                continue
            head = text[:index].strip()
            tail = text[index + 1 :].strip()
            return [head, *_split_composition_chain_without_then(tail)]
        index += 1
    return [text]


def _split_semicolon_composition_chain(text: str) -> list[str]:
    pieces: list[str] = []
    start = 0
    in_string = False
    escaped = False
    depth = 0
    index = 0
    while index < len(text):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
            continue
        if char == '"':
            in_string = True
            index += 1
            continue
        if char in "[{":
            depth += 1
            index += 1
            continue
        if char in "]}":
            depth = max(depth - 1, 0)
            index += 1
            continue
        if depth == 0 and char == ";":
            pieces.append(text[start:index].strip())
            index += 1
            start = index
            continue
        index += 1
    pieces.append(text[start:].strip())
    return pieces


def _is_valid_composition_shorthand(text: str, parts: list[str]) -> bool:
    if len(parts) < 2:
        return False
    if any(not part for part in parts):
        return False
    # Do not reinterpret comma-separated function-call arguments as composition.
    if _split_last_outside_string(text, " using ") is not None:
        return False
    if _split_last_outside_string(text, " with ") is not None:
        return False
    for part in parts[1:]:
        normalized_part = _strip_leading_composition_joiner(part)
        if not _FUNCTION_NAME_RE.fullmatch(normalized_part):
            return False
    return True


def _split_all_outside_string(text: str, phrase: str) -> list[str]:
    pieces: list[str] = []
    start = 0
    in_string = False
    escaped = False
    depth = 0
    index = 0
    while index < len(text):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
            continue
        if char == '"':
            in_string = True
            index += 1
            continue
        if char in "[{":
            depth += 1
            index += 1
            continue
        if char in "]}":
            depth = max(depth - 1, 0)
            index += 1
            continue
        if depth == 0 and text.startswith(phrase, index):
            pieces.append(text[start:index].strip())
            index += len(phrase)
            start = index
            continue
        index += 1
    pieces.append(text[start:].strip())
    return pieces


def _part_offsets(text: str, parts: list[str]) -> list[int]:
    offsets: list[int] = []
    cursor = 0
    for part in parts:
        index = text.find(part, cursor)
        offsets.append(index if index >= 0 else cursor)
        cursor = (index if index >= 0 else cursor) + len(part)
    return offsets
