"""LLM extraction, with the HTTP call stubbed. These tests open no sockets."""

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
    "You extract camera-gear mentions from one used-marketplace listing. "
    "Return ONLY a JSON object: "
    '{"items": [{"text": string, "kind": "body"|"lens"|"adapter"|"battery"|"charger"|"memory_card"|"other", "included": boolean}]}. '
    "Copy each product's words exactly as written in the listing (brand, model, focal length, aperture). "
    "Set included=false when the listing says the item is NOT included (for example 'no charger'). "
    "Only extract: do not assess compatibility, list only items the listing mentions, and keep model numbers exactly as written without filling in missing ones."
)
_LISTING = "Canon EOS R6 body, battery and charger included, $1,100"
_ITEMS = {
    "items": [
        {"text": "Canon EOS R6", "kind": "body", "included": True},
        {"text": "battery", "kind": "battery", "included": True},
        {"text": "charger", "kind": "charger", "included": True},
    ]
}
_BLANK_LLM = {
    "ANTHROPIC_API_KEY": "",
    "OPENAI_API_KEY": "",
    "KITWISE_ANTHROPIC_MODEL": "",
    "KITWISE_OPENAI_MODEL": "",
}


class _Response:
    """A urlopen result that never touches the network."""

    def __init__(self, payload: object) -> None:
        if isinstance(payload, bytes):
            self._body = payload
        elif isinstance(payload, str):
            self._body = payload.encode("utf-8")
        else:
            self._body = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_Response":
        return self

    def __exit__(self, *_exc: object) -> bool:
        return False


def _headers(request: urllib.request.Request) -> dict[str, str]:
    return {name.lower(): value for name, value in request.header_items()}


