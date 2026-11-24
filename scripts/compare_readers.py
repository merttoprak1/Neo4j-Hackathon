"""Compare listing readers on held-out listings: the rules parser, an LLM alone, and both merged.

    python scripts/compare_readers.py                 # the rules parser only, offline
    python scripts/compare_readers.py --llm gemini    # also Gemini (GEMINI_API_KEY or kitwise.env)

The listings and their right answers are in ``tests/fixtures/reader_cases.json``. Each detail
of each listing (body, lens, battery, charger, memory card) is scored as one of:

- correct: what the listing says;
- asked: KITWISE says UNKNOWN or asks the seller;
- missed: KITWISE says nothing about it, so the report treats it as missing;
- wrong: a false "included", or the wrong product.

LLM answers are cached (``--cache``), so a rerun spends no quota. The key is never printed.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
import urllib.error
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from kitwise.llm_merge import grounded, merge_parses  # noqa: E402
from kitwise.llm_providers import complete, provider_available  # noqa: E402
from kitwise.parser_llm import parse_listing_from_items, validate_items  # noqa: E402
from kitwise.parser_rules import Vocabulary, parse_listing  # noqa: E402
from kitwise.store import Store, store_path  # noqa: E402

CASES = ROOT / "tests" / "fixtures" / "reader_cases.json"
VERDICTS = ("correct", "asked", "missed", "wrong")
ACCESSORIES = ("battery", "charger", "memory_card")


def score(parsed: dict, case: dict, kinds: dict[str, str]) -> list[tuple[str, str, Any]]:
    """Return ``(detail, verdict, what was read)`` for each detail the listing or reading has."""
    rows: list[tuple[str, str, Any]] = []
    offers = [offer["product_id"] for offer in parsed["offers"]]
    bodies = [offer for offer in parsed["offers"] if kinds.get(offer["product_id"]) == "body"]
    lenses = [product_id for product_id in offers if kinds.get(product_id) == "lens"]
    mentions = parsed["unresolved"]
    body = case["body"]
    if bodies:
        got = bodies[0]["product_id"]
        rows.append(("body", "correct" if got == body else "wrong", got))
    elif any(item["kind_hint"] in ("body", None) and item["reason"] != "generic_without_body" for item in mentions):
        rows.append(("body", "correct" if body in (None, "OUT") else "asked", "UNKNOWN"))
    else:
        rows.append(("body", "correct" if body is None else "missed", "-"))
    lens = case["lens"]
    if lens or lenses:
        if lenses:
            rows.append(("lens", "correct" if lens in lenses else "wrong", lenses[0]))
        elif any(item["kind_hint"] == "lens" for item in mentions):
            rows.append(("lens", "correct" if lens == "OUT" else "asked", "UNKNOWN"))
        else:
            rows.append(("lens", "missed", "-"))
    includes = bodies[0]["includes"] if bodies else []
    for kind in ACCESSORIES:
        truth = case[kind]
        if kind in includes or any(kinds.get(product_id) == kind for product_id in offers):
            got = "in"
        elif kind in parsed["excluded"]:
            got = "out"
        elif any(item["kind_hint"] == kind for item in mentions):
            got = "ask"
        else:
            got = None
        if truth is None and got is None:
            continue
        if got == "ask":
            verdict = "asked"
        elif got == truth:
            verdict = "correct"
        elif got == "in":
            verdict = "wrong"
        elif truth == "in":
            verdict = "missed"
        else:
            verdict = "correct" if truth == "out" and got is None else "missed"
        rows.append((kind, verdict, got))
    return rows


def _load_env_file() -> None:
    sys.path.insert(0, str(ROOT))
    import start  # noqa: E402  (the launcher's kitwise.env reader)

    for key, value in start.read_local_env().items():
        if not os.environ.get(key, "").strip():
            os.environ[key] = value


def _cached(provider: str, text: str, cache: dict) -> tuple[str, str] | None:
    for key, value in cache.items():
        if key.startswith(provider + ":") and key.endswith("|" + text):
            return key.split("|", 1)[0].split(":", 1)[1], value
    return None


def _ask(provider: str, text: str, cache: dict, delay: float) -> tuple[str, str] | None:
    """Return ``(model, answer)`` from the cache or one call, retrying on rate limits."""
    cached = _cached(provider, text, cache)
    if cached is not None:
        return cached
    for attempt in range(4):
        try:
            model, answer = complete(provider, text)
        except urllib.error.HTTPError as exc:
            status = exc.code
            exc.close()
            if status in (429, 500, 503) and attempt < 3:
                print("  rate limited or busy (HTTP %d); waiting 30 s" % status, flush=True)
                time.sleep(30)
                continue
            print("  failed: HTTP %d" % status, flush=True)
            return None
        except Exception as exc:  # network, timeout
            print("  failed: %s" % type(exc).__name__, flush=True)
            return None
        cache[provider + ":" + model + "|" + text] = answer
        time.sleep(delay)
        return model, answer
    return None


def _empty(rules: dict, label: str) -> dict:
    return dict(rules, parser=label, offers=[], excluded=[], unresolved=[])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare listing readers on held-out listings.")
    parser.add_argument("--llm", choices=("gemini", "anthropic", "openai", "ollama"), help="also run this LLM")
    parser.add_argument("--cache", default=str(Path(tempfile.gettempdir()) / "kitwise-reader-cache.json"))
    parser.add_argument("--delay", type=float, default=4.5, help="seconds between LLM calls (free tiers)")
    parser.add_argument("--set", choices=("A", "B", "C"), help="only this set of listings")
    parser.add_argument("--show", action="store_true", help="print every detail that is not correct")
    parser.add_argument(
        "--cached-only",
        action="store_true",
        help="make no LLM calls: score only the listings with a cached answer (all readers, same listings)",
    )
    args = parser.parse_args(argv)

    cases = [case for case in json.loads(CASES.read_text(encoding="utf-8"))["cases"] if args.set in (None, case["set"])]
    store = Store(store_path(), read_only=True)
    vocab = Vocabulary.from_store(store)
    kinds = vocab.product_kinds
    readers = ["rules"]
    cache: dict = {}
    cache_path = Path(args.cache)
    if args.llm:
        _load_env_file()
        if not provider_available(args.llm):
            print("%s is not available: set its API key (for Gemini, GEMINI_API_KEY in kitwise.env)." % args.llm)
            return 2
        readers += [args.llm + " alone", args.llm + " + rules"]
        if cache_path.is_file():
            cache = json.loads(cache_path.read_text(encoding="utf-8"))

    totals = {(case_set, reader): dict.fromkeys(VERDICTS, 0) for case_set in "ABC" for reader in readers}
    failures = 0
    misses: list[str] = []
    models: dict[str, int] = {}
    if args.llm and args.cached_only:
        cases = [case for case in cases if _cached(args.llm, case["text"], cache) is not None]
        print("Scoring the %d listings with a cached %s answer; no calls." % (len(cases), args.llm))
    for number, case in enumerate(cases, start=1):
        rules = parse_listing("H", case["text"], vocab)
        readings = {"rules": rules}
        if args.llm:
            if not args.cached_only:
                print("[%d/%d] %s" % (number, len(cases), case["text"][:70]), flush=True)
            answered = _ask(args.llm, case["text"], cache, args.delay)
            if answered is None:
                failures += 1
                readings[args.llm + " alone"] = _empty(rules, "failed")
                readings[args.llm + " + rules"] = rules
            else:
                model, answer = answered
                models[model] = models.get(model, 0) + 1
                label = args.llm + ":" + model
                kept, ignored = grounded(validate_items(answer), case["text"])
                alone = parse_listing_from_items("H", case["text"], kept, vocab, label)
                readings[args.llm + " alone"] = alone
                readings[args.llm + " + rules"] = merge_parses(rules, alone, kept, ignored, vocab, label)
            cache_path.write_text(json.dumps(cache, indent=1, ensure_ascii=False), encoding="utf-8")
        for reader, parsed in readings.items():
            for detail, verdict, got in score(parsed, case, kinds):
                totals[(case["set"], reader)][verdict] += 1
                if verdict != "correct" and (args.show or verdict == "wrong"):
                    misses.append("%-16s %-7s %-12s %-8s read %-18s | %s" % (
                        reader, verdict, detail, "set " + case["set"], got, case["text"][:60]))

    print()
    print("%-18s %-5s %8s %8s %8s %8s" % ("reader", "set", *VERDICTS))
    for case_set in "ABC":
        for reader in readers:
            row = totals[(case_set, reader)]
            if sum(row.values()):
                print("%-18s %-5s %8d %8d %8d %8d" % (reader, case_set, *(row[verdict] for verdict in VERDICTS)))
    if args.llm:
        print("\nModels that answered: %s" % ", ".join("%s %d" % item for item in sorted(models.items())))
        print("LLM calls that failed (counted as no reading): %d" % failures)
    if misses:
        print("\nDetails that were not read correctly:" if args.show else "\nWrong details:")
        for line in misses:
            print("  " + line)
    store.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
