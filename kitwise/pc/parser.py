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
- Complete PCs: "gaming PC", or a processor and a graphics card sold with another part in one listing, add one
  "prebuilt" or "looks_prebuilt" mention. The engine turns the parts such a listing does not name into
  questions for the seller instead of purchases. A part named twice ("B650", then "B650-E") is asked once.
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
    trim_trailing_words,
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
    "motherboard": frozenset({"max", "ii"}),  # "B550 Tomahawk MAX WIFI", "TUF B550-PLUS WIFI II"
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

# "16GB", "4x8GB"; a stick count has one or two digits, so "5700x 32gb" is a processor and a 32 GB kit.
CAPACITY_RE = re.compile(r"(?<![a-z0-9.])(?:\d{1,2}\s?x\s?)?\d+(?:\.\d+)?\s?(?:gb|tb)(?![a-z0-9])")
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
    r"(?<![a-z0-9])(?:pre-?built|gaming (?:pc|rig|computer|desktop|tower)|desktop (?:pc|computer)|pc tower"
    r"|custom (?:built )?(?:gaming )?(?:pc|rig|computer)|(?:full|complete|whole) (?:pc|build|rig|system|setup))(?![a-z0-9])"
)
# "pulled from my gaming PC", "great for a gaming PC": the words name where a part was or could go, not the item.
_PREBUILT_ELSEWHERE_RE = re.compile(
    r"(?:for|from|in|into|out of|inside|of|upgrad\w*|fits?|fit in)(?: (?:a|an|any|my|your|the|our|his|her|their|this|that))?\s*$"
)
# Several parts sold as one combo are not a complete PC: "CPU + board + RAM bundle".
_BUNDLE_RE = re.compile(r"(?<![a-z0-9])(?:bundles?|combos?|lot|package deal|kit only)(?![a-z0-9])")
_MONEY_RE = re.compile(r"\$\s?\d")
# Kinds that, with a processor and a graphics card, make one listing read as a complete PC.
_BUILD_KINDS = frozenset({"motherboard", "memory", "storage", "psu", "case", "cooler"})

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
    # "B650-E", and "B650 E" with a space, are one board name.
    ("motherboard", re.compile(r"(?<![a-z0-9])[abhxz]\d{3}[a-z]?(?:m|[ \-]?i|[ \-]?e|[ \-]?f)?(?![a-z0-9])")),
    ("cpu", re.compile(r"(?<![a-z0-9])(?:[2-9]\d{3}(?:x3d|xt|x|g|ge)|1\d{4}(?:k|kf|ks|f|t))(?![a-z0-9])")),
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


# The size word that describes each kind of part: "240mm AIO", "750W PSU", "1TB SSD", not "12GB mid tower".
_SIZE_WORDS = {
    "cooler": re.compile(r"\d{2,3}mm"), "psu": re.compile(r"\d{3,4}w"), "storage": re.compile(r"\d+(?:\.\d+)?(?:gb|tb)"),
    "memory": re.compile(r"\d+gb"),
}


# Series words a board's name can start with ("ASUS TUF Gaming", "MSI MAG", "ROG Strix"). "gaming" and "pro"
# name a series only after a brand or another series word: "gaming b550 board" names no model.
_BOARD_SERIES_WORDS = frozenset({"rog", "strix", "tuf", "prime", "proart", "mag", "mpg", "meg", "gaming", "pro"})
_BOARD_COMMON_WORDS = frozenset({"gaming", "pro"})
# Words in a board's name that do not identify a model on their own ("b650 wifi", "b550 v2").
_BOARD_FEATURE_WORDS = frozenset({"wifi", "wi-fi", "wifi6", "wifi6e", "wifi7", "ax", "ac", "v2", "v3", "d4", "d5"})
# Words that end a board's name after its chipset: joins, other parts, sizes, prices and sale words.
_BOARD_NAME_STOP_RE = re.compile(
    r"[+&].*|\d{2,}.*|.*\d(?:gb|tb|mhz|mt/s|w)|"
    r"(?:and|with|w/?|or|for|in|on|from|to|the|an?|is|are|has|have|will|includes?|including|comes?|no|not|"
    r"without|but|also|each|motherboards?|mobo|mb|board|mainboard|e-?atx|m-?atx|micro(?:-atx)?|mini(?:-itx)?|itx|"
    r"atx|combo|bundle|kit|cpu|processor|ram|memory|gpu|graphics|ssd|nvme|hdd|psu|case|cooler|fans?|ddr[45]|"
    r"am[45]|lga\d*|socket|chipset|new|used|mint|tested|working|works|excellent|good|great|condition|open|box|"
    r"boxed|sealed|only|usd|obo|free|shipping|shipped|price|warranty|bios|updated|flashed|supports?|ready|ryzen|"
    r"intel|amd|nvidia|core|rtx|gtx|rx|arc|radeon|geforce|[ri][3579](?:-.*)?|pc|build|rig|computer|desktop|"
    r"tower|system|setup)"
)
_PC_WORDS = frozenset({"pc", "build", "rig", "computer", "desktop", "tower", "system", "setup"})


