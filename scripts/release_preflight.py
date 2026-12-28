#!/usr/bin/env python3
"""Release preflight: tag must match pyproject version and CHANGELOG must have a section."""
from __future__ import annotations

import argparse
import re
import sys
import tomllib
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", required=True, help="Release tag, e.g. v0.7.0b1")
    parser.add_argument("--pyproject", default="pyproject.toml")
    parser.add_argument("--changelog", default="CHANGELOG.md")
    args = parser.parse_args()

    version = args.tag[1:] if args.tag.startswith("v") else args.tag
    project = tomllib.loads(Path(args.pyproject).read_text(encoding="utf-8"))
    declared = project.get("project", {}).get("version")
    if declared != version:
        print(
            f"release preflight: tag {args.tag!r} implies version {version!r}, "
            f"but pyproject declares {declared!r}",
            file=sys.stderr,
        )
        return 1
    changelog = Path(args.changelog).read_text(encoding="utf-8", errors="replace")
    section = re.search(
        rf"^##\s+\[?{re.escape(version)}\]?.*$", changelog, re.IGNORECASE | re.MULTILINE
    )
    unreleased = re.search(r"^##\s+Unreleased.*$", changelog, re.IGNORECASE | re.MULTILINE)
    if section is None and unreleased is None:
        print(
            "release preflight: CHANGELOG.md has no section for this version or Unreleased",
            file=sys.stderr,
        )
        return 1
    print(f"release preflight: {args.tag} matches pyproject {declared}; CHANGELOG section present")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
