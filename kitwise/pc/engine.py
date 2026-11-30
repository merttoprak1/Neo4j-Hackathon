"""Evaluate a PC build from listings. Cypher decides; Python orders the queries and fills templates.

The report has the same shape as the camera report (``kitwise/engine.py``), with motherboards in
the ``bodies`` list, so the CLI, the server and the graph view can show either one.
"""

from __future__ import annotations

from typing import Any

from kitwise.engine import (
    PRICES,
    _distinct,
    _empty_cost,
    _listing_id,
    _listing_ids_for,
    _load_products,
    _mentions,
    _money_range,
    _offers,
    _price,
    _price_range,
    _report_listings,
)
from kitwise.pc import queries as q
from kitwise.queries import KIT_COST, KIT_PRODUCTS

KIND_WORDS = {
    "motherboard": "motherboard", "cpu": "processor", "memory": "RAM", "gpu": "graphics card",
    "storage": "drive", "cooler": "CPU cooler", "case": "case", "psu": "power supply",
}
REQUIREMENT_KINDS = {
    "processor": "cpu", "memory": "memory", "graphics": "gpu", "storage": "storage", "cooling": "cooler",
    "case": "case", "power": "psu",
}
# The order a complete PC's unnamed parts are listed in.
PART_ORDER = ("motherboard", "cpu", "memory", "gpu", "storage", "psu", "case", "cooler")
COMPLETE_PC_REASONS = ("prebuilt", "looks_prebuilt")
# Reasons that mean two listed parts do not work together. A part that is simply not listed yet
# ("none_in_kit", "stock_cooler_not_listed") does not make a candidate incompatible.
CONFLICT_REASONS = frozenset({
    "wrong_socket", "chipset_unsupported", "wrong_memory_type", "board_too_big", "gpu_too_long", "cooler_too_tall",
    "radiator_too_big", "psu_wrong_size", "underpowered",
})
# The requirements a candidate's kind changes, for "if it is X" rows.
_KIND_REQUIREMENTS = {
    "cpu": ("processor",), "memory": ("memory",), "gpu": ("graphics", "case", "power"),
    "storage": ("storage",), "cooler": ("cooling", "case"), "case": ("case",), "psu": ("case", "power"),
}


def _mm(value: Any) -> str:
    return f"{int(value)} mm"


