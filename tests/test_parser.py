from __future__ import annotations

import json
import unittest
from pathlib import Path

from kitwise.parser_rules import (
    Vocabulary,
    normalize,
    parse_listing,
    parse_price,
    split_listings,
    suggestion_tokens,
)
from kitwise.store import Store, store_path

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "tests" / "golden" / "parsed_listings.json"
LISTINGS = ROOT / "data" / "seed" / "listings.json"


class ParserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.store = Store(store_path(), read_only=True)
        cls.vocab = Vocabulary.from_store(cls.store)
        cls.golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
        seed = json.loads(LISTINGS.read_text(encoding="utf-8"))
        cls.listing_text = {row["id"]: row["raw_text"] for row in seed["listings"]}

    @classmethod
    def tearDownClass(cls) -> None:
        cls.store.close()

    def test_golden_cases(self) -> None:
        self.assertEqual(len(self.golden), 26)
        for case_id, expected in self.golden.items():
            with self.subTest(case_id=case_id):
                if case_id.startswith("E"):
                    raw_text = expected["raw_text"]
                else:
                    raw_text = self.listing_text[case_id]
                parsed = parse_listing(case_id, raw_text, self.vocab)
                offers = [
                    [offer["product_id"], offer["includes"]] for offer in parsed["offers"]
                ]
                unresolved = [
                    [
                        item["text"],
                        item["kind_hint"],
                        item["reason"],
                        item["candidates"],
                        item["suggestions"],
                    ]
                    for item in parsed["unresolved"]
                ]
                self.assertEqual(parsed["price_usd"], expected["price_usd"])
                self.assertEqual(parsed["excluded"], expected["excluded"])
                self.assertEqual(offers, expected["offers"])
                self.assertEqual(unresolved, expected["unresolved"])
                for number, item in enumerate(parsed["unresolved"], start=1):
                    self.assertEqual(item["id"], case_id + "-U" + str(number))

    def test_parse_price_example(self) -> None:
        self.assertEqual(parse_price("$1.1k obo"), 1100.0)

    def test_prices_distinguish_the_sale_from_other_amounts(self) -> None:
        for text, expected in (
            ("Asking $600 plus $20 shipping", 600),
            ("$600 shipping included", 600),
            ("$600 shipping $20", 600),
            ("Shipping $20. Asking $600. Paid $1,800 new.", 600),
            ("Was $1,800, now $600", 600),
            ("Bought new for $1,800", None),
            ("Deposit $50. Shipping $20.", None),
            ("CAD $600", None),
            ("600 Canadian dollars", None),
            ("Lens $200 or $250 with filter", None),
            ("$40 CAD, asking $30 USD", 30),
        ):
            with self.subTest(text=text):
                self.assertEqual(parse_price(text), expected)

    def test_catalog_product_names_resolve_to_the_same_product(self) -> None:
        for row in self.store.run("MATCH (p:Product) RETURN p.id AS id, p.name AS name"):
            with self.subTest(name=row["name"]):
                result = parse_listing("P1", row["name"], self.vocab)
                self.assertEqual([o["product_id"] for o in result["offers"]], [row["id"]])
                self.assertEqual(result["unresolved"], [])

    def test_public_used_gear_titles(self) -> None:
        sample = ROOT / "tests" / "fixtures" / "public_listing_titles.json"
        cases = json.loads(sample.read_text(encoding="utf-8"))
        for number, case in enumerate(cases, start=1):
            with self.subTest(system=case["system"], title=case["text"]):
                parsed = parse_listing(f"M{number}", case["text"], self.vocab)
                offers = [offer["product_id"] for offer in parsed["offers"]]
                if case["product_id"] is None:
                    self.assertEqual(offers, [])
                    self.assertTrue(any(mention["kind_hint"] == case["kind"] for mention in parsed["unresolved"]))
                else:
                    self.assertEqual(offers, [case["product_id"]])
                    self.assertEqual(parsed["unresolved"], [])

    def test_suggestion_tokens_example(self) -> None:
        self.assertEqual(suggestion_tokens("a 16-50mm kit lens"), ["16-50"])

    def test_normalize_example(self) -> None:
        self.assertEqual(normalize("Sony α6400 f/1.8 50 mm"), "sony a6400 f1.8 50mm")

    def test_split_listings_drops_empty_blocks(self) -> None:
        text = "\n---\nline one\nline two\n---\n\n----\n \nSony lens $50\n"
        self.assertEqual(
            split_listings(text),
            [
                {"id": "P1", "raw_text": "line one\nline two"},
                {"id": "P2", "raw_text": "Sony lens $50"},
            ],
        )
        self.assertEqual(
            split_listings("alpha\n--\nbeta -- gamma"),
            [{"id": "P1", "raw_text": "alpha\n--\nbeta -- gamma"}],
        )
