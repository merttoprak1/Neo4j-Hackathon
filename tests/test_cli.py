from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

KIT_B_TEXT = """\
KITWISE | Canon R6 with an EF lens | NEEDS_PARTS
Not ready: 2 parts missing, about $102 more to complete.

Canon EOS R6
  lens         MISSING  Canon EF 50mm f/1.8 STM needs Canon Mount Adapter EF-EOS R to fit Canon EOS R6.
                        path: Canon EOS R6 -HAS_MOUNT-> Canon RF <-FITS_BODY_MOUNT- Canon Mount Adapter EF-EOS R -ACCEPTS_LENS_MOUNT-> Canon EF <-HAS_MOUNT- Canon EF 50mm f/1.8 STM
                        path: Canon EF 50mm f/1.8 STM -COVERS-> Full frame -IMAGE_CIRCLE_COVERS-> Full frame <-HAS_SENSOR- Canon EOS R6
  battery      ok       The Canon EOS R6 listing includes a battery (Canon LP-E6 family).
                        path: Canon EOS R6 -USES_BATTERY-> Canon LP-E6 family
  charging     warn     No charger, but Canon EOS R6 can charge its battery in camera over USB.
                        path: Canon EOS R6 -USES_BATTERY-> Canon LP-E6 family
  memory_card  MISSING  Canon EOS R6 needs a memory card: SD / SDHC / SDXC. For 4K video, an SD card must be U3 / V30 or faster.
                        path: Canon EOS R6 -ACCEPTS_CARD-> SD / SDHC / SDXC

Cheapest fixes
  + Buy Canon Mount Adapter EF-EOS R (~$90) so Canon EF 50mm f/1.8 STM fits Canon EOS R6
  + Buy SanDisk Extreme SDXC 64GB (V30) (~$12) for Canon EOS R6

Won't work
  ! Canon LP-E17 battery is the Canon LP-E17 type; no body in this kit uses it.

Cost: listed $1,265 | to complete +$102 | estimated $1,367 | avoidable $30
"""

LISTING_FLAGS = [
    "Canon EOS R6 body, battery and charger included, $1,100",
    "Canon RF 50mm f/1.8 STM $140",
    "SanDisk Extreme PRO 128GB SDXC $20",
]


