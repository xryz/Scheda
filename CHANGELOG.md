# Changelog

All notable changes to this project are documented in this file.

## Unreleased

- Core language: `Repeat while <condition>:` loops with `break.` and `continue.` (parser, type checker, IR, compiler, and Python-source transpiler mapping of `while`, `break`, `continue`).
- Library: `reverse` schema added (C integer/bit/width/boolean/text/collection primitives) for the cleartext-re extension; `stdlib` gained `command line arguments` and `write text to file`.
- Core language: zero-parameter functions can be called by bare name in expressions (`answer`);
  type checker, IR lowering (local variable/parameter shadowing respected), and unused-function
  warning collection updated.
- README development history corrected (Codex at the start, some Claude Code, now the Hermes cabinet/PKB with DeepSeek running the sessions).

## v0.7.0-beta.1 - 2026-05-27

Public beta baseline:

- Standard syntax coverage expanded and regression-protected.
- Parser/compiler/type-checker hardening across interop and composition flows.
- Schema-driven library coverage expanded, including serial trust/attestation and artifact metadata workflows.
- Curated examples expanded across foundations, literals, and interop domains.
- RC gate evidence captured and aligned in project docs.

Contributor and release readiness:

- Public beta contract documentation added.
- Contributor onboarding and project process docs added.
- Migration policy and beta feedback process documentation added.
- CI workflow added for `ruff` + `pytest` on push/pull request.

Release publication:

- Tag published: `v0.7.0-beta.1` on 2026-05-28.
- GitHub prerelease: `https://github.com/xryz/ClearText-Lang/releases/tag/v0.7.0-beta.1`.
