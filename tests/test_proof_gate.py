"""Proof/contract gate policy checks (docs/proof-gate.md)."""
from __future__ import annotations

from cleartext.cli import build_parser


def _option_strings(parser) -> set[str]:
    options: set[str] = set()
    for action in parser._actions:  # noqa: SLF001 - argparse has no public iterator
        options.update(action.option_strings)
        for choice in action.choices.values() if isinstance(action.choices, dict) else []:
            if hasattr(choice, "_actions"):
                options.update(_option_strings(choice))
    return options


def test_cli_has_no_proof_bypass_flag() -> None:
    options = _option_strings(build_parser())
    for forbidden in ("--no-prove", "--unproved", "--assume", "--skip-proof"):
        assert forbidden not in options
