"""IR identity contract tests (docs/ir-identity-contract.md)."""
from __future__ import annotations

import re

from cleartext.compiler import lower_source_to_ir, validate_source_with_summary


def _fingerprints(source: str) -> tuple[str, str]:
    summary = validate_source_with_summary(source)
    return summary.ast_fingerprint, summary.ir_fingerprint


def test_same_source_has_identical_fingerprints() -> None:
    source = 'using core.\nusing io.\n\nTo run:\n  return 1.\n'
    assert _fingerprints(source) == _fingerprints(source)


def test_reordering_functions_changes_fingerprints() -> None:
    first = (
        "using core.\nusing io.\n\nTo first:\n  return 1.\n\n"
        "To second:\n  return 2.\n"
    )
    second = (
        "using core.\nusing io.\n\nTo second:\n  return 2.\n\n"
        "To first:\n  return 1.\n"
    )
    assert _fingerprints(first) != _fingerprints(second)


def test_renaming_local_changes_fingerprints_current_contract() -> None:
    first = 'using core.\nusing io.\n\nSet value to 1.\nShow value.\n'
    second = 'using core.\nusing io.\n\nSet other to 1.\nShow other.\n'
    assert _fingerprints(first) != _fingerprints(second)


def test_ir_node_ids_have_documented_shape_and_are_deterministic() -> None:
    source = (
        'using core.\nusing io.\n\nSet value to 1.\nShow value.\n'
    )
    program_a = lower_source_to_ir(source)
    program_b = lower_source_to_ir(source)
    assert program_a.node_id.startswith("ir:program:")
    assert program_a.node_id == program_b.node_id
    statement_id = program_a.statements[0].node_id
    assert re.match(r"^ir:assign:\d+:\d+:\d+:\d+$", statement_id)
    assert statement_id == program_b.statements[0].node_id
