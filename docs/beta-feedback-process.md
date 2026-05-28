# Public Beta Feedback Process

Status: active for `v0.7.x` hardening

This process turns real user feedback into deterministic, test-backed improvements.

## Goals

- Reduce time-to-first-success for new contributors.
- Catch docs/syntax/diagnostic friction early.
- Prioritize reliability and compatibility over feature sprawl.

## Intake channels

- GitHub issue template: `Public beta feedback`
- Bug reports for clear regressions or incorrect behavior.
- Feature requests for additive, non-breaking improvements.

## Triage labels

- `beta-feedback`: feedback from real beta usage
- `beta-install`: setup/runtime environment friction
- `beta-docs`: missing or confusing guidance
- `beta-syntax`: language surface or readability friction
- `beta-diagnostics`: compiler/CLI error clarity gaps
- `beta-example-gap`: missing cookbook/example coverage

## Weekly beta review loop

1. Collect new `beta-feedback` issues from last 7 days.
2. Classify each issue into one primary label from above.
3. Mark each issue as one of:
   - `fast-fix` (small docs/error-message/example change)
   - `requires-design` (needs language contract decision)
   - `defer-post-beta` (outside `v0.7.x` scope)
4. For each `fast-fix`, require:
   - reproducible command/snippet
   - test or example update
   - changelog note if user-visible
5. Publish weekly summary in release tracking:
   - issue count by label
   - resolved count
   - top 3 friction themes

## Acceptance targets for `v0.7.x`

- New-user quickstart success in <= 10 minutes on clean machine.
- No open `beta-install` issue older than 14 days without action note.
- Every merged user-facing behavior change has tests and docs updates.
- No breaking syntax changes without explicit migration plan.

## Out of scope during beta hardening

- Multi-dialect promises
- Speech/dictation interfaces
- Reverse transpilation as core workflow

Use `docs/public-beta-standard-dialect.md` as contract source of truth.
