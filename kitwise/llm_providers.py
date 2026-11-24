"""LLM providers for listing extraction: one HTTP call each, standard library only.

A provider only returns the model's text answer. ``kitwise/parser_llm.py`` validates it,
resolves it through the catalog and merges it with the rules parser. Availability checks
never touch the network.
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
from urllib.parse import urlparse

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

TIMEOUT_SECONDS = 30
LLM_PROVIDERS = ("gemini", "anthropic", "openai", "ollama")
_ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
_OPENAI_URL = "https://api.openai.com/v1/chat/completions"
_GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
_GEMINI_MODELS_URL = "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200"
_ANTHROPIC_VERSION = "2023-06-01"
_DEFAULT_ANTHROPIC_MODEL = "claude-opus-5-5"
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
_DEFAULT_OLLAMA_ORIGIN = "http://127.0.0.1:11434"
_LOOPBACK_HOSTS = ("localhost", "127.0.0.1", "::1")
_OLLAMA_URL_REASON = "KITWISE_OLLAMA_URL must be http or https on localhost"


def available_providers() -> dict:
    """Return availability for ``rules`` and each LLM provider.

    An unavailable provider's ``reason`` names the environment variable that blocks it.
    This function does not make a network call.
    """
    return {
        "rules": {"available": True, "reason": "offline, deterministic"},
        "gemini": _gemini(),
        "anthropic": _named("ANTHROPIC_API_KEY"),
        "openai": _openai(),
        "ollama": _ollama(),
    }


def provider_available(provider: str) -> bool:
    """Return True when ``provider`` is an LLM provider that can be called now."""
    info = available_providers().get(provider)
    return provider in LLM_PROVIDERS and isinstance(info, dict) and bool(info.get("available"))


def complete(provider: str, raw_text: str) -> tuple[str, str]:
    """Send one listing to ``provider``; return ``(model, answer_text)``."""
    if provider == "gemini":
        return _gemini_complete(raw_text)
    model = _model(provider)
    if provider == "anthropic":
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
        return model, _anthropic_text(_post_json(_ANTHROPIC_URL, headers, payload))
    if provider == "ollama":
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
        return model, _ollama_text(_post_ollama(url, payload))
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
    return model, _openai_text(_post_json(_OPENAI_URL, headers, payload))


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


def _present(name: str) -> bool:
    return bool(os.environ.get(name, "").strip())


def _missing(name: str) -> dict:
    return {"available": False, "reason": "set " + name}


def _named(name: str) -> dict:
    if _present(name):
        return {"available": True, "reason": ""}
    return _missing(name)


def _gemini_key() -> str:
    return (os.environ.get("GEMINI_API_KEY", "").strip() or os.environ.get("GOOGLE_API_KEY", "").strip())


def _gemini() -> dict:
    if not _gemini_key():
        return _missing("GEMINI_API_KEY")
    return {"available": True, "reason": ""}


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


def _model(provider: str) -> str:
    if provider == "anthropic":
        chosen = os.environ.get("KITWISE_ANTHROPIC_MODEL", "").strip()
        return chosen or _DEFAULT_ANTHROPIC_MODEL
    if provider == "ollama":
        return os.environ.get("KITWISE_OLLAMA_MODEL", "").strip()
    return os.environ.get("KITWISE_OPENAI_MODEL", "").strip()


def _post_json(url: str, headers: dict[str, str], payload: dict, timeout: float = TIMEOUT_SECONDS) -> dict:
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


def _post_ollama(url: str, payload: dict) -> dict:
    # ProxyHandler({}) ignores http_proxy. urlopen would send the listing away.
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"content-type": "application/json"},
        method="POST",
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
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
