"""30 real used listings from 2026 (Jawa.gg, GearFocus, Fred Miranda, Swappa, Adorama, B&H).

Each listing's answer was checked by hand. The fixture keeps the source URL of every listing.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from kitwise.engine import PRICES, confirm_kit, evaluate, kit_from_parsed
from kitwise.parser_rules import Vocabulary, normalize, parse_listing
from kitwise.pc.engine import evaluate_pc
from kitwise.pc.parser import CAPACITY_RE, parse_pc_listing, pc_vocabulary
from kitwise.store import Store

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads((ROOT / "tests" / "fixtures" / "real_listings_2026.json").read_text(encoding="utf-8"))
LISTINGS = {row["id"]: row for row in FIXTURE["listings"]}

# id: (verdict, parts read, questions for the seller as (reason, text), cheapest fixes)
COMBO_FIXES = ["nvidia-rtx-2060-founders-edition", "kingston-nv2", "deepcool-ag400", "nzxt-h510", "corsair-cv550"]
BIOS_5800X3D = ("bios_update", "AMD Ryzen 7 5800X3D")
COMPLETE_PC = ("looks_prebuilt", "looks like a complete PC")
EXPECTED = {
    # PC: a processor, a graphics card and more in one listing read as a complete PC, so its unnamed case and
    # power supply are asked about, not bought
    "J1": ("UNKNOWN", ["amd-ryzen-7-7800x3d", "gpu-rtx-4070-super", "asus-tuf-gaming-b650-e-wifi", "generic-ddr5"],
           [COMPLETE_PC, ("bios_update", "AMD Ryzen 7 7800X3D")], []),
    "J2": ("UNKNOWN", ["gpu-rtx-4070-super", "amd-ryzen-7-7800x3d", "generic-nvme-ssd"], [COMPLETE_PC], []),
    "J3": ("UNKNOWN", ["amd-ryzen-7-7800x3d", "gpu-rtx-4070-super", "generic-ssd", "generic-ddr5", "generic-psu-650"],
           [COMPLETE_PC], []),
    "J4": ("UNKNOWN", ["amd-ryzen-7-7800x3d", "gpu-rtx-4070-ti-super", "generic-nvme-ssd", "generic-ddr5"], [COMPLETE_PC], []),
    # Processor + board + RAM combos: the rest of the PC is missing, and the graphics card fix is from the
    # processor's era (an RTX 2060 for a Ryzen 5000, not a GTX 1070)
    "J5": ("UNKNOWN", ["amd-ryzen-7-5800x3d", "generic-ddr4"], [("no_match", "b550m")], []),
    "J6": ("UNKNOWN", ["amd-ryzen-7-5800x3d", "generic-ddr4"], [("no_match", "aorus b550")], []),
    "J7": ("NEEDS_PARTS", ["amd-ryzen-7-5800x3d", "asus-rog-strix-b550-f-gaming"],
           [("no_match", "32 gb ram"), BIOS_5800X3D], COMBO_FIXES),
    "J8": ("NEEDS_PARTS", ["amd-ryzen-7-5800x3d", "msi-mag-b550-tomahawk-max-wifi"],
           [("no_match", "32gb ram"), BIOS_5800X3D], COMBO_FIXES),
    "J9": ("NEEDS_PARTS", ["amd-ryzen-7-5800x3d", "msi-b450-a-pro", "generic-ddr4"], [BIOS_5800X3D], COMBO_FIXES),
    "J10": ("NEEDS_PARTS", ["asrock-x570-phantom-gaming-4", "amd-ryzen-7-5800x3d", "generic-ddr4"], [BIOS_5800X3D],
            COMBO_FIXES),
    # "asus b550m zaku ii": the seller named the board, so the question quotes it whole and asks for its specs
    "J11": ("UNKNOWN", ["amd-ryzen-7-5800x"], [("no_match", "32gb 2x16gb of 3200mhz"), ("no_match", "asus b550m zaku ii")],
            []),
    "J12": ("UNKNOWN", ["amd-ryzen-5-5600x3d", "gpu-rtx-3080", "generic-ssd", "generic-ddr4"], [("prebuilt", "custom pc")], []),
    "J13": ("UNKNOWN", ["intel-core-i5-12600k", "gpu-rtx-3070"], [("prebuilt", "gaming pc")], []),
    "J14": ("UNKNOWN", ["intel-core-i5-12600k", "gpu-rtx-3070"], [("prebuilt", "full pc")], []),
    "J15": ("NO_BODY", ["intel-core-i5-12600k", "nvidia-rtx-3070-founders-edition"], [], []),
    "J16": ("UNKNOWN", ["msi-pro-z690-a-wifi-ddr4", "gpu-rtx-3070", "generic-ddr4", "intel-core-i5-12600k"], [COMPLETE_PC], []),
    "J17": ("UNKNOWN", ["gpu-rtx-3070", "intel-core-i5-12600kf", "generic-nvme-ssd"],
            [("no_match", "32gb ram"), ("prebuilt", "gaming pc")], []),
    "J18": ("NO_BODY", ["intel-core-i5-12600kf", "gpu-rtx-3070"], [], []),
    # Cameras: bodies are named well; lenses and the battery are where kits fall short
    "F1": ("NEEDS_PARTS", ["sony-a7-iii"], [("no_match", "sigma 24-70mm lens")], ["sandisk-extreme-sd-64"]),
    "F2": ("NEEDS_PARTS", ["sony-a7-iii"], [], ["sony-fe-50-f18", "sandisk-extreme-sd-64"]),
    # "50 f 1.8 E" is read as the one 50mm f/1.8 for Sony E; "Tamron 28-75 III" asks to confirm the one 28-75 for Sony E
    "F3": ("NEEDS_PARTS", ["sony-a7-iii", "sony-fe-50-f18"], [("no_match", "28-70 kit lens"), ("ambiguous", "tamron 28-75 iii")],
           ["sony-np-fz100", "sandisk-extreme-sd-64"]),
    "G1": ("NEEDS_PARTS", ["sony-a7-iii", "sony-fe-28-70"], [], ["sandisk-extreme-sd-64"]),
    "G2": ("NEEDS_PARTS", ["sony-a7-iii"], [], ["sony-fe-50-f18", "sandisk-extreme-sd-64"]),
    "S1": ("NEEDS_PARTS", ["sony-a7-iii"], [("no_match", "the lens")], ["sony-np-fz100", "sandisk-extreme-sd-64"]),
    "G3": ("NEEDS_PARTS", ["canon-eos-r6", "canon-lp-e6", "canon-lc-e6", "generic-sd"], [], ["canon-rf-24-50"]),
    "G4": ("NEEDS_PARTS", ["canon-eos-r6"], [], ["canon-rf-24-50", "sandisk-extreme-sd-64"]),
    "G5": ("NEEDS_PARTS", ["canon-eos-r6"], [], ["canon-rf-24-50", "sandisk-extreme-sd-64"]),
    "G6": ("NEEDS_PARTS", ["canon-eos-r6"], [], ["canon-lp-e6", "canon-rf-24-50", "sandisk-extreme-sd-64"]),
    "A1": ("NEEDS_PARTS", ["nikon-z6-ii", "nikon-z-24-70-f4"], [], ["sandisk-extreme-sd-64"]),
    # "Z6 II with 24-70mm f/4 Lens": the only 24-70mm f/4 in the catalog that mounts on a Z6 II
    "B1": ("NEEDS_PARTS", ["nikon-z6-ii", "nikon-z-24-70-f4"], [], ["nikon-en-el15", "sandisk-extreme-sd-64"]),
}

# Listings that sell one product: (listing text index, product id, asking price)
SINGLE_ITEM_PRICES = {
    "G6": (0, "canon-eos-r6", 1149.99),
    "A1": (0, "nikon-z6-ii", 1009.0),
    "A1-lens": (1, "nikon-z-24-70-f4", 549.0),
    "F2": (0, "sony-a7-iii", 999.0),
}


class RealListingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.camera = Store()
        cls.pc = Store(str(ROOT / "data" / "pc.rl"))
        cls.camera_vocab = Vocabulary.from_store(cls.camera)
        cls.pc_vocab = pc_vocabulary(cls.pc)
        cls.reports = {listing_id: cls.evaluate(row) for listing_id, row in LISTINGS.items()}

    @classmethod
    def tearDownClass(cls) -> None:
        cls.camera.close()
        cls.pc.close()

    @classmethod
    def evaluate(cls, row: dict) -> dict:
        ids = ["%s-%d" % (row["id"], index) for index in range(len(row["texts"]))]
        if row["domain"] == "pc":
            parsed = [parse_pc_listing(i, text, cls.pc_vocab) for i, text in zip(ids, row["texts"])]
            return evaluate_pc(cls.pc, kit_from_parsed(parsed))
        parsed = [parse_listing(i, text, cls.camera_vocab) for i, text in zip(ids, row["texts"])]
        return evaluate(cls.camera, kit_from_parsed(parsed))

    def test_the_fixture_has_30_sourced_listings(self) -> None:
        self.assertEqual(sorted(LISTINGS), sorted(EXPECTED))
        for row in LISTINGS.values():
            self.assertTrue(row["url"].startswith("https://"), row["id"])
            self.assertTrue(row["listed"].startswith(("2024", "2026")), row["id"])

    def test_every_listing_gets_the_checked_answer(self) -> None:
        for listing_id, (verdict, parts, asks, fixes) in EXPECTED.items():
            report = self.reports[listing_id]
            with self.subTest(listing=listing_id):
                self.assertEqual(report["verdict"], verdict)
                self.assertEqual([o["product_id"] for item in report["listings"] for o in item["offers"]], parts)
                self.assertEqual([(item["reason"], item["text"]) for item in report["unknowns"]], asks)
                self.assertEqual([fix["product_id"] for fix in report["fixes"]], fixes)

    def test_a_board_variant_is_read_as_that_variant(self) -> None:
        offered = [o["product_id"] for item in self.reports["J8"]["listings"] for o in item["offers"]]
        self.assertIn("msi-mag-b550-tomahawk-max-wifi", offered)
        self.assertNotIn("msi-mag-b550-tomahawk", offered)  # the listing sells the Tomahawk MAX WIFI

    def test_board_suggestions_take_the_listed_processor(self) -> None:
        for listing_id, socket in (("J15", "lga1700"), ("J18", "lga1700")):
            ids = [item["body_id"] for item in self.reports[listing_id]["body_suggestions"]]
            self.assertEqual(len(ids), 3, listing_id)
            sockets = {row["s"] for row in self.pc.run(
                "MATCH (b:Motherboard)-[:USES_SOCKET]->(s:Socket) WHERE b.id IN $ids RETURN DISTINCT s.id AS s", {"ids": ids})}
            self.assertEqual(sockets, {socket}, listing_id)

    def test_a_complete_pc_asks_for_its_parts_list(self) -> None:
        for listing_id in ("J1", "J2", "J3", "J4", "J12", "J13", "J14", "J16", "J17"):
            report = self.reports[listing_id]
            asks = [item["ask_seller"] for item in report["unknowns"] if item["reason"] in ("prebuilt", "looks_prebuilt")]
            with self.subTest(listing=listing_id):
                self.assertEqual(len(asks), 1)
                self.assertIn("full parts list", asks[0])
                self.assertEqual(report["fixes"], [])  # nothing to buy before the seller answers
                self.assertEqual(report["body_suggestions"], [])
        ask = next(item["ask_seller"] for item in self.reports["J16"]["unknowns"])
        self.assertTrue(ask.endswith("but not the drive, power supply, case and CPU cooler."), ask)
        details = [row["detail"] for body in self.reports["J16"]["bodies"] for row in body["requirements"]
                   if row["status"] == "UNKNOWN"]
        self.assertIn("The listing looks like a complete PC but does not name its case. See 'Ask the seller'.", details)

    def test_the_graphics_fix_comes_from_the_processors_era(self) -> None:
        for listing_id in ("J7", "J8", "J9", "J10"):
            fix = next(fix for fix in self.reports[listing_id]["fixes"] if fix["kind"] == "gpu")
            year = self.pc.run("MATCH (:Gpu {id: $id})-[:USES_CHIP]->(c:GpuChip) RETURN c.release_year AS year",
                               {"id": fix["product_id"]})[0]["year"]
            self.assertGreaterEqual(year, 2019, listing_id)  # Ryzen 5000 (Zen 3) is from 2020

    def test_a_lens_named_by_its_spec_is_read_by_the_camera_mount(self) -> None:
        notes = [note for item in self.reports["B1"]["listings"] for note in item.get("read_as", [])]
        self.assertEqual([(n["text"], n["product_name"], n["body_name"]) for n in notes],
                         [("24-70mm f4 lens", "Nikon Z 24-70mm f/4 S", "Nikon Z6 II")])
        lens = next(row for body in self.reports["B1"]["bodies"] for row in body["requirements"] if row["requirement"] == "lens")
        self.assertEqual(lens["status"], "OK")

    def test_an_unnamed_lens_is_asked_about_not_bought(self) -> None:
        report = self.reports["S1"]
        self.assertNotIn("sony-fe-50-f18", [fix["product_id"] for fix in report["fixes"]])
        lens = next(item for body in report["bodies"] for item in body["requirements"] if item["requirement"] == "lens")
        self.assertEqual(lens["status"], "UNKNOWN")
        self.assertEqual(report["unknowns"][0]["ask_seller"],
                         "Ask the seller which lens comes with it: the listing says 'the lens' but does not name the model.")

    def test_every_report_adds_up_its_price_ranges_and_dates_them(self) -> None:
        for listing_id, report in self.reports.items():
            cost = report["cost"]
            with self.subTest(listing=listing_id):
                self.assertEqual(report["prices"], PRICES)
                self.assertEqual((report["prices"]["period_start"], report["prices"]["period_end"]), ("2026-08-31", "2026-11-29"))
                self.assertEqual(cost["fixes_low_usd"], sum(fix["used_price_low_usd"] for fix in report["fixes"]))
                self.assertEqual(cost["fixes_high_usd"], sum(fix["used_price_high_usd"] for fix in report["fixes"]))
                self.assertEqual(cost["estimated_low_usd"], cost["listed_total_usd"] + cost["fixes_low_usd"])
                self.assertEqual(cost["estimated_high_usd"], cost["listed_total_usd"] + cost["fixes_high_usd"])
                for fix in report["fixes"]:
                    self.assertLess(fix["used_price_low_usd"], fix["used_price_high_usd"])

    def test_real_asking_prices_sit_near_the_catalog_ranges(self) -> None:
        """A sanity check on the researched ranges: real single-item asking prices land within 30% of them."""
        for key, (index, product_id, asking) in SINGLE_ITEM_PRICES.items():
            listing = self.reports[key.split("-")[0]]["listings"][index]
            self.assertEqual(listing["price_usd"], asking, key)
            row = self.camera.run("MATCH (p:Product {id: $id}) RETURN p.used_price_low_usd AS low, "
                                  "p.used_price_high_usd AS high", {"id": product_id})[0]
            with self.subTest(listing=key, low=row["low"], high=row["high"], asking=asking):
                self.assertGreaterEqual(asking, 0.7 * row["low"])
                self.assertLessEqual(asking, 1.3 * row["high"])


HOLDOUT = json.loads((ROOT / "tests" / "fixtures" / "real_listings_holdout_2026.json").read_text(encoding="utf-8"))
COMPLETE_PC_BY_NAME = ("prebuilt", "gaming pc")
# Checked by hand after the rules were set: (verdict, parts read, questions as (reason, text), cheapest fixes)
HOLDOUT_EXPECTED = {
    "H1": ("UNKNOWN", ["gpu-rtx-4060", "amd-ryzen-5-7600x", "generic-nvme-ssd", "generic-ddr5"], [COMPLETE_PC_BY_NAME], []),
    "H2": ("UNKNOWN", ["amd-ryzen-5-7600", "gpu-rtx-4060", "generic-ddr5"], [COMPLETE_PC_BY_NAME], []),
    "H3": ("UNKNOWN", ["gpu-rtx-4060", "amd-ryzen-5-7600x", "generic-nvme-ssd", "generic-ddr5"],
           [("no_match", "240mm aio"), COMPLETE_PC_BY_NAME], []),
    "H4": ("UNKNOWN", ["amd-ryzen-7-5700x3d"], [("no_match", "b550")], []),
    "H5": ("UNKNOWN", ["amd-ryzen-7-5700x3d", "generic-ddr4"], [("no_match", "gigabyte b550")], []),
    "H6": ("UNKNOWN", ["amd-ryzen-7-5700x", "generic-ddr4"], [("no_match", "msi b550")], []),
    "H7": ("UNKNOWN", ["amd-ryzen-7-5700x"], [("no_match", "32 gb 3200"), ("no_match", "b550")], []),
    "H8": ("UNKNOWN", ["amd-ryzen-5-5600x3d", "samsung-980-pro", "generic-ddr4"],
           [("no_match", "rx 6700"), ("no_match", "b550"), COMPLETE_PC_BY_NAME], []),
    "H9": ("UNKNOWN", ["amd-ryzen-7-5700x3d", "gpu-arc-b580"], [("no_match", "mid tower"), COMPLETE_PC_BY_NAME], []),
    "H10": ("UNKNOWN", ["amd-ryzen-7-5700x", "generic-ddr4"], [("no_match", "gigabyte b550m")], []),
    "H11": ("NO_BODY", ["amd-ryzen-7-5700x", "gpu-rtx-3060"], [], []),
    # "5700x 32gb ram" is a processor and a 32 GB kit, not 5,700 sticks
    "H12": ("UNKNOWN", ["amd-ryzen-7-5700x"], [("no_match", "32gb ram"), ("no_match", "b450")], []),
    "H13": ("UNKNOWN", ["amd-ryzen-7-5700x", "generic-ddr4"], [("no_match", "b550i")], []),
    # A Ryzen 5600G has graphics built in: no graphics card to buy
    "H14": ("NEEDS_PARTS", ["amd-ryzen-5-5600g", "asus-rog-strix-b550-f-gaming"],
            [("no_match", "32gb ram"), ("bios_update", "AMD Ryzen 5 5600G")],
            ["kingston-nv2", "deepcool-ag400", "nzxt-h510", "corsair-cv550"]),
    "H15": ("NEEDS_PARTS", ["msi-mag-b550-tomahawk-max-wifi", "amd-ryzen-7-5700x"], [("bios_update", "AMD Ryzen 7 5700X")],
            ["teamgroup-t-force-vulcan-z-16gb-ddr4-3200"] + COMBO_FIXES),
    # "with 18-135mm Lens": one catalog lens of that range fits an a6400, so the question names it
    "C1": ("NEEDS_PARTS", ["sony-a6400"], [("ambiguous", "18-135mm lens")], ["sony-np-fw50", "sandisk-extreme-sd-64"]),
    "C2": ("NEEDS_PARTS", ["sony-a6400", "sony-e-18-135"], [], ["sony-np-fw50", "sandisk-extreme-sd-64"]),
    "C3": ("NEEDS_PARTS", ["sony-a6400", "sony-e-18-135"], [], ["sony-np-fw50", "sandisk-extreme-sd-64"]),
    "C4": ("NEEDS_PARTS", ["sony-a6400", "sony-e-pz-16-50"], [], ["sony-np-fw50", "sandisk-extreme-sd-64"]),
    "C5": ("NO_BODY", ["nikon-z-24-50"], [], []),
    "C6": ("NEEDS_PARTS", ["nikon-z5"], [("ambiguous", "24-50mm lens")], ["nikon-en-el15", "sandisk-extreme-sd-64"]),
    # "kit w 24 50mm": a focal range written with a space is still a range, and one catalog lens of it fits a Z5 II
    "C7": ("NEEDS_PARTS", ["nikon-z5-ii"], [("ambiguous", "24-50mm")], ["nikon-en-el15", "sandisk-extreme-sd-64"]),
    "C8": ("NEEDS_PARTS", ["nikon-z5"], [("ambiguous", "24-50mm lens")], ["nikon-en-el15", "sandisk-extreme-sd-64"]),
    "C9": ("NEEDS_PARTS", ["sony-a6400"], [], ["sony-np-fw50", "sony-e-pz-16-50", "sandisk-extreme-sd-64"]),
    # "lens for Nikon Z5 Z6 Z7 Z6II Z7II Z8": the cameras are what it fits, not what is for sale
    "C10": ("NO_BODY", ["nikon-z-24-50"], [], []),
}


class HoldoutListingTests(unittest.TestCase):
    """25 more real listings, collected after the rules were set, so the rules are checked on new text."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.camera = Store()
        cls.pc = Store(str(ROOT / "data" / "pc.rl"))
        cls.camera_vocab = Vocabulary.from_store(cls.camera)
        cls.pc_vocab = pc_vocabulary(cls.pc)
        cls.reports = {row["id"]: RealListingTests.evaluate.__func__(cls, row) for row in HOLDOUT["listings"]}

    @classmethod
    def tearDownClass(cls) -> None:
        cls.camera.close()
        cls.pc.close()

    def test_the_holdout_has_25_sourced_listings(self) -> None:
        self.assertEqual(sorted(row["id"] for row in HOLDOUT["listings"]), sorted(HOLDOUT_EXPECTED))
        for row in HOLDOUT["listings"]:
            self.assertTrue(row["url"].startswith("https://"), row["id"])

    def test_every_holdout_listing_gets_the_checked_answer(self) -> None:
        for listing_id, (verdict, parts, asks, fixes) in HOLDOUT_EXPECTED.items():
            report = self.reports[listing_id]
            with self.subTest(listing=listing_id):
                self.assertEqual(report["verdict"], verdict)
                self.assertEqual([o["product_id"] for item in report["listings"] for o in item["offers"]], parts)
                self.assertEqual([(item["reason"], item["text"]) for item in report["unknowns"]], asks)
                self.assertEqual([fix["product_id"] for fix in report["fixes"]], fixes)

    def test_a_single_matching_lens_is_named_in_the_question(self) -> None:
        ask = self.reports["C6"]["unknowns"][0]["ask_seller"]
        self.assertEqual(ask, "Ask the seller to confirm the lens is the Nikon Z 24-50mm f/4-6.3: it is the only lens in "
                              "the KITWISE catalog that matches '24-50mm lens' and mounts on this camera.")
        lens = next(row for body in self.reports["C6"]["bodies"] for row in body["requirements"] if row["requirement"] == "lens")
        self.assertEqual(lens["status"], "UNKNOWN")  # a question, not a guess

    def offers(self, text: str) -> list[str]:
        return [o["product_id"] for o in parse_listing("T", text, self.camera_vocab)["offers"]]

    def test_cameras_a_lens_fits_are_not_cameras_for_sale(self) -> None:
        """C10: "lens for Nikon Z5 Z6 Z7 Z6II Z7II Z8" sells one lens, not six cameras."""
        report = self.reports["C10"]
        self.assertEqual(report["verdict"], "NO_BODY")
        self.assertEqual([o["product_id"] for item in report["listings"] for o in item["offers"]], ["nikon-z-24-50"])
        self.assertEqual(report["unknowns"], [])
        self.assertEqual(report["fixes"], [])
        # The same cameras are for sale when nothing says the lens is "for" them
        self.assertEqual(self.offers("Nikon Z5 and Z6 for sale, plus Nikon Z 24-50mm lens $1500"),
                         ["nikon-z5", "nikon-z6", "nikon-z-24-50"])
        self.assertEqual(self.offers("Nikon Z5 for sale with Nikon Z 24-50mm lens $900"), ["nikon-z5", "nikon-z-24-50"])
        self.assertEqual(self.offers("Nikon Z 24-50mm lens, fits Z5 Z6 Z7 $200"), ["nikon-z-24-50"])

    def test_a_processor_code_before_a_ram_size_is_not_a_stick_count(self) -> None:
        """H12: "5700x 32gb ram" is a processor and one 32 GB kit, not 5,700 sticks of 32 GB."""
        self.assertEqual(CAPACITY_RE.search("amd 5700x 32gb ram").group(0), "32gb")
        self.assertEqual(CAPACITY_RE.search("2x16gb ddr4").group(0), "2x16gb")  # a real stick count still reads
        report = self.reports["H12"]
        self.assertEqual([o["product_id"] for item in report["listings"] for o in item["offers"]], ["amd-ryzen-7-5700x"])
        memory = next(item for item in report["unknowns"] if item["kind_hint"] == "memory")
        self.assertEqual(memory["text"], "32gb ram")
        self.assertEqual(memory["ask_seller"], "Ask the seller whether the RAM ('32gb ram') is DDR4 or DDR5, desktop or "
                                               "laptop, and how many sticks.")

    def test_a_part_question_quotes_the_part_not_the_title(self) -> None:
        """H9 and H3: an unnamed case or cooler is quoted by its own words, not the 80-character title."""
        asks = {item["text"]: item["ask_seller"] for listing_id in ("H9", "H3") for item in self.reports[listing_id]["unknowns"]}
        self.assertEqual(asks["mid tower"], "Ask the seller for the exact case model: the listing says 'mid tower'.")
        self.assertIn("240mm aio", asks)
        for listing_id in ("H3", "H9"):
            for item in self.reports[listing_id]["unknowns"]:
                with self.subTest(listing=listing_id, text=item["text"]):
                    self.assertLessEqual(len(item["text"].split()), 3)

    def test_confirming_the_one_matching_lens_settles_the_question(self) -> None:
        """C6, C7, C8: "Z5 with 24-50mm lens" asks to confirm one lens; confirming it makes the lens OK."""
        by_id = {row["id"]: row for row in HOLDOUT["listings"]}
        for listing_id in ("C6", "C7", "C8"):
            row = by_id[listing_id]
            kit = kit_from_parsed([parse_listing(listing_id, row["texts"][0], self.camera_vocab)])
            question = next(item for item in kit["listings"][0]["unresolved"] if item["kind_hint"] == "lens")
            with self.subTest(listing=listing_id):
                self.assertEqual((question["reason"], question["candidates"]), ("ambiguous", ["nikon-z-24-50"]))
                confirmed = evaluate(self.camera, confirm_kit(kit, {question["id"]: (question["text"], "nikon-z-24-50")}))
                self.assertEqual(confirmed["unknowns"], [])
                lens = next(r for body in confirmed["bodies"] for r in body["requirements"] if r["requirement"] == "lens")
                self.assertEqual(lens["status"], "OK")
                self.assertEqual([c["product_id"] for c in confirmed["confirmations"]], ["nikon-z-24-50"])
                # Only the named lens can be confirmed
                with self.assertRaises(ValueError):
                    confirm_kit(kit, {question["id"]: (question["text"], "nikon-z-24-70-f4")})


