# ClearText

ClearText is a deterministic controlled-English programming language that compiles to readable Python.

It is a compiler project, not an AI prompt interpreter. ClearText only accepts source text that is valid according to its grammar, type system, and loaded library contracts. It does not infer unstated business logic, intentions, safety policies, or edge-case behavior.

This project is being vibe coded with Codex as a compiler engineering copilot.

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
cleartext transpile-python scripts/sample.py --stdout
cleartext transpile-python scripts/sample.py --allow-partial --json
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

## Syntax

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

Supported v1 statements:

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

At present, `Repeat` is intentionally stricter than the parser surface suggests: the loop source must come from an explicit iterable contract. Plain scalar values are not loopable.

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
- method calls on object values (for example `method get on payload with "name"`)
- callback references (for example `callback render status`)
- identifiers
- `plus`, `minus`, `times`, `divided by`
- `is equal to`, `is greater than`, `is less than`
- function calls such as `calculate sales tax using 24.99 and 0.06`
- function calls may use comma separators such as `calculate sales tax using 24.99, 0.06`
- named arguments may use commas such as `add numbers using right as 2, left as 1`
- explicit function composition such as `3 then increment then square`
- composition may use commas, with or without `then`, such as `3, then increment, square` or `3, increment, and square`
- composition may also use a colon lead-in, such as `3: increment, and square`
- composition may also use semicolon chaining, such as `3; increment; and square`
- composition may use pipe chaining, such as `3 |> increment |> and square`
- composition may use arrow chaining, such as `3 -> increment -> and square`
- composition may use indented chain blocks for modular note-style flow:
  - `Set result to 3:`
  - `  increment.`
  - `  and square.`
- composition blocks may also use step delimiters:
  - `  -> increment.`
  - `  |> and square.`
- `examples/composition/composition_symbol_variants.ct` demonstrates these composition styles together
- each composition step passes the previous value as a single argument

## Philosophy

ClearText makes only mechanical assumptions defined by the language, such as obvious literal types:

- `5` is an integer
- `5.2` is a float
- `"hello"` is a string
- `true` and `false` are booleans

Contract-declared types now include `object` for opaque reference-style values passed between library calls.

It does not "think through" application consequences. If duplicate email handling, database uniqueness, or another domain rule is required, that requirement must be declared by a loaded library contract.

## Architecture Direction

ClearText is being shaped as a multi-layer compiler rather than an English-only tool:

- surface syntax frontend
- typed semantic IR
- library and contract layer
- backend code generation

English-like ClearText is the first frontend. Python is the first backend. The intermediate representation is the boundary intended for future frontends, future backends, and reusable domain libraries.
IR nodes now carry deterministic IDs, and function calls carry deterministic target IDs (`local:<symbol>` or `<namespace>@<version>:<symbol>`) to support composition and tooling workflows.
IR expressions also carry resolved type metadata from the checker, so downstream tooling can consume type information directly from IR.

Library contracts are now schema-driven. Built-in contracts live under `src/cleartext/libraries/schemas/*.toml` and are loaded at compiler startup.
Schema loading now includes semantic collision validation for function source names, symbol names, and library identity (`namespace@version`).
Contracts can declare `interop_module` for Python FFI-style wrappers. When present, generated Python includes `import <interop_module>` automatically.
If a used library contract declares `python_imports`, those imports are emitted deterministically in generated Python.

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

- Phase 1: lexer, parser, AST, Set/Show/literals/variables/arithmetic, CLI, tests
- Phase 2: fuller type checker, function definitions and calls, If/Otherwise
- Phase 3: repeat loops, library registry, `using` validation, core/io libraries
- Phase 4: email/database example libraries with explicit contracts
- Phase 5: optional formatter, language server diagnostics, VS Code syntax highlighting

Release timeline and sprint/commit cadence:

- `docs/release-plan.md`

## Windows Line Endings

The repo is configured for CRLF text files on Windows:

- `.gitattributes` enforces `eol=crlf`
- `.editorconfig` sets `end_of_line=crlf`
- `setup.ps1` configures repository Git EOL defaults (`core.autocrlf=true`, `core.eol=crlf`)
