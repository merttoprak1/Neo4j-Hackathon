from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from kitwise.parser_rules import Vocabulary, normalize, parse_listing
from kitwise.queries import (
    CREATE_ADAPTERS,
    CREATE_ALIASES,
    CREATE_BATTERIES,
    CREATE_BATTERY_SUPPORT,
    CREATE_BATTERY_STANDARDS,
    CREATE_BODIES,
    CREATE_BODY_EXTRA_MOUNTS,
    CREATE_BODY_4K_NEEDS,
    CREATE_BRANDS,
    CREATE_CARD_FORMATS,
    CREATE_CARD_RATINGS,
    CREATE_CHARGERS,
    CREATE_IMAGE_CIRCLE_COVERS,
    CREATE_KITS,
    CREATE_LENSES,
    CREATE_LISTINGS,
    CREATE_MEMORY_CARDS,
    CREATE_MOUNTS,
    CREATE_OFFERS,
    CREATE_SENSOR_FORMATS,
    CREATE_SPEED_CLASSES,
    CREATE_SPEED_CLASS_MEETS,
    CREATE_SUGGESTIONS,
    CREATE_UNRESOLVED,
    SCHEMA_STATEMENTS,
)
from kitwise.store import Store

_PRODUCT_GROUPS = ("bodies", "lenses", "adapters", "batteries", "chargers", "memory_cards")


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _alias_rows(catalog: dict) -> list[dict]:
    """Return sorted, de-duplicated ``{text, product_id}`` alias rows."""
    seen: set[tuple[str, str]] = set()
    rows: list[dict] = []

    def add(text: str, product_id: str) -> None:
        key = (text, product_id)
        if key in seen:
            return
        seen.add(key)
        rows.append({"text": text, "product_id": product_id})

    for group in _PRODUCT_GROUPS:
        for product in catalog[group]:
            for alias in product["aliases"]:
                add(normalize(alias), product["id"])
    for entry in catalog["ambiguous_aliases"]:
        text = normalize(entry["alias"])
        for product_id in entry["products"]:
            add(text, product_id)
    rows.sort(key=lambda row: (row["text"], row["product_id"]))
    return rows


def _load(store: Store, catalog: dict, listings_doc: dict) -> None:
    """Write the catalog, parsed seed listings and kits. Each call autocommits."""
    for statement in SCHEMA_STATEMENTS:
        store.run(statement)
    store.run(CREATE_BRANDS, {"rows": catalog["brands"]})
    store.run(CREATE_MOUNTS, {"rows": catalog["mounts"]})
    store.run(CREATE_SENSOR_FORMATS, {"rows": catalog["sensor_formats"]})
    store.run(CREATE_IMAGE_CIRCLE_COVERS, {"pairs": catalog["image_circle_covers"]})
    store.run(CREATE_BATTERY_STANDARDS, {"rows": catalog["battery_standards"]})
    store.run(CREATE_CARD_FORMATS, {"rows": catalog["card_formats"]})
    store.run(CREATE_SPEED_CLASSES, {"rows": catalog["speed_classes"]})
    store.run(CREATE_SPEED_CLASS_MEETS, {"pairs": catalog["speed_class_meets"]})
    store.run(CREATE_BODIES, {"rows": catalog["bodies"]})
    store.run(CREATE_BODY_EXTRA_MOUNTS, {"rows": catalog["bodies"]})
    store.run(CREATE_LENSES, {"rows": catalog["lenses"]})
    store.run(CREATE_ADAPTERS, {"rows": catalog["adapters"]})
    store.run(CREATE_BATTERIES, {"rows": catalog["batteries"]})
    store.run(CREATE_BATTERY_SUPPORT, {"rows": catalog["battery_support"]})
    store.run(CREATE_CHARGERS, {"rows": catalog["chargers"]})
    store.run(CREATE_MEMORY_CARDS, {"rows": catalog["memory_cards"]})
    store.run(CREATE_BODY_4K_NEEDS, {"rows": catalog["bodies"]})
    store.run(CREATE_CARD_RATINGS, {"rows": catalog["memory_cards"]})
    store.run(CREATE_ALIASES, {"rows": _alias_rows(catalog)})

    vocab = Vocabulary.from_store(store)
    parsed = [
        parse_listing(seed["id"], seed["raw_text"], vocab) for seed in listings_doc["listings"]
    ]
    store.run(CREATE_LISTINGS, {"rows": [
        {
            "id": item["id"],
            "title": item["title"],
            "raw_text": item["raw_text"],
            "price_usd": item["price_usd"],
            "parser": item["parser"],
            "source": seed["source"],
            "excluded": item["excluded"],
        }
        for seed, item in zip(listings_doc["listings"], parsed)
    ]})
    offer_rows: list[dict] = []
    unresolved_rows: list[dict] = []
    suggestion_rows: list[dict] = []
    for item in parsed:
        for offer in item["offers"]:
            offer_rows.append({
                "listing_id": item["id"],
                "product_id": offer["product_id"],
                "position": offer["position"],
                "includes": offer["includes"],
            })
        for mention in item["unresolved"]:
            unresolved_rows.append({
                "listing_id": item["id"],
                "id": mention["id"],
                "text": mention["text"],
                "kind_hint": mention["kind_hint"],
                "reason": mention["reason"],
                "candidates": mention["candidates"],
            })
            for rank, product_id in enumerate(mention["suggestions"]):
                suggestion_rows.append({
                    "unresolved_id": mention["id"],
                    "product_id": product_id,
                    "rank": rank,
                })
    store.run(CREATE_OFFERS, {"rows": offer_rows})
    store.run(CREATE_UNRESOLVED, {"rows": unresolved_rows})
    store.run(CREATE_SUGGESTIONS, {"rows": suggestion_rows})
    store.run(CREATE_KITS, {"rows": listings_doc["kits"]})


def _summary(store: Store, target: Path) -> dict:
    stats = store.stats()
    return {
        "store": str(target),
        "nodes": stats["nodes"],
        "relationships": stats["relationships"],
        "labels": stats["labels"],
        "relationship_types": stats["relationship_types"],
        "fingerprint": store.fingerprint(),
    }


def main(argv: list[str] | None = None) -> int:
    """Build a Relate store from the seed files. Return a process exit code."""
    parser = argparse.ArgumentParser(description="Build the KITWISE Relate store.")
    parser.add_argument("--out", default="data/kitwise.rl")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    out = Path(args.out)
    if not args.out.endswith(".rl"):
        print("error: --out must end in .rl", file=sys.stderr)
        return 2
    if out.exists() and not args.force:
        print("error: " + str(out) + " exists; pass --force to replace it", file=sys.stderr)
        return 2
    # The temp name must end in .rl: Relate uses the suffix to choose a file store.
    temp = out.parent / (".building-" + out.stem + ".rl")
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        if temp.exists():
            temp.unlink()
        catalog = _read_json(REPO_ROOT / "data" / "seed" / "catalog.json")
        listings_doc = _read_json(REPO_ROOT / "data" / "seed" / "listings.json")
        with Store(str(temp), read_only=False) as store:
            _load(store, catalog, listings_doc)
            summary = _summary(store, out)
        temp.replace(out)
    except Exception as exc:
        print(exc, file=sys.stderr)
        return 1
    json.dump(summary, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