class SpacedFocalLengthTests(unittest.TestCase):
    """A focal range written with a space or a typographic dash reads like "24-50mm" (C7: "kit w 24 50mm")."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.camera = Store()
        cls.camera_vocab = Vocabulary.from_store(cls.camera)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.camera.close()

    def test_spacing_and_dash_variants_become_one_range(self) -> None:
        for text, expected in (
            ("24 50mm", "24-50mm"),
            ("24 50 mm", "24-50mm"),
            ("24 - 50mm", "24-50mm"),
            ("24–50mm", "24-50mm"),
            ("24 – 50 mm", "24-50mm"),
            ("24-50 mm", "24-50mm"),
            ("50 mm f/1.8", "50mm f1.8"),
            ("16 50mm f/3.5–5.6", "16-50mm f3.5-5.6"),
            ("sony 6400 16 50mm", "sony 6400 16-50mm"),
        ):
            with self.subTest(text=text):
                self.assertEqual(normalize(text), expected)

    def test_counts_prices_and_prime_lists_stay_apart(self) -> None:
        for text in (
            "2 50mm lenses",  # two 50mm lenses
            "35 50 85mm primes",  # three primes
            "$24 50mm cap",  # a price, then a filter size
            "x2 50mm",
            "120 140mm fans",  # too close to be a zoom
            "pentax 645 55mm",  # the long end must be longer
            "7 14mm",
        ):
            with self.subTest(text=text):
                self.assertNotIn("-", normalize(text).replace("$", ""))

    def test_a_spaced_range_is_read_by_the_camera_mount(self) -> None:
        def read(text: str) -> tuple[list[str], list[tuple[str, str]]]:
            parsed = parse_listing("T", text, self.camera_vocab)
            return [o["product_id"] for o in parsed["offers"]], [(u["reason"], u["text"]) for u in parsed["unresolved"]]

        self.assertEqual(read("used nikon z5ii kit w 24 50mm $1,499"), (["nikon-z5-ii"], [("ambiguous", "24-50mm")]))
        self.assertEqual(read("Nikon Z5 - 24 - 50mm lens - mint"), (["nikon-z5"], [("ambiguous", "24-50mm lens")]))
        self.assertEqual(read("Nikon Z6 II with 24 70 mm f/4 lens $1300"), (["nikon-z6-ii", "nikon-z-24-70-f4"], []))
        self.assertEqual(read("Nikon Z6 II with 24–70mm f/4 S $1300"), (["nikon-z6-ii", "nikon-z-24-70-f4"], []))
        self.assertEqual(read("Sony a6400 with 16 50mm f/3.5–5.6 OSS lens"), (["sony-a6400", "sony-e-pz-16-50"], []))
        # " - " between words still separates clauses
        self.assertEqual(read("Sony a7 III - 2 batteries - $900"), (["sony-a7-iii"], []))


class NewRuleBoundaryTests(unittest.TestCase):
    """The rules added for the real listings must not fire where they should not."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.camera = Store()
        cls.pc = Store(str(ROOT / "data" / "pc.rl"))
        cls.camera_vocab = Vocabulary.from_store(cls.camera)
        cls.pc_vocab = pc_vocabulary(cls.pc)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.camera.close()
        cls.pc.close()

    def lens_asks(self, text: str) -> list[str]:
        parsed = parse_listing("T", text, self.camera_vocab)
        return [item["text"] for item in parsed["unresolved"] if item["kind_hint"] == "lens"]

    def pc_read(self, text: str) -> tuple[list[str], list[tuple[str, str]]]:
        parsed = parse_pc_listing("T", text, self.pc_vocab)
        return [o["product_id"] for o in parsed["offers"]], [(u["reason"], u["text"]) for u in parsed["unresolved"]]

    def test_lens_accessories_and_named_lenses_are_not_an_unnamed_lens(self) -> None:
        self.assertEqual(self.lens_asks("Sony a7 III body with lens cap and strap $900"), [])
        self.assertEqual(self.lens_asks("Sony a7 III body only, no lens $900"), [])
        self.assertEqual(self.lens_asks("Sony a7 III with Sony FE 50mm f/1.8 lens $1000"), [])
        self.assertEqual(self.lens_asks("Sony a7 III with a lens $1000"), ["the lens"])

    def test_a_contraction_still_doubts_and_t_force_does_not(self) -> None:
        self.assertEqual(self.pc_read("32GB DDR4 T-Force 3600 $60")[0], ["generic-ddr4"])
        offers, _asks = self.pc_read("Ryzen 5 5600X, 32GB DDR4, don't know the RAM speed $150")
        self.assertIn("amd-ryzen-5-5600x", offers)

    def test_known_processor_codes_are_read_and_unknown_ones_asked(self) -> None:
        self.assertEqual(self.pc_read("5800x3d $280"), (["amd-ryzen-7-5800x3d"], []))
        self.assertEqual(self.pc_read("12600k $140"), (["intel-core-i5-12600k"], []))
        self.assertEqual(self.pc_read("13900ks $300")[1], [("no_match", "13900ks")])
        self.assertEqual(self.pc_read("RTX 3080 10GB, runs 1440p at 165hz $450")[1], [])

    def test_a_listed_max_board_is_still_read(self) -> None:
        self.assertEqual(self.pc_read("MSI B450 Tomahawk MAX $70"), (["msi-b450-tomahawk-max"], []))
        self.assertEqual(self.pc_read("MSI B450-A PRO MAX $70"), (["msi-b450-a-pro-max"], []))
        self.assertEqual(self.pc_read("Ryzen 5 5500X3D $150")[1], [("no_match", "ryzen 5 5500x3d")])

    def test_an_unknown_processor_stops_board_suggestions(self) -> None:
        parsed = parse_pc_listing("T", "Ryzen 5 5500X3D and 32GB DDR4 3200 $200", self.pc_vocab)
        report = evaluate_pc(self.pc, kit_from_parsed([parsed]))
        self.assertEqual(report["body_suggestions"], [])  # a board must fit a processor KITWISE cannot name
        self.assertIn("5500x3d", report["unknowns"][0]["ask_seller"])

    def test_parts_sold_separately_are_not_a_complete_pc(self) -> None:
        for text in ("RTX 3070 + i5 12600K + 16GB DDR4 bundle $500",
                     "RTX 3070 $300, i5 12600K $120, 16GB DDR4 $30",
                     "[H] RTX 3070, i5 12600K, 16GB DDR4 [W] PayPal",
                     "RTX 3070 pulled from my gaming PC, works great $300",
                     "Great for any gaming PC: RTX 3070 and i5 12600K $420",
                     "i5 12600K and RTX 3070 $420"):
            with self.subTest(text=text):
                reasons = [reason for reason, _text in self.pc_read(text)[1]]
                self.assertNotIn("prebuilt", reasons)
                self.assertNotIn("looks_prebuilt", reasons)

    def test_a_complete_pc_without_a_graphics_card_still_needs_one(self) -> None:
        parsed = parse_pc_listing("T", "Gaming PC: i5 12600KF, MSI PRO Z690-A WiFi DDR4, 16GB DDR4, no GPU $500", self.pc_vocab)
        report = evaluate_pc(self.pc, kit_from_parsed([parsed]))
        self.assertEqual(report["verdict"], "NEEDS_PARTS")
        self.assertEqual([fix["kind"] for fix in report["fixes"]], ["gpu"])  # the case, PSU and drive are asked about
        self.assertIn("but does not name its drive, power supply, case and CPU cooler.", report["unknowns"][0]["ask_seller"])

    def test_a_bare_chipset_is_asked_about_never_read_as_a_board(self) -> None:
        """"b550" fits a dozen boards. Even a chipset with one catalog board ("b850") is a question, not that board."""
        boards = {row["id"] for row in self.pc.run("MATCH (b:Motherboard) RETURN b.id AS id")}
        chipsets = [row["id"] for row in self.pc.run("MATCH (:Motherboard)-[:HAS_CHIPSET]->(c:Chipset) RETURN DISTINCT c.id AS id")]
        self.assertGreaterEqual(len(chipsets), 20)
        for chipset in chipsets:
            for text in (chipset + " motherboard $100", "Ryzen 7 5700X + " + chipset.upper() + " board $200"):
                offers, asks = self.pc_read(text)
                with self.subTest(text=text):
                    self.assertEqual([offer for offer in offers if offer in boards], [])
                    self.assertIn(("no_match", chipset), asks)

    def test_a_bios_question_is_dropped_only_where_the_graph_confirms_native_support(self) -> None:
        """A BIOS question goes away only when the chipset runs the generation from launch or the board has a
        BIOS_READY_FOR link to it. No new board claims Ryzen 5000 support out of the box."""
        bios = ("bios_update",)
        for text, asked in (
            ("Ryzen 5 3600 + MSI B450-A PRO MAX $120", ()),  # "MAX": the first BIOS runs Ryzen 3000
            ("Ryzen 5 3600 + MSI B450-A PRO $120", bios),
            ("Ryzen 5 3600 + MSI MAG B550 Tomahawk MAX WiFi $180", ()),  # B550 runs Ryzen 3000 from launch
            ("Ryzen 7 5700X + MSI MAG B550 Tomahawk MAX WiFi $250", bios),
            ("Ryzen 5 3600 + ASUS ROG Strix B550-F Gaming $180", ()),
            ("Ryzen 7 5800X3D + ASUS ROG Strix B550-F Gaming $350", bios),
            ("Ryzen 5 5600 + ASRock X570 Phantom Gaming 4 $150", bios),
            ("Ryzen 5 7600 + ASUS TUF Gaming B650-E WiFi $300", ()),  # B650 runs Ryzen 7000 from launch
            ("Ryzen 7 7800X3D + ASUS TUF Gaming B650-E WiFi $400", bios),
        ):
            parsed = parse_pc_listing("T", text, self.pc_vocab)
            report = evaluate_pc(self.pc, kit_from_parsed([parsed]))
            with self.subTest(text=text):
                self.assertEqual(tuple(item["reason"] for item in report["unknowns"]), asked)
        ready = {row["id"]: row["gens"] for row in self.pc.run(
            "MATCH (b:Motherboard) WHERE b.id IN $ids OPTIONAL MATCH (b)-[:BIOS_READY_FOR]->(g:CpuGeneration) "
            "RETURN b.id AS id, [x IN collect(g.id) WHERE x IS NOT NULL] AS gens",
            {"ids": ["msi-b450-a-pro", "msi-b450-a-pro-max", "msi-mag-b550-tomahawk-max-wifi",
                     "asus-rog-strix-b550-f-gaming", "asrock-x570-phantom-gaming-4", "asus-tuf-gaming-b650-e-wifi"]})}
        self.assertEqual(ready, {"msi-b450-a-pro": [], "msi-b450-a-pro-max": ["zen2"], "msi-mag-b550-tomahawk-max-wifi": [],
                                 "asus-rog-strix-b550-f-gaming": [], "asrock-x570-phantom-gaming-4": [],
                                 "asus-tuf-gaming-b650-e-wifi": []})

    def test_every_nikon_z_body_is_read_from_its_spaced_name(self) -> None:
        """Nikon and eBay's catalog titles write "Nikon Z 50 20.9MP"; the Z50 was not read that way."""
        catalog = json.loads((ROOT / "data" / "seed" / "catalog.json").read_text(encoding="utf-8"))
        for body in catalog["bodies"]:
            if not body["name"].startswith("Nikon Z"):
                continue
            spaced = body["name"].replace("Nikon Z", "Nikon Z ").replace("  ", " ")
            with self.subTest(name=spaced):
                offers = parse_listing("T", spaced + " 20.9MP Mirrorless Camera $500", self.camera_vocab)["offers"]
                self.assertEqual([o["product_id"] for o in offers], [body["id"]])
        # Live listing (eBay 168672128334): the body is read and the one fitting lens is named in the question
        parsed = parse_listing("T", "Nikon Z 50 20.9MP with 16-50mm Lens, Battery, Charger, Camera Bag - MINT $560",
                               self.camera_vocab)
        self.assertEqual([o["product_id"] for o in parsed["offers"]], ["nikon-z50"])
        self.assertEqual([(u["reason"], u["text"], u["candidates"]) for u in parsed["unresolved"]],
                         [("ambiguous", "16-50mm lens", ["nikon-z-dx-16-50"])])
        # The 50mm lens written without "mm" is still the lens, not the camera
        for text in ("Nikon Z 50 f/1.8 S lens $450", "Nikon Z 50 1.8 S $400"):
            with self.subTest(text=text):
                offers = parse_listing("T", text, self.camera_vocab)["offers"]
                self.assertEqual([o["product_id"] for o in offers], ["nikon-z-50-f18-s"])

    def test_a_b650e_board_is_not_read_as_a_b650_board_variant(self) -> None:
        """Live listing (Jawa 106154): ASUS sells a TUF GAMING B650E-E WIFI (B650E chipset) and a TUF GAMING
        B650-E WIFI (B650). Only the second is in the catalog, so the first is asked about, not substituted."""
        offers, asks = self.pc_read("ASUS TUF B650E-E WIFI + Ryzen 5 7600X3D + 32GB DDR5-6000 (NEW) $900")
        self.assertNotIn("asus-tuf-gaming-b650-e-wifi", offers)
        self.assertIn("motherboard", [item["kind_hint"] for item in
                                      parse_pc_listing("T", "ASUS TUF Gaming B650E-E WiFi $300", self.pc_vocab)["unresolved"]])
        for text in ("ASUS TUF Gaming B650-E WiFi $250", "ASUS TUF B650 E WIFI $250", "asus-tuf-gaming-b650-e-wifi $250"):
            with self.subTest(text=text):
                self.assertEqual(self.pc_read(text), (["asus-tuf-gaming-b650-e-wifi"], []))

    def test_a_named_board_outside_the_catalog_is_quoted_whole_and_asked_for_its_specs(self) -> None:
        """Live listings Jawa 115049 and 23821: the seller names the exact board, which KITWISE does not know.
        The question quotes the whole name and asks for what the fit check needs, not for the model again."""
        def board_asks(text: str) -> list[tuple[str, str]]:
            report = evaluate_pc(self.pc, kit_from_parsed([parse_pc_listing("T", text, self.pc_vocab)]))
            return [(item["text"], item["ask_seller"]) for item in report["unknowns"] if item["kind_hint"] == "motherboard"]

        self.assertEqual(
            board_asks("Motherboard + CPU Bundle - Ryzen 5 7600X, GigaByte B650 Eagle AX\n$259.99"),
            [("gigabyte b650 eagle ax", "Ask the seller for the memory type (DDR4 or DDR5) and size (ATX, Micro-ATX or "
              "Mini-ITX) of the 'gigabyte b650 eagle ax', or check its spec sheet: KITWISE has no catalog entry for "
              "this motherboard, so it cannot check its fit.")])
        for text, name in (("ASUS TUF B650E-E WIFI + Ryzen 5 7600X3D $900", "asus tuf b650e-e wifi"),
                           ("MSI PRO B760M-E WIFI $110", "msi pro b760m-e wifi"),
                           ("ASUS Prime B650M-A II $130", "asus prime b650m-a ii"),
                           ("Gigabyte X670 Aorus Elite AX $200", "gigabyte x670 aorus elite ax")):
            with self.subTest(text=text):
                asks = board_asks(text)
                self.assertEqual([quote for quote, _ask in asks], [name])
                self.assertNotIn("exact", asks[0][1])
        # A chipset, alone or with only a brand or Wi-Fi, names no model: the seller is asked which board
        for text, quote in (("Ryzen 7 5700X + B550 board $200", "b550"), ("asus b650 board $120", "asus b650"),
                            ("MSI B650 WiFi $120", "msi b650 wifi"), ("gaming b550 board $90", "b550"),
                            ("B550 gaming pc with RTX 3070 and Ryzen 5 5600 $700", "b550")):
            with self.subTest(text=text):
                self.assertEqual(board_asks(text), [(quote, "Ask the seller for the exact motherboard model: the listing "
                                                            "says '%s'." % quote)])

    def test_a_board_in_the_title_and_the_description_is_asked_about_once(self) -> None:
        """Live listing Jawa 23821: "B650" in the title and "Gigabyte B650M Aorus Elite AX" below are one board."""
        offers, asks = self.pc_read(
            "Bundle! R5 7600 + B650 +32GB DDR5 5600 + 500GB NVME SSD\n"
            "This combo will include the R5 7600, A Gigabyte B650M Aorus Elite AX Motherboard\n"
            "As well as the original, unused AMD stock cooler for the CPU.\n$400.00")
        self.assertEqual(offers, ["amd-ryzen-5-7600", "generic-nvme-ssd", "generic-ddr5", "amd-wraith-stealth"])
        self.assertEqual(asks, [("no_match", "gigabyte b650m aorus elite ax")])
        # A chipset in the title and a catalog board with it below: no question at all
        self.assertEqual(self.pc_read("Ryzen 5 7600 + B650 combo\nIncludes MSI PRO B650-P WIFI $300"),
                         (["amd-ryzen-5-7600", "msi-pro-b650-p-wifi"], []))
        # Two chipsets stay two questions, and a different chipset is not dropped for a catalog board
        self.assertEqual(self.pc_read("B550 board $80, B650M board $110")[1], [("no_match", "b550"), ("no_match", "b650m")])
        self.assertEqual(self.pc_read("MSI PRO B650-P WIFI $150. Also a B550 board $80")[1], [("no_match", "b550")])

    def test_a_board_named_twice_is_asked_about_once(self) -> None:
        self.assertEqual(self.pc_read("Ryzen 7 7800X3D with a B650 board. The board is a B650-E. $400")[1],
                         [("no_match", "b650-e")])

    def test_a_lens_spec_is_read_only_when_one_catalog_lens_fits_the_camera(self) -> None:
        def read(text: str) -> tuple[list[str], list[tuple[str, str]], list[str]]:
            parsed = parse_listing("T", text, self.camera_vocab)
            return ([o["product_id"] for o in parsed["offers"]],
                    [(u["reason"], u["text"]) for u in parsed["unresolved"] if u["kind_hint"] == "lens"],
                    [note["product_id"] for note in parsed.get("read_as", [])])

        self.assertEqual(read("Nikon Z6 II with 24-70mm f/4 lens $1300")[2], ["nikon-z-24-70-f4"])
        # No Sony 24-70mm f/4 in the catalog: the Nikon lens of that spec does not mount on a Sony
        self.assertEqual(read("Sony a7 III with 24-70mm f/4 lens $1200"),
                         (["sony-a7-iii"], [("no_match", "with 24-70mm f4 lens")], []))
        # "Sigma" is not in the name of the one Sony 24-70mm f/2.8 the catalog has
        self.assertEqual(read("Sony a7 III with Sigma 24-70mm f/2.8 $1500")[2], [])
        # Three catalog 35mm f/1.8 lenses mount on a Sony: ask which one
        offers, asks, notes = read("Sony a7 III with 35mm f/1.8 lens $1100")
        self.assertEqual((offers, notes, [reason for reason, _text in asks]), (["sony-a7-iii"], [], ["ambiguous"]))
        # A whole number needs its "f": "50mm 2 batteries" is not a 50mm f/2
        self.assertEqual(read("Fujifilm X-T3 with 50mm, 2 batteries $700")[2], [])
        # No camera in the listing: nothing to read the spec by
        self.assertEqual(read("24-70mm f/4 lens, mint $400")[2], [])

    def test_a_hyphenated_generation_is_read(self) -> None:
        self.assertEqual([o["product_id"] for o in parse_listing("T", "Sony a7-iii body $900", self.camera_vocab)["offers"]],
                         ["sony-a7-iii"])


if __name__ == "__main__":
    unittest.main()