def _detail(row: dict) -> str:
    """Render the fixed sentence for one requirement row."""
    board = row["board_name"]
    status, reason = row["status"], row["reason"]
    item = row.get("item_name")
    requirement = row["requirement"]
    if requirement == "processor":
        if reason == "kit_item":
            if "bios_updated_per_listing" in row["caveats"]:
                return f"{item} fits the {row['socket_name']} socket; the listing says the BIOS is updated for it."
            return f"{item} fits the {row['socket_name']} socket, and the {row['chipset_name']} chipset runs it."
        if reason == "bios_update":
            return (f"{item} fits the {row['socket_name']} socket, but {row['chipset_name']} boards made before "
                    f"{row['generation_name']} support was added need a BIOS update first.")
        if reason == "chipset_unsupported":
            return f"The {row['chipset_name']} chipset does not run {row['generation_name']} processors."
        if reason == "wrong_socket":
            return f"No processor in these listings fits the {row['socket_name']} socket of {board}."
        if reason == "unresolved_mention":
            return f"A processor is mentioned, but KITWISE could not tell which one. See 'Ask the seller'."
        return f"There is no processor in these listings for {board} ({row['socket_name']})."
    if requirement == "memory":
        if reason == "kit_item":
            if "too_many_modules" in row["caveats"]:
                return (f"The RAM is {row['memory_type_name']}, but {board} has {row['memory_slots']} slots for "
                        f"{row['modules']} sticks.")
            return f"{item} is {row['memory_type_name']}, which {board} takes."
        if reason == "wrong_memory_type":
            return f"{board} takes {row['memory_type_name']}; the RAM in these listings is a different type."
        if reason == "unresolved_mention":
            return "RAM is mentioned, but its type is not clear. See 'Ask the seller'."
        return f"There is no RAM in these listings. {board} takes {row['memory_type_name']}."
    if requirement == "graphics":
        if reason == "kit_item":
            return f"{item} gives the build a display output."
        if reason == "integrated_graphics":
            return f"No graphics card, but {item} has built-in graphics: plug the monitor into the motherboard."
        if reason == "cpu_without_graphics":
            return f"{row['cpu_name']} has no built-in graphics, so the build needs a graphics card."
        if reason == "unresolved_mention":
            return "A graphics card is mentioned, but KITWISE could not tell which one. See 'Ask the seller'."
        return "There is no graphics card in these listings, and no processor with built-in graphics."
    if requirement == "storage":
        if reason == "kit_item":
            return f"{item} connects to {board}."
        if reason == "unresolved_mention":
            return "A drive is mentioned, but KITWISE could not tell which one. See 'Ask the seller'."
        return "There is no SSD or hard drive in these listings to install the operating system on."
    if requirement == "cooling":
        if reason == "kit_item":
            if "mounting_kit_per_listing" in row["caveats"]:
                return f"{item} mounts on the {row['socket_name']} socket; the listing says the mounting kit is included."
            return f"{item} mounts on the {row['socket_name']} socket."
        if reason == "mounting_kit":
            return f"{item} needs a separate {row['socket_name']} mounting kit, which older boxes do not include."
        if reason == "stock_cooler_not_listed" and row.get("cooler_excluded"):
            return f"The listing says the cooler is not included. {board} needs one for the {row['socket_name']} socket."
        if reason == "stock_cooler_not_listed":
            return (f"No CPU cooler is listed. A new {row['stock_cpu_name']} comes with the "
                    f"{row['stock_cooler_name']}; ask the seller whether it is included.")
        if reason == "wrong_socket":
            return f"No cooler in these listings mounts on the {row['socket_name']} socket."
        if reason == "unresolved_mention":
            return "A cooler is mentioned, but KITWISE could not tell which one. See 'Ask the seller'."
        return f"There is no CPU cooler in these listings for the {row['socket_name']} socket."
    if requirement == "case":
        return _case_detail(row)
    if requirement == "power":
        if reason == "kit_item":
            if row.get("gpu_name"):
                return (f"{item} gives {row['wattage_w']} W; {row['gpu_name']} needs a {row['needed_w']} W "
                        f"power supply.")
            return f"{item} gives {row['wattage_w']} W, enough for a build without a graphics card."
        if reason == "underpowered":
            return (f"{item} gives {row['wattage_w']} W, but {row['gpu_name']} needs a {row['needed_w']} W "
                    f"power supply.")
        if reason == "unresolved_mention":
            return "A power supply is mentioned, but KITWISE could not tell which one. See 'Ask the seller'."
        if row.get("gpu_name"):
            return f"There is no power supply in these listings. {row['gpu_name']} needs {row['needed_w']} W."
        return "There is no power supply in these listings."
    return status


def _case_detail(row: dict) -> str:
    item = row.get("item_name")
    sentences = {
        "board_too_big": f"{item} does not take a {row['form_factor_name']} motherboard.",
        "gpu_too_long": (f"{row['gpu_name']} is {_mm(row['gpu_length_mm'] or 0)} long; {item} fits cards up to "
                         f"{_mm(row['max_gpu_length_mm'] or 0)}."),
        "cooler_too_tall": (f"{row['cooler_name']} is {_mm(row['cooler_height_mm'] or 0)} tall; {item} fits coolers "
                            f"up to {_mm(row['max_cooler_height_mm'] or 0)}."),
        "radiator_too_big": (f"{row['cooler_name']} has a {_mm(row['radiator_mm'] or 0)} radiator; {item} takes up to "
                             f"{_mm(row['max_radiator_mm'] or 0)}."),
        "psu_wrong_size": f"{item} takes a different power supply size than {row['psu_name']} ({row['psu_form_factor_name']}).",
    }
    reason = row["reason"]
    if reason in sentences:
        return " ".join(sentences[conflict] for conflict in row.get("conflicts") or [reason])
    if reason == "gpu_length_unknown":
        return (f"{row['gpu_chip_name']} cards come in different lengths, and the listing does not say which "
                f"model this is; {item} fits cards up to {_mm(row['max_gpu_length_mm'] or 0)}. See 'Ask the seller'.")
    if reason == "radiator_fit_unknown":
        return f"KITWISE does not know the largest radiator {item} takes; check its manual for {row['cooler_name']}."
    if reason == "kit_item":
        return f"{item} takes the {row['form_factor_name']} motherboard and every part around it."
    if reason == "unresolved_mention":
        return "A case is mentioned, but KITWISE could not tell which one. See 'Ask the seller'."
    return f"There is no case in these listings for the {row['form_factor_name']} motherboard."


