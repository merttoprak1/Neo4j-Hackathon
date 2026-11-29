"""Gemini extraction merged with the rules parser. The HTTP call is stubbed; no socket opens."""

from __future__ import annotations

import http.client
import io
import json
import os
import socket
import unittest
import urllib.error
import urllib.request
from unittest import mock

from kitwise.engine import evaluate, kit_from_parsed
from kitwise.llm_merge import IN, NONE, OUT, UNCLEAR, combine, grounded
from kitwise.llm_providers import GEMINI_SCHEMA, gemini_thinking
from kitwise.parser_llm import SYSTEM_PROMPT, available_providers, parse_listing_llm
from kitwise.parser_rules import Vocabulary, parse_listing
from kitwise.store import Store, store_path

_BLANK = {"GEMINI_API_KEY": "", "GOOGLE_API_KEY": "", "KITWISE_GEMINI_MODEL": ""}
_URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"


class _Response:
    def __init__(self, payload: object) -> None:
        self._body = payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_Response":
        return self

    def __exit__(self, *_exc: object) -> bool:
        return False


def _answer(items: list[dict]) -> dict:
    """A Gemini response with a thinking part that must be ignored."""
    return {
        "candidates": [
            {
                "content": {
                    "role": "model",
                    "parts": [
                        {"text": "thinking about the listing", "thought": True},
                        {"text": json.dumps({"items": items})},
                    ],
                },
                "finishReason": "STOP",
            }
        ]
    }


