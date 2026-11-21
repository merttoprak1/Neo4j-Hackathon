"""Report which listing parsers can run.

The HTTP transport and system prompt are intentionally absent. Nothing in
this module opens a socket.
"""

from __future__ import annotations

import os


def available_providers() -> dict:
    """Return availability for ``rules``, ``anthropic``, and ``openai``.

    An unavailable provider's ``reason`` names the missing environment
    variable. This function does not make a network call.
    """
    return {
        "rules": {"available": True, "reason": "offline, deterministic"},
        "anthropic": _named("ANTHROPIC_API_KEY"),
        "openai": _openai(),
    }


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
