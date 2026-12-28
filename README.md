# ClearText

> **Pre-alpha — v0.7.0b1.** ClearText will change, with **no backward-compatibility promise before
> 1.0**. It is not production-certified. Read [`SECURITY.md`](SECURITY.md) for the trust boundary
> and [`docs/known-limitations.md`](docs/known-limitations.md) for measured limits before relying
> on it.

ClearText is a deterministic controlled-English programming language that compiles to readable Python. Generated files are thin mains importing a shared `cleartext.runtime` prelude.

It is a compiler project, not an AI prompt interpreter. ClearText only accepts source text that is valid according to its grammar, type system, and loaded library contracts. It does not infer unstated business logic, intentions, safety policies, or edge-case behavior.

Development history: this project started with Codex as a compiler engineering copilot, had some Claude Code work, and now runs inside the Bionic Jarvis cabinet/PKB with DeepSeek running the agent sessions.

Status: **pre-alpha** (`v0.7.0-beta.1` / `0.7.0b1`, contributor-first). Public release uses GitHub
tags and releases; release policy is in `docs/release-plan.md`.

## Living evidence

ClearText is used daily inside the Bionic Jarvis cabinet. The internal tools repository
`forgejo_admin/cleartext-tools` contains five real tools written in ClearText — a PKB date
auditor, a harness dashboard, a daily planner renderer, a homelab health board, and a tools status
checker — with fixture tests, a reproducible measurement harness (`bench/measure.py`), a pinned
software environment (`bench/environment.json`, `environments/Dockerfile`), flake/Docker
environments, and a runnable paper (`PAPER.md`). Public release is gated on living internal
usage, not on example counts alone.

Install from a GitHub release (after the public repository exists, run from the release assets):

```sh
curl -fsSLO https://github.com/<owner>/<repo>/releases/latest/download/install.sh
sh install.sh --repo <owner>/<repo> --version 0.7.0b1
# or from a checkout:
sh scripts/install.sh --archive dist/cleartext-0.7.0b1-py3-none-any.whl --checksums dist/SHA256SUMS.txt
```

The installer verifies the wheel SHA-256 fail-closed before creating an isolated venv and
`~/.local/bin/cleartext`. `cleartext --version` prints the installed version.

Start here:

- Standard beta contract: `docs/public-beta-standard-dialect.md`
- Compiler map: `docs/compiler-architecture.md`
- IR identity contract: `docs/ir-identity-contract.md`
- Proof/contract gate policy: `docs/proof-gate.md`
- Coding-agent skill: `skills/cleartext/SKILL.md`
- Security and trust boundary: `SECURITY.md`
- Known limitations: `docs/known-limitations.md`
- Migration policy: `docs/migration-policy.md`
- Beta feedback process: `docs/beta-feedback-process.md`
- Cookbook examples: `docs/cookbook-index.md`
- Contributing guide: `CONTRIBUTING.md`
- Roadmap: `ROADMAP.md`
- Release and RC tracking: `docs/release-plan.md`, `docs/v1-rc-workboard.md`

## Install for Development

```powershell
.\setup.ps1
```

The default setup creates a Conda environment named `cleartext-py312`, builds a project-local `.venv` from that Conda Python with `uv`, and installs the package plus dev dependencies into the `.venv`.

Useful options:

```powershell
.\setup.ps1 -Recreate
.\setup.ps1 -SkipVenv
.\setup.ps1 -EnvName cleartext-dev -PythonVersion 3.12
```

## Activate and Run

Open a nested shell with Conda and `.venv` already active:

```powershell
.\run.ps1 -EnvName cleartext-py312 -UseVenv
```

Run a command through the activated environment in one step:

```powershell
.\run.ps1 -EnvName cleartext-py312 -UseVenv -Exec "cleartext compile examples/foundations/hello.ct --stdout"
.\run.ps1 -EnvName cleartext-py312 -UseVenv -Exec "python -m pytest -q"
.\run.ps1 -EnvName cleartext-py312 -UseVenv -Exec "python -c 'import sys; print(sys.version)'"
```

## 10-Minute Quickstart

```powershell
cleartext new hello
cleartext run hello/main.ct
cleartext compile examples/foundations/hello.ct --stdout
cleartext run examples/foundations/hello.ct
cleartext validate examples/foundations/hello.ct --json
cleartext run-examples examples --json
cleartext run-examples examples --json --cache
uv run pytest -q
```

