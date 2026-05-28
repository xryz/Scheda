# ClearText v1.0 RC Workboard

Last updated: 2026-05-28

This document is canonical progress board for reaching v1.0 release-candidate (RC) state.

## RC decision

Current state: `READY`

RC becomes `READY` only when all gates below are complete and verified.

## Design freeze milestone

Design freeze state: `READY FOR IMPLEMENTATION`

Meaning:

- Open blocker specs `[A]/[B]/[C]` now have approved RC signature sets and frozen behavior semantics.
- Implementation/tests for `[A]/[B]/[C]` are complete on current branch; RC candidate recertification (`G1..G6`) is now complete on current candidate reference.

## RC gates

| Gate | Status | Evidence | Notes |
| --- | --- | --- | --- |
| Interop/literals/foundations curated examples compile and validate cleanly | Done | `tests/test_compiler.py` matrices (`test_examples_compile_and_validate_clean_json`, `test_examples_emit_ir_json_stdout_clean`, `test_richer_examples_compile_and_validate`) | Covered in regression suite |
| Serial safety policy baseline (capability + allowlist + trust profile + rate-limit + audit hooks) | Done | `test_compiles_serial_trust_profile_guarded_send_call`, `test_compiles_serial_rate_limit_and_audit_flow` | Baseline policy depth available |
| Interop error boundaries and fallback controls | Done | `test_compiles_try_otherwise_statement`, `_cleartext_interop_guard` compiler assertions | Explicit failure handling path exists |
| Discoverability and dependency diagnostics (`search-functions`, `libraries --check-deps`, `run-examples`) | Done | CLI tests in `tests/test_compiler.py` | Tooling visibility path present |
| Entrypoint/export and callback wiring for app flows | Done | `test_compile_file_entrypoint_export_uses_first_export`, `test_compiles_flask_callback_route_with_explicit_callback_reference`, parser callback reference tests | Callback registration not helper-hidden |
| Full regression suite green on current branch | Done | `uv run pytest -q` -> `447 passed in 1.28s`; `uv run ruff check .` -> `All checks passed!` on 2026-05-28 | Keep this line current when rerunning |
| [A] Persistent serial policy storage/lookup vocabulary | Done | `serial_policy_bundle_roundtrip` example + compiler coverage + G7 evidence stub | Policy bundle portability now implemented and verified on current branch |
| [B] Hardware identity attestation hooks for trust gating | Done | `serial_attestation_guard_allowed/denied` examples + compiler coverage + G8 evidence stub | Attestation hooks now implemented and regression-checked on current branch |
| [C] Standardized cross-library artifact metadata contracts | Done | `artifact_metadata_probe` shared-contract flow + normalization/merge compiler coverage + G9 evidence stub | Shared metadata contract now implemented and verified on current branch |
| [DF] Blocker design freeze (approved signatures + semantics for A/B/C) | Done | This workboard sections `[A]/[B]/[C]` | Design complete, implementation pending |

## Gate progress scoreboard

- Overall gate completion (`G1..G10`): `10/10` (`100%`).
- Blocker implementation gates (`G7..G9`): `3/3` (`100%`).
- RC recertification gates (`G1..G6` on candidate commit): `6/6` complete for final candidate proof.

Scoreboard update rule:

- Update percentages only when gate status table changes.
- Do not count `Needs recertification` items as complete for final RC decision.

## RC risk register

| Risk ID | Risk | Trigger signal | Impact | Mitigation | Owner | Status |
| --- | --- | --- | --- | --- | --- | --- |
| R1 | `[A]` slips past 2026-06-03 | G7 still open at checkpoint | Delays `[B]` integration start | Timebox `[A]` scope to approved signatures only; defer non-RC extras | Interop/Hardware maintainer | Mitigated |
| R2 | `[B]` introduces serial regression | Existing trust/rate tests fail after attestation integration | Blocks G8 and may reopen G2 confidence | Enforce `[B]` exit matrix + baseline serial re-run before gate flip | Interop/Security maintainer | Mitigated |
| R3 | `[C]` metadata contract drift across libs | Required key/type assertions inconsistent between media/data contracts | Blocks G9 and RC recertification | Use shared required key list from `[C]` semantics; assert in compiler tests | Interop/Data+Media maintainer | Mitigated |
| R4 | Recertification misses candidate-only regressions | G1-G6 not rerun on candidate commit | False-positive RC readiness | Fill G1-G6 recertification stubs only on candidate commit hash | RC coordinator | Mitigated |
| R5 | Evidence bundle incomplete at gate flip time | Any required field remains `TBD` when marking gate done | Audit failure, gate rollback | Gate transition criteria forbid flip with blanks; checklist review before status change | RC coordinator | Mitigated |

## Critical path dashboard

| Track | Current state | Confidence | Target checkpoint | Notes |
| --- | --- | --- | --- | --- |
| [A] Policy bundle storage/lookup | Done | High | 2026-06-03 (met early) | Implemented with schema, example, tests, and evidence bundle. |
| [B] Device attestation hooks | Done | High | 2026-06-10 (met early) | Implemented with schemas, examples, tests, and blocker evidence bundle. |
| [C] Shared artifact metadata contracts | Done | High | 2026-06-17 (met early) | Implemented with shared schema functions, migrated example flow, and blocker evidence bundle. |
| RC recertification (G1-G6) | Done | High | 2026-06-24 (met early) | Candidate recertification matrix executed and captured in G1-G6 stubs. |

Confidence rubric:

- `High`: low uncertainty, small change surface, proven pattern.
- `Medium`: moderate uncertainty, known work items with manageable coupling.
- `Medium-Low`: material coupling/regression risk that needs integration proof.
- `Low`: unresolved design or external dependency risk.

