from __future__ import annotations

import re
from typing import Any, Callable, Sequence

from kitwise.listing_terms import PRICE_RE, BodySaleContext, body_role, parse_price
from kitwise.negation import (
    HEADER_NEGATIVE_RE,
    HEADER_POSITIVE_RE,
    OUT,
    UNCLEAR,
    ClauseContext,
    describes_feature,
    inclusion,
    list_words,
)
from kitwise.queries import ALIAS_VOCABULARY, BRAND_KEYWORDS, LENS_SPECS
from kitwise.spelling import alias_pattern, ends_in_generation, number_after

# " - " separates clauses, except inside a spaced focal range ("24 - 50mm").
CLAUSE_SPLIT_RE = re.compile(
    r"[\n;!?()]|(?<!\d),|,(?!\d{3}(?!\d))|(?<!\d)\.(?!\d)|(?<!\d)\s-\s|\s-\s(?!\d{1,3}\s?[mM][mM](?![a-zA-Z0-9]))"
)
PARAGRAPH_SPLIT_RE = re.compile(r"\n[ \t]*\n")
NEGATIVE_ANSWER_RE = re.compile(
    r"[?:][ \t]*(?:nope|nah|no|none)(?=[ \t]*(?:[.,!?;\r\n$]|$))", re.IGNORECASE
)
# A lens or accessory sold on its own with a fault ("for parts", "fungus", "AF not working") is not a working item.
ITEM_FAULT_RE = re.compile(
    r"(?<![a-z0-9])(?:for (?:parts|spares)(?: or repair)?|parts only|spares or repair|as[ -]is|"
    r"(?:does not|doesn t|won t|will not|can t|cannot) (?:power on|turn on|work|focus|autofocus|zoom|charge|hold (?:a )?charge|read|format)|"
    r"not (?:working|tested)|non[ -]working|untested|broken|faulty|defective|err(?:or)? ?\d{1,3}|"
    r"fungus|haze|hazy|separation|mou?ld|"
    r"(?:af|autofocus|focus|aperture|zoom|stabili[sz](?:er|ation)|vr|ois|motor) (?:is )?(?:not working|broken|stuck|fails|failure|issues?|problems?|errors?))"
    r"(?![a-z0-9])"
)
_FAULT_NEGATORS = frozenset({"no", "without", "zero", "never", "not", "nothing", "free"})
_FAULT_LIST_WORDS = frozenset({
    "fungus", "haze", "hazy", "separation", "mold", "mould", "scratches", "scratch", "marks", "dust", "dents",
    "or", "and", "nor", "any", "signs", "of", ",", "/", "issues", "problems",
})
# "Sony 85 1.8": a focal length and an aperture name a lens even without "mm" or "f".
FOCAL_APERTURE_RE = re.compile(r"(?<![a-z0-9.\-])\d{2,3}(?:-\d{2,3})?(?:mm)? (?:f ?)?\d{1,2}\.\d(?![a-z0-9.])")
# A thread size names a cap, filter or hood, not a lens: "58mm lens cap", "UV filter 58mm".
LENS_ACCESSORY_AFTER_RE = re.compile(
    r"^\s+(?:lens\s+)?(?:caps?|filters?|hoods?|(?:step[ -]?(?:up|down)\s+)?rings?|threads?|uv|cpl|nd\d*|polari[sz]ers?)(?![a-z0-9])"
)
LENS_ACCESSORY_BEFORE_RE = re.compile(r"(?:^| )(?:uv|cpl|nd\d*|polari[sz]er|filters?|caps?|hoods?)\s+$")
# A title that marks the post as sold or as a request to buy.
NOT_FOR_SALE_RE = re.compile(
    r"^(?:sold|wtb|wanted|iso|in search of|looking for|looking to buy)(?![a-z0-9])(?! (?:separately|as|with|out))"
    r"|(?:^| )sold$"
)
# The lens's parts, not the lens: "lens cap broken" says nothing about the optics.
LENS_PART_RE = re.compile(r"(?<![a-z0-9])lens (?:caps?|hoods?|cloth|pen|filters?|bag|case|pouch|mount cap|box)(?![a-z0-9])")
# "64GB SDXC U3", "SD card V30": an SD card whose speed class the listing states.
SD_WORD_RE = re.compile(r"(?<![a-z0-9])(?:micro ?)?sd(?:hc|xc)?(?: cards?)?(?![a-z0-9])")
SD_SPEED_RE = re.compile(r"(?<![a-z0-9])(v90|v60|v30|u3|v10|u1|class 10|c10)(?![a-z0-9])")
SD_SPEED_PRODUCTS = {"v90": "generic-sd-v90", "v60": "generic-sd-v60", "v30": "generic-sd-v30", "u3": "generic-sd-v30",
                     "v10": "generic-sd-v10", "u1": "generic-sd-v10", "class 10": "generic-sd-v10", "c10": "generic-sd-v10"}
