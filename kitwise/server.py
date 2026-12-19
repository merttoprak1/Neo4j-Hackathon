"""Local read-only HTTP API.

``handle`` is pure and is what the tests call. ``serve`` binds one
single-threaded ``HTTPServer`` to ``127.0.0.1`` and uses the store that the
caller already opened on this thread.
"""

from __future__ import annotations

import json
import re
import socket
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Callable

from kitwise.engine import confirm_kit, evaluate, kit_from_parsed, kit_from_store
from kitwise.llm_providers import GEMINI_BUDGET_SECONDS
from kitwise.parser_llm import available_providers, parse_listing_llm
from kitwise.parser_rules import Vocabulary, parse_listing, split_listings
from kitwise.pc.engine import evaluate_pc
from kitwise.pc.parser import parse_pc_listing, pc_vocabulary
from kitwise.queries import LIST_KITS

# Copied exactly from CODEX_SPEC.md §10.
LINK_ONLY_RE = re.compile(r"^\s*(?:(?:https?://|www\.)\S+\s*)+$", re.IGNORECASE)

_LINK_ONLY_MESSAGE = (
    "Paste the listing's text (title and description), not its link — KITWISE works offline."
)
_JSON = "application/json; charset=utf-8"
_HTML = "text/html; charset=utf-8"
_JS = "text/javascript; charset=utf-8"
_CSS = "text/css; charset=utf-8"
_MAX_BODY_BYTES = 64 * 1024
_MAX_LISTINGS = 20
_MAX_LISTING_CHARS = 5000
_MAX_TOTAL_CHARS = 20000
_PARSERS = {"rules", "gemini"}
_KIT_PATH = re.compile(r"^/api/kits/([a-z0-9-]{1,40})/evaluate$")
_PC_KIT_PATH = re.compile(r"^/api/pc/kits/([a-z0-9-]{1,40})/evaluate$")
_WEB = Path(__file__).resolve().parents[1] / "web"
# The page's fonts, served from web/fonts so the site needs no network. The name allows no "/" or "..".
_FONT_PATH = re.compile(r"^/static/fonts/([a-z0-9-]{1,60}\.woff2)$")
_WOFF2 = "font/woff2"
_PAGES = {
    "/": (_WEB / "index.html", _HTML),
    "/index.html": (_WEB / "index.html", _HTML),
    "/static/app.js": (_WEB / "app.js", _JS),
    "/pc": (_WEB / "pc.html", _HTML),
    "/pc.html": (_WEB / "pc.html", _HTML),
    "/static/pc.js": (_WEB / "pc.js", _JS),
    "/static/graph.js": (_WEB / "graph.js", _JS),
    "/static/motion.js": (_WEB / "motion.js", _JS),
    "/static/stage.js": (_WEB / "stage.js", _JS),
    "/static/feel.js": (_WEB / "feel.js", _JS),
    "/static/styles.css": (_WEB / "styles.css", _CSS),
}


GeminiReader = Callable[[list[str], Vocabulary], list[dict]]


def _read_gemini_batch(texts: list[str], vocab: Vocabulary) -> list[dict]:
    deadline = time.monotonic() + GEMINI_BUDGET_SECONDS
    results = []
    for index, text in enumerate(texts, start=1):
        listing_id = "P" + str(index)
        if time.monotonic() < deadline:
            result = parse_listing_llm(listing_id, text, vocab, "gemini")
        else:
            result = parse_listing(listing_id, text, vocab)
            result["parser"] = "rules (fallback: gemini batch timeout)"
        results.append(result)
    return results


class KitwiseHTTPServer(HTTPServer):
    """Loopback server. ``HTTPServer`` handles one request at a time."""

    allow_reuse_address = True
    timeout = 0.05

    def __init__(self, address: tuple[str, int], handler: type) -> None:
        super().__init__(address, handler)
        self._reading = False

    def read_gemini(self, texts: list[str], vocab: Vocabulary) -> list[dict]:
        """Keep HTTP and graph work on this thread while Gemini reads a batch."""
        if self._reading:
            return [
                dict(parse_listing("P" + str(i), text, vocab), parser="rules (fallback: gemini busy)")
                for i, text in enumerate(texts, start=1)
            ]
        self._reading = True
        try:
            with ThreadPoolExecutor(max_workers=1) as pool:
                pending = pool.submit(_read_gemini_batch, texts, vocab)
                while not pending.done():
                    self.handle_request()
                return pending.result()
        finally:
            self._reading = False


