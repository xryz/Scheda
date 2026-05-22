from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class SourceSpan:
    line: int
    column: int
    length: int = 1


@dataclass
class ClearTextError(Exception):
    code: str
    title: str
    message: str
    span: SourceSpan
    possible_fixes: list[str] = field(default_factory=list)

    def __str__(self) -> str:
        return f"Error {self.code}: {self.title}\n\n{self.message}"

    def render(self, source: str) -> str:
        lines = source.splitlines()
        source_line = lines[self.span.line - 1] if 1 <= self.span.line <= len(lines) else ""
        caret_start = max(self.span.column, 1)
        caret_len = max(self.span.length, 1)
        rendered = [
            f"Error {self.code}: {self.title}",
            "",
            f"  line {self.span.line}:",
            f"    {source_line}",
            f"    {' ' * (caret_start - 1)}{'^' * caret_len}",
            "",
            self.message,
        ]
        if self.possible_fixes:
            rendered.extend(["", "Possible fixes:"])
            rendered.extend(f"  - {fix}" for fix in self.possible_fixes)
        return "\n".join(rendered)


def syntax_error(message: str, span: SourceSpan) -> ClearTextError:
    return ClearTextError("CT1001", "Invalid syntax", message, span)


def unknown_variable(name: str, span: SourceSpan) -> ClearTextError:
    return ClearTextError(
        "CT1002",
        "Unknown variable",
        f"The name `{name}` has not been set.",
        span,
        [
            f"Set {name} before using it.",
            "Check for a spelling mistake.",
        ],
    )


def unknown_function(name: str, span: SourceSpan) -> ClearTextError:
    return ClearTextError(
        "CT1003",
        "Unknown function",
        f"The function `{name}` has not been defined.",
        span,
        [
            "Define the function with a `To ...:` block before calling it.",
            "Check for a spelling mistake.",
        ],
    )


def unknown_library(
    name: str,
    span: SourceSpan,
    available: list[str] | None = None,
) -> ClearTextError:
    available_message = "No libraries are currently available."
    if available:
        available_message = f"Use one of: {', '.join(available)}."
    return ClearTextError(
        "CT2001",
        "Unknown library",
        f"The library `{name}` is not available.",
        span,
        [
            available_message,
            "Check for a spelling mistake.",
        ],
    )


def type_error(message: str, span: SourceSpan) -> ClearTextError:
    return ClearTextError("CT2002", "Type error", message, span)


def unknown_type(name: str, span: SourceSpan) -> ClearTextError:
    return ClearTextError(
        "CT2003",
        "Unknown type",
        f"The type `{name}` is not supported.",
        span,
        [
            "Use one of: integer, float, number, string, boolean.",
            "Check for a spelling mistake.",
        ],
    )


def invalid_library_schema(name: str, details: str, span: SourceSpan) -> ClearTextError:
    return ClearTextError(
        "CT2004",
        "Invalid library schema",
        f"The library `{name}` could not be loaded from its schema. {details}",
        span,
        [
            f"Fix the `{name}` schema file.",
            "Validate required fields and field types.",
        ],
    )


def duplicate_library_using(name: str, span: SourceSpan) -> ClearTextError:
    return ClearTextError(
        "CT2005",
        "Duplicate library import",
        f"The library `{name}` is declared more than once.",
        span,
        [
            "Keep a single `using` line per library.",
            "Remove the duplicate `using` declaration.",
        ],
    )


def missing_required_option(option: str, span: SourceSpan, expected: list[str]) -> ClearTextError:
    return ClearTextError(
        "CT3004",
        "Missing required option",
        f"The current contract requires `{option}`.",
        span,
        [f"Expected one of: {', '.join(expected)}."],
    )
