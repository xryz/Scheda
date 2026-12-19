from pathlib import Path

from cleartext.compiler import compile_source

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = (
    "examples/foundations/repeat_while_break_continue.ct",
    "examples/foundations/checked_byte.ct",
    "examples/foundations/try_otherwise_with_error.ct",
    "examples/literals/reverse_collections_and_text.ct",
    "examples/interop/stdlib_new_interop.ct",
)


def test_new_feature_examples_compile() -> None:
    for relative in EXAMPLES:
        source = (ROOT / relative).read_text(encoding="utf-8")
        assert compile_source(source).strip()
