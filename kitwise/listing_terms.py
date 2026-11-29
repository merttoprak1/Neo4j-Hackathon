"""Sale price and camera condition cues in used-gear listings."""

from __future__ import annotations

import math
import re

PRICE_RE = re.compile(
    r"\$\s?(?P<k>\d+(?:\.\d+)?)\s?k\b"
    r"|\$\s?(?P<d>\d{1,3}(?:,\d{3})+|\d{1,3}(?:\.\d{3})+(?!\d)|\d+)(?:\.(?P<dc>\d{1,2}))?"
    r"|(?P<u>\d{1,3}(?:,\d{3})+|\d{1,3}(?:\.\d{3})+(?!\d)|\d+)(?:\.(?P<uc>\d{1,2}))?\s?(?:usd|dollars)\b"
    r"|\busd\s?(?P<v>\d{1,3}(?:,\d{3})+|\d{1,3}(?:\.\d{3})+(?!\d)|\d+)(?:\.(?P<vc>\d{1,2}))?"
    # "450$": a standalone number, not the end of a model code ("LP-E6 $30") or the start of the next price.
    r"|(?<![a-z0-9.\-])(?P<a>\d{1,3}(?:,\d{3})+|\d{1,3}(?:\.\d{3})+(?!\d)|\d+)(?:\.(?P<ac>\d{1,2}))?\s?\$(?!\s?\d)",
    re.IGNORECASE,
)
_FOREIGN = r"(?:cad|aud|nzd|hkd|sgd|mxn|twd|eur|gbp|canadian|australian)"
_OTHER_PRICE = r"(?:shipping|postage|delivery|deposit|msrp|rrp|retail(?: price)?|original(?:ly| price)|list price|(?:bought|purchased)(?: new)? for|paid|was)"
_OTHER_BEFORE = re.compile(r"\b" + _OTHER_PRICE + r"(?:\s+(?:for|is|was|of|at|originally|new|extra|costs?))*\s*[:=]?\s*$", re.I)
_OTHER_AFTER = re.compile(r"^\s*(?:for\s+)?(?:shipping|postage|delivery|deposit|msrp|rrp|retail)\b(?!\s+(?:is )?(?:included|extra|paid|free|not included))", re.I)
_FOREIGN_BEFORE = re.compile(r"\b(?:" + _FOREIGN + r"\s*|ca|au|nz|hk|c|a)$", re.I)
_FOREIGN_AFTER = re.compile(r"^\s*" + _FOREIGN + r"\b", re.I)
_ASKING = re.compile(r"\b(?:asking(?: price)?|selling for|now|price(?: reduced to)?)\s*[:=]?\s*$", re.I)


def parse_price(raw_text: str) -> float | None:
    """Return the USD asking price, or None when no unique sale price is clear."""
    asking: set[float] = set()
    unlabeled: set[float] = set()
    matches = list(PRICE_RE.finditer(raw_text))
    for index, match in enumerate(matches):
        before = raw_text[matches[index - 1].end() if index else 0:match.start()]
        next_start = matches[index + 1].start() if index + 1 < len(matches) else len(raw_text)
        after = raw_text[match.end():next_start]
        if _FOREIGN_BEFORE.search(before) or _FOREIGN_AFTER.match(after):
            continue
        following_label = _OTHER_AFTER.match(after)
        labels_next_amount = index + 1 < len(matches) and _OTHER_BEFORE.fullmatch(after.strip())
        if _OTHER_BEFORE.search(before) or (following_label and not labels_next_amount):
            continue
        if match.group("k") is not None:
            amount = float(match.group("k")) * 1000
        else:
            whole = match.group("d") or match.group("u") or match.group("a") or match.group("v")
            fraction = match.group("dc") or match.group("uc") or match.group("ac") or match.group("vc") or "0"
            # "1.100" with three digits after the dot is a thousands separator, as in "$1.100".
            amount = float(whole.replace(",", "").replace(".", "") + "." + fraction)
        if math.isfinite(amount):
            target = asking if _ASKING.search(before) else unlabeled
            target.add(round(amount, 2))
    prices = asking or unlabeled
    return next(iter(prices)) if len(prices) == 1 else None


