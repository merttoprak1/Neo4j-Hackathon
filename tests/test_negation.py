"""The rules parser on "not included" lists and on item words that only describe the camera."""

from __future__ import annotations

import unittest

from kitwise.engine import evaluate, kit_from_parsed
from kitwise.parser_rules import Vocabulary, parse_listing, split_listings
from kitwise.store import Store, store_path

# raw text → (excluded, offers as [product_id, includes])
CASES = {
    # A cue before a comma list reaches every item of the list.
    "Sony a7 III body. NOT included: charger, battery. 64GB SD card included.": (
        ["charger", "battery"], [["sony-a7-iii", []], ["generic-sd", []]]),
    "Sony a7 III body. Sold without battery, charger or memory card.": (
        ["battery", "charger", "memory_card"], [["sony-a7-iii", []]]),
    "Sony a7 III body. Does not come with a charger or battery.": (
        ["battery", "charger"], [["sony-a7-iii", []]]),
    "Sony a7 III body. Doesn't include charger.": (["charger"], [["sony-a7-iii", []]]),
    "Sony a7 III body, not included: charger": (["charger"], [["sony-a7-iii", []]]),
    # A "Not included:" line opens a list that ends at a blank line or an "Included" line.
    "Sony a7 III body\nNot included:\n- charger\n- battery\n\nIncluded: strap": (
        ["charger", "battery"], [["sony-a7-iii", []]]),
    "Not included:\ncharger, battery\nIncluded: strap, 64GB SD card": (
        ["charger", "battery"], [["generic-sd", []]]),
    # A cue after the item, also across "and" and a comma list.
    "Sony a7 III body. Charger and battery not included.": (
        ["battery", "charger"], [["sony-a7-iii", []]]),
    "Sony a7 III body. Charger is not included.": (["charger"], [["sony-a7-iii", []]]),
    "Sony a7 III body. Charger not included in the box.": (["charger"], [["sony-a7-iii", []]]),
    "No charger or battery included": (["battery", "charger"], []),
    # ... but a cue that ends a list of accessories never removes the camera.
    "A6700, battery is not included, charger is": (["battery"], [["sony-a6700", ["charger"]]]),
    # "no" applies to its own item; a later "included" wins for the next one.
    "Sony a7 III body, no charger, battery included": (["charger"], [["sony-a7-iii", ["battery"]]]),
    "Sony a7 III body. No battery or charger, 64GB card": (
        ["battery", "charger"], [["sony-a7-iii", ["memory_card"]]]),
    "Canon EOS R6 body. Comes with battery but charger not included.": (
        ["charger"], [["canon-eos-r6", ["battery"]]]),
    "Canon EOS R6 body. No box, but comes with charger.": ([], [["canon-eos-r6", ["charger"]]]),
    "Canon EOS R6 body. No scratches, battery included.": ([], [["canon-eos-r6", ["battery"]]]),
    "Nikon Z6 II body. Battery? nope. Charger? yes.": (["battery"], [["nikon-z6-ii", ["charger"]]]),
    "Nikon Z6 II body. Battery? no, charger.": (["battery"], [["nikon-z6-ii", ["charger"]]]),
    "Canon EOS R6 Mark III body, everything but the charger.": (["charger"], [["canon-eos-r6-iii", []]]),
    # Catalog items can be negated too, not only the words "battery" or "card".
    "Sony a7 III body. No SD card.": (["memory_card"], [["sony-a7-iii", []]]),
    "Sony a7 III body. No NP-FZ100 battery.": (["battery"], [["sony-a7-iii", []]]),
    "Lens only, no Canon EOS R6 body. Canon RF 50mm f/1.8 STM": (["body"], [["canon-rf-50-f18", []]]),
    # Item words that only describe the camera are not items.
    "Nikon Z6 body only. Battery charges over USB-C in camera.": (["lens"], [["nikon-z6", []]]),
    "Nikon Z6 body only. Great battery life.": (["lens"], [["nikon-z6", []]]),
    "Nikon Z6 body. Battery door slightly loose.": ([], [["nikon-z6", []]]),
    "Nikon Z6 body with battery grip.": ([], [["nikon-z6", []]]),
    "Nikon Z6 body with battery & grip.": ([], [["nikon-z6", ["battery"]]]),
    "Sony a7 III body. Dual SD card slots work fine.": ([], [["sony-a7-iii", []]]),
    "Canon EOS R6 body, missing battery door, battery and charger included.": (
        [], [["canon-eos-r6", ["battery", "charger"]]]),
    "Sony a7 III missing battery door, otherwise mint": ([], [["sony-a7-iii", []]]),
    # Plain offers stay offers.
    "Nikon Z6 body with 2 batteries, charger, 64GB SD card.": (
        [], [["nikon-z6", ["battery", "charger"]], ["generic-sd", []]]),
    "Sony a7 III body, 2 batteries fully charged": ([], [["sony-a7-iii", ["battery"]]]),
    "Canon EOS R6, no issues. LP-E6NH battery and LC-E6 charger.": (
        [], [["canon-eos-r6", []], ["canon-lp-e6", []], ["canon-lc-e6", []]]),
    # A doubt word that belongs to the next noun does not cast doubt on the item.
    "Fujifilm X-T3 body, 3 batts no chrgr": (["charger"], [["fujifilm-x-t3", ["battery"]]]),
    "Sony a7 III body, battery no issues": ([], [["sony-a7-iii", ["battery"]]]),
    # "No lens cap" or "no lens adapter" does not mean "no lens".
    "Canon EOS R6 with RF 24-105mm f/4L lens. No lens adapter, no lens cap.": (
        ["adapter"], [["canon-eos-r6", []], ["canon-rf-24-105-l", []]]),
}


