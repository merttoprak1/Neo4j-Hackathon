"""Rules parser for used PC part listings.

It reuses the camera parser's clause splitting, negation rules ("no GPU", "RAM not included",
"GPU: none"), price reading and spelling-tolerant alias patterns, and adds what PC listings need:

- Hardwareswap titles: "[H] RTX 3080 [W] PayPal" sells the 3080; whatever follows "[W]" is wanted,
  not offered.
- Unnamed parts by type: "16GB DDR4", "1TB NVMe", "750W PSU" become generic catalog parts whose
  type is known. "16GB RAM" with no DDR type is asked about, never guessed.
- Variants: "RTX 3080 Ti" is not an RTX 3080, and "Fractal North XL" is not a North. A known name
  followed by a variant word the catalog does not have is asked about.
- Stock coolers: "stock cooler" or "box cooler" adds the cooler the listed processor ships with.
- Faults: "bent pins", "artifacting", "no post", "for parts" make the item an "ask the seller" line.
- BIOS: "BIOS updated" or "latest BIOS" on a listing with a motherboard settles a BIOS-update question.
- Shapes the catalog does not know ("RX 7900 GRE", "Ryzen 5 5500", "B450M board") become unresolved
  mentions with "did you mean" suggestions, so they are asked about instead of being ignored.
"""

from __future__ import annotations

import re
from typing import Any

from kitwise.listing_terms import parse_price
from kitwise.negation import OUT, UNCLEAR, describes_feature, list_words
from kitwise.parser_rules import (
    MODEL_CODE_RE,
    NOT_FOR_SALE_RE,
    PRICE_WORDS_RE,
    AliasEntry,
    Vocabulary,
    _clause_contexts,
    _negation_check,
    _overlaps,
    _phrase_pattern,
    _title,
    _token_spans,
    normalize,
    suggestion_tokens,
)
from kitwise.pc.queries import ALIAS_VOCABULARY, KINDS, SOCKET_KEYWORDS, STOCK_COOLERS
from kitwise.queries import BRAND_KEYWORDS
from kitwise.spelling import alias_pattern

# Words after a known name that make it a different product ("rtx 3080 ti", "north xl").
VARIANT_TAILS = {
    "gpu": frozenset({"ti", "super", "xt", "xtx", "gre"}),
    "case": frozenset({"xl", "mini", "max", "v2", "v3", "compact", "flow"}),
    "cpu": frozenset({"x3d", "xt", "g", "ge"}),
    "storage": frozenset({"pro", "plus", "evo"}),
}
_NEXT_TOKEN_RE = re.compile(r"[ \-]*([a-z0-9]+)")

# "(2024)", "(DDR4)", "(2x8GB)" qualify the name before them; keep them in the same clause.
_QUALIFIER_RE = re.compile(r"\(\s*((?:19|20)\d\d|ddr[45]|d[45]|\d+\s?gb|wi-?fi|sfx|oc)\s*\)", re.IGNORECASE)
# "(2x8GB)" after a kit's size repeats it: drop it so "Fury Beast 16GB (2x8GB) DDR4" reads as one name.
_STICKS_RE = re.compile(r"\(\s*\d+\s?x\s?\d+\s?(?:gb)?\s*\)", re.IGNORECASE)
_WANT_RE = re.compile(r"\[\s*w\s*\].*$", re.IGNORECASE | re.MULTILINE)
# "GeForce" and "Radeon" add nothing to a card name; dropping them lets "GeForce RTX 3070 FE" reach
# the Founders Edition instead of stopping at the chip name.
_CHIP_FAMILY_RE = re.compile(r"(?<![a-z0-9])(?:geforce|radeon)(?![a-z0-9])\s*", re.IGNORECASE)
_BRACKET_TAG_RE = re.compile(r"\[[^\]\n]{1,24}\]")