# These expressions operate on normalized clauses. Anchor condition phrases to the
# camera so that, for example, a broken charger does not disqualify a working body.
_FAULT = (
    r"(?:for (?:parts|spares)(?: or repair)?|parts only|spares or repair|as[ -]is for repair|"
    r"(?:does not|doesn t|won t|will not) (?:power on|turn on|work)|"
    r"not (?:working|powering on|tested)|non[ -]working|untested|broken|faulty|dead|err(?:or)? ?\d{1,3})"
)
_ABSENT = (
    r"(?:(?:original |empty )?(?:box|packaging) only|no (?:camera(?: body)?|body)(?: included)?|"
    r"(?:camera|body) (?:is )?not included)"
)
_REFERENCE_PREFIX = re.compile(
    r"(?:^for|\b(?:fits|compatible with|works with)|"
    r"\b(?:box|packaging|cage|case|cap|strap|plate|grip|cover|protector|charger|battery|"
    r"adapter|lens|designed|made)(?: only)? for|\b(?:dummy|replica|fake|display (?:model|unit))(?: of| for)?) (?:the |a |an )?$"
)
_REFERENCE_SUFFIX = re.compile(
    r"^\s+(?:(?:camera |body )?(?:cage|case|cap|strap|grip|plate|cover)|screen protector|(?:original |empty )?(?:box|packaging) only|"
    r"(?:non[ -]?working |non[ -]?functional )?(?:dummy|replica|display (?:model|unit|dummy)|mock[ -]?up)(?: (?:model|unit|camera))?)\b"
)
_FAULT_PREFIX = re.compile(r"(?<!not )(?<!never )\b" + _FAULT + r"(?: (?:body|camera))?\s*$")
_FAULT_SUFFIX = re.compile(r"^\s+(?:(?:body|camera)\s+)?(?:is\s+)?" + _FAULT + r"\b")
_BODY_NOTICE = re.compile(
    r"^(?:(?:the |this )?(?:camera |body |it )(?:is )?)?" + _FAULT +
    r"(?: only)?(?=$| (?:body|camera|shutter|sensor|so|selling|sold|as|or|needs|price|usd|\d)\b)"
)
_NO_BODY_NOTICE = re.compile(r"^" + _ABSENT + r"(?=$| (?:usd|in|here|and|or|for sale)\b)")


_ERROR_CODE = re.compile(r"(?<![a-z0-9])err(?:or)? ?\d{1,3}(?![a-z0-9])")


def body_notice(clause: str) -> str | None:
    """Classify a separate statement about the preceding camera."""
    if _NO_BODY_NOTICE.match(clause):
        return "reference"
    if _BODY_NOTICE.match(clause) or _ERROR_CODE.search(clause):
        return "body_condition"
    return None


def body_role(before: str, after: str, follows_product: bool) -> str | None:
    """Classify a camera named as an accessory target or as a faulty body."""
    if _REFERENCE_PREFIX.search(before) or _REFERENCE_SUFFIX.match(after) or (follows_product and before.endswith(" for ")):
        return "reference"
    if _FAULT_PREFIX.search(before) or _FAULT_SUFFIX.match(after):
        return "body_condition"
    return None


class BodySaleContext:
    """Associate condition and packaging statements with the camera they describe."""

    def __init__(self) -> None:
        self._body: dict | None = None
        self._subject_is_body = False
        self._pending: tuple[str, str] | None = None

    def observe(self, clause: str, clause_offers: list[dict]) -> None:
        """Mark affected offers, including a notice before or after the model name."""
        notice = body_notice(clause)
        clause_bodies = [offer for offer in clause_offers if offer["kind"] == "body"]
        if clause_bodies:
            self._body = clause_bodies[-1]
            self._subject_is_body = True
            if self._pending:
                status, evidence = self._pending
                self._body.update(body_status=status, body_evidence=evidence)
            self._pending = None
        elif clause_offers:
            self._subject_is_body = False
            self._pending = None
        elif notice:
            if self._body is None:
                self._pending = (notice, clause)
            elif self._subject_is_body or re.search(r"\b(?:body|camera)\b", clause):
                self._body.update(body_status=notice, body_evidence=clause)
        else:
            self._pending = None
