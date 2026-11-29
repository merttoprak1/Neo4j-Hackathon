"""Write data/seed/catalog.json in its canonical layout and keep the copy in CODEX_SPEC.md §5.1 identical.

    python scripts/catalog_format.py           # rewrite both files from data/seed/catalog.json
    python scripts/catalog_format.py --check   # exit 1 if either file is not in canonical form or they differ

Canonical layout: one top-level key per line, one record per line, keys in their original order.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "data" / "seed" / "catalog.json"
SPEC = ROOT / "CODEX_SPEC.md"
SPEC_START = "### 5.1 `data/seed/catalog.json`\n\n```json\n"
SPEC_END = "\n```\n\n### 5.2"


def render(catalog: dict) -> str:
    """Return the canonical text of ``catalog`` (no trailing newline)."""
    groups = []
    for key, records in catalog.items():
        lines = ",\n".join("    " + json.dumps(record, ensure_ascii=False) for record in records)
        groups.append('  "%s": [\n%s\n  ]' % (key, lines))
    return "{\n" + ",\n".join(groups) + "\n}"


def spec_block(spec: str) -> tuple[int, int]:
    """Return the start and end offsets of the catalog JSON inside the spec."""
    start = spec.index(SPEC_START) + len(SPEC_START)
    return start, spec.index(SPEC_END, start)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="only check; change nothing")
    args = parser.parse_args(argv)
    text = render(json.loads(CATALOG.read_text(encoding="utf-8")))
    spec = SPEC.read_text(encoding="utf-8")
    start, end = spec_block(spec)
    if args.check:
        problems = []
        if CATALOG.read_text(encoding="utf-8") != text + "\n":
            problems.append("data/seed/catalog.json is not in canonical layout")
        if spec[start:end] != text:
            problems.append("CODEX_SPEC.md §5.1 differs from data/seed/catalog.json")
        for problem in problems:
            print(problem)
        return 1 if problems else 0
    CATALOG.write_text(text + "\n", encoding="utf-8")
    SPEC.write_text(spec[:start] + text + spec[end:], encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