def handle(
    store: Any,
    method: str,
    path: str,
    body: bytes | None = None,
    read_gemini: GeminiReader = _read_gemini_batch,
    pc_store: Any = None,
) -> tuple[int, str, bytes]:
    """Route one request. Return ``(status, content_type, body)``.

    ``/api/pc/...`` routes use ``pc_store`` (``data/pc.rl``); every other route uses ``store``.
    """
    if body is None:
        payload = b""
    elif isinstance(body, (bytes, bytearray)):
        payload = bytes(body)
    else:
        return _error(400, "bad_json", "Request body is not JSON.")
    try:
        route = path.split("?", 1)[0]
        if route.startswith("/api/pc/"):
            return _dispatch_pc(pc_store, str(method).upper(), route, payload)
        return _dispatch(store, str(method).upper(), path, payload, read_gemini)
    except Exception as exc:
        detail = " ".join(str(exc).split())
        return _error(500, "internal", type(exc).__name__ + ": " + detail)


def serve(store: Any, host: str = "127.0.0.1", port: int = 8765, pc_store: Any = None) -> None:
    """Listen on ``127.0.0.1`` until interrupted.

    ``store`` must already be open on this thread. A host other than
    ``127.0.0.1`` is refused before the socket is bound.
    """
    if host != "127.0.0.1":
        raise ValueError("host must be 127.0.0.1")
    handler_cls = type("BoundHandler", (Handler,), {"store": store, "pc_store": pc_store})
    httpd = KitwiseHTTPServer((host, port), handler_cls)
    try:
        print("http://%s:%s" % (host, httpd.server_address[1]), flush=True)
        httpd.serve_forever()
    except KeyboardInterrupt:
        return
    finally:
        httpd.server_close()


class Handler(BaseHTTPRequestHandler):
    """Dispatch every method through ``handle``. ``serve`` sets ``store``."""

    store: Any = None
    pc_store: Any = None
    protocol_version = "HTTP/1.1"
    timeout = 5

    def handle_one_request(self) -> None:
        try:
            self.raw_requestline = self.rfile.readline(65537)
            if len(self.raw_requestline) > 65536:
                self.requestline = ""
                self.request_version = "HTTP/1.1"
                self.command = ""
                self.send_error(414, "Request line is too long.")
                return
            if not self.raw_requestline:
                self.close_connection = True
                return
            if not self.parse_request():
                return
            self._respond()
            self.wfile.flush()
        except (TimeoutError, socket.timeout):
            self.close_connection = True

    def send_error(
        self,
        code: int,
        message: str | None = None,
        explain: str | None = None,
    ) -> None:
        """Answer a framing error with the same JSON shape as ``handle``."""
        self.log_error("code %s, message %s", code, message)
        if code in (413, 414):
            status, content_type, payload = _error(
                413, "too_large", message or "Request line is too long."
            )
        elif code == 405:
            status, content_type, payload = _method_not_allowed()
        elif code == 404:
            status, content_type, payload = _not_found()
        else:
            status, content_type, payload = _error(400, "bad_json", message or "Bad request.")
        self.close_connection = True
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(payload)

    def _respond(self) -> None:
        status, content_type, payload = handle(
            self.store, self.command, self.path, self._body(),
            getattr(self.server, "read_gemini", _read_gemini_batch), self.pc_store,
        )
        self.close_connection = True
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(payload)

    def _body(self) -> bytes:
        raw_length = self.headers.get("Content-Length")
        if not raw_length:
            return b""
        try:
            length = int(raw_length)
        except ValueError:
            return b""
        if length <= 0:
            return b""
        if length > _MAX_BODY_BYTES:
            self.close_connection = True
        return self.rfile.read(min(length, _MAX_BODY_BYTES + 1))


def _dispatch(store: Any, method: str, path: str, body: bytes, read_gemini: GeminiReader) -> tuple[int, str, bytes]:
    route = path.split("?", 1)[0]
    if route in _PAGES:
        if method != "GET":
            return _method_not_allowed()
        return _read_page(*_PAGES[route])
    font = _FONT_PATH.match(route)
    if font:
        if method != "GET":
            return _method_not_allowed()
        return _read_page(_WEB / "fonts" / font.group(1), _WOFF2)
    if route.startswith("/static/"):
        return _not_found()
    if route in ("/api/health", "/api/stats", "/api/parsers", "/api/kits"):
        if method != "GET":
            return _method_not_allowed()
        if route == "/api/health":
            return _health(store)
        if route == "/api/stats":
            return _stats(store)
        if route == "/api/parsers":
            return _ok(available_providers())
        return _ok(store.run(LIST_KITS))
    kit_match = _KIT_PATH.match(route)
    if kit_match:
        if method not in ("GET", "POST"):
            return _method_not_allowed()
        return _evaluate_kit(store, kit_match.group(1), body if method == "POST" else None)
    if route == "/api/evaluate":
        if method != "POST":
            return _method_not_allowed()
        return _evaluate_pasted(store, body, read_gemini)
    return _not_found()


