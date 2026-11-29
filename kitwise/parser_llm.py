"""Optional LLM extraction, merged with the rules parser.

The model only proposes mentions; ``kitwise/llm_providers.py`` makes the call. Here the
answer is validated, its items are kept only when the listing contains their words, they are
resolved through the catalog's aliases, and the result is merged with the rules parser's
reading (``kitwise/llm_merge.py``). Price always comes from the rules parser. Any failure
returns the rules parse with a fallback label.
"""

from __future__ import annotations

import json
import re

from kitwise.llm_merge import grounded, merge_parses
from kitwise.llm_providers import (
    LLM_PROVIDERS,
    SYSTEM_PROMPT,
    available_providers,
    complete,
    provider_available,
)
from kitwise.parser_rules import (
    ACCESSORY_KINDS,
    EXCLUDES_LENS_RE,
    LLM_KINDS,
    UNSUPPORTED_BODIES,
    Vocabulary,
    _add_unique,
    _apply_matches,
    _clauses,
    _collect,
    _finalize,
    _title,
    _unknown_variant,
    normalize,
    parse_listing,
    parse_price,
)

__all__ = [
    "LLM_PROVIDERS",
    "SYSTEM_PROMPT",
    "available_providers",
    "parse_listing_from_items",
    "parse_listing_llm",
    "validate_items",
]

_NAME_LIMIT = 120


def validate_items(payload: str) -> list[dict]:
    """Return at most 30 mention items from one model payload.

    A leading and trailing Markdown code fence is removed before the JSON parse. Each item
    has ``text``, ``kind`` and ``included``, plus ``unclear`` and ``name`` when the model
    gave them. Raise ``ValueError`` on a schema violation. Invalid JSON raises
    ``json.JSONDecodeError``.
    """
    if not isinstance(payload, str):
        raise ValueError("payload")
    data = json.loads(_strip_fence(payload))
    if not isinstance(data, dict):
        raise ValueError("payload")
    items = data.get("items")
    if not isinstance(items, list):
        raise ValueError("items")
    validated: list[dict] = []
    for item in items[:30]:
        validated.append(_validate_item(item))
    return validated


def parse_listing_from_items(
    listing_id: str,
    raw_text: str,
    items: list[dict],
    vocab: Vocabulary,
    parser_name: str,
) -> dict:
    """Resolve model mentions through the catalog.

    Price always comes from ``PRICE_RE`` on ``raw_text``. ``parser_name`` is stored as
    given, usually ``<provider>:<model>``. ``llm_notes.read_as`` lists the items resolved
    only through the model's standard ``name``.
    """
    offers: list[dict] = []
    unresolved: list[dict] = []
    generic_hits: list[dict] = []
    excluded: list[str] = []
    read_as: list[dict] = []
    conflicts: list[str] = []
    for item in items:
        _resolve_item(item, vocab, offers, unresolved, generic_hits, excluded, read_as, conflicts)
    for clause in _clauses(raw_text):
        if EXCLUDES_LENS_RE.search(clause):
            _add_unique(excluded, "lens")
    parsed = _finalize(
        listing_id,
        _title(raw_text),
        raw_text,
        parse_price(raw_text),
        offers,
        unresolved,
        generic_hits,
        excluded,
        vocab,
    )
    parsed["parser"] = parser_name
    parsed["llm_notes"] = {"read_as": read_as, "ignored": [], "conflicts": conflicts}
    return parsed


