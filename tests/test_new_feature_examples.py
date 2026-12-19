import contextlib
import hashlib
import io
import os
from pathlib import Path
import tempfile
import time

import pytest

from cleartext.compiler import compile_source

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = (
    "examples/foundations/repeat_while_break_continue.ct",
    "examples/foundations/checked_byte.ct",
    "examples/foundations/try_otherwise_with_error.ct",
    "examples/literals/reverse_collections_and_text.ct",
    "examples/interop/stdlib_new_interop.ct",
    "examples/literals/property_assignment.ct",
)


def test_new_feature_examples_compile() -> None:
    for relative in EXAMPLES:
        source = (ROOT / relative).read_text(encoding="utf-8")
        assert compile_source(source).strip()


def _load(relative: str) -> dict:
    namespace: dict = {}
    exec(compile_source((ROOT / relative).read_text(encoding="utf-8")), namespace)
    return namespace


def test_new_feature_examples_demonstrate() -> None:
    repeat = _load("examples/foundations/repeat_while_break_continue.ct")
    assert repeat["sum_until_limit"](6) == 8

    byte_example = _load("examples/foundations/checked_byte.ct")
    assert byte_example["add_byte"](10) == 20
    with pytest.raises(RuntimeError, match="not a byte"):
        byte_example["add_byte"](250)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        byte_example["show_byte"]()
    assert out.getvalue() == "20\n"

    guarded = _load("examples/foundations/try_otherwise_with_error.ct")
    assert guarded["guarded_parse"]("42") == 42
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        assert guarded["guarded_parse"]("bad") == 0
    assert "invalid literal" in out.getvalue()

    reverse = _load("examples/literals/reverse_collections_and_text.ct")
    assert reverse["build_report"]([1, 2], 5) == "has=True"

    stdlib = _load("examples/interop/stdlib_new_interop.ct")
    assert stdlib["digest_text"]("hi") == hashlib.sha256(b"hi").hexdigest()
    assert stdlib["both_tasks"]() == [1, 2]
    assert stdlib["now"]()
    assert stdlib["toml_probe"]() == "ok"
    assert stdlib["json_probe"]() == '{"a": 1}'
    with tempfile.TemporaryDirectory() as directory:
        watch = stdlib["start_watch"](directory)
        target = os.path.join(directory, "x.txt")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write("hi")
        time.sleep(0.05)
        events = stdlib["poll_changes"](watch, 500)
        assert target in events
        assert stdlib["stop_changes"](watch) is True


def test_property_assignment_example_demonstrates() -> None:
    import types
    namespace = _load("examples/literals/property_assignment.ct")
    payload = types.SimpleNamespace(status="pending")
    result = namespace["update_property"](payload)
    assert result == "ready"
    assert payload.status == "ready"
