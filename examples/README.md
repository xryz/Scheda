# New-feature examples

Each `.ct` here defines a self-contained `To main:` that calls its functions with fixed inputs, and is both compiled and executed by `tests/test_new_feature_examples.py`; the test runs each `main` and carries the expected outputs, so `uv run --python 3.12 --with pytest python -m pytest -q tests/test_new_feature_examples.py` demonstrates them.

- `foundations/repeat_while_break_continue.ct` — `sum_until_limit(6) == 8`
- `foundations/checked_byte.ct` — `add_byte(10) == 20`, `add_byte(250)` raises, `show_byte()` prints `20`
- `foundations/try_otherwise_with_error.ct` — `guarded_parse("42") == 42`, bad text returns `0` and prints the caught error
- `literals/reverse_collections_and_text.ct` — `build_report([1, 2], 5) == "has=True"`
- `interop/named_method_arguments.ct` — `method poll on watch with timeout_ms as 500`, prints `[]` and `True`
- `interop/stdlib_new_interop.ct` — sha256, inotify watch, asyncio gather, timestamp, TOML parse, JSON serialize
- `showcases/byte_checksum.ct` — FNV-1a 32-bit checksum over UTF-8 bytes + SHA-256 digest
- `showcases/regex_log_summary.ct` — regex-extract ERROR/WARN from a multi-line log, count, emit JSON
- `showcases/toml_config_check.ct` — parse TOML, read fields, round-trip TOML and JSON
- `literals/spread_collections.ct` — `map merge`, `list join`, `set union`; `main` prints `1`, `2`, `3`, `3`
- `literals/aggregate_checks.ct` — `sum numbers`, `check any`, `check all`; `main` prints `6`, `True`, `True`
- `literals/excludes_and_identity.ct` — `excludes item` / `different cell`; `main` prints `True`, `True`
- `literals/arithmetic_helpers.ct` — floor divide / power / remainder helpers; `main` prints `3`, `32`, `1`
- `literals/text_formatting.ct` — `format value` (`.2f`) and `representation of` (repr), `main` prints `3.14` and `'hi'`
- `literals/set_collection.ct` — deduplicating `set from` / `set with`, `main` prints `3`
- `literals/property_assignment.ct` — `update_property(SimpleNamespace(status='pending')) == 'ready'` (sets `payload.status`)

Run one directly after compiling with `PYTHONPATH=/opt/cleartext-core/src python3 -m cleartext.cli compile <file> --stdout`.