CAPACITY_RE = re.compile(r"(?<![a-z0-9.])(?:\d+\s?x\s?)?\d+(?:\.\d+)?\s?(?:gb|tb)(?![a-z0-9])")  # "16GB", "4x8GB"
DDR_RE = re.compile(r"(?<![a-z0-9])ddr([45])(?![a-z0-9])")
SODIMM_RE = re.compile(r"(?<![a-z0-9])(?:so-?dimm|laptop)(?![a-z0-9])")
# A RAM word, or a common DDR4/DDR5 speed ("16gb 3200"), but not an SSD speed ("3500 MB/s").
RAM_WORD_RE = re.compile(
    r"(?<![a-z0-9])(?:ram|memory kit|dimms?|(?:2133|2400|2666|2933|3000|3200|3466|3600|3733|3800|4000|4400|4800)"
    r"(?: ?(?:mhz|mt/s))?)(?![a-z0-9])(?! ?mb/s)"
)
WATTS_RE = re.compile(r"(?<![a-z0-9])(\d{3,4})\s?(?:w|watts?)(?![a-z0-9])")
PSU_WORD_RE = re.compile(r"(?<![a-z0-9])(?:psu|power supply)(?![a-z0-9])")
# With a wattage, an efficiency rating names a power supply too: "650W gold", "750W 80+ bronze".
PSU_HINT_RE = re.compile(
    r"(?<![a-z0-9])(?:psu|power supply|80\+?(?: plus)? ?(?:bronze|gold|platinum|titanium)|bronze|gold|platinum|titanium)(?![a-z0-9])"
)
SFX_RE = re.compile(r"(?<![a-z0-9])sfx(?:-l)?(?![a-z0-9])")
STOCK_COOLER_RE = re.compile(
    r"(?<![a-z0-9])(?:(?:stock|box|boxed|original|oem)(?: with)?(?: the| its)?(?: cpu)? (?:cooler|fan|heatsink)"
    r"|(?:cooler|heatsink) stock)(?![a-z0-9])"
)
BIOS_UPDATED_RE = re.compile(
    r"(?<![a-z0-9])(?:(?:bios|uefi) (?:is |was |has been )?(?:updated|up to date|flashed)"
    r"|(?:updated|flashed|latest|newest) (?:to (?:the )?latest )?bios"
    r"|bios (?:version )?(?:updated )?to (?:the )?latest|bios (?:guncel|guncellendi|guncellenmis))(?![a-z0-9])"
)
_BIOS_DOUBT = frozenset({"needs", "need", "requires", "require", "may", "might", "will", "to", "not", "no", "without"})
# "LGA1700 kit included", "with the LGA1700 bracket", "NM-i17xx-MP83": the cooler's Intel mounting kit.
MOUNTING_KIT_RE = re.compile(
    r"(?<![a-z0-9])(?:(?:lga ?)?(?:1700|1851)(?:/1851)? (?:mounting |mount )?(?:kit|brackets?|mount)|nm-i17xx(?:-mp\d+)?)(?![a-z0-9])"
)
# Words before a part shape that make it a description, not an item: "supports Ryzen 5000".
_FEATURE_BEFORE = frozenset({
    "supports", "support", "supported", "compatible", "works", "fits", "for", "needs", "need", "requires", "require",
    "up", "upgrade", "upgraded", "from", "replaced", "than", "like", "similar", "vs", "or", "recommended",
    "recommend", "minimum", "min", "least", "any",
})
_GONE_AFTER = frozenset({"sold", "gone", "pending"})
# A part named after these words is not for sale: "previously used with a 5600X", "upgraded to an RTX 5090",
# "will trade my RTX 3070 for an RX 6800 XT".
NOT_OFFERED_BEFORE_RE = re.compile(
    r"(?:(?:used|tested|paired|ran|run|running|works?|worked) with|upgraded? (?:to|from)|upgrading (?:to|from)"
    r"|replaced (?:by|with)|swapped (?:for|to)|in exchange for|trade(?: \S+){0,4} for|swap(?: \S+){0,4} for"
    r"|looking for|want(?:ed|s)?|wtb|iso)(?: (?:a|an|any|the|my|your|his|her|their|some))?\s*$"
)
PER_ITEM_PRICE_RE = re.compile(r"\$\s?\d[\d,.]*\s*(?:each|ea|apiece|a piece|per (?:item|piece|card|stick|drive|one))\b",
                               re.IGNORECASE)
PREBUILT_RE = re.compile(
    r"(?<![a-z0-9])(?:pre-?built|gaming (?:pc|rig|computer|desktop)|desktop pc|full (?:pc|build|rig|system)|complete (?:pc|build|system))(?![a-z0-9])"
)

