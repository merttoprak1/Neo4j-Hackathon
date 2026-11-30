"""Researched used-price ranges for the PC parts catalog, applied by scripts/pc_catalog_source.py.

Sources (US, accessed 2026-11-29; details in docs/price-sources.md):

- Graphics cards: cresvament.com used-GPU prices (eBay asking median with 25th-75th percentiles) and
  pcprice.watch sold medians. A named card (Founders Edition, reference or partner model) follows its chip.
- Processors, memory and drives: cresvament.com deals pages (eBay asking median, 25th-75th percentiles),
  widened by pcprice.watch sold medians where they exist. Drives are priced at 1 TB.
- Motherboards: pcprice.watch US sold range for the chipset over 90 days. A budget board takes the lower
  part of that range, a mid-range board the middle, and a premium or Mini-ITX board the upper part.
- Power supplies: pcprice.watch US sold ranges where found.
- Cases, coolers, most power supplies, LGA1200 boards and a few processors: no used-market data was
  found, so their ranges are estimates from new prices (``price_basis: "estimate"``).
"""

from __future__ import annotations

from price_rules import estimate as E
from price_rules import market as M

# Graphics chips: market(asking median, p25, p75, sold median)
CHIP_PRICES = {
    "rtx-5090": M(6500, 6499, 6999, 6700), "rtx-5080": M(2000, 2000, 2299, 2098),
    "rtx-5070-ti": M(1499, 1300, 1712, 1455), "rtx-5070": M(900, 850, 1050, 895),
    "rtx-4090": M(3250, 2900, 3600, 3392), "rtx-4080-super": M(1400, 1300, 1950),
    "rtx-4080": M(1099, 1030, 1249, 1218), "rtx-4070-ti-super": M(1049, 999, 1100, 1068),
    "rtx-4070-ti": M(800, 748, 825, 834), "rtx-4070-super": M(780, 746, 800, 776),
    "rtx-4070": M(649, 595, 700, 686), "rtx-4060-ti": M(410, 400, 425, 525), "rtx-4060": M(359, 350, 400, 375),
    "rtx-3090-ti": M(1850, 1769, 1999), "rtx-3090": M(1750, 1630, 1900, 1715),
    "rtx-3080-ti": M(630, 580, 675, 642), "rtx-3080": M(450, 400, 500, 500), "rtx-3070-ti": M(350, 340, 399, 390),
    "rtx-3070": M(325, 290, 350, 336), "rtx-3060-ti": M(291, 250, 305, 304), "rtx-3060": M(350, 330, 360, 368),
    "rtx-3050": M(225, 215, 275, 235),
    "rtx-2080-ti": M(320, 300, 345, 403), "rtx-2080-super": M(220, 215, 280), "rtx-2080": M(230, 230, 271, 269),
    "rtx-2070-super": M(200, 185, 225, 240), "rtx-2070": M(180, 170, 200, 224),
    "rtx-2060-super": M(200, 195, 215, 204), "rtx-2060": M(165, 155, 190, 176),
    "gtx-1660-ti": M(130, 120, 140, 134), "gtx-1660-super": M(120, 110, 130, 134),
    "gtx-1080-ti": M(189, 160, 199), "gtx-1080": M(115, 100, 120), "gtx-1070": M(90, 80, 105),
    "rx-9070-xt": M(900, 850, 920, 981), "rx-9070": M(839),
    "rx-7900-xtx": M(1300, 1100, 1300, 1280), "rx-7900-xt": M(860, 849, 999, 873), "rx-7900-gre": M(700, 670, 760),
    "rx-7800-xt": M(550, 500, 680, 647), "rx-7700-xt": M(575, 575, 585, 543), "rx-7600": M(290, 250, 300, 309),
    "rx-6950-xt": M(575, 549, 700), "rx-6900-xt": M(575, 499, 590, 540), "rx-6800-xt": M(460, 425, 520, 546),
    "rx-6800": M(425, 400, 440, 450), "rx-6750-xt": M(380, 350, 400, 390), "rx-6700-xt": M(370, 321, 395, 375),
    "rx-6650-xt": M(236, 225, 250, 256), "rx-6600-xt": M(239, 220, 250, 268), "rx-6600": M(232, 220, 250, 233),
    "arc-a750": M(179, 160, 226, 246), "arc-a770": M(383), "arc-b580": M(431),
}

