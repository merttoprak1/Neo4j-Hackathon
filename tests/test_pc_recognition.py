"""Can the PC reader find every catalog part? Every alias, many spellings, and seeded random listings."""

from __future__ import annotations

import json
import random
import unittest
from pathlib import Path

from kitwise.parser_rules import normalize
from kitwise.pc.parser import parse_pc_listing, pc_vocabulary
from kitwise.store import Store

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / "data" / "seed" / "pc_catalog.json").read_text(encoding="utf-8"))
GROUPS = ("cpus", "motherboards", "memory", "gpus", "psus", "cases", "coolers", "storage")
PRODUCTS = {row["id"]: row for group in GROUPS for row in CATALOG[group]}
BRANDS = {row["id"]: row["name"] for row in CATALOG["brands"]}
AMBIGUOUS = {normalize(entry["alias"]): sorted(entry["products"]) for entry in CATALOG["ambiguous_aliases"]}
KIND_OF = {"cpus": "cpu", "motherboards": "motherboard", "memory": "memory", "gpus": "gpu", "psus": "psu",
           "cases": "case", "coolers": "cooler", "storage": "storage"}
GROUP_OF = {row["id"]: group for group in GROUPS for row in CATALOG[group]}


def mention(product_id: str, alias: str) -> str:
    """Return listing text that names the product by ``alias`` the way a seller would."""
    row = PRODUCTS[product_id]
    if row.get("generic") and GROUP_OF[product_id] == "memory":
        return "16GB " + alias  # an unnamed kit needs a size: "DDR4 support" alone is not RAM
    if row.get("generic") and GROUP_OF[product_id] == "storage":
        return "1TB " + alias
    return alias


def found(parsed: dict, product_id: str) -> bool:
    """True when the product is offered, or asked about as one of the candidates of an ambiguous name."""
    if product_id in [offer["product_id"] for offer in parsed["offers"]]:
        return True
    return any(product_id in item["candidates"] for item in parsed["unresolved"] if item["reason"] == "ambiguous")


def alias_pairs() -> list[tuple[str, str]]:
    pairs = [(row["id"], alias) for group in GROUPS for row in CATALOG[group] for alias in row["aliases"]]
    pairs += [(product_id, entry["alias"]) for entry in CATALOG["ambiguous_aliases"] for product_id in entry["products"]]
    return pairs


class PcRecognitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.store = Store(str(ROOT / "data" / "pc.rl"))
        cls.vocab = pc_vocabulary(cls.store)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.store.close()

    def parse(self, text: str) -> dict:
        return parse_pc_listing("T", text, self.vocab)

    def assert_all_found(self, make_text) -> None:
        missed = []
        for product_id, alias in alias_pairs():
            text = make_text(product_id, alias)
            if text is None:
                continue
            parsed = self.parse(text)
            if not found(parsed, product_id):
                missed.append((product_id, text, [o["product_id"] for o in parsed["offers"]],
                               [(u["reason"], u["text"]) for u in parsed["unresolved"]]))
        self.assertEqual(missed, [], "%d aliases not found, first: %s" % (len(missed), missed[:5]))

    def test_the_catalog_has_335_parts_and_every_one_has_aliases(self) -> None:
        self.assertEqual(len(PRODUCTS), 335)
        for product_id, row in PRODUCTS.items():
            self.assertTrue(row["aliases"], product_id)

    def test_every_alias_finds_its_part(self) -> None:
        self.assert_all_found(lambda product_id, alias: mention(product_id, alias) + " $100")

    def test_every_alias_in_capitals_inside_a_sentence(self) -> None:
        self.assert_all_found(
            lambda product_id, alias: "Selling my " + mention(product_id, alias).upper() + ", works great. $100 shipped"
        )

    def test_every_alias_after_its_brand(self) -> None:
        def text(product_id: str, alias: str) -> str | None:
            brand = BRANDS[PRODUCTS[product_id]["brand"]]
            if brand == "Unbranded" or alias.startswith(brand.lower()):
                return None
            return brand + " " + mention(product_id, alias) + " - $100"
        self.assert_all_found(text)

    def test_every_alias_with_hyphens_for_spaces(self) -> None:
        def text(product_id: str, alias: str) -> str | None:
            if PRODUCTS[product_id].get("generic") or " " not in alias:
                return None
            return alias.replace(" ", "-") + ", $100"
        self.assert_all_found(text)

    def test_every_part_type_is_named_in_a_key_value_list(self) -> None:
        labels = {"cpus": "CPU", "motherboards": "Motherboard", "memory": "RAM", "gpus": "GPU", "psus": "PSU",
                  "cases": "Case", "coolers": "Cooler", "storage": "Storage"}
        self.assert_all_found(lambda product_id, alias: labels[GROUP_OF[product_id]] + ": " + mention(product_id, alias))

    def test_random_listings_find_every_part_and_invent_none(self) -> None:
        """400 seeded listings of 2 to 6 parts, with noise words, separators and prices."""
        rng = random.Random(20261129)
        pairs = alias_pairs()
        by_product: dict[str, list[str]] = {}
        for product_id, alias in pairs:
            by_product.setdefault(product_id, []).append(alias)
        product_ids = sorted(by_product)
        separators = [" + ", ", ", " / ", "\n", " - ", "; ", " + "]
        noise = ["great condition", "barely used", "works perfectly", "tested", "local pickup", "OBO", "no box",
                 "price firm", "smoke-free home", "original box", "like new", "never overclocked"]
        prices = ["$%d", "%d$", "USD %d", "$%d shipped", "asking $%d"]
        failures = []
        for _round in range(400):
            chosen = rng.sample(product_ids, rng.randint(2, 6))
            parts = []
            for product_id in chosen:
                part = mention(product_id, rng.choice(by_product[product_id]))
                if rng.random() < 0.3:
                    part = part.upper()
                parts.append(part)
            text = rng.choice(separators).join(parts)
            if rng.random() < 0.7:
                text += ", " + rng.choice(noise)
            text += " " + rng.choice(prices) % rng.randint(40, 2000)
            parsed = self.parse(text)
            offered = {offer["product_id"] for offer in parsed["offers"]}
            asked = {pid for item in parsed["unresolved"] for pid in item["candidates"]}
            missing = [pid for pid in chosen if pid not in offered and pid not in asked]
            invented = sorted(offered - set(chosen))
            if missing or invented:
                failures.append((text, missing, invented))
        self.assertEqual(failures, [], "%d of 400 listings failed, first: %s" % (len(failures), failures[:4]))

    def test_left_out_parts_are_never_offered(self) -> None:
        for product_id, alias in alias_pairs():
            row = PRODUCTS[product_id]
            if row.get("generic") or row.get("stock"):
                continue
            parsed = self.parse("Ryzen 7 5800X3D + MSI MAG B550 Tomahawk. No " + mention(product_id, alias) + ". $300")
            offered = [offer["product_id"] for offer in parsed["offers"]]
            if product_id in ("amd-ryzen-7-5800x3d", "msi-mag-b550-tomahawk"):
                continue
            self.assertNotIn(product_id, offered, alias)

    def test_a_fault_blocks_the_part_and_praise_does_not(self) -> None:
        for product_id, alias in alias_pairs()[::7]:  # every seventh alias keeps the test quick
            if PRODUCTS[product_id].get("generic"):
                continue
            broken = self.parse(mention(product_id, alias) + ", not working, for parts. $40")
            self.assertNotIn(product_id, [offer["product_id"] for offer in broken["offers"]], alias)
            fine = self.parse(mention(product_id, alias) + ", no issues, no bent pins, no artifacts. $140")
            self.assertTrue(found(fine, product_id), alias)
            self.assertNotIn("excluded_product_ids", fine, alias)


if __name__ == "__main__":
    unittest.main()
