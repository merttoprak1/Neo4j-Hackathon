"""Smoke-test a KITWISE API that is already listening on 127.0.0.1."""

from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Smoke-test the local KITWISE API")
    parser.add_argument("--port", type=int, required=True)
    return parser


def _call(port: int, method: str, path: str, payload: dict | None = None) -> tuple[int, bytes]:
    url = "http://127.0.0.1:" + str(port) + path
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with _OPENER.open(request, timeout=30) as response:
            return response.getcode(), response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()
    except urllib.error.URLError as exc:
        print("request failed: " + str(exc.reason))
        raise SystemExit(1)


def _object(raw: bytes) -> dict:
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        print("response was not JSON: " + str(exc))
        raise SystemExit(1)
    if not isinstance(data, dict):
        print("response was not a JSON object")
        raise SystemExit(1)
    return data


def _check_health(port: int) -> None:
    status, raw = _call(port, "GET", "/api/health")
    body = _object(raw) if status == 200 else {}
    nodes = body.get("nodes")
    relationships = body.get("relationships")
    if status != 200 or nodes != 1204 or relationships != 1851:
        print("health failed: status %s nodes=%s relationships=%s" % (status, nodes, relationships))
        raise SystemExit(1)
    print("health ok")


def _check_kit_c(port: int) -> None:
    status, raw = _call(port, "GET", "/api/kits/kit-c/evaluate")
    body = _object(raw) if status == 200 else {}
    ids = [fix.get("product_id") for fix in (body.get("fixes") or [])]
    if status != 200 or body.get("verdict") != "NEEDS_PARTS" or ids != ["nikon-en-el15", "generic-xqd"]:
        print("kit-c failed: status %s verdict=%s fixes=%s" % (status, body.get("verdict"), ids))
        raise SystemExit(1)
    print("kit-c ok")


def _check_example(port: int) -> None:
    text = (ROOT / "examples" / "listings.txt").read_text(encoding="utf-8")
    status, raw = _call(port, "POST", "/api/evaluate", {"text": text, "parser": "rules"})
    body = _object(raw) if status == 200 else {}
    verdict = (body.get("report") or {}).get("verdict")
    if status != 200 or verdict != "READY":
        print("example failed: status %s verdict=%s" % (status, verdict))
        raise SystemExit(1)
    print("example ok")


def _check_missing_kit(port: int) -> None:
    status, _raw = _call(port, "GET", "/api/kits/nope/evaluate")
    if status != 404:
        print("missing kit failed: status %s" % status)
        raise SystemExit(1)
    print("missing kit ok")


def main(argv: list[str] | None = None) -> int:
    """Run the four API checks. Exit 1 on the first failure."""
    args = _parser().parse_args(argv)
    _check_health(args.port)
    _check_kit_c(args.port)
    _check_example(args.port)
    _check_missing_kit(args.port)
    print("API smoke ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