def _board_name(
    tokens: list[tuple[str, int, int]], start: int, end: int, vocab: PcVocabulary
) -> tuple[str, tuple[int, int], bool]:
    """Return a board's name around its chipset, its span, and whether the name identifies a model.

    "gigabyte b650 eagle ax" and "asus tuf b650e-e wifi" name a model; "b650", "asus b650" and
    "b650 wifi" name only a chipset, so the seller is asked which board it is.
    """
    index = next(i for i, (_word, first, last) in enumerate(tokens) if first <= start < last)
    rest = tokens[index][0][end - tokens[index][1]:].strip("-")
    named = len(re.sub(r"[^a-z]", "", rest)) >= 2  # "b650-plus", "b650-creator"; not "b550-a"
    first = index
    while first > 0 and index - first < 2 and tokens[first - 1][0] in _BOARD_SERIES_WORDS:
        first -= 1
    series = [word for word, _start, _end in tokens[first:index]]
    brands = {keyword for keyword, _brand_id, _pattern in vocab.brand_keywords if " " not in keyword}
    if first > 0 and tokens[first - 1][0] in brands:
        first -= 1
    elif series and set(series) <= _BOARD_COMMON_WORDS:
        first, series = index, []
    named = named or any(word not in _BOARD_COMMON_WORDS for word in series) or (bool(series) and first < index - len(series))
    last = index
    while last + 1 < len(tokens) and last - index < 5 and not _BOARD_NAME_STOP_RE.fullmatch(tokens[last + 1][0]):
        last += 1
    while last > index and last + 1 < len(tokens) and tokens[last + 1][0] in _PC_WORDS \
            and tokens[last][0] in ("gaming", "custom"):
        last -= 1  # "b550 gaming pc": "gaming" belongs to "gaming pc"
    after = [word for word, _start, _end in tokens[index + 1:last + 1]]
    named = named or any(word not in _BOARD_FEATURE_WORDS and not word.isdigit() for word in after)
    span_start = tokens[first][1] if first < index else start
    span_end = tokens[last][2]
    words = [word for word, _start, _end in tokens[first:index]] + [tokens[index][0][start - tokens[index][1]:]] + after
    return " ".join(words), (span_start, span_end), named


def _with_brand(clause: str, start: int, words: str, kind: str, vocab: PcVocabulary) -> str:
    """Return ``words`` with the size or brand just before them: "240mm aio", "gigabyte motherboard"."""
    before = clause[:start].split()[-2:]
    size_word = _SIZE_WORDS.get(kind)
    if before and size_word and size_word.fullmatch(before[-1]):
        return before[-1] + " " + words
    for size in (2, 1):
        phrase = " ".join(before[-size:])
        if len(before) >= size and any(keyword == phrase for keyword, _brand, _pattern in vocab.brand_keywords):
            return phrase + " " + words
    return words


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
    prebuilt_text: str | None = None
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
                if kind == "motherboard":
                    # Quote the board's whole name ("gigabyte b650 eagle ax"), not just its chipset
                    text, span, model_named = _board_name(tokens, match.start(), match.end(), vocab)
                    spans.append(span)
                    mention = _mention(text, kind, "no_match")
                    if model_named:
                        mention["model_named"] = True
                    unresolved.append(mention)
                else:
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
                generic_asks.append({"kind": kind, "state": state, "text": clause,
                                     "words": _with_brand(clause, match.start(), match.group(0), kind, vocab)})
        for kind, pattern in NEGATED_ONLY_RES:
            for match in pattern.finditer(clause):
                if not _overlaps(match.span(), spans) and is_negated(match.span(), False) == OUT:
                    _add(excluded, kind)
        for prebuilt in PREBUILT_RE.finditer(clause):
            if prebuilt_text is None and not _overlaps(prebuilt.span(), spans) \
                    and not _PREBUILT_ELSEWHERE_RE.search(clause[:prebuilt.start()]) \
                    and is_negated(prebuilt.span(), False) != OUT:
                prebuilt_text = prebuilt.group(0)  # the words that say so: "gaming pc"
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
            unresolved.append(_mention(ask["words"], kind, "no_match"))
            asked_kinds.add(kind)
    named_kinds = offered_kinds | {item["kind_hint"] for item in unresolved if item["kind_hint"]}
    unnamed = set(KINDS) - named_kinds - set(excluded)  # a full spec list leaves nothing to ask
    if unnamed and (prebuilt_text is not None or _looks_complete(raw_text, named_kinds)):
        # A complete PC: the engine asks for the parts the listing does not name. "motherboard" as the hint
        # stops board suggestions when the board is not named either.
        board_hint = None if "motherboard" in named_kinds or "motherboard" in excluded else "motherboard"
        if prebuilt_text is not None:
            unresolved.append(_mention(prebuilt_text, board_hint, "prebuilt"))
        else:
            unresolved.append(_mention(COMPLETE_PC_TEXT, board_hint, "looks_prebuilt"))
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
        unresolved = [item for item in unresolved if item["reason"] not in ("no_match", "prebuilt", "looks_prebuilt")]
        unresolved.append(_mention(_title(raw_text), None, "not_for_sale"))
    for kind in [kind for kind in excluded if any(o["kind"] == kind for o in usable)]:
        excluded.remove(kind)  # "no GPU box" style noise must not hide a GPU the listing sells
    parsed = _finalize(listing_id, raw_text, usable, unresolved, excluded, vocab, bios_updated, mounting_kit)
    if blocked:
        parsed["excluded_product_ids"] = sorted(blocked)
    return parsed