# "kit lens" names a lens without saying which one.
UNNAMED_LENS_RE = re.compile(
    r"(?<![a-z0-9])(?<!no )(?<!without )(?:(?:kit|stock|standard) lens(?:es)?"
    r"|(?:and|with|plus|w|includes?|including)(?: an?| the| one| its)? lens(?:es)?)(?![a-z0-9])"
    r"(?! (?:caps?|hoods?|cloth|pen|filters?|bag|case|pouch|mount|box|adapters?|cleaning|wipes?))"
)
# A lens named by its spec: "24-70mm f4", "50 f 1.8", "85mm 1.4". A whole-number aperture needs its "f",
# so "50mm 2 batteries" is not a 50mm f/2.
LENS_SPEC_RE = re.compile(
    r"(?<![a-z0-9.\-])(\d{1,3}(?:-\d{1,3})?)(?:mm)? ?(?:f ?(\d{1,2}(?:\.\d)?)|(\d\.\d))(?![a-z0-9.])"
)
LENS_NAME_FOCAL_RE = re.compile(r"(\d{1,3}(?:-\d{1,3})?)mm")
LENS_NAME_APERTURE_RE = re.compile(r"[fF]/(\d+(?:\.\d+)?)")
# Words around a lens spec that do not name a model ("with", "lens", "kit").
SPEC_FILLER = frozenset({
    "a", "an", "the", "and", "with", "w", "w/", "plus", "its", "one", "lens", "lenses", "kit", "includes",
    "including", "also", "original", "mm", "f",
})
# Words that end a quoted mention without naming anything: "Sigma 24-70mm lens and".
TRAILING_WORDS = frozenset({"and", "with", "plus", "w", "w/", "&", "+", "or", "the", "a", "an", "of", "for"})
# "$450" becomes "usd 450" in a clause; an "ask the seller" line should not quote the price.
PRICE_WORDS_RE = re.compile(r"(?:^| )usd(?: \d[\d.,]*k?)?(?= |$)")
# "with everything" and "everything included" cover the battery and charger a camera comes with
# (not a memory card). "Everything works" says nothing about what is included.
EVERYTHING_RE = re.compile(
    r"(?<![a-z0-9])(?:(?:with|comes with|come with|includes|including|incl) "
    r"(?:everything|all (?:the )?(?:original )?accessories)|everything (?:is )?included|everything in the box|"
    r"all (?:the )?(?:original )?accessories (?:are )?included)(?![a-z0-9])"
)
UNSUPPORTED_BODIES = (
    (re.compile(r"\bricoh gr iiix\b"), "Ricoh GR IIIx", ()),
    (re.compile(r"\b(?:(?:canon )?(?:eos )?r5[ -]?c)\b"), "Canon EOS R5 C", ("canon-eos-r5",)),
    (re.compile(r"\b(?:nikon )?z ?5 ?ii ?c\b"), "Nikon Z5 IIC", ("nikon-z5", "nikon-z5-ii")),
)
GENERATION_SUFFIX_RE = re.compile(
    r"^\s*(?:s\s+)?(?:(?:mark|mk)\.?\s*(?:ii|iii|iv|v|2|3|4|5)|ii|iii|iv|m[2-5])(?![a-z0-9])"
)
APERTURE_END_RE = re.compile(r"\bf\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?$")
APERTURE_CONTINUATION_RE = re.compile(r"^(?:\.\d+|-\d+(?:\.\d+)?)")
LENS_LIKE_RE = re.compile(
    r"(?<![a-z0-9.])\d{1,3}(?:-\d{1,3})?mm(?![a-z0-9])|(?<![a-z0-9.])\d{2,3}-\d{2,3}l?(?![a-z0-9])"
)
GENERIC_KEYWORD_RES = (
    ("battery", re.compile(r"(?<![a-z0-9])(?:bat{1,2}[ae]?r{1,2}(?:y|ies|ys)|batts?)(?![a-z0-9])")),
    ("charger", re.compile(r"(?<![a-z0-9])(?:cha?r?ge?rs?)(?![a-z0-9])")),
    ("memory_card", re.compile(
        r"(?<![a-z0-9])(?:memory cards?|\d+\s?gb cards?|"
        r"(?:\d+(?:\s*x)?\s+cfexpress(?:\s+\d+\s?gb)?|cfexpress\s+\d+\s?gb)(?: cards?)?)(?![a-z0-9])"
    )),
    ("adapter", re.compile(r"(?<![a-z0-9])adapters?(?![a-z0-9])")),
)
EXCLUDES_LENS_RE = re.compile(
    r"(?<![a-z0-9])(?:body only|no lens|no lenses|without lens|without a lens)(?![a-z0-9])"
    r"(?! (?:adapters?|caps?|hoods?|cloth|pen|bag|case|filters?|mount))"
)
BODY_WORD_RE = re.compile(r"(?<![a-z0-9])(?:body|camera)(?![a-z0-9])")
LENS_WORD_RE = re.compile(r"(?<![a-z0-9])lens(?![a-z0-9])")
ACCESSORY_KINDS = ("battery", "charger", "memory_card")
LLM_KINDS = ("body", "lens", "adapter", "battery", "charger", "memory_card", "other")
SUGGEST_STOPWORDS = frozenset({
    "a", "an", "the", "and", "with", "w/", "for", "kit", "lens", "body", "camera", "only", "new", "used",
    "mint", "mount", "adapter", "battery", "batteries", "charger", "card", "also", "have", "if", "you",
    "want", "it", "is", "in", "of",
})
SUGGEST_LIMIT = 3
# Words an official product name adds without changing which product it is
# ("Canon RF 24-105mm F4 L IS USM", "Sony a7 III mirrorless camera body").
NAME_DESCRIPTORS = frozenset({
    "camera", "body", "mirrorless", "digital", "lens", "kit", "adapter", "mount", "is", "usm", "stm",
    "oss", "vr", "wr", "ois",
})


# A focal range written with a dash of any kind, spaced or not: "24 - 50mm", "24\u201350mm", "24 \u2013 50mm".
FOCAL_DASH_RE = re.compile(r"(?<![\d.])(\d{1,3}) ?[\-\u2010-\u2015\u2212] ?(\d{1,3})mm(?![a-z0-9])")
# An aperture range written with a typographic dash: "f/3.5\u20135.6".
APERTURE_DASH_RE = re.compile(r"(?<![a-z0-9])(f\d{1,2}(?:\.\d)?) ?[\u2010-\u2015\u2212] ?(?=\d)")
# A focal range written with a space: "24 50mm". _join_focal_range decides whether it is one.
FOCAL_SPACE_RE = re.compile(r"(?<![a-z0-9.,$/\-])(\d{1,3}) (\d{2,3})mm(?![a-z0-9])")


def _join_focal_range(match: re.Match[str]) -> str:
    """Read "24 50mm" as the zoom range "24-50mm", but leave a count or a list of primes alone.

    The short end must be 8mm or more ("2 50mm lenses" is a count), the long end at least 1.5 times
    it and at most 800mm, and the word before must not be a number or a price ("35 50 85mm" lists
    three primes; "$24 50mm" is a price).
    """
    short, long_ = int(match.group(1)), int(match.group(2))
    before = match.string[:match.start()].split()
    previous = before[-1] if before else ""
    if short < 8 or long_ > 800 or long_ < 1.5 * short or previous in ("usd", "x") \
            or re.fullmatch(r"\d{1,3}(?:mm)?", previous):
        return match.group(0)
    return "%s-%smm" % (match.group(1), match.group(2))


def normalize(text: str) -> str:
    """Return the catalog form of ``text``."""
    normalized = text.replace("\u03b1", "a").replace("\u0391", "a").lower()
    normalized = re.sub(r"\bnikon zed\s+(\d+)\b", r"nikon z\1", normalized)
    normalized = re.sub(r"\bmark two\b", "mark ii", normalized)
    normalized = re.sub(r"\bf/\s*(?=\d)", "f", normalized)
    normalized = re.sub(r"(?<![\d.])(\d{2,3}(?:-\d{2,3})?(?:\s?mm)?)\s?/\s?(\d{1,2}(?:\.\d)?)(?![\d/])", r"\1 f\2", normalized)
    normalized = re.sub(r"(?<![\d.:])1:(?=\d)", "f", normalized)
    normalized = re.sub(r"(\d)\s+mm\b", r"\1mm", normalized)
    normalized = FOCAL_DASH_RE.sub(r"\1-\2mm", normalized)
    normalized = APERTURE_DASH_RE.sub(r"\1-", normalized)
    normalized = FOCAL_SPACE_RE.sub(_join_focal_range, normalized)
    normalized = re.sub(r"[^a-z0-9./+\-]+", " ", normalized)
    return re.sub(r"\s+", " ", normalized).strip()


