# ClearText Cookbook Index (`v0.7.x`)

Status: curated public beta examples for practical automation tasks.

Use this index to find stable, test-covered examples by job-to-be-done.

## Quick run

```bash
cleartext compile examples/foundations/hello.ct --stdout
cleartext run-examples examples --json
```

## Internal-tools reference

- Real tools and reproducible benchmark paper: `cleartext-tools` repository (`tools/*.ct`, `PAPER.md`).
- Runtime typing helpers example: `examples/showcases/typing_runtime_contract.ct`.

## Foundations

- Hello world and basic statements:
  - `examples/foundations/hello.ct`
- Explicit fallback control flow:
  - `examples/foundations/try_otherwise.ct`
- Scoped object lifetime/context block:
  - `examples/foundations/with_object_scope.ct`
- Result envelope helpers (`ok/error`, status checks):
  - `examples/foundations/result_envelope.ct`

## Data and dashboards

- CSV parsing:
  - `examples/interop/stdlib_csv_parse.ct`
- Scientific quality analysis:
  - `examples/interop/scientific_quality_analysis.ct`
- Dashboard table + chart composition:
  - `examples/interop/dashboard_table_chart_page.ct`
- Shared artifact metadata probe:
  - `examples/interop/artifact_metadata_probe.ct`

## Web apps

- Flask app and route setup:
  - `examples/interop/flask_quality_status_app.ct`
  - `examples/interop/flask_callback_route.ct`
- Flask serve modes:
  - `examples/interop/flask_serve_modes.ct`
- FastHTML app and serve modes:
  - `examples/interop/fasthtml_status_app.ct`
  - `examples/interop/fasthtml_serve_modes.ct`

## Hardware and serial safety

- Port diagnostics and selection:
  - `examples/interop/serial_permission_diagnostics.ct`
- Capability + policy guard flows:
  - `examples/interop/serial_capability_guard.ct`
  - `examples/interop/serial_policy_guard.ct`
- Trust profile + rate-limit + audit:
  - `examples/interop/serial_rate_limit_audit.ct`
- Policy bundle roundtrip:
  - `examples/interop/serial_policy_bundle_roundtrip.ct`
- Device attestation allow/deny:
  - `examples/interop/serial_attestation_guard_allowed.ct`
  - `examples/interop/serial_attestation_guard_denied.ct`

## Media and artifacts

- WAV tone + MIDI sequence:
  - `examples/interop/audio_tone_and_midi.ct`
- Note-name waveform generation:
  - `examples/interop/audio_note_name_waveform.ct`
- QR code and markdown artifacts:
  - `examples/interop/qr_and_markdown_artifacts.ct`

## Composition patterns

- Library composition chains:
  - `examples/composition/library_composition_chain.ct`
- Punctuated composition variants:
  - `examples/composition/punctuated_calls_and_composition.ct`
  - `examples/composition/punctuation_media_pipeline.ct`

## Versioning and namespace patterns

- Versioned namespace alias:
  - `examples/versioning/versioned_namespace_alias.ct`
- Versioned library contracts:
  - `examples/versioning/versioned_library_csv.ct`