COMPLETE_PC_TEXT = "looks like a complete PC"


def _looks_complete(raw_text: str, kinds: set[str]) -> bool:
    """Return True when one listing sells a processor, a graphics card and another build part as one item.

    Sellers of a whole PC often list only its specs ("7800X3D | RTX 4070 Super | 32GB DDR5 | 1TB SSD").
    A combo or bundle, a hardwareswap "[H]" post, or a listing with a price per part sells parts, not a PC.
    """
    if not {"cpu", "gpu"} <= kinds or not kinds & _BUILD_KINDS:
        return False
    text = raw_text.lower()
    if _BUNDLE_RE.search(normalize(raw_text)) or "[h]" in text.replace(" ", ""):
        return False
    return len(_MONEY_RE.findall(raw_text)) <= 1 and not PER_ITEM_PRICE_RE.search(raw_text)


_CHIPSET_CORE_RE = re.compile(r"(?<![a-z0-9])([abhxz]\d{3})")


def _drop_repeats(items: list[dict], board_chipsets: set[str] = frozenset()) -> list[dict]:
    """Drop a "which model?" mention that a longer one of the same kind repeats ("b650" and "TUF B650-E").

    Sellers name a part in the title and again, more exactly, in the description: one question is enough.
    A board known only by its chipset ("b650") is also dropped when the listing names a board with that
    chipset, in the catalog (``board_chipsets``) or not ("Gigabyte B650M Aorus Elite AX").
    """
    open_reasons = ("no_match", "unknown_variant")

    def words(item: dict) -> list[str]:
        return normalize(item["text"]).replace("-", " ").split()

    def inside(short: list[str], long: list[str]) -> bool:
        return any(long[start:start + len(short)] == short for start in range(len(long) - len(short) + 1))

    def chipset(item: dict) -> str | None:
        found = _CHIPSET_CORE_RE.search(normalize(item["text"]))
        return found.group(1) if found and item["kind_hint"] == "motherboard" else None

    def bare_board(item: dict) -> bool:
        return item["reason"] == "no_match" and chipset(item) is not None and not item.get("model_named")

    kept = []
    for index, item in enumerate(items):
        mine = words(item)
        repeated = item["reason"] in open_reasons and item["kind_hint"] and any(
            other_index != index and other["kind_hint"] == item["kind_hint"] and other["reason"] in open_reasons
            and (len(words(other)) > len(mine) and inside(mine, words(other))
                 or ("".join(words(other)) == "".join(mine) and other_index < index)
                 or (bare_board(item) and chipset(other) == chipset(item)
                     and (other.get("model_named") or len("".join(words(other))) > len("".join(mine)))))
            for other_index, other in enumerate(items)
        )
        if bare_board(item) and chipset(item) in board_chipsets:
            repeated = True
        if not repeated:
            kept.append(item)
    return kept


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
    board_chipsets = {
        found.group(1)
        for offer in offers if offer.get("kind") == "motherboard"
        for alias in vocab.product_aliases.get(offer["product_id"], [])
        for found in [_CHIPSET_CORE_RE.search(alias)] if found
    }
    for item in _drop_repeats(unresolved, board_chipsets):
        key = (item["text"], item["kind_hint"], item["reason"])
        if key in seen:
            continue
        seen.add(key)
        text = trim_trailing_words(PRICE_WORDS_RE.sub("", item["text"]).strip() or item["text"])
        suggestions = vocab.suggest(text, item["kind_hint"]) if item["reason"] in ("no_match", "unknown_variant") else []
        entry = {
            "id": listing_id + "-U" + str(len(final_unresolved) + 1),
            "text": text,
            "kind_hint": item["kind_hint"],
            "reason": item["reason"],
            "candidates": sorted(item["candidates"]),
            "suggestions": suggestions,
        }
        if item.get("model_named"):
            entry["model_named"] = True  # the seller named the model; the question asks for its specs instead
        final_unresolved.append(entry)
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