def suggestion_tokens(text: str) -> list[str]:
    """Return ordered tokens used for "Did you mean …?" matching."""
    seen: set[str] = set()
    tokens: list[str] = []
    for token in normalize(text).split(" "):
        if len(token) > 2 and token.endswith("mm"):
            token = token[:-2]
        if len(token) < 2 or token in SUGGEST_STOPWORDS or token in seen:
            continue
        seen.add(token)
        tokens.append(token)
    return tokens


def _phrase_pattern(phrase: str) -> re.Pattern[str]:
    return re.compile("(?<![a-z0-9])" + re.escape(phrase) + "(?![a-z0-9])")


class AliasEntry:
    """One vocabulary alias, already ordered longest-first by the query."""

    def __init__(
        self,
        alias: str,
        product_ids: list[str],
        kinds: list[str],
        generic: bool,
        tokens: set[str],
        pattern: re.Pattern[str],
        mount_patterns: list[list[re.Pattern[str]]],
    ) -> None:
        self.alias = alias
        self.product_ids = product_ids
        self.kinds = kinds
        self.generic = generic
        self.tokens = tokens
        self.pattern = pattern
        self.mount_patterns = mount_patterns

    @property
    def kind(self) -> str | None:
        if len(self.kinds) == 1:
            return self.kinds[0]
        return None


class LensSpec:
    """A catalog lens's focal length, maximum aperture, mounts and name words."""

    def __init__(self, product_id: str, focal: str, aperture: float, mounts: list[str], words: set[str]) -> None:
        self.product_id = product_id
        self.focal = focal
        self.aperture = aperture
        self.mounts = mounts
        self.words = words


def _words(text: str) -> set[str]:
    words = set(normalize(text).split(" "))
    return words | {part for word in words for part in word.split("-")}


class Vocabulary:
    """Alias and brand phrases loaded from the graph."""

    def __init__(
        self,
        aliases: list[AliasEntry],
        brand_keywords: list[tuple[str, str, re.Pattern[str]]],
        mount_rows: list[dict] | None = None,
    ) -> None:
        self.aliases = aliases
        self.brand_keywords = brand_keywords
        self.list_words = list_words(
            [row.alias for row in aliases] + [keyword for keyword, _brand_id, _pattern in brand_keywords]
        )
        self.product_kinds: dict[str, str] = {}
        self.product_aliases: dict[str, list[str]] = {}
        for row in aliases:
            for product_id in row.product_ids:
                self.product_aliases.setdefault(product_id, []).append(row.alias)
                if row.kind is not None:
                    self.product_kinds.setdefault(product_id, row.kind)
        self._brand_words = {word for keyword, _brand_id, _pattern in brand_keywords for word in keyword.split(" ")}
        # Each alias's core ("z6ii" for "nikon z 6 ii"), so a name differing only in spacing,
        # brand, "mark" or descriptor words still finds its product.
        self._cores: dict[str, set[str]] = {}
        for row in aliases:
            if not row.generic and len(row.product_ids) == 1:
                self._cores.setdefault(self._core(row.alias), set()).add(row.product_ids[0])
        # Lens specs and body mounts (LENS_SPECS), for "Nikon Z6 II with 24-70mm f/4 lens".
        self.body_mounts: dict[str, list[str]] = {}
        self.lens_specs: list[LensSpec] = []
        for row in mount_rows or []:
            product_id, mounts = str(row["product_id"]), [str(mount) for mount in row["mounts"]]
            if row["kind"] == "body":
                self.body_mounts[product_id] = mounts
                continue
            focal = LENS_NAME_FOCAL_RE.search(row["name"])
            aperture = LENS_NAME_APERTURE_RE.search(row["name"])
            if not focal or not aperture:
                continue
            words = _words(row["name"])
            for text in self.product_aliases.get(product_id, []) + list(row["mount_keywords"] or []):
                words |= _words(text)
            self.lens_specs.append(LensSpec(product_id, focal.group(1), float(aperture.group(1)), mounts, words))

    def _core(self, text: str) -> str:
        return "".join(self._core_words(text)).replace("-", "")

    def _core_words(self, text: str) -> list[str]:
        skip = NAME_DESCRIPTORS | self._brand_words | {"mark", "mk"}
        return [word for word in normalize(text).split(" ") if word and word not in skip]

    def same_product(self, name: str, product_id: str) -> bool:
        """Return True when ``name`` only rewords one of the product's catalog names.

        "Nikon Z 6II" and "Sony A7 III (ILCE-7M3)" are the same products as their catalog
        names, but "Canon EOS R5 C" is not the EOS R5: its "C" is in no EOS R5 name.
        """
        words = self._core_words(name)
        if not words:
            return False
        aliases = self.product_aliases.get(product_id, [])
        known = {word for alias in aliases for word in self._core_words(alias)}
        if all(word in known for word in words):
            return True
        compact = "".join(words).replace("-", "")
        return any(compact == self._core(alias) for alias in aliases)

    def exact_product(self, name: str, kind: str | None = None) -> str | None:
        """Return the one product whose alias matches all of ``name``, else None.

        An LLM's standard product name counts only when it is a catalog name in full:
        "Nikon Z6 II" resolves, but "Canon EOS R5 C" does not resolve to the EOS R5.
        """
        text = normalize(name)
        plain = " ".join(word for word in text.split(" ") if word not in NAME_DESCRIPTORS)
        found: set[str] = set()
        for row in self.aliases:
            if row.generic or not text:
                continue
            if not (row.pattern.fullmatch(text) or (plain and row.pattern.fullmatch(plain))):
                continue
            product_ids = row.product_ids
            if len(product_ids) > 1:
                product_ids = [
                    product_id
                    for product_id, patterns in zip(row.product_ids, row.mount_patterns)
                    if any(pattern.search(text) for pattern in patterns)
                ]
            found.update(product_ids)
        if not found:
            found = set(self._cores.get(self._core(name), set()))
        if len(found) != 1:
            return None
        product_id = found.pop()
        if kind is not None and self.product_kinds.get(product_id, kind) != kind:
            return None
        return product_id

    @classmethod
    def from_store(cls, store: Any) -> Vocabulary:
        """Load ``ALIAS_VOCABULARY`` and ``BRAND_KEYWORDS`` from ``store``."""
        aliases: list[AliasEntry] = []
        for row in store.run(ALIAS_VOCABULARY):
            product_ids = [str(product_id) for product_id in row["product_ids"]]
            mount_keywords = [list(words or []) for words in (row["mount_keywords"] or [])]
            paired = sorted(zip(product_ids, mount_keywords), key=lambda item: item[0])
            if paired:
                product_ids = [product_id for product_id, _words in paired]
                mount_keywords = [words for _product_id, words in paired]
            alias = str(row["alias"])
            aliases.append(
                AliasEntry(
                    alias=alias,
                    product_ids=product_ids,
                    kinds=[str(kind) for kind in row["kinds"]],
                    generic=bool(row["generic"]),
                    tokens=set(suggestion_tokens(alias)),
                    pattern=alias_pattern(alias),
                    mount_patterns=[
                        [_phrase_pattern(word) for word in words if word]
                        for words in mount_keywords
                    ],
                )
            )
        brands: list[tuple[str, str, re.Pattern[str]]] = []
        for row in store.run(BRAND_KEYWORDS):
            keyword = str(row["keyword"])
            if keyword:
                brands.append((keyword, str(row["brand_id"]), _phrase_pattern(keyword)))
        return cls(aliases, brands, store.run(LENS_SPECS))

    def suggest(self, text: str, kind_hint: str | None) -> list[str]:
        """Return up to ``SUGGEST_LIMIT`` product ids for an unresolved mention."""
        mention = set(suggestion_tokens(text))
        scores: dict[str, int] = {}
        for row in self.aliases:
            if row.generic:
                continue
            if kind_hint is not None and kind_hint not in row.kinds:
                continue
            hits = mention & row.tokens
            if not any(any(character.isdigit() for character in hit) for hit in hits):
                continue
            score = len(hits)
            for product_id in row.product_ids:
                if score > scores.get(product_id, 0):
                    scores[product_id] = score
        ranked = sorted(scores, key=lambda product_id: (-scores[product_id], product_id))
        return ranked[:SUGGEST_LIMIT]


