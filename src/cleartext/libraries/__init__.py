from __future__ import annotations

from dataclasses import dataclass

from cleartext.libraries import core, database, email, io


@dataclass(frozen=True)
class Library:
    name: str
    description: str
    python_imports: tuple[str, ...] = ()


REGISTRY: dict[str, Library] = {
    core.LIBRARY.name: core.LIBRARY,
    io.LIBRARY.name: io.LIBRARY,
    email.LIBRARY.name: email.LIBRARY,
    database.LIBRARY.name: database.LIBRARY,
}


def get_library(name: str) -> Library | None:
    return REGISTRY.get(name)