# Motherboards: the chipset's US sold range (low, high), and each board's place in it
CHIPSET_SOLD = {
    "z890": (149, 264), "b860": (111, 160), "z790": (163, 321), "b760": (143, 191), "z690": (139, 243),
    "b660": (88, 130), "h610": (75, 100), "b850": (130, 210), "x870": (188, 376), "x670e": (301, 405),
    "b650e": (200, 342), "b650": (138, 179), "x570": (153, 287), "b550": (97, 138), "a520": (58, 82),
    "b450": (67, 94),
}
TIERS = {"budget": (0.0, 0.6), "mid": (0.2, 0.8), "premium": (0.4, 1.0)}
BOARD_TIERS = {
    "budget": [
        "msi-b450m-pro-vdh-max", "gigabyte-b450m-ds3h", "asus-prime-b450m-a", "msi-b550m-pro-vdh-wifi",
        "asrock-b550m-pro4", "gigabyte-b550m-ds3h", "asus-prime-b550m-a", "msi-mpg-x570-gaming-plus",
        "msi-b450-a-pro", "msi-b450-a-pro-max", "asrock-x570-phantom-gaming-4",
        "msi-pro-b650-p-wifi", "asrock-b650m-pro-rs", "msi-pro-b650m-a-wifi", "gigabyte-b650m-ds3h",
        "gigabyte-b650-gaming-x-ax", "asrock-b650m-hdv-m2", "msi-pro-b660m-a-wifi-ddr4", "asus-prime-b660m-a-d4",
        "msi-pro-z690-a-wifi", "msi-pro-z690-a-wifi-ddr4", "msi-pro-b760m-a-wifi-ddr4", "gigabyte-b760m-ds3h",
        "gigabyte-b760m-ds3h-ddr4", "msi-pro-h610m-e-ddr4", "msi-a520m-a-pro", "gigabyte-a520m-s2h",
    ],
    "mid": [
        "msi-b450-tomahawk-max", "msi-b450-gaming-plus-max", "msi-mag-b550-tomahawk", "asus-tuf-gaming-b550-plus",
        "gigabyte-b550-aorus-elite-v2", "asus-tuf-gaming-b550m-plus", "msi-mag-b550m-mortar",
        "asus-tuf-gaming-x570-plus-wifi", "gigabyte-b650-aorus-elite-ax", "asus-tuf-gaming-b650-plus-wifi",
        "asus-tuf-gaming-b650m-plus-wifi", "msi-mag-x870-tomahawk-wifi", "msi-mag-b850-tomahawk-max-wifi",
        "msi-pro-b660m-a-wifi", "msi-pro-b760m-a-wifi", "asus-tuf-gaming-b760-plus-wifi",
        "asus-tuf-gaming-b760-plus-wifi-ddr4", "msi-mag-z790-tomahawk-wifi", "msi-mag-z790-tomahawk-wifi-ddr4",
        "msi-mag-z890-tomahawk-wifi", "msi-pro-b860m-a-wifi", "msi-mag-b550-tomahawk-max-wifi",
        "asus-tuf-gaming-b650-e-wifi",
    ],
    "premium": [
        "asus-rog-strix-b550-i-gaming", "msi-mag-b650-tomahawk-wifi", "asus-rog-strix-b650e-i-gaming-wifi",
        "asus-rog-strix-x670e-e-gaming-wifi", "asus-rog-strix-z790-i-gaming-wifi", "asus-rog-strix-b550-f-gaming",
    ],
}
# LGA1200 chipsets had no sold data: estimates
BOARD_ESTIMATES = {
    "msi-mag-b460m-mortar": E(50, 80), "asus-prime-b460m-a": E(45, 70), "msi-z490-a-pro": E(70, 110),
    "asus-tuf-gaming-z490-plus": E(80, 120), "msi-mag-b560-tomahawk-wifi": E(75, 115),
    "msi-mag-b560m-mortar": E(65, 100), "gigabyte-b560m-ds3h": E(50, 80), "asus-prime-h510m-e": E(40, 65),
    "msi-mag-z590-tomahawk-wifi": E(100, 150),
}


