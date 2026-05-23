# ClearText interop TODO goals

This branch adds practical curated Python interop examples for the standard library, NumPy/Pandas/SciPy, NiceGUI, and p5.py. The goal is to make those examples compile from ClearText vocabulary and schema data instead of helper Python modules that hide unsupported language features.

## Implemented in this slice

- Function-call interop through TOML library contracts.
- Scalar values: `number`, `integer`, `float`, `string`, `boolean`, and `unknown`.
- Iterable contracts such as `iterable[string]` for `Repeat for each ...` loops.
- Schema-level `python_expression` templates for semantic vocabulary that needs object construction, method calls, generators, or formatting.
- Stub generation with `cleartext generate-stub --module ...`, best for simple module-level functions with inspectable signatures.

## Added examples

- `examples/interop/stdlib_filesystem_walk.ct` walks files under `examples/` and filters `.ct` paths.
- `examples/interop/stdlib_fetch_and_parse.ct` fetches JSON from a URL and reads fields from the response.
- `examples/interop/stdlib_csv_parse.ct` parses CSV data with Python's standard library.
- `examples/interop/scientific_quality_analysis.ct` uses direct NumPy, Pandas, and SciPy expression templates.
- `examples/interop/nicegui_quality_dashboard.ct` builds a minimal NiceGUI dashboard.
- `examples/interop/p5_3d_box.ct` wires a minimal p5.py sketch.
- `examples/showcases/factory_quality_dashboard.ct` demonstrates a richer deterministic business-style workflow.
- `examples/literals/list_literal_repeat.ct` demonstrates native JSON-style list literals with `Repeat`.
- `examples/literals/map_literal_payload.ct` demonstrates native JSON-style map literals.
- `examples/literals/nested_json_literals.ct` demonstrates nested JSON list/map literals.
- `examples/literals/json_alias_lookup.ct` demonstrates semantic alias calls (`json field`, `read json field`) with nested key lookup.
- `examples/versioning/versioned_namespace_alias.ct` demonstrates `using namespace@version` with semantic alias lookup.
- `examples/versioning/versioned_library_csv.ct` demonstrates `using library@version` with standard-library CSV contracts.
- `examples/versioning/versioned_demo_defaults.ct` demonstrates `using namespace@version` with optional defaults and named args.
- `examples/literals/named_arguments_reordered.ct` demonstrates keyword argument ordering in local function calls.
- `examples/literals/optional_defaults_and_named_args.ct` demonstrates optional defaults and named argument reordering in one flow.
- `examples/literals/object_telemetry_flow.ct` demonstrates direct `object` creation and object-typed call chaining.
- `examples/literals/object_batch_from_list.ct` demonstrates object creation inside list-driven loops.
- `examples/showcases/feature_showcase.ct` combines list/map literals, object flow, and optional defaults in one example.
- `examples/composition/library_composition_chain.ct` demonstrates function composition chaining with library interop calls.
- `examples/composition/punctuated_calls_and_composition.ct` demonstrates comma-separated call arguments and comma-marked composition.

## Remaining blockers for direct Python API examples

### 1. Object values and method calls

Many Python APIs are object-first: `Path(...).rglob(...)`, `DataFrame.mean()`, `ui.card()`, and p5/NiceGUI context managers. ClearText can now compile schema-owned expression templates for those operations, but the language itself still does not expose object construction, property access, or method calls.

Needed features:

- Done: object/reference type support with contract-level `object` typing.
- Method-call syntax or a desugaring to helper calls.
- Property/attribute access.
- Optional object lifetime rules for UI/context-heavy libraries.

### 2. Native list/map/table literals

ClearText can loop over iterables returned by contracts, but it cannot yet express list literals, dictionaries, records, or table-like values directly.

Needed features:

- Done: list literals with typed iterable inference.
- Done: map/dictionary literals.
- Record/struct literals.
- Access syntax for record/map fields.

### 3. Optional/default arguments and keyword arguments

Python libraries often rely on defaults and keyword-only parameters. The current contract format uses fixed positional parameters only, and expression templates are the escape hatch for APIs that need defaults or keyword arguments.

Needed features:

- Done: optional parameter metadata in library contracts (`required_parameter_count` and `default_arguments`).
- Done: keyword argument call syntax in ClearText (`function using name as value`).
- Done: default value serialization in schemas for trailing optional arguments.

### 4. Better stubgen type mapping

The current stub generator intentionally stays conservative. It skips varargs/kwargs and maps unknown input annotations to `number`, which is too optimistic for broad standard-library coverage.

Needed features:

- Done: stubgen maps unknown parameters to `unknown` by default with configurable fallback (`--unknown-params-as`).
- Done: stubgen supports union/optional annotations.
- Done: stubgen maps path-like and file-like annotations to usable schema scalar types.
- Done: stubgen reports callable skip reasons in CLI output.
- Done: stubgen emits `python_expression` shims for keyword-only/default adaptation cases.

### 5. Import/package dependency metadata

Third-party examples should declare external package requirements in library schemas.

Needed features:

- Schema field for Python package dependencies, for example `requires = ["numpy", "pandas"]`.
- Done: `cleartext validate --check-deps` reports missing declared dependencies for referenced libraries before runtime.
- Done: `cleartext run-examples` skips examples that require missing declared dependencies.

### 6. Error handling

Network requests, CSV parsing, Pandas reads, and UI startup can fail. ClearText currently relies on Python exceptions from generated output.

Needed features:

- `Try` / `Otherwise` or result-style error handling.
- Standard error/result type.
- User-friendly generated error boundaries for interop calls.

### 7. Multi-file/module output

NiceGUI and p5 work better when user-defined functions can be wired to framework callbacks, routes, and event handlers.

Needed features:

- Explicit export/callback declarations.
- Generated module entrypoint control.
- Support for callback registration without requiring helper-side global discovery.

## Semantic vocabulary goals

- Done: first-class `aliases` on schema functions so multiple readable phrases can resolve to one implementation symbol.
- Done: `cleartext search-functions "<query>"` command that searches function `source_name`, `aliases`, and `symbol_name`.
- Done: schema function contracts support `category`, `keywords`, and `concepts` for dynamic lookup and tooling search.
- Done: generated grouped docs via `cleartext vocabulary --markdown` (with optional `--output`).
- Done: optional examples on schema entries for snippet/tooling display.
- Done: search supports concepts and examples.
