#!/usr/bin/env python3
"""Start KITWISE with one command: ``python3 start.py`` (``py start.py`` on Windows).

The first run creates ``.venv`` and installs ``requirements.txt`` (internet needed once).
Every run starts the local server on 127.0.0.1, waits until it answers, and opens the
browser. If KITWISE is already running, it only opens the browser. Stop with Ctrl+C.

API keys can live in ``kitwise.env`` next to this file (gitignored). With ``GEMINI_API_KEY``
there, the page reads listings with Gemini merged with the offline rules parser.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
LOCAL_ENV = ROOT / "kitwise.env"
_ENV_LINE_RE = re.compile(r"^\s*(?:export\s+)?([A-Z][A-Z0-9_]*)\s*=\s*(.*?)\s*$")
HOST = "127.0.0.1"
DEFAULT_PORT = 8765
PORT_TRIES = 20
RELATE_VERSION = "1.2.0"
# Talk to 127.0.0.1 directly, even when the shell sets a proxy.
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def say(message: str) -> None:
    """Print one progress line. ASCII only, so every console can show it."""
    print("==> " + message, flush=True)


def venv_python(venv: Path = VENV, windows: bool | None = None) -> Path:
    """Return the interpreter inside a virtual environment."""
    if windows is None:
        windows = os.name == "nt"
    return venv / ("Scripts/python.exe" if windows else "bin/python")


def ensure_venv() -> Path:
    """Create ``.venv`` on the first run and return its interpreter."""
    python = venv_python()
    if python.exists():
        return python
    say("First run: creating a private Python environment in .venv")
    result = subprocess.run([sys.executable, "-m", "venv", str(VENV)])
    if result.returncode != 0 or not python.exists():
        raise SystemExit(
            "Could not create .venv. On Debian or Ubuntu, install the python3-venv package first."
        )
    return python


def relate_ready(python: Path) -> bool:
    """Return True when relate-db at the pinned version imports in the environment."""
    result = subprocess.run(
        [str(python), "-c", "import relate; print(relate.__version__)"],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0 and result.stdout.strip() == RELATE_VERSION


def ensure_requirements(python: Path) -> None:
    """Install ``requirements.txt`` into the environment when relate-db is missing."""
    if relate_ready(python):
        return
    say("Installing requirements (relate-db %s). This needs internet once." % RELATE_VERSION)
    result = subprocess.run([str(python), "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")])
    if result.returncode != 0 or not relate_ready(python):
        raise SystemExit("Installing the requirements failed. See the messages above.")


def health(port: int, timeout: float = 1.0) -> dict[str, Any] | None:
    """Return KITWISE's ``/api/health`` answer on this port, or None if something else (or nothing) is there."""
    url = "http://%s:%d/api/health" % (HOST, port)
    try:
        with _OPENER.open(url, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (OSError, ValueError):
        return None
    if isinstance(payload, dict) and payload.get("ok") is True and "relate_version" in payload:
        return payload
    return None


def port_free(port: int) -> bool:
    """Return True when nothing listens on this port of 127.0.0.1."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind((HOST, port))
        except OSError:
            return False
    return True


def choose_port(wanted: int) -> tuple[int, bool]:
    """Return ``(port, already_running)``: a KITWISE that already runs, else the first free port."""
    for port in range(wanted, wanted + PORT_TRIES):
        if health(port):
            return port, True
        if port_free(port):
            return port, False
    raise SystemExit("No free port between %d and %d." % (wanted, wanted + PORT_TRIES - 1))


def read_local_env(path: Path = LOCAL_ENV) -> dict[str, str]:
    """Return the ``KEY=value`` lines of ``kitwise.env``; blank values and comments are skipped."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        match = _ENV_LINE_RE.match(line)
        if not match or line.lstrip().startswith("#"):
            continue
        key, value = match.groups()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1].strip()
        if value:
            values[key] = value
    return values


def server_env(local: dict[str, str], base: dict[str, str] | None = None) -> dict[str, str]:
    """Return the server's environment: telemetry off, plus ``kitwise.env`` values the shell lacks."""
    env = dict(os.environ if base is None else base, DO_NOT_TRACK="1")
    for key, value in local.items():
        if not env.get(key, "").strip():
            env[key] = value
    return env


def start_server(python: Path, port: int, env: dict[str, str] | None = None) -> subprocess.Popen:
    """Start ``python -m kitwise serve`` with telemetry off."""
    env = env if env is not None else server_env({})
    return subprocess.Popen(
        [str(python), "-m", "kitwise", "serve", "--port", str(port)],
        cwd=str(ROOT),
        env=env,
    )


def wait_until_up(process: subprocess.Popen, port: int, limit: float = 30.0) -> bool:
    """Wait until the server answers on its health route, or give up."""
    deadline = time.monotonic() + limit
    while time.monotonic() < deadline:
        if process.poll() is not None:
            return False
        if health(port, timeout=0.5):
            return True
        time.sleep(0.25)
    return False


def stop(process: subprocess.Popen) -> None:
    """Stop the server process."""
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def _interrupt(signum: int, frame: Any) -> None:
    raise KeyboardInterrupt


def install_signal_handlers() -> None:
    """Make Ctrl+C, a closed terminal, a polite kill and Ctrl+Break all stop the server too."""
    signal.signal(signal.SIGINT, signal.default_int_handler)
    for name in ("SIGTERM", "SIGHUP", "SIGBREAK"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), _interrupt)


def open_browser(url: str, skip: bool) -> None:
    """Open the page in the default browser, unless asked not to."""
    if skip:
        return
    if not webbrowser.open(url):
        say("Open this address in your browser: " + url)


def main(argv: list[str] | None = None) -> int:
    """Set up on the first run, start the server, open the browser, and wait for Ctrl+C."""
    parser = argparse.ArgumentParser(description="Start KITWISE and open it in your browser.")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="first port to try (default 8765)")
    parser.add_argument("--no-browser", action="store_true", help="do not open a browser window")
    args = parser.parse_args(argv)
    if sys.version_info < (3, 9):
        raise SystemExit("KITWISE needs Python 3.9 or newer. This is Python %d.%d." % sys.version_info[:2])

    python = ensure_venv()
    ensure_requirements(python)
    port, running = choose_port(args.port)
    url = "http://%s:%d/" % (HOST, port)
    if running:
        say("KITWISE is already running at " + url)
        open_browser(url, args.no_browser)
        return 0

    env = server_env(read_local_env())
    if env.get("GEMINI_API_KEY", "").strip() or env.get("GOOGLE_API_KEY", "").strip():
        say("Gemini key found: listings are read with Gemini plus the offline rules.")
    else:
        say("No Gemini key: listings are read with the offline rules. See kitwise.env.example.")
    say("Starting KITWISE at " + url)
    install_signal_handlers()
    process = start_server(python, port, env)
    try:
        if not wait_until_up(process, port):
            stop(process)
            raise SystemExit("KITWISE did not start. See the messages above.")
        say("KITWISE is running at " + url)
        say("Leave this window open while you use it. Press Ctrl+C to stop.")
        open_browser(url, args.no_browser)
        return process.wait()
    except KeyboardInterrupt:
        say("Stopping KITWISE")
        stop(process)
        return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        say("Stopped")
        sys.exit(130)
