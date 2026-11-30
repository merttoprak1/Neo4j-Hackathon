"""Is an item offered, left out, or only described? Rules for the rules parser (spec §7.2).

Before the rules parser counts an item word such as "battery" or "SD card", it asks two things:

- ``describes_feature``: does the word only describe the camera, as in "battery charges over
  USB" or "dual SD card slots"? Then it is not an item at all.
- ``negated``: does the listing say the item is not included, as in "no charger",
  "NOT included: charger, battery" or "charger and battery not included"?

If none of those rules decides, an accessory with a doubt word next to it ("I lost the charger",
"everything except the charger", "charger not (use USB)") is ``unclear``. This rule does not try to
read the sentence. It only refuses to claim an accessory is included when the words around it
cast doubt; the parser then records an unresolved mention, so the report asks the seller instead
of showing a false "ok".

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
    "cards", "sd", "microsd", "cfexpress", "xqd", "cf", "compactflash", "adapter", "adapters", "lens", "lenses", "cap",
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

# The doubt rule: words that cast doubt on an accessory next to them, words that stop the
# search, and nouns that a doubt word may belong to instead ("3 batts no charger",
# "battery, no issues").
DOUBT_WORDS = frozenset({
    "not", "no", "t", "except", "excluding", "without", "w/o", "minus", "lost", "missing", "broken",
    "dead", "damaged", "faulty", "defective", "need", "needs", "needed", "separately", "never", "nor",
    "neither", "lacks", "lacking",
})
DOUBT_BARRIERS = frozenset({
    "but", "however", "although", "though", "while", "yet", "with", "w/", "includes", "including",
    "included", "plus", "+", "comes", "also",
})
OTHER_NOUNS = frozenset({
    "battery", "batteries", "batt", "batts", "charger", "chargers", "chrgr", "chgr", "card", "cards",
    "sd", "lens", "lenses", "adapter", "strap", "box", "cap", "caps", "manual", "cable", "bag", "case",
    "hood", "issues", "issue", "problems", "problem", "scratches", "scratch", "dents", "marks",
    "fungus", "haze", "damage", "wear", "signs", "errors", "dust",
})
DOUBT_WINDOW = 4

_NOT = r"(?:not|does not|do not|did not|doesn t|don t|didn t)"
_HAVE = r"(?:include|includes|included|including|incl|inc|come with|comes with|have|has)"
# Cues that open a comma list: "without battery, charger or card".
_LIST_CUES = r"without|w/o|minus|missing|excluding|excluded|excludes|(?:everything|all) but|" + _NOT + " " + _HAVE
LIST_CUE_RE = re.compile(r"(?:^| )(?:" + _LIST_CUES + r")$")
# "no" applies to the next item only: "no battery, charger included".
PREFIX_CUE_RE = re.compile(r"(?:^| )(?:no|" + _LIST_CUES + r")$")
PREFIX_POSITIVE_RE = re.compile(r"(?:^| )(?:with|w/|includes|including|included|plus|\+|comes with|come with)$")
# A cue after the item counts only when it ends the clause: "battery, charger not included",
# but not "Canon EOS R6 body, missing battery door".
POSTFIX_CUE_RE = re.compile(
    r"^(?:(?:(?:is|are|was|were) )?(?:not (?:included|incl|inc|provided|supplied)|missing|excluded|sold separately)"
    r"|(?:isn t|aren t|wasn t|weren t) (?:included|provided|supplied))(?: in the box)?"
    r"(?: usd \d[\d.,]*k?(?: obo| firm| ono)?)?(?: ,|$)"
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


def _opens_list(tokens: list[str], fillers: frozenset[str]) -> bool:
    """Return True when a list cue opens the comma list that ends with ``tokens``.

    The cue must be followed by an item, not by the comma: "not included: charger, battery"
    opens a list, but "battery is not included, charger is" does not.
    """
    end = len(tokens)
    while end > 0 and _filler(tokens[end - 1], fillers):
        end -= 1
    if end == len(tokens) or tokens[end] == ",":
        return False
    return bool(LIST_CUE_RE.search(" ".join(tokens[:end])))


CONTRACTION_STEMS = frozenset({
    "don", "doesn", "didn", "isn", "wasn", "aren", "weren", "can", "couldn", "won", "wouldn", "shouldn",
    "haven", "hasn", "hadn", "ain",
})


def _contractions_only(tokens: list[str]) -> list[str]:
    """Blank a lone "t" unless it ends a contraction: "don t" doubts, "T-Force" does not."""
    return [token if token != "t" or (index and tokens[index - 1] in CONTRACTION_STEMS) else ""
            for index, token in enumerate(tokens)]


def doubtful(before: list[str], after: list[str]) -> bool:
    """Return True when a doubt word sits within ``DOUBT_WINDOW`` tokens of the item."""
    before, after = _contractions_only(before), _contractions_only(after)
    for token in reversed(before[-DOUBT_WINDOW:]):
        if token in DOUBT_BARRIERS:
            break
        if token in DOUBT_WORDS:
            return True
    for index, token in enumerate(after[:DOUBT_WINDOW]):
        if token in DOUBT_BARRIERS:
            break
        if token in DOUBT_WORDS:
            following = [word for word in after[index + 1:] if word not in ("the", "a", "an", "any")]
            if following and following[0] in OTHER_NOUNS:
                continue
            return True
    return False


IN, OUT, UNCLEAR = "in", "out", "unclear"


def inclusion(
    before: list[str],
    after: list[str],
    context: ClauseContext,
    fillers: frozenset[str],
    cautious: bool = False,
) -> str:
    """Return ``OUT`` when the listing says the item between ``before`` and ``after`` is not
    included, ``UNCLEAR`` when doubt words surround an accessory (``cautious``), else ``IN``.

    ``before`` and ``after`` are the clause tokens around the item. The item's own clause
    decides first: a negative cue right after it ("charger not included") or right before it
    ("no charger"), then a positive one ("battery included", "with battery"). Only then do
    the list rules apply: an open "Not included:" list, a list cue before the comma list
    ("without battery, charger"), and a negative cue after it ("battery, charger not included").
    Last, with ``cautious`` (accessories), a doubt word next to the item makes it unclear.
    """
    rest = _skip(after, fillers)
    head = _skip_back(before, fillers)
    if POSTFIX_CUE_RE.match(rest) or PREFIX_CUE_RE.search(head):
        return OUT
    if POSTFIX_POSITIVE_RE.match(rest) or PREFIX_POSITIVE_RE.search(head):
        return IN
    if context.header:
        return OUT
    if context.before and _opens_list(context.before + before, fillers):
        return OUT
    # A cue that ends a comma list applies to accessories only: "battery, charger not included",
    # but not the camera in "A6700, battery is not included".
    if cautious and context.after and POSTFIX_CUE_RE.match(_skip(after + context.after, fillers)):
        return OUT
    return UNCLEAR if cautious and doubtful(before, after) else IN
