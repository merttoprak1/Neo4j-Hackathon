"""The PC parts API (/api/pc/...) and the PC page. Same rules as the camera API: local, read-only, offline."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from kitwise.server import handle
from kitwise.store import Store

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


class PcServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.store = Store(str(ROOT / "data" / "kitwise.rl"))
        cls.pc_store = Store(str(ROOT / "data" / "pc.rl"))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.store.close()
        cls.pc_store.close()

    def call(self, method: str, path: str, payload: object = None) -> tuple[int, dict]:
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        status, content_type, raw = handle(self.store, method, path, body, pc_store=self.pc_store)
        self.assertTrue(content_type.startswith("application/json"))
        return status, json.loads(raw.decode("utf-8"))

    def test_health_stats_and_kits(self) -> None:
        status, health = self.call("GET", "/api/pc/health")
        self.assertEqual((status, health["store"], health["ok"]), (200, "data/pc.rl", True))
        status, stats = self.call("GET", "/api/pc/stats")
        self.assertEqual(stats["labels"]["Product"], 343)
        self.assertEqual(len(stats["fingerprint"]), 64)
        status, kits = self.call("GET", "/api/pc/kits")
        self.assertEqual([kit["kit_id"] for kit in kits], ["pc-a", "pc-b", "pc-c", "pc-d", "pc-e", "pc-f"])

    def test_the_camera_api_is_unchanged(self) -> None:
        status, health = self.call("GET", "/api/health")
        self.assertEqual((status, health["store"]), (200, "data/kitwise.rl"))

    def test_evaluate_a_demo_build_and_confirm_a_version(self) -> None:
        status, report = self.call("GET", "/api/pc/kits/pc-e/evaluate")
        self.assertEqual((status, report["verdict"], report["domain"]), (200, "UNKNOWN", "pc"))
        mention = report["unknowns"][0]
        choice = {"mention_id": mention["id"], "text": mention["text"], "product_id": "msi-pro-b760m-a-wifi-ddr4"}
        status, report = self.call("POST", "/api/pc/kits/pc-e/evaluate", {"confirmations": [choice]})
        self.assertEqual((status, report["verdict"]), (200, "READY"))
        choice["product_id"] = "corsair-rm750x"  # not a candidate for this mention
        status, error = self.call("POST", "/api/pc/kits/pc-e/evaluate", {"confirmations": [choice]})
        self.assertEqual((status, error["error"]["code"]), (409, "confirmation_conflict"))

    def test_evaluate_pasted_listings(self) -> None:
        status, payload = self.call("POST", "/api/pc/evaluate", {"text": "Ryzen 7 7800X3D $320\n---\nMSI MAG B550 Tomahawk $90"})
        self.assertEqual(status, 200)
        self.assertEqual(len(payload["parsed"]), 2)
        self.assertEqual(payload["report"]["incompatible_items"][0]["product_id"], "amd-ryzen-7-7800x3d")

    def test_errors(self) -> None:
        self.assertEqual(self.call("GET", "/api/pc/kits/pc-zz/evaluate")[0], 404)
        self.assertEqual(self.call("POST", "/api/pc/kits")[0], 405)
        self.assertEqual(self.call("GET", "/api/pc/evaluate")[0], 405)
        self.assertEqual(self.call("GET", "/api/pc/nothing")[0], 404)
        status, error = self.call("POST", "/api/pc/evaluate", {"text": "https://example.com/listing/123"})
        self.assertEqual((status, error["error"]["code"]), (400, "link_only"))
        status, error = self.call("POST", "/api/pc/evaluate", {"listings": ["x" * 5001]})
        self.assertEqual(status, 413)
        status, raw_type, raw = handle(self.store, "GET", "/api/pc/health")
        self.assertEqual((status, json.loads(raw)["error"]["code"]), (503, "pc_store_missing"))

    def test_page_and_script_routes(self) -> None:
        status, content_type, page = handle(self.store, "GET", "/pc")
        self.assertEqual(status, 200)
        self.assertTrue(content_type.startswith("text/html"))
        for marker in (b"/static/pc.js", b"/static/graph.js", b"/static/styles.css", b'id="verdict"',
                       b'id="listings-input"', b'id="graph-view"'):
            self.assertIn(marker, page)
        status, content_type, _script = handle(self.store, "GET", "/static/pc.js")
        self.assertEqual(status, 200)
        self.assertTrue(content_type.startswith("text/javascript"))


class PcBrowserQueryTests(unittest.TestCase):
    def test_saved_pc_queries_run_and_return_their_rows(self) -> None:
        import importlib.util

        spec = importlib.util.spec_from_file_location("snapshot", ROOT / "scripts" / "render_graph_snapshot.py")
        snapshot = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(snapshot)
        statements = snapshot.browser_statements((ROOT / "docs" / "pc-browser-queries.cypher").read_text(encoding="utf-8"))
        with Store(str(ROOT / "data" / "pc.rl")) as store:
            counts = tuple(len(store.run(statement)) for statement in statements)
        # board edges, two sockets, B550 BIOS chips (Zen 3, with the 5600X3D and 5700X3D), MAX boards (with the
        # B450-A PRO MAX), LGA1700 kits, two B760M-A boards, pc-b listings, case sizes
        self.assertEqual(counts, (7, 2, 12, 4, 11, 2, 4, 49))

    def test_serve_bolt_serves_either_store_on_localhost(self) -> None:
        text = (ROOT / "scripts" / "serve_bolt.sh").read_text(encoding="utf-8")
        self.assertIn("./data/pc.rl", text)
        self.assertIn("docs/pc-browser-queries.cypher", text)
        self.assertIn("--read-only", text)
        self.assertNotIn("0.0.0.0", text)

    def test_readme_draws_every_relationship_of_both_graphs(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for path in (ROOT / "data" / "kitwise.rl", ROOT / "data" / "pc.rl"):
            with Store(str(path)) as store:
                types = [row["type"] for row in store.run("MATCH ()-[r]->() RETURN DISTINCT type(r) AS type")]
            for rel_type in types:
                self.assertIn("-- " + rel_type + " -->", readme, (path.name, rel_type))


class PcWebAssetTests(unittest.TestCase):
    def test_no_external_urls(self) -> None:
        for name in ("pc.html", "pc.js"):
            text = (WEB / name).read_text(encoding="utf-8").replace('xmlns="http://www.w3.org/2000/svg"', "")
            self.assertNotIn("http://", text, name)
            self.assertNotIn("https://", text, name)

    def test_pc_script_loads_before_the_graph(self) -> None:
        html = (WEB / "pc.html").read_text(encoding="utf-8")
        self.assertLess(html.index("/static/pc.js"), html.index("/static/graph.js"))
        self.assertNotIn("<script>", html)  # no inline script

    def test_camera_page_links_to_the_pc_page(self) -> None:
        self.assertIn('href="/pc"', (WEB / "index.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