def _clauses(raw_text: str) -> list[str]:
    clauses: list[str] = []
    for part in CLAUSE_SPLIT_RE.split(raw_text):
        clause = normalize(part)
        if clause:
            clauses.append(clause)
    return clauses


# A parenthesized mount is part of a lens name. Other parentheses still delimit clauses.
_MOUNT_QUALIFIER = re.compile(
    r"\(\s*((?:for )?(?:sony[ -]e|fuji(?:film)?[ -]x|nikon[ -][zf]|canon[ -](?:rf|ef(?:-?[sm])?)|(?<=for )(?:canon|nikon)"
    r"|ef(?:-?[sm])?[ -]mount|f[ -]mount|ef(?:-?[sm])?|rf(?:-s)?)(?:[ -]mount)?)\s*\)",
    re.IGNORECASE,
)
_CLAUSE_PARTS_RE = re.compile("(" + CLAUSE_SPLIT_RE.pattern + ")")
_NO_MARK_LEAD = re.compile("(^|\n)[ \t]*[\u274c\u2716\u2717\u2718\U0001F6AB\u26d4\u274e]\ufe0f?[ \t]*")
_NO_MARK = re.compile("[ \t]*[\u274c\u2716\u2717\u2718\U0001F6AB\u26d4\u274e]\ufe0f?")
_YES_MARK_LEAD = re.compile("(^|\n)[ \t]*[\u2705\u2714\u2611\u2713]\ufe0f?[ \t]*")
_YES_MARK = re.compile("[ \t]*[\u2705\u2714\u2611\u2713]\ufe0f?")
# "16gb sd" and "64GB SDXC" name an SD card even without the word "card".
_SD_SHORTHAND = re.compile(r"(?<![a-z0-9])\d+\s?(?:gb|gigs?)\s?sd(?:hc|xc)?(?![a-z0-9])(?!\s*cards?(?![a-z0-9]))", re.IGNORECASE)
_CFE_TYPE = re.compile(r"\bcfe\s+(?:type\s+)?([ab])\b", re.IGNORECASE)
# Capacity and brand alone may describe a USB drive. Ask when they form a bundle item.
_UNSPECIFIED_STORAGE = re.compile(
    r"(?:^|\b(?:with|includes?|including|and|w/)\s+|\+\s*)(\d+\s?gb sandisk|sandisk \d+\s?gb)\.?$"
)


def _sentences(paragraph: str) -> list[list[str]]:
    """Group a paragraph's clauses into sentences: clauses joined by commas stay together."""
    paragraph = paragraph.replace("&", " and ")
    # Keep a dollar amount from looking like a camera generation after punctuation is stripped.
    paragraph = re.sub(r"\$\s*(?=\d)", "USD ", paragraph)
    paragraph = _MOUNT_QUALIFIER.sub(r" \1;", paragraph)
    # Checklists: "❌ charger" / "charger ❌" is not included; "✅ battery" / "battery ✅" is.
    paragraph = _NO_MARK_LEAD.sub(r"\1no ", paragraph)
    paragraph = _NO_MARK.sub(" not included", paragraph)
    paragraph = _YES_MARK_LEAD.sub(r"\1", paragraph)
    paragraph = _YES_MARK.sub(" included", paragraph)
    paragraph = _SD_SHORTHAND.sub(lambda match: match.group(0) + " card", paragraph)
    paragraph = _CFE_TYPE.sub(r"CFexpress type \1", paragraph)
    sentences: list[list[str]] = [[]]
    for index, part in enumerate(_CLAUSE_PARTS_RE.split(NEGATIVE_ANSWER_RE.sub(" not included.", paragraph))):
        if index % 2:
            if part != "," and sentences[-1]:
                sentences.append([])
            continue
        clause = normalize(part)
        if clause:
            sentences[-1].append(clause)
    return [sentence for sentence in sentences if sentence]


def _clause_contexts(raw_text: str) -> list[tuple[str, ClauseContext]]:
    """Return the clauses of ``_clauses`` in order, each with its ``ClauseContext``."""
    found: list[tuple[str, ClauseContext]] = []
    for paragraph in PARAGRAPH_SPLIT_RE.split(raw_text):
        header = False
        for sentence in _sentences(paragraph):
            for index, clause in enumerate(sentence):
                if HEADER_NEGATIVE_RE.match(clause):
                    header = True
                elif HEADER_POSITIVE_RE.match(clause):
                    header = False
                before = [token for part in sentence[:index] for token in part.split(" ") + [","]]
                after = [token for part in sentence[index + 1:] for token in [","] + part.split(" ")]
                found.append((clause, ClauseContext(before, after, header)))
    return found


def _title(raw_text: str) -> str:
    for line in raw_text.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped[:80]
    return ""


def _token_spans(clause: str) -> list[tuple[str, int, int]]:
    return [(match.group(0), match.start(), match.end()) for match in re.finditer(r"\S+", clause)]


def _overlaps(span: tuple[int, int], spans: list[tuple[int, int]]) -> bool:
    start, end = span
    for other_start, other_end in spans:
        if start < other_end and other_start < end:
            return True
    return False


def _add_unique(items: list[str], value: str) -> None:
    if value not in items:
        items.append(value)


