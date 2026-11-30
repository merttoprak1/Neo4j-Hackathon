from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import relate

from kitwise.store import Store, store_path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "scripts" / "build_graph.py"

EXPECTED_LABELS = {
    "Adapter": 9,
    "Alias": 1357,
    "Battery": 19,
    "BatteryStandard": 15,
    "Body": 107,
    "Brand": 17,
    "CardFormat": 5,
    "Charger": 15,
    "Kit": 8,
    "Lens": 141,
    "Listing": 14,
    "MemoryCard": 19,
    "Mount": 8,
    "Product": 310,
    "SensorFormat": 2,
    "SpeedClass": 4,
    "UnresolvedMention": 3,
}

EXPECTED_RELATIONSHIPS = {
    "ACCEPTS_CARD": 140,
    "ACCEPTS_LENS_MOUNT": 12,
    "ALIAS_OF": 1383,
    "CANDIDATE": 2,
    "CHARGES": 15,
    "COVERS": 141,
    "FITS_BODY_MOUNT": 9,
    "HAS_MOUNT": 261,
    "HAS_SENSOR": 107,
    "HAS_UNRESOLVED": 3,
    "IMAGE_CIRCLE_COVERS": 3,
    "INCLUDES": 16,
    "IS_FORMAT": 19,
    "IS_STANDARD": 19,
    "MADE_BY": 310,
    "MEETS": 3,
    "NEEDS_FOR_4K": 78,
    "OFFERS": 19,
    "RATED": 9,
    "SUGGESTED": 5,
    "SUPPORTS_BATTERY": 12,
    "USES_BATTERY": 107,
}


def run_tool(args: list[str], extra_env: dict | None = None) -> subprocess.CompletedProcess[str]:
    """Run a repo command with telemetry disabled and return the completed process."""
    env = os.environ.copy()
    env["DO_NOT_TRACK"] = "1"
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        [sys.executable, *args],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def build(out: Path) -> dict:
    """Build ``out`` and return the script's JSON summary."""
    result = run_tool([str(BUILD), "--out", str(out), "--force"])
    if result.returncode != 0:
        raise AssertionError(result.stderr + result.stdout)
    return json.loads(result.stdout)


class StoreTests(unittest.TestCase):
    def test_label_and_relationship_counts(self) -> None:
        self.assertTrue(Path(store_path()).is_file())
        with Store(store_path(), read_only=True) as store:
            stats = store.stats()
        self.assertEqual(stats["nodes"], 1743)
        self.assertEqual(stats["relationships"], 2673)
        self.assertEqual(stats["labels"], EXPECTED_LABELS)
        self.assertEqual(stats["relationship_types"], EXPECTED_RELATIONSHIPS)

    def test_build_usage_errors(self) -> None:
        bad_suffix = run_tool([str(BUILD), "--out", "store.txt"])
        self.assertEqual(bad_suffix.returncode, 2)
        existing = run_tool([str(BUILD), "--out", store_path()])
        self.assertEqual(existing.returncode, 2)

    def test_stats_and_query_report_counts(self) -> None:
        stats = run_tool(["-m", "kitwise", "stats"])
        self.assertEqual(stats.returncode, 0, stats.stderr)
        payload = json.loads(stats.stdout)
        self.assertEqual(payload["nodes"], 1743)
        self.assertEqual(payload["relationships"], 2673)
        query = (
            "CALL () { MATCH (n) RETURN count(n) AS nodes } "
            "CALL () { MATCH ()-[r]->() RETURN count(r) AS relationships } "
            "RETURN nodes, relationships"
        )
        result = run_tool(["-m", "kitwise", "query", query])
        self.assertEqual(result.returncode, 0, result.stderr)
        envelope = json.loads(result.stdout)
        self.assertEqual(envelope["rows"], [{"nodes": 1743, "relationships": 2673}])

    def test_missing_store_exits_3(self) -> None:
        missing = str(ROOT / "data" / "missing-kitwise.rl")
        for args in (
            ["-m", "kitwise", "stats"],
            ["-m", "kitwise", "query", "RETURN 1 AS ok"],
        ):
            result = run_tool(args, {"KITWISE_STORE": missing})
            self.assertEqual(result.returncode, 3, result.stderr)
            self.assertIn("build_graph.py", result.stderr)

    def test_fingerprints_match(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "first.rl"
            second = Path(tmp) / "second.rl"
            first_summary = build(first)
            second_summary = build(second)
            self.assertEqual(first_summary["nodes"], 1743)
            self.assertEqual(first_summary["relationships"], 2673)
            self.assertEqual(second_summary["nodes"], 1743)
            self.assertEqual(second_summary["relationships"], 2673)
            with Store(str(first)) as built_a, Store(str(second)) as built_b, Store(store_path()) as committed:
                fingerprint = built_a.fingerprint()
                self.assertEqual(fingerprint, built_b.fingerprint())
                self.assertEqual(fingerprint, committed.fingerprint())
                self.assertEqual(fingerprint, first_summary["fingerprint"])

    def test_read_only_store_rejects_write(self) -> None:
        with Store(store_path(), read_only=True) as store:
            with self.assertRaises(relate.OperationalError):
                store.run("CREATE (:Nope {id: 'nope'})")