# A doubt word next to an accessory makes it unclear, without reading the sentence:
# raw text → (offers as [product_id, includes], unclear kind)
UNCLEAR = {
    "Sony a7 III. It does have a battery but I lost the charger": ([["sony-a7-iii", ["battery"]]], "charger"),
    "Canon EOS R6 body, batt included, charger not (use usb-c)": ([["canon-eos-r6", ["battery"]]], "charger"),
    # "Everything" covers the battery; the charger is the item in doubt.
    "Fujifilm X-T3 body, comes with everything except the charger": ([["fujifilm-x-t3", ["battery"]]], "charger"),
    "Nikon Z6 body, needs a new battery": ([["nikon-z6", []]], "battery"),
}


class NegationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.store = Store(store_path(), read_only=True)
        cls.vocab = Vocabulary.from_store(cls.store)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.store.close()

    def test_cases(self) -> None:
        for raw_text, (excluded, offers) in CASES.items():
            with self.subTest(raw_text=raw_text):
                parsed = parse_listing("T1", raw_text, self.vocab)
                self.assertEqual(parsed["excluded"], excluded)
                self.assertEqual(
                    [[offer["product_id"], offer["includes"]] for offer in parsed["offers"]], offers
                )

    def test_doubt_words_make_an_accessory_unclear(self) -> None:
        for raw_text, (offers, kind) in UNCLEAR.items():
            with self.subTest(raw_text=raw_text):
                parsed = parse_listing("T1", raw_text, self.vocab)
                self.assertEqual(parsed["excluded"], [])
                self.assertEqual(
                    [[offer["product_id"], offer["includes"]] for offer in parsed["offers"]], offers
                )
                self.assertEqual(
                    [(item["kind_hint"], item["reason"]) for item in parsed["unresolved"]], [(kind, "unclear")]
                )

    def test_unclear_accessory_asks_the_seller(self) -> None:
        # The graph decides what an unclear charger means: the a7 III charges over USB (WARN),
        # the EOS R100 cannot (UNKNOWN). Both reports ask the seller.
        for body, charging in (("Sony a7 III", "WARN"), ("Canon EOS R100", "UNKNOWN")):
            with self.subTest(body=body):
                text = body + " body. It does have a battery but I lost the charger"
                parsed = [parse_listing(block["id"], block["raw_text"], self.vocab) for block in split_listings(text)]
                report = evaluate(self.store, kit_from_parsed(parsed))
                status = {row["requirement"]: row["status"] for row in report["bodies"][0]["requirements"]}
                self.assertEqual(status["charging"], charging)
                self.assertEqual(status["battery"], "OK")
                self.assertIn("Ask the seller whether the charger is included", report["unknowns"][0]["ask_seller"])

    def test_unread_model_code_is_unknown_not_no_body(self) -> None:
        for raw_text, text in (("R8 body. Batt has seen better days but works.", "r8"),
                               ("Panasonic G9 ii w/ battery and charger", "panasonic g9 ii")):
            with self.subTest(raw_text=raw_text):
                parsed = [parse_listing("P1", raw_text, self.vocab)]
                report = evaluate(self.store, kit_from_parsed(parsed))
                self.assertEqual(report["verdict"], "UNKNOWN")
                self.assertIn((text, "body"), [(item["text"], item["kind_hint"]) for item in parsed[0]["unresolved"]])

    def test_not_included_list_is_missing_in_the_report(self) -> None:
        text = "Sony a7 III body. NOT included: charger, battery. 64GB SD card included. $900"
        parsed = [parse_listing(block["id"], block["raw_text"], self.vocab) for block in split_listings(text)]
        report = evaluate(self.store, kit_from_parsed(parsed))
        status = {row["requirement"]: row["status"] for row in report["bodies"][0]["requirements"]}
        self.assertEqual(report["verdict"], "NEEDS_PARTS")
        self.assertEqual(status["battery"], "MISSING")
        self.assertNotEqual(status["charging"], "OK")


if __name__ == "__main__":
    unittest.main()