def _context(
    tokens: list[tuple[str, int, int]],
    span: tuple[int, int],
    matched: str,
    before: int,
    after: int,
) -> str:
    start, end = span
    previous = [token for token, token_start, token_end in tokens if token_end <= start]
    following = [token for token, token_start, token_end in tokens if token_start >= end]
    parts: list[str] = []
    if before and previous:
        parts.append(previous[-1])
    parts.append(matched)
    if after:
        parts.extend(following[:after])
    return " ".join(parts)


NegationCheck = Callable[[tuple[int, int], bool], str]


def _unclear(clause: str, kind: str | None) -> dict:
    """An accessory the listing mentions with doubt: the report asks the seller about it."""
    return {"text": clause[:80], "kind_hint": kind, "reason": "unclear", "candidates": []}


def _unknown_variant(text: str, kind: str | None, base_product_ids: Sequence[str]) -> dict:
    return {
        "text": text,
        "kind_hint": kind,
        "reason": "unknown_variant",
        "candidates": [],
        "base_product_ids": list(base_product_ids),
    }


def _negation_check(
    tokens: list[tuple[str, int, int]],
    context: ClauseContext,
    fillers: frozenset[str],
) -> NegationCheck:
    def check(span: tuple[int, int], cautious: bool) -> str:
        start, end = span
        before = [token for token, _token_start, token_end in tokens if token_end <= start]
        after = [token for token, token_start, _token_end in tokens if token_start >= end]
        return inclusion(before, after, context, fillers, cautious)

    return check


def _collect(
    rows: list[AliasEntry],
    clause: str,
    spans: list[tuple[int, int]],
) -> list[tuple[int, int, AliasEntry]]:
    found: list[tuple[int, int, AliasEntry]] = []
    for row in rows:
        for match in row.pattern.finditer(clause):
            span = (match.start(), match.end())
            if _overlaps(span, spans):
                continue
            spans.append(span)
            found.append((span[0], span[1], row))
    found.sort(key=lambda item: (item[0], item[1]))
    return found


def _note_offer(
    row: AliasEntry,
    kind: str | None,
    nongeneric_kinds: set[str],
    unambiguous_kinds: set[str],
) -> None:
    if kind is None:
        return
    unambiguous_kinds.add(kind)
    if not row.generic:
        nongeneric_kinds.add(kind)


# Words that may join a list of cameras: "for Nikon Z5, Z6 / Z7 and Z8".
LIST_JOIN_WORDS = frozenset({"and", "or", "&", "/", ",", "+", "the"})


def _continues_list(gap: str, list_words: frozenset) -> bool:
    """Return True when only joining words or brand names sit between two camera names."""
    return all(word in LIST_JOIN_WORDS or word in list_words for word in re.findall(r"[a-z0-9&+/]+|,", gap))


def _apply_matches(
    matches: list[tuple[int, int, AliasEntry]],
    clause: str,
    offers: list[dict],
    unresolved: list[dict],
    nongeneric_kinds: set[str],
    unambiguous_kinds: set[str],
    excluded: list[str] | None = None,
    is_negated: NegationCheck | None = None,
    brand_words: frozenset = frozenset(),
) -> None:
    reference_end: int | None = None  # where the last camera named as a target ("lens for Nikon Z5") ends
    for index, (start, end, row) in enumerate(matches):
        kind = row.kind
        if is_negated is not None:
            if kind in ACCESSORY_KINDS and describes_feature(clause, end):
                continue
            state = is_negated((start, end), kind in ACCESSORY_KINDS)
            if state == OUT:
                if kind is not None and excluded is not None:
                    _add_unique(excluded, kind)
                continue
            if state == UNCLEAR:
                unresolved.append(_unclear(clause, kind))
                continue
        suffix = GENERATION_SUFFIX_RE.match(clause[end:])
        if suffix is None and kind == "lens" and APERTURE_END_RE.search(clause[start:end]):
            suffix = APERTURE_CONTINUATION_RE.match(clause[end:])
        tail = suffix.group(0) if suffix else None
        # Rules parser only: LLM item text can end in a price ("Canon EOS R6 $5").
        if tail is None and is_negated is not None and kind == "body" and not ends_in_generation(row.alias):
            tail = number_after(clause, end)
        if tail is not None:
            unresolved.append(_unknown_variant((clause[start:end] + tail).strip(), kind, row.product_ids))
            continue
        if len(row.product_ids) > 1:
            kept = [
                product_id
                for product_id, patterns in zip(row.product_ids, row.mount_patterns)
                if any(pattern.search(clause) for pattern in patterns)
            ]
            if len(kept) == 1:
                offers.append({"product_id": kept[0], "kind": kind})
                _note_offer(row, kind, nongeneric_kinds, unambiguous_kinds)
            else:
                unresolved.append({
                    "text": row.alias,
                    "kind_hint": kind,
                    "reason": "ambiguous",
                    "candidates": list(row.product_ids),
                })
            continue
        offer = {"product_id": row.product_ids[0], "kind": kind}
        if kind == "body" and is_negated is not None:
            status = body_role(clause[:start], clause[end:], index > 0)
            if status is None and reference_end is not None and _continues_list(clause[reference_end:start], brand_words):
                status = "reference"  # "lens for Nikon Z5 Z6 Z7": every camera in the list is a target
            reference_end = end if status == "reference" else None
            if status:
                offer.update(body_status=status, body_evidence=clause)
        offers.append(offer)
        _note_offer(row, kind, nongeneric_kinds, unambiguous_kinds)


def _generic_keywords(
    clause: str,
    spans: list[tuple[int, int]],
    unambiguous_kinds: set[str],
    hits: list[dict],
    tokens: list[tuple[str, int, int]],
    is_negated: NegationCheck,
    unresolved: list[dict],
) -> None:
    for kind, pattern in GENERIC_KEYWORD_RES:
        if kind in unambiguous_kinds:
            continue
        for match in pattern.finditer(clause):
            span = (match.start(), match.end())
            if _overlaps(span, spans):
                continue
            spans.append(span)
            if kind in ACCESSORY_KINDS and describes_feature(clause, span[1]):
                continue
            state = is_negated(span, kind in ACCESSORY_KINDS)
            if state == UNCLEAR:
                unresolved.append(_unclear(clause, kind))
                continue
            hits.append({
                "kind": kind,
                "negated": state == OUT,
                "text": _context(tokens, span, match.group(0), before=1, after=0),
            })


def _unknown_lenses(
    clause: str,
    spans: list[tuple[int, int]],
    unresolved: list[dict],
    tokens: list[tuple[str, int, int]],
) -> bool:
    found = False
    matches = list(LENS_LIKE_RE.finditer(clause)) + list(FOCAL_APERTURE_RE.finditer(clause))
    for match in matches:
        if LENS_ACCESSORY_AFTER_RE.match(clause[match.end():]) or LENS_ACCESSORY_BEFORE_RE.search(clause[:match.start()]):
            continue  # "58mm lens cap", "UV filter 58mm": a thread size, not a lens
        found = True
        span = (match.start(), match.end())
        if _overlaps(span, spans):
            continue
        unresolved.append({
            "text": _context(tokens, span, match.group(0), before=1, after=2),
            "kind_hint": "lens",
            "reason": "no_match",
            "candidates": [],
        })
        spans.append(span)
    return found


