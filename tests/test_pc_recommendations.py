"""Do the recommendations work? Buy what KITWISE says to buy, and the build must be complete.

- Every motherboard alone: add every cheapest fix, and the build is READY.
- Every processor alone: every suggested board really takes it, and the board plus its fixes completes the build.
- 300 seeded random builds: the verdict matches the checks, every "won't work" part really fails every board in the
  build, the cost adds up, and adding the fixes leaves nothing missing.
"""

from __future__ import annotations

import json
import random
import unittest
from pathlib import Path

from kitwise.engine import kit_from_parsed
from kitwise.parser_rules import normalize
from kitwise.pc.engine import evaluate_pc
from kitwise.pc.parser import parse_pc_listing, pc_vocabulary
from kitwise.store import Store

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / "data" / "seed" / "pc_catalog.json").read_text(encoding="utf-8"))
GROUPS = ("cpus", "motherboards", "memory", "gpus", "psus", "cases", "coolers", "storage")
PRODUCTS = {row["id"]: row for group in GROUPS for row in CATALOG[group]}
KIND = {"cpus": "cpu", "motherboards": "motherboard", "memory": "memory", "gpus": "gpu", "psus": "psu", "cases": "case",
        "coolers": "cooler", "storage": "storage"}
KIND_OF = {row["id"]: KIND[group] for group in GROUPS for row in CATALOG[group]}
SUPPORT = {(row["chipset_id"], row["generation_id"]): row["bios_update"] for row in CATALOG["chipset_support"]}


def kit(product_ids: list[str]) -> dict:
    offers = [{"product_id": pid, "position": index, "includes": []} for index, pid in enumerate(product_ids)]
    listing = {"id": "T1", "title": "test", "raw_text": "test", "price_usd": None, "parser": "rules", "excluded": [],
               "offers": offers, "unresolved": []}
    return {"kit_id": None, "kit_name": "Test build", "source": "pasted", "listings": [listing]}


def with_fixes(product_ids: list[str], report: dict) -> list[str]:
    """The build after buying every fix: a fix replaces the listed parts of its kind."""
    fix_kinds = {fix["kind"] for fix in report["fixes"]}
    kept = [pid for pid in product_ids if KIND_OF[pid] not in fix_kinds]
    return kept + [fix["product_id"] for fix in report["fixes"]]


def statuses(report: dict) -> dict[str, tuple[str, str]]:
    return {item["requirement"]: (item["status"], item["reason"]) for item in report["bodies"][0]["requirements"]}


def incompatible_with_every_board(product: dict, kind: str, boards: list[dict], cases: list[dict]) -> bool:
    """The oracle for "won't work": the part fails every listed board (or, for a supply, every listed case)."""
    def fails(board: dict) -> bool:
        if kind == "cpu":
            return product["socket_id"] != board["socket_id"] or (board["chipset_id"], product["generation_id"]) not in SUPPORT
        if kind == "memory":
            return product["memory_type_id"] != board["memory_type_id"]
        if kind == "cooler":
            return board["socket_id"] not in [fit["socket_id"] for fit in product["sockets"]]
        if kind == "case":
            return board["form_factor_id"] not in product["form_factor_ids"]
        return False
    if kind == "psu":
        return bool(cases) and all(product["psu_form_factor_id"] not in case["psu_form_factor_ids"] for case in cases)
    return all(fails(board) for board in boards)


