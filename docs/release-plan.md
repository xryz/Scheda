# ClearText Release Plan

This plan tracks public beta delivery and post-beta hardening.

## Current release target

`v0.7.0-beta.1`

Positioning:

- Stable Standard ClearText dialect for contributors.
- Deterministic compiler and diagnostics remain primary release criteria.
- Experimental future directions are tracked separately from beta contract docs.

## Beta release criteria

- Public beta contract documented in `docs/public-beta-standard-dialect.md`.
- Migration policy documented in `docs/migration-policy.md`.
- Beta feedback loop documented in `docs/beta-feedback-process.md`.
- Contributor workflow documented in `CONTRIBUTING.md`.
- Project evolution documented in `ROADMAP.md`.
- Changelog updated in `CHANGELOG.md`.
- RC evidence board (`docs/v1-rc-workboard.md`) remains green and auditable.
- Tests and lint pass on candidate release commit.
- CI workflow enforces lint + test on pushes and pull requests.

## Public beta checkpoints

1. Documentation contract freeze
   - README and public docs reflect Standard beta contract only.
2. Contributor kit complete
   - issue templates, PR template, contribution checklist, reproducible setup.
3. Validation pass
   - tests and lint pass with no unresolved release blockers.
4. Beta tag and notes
   - tag `v0.7.0-beta.1`, publish release notes from changelog.
5. External feedback loop active
   - weekly `beta-feedback` triage and tracked fixes for top friction themes.

## Current beta evidence (2026-05-28)

- Tag published: `v0.7.0-beta.1`
- GitHub prerelease: `https://github.com/xryz/ClearText-Lang/releases/tag/v0.7.0-beta.1`
- Quality gate snapshot:
  - `uv run ruff check .` -> `All checks passed!`
  - `uv run pytest -q` -> `447 passed in 1.28s`

## Active hardening queue (GitHub)

- Milestone: `v0.7.x hardening`
- Completed baseline issues (closed 2026-05-28):
  - `#6` parser edge-case and diagnostics hardening
  - `#7` cookbook-quality example expansion
  - `#5` integration compatibility check matrix
- Ongoing feedback loop:
  - `#4` weekly beta feedback triage kickoff
- Compatibility baseline doc: `docs/integration-compatibility-matrix.md`
- Cookbook baseline doc: `docs/cookbook-index.md`

## Architecture update (2026-12-25)

Generated Python is split into a thin main plus the shared `cleartext.runtime` prelude. The
emitter no longer packs the 791-line stdlib/helper prelude into each file; main files contain only
library imports not provided by the runtime and the converted ClearText program. The internal tools
exercise this path (30–48 line mains after recompilation).

## Internal adoption gate (2026-12-24)

A public release needs living evidence, not only a passing example catalogue:

- three or more internal tools written in ClearText and used daily/scheduled in the cabinet
  (`cleartext-tools`: PKB date auditor, harness dashboard, daily planner renderer, homelab health board);
- a maintenance record: source, commits, issues, and compiler gaps found and fixed from those tools;
- a reproducible measurement harness and runnable paper per tool, with a pinned software stack
  (`bench/environment.json`) and recorded system configuration;
- at least one user outside the author relying on an internal tool.

## After beta

Near-term hardening (`v0.7.x`):

- parser edge-case stability and diagnostics polish
- expanded, stable cookbook-style examples for common automation tasks
- integration compatibility checks across key interop libraries

Toward `v1.0`:

- sustained external contributor and user feedback
- stable Standard syntax with explicit migration policy for any future changes
- release quality based on compatibility and reliability, not feature volume

## Tracking references

- Public beta contract: `docs/public-beta-standard-dialect.md`
- Migration policy: `docs/migration-policy.md`
- Beta feedback process: `docs/beta-feedback-process.md`
- Integration compatibility matrix: `docs/integration-compatibility-matrix.md`
- Cookbook index: `docs/cookbook-index.md`
- Contributor guide: `CONTRIBUTING.md`
- Roadmap: `ROADMAP.md`
- RC progress board: `docs/v1-rc-workboard.md`