def _ask_seller(item: dict, candidate_names: list[str]) -> str:
    reason = item.get("reason")
    text = item.get("text")
    label = KIND_WORDS.get(item.get("kind_hint") or "", "item")
    if reason == "ambiguous":
        return "Ask the seller which version it is: " + " or ".join(candidate_names) + "."
    if reason == "not_for_sale":
        return f"Check that this is really for sale: the listing says '{text}'."
    if reason == "item_condition":
        name = candidate_names[0] if candidate_names else "the item"
        return f"Ask the seller to confirm that {name} works. The listing says: '{text}'."
    if reason == "unknown_variant":
        return f"Ask the seller to confirm the exact model: '{text}'. KITWISE has no catalog entry for this variant."
    if reason == "prebuilt":
        return (f"Ask the seller for the full parts list: the listing sells a complete PC ('{text}') but does not "
                f"name its {_kind_list(item.get('unnamed_kinds') or [])}.")
    if reason == "looks_prebuilt":
        return ("Ask the seller whether this is a complete PC, and for its full parts list: the listing names a "
                f"processor and a graphics card together, but not the {_kind_list(item.get('unnamed_kinds') or [])}.")
    if reason == "unclear":
        return f"Ask the seller whether the {label} is included. The listing says: '{text}'."
    if reason == "bios_update":
        return (f"Ask the seller which BIOS version {item['board_name']} runs: {item['cpu_name']} needs a BIOS that "
                f"supports {item['generation_name']}.")
    if reason == "mounting_kit":
        return f"Ask the seller whether {item['cooler_name']} comes with its {item['socket_name']} mounting kit."
    if reason == "gpu_length_unknown":
        return (f"Ask the seller for the exact model or the length of the {item['gpu_chip_name']} card: "
                f"{item['case_name']} fits cards up to {_mm(item['max_gpu_length_mm'] or 0)}.")
    if reason == "no_match" and item.get("model_named"):
        # The seller named the board; KITWISE just does not know it. Ask for what the fit check needs.
        return (f"Ask the seller for the memory type (DDR4 or DDR5) and size (ATX, Micro-ATX or Mini-ITX) of the "
                f"'{text}', or check its spec sheet: KITWISE has no catalog entry for this {label}, so it cannot check "
                "its fit.")
    if item.get("kind_hint") == "memory" and reason == "no_match":
        return f"Ask the seller whether the RAM ('{text}') is DDR4 or DDR5, desktop or laptop, and how many sticks."
    if reason == "no_match" and item.get("kind_hint"):
        return f"Ask the seller for the exact {label} model: the listing says '{text}'."
    return f"Ask the seller for the exact model of '{text}'."


def _complete_pc(unresolved: list[dict], offered_kinds: set[str], excluded_kinds: set[str]) -> tuple[list[dict], set[str]]:
    """Find the parts a complete PC's listing does not name; they become questions, not purchases.

    A listing that sells a whole PC ("gaming pc", or a processor and a graphics card with more parts) most
    likely includes a case and a power supply it does not mention. Those kinds join the query's unresolved
    kinds, so Cypher reports them as UNKNOWN instead of buying them. A part the listing excludes ("no GPU")
    stays missing. When the listings name every part, the question is dropped.
    """
    if not any(item.get("reason") in COMPLETE_PC_REASONS for item in unresolved):
        return unresolved, set()
    asked = {item.get("kind_hint") for item in unresolved if item.get("reason") not in COMPLETE_PC_REASONS}
    unnamed = [kind for kind in PART_ORDER if kind not in offered_kinds | excluded_kinds | asked]
    if not unnamed:
        return [item for item in unresolved if item.get("reason") not in COMPLETE_PC_REASONS], set()
    kept, seen = [], False
    for item in unresolved:
        if item.get("reason") in COMPLETE_PC_REASONS:
            if seen:
                continue  # one parts-list question for the whole build
            seen = True
            # The board hint stops board suggestions only while no listing names a board.
            item = dict(item, unnamed_kinds=unnamed,
                        kind_hint=item.get("kind_hint") if "motherboard" in unnamed else None)
        kept.append(item)
    return kept, set(unnamed)


