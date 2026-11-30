from __future__ import annotations

from typing import Any

from kitwise.queries import (
    BATTERY_REQUIREMENT,
    BODY_SUGGESTIONS,
    CANDIDATE_FIT,
    CHARGING_REQUIREMENT,
    CHEAPEST_FIXES,
    INCOMPATIBLE_ITEMS,
    KIT_COST,
    KIT_LISTINGS,
    KIT_PRODUCTS,
    KIT_SUBGRAPH,
    LENS_REQUIREMENT,
    MEMORY_CARD_REQUIREMENT,
)

_REQUIREMENTS = ("lens", "battery", "charging", "memory_card")
_KIND_LABELS = {
    "battery": "battery",
    "charger": "charger",
    "memory_card": "memory card",
    "adapter": "adapter",
    "lens": "lens",
    "body": "camera body",
}


def _price(value: Any) -> float | None:
    if value is None:
        return None
    return float(value)


# When and where the catalog's price ranges come from (docs/price-sources.md). Asking prices are the
# listings live on the collection day; sold prices reach back 30 or 90 days from it.
PRICES = {
    "kind": "used",
    "region": "US",
    "period_start": "2026-08-31",
    "period_end": "2026-11-29",
    "collected": "2026-11-29",
    "note": "Used-price ranges from US listings, collected 29 November 2026; the sold prices behind them go back to 31 August 2026.",
}


def _money(amount: float) -> str:
    """Render a dollar amount as ``$1,234`` with no decimals."""
    return "$" + format(int(round(float(amount))), ",")


def _money_range(low: float, high: float) -> str:
    """Render a price range as ``$1,150–1,650``, or one amount when both ends are equal."""
    if int(round(float(low))) == int(round(float(high))):
        return _money(low)
    return _money(low) + "\u2013" + format(int(round(float(high))), ",")


def _price_range(row: dict, prefix: str = "used_price") -> dict:
    """Return the ``*_low_usd`` and ``*_high_usd`` fields of a query row as floats."""
    return {
        prefix + "_low_usd": float(row.get(prefix + "_low_usd") or 0.0),
        prefix + "_high_usd": float(row.get(prefix + "_high_usd") or 0.0),
    }


def _listing_id(listing: dict) -> str:
    if listing.get("listing_id"):
        return str(listing["listing_id"])
    return str(listing["id"])


def _offers(listing: dict) -> list[dict]:
    return [offer for offer in (listing.get("offers") or []) if offer]


def _mentions(listing: dict) -> list[dict]:
    return [item for item in (listing.get("unresolved") or []) if item]


def _index_by_body(rows: list[dict]) -> dict[str, dict]:
    return {row["body_id"]: row for row in rows}