def compatible_build(rng: random.Random) -> list[str]:
    """A random build whose parts all fit, by the oracle's reading of the catalog JSON (not the graph)."""
    while True:
        board = rng.choice(CATALOG["motherboards"])
        cpus = [cpu for cpu in CATALOG["cpus"] if cpu["socket_id"] == board["socket_id"]
                and (board["chipset_id"], cpu["generation_id"]) in SUPPORT
                and (not SUPPORT[(board["chipset_id"], cpu["generation_id"])]
                     or cpu["generation_id"] in board["bios_ready_generation_ids"])]
        kits = [k for k in CATALOG["memory"] if k["memory_type_id"] == board["memory_type_id"]
                and (k["modules"] or 0) <= board["memory_slots"]]
        coolers = [c for c in CATALOG["coolers"]
                   if any(f["socket_id"] == board["socket_id"] and not f["mounting_kit"] for f in c["sockets"])]
        cases = [c for c in CATALOG["cases"] if board["form_factor_id"] in c["form_factor_ids"]]
        if not (cpus and kits and coolers and cases):
            continue
        cpu, ram, cooler, case = rng.choice(cpus), rng.choice(kits), rng.choice(coolers), rng.choice(cases)
        fits_cooler = (cooler["cooler_type"] == "air" and cooler["height_mm"] <= case["max_cooler_height_mm"]) or (
            cooler["cooler_type"] == "aio" and case["max_radiator_mm"] is not None
            and cooler["radiator_mm"] <= case["max_radiator_mm"])
        gpus = [g for g in CATALOG["gpus"] if g["length_mm"] is not None and g["length_mm"] <= case["max_gpu_length_mm"]]
        gpu = rng.choice(gpus) if gpus and (rng.random() < 0.8 or not cpu["integrated_graphics"]) else None
        psus = [p for p in CATALOG["psus"] if p["psu_form_factor_id"] in case["psu_form_factor_ids"]
                and p["wattage_w"] >= (gpu["recommended_psu_w"] if gpu else 0)]
        if not fits_cooler or not psus or (gpu is None and not cpu["integrated_graphics"]):
            continue
        return [board["id"], cpu["id"], ram["id"], cooler["id"], case["id"], rng.choice(psus)["id"],
                rng.choice(CATALOG["storage"])["id"]] + ([gpu["id"]] if gpu else [])


class PcRecommendationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.store = Store(str(ROOT / "data" / "pc.rl"))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.store.close()

    def evaluate(self, product_ids: list[str]) -> dict:
        return evaluate_pc(self.store, kit(product_ids))

    def test_every_bare_board_plus_its_fixes_is_ready(self) -> None:
        failures = []
        for board in CATALOG["motherboards"]:
            report = self.evaluate([board["id"]])
            unfixed = [name for name, (status, _r) in statuses(report).items() if status == "MISSING"
                       and not any(fix["requirement"] == name for fix in report["fixes"])]
            completed = self.evaluate(with_fixes([board["id"]], report))
            if unfixed or completed["verdict"] != "READY":
                failures.append((board["id"], unfixed, completed["verdict"], statuses(completed)))
        self.assertEqual(failures, [], "%d boards fail, first: %s" % (len(failures), failures[:2]))

    def test_every_processor_gets_boards_that_take_it(self) -> None:
        failures = []
        for cpu in CATALOG["cpus"]:
            report = self.evaluate([cpu["id"]])
            self.assertEqual(report["verdict"], "NO_BODY")
            suggestions = report["body_suggestions"]
            if not suggestions:
                failures.append((cpu["id"], "no board suggested"))
                continue
            for suggestion in suggestions:
                board = PRODUCTS[suggestion["body_id"]]
                key = (board["chipset_id"], cpu["generation_id"])
                if board["socket_id"] != cpu["socket_id"] or key not in SUPPORT:
                    failures.append((cpu["id"], board["id"], "board does not take the processor"))
                    continue
                needs_update = SUPPORT[key] and cpu["generation_id"] not in board["bios_ready_generation_ids"]
                if needs_update != suggestion["bios_update"]:
                    failures.append((cpu["id"], board["id"], "BIOS flag", suggestion["bios_update"]))
                build = [cpu["id"], board["id"]]
                first = self.evaluate(build)
                done = self.evaluate(with_fixes(build, first))
                left = {name: value for name, value in statuses(done).items() if value[0] not in ("OK", "WARN")}
                allowed = {"processor": ("UNKNOWN", "bios_update")} if needs_update else {}
                if left != allowed:
                    failures.append((cpu["id"], board["id"], left))
        self.assertEqual(failures, [], "%d failures, first: %s" % (len(failures), failures[:3]))

    def test_cheapest_suggested_board_comes_first(self) -> None:
        for cpu in CATALOG["cpus"]:
            suggestions = self.evaluate([cpu["id"]])["body_suggestions"]
            order = [(item["bios_update"], item["used_price_usd"], item["body_id"]) for item in suggestions]
            self.assertEqual(order, sorted(order), cpu["id"])

    def test_random_compatible_builds_are_ready(self) -> None:
        """300 builds assembled from parts the oracle says fit together: every one must be READY."""
        rng = random.Random(2026)
        failures = []
        for _round in range(300):
            build = compatible_build(rng)
            report = self.evaluate(build)
            if report["verdict"] != "READY" or report["fixes"] or report["incompatible_items"]:
                failures.append((build, report["verdict"], {k: v for k, v in statuses(report).items() if v[0] != "OK"}))
        self.assertEqual(failures, [], "%d of 300 compatible builds are not READY, first: %s" % (len(failures), failures[:3]))

    def test_random_compatible_builds_written_as_listings_are_ready(self) -> None:
        """End to end: 200 compatible builds, each part named by a random alias in 1 to 4 priced listings."""
        rng = random.Random(77)
        vocab = pc_vocabulary(self.store)
        ambiguous = {normalize(entry["alias"]) for entry in CATALOG["ambiguous_aliases"]}
        failures = []
        for number in range(200):
            build = compatible_build(rng)
            names = []
            for pid in build:
                aliases = [a for a in PRODUCTS[pid]["aliases"] if normalize(a) not in ambiguous]
                alias = rng.choice(aliases)
                if PRODUCTS[pid].get("generic") and KIND_OF[pid] == "memory":
                    alias = "16GB " + alias
                elif PRODUCTS[pid].get("generic") and KIND_OF[pid] == "storage":
                    alias = "1TB " + alias
                names.append(alias.upper() if rng.random() < 0.3 else alias)
            rng.shuffle(names)
            cut = sorted(rng.sample(range(1, len(names)), rng.randint(0, min(3, len(names) - 1))))
            groups = [names[a:b] for a, b in zip([0] + cut, cut + [len(names)])]
            prices = [rng.randint(20, 900) for _group in groups]
            blocks = [" + ".join(group) + ", works great. $%d" % price for group, price in zip(groups, prices)]
            parsed = [parse_pc_listing("P%d" % (i + 1), block, vocab) for i, block in enumerate(blocks)]
            report = evaluate_pc(self.store, kit_from_parsed(parsed))
            read = sorted(offer["product_id"] for listing in parsed for offer in listing["offers"])
            if read != sorted(build) or report["verdict"] != "READY" or report["cost"]["listed_total_usd"] != sum(prices):
                failures.append((blocks, sorted(set(build) ^ set(read)), report["verdict"]))
        self.assertEqual(failures, [], "%d of 200 failed, first: %s" % (len(failures), failures[:2]))

    def test_random_builds_hold_every_invariant(self) -> None:
        rng = random.Random(1129)
        failures = []
        checked_fixes = 0
        for _round in range(300):
            build = [rng.choice(CATALOG["motherboards"])["id"]]
            for group in ("cpus", "memory", "gpus", "psus", "cases", "coolers", "storage"):
                if rng.random() < 0.75:
                    build.append(rng.choice(CATALOG[group])["id"])
            report = self.evaluate(build)
            checks = statuses(report)
            board = PRODUCTS[build[0]]
            cases = [PRODUCTS[pid] for pid in build if KIND_OF[pid] == "case"]
            # 1. The verdict follows the checks.
            if report["verdict"] == "READY" and any(status not in ("OK", "WARN") for status, _r in checks.values()):
                failures.append((build, "READY with a failing check", checks))
            if any(status == "MISSING" for status, _r in checks.values()) and report["verdict"] != "NEEDS_PARTS":
                failures.append((build, "MISSING but not NEEDS_PARTS", report["verdict"]))
            # 2. Every "won't work" part fails every board in the build, and only those are listed.
            listed = {item["product_id"] for item in report["incompatible_items"]}
            for pid in build[1:]:
                bad = incompatible_with_every_board(PRODUCTS[pid], KIND_OF[pid], [board], cases)
                if bad != (pid in listed):
                    failures.append((build, "won't work disagrees", pid, bad))
            # 3. The cost of the fixes adds up.
            total = sum(fix["used_price_usd"] for fix in report["fixes"])
            if abs(report["cost"]["fixes_total_usd"] - total) > 0.01:
                failures.append((build, "fix total", report["cost"]["fixes_total_usd"], total))
            # 4. Buying the fixes leaves nothing missing.
            if report["fixes"] and all(status != "MISSING" or any(fix["requirement"] == name for fix in report["fixes"])
                                       for name, (status, _r) in checks.items()):
                checked_fixes += 1
                done = self.evaluate(with_fixes(build, report))
                still = {name: value for name, value in statuses(done).items() if value[0] == "MISSING"}
                if still:
                    failures.append((build, "still missing after the fixes", still))
        self.assertGreater(checked_fixes, 100)
        self.assertEqual(failures, [], "%d failures, first: %s" % (len(failures), failures[:3]))


if __name__ == "__main__":
    unittest.main()
