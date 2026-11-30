"""Shared rules that turn researched used-market numbers into a price range (see docs/price-sources.md).

Every product gets three prices and a basis:

- ``used_price_low_usd`` and ``used_price_high_usd``: the range shown to the user;
- ``used_price_usd``: the typical price inside that range, used to pick the cheapest fix;
- ``price_basis``: ``"market"`` when the range comes from used-market data, ``"estimate"`` when no data
  was found and the range is an estimate from new prices.

Rounding: to $1 below $50, to $5 below $200, to $10 below $1,000, and to $50 from $1,000. The low end
rounds down and the high end rounds up, so the range always contains the data it came from.
"""

from __future__ import annotations

PRICE_DATE = "2026-11-29"
MAX_BELOW = 0.80  # a market range never starts below 80% of the typical price...
MAX_ABOVE = 1.25  # ...or ends above 125% of it, so a range stays narrow enough to be useful
SINGLE_SPREAD = 0.15  # one market price with no spread: plus or minus 15%


def step(value: float) -> int:
    """Return the rounding step for a price of ``value`` dollars."""
    return 1 if value < 50 else 5 if value < 200 else 10 if value < 1000 else 50


def down(value: float) -> int:
    """Round ``value`` down to its step."""
    size = step(value)
    return int(value // size * size)


def up(value: float) -> int:
    """Round ``value`` up to its step."""
    size = step(value)
    return int(-(-value // size) * size)


def near(value: float) -> int:
    """Round ``value`` to the nearest step."""
    size = step(value)
    return int(value / size + 0.5) * size


def market(median: float, low: float | None = None, high: float | None = None,
           sold: float | None = None) -> tuple[int, int, int, str]:
    """Return ``(low, typical, high, "market")`` from used-market data.

    ``median`` is the typical asking or market price. ``low`` and ``high`` are the 25th and 75th
    percentiles when the source gives them; ``sold`` is a sold-listing median, which widens the range
    when it falls outside it. With no spread at all the range is ``median`` plus or minus 15%.
    """
    lows = [value for value in (low, sold) if value is not None] or [median * (1 - SINGLE_SPREAD)]
    highs = [value for value in (high, sold) if value is not None] or [median * (1 + SINGLE_SPREAD)]
    bottom = min(max(min(lows), median * MAX_BELOW), median)
    top = max(min(max(highs), median * MAX_ABOVE), median)
    return down(bottom), near(median), up(top), "market"


def estimate(low: float, high: float, typical: float | None = None) -> tuple[int, int, int, str]:
    """Return ``(low, typical, high, "estimate")`` for a part with no used-market data."""
    middle = (low + high) / 2 if typical is None else typical
    return down(low), near(middle), up(high), "estimate"


def apply(product: dict, price: tuple[int, int, int, str]) -> dict:
    """Return ``product`` with its price fields set, placed where ``used_price_usd`` was."""
    low, typical, high, basis = price
    out: dict = {}
    for key, value in product.items():
        if key in ("used_price_low_usd", "used_price_high_usd", "price_basis"):
            continue
        if key == "used_price_usd":
            out["used_price_usd"] = typical
            out["used_price_low_usd"] = low
            out["used_price_high_usd"] = high
            out["price_basis"] = basis
        else:
            out[key] = value
    return out
