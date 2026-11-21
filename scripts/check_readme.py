"""Check the README opening required by CODEX_SPEC.md §13.2."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
REQUIRED_HEADINGS = (
    "Use case",
    "How it uses Relate",
    "Setup and run",
    "Where the data lives",
)
RELATE_LINES = (
    "- Mode:",
    "- Why this mode:",
    "- What the graph models:",
)


def _fail(message: str) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(1)


def _headings(lines: list[str]) -> list[str]:
    found = []
    for line in lines:
        if line.startswith("## "):
            found.append(line[3:].strip())
    return found


def _sections(lines: list[str]) -> dict[str, str]:
    sections: dict[str, list[str]] = {}
    current: str | None = None
    body: list[str] = []
    for line in lines:
        if line.startswith("## "):
            if current is not None:
                sections[current] = "\n".join(body)
            current = line[3:].strip()
            body = []
        elif current is not None:
            body.append(line)
    if current is not None:
        sections[current] = "\n".join(body)
    return sections


def main() -> int:
    """Print ``README OK`` or exit 1 with a message naming the failed check."""
    if not README.is_file():
        _fail("README.md is missing at " + str(README))
    lines = README.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "# KITWISE":
        found = lines[0] if lines else "<empty file>"
        _fail("first line must be '# KITWISE', found: " + found)
    headings = _headings(lines)
    if headings[:4] != list(REQUIRED_HEADINGS):
        found = ", ".join(headings[:4]) if headings else "<none>"
        _fail(
            "first four ## headings must be "
            + ", ".join(REQUIRED_HEADINGS)
            + "; found: "
            + found
        )
    sections = _sections(lines)
    relate = sections.get("How it uses Relate", "")
    for prefix in RELATE_LINES:
        if not any(line.startswith(prefix) for line in relate.splitlines()):
            _fail("How it uses Relate is missing a line starting with " + prefix)
    mode = next(line for line in relate.splitlines() if line.startswith("- Mode:"))
    if "single file" not in mode:
        _fail("Mode line must contain 'single file', found: " + mode)
    where = sections.get("Where the data lives", "")
    if "data/kitwise.rl" not in where:
        _fail("Where the data lives must contain data/kitwise.rl")
    graph = sections.get("See the graph")
    if graph is None:
        _fail("missing ## See the graph")
    if graph.count("```mermaid") < 2:
        _fail("See the graph must contain at least two ```mermaid blocks")
    if "scripts/serve_bolt.sh" not in graph:
        _fail("See the graph must contain scripts/serve_bolt.sh")
    print("README OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
