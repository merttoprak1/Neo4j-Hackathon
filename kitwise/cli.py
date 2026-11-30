from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from kitwise.engine import PRICES, _money_range, evaluate, kit_from_parsed, kit_from_store
from kitwise.parser_llm import parse_listing_llm
from kitwise.parser_rules import Vocabulary, parse_listing, split_listings
from kitwise.queries import LIST_KITS
from kitwise.server import serve
from kitwise.store import Store

_STATUS_WORDS = {
    "OK": "ok",
    "WARN": "warn",
    "MISSING": "MISSING",
    "UNKNOWN": "UNKNOWN",
}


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


def _dump(payload: object) -> None:
    json.dump(payload, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")


def _money(amount: float) -> str:
    """Render a dollar amount as ``$1,234`` with no decimals."""
    return "$" + format(int(round(float(amount))), ",")


def _range(item: dict, prefix: str = "used_price") -> str:
    """Render ``<prefix>_low_usd`` to ``<prefix>_high_usd`` as ``$1,150–1,650``."""
    return _money_range(float(item.get(prefix + "_low_usd") or 0.0), float(item.get(prefix + "_high_usd") or 0.0))


def _read_text(path: str) -> str | None:
    """Read pasted listings from ``path``, or stdin when ``path`` is ``-``."""
    try:
        if path == "-":
            return sys.stdin.read()
        return Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return None


def _blocks_from_file(path: str) -> list[dict] | None:
    text = _read_text(path)
    if text is None:
        return None
    return split_listings(text)


def _blocks_from_listings(listings: list[str]) -> list[dict]:
    # Each --listing is one listing. Do not split it on dashed lines.
    return [
        {"id": "P" + str(index + 1), "raw_text": raw_text}
        for index, raw_text in enumerate(listings)
    ]


def _parse_blocks(store: Store, blocks: list[dict], parser_name: str) -> list[dict]:
    """Parse each block with the rules parser or one LLM provider."""
    vocab = Vocabulary.from_store(store)
    parsed: list[dict] = []
    for block in blocks:
        if parser_name == "rules":
            parsed.append(parse_listing(block["id"], block["raw_text"], vocab))
        else:
            parsed.append(parse_listing_llm(block["id"], block["raw_text"], vocab, parser_name))
    return parsed


def _path_text(segment: dict) -> str:
    nodes = [node for node in (segment.get("nodes") or []) if node]
    rels = [rel for rel in (segment.get("rels") or []) if rel]
    if not nodes:
        return ""
    parts = [str(nodes[0].get("name") or "")]
    for index, rel in enumerate(rels):
        target = ""
        if index + 1 < len(nodes):
            target = str(nodes[index + 1].get("name") or "")
        if rel.get("forward"):
            parts.append(f"-{rel.get('type')}-> {target}")
        else:
            parts.append(f"<-{rel.get('type')}- {target}")
    return " ".join(parts)


def _requirement_lines(requirement: dict) -> list[str]:
    name = str(requirement.get("requirement") or "")
    status = str(requirement.get("status") or "")
    word = _STATUS_WORDS.get(status, status)
    prefix = f"  {name:<12} {word:<8} "
    lines = [prefix + str(requirement.get("detail") or "")]
    indent = " " * len(prefix)
    for segment in requirement.get("evidence") or []:
        if not segment:
            continue
        path = _path_text(segment)
        if path:
            lines.append(indent + "path: " + path)
    return lines


def _append_block(lines: list[str], block: list[str]) -> None:
    if not block:
        return
    lines.append("")
    lines.extend(block)


def _unknown_lines(item: dict) -> list[str]:
    lines = [f"  ? {item.get('ask_seller') or ''}"]
    for guess in item.get("what_if") or []:
        lines.append(
            f"      if it is {guess.get('name')}: {guess.get('outcome')} on {guess.get('body_name')}"
        )
    for suggestion in item.get("did_you_mean") or []:
        fits = [fit for fit in (suggestion.get("fit") or []) if fit]
        if not fits:
            lines.append(f"      did you mean {suggestion.get('name')}?")
            continue
        for fit in fits:
            lines.append(
                f"      did you mean {suggestion.get('name')}? {fit.get('outcome')} on {fit.get('body_name')}"
            )
    return lines


def _suggestion_line(suggestion: dict) -> str:
    count = int(suggestion.get("usable_lenses") or 0)
    noun = "lens" if count == 1 else "lenses"
    return f"  * {suggestion.get('body_name')} (~{_range(suggestion)}): {count} usable {noun}"


def _cost_line(cost: dict) -> str:
    line = (
        f"Cost: listed {_money(float(cost.get('listed_total_usd') or 0.0))}"
        f" | to complete +{_range(cost, 'fixes')}"
        f" | estimated {_range(cost, 'estimated')}"
        f" | avoidable {_money(float(cost.get('avoidable_spend_usd') or 0.0))}"
    )
    if not cost.get("complete"):
        line += " | not final: unknowns or unpriced listings"
    return line + "\n" + PRICES["note"]


def _render_text_report(report: dict) -> str:
    """Render an engine report in the §9.2 text layout."""
    kit = report.get("kit") or {}
    lines = [
        f"KITWISE | {kit.get('name')} | {report.get('verdict')}",
        str(report.get("headline") or ""),
    ]
    body_lines: list[str] = []
    for index, body in enumerate(report.get("bodies") or []):
        if index:
            body_lines.append("")
        body_lines.append(str(body.get("name") or ""))
        for requirement in body.get("requirements") or []:
            body_lines.extend(_requirement_lines(requirement))
    _append_block(lines, body_lines)

    fixes = [f"  + {fix.get('label')}" for fix in (report.get("fixes") or [])]
    if fixes:
        _append_block(lines, ["Cheapest fixes", *fixes])

    incompatible = [
        f"  ! {item.get('detail')}" for item in (report.get("incompatible_items") or [])
    ]
    if incompatible:
        _append_block(lines, ["Won't work", *incompatible])

    unknowns: list[str] = []
    for item in report.get("unknowns") or []:
        unknowns.extend(_unknown_lines(item))
    if unknowns:
        _append_block(lines, ["Ask the seller", *unknowns])

    suggestions = [_suggestion_line(item) for item in (report.get("body_suggestions") or [])]
    if suggestions:
        _append_block(lines, ["Bodies that would use these lenses", *suggestions])

    _append_block(lines, [_cost_line(report.get("cost") or {})])
    return "\n".join(lines)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kitwise")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("stats", help="print store counts and the content fingerprint")

    query = commands.add_parser("query", help="run a read-only Cypher query")
    query.add_argument("cypher")
    query.add_argument("--param", action="append", default=[])

    commands.add_parser("kits", help="print the demo kits stored in the graph")

    evaluate_command = commands.add_parser("evaluate", help="score a demo kit or pasted listings")
    source = evaluate_command.add_mutually_exclusive_group(required=True)
    source.add_argument("--kit", help="demo kit id")
    source.add_argument("--file", help="pasted listings file, or - for stdin")
    source.add_argument(
        "--listing",
        action="append",
        help="one whole listing, never split; repeat to add another",
    )
    evaluate_command.add_argument("--json", action="store_true", help="print the engine report as JSON")
    evaluate_command.add_argument(
        "--parser",
        dest="parser_name",
        default="rules",
        choices=("rules", "gemini"),
        help="listing parser: rules, or gemini (needs GEMINI_API_KEY)",
    )

    parse_command = commands.add_parser("parse", help="parse pasted listings and print JSON")
    parse_command.add_argument("--file", required=True, help="pasted listings file, or - for stdin")
    parse_command.add_argument(
        "--parser",
        dest="parser_name",
        default="rules",
        choices=("rules", "gemini"),
        help="listing parser: rules, or gemini (needs GEMINI_API_KEY)",
    )

    serve_command = commands.add_parser("serve", help="serve the local API on 127.0.0.1")
    serve_command.add_argument("--host", default="127.0.0.1", help="must be 127.0.0.1")
    serve_command.add_argument("--port", type=int, default=8765, help="port (default 8765)")
    return parser


def _parse_command(store: Store, args: argparse.Namespace) -> int:
    blocks = _blocks_from_file(args.file)
    if blocks is None:
        return 2
    _dump(_parse_blocks(store, blocks, args.parser_name))
    return 0


def _evaluate_command(store: Store, args: argparse.Namespace) -> int:
    if args.kit is not None:
        try:
            kit = kit_from_store(store, args.kit)
        except KeyError:
            print(f"unknown kit: {args.kit}", file=sys.stderr)
            return 4
    else:
        if args.file is not None:
            blocks = _blocks_from_file(args.file)
            if blocks is None:
                return 2
        else:
            blocks = _blocks_from_listings(args.listing)
        kit = kit_from_parsed(_parse_blocks(store, blocks, args.parser_name))
    report = evaluate(store, kit)
    if args.json:
        _dump(report)
    else:
        print(_render_text_report(report))
    return 0


def _serve_command(store: Store, args: argparse.Namespace) -> int:
    from kitwise.pc.store import open_pc_store

    try:
        pc_store = open_pc_store()  # opened on this thread, like the camera store
    except FileNotFoundError:
        pc_store = None
    try:
        serve(store, host=args.host, port=args.port, pc_store=pc_store)
    finally:
        if pc_store is not None:
            pc_store.close()
    return 0


def _run(store: Store, args: argparse.Namespace) -> int:
    if args.command == "stats":
        payload = store.stats()
        payload["store"] = store.path
        payload["fingerprint"] = store.fingerprint()
        _dump(payload)
        return 0
    if args.command == "query":
        params = _params(args.param)
        if params is None:
            return 2
        _dump(store.envelope(args.cypher, params))
        return 0
    if args.command == "kits":
        _dump(store.run(LIST_KITS))
        return 0
    if args.command == "parse":
        return _parse_command(store, args)
    if args.command == "evaluate":
        return _evaluate_command(store, args)
    if args.command == "serve":
        return _serve_command(store, args)
    print(f"error: unknown command {args.command}", file=sys.stderr)
    return 2


def main(argv: list[str] | None = None) -> int:
    """Run a kitwise command. Return a process exit code."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments[:1] == ["pc"]:
        from kitwise.pc.cli import main as pc_main  # the PC commands use their own store, data/pc.rl

        return pc_main(arguments[1:])
    args = _parser().parse_args(arguments)
    if args.command == "serve" and args.host != "127.0.0.1":
        print("error: --host must be 127.0.0.1", file=sys.stderr)
        return 2
    try:
        store = Store()
    except FileNotFoundError as exc:
        print(exc, file=sys.stderr)
        return 3
    try:
        return _run(store, args)
    except Exception as exc:
        print(exc, file=sys.stderr)
        return 1
    finally:
        store.close()
