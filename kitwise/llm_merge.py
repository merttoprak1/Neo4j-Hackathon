"""Merge an LLM reading of a listing with the rules parser's reading (spec §7.4).

The rules parser always runs. An LLM reading can add what the rules missed, but it cannot
remove what they found:

- Only grounded items count: an item whose words are not in the listing is ignored, so a
  model cannot invent a product.
- Offers from both readings are kept.
- For each accessory kind, the two readings' states (included, not included, unclear, not
  mentioned) are combined. "Included" against "not included" becomes ``unclear``, and the
  report asks the seller.
- A resolved candidate or suggestion can close an unresolved mention.
- A name that shortens a variant to its base product leaves the variant unresolved.
- A conflict over a body's identity removes that body and keeps the LLM's question.
"""

from __future__ import annotations

import re

from kitwise.parser_rules import ACCESSORY_KINDS, Vocabulary, normalize

IN, OUT, UNCLEAR, NONE = "in", "out", "unclear", "none"
_COMPACT_RE = re.compile(r"[\s\-]+")


def _compact(text: str) -> str:
    return _COMPACT_RE.sub("", normalize(text))


def grounded(items: list[dict], raw_text: str) -> tuple[list[dict], list[str]]:
    """Split LLM items into those found in the listing text and the texts of the others.

    An item is grounded when every word of its text is a word of the listing, or when its
    text, without spaces and hyphens, appears in the listing written the same way
    ("A7 III" in "A7III", "64GB" in "64 GB").
    """
    words = set(normalize(raw_text).split(" "))
    listing = _compact(raw_text)
    kept: list[dict] = []
    dropped: list[str] = []
    for item in items:
        tokens = [token for token in normalize(item["text"]).split(" ") if token]
        compact = _compact(item["text"])
        if tokens and (all(token in words for token in tokens) or (compact and compact in listing)):
            kept.append(item)
        else:
            dropped.append(item["text"])
    return kept, dropped


def _state(parsed: dict, kind: str, kinds: dict[str, str]) -> str:
    seen: set[str] = set()
    for offer in parsed["offers"]:
        if kind in (offer.get("includes") or []) or kinds.get(offer["product_id"]) == kind:
            seen.add(IN)
    if kind in parsed["excluded"]:
        seen.add(OUT)
    if any(item["kind_hint"] == kind and item["reason"] == "unclear" for item in parsed["unresolved"]):
        seen.add(UNCLEAR)
    if not seen:
        return NONE
    return seen.pop() if len(seen) == 1 else UNCLEAR


def combine(rules: str, llm: str) -> str:
    """Combine the two readings of one accessory kind.

    Agreement stands. A reading that says nothing defers to the other. "Included" against
    "not included" is unclear. "Not included" against "unclear" is not included. When the
    rules are unsure and the LLM says included, the LLM's reading of the sentence wins; when
    the LLM is unsure, the result stays unclear.
    """
    if rules == llm:
        return rules
    if NONE in (rules, llm):
        return llm if rules == NONE else rules
    if {rules, llm} == {IN, OUT}:
        return UNCLEAR
    if OUT in (rules, llm):
        return OUT
    return IN if rules == UNCLEAR else UNCLEAR


def _unclear_text(kind: str, rules: dict, llm: dict, items: list[dict]) -> str:
    for parsed in (rules, llm):
        for item in parsed["unresolved"]:
            if item["kind_hint"] == kind and item["reason"] == "unclear":
                return item["text"]
    for item in items:
        if item.get("kind") == kind:
            return item["text"]
    return kind.replace("_", " ")


def _model_tokens(text: str) -> set[str]:
    return {token for token in normalize(text).split(" ") if any(character.isdigit() for character in token)}


def _same_mention(item: dict, others: list[dict]) -> bool:
    """Return True when an earlier mention of the same kind names the same model code."""
    tokens = _model_tokens(item["text"])
    return any(
        other["kind_hint"] == item["kind_hint"] and tokens & _model_tokens(other["text"])
        for other in others
    )


