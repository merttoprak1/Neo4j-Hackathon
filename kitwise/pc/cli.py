"""``python -m kitwise pc ...``: the PC parts commands. Same shapes as the camera commands."""

from __future__ import annotations

import argparse
import sys

from kitwise.cli import (
    _append_block,
    _blocks_from_file,
    _blocks_from_listings,
    _cost_line,
    _dump,
    _money,
    _params,
    _requirement_lines,
    _unknown_lines,
)
from kitwise.engine import kit_from_parsed, kit_from_store
from kitwise.pc.engine import evaluate_pc
from kitwise.pc.parser import parse_pc_listing, pc_vocabulary
from kitwise.pc.store import open_pc_store
from kitwise.queries import LIST_KITS
from kitwise.store import Store


def render_pc_report(report: dict) -> str:
    """Render a PC report in the same text layout as the camera report."""
    kit = report.get("kit") or {}
    lines = [f"KITWISE PC | {kit.get('name')} | {report.get('verdict')}", str(report.get("headline") or "")]
    board_lines: list[str] = []
    for index, board in enumerate(report.get("bodies") or []):
        if index:
            board_lines.append("")
        board_lines.append(str(board.get("name") or ""))
        for requirement in board.get("requirements") or []:
            board_lines.extend(_requirement_lines(requirement))
    _append_block(lines, board_lines)
    fixes = [f"  + {fix.get('label')}" for fix in (report.get("fixes") or [])]
    if fixes:
        _append_block(lines, ["Cheapest fixes", *fixes])
    incompatible = [f"  ! {item.get('detail')}" for item in (report.get("incompatible_items") or [])]
    if incompatible:
        _append_block(lines, ["Won't work", *incompatible])
    unknowns: list[str] = []
    for item in report.get("unknowns") or []:
        unknowns.extend(_unknown_lines(item))
    if unknowns:
        _append_block(lines, ["Ask the seller", *unknowns])
    suggestions = []
    for item in report.get("body_suggestions") or []:
        note = ", may need a BIOS update" if item.get("bios_update") else ""
        suggestions.append(
            f"  * {item.get('body_name')} (~{_money(float(item.get('used_price_usd') or 0))}): "
            f"fits all {item.get('fitting_parts')} listed parts{note}"
        )
    if suggestions:
        _append_block(lines, ["Motherboards that fit these parts", *suggestions])
    _append_block(lines, [_cost_line(report.get("cost") or {})])
    return "\n".join(lines)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kitwise pc", description="Check used PC parts against the PC graph.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("stats", help="print PC store counts and the content fingerprint")
    query = commands.add_parser("query", help="run a read-only Cypher query on the PC store")
    query.add_argument("cypher")
    query.add_argument("--param", action="append", default=[])
    commands.add_parser("kits", help="print the PC demo builds stored in the graph")
    evaluate_command = commands.add_parser("evaluate", help="score a PC demo build or pasted listings")
    source = evaluate_command.add_mutually_exclusive_group(required=True)
    source.add_argument("--kit", help="demo build id, such as pc-a")
    source.add_argument("--file", help="pasted listings file, or - for stdin")
    source.add_argument("--listing", action="append", help="one whole listing, never split; repeat to add another")
    evaluate_command.add_argument("--json", action="store_true", help="print the engine report as JSON")
    parse_command = commands.add_parser("parse", help="parse pasted PC listings and print JSON")
    parse_command.add_argument("--file", required=True, help="pasted listings file, or - for stdin")
    return parser


def parse_blocks(store: Store, blocks: list[dict]) -> list[dict]:
    """Parse each pasted block with the PC rules parser."""
    vocab = pc_vocabulary(store)
    return [parse_pc_listing(block["id"], block["raw_text"], vocab) for block in blocks]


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
        blocks = _blocks_from_file(args.file)
        if blocks is None:
            return 2
        _dump(parse_blocks(store, blocks))
        return 0
    if args.kit is not None:
        try:
            kit = kit_from_store(store, args.kit)
        except KeyError:
            print(f"unknown kit: {args.kit}", file=sys.stderr)
            return 4
    else:
        blocks = _blocks_from_file(args.file) if args.file is not None else _blocks_from_listings(args.listing)
        if blocks is None:
            return 2
        kit = kit_from_parsed(parse_blocks(store, blocks))
    report = evaluate_pc(store, kit)
    if args.json:
        _dump(report)
    else:
        print(render_pc_report(report))
    return 0


def main(argv: list[str]) -> int:
    """Run a ``kitwise pc`` command. Return a process exit code."""
    args = _parser().parse_args(argv)
    try:
        store = open_pc_store()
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