def _dispatch_pc(pc_store: Any, method: str, route: str, body: bytes) -> tuple[int, str, bytes]:
    """The PC parts API: the same routes as the camera API under ``/api/pc/``, on ``data/pc.rl``."""
    if pc_store is None:
        return _error(503, "pc_store_missing", "The PC parts store is not open. Run: python scripts/build_pc_graph.py")
    if route in ("/api/pc/health", "/api/pc/stats", "/api/pc/kits"):
        if method != "GET":
            return _method_not_allowed()
        if route == "/api/pc/health":
            stats = pc_store.stats()
            return _ok({"ok": True, "store": "data/pc.rl", "relate_version": str(pc_store.relate_version()),
                        "nodes": stats["nodes"], "relationships": stats["relationships"]})
        if route == "/api/pc/stats":
            return _stats(pc_store)
        return _ok(pc_store.run(LIST_KITS))
    kit_match = _PC_KIT_PATH.match(route)
    if kit_match:
        if method not in ("GET", "POST"):
            return _method_not_allowed()
        try:
            kit = kit_from_store(pc_store, kit_match.group(1))
        except KeyError:
            return _error(404, "unknown_kit", "Unknown kit: " + kit_match.group(1) + ".")
        choices: dict[str, tuple[str, str]] = {}
        if method == "POST":
            data, error = _json_body(body)
            if error:
                return error
            try:
                choices = _confirmation_choices(data)
            except ValueError as exc:
                return _error(400, "bad_confirmations", str(exc))
        report, error = _confirmed_report(pc_store, kit, choices, evaluate_pc)
        return error or _ok(report)
    if route == "/api/pc/evaluate":
        if method != "POST":
            return _method_not_allowed()
        data, error = _json_body(body)
        if error:
            return error
        texts, error = _checked_texts(data)
        if error:
            return error
        try:
            choices = _confirmation_choices(data)
        except ValueError as exc:
            return _error(400, "bad_confirmations", str(exc))
        vocab = pc_vocabulary(pc_store)
        parsed = [parse_pc_listing("P" + str(i), text, vocab) for i, text in enumerate(texts, start=1)]
        report, error = _confirmed_report(pc_store, kit_from_parsed(parsed), choices, evaluate_pc)
        return error or _ok({"parsed": parsed, "report": report})
    return _not_found()


def _health(store: Any) -> tuple[int, str, bytes]:
    stats = store.stats()
    version = ""
    relate_version = getattr(store, "relate_version", None)
    if callable(relate_version):
        version = str(relate_version())
    return _ok(
        {
            "ok": True,
            "store": _store_label(store),
            "relate_version": version,
            "nodes": stats["nodes"],
            "relationships": stats["relationships"],
        }
    )


def _stats(store: Any) -> tuple[int, str, bytes]:
    payload = store.stats()
    payload["fingerprint"] = store.fingerprint()
    return _ok(payload)


def _evaluate_kit(store: Any, kit_id: str, body: bytes | None) -> tuple[int, str, bytes]:
    try:
        kit = kit_from_store(store, kit_id)
    except KeyError:
        return _error(404, "unknown_kit", "Unknown kit: " + kit_id + ".")
    if body is None:
        return _ok(evaluate(store, kit))
    data, error = _json_body(body)
    if error:
        return error
    try:
        choices = _confirmation_choices(data)
    except ValueError as exc:
        return _error(400, "bad_confirmations", str(exc))
    report, error = _confirmed_report(store, kit, choices)
    return error or _ok(report)


def _json_body(body: bytes) -> tuple[dict, tuple[int, str, bytes] | None]:
    if len(body) > _MAX_BODY_BYTES:
        return {}, _error(413, "too_large", "Request body is larger than 64 KiB.")
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {}, _error(400, "bad_json", "Request body is not JSON.")
    if not isinstance(data, dict):
        return {}, _error(400, "bad_json", "Request body must be a JSON object.")
    return data, None


def _confirmation_choices(data: dict) -> dict[str, tuple[str, str]]:
    choices = {}
    records = data.get("confirmations", [])
    if not isinstance(records, list):
        raise ValueError("Confirmations must be a list.")
    for entry in records:
        if not isinstance(entry, dict) or not all(
            isinstance(entry.get(key), str) and entry[key].strip()
            for key in ("mention_id", "text", "product_id")
        ):
            raise ValueError("Each confirmation needs a mention id, its text, and a product id.")
        mention_id = entry["mention_id"]
        if mention_id in choices:
            raise ValueError("Choose one product for each mention.")
        choices[mention_id] = (entry["text"], entry["product_id"])
    return choices


