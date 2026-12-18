from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

from cleartext.errors import SourceSpan, syntax_error


class TokenKind(str, Enum):
    WORD = "WORD"
    STRING = "STRING"
    INTEGER = "INTEGER"
    FLOAT = "FLOAT"
    BOOLEAN = "BOOLEAN"
    DOT = "DOT"
    COLON = "COLON"
    COMMA = "COMMA"
    INDENT = "INDENT"
    DEDENT = "DEDENT"
    NEWLINE = "NEWLINE"
    EOF = "EOF"


@dataclass(frozen=True)
class Token:
    kind: TokenKind
    value: str
    span: SourceSpan


@dataclass(frozen=True)
class LexedLine:
    line_no: int
    indent: int
    text: str
    column: int

    @property
    def span(self) -> SourceSpan:
        return SourceSpan(self.line_no, self.column, max(len(self.text), 1))


_WORD_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")


def _strip_comment(raw_line: str) -> str:
    """Remove a `#` comment outside string literals."""
    inside = False
    escaped = False
    for index, char in enumerate(raw_line):
        if escaped:
            escaped = False
            continue
        if inside and char == "\\":
            escaped = True
            continue
        if char == '"':
            inside = not inside
            continue
        if char == "#" and not inside:
            return raw_line[:index]
    return raw_line


def lex_lines(source: str) -> list[LexedLine]:
    lines: list[LexedLine] = []
    for line_no, raw_line in enumerate(source.splitlines(), start=1):
        raw_line = _strip_comment(raw_line).rstrip()
        if "\t" in raw_line:
            raise syntax_error(
                "Tabs are not supported for indentation. Use spaces.",
                SourceSpan(line_no, 1),
            )
        stripped = raw_line.strip()
        if not stripped:
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        lines.append(LexedLine(line_no, indent, raw_line[indent:], indent + 1))
    return lines


def tokenize(source: str) -> list[Token]:
    tokens: list[Token] = []
    indent_stack = [0]

    for line in lex_lines(source):
        if line.indent > indent_stack[-1]:
            indent_stack.append(line.indent)
            tokens.append(Token(TokenKind.INDENT, "", SourceSpan(line.line_no, 1)))
        while line.indent < indent_stack[-1]:
            indent_stack.pop()
            tokens.append(Token(TokenKind.DEDENT, "", SourceSpan(line.line_no, 1)))
        if line.indent != indent_stack[-1]:
            raise syntax_error(
                "Indentation does not match any previous indentation level.",
                line.span,
            )
        tokens.extend(_tokenize_text(line.text, line.line_no, line.column))
        tokens.append(
            Token(
                TokenKind.NEWLINE,
                "",
                SourceSpan(line.line_no, line.column + len(line.text)),
            )
        )

    final_line = len(source.splitlines()) + 1
    while len(indent_stack) > 1:
        indent_stack.pop()
        tokens.append(Token(TokenKind.DEDENT, "", SourceSpan(final_line, 1)))
    tokens.append(Token(TokenKind.EOF, "", SourceSpan(final_line, 1)))
    return tokens


def _tokenize_text(text: str, line_no: int, base_column: int) -> list[Token]:
    tokens: list[Token] = []
    index = 0
    while index < len(text):
        char = text[index]
        column = base_column + index
        if char.isspace():
            index += 1
            continue
        if char == ".":
            tokens.append(Token(TokenKind.DOT, char, SourceSpan(line_no, column)))
            index += 1
            continue
        if char == ":":
            tokens.append(Token(TokenKind.COLON, char, SourceSpan(line_no, column)))
            index += 1
            continue
        if char == ",":
            tokens.append(Token(TokenKind.COMMA, char, SourceSpan(line_no, column)))
            index += 1
            continue
        if char == '"':
            value, consumed = _read_string(text[index:], line_no, column)
            tokens.append(Token(TokenKind.STRING, value, SourceSpan(line_no, column, consumed)))
            index += consumed
            continue
        number = _NUMBER_RE.match(text, index)
        if number:
            value = number.group(0)
            kind = TokenKind.FLOAT if "." in value else TokenKind.INTEGER
            tokens.append(Token(kind, value, SourceSpan(line_no, column, len(value))))
            index = number.end()
            continue
        word = _WORD_RE.match(text, index)
        if word:
            value = word.group(0)
            kind = TokenKind.BOOLEAN if value in {"true", "false"} else TokenKind.WORD
            tokens.append(Token(kind, value, SourceSpan(line_no, column, len(value))))
            index = word.end()
            continue
        raise syntax_error(f"Unexpected character `{char}`.", SourceSpan(line_no, column))
    return tokens


def _read_string(text: str, line_no: int, column: int) -> tuple[str, int]:
    escaped = False
    for index, char in enumerate(text[1:], start=1):
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        if char == '"':
            return text[: index + 1], index + 1
    raise syntax_error(
        "String literal is missing a closing quote.",
        SourceSpan(line_no, column, len(text)),
    )