## Weekly checkpoint cadence

| Date | Checkpoint goal | Expected gate movement |
| --- | --- | --- |
| 2026-06-03 | Complete blocker `[A]` implementation + evidence bundle | `G7 -> Done` |
| 2026-06-10 | Complete blocker `[B]` implementation + evidence bundle | `G8 -> Done` |
| 2026-06-17 | Complete blocker `[C]` implementation + evidence bundle | `G9 -> Done` |
| 2026-06-24 | RC candidate recertification pass (`G1..G6`) and final decision audit | `Current state -> READY` only if all gates proved |

## RC status changelog

Use this as append-only log of RC-relevant status changes.

| Date | Change | Impact |
| --- | --- | --- |
| 2026-05-27 | Design freeze marked `READY FOR IMPLEMENTATION`; approved signatures + semantics locked for `[A]/[B]/[C]`. | Enabled implementation runbooks and blocker execution cadence. |
| 2026-05-27 | Gate transition criteria, completion audit ledger, and evidence bundle templates added. | Reduced ambiguity for future gate flips and final RC audit. |
| 2026-05-27 | Critical path dashboard + risk register + checkpoint cadence added. | Made RC tracking operational with weekly checkpoints and explicit risk ownership. |
| 2026-05-27 | Added G1-G6 recertification command matrix, evidence sufficiency rules, and gate flip log. | Formalized RC closeout protocol for auditable final decision. |
| 2026-05-27 | Blocker `[A]` implemented and gate `G7` moved to `Done` with evidence bundle. | Increased blocker completion to `1/3`; unlocked focused execution on `[B]`. |
| 2026-05-27 | Blocker `[B]` implemented and gate `G8` moved to `Done` with evidence bundle. | Increased blocker completion to `2/3`; shifted execution focus to `[C]`. |
| 2026-05-27 | Blocker `[C]` implemented and gate `G9` moved to `Done` with evidence bundle. | Completed blocker implementation gates (`3/3`); remaining work is RC candidate recertification (`G1..G6`). |
| 2026-05-27 | RC candidate recertification (`G1..G6`) completed and decision moved to `READY`. | Final gate audit closed with command evidence across all required RC proofs. |
| 2026-05-27 | Lint recertification added (`uv run ruff check .` -> `All checks passed!`) alongside full-suite run. | Beta release gate alignment improved: tests + lint now both evidenced as green on candidate worktree. |
| 2026-05-28 | Public beta tag/release published (`v0.7.0-beta.1`) and local quality gates recertified. | Shifted status from candidate-ready to published prerelease with auditable release URL and fresh gate evidence. |

Changelog rules:

- Add one new row per material RC tracking change.
- Do not edit historical rows except typo/date correction.
- Include impact statement that ties change to gate movement or audit quality.

## 7-day execution queue

Current queue window: `2026-05-27` to `2026-06-03`.

| Priority | Task | Owner | Expected output |
| --- | --- | --- | --- |
| P1 | Finalize release notes + candidate tagging checklist | Release coordinator | Ready-to-ship release packet aligned to current `READY` state |
| P2 | Package evidence export for external RC signoff review | RC coordinator | Bundle of command outputs + checklist references for downstream approval |

Queue rules:

- Keep queue to next 7 days only.
- Every queue task must map to a gate/checklist item.
- Carry unfinished tasks forward with updated reason.

## Open blocker execution plan

### Blocker A: Persistent serial policy storage/lookup vocabulary

Deliverables:

- Add schema contracts for declaring, saving, loading, and selecting policy bundles.
- Add interop examples showing reusable policy bundles across serial command flows.
- Add compiler tests covering both declaration and retrieval paths.

Verification:

- New unit tests in `tests/test_compiler.py` for vocabulary compile output.
- Example matrix includes new policy-bundle example.

### Blocker B: Hardware identity attestation hooks

Deliverables:

- Add schema contracts for device identity attest/read/validate operations.
- Integrate attestation checks into trust-profile guarded send flow.
- Add examples demonstrating allowed and blocked flows.

Verification:

- Compiler tests assert attestation failure/allow messages in generated Python.
- Interop examples compile in existing matrix suites.

### Blocker C: Standardized artifact metadata contracts

Deliverables:

- Define shared metadata schema contracts used across media/data-app helpers.
- Update existing artifact metadata example to use shared shape.
- Add/extend tests for metadata normalization behavior.

Verification:

- Compiler tests assert generated object keys for shared metadata shape.
- `artifact_metadata_probe` example and related examples compile and validate.

## Implementation phase runbooks

Use these runbooks during implementation so blocker execution remains auditable.

### [A] Runbook: policy bundle storage/lookup

Owner: `Interop/Hardware maintainer`  
Target date: `2026-06-03`  
Status: `Done (2026-05-27)`

Step checklist:

- [x] Step 1: add schema/type definitions in `hardware.toml` (+ type-system updates if new type added).
- [x] Step 2: add example flow (`declare -> save -> load -> send`).
- [x] Step 3: add focused compiler tests + matrix inclusion.
- [x] Step 4: update docs and mark checklist evidence lines.

### [B] Runbook: hardware identity attestation

Owner: `Interop/Security maintainer`  
Target date: `2026-06-10`  
Status: `Done (2026-05-27)`

Step checklist:

- [x] Step 1: add attestation schema signatures + type metadata.
- [x] Step 2: add trust-profile send integration with attestation checks.
- [x] Step 3: add allow/deny examples and compiler tests.
- [x] Step 4: update docs and gate status lines.

