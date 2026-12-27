#!/usr/bin/env python3
"""Generate concise pre-alpha release notes from CHANGELOG.md.

Usage:
  python scripts/make_release_notes.py --version 0.7.0b1 --out dist/RELEASE_NOTES.md
"""
from __future__ import annotations

import argparse
import datetime
import re
from pathlib import Path


def normalize_version(value: str) -> str:
    return value[1:] if value.startswith("v") else value


def extract_changelog_section(text: str, version: str) -> list[str]:
    patterns = [
        rf"^##\s+\[?{re.escape(version)}\]?.*$",
        r"^##\s+Unreleased.*$",
    ]
    lines = text.splitlines()
    for pattern in patterns:
        regex = re.compile(pattern, re.IGNORECASE)
        start = next((i for i, line in enumerate(lines) if regex.match(line.strip())), None)
        if start is None:
            continue
        collected: list[str] = []
        for line in lines[start + 1 :]:
            if line.strip().startswith("## "):
                break
            collected.append(line)
        return collected
    return []


def build_notes(version: str, changelog: str) -> str:
    version = normalize_version(version)
    section = extract_changelog_section(changelog, version)
    bullets = [line for line in section if line.strip()]
    if not bullets:
        bullets = ["- Pre-alpha snapshot; see CHANGELOG.md for changes."]
    # Keep release notes under ~4 KB (the plan's cap); the changelog carries the full list.
    capped: list[str] = []
    used = 0
    for line in bullets:
        if used + len(line) > 2400 and capped:
            capped.append(f"- … {len(bullets) - len(capped)} more entries in CHANGELOG.md")
            break
        capped.append(line)
        used += len(line)
    bullets = capped
    header = [
        f"# ClearText {version} — pre-alpha",
        "",
        "> **Early pre-alpha.** No backward-compatibility promise before 1.0. Not production-certified.",
        "> Read SECURITY.md (trust boundary) and docs/known-limitations.md (measured limits).",
        "",
        "## Changes",
        "",
        *bullets,
        "",
        "## Install",
        "",
        "```sh",
        "curl -fsSLO https://github.com/<owner>/<repo>/releases/latest/download/install.sh",
        f"sh install.sh --repo <owner>/<repo> --version {version}",
        "```",
        "",
        "The installer verifies the wheel SHA-256 against `SHA256SUMS.txt` before installing.",
        "",
        "## Living evidence",
        "",
        "Five internal tools (PKB date audit, harness dashboard, daily planner renderer, homelab",
        "health board, tools status) run daily in the cabinet; see the `cleartext-tools` repository",
        "for source, tests, measurements and PAPER.md. Compile snapshot v34: 738 OK / 11 cyclic",
        "failures of 749 attempted (98.5%); 2,179 files skipped for import closure > 25.",
        "",
        "## Verify",
        "",
        "```sh",
        "sha256sum -c SHA256SUMS.txt",
        "```",
        "",
        f"Generated {datetime.datetime.now(datetime.timezone.utc).date().isoformat()} by scripts/make_release_notes.py.",
        "",
    ]
    return "\n".join(header)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True)
    parser.add_argument("--changelog", default="CHANGELOG.md")
    parser.add_argument("--out", default="-")
    args = parser.parse_args()
    notes = build_notes(args.version, Path(args.changelog).read_text(encoding="utf-8", errors="replace"))
    if args.out == "-":
        print(notes, end="")
    else:
        Path(args.out).write_text(notes, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
