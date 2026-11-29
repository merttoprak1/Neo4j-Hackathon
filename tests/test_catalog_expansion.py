"""DSLRs, Canon EOS M, their lenses and accessories: names, fit rules, cards, batteries, charging, suggestions."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

from kitwise.parser_rules import Vocabulary, parse_listing
from kitwise.store import Store
from test_engine import _evaluate_text, _incompatible, _requirement

ROOT = Path(__file__).resolve().parents[1]
SD_V30 = "SanDisk Extreme PRO SDXC 128GB V30 $25"


class CatalogExpansionTests(unittest.TestCase):
    """End-to-end checks: listing text in, graph verdict out."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.store = Store()
        cls.vocab = Vocabulary.from_store(cls.store)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.store.close()

    def _offers(self, text: str) -> list[str]:
        return [offer["product_id"] for offer in parse_listing("P1", text, self.vocab)["offers"]]

    def _report(self, *listings: str) -> dict:
        return _evaluate_text(self.store, self.vocab, "\n---\n".join(listings))

    # ------------------------------------------------------------------ names

    def test_dslr_and_eos_m_names(self) -> None:
        for text, product in (
            ("Canon 5D Mark III body", "canon-eos-5d-iii"),
            ("Canon EOS 5D3 body", "canon-eos-5d-iii"),
            ("canon 5d mk2", "canon-eos-5d-ii"),
            ("Canon 5D IV", "canon-eos-5d-iv"),
            ("Canon EOS 6D", "canon-eos-6d"),
            ("Canon 6D Mark II", "canon-eos-6d-ii"),
            ("Canon 6D2", "canon-eos-6d-ii"),
            ("Canon 7D Mark II", "canon-eos-7d-ii"),
            ("Canon EOS 90D", "canon-eos-90d"),
            ("Canon 80D", "canon-eos-80d"),
            ("Canon EOS 800D", "canon-eos-800d"),
            ("Canon Rebel T7i", "canon-eos-800d"),
            ("Canon Rebel T7", "canon-eos-2000d"),
            ("Canon EOS 1500D", "canon-eos-2000d"),
            ("Canon 200D II", "canon-eos-250d"),
            ("Canon 200D", "canon-eos-200d"),
            ("Canon EOS M50 Mark II", "canon-eos-m50-ii"),
            ("Canon M50", "canon-eos-m50"),
            ("Canon EOS M6 II", "canon-eos-m6-ii"),
            ("Nikon D750", "nikon-d750"),
            ("Nikon D7500", "nikon-d7500"),
            ("Nikon D5600", "nikon-d5600"),
            ("Nikon D3500", "nikon-d3500"),
        ):
            with self.subTest(text=text):
                self.assertEqual(self._offers(text), [product])

    def test_models_outside_the_catalog_are_not_guessed(self) -> None:
        # The original 5D, 7D and EOS M6 are not in the catalog; the closest generation must not be used.
        for text in ("Canon 5D body", "Canon 7D body", "Canon EOS M6 body", "Nikon D800 body"):
            with self.subTest(text=text):
                parsed = parse_listing("P1", text, self.vocab)
                self.assertEqual(parsed["offers"], [])
                self.assertTrue(parsed["unresolved"])

    def test_accessory_and_lens_names(self) -> None:
        for text, product in (
            ("EN-EL15 battery", "nikon-en-el15-original"),
            ("EN-EL15c battery", "nikon-en-el15"),
            ("EN-EL14a battery", "nikon-en-el14a"),
            ("Canon LP-E10 battery", "canon-lp-e10"),
            ("Canon LP-E12 battery", "canon-lp-e12"),
            ("MH-24 charger", "nikon-mh-24"),
            ("CF card", "generic-cf"),
            ("SanDisk Extreme PRO CF 64GB", "sandisk-extreme-pro-cf-64"),
            ("CFexpress Type B card", "generic-cfexpress-b"),
            ("Canon Mount Adapter EF-EOS M", "canon-ef-eos-m"),
            ("Canon EF-S 18-135mm f/3.5-5.6 IS STM", "canon-ef-s-18-135-stm"),
            ("Canon EF 70-200mm f/2.8L IS II USM", "canon-ef-70-200-f28l-is-ii"),
            ("Nikon AF-S DX 35mm f/1.8G", "nikon-af-s-dx-35-f18g"),
            ("Sigma 18-35mm f/1.8 DC HSM Art (Canon EF)", "sigma-18-35-f18-art-ef"),
            ("Sigma 18-35mm f/1.8 DC HSM Art (Nikon F)", "sigma-18-35-f18-art-f"),
            ("Sigma 18-35mm f1.8 art EF mount", "sigma-18-35-f18-art-ef"),
        ):
            with self.subTest(text=text):
                self.assertEqual(self._offers(text), [product])

    def test_a_mount_named_elsewhere_in_the_listing_settles_the_version(self) -> None:
        parsed = parse_listing("P1", "Sigma 18-35mm f1.8 art, EF mount", self.vocab)
        self.assertEqual([offer["product_id"] for offer in parsed["offers"]], ["sigma-18-35-f18-art-ef"])
        # Both mounts named: still asked.
        parsed = parse_listing("P1", "Sigma 18-35mm f1.8 art, EF mount. I also have the Nikon F one.", self.vocab)
        self.assertEqual(parsed["offers"], [])
        self.assertEqual([item["reason"] for item in parsed["unresolved"]], ["ambiguous"])

    def test_lens_versions_are_not_guessed(self) -> None:
        # Only the IS II version of the EF 70-200 f/2.8L and the DX 35mm f/1.8G are in the catalog.
        for text in ("Canon EF 70-200mm f/2.8L IS III USM", "Nikon AF-S 35mm f/1.8G ED", "Sigma 18-35mm f/1.8 Art"):
            with self.subTest(text=text):
                self.assertEqual(self._offers(text), [])

    def test_every_alias_names_each_product_once(self) -> None:
        for entry in self.vocab.aliases:
            with self.subTest(alias=entry.alias):
                self.assertEqual(len(entry.product_ids), len(set(entry.product_ids)))

    # ------------------------------------------------------------------ lenses

    def test_canon_aps_c_dslrs_take_ef_and_ef_s_lenses(self) -> None:
        for lens in ("Canon EF 50mm f/1.8 STM $90", "Canon EF-S 18-55mm f/3.5-5.6 IS STM $70"):
            with self.subTest(lens=lens):
                report = self._report("Canon EOS 90D with battery and charger $900", lens, SD_V30)
                self.assertEqual(report["verdict"], "READY")
                self.assertEqual(_requirement(report, "lens")["status"], "OK")
                self.assertIn("(Canon EF-S)", _requirement(report, "lens")["detail"])

    def test_ef_s_lenses_do_not_fit_full_frame_canon_dslrs(self) -> None:
        report = self._report(
            "Canon EOS 6D with battery and charger $450", "Canon EF-S 18-55mm f/3.5-5.6 IS STM $70", SD_V30)
        self.assertEqual(report["verdict"], "NEEDS_PARTS")
        self.assertEqual(_requirement(report, "lens")["status"], "MISSING")
        self.assertEqual(_requirement(report, "lens")["fix"]["product_id"], "canon-ef-50-f18-stm")
        self.assertEqual(_incompatible(report), [["canon-ef-s-18-55-stm", ["P2"]]])
        report = self._report("Canon EOS 6D with battery and charger $450", "Canon EF 50mm f/1.8 STM $90", SD_V30)
        self.assertEqual(report["verdict"], "READY")

    def test_screw_drive_lenses_need_a_body_motor(self) -> None:
        lens = "Nikon AF 50mm f/1.8D $70"
        report = self._report("Nikon D3500 with battery and charger $300", lens, SD_V30)
        item = _requirement(report, "lens")
        self.assertEqual((item["status"], item["caveats"]), ("WARN", ["manual_focus_only"]))
        self.assertIn("Nikon D3500 cannot drive it, so it is manual focus only", item["detail"])
        self.assertNotIn("None", item["detail"])
        self.assertIn("Review the limits", report["headline"])
        report = self._report("Nikon D750 with battery and charger $750", lens, SD_V30)
        self.assertEqual((_requirement(report, "lens")["status"], report["verdict"]), ("OK", "READY"))

    def test_dx_lenses_on_full_frame_nikon_dslrs_shoot_in_crop_mode(self) -> None:
        report = self._report(
            "Nikon D750 with battery and charger $750", "Nikon AF-S DX 18-55mm f/3.5-5.6G VR $60", SD_V30)
        self.assertEqual(_requirement(report, "lens")["caveats"], ["crop_mode"])

    def test_cheapest_lens_fix_never_loses_autofocus(self) -> None:
        # Through the FTZ the $70 AF 50mm f/1.8D would be manual focus only, so it is not offered as the fix.
        report = self._report("Nikon Z6 with EN-EL15c battery, MH-25a charger, XQD card $800", "Nikon FTZ adapter $150")
        fix = _requirement(report, "lens")["fix"]
        self.assertEqual((fix["product_id"], fix["used_price_usd"]), ("nikon-af-s-50-f18g", 120.0))
        report = self._report("Nikon D3500 with battery and charger $300", SD_V30)
        self.assertEqual(_requirement(report, "lens")["fix"]["product_id"], "nikon-af-p-dx-18-55")

    def test_af_p_lens_names(self) -> None:
        for text, product in (
            ("Nikon AF-P DX 18-55mm f/3.5-5.6G VR", "nikon-af-p-dx-18-55"),
            ("AF-P 18-55", "nikon-af-p-dx-18-55"),
            ("afp dx 70-300 vr", "nikon-af-p-dx-70-300"),
            ("Nikon AF-P 70-300mm f/4.5-5.6E ED VR", "nikon-af-p-70-300-fx"),
            ("AF-P DX 10-20mm", "nikon-af-p-dx-10-20"),
        ):
            with self.subTest(text=text):
                self.assertEqual(self._offers(text), [product])
        # DX or FX is not said, so the 70-300 is asked about, not guessed.
        self.assertEqual(self._offers("Nikon AF-P 70-300 lens"), [])

    def test_af_p_lenses_need_body_support(self) -> None:
        lens = "Nikon AF-P DX 18-55mm f/3.5-5.6G VR $50"
        for body, verdict, status, caveats in (
            ("Nikon D3500", "READY", "OK", []),
            ("Nikon D5600", "READY", "OK", []),
            ("Nikon D5300", "READY", "WARN", ["af_p_limited"]),
            ("Nikon D750", "READY", "WARN", ["crop_mode", "af_p_limited"]),
            ("Nikon D610", "NEEDS_PARTS", "MISSING", []),
        ):
            with self.subTest(body=body):
                report = self._report(f"{body} with battery and charger $400", lens, SD_V30)
                item = _requirement(report, "lens")
                self.assertEqual((report["verdict"], item["status"], item["caveats"]), (verdict, status, caveats))
                if "af_p_limited" in caveats:
                    self.assertIn("supports AF-P lenses only with limits", item["detail"])

    def test_an_af_p_lens_on_a_body_that_cannot_focus_it_wont_work(self) -> None:
        report = self._report(
            "Nikon D610 with battery and charger $550", "Nikon AF-P DX 18-55mm f/3.5-5.6G VR $50", SD_V30)
        item = _requirement(report, "lens")
        self.assertEqual(item["detail"], "Nikon AF-P DX 18-55mm f/3.5-5.6G (VR or non-VR) is an AF-P lens, "
                                         "and Nikon D610 cannot focus it, even manually.")
        self.assertEqual(item["fix"]["product_id"], "nikon-af-50-f18d")  # the D610 drives screw-drive lenses
        self.assertEqual(_incompatible(report), [["nikon-af-p-dx-18-55", ["P2"]]])
        detail = report["incompatible_items"][0]["detail"]
        self.assertEqual(detail, "Nikon AF-P DX 18-55mm f/3.5-5.6G (VR or non-VR) is an AF-P lens; "
                                 "no body in this kit can focus it, even manually.")
        self.assertEqual(report["cost"]["avoidable_spend_usd"], 50.0)

    def test_af_p_fixes_only_on_bodies_with_full_support(self) -> None:
        # The D5300 handles AF-P only with limits, so its cheapest lens fix is the AF-S kit lens, not the AF-P one.
        report = self._report("Nikon D5300 with battery and charger $300", SD_V30)
        self.assertEqual(_requirement(report, "lens")["fix"]["product_id"], "nikon-af-s-dx-18-55")

    def test_af_p_lenses_autofocus_through_the_ftz(self) -> None:
        report = self._report("Nikon Z50 with battery and charger $600", "Nikon FTZ adapter $150",
                              "Nikon AF-P DX 18-55mm f/3.5-5.6G VR $50", SD_V30)
        self.assertEqual((report["verdict"], _requirement(report, "lens")["status"]), ("READY", "OK"))

    def test_body_suggestions_skip_bodies_that_cannot_focus_the_lens(self) -> None:
        report = self._report("Nikon AF-P DX 18-55mm f/3.5-5.6G VR $50")
        ids = [item["body_id"] for item in report["body_suggestions"]]
        self.assertTrue(ids)
        self.assertNotIn("nikon-d610", ids)

    def test_eos_m_bodies_need_the_ef_eos_m_adapter_for_ef_lenses(self) -> None:
        body = "Canon EOS M50 with battery and charger $400"
        lens = "Canon EF 50mm f/1.8 STM $90"
        report = self._report(body, lens, SD_V30)
        self.assertEqual(report["verdict"], "NEEDS_PARTS")
        item = _requirement(report, "lens")
        self.assertEqual(item["detail"], "Canon EF 50mm f/1.8 STM needs Canon Mount Adapter EF-EOS M to fit Canon EOS M50.")
        # A native $80 EF-M lens is cheaper than the $100 adapter, so it is the cheapest way to finish the kit.
        self.assertEqual((item["fix"]["product_id"], item["fix"]["action"]), ("canon-ef-m-15-45", "buy_lens"))
        report = self._report(body, lens, "Canon Mount Adapter EF-EOS M $100", SD_V30)
        self.assertEqual((report["verdict"], _requirement(report, "lens")["status"]), ("READY", "OK"))

    # ------------------------------------------------------------------ cards

    def test_compactflash_only_bodies_reject_sd_cards(self) -> None:
        report = self._report("Canon EOS 5D Mark II with battery and charger $450", "Canon EF 50mm f/1.8 STM $90", SD_V30)
        self.assertEqual(report["verdict"], "NEEDS_PARTS")
        self.assertEqual(_requirement(report, "memory_card")["fix"]["product_id"], "generic-cf")
        self.assertEqual(_incompatible(report), [["sandisk-extreme-pro-sd-128", ["P3"]]])
        report = self._report(
            "Canon EOS 5D Mark II with battery and charger $450", "Canon EF 50mm f/1.8 STM $90", "CF card 64GB $15")
        self.assertEqual(report["verdict"], "READY")

    def test_5d_mark_iv_4k_needs_a_v90_sd_card(self) -> None:
        base = ("Canon EOS 5D Mark IV with battery and charger $1300", "Canon EF 50mm f/1.8 STM $90")
        report = self._report(*base, SD_V30)
        self.assertEqual(_requirement(report, "memory_card")["caveats"], ["too_slow_for_4k"])
        self.assertIn("V90", _requirement(report, "memory_card")["detail"])
        report = self._report(*base, "Sony TOUGH SF-G 64GB $60")
        self.assertEqual(_requirement(report, "memory_card")["status"], "OK")

    def test_an_unnamed_bundled_card_needs_its_format(self) -> None:
        report = self._report(
            "Nikon D850 with battery, MH-25a charger and a 128GB memory card $1800", "Nikon AF-S 50mm f/1.8G $120")
        self.assertEqual(report["verdict"], "UNKNOWN")
        self.assertEqual(_requirement(report, "memory_card")["status"], "UNKNOWN")

    def test_a_missing_cf_card_is_read_as_missing(self) -> None:
        report = self._report(
            "Canon 5D Mark III body, battery, charger, no CF card $700", "Canon EF 50mm f/1.8 STM $90")
        self.assertEqual(_requirement(report, "memory_card")["status"], "MISSING")

    # ------------------------------------------------------------------ batteries and charging

    def test_newest_nikon_bodies_do_not_take_the_original_en_el15(self) -> None:
        for body in ("Nikon Z8", "Nikon Zf", "Nikon Z6 III", "Nikon Z5 II"):
            with self.subTest(body=body):
                report = self._report(f"{body} body only $2000", "EN-EL15 battery $45", "MH-25a charger $30", "Nikkor Z 40mm f/2 $200", SD_V30)
                battery = _requirement(report, "battery")
                self.assertEqual(battery["status"], "MISSING")
                self.assertEqual(battery["fix"]["product_id"], "nikon-en-el15")
                self.assertEqual(_incompatible(report), [["nikon-en-el15-original", ["P2"]]])
                report = self._report(f"{body} body only $2000", "EN-EL15c battery $45", "MH-25a charger $30", "Nikkor Z 40mm f/2 $200", SD_V30)
                self.assertEqual(_requirement(report, "battery")["status"], "OK")

    def test_older_en_el15_bodies_take_every_variant(self) -> None:
        for body in ("Nikon Z6", "Nikon D750"):
            for battery in ("EN-EL15 battery $45", "EN-EL15c battery $45"):
                with self.subTest(body=body, battery=battery):
                    report = self._report(f"{body} body only $700", battery)
                    self.assertEqual(_requirement(report, "battery")["status"], "OK")

    def test_new_battery_families(self) -> None:
        report = self._report("Canon Rebel T7 body only $280", "Canon LP-E17 battery $30")
        self.assertEqual(_requirement(report, "battery")["fix"]["product_id"], "canon-lp-e10")
        self.assertEqual(_incompatible(report), [["canon-lp-e17", ["P2"]]])
        for body, battery, charger in (
            ("Canon Rebel T7", "LP-E10", "canon-lc-e10"),
            ("Canon Rebel T5i", "LP-E8", "canon-lc-e8"),
            ("Canon EOS M100", "LP-E12", "canon-lc-e12"),
            ("Nikon D3500", "EN-EL14a", "nikon-mh-24"),
        ):
            with self.subTest(body=body):
                report = self._report(f"{body} body only $300", f"{battery} battery $25")
                self.assertEqual(_requirement(report, "battery")["status"], "OK")
                if body != "Canon EOS M100":
                    self.assertEqual(_requirement(report, "charging")["fix"]["product_id"], charger)

    def test_charging_without_a_charger(self) -> None:
        for body, status in (("Canon EOS 90D", "MISSING"), ("Canon EOS M50", "UNKNOWN"), ("Canon EOS M6 Mark II", "WARN")):
            with self.subTest(body=body):
                report = self._report(f"{body} with battery, no charger $500")
                self.assertEqual(_requirement(report, "charging")["status"], status)

    def test_usb_charging_needs_a_battery_that_charges_in_camera(self) -> None:
        z_kit = ("Nikkor Z 40mm f/2 $200", "Sony XQD G 64GB $60")
        r_kit = ("Canon RF 50mm f/1.8 STM $140", SD_V30)
        for body, battery, kit, status in (
            ("Nikon Z6 body $700", "EN-EL15a battery $40", z_kit, "MISSING"),
            ("Nikon Z6 body $700", "EN-EL15 battery $40", z_kit, "MISSING"),
            ("Nikon Z6 body $700", "EN-EL15c battery $40", z_kit, "WARN"),
            ("Nikon Z6 body $700", "EN-EL15b battery $40", z_kit, "WARN"),
            ("Canon EOS R6 body $1100", "Canon LP-E6 battery $30", r_kit, "MISSING"),
            ("Canon EOS R6 body $1100", "Canon LP-E6NH battery $55", r_kit, "WARN"),
            # A battery that comes with the body is assumed to be the body's own, chargeable one.
            ("Nikon Z6 with battery $700", "EN-EL15a battery $40", z_kit, "WARN"),
        ):
            with self.subTest(body=body, battery=battery):
                report = self._report(body, battery, *kit)
                charging = _requirement(report, "charging")
                self.assertEqual(charging["status"], status)
                if status == "MISSING":
                    self.assertIn("cannot be charged in", charging["detail"])
                    self.assertEqual(report["verdict"], "NEEDS_PARTS")
                    self.assertIn(charging["fix"]["product_id"], ("nikon-mh-25a", "canon-lc-e6"))

    def test_en_el15a_is_its_own_product(self) -> None:
        self.assertEqual(self._offers("EN-EL15a battery"), ["nikon-en-el15a"])
        self.assertEqual(self._offers("EN-EL15b battery"), ["nikon-en-el15"])
        report = self._report("Nikon Z8 body only $3200", "EN-EL15a battery $40", "MH-25a charger $40",
                              "Nikkor Z 40mm f/2 $200", SD_V30)
        self.assertEqual(_requirement(report, "battery")["status"], "OK")

    def test_compactflash_speed_counts_for_4k(self) -> None:
        base = ("Canon 5D Mark IV with battery and charger $1300", "Canon EF 50mm f/1.8 STM $90")
        report = self._report(*base, "CF card 64GB $15")
        card = _requirement(report, "memory_card")
        self.assertEqual((card["status"], card["caveats"]), ("WARN", ["speed_unknown"]))
        self.assertIn("CompactFlash card needs UDMA 7", card["detail"])
        self.assertEqual(report["headline"], "Ready for photos. Confirm the card speed for 4K video.")
        # Without a card, the fix is an SD card rated for the 5D Mark IV's 4K, not a CF card of unknown speed.
        report = self._report(*base)
        self.assertEqual(_requirement(report, "memory_card")["fix"]["product_id"], "sony-tough-sd-64")
        # The 5D Mark III records no 4K, so any CF card is fine.
        report = self._report("Canon 5D Mark III with battery and charger $700", base[1], "CF card 64GB $15")
        self.assertEqual(_requirement(report, "memory_card")["status"], "OK")

    # ------------------------------------------------------------------ no body yet

    def test_body_suggestions_list_each_body_once(self) -> None:
        report = self._report("Canon EF 50mm f/1.8 STM $90", "Canon EF-S 18-55mm f/3.5-5.6 IS STM $70")
        self.assertEqual(report["verdict"], "NO_BODY")
        suggestions = report["body_suggestions"]
        ids = [item["body_id"] for item in suggestions]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(sorted(suggestions[0]["direct_lens_ids"]), ["canon-ef-50-f18-stm", "canon-ef-s-18-55-stm"])
        self.assertEqual(suggestions[0]["usable_lenses"], 2)

    def test_every_body_has_a_working_kit_and_rejects_a_foreign_battery(self) -> None:
        """For each body, the graph's own compatible parts, written as listings, must give READY."""
        rows = self.store.run("""
            MATCH (b:Body)
            CALL (b) {
              MATCH (b)-[:HAS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(l:Lens)
              WHERE EXISTS { (l)-[:COVERS]->(:SensorFormat)-[:IMAGE_CIRCLE_COVERS]->(:SensorFormat)<-[:HAS_SENSOR]-(b) }
                AND NOT (l.focus_motor = 'screw_drive' AND coalesce(b.screw_drive_af, false) = false)
                AND NOT (l.focus_motor = 'af_p' AND coalesce(b.af_p, 'none') <> 'full')
              RETURN l.name AS lens ORDER BY l.used_price_usd, l.id LIMIT 1 }
            CALL (b) {
              MATCH (b)-[:USES_BATTERY]->(:BatteryStandard)<-[:IS_STANDARD]-(x:Battery)
              WHERE NOT EXISTS { (b)-[:SUPPORTS_BATTERY]->(:Battery) }
                 OR EXISTS { (b)-[:SUPPORTS_BATTERY {level: 'full'}]->(x) }
              RETURN x.name AS battery ORDER BY x.id LIMIT 1 }
            CALL (b) {
              MATCH (b)-[:USES_BATTERY]->(:BatteryStandard)<-[:CHARGES]-(x:Charger)
              RETURN x.name AS charger ORDER BY x.id LIMIT 1 }
            CALL (b) {
              MATCH (b)-[:ACCEPTS_CARD]->(f:CardFormat)<-[:IS_FORMAT]-(m:MemoryCard)
              WHERE m.generic = false AND (f.id IN ['xqd', 'cfexpress-a', 'cfexpress-b']
                    OR NOT EXISTS { (b)-[:NEEDS_FOR_4K]->() }
                    OR EXISTS { (m)-[:RATED]->(:SpeedClass)-[:MEETS*0..3]->(:SpeedClass)<-[:NEEDS_FOR_4K]-(b) })
              RETURN m.name AS card ORDER BY m.used_price_usd, m.id LIMIT 1 }
            CALL (b) {
              MATCH (b)-[:USES_BATTERY]->(s:BatteryStandard), (x:Battery)-[:IS_STANDARD]->(o:BatteryStandard)
              WHERE o <> s RETURN x.id AS foreign_id, x.name AS foreign ORDER BY x.id LIMIT 1 }
            RETURN b.id AS body_id, b.name AS body, lens, battery, charger, card, foreign_id, foreign
            ORDER BY body_id""")
        self.assertEqual(len(rows), 107)
        for row in rows:
            with self.subTest(body=row["body_id"]):
                parts = [row[key] for key in ("body", "lens", "battery", "charger", "card")]
                self.assertNotIn(None, parts)
                report = self._report(*("%s $100" % part for part in parts))
                self.assertEqual(report["verdict"], "READY")
                self.assertEqual([body["body_id"] for body in report["bodies"]], [row["body_id"]])
                self.assertEqual({item["status"] for item in report["bodies"][0]["requirements"]}, {"OK"})
                parts[2] = row["foreign"]
                report = self._report(*("%s $100" % part for part in parts))
                self.assertEqual(report["verdict"], "NEEDS_PARTS")
                self.assertEqual(_requirement(report, "battery")["status"], "MISSING")
                self.assertIn([row["foreign_id"], ["P3"]], _incompatible(report))


class CatalogFileTests(unittest.TestCase):
    """The seed catalog stays well formed and identical to its copy in CODEX_SPEC.md §5.1."""

    def test_catalog_and_spec_copy_match(self) -> None:
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "catalog_format.py"), "--check"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