### [C] Runbook: shared artifact metadata contracts

Owner: `Interop/Data+Media maintainer`  
Target date: `2026-06-17`  
Status: `Done (2026-05-27)`

Step checklist:

- [x] Step 1: define shared metadata keys in schema helpers.
- [x] Step 2: migrate metadata probe examples to shared contract.
- [x] Step 3: add normalize/merge compiler tests + matrix coverage.
- [x] Step 4: update docs and gate status lines.

## Blocker dependency order and burn-down

- Execution order: `[A] -> [B] -> [C]`.
- Dependency reason:
  - `[B]` depends on stable policy/trust bundle surfaces from `[A]`.
  - `[C]` is mostly independent but scheduled after serial safety work to avoid mixed regression debugging.
- Expected gate progression:
  - After `[A]` complete: set `G7 = Done`, keep `G8/G9 = Open`.
  - After `[B]` complete: set `G8 = Done`, keep `G9 = Open`.
  - After `[C]` complete: set `G9 = Done`, trigger final RC decision audit.
  - Current state: `G1..G10 = Done`; RC decision is `READY`.

## Blocker definition-of-done checklists

Use these checklists for RC gate closure decisions. Mark blocker `Done` only when every item below is complete.

### [A] Persistent serial policy storage/lookup vocabulary

- [x] Schema vocabulary present for policy declare/save/load/select flows.
  Target files: `src/cleartext/libraries/schemas/hardware.toml`, related schema docs.
- [x] Example added for reusable serial policy bundle flow.
  Target files: `examples/interop/*serial*policy*bundle*.ct` (or equivalent naming).
- [x] Compiler coverage added for policy bundle compile output.
  Target files: `tests/test_compiler.py` (new focused tests + matrix inclusion).
- [x] Guard behavior coverage added for missing/invalid policy bundle cases.
  Target files: `tests/test_compiler.py` assertions for generated blocked/error paths.
- [x] Docs updated to reference new policy bundle vocabulary.
  Target files: `docs/interop-todo-goals.md`, `docs/web-media-hardware-experiments.md`.

Closure evidence:

- `uv run pytest -q tests/test_compiler.py -k "serial and policy and bundle"`
- New example appears in compile/validate matrices.

Approved RC signature set (v1 freeze):

- New type: `serial_policy_bundle` (object-like structured policy container).

```toml
[[functions]]
source_name = "declare serial policy bundle"
symbol_name = "hardware.declare_serial_policy_bundle"
parameter_names = ["name", "trust_profile", "notes"]
parameter_types = ["string", "serial_trust_profile", "string"]
required_parameter_count = 2
default_arguments = ["\"\""]
return_type = "serial_policy_bundle"

[[functions]]
source_name = "save serial policy bundle to file"
symbol_name = "hardware.save_serial_policy_bundle_to_file"
parameter_names = ["bundle", "path"]
parameter_types = ["serial_policy_bundle", "path"]
return_type = "path"

[[functions]]
source_name = "load serial policy bundle from file"
symbol_name = "hardware.load_serial_policy_bundle_from_file"
parameter_names = ["path"]
parameter_types = ["path"]
return_type = "serial_policy_bundle"

[[functions]]
source_name = "send serial command with policy bundle and rate limit"
symbol_name = "hardware.send_serial_command_with_policy_bundle_and_rate_limit"
parameter_names = ["command_ref", "bundle", "seconds_since_last_send", "timeout_seconds"]
parameter_types = ["serial_command", "serial_policy_bundle", "number", "number"]
required_parameter_count = 3
default_arguments = ["2.0"]
return_type = "string"
```

Planned test names:

- `test_compiles_serial_policy_bundle_roundtrip_flow`
- `test_compiles_serial_send_with_policy_bundle_and_rate_limit`

RC-candidate semantics (freeze before implementation):

- Canonical `serial_policy_bundle` shape:
  - Required keys: `name`, `trust_profile`, `schema_version`.
  - Optional keys: `notes`, `updated_at_epoch_seconds`.
  - `schema_version` initial value: `"1"`.
- `load serial policy bundle from file` must parse UTF-8 JSON and return bundle object.
- `save serial policy bundle to file` must write deterministic UTF-8 JSON with stable key order.
- `send serial command with policy bundle and rate limit` must delegate trust/rate checks to embedded `trust_profile` and preserve current trust-block behavior.

Required blocked/error strings:

- `serial policy bundle blocked: file read failed`
- `serial policy bundle blocked: invalid bundle format`
- `serial policy bundle blocked: missing trust profile`
- `serial policy bundle blocked: invalid trust profile`

Acceptance invariants:

- Loading then saving then loading bundle preserves `name`, `schema_version`, and trust policy fields.
- Invalid/missing bundle data returns blocked string above, not Python traceback text.
- Existing trust-profile blocked strings stay byte-identical for trust/rate failures.

### [B] Hardware identity attestation hooks

- [x] Schema vocabulary present for attestation read/validate primitives.
  Target files: `src/cleartext/libraries/schemas/hardware.toml`.
- [x] Trust-profile send path integrates attestation check hooks.
  Target files: schema expressions and any related compiler expectations.
- [x] Example coverage includes both allowed and blocked attestation flows.
  Target files: `examples/interop/*serial*attest*.ct` (or equivalent naming).
- [x] Compiler tests assert attestation allow/deny messages in generated Python.
  Target files: `tests/test_compiler.py`.
- [x] Docs updated to move attestation item from open blocker to done evidence.
  Target files: RC board + linked docs.

Closure evidence:

- `uv run pytest -q tests/test_compiler.py -k "serial and attest"`
- Attestation examples included in compile/validate matrices.