def _requirement_unknowns(rows: list[dict], listings: list[dict]) -> list[dict]:
    """Turn requirement-level unknowns (BIOS, mounting kit, card length) into 'ask the seller' items."""
    found = []
    for row in rows:
        listing_ids = _listing_ids_for(listings, row.get("item_id") or row["board_id"]) or [None]
        base = {"listing_id": listing_ids[0], "kind_hint": None, "text": row.get("item_name") or row["board_name"],
                "board_name": row["board_name"], "reason": row["reason"]}
        if row["reason"] == "bios_update":
            found.append(dict(base, kind_hint="motherboard", cpu_name=row["item_name"],
                              generation_name=row["generation_name"],
                              listing_id=(_listing_ids_for(listings, row["board_id"]) or [None])[0]))
        elif row["reason"] == "mounting_kit":
            found.append(dict(base, kind_hint="cooler", cooler_name=row["item_name"], socket_name=row["socket_name"]))
        elif row["reason"] == "gpu_length_unknown":
            gpu_listing = None
            for listing in listings:
                for offer in _offers(listing):
                    if offer["product_id"] == row.get("gpu_id"):
                        gpu_listing = _listing_id(listing)
            found.append(dict(base, kind_hint="gpu", text=row["gpu_name"], gpu_chip_name=row["gpu_chip_name"],
                              case_name=row["item_name"],
                              max_gpu_length_mm=row["max_gpu_length_mm"],
                              listing_id=gpu_listing or base["listing_id"]))
    return found


def _evaluate_board(store: Any, board_id: str, params: dict, kinds: dict[str, str]) -> tuple[list[dict], list[dict]]:
    """Run the seven requirement queries for one board in order. Return (rows, fixes)."""
    plan = list(params["kit_ids"])
    rows, fixes = [], []
    for requirement in q.REQUIREMENTS:
        row = store.run(q.REQUIREMENT_QUERIES[requirement], dict(params, board_id=board_id, plan_ids=plan))[0]
        fix = row.get("fix")
        if fix:
            # A fix that replaces a listed part (a bigger case, a stronger PSU) takes its place in the plan.
            if row.get("item_id"):
                plan = [pid for pid in plan if kinds.get(pid) != fix["kind"]]
            plan.append(fix["product_id"])
            kinds[fix["product_id"]] = fix["kind"]
            fixes.append(dict(fix, requirement=requirement, body_id=board_id))
        rows.append(row)
    return rows, fixes


_FIX_WORDS = {
    "processor": "processor", "memory": "RAM kit", "graphics": "graphics card", "storage": "drive",
    "cooling": "CPU cooler", "case": "case", "power": "power supply",
}


def _kind_list(kinds: list[str]) -> str:
    """Render ["case", "psu", "cooler"] as "case, power supply and CPU cooler"."""
    words = [KIND_WORDS.get(kind, kind) for kind in kinds] or ["parts"]
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def _view(row: dict, fix: dict | None, unnamed_kinds: frozenset = frozenset()) -> dict:
    detail = _detail(row)
    kind = REQUIREMENT_KINDS[row["requirement"]]
    if row["reason"] == "unresolved_mention" and kind in unnamed_kinds:
        detail = (f"The listing looks like a complete PC but does not name its {KIND_WORDS[kind]}. "
                  "See 'Ask the seller'.")
    if row["status"] == "MISSING" and fix is None:
        detail += f" No {_FIX_WORDS[row['requirement']]} in the KITWISE catalog fits the rest of this build."
    return {
        "requirement": row["requirement"],
        "status": row["status"],
        "reason": row["reason"],
        "caveats": list(row.get("caveats") or []),
        "detail": detail,
        "evidence": [segment for segment in (row.get("evidence") or []) if segment],
        "fix": fix,
    }


