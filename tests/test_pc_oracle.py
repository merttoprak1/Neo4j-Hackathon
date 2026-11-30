"""The graph's answers, checked against a second, independent reading of the catalog JSON.

Each rule is written again here in plain Python from data/seed/pc_catalog.json, without the graph. Every pair
of parts the rule covers is then run through the real Cypher (kitwise/pc/queries.py on data/pc.rl), and the two
answers must agree: about 13,000 pairs in all.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from kitwise.pc import queries as q
from kitwise.store import Store

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / "data" / "seed" / "pc_catalog.json").read_text(encoding="utf-8"))
CPUS = CATALOG["cpus"]
BOARDS = CATALOG["motherboards"]
RAM = CATALOG["memory"]
GPUS = CATALOG["gpus"]
PSUS = CATALOG["psus"]
CASES = CATALOG["cases"]
COOLERS = CATALOG["coolers"]
DRIVES = CATALOG["storage"]
SUPPORT = {(row["chipset_id"], row["generation_id"]): row["bios_update"] for row in CATALOG["chipset_support"]}
CHIP_YEARS = {row["id"]: row["release_year"] for row in CATALOG["gpu_chips"]}
ITX_AM4 = next(board for board in BOARDS if board["id"] == "asus-rog-strix-b550-i-gaming")
ITX_LGA1700 = next(board for board in BOARDS if board["id"] == "asus-rog-strix-z790-i-gaming-wifi")
BASE = {"unresolved_kinds": [], "bios_updated": [], "mounting_kit_ids": []}


def cheapest(rows: list[dict]) -> str | None:
    rows = sorted(rows, key=lambda row: (row["used_price_usd"], row["id"]))
    return rows[0]["id"] if rows else None


def native(cpu: dict, board: dict) -> bool:
    key = (board["chipset_id"], cpu["generation_id"])
    return cpu["socket_id"] == board["socket_id"] and key in SUPPORT and (
        not SUPPORT[key] or cpu["generation_id"] in board["bios_ready_generation_ids"])


def expect_processor(cpu: dict, board: dict) -> tuple[str, str]:
    if cpu["socket_id"] != board["socket_id"]:
        return "MISSING", "wrong_socket"
    if (board["chipset_id"], cpu["generation_id"]) not in SUPPORT:
        return "MISSING", "chipset_unsupported"
    return ("OK", "kit_item") if native(cpu, board) else ("UNKNOWN", "bios_update")


def expect_memory(kit: dict, board: dict) -> tuple[str, str]:
    if kit["memory_type_id"] != board["memory_type_id"]:
        return "MISSING", "wrong_memory_type"
    if kit["modules"] is not None and kit["modules"] > board["memory_slots"]:
        return "WARN", "kit_item"
    return "OK", "kit_item"


def socket_fit(cooler: dict, socket_id: str) -> dict | None:
    return next((fit for fit in cooler["sockets"] if fit["socket_id"] == socket_id), None)


def expect_cooling(cooler: dict, board: dict) -> tuple[str, str]:
    fit = socket_fit(cooler, board["socket_id"])
    if fit is None:
        return "MISSING", "wrong_socket"
    return ("UNKNOWN", "mounting_kit") if fit["mounting_kit"] else ("OK", "kit_item")


def expect_gpu_in_case(gpu: dict, case: dict) -> tuple[str, str]:
    if gpu["length_mm"] is None:
        return "UNKNOWN", "gpu_length_unknown"
    if gpu["length_mm"] > case["max_gpu_length_mm"]:
        return "MISSING", "gpu_too_long"
    return "OK", "kit_item"


def expect_cooler_in_case(cooler: dict, case: dict) -> tuple[str, str]:
    if cooler["cooler_type"] == "air":
        if cooler["height_mm"] > case["max_cooler_height_mm"]:
            return "MISSING", "cooler_too_tall"
        return "OK", "kit_item"
    if case["max_radiator_mm"] is None:
        return "WARN", "radiator_fit_unknown"
    if cooler["radiator_mm"] > case["max_radiator_mm"]:
        return "MISSING", "radiator_too_big"
    return "OK", "kit_item"


class PcOracleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.store = Store(str(ROOT / "data" / "pc.rl"))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.store.close()

    def requirement(self, name: str, board: dict, kit_ids: list[str]) -> dict:
        params = dict(BASE, board_id=board["id"], kit_ids=kit_ids, plan_ids=kit_ids)
        return self.store.run(q.REQUIREMENT_QUERIES[name], params)[0]

    def check_pairs(self, name: str, pairs: list[tuple[dict, list[str], tuple[str, str]]]) -> None:
        wrong = []
        for board, kit_ids, expected in pairs:
            row = self.requirement(name, board, kit_ids)
            if (row["status"], row["reason"]) != expected:
                wrong.append((board["id"], kit_ids, expected, (row["status"], row["reason"])))
        self.assertEqual(wrong, [], "%s: %d of %d disagree, first: %s" % (name, len(wrong), len(pairs), wrong[:3]))

    # --- one rule, every pair -----------------------------------------------------------------

    def test_every_processor_on_every_board(self) -> None:
        self.check_pairs("processor", [(board, [cpu["id"]], expect_processor(cpu, board))
                                       for cpu in CPUS for board in BOARDS])

    def test_every_ram_kit_on_every_board(self) -> None:
        self.check_pairs("memory", [(board, [kit["id"]], expect_memory(kit, board)) for kit in RAM for board in BOARDS])

    def test_every_cooler_on_every_board(self) -> None:
        self.check_pairs("cooling", [(board, [cooler["id"]], expect_cooling(cooler, board))
                                     for cooler in COOLERS for board in BOARDS])

    def test_every_board_in_every_case(self) -> None:
        pairs = []
        for case in CASES:
            for board in BOARDS:
                fits = board["form_factor_id"] in case["form_factor_ids"]
                pairs.append((board, [case["id"]], ("OK", "kit_item") if fits else ("MISSING", "board_too_big")))
        self.check_pairs("case", pairs)

    def test_every_graphics_card_in_every_case(self) -> None:
        self.check_pairs("case", [(ITX_AM4, [case["id"], gpu["id"]], expect_gpu_in_case(gpu, case))
                                  for gpu in GPUS for case in CASES])

    def test_every_cooler_in_every_case(self) -> None:
        pairs = []
        for cooler in COOLERS:
            board = ITX_AM4 if socket_fit(cooler, "am4") else ITX_LGA1700 if socket_fit(cooler, "lga1700") else None
            if board is None:
                continue  # the LGA1200 stock cooler: the catalog has no Mini-ITX LGA1200 board
            pairs += [(board, [case["id"], cooler["id"]], expect_cooler_in_case(cooler, case)) for case in CASES]
        self.check_pairs("case", pairs)

    def test_every_power_supply_in_every_case(self) -> None:
        pairs = []
        for psu in PSUS:
            for case in CASES:
                fits = psu["psu_form_factor_id"] in case["psu_form_factor_ids"]
                pairs.append((ITX_AM4, [case["id"], psu["id"]], ("OK", "kit_item") if fits else ("MISSING", "psu_wrong_size")))
        self.check_pairs("case", pairs)

    def test_every_power_supply_with_every_graphics_card(self) -> None:
        pairs = []
        for psu in PSUS:
            for gpu in GPUS:
                enough = psu["wattage_w"] >= gpu["recommended_psu_w"]
                pairs.append((ITX_AM4, [gpu["id"], psu["id"]], ("OK", "kit_item") if enough else ("MISSING", "underpowered")))
        self.check_pairs("power", pairs)

    def test_built_in_graphics_for_every_processor(self) -> None:
        pairs = []
        for cpu in CPUS:
            board = next(board for board in BOARDS if native(cpu, board) or board["socket_id"] == cpu["socket_id"])
            expected = ("OK", "integrated_graphics") if cpu["integrated_graphics"] else ("MISSING", "cpu_without_graphics")
            pairs.append((board, [cpu["id"]], expected))
        self.check_pairs("graphics", pairs)

    def test_every_drive_on_every_board(self) -> None:
        pairs = []
        for drive in DRIVES:
            for board in BOARDS:
                fits = bool(set(drive["storage_interface_ids"]) & set(board["storage_interface_ids"]))
                pairs.append((board, [drive["id"]], ("OK", "kit_item") if fits else ("MISSING", "none_in_kit")))
        self.check_pairs("storage", pairs)

    # --- the cheapest fix for an empty board ----------------------------------------------------

    def test_cheapest_fixes_for_every_bare_board(self) -> None:
        wrong = []
        for board in BOARDS:
            expected = {
                "processor": cheapest([cpu for cpu in CPUS if native(cpu, board)]),
                "memory": cheapest([kit for kit in RAM if not kit["generic"] and kit["modules"] is not None
                                    and kit["memory_type_id"] == board["memory_type_id"]
                                    and kit["modules"] <= board["memory_slots"]]),
                "storage": cheapest([drive for drive in DRIVES if not drive["generic"] and drive["solid_state"]
                                     and set(drive["storage_interface_ids"]) & set(board["storage_interface_ids"])]),
                "cooling": cheapest([cooler for cooler in COOLERS if not cooler["stock"]
                                     and (socket_fit(cooler, board["socket_id"]) or {}).get("mounting_kit") is False]),
                "case": cheapest([case for case in CASES if board["form_factor_id"] in case["form_factor_ids"]]),
                "power": cheapest([psu for psu in PSUS if not psu["generic"]]),
            }
            for name, product_id in expected.items():
                row = self.requirement(name, board, [])
                got = (row.get("fix") or {}).get("product_id")
                if got != product_id:
                    wrong.append((board["id"], name, product_id, got))
        self.assertEqual(wrong, [], "%d fixes disagree, first: %s" % (len(wrong), wrong[:5]))

    def test_every_graphics_fix_fits_the_case_and_the_supply(self) -> None:
        wrong = []
        board = ITX_AM4
        cpu = "amd-ryzen-5-5600x"  # no built-in graphics, so the graphics check needs a card
        generation = next(row["generation_id"] for row in CPUS if row["id"] == cpu)
        cpu_year = next(row["release_year"] for row in CATALOG["cpu_generations"] if row["id"] == generation)
        for case in CASES:
            for psu in PSUS:
                if psu["psu_form_factor_id"] not in case["psu_form_factor_ids"]:
                    continue
                kit_ids = [cpu, case["id"], psu["id"]]
                fix = self.requirement("graphics", board, kit_ids).get("fix")
                options = [gpu for gpu in GPUS if gpu["length_mm"] is not None
                           and gpu["length_mm"] <= case["max_gpu_length_mm"]
                           and gpu["recommended_psu_w"] <= psu["wattage_w"]]
                # A card from the processor's era first: its chip at most a year older than the generation.
                era = [gpu for gpu in options if CHIP_YEARS[gpu["chip_id"]] >= cpu_year - 1]
                expected = cheapest(era or options)
                if (fix or {}).get("product_id") != expected:
                    wrong.append((case["id"], psu["id"], expected, fix))
        self.assertEqual(wrong, [], "%d graphics fixes disagree, first: %s" % (len(wrong), wrong[:3]))


if __name__ == "__main__":
    unittest.main()
