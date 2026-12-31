# Scheda proof surface

This page collects the measurements and reproducible commands behind the **Scheda 0.7.0b1
pre-alpha** claims. If a claim is not backed by a file, command or number here, treat it as
unverified.

## What Scheda is

Scheda is a deterministic controlled-English language that compiles to readable Python. It
accepts only source that matches its grammar, type system and loaded library contracts; it does
not infer unstated intent. Generated files are thin mains importing the shared `scheda.runtime`
prelude (`src/scheda/runtime.py`).

## Compiler coverage (measured, v34)

Snapshot: `docs/data/compile_snapshot_v34.json` — full `--project --max-closure 25` run over
`/opt/hermes-agent` (2,935 Python files), taken 2026-12-26.

| Metric | Result |
|---|---:|
| Files in tree | 2,935 |
| Attempted (closure ≤ 25) | 749 |
| `compile_ok` | 738 |
| Compile failures | 11 |
| Pass rate of attempted | 98.5% |
| Clean files | 2,928 |
| Findings | 8 |
| Parse errors | 0 |
| Skipped (closure > 25) | 2,179 |
| Wall time | 704.4 s |

The 11 remaining failures are cyclic project-module imports (`hermes_constants`/`pm.*` cycles);
the compiler refuses them rather than guessing an order. The 2,179 skipped files are the largest
remaining coverage gap. Reproduce with:

```sh
.venv/bin/python -m scheda.coverage --root /opt/hermes-agent --project --max-closure 25 \
  --json-out compile_snapshot.json --quiet
```

## Living evidence — internal tools

Five real cabinet tools are written in Scheda: `pkb_date_audit`, `harness_dashboard`,
`daily_planner_renderer`, `homelab_health_board`, and `tools_status`. The tools repo
(`https://github.com/xryz/Scheda-tools`) carries fixture tests, a pinned environment
(`bench/environment.json`), a measurement harness (`bench/measure.py`) and the runnable paper
(`PAPER.md`).

Example measured run from `PAPER.md` (PKB date auditor):

| Metric | Value |
|---|---:|
| Source size | 1,472 bytes / 35 lines |
| Generated Python | 3,934 bytes / 57 lines |
| Compile time | 253.31 ms |
| Recompile time | 254.15 ms |
| Start-to-usable | 495.55 ms |
| Run time | 524.13 ms |
| Peak RSS | 31.19 MB |
| Exit code | 0 |

Reproduce the tools checks:

```sh
git clone https://github.com/xryz/Scheda-tools
cd Scheda-tools
/opt/scheda-core/.venv/bin/python -m unittest discover -s tests -v
/opt/scheda-core/.venv/bin/python bench/measure.py --tool tools/pkb_date_audit.ct --mode cli
```

## Other measured repositories

| Repo | Check | Result |
|---|---|---:|
| `xryz/Scheda` | Full pytest suite | 863 passed |
| `xryz/Scheda` | `ruff check .` | clean |
| `xryz/Scheda-re` | `python -m unittest discover -s tests` | 98 tests OK |
| `xryz/Scheda-solutions` | `verify.py` | 30/30 catalogued solutions pass |
| `xryz/Scheda-translation-ct` | `python -m unittest discover -s tests` | 10 tests OK |
| `xryz/Scheda-tools` | `python -m unittest discover -s tests` | 9 tests OK |

## What is not proven

- Scheda is **early pre-alpha**; no backward-compatibility promise before 1.0 and no production
  certification.
- Coverage is **98.5% of 749 attempted files**, not 98.5% of the 2,935-file tree; 2,179 files are
  skipped for closure size.
- The 11 failures are refusals, not hidden passes.
- The tools measurements are single-host runs unless a cross-host note says otherwise; hardware
  and OS are recorded per result.
- No claim here is a formal proof of correctness; the proof/contract gate policy is separate
  (`docs/proof-gate.md`).

See also: [`SECURITY.md`](../SECURITY.md), [`docs/known-limitations.md`](known-limitations.md),
[`docs/launch.md`](launch.md).