def _candidate_outcome(store: Any, board_ids: list[str], params: dict, candidate: str, kind: str) -> str:
    """Run the build's requirement queries with ``candidate`` added: 'fits', 'incompatible' or 'unknown'."""
    kit_ids = list(params["kit_ids"]) + [candidate]
    trial = dict(params, kit_ids=kit_ids, plan_ids=kit_ids)
    if kind == "motherboard":
        checked = [store.run(q.REQUIREMENT_QUERIES[name], dict(trial, board_id=candidate))[0]
                   for name in ("processor", "memory", "cooling", "case")]
    else:
        checked = [store.run(q.REQUIREMENT_QUERIES[name], dict(trial, board_id=board_id))[0]
                   for board_id in board_ids for name in _KIND_REQUIREMENTS.get(kind, ())]
        if not board_ids:
            return "unknown"
    if any(row["reason"] in CONFLICT_REASONS for row in checked):
        return "incompatible"
    if any(row["status"] == "UNKNOWN" for row in checked):
        return "unknown"
    return "fits"


def _unknown_view(store: Any, item: dict, board_ids: list[str], params: dict) -> dict:
    candidate_ids = [str(pid) for pid in (item.get("candidates") or [])]
    suggestion_ids = [str(pid) for pid in (item.get("suggestions") or [])]
    catalog = _load_products(store, _distinct(candidate_ids + suggestion_ids))
    candidates = [{"product_id": pid, "name": catalog[pid]["name"]} for pid in candidate_ids if pid in catalog]
    what_if = []
    if item.get("reason") == "ambiguous":
        for candidate in candidates:
            kind = catalog[candidate["product_id"]]["kind"]
            what_if.append({
                "product_id": candidate["product_id"], "name": candidate["name"], "body_id": "build",
                "body_name": "this build",
                "outcome": _candidate_outcome(store, board_ids, params, candidate["product_id"], kind),
            })
    return {
        "id": item.get("id"),
        "listing_id": item.get("listing_id"),
        "text": item.get("text"),
        "kind_hint": item.get("kind_hint"),
        "reason": item.get("reason"),
        "candidates": candidates,
        "ask_seller": _ask_seller(item, [candidate["name"] for candidate in candidates]),
        "what_if": what_if,
        "did_you_mean": [{"product_id": pid, "name": catalog[pid]["name"], "fit": []}
                         for pid in suggestion_ids if pid in catalog],
    }


def _incompatible_detail(row: dict) -> str:
    name, problem = row["name"], row["problem"]
    boards = " / ".join(_distinct(list(row.get("board_sockets") or [])))
    if problem == "wrong_socket" and row["kind"] == "cpu":
        return f"{name} uses the {row['item_spec']} socket; no motherboard in these listings has it ({boards})."
    if problem == "wrong_socket":
        return f"{name} does not mount on {boards}, the socket of the motherboard in these listings."
    if problem == "chipset_unsupported":
        chipsets = " / ".join(_distinct(list(row.get("board_chipsets") or [])))
        return f"{name} fits the socket, but the {chipsets} chipset does not run it."
    if problem == "wrong_memory_type":
        memory = " / ".join(_distinct(list(row.get("board_memory") or [])))
        return f"{name} is {row['item_spec']}; the motherboard in these listings takes {memory}."
    if problem == "board_too_big":
        sizes = " / ".join(_distinct(list(row.get("board_form_factors") or [])))
        return f"{name} does not take a {sizes} motherboard."
    if problem == "psu_wrong_size":
        return f"{name} is an {row['item_spec']}; the case in these listings takes a different size."
    return name


def _verdict(board_ids: list[str], requirements: list[dict], has_unresolved_board: bool) -> str:
    if not board_ids:
        return "UNKNOWN" if has_unresolved_board else "NO_BODY"
    if any(item["status"] == "MISSING" for item in requirements):
        return "NEEDS_PARTS"
    if has_unresolved_board or any(item["status"] == "UNKNOWN" for item in requirements):
        return "UNKNOWN"
    return "READY"


