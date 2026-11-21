"""Owner-run NVL snapshot of a Browser query. Not part of the app."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUERY_FILE = ROOT / "docs" / "browser-queries.cypher"
STORE_PATH = ROOT / "data" / "kitwise.rl"
OUTPUT = ROOT / "docs" / "kitwise-graph.html"


def browser_statements(text: str) -> list[str]:
    """Split saved Browser queries on a semicolon that ends a line.

    ``//`` lines are comments. Returned statements omit the trailing semicolon.
    """
    statements: list[str] = []
    current: list[str] = []
    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("//"):
            continue
        current.append(stripped)
        if stripped.endswith(";"):
            statement = "\n".join(current).rstrip()
            if statement.endswith(";"):
                statement = statement[:-1].rstrip()
            statements.append(statement)
            current = []
    if current:
        raise ValueError("browser query file has an unterminated statement")
    return statements


def _query(explicit: str | None) -> str:
    """Return ``--query`` or statement 7 from ``docs/browser-queries.cypher``."""
    if explicit is not None:
        statement = explicit.strip()
        if statement.endswith(";"):
            statement = statement[:-1].strip()
        if not statement:
            raise ValueError("--query is empty")
        return statement
    statements = browser_statements(QUERY_FILE.read_text(encoding="utf-8"))
    if len(statements) < 7:
        raise ValueError("docs/browser-queries.cypher has fewer than 7 statements")
    return statements[6]


def main(argv: list[str] | None = None) -> int:
    """Render query 7, or ``--query``, to ``docs/kitwise-graph.html``.

    ``relate`` and ``relate.viz`` are imported here so this file compiles
    without the docs packages (§12.5). Do not run this from the app.
    """
    parser = argparse.ArgumentParser(
        description="Render a KITWISE query as one self-contained HTML graph."
    )
    parser.add_argument(
        "--query",
        default=None,
        help="Cypher to render. Defaults to query 7 in docs/browser-queries.cypher.",
    )
    args = parser.parse_args(argv)
    try:
        query = _query(args.query)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    import relate
    import relate.viz

    conn = relate.connect(str(STORE_PATH), read_only=True)
    try:
        cursor = conn.execute(query)
        vg = relate.viz.to_visualization_graph(
            cursor.fetchall(),
            node_caption={"Mount": "name"},
        )
        rendered = relate.viz.render_html(vg, width="100%", height="700px")
    finally:
        conn.close()

    page = getattr(rendered, "data", None)
    if not isinstance(page, str):
        page = str(rendered)
    OUTPUT.write_text(page, encoding="utf-8")
    print("%d nodes, %d relationships" % (len(vg.nodes), len(vg.relationships)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
