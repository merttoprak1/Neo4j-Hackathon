# Where the prices come from

Every product in both catalogs has a **used-price range** instead of one exact number. The data was gathered on **29 November 2026** from public US used-market listings. KITWISE does not check live prices: treat a range as a guide to what a fair used price looked like then, not as a quote.

| Field | Meaning |
|---|---|
| `used_price_low_usd`, `used_price_high_usd` | The range KITWISE shows, for example `~$75–105`. |
| `used_price_usd` | The typical price inside the range. It picks the cheapest fix and orders suggestions. |
| `price_basis` | `market` when the range comes from used-market data, `estimate` when no data was found. |

## Time period

All figures were collected on **29 November 2026**. Asking prices are that day's listings, and the PC sold prices behind them go back up to 90 days, to **31 August 2026**. Used Camera Hub does not publish the period behind its camera prices, so for cameras the date to rely on is the collection date. Each report carries this in its `prices` field, and the CLI and both web pages print it under the prices.

| Source | Window behind the figure |
|---|---|
| cresvament.com asking prices (graphics cards, processors, memory, drives) | Listings live on 29 November 2026 |
| pcprice.watch sold prices on the graphics card and memory pages | The 30 days before collection: 30 October to 29 November 2026 |
| pcprice.watch US search (motherboards, power supplies, i9-13900K, Core Ultra 5 245K) | The 90 days before collection: 31 August to 29 November 2026 |
| Used Camera Hub market prices (camera bodies and lenses) | Current market price on 29 November 2026; the site does not publish its window |
| MPB stock prices (camera cross-check) | Units in stock on 29 November 2026 |
| Estimates | New prices in November 2026, less a typical used discount |

Totals add up the same way: "about $83–123 more to complete" is the sum of the low ends and the sum of the high ends of the fixes.

## How much is market data

| Catalog | Market data | Estimate | Estimated groups |
|---|---|---|---|
| Cameras (310 products) | 240 | 70 | adapters, batteries, chargers, memory cards, and 8 bodies and lenses (listed below) |
| PC parts (343 products) | 230 | 113 | cases, coolers, most power supplies, LGA1200 boards, some processors, memory and drives |

## Sources

| Source | What it gives | Used for |
|---|---|---|
| [Used Camera Hub](https://usedcamerahub.com) | One market price per model, combining KEH, MPB and eBay listings | Camera bodies and lenses |
| [MPB](https://www.mpb.com/en-us) | Price span of the units in stock | A cross-check on camera bodies |
| [cresvament.com used GPU prices](https://cresvament.com/used-gpu-prices) | eBay US asking median with the 25th–75th percentiles | Graphics cards |
| cresvament.com deals pages (`/deals/processors`, `/deals/memory`, `/deals/storage`) | The same figures for processors, RAM and drives | Processors, memory, drives |
| [pcprice.watch](https://www.pcprice.watch) | Sold-listing medians and ranges (30 days worldwide, or 90 days US) | Widening GPU, CPU and RAM ranges; motherboard and power supply ranges |

## Rules

The rules live in [`scripts/price_rules.py`](../scripts/price_rules.py). The tables are [`scripts/camera_prices.py`](../scripts/camera_prices.py) and [`scripts/pc_prices.py`](../scripts/pc_prices.py).

- **One market price** (Used Camera Hub, or a single sold median): the price plus or minus 15%.
- **Asking median with percentiles:** the 25th–75th percentile range, widened to include the sold median when there is one. A range never starts below 80% or ends above 125% of the typical price, so it stays narrow enough to be useful.
- **Graphics cards:** a named card (Founders Edition, reference or partner model) takes its chip's range.
- **Motherboards:** pcprice.watch gives one sold range per chipset. A budget board takes the lower 60% of it, a mid-range board the middle 60%, and a premium or Mini-ITX board the upper 60%.
- **Drives** are priced at 1 TB, because the catalog does not track capacity.
- **Memory** is priced by type, size and speed; RGB kits sit slightly higher.
- **Estimates:** a range from current new prices and typical used discounts. Memory cards have wider ranges because flash prices rose in 2026.
- **Rounding:** to $1 below $50, $5 below $200, $10 below $1,000 and $50 from $1,000. The low end rounds down and the high end rounds up.

### Market figures that were not used

A used price above the new price usually means the listing matched a different product or a kit. These products use an estimate instead:

| Product | Figure found | Range used |
|---|---|---|
| Nikon Z50 II | $1,247 | $680–820 |
| Canon EF 70-300mm f/4-5.6 IS II USM | $709 | $300–420 |
| Nikon AF-P 70-300mm f/4.5-5.6E ED VR | $611 | $380–520 |
| Nikon AF 35mm f/2D | $340 (matched a faster lens) | $140–220 |

No market figure was found for the Canon EOS R1, Nikon Z5 II, Fujifilm X-M5 or Nikon AF-P DX 18-55mm, so they are estimates too.

### Parts added on 30 November 2026

Real listings named parts the PC catalog did not have, so they were added:

| Part | Basis | Range |
|---|---|---|
| AMD Ryzen 5 5600X3D | eBay asking prices of $220–270 and a September 2026 sold median of $236 (two sales) | market |
| AMD Ryzen 7 5700X3D | eBay asking prices of $315–345 came from a few sellers, so it sits between the 5600X3D and the 5800X3D | estimate |
| Six motherboards (ASUS TUF Gaming B650-E WIFI, ROG Strix B550-F Gaming, MSI MAG B550 Tomahawk MAX WIFI, B450-A PRO, B450-A PRO MAX, ASRock X570 Phantom Gaming 4) | the chipset's sold range and the board's tier, like every other board | market |

## Limits

- **Prices move.** In November 2026, used graphics cards and DDR5 memory sold far above their launch prices because of the memory shortage. An RTX 4090 sold for about $3,250, and a 32 GB DDR5-6000 kit for about $400.
- **The figures are US prices** and don't include shipping, tax or fees.
- **Condition is not modelled.** A worn or boxed-mint item can sit outside the range.

## Updating the prices

1. Edit the table in `scripts/camera_prices.py` or `scripts/pc_prices.py`.
2. Run `python scripts/camera_prices.py`, or `python scripts/pc_catalog_source.py`.
3. Rebuild with `python scripts/build_graph.py --force` or `python scripts/build_pc_graph.py --force`.
4. Run the tests. `tests/test_prices.py` checks that every product has a valid range.
