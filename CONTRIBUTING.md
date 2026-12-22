# Contributing to ClearText

Thanks for contributing. Public beta is contributor-first, and we optimize for deterministic behavior, clear diagnostics, and stable Standard syntax.

## Development setup

1. Run `.\setup.ps1`.
2. Open an activated shell with `.\run.ps1 -EnvName cleartext-py312 -UseVenv`.
3. Run checks before opening a PR:
   - `uv run pytest -q`
   - `uv run ruff check .`

## Contribution expectations

- Keep PR scope to one intent.
- Prefer deterministic behavior over implicit or heuristic behavior.
- Maintain compatibility with documented Standard syntax.
- Add or update tests for every behavior change.
- Keep docs/examples aligned with implementation.

## Library contract changes

When editing schemas under `src/cleartext/libraries/schemas/`:

- Preserve stable `source_name` and `symbol_name` unless intentionally changing the public contract.
- Keep `parameter_types`, defaults, and return types explicit.
- Add compiler tests for new or changed contracts.
- Add an example when behavior is user-facing.

## Examples

Examples are part of the product surface.

- Put minimal, focused examples in `examples/foundations`, `examples/literals`, or `examples/interop`.
- Avoid hidden behavior in examples.
- Ensure examples compile and validate through existing test matrices.

## PR checklist

- [ ] Tests pass locally (`uv run pytest -q`).
- [ ] Lint passes (`uv run ruff check .`).
- [ ] Docs are updated when behavior changed.
- [ ] Added/updated tests cover the new behavior.
- [ ] PR title follows `feat|fix|docs(scope): summary` style where possible.

## Questions and proposals

- Use GitHub issues for bugs and feature requests.
- Use `Public beta feedback` issue template for install/docs/syntax friction from real beta use.
- For design proposals, link relevant docs in `docs/` and describe tradeoffs explicitly.
- Breaking-change proposals must include migration notes and align to `docs/migration-policy.md`.


## Licence and sign-off

ClearText is licensed under the Apache License, Version 2.0 (see `LICENSE`). By submitting a pull
request you agree that your contribution is licensed under those terms, and you certify it as your
own work — sign off each commit with `git commit -s` (Developer Certificate of Origin,
https://developercertificate.org).
