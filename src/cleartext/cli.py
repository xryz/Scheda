from __future__ import annotations

import argparse
import sys
from pathlib import Path

from cleartext.compiler import compile_file
from cleartext.errors import ClearTextError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cleartext")
    subcommands = parser.add_subparsers(dest="command", required=True)

    compile_parser = subcommands.add_parser("compile", help="Compile a .ct file to Python.")
    compile_parser.add_argument("path", type=Path)
    compile_parser.add_argument(
        "--stdout",
        action="store_true",
        help="Print Python instead of writing a file.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "compile":
        return _compile_command(args.path, args.stdout)
    raise AssertionError(f"Unhandled command: {args.command}")


def _compile_command(path: Path, stdout: bool) -> int:
    try:
        source = path.read_text(encoding="utf-8")
        python = compile_file(path)
    except ClearTextError as error:
        print(error.render(source) if "source" in locals() else str(error), file=sys.stderr)
        return 1
    if stdout:
        print(python, end="")
        return 0
    output_path = path.with_suffix(".py")
    output_path.write_text(python, encoding="utf-8")
    print(f"Wrote {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