## Compile a File

```powershell
cleartext compile examples/foundations/hello.ct
cleartext compile examples/foundations/hello.ct --stdout
cleartext compile examples/foundations/hello.ct --json-errors
cleartext compile examples/foundations/hello.ct --json
cleartext compile examples/foundations/hello.ct --strict-warnings
cleartext compile examples/foundations/hello.ct --emit-ir --stdout
cleartext compile examples/foundations/hello.ct --entrypoint "run app" --stdout
cleartext compile examples/foundations/hello.ct --entrypoint-export --stdout
cleartext validate examples/foundations/hello.ct
cleartext validate examples/foundations/hello.ct --json
cleartext validate examples/foundations/hello.ct --json-errors
cleartext validate examples/foundations/hello.ct --strict-warnings
cleartext validate examples/foundations/hello.ct --check-deps
cleartext generate-stub --module math --name my_math --stdout --max-functions 10
```

Without `--stdout`, the compiler writes a `.py` file next to the source file.
With `--json-errors`, compiler errors are emitted as machine-readable JSON on stderr.
`validate --json-errors` emits validation errors as machine-readable JSON on stderr.
These stderr JSON error envelopes include `ok: false` and `path` for contract parity with stdout JSON mode.
With `--json`, compile emits machine-readable success/error payloads on stdout, including deterministic output metadata (`sha256`, byte count, line count) and validation summary fields (resolved libraries, source metadata, structural counts, fingerprints) on success. JSON envelopes include `schema_version`, `command`, `compat` (endpoint contract tag), and `warnings`.
`libraries --json` includes a deterministic summary (`library_count`, `function_count`, `required_option_count`, `schema_error_count`, `registry_fingerprint`).
Compile and validate JSON error payloads include `source_excerpt` with `line_text` and `caret`.
JSON `warnings` can include soft diagnostics such as `CTW1001` (unused non-core `using` library), `CTW1002` (unused top-level variable), `CTW1003` (unused function), and `CTW1004` (unused function parameter).
`--strict-warnings` returns exit code `2` when warnings are present.
Without `--strict-warnings`, warnings are advisory and do not fail compile/validate.
When combined with `--json`, strict warning failures include the same validation `summary` shape as success payloads.
When combined with `--json-errors`, strict warning failures are emitted as JSON on stderr.
Plain `--strict-warnings` mode prints warning details and a total warning count on stderr.
`--strict-warnings` fails before writing Python or IR output files.
With `--emit-ir`, typed IR JSON is emitted instead of Python (`.ir.json` file unless `--stdout` is used).
With `--entrypoint "<function>"`, generated Python appends a `__main__` guard that calls that function.
With `--entrypoint-export`, generated Python appends a `__main__` guard for the first declared `Export ...` function.
Exit codes are stable: `0` success, `1` compile/validate error, `2` strict-warnings failure.
`validate` parses and type-checks without writing output files.
`validate --json` includes a summary with resolved library identities, source metadata (`sha256`, bytes, lines), structural counts, and deterministic AST/IR fingerprints for cache and pipeline checks.

Inspect loaded library contracts and schema load health:

```powershell
cleartext libraries
cleartext libraries --verbose
cleartext libraries --json
```

Generate an interop schema stub from a Python module:

```powershell
cleartext generate-stub --module math --name my_math --stdout --max-functions 10
cleartext generate-stub --module math --name my_math --output src/cleartext/libraries/schemas/my_math.toml
cleartext generate-stub --module some_module --name demo --stdout --unknown-params-as number
```

Search the semantic vocabulary registry:

```powershell
cleartext search-functions "json field"
cleartext search-functions "csv average" --json
cleartext search-functions "json field" --library stdlib
cleartext search-functions "normal distribution" --library cleartext.scientific@0.2.0 --json
cleartext search-functions "parse_json_field" --in symbol --json
cleartext search-functions "extract" --in keyword
cleartext search-functions "not-a-real-function" --strict
cleartext vocabulary --markdown
cleartext vocabulary --group-by concept --markdown --output docs/vocabulary.md
cleartext run-examples
cleartext run-examples examples --strict-skips
cleartext run-examples examples --json
cleartext readability examples/foundations/hello.ct
cleartext readability examples/foundations/hello.ct --json
cleartext packages
cleartext packages --json
cleartext packages --path cleartext.packages.toml --json
```