# Item words that ask "which one?" when the listing names no product of that kind.
GENERIC_KIND_RES = (
    ("gpu", re.compile(r"(?<![a-z0-9])(?:graphics cards?|video cards?|gpus?)(?![a-z0-9])")),
    ("cpu", re.compile(r"(?<![a-z0-9])(?:cpus?|processors?)(?![a-z0-9])(?! cooler| fan| heatsink)")),
    ("motherboard", re.compile(r"(?<![a-z0-9])(?:motherboards?|mobo|mainboard)(?![a-z0-9])")),
    # Not the brand: "Cooler Master MasterBox Q300L" is a case.
    ("cooler", re.compile(r"(?<![a-z0-9])(?:cpu cooler|cooler|aio|liquid cooler|heatsink)(?![a-z0-9])(?! master)")),
    ("case", re.compile(
        r"(?<![a-z0-9])(?:(?:pc|computer|atx|matx|micro atx|mini itx|itx|tower|gaming) case|mid[ -]tower|full[ -]tower|chassis)(?![a-z0-9])"
    )),
    ("psu", PSU_WORD_RE),
    # Not "memory": a graphics card listing says "12GB memory" about its own VRAM.
    ("memory", re.compile(r"(?<![a-z0-9])ram(?![a-z0-9])(?! slots?)")),
    ("storage", re.compile(r"(?<![a-z0-9])(?:ssd|hdd|hard drive)(?![a-z0-9])")),
)
# Words that only matter when negated: "Not included: GPU, PSU, case, storage".
NEGATED_ONLY_RES = (
    ("case", re.compile(r"(?<![a-z0-9])case(?![a-z0-9])")),
    ("storage", re.compile(r"(?<![a-z0-9])(?:storage|drives?|nvme)(?![a-z0-9])")),
    ("memory", re.compile(r"(?<![a-z0-9])memory(?![a-z0-9])")),
    ("cooler", re.compile(r"(?<![a-z0-9])(?:fans?|cooling)(?![a-z0-9])")),
)
# Part shapes the catalog may not know. A match outside every known name is asked about.
SHAPE_RES = (
    ("gpu", re.compile(
        r"(?<![a-z0-9])(?:rtx|gtx|rx|arc)[ \-]?[a-z]?\d{3,4}(?:s|ti|xtx|xt)?(?:[ \-]?(?:ti|super|xtx|xt|gre|s))*(?![a-z0-9])"
    )),
    ("cpu", re.compile(
        r"(?<![a-z0-9])(?:ryzen[ \-]?(?:[3579][ \-])?|r[3579][ \-]|core[ \-]i[3579][ \-]?|i[3579][ \-]|core ultra [579] )"
        r"\d{3,5}[a-z0-9]*(?![a-z0-9])"
    )),
    ("motherboard", re.compile(r"(?<![a-z0-9])[abhxz]\d{3}[a-z]?(?:m|-?i|-?e|-?f)?(?![a-z0-9])")),
)
PC_FAULT_RE = re.compile(
    r"(?<![a-z0-9])(?:for (?:parts|spares)(?: or repair)?|parts only|as[ -]is|"
    r"(?:does not|doesn t|won t|will not|can t|cannot) (?:post|boot|power on|turn on|work|display)|"
    r"no (?:post|display|video|signal|picture)|not (?:working|tested|posting)|non[ -]working|untested|"
    r"broken|faulty|defective|dead(?! (?:silent|quiet))|burnt|burned|bent pins?|missing pins?|artifacts?|artifacting|"
    r"black screen|blue screens?|crash(?:es|ing)?|fans? (?:not spinning|broken|rattl\w*|grinding)|"
    # Turkish: "arizali" (faulty), "bozuk" (broken), "calismiyor" (not working), "goruntu vermiyor" (no display)
    r"arizali|bozuk|calismiyor|goruntu vermiyor|acilmiyor|parca icin)"
    r"(?![a-z0-9])"
)
_FAULT_NEGATORS = frozenset({"no", "without", "zero", "never", "not", "nothing", "free"})
_FAULT_LIST_WORDS = frozenset({
    "bent", "pins", "pin", "artifacts", "artifacting", "issues", "problems", "crashes", "or", "and", "nor", "any",
    ",", "/", "signs", "of", "coil", "whine", "scratches", "dust",
})


