# Semantic vocabulary for interop schemas

ClearText schema `source_name` values should be treated as the language-facing vocabulary, not as a literal copy of Python function names.

The Python target remains explicit in `symbol_name` or `python_expression`, but the ClearText phrase should answer: **what is the programmer trying to express?** That makes the language feel like runnable pseudocode while still compiling to deterministic Python.

## Naming rules

Prefer expanded, explanatory phrases:

- `sum linear space` instead of `numpy linspace sum`
- `mean of csv column` instead of `pandas mean csv column`
- `request url as text` instead of `fetch_url_text`
- `parse json field` instead of `json_field`
- `count rows in csv file` instead of `count_csv_rows`

Avoid exposing implementation abbreviations unless the abbreviation is the domain term users actually think with.

## Schema roles

A schema entry can now name either a direct callable or a Python expression template:

```toml
name = "scientific"
requires = ["pandas"]

[[functions]]
source_name = "mean of csv column"
symbol_name = "scientific.mean_of_csv_column"
python_expression = "float(pandas.read_csv(pathlib.Path({arg0}))[{arg1}].mean())"
```

- `source_name` is the ClearText phrase users write.
- `symbol_name` is the stable implementation identity used for diagnostics and non-template calls.
- `python_expression` is an optional compiler-owned template for APIs that need object construction, methods, generators, keyword arguments, or formatting.
- `requires` is an optional library-level dependency list for non-stdlib packages.
- `reading_level`, `assumed_knowledge`, and `domain_knowledge` are optional
  library-level reader-profile fields for generated docs and tooling.

This lets ClearText grow a semantic function table over time. The table can act like a persistent vocabulary of states and transition triggers: programs express intent in readable phrases, while the compiler/runtime resolves those phrases into concrete Python standard-library calls or third-party-library bridges.

## Design target

ClearText should gradually become a hybrid system:

- data-driven: schemas define available vocabulary and type contracts
- reader-aware: schemas can state the reading level and domain knowledge assumed by the library
- event-driven: runtime hooks can later trigger behavior from state changes or external events
- extensible finite-state-machine oriented: new schemas add new states, transitions, and callable capabilities without changing the compiler core every time

## Aliases

Schemas support first-class aliases:

```toml
source_name = "mean of csv column"
aliases = ["average csv column", "csv column average"]
symbol_name = "scientific.mean_of_csv_column"
```

Aliases preserve discoverability while allowing the canonical phrase to remain concise and readable.

## Grouped vocabulary output

Use CLI vocabulary output to generate intent-grouped docs directly from loaded schemas:

- `cleartext vocabulary` groups by `category`.
- `cleartext vocabulary --group-by concept` groups by each declared concept.
- `cleartext vocabulary --json` emits machine-readable grouped output for editor/tooling use.
- `cleartext libraries --check-deps` reports missing declared Python dependencies.
