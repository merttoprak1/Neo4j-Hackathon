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
from kitwise.queries import ALIAS_VOCABULARY, BRAND_KEYWORDS
from kitwise.spelling import alias_pattern, ends_in_generation, number_after

CLAUSE_SPLIT_RE = re.compile(r"[\n;!?()]|(?<!\d),|,(?!\d{3}(?!\d))|(?<!\d)\.(?!\d)|\s-\s")
PARAGRAPH_SPLIT_RE = re.compile(r"\n[ \t]*\n")
NEGATIVE_ANSWER_RE = re.compile(
    r"\?[ \t]*(?:nope|nah|no)(?=[ \t]*(?:[.,!?;\r\n$]|$))", re.IGNORECASE
)
UNSUPPORTED_BODIES = (
    (re.compile(r"\b(?:(?:canon )?(?:eos )?r5[ -]?c)\b"), "Canon EOS R5 C", ("canon-eos-r5",)),
    (re.compile(r"\b(?:nikon )?z ?5 ?ii ?c\b"), "Nikon Z5 IIC", ("nikon-z5", "nikon-z5-ii")),
)
GENERATION_SUFFIX_RE = re.compile(
    r"^\s*(?:s\s+)?(?:(?:mark|mk)\.?\s*(?:ii|iii|iv|v|2|3|4|5)|ii|iii|iv|m[2-5])(?![a-z0-9])"
)
APERTURE_END_RE = re.compile(r"\bf\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?$")
APERTURE_CONTINUATION_RE = re.compile(r"^(?:\.\d+|-\d+(?:\.\d+)?)")
LENS_LIKE_RE = re.compile(
    r"(?<![a-z0-9.])\d{1,3}(?:-\d{1,3})?mm(?![a-z0-9])|(?<![a-z0-9.])\d{2,3}-\d{2,3}(?![a-z0-9])"
)
GENERIC_KEYWORD_RES = (
    ("battery", re.compile(r"(?<![a-z0-9])(?:bat{1,2}[ae]?r{1,2}(?:y|ies|ys)|batts?)(?![a-z0-9])")),
    ("charger", re.compile(r"(?<![a-z0-9])(?:cha?r?ge?rs?)(?![a-z0-9])")),
    ("memory_card", re.compile(r"(?<![a-z0-9])(?:memory cards?|\d+\s?gb cards?)(?![a-z0-9])")),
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


def normalize(text: str) -> str:
    """Return the catalog form of ``text``."""
    normalized = text.replace("\u03b1", "a").replace("\u0391", "a").lower()
    normalized = re.sub(r"\bf/\s*(?=\d)", "f", normalized)
    normalized = re.sub(r"(\d)\s+mm\b", r"\1mm", normalized)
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


class Vocabulary:
    """Alias and brand phrases loaded from the graph."""

    def __init__(self, aliases: list[AliasEntry], brand_keywords: list[tuple[str, str, re.Pattern[str]]]) -> None:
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
        return cls(aliases, brands)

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
    r"\(\s*((?:for )?(?:sony[ -]e|fuji(?:film)?[ -]x|nikon[ -]z|canon[ -]rf)(?:[ -]mount)?)\s*\)",
    re.IGNORECASE,
)
_CLAUSE_PARTS_RE = re.compile("(" + CLAUSE_SPLIT_RE.pattern + ")")


def _sentences(paragraph: str) -> list[list[str]]:
    """Group a paragraph's clauses into sentences: clauses joined by commas stay together."""
    # Keep a dollar amount from looking like a camera generation after punctuation is stripped.
    paragraph = re.sub(r"\$\s*(?=\d)", "USD ", paragraph)
    paragraph = _MOUNT_QUALIFIER.sub(r" \1;", paragraph)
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


def _apply_matches(
    matches: list[tuple[int, int, AliasEntry]],
    clause: str,
    offers: list[dict],
    unresolved: list[dict],
    nongeneric_kinds: set[str],
    unambiguous_kinds: set[str],
    excluded: list[str] | None = None,
    is_negated: NegationCheck | None = None,
) -> None:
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
    for match in LENS_LIKE_RE.finditer(clause):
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
        if reason in ("no_match", "unknown_variant"):
            suggestions = vocab.suggest(item["text"], item["kind_hint"])
        else:
            suggestions = []
        mention = {
            "id": listing_id + "-U" + str(number),
            "text": item["text"],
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
            excluded, is_negated,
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
        _generic_keywords(clause, spans, unambiguous_kinds, generic_hits, tokens, is_negated, unresolved)
        if EXCLUDES_LENS_RE.search(clause):
            _add_unique(excluded, "lens")
        had_lens = _unknown_lenses(clause, spans, unresolved, tokens)
        matched = specific_matches + generic_matches
        names_model = any(row.kind in ("body", "lens", None) for _start, _end, row in matched)
        if not had_lens and not names_model:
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
    return parsed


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
