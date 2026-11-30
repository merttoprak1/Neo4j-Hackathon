"""Researched used-price ranges for the camera catalog (data/seed/catalog.json).

    python scripts/camera_prices.py           # write the ranges into catalog.json and its copy in CODEX_SPEC.md §5.1
    python scripts/camera_prices.py --check   # exit 1 when catalog.json and this table differ

Bodies and lenses: the Used Camera Hub market price (KEH, MPB and eBay listings combined), plus or minus 15%.
Adapters, batteries, chargers and memory cards: no used-market source was found, so their ranges are
estimates from new prices. Sources and dates are in docs/price-sources.md.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from price_rules import apply, estimate, market  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "data" / "seed" / "catalog.json"
GROUPS = ("bodies", "lenses", "adapters", "batteries", "chargers", "memory_cards")
M = market
E = estimate

PRICES = {
    # --- bodies: Used Camera Hub market price -------------------------------------------------
    "sony-a6000": M(394), "sony-a6100": M(569), "sony-a6400": M(709), "sony-a6600": M(889),
    "sony-zv-e10": M(550), "sony-a7-ii": M(474), "sony-a7-iii": M(979), "sony-a7-iv": M(1681),
    "sony-a7c": M(1059), "sony-a7-v": M(2684), "sony-a7c-ii": M(1869), "sony-a7cr": M(2349),
    "sony-a7r-iv": M(1639), "sony-a7r-v": M(2634), "sony-a7r-vi": M(4209), "sony-a7s-iii": M(2639),
    "sony-a9-ii": M(1753), "sony-a9-iii": M(4679), "sony-a1": M(3249), "sony-a1-ii": M(5999),
    "sony-zv-e1": M(1859), "sony-fx3": M(3709), "sony-a6700": M(1309), "sony-zv-e10-ii": M(966),
    "sony-fx30": M(1709),
    "canon-eos-r6": M(1399), "canon-eos-r6-ii": M(1769), "canon-eos-rp": M(530), "canon-eos-r10": M(904),
    "canon-eos-r": M(769), "canon-eos-r5": M(2018), "canon-eos-r5-ii": M(3449), "canon-eos-r6-iii": M(2498),
    "canon-eos-r3": M(3139), "canon-eos-r1": E(5000, 5800, 5400), "canon-eos-r8": M(1149),
    "canon-eos-r7": M(1329), "canon-eos-r50": M(624), "canon-eos-r50-v": M(524), "canon-eos-r100": M(330),
    "canon-eos-5d-ii": M(239), "canon-eos-5d-iii": M(434), "canon-eos-5d-iv": M(828), "canon-eos-6d": M(319),
    "canon-eos-6d-ii": M(619), "canon-eos-7d-ii": M(509), "canon-eos-90d": M(795), "canon-eos-80d": M(428),
    "canon-eos-70d": M(312), "canon-eos-77d": M(384), "canon-eos-850d": M(602), "canon-eos-800d": M(504),
    "canon-eos-750d": M(354), "canon-eos-250d": M(474), "canon-eos-200d": M(309), "canon-eos-2000d": M(249),
    "canon-eos-1300d": M(102), "canon-eos-700d": M(204),
    "canon-eos-m50": M(334), "canon-eos-m50-ii": M(409), "canon-eos-m6-ii": M(649), "canon-eos-m200": M(436),
    "canon-eos-m100": M(424),
    "nikon-z5": M(712), "nikon-z6": M(664), "nikon-z6-ii": M(968), "nikon-z7": M(1085), "nikon-z50": M(489),
    "nikon-zfc": M(647), "nikon-z7-ii": M(1393), "nikon-z6-iii": M(1872), "nikon-z5-ii": E(1350, 1600, 1450),
    "nikon-zf": M(1589), "nikon-z8": M(2879), "nikon-z9": M(3582), "nikon-z30": M(414),
    "nikon-z50-ii": E(680, 820, 750),  # the market figure found ($1,247) is above the new price, so not used
    "nikon-d850": M(1378), "nikon-d810": M(680), "nikon-d780": M(1246), "nikon-d750": M(526), "nikon-d610": M(349),
    "nikon-d500": M(876), "nikon-d7500": M(599), "nikon-d7200": M(499), "nikon-d5600": M(359), "nikon-d5300": M(309),
    "nikon-d3500": M(284), "nikon-d3400": M(224),
    "fujifilm-x-t2": M(589), "fujifilm-x-t3": M(792), "fujifilm-x-t4": M(1079), "fujifilm-x-t30": M(662),
    "fujifilm-x-s10": M(826), "fujifilm-x-t5": M(1519), "fujifilm-x-h2": M(1629), "fujifilm-x-h2s": M(2009),
    "fujifilm-x-s20": M(1289), "fujifilm-x-t30-ii": M(854), "fujifilm-x-t30-iii": M(980), "fujifilm-x-t50": M(1349),
    "fujifilm-x-e4": M(939), "fujifilm-x-e5": M(1449), "fujifilm-x-m5": E(650, 800, 720), "fujifilm-x-pro3": M(1737),
    "fujifilm-x-h1": M(659), "fujifilm-x-t200": M(602),
    # --- lenses: Used Camera Hub market price -------------------------------------------------
    "sony-fe-50-f18": M(132), "sony-fe-85-f18": M(321), "sony-fe-28-70": M(133), "sony-fe-28-60": M(239),
    "sony-fe-24-105-g": M(734), "sony-e-pz-16-50": M(79), "sony-e-18-135": M(349), "sony-e-35-f18": M(239),
    "sony-fe-28-70-ii": M(249), "sony-fe-24-70-gm-ii": M(2004), "sony-fe-20-70-f4": M(960),
    "sony-fe-pz-16-35-f4": M(919), "sony-fe-70-200-f4-g": M(879), "sony-fe-200-600": M(1564),
    "sony-fe-20-f18": M(636), "sony-fe-35-f18": M(469), "sony-fe-90-macro": M(584), "sony-e-11-f18": M(394),
    "sony-e-pz-10-20": M(583), "sony-e-16-55-f28": M(799), "sony-e-70-350": M(777),
    "tamron-28-75-g2-e": M(669), "tamron-28-75-g2-z": M(712), "tamron-17-70-e": M(572), "tamron-17-70-x": M(572),
    "sigma-30-f14-dcdn-e": M(273), "sigma-30-f14-dcdn-x": M(273), "sigma-16-f14-dcdn-e": M(260),
    "sigma-16-f14-dcdn-x": M(260), "sigma-56-f14-dcdn-e": M(329), "sigma-56-f14-dcdn-x": M(329),
    "sigma-18-50-f28-dcdn-e": M(450), "sigma-18-50-f28-dcdn-x": M(450),
    "sigma-18-35-f18-art-ef": M(494), "sigma-18-35-f18-art-f": M(494),
    "viltrox-23-f14-e": M(227), "viltrox-23-f14-x": M(176), "viltrox-23-f14-z": M(154),
    "samyang-af-35-f18-fe": M(275), "samyang-af-75-f18-fe": M(196),
    "canon-rf-50-f18": M(159), "canon-rf-35-f18": M(399), "canon-rf-16-f28": M(235), "canon-rf-24-105-stm": M(295),
    "canon-rf-24-105-l": M(1019), "canon-rf-s-18-45": M(59), "canon-rf-s-18-150": M(399),
    "canon-rf-24-70-f28l": M(2159), "canon-rf-15-35-f28l": M(1819), "canon-rf-70-200-f28l": M(2599),
    "canon-rf-70-200-f4l": M(1339), "canon-rf-24-240": M(759), "canon-rf-24-50": M(112), "canon-rf-100-400": M(679),
    "canon-rf-28-f28": M(259), "canon-rf-85-f2": M(489), "canon-rf-s-10-18": M(278), "canon-rf-s-55-210": M(234),
    "canon-ef-50-f18-stm": M(110), "canon-ef-85-f18": M(229), "canon-ef-24-105-l": M(366),
    "canon-ef-70-200-f4l": M(519), "canon-ef-s-18-55-stm": M(76), "canon-ef-s-10-18": M(184),
    "canon-ef-s-24-f28": M(126), "canon-ef-m-15-45": M(67), "canon-ef-50-f14": M(115), "canon-ef-40-f28-stm": M(169),
    "canon-ef-35-f2-is": M(534), "canon-ef-24-70-f28l-ii": M(1229), "canon-ef-70-200-f28l-is-ii": M(1534),
    "canon-ef-16-35-f4l-is": M(559), "canon-ef-100-f28l-macro": M(600), "canon-ef-24-105-stm": M(294),
    "canon-ef-70-300-is-ii": E(300, 420, 350),  # the market figure found ($709) is above the new price
    "canon-ef-s-18-135-stm": M(159), "canon-ef-s-55-250-stm": M(284), "canon-ef-s-17-55-f28": M(484),
    "canon-ef-s-10-22": M(134), "canon-ef-s-15-85": M(252), "canon-ef-s-18-55-is-ii": M(65),
    "canon-ef-m-22-f2": M(239), "canon-ef-m-11-22": M(229), "canon-ef-m-55-200": M(249), "canon-ef-m-18-150": M(404),
    "canon-ef-m-32-f14": M(414),
    "nikon-z-50-f18-s": M(405), "nikon-z-40-f2": M(194), "nikon-z-24-70-f4": M(404), "nikon-z-24-200": M(521),
    "nikon-z-dx-16-50": M(97), "nikon-z-dx-50-250": M(229), "nikon-z-24-70-f28-s": M(1399),
    "nikon-z-24-120-f4-s": M(824), "nikon-z-14-30-f4-s": M(919), "nikon-z-70-200-f28-s": M(1503),
    "nikon-z-100-400-s": M(2079), "nikon-z-180-600": M(1804), "nikon-z-24-50": M(189), "nikon-z-35-f18-s": M(517),
    "nikon-z-85-f18-s": M(597), "nikon-z-28-f28": M(179), "nikon-z-dx-18-140": M(419), "nikon-z-dx-24-f17": M(239),
    "nikon-af-s-50-f18g": M(120), "nikon-af-s-85-f18g": M(289), "nikon-af-s-24-70-f28g": M(483),
    "nikon-af-s-dx-18-55": M(60), "nikon-af-50-f18d": M(81), "nikon-af-85-f18d": M(176),
    "nikon-af-s-dx-35-f18g": M(139), "nikon-af-s-dx-18-140": M(154), "nikon-af-s-dx-18-105": M(98),
    "nikon-af-s-70-200-f4g": M(448), "nikon-af-s-24-120-f4g": M(399), "nikon-af-s-70-300-vr": M(264),
    "nikon-af-s-14-24-f28g": M(574), "nikon-af-s-28-f18g": M(312), "nikon-af-s-105-micro": M(468),
    "nikon-af-35-f2d": E(140, 220, 180),  # the market figure found ($340) matches a faster lens
    "nikon-af-80-200-f28d": M(349), "nikon-af-p-dx-18-55": E(50, 80, 60), "nikon-af-p-dx-70-300": M(182),
    "nikon-af-p-70-300-fx": E(380, 520, 450),  # the market figure found ($611) is above the new price
    "nikon-af-p-dx-10-20": M(234),
    "fujifilm-xf-35-f2": M(279), "fujifilm-xf-23-f2": M(329), "fujifilm-xf-56-f12": M(389),
    "fujifilm-xf-18-55": M(329), "fujifilm-xf-16-80": M(474), "fujifilm-xc-15-45": M(149),
    "fujifilm-xc-16-50": M(189), "fujifilm-xf-16-55-f28": M(644), "fujifilm-xf-16-50": M(589),
    "fujifilm-xf-10-24": M(334), "fujifilm-xf-50-140": M(1079), "fujifilm-xf-70-300": M(802),
    "fujifilm-xf-18-f14": M(674), "fujifilm-xf-27-f28": M(366), "fujifilm-xf-33-f14": M(686),
    "fujifilm-xc-50-230": M(309),
    # --- adapters: estimates from new prices ------------------------------------------------------
    "canon-ef-eos-r": E(75, 105, 90), "canon-ef-eos-r-control-ring": E(130, 180, 155),
    "nikon-ftz": E(120, 180, 150), "nikon-ftz-ii": E(150, 210, 180), "sigma-mc-11-ef-e": E(150, 210, 180),
    "metabones-ef-e-v": E(250, 330, 290), "fringer-ef-fx-pro-ii": E(220, 300, 260),
    "fringer-ef-nz": E(170, 220, 195), "canon-ef-eos-m": E(80, 130, 100),
    # --- batteries and chargers: estimates (makers' own batteries, used) --------------------------
    "sony-np-fz100": E(35, 65, 50), "sony-np-fw50": E(15, 35, 25), "canon-lp-e6": E(40, 70, 55),
    "canon-lp-e6-original": E(40, 70, 55), "canon-lp-e6p": E(40, 70, 55), "canon-lp-e17": E(25, 45, 35),
    "nikon-en-el15": E(30, 60, 45), "nikon-en-el15a": E(30, 60, 45), "nikon-en-el15-original": E(30, 60, 45),
    "nikon-en-el25": E(30, 50, 40), "fujifilm-np-w126": E(25, 45, 35), "fujifilm-np-w235": E(35, 65, 50),
    "canon-lp-e19": E(90, 140, 110), "nikon-en-el18": E(90, 140, 120), "sony-np-sa100": E(90, 140, 120),
    "canon-lp-e8": E(15, 35, 25), "canon-lp-e10": E(15, 30, 20), "canon-lp-e12": E(15, 35, 25),
    "nikon-en-el14a": E(20, 40, 30),
    "sony-bc-qz1": E(35, 65, 50), "sony-bc-trw": E(15, 35, 25), "canon-lc-e6": E(25, 45, 35),
    "canon-lc-e17": E(20, 40, 30), "nikon-mh-25a": E(30, 50, 40), "nikon-mh-32": E(25, 45, 35),
    "fujifilm-bc-w126s": E(20, 40, 30), "fujifilm-bc-w235": E(35, 55, 45), "canon-lc-e19": E(120, 180, 150),
    "nikon-mh-33": E(90, 130, 110), "sony-bc-sad1": E(100, 160, 130), "canon-lc-e8": E(15, 30, 20),
    "canon-lc-e10": E(10, 20, 15), "canon-lc-e12": E(10, 20, 15), "nikon-mh-24": E(15, 30, 20),
    # --- memory cards: estimates; flash prices rose in 2026, so these ranges are wider ------------
    "sandisk-extreme-pro-sd-128": E(18, 35, 25), "sandisk-extreme-sd-64": E(8, 18, 12),
    "kingston-canvas-select-plus-64": E(5, 12, 8), "sony-tough-sd-64": E(45, 80, 60),
    "sony-cfexpress-a-80": E(90, 150, 120), "sony-xqd-g-64": E(45, 80, 60),
    "prograde-cfexpress-b-128": E(60, 110, 80), "generic-sd": E(5, 15, 10), "generic-xqd": E(28, 55, 40),
    "generic-cfexpress-b": E(35, 70, 50), "generic-cfexpress-a": E(65, 120, 90),
    "lexar-professional-sd-64": E(10, 22, 15), "lexar-cfexpress-b-128": E(65, 120, 90),
    "sandisk-extreme-pro-cf-64": E(25, 48, 35), "generic-cf": E(10, 25, 15), "generic-sd-v10": E(5, 15, 9),
    "generic-sd-v30": E(10, 22, 15), "generic-sd-v60": E(20, 40, 30), "generic-sd-v90": E(45, 90, 65),
}


def priced(catalog: dict) -> dict:
    """Return a copy of ``catalog`` with every product's price fields taken from ``PRICES``."""
    out = dict(catalog)
    for group in GROUPS:
        out[group] = [apply(product, PRICES[product["id"]]) for product in catalog[group]]
    return out


def main(argv: list[str]) -> int:
    """Write the ranges into the catalog, or with ``--check`` report whether it is up to date."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import catalog_format

    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    ids = {product["id"] for group in GROUPS for product in catalog[group]}
    if ids != set(PRICES):
        print("price table and catalog differ:", sorted(ids ^ set(PRICES)), file=sys.stderr)
        return 1
    updated = priced(catalog)
    if argv == ["--check"]:
        if updated != catalog:
            print("data/seed/catalog.json prices are out of date: run python scripts/camera_prices.py", file=sys.stderr)
            return 1
        print("camera prices OK")
        return 0
    if argv:
        print("usage: python scripts/camera_prices.py [--check]", file=sys.stderr)
        return 2
    CATALOG.write_text(catalog_format.render(updated) + "\n", encoding="utf-8")
    return catalog_format.main([])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