# Part words that may sit inside a negated list: "without GPU, RAM or PSU".
PC_LIST_WORDS = (
    "gpu", "gpus", "cpu", "cpus", "ram", "memory", "psu", "cooler", "coolers", "ssd", "hdd", "nvme", "motherboard",
    "mobo", "storage", "graphics", "processor", "supply", "fan", "fans", "stock", "drive", "drives", "os", "windows",
)


class PcVocabulary(Vocabulary):
    """Aliases, brands and sockets from the PC graph, plus each processor's stock cooler."""

    def __init__(
        self,
        aliases: list[AliasEntry],
        brand_keywords: list[tuple[str, str, re.Pattern[str]]],
        stock_coolers: dict[str, str],
        socket_keywords: list[str],
    ) -> None:
        super().__init__(aliases, brand_keywords)
        self.list_words = list_words(
            [row.alias for row in aliases] + [keyword for keyword, _brand, _pattern in brand_keywords] + list(PC_LIST_WORDS)
        )
        self.stock_coolers = stock_coolers
        self.socket_keywords = socket_keywords
        self.product_ids = {product_id for row in aliases for product_id in row.product_ids}


def pc_vocabulary(store: Any) -> PcVocabulary:
    """Load the PC vocabulary from ``store``."""
    aliases: list[AliasEntry] = []
    for row in store.run(ALIAS_VOCABULARY):
        alias = str(row["alias"])
        product_ids = [str(product_id) for product_id in row["product_ids"]]
        aliases.append(AliasEntry(
            alias=alias,
            product_ids=product_ids,
            kinds=[str(kind) for kind in row["kinds"]],
            generic=bool(row["generic"]),
            tokens=set(suggestion_tokens(alias)),
            pattern=alias_pattern(alias),
            mount_patterns=[[] for _ in product_ids],
        ))
    brands = [
        (str(row["keyword"]), str(row["brand_id"]), _phrase_pattern(str(row["keyword"])))
        for row in store.run(BRAND_KEYWORDS)
        if row["keyword"]
    ]
    stock = {str(row["cpu_id"]): str(row["cooler_id"]) for row in store.run(STOCK_COOLERS)}
    sockets = [str(row["keyword"]) for row in store.run(SOCKET_KEYWORDS)]
    return PcVocabulary(aliases, brands, stock, sockets)


_DIGIT_SLASH_RE = re.compile(r"(?<=\d)\s*/\s*(?=\d)|\s+/\s+")
_TURKISH = str.maketrans("ıİğĞüÜşŞöÖçÇ", "iIgGuUsSoOcC")


def _prepare(raw_text: str) -> str:
    """Drop the wanted half of hardwareswap lines and keep name qualifiers in their clause."""
    text = _WANT_RE.sub("", raw_text.translate(_TURKISH))
    text = _BRACKET_TAG_RE.sub(" ", text)
    text = _CHIP_FAMILY_RE.sub("", text)
    text = _STICKS_RE.sub(" ", text)
    # A slash between numbers separates parts ("$85 / 16GB", "B550/16GB"). The camera reader would read
    # "85/16" as a lens aperture ("85 f16"), so make it a plain separator first.
    text = _DIGIT_SLASH_RE.sub(" + ", text)
    return _QUALIFIER_RE.sub(lambda match: " " + match.group(1) + " ", text)


def _mention(text: str, kind: str | None, reason: str, candidates: list[str] | None = None) -> dict:
    return {"text": text[:80], "kind_hint": kind, "reason": reason, "candidates": list(candidates or [])}


def _variant_tail(clause: str, end: int, kind: str | None) -> str | None:
    tails = VARIANT_TAILS.get(kind or "")
    if not tails:
        return None
    match = _NEXT_TOKEN_RE.match(clause, end)
    if match and match.group(1) in tails:
        return match.group(0)
    return None


def _collect_rightmost(rows: list[AliasEntry], clause: str, spans: list[tuple[int, int]]) -> list[tuple[int, int, AliasEntry]]:
    """Match every alias, then keep, among overlapping matches, the one that reaches furthest right.

    Variant words come after the name ("AMD 7900 XT", "Samsung 980 PRO"), so the match that ends last is
    the more specific product: "7900 xt" (a Radeon) wins over "amd 7900" (a Ryzen).
    """
    candidates = [
        (match.start(), match.end(), row)
        for row in rows
        for match in row.pattern.finditer(clause)
        if not _overlaps(match.span(), spans)
    ]
    candidates.sort(key=lambda item: (-item[1], -(item[1] - item[0]), -len(item[2].alias), item[2].alias))
    chosen: list[tuple[int, int, AliasEntry]] = []
    for start, end, row in candidates:
        if _overlaps((start, end), spans):
            continue
        spans.append((start, end))
        chosen.append((start, end, row))
    chosen.sort(key=lambda item: (item[0], item[1]))
    return chosen


