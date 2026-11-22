"""Optional LLM extraction.

The model only proposes mentions. Alias resolution and price stay in the
rules parser. ``urllib`` runs only after a provider is available, and tests
stub that call.
"""

from __future__ import annotations

import json
import os
import urllib.request
from urllib.parse import urlparse

from kitwise.parser_rules import (
    ACCESSORY_KINDS,
    EXCLUDES_LENS_RE,
    LLM_KINDS,
    Vocabulary,
    _add_unique,
    _apply_matches,
    _clauses,
    _collect,
    _finalize,
    _title,
    normalize,
    parse_listing,
    parse_price,
)

SYSTEM_PROMPT = (
    "You extract camera-gear mentions from one used-marketplace listing. "
    "Return ONLY a JSON object: "
    '{"items": [{"text": string, "kind": "body"|"lens"|"adapter"|"battery"|"charger"|"memory_card"|"other", "included": boolean}]}. '
    "Copy each product's words exactly as written in the listing (brand, model, focal length, aperture). "
    "Set included=false when the listing says the item is NOT included (for example 'no charger'). "
    "Only extract: do not assess compatibility, list only items the listing mentions, and keep model numbers exactly as written without filling in missing ones."
)

_TIMEOUT_SECONDS = 30
_ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
_OPENAI_URL = "https://api.openai.com/v1/chat/completions"
_ANTHROPIC_VERSION = "2023-06-01"
_DEFAULT_ANTHROPIC_MODEL = "claude-opus-5-5"
_DEFAULT_OLLAMA_ORIGIN = "http://127.0.0.1:11434"
_LOOPBACK_HOSTS = ("localhost", "127.0.0.1", "::1")
_OLLAMA_URL_REASON = "KITWISE_OLLAMA_URL must be http or https on localhost"
_LLM_PROVIDERS = ("anthropic", "openai", "ollama")


def available_providers() -> dict:
    """Return availability for ``rules``, ``anthropic``, ``openai``, and ``ollama``.

    An unavailable provider's ``reason`` names the environment variable
    that blocks it. This function does not make a network call.
    """
    return {
        "rules": {"available": True, "reason": "offline, deterministic"},
        "anthropic": _named("ANTHROPIC_API_KEY"),
        "openai": _openai(),
        "ollama": _ollama(),
    }


def validate_items(payload: str) -> list[dict]:
    """Return at most 30 mention items from one model payload.

    A leading and trailing Markdown code fence is removed before the JSON
    parse. Raise ``ValueError`` on a schema violation. Invalid JSON raises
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

    Price always comes from ``PRICE_RE`` on ``raw_text``. ``parser_name`` is
    stored as given, usually ``anthropic:<model>``, ``openai:<model>``, or
    ``ollama:<model>``.
    """
    offers: list[dict] = []
    unresolved: list[dict] = []
    generic_hits: list[dict] = []
    excluded: list[str] = []
    for item in items:
        _resolve_item(item, vocab, offers, unresolved, generic_hits, excluded)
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
    return parsed


def parse_listing_llm(
    listing_id: str,
    raw_text: str,
    vocab: Vocabulary,
    provider: str,
) -> dict:
    """Extract mentions with one provider, or return the rules parse.

    An unavailable provider sets ``parser`` to
    ``rules (fallback: <provider> unavailable)``. A network, HTTP, JSON, or
    schema failure sets
    ``rules (fallback: <provider> failed: <ExceptionClass>)``.
    """
    if provider not in _LLM_PROVIDERS or not _provider_available(provider):
        return _with_parser(listing_id, raw_text, vocab, _unavailable(provider))
    try:
        model, answer = _complete(provider, raw_text)
        items = validate_items(answer)
    except Exception as exc:
        # HTTPError owns the response body. Close it or the connection leaks.
        _close_quietly(exc)
        return _with_parser(listing_id, raw_text, vocab, _failed(provider, exc))
    return parse_listing_from_items(
        listing_id,
        raw_text,
        items,
        vocab,
        provider + ":" + model,
    )


def _present(name: str) -> bool:
    return bool(os.environ.get(name, "").strip())


def _missing(name: str) -> dict:
    return {"available": False, "reason": "set " + name}


def _named(name: str) -> dict:
    if _present(name):
        return {"available": True, "reason": ""}
    return _missing(name)


def _openai() -> dict:
    # The OpenAI model has no default, so a key alone is not enough.
    if not _present("OPENAI_API_KEY"):
        return _missing("OPENAI_API_KEY")
    if not _present("KITWISE_OPENAI_MODEL"):
        return _missing("KITWISE_OPENAI_MODEL")
    return {"available": True, "reason": ""}


