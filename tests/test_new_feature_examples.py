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
    "examples/foundations/try_multi_handler.ct",
    "examples/foundations/class_external_base.ct",
    "examples/literals/reverse_collections_and_text.ct",
    "examples/interop/stdlib_new_interop.ct",
    "examples/literals/property_assignment.ct",
    "examples/showcases/byte_checksum.ct",
    "examples/showcases/regex_log_summary.ct",
    "examples/showcases/toml_config_check.ct",
    "examples/literals/set_collection.ct",
    "examples/literals/text_formatting.ct",
    "examples/interop/named_method_arguments.ct",
    "examples/literals/arithmetic_helpers.ct",
    "examples/literals/excludes_and_identity.ct",
    "examples/literals/aggregate_checks.ct",
    "examples/literals/spread_collections.ct",
    "examples/literals/slice_subscripts.ct",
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
        byte_example["main"]()
    assert out.getvalue() == "20\n"

    guarded = _load("examples/foundations/try_otherwise_with_error.ct")
    assert guarded["guarded_parse"]("42") == 42
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        assert guarded["guarded_parse"]("bad") == 0
    assert "invalid literal" in out.getvalue()

    reverse = _load("examples/literals/reverse_collections_and_text.ct")
    assert reverse["build_report"]([1, 2], 5) == "has=True"

    multi = _load("examples/foundations/try_multi_handler.ct")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        multi["main"]()
    lines = out.getvalue().splitlines()
    assert lines[0] == "key"
    assert "division by zero" in lines[1]
    assert lines[2] == "ok"

    stdlib = _load("examples/interop/stdlib_new_interop.ct")
    assert stdlib["digest_text"]("hi") == hashlib.sha256(b"hi").hexdigest()
    assert stdlib["both"]() == [1, 2]
    assert stdlib["now"]()
    assert stdlib["tomlprobe"]() == "ok"
    assert stdlib["jsonprobe"]() == '{"a": 1}'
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


def test_examples_have_self_contained_main() -> None:
    expected = {
        "examples/foundations/repeat_while_break_continue.ct": "8\n",
        "examples/foundations/checked_byte.ct": "20\n",
        "examples/foundations/class_external_base.ct": "3\n",
        "examples/literals/reverse_collections_and_text.ct": "has=True\n",
        "examples/literals/property_assignment.ct": "demo\n",
    }
    for relative, output in expected.items():
        namespace = _load(relative)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            namespace["main"]()
        assert out.getvalue() == output, relative
    guarded = _load("examples/foundations/try_otherwise_with_error.ct")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        guarded["main"]()
    assert out.getvalue().splitlines()[0] == "42"
    assert "invalid literal" in out.getvalue()
    assert out.getvalue().endswith("0\n")
    stdlib = _load("examples/interop/stdlib_new_interop.ct")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        stdlib["main"]()
    text = out.getvalue()
    assert hashlib.sha256(b"hi").hexdigest() in text
    assert "[1, 2]" in text
    assert "ok\n" in text
    assert '{"a": 1}' in text


def test_showcase_examples_demonstrate() -> None:
    checksum = _load("examples/showcases/byte_checksum.ct")
    assert checksum["fnv_checksum"]("clear text") == 9404853
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        checksum["main"]()
    assert out.getvalue() == (
        "9404853\n"
        "d4cb6a46f814661e998235f9ce6070cf64491867d075de9ae5be8a47f29a4e38\n"
    )
    logs = _load("examples/showcases/regex_log_summary.ct")
    assert logs["summarize_logs"]("ERROR a\nWARN b\nINFO c") == '{"errors": 1, "warnings": 1}'
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        logs["main"]()
    assert out.getvalue() == '{"errors": 2, "warnings": 1}\n'
    config = _load("examples/showcases/toml_config_check.ct")
    assert config["config_summary"]('host = "node-1"\nport = 8080') == (
        '{"host": "node-1", "port": 8080, "toml": "host = \\"node-1\\"\\nport = 8080"}'
    )


def test_set_collection_example_demonstrates() -> None:
    namespace = _load("examples/literals/set_collection.ct")
    assert namespace["build_set"]([1, 2, 2, 3]) == {1, 2, 3}
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        namespace["main"]()
    assert out.getvalue() == "3\n"


def test_text_formatting_example_demonstrates() -> None:
    namespace = _load("examples/literals/text_formatting.ct")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        namespace["main"]()
    assert out.getvalue() == "3.14\n'hi'\n"


def test_named_method_arguments_example_demonstrates() -> None:
    namespace = _load("examples/interop/named_method_arguments.ct")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        namespace["main"]()
    assert out.getvalue() == "[]\nTrue\n"


def test_arithmetic_helpers_example_demonstrates() -> None:
    namespace = _load("examples/literals/arithmetic_helpers.ct")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        namespace["main"]()
    assert out.getvalue() == "3\n32\n1\n"


def test_excludes_and_identity_example_demonstrates() -> None:
    namespace = _load("examples/literals/excludes_and_identity.ct")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        namespace["main"]()
    assert out.getvalue() == "True\nTrue\n"


def test_aggregate_checks_example_demonstrates() -> None:
    namespace = _load("examples/literals/aggregate_checks.ct")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        namespace["main"]()
    assert out.getvalue() == "6\nTrue\nTrue\n"


def test_spread_collections_example_demonstrates() -> None:
    namespace = _load("examples/literals/spread_collections.ct")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        namespace["main"]()
    assert out.getvalue() == "1\n2\n3\n3\n"


def test_slice_subscripts_example_demonstrates() -> None:
    namespace = _load("examples/literals/slice_subscripts.ct")
    assert namespace["head"]("abcdef") == "abc"
    assert namespace["tail"]("abcdef") == "cdef"
    assert namespace["pick"]([1, 2, 3, 4]) == [2, 3]
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        namespace["main"]()
    assert out.getvalue() == "abc\ncdef\n[2, 3]\n"