MODEL_CODE_RE = re.compile(
    r"^(?=[a-z0-9\-]*[a-z])(?=[a-z0-9\-]*\d)(?!f\d)(?!x\d+$)(?!(?:mk|m|mark)\d$)"
    r"(?!(?:v|u|c|uhs|iso|ev|ip|nd|uv|usb|hdmi)-?\d)"
    r"(?!\d+(?:-\d+)?(?:gb|tb|mb|mm|k|x|st|nd|rd|th|pcs|mp|fps|p|hz|w|v|mah|wh|s|ms|cm|g|kg|lbs?|oz|yrs?|mo|min|h|hrs?)$)"
    r"[a-z0-9\-]+$"
)
# Words that make a model code next to them an accessory part number ("DMW-BLK22 battery").
ACCESSORY_NEIGHBORS = frozenset({
    "battery", "batteries", "batt", "batts", "charger", "chargers", "card", "cards", "grip", "strap",
    "cage", "flash", "filter", "mic", "microphone", "tripod", "cable", "bag", "case", "adapter",
})
GENERATION_WORDS = frozenset({"ii", "iii", "iv", "v", "vi", "mark", "mk", "s", "r", "pro"})


def _loose_model_code(tokens: list[tuple[str, int, int]], spans: list[tuple[int, int]]) -> bool:
    """Return True when a token that looks like a model code ("a7r3") is outside every span."""
    return any(
        MODEL_CODE_RE.match(token) and not _overlaps((start, end), spans)
        for token, start, end in tokens
    )


def _loose_codes(
    clause: str,
    tokens: list[tuple[str, int, int]],
    spans: list[tuple[int, int]],
    vocab: Vocabulary,
) -> list[dict]:
    """Return model codes the parser could not read ("R8", "G9 II"), as candidate mentions."""
    words = [token for token, _start, _end in tokens]
    brands = {keyword for keyword, _brand_id, _pattern in vocab.brand_keywords}
    found: list[dict] = []
    for index, (token, start, end) in enumerate(tokens):
        if not MODEL_CODE_RE.match(token) or _overlaps((start, end), spans):
            continue
        neighbors = words[max(index - 1, 0):index] + words[index + 1:index + 2]
        if any(word in ACCESSORY_NEIGHBORS for word in neighbors):
            continue
        first = index - 1 if index and words[index - 1] in brands else index
        last = index + 1
        while last < len(words) and last - index <= 2 and words[last] in GENERATION_WORDS:
            last += 1
        found.append({
            "text": " ".join(words[first:last]),
            "kind_hint": "lens" if LENS_WORD_RE.search(clause) else "body",
            "reason": "no_match",
            "candidates": [],
        })
    return found


def _brand_rule(clause: str, vocab: Vocabulary, unresolved: list[dict]) -> bool:
    if not any(pattern.search(clause) for _keyword, _brand_id, pattern in vocab.brand_keywords):
        return False
    if BODY_WORD_RE.search(clause):
        kind_hint = "body"
    elif LENS_WORD_RE.search(clause):
        kind_hint = "lens"
    else:
        return False
    unresolved.append({
        "text": clause[:80],
        "kind_hint": kind_hint,
        "reason": "no_match",
        "candidates": [],
    })
    return True


def _finalize(
    listing_id: str,
    title: str,
    raw_text: str,
    price: float | None,
    offers: list[dict],
    unresolved: list[dict],
    generic_hits: list[dict],
    excluded: list[str],
    vocab: Vocabulary,
    loose: list[dict] | None = None,
) -> dict:
    deduped: list[dict] = []
    seen_products: set[str] = set()
    for offer in offers:
        if offer["product_id"] in seen_products:
            continue
        seen_products.add(offer["product_id"])
        deduped.append(offer)
    body_ids = [offer["product_id"] for offer in deduped if offer["kind"] == "body"]
    if loose and not body_ids and not any(item["kind_hint"] == "body" for item in unresolved):
        unresolved.extend(loose)
    includes: list[str] = []
    has_adapter = any(offer["kind"] == "adapter" for offer in deduped)
    for hit in generic_hits:
        kind = hit["kind"]
        if hit["negated"]:
            _add_unique(excluded, kind)
            continue
        if kind in ACCESSORY_KINDS and len(body_ids) == 1:
            _add_unique(includes, kind)
            continue
        if kind == "adapter":
            if has_adapter:
                continue
            unresolved.append({
                "text": hit["text"],
                "kind_hint": "adapter",
                "reason": "no_match",
                "candidates": [],
            })
            continue
        unresolved.append({
            "text": hit["text"],
            "kind_hint": kind,
            "reason": "generic_without_body",
            "candidates": [],
        })
    for kind in [kind for kind in includes if kind in excluded]:
        includes.remove(kind)
        excluded.remove(kind)
        said = " / ".join(hit["text"] for hit in generic_hits if hit["kind"] == kind)
        unresolved.append({"text": said[:80], "kind_hint": kind, "reason": "unclear", "candidates": []})
    final_offers = []
    for position, offer in enumerate(deduped):
        offer_includes = (
            list(includes)
            if len(body_ids) == 1 and offer["product_id"] == body_ids[0]
            else []
        )
        final_offers.append({
            "product_id": offer["product_id"],
            "position": position,
            "includes": offer_includes,
        })
    kept: list[dict] = []
    seen_mentions: set[tuple[str, str | None, str]] = set()
    for item in unresolved:
        key = (item["text"], item["kind_hint"], item["reason"])
        if key in seen_mentions:
            continue
        seen_mentions.add(key)
        kept.append(item)
    final_unresolved = []
    for number, item in enumerate(kept, start=1):
        reason = item["reason"]
        text = trim_trailing_words(PRICE_WORDS_RE.sub("", item["text"]).strip() or item["text"])
        if reason in ("no_match", "unknown_variant"):
            suggestions = vocab.suggest(text, item["kind_hint"])
        else:
            suggestions = []
        mention = {
            "id": listing_id + "-U" + str(number),
            "text": text,
            "kind_hint": item["kind_hint"],
            "reason": reason,
            "candidates": sorted(item["candidates"]),
            "suggestions": suggestions,
        }
        if item.get("base_product_ids"):
            mention["base_product_ids"] = item["base_product_ids"]
        final_unresolved.append(mention)
    return {
        "id": listing_id,
        "title": title,
        "raw_text": raw_text,
        "price_usd": price,
        "parser": "rules",
        "excluded": excluded,
        "offers": final_offers,
        "unresolved": final_unresolved,
    }