def _load_products(store: Any, product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    rows = store.run(KIT_PRODUCTS, {"product_ids": product_ids})
    return {row["product_id"]: row for row in rows}


def _listing_ids_for(listings: list[dict], product_id: str) -> list[str]:
    found: list[str] = []
    for listing in listings:
        listing_id = _listing_id(listing)
        for offer in _offers(listing):
            if offer.get("product_id") == product_id and listing_id not in found:
                found.append(listing_id)
    return found


def _first_needs_adapter(pairs: list[dict]) -> dict | None:
    for pair in pairs:
        if pair.get("status") == "NEEDS_ADAPTER":
            return pair
    return None


def _lens_reason(best: dict | None, pairs: list[dict]) -> str:
    if best:
        return str(best["route"])
    if _first_needs_adapter(pairs):
        return "adapter_needed"
    return "none_in_kit"


def _lens_evidence(best: dict | None, pairs: list[dict]) -> list:
    if best:
        return list(best.get("evidence") or [])
    needed = _first_needs_adapter(pairs)
    if needed:
        return list(needed.get("evidence") or [])
    return []


def _lens_detail(row: dict, best: dict | None, pairs: list[dict]) -> str:
    body = row["body_name"]
    mount = row["mount_name"]
    if best:
        lens = best["lens_name"]
        adapter = best.get("adapter_name")
        if best.get("route") == "direct":
            text = f"{lens} mounts directly on {body} ({mount})."
        else:
            text = f"{lens} fits {body} through {adapter}."
        for caveat in best.get("caveats") or []:
            if caveat == "crop_mode":
                text += " It is an APS-C lens on a full-frame body, so the camera shoots in crop mode."
            elif caveat == "af_limited":
                text += f" Autofocus through {adapter} can be slow or limited."
            elif caveat == "manual_focus_only" and adapter:
                text += f" {lens} has no focus motor, so through {adapter} it is manual focus only."
            elif caveat == "manual_focus_only":
                text += f" {lens} has no focus motor and {body} cannot drive it, so it is manual focus only."
            elif caveat == "af_p_limited":
                text += (f" {body} supports AF-P lenses only with limits: it needs current firmware, "
                         "and some lens controls, such as VR on or off, may not work.")
        return text
    if row["status"] == "UNKNOWN":
        return (
            "A lens or adapter in these listings could not be identified, "
            "so KITWISE will not guess whether it fits."
        )
    needed = _first_needs_adapter(pairs)
    if needed:
        return f"{needed['lens_name']} needs {needed['needed_adapter_name']} to fit {body}."
    blocked = next((pair for pair in pairs if pair.get("af_p_blocked")), None)
    if blocked:
        return f"{blocked['lens_name']} is an AF-P lens, and {body} cannot focus it, even manually."
    if pairs:
        return f"No lens in this kit fits {body} ({mount}), even with an adapter."
    return f"There is no lens in this kit for {body} ({mount})."


def _battery_detail(row: dict) -> str:
    reason = row["reason"]
    body = row["body_name"]
    standard = row["standard_name"]
    item = row.get("item_name")
    models = " or ".join(row.get("supported_models") or [])
    if reason == "limited_battery":
        return f"{item} powers {body}, with limits on some camera functions."
    if reason == "kit_item":
        return f"{item} is a {standard} battery, which {body} uses."
    if reason == "included_with_body":
        return f"The {body} listing includes a battery ({standard})."
    if reason == "battery_model_unknown":
        return f"{body} lists a battery. Ask the seller for its exact model to check compatibility."
    if reason == "unresolved_mention":
        return f"A battery is mentioned, but KITWISE cannot tell which one or whether it is included. {body} needs {standard}."
    if models:
        return f"{body} needs a supported battery: {models}."
    return f"{body} needs a {standard} battery."


def _charging_detail(row: dict) -> str:
    reason = row["reason"]
    body = row["body_name"]
    standard = row["standard_name"]
    item = row.get("item_name")
    if reason == "kit_item":
        return f"{item} charges {standard} batteries."
    if reason == "included_with_body":
        return f"The {body} listing includes a charger."
    if reason == "battery_not_usb_chargeable":
        return f"No charger, and {row['usb_blocked_battery']} cannot be charged in {body} over USB."
    if reason == "usb_in_camera_only":
        return f"No charger, but {body} can charge its battery in camera over USB."
    if reason == "usb_with_supported_battery":
        return f"No charger. {body} can charge a supported battery in camera over USB."
    if reason == "unresolved_mention":
        return "A charger is mentioned, but KITWISE cannot tell which one or whether it is included."
    if reason == "usb_charging_unknown":
        return f"No charger, and KITWISE has no USB-charging record for {body}."
    return f"{body} cannot charge over USB and no charger is included."


def _memory_detail(row: dict) -> str:
    reason = row["reason"]
    body = row["body_name"]
    item = row.get("item_name")
    req = row.get("required_speed_4k")
    caveats = list(row.get("caveats") or [])
    if reason == "kit_item" and "too_slow_for_4k" in caveats:
        return f"{item} fits {body}, but it is rated below {req}, the minimum for 4K video."
    if reason == "kit_item" and "speed_unknown" in caveats and row.get("kit_format") == "cf":
        return (f"{item} fits {body}, but its speed is unknown; "
                "4K video on a CompactFlash card needs UDMA 7, 100 MB/s or faster.")
    if reason == "kit_item" and "speed_unknown" in caveats:
        return f"{item} fits {body}, but its speed rating is unknown; 4K video needs {req} or faster."
    if reason == "kit_item":
        return f"{item} fits {body}."
    if reason == "card_format_unknown":
        formats = " or ".join(row.get("accepted_formats") or [])
        return f"The {body} listing includes a memory card. Ask the seller for its format. {body} accepts {formats}."
    if reason == "unresolved_mention":
        return "A memory card is mentioned, but KITWISE cannot tell which one or whether it is included."
    formats = " or ".join(row.get("accepted_formats") or [])
    sentence = f"{body} needs a memory card: {formats}."
    if req is not None:
        sentence += f" For 4K video, an SD card must be {req} or faster."
    return sentence


def _lens_view(row: dict, fix: dict | None) -> dict:
    pairs = [pair for pair in (row.get("pairs") or []) if pair]
    best = row.get("best")
    caveats = list(best.get("caveats") or []) if best else []
    return {
        "requirement": "lens",
        "status": row["status"],
        "reason": _lens_reason(best, pairs),
        "caveats": caveats,
        "detail": _lens_detail(row, best, pairs),
        "evidence": _lens_evidence(best, pairs),
        "pairs": pairs,
        "fix": fix,
    }


def _battery_view(row: dict, fix: dict | None) -> dict:
    return {
        "requirement": "battery",
        "status": row["status"],
        "reason": row["reason"],
        "caveats": ["limited_battery"] if row["reason"] == "limited_battery" else [],
        "detail": _battery_detail(row),
        "evidence": list(row.get("evidence") or []),
        "fix": fix,
    }


def _charging_view(row: dict, fix: dict | None) -> dict:
    return {
        "requirement": "charging",
        "status": row["status"],
        "reason": row["reason"],
        "caveats": [],
        "detail": _charging_detail(row),
        "evidence": list(row.get("evidence") or []),
        "fix": fix,
    }


def _memory_view(row: dict, fix: dict | None) -> dict:
    return {
        "requirement": "memory_card",
        "status": row["status"],
        "reason": row["reason"],
        "caveats": list(row.get("caveats") or []),
        "detail": _memory_detail(row),
        "evidence": list(row.get("evidence") or []),
        "required_speed_4k": row.get("required_speed_4k"),
        "fix": fix,
    }


def _fix_label(fix: dict, body_name: str, products: dict[str, dict]) -> str:
    price = _money_range(fix["used_price_low_usd"], fix["used_price_high_usd"])
    if fix["action"] == "buy_adapter":
        lens_name = products[fix["for_product_id"]]["name"]
        return f"Buy {fix['name']} (~{price}) so {lens_name} fits {body_name}"
    return f"Buy {fix['name']} (~{price}) for {body_name}"


def _ask_seller(item: dict, candidate_names: list[str]) -> str:
    reason = item.get("reason")
    if reason == "ambiguous" and len(candidate_names) == 1:
        # "Z5 with 24-50mm lens": a focal length alone is not a product, but one catalog lens fits
        return (f"Ask the seller to confirm the lens is the {candidate_names[0]}: it is the only lens in the "
                f"KITWISE catalog that matches '{item.get('text')}' and mounts on this camera.")
    if reason == "ambiguous":
        return "Ask the seller which version it is: " + " or ".join(candidate_names) + "."
    if reason == "body_condition":
        return "Ask the seller to demonstrate that the camera powers on and can take a photo."
    if reason == "not_for_sale":
        return f"Check that this is really for sale: the listing says '{item.get('text')}'."
    if reason == "item_condition":
        name = candidate_names[0] if candidate_names else "the item"
        return f"Ask the seller to confirm that {name} works. The listing says: '{item.get('text')}'."
    if reason == "usb_charging_unknown":
        return f"Ask the seller whether a compatible battery charger comes with the {item['text']}."
    if reason == "unknown_variant":
        return f"Ask the seller to confirm the exact model: '{item.get('text')}'. KITWISE has no catalog entry for this variant."
    if reason == "battery_model_unknown":
        return "Ask the seller for the exact battery model."
    if reason == "card_format_unknown":
        return "Ask the seller for the memory card format."
    if reason == "unclear":
        label = _KIND_LABELS.get(item.get("kind_hint"), item.get("kind_hint") or "item")
        return f"Ask the seller whether the {label} is included. The listing says: '{item.get('text')}'."
    if reason == "generic_without_body":
        label = _KIND_LABELS.get(item.get("kind_hint"), item.get("kind_hint") or "item")
        return f"Ask the seller which camera the {label} is for."
    text = item.get("text") or ""
    if reason == "no_match" and item.get("kind_hint") == "lens" and not any(ch.isdigit() for ch in text):
        return f"Ask the seller which lens comes with it: the listing says '{text}' but does not name the model."
    return f"Ask the seller for the exact model of '{text}'."


def _fit_rows(
    store: Any,
    candidate_ids: list[str],
    body_ids: list[str],
    product_ids: list[str],
) -> list[dict]:
    if not candidate_ids or not body_ids:
        return []
    return store.run(
        CANDIDATE_FIT,
        {
            "candidate_ids": candidate_ids,
            "body_ids": body_ids,
            "product_ids": product_ids,
        },
    )


def _fits_for(rows: list[dict], product_id: str, body_ids: list[str]) -> list[dict]:
    by_body = {row["body_id"]: row for row in rows if row["product_id"] == product_id}
    fits = []
    for body_id in body_ids:
        row = by_body.get(body_id)
        if row is None:
            continue
        fits.append(
            {
                "body_id": row["body_id"],
                "body_name": row["body_name"],
                "outcome": row["outcome"],
            }
        )
    return fits


def _named_products(products: dict[str, dict], product_ids: list[str]) -> list[dict]:
    named = []
    for product_id in product_ids:
        product = products.get(product_id)
        if product is None:
            continue
        named.append({"product_id": product_id, "name": product["name"]})
    return named


def _unknown_view(
    store: Any,
    item: dict,
    body_ids: list[str],
    product_ids: list[str],
) -> dict:
    candidate_ids = [str(product_id) for product_id in (item.get("candidates") or [])]
    suggestion_ids = [str(product_id) for product_id in (item.get("suggestions") or [])]
    catalog = _load_products(store, _distinct(candidate_ids + suggestion_ids))
    candidates = _named_products(catalog, candidate_ids)
    what_if_rows = _fit_rows(store, candidate_ids, body_ids, product_ids)
    suggestion_rows = _fit_rows(store, suggestion_ids, body_ids, product_ids)
    what_if = [
        {
            "product_id": row["product_id"],
            "name": row["name"],
            "body_id": row["body_id"],
            "body_name": row["body_name"],
            "outcome": row["outcome"],
        }
        for row in what_if_rows
    ]
    did_you_mean = []
    for product_id in suggestion_ids:
        product = catalog.get(product_id)
        if product is None:
            continue
        did_you_mean.append(
            {
                "product_id": product_id,
                "name": product["name"],
                "fit": _fits_for(suggestion_rows, product_id, body_ids) if body_ids else [],
            }
        )
    return {
        "id": item.get("id"),
        "listing_id": item["listing_id"],
        "text": item.get("text"),
        "kind_hint": item.get("kind_hint"),
        "reason": item.get("reason"),
        "candidates": candidates,
        "ask_seller": _ask_seller(item, [candidate["name"] for candidate in candidates]),
        "what_if": what_if,
        "did_you_mean": did_you_mean,
    }


def _distinct(values: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        ordered.append(value)
    return ordered


def _verdict(body_ids: list[str], requirements: list[dict], has_unresolved_body: bool) -> str:
    if not body_ids:
        if has_unresolved_body:
            return "UNKNOWN"
        return "NO_BODY"
    if any(item["status"] == "MISSING" for item in requirements):
        return "NEEDS_PARTS"
    if has_unresolved_body or any(item["status"] == "UNKNOWN" for item in requirements):
        return "UNKNOWN"
    return "READY"


def _headline(
    verdict: str,
    missing_count: int,
    unknown_count: int,
    fixes_range: tuple[float, float],
    recognized: bool,
    requirements: list[dict],
    has_incompatible_items: bool,
) -> str:
    if verdict == "READY":
        if has_incompatible_items:
            return "Ready for basic shooting. Some listed items are incompatible."
        if unknown_count:
            return "Ready for basic shooting. Some listed items still need confirmation."
        caveats = {caveat for item in requirements for caveat in item["caveats"]}
        if "too_slow_for_4k" in caveats:
            return "Ready for photos. 4K video needs a faster card."
        if "speed_unknown" in caveats:
            return "Ready for photos. Confirm the card speed for 4K video."
        if any(item["status"] == "WARN" for item in requirements):
            return "Ready for basic shooting. Review the limits below."
        return "Ready to shoot: every part in these listings works together."
    if verdict == "NEEDS_PARTS":
        noun = "part" if missing_count == 1 else "parts"
        return f"Not ready: {missing_count} {noun} missing, about {_money_range(*fixes_range)} more to complete."
    if verdict == "UNKNOWN":
        if unknown_count == 1:
            return "Can't confirm yet: 1 item needs an answer from the seller."
        return f"Can't confirm yet: {unknown_count} items need an answer from the seller."
    if not recognized:
        return "Nothing in these listings matches the KITWISE catalog."
    return "No camera body in these listings yet."


def _report_listings(listings: list[dict], products: dict[str, dict]) -> list[dict]:
    rendered = []
    for listing in listings:
        offers = []
        for offer in _offers(listing):
            product = products.get(offer["product_id"], {})
            offers.append(
                {
                    "product_id": offer["product_id"],
                    "name": product.get("name"),
                    "kind": product.get("kind"),
                    "includes": list(offer.get("includes") or []),
                }
            )
        unresolved = [
            {
                "text": item.get("text"),
                "kind_hint": item.get("kind_hint"),
                "reason": item.get("reason"),
            }
            for item in _mentions(listing)
        ]
        rendered.append(
            {
                "listing_id": _listing_id(listing),
                "title": listing.get("title") or "",
                "price_usd": _price(listing.get("price_usd")),
                "parser": listing.get("parser"),
                "excluded": list(listing.get("excluded") or []),
                "offers": offers,
                "unresolved": unresolved,
            }
        )
        if listing.get("read_as"):
            # A lens the rules parser read by its spec and the camera beside it ("24-70mm f4 lens").
            rendered[-1]["read_as"] = [
                dict(note, product_name=products.get(note["product_id"], {}).get("name"),
                     body_name=products.get(note.get("body_id"), {}).get("name"))
                for note in listing["read_as"]
            ]
        notes = listing.get("llm_notes")
        if notes:
            # What an LLM reading added or ignored, so the page can show it (spec §7.4).
            rendered[-1]["llm_notes"] = {
                "read_as": [
                    dict(note, product_name=products.get(note["product_id"], {}).get("name"))
                    for note in notes.get("read_as") or []
                ],
                "ignored": list(notes.get("ignored") or []),
            }
    return rendered


def _incompatible_detail(row: dict) -> str:
    name = row["name"]
    kind = row["kind"]
    evidence = [segment for segment in (row.get("evidence") or []) if segment]
    target = ""
    if evidence and len(evidence[0].get("nodes") or []) > 1:
        target = evidence[0]["nodes"][1]["name"]
    if kind == "lens" and row.get("af_p_unsupported"):
        return f"{name} is an AF-P lens; no body in this kit can focus it, even manually."
    if kind == "lens":
        return f"{name} uses the {target} mount; no body in this kit takes it, even with an adapter."
    if kind == "adapter":
        return f"{name} does not fit any body in this kit."
    if kind == "battery":
        if row.get("battery_model_mismatch"):
            return f"No body in this kit accepts the {name} model."
        return f"{name} is the {target} type; no body in this kit uses it."
    if kind == "charger":
        return f"{name} charges {target} batteries; no body in this kit uses them."
    if kind == "memory_card":
        return f"{name} uses the {target} format; no body in this kit takes it."
    return name


def _empty_cost() -> dict:
    return {
        "listed_total_usd": 0.0,
        "unpriced_listings": 0,
        "fixes_total_usd": 0.0,
        "fixes_low_usd": 0.0,
        "fixes_high_usd": 0.0,
        "estimated_total_usd": 0.0,
        "estimated_low_usd": 0.0,
        "estimated_high_usd": 0.0,
        "avoidable_spend_usd": 0.0,
    }


def kit_from_store(store: Any, kit_id: str) -> dict:
    """Build a demo kit from ``KIT_LISTINGS``.

    Raise ``KeyError`` when ``kit_id`` is not in the store.
    """
    rows = store.run(KIT_LISTINGS, {"kit_id": kit_id})
    if not rows:
        raise KeyError(kit_id)
    listings = []
    for row in rows:
        listings.append(
            {
                "listing_id": row["listing_id"],
                "title": row.get("title") or "",
                "raw_text": row.get("raw_text") or "",
                "price_usd": _price(row.get("price_usd")),
                "parser": row.get("parser"),
                "excluded": list(row.get("excluded") or []),
                "offers": [
                    {
                        "product_id": offer["product_id"],
                        "includes": list(offer.get("includes") or []),
                    }
                    for offer in (row.get("offers") or [])
                    if offer
                ],
                "unresolved": [dict(item) for item in (row.get("unresolved") or []) if item],
            }
        )
    return {
        "kit_id": kit_id,
        "kit_name": rows[0]["kit_name"],
        "source": "demo",
        "listings": listings,
    }


def kit_from_parsed(parsed: list[dict], name: str = "Pasted listings") -> dict:
    """Build a pasted-text kit from parser listings."""
    return {
        "kit_id": None,
        "kit_name": name,
        "source": "pasted",
        "listings": list(parsed),
    }


def confirm_kit(kit: dict, choices: dict[str, tuple[str, str]]) -> dict:
    """Return a copy with seller choices applied to the original ambiguous mentions.

    A choice maps a mention id to its displayed text and selected catalog product id.
    Raise ValueError if a choice no longer matches the listing or its candidates.
    """
    if not choices:
        return kit

    remaining = dict(choices)
    listings = []
    confirmed = []
    for listing in kit["listings"]:
        offers = list(_offers(listing))
        offered = {offer["product_id"] for offer in offers}
        unresolved = []
        for item in _mentions(listing):
            mention_id = item.get("id")
            choice = remaining.pop(mention_id, None)
            if choice is None:
                unresolved.append(item)
                continue
            original_text, product_id = choice
            if (
                item["reason"] != "ambiguous"
                or original_text != item["text"]
                or product_id not in (item.get("candidates") or [])
            ):
                raise ValueError("The chosen product is no longer a candidate for this listing.")
            if product_id not in offered:
                offers.append({"product_id": product_id, "position": len(offers), "includes": []})
                offered.add(product_id)
            confirmed.append(
                {
                    "mention_id": mention_id,
                    "listing_id": _listing_id(listing),
                    "text": original_text,
                    "product_id": product_id,
                }
            )
        listings.append(dict(listing, offers=offers, unresolved=unresolved))
    if remaining:
        raise ValueError("The listing no longer has the mention you selected.")
    return dict(kit, listings=listings, confirmations=confirmed)


def evaluate(store: Any, kit: dict) -> dict:
    """Return the kit report.

    Cypher decides compatibility, missing parts, and cost. Python applies the
    verdict precedence and fills the sentence templates.
    """
    listings = list(kit.get("listings") or [])
    product_ids: list[str] = []
    seen_products: set[str] = set()
    included: list[dict] = []
    unresolved: list[dict] = []
    for listing in listings:
        listing_id = _listing_id(listing)
        for offer in _offers(listing):
            product_id = offer["product_id"]
            if product_id not in seen_products:
                seen_products.add(product_id)
                product_ids.append(product_id)
            for kind in offer.get("includes") or []:
                included.append({"body_id": product_id, "kind": kind, "listing_id": listing_id})
        for item in _mentions(listing):
            tagged = dict(item)
            tagged["listing_id"] = listing_id
            unresolved.append(tagged)
    unresolved_kinds = sorted(
        {item["kind_hint"] for item in unresolved if item.get("kind_hint")}
    )
    has_unresolved_body = any(item.get("kind_hint") == "body" for item in unresolved)

    product_rows = store.run(KIT_PRODUCTS, {"product_ids": product_ids}) if product_ids else []
    products = {row["product_id"]: row for row in product_rows}
    body_ids = [row["product_id"] for row in product_rows if row["kind"] == "body"]

    lens_rows: dict[str, dict] = {}
    battery_rows: dict[str, dict] = {}
    charging_rows: dict[str, dict] = {}
    memory_rows: dict[str, dict] = {}
    incompatible_rows: list[dict] = []
    if body_ids:
        base = {
            "product_ids": product_ids,
            "body_ids": body_ids,
            "included": included,
            "unresolved_kinds": unresolved_kinds,
        }
        lens_rows = _index_by_body(store.run(LENS_REQUIREMENT, base))
        battery_rows = _index_by_body(store.run(BATTERY_REQUIREMENT, base))
        charging_rows = _index_by_body(store.run(CHARGING_REQUIREMENT, base))
        memory_rows = _index_by_body(store.run(MEMORY_CARD_REQUIREMENT, base))
        incompatible_rows = store.run(INCOMPATIBLE_ITEMS, base)

    requirement_rows = {
        "lens": lens_rows,
        "battery": battery_rows,
        "charging": charging_rows,
        "memory_card": memory_rows,
    }
    needs = []
    for body_id in body_ids:
        for requirement in _REQUIREMENTS:
            if requirement_rows[requirement][body_id]["status"] == "MISSING":
                needs.append({"body_id": body_id, "requirement": requirement})

    body_names = {
        body_id: lens_rows[body_id]["body_name"] for body_id in body_ids
    }
    fixes: list[dict] = []
    fixes_by: dict[tuple[str, str], dict] = {}
    if needs:
        for row in store.run(CHEAPEST_FIXES, {"needs": needs, "product_ids": product_ids}):
            fix = row.get("fix")
            if not fix:
                continue
            item = {
                "body_id": row["body_id"],
                "requirement": row["requirement"],
                "product_id": fix["product_id"],
                "name": fix["name"],
                "kind": fix["kind"],
                "used_price_usd": float(fix["used_price_usd"]),
                **_price_range(fix),
                "price_basis": fix.get("price_basis"),
                "action": fix["action"],
                "for_product_id": fix.get("for_product_id"),
                "label": _fix_label(fix, body_names[row["body_id"]], products),
            }
            fixes.append(item)
            fixes_by[(row["body_id"], row["requirement"])] = item

    bodies = []
    requirements: list[dict] = []
    for body_id in body_ids:
        views = [
            _lens_view(lens_rows[body_id], fixes_by.get((body_id, "lens"))),
            _battery_view(battery_rows[body_id], fixes_by.get((body_id, "battery"))),
            _charging_view(charging_rows[body_id], fixes_by.get((body_id, "charging"))),
            _memory_view(memory_rows[body_id], fixes_by.get((body_id, "memory_card"))),
        ]
        requirements.extend(views)
        bodies.append(
            {
                "body_id": body_id,
                "name": body_names[body_id],
                "requirements": views,
            }
        )

    for kind, rows, reason in (
        ("battery", battery_rows, "battery_model_unknown"),
        ("memory_card", memory_rows, "card_format_unknown"),
    ):
        for row in rows.values():
            if row["reason"] == reason:
                unresolved.append(
                    {
                        "listing_id": row["bundled_listing_id"],
                        "kind_hint": kind,
                        "text": _KIND_LABELS[kind],
                        "reason": reason,
                    }
                )
    for body_id, row in charging_rows.items():
        if row["reason"] == "usb_charging_unknown":
            unresolved.append({
                "listing_id": _listing_ids_for(listings, body_id)[0],
                "kind_hint": "charger",
                "text": row["body_name"],
                "reason": row["reason"],
            })
    unknowns = [_unknown_view(store, item, body_ids, product_ids) for item in unresolved]
    if body_ids:
        body_suggestions: list[dict] = []
    else:
        body_suggestions = []
        for row in store.run(BODY_SUGGESTIONS, {"product_ids": product_ids}):
            body_suggestions.append(
                {
                    "body_id": row["body_id"],
                    "body_name": row["body_name"],
                    "used_price_usd": float(row["used_price_usd"]),
                    **_price_range(row),
                    "direct_lens_ids": list(row.get("direct_lens_ids") or []),
                    "adapter_lens_ids": list(row.get("adapter_lens_ids") or []),
                    "usable_lenses": int(row["usable_lenses"]),
                }
            )

    incompatible_items = []
    for row in incompatible_rows:
        incompatible_items.append(
            {
                "product_id": row["product_id"],
                "name": row["name"],
                "kind": row["kind"],
                "listing_ids": _listing_ids_for(listings, row["product_id"]),
                "detail": _incompatible_detail(row),
                "evidence": [segment for segment in (row.get("evidence") or []) if segment],
            }
        )

    cost_rows = store.run(
        KIT_COST,
        {
            "listings": [
                {
                    "listing_id": _listing_id(listing),
                    "price_usd": _price(listing.get("price_usd")),
                    "product_ids": [offer["product_id"] for offer in _offers(listing)],
                    "unresolved_count": len(_mentions(listing)),
                }
                for listing in listings
            ],
            "fix_product_ids": [fix["product_id"] for fix in fixes],
            "incompatible_ids": [item["product_id"] for item in incompatible_items],
        },
    )
    cost_row = cost_rows[0] if cost_rows else _empty_cost()
    verdict = _verdict(body_ids, requirements, has_unresolved_body)
    missing_count = sum(1 for item in requirements if item["status"] == "MISSING")
    recognized = bool(product_ids or unresolved)
    headline = _headline(
        verdict,
        missing_count,
        len(unknowns),
        (float(cost_row.get("fixes_low_usd") or 0.0), float(cost_row.get("fixes_high_usd") or 0.0)),
        recognized,
        requirements,
        bool(incompatible_items),
    )
    complete = (
        int(cost_row.get("unpriced_listings") or 0) == 0
        and all(item["status"] != "UNKNOWN" for item in requirements)
        and verdict != "UNKNOWN"
    )
    cost = {
        "listed_total_usd": float(cost_row.get("listed_total_usd") or 0.0),
        "unpriced_listings": int(cost_row.get("unpriced_listings") or 0),
        "fixes_total_usd": float(cost_row.get("fixes_total_usd") or 0.0),
        **_price_range(cost_row, "fixes"),
        "estimated_total_usd": float(cost_row.get("estimated_total_usd") or 0.0),
        **_price_range(cost_row, "estimated"),
        "avoidable_spend_usd": float(cost_row.get("avoidable_spend_usd") or 0.0),
        "complete": complete,
    }

    items = [{"id": product_id, "role": "kit"} for product_id in product_ids]
    seen_items = set(product_ids)
    for fix in fixes:
        if fix["product_id"] not in seen_items:
            seen_items.add(fix["product_id"])
            items.append({"id": fix["product_id"], "role": "fix"})
    if items:
        graph_rows = store.run(KIT_SUBGRAPH, {"items": items})
    else:
        graph_rows = []
    if graph_rows:
        graph = {
            "nodes": [node for node in (graph_rows[0].get("nodes") or []) if node],
            "edges": [edge for edge in (graph_rows[0].get("edges") or []) if edge],
        }
    else:
        graph = {"nodes": [], "edges": []}

    version = store.relate_version() if hasattr(store, "relate_version") else None
    report = {
        "kit": {
            "id": kit.get("kit_id"),
            "name": kit.get("kit_name"),
            "source": kit.get("source"),
        },
        "verdict": verdict,
        "headline": headline,
        "listings": _report_listings(listings, products),
        "bodies": bodies,
        "fixes": fixes,
        "incompatible_items": incompatible_items,
        "unknowns": unknowns,
        "body_suggestions": body_suggestions,
        "cost": cost,
        "prices": dict(PRICES),
        "graph": graph,
        "store": {"path": store.path, "relate_version": version},
    }
    if kit.get("confirmations"):
        report["confirmations"] = [
            dict(item, name=products[item["product_id"]]["name"]) for item in kit["confirmations"]
        ]
    return report
