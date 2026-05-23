# Web, media, and hardware experiments

These examples push ClearText beyond text output while keeping the `.ct` programs readable and compile-safe.

## Added examples

- `examples/interop/flask_quality_status_app.ct` builds a Flask app object and registers simple text routes.
- `examples/interop/fasthtml_status_app.ct` builds a FastHTML app object and registers a route.
- `examples/interop/audio_tone_and_midi.ct` creates a WAV sine tone and a tiny MIDI melody.
- `examples/composition/punctuation_media_pipeline.ct` demonstrates comma-based call arguments plus an indented composition chain block in one media pipeline.
- `examples/interop/serial_microcontroller_probe.ct` lists serial ports and constructs a microcontroller command descriptor.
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

- Long-running servers need a first-class `serve app` or `run web app` vocabulary with dev/production modes. Current examples only construct apps and routes.
- Hardware examples need safer device capability declarations before ClearText should send commands by default.
- Audio helpers need typed binary/artifact outputs instead of generic `object` and `string` paths.
- FastHTML and Flask route callbacks are hidden inside Python helpers because ClearText does not yet define inline callback blocks.
- Serial/USB controls need platform-aware port selection, permission diagnostics, and dry-run modes.

## Good next vocabulary goals

- `serve flask app on port 5000`
- `serve fasthtml app on port 5001`
- `read serial line from device`
- `send command and expect response`
- `generate waveform from note names`
- `convert midi notes to frequency samples`
- `make dashboard page from table and chart`