def parse_listing(listing_id: str, raw_text: str, vocab: Vocabulary) -> dict:
    """Parse one listing into offers, exclusions and unresolved mentions."""
    offers: list[dict] = []
    unresolved: list[dict] = []
    generic_hits: list[dict] = []
    excluded: list[str] = []
    loose: list[dict] = []
    sale_context = BodySaleContext()
    for clause, context in _clause_contexts(raw_text):
        clause_start = len(unresolved)
        spans: list[tuple[int, int]] = []
        nongeneric_kinds: set[str] = set()
        unambiguous_kinds: set[str] = set()
        tokens = _token_spans(clause)
        is_negated = _negation_check(tokens, context, vocab.list_words)
        for pattern, name, base_ids in UNSUPPORTED_BODIES:
            for match in pattern.finditer(clause):
                product_id = vocab.exact_product(name, "body")
                if product_id and product_id not in base_ids:
                    continue
                spans.append(match.span())
                if is_negated(match.span(), False) == OUT:
                    _add_unique(excluded, "body")
                else:
                    unresolved.append(_unknown_variant(name, "body", base_ids))
        specific = [row for row in vocab.aliases if not row.generic]
        specific_matches = _collect(specific, clause, spans)
        offer_start = len(offers)
        _apply_matches(
            specific_matches, clause, offers, unresolved, nongeneric_kinds, unambiguous_kinds,
            excluded, is_negated, frozenset(vocab._brand_words),
        )
        sale_context.observe(clause, offers[offer_start:])
        generic_rows = [
            row
            for row in vocab.aliases
            if row.generic and not any(kind in nongeneric_kinds for kind in row.kinds)
        ]
        generic_matches = _collect(generic_rows, clause, spans)
        _apply_matches(
            generic_matches, clause, offers, unresolved, nongeneric_kinds, unambiguous_kinds,
            excluded, is_negated,
        )
        _rated_sd_card(clause, offers, offer_start, unambiguous_kinds, is_negated, vocab)
        hits_before = len(generic_hits)
        _generic_keywords(clause, spans, unambiguous_kinds, generic_hits, tokens, is_negated, unresolved)
        storage = _UNSPECIFIED_STORAGE.search(clause)
        if storage:
            unresolved.append(_unclear(storage.group(1), "memory_card"))
        if EVERYTHING_RE.search(clause) and any(offer["kind"] == "body" for offer in offers):
            named = {hit["kind"] for hit in generic_hits[hits_before:]} | set(unambiguous_kinds)
            for kind in ("battery", "charger"):
                if kind not in named and not any(item["kind_hint"] == kind for item in unresolved):
                    generic_hits.append({"kind": kind, "negated": False, "text": "everything"})
        if EXCLUDES_LENS_RE.search(clause):
            _add_unique(excluded, "lens")
        had_lens = _unknown_lenses(clause, spans, unresolved, tokens)
        matched = specific_matches + generic_matches
        names_model = any(row.kind in ("body", "lens", None) for _start, _end, row in matched)
        asked_body = any(item["kind_hint"] == "body" for item in unresolved[clause_start:])
        if not had_lens and not names_model and not asked_body:
            branded = (not matched or _loose_model_code(tokens, spans)) and _brand_rule(clause, vocab, unresolved)
            if not branded:
                loose.extend(_loose_codes(clause, tokens, spans, vocab))
    faulty_ids = {o["product_id"] for o in offers if o.get("body_status") == "body_condition"}
    usable = [o for o in offers if not o.get("body_status") and o["product_id"] not in faulty_ids]
    usable_ids = {offer["product_id"] for offer in usable}
    blocked = set()
    for offer in offers:
        role = offer.get("body_status")
        if role is None or offer["product_id"] in usable_ids:
            continue
        blocked.add(offer["product_id"])
        if role == "body_condition":
            unresolved.append({
                "text": offer["body_evidence"][:80], "kind_hint": "body", "reason": role, "candidates": [],
            })
        else:
            _add_unique(excluded, "body")
    if blocked and not any(offer["kind"] == "body" for offer in usable):
        generic_hits.clear()  # the battery or charger of a faulty or absent camera raises no "which camera?" question
    _resolve_ambiguous_from_listing(raw_text, unresolved, usable, vocab)
    read_as = _read_lens_specs(unresolved, usable, vocab)
    title = normalize(_title(raw_text))
    if NOT_FOR_SALE_RE.search(title):
        for offer in list(usable):
            usable.remove(offer)
            blocked.add(offer["product_id"])
        generic_hits.clear()  # no "which camera is the battery for?" on a sold or wanted post
        unresolved.append({"text": _title(raw_text), "kind_hint": "body" if any(o["kind"] == "body" for o in offers) else None,
                           "reason": "not_for_sale", "candidates": []})
    lens_offers = [offer for offer in usable if offer["kind"] == "lens"]
    if lens_offers and any(offer["kind"] == "body" for offer in offers):
        evidence = _item_fault(raw_text, lambda clause: LENS_WORD_RE.search(clause) and not LENS_PART_RE.search(clause))
        for offer in lens_offers if evidence else []:
            usable.remove(offer)
            blocked.add(offer["product_id"])
            unresolved.append({
                "text": evidence[:80], "kind_hint": "lens", "reason": "item_condition",
                "candidates": [offer["product_id"]],
            })
    if not any(offer["kind"] == "body" for offer in offers):
        evidence = _item_fault(raw_text)
        for offer in [offer for offer in usable if offer["kind"] != "body"] if evidence else []:
            usable.remove(offer)
            blocked.add(offer["product_id"])
            unresolved.append({
                "text": evidence[:80], "kind_hint": offer["kind"], "reason": "item_condition",
                "candidates": [offer["product_id"]],
            })
    if (not any(offer["kind"] == "lens" for offer in usable)
            and not any(item["kind_hint"] == "lens" for item in unresolved)
            and "lens" not in excluded):
        for clause, _context in _clause_contexts(raw_text):
            match = UNNAMED_LENS_RE.search(clause)
            if match:
                text = match.group(0) if match.group(0).split(" ")[0] in ("kit", "stock", "standard") else "the lens"
                unresolved.append({"text": text, "kind_hint": "lens", "reason": "no_match", "candidates": []})
                break
    parsed = _finalize(
        listing_id,
        _title(raw_text),
        raw_text,
        parse_price(raw_text),
        usable,
        unresolved,
        generic_hits,
        excluded,
        vocab,
        loose,
    )
    if blocked:
        parsed["excluded_product_ids"] = sorted(blocked)
    offered = {offer["product_id"] for offer in parsed["offers"]}
    read_as = [note for note in read_as if note["product_id"] in offered]
    if read_as:
        parsed["read_as"] = read_as  # lenses read by their spec and the camera: shown as "read as" lines
    return parsed


