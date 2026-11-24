"""LLM reading: the prompt, answer validation and catalog resolution. No socket opens.

The Gemini call itself, its fallbacks and the merge with the rules parser are in
``tests/test_gemini.py``.
"""

from __future__ import annotations

import json
import os
import unittest
from unittest import mock

from kitwise.parser_llm import (
    SYSTEM_PROMPT,
    available_providers,
    parse_listing_from_items,
    parse_listing_llm,
    validate_items,
)
from kitwise.parser_rules import Vocabulary, parse_listing
from kitwise.store import Store, store_path

_SYSTEM_PROMPT = (
    "You extract camera-gear mentions from one used-marketplace listing, which can be in any language. "
    "Return ONLY a JSON object: "
    '{"items": [{"text": string, "kind": "body"|"lens"|"adapter"|"battery"|"charger"|"memory_card"|"other", '
    '"included": boolean, "unclear": boolean, "name": string}]}. '
    "text: copy the item's words exactly as written in the listing (brand, model, focal length, aperture). "
    "included: false when the listing says the item is not included, missing, lost, broken or sold separately (for example 'no charger'). "
    "unclear: true when the listing does not make clear whether the item is included. "
    "name: the standard brand and model name of a camera body, lens or adapter (for example 'Nikon Z6 II' for 'zed 6 mark two'), "
    "whenever the listing identifies the model, even misspelled, abbreviated or spelled out; leave it out when the model is not identified, "
    "and never add a model number or generation the listing does not give. "
    "Only extract: do not assess compatibility, and list only items the listing mentions."
)
_LISTING = "Canon EOS R6 body, battery and charger included, $1,100"
_ITEMS = {
    "items": [
        {"text": "Canon EOS R6", "kind": "body", "included": True},
        {"text": "battery", "kind": "battery", "included": True},
        {"text": "charger", "kind": "charger", "included": True},
    ]
}


class LlmTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.store = Store(store_path(), read_only=True)
        cls.vocab = Vocabulary.from_store(cls.store)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.store.close()

    def setUp(self) -> None:
        patch = mock.patch("socket.create_connection", side_effect=AssertionError("network"))
        patch.start()
        self.addCleanup(patch.stop)

    def test_system_prompt_is_the_spec_text(self) -> None:
        self.assertEqual(SYSTEM_PROMPT, _SYSTEM_PROMPT)
        self.assertNotIn("\n", SYSTEM_PROMPT)

    def test_only_gemini_is_offered(self) -> None:
        blank = {"GEMINI_API_KEY": "", "GOOGLE_API_KEY": "", "ANTHROPIC_API_KEY": "set", "OPENAI_API_KEY": "set"}
        with mock.patch.dict(os.environ, blank), mock.patch("urllib.request.urlopen") as urlopen:
            self.assertEqual(sorted(available_providers()), ["gemini", "rules"])
            parsed = parse_listing_llm("P1", _LISTING, self.vocab, "anthropic")
        urlopen.assert_not_called()
        expected = parse_listing("P1", _LISTING, self.vocab)
        expected["parser"] = "rules (fallback: anthropic unavailable)"
        self.assertEqual(parsed, expected)

    def test_code_fence_is_stripped(self) -> None:
        fenced = "```json\n" + json.dumps({"items": [{"text": "Canon EOS R6", "kind": "body"}]}) + "\n```\n"
        bare = "```\n" + json.dumps(_ITEMS) + "\n```"
        self.assertEqual(
            validate_items(fenced),
            [{"text": "Canon EOS R6", "kind": "body", "included": True}],
        )
        self.assertEqual(validate_items(bare)[0]["text"], "Canon EOS R6")

    def test_validate_items_keeps_thirty_and_rejects_a_bad_kind(self) -> None:
        payload = {"items": [{"text": "t%02d" % number, "kind": "other"} for number in range(31)]}
        kept = validate_items(json.dumps(payload))
        self.assertEqual(len(kept), 30)
        self.assertEqual(kept[0]["text"], "t00")
        self.assertTrue(kept[0]["included"])
        with self.assertRaises(ValueError):
            validate_items(json.dumps({"items": [{"text": "tripod", "kind": "stand", "included": True}]}))
        with self.assertRaises(ValueError):
            validate_items(json.dumps({"items": [{"text": "Canon EOS R6", "kind": "body", "included": "yes"}]}))
        with self.assertRaises(json.JSONDecodeError):
            validate_items("not json")

    def test_optional_fields(self) -> None:
        items = validate_items(json.dumps({"items": [
            {"text": "Zed 6", "kind": "body", "included": True, "unclear": False, "name": " Nikon Z6 II "},
            {"text": "charger", "kind": "charger", "included": True, "unclear": True, "name": ""},
        ]}))
        self.assertEqual(items[0], {"text": "Zed 6", "kind": "body", "included": True, "name": "Nikon Z6 II"})
        self.assertEqual(items[1], {"text": "charger", "kind": "charger", "included": True, "unclear": True})
        with self.assertRaises(ValueError):
            validate_items(json.dumps({"items": [{"text": "x", "kind": "body", "unclear": "no"}]}))

    def test_resolution_uses_the_catalog_and_the_listing_price(self) -> None:
        raw = "Canon EOS R6 body only, $900"
        parsed = parse_listing_from_items(
            "P9",
            raw,
            [
                {"text": "Canon EOS R6 $5", "kind": "body", "included": True},
                {"text": "LC-E6", "kind": "charger", "included": False},
                {"text": "spare battery", "kind": "battery", "included": False},
                {"text": "strap", "kind": "other", "included": True},
            ],
            self.vocab,
            "anthropic:claude-opus-5-5",
        )
        self.assertEqual(parsed["parser"], "anthropic:claude-opus-5-5")
        self.assertEqual(parsed["price_usd"], 900.0)
        self.assertEqual([offer["product_id"] for offer in parsed["offers"]], ["canon-eos-r6"])
        self.assertEqual(parsed["offers"][0]["includes"], [])
        self.assertEqual(parsed["excluded"], ["charger", "lens", "battery"])
        self.assertNotIn("canon-lc-e6", [offer["product_id"] for offer in parsed["offers"]])

        unknown = parse_listing_from_items(
            "E1",
            "Nope $10",
            [{"text": "Canon EOS R6 Mark IV", "kind": "body", "included": True}],
            self.vocab,
            "anthropic:claude-opus-5-5",
        )
        self.assertEqual(unknown["offers"], [])
        self.assertEqual(unknown["price_usd"], 10.0)
        self.assertEqual(unknown["unresolved"][0]["reason"], "unknown_variant")
        self.assertEqual(unknown["unresolved"][0]["text"], "canon eos r6 mark iv")
        self.assertEqual(
            unknown["unresolved"][0]["suggestions"],
            ["canon-eos-r6-ii", "canon-eos-r6-iii", "canon-eos-r6"],
        )
        refused = parse_listing_from_items(
            "E2",
            "Not included $10",
            [{"text": "Canon EOS R6 Mark IV", "kind": "body", "included": False}],
            self.vocab,
            "anthropic:claude-opus-5-5",
        )
        self.assertEqual(refused["offers"], [])
        self.assertIn("body", refused["excluded"])
        self.assertEqual(refused["unresolved"][0]["reason"], "unknown_variant")
        self.assertEqual(
            refused["unresolved"][0]["suggestions"],
            ["canon-eos-r6-ii", "canon-eos-r6-iii", "canon-eos-r6"],
        )

        missed = parse_listing_from_items(
            "L08",
            "No price here",
            [{"text": "a 16-50 kit lens", "kind": "lens", "included": True}],
            self.vocab,
            "anthropic:claude-opus-5-5",
        )
        self.assertEqual(missed["price_usd"], None)
        self.assertEqual(missed["unresolved"][0]["reason"], "no_match")
        self.assertEqual(missed["unresolved"][0]["kind_hint"], "lens")
        self.assertEqual(
            missed["unresolved"][0]["suggestions"],
            ["fujifilm-xc-16-50", "fujifilm-xf-16-50", "nikon-z-dx-16-50"],
        )

        left_out = parse_listing_from_items(
            "P2",
            "Sold separately",
            [{"text": "unnamed 40mm", "kind": "lens", "included": False}],
            self.vocab,
            "anthropic:claude-opus-5-5",
        )
        self.assertEqual(left_out["offers"], [])
        self.assertEqual(left_out["unresolved"], [])
        self.assertEqual(left_out["excluded"], ["lens"])


if __name__ == "__main__":
    unittest.main()
