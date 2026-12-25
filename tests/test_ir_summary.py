"""Validation summaries handle class/IR nodes used by examples."""
from __future__ import annotations

from pathlib import Path

from cleartext.compiler import validate_file_with_summary


def test_summary_handles_class_ir_nodes() -> None:
    summary = validate_file_with_summary(
        Path("examples/foundations/class_external_base.ct")
    )
    assert summary.statement_count > 0
    assert summary.function_count > 0