def _headline(verdict: str, missing: int, unknowns: int, fixes_range: tuple[float, float], recognized: bool,
              requirements: list[dict], has_incompatible: bool, unfixed: int = 0) -> str:
    if verdict == "READY":
        if has_incompatible:
            return "Ready to build. Some listed parts do not fit this build."
        if unknowns:
            return "Ready to build. Some listed items still need confirmation."
        if any(item["status"] == "WARN" for item in requirements):
            return "Ready to build. Review the limits below."
        return "Ready to build: every part in these listings works together."
    if verdict == "NEEDS_PARTS":
        noun = "part" if missing == 1 else "parts"
        if unfixed == missing:
            return f"Not ready: {missing} {noun} missing, and no part in the KITWISE catalog fixes {'it' if missing == 1 else 'them'}."
        if unfixed:
            return (f"Not ready: {missing} {noun} missing. About {_money_range(*fixes_range)} fixes {missing - unfixed}; "
                    f"no catalog part fixes the other {unfixed}.")
        return f"Not ready: {missing} {noun} missing, about {_money_range(*fixes_range)} more to complete."
    if verdict == "UNKNOWN":
        if unknowns == 1:
            return "Can't confirm yet: 1 item needs an answer from the seller."
        return f"Can't confirm yet: {unknowns} items need an answer from the seller."
    if not recognized:
        return "Nothing in these listings matches the KITWISE PC parts catalog."
    return "No motherboard in these listings yet."


