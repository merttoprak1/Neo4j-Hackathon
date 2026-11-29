from __future__ import annotations

import os
from pathlib import Path

from kitwise.store import Store


def pc_store_path() -> str:
    """Return ``KITWISE_PC_STORE`` or the repository's ``data/pc.rl``."""
    override = os.environ.get("KITWISE_PC_STORE")
    if override:
        return override
    return str(Path(__file__).resolve().parents[2] / "data" / "pc.rl")


def open_pc_store() -> Store:
    """Open the PC parts store read-only. Raise ``FileNotFoundError`` when it is missing."""
    path = pc_store_path()
    if not os.path.exists(path):
        raise FileNotFoundError(f"PC parts store not found at {path}. Run: python scripts/build_pc_graph.py")
    return Store(path)
