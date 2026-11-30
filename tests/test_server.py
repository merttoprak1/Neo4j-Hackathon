"""HTTP API routes and error codes. Calls ``handle`` directly."""

from __future__ import annotations

import http.client
import io
import json
import os
import re
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

from http.server import HTTPServer, ThreadingHTTPServer

import kitwise.server as server_module
from kitwise.server import LINK_ONLY_RE, KitwiseHTTPServer, handle, serve
from kitwise.store import Store

ROOT = Path(__file__).resolve().parents[1]
_LINK_ONLY = (
    "Paste the listing's text (title and description), not its link — KITWISE works offline."
)


def _seed_texts(*listing_ids: str) -> list[str]:
    payload = json.loads((ROOT / "data" / "seed" / "listings.json").read_text(encoding="utf-8"))
    by_id = {row["id"]: row["raw_text"] for row in payload["listings"]}
    return [by_id[listing_id] for listing_id in listing_ids]


class _Unused:
    """A store that fails the test if a rejected request touches it."""

    path = "data/kitwise.rl"

    def stats(self) -> dict:
        raise AssertionError("store used")

    def run(self, *_args: object, **_kwargs: object) -> list:
        raise AssertionError("store used")

    def fingerprint(self) -> str:
        raise AssertionError("store used")

    def relate_version(self) -> str:
        raise AssertionError("store used")


class _Boom:
    path = "data/kitwise.rl"

    def stats(self) -> dict:
        raise RuntimeError("boom")

    @staticmethod
    def relate_version() -> str:
        return "1.2.0"


