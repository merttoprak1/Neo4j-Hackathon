"""Spelling-tolerant alias patterns for the rules parser (spec §7.1).

Sellers write the same model many ways. An alias pattern accepts the common ones, so the
catalog does not need every spelling:

- Generations: an alias that ends in a Roman numeral, such as "a7 iii", also matches
  "a7 mark iii", "a7 mk3", "a7 mk 3", "a7 m3", "a7iii" and "a7 lll" (letter l for I).
  A bare digit ("z6 2") is not accepted: it could be a quantity, so it stays unresolved.
- Apertures: "f1.4" also matches "1.4", as in "EF 50mm 1.4".
- Focal lengths: "50mm" also matches "50", as in "Nikkor Z 50 1.8 S".
- Stabilization: "IS" may come before STM or USM ("ef-s 18-135mm stm" matches "EF-S 18-135mm IS STM").
- Separators: a space in an alias also matches a hyphen ("eos r6" matches "eos-r6"). A hyphen
  next to a letter is optional ("x-t3" matches "xt3" and "x t3"), except before a final "e" after
  digits: "b650-e" is a board variant and "b650e" the B650E chipset. A space may sit between a
  digit and the letter after it ("f4l" matches "f4 l"), and, in a hyphenated model code, a
  space or hyphen between a letter and the digit after it ("x-t3" matches "x-t 3", "xt-3").
"""

from __future__ import annotations

import re

GENERATION_DIGITS = {"ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6"}
_GENERATION_TAIL_RE = re.compile(r"^(?P<base>.*?[a-z0-9])(?P<sep> mark | mk | mk| )?(?P<roman>ii|iii|iv|v|vi)$")
# A number right after a body name is part of the name ("eos r 6", "z6 2") unless it
# counts something ("z6 2 batteries") or starts a price ("r6 2 100").
_NUMBER_AFTER_RE = re.compile(r"^ \d{1,2}(?= |$)")
COUNT_WORDS = frozenset({
    "x", "pcs", "pieces", "battery", "batteries", "batt", "batts", "bat", "charger", "chargers",
    "lens", "lenses", "card", "cards", "sd", "cfexpress", "xqd", "memory", "extra", "spare", "more",
    "original", "genuine", "oem", "of", "year", "years", "yrs", "month", "months", "week", "weeks",
    "day", "days", "owner", "owners", "k",
})


def _token_pattern(token: str) -> str:
    hyphenated = "-" in token
    out: list[str] = []
    for index, character in enumerate(token):
        previous = token[index - 1] if index else ""
        following = token[index + 1] if index + 1 < len(token) else ""
        if character == "-" and (previous.isalpha() or following.isalpha()):
            # "b650-e" is a board variant, but "b650e" is the B650E chipset: that hyphen (or a space) must be there
            out.append(r"[ \-]" if previous.isdigit() and token[index + 1:] == "e" else r"[ \-]?")
            continue
        if previous.isdigit() and character.isalpha():
            out.append(" ?")
        elif hyphenated and previous.isalpha() and character.isdigit():
            out.append(r"[ \-]?")
        out.append(re.escape(character))
    return "".join(out)


def _phrase(phrase: str) -> str:
    tokens = phrase.split(" ")
    parts = []
    for index, token in enumerate(tokens):
        if re.match(r"f\d", token):
            part = "f?" + _token_pattern(token[1:])
        elif re.fullmatch(r"[\d.\-]+mm", token):
            part = _token_pattern(token[:-2]) + "(?:mm)?"
        else:
            part = _token_pattern(token)
        if token in ("stm", "usm") and (index == 0 or tokens[index - 1] != "is"):
            part = r"(?:is[ \-])?" + part
        parts.append(part)
    return r"[ \-]".join(parts)


def _generation(roman: str) -> str:
    numerals = [roman]
    if set(roman) == {"i"}:
        numerals.append("l" * len(roman))
    numeral = "(?:" + "|".join(numerals) + ")"
    digit = GENERATION_DIGITS[roman]
    # "a7 iii", "a7iii", "a7-iii" (a hyphen for the space), "a7 mark 3", "a7 m3"
    return r"(?:[ \-]?(?:mark|mk)\.? ?(?:%s|%s)|[ \-]?m ?%s|[ \-]?%s)" % (numeral, digit, digit, numeral)


def alias_pattern(alias: str) -> re.Pattern[str]:
    """Return the spelling-tolerant pattern for one normalized alias."""
    tail = _GENERATION_TAIL_RE.match(alias)
    if tail and (tail.group("sep") or tail.group("base")[-1].isdigit()):
        body = _phrase(tail.group("base")) + _generation(tail.group("roman"))
    else:
        body = _phrase(alias)
    if alias.startswith("prograde "):
        body = body.replace("prograde", r"prograde(?: digital)?", 1)
    return re.compile("(?<![a-z0-9])" + body + "(?![a-z0-9])")


def ends_in_generation(alias: str) -> bool:
    """Return True when the alias already names a generation, as in "sony a7 iii"."""
    return alias.rsplit(" ", 1)[-1] in GENERATION_DIGITS


def number_after(clause: str, end: int) -> str | None:
    """Return " <n>" when a number right after a body name looks like part of the name."""
    match = _NUMBER_AFTER_RE.match(clause[end:])
    if not match:
        return None
    following = clause[end + match.end():].split()
    if following and (following[0] in COUNT_WORDS or following[0][:1].isdigit()):
        return None
    return match.group(0)
