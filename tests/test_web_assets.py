"""Phase 6 file checks for the local web UI."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from kitwise.server import handle

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
FILES = ("index.html", "app.js", "graph.js", "motion.js", "styles.css")
ALLOWED_HTTP = 'xmlns="http://www.w3.org/2000/svg"'


class WebAssetTests(unittest.TestCase):
    def test_motion_is_opt_in(self) -> None:
        """Motion never hides content on its own: every hidden start sits under html.motion, which
        motion.js sets only when the reader has not asked for reduced motion."""
        script = (WEB / "motion.js").read_text(encoding="utf-8")
        self.assertIn("prefers-reduced-motion: reduce", script)
        self.assertIn('classList.add("motion")', script)
        css = (WEB / "styles.css").read_text(encoding="utf-8")
        rules = re.findall(r"^([^{}@\n/]*\.(?:rv|rv-line|is-set|is-printed)\b[^{]*)\{", css, re.M)
        self.assertGreaterEqual(len(rules), 8)
        for rule in rules:
            for selector in rule.split(","):
                with self.subTest(selector=selector.strip()):
                    self.assertTrue(selector.strip().startswith(".motion"))

    def test_motion_calls_only_functions_it_defines(self) -> None:
        """Every function motion.js calls by name is defined in it (there is no JS test runner)."""
        script = (WEB / "motion.js").read_text(encoding="utf-8")
        defined = set(re.findall(r"function ([A-Za-z]\w*)\(", script))
        code = re.sub(r'"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'', '""', script)  # string literals out
        called = set(re.findall(r"(?<![.\w])([a-z]\w*)\(", code))
        builtins = {"function", "if", "for", "while", "switch", "return", "typeof", "parseInt", "parseFloat", "String",
                    "Number", "all", "later", "make", "fn", "then", "pair"}
        # Nested helpers, plus a function passed in (drawGraph) and one held for later (waiting)
        local = {"frame", "walk", "draw", "finish", "check", "busy", "reset", "xOf", "fillFromReport", "pasted",
                 "pastedIfCardsChange", "selectedKit", "firstOpen", "stage", "unfold", "buildPanel", "setStep",
                 "drawGraph", "waiting"}
        for name in sorted(called - builtins):
            with self.subTest(name=name):
                self.assertIn(name, defined | local)
        for name in ("setWords", "staggerOnce", "watchGraph", "countUp", "countMoney", "watchPreview", "stageReports", "start"):
            self.assertIn(name, defined)

    def test_web_files_exist(self) -> None:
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
            "/static/motion.js",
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
        self.assertIn('PARSER_LABELS = { rules: "Rules", gemini: "Gemini" }', text)
        self.assertIn('name === "gemini"', text)
        self.assertIn("On Gemini's free tier, Google may use the text to improve its products.", text)
        self.assertIn("note.hidden = true", text)
        for removed in ("ollama", "anthropic", "openai"):
            self.assertNotIn(removed, text.lower())

    def test_static_graph_route(self) -> None:
        for path in ("/", "/index.html", "/static/app.js", "/static/graph.js", "/static/motion.js", "/static/styles.css"):
            status, content_type, body = handle(object(), "GET", path)
            self.assertEqual(status, 200, path)
            self.assertTrue(body, path)
            self.assertTrue(content_type)
        status, content_type, body = handle(object(), "GET", "/static/graph.js")
        self.assertEqual(status, 200)
        self.assertTrue(content_type.startswith("text/javascript"))
        self.assertIn(b"KitwiseGraph", body)
        self.assertIn(b"highlightFromEvidence", body)

    def test_fonts_are_local_and_licensed(self) -> None:
        """Every @font-face points at a file in web/fonts, served as woff2; nothing leaves the folder."""
        css = (WEB / "styles.css").read_text(encoding="utf-8")
        urls = re.findall(r'url\("(/static/fonts/[^"]+)"\)', css)
        self.assertGreaterEqual(len(urls), 9)
        self.assertEqual(css.count("@font-face"), len(urls))
        for url in urls:
            status, content_type, body = handle(object(), "GET", url)
            with self.subTest(url=url):
                self.assertEqual((status, content_type), (200, "font/woff2"))
                self.assertEqual(body[:4], b"wOF2")
        for path in ("/static/fonts/missing.woff2", "/static/fonts/../app.js", "/static/fonts/%2e%2e%2fapp.js",
                     "/static/fonts/Newsreader-OFL.txt", "/static/fonts/sub/x.woff2"):
            with self.subTest(path=path):
                self.assertEqual(handle(object(), "GET", path)[0], 404)
        self.assertEqual(handle(object(), "POST", urls[0])[0], 405)
        for family in ("Newsreader", "IBMPlexSans", "IBMPlexMono"):
            license_text = (WEB / "fonts" / (family + "-OFL.txt")).read_text(encoding="utf-8")
            self.assertIn("SIL OPEN FONT LICENSE", license_text.upper())