def _anthropic_body(text: str) -> dict:
    midpoint = max(1, len(text) // 2)
    return {
        "content": [
            {"type": "text", "text": text[:midpoint]},
            {"type": "thinking", "thinking": "ignored"},
            {"type": "text", "text": text[midpoint:]},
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
        self.sockets: list[object] = []

        def blocked(*args: object, **kwargs: object) -> None:
            self.sockets.append((args, kwargs))
            raise AssertionError("network")

        patch = mock.patch("socket.create_connection", side_effect=blocked)
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(self._assert_no_socket)

    def _assert_no_socket(self) -> None:
        self.assertEqual(self.sockets, [])

    def _fallback(self, parsed: dict, listing_id: str, raw_text: str, label: str) -> None:
        expected = parse_listing(listing_id, raw_text, self.vocab)
        self.assertEqual(parsed["parser"], "rules (fallback: " + label + ")")
        expected["parser"] = parsed["parser"]
        self.assertEqual(parsed, expected)

    def _stub(self, payload: object) -> tuple[list[tuple[object, object]], object]:
        calls: list[tuple[object, object]] = []

        def urlopen(request: object, timeout: object = None) -> _Response:
            calls.append((request, timeout))
            if isinstance(payload, Exception):
                raise payload
            return _Response(payload)

        return calls, urlopen

    def test_system_prompt_is_the_spec_text(self) -> None:
        self.assertEqual(SYSTEM_PROMPT, _SYSTEM_PROMPT)
        self.assertNotIn("\n", SYSTEM_PROMPT)

    def test_anthropic_success_requests_the_default_model(self) -> None:
        text = json.dumps(_ITEMS)
        calls, urlopen = self._stub(_anthropic_body(text))
        env = dict(_BLANK_LLM)
        env["ANTHROPIC_API_KEY"] = "test-key"
        with mock.patch.dict(os.environ, env), mock.patch("urllib.request.urlopen", urlopen):
            parsed = parse_listing_llm("P1", _LISTING, self.vocab, "anthropic")
        self.assertEqual(len(calls), 1)
        request, timeout = calls[0]
        self.assertIsInstance(request, urllib.request.Request)
        self.assertEqual(timeout, 30)
        self.assertEqual(request.full_url, "https://api.anthropic.com/v1/messages")
        self.assertEqual(request.get_method(), "POST")
        headers = _headers(request)
        self.assertEqual(headers["x-api-key"], "test-key")
        self.assertEqual(headers["anthropic-version"], "2023-06-01")
        self.assertEqual(headers["content-type"], "application/json")
        body = json.loads(request.data.decode("utf-8"))
        self.assertEqual(body["model"], "claude-opus-5-5")
        self.assertEqual(body["max_tokens"], 1024)
        self.assertEqual(body["system"], SYSTEM_PROMPT)
        self.assertEqual(body["messages"], [{"role": "user", "content": _LISTING}])
        expected = parse_listing("P1", _LISTING, self.vocab)
        self.assertEqual(parsed["parser"], "anthropic:claude-opus-5-5")
        self.assertEqual(parsed["price_usd"], expected["price_usd"])
        self.assertEqual(parsed["offers"], expected["offers"])
        self.assertEqual(parsed["offers"][0]["product_id"], "canon-eos-r6")
        self.assertEqual(parsed["excluded"], expected["excluded"])
        self.assertEqual(parsed["unresolved"], expected["unresolved"])

    def test_code_fence_is_stripped_and_resolved(self) -> None:
        fenced = "```json\n" + json.dumps({"items": [{"text": "Canon EOS R6", "kind": "body"}]}) + "\n```\n"
        bare = "```\n" + json.dumps(_ITEMS) + "\n```"
        self.assertEqual(
            validate_items(fenced),
            [{"text": "Canon EOS R6", "kind": "body", "included": True}],
        )
        self.assertEqual(validate_items(bare)[0]["text"], "Canon EOS R6")
        calls, urlopen = self._stub(_anthropic_body(fenced))
        env = dict(_BLANK_LLM)
        env["ANTHROPIC_API_KEY"] = "test-key"
        with mock.patch.dict(os.environ, env), mock.patch("urllib.request.urlopen", urlopen):
            parsed = parse_listing_llm("P1", _LISTING, self.vocab, "anthropic")
        self.assertEqual(parsed["parser"], "anthropic:claude-opus-5-5")
        self.assertEqual(parsed["offers"][0]["product_id"], "canon-eos-r6")
        self.assertEqual(len(calls), 1)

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

    def test_schema_error_falls_back(self) -> None:
        bad = json.dumps({"items": [{"text": "tripod", "kind": "stand", "included": True}]})
        _calls, urlopen = self._stub(_anthropic_body(bad))
        env = dict(_BLANK_LLM)
        env["ANTHROPIC_API_KEY"] = "test-key"
        with mock.patch.dict(os.environ, env), mock.patch("urllib.request.urlopen", urlopen):
            parsed = parse_listing_llm("P1", _LISTING, self.vocab, "anthropic")
        self._fallback(parsed, "P1", _LISTING, "anthropic failed: ValueError")

    def test_missing_key_falls_back_without_a_request(self) -> None:
        def explode(*_args: object, **_kwargs: object) -> None:
            raise AssertionError("network")

        with mock.patch.dict(os.environ, _BLANK_LLM), mock.patch("urllib.request.urlopen", explode):
            parsed = parse_listing_llm("P1", _LISTING, self.vocab, "anthropic")
        self._fallback(parsed, "P1", _LISTING, "anthropic unavailable")

    def test_timeout_and_http_and_bad_json_fall_back(self) -> None:
        env = dict(_BLANK_LLM)
        env["ANTHROPIC_API_KEY"] = "test-key"
        cases = [
            (socket.timeout("timed out"), "anthropic failed: " + socket.timeout.__name__),
            (
                urllib.error.HTTPError(
                    "https://api.anthropic.com/v1/messages",
                    503,
                    "unavailable",
                    http.client.HTTPMessage(),
                    io.BytesIO(b"no"),
                ),
                "anthropic failed: HTTPError",
            ),
            (_anthropic_body("not json"), "anthropic failed: JSONDecodeError"),
            (b"not json", "anthropic failed: JSONDecodeError"),
        ]
        for payload, label in cases:
            with self.subTest(label=label):
                _calls, urlopen = self._stub(payload)
                with mock.patch.dict(os.environ, env), mock.patch("urllib.request.urlopen", urlopen):
                    parsed = parse_listing_llm("P1", _LISTING, self.vocab, "anthropic")
                self._fallback(parsed, "P1", _LISTING, label)

    def test_openai_without_a_model_is_unavailable(self) -> None:
        def explode(*_args: object, **_kwargs: object) -> None:
            raise AssertionError("network")

        env = dict(_BLANK_LLM)
        env["OPENAI_API_KEY"] = "present"
        with mock.patch.dict(os.environ, env), mock.patch("urllib.request.urlopen", explode):
            info = available_providers()["openai"]
            parsed = parse_listing_llm("P1", _LISTING, self.vocab, "openai")
        self.assertFalse(info["available"])
        self.assertEqual(info["reason"], "set KITWISE_OPENAI_MODEL")
        self.assertIn("KITWISE_OPENAI_MODEL", info["reason"])
        self._fallback(parsed, "P1", _LISTING, "openai unavailable")

    def test_openai_request_uses_the_required_model(self) -> None:
        calls, urlopen = self._stub({"choices": [{"message": {"content": json.dumps({"items": []})}}]})
        env = dict(_BLANK_LLM)
        env["OPENAI_API_KEY"] = "test-key"
        env["KITWISE_OPENAI_MODEL"] = "gpt-demo"
        with mock.patch.dict(os.environ, env), mock.patch("urllib.request.urlopen", urlopen):
            parsed = parse_listing_llm("P1", "Lens cap $20", self.vocab, "openai")
        request, timeout = calls[0]
        self.assertEqual(timeout, 30)
        self.assertEqual(request.full_url, "https://api.openai.com/v1/chat/completions")
        self.assertEqual(request.get_method(), "POST")
        headers = _headers(request)
        self.assertEqual(headers["authorization"], "Bearer test-key")
        self.assertEqual(headers["content-type"], "application/json")
        body = json.loads(request.data.decode("utf-8"))
        self.assertEqual(body["model"], "gpt-demo")
        self.assertEqual(body["response_format"], {"type": "json_object"})
        self.assertEqual(body["messages"][0], {"role": "system", "content": SYSTEM_PROMPT})
        self.assertEqual(body["messages"][1], {"role": "user", "content": "Lens cap $20"})
        self.assertEqual(parsed["parser"], "openai:gpt-demo")
        self.assertEqual(parsed["price_usd"], 20.0)
        self.assertEqual(parsed["offers"], [])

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