class _Connection:
    def __init__(self, raw: bytes) -> None:
        self.inbound = io.BytesIO(raw)
        self.outbound = io.BytesIO()

    def settimeout(self, seconds: float) -> None:
        self.timeout = seconds

    def makefile(self, mode: str = "r", buffering: int = -1, *_args: object, **_kwargs: object) -> io.BytesIO:
        if "w" in mode:
            return self.outbound
        return self.inbound

    def sendall(self, data: bytes) -> None:
        self.outbound.write(data)

    def close(self) -> None:
        return None


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.store = Store()
        cls.kit_b_texts = _seed_texts("L04", "L05", "L06")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.store.close()

    def _call(
        self,
        method: str,
        path: str,
        body: bytes = b"",
        store: object | None = None,
    ) -> tuple[int, str, object]:
        status, content_type, raw = handle(self.store if store is None else store, method, path, body)
        self.assertNotIn(b"Traceback", raw)
        if content_type.startswith("application/json"):
            return status, content_type, json.loads(raw.decode("utf-8"))
        return status, content_type, raw

    def _post(self, payload: object, store: object | None = None, path: str = "/api/evaluate") -> tuple[int, dict]:
        status, content_type, body = self._call(
            "POST",
            path,
            json.dumps(payload).encode("utf-8"),
            store,
        )
        self.assertTrue(content_type.startswith("application/json"))
        self.assertIsInstance(body, dict)
        return status, body

    def test_link_only_pattern_is_exact(self) -> None:
        self.assertEqual(LINK_ONLY_RE.pattern, r"^\s*(?:(?:https?://|www\.)\S+\s*)+$")
        self.assertTrue(LINK_ONLY_RE.flags & re.IGNORECASE)

    def test_posted_kit_b_listings(self) -> None:
        status, body = self._post({"listings": self.kit_b_texts})
        self.assertEqual(status, 200)
        self.assertEqual([row["id"] for row in body["parsed"]], ["P1", "P2", "P3"])
        self.assertEqual(body["report"]["verdict"], "NEEDS_PARTS")
        self.assertEqual(body["report"]["cost"]["estimated_total_usd"], 1367.0)

    def test_posted_text_is_split_and_listings_are_not(self) -> None:
        pasted = "\n---\n".join(self.kit_b_texts)
        status, body = self._post({"text": pasted, "parser": "rules"})
        self.assertEqual(status, 200)
        self.assertEqual([row["id"] for row in body["parsed"]], ["P1", "P2", "P3"])
        self.assertEqual(body["report"]["verdict"], "NEEDS_PARTS")

        status, body = self._post({"listings": [pasted]})
        self.assertEqual(status, 200)
        self.assertEqual([row["id"] for row in body["parsed"]], ["P1"])

    def test_gemini_without_a_key_falls_back_without_a_request(self) -> None:
        rules_status, rules_body = self._post({"listings": self.kit_b_texts, "parser": "rules"})
        self.assertEqual(rules_status, 200)
        blank = {"GEMINI_API_KEY": "", "GOOGLE_API_KEY": "", "KITWISE_GEMINI_MODEL": ""}
        with mock.patch.dict(os.environ, blank), mock.patch("urllib.request.urlopen") as urlopen:
            status, body = self._post({"listings": self.kit_b_texts, "parser": "gemini"})
        self.assertEqual(status, 200)
        self.assertEqual(body["report"]["verdict"], "NEEDS_PARTS")
        self.assertEqual(body["report"]["verdict"], rules_body["report"]["verdict"])
        self.assertEqual(len(body["parsed"]), len(rules_body["parsed"]))
        for left, right in zip(rules_body["parsed"], body["parsed"]):
            self.assertTrue(right["parser"].startswith("rules (fallback: gemini unavailable)"))
            right["parser"] = left["parser"]
            self.assertEqual(left, right)
        urlopen.assert_not_called()

    def test_removed_readers_are_bad_parsers(self) -> None:
        for name in ("anthropic", "openai", "ollama"):
            with self.subTest(parser=name):
                status, body = self._post({"listings": self.kit_b_texts, "parser": name})
                self.assertEqual(status, 400)
                self.assertEqual(body["error"]["code"], "bad_parser")

    def test_example_file_is_ready(self) -> None:
        text = (ROOT / "examples" / "listings.txt").read_text(encoding="utf-8")
        status, body = self._post({"text": text, "parser": "rules"})
        self.assertEqual(status, 200)
        self.assertEqual(body["report"]["verdict"], "READY")

    def test_link_only_listings(self) -> None:
        samples = [
            "https://www.ebay.com/itm/1234567890",
            "www.facebook.com/marketplace/item/123",
            "https://www.ebay.com/itm/1\nhttps://www.ebay.com/itm/2",
        ]
        for text in samples:
            status, body = self._post({"listings": [text]}, store=_Unused())
            self.assertEqual(status, 400, text)
            self.assertEqual(body["error"]["code"], "link_only")
            self.assertEqual(body["error"]["message"], _LINK_ONLY + " Listing 1.")

        status, body = self._post(
            {"listings": [self.kit_b_texts[0], "https://www.ebay.com/itm/123"]},
            store=_Unused(),
        )
        self.assertEqual(status, 400)
        self.assertEqual(body["error"]["code"], "link_only")
        self.assertIn("Listing 2.", body["error"]["message"])

        status, body = self._post(
            {"text": self.kit_b_texts[0] + "\n---\nhttps://www.ebay.com/itm/9"},
            store=_Unused(),
        )
        self.assertEqual(status, 400)
        self.assertEqual(body["error"]["code"], "link_only")
        self.assertIn("Listing 2.", body["error"]["message"])

        status, body = self._post({"listings": ["Canon EOS R6 body https://ebay.com/itm/1"]})
        self.assertEqual(status, 200)
        self.assertEqual(body["parsed"][0]["id"], "P1")

    def test_missing_text_cases(self) -> None:
        cases = [
            {},
            {"parser": "rules"},
            {"listings": ["one"], "text": "two"},
            {"listings": []},
            {"listings": [""]},
            {"listings": [1]},
            {"listings": None},
            {"text": ""},
            {"text": "   \n---\n  "},
            {"text": None},
        ]
        for payload in cases:
            status, body = self._post(payload, store=_Unused())
            self.assertEqual(status, 400, payload)
            self.assertEqual(body["error"]["code"], "missing_text")

    def test_bad_json_and_bad_parser(self) -> None:
        status, content_type, body = self._call("POST", "/api/evaluate", b"{", store=_Unused())
        self.assertEqual(status, 400)
        self.assertTrue(content_type.startswith("application/json"))
        self.assertEqual(body["error"]["code"], "bad_json")

        status, _content_type, body = self._call("POST", "/api/evaluate", b"[1]", store=_Unused())
        self.assertEqual(status, 400)
        self.assertEqual(body["error"]["code"], "bad_json")

        status, body = self._post({"listings": self.kit_b_texts, "parser": "llm"}, store=_Unused())
        self.assertEqual(status, 400)
        self.assertEqual(body["error"]["code"], "bad_parser")

        status, body = self._post({"listings": ["Canon body"], "parser": None}, store=_Unused())
        self.assertEqual(status, 400)
        self.assertEqual(body["error"]["code"], "bad_parser")

    def test_size_limits(self) -> None:
        status, body = self._post({"listings": ["x"] * 21}, store=_Unused())
        self.assertEqual(status, 413)
        self.assertEqual(body["error"]["code"], "too_many_listings")

        status, body = self._post({"listings": ["x"] * 20})
        self.assertEqual(status, 200)
        self.assertEqual(len(body["parsed"]), 20)

        status, _content_type, body = self._call(
            "POST", "/api/evaluate", b"{" * (_MAX_BODY + 1), store=_Unused()
        )
        self.assertEqual(status, 413)
        self.assertEqual(body["error"]["code"], "too_large")

        status, _content_type, body = self._call(
            "POST", "/api/evaluate", b"{" * _MAX_BODY, store=_Unused()
        )
        self.assertEqual(status, 400)
        self.assertEqual(body["error"]["code"], "bad_json")

        status, body = self._post({"listings": ["a" * 5001]}, store=_Unused())
        self.assertEqual(status, 413)
        self.assertEqual(body["error"]["code"], "too_large")

        status, body = self._post({"listings": ["a" * 5000]})
        self.assertEqual(status, 200)

        status, body = self._post({"listings": ["a" * 4001] * 5}, store=_Unused())
        self.assertEqual(status, 413)
        self.assertEqual(body["error"]["code"], "too_large")

        status, body = self._post({"listings": ["b" * 5000] * 4})
        self.assertEqual(status, 200)

    def test_query_string_is_ignored(self) -> None:
        status, _content_type, body = self._call("GET", "/api/health?ignored=1")
        self.assertEqual(status, 200)
        self.assertEqual(body["nodes"], 1743)
        self.assertEqual(body["relationships"], 2673)

    def test_health_stats_parsers_and_kits(self) -> None:
        status, content_type, body = self._call("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(content_type.startswith("application/json"))
        self.assertEqual(body["ok"], True)
        self.assertEqual(body["store"], "data/kitwise.rl")
        self.assertEqual(body["relate_version"], "1.2.0")
        self.assertEqual(body["nodes"], 1743)
        self.assertEqual(body["relationships"], 2673)

        status, _content_type, stats = self._call("GET", "/api/stats")
        self.assertEqual(status, 200)
        self.assertEqual(stats["nodes"], 1743)
        self.assertEqual(stats["relationships"], 2673)
        self.assertEqual(stats["fingerprint"], self.store.fingerprint())
        self.assertIn("Body", stats["labels"])

        status, _content_type, kits = self._call("GET", "/api/kits")
        self.assertEqual(status, 200)
        self.assertIn("kit-c", [row["kit_id"] for row in kits])

        with mock.patch.dict(os.environ, {}, clear=True):
            status, _content_type, parsers = self._call("GET", "/api/parsers")
        self.assertEqual(status, 200)
        self.assertEqual(
            parsers,
            {
                "rules": {"available": True, "reason": "offline, deterministic"},
                "gemini": {"available": False, "reason": "set GEMINI_API_KEY"},
            },
        )

        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "  ", "ANTHROPIC_API_KEY": "present"}, clear=True):
            status, _content_type, parsers = self._call("GET", "/api/parsers")
        self.assertEqual(parsers["gemini"]["reason"], "set GEMINI_API_KEY")
        self.assertNotIn("anthropic", parsers)

        with mock.patch.dict(os.environ, {"GOOGLE_API_KEY": "present"}, clear=True):
            status, _content_type, parsers = self._call("GET", "/api/parsers")
        self.assertEqual(status, 200)
        self.assertEqual(parsers["gemini"], {"available": True, "reason": ""})

    def test_kit_evaluate_and_unknown_kit(self) -> None:
        status, _content_type, body = self._call("GET", "/api/kits/kit-c/evaluate")
        self.assertEqual(status, 200)
        self.assertEqual(body["verdict"], "NEEDS_PARTS")
        self.assertEqual(
            [fix["product_id"] for fix in body["fixes"]],
            ["nikon-en-el15", "generic-xqd"],
        )

        status, _content_type, body = self._call("GET", "/api/kits/kit-b/evaluate")
        self.assertEqual(status, 200)
        self.assertEqual(body["verdict"], "NEEDS_PARTS")
        self.assertEqual(body["cost"]["estimated_total_usd"], 1367.0)

        status, _content_type, body = self._call("GET", "/api/kits/nope/evaluate")
        self.assertEqual(status, 404)
        self.assertEqual(body["error"]["code"], "unknown_kit")

        status, _content_type, body = self._call("GET", "/api/kits/" + ("a" * 40) + "/evaluate")
        self.assertEqual(status, 404)
        self.assertEqual(body["error"]["code"], "unknown_kit")

        status, _content_type, body = self._call("GET", "/api/kits/" + ("a" * 41) + "/evaluate")
        self.assertEqual(status, 404)
        self.assertEqual(body["error"]["code"], "not_found")

        status, _content_type, body = self._call("GET", "/api/kits/Nope/evaluate")
        self.assertEqual(status, 404)
        self.assertEqual(body["error"]["code"], "not_found")

    def test_demo_seller_confirmation_updates_verdict_cost_and_graph(self) -> None:
        path = "/api/kits/kit-d/evaluate"
        status, _, baseline = self._call("GET", path)
        self.assertEqual(status, 200)
        self.assertEqual(baseline["verdict"], "UNKNOWN")
        mention = baseline["unknowns"][0]
        for product, verdict, total, avoidable in (
            ("sigma-30-f14-dcdn-x", "READY", 810.0, 0.0),
            ("sigma-30-f14-dcdn-e", "NEEDS_PARTS", 960.0, 210.0),
        ):
            with self.subTest(product=product):
                choice = {"mention_id": mention["id"], "text": mention["text"], "product_id": product}
                status, report = self._post({"confirmations": [choice]}, path=path)
                self.assertEqual(status, 200, report)
                self.assertEqual(report["verdict"], verdict)
                self.assertEqual(report["cost"]["estimated_total_usd"], total)
                self.assertEqual(report["cost"]["avoidable_spend_usd"], avoidable)
                self.assertEqual(report["confirmations"][0]["product_id"], product)
                self.assertEqual(report["unknowns"], [])
                self.assertIn("Lens:" + product, {node["key"] for node in report["graph"]["nodes"]})
        status, undone = self._post({"confirmations": []}, path=path)
        self.assertEqual(status, 200)
        self.assertEqual(undone, baseline)

    def test_pasted_seller_confirmation_keeps_the_original_reading(self) -> None:
        texts = _seed_texts("L09", "L10")
        status, baseline = self._post({"listings": texts})
        self.assertEqual(status, 200)
        mention = baseline["report"]["unknowns"][0]
        choice = {
            "mention_id": mention["id"],
            "text": mention["text"],
            "product_id": "sigma-30-f14-dcdn-x",
        }
        status, body = self._post({"listings": texts, "confirmations": [choice]})
        self.assertEqual(status, 200, body)
        self.assertEqual(body["parsed"], baseline["parsed"])
        self.assertEqual(body["report"]["verdict"], "READY")
        self.assertEqual(body["report"]["confirmations"][0]["listing_id"], "P2")

    def test_seller_confirmation_rejects_invalid_or_stale_choices(self) -> None:
        path = "/api/kits/kit-d/evaluate"
        choice = {
            "mention_id": "L10-U1",
            "text": "sigma 30mm f1.4 dc dn",
            "product_id": "sigma-30-f14-dcdn-x",
        }
        for choices, code, error in (
            (None, 400, "bad_confirmations"),
            ([{"mention_id": "L10-U1"}], 400, "bad_confirmations"),
            ([choice, choice], 400, "bad_confirmations"),
            ([dict(choice, mention_id="L11-U1")], 409, "confirmation_conflict"),
            ([dict(choice, text="another lens")], 409, "confirmation_conflict"),
            ([dict(choice, product_id="canon-ef-50-f18-stm")], 409, "confirmation_conflict"),
        ):
            with self.subTest(choices=choices):
                status, body = self._post({"confirmations": choices}, path=path)
                self.assertEqual(status, code)
                self.assertEqual(body["error"]["code"], error)

    def test_offers_distinguish_the_camera_from_its_box_or_condition(self) -> None:
        accessories = ["Canon RF 50mm f/1.8 STM $140", "SanDisk Extreme PRO 128GB SDXC $20",
                       "Canon LP-E6NH $30", "Canon LC-E6 $25"]
        for text, verdict in (
            ("Original box only for Canon EOS R6. No camera included. $20", "NO_BODY"),
            ("SmallRig cage for Canon EOS R6, $60", "NO_BODY"),
            ("Canon EOS R6 original box only $20", "NO_BODY"),
            ("Canon EOS R6 body, does not power on. For parts only. $100", "UNKNOWN"),
            ("Canon EOS R6 with battery, charger and SD card included. For parts only.", "UNKNOWN"),
            ("Canon EOS R6 body with original box. Broken charger included.", "READY"),
            ("Canon EOS R6. No camera strap or body cap included.", "READY"),
            ("Selling my Canon EOS R6 with a cage for Canon EOS R6. Asking $600.", "READY"),
            ("Asking $600 for Canon EOS R6 body. Paid $1,800 new.", "READY"),
        ):
            with self.subTest(text=text):
                status, payload = self._post({"listings": [text] + accessories})
                report = payload["report"]
                self.assertEqual((status, report["verdict"]), (200, verdict))
                if verdict == "UNKNOWN":
                    self.assertIn("body_condition", [u["reason"] for u in report["unknowns"]])
                if text.startswith("Asking"):
                    self.assertEqual(report["cost"]["listed_total_usd"], 815)

    def test_unknown_charging_has_a_question_on_the_body_listing(self) -> None:
        for body in ("Canon EOS R1", "Canon EOS R10", "Canon EOS R3", "Canon EOS RP", "Fujifilm X-H1"):
            with self.subTest(body=body):
                status, payload = self._post({"listings": ["A tripod", body]})
                self.assertEqual(status, 200)
                question = next(u for u in payload["report"]["unknowns"] if u["reason"] == "usb_charging_unknown")
                self.assertEqual(question["listing_id"], "P2")
                self.assertIn("compatible battery charger", question["ask_seller"])
        _, payload = self._post({"listings": ["Canon EOS RP with LP-E17", "Canon RF 50mm f/1.8 STM",
                                             "SanDisk Extreme PRO 128GB SDXC"]})
        self.assertEqual(payload["report"]["verdict"], "UNKNOWN")
        self.assertIn("1 item needs an answer", payload["report"]["headline"])

    def test_batch_timeout_keeps_remaining_listings_in_the_report(self) -> None:
        vocab = server_module.Vocabulary.from_store(self.store)

        def first(listing_id, text, vocab, parser):
            return dict(server_module.parse_listing(listing_id, text, vocab), parser="gemini:test")

        with mock.patch.object(server_module.time, "monotonic", side_effect=[0, 0, 60]), mock.patch.object(
            server_module, "parse_listing_llm", side_effect=first
        ) as reader:
            parsed = server_module._read_gemini_batch(["Canon EOS R6", "Canon EOS RP"], vocab)
        self.assertEqual(reader.call_count, 1)
        self.assertEqual([r["parser"] for r in parsed], ["gemini:test", "rules (fallback: gemini batch timeout)"])
        self.assertEqual(parsed[1]["offers"][0]["product_id"], "canon-eos-rp")

    def test_slow_gemini_does_not_hold_up_other_requests(self) -> None:
        entered = threading.Event()
        release = threading.Event()

        def read_batch(texts, vocab):
            entered.set()
            if not release.wait(5):
                raise TimeoutError("Second request did not complete")
            return [server_module.parse_listing("P1", texts[0], vocab)]

        class Bound(server_module.Handler):
            store = self.store

        with KitwiseHTTPServer(("127.0.0.1", 0), Bound) as httpd:
            def request(path, parser=None):
                conn = http.client.HTTPConnection(*httpd.server_address, timeout=5)
                try:
                    if parser is None:
                        conn.request("GET", path)
                    else:
                        conn.request("POST", path, json.dumps({"text": "Canon EOS R6", "parser": parser}))
                    response = conn.getresponse()
                    self.assertEqual(response.status, 200)
                    return json.loads(response.read())
                finally:
                    conn.close()

            def other_requests():
                try:
                    self.assertTrue(entered.wait(5))
                    self.assertTrue(request("/api/health")["ok"])
                    self.assertEqual(request("/api/evaluate", "rules")["parsed"][0]["parser"], "rules")
                    busy = request("/api/evaluate", "gemini")
                    self.assertEqual(busy["parsed"][0]["parser"], "rules (fallback: gemini busy)")
                finally:
                    release.set()

            with mock.patch.object(server_module, "_read_gemini_batch", side_effect=read_batch), ThreadPoolExecutor(2) as clients:
                slow = clients.submit(request, "/api/evaluate", "gemini")
                others = clients.submit(other_requests)
                deadline = time.monotonic() + 8
                while not slow.done() and time.monotonic() < deadline:
                    httpd.handle_request()
                others.result(timeout=5)
                self.assertEqual(slow.result(timeout=5)["report"]["bodies"][0]["body_id"], "canon-eos-r6")

    def test_missing_pages_and_unknown_paths(self) -> None:
        for path in ("/", "/index.html", "/static/app.js", "/static/graph.js", "/static/styles.css"):
            status, content_type, body = self._call("GET", path)
            self.assertEqual(status, 200, path)
            self.assertNotIn("error", body if isinstance(body, dict) else {})
            self.assertTrue(content_type)

        status, _content_type, body = self._call("GET", "/static/secret.js")
        self.assertEqual(status, 404)
        self.assertEqual(body["error"]["code"], "not_found")

        status, _content_type, body = self._call("POST", "/static/secret.js", b"{}")
        self.assertEqual(status, 404)
        self.assertEqual(body["error"]["code"], "not_found")

        status, _content_type, body = self._call("GET", "/nope")
        self.assertEqual(status, 404)
        self.assertEqual(body["error"]["code"], "not_found")

    def test_whitelisted_file_is_served_when_present(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            page = root / "index.html"
            page.write_text("<p>offline</p>", encoding="utf-8")
            script = root / "app.js"
            script.write_text("var kitwise = 1;\n", encoding="utf-8")
            pages = {
                "/": (page, "text/html; charset=utf-8"),
                "/index.html": (page, "text/html; charset=utf-8"),
                "/static/app.js": (script, "text/javascript; charset=utf-8"),
                "/static/graph.js": (root / "missing.js", "text/javascript; charset=utf-8"),
                "/static/styles.css": (root / "missing.css", "text/css; charset=utf-8"),
            }
            with mock.patch.dict(server_module._PAGES, pages, clear=True):
                status, content_type, raw = self._call("GET", "/?v=1")
                self.assertEqual(status, 200)
                self.assertIn("html", content_type)
                self.assertEqual(raw, b"<p>offline</p>")

                status, content_type, raw = self._call("GET", "/static/app.js")
                self.assertEqual(status, 200)
                self.assertIn("javascript", content_type)
                self.assertIn(b"kitwise", raw)

                status, _content_type, body = self._call("GET", "/static/graph.js")
                self.assertEqual(status, 404)
                self.assertEqual(body["error"]["code"], "not_found")

    def test_method_not_allowed(self) -> None:
        cases = [
            ("POST", "/api/health"),
            ("GET", "/api/evaluate"),
            ("PUT", "/api/kits/kit-b/evaluate"),
            ("DELETE", "/"),
            ("POST", "/static/app.js"),
            ("HEAD", "/api/kits"),
        ]
        for method, path in cases:
            status, _content_type, body = self._call(method, path, b"{}", store=_Unused())
            self.assertEqual(status, 405, (method, path))
            self.assertEqual(body["error"]["code"], "method_not_allowed")

    def test_internal_error_names_the_exception_class(self) -> None:
        status, _content_type, body = self._call("GET", "/api/health", store=_Boom())
        self.assertEqual(status, 500)
        self.assertEqual(body["error"]["code"], "internal")
        self.assertEqual(body["error"]["message"], "RuntimeError: boom")
        self.assertNotIn("Traceback", body["error"]["message"])
        self.assertNotIn("\n", body["error"]["message"])

    def test_response_headers_have_no_cors(self) -> None:
        class Bound(server_module.Handler):
            pass

        Bound.store = self.store
        raw = b"GET /api/health HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n"
        connection = _Connection(raw)
        Bound(connection, ("127.0.0.1", 8765), None)
        head, _, body = connection.outbound.getvalue().partition(b"\r\n\r\n")
        text = head.decode("iso-8859-1")
        self.assertIn("Cache-Control: no-store", text)
        self.assertNotIn("Access-Control", text)
        self.assertTrue(text.startswith("HTTP/1.1 200"))
        self.assertEqual(json.loads(body.decode("utf-8"))["nodes"], 1743)

    def test_server_stays_single_threaded_and_loopback_only(self) -> None:
        self.assertTrue(issubclass(KitwiseHTTPServer, HTTPServer))
        self.assertFalse(issubclass(KitwiseHTTPServer, ThreadingHTTPServer))
        with self.assertRaises(ValueError):
            serve(self.store, host="0.0.0.0", port=1)


_MAX_BODY = 64 * 1024
