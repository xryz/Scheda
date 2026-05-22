from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RequiredOption:
    name: str
    expected_values: tuple[str, ...]


@dataclass(frozen=True)
class LibraryContract:
    name: str
    description: str
    python_imports: tuple[str, ...] = ()
    required_options: tuple[RequiredOption, ...] = ()

