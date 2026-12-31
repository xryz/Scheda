# Integration Compatibility Matrix (`v0.7.x`)

Status: initial baseline for public beta hardening (issue `#5`)

This matrix tracks optional integration dependencies declared in library schemas and how we validate behavior when dependencies are present or missing.

## Policy

- Core compiler/language behavior must remain deterministic without optional integrations.
- Missing optional integrations must surface clear diagnostics via `validate --check-deps` and `run-examples` skip reporting.
- Compatibility updates must include docs + tests and, when user-visible, changelog notes.

## Library dependency matrix

| Library namespace | Schema requires | Package install name(s) | Platform notes | Validation status |
| --- | --- | --- | --- | --- |
| `scheda.webapps` | `flask`, `fasthtml` | `flask`, `python-fasthtml` | Cross-platform | Baseline documented |
| `scheda.media` | `numpy`, `mido`, `qrcode`, `markdown` | `numpy`, `mido`, `qrcode`, `Markdown` | Cross-platform | Baseline documented |
| `scheda.hardware` | `serial` | `pyserial` | Cross-platform, device access varies | Baseline documented |
| `scheda.data_apps` | `plotly`, `PIL` | `plotly`, `Pillow` | Cross-platform | Baseline documented |
| `scheda.desktop` | `pyautogui` | `pyautogui` | GUI/session permissions vary | Baseline documented |
| `scheda.cad` | `cadquery` | `cadquery` | Heavier native stack; environment-specific | Baseline documented |
| `scheda.scientific` | `numpy`, `pandas`, `scipy` | `numpy`, `pandas`, `scipy` | Cross-platform | Baseline documented |
| `scheda.office` | `win32com.client` | `pywin32` | Windows-focused COM automation | Baseline documented |
| `scheda.nicegui` | `nicegui` | `nicegui` | Cross-platform | Baseline documented |
| `scheda.p5` | `p5` | `p5` | Graphics/runtime environment dependent | Baseline documented |

## Reproducible checks

Run from repo root:

```bash
uv run ruff check .
uv run pytest -q
```

Dependency diagnostics checks:

```bash
scheda validate examples/interop/flask_serve_modes.ct --check-deps
scheda validate examples/interop/audio_tone_and_midi.ct --check-deps
scheda validate examples/interop/serial_trust_profile_guard.ct --check-deps
```

Example execution + skip behavior check:

```bash
scheda run-examples examples --json
```

## Next increments

1. Add explicit tested-version ranges per integration family.
2. Add CI job variant that exercises dependency-diagnostic paths.
3. Record known platform constraints (Windows COM, serial permissions, GUI display requirements) with actionable remediation notes.