def parse_listing_llm(
    listing_id: str,
    raw_text: str,
    vocab: Vocabulary,
    provider: str,
) -> dict:
    """Read a listing with one provider merged with the rules parser, or return the rules parse.

    An unavailable provider sets ``parser`` to ``rules (fallback: <provider> unavailable)``.
    A network, HTTP, JSON, or schema failure sets
    ``rules (fallback: <provider> failed: <ExceptionClass>)``.
    """
    if not provider_available(provider):
        return _with_parser(listing_id, raw_text, vocab, _unavailable(provider))
    try:
        model, answer = complete(provider, raw_text)
        items = validate_items(answer)
    except Exception as exc:
        # HTTPError owns the response body. Close it or the connection leaks.
        _close_quietly(exc)
        return _with_parser(listing_id, raw_text, vocab, _failed(provider, exc))
    label = provider + ":" + model
    kept, ignored = grounded(items, raw_text)
    llm = parse_listing_from_items(listing_id, raw_text, kept, vocab, label)
    rules = parse_listing(listing_id, raw_text, vocab)
    _check_named_body_context(rules, llm, vocab)
    return merge_parses(rules, llm, kept, ignored, vocab, label)


def _check_named_body_context(rules: dict, llm: dict, vocab: Vocabulary) -> None:
    """Apply sale and condition cues to body spellings only Gemini could identify."""
    named = {note["text"].casefold(): note for note in llm["llm_notes"]["read_as"]
             if vocab.product_kinds.get(note["product_id"]) == "body"}
    if not named:
        return
    phrases = sorted(named, key=len, reverse=True)
    pattern = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(p) for p in phrases) + r")(?!\w)", re.I)
    screened_text = pattern.sub(lambda m: named.get(m.group().casefold(), {}).get("name", m.group()), rules["raw_text"])
    if screened_text == rules["raw_text"]:
        return
    screened = parse_listing(rules["id"], screened_text, vocab)
    named_ids = {note["product_id"] for note in named.values()}
    blocked = named_ids.intersection(screened.get("excluded_product_ids", []))
    if blocked:
        rules["excluded_product_ids"] = sorted(blocked.union(rules.get("excluded_product_ids", [])))
        if "body" in screened["excluded"]:
            _add_unique(rules["excluded"], "body")
        for mention in screened["unresolved"]:
            if mention["reason"] == "body_condition" and mention not in rules["unresolved"]:
                rules["unresolved"].append(mention)



def _unavailable(provider: str) -> str:
    return "rules (fallback: " + provider + " unavailable)"


def _failed(provider: str, exc: BaseException) -> str:
    return "rules (fallback: " + provider + " failed: " + type(exc).__name__ + ")"


def _close_quietly(exc: BaseException) -> None:
    close = getattr(exc, "close", None)
    if not callable(close):
        return
    try:
        close()
    except Exception:
        return


def _with_parser(
    listing_id: str,
    raw_text: str,
    vocab: Vocabulary,
    parser_name: str,
) -> dict:
    parsed = parse_listing(listing_id, raw_text, vocab)
    parsed["parser"] = parser_name
    return parsed


def _strip_fence(payload: str) -> str:
    text = payload.strip()
    if not text.startswith("```"):
        return text
    first_newline = text.find("\n")
    closing = text.rfind("```")
    if first_newline == -1 or closing <= first_newline:
        return text
    return text[first_newline + 1 : closing].strip()


def _validate_item(item: object) -> dict:
    if not isinstance(item, dict):
        raise ValueError("item")
    text = item.get("text")
    kind = item.get("kind")
    if not isinstance(text, str) or text == "" or len(text) > 160:
        raise ValueError("text")
    if kind not in LLM_KINDS:
        raise ValueError("kind")
    if "included" in item:
        included = item["included"]
        if not isinstance(included, bool):
            raise ValueError("included")
    else:
        included = True
    validated = {"text": text, "kind": kind, "included": included}
    if "unclear" in item:
        if not isinstance(item["unclear"], bool):
            raise ValueError("unclear")
        if item["unclear"]:
            validated["unclear"] = True
    name = item.get("name")
    if name is not None and not isinstance(name, str):
        raise ValueError("name")
    if isinstance(name, str) and name.strip() and len(name) <= _NAME_LIMIT:
        validated["name"] = name.strip()
    return validated


