"""The Gemini call for listing extraction, standard library only.

It only returns the model's text answer. ``kitwise/parser_llm.py`` validates it, resolves it
through the catalog and merges it with the rules parser. Availability checks never touch the
network.
"""

from __future__ import annotations

import json
import os
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request

from kitwise.parser_rules import LLM_KINDS

SYSTEM_PROMPT = (
    "You extract camera-gear mentions from one used-marketplace listing, which can be in any language. "
    "Return ONLY a JSON object: "
    '{"items": [{"text": string, "kind": "body"|"lens"|"adapter"|"battery"|"charger"|"memory_card"|"other", '
    '"included": boolean, "unclear": boolean, "name": string}]}. '
    "text: copy the item's words exactly as written in the listing (brand, model, focal length, aperture). "
    "included: false when the listing says the item is not included, missing, lost, broken or sold separately (for example 'no charger'). "
    "unclear: true when the listing does not make clear whether the item is included. "
    "name: the standard brand and model name of a camera body, lens or adapter (for example 'Nikon Z6 II' for 'zed 6 mark two'), "
    "whenever the listing identifies the model, even misspelled, abbreviated or spelled out; leave it out when the model is not identified, "
    "and never add a model number or generation the listing does not give. "
    "Only extract: do not assess compatibility, and list only items the listing mentions."
)
# Gemini enforces this shape with structured output.
GEMINI_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "items": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "text": {"type": "STRING"},
                    "kind": {"type": "STRING", "enum": list(LLM_KINDS)},
                    "included": {"type": "BOOLEAN"},
                    "unclear": {"type": "BOOLEAN"},
                    "name": {"type": "STRING"},
                },
                "required": ["text", "kind", "included"],
            },
        }
    },
    "required": ["items"],
}

LLM_PROVIDERS = ("gemini",)
_GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
_GEMINI_MODELS_URL = "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200"
# Fast models first: extraction needs no long thinking, and the newest models are often busy.
# KITWISE_GEMINI_MODEL sets other models, separated by commas, to try first.
_DEFAULT_GEMINI_MODELS = ("gemini-2.5-flash", "gemini-flash-lite-latest", "gemini-flash-latest")
# When a model is busy (503), out of quota (429, counted per model on the free tier), missing
# (404) or too slow, the next Flash model is tried: at most this many, within this many seconds.
GEMINI_MAX_MODELS = 5
GEMINI_BUDGET_SECONDS = 45
GEMINI_TIMEOUT_SECONDS = 15
_GEMINI_RETRY_CODES = (404, 429, 500, 502, 503, 504)
_GEMINI_FLASH_RE = re.compile(r"^gemini-(\d+(?:\.\d+)?)-flash(-lite)?$")
# Used when the model list itself can't be read.
_GEMINI_FALLBACKS = ("gemini-2.5-flash", "gemini-flash-lite-latest", "gemini-2.5-flash-lite")


def available_providers() -> dict:
    """Return availability for ``rules`` and ``gemini``, without a network call.

    When Gemini is unavailable, its ``reason`` names the missing key.
    """
    return {
        "rules": {"available": True, "reason": "offline, deterministic"},
        "gemini": _gemini(),
    }


def provider_available(provider: str) -> bool:
    """Return True when ``provider`` is an LLM provider that can be called now."""
    info = available_providers().get(provider)
    return provider in LLM_PROVIDERS and isinstance(info, dict) and bool(info.get("available"))


def complete(provider: str, raw_text: str) -> tuple[str, str]:
    """Send one listing to Gemini; return ``(model, answer_text)``."""
    if provider != "gemini":
        raise ValueError("provider")
    return _gemini_complete(raw_text)


def gemini_models() -> list[str]:
    """Return the Gemini models to try first: ``KITWISE_GEMINI_MODEL`` (comma-separated) or the default."""
    chosen = []
    for name in os.environ.get("KITWISE_GEMINI_MODEL", "").split(","):
        name = name.strip()
        if name.startswith("models/"):
            name = name[len("models/"):]
        if name and name not in chosen:
            chosen.append(name)
    return chosen or list(_DEFAULT_GEMINI_MODELS)


