"""Spelling-tolerant aliases, numbers after a body name, and loose model codes (rules parser)."""

from __future__ import annotations

import unittest

from kitwise.parser_rules import Vocabulary, parse_listing
from kitwise.store import Store, store_path

# raw text → product ids offered
RESOLVED = {
    "Canon R6 mk2 body": ["canon-eos-r6-ii"],
    "Canon EOS R6 Mark 2 body": ["canon-eos-r6-ii"],
    "Sony a7 mk3 with 2 batteries": ["sony-a7-iii"],
    "Sony a7 m3 body": ["sony-a7-iii"],
    "Sony a7 lll body": ["sony-a7-iii"],
    "Nikon Z6 Mark II body": ["nikon-z6-ii"],
    "canon eos-r6 body": ["canon-eos-r6"],
    "fujifilm x-t 3 body": ["fujifilm-x-t3"],
    "Fujifilm XT-4 body": ["fujifilm-x-t4"],
    "Canon RF 24-105 F4 L lens": ["canon-rf-24-105-l"],
    "Nikon Z6 2 batteries": ["nikon-z6"],
    "Canon EOS R6 $2,100": ["canon-eos-r6"],
}
# raw text → (unresolved text, reason): a number after a body name is never guessed
UNRESOLVED = {
    "nikon z6 2 body": ("nikon z6 2", "unknown_variant"),
    "Z6 2 + 24-70 f4 S": ("z6 2", "unknown_variant"),
    "Canon EOS R 6 Mark II": ("canon eos r 6", "unknown_variant"),
    "Canon EOS R6 Mark IV body, mint": ("canon eos r6 mark iv", "unknown_variant"),
}


class SpellingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.store = Store(store_path(), read_only=True)
        cls.vocab = Vocabulary.from_store(cls.store)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.store.close()

    def test_spellings_resolve(self) -> None:
        for raw_text, expected in RESOLVED.items():
            with self.subTest(raw_text=raw_text):
                parsed = parse_listing("T1", raw_text, self.vocab)
                self.assertEqual([offer["product_id"] for offer in parsed["offers"]], expected)

    def test_numbers_after_a_body_name_stay_unknown(self) -> None:
        for raw_text, (text, reason) in UNRESOLVED.items():
            with self.subTest(raw_text=raw_text):
                parsed = parse_listing("T1", raw_text, self.vocab)
                bodies = [offer for offer in parsed["offers"] if offer["product_id"].count("-") >= 2
                          and offer["product_id"].split("-")[0] in ("canon", "nikon", "sony", "fujifilm")
                          and not offer["product_id"].startswith(("nikon-z-", "canon-rf", "canon-ef"))]
                self.assertEqual(bodies, [])
                self.assertIn((text, "body", reason),
                              [(item["text"], item["kind_hint"], item["reason"]) for item in parsed["unresolved"]])

    def test_accessory_typos(self) -> None:
        parsed = parse_listing("T1", "Sony a7 III body with batery and chager", self.vocab)
        self.assertEqual(parsed["offers"][0]["includes"], ["battery", "charger"])

    def test_unknown_model_code_next_to_an_accessory(self) -> None:
        parsed = parse_listing("T1", "Sony A7R3 body + NP-FZ100 x2", self.vocab)
        self.assertEqual([offer["product_id"] for offer in parsed["offers"]], ["sony-np-fz100"])
        self.assertEqual([item["kind_hint"] for item in parsed["unresolved"]], ["body"])


if __name__ == "__main__":
    unittest.main()
