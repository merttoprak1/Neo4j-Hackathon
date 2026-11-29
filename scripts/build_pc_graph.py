"""Build the PC parts Relate store (``data/pc.rl``) from ``data/seed/pc_catalog.json``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from kitwise.parser_rules import normalize
from kitwise.pc import queries as q
from kitwise.pc.parser import parse_pc_listing, pc_vocabulary
from kitwise.queries import (
    CREATE_ALIASES,
    CREATE_KITS,
    CREATE_LISTINGS,
    CREATE_OFFERS,
    CREATE_SUGGESTIONS,
    CREATE_UNRESOLVED,
)
from kitwise.store import Store

PRODUCT_GROUPS = ("cpus", "motherboards", "memory", "gpus", "psus", "cases", "coolers", "storage")


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def alias_rows(catalog: dict) -> list[dict]:
    """Return sorted, de-duplicated ``{text, product_id}`` alias rows."""
    seen: set[tuple[str, str]] = set()
    rows: list[dict] = []

    def add(text: str, product_id: str) -> None:
        if (text, product_id) not in seen:
            seen.add((text, product_id))
            rows.append({"text": text, "product_id": product_id})

    for group in PRODUCT_GROUPS:
        for product in catalog[group]:
            for alias in product["aliases"]:
                add(normalize(alias), product["id"])
    for entry in catalog["ambiguous_aliases"]:
        for product_id in entry["products"]:
            add(normalize(entry["alias"]), product_id)
    rows.sort(key=lambda row: (row["text"], row["product_id"]))
    return rows


def load_catalog(store: Store, catalog: dict) -> None:
    """Write the catalog: reference nodes first, then products, then aliases."""
    for statement in q.SCHEMA_STATEMENTS:
        store.run(statement)
    store.run(q.CREATE_BRANDS, {"rows": catalog["brands"]})
    store.run(q.CREATE_SOCKETS, {"rows": catalog["sockets"]})
    store.run(q.CREATE_CPU_GENERATIONS, {"rows": catalog["cpu_generations"]})
    store.run(q.CREATE_CHIPSETS, {"rows": catalog["chipsets"]})
    store.run(q.CREATE_CHIPSET_SUPPORT, {"rows": catalog["chipset_support"]})
    store.run(q.CREATE_MEMORY_TYPES, {"rows": catalog["memory_types"]})
    store.run(q.CREATE_FORM_FACTORS, {"rows": catalog["form_factors"]})
    store.run(q.CREATE_PSU_FORM_FACTORS, {"rows": catalog["psu_form_factors"]})
    store.run(q.CREATE_STORAGE_INTERFACES, {"rows": catalog["storage_interfaces"]})
    store.run(q.CREATE_GPU_CHIPS, {"rows": catalog["gpu_chips"]})
    store.run(q.CREATE_COOLERS, {"rows": catalog["coolers"]})
    store.run(q.CREATE_CPUS, {"rows": catalog["cpus"]})
    store.run(q.CREATE_MOTHERBOARDS, {"rows": catalog["motherboards"]})
    store.run(q.CREATE_MEMORY, {"rows": catalog["memory"]})
    store.run(q.CREATE_GPUS, {"rows": catalog["gpus"]})
    store.run(q.CREATE_PSUS, {"rows": catalog["psus"]})
    store.run(q.CREATE_CASES, {"rows": catalog["cases"]})
    store.run(q.CREATE_STORAGE, {"rows": catalog["storage"]})
    store.run(CREATE_ALIASES, {"rows": alias_rows(catalog)})


def load_listings(store: Store, listings_doc: dict) -> None:
    """Parse the seed listings with the rules parser and store them with the demo kits."""
    vocab = pc_vocabulary(store)
    parsed = [parse_pc_listing(seed["id"], seed["raw_text"], vocab) for seed in listings_doc["listings"]]
    store.run(CREATE_LISTINGS, {"rows": [
        {
            "id": item["id"], "title": item["title"], "raw_text": item["raw_text"],
            "price_usd": item["price_usd"], "parser": item["parser"], "source": seed["source"],
            "excluded": item["excluded"],
        }
        for seed, item in zip(listings_doc["listings"], parsed)
    ]})
    offers, unresolved, suggestions = [], [], []
    for item in parsed:
        for offer in item["offers"]:
            offers.append({"listing_id": item["id"], "product_id": offer["product_id"],
                           "position": offer["position"], "includes": offer["includes"]})
        for mention in item["unresolved"]:
            unresolved.append({"listing_id": item["id"], "id": mention["id"], "text": mention["text"],
                               "kind_hint": mention["kind_hint"], "reason": mention["reason"],
                               "candidates": mention["candidates"]})
            for rank, product_id in enumerate(mention["suggestions"]):
                suggestions.append({"unresolved_id": mention["id"], "product_id": product_id, "rank": rank})
    store.run(CREATE_OFFERS, {"rows": offers})
    store.run(CREATE_UNRESOLVED, {"rows": unresolved})
    store.run(CREATE_SUGGESTIONS, {"rows": suggestions})
    store.run(CREATE_KITS, {"rows": listings_doc["kits"]})


def main(argv: list[str] | None = None) -> int:
    """Build the PC parts store from the seed files. Return a process exit code."""
    parser = argparse.ArgumentParser(description="Build the KITWISE PC parts Relate store.")
    parser.add_argument("--out", default="data/pc.rl")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    out = Path(args.out)
    if not args.out.endswith(".rl"):
        print("error: --out must end in .rl", file=sys.stderr)
        return 2
    if out.exists() and not args.force:
        print("error: " + str(out) + " exists; pass --force to replace it", file=sys.stderr)
        return 2
    temp = out.parent / (".building-" + out.stem + ".rl")
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        if temp.exists():
            temp.unlink()
        catalog = _read_json(REPO_ROOT / "data" / "seed" / "pc_catalog.json")
        listings_doc = _read_json(REPO_ROOT / "data" / "seed" / "pc_listings.json")
        with Store(str(temp), read_only=False) as store:
            load_catalog(store, catalog)
            load_listings(store, listings_doc)
            stats = store.stats()
            summary = {
                "store": str(out), "nodes": stats["nodes"], "relationships": stats["relationships"],
                "labels": stats["labels"], "relationship_types": stats["relationship_types"],
                "fingerprint": store.fingerprint(),
            }
        temp.replace(out)
    except Exception as exc:
        print(exc, file=sys.stderr)
        return 1
    json.dump(summary, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
