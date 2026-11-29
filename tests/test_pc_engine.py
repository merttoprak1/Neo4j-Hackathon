"""PC build verdicts. Every status, fix and unknown below comes from the Cypher in kitwise/pc/queries.py."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from kitwise.engine import confirm_kit, kit_from_store
from kitwise.pc.engine import evaluate_pc
from kitwise.store import Store

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / "data" / "seed" / "pc_catalog.json").read_text(encoding="utf-8"))
PRODUCTS = {row["id"]: row for group in ("cpus", "motherboards", "memory", "gpus", "psus", "cases", "coolers", "storage")
            for row in CATALOG[group]}

AM4_READY = [
    "amd-ryzen-5-3600", "msi-mag-b550-tomahawk", "corsair-vengeance-lpx-16gb-ddr4-3200",
    "nvidia-rtx-3070-founders-edition", "samsung-970-evo-plus", "thermalright-peerless-assassin-120-se",
    "corsair-4000d-airflow", "corsair-rm750x",
]


def kit(*product_ids: str, includes: dict | None = None, unresolved: list | None = None) -> dict:
    offers = [
        {"product_id": product_id, "position": index, "includes": list((includes or {}).get(product_id, []))}
        for index, product_id in enumerate(product_ids)
    ]
    listing = {"id": "T1", "title": "test", "raw_text": "test", "price_usd": None, "parser": "rules",
               "excluded": [], "offers": offers, "unresolved": list(unresolved or [])}
    return {"kit_id": None, "kit_name": "Test build", "source": "pasted", "listings": [listing]}


def swap(build: list[str], old: str, new: str | None) -> list[str]:
    return [new if item == old else item for item in build if not (item == old and new is None)]


class PcEngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.store = Store(str(ROOT / "data" / "pc.rl"))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.store.close()

    def report(self, *product_ids: str, **kwargs) -> dict:
        return evaluate_pc(self.store, kit(*product_ids, **kwargs))

    def requirement(self, report: dict, name: str) -> dict:
        return next(item for item in report["bodies"][0]["requirements"] if item["requirement"] == name)

    def statuses(self, report: dict) -> dict:
        return {item["requirement"]: item["status"] for item in report["bodies"][0]["requirements"]}

    def test_a_complete_build_is_ready(self) -> None:
        report = self.report(*AM4_READY)
        self.assertEqual(report["verdict"], "READY")
        self.assertEqual(set(self.statuses(report).values()), {"OK"})
        self.assertEqual(report["fixes"], [])
        self.assertEqual(report["incompatible_items"], [])
        for requirement in report["bodies"][0]["requirements"]:
            self.assertTrue(requirement["evidence"], requirement["requirement"])

    def test_report_has_the_camera_report_shape(self) -> None:
        keys = {"kit", "verdict", "headline", "listings", "bodies", "fixes", "incompatible_items", "unknowns",
                "body_suggestions", "cost", "graph", "store"}
        self.assertTrue(keys <= set(self.report(*AM4_READY)))

    # --- processor ----------------------------------------------------------------------------

    def test_wrong_socket(self) -> None:
        report = self.report(*swap(AM4_READY, "amd-ryzen-5-3600", "amd-ryzen-7-7800x3d"))
        processor = self.requirement(report, "processor")
        self.assertEqual((processor["status"], processor["reason"]), ("MISSING", "wrong_socket"))
        self.assertEqual(processor["fix"]["product_id"], "amd-ryzen-5-3600")  # cheapest native AM4/B550 chip
        self.assertEqual([item["product_id"] for item in report["incompatible_items"]], ["amd-ryzen-7-7800x3d"])
        self.assertIn("AMD AM5", report["incompatible_items"][0]["detail"])

    def test_bios_update_is_asked_unless_the_listing_says_it_is_done(self) -> None:
        build = swap(AM4_READY, "amd-ryzen-5-3600", "amd-ryzen-5-5600x")
        report = self.report(*build)
        self.assertEqual(report["verdict"], "UNKNOWN")
        self.assertEqual(self.requirement(report, "processor")["reason"], "bios_update")
        self.assertIn("BIOS version", report["unknowns"][0]["ask_seller"])
        report = self.report(*build, includes={"msi-mag-b550-tomahawk": ["bios_updated"]})
        self.assertEqual(report["verdict"], "READY")
        self.assertEqual(self.requirement(report, "processor")["caveats"], ["bios_updated_per_listing"])

    def test_a_board_whose_first_bios_already_runs_the_chip(self) -> None:
        # MSI's B450 "MAX" boards shipped with Ryzen 3000 support; other B450 boards may need an update.
        processor = self.requirement(self.report("amd-ryzen-5-3600x", "msi-b450m-pro-vdh-max"), "processor")
        self.assertEqual((processor["status"], processor["reason"]), ("OK", "kit_item"))
        processor = self.requirement(self.report("amd-ryzen-5-3600x", "gigabyte-b450m-ds3h"), "processor")
        self.assertEqual((processor["status"], processor["reason"]), ("UNKNOWN", "bios_update"))
        processor = self.requirement(self.report("amd-ryzen-5-5600x", "msi-b450m-pro-vdh-max"), "processor")
        self.assertEqual(processor["reason"], "bios_update")  # MAX covers Ryzen 3000, not Ryzen 5000

    def test_chipsets_that_never_run_a_generation(self) -> None:
        report = self.report("amd-ryzen-5-2600", "gigabyte-b550m-ds3h")
        self.assertEqual(self.requirement(report, "processor")["reason"], "chipset_unsupported")
        self.assertIn("does not run it", report["incompatible_items"][0]["detail"])
        report = self.report("intel-core-i5-11400f", "msi-mag-b460m-mortar")
        self.assertEqual(self.requirement(report, "processor")["reason"], "chipset_unsupported")
        processor = self.requirement(self.report("intel-core-i9-11900k", "asus-tuf-gaming-z490-plus"), "processor")
        self.assertEqual(processor["reason"], "bios_update")

    # --- memory -------------------------------------------------------------------------------

    def test_ddr5_on_a_ddr4_board(self) -> None:
        report = self.report(*swap(AM4_READY, "corsair-vengeance-lpx-16gb-ddr4-3200", "corsair-vengeance-32gb-ddr5-6000"))
        memory = self.requirement(report, "memory")
        self.assertEqual((memory["status"], memory["reason"]), ("MISSING", "wrong_memory_type"))
        self.assertEqual(PRODUCTS[memory["fix"]["product_id"]]["memory_type_id"], "ddr4")
        self.assertEqual([item["product_id"] for item in report["incompatible_items"]], ["corsair-vengeance-32gb-ddr5-6000"])

    def test_laptop_ram_does_not_fit_a_desktop_board(self) -> None:
        report = self.report(*swap(AM4_READY, "corsair-vengeance-lpx-16gb-ddr4-3200", "generic-ddr4-sodimm"))
        self.assertEqual(self.requirement(report, "memory")["status"], "MISSING")
        self.assertIn("SO-DIMM", report["incompatible_items"][0]["detail"])

    def test_more_sticks_than_slots_is_a_warning(self) -> None:
        build = ["amd-ryzen-5-3600", "asus-rog-strix-b550-i-gaming", "corsair-vengeance-lpx-16gb-ddr4-3200",
                 "gskill-ripjaws-v-16gb-ddr4-3600"]
        memory = self.requirement(self.report(*build), "memory")
        self.assertEqual((memory["status"], memory["caveats"]), ("WARN", ["too_many_modules"]))
        self.assertIn("2 slots for 4 sticks", memory["detail"])

    # --- graphics, storage --------------------------------------------------------------------

    def test_built_in_graphics_count_and_f_chips_do_not(self) -> None:
        build = ["amd-ryzen-5-7600", "asrock-b650m-pro-rs"]
        graphics = self.requirement(self.report(*build), "graphics")
        self.assertEqual((graphics["status"], graphics["caveats"]), ("OK", ["integrated_graphics"]))
        graphics = self.requirement(self.report("intel-core-i5-12400f", "msi-pro-b760m-a-wifi-ddr4"), "graphics")
        self.assertEqual((graphics["status"], graphics["reason"]), ("MISSING", "cpu_without_graphics"))

    def test_a_graphics_fix_fits_the_listed_case_and_power_supply(self) -> None:
        report = self.report("intel-core-i5-12400f", "msi-pro-b760m-a-wifi-ddr4", "coolermaster-nr200p",
                             "corsair-cv550")
        fix = self.requirement(report, "graphics")["fix"]
        gpu = PRODUCTS[fix["product_id"]]
        self.assertLessEqual(gpu["length_mm"], 330)
        self.assertLessEqual(gpu["recommended_psu_w"], 550)

    def test_missing_storage(self) -> None:
        storage = self.requirement(self.report(*swap(AM4_READY, "samsung-970-evo-plus", None)), "storage")
        self.assertEqual(storage["status"], "MISSING")
        self.assertFalse(PRODUCTS[storage["fix"]["product_id"]]["generic"])
        self.assertTrue(PRODUCTS[storage["fix"]["product_id"]]["solid_state"])  # never suggest a hard drive to boot from

    # --- cooling ------------------------------------------------------------------------------

    def test_stock_cooler_not_listed_is_missing_with_a_hint(self) -> None:
        cooling = self.requirement(self.report(*swap(AM4_READY, "thermalright-peerless-assassin-120-se", None)), "cooling")
        self.assertEqual((cooling["status"], cooling["reason"]), ("MISSING", "stock_cooler_not_listed"))
        self.assertIn("Wraith Stealth", cooling["detail"])

    def test_an_intel_mounting_kit_is_asked_unless_the_listing_includes_it(self) -> None:
        build = ["intel-core-i5-13600k", "msi-mag-z790-tomahawk-wifi-ddr4", "noctua-nh-d15"]
        cooling = self.requirement(self.report(*build), "cooling")
        self.assertEqual((cooling["status"], cooling["reason"]), ("UNKNOWN", "mounting_kit"))
        cooling = self.requirement(self.report(*build, includes={"noctua-nh-d15": ["mounting_kit"]}), "cooling")
        self.assertEqual((cooling["status"], cooling["caveats"]), ("OK", ["mounting_kit_per_listing"]))
        cooling = self.requirement(self.report("amd-ryzen-5-3600", "msi-mag-b550-tomahawk", "noctua-nh-d15"), "cooling")
        self.assertEqual(cooling["status"], "OK")  # AM4 brackets were always in the box

    def test_a_cooler_for_another_socket(self) -> None:
        report = self.report("intel-core-i5-13600k", "msi-mag-z790-tomahawk-wifi-ddr4", "amd-wraith-stealth")
        self.assertEqual(self.requirement(report, "cooling")["reason"], "wrong_socket")
        self.assertEqual([item["product_id"] for item in report["incompatible_items"]], ["amd-wraith-stealth"])

    # --- case -----------------------------------------------------------------------------------

    def test_small_case_conflicts_and_the_case_fix_holds_everything(self) -> None:
        build = ["intel-core-i7-13700k", "asus-rog-strix-z790-i-gaming-wifi", "gskill-flare-x5-32gb-ddr5-6000",
                 "asus-rog-strix-rtx-4090-oc", "coolermaster-nr200p", "arctic-liquid-freezer-iii-360",
                 "corsair-rm850x", "wd-black-sn850x"]
        report = self.report(*build)
        case = self.requirement(report, "case")
        self.assertEqual(case["status"], "MISSING")
        self.assertIn("358 mm", case["detail"])
        self.assertIn("360 mm radiator", case["detail"])
        fix = PRODUCTS[case["fix"]["product_id"]]
        self.assertGreaterEqual(fix["max_gpu_length_mm"], 358)
        self.assertGreaterEqual(fix["max_radiator_mm"], 360)
        self.assertIn("atx-psu", fix["psu_form_factor_ids"])
        # The power fix belongs in the new case, not the SFX-only NR200P.
        power = self.requirement(report, "power")
        self.assertEqual(power["reason"], "underpowered")
        self.assertEqual(PRODUCTS[power["fix"]["product_id"]]["psu_form_factor_id"], "atx-psu")
        self.assertGreaterEqual(PRODUCTS[power["fix"]["product_id"]]["wattage_w"], 1000)

    def test_an_atx_board_in_a_micro_atx_case(self) -> None:
        report = self.report(*swap(AM4_READY, "corsair-4000d-airflow", "coolermaster-q300l"))
        self.assertEqual(self.requirement(report, "case")["reason"], "board_too_big")
        self.assertEqual([item["product_id"] for item in report["incompatible_items"]], ["coolermaster-q300l"])

    def test_an_air_cooler_one_millimetre_too_tall_and_the_case_that_fits_it(self) -> None:
        build = ["amd-ryzen-7-5800x3d", "asus-rog-strix-b550-i-gaming", "generic-ddr4", "coolermaster-nr200p",
                 "corsair-sf750", "thermalright-phantom-spirit-120-se", "wd-black-sn850x",
                 "amd-rx-7600-reference"]
        report = self.report(*build, includes={"asus-rog-strix-b550-i-gaming": ["bios_updated"]})
        case = self.requirement(report, "case")
        self.assertEqual((case["status"], case["reason"]), ("MISSING", "cooler_too_tall"))
        self.assertIn("154 mm tall", case["detail"])
        # The vented-panel NR200 takes 155 mm and an SFX supply; the glass-panel NR200P takes 153 mm.
        self.assertEqual(case["fix"]["product_id"], "coolermaster-nr200")

    def test_no_catalog_fix_says_so(self) -> None:
        build = ["amd-ryzen-7-5800x3d", "asus-rog-strix-b550-i-gaming", "generic-ddr4", "coolermaster-nr200p",
                 "corsair-sf750", "thermalright-peerless-assassin-120-se", "wd-black-sn850x",
                 "asus-rog-strix-rtx-4090-oc"]
        report = self.report(*build, includes={"asus-rog-strix-b550-i-gaming": ["bios_updated"]})
        case = self.requirement(report, "case")
        self.assertIsNone(case["fix"])  # no ITX case with an SFX supply takes a 358 mm card and a 155 mm cooler
        self.assertIn("No case in the KITWISE catalog fits", case["detail"])
        self.assertIn("no part in the KITWISE catalog fixes", report["headline"])

    def test_a_card_of_unknown_length(self) -> None:
        report = self.report(*swap(AM4_READY, "nvidia-rtx-3070-founders-edition", "gpu-rtx-3080"))
        case = self.requirement(report, "case")
        self.assertEqual((case["status"], case["reason"]), ("UNKNOWN", "gpu_length_unknown"))
        self.assertEqual(report["verdict"], "UNKNOWN")
        self.assertIn("length", report["unknowns"][0]["ask_seller"])

    def test_an_aio_in_a_case_with_unknown_radiator_support(self) -> None:
        build = swap(swap(AM4_READY, "corsair-4000d-airflow", "nzxt-h5-flow-2024"),
                     "thermalright-peerless-assassin-120-se", "arctic-liquid-freezer-iii-360")
        case = self.requirement(self.report(*build), "case")
        self.assertEqual((case["status"], case["caveats"]), ("WARN", ["radiator_fit_unknown"]))

    # --- power --------------------------------------------------------------------------------

    def test_an_underpowered_supply(self) -> None:
        report = self.report(*swap(AM4_READY, "corsair-rm750x", "corsair-cv550"))
        power = self.requirement(report, "power")
        self.assertEqual((power["status"], power["reason"]), ("MISSING", "underpowered"))
        self.assertIn("650 W", power["detail"])
        self.assertGreaterEqual(PRODUCTS[power["fix"]["product_id"]]["wattage_w"], 650)

    def test_an_atx_supply_in_an_sfx_case(self) -> None:
        build = ["intel-core-i5-12400", "asus-rog-strix-z790-i-gaming-wifi", "coolermaster-nr200p", "corsair-rm750x"]
        report = self.report(*build)
        self.assertIn("psu_wrong_size", [row.get("reason") for row in report["bodies"][0]["requirements"]])
        self.assertEqual([item["product_id"] for item in report["incompatible_items"]], ["corsair-rm750x"])

    # --- fixes compose ------------------------------------------------------------------------

    def test_fixes_for_a_bare_board_fit_each_other(self) -> None:
        report = self.report("msi-mag-b550-tomahawk")
        fixes = {fix["requirement"]: PRODUCTS[fix["product_id"]] for fix in report["fixes"]}
        self.assertEqual(set(fixes), {"processor", "memory", "graphics", "storage", "cooling", "case", "power"})
        self.assertGreaterEqual(fixes["case"]["max_gpu_length_mm"], fixes["graphics"]["length_mm"])
        self.assertGreaterEqual(fixes["power"]["wattage_w"], fixes["graphics"]["recommended_psu_w"])
        self.assertIn("atx", fixes["case"]["form_factor_ids"])
        self.assertEqual(report["cost"]["fixes_total_usd"], sum(fix["used_price_usd"] for fix in report["fixes"]))

    # --- no board, unknown board --------------------------------------------------------------

    def test_no_board_suggests_boards_that_fit_every_part(self) -> None:
        report = self.report("amd-ryzen-5-7600", "kingston-fury-beast-32gb-ddr5-5600", "coolermaster-q300l")
        self.assertEqual(report["verdict"], "NO_BODY")
        boards = [PRODUCTS[item["body_id"]] for item in report["body_suggestions"]]
        self.assertTrue(boards)
        for board in boards:
            self.assertEqual((board["socket_id"], board["memory_type_id"]), ("am5", "ddr5"))
            self.assertIn(board["form_factor_id"], ("matx", "itx"))

    def test_an_ambiguous_board_shows_what_each_version_would_do(self) -> None:
        mention = {"id": "T1-U1", "text": "pro b760m-a wifi", "kind_hint": "motherboard", "reason": "ambiguous",
                   "candidates": ["msi-pro-b760m-a-wifi", "msi-pro-b760m-a-wifi-ddr4"], "suggestions": []}
        report = self.report("intel-core-i5-13400f", "corsair-vengeance-lpx-32gb-ddr4-3200", unresolved=[mention])
        self.assertEqual(report["verdict"], "UNKNOWN")
        outcomes = {row["product_id"]: row["outcome"] for row in report["unknowns"][0]["what_if"]}
        self.assertEqual(outcomes, {"msi-pro-b760m-a-wifi": "incompatible", "msi-pro-b760m-a-wifi-ddr4": "fits"})

    # --- demo builds --------------------------------------------------------------------------

    def test_demo_builds(self) -> None:
        expected = {"pc-a": "READY", "pc-b": "NEEDS_PARTS", "pc-c": "NEEDS_PARTS", "pc-d": "UNKNOWN",
                    "pc-e": "UNKNOWN", "pc-f": "NO_BODY"}
        for kit_id, verdict in expected.items():
            self.assertEqual(evaluate_pc(self.store, kit_from_store(self.store, kit_id))["verdict"], verdict, kit_id)
        report = evaluate_pc(self.store, kit_from_store(self.store, "pc-d"))
        self.assertEqual(sorted(item["reason"] for item in report["unknowns"]),
                         ["bios_update", "gpu_length_unknown", "mounting_kit"])

    def test_confirming_the_ddr4_board_makes_the_demo_ready(self) -> None:
        demo = kit_from_store(self.store, "pc-e")
        mention = next(item for listing in demo["listings"] for item in listing["unresolved"])
        report = evaluate_pc(self.store, confirm_kit(demo, {mention["id"]: (mention["text"], "msi-pro-b760m-a-wifi-ddr4")}))
        self.assertEqual(report["verdict"], "READY")
        report = evaluate_pc(self.store, confirm_kit(demo, {mention["id"]: (mention["text"], "msi-pro-b760m-a-wifi")}))
        self.assertEqual(report["verdict"], "NEEDS_PARTS")


class PcCliTests(unittest.TestCase):
    def run_cli(self, *args: str, env: dict | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run([sys.executable, "-m", "kitwise", "pc", *args], cwd=ROOT, capture_output=True, text=True,
                              env=dict(os.environ, DO_NOT_TRACK="1", **(env or {})), check=False)

    def test_evaluate_a_demo_build(self) -> None:
        result = self.run_cli("evaluate", "--kit", "pc-a")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("KITWISE PC | AM4 gaming build | READY", result.stdout)

    def test_evaluate_pasted_listings_as_json(self) -> None:
        result = self.run_cli("evaluate", "--json", "--listing", "Ryzen 7 7800X3D + MSI MAG B550 Tomahawk $400")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["domain"], "pc")
        self.assertEqual(report["incompatible_items"][0]["product_id"], "amd-ryzen-7-7800x3d")

    def test_unknown_kit_and_missing_store(self) -> None:
        self.assertEqual(self.run_cli("evaluate", "--kit", "pc-zz").returncode, 4)
        result = self.run_cli("stats", env={"KITWISE_PC_STORE": str(ROOT / "data" / "missing.rl")})
        self.assertEqual(result.returncode, 3)

    def test_read_only_query(self) -> None:
        result = self.run_cli("query", "MATCH (s:Socket) RETURN s.name AS socket ORDER BY socket")
        self.assertEqual([row["socket"] for row in json.loads(result.stdout)["rows"]],
                         ["AMD AM4", "AMD AM5", "Intel LGA1200", "Intel LGA1700", "Intel LGA1851"])
        result = self.run_cli("query", "CREATE (:Socket {id: 'x'})")
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