def run_cli(
    args: list[str],
    extra_env: dict | None = None,
    stdin: str | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run ``python -m kitwise`` with telemetry disabled."""
    env = os.environ.copy()
    env["DO_NOT_TRACK"] = "1"
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        [sys.executable, "-m", "kitwise", *args],
        cwd=str(ROOT),
        env=env,
        input=stdin,
        capture_output=True,
        text=True,
        check=False,
    )


class CliTests(unittest.TestCase):
    def test_kit_b_text_report(self) -> None:
        result = run_cli(["evaluate", "--kit", "kit-b"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, KIT_B_TEXT)

    def test_kit_b_json(self) -> None:
        result = run_cli(["evaluate", "--kit", "kit-b", "--json"])
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["verdict"], "NEEDS_PARTS")
        self.assertEqual(report["cost"]["estimated_total_usd"], 1367.0)

    def test_example_files_json(self) -> None:
        messy = run_cli(["evaluate", "--file", "examples/messy.txt", "--json"])
        self.assertEqual(messy.returncode, 0, messy.stderr)
        messy_report = json.loads(messy.stdout)
        self.assertEqual(messy_report["verdict"], "UNKNOWN")
        self.assertEqual(
            messy_report["unknowns"][0]["did_you_mean"][0]["product_id"],
            "sony-fe-28-70",
        )
        self.assertEqual(len(messy_report["listings"]), 2)

        ready = run_cli(["evaluate", "--file", "examples/listings.txt", "--json"])
        self.assertEqual(ready.returncode, 0, ready.stderr)
        ready_report = json.loads(ready.stdout)
        self.assertEqual(ready_report["verdict"], "READY")
        self.assertEqual(ready_report["cost"]["estimated_total_usd"], 1260.0)
        self.assertEqual(len(ready_report["listings"]), 3)

        unknown = run_cli(["evaluate", "--file", "examples/unknown.txt", "--json"])
        self.assertEqual(unknown.returncode, 0, unknown.stderr)
        unknown_report = json.loads(unknown.stdout)
        self.assertEqual(unknown_report["verdict"], "UNKNOWN")
        self.assertEqual(len(unknown_report["listings"]), 2)

    def test_listing_flags_are_not_split(self) -> None:
        args = ["evaluate", "--json"]
        for text in LISTING_FLAGS:
            args.extend(["--listing", text])
        result = run_cli(args)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["verdict"], "READY")
        self.assertEqual(report["cost"]["estimated_total_usd"], 1260.0)
        self.assertEqual(len(report["listings"]), 3)

        pasted = LISTING_FLAGS[0] + "\n---\n" + LISTING_FLAGS[1]
        whole = run_cli(["evaluate", "--listing", pasted, "--json"])
        self.assertEqual(whole.returncode, 0, whole.stderr)
        self.assertEqual(len(json.loads(whole.stdout)["listings"]), 1)

        split = run_cli(["evaluate", "--file", "-", "--json"], stdin=pasted)
        self.assertEqual(split.returncode, 0, split.stderr)
        self.assertEqual(len(json.loads(split.stdout)["listings"]), 2)

    def test_unknown_kit_exits_4(self) -> None:
        result = run_cli(["evaluate", "--kit", "nope"])
        self.assertEqual(result.returncode, 4)
        self.assertEqual(result.stdout, "")

    def test_missing_store_exits_3(self) -> None:
        result = run_cli(
            ["evaluate", "--kit", "kit-b"],
            {"KITWISE_STORE": "/nonexistent.rl"},
        )
        self.assertEqual(result.returncode, 3)
        self.assertIn("scripts/build_graph.py", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_incomplete_cost_and_ask_the_seller(self) -> None:
        result = run_cli(["evaluate", "--file", "examples/unknown.txt"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Ask the seller", result.stdout)
        self.assertIn("did you mean", result.stdout)
        self.assertIn(" | not final: unknowns or unpriced listings", result.stdout)
        suggestion_lines = [
            line for line in result.stdout.splitlines() if line.startswith("      did you mean ")
        ]
        self.assertTrue(suggestion_lines)
        for line in suggestion_lines:
            self.assertTrue(line.endswith("?"), line)

    def test_missing_llm_key_matches_the_rules_verdict(self) -> None:
        blank = {
            "ANTHROPIC_API_KEY": "",
            "OPENAI_API_KEY": "",
            "KITWISE_ANTHROPIC_MODEL": "",
            "KITWISE_OPENAI_MODEL": "",
        }
        rules = run_cli(["evaluate", "--file", "examples/listings.txt", "--parser", "rules", "--json"])
        fallback = run_cli(
            ["evaluate", "--file", "examples/listings.txt", "--parser", "anthropic", "--json"],
            blank,
        )
        self.assertEqual(rules.returncode, 0, rules.stderr)
        self.assertEqual(fallback.returncode, 0, fallback.stderr)
        rules_report = json.loads(rules.stdout)
        fallback_report = json.loads(fallback.stdout)
        self.assertEqual(fallback_report["verdict"], rules_report["verdict"])
        self.assertEqual(len(fallback_report["listings"]), len(rules_report["listings"]))
        for left, right in zip(rules_report["listings"], fallback_report["listings"]):
            self.assertTrue(right["parser"].startswith("rules (fallback"))
            right["parser"] = left["parser"]
        self.assertEqual(fallback_report, rules_report)

        parsed = run_cli(["parse", "--file", "examples/listings.txt", "--parser", "openai"], blank)
        self.assertEqual(parsed.returncode, 0, parsed.stderr)
        rows = json.loads(parsed.stdout)
        self.assertTrue(rows)
        self.assertTrue(all(row["parser"].startswith("rules (fallback: openai unavailable)") for row in rows))

    def test_ollama_without_a_model_matches_the_rules_verdict(self) -> None:
        blank = {
            "ANTHROPIC_API_KEY": "",
            "OPENAI_API_KEY": "",
            "KITWISE_ANTHROPIC_MODEL": "",
            "KITWISE_OPENAI_MODEL": "",
            "KITWISE_OLLAMA_MODEL": "",
            "KITWISE_OLLAMA_URL": "",
        }
        rules = run_cli(["evaluate", "--file", "examples/listings.txt", "--parser", "rules", "--json"])
        fallback = run_cli(
            ["evaluate", "--file", "examples/listings.txt", "--parser", "ollama", "--json"],
            blank,
        )
        self.assertEqual(rules.returncode, 0, rules.stderr)
        self.assertEqual(fallback.returncode, 0, fallback.stderr)
        rules_report = json.loads(rules.stdout)
        fallback_report = json.loads(fallback.stdout)
        self.assertEqual(fallback_report["verdict"], rules_report["verdict"])
        self.assertEqual(len(fallback_report["listings"]), len(rules_report["listings"]))
        for left, right in zip(rules_report["listings"], fallback_report["listings"]):
            self.assertTrue(right["parser"].startswith("rules (fallback: ollama unavailable)"))
            right["parser"] = left["parser"]
        self.assertEqual(fallback_report, rules_report)

    def test_unknown_parser_is_a_usage_error(self) -> None:
        result = run_cli(["evaluate", "--file", "examples/listings.txt", "--parser", "llm"])
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")

    def test_sources_are_mutually_exclusive(self) -> None:
        result = run_cli(
            ["evaluate", "--kit", "kit-b", "--file", "examples/listings.txt"]
        )
        self.assertEqual(result.returncode, 2)

    def test_evaluate_requires_a_source(self) -> None:
        result = run_cli(["evaluate"])
        self.assertEqual(result.returncode, 2)

    def test_serve_rejects_other_hosts(self) -> None:
        refused = run_cli(["serve", "--host", "0.0.0.0"])
        self.assertEqual(refused.returncode, 2)
        self.assertIn("127.0.0.1", refused.stderr)
        self.assertEqual(refused.stdout, "")

        local = run_cli(["serve", "--host", "localhost"])
        self.assertEqual(local.returncode, 2)
        self.assertEqual(local.stdout, "")

    def test_kits_and_parse(self) -> None:
        kits = run_cli(["kits"])
        self.assertEqual(kits.returncode, 0, kits.stderr)
        ids = [row["kit_id"] for row in json.loads(kits.stdout)]
        self.assertIn("kit-b", ids)

        parsed = run_cli(["parse", "--file", "examples/listings.txt"])
        self.assertEqual(parsed.returncode, 0, parsed.stderr)
        rows = json.loads(parsed.stdout)
        self.assertEqual([row["id"] for row in rows], ["P1", "P2", "P3"])
        self.assertTrue(all(row["parser"] == "rules" for row in rows))

    def test_stats_and_query_still_work(self) -> None:
        stats = run_cli(["stats"])
        self.assertEqual(stats.returncode, 0, stats.stderr)
        payload = json.loads(stats.stdout)
        self.assertIn("fingerprint", payload)
        self.assertIn("nodes", payload)

        query = run_cli(["query", "RETURN 1 AS n"])
        self.assertEqual(query.returncode, 0, query.stderr)
        envelope = json.loads(query.stdout)
        self.assertEqual(envelope["columns"], ["n"])
        self.assertEqual(envelope["rows"], [{"n": 1}])
