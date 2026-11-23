"""Is an item offered, left out, or only described? Rules for the rules parser (spec §7.2).

Before the rules parser counts an item word such as "battery" or "SD card", it asks two things:

- ``describes_feature``: does the word only describe the camera, as in "battery charges over
  USB" or "dual SD card slots"? Then it is not an item at all.
- ``negated``: does the listing say the item is not included, as in "no charger",
  "NOT included: charger, battery" or "charger and battery not included"?

Commas join a list into one sentence, so a cue such as "not included:" reaches every item of
the list. A line that is only a cue ("Not included:") opens a list that runs until a blank line
or a line that starts with "Included".
"""

from __future__ import annotations

import re
from typing import Iterable

# A word right after the item word that makes it a feature, not an item:
# "battery charges in camera", "battery life", "battery grip", "dual SD card slots".
FEATURE_WORDS = frozenset({
    "charges", "charging", "life", "grip", "grips", "door", "cover", "compartment", "slot", "slots",
    "reader", "readers", "port", "level", "indicator", "drain", "drains", "contacts", "latch",
})
_NEXT_WORD_RE = re.compile(r"[ \-]*([a-z]+)")

# Words that may sit between a cue and the item it applies to, as in "no original Sony
# NP-FZ100 battery or charger". Alias and brand words are added per vocabulary.
LIST_WORDS = frozenset({
    ",", "-", "and", "or", "nor", "a", "an", "the", "any", "its", "their", "of", "original", "oem",
    "genuine", "spare", "extra", "second", "one", "two", "three", "x", "battery", "batteries",
    "batt", "batts", "charger", "chargers", "chrgr", "chgr", "usb", "usb-c", "memory", "card",
    "cards", "sd", "microsd", "cfexpress", "xqd", "adapter", "adapters", "lens", "lenses", "cap",
    "caps", "strap", "straps", "box", "manual", "cable", "cables", "cord", "hood", "bag", "case",
    "camera", "body", "kit", "wall", "plug", "power", "type",
})
# Words that carry meaning for the cues below, so they never count as list words.
CUE_WORDS = frozenset({
    "no", "not", "without", "w/o", "missing", "minus", "excluding", "excluded", "excludes", "with",
    "w/", "includes", "including", "included", "incl", "inc", "plus", "+", "comes", "come", "but",
    "doesn", "does", "don", "do", "didn", "did", "isn", "aren", "is", "are", "t", "have", "has",
    "sold", "separately", "provided", "supplied",
})

_NOT = r"(?:not|does not|do not|did not|doesn t|don t|didn t)"
_HAVE = r"(?:include|includes|included|including|incl|inc|come with|comes with|have|has)"
# Cues that open a comma list: "without battery, charger or card".
_LIST_CUES = r"without|w/o|minus|missing|excluding|excluded|excludes|" + _NOT + " " + _HAVE
LIST_CUE_RE = re.compile(r"(?:^| )(?:" + _LIST_CUES + r")$")
# "no" applies to the next item only: "no battery, charger included".
PREFIX_CUE_RE = re.compile(r"(?:^| )(?:no|" + _LIST_CUES + r")$")
PREFIX_POSITIVE_RE = re.compile(r"(?:^| )(?:with|w/|includes|including|included|plus|\+|comes with|come with)$")
# A cue after the item counts only when it ends the clause: "battery, charger not included",
# but not "Canon EOS R6 body, missing battery door".
POSTFIX_CUE_RE = re.compile(
    r"^(?:(?:(?:is|are|was|were) )?(?:not (?:included|incl|inc|provided|supplied)|missing|excluded|sold separately)"
    r"|(?:isn t|aren t|wasn t|weren t) (?:included|provided|supplied))(?: in the box)?(?: ,|$)"
)
POSTFIX_POSITIVE_RE = re.compile(r"^(?:(?:is|are) )?(?:included|incl|inc|provided|supplied)(?![a-z0-9])")
# A clause that is only a cue opens (or closes) a list on the following lines.
_HEADER_LEAD = r"^(?:- )?(?:what s |what is |items |things |also )?"
HEADER_NEGATIVE_RE = re.compile(
    _HEADER_LEAD + r"(?:not included|not incl|not in the box|excluded|missing|missing items|"
    + _NOT + " " + _HAVE + r")(?: in the box)?$"
)
HEADER_POSITIVE_RE = re.compile(
    _HEADER_LEAD + r"(?:included|includes|including|in the box|comes with|come with|you get|you will get)(?![a-z0-9])"
)


class ClauseContext:
    """What surrounds one clause: its comma-joined neighbours and an open "Not included:" list."""

    def __init__(self, before: list[str], after: list[str], header: bool) -> None:
        self.before = before
        self.after = after
        self.header = header


def list_words(phrases: Iterable[str]) -> frozenset[str]:
    """Return ``LIST_WORDS`` plus every word of ``phrases`` (aliases, brands), minus cue words."""
    words = set(LIST_WORDS)
    for phrase in phrases:
        words.update(phrase.split(" "))
    return frozenset(words - CUE_WORDS)


def describes_feature(clause: str, end: int) -> bool:
    """Return True when the word after ``clause[:end]`` makes the item word a camera feature."""
    match = _NEXT_WORD_RE.match(clause, end)
    return bool(match) and match.group(1) in FEATURE_WORDS


def _filler(token: str, fillers: frozenset[str]) -> bool:
    return token in fillers or any(character.isdigit() for character in token)


def _skip(tokens: list[str], fillers: frozenset[str]) -> str:
    index = 0
    while index < len(tokens) and _filler(tokens[index], fillers):
        index += 1
    return " ".join(tokens[index:])


def _skip_back(tokens: list[str], fillers: frozenset[str]) -> str:
    end = len(tokens)
    while end > 0 and _filler(tokens[end - 1], fillers):
        end -= 1
    return " ".join(tokens[:end])


def negated(before: list[str], after: list[str], context: ClauseContext, fillers: frozenset[str]) -> bool:
    """Return True when the listing says the item between ``before`` and ``after`` is not included.

    ``before`` and ``after`` are the clause tokens around the item. The item's own clause
    decides first: a negative cue right after it ("charger not included") or right before it
    ("no charger"), then a positive one ("battery included", "with battery"). Only then do
    the list rules apply: an open "Not included:" list, a list cue before the comma list
    ("without battery, charger"), and a negative cue after it ("battery, charger not included").
    """
    rest = _skip(after, fillers)
    head = _skip_back(before, fillers)
    if POSTFIX_CUE_RE.match(rest) or PREFIX_CUE_RE.search(head):
        return True
    if POSTFIX_POSITIVE_RE.match(rest) or PREFIX_POSITIVE_RE.search(head):
        return False
    if context.header:
        return True
    if context.before and LIST_CUE_RE.search(_skip_back(context.before + before, fillers)):
        return True
    return bool(context.after) and bool(POSTFIX_CUE_RE.match(_skip(after + context.after, fillers)))
