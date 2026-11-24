"""HTTP API routes and error codes. Calls ``handle`` directly."""

from __future__ import annotations

import io
import json
import os
import re
import unittest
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

    def test_named_llm_parser_falls_back_without_a_request(self) -> None:
        rules_status, rules_body = self._post({"listings": self.kit_b_texts, "parser": "rules"})
        self.assertEqual(rules_status, 200)
        blank = {
            "ANTHROPIC_API_KEY": "",
            "OPENAI_API_KEY": "",
            "KITWISE_ANTHROPIC_MODEL": "",
            "KITWISE_OPENAI_MODEL": "",
        }
        with mock.patch.dict(os.environ, blank), mock.patch("urllib.request.urlopen") as urlopen:
            status, body = self._post({"listings": self.kit_b_texts, "parser": "anthropic"})
        self.assertEqual(status, 200)
        self.assertEqual(body["report"]["verdict"], "NEEDS_PARTS")
        self.assertEqual(body["report"]["verdict"], rules_body["report"]["verdict"])
        self.assertEqual(len(body["parsed"]), len(rules_body["parsed"]))
        for left, right in zip(rules_body["parsed"], body["parsed"]):
            self.assertTrue(right["parser"].startswith("rules (fallback: anthropic unavailable)"))
            right["parser"] = left["parser"]
            self.assertEqual(left, right)
        urlopen.assert_not_called()

        with mock.patch.dict(os.environ, blank), mock.patch("urllib.request.urlopen") as urlopen:
            status, body = self._post({"listings": self.kit_b_texts, "parser": "openai"})
        self.assertEqual(status, 200)
        self.assertTrue(
            all(row["parser"].startswith("rules (fallback: openai unavailable)") for row in body["parsed"])
        )
        urlopen.assert_not_called()

        gemini_blank = dict(blank, GEMINI_API_KEY="", GOOGLE_API_KEY="", KITWISE_GEMINI_MODEL="")
        with mock.patch.dict(os.environ, gemini_blank), mock.patch("urllib.request.urlopen") as urlopen:
            status, body = self._post({"listings": self.kit_b_texts, "parser": "gemini"})
        self.assertEqual(status, 200)
        self.assertEqual(body["report"]["verdict"], rules_body["report"]["verdict"])
        self.assertTrue(
            all(row["parser"].startswith("rules (fallback: gemini unavailable)") for row in body["parsed"])
        )
        urlopen.assert_not_called()

    def test_ollama_parser_falls_back_without_a_request(self) -> None:
        rules_status, rules_body = self._post({"listings": self.kit_b_texts, "parser": "rules"})
        self.assertEqual(rules_status, 200)
        blank = {
            "ANTHROPIC_API_KEY": "",
            "OPENAI_API_KEY": "",
            "KITWISE_ANTHROPIC_MODEL": "",
            "KITWISE_OPENAI_MODEL": "",
            "KITWISE_OLLAMA_MODEL": "",
            "KITWISE_OLLAMA_URL": "",
        }
        with mock.patch.dict(os.environ, blank), mock.patch("urllib.request.urlopen") as urlopen, mock.patch(
            "urllib.request.build_opener"
        ) as build_opener:
            status, body = self._post({"listings": self.kit_b_texts, "parser": "ollama"})
        self.assertEqual(status, 200)
        self.assertEqual(body["report"]["verdict"], rules_body["report"]["verdict"])
        self.assertEqual(len(body["parsed"]), len(rules_body["parsed"]))
        for left, right in zip(rules_body["parsed"], body["parsed"]):
            self.assertTrue(right["parser"].startswith("rules (fallback: ollama unavailable)"))
            right["parser"] = left["parser"]
            self.assertEqual(left, right)
        urlopen.assert_not_called()
        build_opener.assert_not_called()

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
        self.assertEqual(body["nodes"], 1204)
        self.assertEqual(body["relationships"], 1851)

    def test_health_stats_parsers_and_kits(self) -> None:
        status, content_type, body = self._call("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(content_type.startswith("application/json"))
        self.assertEqual(body["ok"], True)
        self.assertEqual(body["store"], "data/kitwise.rl")
        self.assertEqual(body["relate_version"], "1.2.0")
        self.assertEqual(body["nodes"], 1204)
        self.assertEqual(body["relationships"], 1851)

        status, _content_type, stats = self._call("GET", "/api/stats")
        self.assertEqual(status, 200)
        self.assertEqual(stats["nodes"], 1204)
        self.assertEqual(stats["relationships"], 1851)
        self.assertEqual(stats["fingerprint"], self.store.fingerprint())
        self.assertIn("Body", stats["labels"])

        status, _content_type, kits = self._call("GET", "/api/kits")
        self.assertEqual(status, 200)
        self.assertIn("kit-c", [row["kit_id"] for row in kits])

        with mock.patch.dict(os.environ, {}, clear=True):
            status, _content_type, parsers = self._call("GET", "/api/parsers")
        self.assertEqual(status, 200)
        self.assertEqual(parsers["rules"], {"available": True, "reason": "offline, deterministic"})
        self.assertEqual(parsers["anthropic"], {"available": False, "reason": "set ANTHROPIC_API_KEY"})
        self.assertEqual(parsers["openai"], {"available": False, "reason": "set OPENAI_API_KEY"})
        self.assertEqual(parsers["ollama"], {"available": False, "reason": "set KITWISE_OLLAMA_MODEL"})

        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "present", "ANTHROPIC_API_KEY": "  "}, clear=True):
            status, _content_type, parsers = self._call("GET", "/api/parsers")
        self.assertEqual(parsers["anthropic"]["reason"], "set ANTHROPIC_API_KEY")
        self.assertEqual(parsers["openai"], {"available": False, "reason": "set KITWISE_OPENAI_MODEL"})
        self.assertEqual(parsers["ollama"], {"available": False, "reason": "set KITWISE_OLLAMA_MODEL"})

        with mock.patch.dict(
            os.environ,
            {"ANTHROPIC_API_KEY": "present", "OPENAI_API_KEY": "present", "KITWISE_OPENAI_MODEL": "demo"},
            clear=True,
        ):
            status, _content_type, parsers = self._call("GET", "/api/parsers")
        self.assertEqual(parsers["anthropic"]["available"], True)
        self.assertEqual(parsers["openai"]["available"], True)
        self.assertEqual(parsers["ollama"], {"available": False, "reason": "set KITWISE_OLLAMA_MODEL"})

        with mock.patch.dict(
            os.environ,
            {"KITWISE_OLLAMA_MODEL": "llama-demo", "KITWISE_OLLAMA_URL": "http://[::1"},
            clear=True,
        ):
            status, _content_type, parsers = self._call("GET", "/api/parsers")
        self.assertEqual(status, 200)
        self.assertFalse(parsers["ollama"]["available"])
        self.assertIn("KITWISE_OLLAMA_URL", parsers["ollama"]["reason"])
        self.assertIn("localhost", parsers["ollama"]["reason"])

        with mock.patch.dict(os.environ, {"KITWISE_OLLAMA_MODEL": "llama-demo"}, clear=True):
            status, _content_type, parsers = self._call("GET", "/api/parsers")
        self.assertEqual(status, 200)
        self.assertEqual(parsers["ollama"], {"available": True, "reason": ""})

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
        self.assertEqual(json.loads(body.decode("utf-8"))["nodes"], 1204)

    def test_server_stays_single_threaded_and_loopback_only(self) -> None:
        self.assertTrue(issubclass(KitwiseHTTPServer, HTTPServer))
        self.assertFalse(issubclass(KitwiseHTTPServer, ThreadingHTTPServer))
        with self.assertRaises(ValueError):
            serve(self.store, host="0.0.0.0", port=1)


_MAX_BODY = 64 * 1024
