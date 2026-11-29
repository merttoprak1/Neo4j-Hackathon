"""The PC parts catalog (data/seed/pc_catalog.json) and its store (data/pc.rl)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from kitwise.parser_rules import normalize
from kitwise.store import Store

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / "data" / "seed" / "pc_catalog.json").read_text(encoding="utf-8"))
LISTINGS = json.loads((ROOT / "data" / "seed" / "pc_listings.json").read_text(encoding="utf-8"))
PC_STORE = ROOT / "data" / "pc.rl"
GROUPS = ("cpus", "motherboards", "memory", "gpus", "psus", "cases", "coolers", "storage")

EXPECTED_LABELS = {
    "Alias": 1261, "Brand": 31, "Case": 18, "Chipset": 23, "Cooler": 26, "Cpu": 71, "CpuGeneration": 14,
    "FormFactor": 3, "Gpu": 91, "GpuChip": 54, "Kit": 6, "Listing": 29, "Memory": 19, "MemoryType": 4,
    "Motherboard": 59, "Product": 335, "Psu": 31, "PsuFormFactor": 2, "Socket": 5, "Storage": 20,
    "StorageInterface": 2, "UnresolvedMention": 1,
}


def _ids(group: str) -> set[str]:
    return {row["id"] for row in CATALOG[group]}


def build(out: Path) -> dict:
    env = dict(os.environ, DO_NOT_TRACK="1")
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build_pc_graph.py"), "--force", "--out", str(out)],
        cwd=ROOT, env=env, capture_output=True, text=True, check=False,
    )
    if result.returncode != 0:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)


class PcCatalogTests(unittest.TestCase):
    def test_product_ids_are_unique(self) -> None:
        ids = [row["id"] for group in GROUPS for row in CATALOG[group]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), 335)

    def test_every_reference_resolves(self) -> None:
        brands, sockets = _ids("brands"), _ids("sockets")
        generations, chipsets = _ids("cpu_generations"), {row["id"]: row for row in CATALOG["chipsets"]}
        memory_types, form_factors = _ids("memory_types"), _ids("form_factors")
        psu_form_factors, interfaces, chips = _ids("psu_form_factors"), _ids("storage_interfaces"), _ids("gpu_chips")
        coolers = {row["id"]: row for row in CATALOG["coolers"]}
        for group in GROUPS:
            for row in CATALOG[group]:
                self.assertIn(row["brand"], brands, row["id"])
        for row in CATALOG["cpus"]:
            self.assertIn(row["socket_id"], sockets)
            self.assertIn(row["generation_id"], generations)
            stock = row["stock_cooler_id"]
            if stock is not None:
                self.assertTrue(coolers[stock]["stock"], row["id"])
                self.assertIn(row["socket_id"], [fit["socket_id"] for fit in coolers[stock]["sockets"]], row["id"])
        for row in CATALOG["motherboards"]:
            self.assertEqual(chipsets[row["chipset_id"]]["socket_id"], row["socket_id"], row["id"])
            self.assertIn(row["form_factor_id"], form_factors)
            self.assertIn(row["memory_type_id"], memory_types)
            self.assertTrue(set(row["storage_interface_ids"]) <= interfaces)
            self.assertIn(row["memory_slots"], (2, 4))
        for row in CATALOG["memory"]:
            self.assertIn(row["memory_type_id"], memory_types)
        for row in CATALOG["gpus"]:
            self.assertIn(row["chip_id"], chips)
        for row in CATALOG["psus"]:
            self.assertIn(row["psu_form_factor_id"], psu_form_factors)
        for row in CATALOG["cases"]:
            self.assertTrue(set(row["form_factor_ids"]) <= form_factors)
            self.assertTrue(set(row["psu_form_factor_ids"]) <= psu_form_factors)
        for row in CATALOG["coolers"]:
            self.assertTrue({fit["socket_id"] for fit in row["sockets"]} <= sockets)
        for row in CATALOG["storage"]:
            self.assertTrue(set(row["storage_interface_ids"]) <= interfaces)
        for row in CATALOG["chipset_support"]:
            self.assertIn(row["chipset_id"], chipsets)
            self.assertIn(row["generation_id"], generations)

    def test_every_processor_runs_on_some_catalog_board(self) -> None:
        support = {(row["chipset_id"], row["generation_id"]): row["bios_update"] for row in CATALOG["chipset_support"]}
        native = {generation for (_chipset, generation), update in support.items() if not update}
        board_chipsets = {row["chipset_id"] for row in CATALOG["motherboards"]}
        for cpu in CATALOG["cpus"]:
            self.assertTrue(any((chipset, cpu["generation_id"]) in support for chipset in board_chipsets), cpu["id"])
        # Ryzen 5000 and Intel 14th gen launched after every chipset of their socket in the catalog,
        # so each of those boards may need a BIOS update first.
        self.assertEqual({cpu["generation_id"] for cpu in CATALOG["cpus"]} - native, {"zen3", "raptor-lake-refresh"})

    def test_bios_rules_follow_launch_order(self) -> None:
        support = {(row["chipset_id"], row["generation_id"]): row["bios_update"] for row in CATALOG["chipset_support"]}
        # A chipset that launched before a processor generation needs a BIOS update for it.
        self.assertTrue(support[("b450", "zen2")])
        self.assertTrue(support[("b550", "zen3")])
        self.assertFalse(support[("b550", "zen2")])
        self.assertTrue(support[("b650", "zen5")])
        self.assertFalse(support[("b850", "zen5-x3d")])
        self.assertTrue(support[("z690", "raptor-lake")])
        self.assertFalse(support[("z790", "raptor-lake")])
        self.assertTrue(support[("z790", "raptor-lake-refresh")])
        self.assertNotIn(("b550", "zen4"), support)  # AM4 boards never run AM5 processors
        # Chipsets that never run a generation have no edge at all, so the graph answers "unsupported".
        self.assertNotIn(("b550", "zen-plus"), support)  # AMD: no Ryzen 2000 on B550 or A520
        self.assertNotIn(("a520", "zen-plus"), support)
        self.assertFalse(support[("b450", "zen-plus")])
        self.assertNotIn(("b460", "rocket-lake"), support)  # Intel: no 11th gen on B460 or H410
        self.assertNotIn(("h410", "rocket-lake"), support)
        self.assertTrue(support[("z490", "rocket-lake")])
        self.assertTrue(support[("b650", "zen4-apu")])  # Ryzen 8000G came after B650
        self.assertFalse(support[("b850", "zen4-apu")])

    def test_lengths_and_power(self) -> None:
        chips = {row["id"]: row for row in CATALOG["gpu_chips"]}
        for gpu in CATALOG["gpus"]:
            self.assertGreaterEqual(gpu["recommended_psu_w"], chips[gpu["chip_id"]]["recommended_psu_w"], gpu["id"])
            if gpu["id"].startswith("gpu-"):
                self.assertIsNone(gpu["length_mm"], gpu["id"])  # "RTX 3080" alone does not say which card
            else:
                self.assertTrue(150 <= gpu["length_mm"] <= 370, gpu["id"])
        for case in CATALOG["cases"]:
            self.assertTrue(300 <= case["max_gpu_length_mm"] <= 450, case["id"])
            self.assertTrue(140 <= case["max_cooler_height_mm"] <= 190, case["id"])

    def test_aliases_name_one_product_unless_listed_as_ambiguous(self) -> None:
        owners: dict[str, set[str]] = {}
        for group in GROUPS:
            for row in CATALOG[group]:
                for alias in row["aliases"]:
                    owners.setdefault(normalize(alias), set()).add(row["id"])
        shared = {alias: ids for alias, ids in owners.items() if len(ids) > 1}
        self.assertEqual(shared, {})
        for entry in CATALOG["ambiguous_aliases"]:
            self.assertNotIn(normalize(entry["alias"]), owners, entry["alias"])
            self.assertGreaterEqual(len(entry["products"]), 2)

    def test_no_processor_alias_is_a_bare_number(self) -> None:
        # "3600" is also a RAM speed and "5600" a Radeon model.
        for cpu in CATALOG["cpus"]:
            for alias in cpu["aliases"]:
                self.assertFalse(alias.isdigit(), (cpu["id"], alias))

    def test_ddr4_boards_say_ddr4_in_every_alias(self) -> None:
        for board in CATALOG["motherboards"]:
            if board["socket_id"] != "lga1700":
                continue
            for alias in board["aliases"]:
                if board["memory_type_id"] == "ddr4":
                    self.assertTrue(alias.endswith((" ddr4", " d4")), alias)
                elif board["id"] + "-ddr4" in _ids("motherboards"):
                    self.assertTrue(alias.endswith((" ddr5", " d5")), alias)

    def test_catalog_json_matches_its_source(self) -> None:
        result = subprocess.run([sys.executable, str(ROOT / "scripts" / "pc_catalog_source.py"), "--check"],
                                cwd=ROOT, capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_every_product_is_read_from_its_own_name(self) -> None:
        """A seller who copies the catalog name gets that product, so no other alias shadows it."""
        from kitwise.pc.parser import parse_pc_listing, pc_vocabulary

        by_id = {row["id"]: row for group in GROUPS for row in CATALOG[group]}
        with Store(str(PC_STORE)) as store:
            vocab = pc_vocabulary(store)
            for product_id, row in by_id.items():
                if row.get("generic") or row["brand"] == "unbranded" or product_id.startswith("gpu-"):
                    continue  # a type ("DDR4 RAM") or a chip ("RTX 3080") has no name of its own
                if row.get("stock"):
                    continue  # "stock cooler" means the cooler of the processor in the same listing
                name = row["name"].replace(" (AMD reference card)", " reference")
                parsed = parse_pc_listing("T", name + " $100", vocab)
                offered = [offer["product_id"] for offer in parsed["offers"]]
                asked = [pid for item in parsed["unresolved"] for pid in item["candidates"]]
                # A DDR5 board's official name omits "DDR5", so it is asked about with its DDR4 twin.
                self.assertTrue(offered == [product_id] or (not offered and product_id in asked),
                                (row["name"], offered, parsed["unresolved"]))

    def test_demo_listings_and_kits(self) -> None:
        listing_ids = {row["id"] for row in LISTINGS["listings"]}
        self.assertEqual(len(listing_ids), len(LISTINGS["listings"]))
        for kit in LISTINGS["kits"]:
            self.assertTrue(set(kit["listing_ids"]) <= listing_ids, kit["id"])


class PcStoreTests(unittest.TestCase):
    def test_label_counts(self) -> None:
        with Store(str(PC_STORE)) as store:
            self.assertEqual(store.stats()["labels"], EXPECTED_LABELS)

    def test_committed_store_matches_a_fresh_build(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            summary = build(Path(tmp) / "pc.rl")
            with Store(str(PC_STORE)) as committed:
                self.assertEqual(summary["fingerprint"], committed.fingerprint())
            self.assertFalse((Path(tmp) / ".building-pc.rl").exists())

    def test_build_refuses_to_overwrite_without_force(self) -> None:
        env = dict(os.environ, DO_NOT_TRACK="1")
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "build_pc_graph.py"), "--out", str(PC_STORE)],
            cwd=ROOT, env=env, capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("--force", result.stderr)


if __name__ == "__main__":
    unittest.main()