# Words that describe the part named just before or after them ("RM850x 850W PSU, fully modular",
# "970 EVO Plus 1TB NVMe"). A separator ("+", "/", ",") ends the description.
_DESCRIPTOR_RE = re.compile(
    r"(?:\d+(?:\.\d+)?(?:x\d+)?(?:gb|tb|w|mhz|mt/s)?|cl\d+|ddr[45](?:-\d+)?|nvme|m\.?2|ssd|sata|hdd|ram|memory|kit|"
    r"rgb|black|white|psu|power|supply|watts?|gold|bronze|platinum|titanium|80\+?|modular|fully|semi|desktop|laptop|"
    r"so-?dimm|pcie|gen[345]|usd|drive|hard)"
)


def _described_region(clause: str, start: int, end: int) -> tuple[int, int]:
    """Return ``(start, end)`` widened over the descriptor words on both sides of a named part."""
    tokens = list(re.finditer(r"\S+", clause))
    left, right = start, end
    for token in reversed([t for t in tokens if t.end() <= start]):
        if not _DESCRIPTOR_RE.fullmatch(token.group(0)):
            break
        left = token.start()
    for token in [t for t in tokens if t.start() >= end]:
        if not _DESCRIPTOR_RE.fullmatch(token.group(0)):
            break
        right = token.end()
    return left, right


def _mask(clause: str, regions: list[tuple[int, int]]) -> str:
    chars = list(clause)
    for start, end in regions:
        chars[start:end] = " " * (end - start)
    return "".join(chars)


def _ram_rule(clause: str, spans: list[tuple[int, int]], is_negated: Any) -> tuple[str | None, dict | None, str]:
    """Return a generic RAM product id, or an "ask which DDR type" mention, for an unnamed kit."""
    capacity = CAPACITY_RE.search(clause)
    if capacity and (_described(clause, capacity.start()) or _not_offered(clause, capacity.start())):
        return None, None, ""  # "supports up to 128GB DDR4"
    # The first free "DDR4": in "PRO Z690-A WIFI DDR4 + 32GB DDR4" the first one names the board.
    ddr = next((m for m in DDR_RE.finditer(clause) if not _overlaps(m.span(), spans)), None)
    if ddr and capacity:
        state = is_negated(ddr.span(), True)
        laptop = "-sodimm" if SODIMM_RE.search(clause) else ""
        return "generic-ddr" + ddr.group(1) + laptop, None, state
    word = RAM_WORD_RE.search(clause)
    if word and capacity and not ddr and not _overlaps(word.span(), spans):
        state = is_negated(word.span(), True)
        text = clause[capacity.start():word.end()] if capacity.start() < word.start() else clause[word.start():capacity.end()]
        return None, _mention(text, "memory", "no_match"), state
    return None, None, ""


def _psu_rule(clause: str, spans: list[tuple[int, int]], vocab: PcVocabulary, is_negated: Any) -> tuple[str | None, dict | None, str]:
    """Return a rated generic PSU id for "750W PSU", or ask about an SFX or odd-wattage unit."""
    word = PSU_HINT_RE.search(clause)
    watts = WATTS_RE.search(clause)
    if not word or not watts or _overlaps(word.span(), spans):
        return None, None, ""
    if any(_described(clause, start) or _not_offered(clause, start) for start in (word.start(), watts.start())):
        return None, None, ""  # "works with any 650W PSU", "recommended 750W PSU"
    state = is_negated(word.span(), True)
    product_id = "generic-psu-" + watts.group(1)
    if SFX_RE.search(clause) or product_id not in vocab.product_ids:
        return None, _mention(clause, "psu", "no_match"), state
    return product_id, None, state


def _fault(clause: str, before: list[str]) -> bool:
    for match in PC_FAULT_RE.finditer(clause):
        if re.match(r"[ -]?free(?![a-z0-9])", clause[match.end():]):
            continue
        negated = False
        for token in reversed(list(before) + clause[:match.start()].split()):
            if token in _FAULT_NEGATORS:
                negated = True
                break
            if token not in _FAULT_LIST_WORDS:
                break
        if not negated:
            return True
    return False


