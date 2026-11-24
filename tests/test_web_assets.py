"""Phase 6 file checks for the local web UI."""

from __future__ import annotations

import unittest
from pathlib import Path

from kitwise.server import handle

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
FILES = ("index.html", "app.js", "graph.js", "styles.css")
ALLOWED_HTTP = 'xmlns="http://www.w3.org/2000/svg"'


class WebAssetTests(unittest.TestCase):
    def test_four_files_exist(self) -> None:
        for name in FILES:
            self.assertTrue((WEB / name).is_file(), name)

    def test_no_external_urls(self) -> None:
        combined = "\n".join((WEB / name).read_text(encoding="utf-8") for name in FILES)
        self.assertLessEqual(combined.count(ALLOWED_HTTP), 1)
        stripped = combined.replace(ALLOWED_HTTP, "")
        self.assertNotIn("http://", stripped)
        self.assertNotIn("https://", stripped)

    def test_index_markers(self) -> None:
        html = (WEB / "index.html").read_text(encoding="utf-8")
        for marker in (
            "/static/app.js",
            "/static/graph.js",
            "/static/styles.css",
            'id="verdict"',
            'id="listings-input"',
            'id="graph-view"',
        ):
            self.assertIn(marker, html)

    def test_graph_api_and_length(self) -> None:
        text = (WEB / "graph.js").read_text(encoding="utf-8")
        self.assertLess(len(text.splitlines()), 400)
        self.assertIn("window.KitwiseGraph", text)
        for name in ("layout", "render", "highlightFromEvidence"):
            self.assertIn(name, text)
        self.assertNotIn("Math.random", text)

    def test_theme_tokens(self) -> None:
        css = (WEB / "styles.css").read_text(encoding="utf-8")
        for token in (
            "--bg",
            "--surface",
            "--text",
            "--muted",
            "--border",
            "--accent",
            "--ok",
            "--warn",
            "--missing",
            "--unknown",
            "--nobody",
            "--label-body",
            "--label-lens",
            "--label-adapter",
            "--label-mount",
            "--label-sensorformat",
            "--label-batterystandard",
            "--label-cardformat",
            "--label-battery",
            "--label-charger",
            "--label-memorycard",
        ):
            self.assertIn(token, css)
        self.assertIn("prefers-color-scheme: dark", css)

    def test_parser_privacy_copy(self) -> None:
        text = (WEB / "app.js").read_text(encoding="utf-8")
        self.assertIn(
            'PARSER_LABELS = { rules: "Rules", gemini: "Gemini", anthropic: "Anthropic", openai: "OpenAI", ollama: "Ollama" }',
            text,
        )
        self.assertIn('name === "gemini"', text)
        self.assertIn("On Gemini's free tier, Google may use the text to improve its products.", text)
        self.assertIn('name === "ollama"', text)
        self.assertIn(
            "Listing text stays on this machine and is sent only to local Ollama.",
            text,
        )
        self.assertIn(
            '"Listing text will be sent to " + PARSER_LABELS[name] + "."',
            text,
        )
        self.assertIn("note.hidden = true", text)

    def test_static_graph_route(self) -> None:
        for path in ("/", "/index.html", "/static/app.js", "/static/graph.js", "/static/styles.css"):
            status, content_type, body = handle(object(), "GET", path)
            self.assertEqual(status, 200, path)
            self.assertTrue(body, path)
            self.assertTrue(content_type)
        status, content_type, body = handle(object(), "GET", "/static/graph.js")
        self.assertEqual(status, 200)
        self.assertTrue(content_type.startswith("text/javascript"))
        self.assertIn(b"KitwiseGraph", body)
        self.assertIn(b"highlightFromEvidence", body)
