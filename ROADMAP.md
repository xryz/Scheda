# ClearText Roadmap

This roadmap is scoped for public beta and early hardening.

## Current: v0.7.0-beta.1

Focus:

- Keep Standard ClearText syntax stable.
- Improve contributor throughput and diagnostics quality.
- Preserve deterministic compiler and CLI behavior.

Definition of done for this phase:

- Contributor workflow is documented and reproducible.
- Core parser/compiler/library tests stay green.
- Public docs reflect current supported behavior only.

## Next: v0.7.x hardening

Focus:

- Parser and error-message edge-case hardening.
- Example quality and coverage expansion for common automation tasks.
- Contract/library compatibility checks and diagnostics polish.
- Weekly public beta feedback triage with measured friction reduction.
- Migration-policy-first release discipline for any behavior changes.

Current tracking artifacts:

- GitHub milestone: `v0.7.x hardening`
- Completed baseline issues (closed 2026-05-28):
  - Issue `#6`: parser edge-case and diagnostics hardening
  - Issue `#7`: cookbook-quality example expansion
  - Issue `#5`: integration compatibility check matrix
- Active loop:
  - Issue `#4`: weekly beta feedback triage kickoff
- Baseline matrix doc: `docs/integration-compatibility-matrix.md`

## Toward v1.0

Focus:

- Freeze and maintain Standard language contract.
- Keep integrations modular and contract-driven.
- Gate 1.0 on sustained external contributor and user feedback, not feature volume.

Internal adoption gate (recorded 2026-12-24):

- Real internal ClearText tools run daily in the cabinet (`cleartext-tools`) before public release.
- Reproducible measurements and a runnable paper per tool: source size, compile/recompile time,
  start-to-usable time, memory, idle CPU, run time, pinned software stack and recorded system config.
- Compiler gaps exposed by internal tools become the next release's backlog; the fix loop is the
  evidence the language is alive.

## Out of current beta scope

- Multi-dialect surface promises.
- Speech/dictation input modes.
- Reverse transpilation as part of the core user path.

These may be revisited after beta hardening with explicit proposals and tests.