def clause_asked(unresolved: list[dict], start: int) -> bool:
    """Return True when this clause already produced an "ask the seller" mention."""
    return len(unresolved) > start


def _brand_model(clause: str, spans: list[tuple[int, int]], tokens: list[tuple[str, int, int]], vocab: PcVocabulary) -> bool:
    """Return True when a clause names a known brand and a model code that matched nothing ("Lian Li O11")."""
    if not any(pattern.search(clause) for _keyword, _brand, pattern in vocab.brand_keywords):
        return False
    return any(MODEL_CODE_RE.match(token) and not _overlaps((start, end), spans) for token, start, end in tokens)


def _not_offered(clause: str, start: int) -> bool:
    """Return True when the words before ``start`` say the part is a reference or a wish, not for sale."""
    return bool(NOT_OFFERED_BEFORE_RE.search(clause[:start]))


def _described(clause: str, start: int) -> bool:
    """Return True when the words just before ``start`` make a part shape a description."""
    return any(word in _FEATURE_BEFORE for word in clause[:start].split()[-2:])


def _gone(clause: str, end: int) -> bool:
    following = clause[end:].split()[:1]
    return bool(following) and following[0] in _GONE_AFTER


def _bios_updated(clause: str) -> bool:
    for match in BIOS_UPDATED_RE.finditer(clause):
        words = clause[:match.start()].split()[-2:]
        if not any(word in _BIOS_DOUBT for word in words):
            return True
    return False