def board_price(board_id: str, chipset_id: str) -> tuple[int, int, int, str]:
    """Return the board's range: its tier's share of the chipset's sold range, or an estimate."""
    if board_id in BOARD_ESTIMATES:
        return BOARD_ESTIMATES[board_id]
    tier = next(name for name, ids in BOARD_TIERS.items() if board_id in ids)
    low, high = CHIPSET_SOLD[chipset_id]
    start, end = TIERS[tier]
    bottom, top = low + start * (high - low), low + end * (high - low)
    return M((bottom + top) / 2, bottom, top)


PRICES = {
    # --- processors: market(asking median, p25, p75) or market(single price) ----------------------
    "amd-ryzen-5-2600": M(40, 35, 42), "amd-ryzen-7-2700x": M(54, 50, 60), "amd-ryzen-5-3600": M(66, 60, 70),
    "amd-ryzen-5-3600x": E(60, 80, 70), "amd-ryzen-7-3700x": M(90, 80, 95), "amd-ryzen-9-3900x": M(144, 135, 180),
    "amd-ryzen-5-5500": M(80, 75, 85), "amd-ryzen-5-5600": E(85, 115, 100), "amd-ryzen-5-5600g": M(120, 105, 135),
    "amd-ryzen-5-5600x": M(120, 118, 139), "amd-ryzen-7-5700g": M(150, 140, 160), "amd-ryzen-7-5700x": M(155, 150, 160),
    "amd-ryzen-7-5800x": M(160, 150, 180), "amd-ryzen-7-5800x3d": M(299, 285, 315),
    # 5600X3D: eBay asking $220-270 and a September 2026 sold median of $236 (two sales). 5700X3D: asking
    # prices were $315-345 from a few sellers, so it is an estimate between the 5600X3D and the 5800X3D.
    "amd-ryzen-5-5600x3d": M(240, 220, 270, 236), "amd-ryzen-7-5700x3d": E(240, 320, 280),
    "amd-ryzen-9-5900x": M(230, 225, 250), "amd-ryzen-9-5950x": M(299, 240, 315),
    "amd-ryzen-5-7600": M(120, 110, 125), "amd-ryzen-5-7600x": M(130, 125, 135), "amd-ryzen-7-7700": M(160, 160, 170),
    "amd-ryzen-7-7700x": M(160, 155, 180), "amd-ryzen-7-7800x3d": M(279, 275, 280), "amd-ryzen-9-7900": E(150, 200, 170),
    "amd-ryzen-9-7900x": M(180, 180, 210), "amd-ryzen-9-7950x": M(309, 300, 315), "amd-ryzen-9-7950x3d": M(350, 290, 360),
    "amd-ryzen-5-8600g": M(120), "amd-ryzen-7-8700g": M(180),
    "amd-ryzen-5-9600x": M(145, 130, 170), "amd-ryzen-7-9700x": M(195, 195, 210), "amd-ryzen-7-9800x3d": M(360, 340, 400),
    "amd-ryzen-9-9900x": M(280, 250, 320), "amd-ryzen-9-9950x": M(399, 370, 450),
    "intel-core-i3-10100f": E(40, 60), "intel-core-i5-10400": M(85, 80, 90), "intel-core-i5-10400f": E(55, 85, 70),
    "intel-core-i5-10600k": E(80, 110), "intel-core-i7-10700": E(100, 140), "intel-core-i7-10700k": M(140, 125, 160),
    "intel-core-i9-10900k": M(250, 220, 285), "intel-core-i5-11400": E(80, 110), "intel-core-i5-11400f": M(95, 86, 98),
    "intel-core-i5-11600k": E(95, 135), "intel-core-i7-11700k": M(170, 160, 180), "intel-core-i9-11900k": E(170, 230),
    "intel-core-i3-12100f": E(55, 85, 70), "intel-core-i5-12400": M(125, 120, 133), "intel-core-i5-12400f": M(120),
    "intel-core-i5-12600k": M(145, 125, 150), "intel-core-i5-12600kf": M(150, 130, 175),
    "intel-core-i7-12700f": M(180, 175, 180), "intel-core-i7-12700k": M(190, 180, 200),
    "intel-core-i9-12900k": M(240, 225, 250), "intel-core-i3-13100f": E(65, 95), "intel-core-i5-13400": E(120, 160),
    "intel-core-i5-13400f": M(130, 124, 130), "intel-core-i5-13600k": M(170, 130, 200), "intel-core-i5-13600kf": M(180),
    "intel-core-i7-13700k": M(235, 230, 250), "intel-core-i7-13700kf": M(229, 210, 230),
    "intel-core-i9-13900k": M(288, 268, 327), "intel-core-i5-14400": E(125, 165), "intel-core-i5-14400f": M(130, 130, 135),
    "intel-core-i5-14600k": M(220, 200, 260), "intel-core-i5-14600kf": E(180, 240), "intel-core-i7-14700k": M(320),
    "intel-core-i7-14700kf": M(295, 290, 398), "intel-core-i9-14900k": M(349, 349, 395),
    "intel-core-i9-14900kf": M(300, 300, 320), "intel-core-ultra-5-245k": M(178, 164, 228),
    "intel-core-ultra-7-265k": M(260, 255, 260), "intel-core-ultra-9-285k": M(395, 340, 470),
    # --- memory: by type, size and speed -----------------------------------------------------------
    "corsair-vengeance-lpx-16gb-ddr4-3200": M(80, 69, 90, 81), "kingston-fury-beast-16gb-ddr4-3200": M(80, 69, 90, 81),
    "teamgroup-t-force-vulcan-z-16gb-ddr4-3200": M(75, 69, 90, 81),
    "corsair-vengeance-rgb-pro-16gb-ddr4-3200": M(85, 69, 90, 81),
    "gskill-trident-z-rgb-16gb-ddr4-3200": M(85, 69, 90, 81), "gskill-ripjaws-v-16gb-ddr4-3600": M(85, 80, 95),
    "corsair-vengeance-lpx-32gb-ddr4-3200": M(160, 145, 175, 183),
    "corsair-vengeance-rgb-pro-32gb-ddr4-3600": M(170, 145, 175, 183),
    "corsair-vengeance-32gb-ddr5-6000": M(400, 390, 420, 450), "gskill-flare-x5-32gb-ddr5-6000": M(400, 390, 420, 450),
    "gskill-trident-z5-rgb-32gb-ddr5-6000": M(410, 390, 420, 450),
    "corsair-vengeance-rgb-32gb-ddr5-6000": M(410, 390, 420, 450),
    "kingston-fury-beast-32gb-ddr5-5600": M(370, 350, 400),
    "crucial-16gb-ddr4-3200-sodimm": M(59, 50, 64, 70), "crucial-16gb-ddr5-4800-sodimm": E(170, 240, 200),
    "generic-ddr4": E(60, 100, 80), "generic-ddr5": E(200, 280, 240), "generic-ddr4-sodimm": E(50, 70, 60),
    "generic-ddr5-sodimm": E(170, 240, 200),
    # --- power supplies: pcprice.watch sold ranges where found, otherwise estimates ---------------
    "evga-supernova-750-g5": M(85, 72, 97), "corsair-rm850x": M(95, 84, 107), "seasonic-focus-gx-850": M(115, 97, 137),
    "corsair-rm750e": M(72, 60, 85),
    "corsair-cv550": E(30, 45, 35), "corsair-cx550m": E(35, 55), "corsair-cx650m": E(40, 60), "msi-mag-a650bn": E(35, 50),
    "seasonic-focus-gx-650": E(55, 80), "corsair-rm650x": E(60, 80), "corsair-rm750x": E(65, 90),
    "bequiet-pure-power-12-m-750": E(60, 85), "corsair-rm850e": E(70, 100), "corsair-rm1000x": E(110, 150),
    "corsair-sf750": E(100, 140), "coolermaster-v850-sfx-gold": E(90, 130), "evga-600-br": E(30, 45),
    "evga-650-bq": E(40, 55), "thermaltake-toughpower-gf1-750": E(60, 85), "msi-mag-a750gl": E(55, 75),
    "generic-psu-450": E(15, 30), "generic-psu-500": E(20, 35), "generic-psu-550": E(25, 40),
    "generic-psu-600": E(25, 45), "generic-psu-650": E(30, 50), "generic-psu-700": E(35, 55),
    "generic-psu-750": E(40, 65), "generic-psu-800": E(45, 70), "generic-psu-850": E(50, 80),
    "generic-psu-1000": E(70, 110), "generic-psu-1200": E(90, 140),
    # --- cases: estimates from new prices ----------------------------------------------------------
    "corsair-4000d-airflow": E(55, 80), "nzxt-h5-flow-2022": E(45, 65), "nzxt-h5-flow-2024": E(60, 85),
    "fractal-north": E(80, 120), "lianli-lancool-216": E(55, 80), "coolermaster-q300l": E(25, 40),
    "coolermaster-nr200p": E(55, 85), "nzxt-h510": E(35, 55), "nzxt-h7-flow-2022": E(60, 90),
    "nzxt-h7-flow-2024": E(75, 105), "corsair-5000d-airflow": E(80, 120), "lianli-o11-dynamic-evo": E(90, 130),
    "lianli-lancool-ii-mesh": E(55, 80), "fractal-meshify-c": E(40, 65), "fractal-meshify-2": E(90, 130),
    "fractal-pop-air": E(45, 65), "hyte-y60": E(100, 150), "coolermaster-nr200": E(50, 75),
    # --- coolers: estimates from new prices; stock coolers are sold loose for little ----------------
    "amd-wraith-stealth": E(5, 15, 8), "amd-wraith-spire": E(8, 18, 12), "amd-wraith-prism": E(10, 20, 15),
    "intel-laminar-rm1": E(5, 15, 8), "intel-stock-lga1200": E(5, 12, 6),
    "thermalright-peerless-assassin-120-se": E(20, 35), "thermalright-phantom-spirit-120-se": E(25, 35),
    "deepcool-ak400": E(20, 30), "deepcool-ak620": E(35, 55), "noctua-nh-d15": E(55, 85),
    "noctua-nh-d15-g2": E(100, 140), "noctua-nh-u12s": E(35, 55), "noctua-nh-u12a": E(60, 90),
    "bequiet-dark-rock-pro-4": E(45, 70), "arctic-freezer-34-esports-duo": E(20, 30), "arctic-freezer-36": E(25, 35),
    "arctic-liquid-freezer-ii-240": E(40, 65), "arctic-liquid-freezer-iii-360": E(65, 95),
    "nzxt-kraken-240-2023": E(70, 100), "corsair-icue-h100i-elite": E(60, 90), "corsair-icue-h150i-elite": E(90, 130),
    "nzxt-kraken-x53": E(50, 75), "nzxt-kraken-x63": E(60, 90), "coolermaster-hyper-212": E(20, 30),
    "coolermaster-hyper-212-evo-v2": E(22, 32), "deepcool-ag400": E(15, 25),
    # --- storage, at 1 TB: market where found, otherwise estimates ---------------------------------
    "samsung-970-evo-plus": M(108, 100, 120), "samsung-980": M(100, 99, 120), "samsung-980-pro": M(130, 125, 150),
    "samsung-990-pro": M(229, 220, 240), "wd-black-sn770": M(120, 120, 150), "wd-black-sn850x": M(185, 145, 199),
    "samsung-870-evo": M(200, 195, 209), "crucial-mx500": M(98, 85, 100),
    "kingston-nv2": E(80, 110, 95), "wd-blue-sn580": E(85, 120, 100), "crucial-p3-plus": E(85, 120, 100),
    "crucial-t500": E(120, 170, 145), "kingston-kc3000": E(130, 180, 155), "skhynix-platinum-p41": E(130, 180, 155),
    "generic-nvme-ssd": E(70, 110, 90), "generic-sata-ssd": E(70, 110, 90), "generic-ssd": E(70, 110, 90),
    "seagate-barracuda": E(30, 55, 40), "wd-blue-hdd": E(25, 45, 35), "generic-hdd": E(20, 40, 30),
}


def price_for(product: dict, group: str) -> tuple[int, int, int, str]:
    """Return the price range for one catalog product."""
    if group == "gpus":
        return CHIP_PRICES[product["chip_id"]]
    if group == "motherboards":
        return board_price(product["id"], product["chipset_id"])
    return PRICES[product["id"]]