Approved RC signature set (v1 freeze):

- New types: `serial_device_attestation`, `serial_attestation_policy`.

```toml
[[functions]]
source_name = "capture serial device attestation"
symbol_name = "hardware.capture_serial_device_attestation"
parameter_names = ["port"]
parameter_types = ["path"]
return_type = "serial_device_attestation"

[[functions]]
source_name = "declare serial attestation policy"
symbol_name = "hardware.declare_serial_attestation_policy"
parameter_names = ["allowed_vendor_ids", "allowed_product_ids", "required_serial_prefixes"]
parameter_types = ["iterable[string]", "iterable[string]", "iterable[string]"]
required_parameter_count = 0
default_arguments = ["[]", "[]", "[]"]
return_type = "serial_attestation_policy"

[[functions]]
source_name = "serial attestation satisfies policy"
symbol_name = "hardware.serial_attestation_satisfies_policy"
parameter_names = ["attestation", "policy"]
parameter_types = ["serial_device_attestation", "serial_attestation_policy"]
return_type = "boolean"

[[functions]]
source_name = "send serial command with trust profile and attestation"
symbol_name = "hardware.send_serial_command_with_trust_profile_and_attestation"
parameter_names = ["command_ref", "trust_profile", "attestation", "attestation_policy", "timeout_seconds"]
parameter_types = ["serial_command", "serial_trust_profile", "serial_device_attestation", "serial_attestation_policy", "number"]
required_parameter_count = 4
default_arguments = ["2.0"]
return_type = "string"
```

Planned test names:

- `test_compiles_serial_attestation_policy_guarded_send_call`
- `test_compiles_serial_attestation_policy_denied_flow`

RC-candidate semantics (freeze before implementation):

- Canonical `serial_device_attestation` shape:
  - Required keys: `port`, `vendor_id`, `product_id`, `serial_number`, `transport`.
  - Optional keys: `manufacturer`, `product`, `captured_at_epoch_seconds`.
- Canonical `serial_attestation_policy` shape:
  - Keys: `allowed_vendor_ids`, `allowed_product_ids`, `required_serial_prefixes`.
  - Empty list means wildcard (no restriction) for that dimension.
- `serial attestation satisfies policy` returns strict boolean only.
- `send serial command with trust profile and attestation` must evaluate attestation checks before trust profile command send.

Required blocked/error strings:

- `serial trust blocked: attestation unavailable`
- `serial trust blocked: vendor id not allowed`
- `serial trust blocked: product id not allowed`
- `serial trust blocked: serial prefix not allowed`

Acceptance invariants:

- Denied attestation never attempts serial write.
- Allowed attestation still enforced by existing trust profile + rate-limit controls.
- Existing trust-profile messages remain unchanged when attestation passes.

### [C] Standardized cross-library artifact metadata contracts

- [x] Shared metadata schema shape defined and named for media/data outputs.
  Target files: schema TOML files under `src/cleartext/libraries/schemas/`.
- [x] Existing artifact metadata examples migrated to shared shape.
  Target files: `examples/interop/artifact_metadata_probe.ct` and related examples.
- [x] Compiler tests assert stable shared metadata keys and structure.
  Target files: `tests/test_compiler.py`.
- [x] Library docs updated with shared metadata contract fields and intent.
  Target files: `docs/web-media-hardware-experiments.md`, `docs/interop-todo-goals.md`.
- [x] Search/discoverability metadata includes shared metadata vocabulary terms.
  Target files: schema function metadata (`keywords`, `concepts`, examples).

Closure evidence:

- `uv run pytest -q tests/test_compiler.py -k "artifact_metadata or metadata"`
- Updated metadata examples included in compile/validate matrices.

Approved RC signature set (v1 freeze):

- Existing type reused: `artifact_metadata` (normalized shared shape).

```toml
[[functions]]
source_name = "declare artifact metadata contract"
symbol_name = "data_apps.declare_artifact_metadata_contract"
parameter_names = ["kind", "path", "mime_type", "bytes", "exists", "producer_library", "producer_symbol"]
parameter_types = ["string", "path", "string", "integer", "boolean", "string", "string"]
required_parameter_count = 3
default_arguments = ["\"application/octet-stream\"", "0", "false", "\"\"", "\"\""]
return_type = "artifact_metadata"

[[functions]]
source_name = "normalize artifact metadata"
symbol_name = "data_apps.normalize_artifact_metadata"
parameter_names = ["metadata"]
parameter_types = ["artifact_metadata"]
return_type = "artifact_metadata"

[[functions]]
source_name = "merge artifact metadata"
symbol_name = "data_apps.merge_artifact_metadata"
parameter_names = ["base_metadata", "overlay_metadata"]
parameter_types = ["artifact_metadata", "artifact_metadata"]
return_type = "artifact_metadata"
```

Planned test names:

- `test_compiles_artifact_metadata_normalization_flow`
- `test_compiles_artifact_metadata_merge_flow`

RC-candidate semantics (freeze before implementation):

- Normalized `artifact_metadata` required keys:
  - `kind`, `path`, `mime_type`, `bytes`, `exists`, `producer_library`, `producer_symbol`.
- Optional keys:
  - `created_at_epoch_seconds`, `sha256`, `extra`.
- Type invariants:
  - `kind/path/mime_type/producer_library/producer_symbol` -> string
  - `bytes` -> integer >= 0
  - `exists` -> boolean
- `normalize artifact metadata` must coerce compatible scalar inputs into required key types.
- `merge artifact metadata` must prefer overlay keys over base keys, then normalize output.