def _confirmed_report(
    store: Any, kit: dict, choices: dict[str, tuple[str, str]], evaluator: Callable[[Any, dict], dict] = evaluate
) -> tuple[dict, tuple[int, str, bytes] | None]:
    try:
        selected = confirm_kit(kit, choices)
    except ValueError as exc:
        return {}, _error(409, "confirmation_conflict", str(exc))
    return evaluator(store, selected), None


def _evaluate_pasted(store: Any, body: bytes, read_gemini: GeminiReader) -> tuple[int, str, bytes]:
    data, error = _json_body(body)
    if error:
        return error
    texts, error = _checked_texts(data)
    if error is not None:
        return error
    parser_name = data.get("parser", "rules")
    if not _allowed_parser(parser_name):
        return _error(400, "bad_parser", "parser must be rules or gemini.")
    try:
        choices = _confirmation_choices(data)
    except ValueError as exc:
        return _error(400, "bad_confirmations", str(exc))
    vocab = Vocabulary.from_store(store)
    if parser_name == "gemini":
        parsed = read_gemini(texts, vocab)
    else:
        parsed = [parse_listing("P" + str(i), text, vocab) for i, text in enumerate(texts, start=1)]
    report, error = _confirmed_report(store, kit_from_parsed(parsed), choices)
    return error or _ok({"parsed": parsed, "report": report})


def _checked_texts(data: dict) -> tuple[list[str], tuple[int, str, bytes] | None]:
    """Return the listing texts after the size and link-only checks every evaluate route shares."""
    texts, error = _listing_texts(data)
    if error is not None:
        return [], error
    if len(texts) > _MAX_LISTINGS:
        return [], _error(413, "too_many_listings", "At most 20 listings.")
    if any(len(text) > _MAX_LISTING_CHARS for text in texts):
        return [], _error(413, "too_large", "A listing is longer than 5,000 characters.")
    if sum(len(text) for text in texts) > _MAX_TOTAL_CHARS:
        return [], _error(413, "too_large", "Total listing text is longer than 20,000 characters.")
    for index, text in enumerate(texts, start=1):
        if text.strip() and LINK_ONLY_RE.match(text):
            return [], _error(400, "link_only", _LINK_ONLY_MESSAGE + " Listing %s." % index)
    return texts, None


def _listing_texts(data: dict) -> tuple[list[str], tuple[int, str, bytes] | None]:
    has_listings = "listings" in data
    has_text = "text" in data
    if has_listings == has_text:
        return [], _missing_text()
    if has_listings:
        listings = data["listings"]
        if not isinstance(listings, list) or not listings:
            return [], _missing_text()
        texts = []
        for entry in listings:
            if not isinstance(entry, str) or entry == "":
                return [], _missing_text()
            texts.append(entry)
        return texts, None
    text = data["text"]
    if not isinstance(text, str) or text.strip() == "":
        return [], _missing_text()
    texts = [block["raw_text"] for block in split_listings(text)]
    if not texts:
        return [], _missing_text()
    return texts, None


def _allowed_parser(parser_name: object) -> bool:
    return isinstance(parser_name, str) and parser_name in _PARSERS


def _read_page(path: Path, content_type: str) -> tuple[int, str, bytes]:
    if not path.is_file():
        return _not_found()
    return 200, content_type, path.read_bytes()


def _store_label(store: Any) -> str:
    path = str(getattr(store, "path", "data/kitwise.rl")).replace("\\", "/")
    suffix = "data/kitwise.rl"
    if path.endswith(suffix):
        return suffix
    return path


def _missing_text() -> tuple[int, str, bytes]:
    return _error(
        400,
        "missing_text",
        "Send exactly one of listings or text. Each listing must be a non-empty string.",
    )


def _method_not_allowed() -> tuple[int, str, bytes]:
    return _error(405, "method_not_allowed", "Method not allowed.")


def _not_found() -> tuple[int, str, bytes]:
    return _error(404, "not_found", "Not found.")


def _ok(payload: Any) -> tuple[int, str, bytes]:
    return 200, _JSON, _dump(payload)


def _error(status: int, code: str, message: str) -> tuple[int, str, bytes]:
    return status, _JSON, _dump({"error": {"code": code, "message": message}})


def _dump(payload: Any) -> bytes:
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")
