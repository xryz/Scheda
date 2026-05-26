from __future__ import annotations

import re


_SET_BLOCK_PATTERN = re.compile(r"^\s*Set [A-Za-z_][A-Za-z0-9_]* to .+:\s*$")


def format_source(source: str, *, chain_delimiter: str = "->") -> str:
    if chain_delimiter not in {"->", "|>"}:
        raise ValueError("chain_delimiter must be `->` or `|>`.")

    lines = source.splitlines(keepends=True)
    if not lines:
        return source

    pending_block_parent_indent: int | None = None
    active_block_indent: int | None = None
    active_block_parent_indent: int | None = None
    changed = False

    for index, line in enumerate(lines):
        line_ending = _line_ending(line)
        content = line[:-len(line_ending)] if line_ending else line
        stripped = content.strip()
        indent = _leading_space_count(content)

        if pending_block_parent_indent is not None:
            if stripped and indent > pending_block_parent_indent:
                active_block_indent = indent
                active_block_parent_indent = pending_block_parent_indent
            pending_block_parent_indent = None

        if active_block_indent is not None and active_block_parent_indent is not None:
            if stripped and indent <= active_block_parent_indent:
                active_block_indent = None
                active_block_parent_indent = None
            elif stripped and indent == active_block_indent:
                normalized = _normalize_chain_step_line(content, chain_delimiter)
                if normalized != content:
                    lines[index] = normalized + line_ending
                    changed = True

        if _SET_BLOCK_PATTERN.fullmatch(content):
            pending_block_parent_indent = indent

    if not changed:
        return source
    return "".join(lines)


def _normalize_chain_step_line(line: str, chain_delimiter: str) -> str:
    indent = _leading_space_count(line)
    prefix = line[indent:]
    for marker in ("- ", "* ", "-> ", "|> "):
        if prefix.startswith(marker):
            return f"{' ' * indent}{chain_delimiter} {prefix[len(marker):]}"
    return line


def _line_ending(line: str) -> str:
    if line.endswith("\r\n"):
        return "\r\n"
    if line.endswith("\n"):
        return "\n"
    return ""


def _leading_space_count(text: str) -> int:
    return len(text) - len(text.lstrip(" "))