def _ollama() -> dict:
    # No default model: a hidden name would pretend a local server exists.
    if not _present("KITWISE_OLLAMA_MODEL"):
        return _missing("KITWISE_OLLAMA_MODEL")
    if _ollama_chat_url() is None:
        return {"available": False, "reason": _OLLAMA_URL_REASON}
    return {"available": True, "reason": ""}


def _ollama_chat_url() -> str | None:
    """Return the loopback ``/api/chat`` URL, or None when it is not local."""
    raw = os.environ.get("KITWISE_OLLAMA_URL", "").strip() or _DEFAULT_OLLAMA_ORIGIN
    try:
        parsed = urlparse(raw)
        host = parsed.hostname
        port = parsed.port
    except ValueError:
        # urlparse("http://[::1") raises. available_providers() must not.
        return None
    if parsed.scheme not in ("http", "https") or not isinstance(host, str):
        return None
    if host not in _LOOPBACK_HOSTS:
        return None
    if parsed.username is not None or parsed.password is not None:
        return None
    if parsed.params or parsed.query or parsed.fragment:
        return None
    if parsed.path not in ("", "/"):
        return None
    authority = "[" + host + "]" if host == "::1" else host
    if port is not None:
        authority = authority + ":" + str(port)
    return parsed.scheme + "://" + authority + "/api/chat"


def _provider_available(provider: str) -> bool:
    info = available_providers().get(provider)
    return isinstance(info, dict) and bool(info.get("available"))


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
    return {"text": text, "kind": kind, "included": included}


def _resolve_item(
    item: object,
    vocab: Vocabulary,
    offers: list[dict],
    unresolved: list[dict],
    generic_hits: list[dict],
    excluded: list[str],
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
    clause = normalize(text)
    if _alias_match(vocab, clause, included, kind, offers, unresolved, excluded):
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


def _model(provider: str) -> str:
    if provider == "anthropic":
        chosen = os.environ.get("KITWISE_ANTHROPIC_MODEL", "").strip()
        return chosen or _DEFAULT_ANTHROPIC_MODEL
    if provider == "ollama":
        return os.environ.get("KITWISE_OLLAMA_MODEL", "").strip()
    return os.environ.get("KITWISE_OPENAI_MODEL", "").strip()


def _complete(provider: str, raw_text: str) -> tuple[str, str]:
    model = _model(provider)
    if provider == "anthropic":
        url = _ANTHROPIC_URL
        headers = {
            "x-api-key": os.environ.get("ANTHROPIC_API_KEY", "").strip(),
            "anthropic-version": _ANTHROPIC_VERSION,
            "content-type": "application/json",
        }
        payload = {
            "model": model,
            "max_tokens": 1024,
            "system": SYSTEM_PROMPT,
            "messages": [{"role": "user", "content": raw_text}],
        }
        data = _post_json(url, headers, payload)
    elif provider == "ollama":
        url = _ollama_chat_url()
        if url is None:
            raise ValueError("ollama_url")
        payload = {
            "model": model,
            "stream": False,
            "format": "json",
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": raw_text},
            ],
        }
        data = _post_ollama(url, payload)
    else:
        url = _OPENAI_URL
        headers = {
            "authorization": "Bearer " + os.environ.get("OPENAI_API_KEY", "").strip(),
            "content-type": "application/json",
        }
        payload = {
            "model": model,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": raw_text},
            ],
        }
        data = _post_json(url, headers, payload)
    return model, _answer(provider, data)


def _post_json(url: str, headers: dict[str, str], payload: dict) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=_TIMEOUT_SECONDS) as response:
        body = response.read()
    data = json.loads(body.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("response")
    return data


def _post_ollama(url: str, payload: dict) -> dict:
    # ProxyHandler({}) ignores http_proxy. urlopen would send the listing away.
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"content-type": "application/json"},
        method="POST",
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=_TIMEOUT_SECONDS) as response:
        body = response.read()
    data = json.loads(body.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("response")
    return data


def _answer(provider: str, payload: dict) -> str:
    if provider == "anthropic":
        return _anthropic_text(payload)
    if provider == "ollama":
        return _ollama_text(payload)
    return _openai_text(payload)


def _ollama_text(payload: dict) -> str:
    message = payload.get("message")
    if not isinstance(message, dict):
        raise ValueError("message")
    text = message.get("content")
    if not isinstance(text, str):
        raise ValueError("content")
    return text


def _anthropic_text(payload: dict) -> str:
    parts: list[str] = []
    for block in payload["content"]:
        if not isinstance(block, dict) or block.get("type") != "text":
            continue
        text = block["text"]
        if not isinstance(text, str):
            raise ValueError("text")
        parts.append(text)
    return "".join(parts)


def _openai_text(payload: dict) -> str:
    text = payload["choices"][0]["message"]["content"]
    if not isinstance(text, str):
        raise ValueError("content")
    return text