def _gemini_complete(raw_text: str) -> tuple[str, str]:
    """Ask Gemini, moving to the next Flash model while one is busy, out of quota or slow."""
    queue = gemini_models()
    tried: list[str] = []
    listed = False
    started = time.monotonic()
    failure: BaseException | None = None
    while queue and len(tried) < GEMINI_MAX_MODELS and time.monotonic() - started < GEMINI_BUDGET_SECONDS:
        model = queue.pop(0)
        if model in tried:
            continue
        tried.append(model)
        try:
            return model, _gemini_call(model, raw_text)
        except Exception as exc:
            if not _gemini_retryable(exc):
                raise
            _close(exc)
            failure = exc
        if not listed and not queue:
            # The models asked for are used up: try the key's other Flash models.
            listed = True
            queue.extend(name for name in _gemini_flash_models() if name not in tried and name not in queue)
    if failure is None:
        raise ValueError("no Gemini model")
    raise failure


def _gemini_call(model: str, raw_text: str) -> str:
    url = _GEMINI_URL.format(model=urllib.parse.quote(model, safe="-._"))
    headers = {"x-goog-api-key": _gemini_key(), "content-type": "application/json"}
    config = {"responseMimeType": "application/json", "responseSchema": GEMINI_SCHEMA, "temperature": 0}
    thinking = gemini_thinking(model)
    if thinking:
        config["thinkingConfig"] = thinking
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": raw_text}]}],
        "generationConfig": config,
    }
    return _gemini_text(_post_json(url, headers, payload, GEMINI_TIMEOUT_SECONDS))


def gemini_thinking(model: str) -> dict | None:
    """Return the least thinking a named model accepts: extraction needs none, and it is slow.

    Gemini 2.5 Flash takes ``thinkingBudget: 0``; Gemini 3 models take ``thinkingLevel: low``.
    Aliases such as ``gemini-flash-latest`` get no setting, since their model can change.
    """
    if model.startswith("gemini-2.5-flash") and "lite" not in model:
        return {"thinkingBudget": 0}
    if re.match(r"^gemini-3[\d.]*-flash", model):
        return {"thinkingLevel": "low"}
    return None


def _gemini_retryable(exc: BaseException) -> bool:
    if isinstance(exc, urllib.error.HTTPError):
        return exc.code in _GEMINI_RETRY_CODES
    if isinstance(exc, (socket.timeout, TimeoutError)):
        return True
    return isinstance(exc, urllib.error.URLError) and isinstance(exc.reason, (socket.timeout, TimeoutError))


def _gemini_flash_models() -> list[str]:
    """Return the key's stable Flash models, newest first and lite last; a fixed list on failure."""
    try:
        request = urllib.request.Request(_GEMINI_MODELS_URL, headers={"x-goog-api-key": _gemini_key()})
        with urllib.request.urlopen(request, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
        names = [
            str(model.get("name", "")).split("/", 1)[-1]
            for model in data.get("models", [])
            if isinstance(model, dict) and "generateContent" in (model.get("supportedGenerationMethods") or [])
        ]
    except Exception as exc:
        _close(exc)
        return list(_GEMINI_FALLBACKS)
    flash = []
    for name in names:
        match = _GEMINI_FLASH_RE.match(name)
        if match:
            version = tuple(int(part) for part in match.group(1).split("."))
            flash.append((bool(match.group(2)), tuple(-part for part in version), name))
    ordered = [name for _lite, _version, name in sorted(flash)]
    if "gemini-flash-lite-latest" in names:
        ordered.append("gemini-flash-lite-latest")
    return ordered or list(_GEMINI_FALLBACKS)


def _close(exc: BaseException) -> None:
    close = getattr(exc, "close", None)
    if callable(close):
        try:
            close()
        except Exception:
            return


def _gemini_key() -> str:
    return (os.environ.get("GEMINI_API_KEY", "").strip() or os.environ.get("GOOGLE_API_KEY", "").strip())


def _gemini() -> dict:
    if not _gemini_key():
        return {"available": False, "reason": "set GEMINI_API_KEY"}
    return {"available": True, "reason": ""}


def _post_json(url: str, headers: dict[str, str], payload: dict, timeout: float) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = response.read()
    data = json.loads(body.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("response")
    return data


def _gemini_text(payload: dict) -> str:
    candidates = payload.get("candidates")
    if not isinstance(candidates, list) or not candidates or not isinstance(candidates[0], dict):
        raise ValueError("candidates")
    content = candidates[0].get("content")
    parts = content.get("parts") if isinstance(content, dict) else None
    if not isinstance(parts, list):
        raise ValueError("parts")
    # Thinking models may add "thought" parts; only the answer counts.
    texts = [
        part["text"]
        for part in parts
        if isinstance(part, dict) and isinstance(part.get("text"), str) and not part.get("thought")
    ]
    if not texts:
        raise ValueError("text")
    return "".join(texts)
