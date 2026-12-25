"""The generated main is thin and imports the shared runtime prelude."""
from __future__ import annotations

from cleartext.compiler import compile_source
from cleartext import runtime


def test_compile_source_emits_thin_main_importing_runtime() -> None:
    python = compile_source(
        "using core.\nusing io.\nusing stdlib.\nShow 1.\n"
    )
    assert "from cleartext.runtime import *" in python
    assert "def _ct_byte" not in python
    assert "def _cleartext_interop_guard" not in python
    assert len(python.splitlines()) < 25


def test_runtime_prelude_exports_helpers() -> None:
    assert callable(runtime._ct_byte)
    assert callable(runtime._cleartext_interop_guard)
    assert callable(runtime.range_numbers)
    assert "csv" in runtime.__all__


def test_runtime_prelude_is_generated_current() -> None:
    import subprocess
    import sys
    result = subprocess.run(
        [sys.executable, "scripts/generate_runtime_prelude.py", "--check"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
