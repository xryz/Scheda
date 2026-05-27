# ClearText interop TODO goals

This branch adds practical curated Python interop examples for the standard library, NumPy/Pandas/SciPy, NiceGUI, and p5.py. The goal is to make those examples compile from ClearText vocabulary and schema data instead of helper Python modules that hide unsupported language features.

Canonical RC tracking board: `docs/v1-rc-workboard.md`.

## v1.0 RC checklist (as of 2026-05-27)

- [x] Interop syntax/features from this doc compile in curated examples.
  Evidence: `tests/test_compiler.py` example matrix coverage for interop/literals/foundations (`test_examples_compile_and_validate_clean_json`, `test_examples_emit_ir_json_stdout_clean`, `test_richer_examples_compile_and_validate`).
- [x] Serial safety policies include capability + allowlist + trust profile + rate-limit + audit hooks.
  Evidence: `test_compiles_serial_trust_profile_guarded_send_call` and `test_compiles_serial_rate_limit_and_audit_flow` in `tests/test_compiler.py`.
- [x] Error boundary and fallback model exists for interop calls.
  Evidence: `test_compiles_try_otherwise_statement` and generated `_cleartext_interop_guard` assertions in compiler tests.
- [x] Schema discoverability and diagnostics paths are present.
  Evidence: tests for `cleartext search-functions`, `cleartext libraries --check-deps`, and `cleartext run-examples` in `tests/test_compiler.py`.
- [x] Entrypoint/export and callback wiring for app-style examples is present.
  Evidence: `test_compile_file_entrypoint_export_uses_first_export`, `test_compiles_flask_callback_route_with_explicit_callback_reference`, parser callback-reference tests.
- [x] Current regression suite is green after these interop additions.
  Evidence: `uv run pytest -q` -> `447 passed in 1.17s` on 2026-05-27.

## Open blockers before v1.0 RC

- None in this doc scope. Remaining RC work is candidate-commit recertification tracked in `docs/v1-rc-workboard.md`.

Blocker closure checklists, approved RC signatures, implementation runbooks, completion audit ledger, risk register/scoreboard, and final decision evidence commands live in `docs/v1-rc-workboard.md`.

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
- `examples/literals/record_literal_payload.ct` demonstrates record-style map literals with identifier keys.
- `examples/literals/record_list_payload.ct` demonstrates record-style map literals nested inside list literals.
- `examples/literals/map_field_access.ct` demonstrates direct bracket-based map field access.
- `examples/literals/object_property_method_access.ct` demonstrates object property and method access syntax.
- `examples/foundations/try_otherwise.ct` demonstrates explicit `Try` / `Otherwise` fallback flow.
- `examples/foundations/with_object_scope.ct` demonstrates explicit object lifetime blocks with `With ... as ...:`.
- `examples/foundations/result_envelope.ct` demonstrates standard result-envelope helpers (`ok/error`, status check, value/error access).
- `examples/interop/flask_callback_route.ct` demonstrates explicit callback registration using `callback function name`.
- `examples/interop/flask_serve_modes.ct` demonstrates Flask development/production serving mode controls.
- `examples/interop/fasthtml_serve_modes.ct` demonstrates FastHTML development/production serving mode controls.
- `examples/interop/serial_command_dry_run.ct` demonstrates dry-run serial command previews before device writes.
- `examples/interop/serial_capability_guard.ct` demonstrates explicit serial capability declarations with guarded sends.
- `examples/interop/serial_policy_guard.ct` demonstrates serial policy declarations with allowlist and max-length command enforcement.
- `examples/interop/serial_trust_profile_guard.ct` demonstrates per-device serial trust profiles with port and command allowlists.
- `examples/interop/serial_rate_limit_audit.ct` demonstrates trust-profile rate limiting plus runtime audit-line/file logging hooks.
- `examples/interop/serial_policy_bundle_roundtrip.ct` demonstrates serial policy-bundle declare/save/load/select flow plus guarded send.
- `examples/interop/serial_attestation_guard_allowed.ct` demonstrates attestation policy allow-flow wiring before guarded serial send.
- `examples/interop/serial_attestation_guard_denied.ct` demonstrates attestation policy deny-flow wiring and blocked trust outcomes.
- `examples/interop/serial_permission_diagnostics.ct` demonstrates platform-aware serial port selection and permission diagnostics.
- `examples/interop/artifact_metadata_probe.ct` demonstrates typed artifact metadata objects for wave and HTML outputs.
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

## Historical blockers now closed for direct Python API examples

### 1. Object values and method calls

Many Python APIs are object-first: `Path(...).rglob(...)`, `DataFrame.mean()`, `ui.card()`, and p5/NiceGUI context managers. ClearText can now compile schema-owned expression templates for those operations and now exposes object property/method access, scoped lifetime blocks, and record-style object construction inside list literals. Remaining pressure is mostly around richer first-class object construction ergonomics for UI-heavy flows.

Needed features:

- Done: object/reference type support with contract-level `object` typing.
- Done: method-call syntax on object values (`method name on object with args`).
- Done: property/attribute access syntax on object values (`property name on object`).
- Done: optional object lifetime rules via `With expression as name:` scoped context blocks that compile to Python `with` statements.

### 2. Native list/map/table literals

ClearText now supports native list/map/record literal flows and direct map-field access for interop payload modeling.

Needed features:

- Done: list literals with typed iterable inference.
- Done: map/dictionary literals.
- Done: map field access syntax (`payload["field"]`).
- Done: record/struct-style literals (`{line: "A1", stable: true}`).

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

- Done: schema field for Python package dependencies (`requires = ["numpy", "pandas"]`).
- Done: `cleartext validate --check-deps` reports missing declared dependencies for referenced libraries before runtime.
- Done: `cleartext run-examples` skips examples that require missing declared dependencies.

### 6. Error handling

Network requests, CSV parsing, Pandas reads, and UI startup can fail. ClearText currently relies on Python exceptions from generated output.

Needed features:

- Done: `Try` / `Otherwise` block syntax for explicit fallback control flow around potentially failing operations.
- Done: standard result/error envelope type via schema-backed `result` helpers (`ok result`, `error result`, `result is ok`, `result value`, `result error`).
- Done: generated interop error boundaries for schema `python_expression` calls (`_cleartext_interop_guard`) with contextual runtime failure messages.

### 7. Multi-file/module output

NiceGUI and p5 work better when user-defined functions can be wired to framework callbacks, routes, and event handlers.

Needed features:

- Done: explicit export declarations via `Export function name.` for module surfaces.
- Done: generated module entrypoint control (`cleartext compile --entrypoint ...` or `--entrypoint-export`).
- Done: callback registration without helper-side global discovery via explicit callback references (`callback function name`) in route-registration contracts.

## Semantic vocabulary goals

- Done: first-class `aliases` on schema functions so multiple readable phrases can resolve to one implementation symbol.
- Done: `cleartext search-functions "<query>"` command that searches function `source_name`, `aliases`, and `symbol_name`.
- Done: schema function contracts support `category`, `keywords`, and `concepts` for dynamic lookup and tooling search.
- Done: generated grouped docs via `cleartext vocabulary --markdown` (with optional `--output`).
- Done: optional examples on schema entries for snippet/tooling display.
- Done: search supports concepts and examples.
