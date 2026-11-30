"""Seller wording found in a QA pass over realistic listings: each case once gave a wrong or needless answer."""

from __future__ import annotations

import unittest

from kitwise.parser_rules import Vocabulary, parse_listing
from kitwise.store import Store
from test_engine import _evaluate_text, _requirement


class ListingEdgeCaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.store = Store()
        cls.vocab = Vocabulary.from_store(cls.store)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.store.close()

    def _parse(self, text: str) -> dict:
        return parse_listing("P1", text, self.vocab)

    def test_spoken_nikon_model(self) -> None:
        parsed = self._parse("Nikon Zed 6 mark two with charger")
        self.assertEqual([offer["product_id"] for offer in parsed["offers"]], ["nikon-z6-ii"])
        self.assertEqual(parsed["unresolved"], [])

    def test_l_series_zoom_without_aperture(self) -> None:
        text = "Canon R5 with RF 24-105L"
        parsed = self._parse(text)
        self.assertEqual([offer["product_id"] for offer in parsed["offers"]], ["canon-eos-r5"])
        self.assertEqual([(item["text"], item["kind_hint"]) for item in parsed["unresolved"]],
                         [("rf 24-105l", "lens")])
        report = _evaluate_text(self.store, self.vocab, text)
        self.assertEqual(_requirement(report, "lens")["status"], "UNKNOWN")

    def test_uncatalogued_ricoh_body(self) -> None:
        text = "Ricoh GR IIIx with spare battery"
        parsed = self._parse(text)
        self.assertEqual(parsed["offers"], [])
        self.assertTrue(any(item["text"].lower() == "ricoh gr iiix" and item["kind_hint"] == "body"
                            for item in parsed["unresolved"]))
        report = _evaluate_text(self.store, self.vocab, text)
        self.assertEqual(report["verdict"], "UNKNOWN")
        self.assertTrue(any("ricoh gr iiix" in item["ask_seller"].lower() for item in report["unknowns"]))

    def test_card_shorthand_uses_only_the_stated_format(self) -> None:
        for phrase, product in (("32 gigs SD", "generic-sd"), ("CFE B 256GB", "generic-cfexpress-b"),
                                ("CFE A 80GB", "generic-cfexpress-a")):
            with self.subTest(phrase=phrase):
                offers = self._parse("Canon R5, " + phrase)["offers"]
                self.assertEqual([offer["product_id"] for offer in offers], ["canon-eos-r5", product])

        for phrase in ("3 CFexpress", "CFexpress 256GB"):
            with self.subTest(phrase=phrase):
                text = "Canon R5, " + phrase
                self.assertEqual(self._parse(text)["offers"], [
                    {"product_id": "canon-eos-r5", "position": 0, "includes": ["memory_card"]},
                ])
                report = _evaluate_text(self.store, self.vocab, text)
                self.assertEqual(_requirement(report, "memory_card")["status"], "UNKNOWN")

    def test_ambiguous_storage_and_card_features(self) -> None:
        parsed = self._parse("Canon R5, 128GB SanDisk")
        self.assertEqual(parsed["offers"][0]["includes"], [])
        self.assertEqual([item["kind_hint"] for item in parsed["unresolved"]], ["memory_card"])
        for phrase in ("2 CFexpress slots", "CFexpress 256GB reader", "128GB SanDisk USB drive"):
            with self.subTest(phrase=phrase):
                parsed = self._parse("Canon R5, " + phrase)
                self.assertEqual(parsed["offers"][0]["includes"], [])
                self.assertEqual(parsed["unresolved"], [])
        parsed = self._parse("Canon R5, without CFexpress 256GB")
        self.assertEqual(parsed["excluded"], ["memory_card"])

    def test_gigabytes_then_sd_is_an_sd_card(self) -> None:
        for text in ("Nikon D3500 + AF-P 18-55 VR kit lens, battery + charger, 16gb sd. $380",
                     "Nikon D3500 + AF-P 18-55 VR kit lens, battery + charger, 64GB SDXC. $380"):
            with self.subTest(text=text):
                report = _evaluate_text(self.store, self.vocab, text)
                self.assertEqual(report["verdict"], "READY")
                self.assertEqual(_requirement(report, "memory_card")["status"], "OK")
        # "SD card" is not doubled into "SD card card".
        parsed = self._parse("Nikon D3500, 16gb sd card, $300")
        self.assertIn("generic-sd", [offer["product_id"] for offer in parsed["offers"]])

    def test_sold_separately_means_not_included(self) -> None:
        parsed = self._parse("Nikon D750 body, battery included, charger sold separately $700")
        self.assertEqual(parsed["excluded"], ["charger"])
        self.assertEqual(parsed["unresolved"], [])
        report = _evaluate_text(self.store, self.vocab, "Nikon D750 body, battery included, charger sold separately $700")
        self.assertEqual(_requirement(report, "charging")["status"], "MISSING")

    def test_contradicting_answers_are_asked_not_guessed(self) -> None:
        report = _evaluate_text(self.store, self.vocab, "Nikon D7200 body, battery included. No battery. $400")
        battery = _requirement(report, "battery")
        self.assertEqual(battery["status"], "UNKNOWN")
        self.assertIn("whether the battery is included", report["unknowns"][0]["ask_seller"])

    def test_aperture_without_f(self) -> None:
        for text, product in (
            ("Canon EF 50mm 1.4 $200", "canon-ef-50-f14"),
            ("Sony FE 85mm 1.8", "sony-fe-85-f18"),
            ("Nikon AF-S 50mm 1.8g", "nikon-af-s-50-f18g"),
        ):
            with self.subTest(text=text):
                self.assertEqual([offer["product_id"] for offer in self._parse(text)["offers"]], [product])
        # Still no guess when the version is missing: the EF 50mm f/1.8 comes as STM and as II.
        self.assertEqual(self._parse("Canon EF 50mm 1.8 $80")["offers"], [])

    def test_colon_answers(self) -> None:
        parsed = self._parse("Sony a6400. Battery: yes. Charger: no. SD card: yes 64gb. $650")
        self.assertEqual(parsed["excluded"], ["charger"])
        self.assertEqual(parsed["unresolved"], [])
        self.assertEqual(parsed["offers"][0]["includes"], ["battery"])

    def test_with_everything_covers_battery_and_charger(self) -> None:
        parsed = self._parse("Nikon Z6 II with everything but the charger. XQD card included. $1000")
        self.assertEqual(parsed["offers"][0]["includes"], ["battery"])
        self.assertEqual(parsed["excluded"], ["charger"])
        parsed = self._parse("Sony a7 III body, everything included in the box, $1000")
        self.assertEqual(parsed["offers"][0]["includes"], ["battery", "charger"])
        # "Everything works" says nothing about accessories.
        parsed = self._parse("Canon EOS 90D body, everything works perfectly. $800")
        self.assertEqual(parsed["offers"][0]["includes"], [])

    def test_is_before_stm(self) -> None:
        for text, product in (
            ("Canon EF-S 18-135mm IS STM $180", "canon-ef-s-18-135-stm"),
            ("Canon EF-S 55-250mm IS STM, $140", "canon-ef-s-55-250-stm"),
            ("Canon EF-S 18-55mm IS STM", "canon-ef-s-18-55-stm"),
        ):
            with self.subTest(text=text):
                self.assertEqual([offer["product_id"] for offer in self._parse(text)["offers"]], [product])

    def test_dollar_sign_after_the_amount(self) -> None:
        for text, price in (
            ("Canon 6D body 450$ with battery and charger", 450.0),
            ("Asking 1,100$ obo", 1100.0),
            ("Canon LP-E6 $30", 30.0),  # the 6 of LP-E6 is not a price
            ("Asking $600 for Canon EOS R6 body. Paid $1,800 new.", 600.0),
        ):
            with self.subTest(text=text):
                self.assertEqual(self._parse(text)["price_usd"], price)

    def test_questions_for_the_seller_do_not_quote_the_price(self) -> None:
        parsed = self._parse("Canon RF 24-105 lens $500")
        self.assertEqual([item["text"] for item in parsed["unresolved"]], ["rf 24-105 lens"])

    def test_one_question_per_unknown_camera(self) -> None:
        report = _evaluate_text(self.store, self.vocab, "Canon EOS R5 C body $2500")
        self.assertEqual([item["text"] for item in report["unknowns"]], ["Canon EOS R5 C"])


    def test_european_thousands_separators(self) -> None:
        for text, price in (("Canon EOS R6 body. $1.100", 1100.0), ("Nikon D750 body 1.200$", 1200.0),
                            ("SanDisk Extreme 64GB $12.99", 12.99)):
            with self.subTest(text=text):
                self.assertEqual(self._parse(text)["price_usd"], price)

    def test_a_faulty_lens_or_accessory_is_not_counted_as_working(self) -> None:
        kit = "Canon EOS R6 with battery and charger $1100\n---\n{}\n---\nSanDisk Extreme PRO SDXC 128GB V30 $25"
        for lens in ("Canon RF 50mm f/1.8 STM, AF not working, for parts $40",
                     "Canon RF 50mm f/1.8 STM, fungus inside, haze $40",
                     "Canon RF 50mm f/1.8 STM, untested $40"):
            with self.subTest(lens=lens):
                report = _evaluate_text(self.store, self.vocab, kit.format(lens))
                self.assertEqual(report["verdict"], "UNKNOWN")
                self.assertEqual(_requirement(report, "lens")["status"], "UNKNOWN")
                self.assertIn("Ask the seller to confirm that Canon RF 50mm f/1.8 STM works", report["unknowns"][0]["ask_seller"])
        parsed = self._parse("Sony BC-QZ1 charger, broken $20")
        self.assertEqual(parsed["offers"], [])
        self.assertEqual([item["reason"] for item in parsed["unresolved"]], ["item_condition"])
        # The Gemini merge may not add the item back.
        self.assertEqual(parsed["excluded_product_ids"], ["sony-bc-qz1"])

    def test_good_condition_words_are_not_faults(self) -> None:
        for text in ("Canon EF 50mm f/1.8 STM, no fungus, haze or scratches $80",
                     "Canon EF 50mm f/1.8 STM. Fungus free, clean glass. $80",
                     "Canon EF 50mm f/1.8 STM, free of fungus and haze $80",
                     "Canon EF 50mm f/1.8 STM, never broken, AF works perfectly $80",
                     "Canon RF 24-105 f4L, minor scratches on barrel $700"):
            with self.subTest(text=text):
                parsed = self._parse(text)
                self.assertEqual(len(parsed["offers"]), 1)
                self.assertEqual(parsed["unresolved"], [])

    def test_an_unnamed_kit_lens_is_asked_about(self) -> None:
        report = _evaluate_text(self.store, self.vocab, "Canon 90D with kit lens, battery and charger $950")
        self.assertEqual(_requirement(report, "lens")["status"], "UNKNOWN")
        self.assertEqual(report["unknowns"][0]["text"], "kit lens")
        # A named lens is not asked about again.
        parsed = self._parse("Canon 90D with EF-S 18-55mm IS STM kit lens $950")
        self.assertEqual(parsed["unresolved"], [])

    def test_dummy_and_replica_cameras_are_not_cameras(self) -> None:
        for text in ("Canon EOS R6 dummy display model $50", "Replica Canon EOS R6 for shop window $40"):
            with self.subTest(text=text):
                report = _evaluate_text(self.store, self.vocab, text)
                self.assertEqual(report["bodies"], [])

    def test_for_canon_and_for_nikon_pick_the_lens_version(self) -> None:
        for text, product in (("Sigma 18-35mm f/1.8 Art for Canon $400", "sigma-18-35-f18-art-ef"),
                              ("Sigma 18-35mm f/1.8 Art for Nikon $400", "sigma-18-35-f18-art-f"),
                              ("Tamron 28-75mm f/2.8 G2 for Nikon $600", "tamron-28-75-g2-z"),
                              ("Sigma 30mm f1.4 DC DN Contemporary. Fits Sony E mount. $200", "sigma-30-f14-dcdn-e")):
            with self.subTest(text=text):
                self.assertEqual([offer["product_id"] for offer in self._parse(text)["offers"]], [product])


    def test_emoji_checklists(self) -> None:
        for text in ("Sony a7 III\n\u2705 battery\n\u274c charger\n\u2705 64GB SD card\n$950",
                     "Sony a7 III\nBattery \u2705\nCharger \u274c\n64GB SD card \u2705\n$950"):
            with self.subTest(text=text):
                parsed = self._parse(text)
                self.assertEqual(parsed["excluded"], ["charger"])
                self.assertEqual(parsed["offers"][0]["includes"], ["battery"])
                self.assertIn("generic-sd", [offer["product_id"] for offer in parsed["offers"]])

    def test_thread_sizes_are_not_lenses(self) -> None:
        for text in ("Canon EOS 6D with battery, charger, 58mm lens cap $450",
                     "Canon EF 50mm f/1.8 STM with ES-68 hood and 49mm UV filter $90",
                     "Sony a6400 with battery and charger, plus UV filter 40.5mm $650"):
            with self.subTest(text=text):
                self.assertEqual([item for item in self._parse(text)["unresolved"] if item["kind_hint"] == "lens"], [])

    def test_lens_names_without_mm(self) -> None:
        for text, product in (("Nikkor Z 50 1.8 S $380", "nikon-z-50-f18-s"),
                              ("Nikon Z6 w/ 24-70 f4 S, battery, charger, 64GB XQD $1100", "nikon-z-24-70-f4")):
            with self.subTest(text=text):
                self.assertIn(product, [offer["product_id"] for offer in self._parse(text)["offers"]])
        # A lens KITWISE cannot name is asked about, never silently dropped.
        parsed = self._parse("Sony 85 1.8 $450")
        self.assertEqual([(item["text"], item["kind_hint"]) for item in parsed["unresolved"]], [("sony 85 1.8", "lens")])

    def test_sold_and_wanted_posts(self) -> None:
        for text in ("SOLD - Canon EOS R6 with battery and charger", "WTB: Nikon Z6 II body, will pay up to $900",
                     "Looking for a Canon 5D Mark IV"):
            with self.subTest(text=text):
                report = _evaluate_text(self.store, self.vocab, text)
                self.assertEqual(report["bodies"], [])
                self.assertEqual([item["reason"] for item in report["unknowns"]], ["not_for_sale"])
                self.assertTrue(report["unknowns"][0]["ask_seller"].startswith("Check that this is really for sale"))
        parsed = self._parse("Charger sold separately - Canon EOS R6 body with battery $1100")
        self.assertEqual([offer["product_id"] for offer in parsed["offers"]], ["canon-eos-r6"])

    def test_usd_before_the_amount(self) -> None:
        self.assertEqual(self._parse("Fujifilm X-S10 body, battery, charger. USD 650")["price_usd"], 650.0)

    def test_a_battery_charger_is_a_charger(self) -> None:
        for text, product in (("Canon LP-E6 battery charger $25", "canon-lc-e6"),
                              ("NP-FZ100 charger, dual slot $30", "sony-bc-qz1"),
                              ("EN-EL15c charger $30", "nikon-mh-25a")):
            with self.subTest(text=text):
                self.assertEqual([offer["product_id"] for offer in self._parse(text)["offers"]], [product])


    def test_european_aperture_notation(self) -> None:
        for text, product in (("Nikkor Z 24-70/4 S $450", "nikon-z-24-70-f4"),
                              ("Sony FE 85/1.8 $450", "sony-fe-85-f18"),
                              ("AF-S Nikkor 50mm 1:1.8G $120", "nikon-af-s-50-f18g")):
            with self.subTest(text=text):
                self.assertEqual([offer["product_id"] for offer in self._parse(text)["offers"]], [product])

    def test_camera_error_codes(self) -> None:
        report = _evaluate_text(self.store, self.vocab, "Canon EOS 80D body, shows Err 20 sometimes, battery and charger $300")
        self.assertEqual(report["bodies"], [])
        self.assertEqual([item["reason"] for item in report["unknowns"]], ["body_condition"])

    def test_a_lens_fault_in_a_camera_listing(self) -> None:
        text = "Canon EOS R6 with RF 24-105mm f/4L, battery and charger. {} $1500\n---\nSanDisk Extreme PRO SDXC 128GB V30 $25"
        report = _evaluate_text(self.store, self.vocab, text.format("Lens has fungus."))
        self.assertEqual(_requirement(report, "lens")["status"], "UNKNOWN")
        self.assertIn("Canon RF 24-105mm f/4L IS USM works", report["unknowns"][0]["ask_seller"])
        for fine in ("Lens cap broken.", "Lens is clean, no fungus."):
            with self.subTest(text=fine):
                report = _evaluate_text(self.store, self.vocab, text.format(fine))
                self.assertEqual(report["verdict"], "READY")

    def test_ef_and_rf_tags(self) -> None:
        for text, product in (("Canon 24-105 f4L (EF) $450", "canon-ef-24-105-l"),
                              ("Canon 24-105mm f/4L (RF) $700", "canon-rf-24-105-l")):
            with self.subTest(text=text):
                self.assertEqual([offer["product_id"] for offer in self._parse(text)["offers"]], [product])
        parsed = self._parse("Canon 24-105 f4L $450")
        self.assertEqual([(item["reason"], item["candidates"]) for item in parsed["unresolved"]],
                         [("ambiguous", ["canon-ef-24-105-l", "canon-rf-24-105-l"])])

    def test_stated_sd_speed_on_a_generic_card(self) -> None:
        for text, product in (("128GB SD card V30 $15", "generic-sd-v30"), ("SDXC 64GB U3 card $10", "generic-sd-v30"),
                              ("64GB V90 SD card $40", "generic-sd-v90"), ("32GB SDHC class 10 $5", "generic-sd-v10")):
            with self.subTest(text=text):
                self.assertEqual([offer["product_id"] for offer in self._parse(text)["offers"]], [product])
        # A named card keeps its own rating.
        self.assertEqual([offer["product_id"] for offer in self._parse("SanDisk Extreme PRO SDXC 128GB V30 $25")["offers"]],
                         ["sandisk-extreme-pro-sd-128"])
        report = _evaluate_text(self.store, self.vocab, "Canon EOS R6 with battery and charger $1100\n---\n"
                                "Canon RF 50mm f/1.8 STM $140\n---\n128GB SD card V30 $15")
        self.assertEqual(report["headline"], "Ready to shoot: every part in these listings works together.")


if __name__ == "__main__":
    unittest.main()
