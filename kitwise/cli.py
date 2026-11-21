from __future__ import annotations

import argparse
import json
import sys

from kitwise.store import Store


def _params(items: list[str]) -> dict | None:
    params: dict = {}
    for item in items:
        if "=" not in item:
            print("error: --param must be NAME=JSON", file=sys.stderr)
            return None
        name, raw = item.split("=", 1)
        if name == "":
            print("error: --param name is empty", file=sys.stderr)
            return None
        try:
            params[name] = json.loads(raw)
        except json.JSONDecodeError:
            params[name] = raw
    return params


def _dump(payload: dict) -> None:
    json.dump(payload, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")


def main(argv: list[str] | None = None) -> int:
    """Run the ``stats`` and ``query`` commands. Return a process exit code."""
    parser = argparse.ArgumentParser(prog="kitwise")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("stats", help="print store counts and the content fingerprint")
    query = commands.add_parser("query", help="run a read-only Cypher query")
    query.add_argument("cypher")
    query.add_argument("--param", action="append", default=[])
    args = parser.parse_args(argv)
    try:
        store = Store()
    except FileNotFoundError as exc:
        print(exc, file=sys.stderr)
        return 3
    try:
        if args.command == "stats":
            payload = store.stats()
            payload["store"] = store.path
            payload["fingerprint"] = store.fingerprint()
            _dump(payload)
        else:
            params = _params(args.param)
            if params is None:
                return 2
            _dump(store.envelope(args.cypher, params))
    except Exception as exc:
        print(exc, file=sys.stderr)
        return 1
    finally:
        store.close()
    return 0
