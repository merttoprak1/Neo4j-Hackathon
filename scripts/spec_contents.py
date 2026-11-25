"""Rebuild the line ranges in CODEX_SPEC.md's contents block from .CODEX_SPEC.contents.json.

    python scripts/spec_contents.py           # rewrite the block
    python scripts/spec_contents.py --check   # exit 1 if the block is out of date

Each entry of the sidecar names a section by its exact heading line (``anchor``), its
title and its group. A section runs from its anchor to the line before the next one.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- shard-pro:contents -->"
END = "<!-- /shard-pro:contents -->"


def rebuild(text: str, entries: list[dict]) -> str:
    """Return ``text`` with its contents block rebuilt; the block keeps its length."""
    lines = text.split("\n")
    start = lines.index(START)
    end = lines.index(END)
    old_block = lines[start:end + 1]
    intro = []
    for line in old_block[1:]:
        if line.startswith("**") and line.endswith("**"):
            break
        intro.append(line)
    total = len(lines) - (1 if text.endswith("\n") else 0)
    positions = [
        next(index for index in range(end + 1, len(lines)) if lines[index] == entry["anchor"]) + 1
        for entry in entries
    ]
    block = [START] + intro
    group = None
    for index, entry in enumerate(entries):
        if entry["group"] != group:
            if group is not None:
                block.append("")
            group = entry["group"]
            block.append("**%s**" % group)
        last = positions[index + 1] - 1 if index + 1 < len(entries) else total
        block.append("- L%d-%d %s" % (positions[index], last, entry["title"]))
    block.append(END)
    if len(block) != len(old_block):
        raise SystemExit("The contents block changed length; add or remove its entries by hand first.")
    return "\n".join(lines[:start] + block + lines[end + 1:])


def main(argv: list[str]) -> int:
    spec = ROOT / "CODEX_SPEC.md"
    text = spec.read_text(encoding="utf-8")
    entries = json.loads((ROOT / ".CODEX_SPEC.contents.json").read_text(encoding="utf-8"))
    new = rebuild(text, entries)
    if "--check" in argv:
        print("contents up to date" if new == text else "contents out of date")
        return 0 if new == text else 1
    spec.write_text(new, encoding="utf-8")
    print("contents rebuilt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
