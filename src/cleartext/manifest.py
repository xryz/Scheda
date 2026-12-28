"""Capability/trust declaration for the ClearText compiler package.

Inspired by Blood's `Package { name, trust, caps, deps }`. This is declarative metadata,
not a sandbox: it documents what the package is allowed to touch so release reviews and
downstream tooling can compare claims against imports.
"""
from __future__ import annotations

ALLOWED_CAPABILITIES = (
    "filesystem",
    "environment",
    "process",
    "clock",
    "network",
    "signals",
    "threads",
)

COMPILER_MANIFEST: dict[str, object] = {
    "schema_version": "compiler_manifest_v1",
    "name": "cleartext",
    "trust": "compiler",
    "capabilities": list(ALLOWED_CAPABILITIES),
    "dependencies": [],
    "notes": (
        "Declarative only. `filesystem`, `environment`, `process` and `clock` cover the "
        "compiler/CLI; `network`, `signals` and `threads` cover the bundled runtime and "
        "stdlib helpers used by generated programs."
    ),
}