Acceptance invariants:

- Wave and HTML metadata descriptors can be normalized into identical shared key contract.
- Merge result always includes all required keys even when one input is sparse.
- Metadata helper functions do not remove unknown extra keys; extras may be stored under `extra`.

## Traceability matrix

| ID | Requirement | Primary artifacts | Verification evidence | Status |
| --- | --- | --- | --- | --- |
| G1 | Curated interop examples compile/validate | `tests/test_compiler.py` matrices | Matrix tests pass | Done |
| G2 | Serial policy baseline | `hardware.toml`, serial examples, compiler tests | Serial policy tests pass | Done |
| G3 | Interop fallback + guard boundaries | compiler + tests | `_cleartext_interop_guard` assertions | Done |
| G4 | Discoverability + dependency diagnostics | CLI + tests | `search-functions`, `libraries --check-deps`, `run-examples` tests | Done |
| G5 | Callback/entrypoint flow | parser/compiler/tests | callback + entrypoint tests | Done |
| G6 | Full regression health | full suite | `uv run pytest -q` | Done |
| G7 | [A] Policy bundle storage/lookup | schemas/examples/tests/docs | Blocker A closure evidence | Done |
| G8 | [B] Device attestation hooks | schemas/examples/tests/docs | Blocker B closure evidence | Done |
| G9 | [C] Shared artifact metadata contracts | schemas/examples/tests/docs | Blocker C closure evidence | Done |
| G10 | [DF] Design freeze readiness | RC workboard A/B/C approved signature + semantics sections | Human review of this board | Done |

## Blocker exit command matrix

Run these per blocker before changing gate status from `Open` to `Done`.

| Blocker | Command(s) | Required evidence in output/tests |
| --- | --- | --- |
| [A] | `uv run pytest -q tests/test_compiler.py -k "serial and policy and bundle"` | Focused tests for bundle declare/save/load/send pass; blocked message assertions include all required `serial policy bundle blocked: ...` strings. |
| [A] | `uv run pytest -q tests/test_compiler.py -k "serial_rate_limit_audit or serial_trust_profile_guard"` | Existing trust-profile/rate-limit tests still pass unchanged (no regression in baseline guard behavior). |
| [B] | `uv run pytest -q tests/test_compiler.py -k "serial and attest"` | Attestation allow/deny compile tests pass; deny-path asserts include required `serial trust blocked: ...` attestation strings. |
| [B] | `uv run pytest -q tests/test_compiler.py -k "serial_trust_profile_guard or serial_rate_limit_audit"` | Existing trust/rate tests remain green to prove integration did not regress baseline behavior. |
| [C] | `uv run pytest -q tests/test_compiler.py -k "artifact_metadata or metadata"` | Normalization/merge tests pass; required key/type invariants asserted in generated contract usage. |
| [C] | `uv run pytest -q tests/test_compiler.py -k "artifact_metadata_probe"` | Example compile path remains green with shared metadata shape. |

## Gate transition criteria

Use this section when flipping any blocker gate from `Open` to `Done`.

| Gate | Transition to `Done` requires | Required proof location |
| --- | --- | --- |
| G7 | All `[A]` DoD checkboxes checked + `[A]` exit command matrix rows pass + docs updated | This board `[A]` checklist and latest command outputs |
| G8 | All `[B]` DoD checkboxes checked + `[B]` exit command matrix rows pass + docs updated | This board `[B]` checklist and latest command outputs |
| G9 | All `[C]` DoD checkboxes checked + `[C]` exit command matrix rows pass + docs updated | This board `[C]` checklist and latest command outputs |

Transition note:

- Do not flip `G7/G8/G9` based on intent, partial code, or one passing command; require full checklist + matrix evidence bundle.

## G1-G6 recertification command matrix

Run these on RC candidate commit before final decision.

| Gate | Command(s) | Required proof |
| --- | --- | --- |
| G1 | `uv run pytest -q tests/test_compiler.py -k "examples_compile_and_validate_clean_json or examples_emit_ir_json_stdout_clean or richer_examples_compile_and_validate"` | Example matrices pass and include current curated interop set. |
| G2 | `uv run pytest -q tests/test_compiler.py -k "serial_policy_guard or serial_trust_profile_guard or serial_rate_limit_audit"` | Baseline serial policy/trust/rate tests pass without changed blocked strings. |
| G3 | `uv run pytest -q tests/test_compiler.py -k "try_otherwise or interop_guard"` | Guard/fallback tests pass with `_cleartext_interop_guard` behavior intact. |
| G4 | `uv run pytest -q tests/test_compiler.py -k "search_functions or check_deps or run_examples"` | Discoverability and dependency diagnostics tests pass. |
| G5 | `uv run pytest -q tests/test_compiler.py -k "callback_route or callback_reference or entrypoint_export"` | Callback/entrypoint tests pass on candidate commit. |
| G6 | `uv run pytest -q` | Full suite pass on candidate commit. |

## Evidence sufficiency rules

Use these rules for every gate decision.

- Evidence must come from current candidate commit, not prior runs.
- One command cannot prove multiple gates unless command scope explicitly covers each gate requirement.
- Passing output alone is insufficient if required assertion text is missing from tests for that gate.
- If any required proof field stays `TBD`, verdict remains `Missing` and gate stays `Open/No`.
- If evidence is indirect or stale, mark `Insufficient` or `Needs recertification`, not `Proved`.

## Gate flip log

Append-only log for all gate status changes.

