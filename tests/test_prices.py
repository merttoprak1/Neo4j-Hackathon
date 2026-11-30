"""Researched price ranges: every product has a valid range, the graph stores it, and reports add it up."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

from kitwise.engine import _money_range, evaluate, kit_from_store
from kitwise.pc.engine import evaluate_pc
from kitwise.store import Store

ROOT = Path(__file__).resolve().parents[1]
CAMERA_GROUPS = ("bodies", "lenses", "adapters", "batteries", "chargers", "memory_cards")
PC_GROUPS = ("cpus", "motherboards", "memory", "gpus", "psus", "cases", "coolers", "storage")


def _load(name: str):
    """Load a script from scripts/ (they import each other by name)."""
    if str(ROOT / "scripts") not in sys.path:
        sys.path.insert(0, str(ROOT / "scripts"))
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _products(path: str, groups: tuple[str, ...]) -> list[dict]:
    catalog = json.loads((ROOT / "data" / "seed" / path).read_text(encoding="utf-8"))
    return [row for group in groups for row in catalog[group]]


CAMERA = _products("catalog.json", CAMERA_GROUPS)
PC = _products("pc_catalog.json", PC_GROUPS)


class PriceRangeTests(unittest.TestCase):
    def assert_valid(self, products: list[dict]) -> None:
        bad = []
        for row in products:
            low, typical, high = row["used_price_low_usd"], row["used_price_usd"], row["used_price_high_usd"]
            if not (0 < low < high and low <= typical <= high) or row["price_basis"] not in ("market", "estimate"):
                bad.append((row["id"], low, typical, high, row["price_basis"]))
            elif high - low > max(20, 0.7 * typical):  # "not too wide": a range a buyer can use
                bad.append((row["id"], low, typical, high, "too wide"))
        self.assertEqual(bad, [])

    def test_every_camera_product_has_a_valid_range(self) -> None:
        self.assertEqual(len(CAMERA), 310)
        self.assert_valid(CAMERA)

    def test_every_pc_part_has_a_valid_range(self) -> None:
        self.assertEqual(len(PC), 335)
        self.assert_valid(PC)

    def test_market_and_estimate_counts_match_the_docs(self) -> None:
        counts = {
            name: (sum(row["price_basis"] == "market" for row in rows), sum(row["price_basis"] == "estimate" for row in rows))
            for name, rows in (("camera", CAMERA), ("pc", PC))
        }
        self.assertEqual(counts, {"camera": (240, 70), "pc": (223, 112)})
        docs = (ROOT / "docs" / "price-sources.md").read_text(encoding="utf-8")
        self.assertIn("| Cameras (310 products) | 240 | 70 |", docs)
        self.assertIn("| PC parts (335 products) | 223 | 112 |", docs)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("240 of 310 camera products and 223 of 335 PC parts use market data", readme)

    def test_a_named_graphics_card_takes_its_chips_range(self) -> None:
        by_chip: dict[str, set] = {}
        for row in PC:
            if "chip_id" in row:
                by_chip.setdefault(row["chip_id"], set()).add(
                    (row["used_price_low_usd"], row["used_price_usd"], row["used_price_high_usd"]))
        self.assertEqual({chip: len(ranges) for chip, ranges in by_chip.items() if len(ranges) != 1}, {})

    def test_camera_catalog_matches_its_price_table(self) -> None:
        result = subprocess.run([sys.executable, str(ROOT / "scripts" / "camera_prices.py"), "--check"],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_pc_catalog_matches_its_price_table(self) -> None:
        result = subprocess.run([sys.executable, str(ROOT / "scripts" / "pc_catalog_source.py"), "--check"],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)


class PriceRuleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.rules = _load("price_rules")

    def test_rounding_steps(self) -> None:
        r = self.rules
        self.assertEqual([r.step(12), r.step(120), r.step(560), r.step(1400)], [1, 5, 10, 50])
        self.assertEqual((r.down(1712), r.up(1712), r.near(1712)), (1700, 1750, 1700))
        self.assertEqual((r.down(999), r.up(321), r.near(115)), (990, 330, 115))

    def test_one_market_price_is_plus_or_minus_15_percent(self) -> None:
        self.assertEqual(self.rules.market(474), (400, 470, 550, "market"))

    def test_a_sold_median_widens_the_range(self) -> None:
        self.assertEqual(self.rules.market(649, 595, 700, 686), (590, 650, 700, "market"))
        self.assertEqual(self.rules.market(900, 850, 920, 981), (850, 900, 990, "market"))

    def test_a_range_never_runs_far_from_the_typical_price(self) -> None:
        low, typical, high, _basis = self.rules.market(1400, 1300, 1950)  # sparse data: p75 is 39% above
        self.assertEqual((low, typical, high), (1300, 1400, 1750))

    def test_an_estimate_is_marked(self) -> None:
        self.assertEqual(self.rules.estimate(75, 105, 90), (75, 90, 105, "estimate"))
        self.assertEqual(self.rules.estimate(40, 60), (40, 50, 60, "estimate"))

    def test_money_range_text(self) -> None:
        self.assertEqual(_money_range(1150, 1650), "$1,150–1,650")
        self.assertEqual(_money_range(75, 75), "$75")
        self.assertEqual(_money_range(8, 18), "$8–18")


class PricesInTheGraphTests(unittest.TestCase):
    def check_store(self, path: Path, products: list[dict]) -> None:
        with Store(str(path)) as store:
            rows = store.run("MATCH (p:Product) RETURN p.id AS id, p.used_price_low_usd AS low, p.used_price_usd AS typical, "
                             "p.used_price_high_usd AS high, p.price_basis AS basis")
        got = {row["id"]: (row["low"], row["typical"], row["high"], row["basis"]) for row in rows}
        want = {row["id"]: (float(row["used_price_low_usd"]), float(row["used_price_usd"]),
                            float(row["used_price_high_usd"]), row["price_basis"]) for row in products}
        self.assertEqual(got, want)

    def test_camera_store_holds_every_range(self) -> None:
        self.check_store(ROOT / "data" / "kitwise.rl", CAMERA)

    def test_pc_store_holds_every_range(self) -> None:
        self.check_store(ROOT / "data" / "pc.rl", PC)


class PricesInReportsTests(unittest.TestCase):
    def check_report(self, report: dict) -> None:
        cost = report["cost"]
        fixes = report["fixes"]
        self.assertTrue(fixes)
        self.assertEqual(cost["fixes_low_usd"], sum(fix["used_price_low_usd"] for fix in fixes))
        self.assertEqual(cost["fixes_high_usd"], sum(fix["used_price_high_usd"] for fix in fixes))
        self.assertEqual(cost["fixes_total_usd"], sum(fix["used_price_usd"] for fix in fixes))
        self.assertEqual(cost["estimated_low_usd"], cost["listed_total_usd"] + cost["fixes_low_usd"])
        self.assertEqual(cost["estimated_high_usd"], cost["listed_total_usd"] + cost["fixes_high_usd"])
        self.assertLessEqual(cost["estimated_low_usd"], cost["estimated_total_usd"])
        self.assertLessEqual(cost["estimated_total_usd"], cost["estimated_high_usd"])
        self.assertIn("about " + _money_range(cost["fixes_low_usd"], cost["fixes_high_usd"]) + " more", report["headline"])
        for fix in fixes:
            self.assertIn("(~" + _money_range(fix["used_price_low_usd"], fix["used_price_high_usd"]) + ")", fix["label"])
            self.assertIn(fix["price_basis"], ("market", "estimate"))

    def test_camera_kit_b(self) -> None:
        with Store() as store:
            report = evaluate(store, kit_from_store(store, "kit-b"))
        self.check_report(report)
        self.assertEqual(report["headline"], "Not ready: 2 parts missing, about $83–123 more to complete.")

    def test_pc_build_pc_b(self) -> None:
        with Store(str(ROOT / "data" / "pc.rl")) as store:
            report = evaluate_pc(store, kit_from_store(store, "pc-b"))
        self.check_report(report)
        self.assertEqual(len(report["fixes"]), 6)

    def test_suggestions_carry_a_range(self) -> None:
        with Store() as store:
            report = evaluate(store, kit_from_store(store, "kit-f"))
        self.assertEqual([item["body_id"] for item in report["body_suggestions"]],
                         ["sony-a6000", "sony-a7-ii", "sony-zv-e10"])
        for item in report["body_suggestions"]:
            self.assertLessEqual(item["used_price_low_usd"], item["used_price_usd"])
            self.assertLessEqual(item["used_price_usd"], item["used_price_high_usd"])


if __name__ == "__main__":
    unittest.main()