def _covered(item: dict, offered: set[str], has_body: bool) -> bool:
    if item.get("base_product_ids"):
        return False
    if item["reason"] == "generic_without_body":
        return has_body
    return bool(offered & (set(item.get("candidates") or []) | set(item.get("suggestions") or [])))


def merge_parses(
    rules: dict,
    llm: dict,
    items: list[dict],
    ignored: list[str],
    vocab: Vocabulary,
    parser_name: str,
) -> dict:
    """Return one ParsedListing that keeps every rules finding and adds the LLM's."""
    kinds = vocab.product_kinds
    rules_ids = [offer["product_id"] for offer in rules["offers"]]
    llm_ids = [offer["product_id"] for offer in llm["offers"]]
    blocked = {product_id for item in rules["unresolved"] for product_id in item.get("base_product_ids", [])}
    excluded_ids = set(rules.get("excluded_product_ids", []))
    blocked.update(excluded_ids)
    added = [product_id for product_id in llm_ids if product_id not in rules_ids and product_id not in blocked]
    conflicts = set((llm.get("llm_notes") or {}).get("conflicts") or [])
    states = {kind: combine(_state(rules, kind, kinds), _state(llm, kind, kinds)) for kind in ACCESSORY_KINDS}

    product_ids = [
        product_id
        for product_id in rules_ids + added
        if product_id not in conflicts
        and (kinds.get(product_id) not in ACCESSORY_KINDS or states[kinds[product_id]] == IN)
    ]
    body_ids = [product_id for product_id in product_ids if kinds.get(product_id) == "body"]
    mentioned = {
        kind
        for parsed in (rules, llm)
        for offer in parsed["offers"]
        for kind in (offer.get("includes") or [])
    }
    includes = [kind for kind in ACCESSORY_KINDS if states[kind] == IN and kind in mentioned]
    offers = [
        {
            "product_id": product_id,
            "position": position,
            "includes": list(includes) if len(body_ids) == 1 and product_id == body_ids[0] else [],
        }
        for position, product_id in enumerate(product_ids)
    ]

    excluded: list[str] = []
    for kind in rules["excluded"] + llm["excluded"]:
        if kind not in ACCESSORY_KINDS and kind not in excluded:
            excluded.append(kind)
    excluded.extend(kind for kind in ACCESSORY_KINDS if states[kind] == OUT)

    offered = set(product_ids)
    unresolved: list[dict] = []
    seen: set[tuple] = set()
    sources = ((rules, set(added)), (llm, set(rules_ids)))
    for parsed, other_offers in sources:
        for item in parsed["unresolved"]:
            key = (item["text"], item["kind_hint"], item["reason"])
            if parsed is llm and excluded_ids.intersection(item.get("candidates") or []):
                continue
            if item["reason"] == "unclear" or key in seen:
                continue
            if _covered(item, other_offers & offered, bool(body_ids)):
                continue
            if parsed is llm and _same_mention(item, unresolved):
                continue
            seen.add(key)
            unresolved.append(dict(item))
    for kind in ACCESSORY_KINDS:
        if states[kind] == UNCLEAR:
            unresolved.append({
                "text": _unclear_text(kind, rules, llm, items),
                "kind_hint": kind,
                "reason": "unclear",
                "candidates": [],
                "suggestions": [],
            })
    for number, item in enumerate(unresolved, start=1):
        item["id"] = rules["id"] + "-U" + str(number)

    notes = (llm.get("llm_notes") or {}).get("read_as") or []
    merged_read_as = [note for note in rules.get("read_as") or [] if note["product_id"] in offered]
    extra = {"read_as": merged_read_as} if merged_read_as else {}
    return {
        **extra,
        "id": rules["id"],
        "title": rules["title"],
        "raw_text": rules["raw_text"],
        "price_usd": rules["price_usd"],
        "parser": parser_name,
        "excluded": excluded,
        "offers": offers,
        "unresolved": unresolved,
        "llm_notes": {
            "read_as": [note for note in notes if note["product_id"] in added],
            "ignored": list(ignored),
            "conflicts": sorted(conflicts),
        },
    }