| Date | Gate | From -> To | Evidence bundle ref | Approved by | Notes |
| --- | --- | --- | --- | --- | --- |
| 2026-05-27 | G10 | Open -> Done | Design freeze sections in this file | RC coordinator | Signatures + semantics locked for `[A]/[B]/[C]`. |
| 2026-05-27 | G7 | Open -> Done | `## Stub: G7 / [A] policy bundle storage/lookup` | RC coordinator | Schema + example + compiler coverage + gate matrix commands passed. |
| 2026-05-27 | G8 | Open -> Done | `## Stub: G8 / [B] device attestation hooks` | RC coordinator | Schema + examples + compiler coverage + baseline regression matrix commands passed. |
| 2026-05-27 | G9 | Open -> Done | `## Stub: G9 / [C] shared artifact metadata contracts` | RC coordinator | Shared metadata schemas + migrated example + compiler coverage + gate matrix commands passed. |

## Final RC decision checklist

Before setting RC decision to `READY`, complete yes/no audit and attach evidence links/logs.

| Gate | Yes/No | Evidence captured? | Notes |
| --- | --- | --- | --- |
| G1: Curated interop examples compile/validate | Yes | Yes | Candidate matrix recertification command passed on 2026-05-27 |
| G2: Serial policy baseline stable | Yes | Yes | Candidate serial baseline recertification command passed on 2026-05-27 |
| G3: Interop fallback + guard boundaries | Yes | Yes | Candidate guard/fallback recertification command passed on 2026-05-27 |
| G4: Discoverability + dependency diagnostics | Yes | Yes | Candidate CLI diagnostics recertification command passed on 2026-05-27 |
| G5: Callback/entrypoint flow stable | Yes | Yes | Candidate callback/entrypoint recertification command passed on 2026-05-27 |
| G6: Full regression health | Yes | Yes | Candidate full-suite recertification command passed on 2026-05-27 |
| G7: [A] Policy bundle storage/lookup complete | Yes | Yes | Done on current branch with evidence bundle |
| G8: [B] Device attestation hooks complete | Yes | Yes | Done on current branch with evidence bundle |
| G9: [C] Shared artifact metadata contracts complete | Yes | Yes | Done on current branch with evidence bundle |
| G10: [DF] Design freeze readiness | Yes | Yes | Completed in this workboard |

RC decision rule:

- Mark `Current state: READY` only when all rows above are `Yes` and evidence is attached.

## Completion audit ledger (live)

Evidence quality legend:

- `Proved`: direct current evidence exists and matches requirement scope.
- `Missing`: required evidence not yet produced.
- `Needs recertification`: evidence exists now but must be rerun on RC candidate commit.
- `Insufficient`: evidence exists but does not fully prove requirement scope.

| Gate | Audit verdict | Why |
| --- | --- | --- |
| G1 | Proved | Candidate matrix recertification command passed with expected scope (`128 passed, 206 deselected`). |
| G2 | Proved | Candidate serial baseline recertification command passed with expected scope (`11 passed, 323 deselected`). |
| G3 | Proved | Candidate guard/fallback recertification command passed with expected scope (`4 passed, 330 deselected`). |
| G4 | Proved | Candidate CLI diagnostics recertification command passed with expected scope (`21 passed, 313 deselected`). |
| G5 | Proved | Candidate callback/entrypoint recertification command passed with expected scope (`9 passed, 325 deselected`). |
| G6 | Proved | Candidate full-suite + lint recertification commands passed (`447 passed in 1.28s`; `All checks passed!`). |
| G7 | Proved | Blocker `[A]` checklist complete with focused + regression evidence captured. |
| G8 | Proved | Blocker `[B]` checklist complete with focused + regression evidence captured. |
| G9 | Proved | Blocker `[C]` checklist complete with focused + matrix evidence captured. |
| G10 | Proved | Approved signatures + frozen semantics documented in this board. |

## Blocker evidence bundle templates

Use these templates when closing gates. Fill every field; do not flip gate status with blanks.

### Evidence bundle template: G7 / [A]

- Gate status update: `Open -> Done`
- Date:
- Commit/branch reference:
- Checklist completion proof: link/line refs to `[A]` DoD checks.
- Commands run:
  - `uv run pytest -q tests/test_compiler.py -k "serial and policy and bundle"`
  - `uv run pytest -q tests/test_compiler.py -k "serial_rate_limit_audit or serial_trust_profile_guard"`
- Required assertion proof:
  - `serial policy bundle blocked: file read failed`
  - `serial policy bundle blocked: invalid bundle format`
  - `serial policy bundle blocked: missing trust profile`
  - `serial policy bundle blocked: invalid trust profile`
- Example matrix inclusion proof:
- Docs updated proof:
- Residual risk notes:

### Evidence bundle template: G8 / [B]

- Gate status update: `Open -> Done`
- Date:
- Commit/branch reference:
- Checklist completion proof: link/line refs to `[B]` DoD checks.
- Commands run:
  - `uv run pytest -q tests/test_compiler.py -k "serial and attest"`
  - `uv run pytest -q tests/test_compiler.py -k "serial_trust_profile_guard or serial_rate_limit_audit"`
- Required assertion proof:
  - `serial trust blocked: attestation unavailable`
  - `serial trust blocked: vendor id not allowed`
  - `serial trust blocked: product id not allowed`
  - `serial trust blocked: serial prefix not allowed`
- Example matrix inclusion proof:
- Docs updated proof:
- Residual risk notes:

### Evidence bundle template: G9 / [C]

- Gate status update: `Open -> Done`
- Date:
- Commit/branch reference:
- Checklist completion proof: link/line refs to `[C]` DoD checks.
- Commands run:
  - `uv run pytest -q tests/test_compiler.py -k "artifact_metadata or metadata"`
  - `uv run pytest -q tests/test_compiler.py -k "artifact_metadata_probe"`
