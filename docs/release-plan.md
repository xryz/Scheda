# ClearText Release and Commit Plan

## Why commit now

A good commit point is when a single slice is complete and verified (`pytest` + `ruff` pass), with one clear intent in the message.

Current repository state suggests a large multi-slice change set since `7eb30cd`. The next commits should be split by subsystem, not as one giant commit.

## Commit cadence

Use this cadence for consistent history:

- `feature` commit: when one behavior slice is complete and verified.
- `integration` commit: after 2-4 related feature commits pass together.
- `stabilization` commit: bug fixes only, no new surface area.
- `release` commit: version bump, changelog/release notes, final green checks.

Commit gates:

- Gate 1: all touched tests pass locally.
- Gate 2: lint passes.
- Gate 3: commit scope is one intent only.
- Gate 4: if scope drifts, split before commit.

Suggested commit message style:

- `feat(ir): lower AST to semantic IR`
- `feat(contracts): load library contracts from schema files`
- `feat(cli): add libraries inspection command`
- `fix(types): enforce iterable contract for Repeat`
- `docs(plan): add release and sprint timeline`

## Version targets

Canonical v1.0 RC progress board: `docs/v1-rc-workboard.md`.

## `v0.1.0` (Target: 2026-06-12)

Scope:

- deterministic core frontend (`Set`, `Show`, functions, `If`, `Repeat`)
- typed checker and structured errors
- AST -> IR -> Python pipeline
- schema-backed library contracts
- `cleartext libraries` diagnostics command

Release criteria:

- all tests green
- lint green
- examples compile
- README reflects current capabilities and constraints

## `v0.2.0` (Target: 2026-07-24)

Scope:

- contract namespaces and version fields
- semantic validation for schema collisions
- machine-readable diagnostics output (`cleartext libraries --json`)
- stronger IR IDs for cross-library composition
- first non-core iterable contract workflows

Release criteria:

- backward-compatible `v0.1` syntax behavior
- deterministic symbol resolution with namespace/version
- migration notes for schema format changes

## `v0.3.0` (Target: 2026-09-04)

Scope:

- second frontend prototype (non-English or domain alias pack)
- vocabulary extension model (declared nouns/verbs/proper nouns)
- composition pipeline improvements (function chaining via IR)

Release criteria:

- both frontends lower to the same IR for overlapping features
- no ambiguity fallback or guessing paths

## `v1.0.0-rc` (Target: TBD after blockers close)

Scope:

- blocker design freeze complete (approved signatures + semantics tracked in `docs/v1-rc-workboard.md`)
- blocker [A] (policy bundle storage/lookup) complete
- blocker [B] (hardware identity attestation hooks) complete
- blocker [C] (shared artifact metadata contracts) complete
- callback/entrypoint/discoverability flows stable and regression-protected
- final RC gate review from `docs/v1-rc-workboard.md`

Release criteria:

- all RC gates in `docs/v1-rc-workboard.md` marked `Done`
- full regression suite green on release candidate commit
- no open blocker item in RC workboard

RC checkpoint cadence (aligned to `docs/v1-rc-workboard.md`):

- 2026-06-03: blocker `[A]` target checkpoint (`G7` expected done)
- 2026-06-10: blocker `[B]` target checkpoint (`G8` expected done)
- 2026-06-17: blocker `[C]` target checkpoint (`G9` expected done)
- 2026-06-24: RC recertification checkpoint (`G1..G6` recertified on candidate commit)
- weekly risk review: update RC risk register and gate progress scoreboard in `docs/v1-rc-workboard.md`
- weekly tracking hygiene: append RC status changelog row in `docs/v1-rc-workboard.md` for each material gate/process change
- gate hygiene: append gate flip log row for every gate status transition in `docs/v1-rc-workboard.md`

## Sprint timeline

## Sprint 0: Stabilize current work (2026-05-22 to 2026-05-29)

Deliverables:

- split and commit current uncommitted batch into clean slices
- keep test/lint green after each slice
- close ACL/Git diagnostics note with current outcomes

## Sprint 1: `v0.1` hardening (2026-06-01 to 2026-06-12)

Deliverables:

- lock `v0.1.0` surface
- close high-signal bugs only
- publish `v0.1.0`

## Sprint 2: contract identity and diagnostics (2026-06-15 to 2026-06-26)

Deliverables:

- schema namespace/version fields
- collision checks
- diagnostics output improvements

## Sprint 3: composition and reusable units (2026-06-29 to 2026-07-10)

Deliverables:

- IR-level composition metadata
- contract-driven composition checks

## Sprint 4: `v0.2` integration and release (2026-07-13 to 2026-07-24)

Deliverables:

- integrate Sprint 2-3 features
- release `v0.2.0`

## Future design notes (captured for later planning)

1. Support-file scaffolding and boilerplate generators:
- Add dev tooling for schema and support-file generation (starting with TOML contract scaffolds).
- Evaluate modular file layout patterns for larger ClearText apps, including separation of object models and related support files.
- Keep generated boilerplate deterministic and style-enforced to preserve readability.

2. Functional readability features and grammar:
- Continue exploring functional-style composition/pipeline grammar that improves intent clarity while staying explicit.
- Keep indentation-sensitive structure and enforce formatting rules that encourage good writing form and readable flow.
- Borrow useful readability ideas from languages such as Elm/Python without importing opaque symbolic syntax that weakens approachability.

## Immediate commit split for current tree

To avoid a single oversized commit, split the current working tree like this:

1. `feat(ir): introduce semantic IR and IR-backed python backend`
2. `feat(contracts): move libraries to schema files and load contracts`
3. `feat(cli): add libraries inspection command and schema load reporting`
4. `fix(types): enforce iterable contract and stricter type validation`
5. `docs: add ACL diagnostic and release plan`