def _item_fault(raw_text: str, about: Any = None) -> str | None:
    """Return the clause that reports a fault, ignoring "no fungus, haze or scratches" and "fungus free".

    ``about`` limits the search to clauses it accepts (for example, clauses that mention the lens).
    """
    for clause, context in _clause_contexts(raw_text):
        if about is not None and not about(clause):
            continue
        for match in ITEM_FAULT_RE.finditer(clause):
            if re.match(r"[ -]?free(?![a-z0-9])", clause[match.end():]):
                continue
            negated = False
            for token in reversed(list(context.before) + clause[:match.start()].split()):
                if token in _FAULT_NEGATORS:
                    negated = True
                    break
                if token not in _FAULT_LIST_WORDS:
                    break
            if not negated:
                return clause
    return None


def _rated_sd_card(
    clause: str, offers: list[dict], start: int, unambiguous_kinds: set[str], is_negated: NegationCheck, vocab: Vocabulary
) -> None:
    """Read "64GB SDXC U3" or "SD card V30" as an SD card of that speed class when no card model is named."""
    speed = SD_SPEED_RE.search(clause)
    sd = SD_WORD_RE.search(clause)
    if not speed or not sd or is_negated(sd.span(), True) in (OUT, UNCLEAR):
        return
    product_id = SD_SPEED_PRODUCTS[speed.group(1)]
    clause_offers = offers[start:]
    if any(offer["kind"] == "memory_card" and offer["product_id"] != "generic-sd" for offer in clause_offers):
        return  # a named card ("SanDisk Extreme PRO ... V30") keeps its own rating
    offers[start:] = [offer for offer in clause_offers if offer["product_id"] != "generic-sd"]
    offers.append({"product_id": product_id, "kind": "memory_card"})
    unambiguous_kinds.add("memory_card")


def trim_trailing_words(text: str) -> str:
    """Drop joining words at the end of a quoted mention: "sigma 24-70mm lens and" -> "sigma 24-70mm lens"."""
    words = text.split(" ")
    while len(words) > 1 and words[-1] in TRAILING_WORDS:
        words.pop()
    return " ".join(words)


def _lens_phrase(text: str) -> str:
    """Quote a lens mention without the words around it: "with 24-50mm lens usa" -> "24-50mm lens"."""
    words = text.split(" ")
    if "lens" in words[1:]:
        words = words[:words.index("lens", 1) + 1]
    while len(words) > 1 and words[0] in SPEC_FILLER - {"lens", "kit", "mm", "f"}:
        words.pop(0)
    return trim_trailing_words(" ".join(words))


def _read_lens_specs(unresolved: list[dict], offers: list[dict], vocab: Vocabulary) -> list[dict]:
    """Read a lens named only by its spec ("24-70mm f/4 lens") by the camera sold with it.

    The mention becomes a lens when exactly one catalog lens has that focal length and maximum aperture,
    mounts on a camera in the same listing, and has the mention's other words in its name. Several such
    lenses make it an "ambiguous" mention that names them. Return one "read as" note per lens read.
    """
    body_for_mount: dict[str, str] = {}
    for offer in offers:
        if offer["kind"] == "body":
            for mount in vocab.body_mounts.get(offer["product_id"], []):
                body_for_mount.setdefault(mount, offer["product_id"])
    notes: list[dict] = []
    if not body_for_mount:
        return notes
    for item in list(unresolved):
        if item["kind_hint"] != "lens" or item["reason"] != "no_match":
            continue
        # "w 24-50mm usd 1": a price after the lens names no model
        text = PRICE_WORDS_RE.sub("", item["text"]).strip() or item["text"]
        match = LENS_SPEC_RE.search(text)
        focal_only = None if match else LENS_LIKE_RE.search(text)
        if not match and not focal_only:
            continue
        found_match = match or focal_only
        focal = found_match.group(0).replace("mm", "") if focal_only else match.group(1)
        aperture = None if focal_only else float(match.group(2) or match.group(3))
        after = text[found_match.end():].split()
        if "lens" in after:
            after = after[:after.index("lens")]  # "24-50mm lens usa": the words after "lens" describe the sale
        # "-5.6" ends a variable aperture ("18-135mm f3.5-5.6"); it names no other model
        rest = [word for word in text[:found_match.start()].split() + after
                if word not in SPEC_FILLER and not re.fullmatch(r"-?[\d.]+", word)]
        found = [
            lens for lens in vocab.lens_specs
            if lens.focal == focal and (aperture is None or lens.aperture == aperture)
            and any(mount in body_for_mount for mount in lens.mounts)
            and all(word in lens.words for word in rest)
        ]
        if focal_only:
            # A focal length alone ("Z5 with 24-50mm lens") is never read as a product, but when one catalog
            # lens fits, the question names it so the seller (or the buyer) can confirm it.
            if len(found) == 1:
                item.update(text=_lens_phrase(text), reason="ambiguous", candidates=[found[0].product_id])
            continue
        if len(found) == 1:
            lens = found[0]
            unresolved.remove(item)
            offers.append({"product_id": lens.product_id, "kind": "lens"})
            body_id = next(body_for_mount[mount] for mount in lens.mounts if mount in body_for_mount)
            notes.append({"text": _lens_phrase(text), "product_id": lens.product_id, "body_id": body_id})
        elif found:
            item.update(text=_lens_phrase(text), reason="ambiguous",
                        candidates=sorted(lens.product_id for lens in found))
    return notes


def _resolve_ambiguous_from_listing(
    raw_text: str, unresolved: list[dict], offers: list[dict], vocab: Vocabulary
) -> None:
    """Settle a "which mount?" mention when the listing names exactly one of its mounts elsewhere."""
    text = normalize(raw_text)
    rows = {row.alias: row for row in vocab.aliases}
    for item in list(unresolved):
        row = rows.get(item["text"]) if item["reason"] == "ambiguous" else None
        if row is None:
            continue
        kept = [
            product_id
            for product_id, patterns in zip(row.product_ids, row.mount_patterns)
            if any(pattern.search(text) for pattern in patterns)
        ]
        if len(kept) == 1:
            unresolved.remove(item)
            offers.append({"product_id": kept[0], "kind": row.kind})


_LISTING_SPLIT_RE = re.compile(r"^\s*-{3,}\s*$", re.MULTILINE)


def split_listings(text: str) -> list[dict]:
    """Split pasted text into listings on lines of three or more dashes.

    A block is dropped when it is empty after stripping. The rest keep their
    order and ids ``P1``, ``P2``, and so on.
    """
    listings: list[dict] = []
    for block in _LISTING_SPLIT_RE.split(text):
        raw_text = block.strip()
        if raw_text == "":
            continue
        listings.append({"id": "P" + str(len(listings) + 1), "raw_text": raw_text})
    return listings