def parse_pc_listing(listing_id: str, raw_text: str, vocab: PcVocabulary) -> dict:
    """Parse one PC listing into offers, exclusions and unresolved mentions."""
    offers: list[dict] = []
    unresolved: list[dict] = []
    excluded: list[str] = []
    generic_asks: list[dict] = []
    fault_clauses: list[tuple[str, list[str]]] = []
    bios_updated = False
    mounting_kit: bool | None = None
    specific = [row for row in vocab.aliases if not row.generic]
    generic = [row for row in vocab.aliases if row.generic]
    for clause, context in _clause_contexts(_prepare(raw_text)):
        spans: list[tuple[int, int]] = []
        clause_start = len(unresolved)
        tokens = _token_spans(clause)
        is_negated = _negation_check(tokens, context, vocab.list_words)
        clause_offers: list[dict] = []
        clause_kinds: set[str] = set()
        if _fault(clause, list(context.before)):
            fault_clauses.append((clause, []))
        bios_updated = bios_updated or _bios_updated(clause)
        kit = MOUNTING_KIT_RE.search(clause)
        if kit:
            state = is_negated(kit.span(), True)
            if state == OUT:
                mounting_kit = mounting_kit if mounting_kit is not None else False
            elif state != UNCLEAR:
                mounting_kit = True
        named: dict[str, list[tuple[int, int]]] = {}
        for start, end, row in _collect_rightmost(specific, clause, spans):
            kind = row.kind
            if describes_feature(clause, end) or _not_offered(clause, start):
                continue
            if kind == "gpu" and clause[:start].endswith("usd "):
                continue  # "$3080" is a price, not an RTX 3080
            state = is_negated((start, end), False)
            if state == OUT:
                if kind:
                    _add(excluded, kind)
                continue
            tail = _variant_tail(clause, end, kind)
            if tail is not None:
                unresolved.append(_mention((clause[start:end] + tail).strip(), kind, "unknown_variant"))
                continue
            if len(row.product_ids) > 1:
                unresolved.append(_mention(row.alias, kind, "ambiguous", row.product_ids))
                continue
            clause_offers.append({"product_id": row.product_ids[0], "kind": kind})
            if kind:
                clause_kinds.add(kind)
                named.setdefault(kind, []).append(_described_region(clause, start, end))
        for start, end, row in _collect_rightmost(generic, clause, spans):
            kind = row.kind
            if _overlaps((start, end), named.get(kind, [])):
                continue  # "970 EVO Plus 1TB NVMe": the NVMe is the named drive, not a second one
            if kind in ("memory", "storage") and not CAPACITY_RE.search(clause):
                continue  # "NVMe slots", "DDR4 support": a feature, not a part
            if kind == "psu" and SFX_RE.search(clause):
                unresolved.append(_mention(clause, "psu", "no_match"))  # no generic SFX unit in the catalog
                clause_kinds.add("psu")
                continue
            if describes_feature(clause, end) or _described(clause, start) or _not_offered(clause, start):
                continue
            state = is_negated((start, end), True)
            if state == OUT:
                _add(excluded, kind)
                continue
            if state == UNCLEAR:
                unresolved.append(_mention(clause, kind, "unclear"))
                continue
            clause_offers.append({"product_id": row.product_ids[0], "kind": kind})
            clause_kinds.add(kind)
        if not any(offer["kind"] == "memory" and offer["product_id"].startswith("generic-") for offer in clause_offers):
            product_id, ask, state = _ram_rule(_mask(clause, named.get("memory", [])), spans, is_negated)
            if state == OUT:
                _add(excluded, "memory")
            elif state == UNCLEAR:
                unresolved.append(_mention(clause, "memory", "unclear"))
            elif product_id:
                clause_offers.append({"product_id": product_id, "kind": "memory"})
                clause_kinds.add("memory")
            elif ask:
                unresolved.append(ask)
                clause_kinds.add("memory")
        if not any(offer["kind"] == "psu" and offer["product_id"].startswith("generic-") for offer in clause_offers):
            product_id, ask, state = _psu_rule(_mask(clause, named.get("psu", [])), spans, vocab, is_negated)
            if state == OUT:
                _add(excluded, "psu")
            elif state == UNCLEAR:
                unresolved.append(_mention(clause, "psu", "unclear"))
            elif product_id:
                clause_offers.append({"product_id": product_id, "kind": "psu"})
                clause_kinds.add("psu")
            elif ask:
                unresolved.append(ask)
                clause_kinds.add("psu")
        stock = STOCK_COOLER_RE.search(clause)
        if stock and not _overlaps(stock.span(), spans):
            spans.append(stock.span())
            state = is_negated(stock.span(), True)
            if state == OUT:
                _add(excluded, "cooler")
            elif state == UNCLEAR:
                unresolved.append(_mention(clause, "cooler", "unclear"))
            else:
                cpu_ids = [o["product_id"] for o in offers + clause_offers if o["kind"] == "cpu"]
                coolers = {vocab.stock_coolers[c] for c in cpu_ids if c in vocab.stock_coolers}
                if len(coolers) == 1:
                    clause_offers.append({"product_id": coolers.pop(), "kind": "cooler"})
                else:
                    unresolved.append(_mention(stock.group(0), "cooler", "no_match"))
                clause_kinds.add("cooler")
        for kind, pattern in SHAPE_RES:
            for match in pattern.finditer(clause):
                if _overlaps(match.span(), spans):
                    continue
                spans.append(match.span())
                if _described(clause, match.start()) or _not_offered(clause, match.start()):
                    continue
                if is_negated(match.span(), False) == OUT:
                    _add(excluded, kind)
                    continue
                unresolved.append(_mention(match.group(0), kind, "no_match"))
                clause_kinds.add(kind)
        for kind, pattern in GENERIC_KIND_RES:
            for match in pattern.finditer(clause):
                if _overlaps(match.span(), spans) or describes_feature(clause, match.end()):
                    continue
                spans.append(match.span())
                if _described(clause, match.start()):
                    continue
                state = OUT if _gone(clause, match.end()) else is_negated(match.span(), True)
                generic_asks.append({"kind": kind, "state": state, "text": clause})
        for kind, pattern in NEGATED_ONLY_RES:
            for match in pattern.finditer(clause):
                if not _overlaps(match.span(), spans) and is_negated(match.span(), False) == OUT:
                    _add(excluded, kind)
        prebuilt = PREBUILT_RE.search(clause)
        if prebuilt and not _overlaps(prebuilt.span(), spans):
            generic_asks.append({"kind": "motherboard", "state": "in", "text": clause})
        if not clause_offers and not clause_asked(unresolved, clause_start) and _brand_model(clause, spans, tokens, vocab):
            unresolved.append(_mention(clause, None, "no_match"))
        if fault_clauses and fault_clauses[-1][0] == clause:
            fault_clauses[-1] = (clause, [o["product_id"] for o in clause_offers])
        offers.extend(clause_offers)
    offered_kinds = {offer["kind"] for offer in offers}
    asked_kinds = {item["kind_hint"] for item in unresolved}
    for ask in generic_asks:
        kind = ask["kind"]
        if ask["state"] == OUT:
            _add(excluded, kind)
        elif kind in offered_kinds or kind in asked_kinds or kind in excluded:
            continue
        elif ask["state"] == UNCLEAR:
            unresolved.append(_mention(ask["text"], kind, "unclear"))
            asked_kinds.add(kind)
        else:
            unresolved.append(_mention(ask["text"], kind, "no_match"))
            asked_kinds.add(kind)
    blocked: set[str] = set()
    usable = _dedupe(offers)
    for clause, clause_ids in fault_clauses:
        # The fault belongs to the parts its clause names, else to the kind it names ("CPU has bent
        # pins"), else to the whole listing ("not working, for parts").
        named_kinds = {kind for kind, pattern in GENERIC_KIND_RES if pattern.search(clause)}
        faulty = ([o for o in usable if o["product_id"] in clause_ids]
                  or [o for o in usable if o["kind"] in named_kinds]
                  or list(usable))
        for offer in faulty:
            if offer in usable:
                usable.remove(offer)
                blocked.add(offer["product_id"])
                unresolved.append(_mention(clause, offer["kind"], "item_condition", [offer["product_id"]]))
    title = normalize(_title(raw_text))
    if NOT_FOR_SALE_RE.search(title):
        for offer in list(usable):
            usable.remove(offer)
            blocked.add(offer["product_id"])
        unresolved = [item for item in unresolved if item["reason"] != "no_match"]
        unresolved.append(_mention(_title(raw_text), None, "not_for_sale"))
    for kind in [kind for kind in excluded if any(o["kind"] == kind for o in usable)]:
        excluded.remove(kind)  # "no GPU box" style noise must not hide a GPU the listing sells
    parsed = _finalize(listing_id, raw_text, usable, unresolved, excluded, vocab, bios_updated, mounting_kit)
    if blocked:
        parsed["excluded_product_ids"] = sorted(blocked)
    return parsed