Library schemas can also define `python_expression` templates for semantic vocabulary
that needs object construction, method calls, generators, or keyword arguments without
shipping a separate helper module:

```toml
source_name = "mean of csv column"
symbol_name = "scientific.mean_of_csv_column"
parameter_types = ["string", "string"]
return_type = "float"
python_expression = "float(pandas.read_csv(pathlib.Path({arg0}))[{arg1}].mean())"
```

Schemas may declare reader-profile metadata so generated docs and tooling can show
the level of reading and domain knowledge assumed by a library:

```toml
reading_level = "technical literacy with introductory statistics"
assumed_knowledge = ["CSV data", "mean", "summary statistics"]
domain_knowledge = ["scientific Python", "quality analysis"]
```

## Public Beta Syntax

```cleartext
using core.
using io.
use helpers.math.

Set start to 3.
Set result to increment using start.
Show result.
```

```cleartext
using core.
using io.

Set price to 24.99.
Set tax_rate to 0.06.
Set tax to price times tax_rate.
Set total to price plus tax.
Show total.
```

```cleartext
using core.

To calculate sales tax:
  expect price as number.
  expect rate as number.
  return price times rate.

Set tax to calculate sales tax using 24.99 and 0.06.
```

Supported public beta statements:

- `using library.`
- `using library@version.` or `using namespace@version.`
- `use module.path.`
- `Export function name.`
- `Set name to expression.`
- `Show expression.`
- `To function name:` with indented `expect` and `return` statements
- `If expression:` and optional `Otherwise:`
- `Try:` and required `Otherwise:`
- `With expression as name:` for scoped object lifetime/context blocks
- `Repeat for each item in collection:`
- `Repeat while condition:` with optional `break.` and `continue.` inside

At present, `Repeat for each` is intentionally stricter than the parser surface suggests: the loop source must come from an explicit iterable contract. Plain scalar values are not loopable. `Repeat while` takes a boolean expression and compiles to a Python `while` loop; `break.` and `continue.` are valid only inside a Repeat block (both forms).

Example with a core library contract:

```cleartext
using core.
using io.

Set items to range numbers using 1 and 3.
Repeat for each item in items:
  Show item.
```

Supported expressions:

- strings, integers, floats, booleans
- JSON-style list and map literals (for example `[1, 2, 3]`, `{"name": "Kris"}`)
- record-style map literals with identifier keys (for example `{line: "A1", stable: true}`)
- map field access with bracket syntax (for example `payload["name"]`)
- property access on object values (for example `property keys on payload`)
- method calls on object values (for example `method get on payload with "name"`); named method arguments use `name as value` (`method poll on watch with timeout_ms as 500`)
- callback references (for example `callback render status`)
- identifiers
- `plus`, `minus`, `times`, `divided by`
- `is equal to`, `is greater than`, `is less than`
- function calls such as `calculate sales tax using 24.99 and 0.06`
- zero-parameter function calls by bare name such as `answer` (when no variable of that name is in scope)
- function calls may use comma separators such as `calculate sales tax using 24.99, 0.06`
- named arguments may use commas such as `add numbers using right as 2, left as 1`
- explicit function composition such as `3 then increment then square`
- indented composition chains with canonical step delimiter `->`:
  - `Set result to 3:`
  - `  -> increment.`
  - `  -> and square.`
- additional legacy composition variants remain accepted for compatibility in beta examples
- each composition step passes the previous value as a single argument

## Complex examples — beyond toy programs

These are complete, self-contained programs with a `To main:` entrypoint; each is compiled and executed by `tests/test_new_feature_examples.py` (see also `examples/showcases/`). They use typed parameters, reference cells/records, regex extraction, TOML/JSON contracts, byte buffers, width wrapping, and a real SHA-256 digest.

### FNV-1a checksum over UTF-8 bytes (with bitwise/wrap contracts)

```cleartext
using core.
using io.
using stdlib.
using reverse.

To fnv checksum:
  expect text as string.
  Set data to bytes from text using text.
  Set hash to 2166136261.
  Repeat for each item in data:
    Set numeric to integer from number using item.
    Set value to byte value using numeric.
    Set xored to bitwise xor using hash and value.
    Set hash to wrap unsigned using xored and 32.
    Set product to hash times 16777619.
    Set hash to wrap unsigned using product and 32.
  return hash.

To main:
  Set digest to fnv checksum using "clear text".
  Show digest.
  Set sha to sha256 of text using "clear text".
  Show sha.
```