- Required assertion proof:
  - required keys present: `kind`, `path`, `mime_type`, `bytes`, `exists`, `producer_library`, `producer_symbol`
  - type invariants pass in compiler tests
- Example matrix inclusion proof:
- Docs updated proof:
- Residual risk notes:

## Pre-filled evidence stubs (pending)

These are working slots for implementation. Replace `TBD` fields with concrete evidence when work lands.

### Stub: G7 / [A] policy bundle storage/lookup

- Stub created: `2026-05-27`
- Gate status update: `Open -> Done` (completed)
- Date: `2026-05-27`
- Commit/branch reference: `current local worktree`
- Checklist completion proof: `[A] DoD checklist checked in this file; schema at src/cleartext/libraries/schemas/hardware.toml; type updates at src/cleartext/typesys.py; example at examples/interop/serial_policy_bundle_roundtrip.ct; tests in tests/test_compiler.py`
- Commands run:
  - `uv run pytest -q tests/test_compiler.py -k "serial and policy and bundle"` -> `4 passed, 319 deselected in 0.13s`
  - `uv run pytest -q tests/test_compiler.py -k "serial_rate_limit_audit or serial_trust_profile_guard"` -> `7 passed, 316 deselected in 0.14s`
- Required assertion proof:
  - `serial policy bundle blocked: file read failed` -> `asserted in test_compiles_serial_policy_bundle_roundtrip_flow`
  - `serial policy bundle blocked: invalid bundle format` -> `asserted in test_compiles_serial_policy_bundle_roundtrip_flow`
  - `serial policy bundle blocked: missing trust profile` -> `asserted in test_compiles_serial_policy_bundle_roundtrip_flow`
  - `serial policy bundle blocked: invalid trust profile` -> `asserted in test_compiles_serial_policy_bundle_roundtrip_flow`
- Example matrix inclusion proof: `interop/serial_policy_bundle_roundtrip.ct added to compile/validate and richer matrices in tests/test_compiler.py`
- Docs updated proof: `interop-todo-goals.md + web-media-hardware-experiments.md + this workboard updated`
- Residual risk notes: `Revalidate serial baseline during G8 close and final G1-G6 recertification.`

### Stub: G8 / [B] device attestation hooks

- Stub created: `2026-05-27`
- Gate status update: `Open -> Done` (completed)
- Date: `2026-05-27`
- Commit/branch reference: `current local worktree`
- Checklist completion proof: `[B] DoD checklist checked in this file; schema/type updates at src/cleartext/libraries/schemas/hardware.toml + src/cleartext/typesys.py; examples at examples/interop/serial_attestation_guard_allowed.ct and examples/interop/serial_attestation_guard_denied.ct; tests in tests/test_compiler.py`
- Commands run:
  - `uv run pytest -q tests/test_compiler.py -k "serial and attest"` -> `9 passed, 325 deselected in 0.21s`
  - `uv run pytest -q tests/test_compiler.py -k "serial_trust_profile_guard or serial_rate_limit_audit"` -> `7 passed, 327 deselected in 0.17s`
- Required assertion proof:
  - `serial trust blocked: attestation unavailable` -> `asserted in test_compiles_serial_attestation_policy_guarded_send_call and test_compiles_capture_serial_device_attestation_call`
  - `serial trust blocked: vendor id not allowed` -> `asserted in test_compiles_serial_attestation_policy_guarded_send_call and test_compiles_serial_attestation_policy_denied_flow`
  - `serial trust blocked: product id not allowed` -> `asserted in test_compiles_serial_attestation_policy_guarded_send_call and test_compiles_serial_attestation_policy_denied_flow`
  - `serial trust blocked: serial prefix not allowed` -> `asserted in test_compiles_serial_attestation_policy_guarded_send_call and test_compiles_serial_attestation_policy_denied_flow`
- Example matrix inclusion proof: `interop/serial_attestation_guard_allowed.ct and interop/serial_attestation_guard_denied.ct added to compile/validate and richer matrices in tests/test_compiler.py`
- Docs updated proof: `interop-todo-goals.md + web-media-hardware-experiments.md + this workboard updated`
- Residual risk notes: `Revalidate serial baseline during final G1-G6 recertification.`

### Stub: G9 / [C] shared artifact metadata contracts

- Stub created: `2026-05-27`
- Gate status update: `Open -> Done` (completed)
- Date: `2026-05-27`
- Commit/branch reference: `current local worktree`
- Checklist completion proof: `[C] DoD checklist checked in this file; schema updates at src/cleartext/libraries/schemas/data_apps.toml + src/cleartext/libraries/schemas/media.toml; migrated example at examples/interop/artifact_metadata_probe.ct; tests in tests/test_compiler.py`
- Commands run:
  - `uv run pytest -q tests/test_compiler.py -k "artifact_metadata or metadata"` -> `6 passed, 328 deselected in 0.18s`
  - `uv run pytest -q tests/test_compiler.py -k "artifact_metadata_probe"` -> `4 passed, 330 deselected in 0.14s`
- Required assertion proof:
  - required keys present: `kind`, `path`, `mime_type`, `bytes`, `exists`, `producer_library`, `producer_symbol` -> `asserted in test_compiles_artifact_metadata_probe_flow`
  - type invariants pass in compiler tests -> `asserted in test_compiles_artifact_metadata_normalization_flow and test_compiles_artifact_metadata_merge_flow`
