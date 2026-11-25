"""Phase 8: saved Browser queries, the Bolt handshake, and the local-only contracts."""

from __future__ import annotations

import ast
import importlib.util
import json
import subprocess
import socket
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

from kitwise.store import Store

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_ROWS = (6, 2, 10, 4, 2, 3, 176)


def _load(name: str):
    """Load a script that is not part of the kitwise package."""
    path = ROOT / "scripts" / (name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load %s" % path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BrowserQueryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.snapshot = _load("render_graph_snapshot")
        cls.check_bolt = _load("check_bolt")

    def test_saved_queries_have_section_15_6_counts(self) -> None:
        text = (ROOT / "docs" / "browser-queries.cypher").read_text(encoding="utf-8")
        statements = self.snapshot.browser_statements(text)
        self.assertEqual(len(statements), 7)
        with Store() as store:
            counts = tuple(len(store.run(statement)) for statement in statements)
        self.assertEqual(counts, EXPECTED_ROWS)

    def test_dummy_env_is_three_unreachable_lines(self) -> None:
        text = (ROOT / "tests" / "fixtures" / "dummy.env").read_text(encoding="utf-8")
        self.assertEqual(
            text,
            "NEO4J_URI=https://example.invalid:7473\n"
            "NEO4J_USERNAME=neo4j\n"
            "NEO4J_PASSWORD=dummy\n",
        )
        self.assertEqual(text.splitlines()[0].split("://", 1)[1].split(":", 1)[0], "example.invalid")

    def test_secret_files_are_never_tracked(self) -> None:
        # The owner creates neo4j.env and kitwise.env locally (spec §12.4, §7.4); git must not track them.
        for name in ("neo4j.env", "kitwise.env"):
            tracked = subprocess.run(
                ["git", "ls-files", "--error-unmatch", name],
                cwd=ROOT,
                capture_output=True,
            )
            self.assertNotEqual(tracked.returncode, 0, name + " is tracked by git")
        self.assertFalse((ROOT / "docs" / "kitwise-graph.html").exists())

    def test_gitignore_already_covers_local_secrets(self) -> None:
        lines = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        for line in (".venv-docs/", "*.auth-token", "neo4j.env"):
            self.assertIn(line, lines)

    def test_serve_bolt_stays_on_localhost(self) -> None:
        text = (ROOT / "scripts" / "serve_bolt.sh").read_text(encoding="utf-8")
        self.assertIn("--auth relate:kitwise-demo", text)
        self.assertNotIn("0.0.0.0", text)
        self.assertNotIn("--host", text)

    def test_push_script_dry_runs_before_it_asks(self) -> None:
        text = (ROOT / "scripts" / "push_to_neo4j.sh").read_text(encoding="utf-8")
        self.assertLess(text.index("--dry-run"), text.index("Push this plan for real?"))
        self.assertLess(text.index("Push this plan for real?"), text.index('"${EXTRA[@]}"'))
        self.assertNotIn("0.0.0.0", text)
        # relate push opens its source for writing: it must read a copy, never the committed store.
        self.assertIn('cp data/kitwise.rl "$COPY_DIR/kitwise.rl"', text)
        self.assertNotIn("--database ./data/kitwise.rl", text)
        # macOS bash 3.2 treats an empty array as unbound under set -u.
        self.assertIn('${EXTRA[@]+"${EXTRA[@]}"}', text)

    def test_mcp_config_is_read_only_stdio(self) -> None:
        config = json.loads((ROOT / ".mcp.json").read_text(encoding="utf-8"))
        server = config["mcpServers"]["kitwise-graph"]
        self.assertEqual(server["command"], "relate")
        self.assertEqual(
            server["args"],
            ["serve", "--database", "./data/kitwise.rl", "--read-only", "--mcp", "stdio"],
        )
        self.assertEqual(server["env"], {"DO_NOT_TRACK": "1"})
        self.assertNotIn("0.0.0.0", json.dumps(config))

    def test_env_example_has_an_empty_password(self) -> None:
        text = (ROOT / "neo4j.env.example").read_text(encoding="utf-8")
        self.assertIn("NEO4J_URI=\n", text)
        self.assertIn("NEO4J_USERNAME=neo4j\n", text)
        self.assertTrue(text.endswith("NEO4J_PASSWORD=\n"))
        self.assertNotIn("example.invalid", text)

    def test_docs_requirements_are_the_two_pinned_lines(self) -> None:
        text = (ROOT / "requirements-docs.txt").read_text(encoding="utf-8")
        self.assertEqual(text, "relate-db==1.2.0\nneo4j-viz>=1.13.0\n")

    def test_snapshot_imports_relate_inside_main(self) -> None:
        path = ROOT / "scripts" / "render_graph_snapshot.py"
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in tree.body:
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            else:
                continue
            for name in names:
                self.assertFalse(name == "relate" or name.startswith("relate."), name)
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
        segment = ast.get_source_segment(source, main)
        self.assertIsNotNone(segment)
        assert segment is not None
        self.assertIn("import relate\n", segment)
        self.assertIn("import relate.viz\n", segment)
        self.assertIn('node_caption={"Mount": "name"}', segment)
        self.assertIn('width="100%"', segment)
        self.assertIn('height="700px"', segment)

    def test_readme_has_the_agent_section_phase_9_must_keep(self) -> None:
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("## For coding agents\n", text)
        self.assertIn("read_cypher", text)
        self.assertIn("get_schema", text)
        self.assertIn("bolt://localhost:7687", text)
        self.assertIn("kitwise-demo", text)
        self.assertIn("scripts/serve_bolt.sh", text)
        self.assertIn("Never pass `--host 0.0.0.0`", text)

    def test_handshake_accepts_major_5(self) -> None:
        code, out, err, sent = self._exchange(b"\x00\x00\x04\x05")
        self.assertEqual(sent, self.check_bolt.HANDSHAKE)
        self.assertEqual(len(self.check_bolt.HANDSHAKE), 20)
        self.assertEqual(code, 0)
        self.assertEqual(out, "Bolt ok: version 5.4\n")
        self.assertEqual(err, "")

    def test_handshake_rejects_another_major(self) -> None:
        code, out, err, sent = self._exchange(b"\x00\x00\x00\x04")
        self.assertEqual(sent, self.check_bolt.HANDSHAKE)
        self.assertEqual(code, 1)
        self.assertNotIn("Bolt ok", out)
        self.assertNotIn("Traceback", err)

    def test_handshake_rejects_a_short_response(self) -> None:
        code, out, err, _sent = self._exchange(b"")
        self.assertEqual(code, 1)
        self.assertNotIn("Bolt ok", out)
        self.assertNotIn("Traceback", err)

    def _exchange(self, response: bytes) -> tuple[int, str, str, bytes]:
        """Answer one handshake from ``check_bolt.main`` on an ephemeral port."""
        got: dict = {}
        started = threading.Event()

        def serve() -> None:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", 0))
                sock.listen(1)
                sock.settimeout(5)
                got["port"] = sock.getsockname()[1]
                started.set()
                try:
                    conn, _addr = sock.accept()
                except OSError as exc:
                    got["error"] = exc
                    return
                try:
                    conn.settimeout(5)
                    data = b""
                    need = len(self.check_bolt.HANDSHAKE)
                    while len(data) < need:
                        chunk = conn.recv(need - len(data))
                        if not chunk:
                            break
                        data += chunk
                    got["sent"] = data
                    if response:
                        conn.sendall(response)
                finally:
                    conn.close()
            finally:
                sock.close()

        thread = threading.Thread(target=serve)
        thread.start()
        self.assertTrue(started.wait(2), "bolt stand-in did not bind")
        stdout = StringIO()
        stderr = StringIO()
        try:
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = self.check_bolt.main(["--port", str(got["port"])])
        finally:
            thread.join(timeout=5)
        self.assertFalse(thread.is_alive())
        self.assertNotIn("error", got)
        return code, stdout.getvalue(), stderr.getvalue(), got.get("sent", b"")