Running it prints `9404853` and `d4cb6a46…29a4e38`.

### Log summarizer with regex extraction and JSON output

```cleartext
using core.
using io.
using stdlib.
using reverse.

To summarize logs:
  expect text as string.
  Set errors to 0.
  Set warnings to 0.
  Set lines to split text using text and "\n".
  Repeat for each log_line in lines:
    Set tag to find regular expression using log_line and "ERROR|WARN".
    If tag is equal to "ERROR":
      Set errors to errors plus 1.
    If tag is equal to "WARN":
      Set warnings to warnings plus 1.
  Set payload to {"errors": errors, "warnings": warnings}.
  return json text from value using payload.

To main:
  Set report to summarize logs using "INFO start\nERROR disk full\nWARN retry\nERROR timeout".
  Show report.
```

### TOML config round-trip

```cleartext
using core.
using io.
using stdlib.
using reverse.

To config summary:
  expect config_text as string.
  Set config to parse toml text using config_text.
  Set host to config["host"].
  Set port to config["port"].
  Set encoded_toml to toml text from value using config.
  Set payload to {"host": host, "port": port, "toml": encoded_toml}.
  return json text from value using payload.

To main:
  Set report to config summary using "host = \"node-1\"\nport = 8080".
  Show report.
```

## Philosophy

ClearText makes only mechanical assumptions defined by the language, such as obvious literal types:

- `5` is an integer
- `5.2` is a float
- `"hello"` is a string
- `true` and `false` are booleans

Contract-declared types now include `object` for opaque reference-style values passed between library calls.

It does not "think through" application consequences. If duplicate email handling, database uniqueness, or another domain rule is required, that requirement must be declared by a loaded library contract.

## Compiler Architecture

ClearText is implemented as a multi-layer compiler:

- surface syntax parser and semantic lowering
- typed semantic IR
- library and contract layer
- backend code generation

IR nodes now carry deterministic IDs, and function calls carry deterministic target IDs (`local:<symbol>` or `<namespace>@<version>:<symbol>`) to support composition and tooling workflows.
IR expressions also carry resolved type metadata from the checker, so downstream tooling can consume type information directly from IR.

Library contracts are now schema-driven. Built-in contracts live under `src/cleartext/libraries/schemas/*.toml` and are loaded at compiler startup.
Schema loading now includes semantic collision validation for function source names, symbol names, and library identity (`namespace@version`).
Contracts can declare `interop_module` for Python FFI-style wrappers. When present, generated Python includes `import <interop_module>` automatically (unless the runtime prelude already provides it).
If a used library contract declares `python_imports`, those imports are emitted deterministically in generated Python unless they are part of the shared `cleartext.runtime` prelude.

## Generated Python layout

The compiler no longer packs the runtime prelude into every main file. Each compiled file is a thin
main that starts with `from cleartext.runtime import *` followed by the converted ClearText program.
`cleartext.runtime` (shipped in the `cleartext` package at `src/cleartext/runtime.py`) holds the stdlib
imports, core helpers (`range_numbers`, byte checks, `_CTErrorText`, interop guard) and stdlib helper
definitions once. Non-stdlib library imports (for example Flask) remain in the main file. Generated
Python therefore runs with the `cleartext` package installed; the pinned benchmark environment provides it.

## Error Style

ClearText reports compiler errors with source locations:

```text
Error CT1002: Unknown variable

  line 4:
    Show total.
         ^^^^^

The name `total` has not been set.

Possible fixes:
  - Set total before using it.
  - Check for a spelling mistake.
```

Possible fixes are limited to syntax or declared-contract fixes. The compiler does not suggest domain behavior that was not declared.

## Roadmap

- Contributor-facing roadmap: `ROADMAP.md`
- Release checkpoints and RC tracking: `docs/release-plan.md`, `docs/v1-rc-workboard.md`
- Design history and future exploration docs remain under `docs/`

## Windows Line Endings

The repo is configured for CRLF text files on Windows:

- `.gitattributes` enforces `eol=crlf`
- `.editorconfig` sets `end_of_line=crlf`
- `setup.ps1` configures repository Git EOL defaults (`core.autocrlf=true`, `core.eol=crlf`)
