from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import relate

from kitwise.queries import (
    FINGERPRINT_NODES,
    FINGERPRINT_RELATIONSHIPS,
    STATS_LABELS,
    STATS_RELATIONSHIPS,
    STATS_TOTALS,
)


def store_path() -> str:
    """Return ``KITWISE_STORE`` or the repository's ``data/kitwise.rl``."""
    override = os.environ.get("KITWISE_STORE")
    if override:
        return override
    return str(Path(__file__).resolve().parents[1] / "data" / "kitwise.rl")


class Store:
    """Read-only Relate connection by default.

    A writable store is only for ``scripts/build_graph.py``. The app path
    never opens one.
    """

    def __init__(self, path: str | None = None, read_only: bool = True) -> None:
        self.path = store_path() if path is None else os.fspath(path)
        self.read_only = read_only
        if read_only and not os.path.exists(self.path):
            raise FileNotFoundError(
                f"Relate store not found at {self.path}. Run: python scripts/build_graph.py"
            )
        self._conn = relate.connect(self.path, read_only=read_only)

    def __enter__(self) -> Store:
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        self.close()

    def close(self) -> None:
        """Close the connection. A second call does nothing."""
        conn = self._conn
        if conn is not None:
            self._conn = None
            conn.close()

    def run(self, cypher: str, params: dict | None = None) -> list[dict]:
        """Run ``cypher`` and return each row as a dict."""
        cursor = self._conn.execute(cypher, params or {})
        return [dict(row) for row in cursor.fetchall()]

    def envelope(self, cypher: str, params: dict | None = None) -> dict:
        """Return the ``{columns, rows}`` shape of ``relate --mode envelope``."""
        cursor = self._conn.execute(cypher, params or {})
        rows = cursor.fetchall()
        description = cursor.description or []
        return {
            "columns": [column[0] for column in description],
            "rows": [row.to_dict() for row in rows],
        }

    def stats(self) -> dict:
        """Return node and relationship counts."""
        totals = self.run(STATS_TOTALS)[0]
        return {
            "nodes": totals["nodes"],
            "relationships": totals["relationships"],
            "labels": {row["label"]: row["nodes"] for row in self.run(STATS_LABELS)},
            "relationship_types": {
                row["type"]: row["relationships"]
                for row in self.run(STATS_RELATIONSHIPS)
            },
        }

    def fingerprint(self) -> str:
        """Return the SHA-256 hex digest of the store's sorted content."""
        node_lines = sorted(
            json.dumps(
                {"labels": sorted(row["labels"]), "props": row["props"]},
                sort_keys=True,
            )
            for row in self.run(FINGERPRINT_NODES)
        )
        relationship_lines = sorted(
            json.dumps(row, sort_keys=True)
            for row in self.run(FINGERPRINT_RELATIONSHIPS)
        )
        payload = "\n".join(node_lines + ["--"] + relationship_lines)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    @staticmethod
    def relate_version() -> str:
        """Return the installed ``relate-db`` version."""
        return relate.__version__