def evaluate_pc(store: Any, kit: dict) -> dict:
    """Return the PC build report for ``kit`` (demo or pasted listings)."""
    listings = list(kit.get("listings") or [])
    product_ids: list[str] = []
    bios_updated: list[str] = []
    mounting_kits: list[str] = []
    unresolved: list[dict] = []
    for listing in listings:
        for offer in _offers(listing):
            if offer["product_id"] not in product_ids:
                product_ids.append(offer["product_id"])
            if "bios_updated" in (offer.get("includes") or []):
                bios_updated.append(offer["product_id"])
            if "mounting_kit" in (offer.get("includes") or []):
                mounting_kits.append(offer["product_id"])
        for item in _mentions(listing):
            unresolved.append(dict(item, listing_id=_listing_id(listing)))
    product_rows = store.run(KIT_PRODUCTS, {"product_ids": product_ids}) if product_ids else []
    products = {row["product_id"]: row for row in product_rows}
    kinds = {row["product_id"]: row["kind"] for row in product_rows}
    excluded_kinds = {kind for listing in listings for kind in (listing.get("excluded") or [])}
    unresolved, unnamed_kinds = _complete_pc(unresolved, set(kinds.values()), excluded_kinds)
    unresolved_kinds = sorted({item["kind_hint"] for item in unresolved if item.get("kind_hint")} | unnamed_kinds)
    board_ids = [row["product_id"] for row in product_rows if row["kind"] == "motherboard"]
    params = {"kit_ids": product_ids, "unresolved_kinds": unresolved_kinds, "bios_updated": bios_updated,
              "mounting_kit_ids": mounting_kits}

    bodies, requirements, fixes, requirement_rows = [], [], [], []
    for board_id in board_ids:
        rows, board_fixes = _evaluate_board(store, board_id, params, dict(kinds))
        for row in rows:
            row["cooler_excluded"] = "cooler" in excluded_kinds
        fixes_by = {fix["requirement"]: fix for fix in board_fixes}
        for fix in board_fixes:
            fix.update(_price_range(fix))
            price = _money_range(fix["used_price_low_usd"], fix["used_price_high_usd"])
            fix["label"] = f"Buy {fix['name']} (~{price}) for {rows[0]['board_name']}"
            fix["action"] = "buy"
            fix["for_product_id"] = None
            fixes.append(fix)
        views = [_view(row, fixes_by.get(row["requirement"]), frozenset(unnamed_kinds)) for row in rows]
        requirements.extend(views)
        requirement_rows.extend(rows)
        bodies.append({"body_id": board_id, "name": rows[0]["board_name"], "requirements": views})

    unresolved.extend(_requirement_unknowns(requirement_rows, listings))
    unknowns = [_unknown_view(store, item, board_ids, params) for item in unresolved]
    incompatible_rows = store.run(q.INCOMPATIBLE_ITEMS, {"kit_ids": product_ids, "board_ids": board_ids}) if board_ids else []
    incompatible_items = [
        {
            "product_id": row["product_id"], "name": row["name"], "kind": row["kind"],
            "listing_ids": _listing_ids_for(listings, row["product_id"]), "detail": _incompatible_detail(row),
            "evidence": [segment for segment in (row.get("evidence") or []) if segment],
        }
        for row in incompatible_rows
    ]
    body_suggestions = []
    # A board suggestion must fit every listed part, so an unidentified board or processor stops it.
    if not board_ids and product_ids and not any(item.get("kind_hint") in ("motherboard", "cpu") for item in unresolved):
        for row in store.run(q.BOARD_SUGGESTIONS, {"kit_ids": product_ids}):
            body_suggestions.append({
                "body_id": row["body_id"], "body_name": row["body_name"],
                "used_price_usd": float(row["used_price_usd"]), **_price_range(row),
                "fitting_parts": int(row["fitting_parts"]),
                "bios_update": bool(row["bios_update"]), "direct_lens_ids": [], "adapter_lens_ids": [],
                "usable_lenses": int(row["fitting_parts"]),
            })

    cost_rows = store.run(KIT_COST, {
        "listings": [
            {"listing_id": _listing_id(listing), "price_usd": _price(listing.get("price_usd")),
             "product_ids": [offer["product_id"] for offer in _offers(listing)],
             "unresolved_count": len(_mentions(listing))}
            for listing in listings
        ],
        "fix_product_ids": [fix["product_id"] for fix in fixes],
        "incompatible_ids": [item["product_id"] for item in incompatible_items],
    })
    cost_row = cost_rows[0] if cost_rows else _empty_cost()
    has_unresolved_board = any(item.get("kind_hint") == "motherboard" for item in unresolved)
    verdict = _verdict(board_ids, requirements, has_unresolved_board)
    missing = sum(1 for item in requirements if item["status"] == "MISSING")
    unfixed = sum(1 for item in requirements if item["status"] == "MISSING" and not item["fix"])
    fixes_range = (float(cost_row.get("fixes_low_usd") or 0.0), float(cost_row.get("fixes_high_usd") or 0.0))
    headline = _headline(verdict, missing, len(unknowns), fixes_range,
                         bool(product_ids or unresolved), requirements, bool(incompatible_items), unfixed)
    cost = {
        "listed_total_usd": float(cost_row.get("listed_total_usd") or 0.0),
        "unpriced_listings": int(cost_row.get("unpriced_listings") or 0),
        "fixes_total_usd": float(cost_row.get("fixes_total_usd") or 0.0),
        **_price_range(cost_row, "fixes"),
        "estimated_total_usd": float(cost_row.get("estimated_total_usd") or 0.0),
        **_price_range(cost_row, "estimated"),
        "avoidable_spend_usd": float(cost_row.get("avoidable_spend_usd") or 0.0),
        "complete": (int(cost_row.get("unpriced_listings") or 0) == 0 and verdict != "UNKNOWN"
                     and all(item["status"] != "UNKNOWN" for item in requirements)),
    }
    items = [{"id": pid, "role": "kit"} for pid in product_ids]
    items += [{"id": fix["product_id"], "role": "fix"} for fix in fixes if fix["product_id"] not in product_ids]
    graph_rows = store.run(q.KIT_SUBGRAPH, {"items": _unique_items(items)}) if items else []
    graph = ({"nodes": [n for n in (graph_rows[0].get("nodes") or []) if n],
              "edges": [e for e in (graph_rows[0].get("edges") or []) if e]}
             if graph_rows else {"nodes": [], "edges": []})
    report = {
        "domain": "pc",
        "kit": {"id": kit.get("kit_id"), "name": kit.get("kit_name"), "source": kit.get("source")},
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
        "store": {"path": store.path, "relate_version": store.relate_version() if hasattr(store, "relate_version") else None},
    }
    if kit.get("confirmations"):
        report["confirmations"] = [dict(item, name=products[item["product_id"]]["name"]) for item in kit["confirmations"]]
    return report


def _unique_items(items: list[dict]) -> list[dict]:
    seen: set[str] = set()
    kept = []
    for item in items:
        if item["id"] not in seen:
            seen.add(item["id"])
            kept.append(item)
    return kept