def _add(items: list[str], value: str | None) -> None:
    if value and value not in items:
        items.append(value)


def _dedupe(offers: list[dict]) -> list[dict]:
    seen: set[str] = set()
    kept: list[dict] = []
    for offer in offers:
        if offer["product_id"] not in seen:
            seen.add(offer["product_id"])
            kept.append(offer)
    return kept


def _finalize(
    listing_id: str,
    raw_text: str,
    offers: list[dict],
    unresolved: list[dict],
    excluded: list[str],
    vocab: PcVocabulary,
    bios_updated: bool,
    mounting_kit: bool | None,
) -> dict:
    final_offers = []
    for position, offer in enumerate(offers):
        includes = []
        if bios_updated and offer["kind"] == "motherboard":
            includes.append("bios_updated")
        if mounting_kit and offer["kind"] == "cooler":
            includes.append("mounting_kit")
        final_offers.append({"product_id": offer["product_id"], "position": position, "includes": includes})
    seen: set[tuple[str, Any, str]] = set()
    final_unresolved: list[dict] = []
    for item in unresolved:
        key = (item["text"], item["kind_hint"], item["reason"])
        if key in seen:
            continue
        seen.add(key)
        text = PRICE_WORDS_RE.sub("", item["text"]).strip() or item["text"]
        suggestions = vocab.suggest(text, item["kind_hint"]) if item["reason"] in ("no_match", "unknown_variant") else []
        final_unresolved.append({
            "id": listing_id + "-U" + str(len(final_unresolved) + 1),
            "text": text,
            "kind_hint": item["kind_hint"],
            "reason": item["reason"],
            "candidates": sorted(item["candidates"]),
            "suggestions": suggestions,
        })
    return {
        "id": listing_id,
        "title": _title(raw_text),
        "raw_text": raw_text,
        # "$50 each" for several parts is not the listing's total: leave it unpriced and the total not final.
        "price_usd": None if len(offers) > 1 and PER_ITEM_PRICE_RE.search(raw_text) else parse_price(raw_text),
        "parser": "rules",
        "excluded": [kind for kind in excluded if kind in KINDS],
        "offers": final_offers,
        "unresolved": final_unresolved,
    }