- Example matrix inclusion proof: `interop/artifact_metadata_probe.ct remains in compile/validate and richer matrices with shared-contract flow`
- Docs updated proof: `interop-todo-goals.md + web-media-hardware-experiments.md + this workboard updated`
- Residual risk notes: `Revalidate G1-G6 on RC candidate commit before final RC decision flip.`

## RC candidate recertification stubs (G1-G6)

Fill these only on RC candidate commit to satisfy completion audit.

### Stub: G1 recertification

- Candidate commit/reference: `6b9ba09c859e75930668501d65a3e9b6df93ec66 + current local worktree`
- Command(s): `uv run pytest -q tests/test_compiler.py -k "examples_compile_and_validate_clean_json or examples_emit_ir_json_stdout_clean or richer_examples_compile_and_validate"`
- Result summary: `128 passed, 206 deselected in 0.77s`
- Evidence links/log refs: `Latest command outputs (2026-05-28)` in this file.

### Stub: G2 recertification

- Candidate commit/reference: `6b9ba09c859e75930668501d65a3e9b6df93ec66 + current local worktree`
- Command(s): `uv run pytest -q tests/test_compiler.py -k "serial_policy_guard or serial_trust_profile_guard or serial_rate_limit_audit"`
- Result summary: `11 passed, 323 deselected in 0.13s`
- Evidence links/log refs: `Latest command outputs (2026-05-28)` in this file.

### Stub: G3 recertification

- Candidate commit/reference: `6b9ba09c859e75930668501d65a3e9b6df93ec66 + current local worktree`
- Command(s): `uv run pytest -q tests/test_compiler.py -k "try_otherwise or interop_guard"`
- Result summary: `4 passed, 330 deselected in 0.08s`
- Evidence links/log refs: `Latest command outputs (2026-05-28)` in this file.

### Stub: G4 recertification

- Candidate commit/reference: `6b9ba09c859e75930668501d65a3e9b6df93ec66 + current local worktree`
- Command(s): `uv run pytest -q tests/test_compiler.py -k "search_functions or check_deps or run_examples"`
- Result summary: `21 passed, 313 deselected in 0.15s`
- Evidence links/log refs: `Latest command outputs (2026-05-28)` in this file.

### Stub: G5 recertification

- Candidate commit/reference: `6b9ba09c859e75930668501d65a3e9b6df93ec66 + current local worktree`
- Command(s): `uv run pytest -q tests/test_compiler.py -k "callback_route or callback_reference or entrypoint_export"`
- Result summary: `9 passed, 325 deselected in 0.09s`
- Evidence links/log refs: `Latest command outputs (2026-05-28)` in this file.

### Stub: G6 recertification

- Candidate commit/reference: `6b9ba09c859e75930668501d65a3e9b6df93ec66 + current local worktree`
- Command(s): `uv run pytest -q` -> `447 passed in 1.28s`; `uv run ruff check .` -> `All checks passed!`
- Result summary: `Full suite green on candidate reference`
- Evidence links/log refs: `Latest command outputs (2026-05-28)` in this file.

## Evidence artifact index

Use this index to avoid scattered proof records.

| Artifact class | Canonical location | Required when |
| --- | --- | --- |
| Gate status source of truth | `## RC gates` table in this file | Always |
| Blocker closure proof | `## Pre-filled evidence stubs (pending)` section in this file | When flipping `G7/G8/G9` |
| Candidate recertification proof | `## RC candidate recertification stubs (G1-G6)` section in this file | Before RC decision `READY` |
| Risk state updates | `## RC risk register` table in this file | At each weekly checkpoint |

## Evidence commands

Run these commands before changing RC decision to `READY`:

```bash
uv run pytest -q
uv run pytest -q tests/test_compiler.py -k "serial or artifact_metadata or callback or interop"
```

Latest command outputs (2026-05-28):

- `uv run pytest -q tests/test_compiler.py -k "examples_compile_and_validate_clean_json or examples_emit_ir_json_stdout_clean or richer_examples_compile_and_validate"` -> `128 passed, 206 deselected in 0.77s`
- `uv run pytest -q tests/test_compiler.py -k "serial_policy_guard or serial_trust_profile_guard or serial_rate_limit_audit"` -> `11 passed, 323 deselected in 0.13s`
- `uv run pytest -q tests/test_compiler.py -k "try_otherwise or interop_guard"` -> `4 passed, 330 deselected in 0.08s`
- `uv run pytest -q tests/test_compiler.py -k "search_functions or check_deps or run_examples"` -> `21 passed, 313 deselected in 0.15s`
- `uv run pytest -q tests/test_compiler.py -k "callback_route or callback_reference or entrypoint_export"` -> `9 passed, 325 deselected in 0.09s`
- `uv run pytest -q` -> `447 passed in 1.28s`
- `uv run ruff check .` -> `All checks passed!`
- `uv run pytest -q tests/test_compiler.py -k "serial and attest"` -> `9 passed, 325 deselected in 0.21s`
- `uv run pytest -q tests/test_compiler.py -k "serial_trust_profile_guard or serial_rate_limit_audit"` -> `7 passed, 327 deselected in 0.17s`
- `uv run pytest -q tests/test_compiler.py -k "artifact_metadata or metadata"` -> `6 passed, 328 deselected in 0.18s`
- `uv run pytest -q tests/test_compiler.py -k "artifact_metadata_probe"` -> `4 passed, 330 deselected in 0.14s`
- `uv run pytest -q tests/test_compiler.py -k "serial or artifact_metadata or callback or interop"` -> `94 passed, 240 deselected in 0.61s`

## Source docs linked to this board

- `docs/interop-todo-goals.md`
- `docs/web-media-hardware-experiments.md`
- `docs/release-plan.md`