def _resolve_item(
    item: object,
    vocab: Vocabulary,
    offers: list[dict],
    unresolved: list[dict],
    generic_hits: list[dict],
    excluded: list[str],
    read_as: list[dict],
    conflicts: list[str],
) -> None:
    if not isinstance(item, dict):
        raise ValueError("item")
    kind = item.get("kind")
    if kind == "other":
        return
    text = item.get("text")
    included = item.get("included", True)
    if not isinstance(text, str) or not isinstance(kind, str) or not isinstance(included, bool):
        raise ValueError("item")
    if item.get("unclear"):
        unresolved.append({"text": text, "kind_hint": kind, "reason": "unclear", "candidates": []})
        return
    clause = normalize(text)
    if kind == "body":
        for pattern, variant, base_ids in UNSUPPORTED_BODIES:
            if pattern.search(clause):
                product_id = vocab.exact_product(variant, "body")
                if product_id and product_id not in base_ids:
                    continue
                if included:
                    unresolved.append(_unknown_variant(variant, "body", base_ids))
                else:
                    _add_unique(excluded, kind)
                return
    offer_count = len(offers)
    unresolved_count = len(unresolved)
    matched = _alias_match(vocab, clause, included, kind, offers, unresolved, excluded)
    if any(item.get("base_product_ids") for item in unresolved[unresolved_count:]):
        return
    name = item.get("name")
    if included and isinstance(name, str) and kind == "body" and len(offers) == offer_count + 1:
        # The words named a body; the model's standard name must agree, or it is a conflict
        # ("EOS R5 C" read by the words as the EOS R5): ask the seller instead of guessing.
        found = offers[-1]["product_id"]
        named = vocab.exact_product(name, kind)
        if named != found and (named is not None or not vocab.same_product(name, found)):
            del offers[offer_count:]
            conflicts.append(found)
            unresolved.append({
                "text": text if named is not None else name,
                "kind_hint": kind,
                "reason": "ambiguous" if named is not None else "unknown_variant",
                "candidates": sorted({found, named}) if named is not None else [],
            })
            return
    if included and isinstance(name, str) and len(offers) == offer_count and kind not in ACCESSORY_KINDS:
        # The words did not name one product; the model's standard name may, if it is a
        # catalog name in full.
        product_id = vocab.exact_product(name, kind)
        if product_id is not None:
            del unresolved[unresolved_count:]
            offers.append({"product_id": product_id, "kind": kind})
            read_as.append({"text": text, "name": name, "product_id": product_id})
            return
    if matched:
        return
    if kind in ACCESSORY_KINDS or kind == "adapter":
        generic_hits.append({"kind": kind, "negated": not included, "text": text})
        return
    if kind in ("body", "lens") and included:
        unresolved.append({
            "text": text,
            "kind_hint": kind,
            "reason": "no_match",
            "candidates": [],
        })
        return
    if kind == "lens" and not included:
        _add_unique(excluded, "lens")


def _alias_match(
    vocab: Vocabulary,
    clause: str,
    included: bool,
    item_kind: str,
    offers: list[dict],
    unresolved: list[dict],
    excluded: list[str],
) -> bool:
    spans: list[tuple[int, int]] = []
    nongeneric_kinds: set[str] = set()
    unambiguous_kinds: set[str] = set()
    specific = [row for row in vocab.aliases if not row.generic]
    specific_matches = _collect(specific, clause, spans)
    if specific_matches:
        offer_count = len(offers)
        _apply_matches(
            specific_matches,
            clause,
            offers,
            unresolved,
            nongeneric_kinds,
            unambiguous_kinds,
        )
        if not included:
            del offers[offer_count:]
            _add_unique(excluded, item_kind)
    generic_rows = [
        row
        for row in vocab.aliases
        if row.generic and not any(kind in nongeneric_kinds for kind in row.kinds)
    ]
    generic_matches = _collect(generic_rows, clause, spans)
    if generic_matches:
        offer_count = len(offers)
        _apply_matches(
            generic_matches,
            clause,
            offers,
            unresolved,
            nongeneric_kinds,
            unambiguous_kinds,
        )
        if not included:
            del offers[offer_count:]
            _add_unique(excluded, item_kind)
        return True
    return bool(specific_matches)
