"""The one-command launcher, start.py: pure helpers only (no install, no server)."""

from __future__ import annotations

import socket
import tempfile
import unittest
from pathlib import Path

import start

ROOT = Path(__file__).resolve().parents[1]


class StartTests(unittest.TestCase):
    def test_venv_python_on_each_platform(self) -> None:
        venv = Path("env")
        self.assertEqual(start.venv_python(venv, windows=False), venv / "bin" / "python")
        self.assertEqual(start.venv_python(venv, windows=True), venv / "Scripts" / "python.exe")

    def test_health_is_none_when_nothing_listens(self) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        self.assertTrue(start.port_free(port))
        self.assertIsNone(start.health(port, timeout=0.5))

    def test_choose_port_skips_a_port_used_by_something_else(self) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as busy:
            busy.bind(("127.0.0.1", 0))
            busy.listen(1)
            port = busy.getsockname()[1]
            self.assertFalse(start.port_free(port))
            chosen, running = start.choose_port(port)
        self.assertFalse(running)
        self.assertGreater(chosen, port)

    def test_launchers_keep_their_line_endings(self) -> None:
        bat = (ROOT / "start.bat").read_bytes()
        self.assertIn(b"\r\n", bat)
        self.assertNotIn(b"/dev/null", bat)
        self.assertIn(b"start.py", bat)
        command = (ROOT / "start.command").read_bytes()
        self.assertNotIn(b"\r\n", command)
        self.assertTrue(command.startswith(b"#!/usr/bin/env bash\n"))

    def test_local_env_file(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "kitwise.env"
            self.assertEqual(start.read_local_env(path), {})
            path.write_text(
                "\ufeff# comment\nGEMINI_API_KEY = 'abc123'\nexport KITWISE_GEMINI_MODEL=gemini-x\n"
                "EMPTY=\nlower=ignored\n# GOOGLE_API_KEY=commented\n",
                encoding="utf-8",
            )
            self.assertEqual(
                start.read_local_env(path), {"GEMINI_API_KEY": "abc123", "KITWISE_GEMINI_MODEL": "gemini-x"}
            )

    def test_server_env_keeps_the_shell_value(self) -> None:
        local = {"GEMINI_API_KEY": "from-file", "KITWISE_GEMINI_MODEL": "m"}
        env = start.server_env(local, {"GEMINI_API_KEY": "from-shell", "PATH": "/bin"})
        self.assertEqual(env["GEMINI_API_KEY"], "from-shell")
        self.assertEqual(env["KITWISE_GEMINI_MODEL"], "m")
        self.assertEqual(env["DO_NOT_TRACK"], "1")
        self.assertEqual(start.server_env(local, {"GEMINI_API_KEY": " "})["GEMINI_API_KEY"], "from-file")

    def test_the_key_file_is_never_committed(self) -> None:
        ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn("kitwise.env", ignored)
        example = start.read_local_env(ROOT / "kitwise.env.example")
        self.assertEqual(example, {})


if __name__ == "__main__":
    unittest.main()
