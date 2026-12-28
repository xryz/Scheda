# ClearText IR identity contract

Status: **current implemented behaviour**, locked by `tests/test_ir_identity.py` (2026-12-28).
This is a *descriptive* contract, not the name-independent `DefHash` Blood uses. If the contract
changes, update this file and the tests in the same commit.

## What is hashed

- **`source_sha256`** — SHA-256 of the raw source text as UTF-8. Comments, whitespace and line
  endings all change it.
- **`ast_fingerprint`** — SHA-256 of
  `json.dumps(asdict(program), sort_keys=True, separators=(",", ":"), ensure_ascii=True)`.
  `Program` dataclasses carry `SourceSpan` values, so moving code changes the fingerprint even
  when the semantic tokens are unchanged.
- **`ir_fingerprint`** — the same canonical JSON hashing over `ir.serialize_program(program)`.
  It includes IR node IDs, resolved type names, module names, and source spans.

All three are returned by `cleartext validate --json` in the `summary` object and are deterministic
for the same source and compiler version.

## IR node IDs

`ir:<kind>:<line>:<column>:<length>:<ordinal>`

- `kind` is the IR node kind (`program`, `function`, `assign`, `call`, …).
- `<line>:<column>:<length>` is the node's `SourceSpan`.
- `<ordinal>` is a per-program counter assigned by `lower_program` in deterministic traversal order.
- IDs are **stable for identical source** and **not stable across source edits or compiler
  versions**. They are not content-addressed identity and must not be persisted as a cross-version
  key.

## Hashed vs excluded (current)

| Field | In AST/IR fingerprint? |
|---|---|
| Module/library names | yes |
| Function, parameter and local names | yes |
| Declaration order | yes (lists preserve order) |
| Source spans (line/column/length) | yes |
| Resolved type names in IR | yes |
| IR node IDs / ordinals | yes (IR fingerprint) |
| Comments | not in AST; only in `source_sha256` via source text |
| Compiler version | no — hash the version separately when recording provenance |

## Consequence

- Same source + same compiler version → identical `ast_fingerprint`, `ir_fingerprint`, and node
  IDs. This is the reproducibility rule used by `bench/measure.py` and the release notes.
- Reordering declarations changes the fingerprint (it is structural order, not a set hash).
- Renaming a local variable changes the fingerprint today; a future name-independent definition
  identity (Blood-style) would be a **new** field, not a silent change to these fields.
- Formatting-only edits change `source_sha256` and the spans, therefore also the AST/IR
  fingerprints. Do not treat a fingerprint change as proof of a semantic change.

## Tests that lock it

- `tests/test_ir_identity.py`: same source twice → identical fingerprints; reordered functions →
  different; renamed local → different; IR node ID format and same-source determinism.
- `tests/test_compiler.py::test_cli_validate_json_fingerprints_are_stable` and
  `test_ir_node_ids_are_deterministic_for_same_source` remain the CLI/IR anchors.

## Not established

- No name-independent `DefHash` exists yet; no cross-version cache identity.
- `source_sha256` does not normalise line endings or whitespace.
- The AST/IR fingerprint is an identity aid, not a security signature.
