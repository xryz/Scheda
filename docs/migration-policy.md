# ClearText Migration Policy

Status: active for public beta (`v0.7.x`)

This policy defines how syntax and behavior changes are introduced without breaking users by surprise.

## Compatibility levels

- **Stable beta contract**: content in `docs/public-beta-standard-dialect.md`.
- **Additive change**: new capability that does not break existing valid programs.
- **Breaking change**: any change that can make previously valid programs fail or behave differently.

## Rules during `v0.7.x`

1. No unannounced breaking changes to Standard beta syntax.
2. Additive changes are allowed when they include tests and docs updates.
3. Any proposed breaking change must include:
   - rationale and alternatives considered
   - migration path and examples
   - versioning impact
   - rollback plan

## Breaking-change process

1. Open proposal issue tagged `breaking-change`.
2. Reference affected syntax/contracts/examples.
3. Publish migration notes before merge.
4. Keep compatibility path for at least one beta release window when feasible.
5. Record change in `CHANGELOG.md` with explicit migration steps.

## Deprecation policy

- Deprecations must emit clear diagnostics where possible.
- Deprecation notice must appear in docs and changelog before removal.
- Removal is not allowed in the same release where deprecation is first announced, except for critical correctness/safety fixes.

## Versioning policy

- Pre-1.0 semantic intent:
  - Patch (`0.7.x`): fixes, diagnostics, docs, non-breaking behavior hardening.
  - Minor (`0.x+1.0`): additive language/library surface changes.
  - Breaking changes require explicit migration notes regardless of version increment.

## Source of truth

- Language contract: `docs/public-beta-standard-dialect.md`
- Release criteria: `docs/release-plan.md`
- Feedback loop: `docs/beta-feedback-process.md`