class GeminiTests(unittest.TestCase):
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

    def _read(self, raw_text: str, payload: object, **env: str) -> tuple[dict, list]:
        calls: list = []

        def urlopen(request: object, timeout: object = None) -> _Response:
            calls.append((request, timeout))
            if isinstance(payload, Exception):
                raise payload
            return _Response(payload)

        values = dict(_BLANK, **env)
        with mock.patch.dict(os.environ, values), mock.patch("urllib.request.urlopen", urlopen):
            parsed = parse_listing_llm("P1", raw_text, self.vocab, "gemini")
        return parsed, calls

    def _offers(self, parsed: dict) -> list:
        return [[offer["product_id"], offer["includes"]] for offer in parsed["offers"]]

    def test_needs_a_key_and_then_makes_no_request(self) -> None:
        with mock.patch.dict(os.environ, _BLANK), mock.patch("urllib.request.urlopen") as urlopen:
            info = available_providers()["gemini"]
            parsed = parse_listing_llm("P1", "Sony a7 III body", self.vocab, "gemini")
        urlopen.assert_not_called()
        self.assertEqual(info, {"available": False, "reason": "set GEMINI_API_KEY"})
        expected = parse_listing("P1", "Sony a7 III body", self.vocab)
        expected["parser"] = "rules (fallback: gemini unavailable)"
        self.assertEqual(parsed, expected)

    def test_model_cannot_restore_a_camera_sold_as_parts_or_named_on_a_box(self) -> None:
        items = [{"text": "Canon EOS R6", "kind": "body", "included": True}]
        for text in ("SmallRig cage for Canon EOS R6", "Canon EOS R6 original box only",
                     "Canon EOS R6. Does not power on. For parts only."):
            with self.subTest(text=text):
                parsed, calls = self._read(text, _answer(items), GEMINI_API_KEY="test-key")
                self.assertEqual(len(calls), 1)
                self.assertEqual(parsed["offers"], [])
                if "power" in text:
                    self.assertEqual(parsed["unresolved"][0]["reason"], "body_condition")

    def test_named_camera_still_uses_the_original_sale_context(self) -> None:
        items = [{"text": "Zed 6 mark two", "name": "Nikon Z6 II", "kind": "body", "included": True}]
        for text in ("SmallRig cage for Zed 6 mark two", "Zed 6 mark two. Does not power on."):
            with self.subTest(text=text):
                parsed, _ = self._read(text, _answer(items), GEMINI_API_KEY="test-key")
                self.assertEqual(parsed["offers"], [])
                if "power" in text:
                    self.assertEqual(parsed["unresolved"][0]["reason"], "body_condition")

    def test_request_shape(self) -> None:
        items = [{"text": "Canon EOS R6", "kind": "body", "included": True, "name": "Canon EOS R6"}]
        parsed, calls = self._read("Canon EOS R6 body, $1,100", _answer(items), GEMINI_API_KEY="test-key")
        self.assertEqual(len(calls), 1)
        request, timeout = calls[0]
        self.assertEqual(timeout, 15)
        self.assertEqual(request.full_url, _URL.format("gemini-2.5-flash"))
        self.assertNotIn("test-key", request.full_url)
        headers = {name.lower(): value for name, value in request.header_items()}
        self.assertEqual(headers["x-goog-api-key"], "test-key")
        self.assertEqual(headers["content-type"], "application/json")
        body = json.loads(request.data.decode("utf-8"))
        self.assertEqual(body["systemInstruction"], {"parts": [{"text": SYSTEM_PROMPT}]})
        self.assertEqual(body["contents"], [{"role": "user", "parts": [{"text": "Canon EOS R6 body, $1,100"}]}])
        self.assertEqual(body["generationConfig"]["responseMimeType"], "application/json")
        self.assertEqual(body["generationConfig"]["responseSchema"], GEMINI_SCHEMA)
        self.assertEqual(body["generationConfig"]["thinkingConfig"], {"thinkingBudget": 0})
        self.assertEqual(parsed["parser"], "gemini:gemini-2.5-flash")
        self.assertEqual(self._offers(parsed), [["canon-eos-r6", []]])
        self.assertEqual(parsed["price_usd"], 1100.0)

    def test_model_and_key_alternatives(self) -> None:
        _parsed, calls = self._read(
            "Lens cap $20", _answer([]), GOOGLE_API_KEY="other-key", KITWISE_GEMINI_MODEL="models/gemini-pinned"
        )
        request, _timeout = calls[0]
        self.assertEqual(request.full_url, _URL.format("gemini-pinned"))
        headers = {name.lower(): value for name, value in request.header_items()}
        self.assertEqual(headers["x-goog-api-key"], "other-key")

    def test_failures_fall_back_to_rules(self) -> None:
        quota = urllib.error.HTTPError(_URL.format("x"), 429, "quota", http.client.HTTPMessage(), io.BytesIO(b"no"))
        cases = (
            (quota, "gemini failed: HTTPError"),
            ({"candidates": []}, "gemini failed: ValueError"),
            ({"promptFeedback": {"blockReason": "OTHER"}}, "gemini failed: ValueError"),
            (_answer([{"text": "tripod", "kind": "stand", "included": True}]), "gemini failed: ValueError"),
            (b"not json", "gemini failed: JSONDecodeError"),
            (socket.timeout("timed out"), "gemini failed: " + socket.timeout.__name__),
        )
        for payload, label in cases:
            with self.subTest(label=label):
                parsed, calls = self._read("Sony a7 III body", payload, GEMINI_API_KEY="k")
                # A quota error moves on: the model list (refused too), then the fixed fallbacks.
                self.assertEqual(len(calls), 5 if isinstance(payload, (urllib.error.HTTPError, socket.timeout)) else 1)
                expected = parse_listing("P1", "Sony a7 III body", self.vocab)
                expected["parser"] = "rules (fallback: " + label + ")"
                self.assertEqual(parsed, expected)

    def test_a_busy_model_moves_to_the_next_flash_model(self) -> None:
        busy = urllib.error.HTTPError(_URL.format("x"), 503, "busy", http.client.HTTPMessage(), io.BytesIO(b"no"))
        models = {"models": [
            {"name": "models/" + name, "supportedGenerationMethods": methods}
            for name, methods in (
                ("gemini-3.8-flash", ["generateContent"]),
                ("gemini-3.8-flash-tts", ["generateContent"]),
                ("gemini-2.5-flash", ["generateContent"]),
                ("gemini-3.5-flash-lite", ["generateContent"]),
                ("gemini-flash-lite-latest", ["generateContent"]),
                ("text-embedding-004", ["embedContent"]),
            )
        ]}
        calls: list = []

        def urlopen(request: object, timeout: object = None) -> _Response:
            calls.append(request.full_url)
            if request.full_url.endswith("/models?pageSize=200"):
                return _Response(models)
            busy_models = ("gemini-2.5-flash:", "gemini-flash-lite-latest:", "gemini-flash-latest:", "gemini-3.8-flash:")
            if any(name in request.full_url for name in busy_models):
                raise busy
            return _Response(_answer([{"text": "Sony a7 III", "kind": "body", "included": True}]))

        with mock.patch.dict(os.environ, dict(_BLANK, GEMINI_API_KEY="k")), mock.patch("urllib.request.urlopen", urlopen):
            parsed = parse_listing_llm("P1", "Sony a7 III body", self.vocab, "gemini")
        self.assertEqual(parsed["parser"], "gemini:gemini-3.5-flash-lite")
        self.assertEqual(calls, [
            _URL.format("gemini-2.5-flash"),
            _URL.format("gemini-flash-lite-latest"),
            _URL.format("gemini-flash-latest"),
            "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200",
            _URL.format("gemini-3.8-flash"),
            _URL.format("gemini-3.5-flash-lite"),
        ])

    def test_thinking_is_kept_low(self) -> None:
        self.assertEqual(gemini_thinking("gemini-2.5-flash"), {"thinkingBudget": 0})
        self.assertEqual(gemini_thinking("gemini-3.8-flash"), {"thinkingLevel": "low"})
        self.assertIsNone(gemini_thinking("gemini-flash-latest"))
        self.assertIsNone(gemini_thinking("gemini-2.5-flash-lite"))

    def test_several_models_can_be_set(self) -> None:
        busy = urllib.error.HTTPError(_URL.format("x"), 429, "quota", http.client.HTTPMessage(), io.BytesIO(b"no"))
        calls: list = []

        def urlopen(request: object, timeout: object = None) -> _Response:
            calls.append(request.full_url)
            if "first-model" in request.full_url:
                raise busy
            if request.full_url.endswith("/models?pageSize=200"):
                return _Response({"models": []})
            return _Response(_answer([]))

        env = dict(_BLANK, GEMINI_API_KEY="k", KITWISE_GEMINI_MODEL="first-model, models/second-model")
        with mock.patch.dict(os.environ, env), mock.patch("urllib.request.urlopen", urlopen):
            parsed = parse_listing_llm("P1", "Lens cap $20", self.vocab, "gemini")
        self.assertEqual(parsed["parser"], "gemini:second-model")
        self.assertEqual(calls[:2], [_URL.format("first-model"), _URL.format("second-model")])

    def test_invented_items_are_ignored(self) -> None:
        items = [
            {"text": "Canon EOS R6", "kind": "body", "included": True},
            {"text": "Sony a7 IV", "kind": "body", "included": True, "name": "Sony a7 IV"},
        ]
        parsed, _calls = self._read("Canon EOS R6 body", _answer(items), GEMINI_API_KEY="k")
        self.assertEqual(self._offers(parsed), [["canon-eos-r6", []]])
        self.assertEqual(parsed["llm_notes"]["ignored"], ["Sony a7 IV"])

    def test_grounding_accepts_spacing_and_other_languages(self) -> None:
        items = [
            {"text": "A7 III", "kind": "body", "included": True},
            {"text": "64GB", "kind": "memory_card", "included": True},
            {"text": "şarj aleti", "kind": "charger", "included": False},
            {"text": "Nikon Z9", "kind": "body", "included": True},
        ]
        kept, dropped = grounded(items, "Sony A7III gövde, 64 GB kart, şarj aleti yok")
        self.assertEqual([item["text"] for item in kept], ["A7 III", "64GB", "şarj aleti"])
        self.assertEqual(dropped, ["Nikon Z9"])

    def test_the_llm_fills_what_the_rules_cannot_read(self) -> None:
        raw = "Zed 6 mark two w/ FTZ, battery? yes. charger? nah"
        items = [
            {"text": "Zed 6 mark two", "kind": "body", "included": True, "name": "Nikon Z6 II"},
            {"text": "FTZ", "kind": "adapter", "included": True},
            {"text": "battery", "kind": "battery", "included": True},
            {"text": "charger", "kind": "charger", "included": False},
        ]
        parsed, _calls = self._read(raw, _answer(items), GEMINI_API_KEY="k")
        self.assertEqual(self._offers(parsed), [["nikon-ftz", []], ["nikon-z6-ii", ["battery"]]])
        self.assertEqual(parsed["excluded"], ["charger"])
        self.assertEqual(parsed["unresolved"], [])
        self.assertEqual(
            parsed["llm_notes"]["read_as"],
            [{"text": "Zed 6 mark two", "name": "Nikon Z6 II", "product_id": "nikon-z6-ii"}],
        )
        report = evaluate(self.store, kit_from_parsed([parsed]))
        self.assertEqual(report["listings"][0]["llm_notes"]["read_as"][0]["product_name"], "Nikon Z6 II")

    def test_a_listing_in_turkish(self) -> None:
        raw = "Sony a7 III gövde, pil var, şarj aleti yok"
        items = [
            {"text": "Sony a7 III", "kind": "body", "included": True, "name": "Sony a7 III"},
            {"text": "pil", "kind": "battery", "included": True},
            {"text": "şarj aleti", "kind": "charger", "included": False},
        ]
        parsed, _calls = self._read(raw, _answer(items), GEMINI_API_KEY="k")
        self.assertEqual(self._offers(parsed), [["sony-a7-iii", ["battery"]]])
        self.assertEqual(parsed["excluded"], ["charger"])

    def test_the_llm_cannot_remove_what_the_rules_found(self) -> None:
        # The model forgets the card and the lens; the rules parser keeps them.
        raw = "Sony a7 III body with Sony FE 28-70mm f/3.5-5.6 OSS, battery and charger, 64GB SD card"
        items = [{"text": "Sony a7 III", "kind": "body", "included": True}]
        parsed, _calls = self._read(raw, _answer(items), GEMINI_API_KEY="k")
        rules = parse_listing("P1", raw, self.vocab)
        self.assertEqual(self._offers(parsed), [[o["product_id"], o["includes"]] for o in rules["offers"]])

    def test_a_disagreement_asks_the_seller(self) -> None:
        raw = "Canon EOS R6 body, battery included"
        items = [
            {"text": "Canon EOS R6", "kind": "body", "included": True},
            {"text": "battery", "kind": "battery", "included": False},
        ]
        parsed, _calls = self._read(raw, _answer(items), GEMINI_API_KEY="k")
        self.assertEqual(self._offers(parsed), [["canon-eos-r6", []]])
        self.assertEqual([(u["kind_hint"], u["reason"]) for u in parsed["unresolved"]], [("battery", "unclear")])
        report = evaluate(self.store, kit_from_parsed([parsed]))
        status = {row["requirement"]: row["status"] for row in report["bodies"][0]["requirements"]}
        self.assertEqual(status["battery"], "UNKNOWN")

    def test_a_body_name_that_is_not_in_the_catalog_is_a_conflict(self) -> None:
        items = [{"text": "EOS R5 C", "kind": "body", "included": True, "name": "Canon EOS R5 C"}]
        parsed, _calls = self._read("EOS R5 C body, mint", _answer(items), GEMINI_API_KEY="k")
        self.assertEqual(parsed["offers"], [])
        self.assertEqual(
            [(u["text"], u["reason"]) for u in parsed["unresolved"]], [("Canon EOS R5 C", "unknown_variant")]
        )
        self.assertIn("canon-eos-r5", parsed["unresolved"][0]["suggestions"])
        shortened = [{"text": "EOS R5", "kind": "body", "included": True, "name": "Canon EOS R5"}]
        parsed, _calls = self._read("EOS R5 C body, mint", _answer(shortened), GEMINI_API_KEY="k")
        self.assertEqual(parsed["offers"], [])
        self.assertEqual(parsed["unresolved"][0]["reason"], "unknown_variant")
        reworded = [{"text": "A7III", "kind": "body", "included": True, "name": "Sony A7 III (ILCE-7M3)"}]
        parsed, _calls = self._read("Sony A7III body", _answer(reworded), GEMINI_API_KEY="k")
        self.assertEqual(self._offers(parsed), [["sony-a7-iii", []]])

    def test_an_unclear_item_asks_the_seller(self) -> None:
        raw = "Nikon Z6 body, battery has seen better days"
        items = [
            {"text": "Nikon Z6", "kind": "body", "included": True},
            {"text": "battery", "kind": "battery", "included": True, "unclear": True},
        ]
        parsed, _calls = self._read(raw, _answer(items), GEMINI_API_KEY="k")
        self.assertEqual([(u["kind_hint"], u["reason"]) for u in parsed["unresolved"]], [("battery", "unclear")])

    def test_a_shortened_model_name_cannot_hide_an_unknown_variant(self) -> None:
        for listing, shortened, kind in (
            ("Nikon Z5 IIC", "Nikon Z5 II", "body"),
            ("Nikon Nikkor Z 24-70mm f/2.8 S II", "Nikon Nikkor Z 24-70mm f/2.8 S", "lens"),
            ("Fujifilm XF 23mm F/2.8 R WR", "Fujifilm XF 23mm f/2", "lens"),
        ):
            for text in (listing, shortened):
                with self.subTest(listing=listing, text=text):
                    items = [{"text": text, "kind": kind, "included": True, "name": shortened}]
                    parsed, _calls = self._read(listing, _answer(items), GEMINI_API_KEY="k")
                    self.assertEqual(parsed["offers"], [])
                    self.assertEqual([(u["kind_hint"], u["reason"]) for u in parsed["unresolved"]],
                                     [(kind, "unknown_variant")])

    def test_combine_table(self) -> None:
        table = {
            (IN, IN): IN, (NONE, OUT): OUT, (IN, NONE): IN, (IN, OUT): UNCLEAR, (OUT, IN): UNCLEAR,
            (OUT, UNCLEAR): OUT, (UNCLEAR, OUT): OUT, (UNCLEAR, IN): IN, (IN, UNCLEAR): UNCLEAR,
            (NONE, NONE): NONE,
        }
        for (rules, llm), expected in table.items():
            with self.subTest(rules=rules, llm=llm):
                self.assertEqual(combine(rules, llm), expected)


if __name__ == "__main__":
    unittest.main()
