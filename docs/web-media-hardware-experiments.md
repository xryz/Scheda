# Web, media, and hardware experiments

These examples push ClearText beyond text output while keeping the `.ct` programs readable and compile-safe.

Canonical RC tracking board: `docs/v1-rc-workboard.md`.

## v1.0 RC status (as of 2026-05-27)

- Core web/media/hardware example matrices compile in CI-facing compiler tests.
- Serial policy surface now includes capability guards, allowlists, trust profiles, rate limits, permission diagnostics, and audit hooks.
- Route callback references, serve-mode controls, and waveform/dashboard artifact flows are all covered by curated examples.
- Latest local regression run: `uv run pytest -q` -> `447 passed in 1.17s`.

## Added examples

- `examples/interop/flask_quality_status_app.ct` builds a Flask app object and registers simple text routes.
- `examples/interop/fasthtml_status_app.ct` builds a FastHTML app object and registers a route.
- `examples/interop/flask_serve_app.ct` demonstrates explicit Flask serving on a selected port.
- `examples/interop/flask_serve_modes.ct` demonstrates explicit Flask development vs production serving modes.
- `examples/interop/fasthtml_serve_app.ct` demonstrates explicit FastHTML serving on a selected port.
- `examples/interop/fasthtml_serve_modes.ct` demonstrates explicit FastHTML development vs production serving modes.
- `examples/interop/audio_tone_and_midi.ct` creates a WAV sine tone and a tiny MIDI melody.
- `examples/interop/audio_note_name_waveform.ct` converts MIDI note numbers to frequencies and generates a waveform from note names.
- `examples/interop/dashboard_table_chart_page.ct` composes an HTML dashboard page from table rows and a chart figure.
- `examples/interop/artifact_metadata_probe.ct` demonstrates typed artifact metadata objects for wave and HTML outputs.
- `examples/composition/punctuation_media_pipeline.ct` demonstrates comma-based call arguments plus an indented composition chain block in one media pipeline.
- `examples/interop/serial_microcontroller_probe.ct` lists serial ports and constructs a microcontroller command descriptor.
- `examples/interop/serial_loopback_roundtrip.ct` demonstrates loopback-safe serial open/read/write response flow.
- `examples/interop/serial_command_dry_run.ct` demonstrates dry-run preview output before sending a serial command.
- `examples/interop/serial_capability_guard.ct` demonstrates explicit serial capability declarations with guarded command sending.
- `examples/interop/serial_policy_guard.ct` demonstrates serial allowlist and command-length policy enforcement before device writes.
- `examples/interop/serial_trust_profile_guard.ct` demonstrates per-device trust profiles with port allowlists and guarded command sending.
- `examples/interop/serial_rate_limit_audit.ct` demonstrates trust-profile rate limiting plus runtime audit record formatting and file append hooks.
- `examples/interop/serial_policy_bundle_roundtrip.ct` demonstrates serial policy-bundle declare/save/load/select flow plus guarded send.
- `examples/interop/serial_attestation_guard_allowed.ct` demonstrates attestation allow-flow checks before guarded serial send.
- `examples/interop/serial_attestation_guard_denied.ct` demonstrates attestation deny-flow checks with blocked trust outcomes.
- `examples/interop/serial_permission_diagnostics.ct` demonstrates platform-aware serial port selection and permission diagnostics.
- `examples/interop/qr_and_markdown_artifacts.ct` writes a QR code image and renders Markdown to HTML.

## Runtime dependency notes

These examples compile directly from schema `python_expression` contracts (no separate `cleartext.experimental` helper module). `cleartext run-examples` skips examples whose declared schema dependencies are unavailable.

Optional packages for the new experiments:

```bash
pip install flask python-fasthtml numpy mido qrcode Markdown pyserial
```

Call syntax in these examples uses comma-separated argument style where practical, for example:

- `Set chart to create bar chart using stations, throughput, "Throughput by production line".`
- `Set command to make serial command using "COM3", 115200, "LED ON\n".`

## Current design limits exposed by these experiments

- Flask and FastHTML now support explicit `serve ... app on port ...` vocabulary plus development/production serving mode controls.
- Hardware examples now support explicit capability declarations, allowlists, command-length guards, per-device trust profiles, trust-profile rate limits, runtime audit hooks, reusable policy bundles, and explicit device identity attestation hooks.
- Audio/media/data-app helpers now use shared `artifact_metadata` contract keys across wave/html flows, including normalize/merge vocabulary for cross-library consistency.
- Flask/FastHTML route callback wiring now supports explicit callback references (`callback function name`) for route-registration contracts.
- Serial/USB controls now include platform-aware port selection, permission diagnostics, guarded capability declarations, and trust-profile policy/rate-limit checks; deeper policy controls remain open.

## Remaining blockers before v1.0 RC

- None in this doc scope. Remaining RC work is candidate-commit recertification tracked in `docs/v1-rc-workboard.md`.

Blocker closure checklists, approved RC signatures, implementation runbooks, completion audit ledger, risk register/scoreboard, and final decision evidence commands live in `docs/v1-rc-workboard.md`.

## Good next vocabulary goals

All currently listed vocabulary goals in this section are complete.

- Done: `serve flask app on port 5000` (`serve flask app on port using app, 5000`).
- Done: `serve fasthtml app on port 5001` (`serve fasthtml app on port using app, 5001`).
- Done: `read serial line from device` (`read serial line from device using device`).
- Done: `send command and expect response` (`send command and expect response using device, "PING\n"`).
- Done: `generate waveform from note names` (`generate waveform from note names using ["C4", "E4", "G4"] and 0.15`).
- Done: `convert midi notes to frequency samples` (`convert midi notes to frequency samples using [60, 64, 67]`).
- Done: `make dashboard page from table and chart` (`make dashboard page from table and chart using rows, chart, "Factory quality dashboard"`).
