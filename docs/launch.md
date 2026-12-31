# Launch: Scheda — readable by construction

**Pre-alpha, 0.7.0b2.** Scheda is a deterministic controlled-English programming language that
compiles to readable Python. It is not an AI prompt interpreter, and it does not guess what you
meant.

## Why this exists

Most languages ask you to learn punctuation before you can say what you mean. Scheda asks for
the words: `Set total to price times rate.`, `Show total.`, `If total is greater than 100:`.
The compiler accepts a defined subset of English, rejects the rest with a source location, and
emits Python you can read and run. Generated files are thin mains importing a shared
`scheda.runtime` prelude.

## Try it

```sh
curl -fsSLO https://github.com/xryz/Scheda/releases/latest/download/install.sh
sh install.sh --repo xryz/Scheda --version 0.7.0b2
scheda --version
scheda new hello
scheda run hello/main.ct
```

Or from a checkout:

```sh
git clone https://github.com/xryz/Scheda
cd Scheda
uv sync --extra dev
uv run scheda run examples/foundations/hello.ct
uv run pytest -q
```

## What you can verify

- **863 tests** pass; `ruff check .` is clean.
- The compiler has a measured **98.5% pass rate on 749 attempted files** of the Hermes tree
  (738 compile, 11 explicit refusals, 0 parse errors) and honestly reports 2,179 files skipped
  for closure > 25.
- Five real cabinet tools are written in Scheda with a reproducible measurement harness; see
  `PAPER.md` in `xryz/Scheda-tools`.
- Six public repositories: `Scheda` (core), `Scheda-tools`, `Scheda-re` (C/decompiled-C
  reimplementation), `Scheda-solutions` (30 verified solutions), `Scheda-enhanced-ct`, and
  `Scheda-translation-ct`.

The detailed numbers and commands are in [`docs/proof.md`](proof.md).

## What is not true yet

Scheda is early pre-alpha. There is no backward-compatibility promise before 1.0, it is not
production-certified, and the Python backend is the only backend. Read
[`SECURITY.md`](../SECURITY.md) and [`docs/known-limitations.md`](known-limitations.md) before
relying on it. The capability declarations added for functions are checked against annotated
library contracts, not enforced by a sandbox.

## What we want from you

- Install it and try `scheda new hello` → `scheda run hello/main.ct`.
- File a **pain** issue: the sentence you expected to work and the error you got.
- Send a solution or a library contract you want supported.
- If you find a security or soundness problem, report it privately via `SECURITY.md`.

No ads, no telemetry, no engagement metric. If Scheda is useful, you can leave a tip on Ko-fi:
<https://ko-fi.com/kris690383>.
