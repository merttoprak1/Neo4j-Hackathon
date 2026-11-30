"""The source of data/seed/pc_catalog.json: the PC parts facts, written once with their aliases.

Run ``python scripts/pc_catalog_source.py`` after editing a fact here, then rebuild the store with
``python scripts/build_pc_graph.py --force``. ``--check`` fails when the JSON and this file differ.

Facts are curated for the demo. Prices are researched used-price ranges from scripts/pc_prices.py
(sources in docs/price-sources.md); the price argument the helpers below still take is the old
illustrative figure and is replaced by that table when the catalog is written. Sources for the facts:

- Case clearances: maker spec pages (Corsair 4000D Airflow; NZXT H5 Flow 2022 and 2024 spec articles;
  Cooler Master MasterBox NR200P and Q300L; Fractal Design North; Lian Li Lancool 216). Where a maker gives
  two figures (glass or mesh panel, with or without a fan bracket) the catalog keeps the smaller one.
  ``max_radiator_mm`` is null when the catalog has no verified figure.
- Graphics cards: NVIDIA Founders Edition lengths and "required system power" from NVIDIA product pages;
  AMD reference lengths and recommended power supplies from AMD and partner pages; partner card lengths
  and recommended supplies from the maker datasheets (MSI, Gigabyte, ASUS, EVGA, Sapphire). A chip name
  alone ("RTX 3080") is a product with an unknown length, because partner cards differ by up to 10 cm.
- BIOS support: a chipset needs a BIOS update for a processor generation that launched after the chipset
  (B550 in June 2020, Ryzen 5000 in November 2020; Z790 in October 2022, Core 14th gen in October 2023).
- Coolers: maker heights and socket lists. Older Noctua, be quiet! and Arctic boxes need a separate
  LGA1700/LGA1851 mounting kit, so those sockets carry ``mounting_kit: true``.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pc_prices import price_for  # noqa: E402
from price_rules import apply  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = REPO_ROOT / "data" / "seed" / "pc_catalog.json"

brands = [
    ("amd", "AMD", ["amd", "ryzen", "radeon"]),
    ("intel", "Intel", ["intel"]),
    ("nvidia", "NVIDIA", ["nvidia", "geforce"]),
    ("asus", "ASUS", ["asus", "rog"]),
    ("msi", "MSI", ["msi"]),
    ("gigabyte", "Gigabyte", ["gigabyte", "aorus"]),
    ("asrock", "ASRock", ["asrock"]),
    ("evga", "EVGA", ["evga"]),
    ("sapphire", "Sapphire", ["sapphire"]),
    ("corsair", "Corsair", ["corsair"]),
    ("gskill", "G.Skill", ["g.skill", "gskill", "g skill"]),
    ("kingston", "Kingston", ["kingston"]),
    ("crucial", "Crucial", ["crucial"]),
    ("samsung", "Samsung", ["samsung"]),
    ("wd", "Western Digital", ["western digital", "wd"]),
    ("seasonic", "Seasonic", ["seasonic"]),
    ("bequiet", "be quiet!", ["be quiet"]),
    ("coolermaster", "Cooler Master", ["cooler master", "coolermaster"]),
    ("nzxt", "NZXT", ["nzxt"]),
    ("lianli", "Lian Li", ["lian li", "lian-li"]),
    ("fractal", "Fractal Design", ["fractal design", "fractal"]),
    ("noctua", "Noctua", ["noctua"]),
    ("thermalright", "Thermalright", ["thermalright"]),
    ("deepcool", "DeepCool", ["deepcool"]),
    ("arctic", "Arctic", ["arctic"]),
    ("unbranded", "Unbranded", []),
]

sockets = [
    ("am4", "AMD AM4", ["am4"]),
    ("am5", "AMD AM5", ["am5"]),
    ("lga1700", "Intel LGA1700", ["lga1700", "lga 1700"]),
    ("lga1851", "Intel LGA1851", ["lga1851", "lga 1851"]),
]

generations = [
    ("zen2", "Ryzen 3000 (Zen 2)"),
    ("zen3", "Ryzen 5000 (Zen 3)"),
    ("zen4", "Ryzen 7000 (Zen 4)"),
    ("zen4-x3d", "Ryzen 7000 X3D (Zen 4)"),
    ("zen5", "Ryzen 9000 (Zen 5)"),
    ("zen5-x3d", "Ryzen 9000 X3D (Zen 5)"),
    ("alder-lake", "Intel Core 12th gen (Alder Lake)"),
    ("raptor-lake", "Intel Core 13th gen (Raptor Lake)"),
    ("raptor-lake-refresh", "Intel Core 14th gen (Raptor Lake Refresh)"),
    ("arrow-lake", "Intel Core Ultra 200S (Arrow Lake)"),
]

# chipset id, name, socket, {generation: needs_bios_update}
chipsets = [
    ("b450", "AMD B450", "am4", {"zen2": True, "zen3": True}),
    ("b550", "AMD B550", "am4", {"zen2": False, "zen3": True}),
    ("x570", "AMD X570", "am4", {"zen2": False, "zen3": True}),
    ("b650", "AMD B650", "am5", {"zen4": False, "zen4-x3d": True, "zen5": True, "zen5-x3d": True}),
    ("b650e", "AMD B650E", "am5", {"zen4": False, "zen4-x3d": True, "zen5": True, "zen5-x3d": True}),
    ("x670e", "AMD X670E", "am5", {"zen4": False, "zen4-x3d": True, "zen5": True, "zen5-x3d": True}),
    ("x870", "AMD X870", "am5", {"zen4": False, "zen4-x3d": False, "zen5": False, "zen5-x3d": True}),
    ("b850", "AMD B850", "am5", {"zen4": False, "zen4-x3d": False, "zen5": False, "zen5-x3d": False}),
    ("b660", "Intel B660", "lga1700", {"alder-lake": False, "raptor-lake": True, "raptor-lake-refresh": True}),
    ("z690", "Intel Z690", "lga1700", {"alder-lake": False, "raptor-lake": True, "raptor-lake-refresh": True}),
    ("b760", "Intel B760", "lga1700", {"alder-lake": False, "raptor-lake": False, "raptor-lake-refresh": True}),
    ("z790", "Intel Z790", "lga1700", {"alder-lake": False, "raptor-lake": False, "raptor-lake-refresh": True}),
    ("b860", "Intel B860", "lga1851", {"arrow-lake": False}),
    ("z890", "Intel Z890", "lga1851", {"arrow-lake": False}),
]

memory_types = [
    ("ddr4", "DDR4"),
    ("ddr5", "DDR5"),
    ("ddr4-sodimm", "DDR4 SO-DIMM (laptop)"),
    ("ddr5-sodimm", "DDR5 SO-DIMM (laptop)"),
]
form_factors = [("atx", "ATX"), ("matx", "Micro-ATX"), ("itx", "Mini-ITX")]
psu_form_factors = [("atx-psu", "ATX power supply"), ("sfx-psu", "SFX power supply")]
storage_interfaces = [("m2-nvme", "M.2 NVMe"), ("sata", "SATA")]


def spaced(*names: str) -> list[str]:
    """Each name, plus the same name without the space between a letter run and a number ("rtx4070")."""
    out: list[str] = []
    for name in names:
        for variant in (name, name.replace("rtx ", "rtx").replace("gtx ", "gtx").replace("rx ", "rx")):
            if variant not in out:
                out.append(variant)
    return out


cpus = []


def cpu(pid, name, brand, socket, gen, igpu, stock, tdp, price, aliases):
    cpus.append({
        "id": pid, "name": name, "brand": brand, "socket_id": socket, "generation_id": gen,
        "integrated_graphics": igpu, "stock_cooler_id": stock, "tdp_w": tdp,
        "used_price_usd": price, "aliases": aliases,
    })


def ryzen(model, tier, gen, socket, igpu, stock, tdp, price):
    lower = model.lower()
    cpu(f"amd-ryzen-{tier}-{lower}", f"AMD Ryzen {tier} {model}", "amd", socket, gen, igpu, stock, tdp, price,
        # A bare number ("3600", "5600") is not an alias: it is also a RAM speed or a GPU model.
        [f"ryzen {tier} {lower}", f"ryzen {lower}", f"r{tier} {lower}", f"amd {lower}"]
        + ([lower] if any(ch.isalpha() for ch in lower) else []))


ryzen("3600", 5, "zen2", "am4", False, "amd-wraith-stealth", 65, 55)
ryzen("3700X", 7, "zen2", "am4", False, "amd-wraith-prism", 65, 85)
ryzen("5600", 5, "zen3", "am4", False, "amd-wraith-stealth", 65, 85)
ryzen("5600X", 5, "zen3", "am4", False, "amd-wraith-stealth", 65, 95)
ryzen("5700X", 7, "zen3", "am4", False, None, 65, 120)
ryzen("5800X", 7, "zen3", "am4", False, None, 105, 140)
ryzen("5800X3D", 7, "zen3", "am4", False, None, 105, 260)
ryzen("5900X", 9, "zen3", "am4", False, None, 105, 210)
ryzen("5950X", 9, "zen3", "am4", False, None, 105, 300)
ryzen("7600", 5, "zen4", "am5", True, "amd-wraith-stealth", 65, 150)
ryzen("7600X", 5, "zen4", "am5", True, None, 105, 160)
ryzen("7700X", 7, "zen4", "am5", True, None, 105, 220)
ryzen("7800X3D", 7, "zen4-x3d", "am5", True, None, 120, 340)
ryzen("7950X", 9, "zen4", "am5", True, None, 170, 420)
ryzen("9600X", 5, "zen5", "am5", True, None, 65, 200)
ryzen("9700X", 7, "zen5", "am5", True, None, 65, 270)
ryzen("9800X3D", 7, "zen5-x3d", "am5", True, None, 120, 450)
ryzen("9950X", 9, "zen5", "am5", True, None, 170, 520)


def core(model, tier, gen, igpu, stock, tdp, price):
    lower = model.lower()
    cpu("intel-core-i" + str(tier) + "-" + lower, f"Intel Core i{tier}-{model}", "intel", "lga1700", gen, igpu, stock,
        tdp, price, [f"core i{tier} {lower}", f"i{tier} {lower}", f"intel {lower}"]
        + ([lower] if any(ch.isalpha() for ch in lower) else []))


core("12100F", 3, "alder-lake", False, "intel-laminar-rm1", 58, 60)
core("12400", 5, "alder-lake", True, "intel-laminar-rm1", 65, 100)
core("12400F", 5, "alder-lake", False, "intel-laminar-rm1", 65, 85)
core("12600K", 5, "alder-lake", True, None, 125, 140)
core("12700K", 7, "alder-lake", True, None, 125, 190)
core("13400F", 5, "raptor-lake", False, "intel-laminar-rm1", 65, 120)
core("13600K", 5, "raptor-lake", True, None, 125, 200)
core("13700K", 7, "raptor-lake", True, None, 125, 260)
core("13900K", 9, "raptor-lake", True, None, 125, 340)
core("14400F", 5, "raptor-lake-refresh", False, "intel-laminar-rm1", 65, 140)
core("14600K", 5, "raptor-lake-refresh", True, None, 125, 230)
core("14700K", 7, "raptor-lake-refresh", True, None, 125, 300)
core("14900K", 9, "raptor-lake-refresh", True, None, 125, 400)
for model, tier, price in (("245K", 5, 220), ("265K", 7, 300), ("285K", 9, 470)):
    lower = model.lower()
    cpu("intel-core-ultra-" + str(tier) + "-" + lower, f"Intel Core Ultra {tier} {model}", "intel", "lga1851",
        "arrow-lake", True, None, 125, price,
        [f"core ultra {tier} {lower}", f"ultra {tier} {lower}", f"intel {lower}", f"cu{tier} {lower}", lower])

boards = []


def board(pid, name, brand, socket, chipset, ff, mem, slots, price, aliases, keywords=None, bios_ready=()):
    boards.append({
        "id": pid, "name": name, "brand": brand, "socket_id": socket, "chipset_id": chipset,
        "form_factor_id": ff, "memory_type_id": mem, "memory_slots": slots, "bios_ready_generation_ids": list(bios_ready),
        "storage_interface_ids": ["m2-nvme", "sata"], "used_price_usd": price, "aliases": aliases,
    })


# MSI's B450 "MAX" boards (2019) ship with a BIOS that already runs Ryzen 3000: that is what "MAX" means.
board("msi-b450-tomahawk-max", "MSI B450 Tomahawk Max", "msi", "am4", "b450", "atx", "ddr4", 4, 70,
      ["b450 tomahawk max"], bios_ready=("zen2",))
board("msi-mag-b550-tomahawk", "MSI MAG B550 Tomahawk", "msi", "am4", "b550", "atx", "ddr4", 4, 100,
      ["mag b550 tomahawk", "b550 tomahawk"])
board("asus-tuf-gaming-b550-plus", "ASUS TUF Gaming B550-Plus", "asus", "am4", "b550", "atx", "ddr4", 4, 95,
      ["tuf gaming b550-plus", "tuf b550-plus", "tuf gaming b550 plus", "tuf b550 plus"])
board("gigabyte-b550-aorus-elite-v2", "Gigabyte B550 Aorus Elite V2", "gigabyte", "am4", "b550", "atx", "ddr4", 4,
      90, ["b550 aorus elite v2"])
board("msi-b550m-pro-vdh-wifi", "MSI B550M PRO-VDH WIFI", "msi", "am4", "b550", "matx", "ddr4", 4, 75,
      ["b550m pro-vdh wifi", "b550m pro-vdh", "b550m pro vdh"])
board("asrock-b550m-pro4", "ASRock B550M Pro4", "asrock", "am4", "b550", "matx", "ddr4", 4, 70,
      ["b550m pro4", "b550m pro 4"])
board("asus-rog-strix-b550-i-gaming", "ASUS ROG Strix B550-I Gaming", "asus", "am4", "b550", "itx", "ddr4", 2, 140,
      ["rog strix b550-i gaming", "strix b550-i", "b550-i gaming"])
board("msi-mpg-x570-gaming-plus", "MSI MPG X570 Gaming Plus", "msi", "am4", "x570", "atx", "ddr4", 4, 95,
      ["mpg x570 gaming plus", "x570 gaming plus"])
board("asus-tuf-gaming-x570-plus-wifi", "ASUS TUF Gaming X570-Plus (Wi-Fi)", "asus", "am4", "x570", "atx", "ddr4", 4,
      110, ["tuf gaming x570-plus", "tuf x570-plus", "tuf gaming x570 plus", "tuf x570 plus"])
board("msi-pro-b650-p-wifi", "MSI PRO B650-P WIFI", "msi", "am5", "b650", "atx", "ddr5", 4, 120,
      ["pro b650-p wifi", "b650-p wifi", "pro b650-p", "b650-p"])
board("gigabyte-b650-aorus-elite-ax", "Gigabyte B650 Aorus Elite AX", "gigabyte", "am5", "b650", "atx", "ddr5", 4, 140,
      ["b650 aorus elite ax"])
board("asus-tuf-gaming-b650-plus-wifi", "ASUS TUF Gaming B650-Plus WIFI", "asus", "am5", "b650", "atx", "ddr5", 4, 135,
      ["tuf gaming b650-plus", "tuf b650-plus", "tuf gaming b650 plus", "tuf b650 plus"])
board("asrock-b650m-pro-rs", "ASRock B650M Pro RS", "asrock", "am5", "b650", "matx", "ddr5", 4, 105,
      ["b650m pro rs"])
board("asus-rog-strix-b650e-i-gaming-wifi", "ASUS ROG Strix B650E-I Gaming WIFI", "asus", "am5", "b650e", "itx",
      "ddr5", 2, 220, ["rog strix b650e-i gaming", "strix b650e-i", "b650e-i gaming"])
board("asus-rog-strix-x670e-e-gaming-wifi", "ASUS ROG Strix X670E-E Gaming WIFI", "asus", "am5", "x670e", "atx",
      "ddr5", 4, 300, ["rog strix x670e-e gaming", "strix x670e-e", "x670e-e gaming"])
board("msi-mag-x870-tomahawk-wifi", "MSI MAG X870 Tomahawk WIFI", "msi", "am5", "x870", "atx", "ddr5", 4, 230,
      ["mag x870 tomahawk", "x870 tomahawk"])
board("msi-mag-b850-tomahawk-max-wifi", "MSI MAG B850 Tomahawk MAX WIFI", "msi", "am5", "b850", "atx", "ddr5", 4,
      190, ["mag b850 tomahawk max", "b850 tomahawk max", "mag b850 tomahawk", "b850 tomahawk"])
# Intel 600- and 700-series boards come in DDR4 and DDR5 versions under nearly the same name.
INTEL_PAIRS = [
    ("msi-pro-b660m-a-wifi", "MSI PRO B660M-A WIFI", "msi", "b660", "matx", 85, ["pro b660m-a wifi", "b660m-a wifi"]),
    ("msi-pro-z690-a-wifi", "MSI PRO Z690-A WIFI", "msi", "z690", "atx", 120, ["pro z690-a wifi", "z690-a wifi", "pro z690-a"]),
    ("msi-pro-b760m-a-wifi", "MSI PRO B760M-A WIFI", "msi", "b760", "matx", 100, ["pro b760m-a wifi", "b760m-a wifi"]),
    ("asus-tuf-gaming-b760-plus-wifi", "ASUS TUF Gaming B760-Plus WIFI", "asus", "b760", "atx", 120,
     ["tuf gaming b760-plus wifi", "tuf gaming b760-plus", "tuf b760-plus"]),
    ("msi-mag-z790-tomahawk-wifi", "MSI MAG Z790 Tomahawk WIFI", "msi", "z790", "atx", 170,
     ["mag z790 tomahawk wifi", "mag z790 tomahawk", "z790 tomahawk"]),
]
ambiguous = []
for pid, name, brand, chipset, ff, price, base_aliases in INTEL_PAIRS:
    d4_suffix = " D4" if brand == "asus" else " DDR4"
    # Sellers drop or add "WIFI": "Z790 Tomahawk WiFi DDR4" is the same board as "MAG Z790 Tomahawk WIFI DDR4".
    spellings = []
    for alias in base_aliases:
        for form in (alias, alias.replace(" wifi", "") if " wifi" in alias else alias + " wifi"):
            if form not in spellings:
                spellings.append(form)
    board(pid, name, brand, "lga1700", chipset, ff, "ddr5", 4, price,
          [form + " ddr5" for form in spellings] + [form + " d5" for form in spellings])
    board(pid + "-ddr4", name + d4_suffix, brand, "lga1700", chipset, ff, "ddr4", 4, price - 10,
          [form + " ddr4" for form in spellings] + [form + " d4" for form in spellings])
    for alias in base_aliases:
        ambiguous.append({"alias": alias, "products": [pid, pid + "-ddr4"]})
board("asus-rog-strix-z790-i-gaming-wifi", "ASUS ROG Strix Z790-I Gaming WIFI", "asus", "lga1700", "z790", "itx",
      "ddr5", 2, 260, ["rog strix z790-i gaming", "strix z790-i", "z790-i gaming"])
board("msi-mag-z890-tomahawk-wifi", "MSI MAG Z890 Tomahawk WIFI", "msi", "lga1851", "z890", "atx", "ddr5", 4, 260,
      ["mag z890 tomahawk", "z890 tomahawk"])
board("msi-pro-b860m-a-wifi", "MSI PRO B860M-A WIFI", "msi", "lga1851", "b860", "matx", "ddr5", 4, 140,
      ["pro b860m-a wifi", "b860m-a wifi", "pro b860m-a"])

memory = []


def ram(pid, name, brand, mem, capacity, modules, speed, price, aliases, generic=False):
    memory.append({
        "id": pid, "name": name, "brand": brand, "memory_type_id": mem, "capacity_gb": capacity,
        "modules": modules, "speed_mts": speed, "generic": generic, "used_price_usd": price, "aliases": aliases,
    })


ram("corsair-vengeance-lpx-16gb-ddr4-3200", "Corsair Vengeance LPX 16GB (2x8GB) DDR4-3200", "corsair", "ddr4", 16, 2,
    3200, 30, ["vengeance lpx 16gb", "vengeance lpx 2x8gb"])
ram("corsair-vengeance-lpx-32gb-ddr4-3200", "Corsair Vengeance LPX 32GB (2x16GB) DDR4-3200", "corsair", "ddr4", 32,
    2, 3200, 55, ["vengeance lpx 32gb", "vengeance lpx 2x16gb"])
ram("gskill-ripjaws-v-16gb-ddr4-3600", "G.Skill Ripjaws V 16GB (2x8GB) DDR4-3600", "gskill", "ddr4", 16, 2, 3600, 32,
    ["ripjaws v 16gb", "ripjaws v 2x8gb"])
ram("kingston-fury-beast-16gb-ddr4-3200", "Kingston Fury Beast 16GB (2x8GB) DDR4-3200", "kingston", "ddr4", 16, 2,
    3200, 30, ["fury beast 16gb ddr4", "fury beast ddr4 16gb", "fury beast 2x8gb ddr4"])
ram("corsair-vengeance-32gb-ddr5-6000", "Corsair Vengeance 32GB (2x16GB) DDR5-6000", "corsair", "ddr5", 32, 2, 6000,
    80, ["vengeance 32gb ddr5", "vengeance ddr5 32gb", "vengeance 2x16gb ddr5"])
ram("gskill-trident-z5-rgb-32gb-ddr5-6000", "G.Skill Trident Z5 RGB 32GB (2x16GB) DDR5-6000", "gskill", "ddr5", 32,
    2, 6000, 90, ["trident z5 rgb 32gb", "trident z5 32gb", "trident z5 2x16gb"])
ram("gskill-flare-x5-32gb-ddr5-6000", "G.Skill Flare X5 32GB (2x16GB) DDR5-6000", "gskill", "ddr5", 32, 2, 6000, 85,
    ["flare x5 32gb", "flare x5 2x16gb"])
ram("kingston-fury-beast-32gb-ddr5-5600", "Kingston Fury Beast 32GB (2x16GB) DDR5-5600", "kingston", "ddr5", 32, 2,
    5600, 75, ["fury beast 32gb ddr5", "fury beast ddr5 32gb", "fury beast 2x16gb ddr5"])
ram("crucial-16gb-ddr4-3200-sodimm", "Crucial 16GB DDR4-3200 SO-DIMM (laptop)", "crucial", "ddr4-sodimm", 16, 1,
    3200, 25, ["crucial 16gb ddr4 sodimm", "crucial 16gb ddr4 so-dimm", "crucial 16gb ddr4-3200 sodimm",
               "crucial 16gb ddr4-3200 so-dimm"])
ram("crucial-16gb-ddr5-4800-sodimm", "Crucial 16GB DDR5-4800 SO-DIMM (laptop)", "crucial", "ddr5-sodimm", 16, 1,
    4800, 30, ["crucial 16gb ddr5 sodimm", "crucial 16gb ddr5 so-dimm", "crucial 16gb ddr5-4800 sodimm",
               "crucial 16gb ddr5-4800 so-dimm"])
ram("generic-ddr4", "DDR4 desktop RAM (kit not stated)", "unbranded", "ddr4", None, None, None, 30, ["ddr4 ram"], True)
ram("generic-ddr5", "DDR5 desktop RAM (kit not stated)", "unbranded", "ddr5", None, None, None, 70, ["ddr5 ram"], True)
ram("generic-ddr4-sodimm", "DDR4 laptop SO-DIMM RAM (kit not stated)", "unbranded", "ddr4-sodimm", None, None, None,
    20, ["ddr4 sodimm", "ddr4 so-dimm", "sodimm ddr4", "so-dimm ddr4"], True)
ram("generic-ddr5-sodimm", "DDR5 laptop SO-DIMM RAM (kit not stated)", "unbranded", "ddr5-sodimm", None, None, None,
    30, ["ddr5 sodimm", "ddr5 so-dimm", "sodimm ddr5", "so-dimm ddr5"], True)

gpus = []
# chip id, display chip, vendor brand, recommended system PSU (W), used price of a typical card
CHIPS = [
    ("rtx-3060", "GeForce RTX 3060", "nvidia", 550, 200, "rtx 3060"),
    ("rtx-3060-ti", "GeForce RTX 3060 Ti", "nvidia", 600, 230, "rtx 3060 ti"),
    ("rtx-3070", "GeForce RTX 3070", "nvidia", 650, 270, "rtx 3070"),
    ("rtx-3080", "GeForce RTX 3080", "nvidia", 750, 380, "rtx 3080"),
    ("rtx-3090", "GeForce RTX 3090", "nvidia", 750, 650, "rtx 3090"),
    ("rtx-4060", "GeForce RTX 4060", "nvidia", 550, 240, "rtx 4060"),
    ("rtx-4060-ti", "GeForce RTX 4060 Ti", "nvidia", 550, 300, "rtx 4060 ti"),
    ("rtx-4070", "GeForce RTX 4070", "nvidia", 650, 430, "rtx 4070"),
    ("rtx-4070-super", "GeForce RTX 4070 Super", "nvidia", 650, 500, "rtx 4070 super"),
    ("rtx-4070-ti", "GeForce RTX 4070 Ti", "nvidia", 700, 580, "rtx 4070 ti"),
    ("rtx-4070-ti-super", "GeForce RTX 4070 Ti Super", "nvidia", 700, 650, "rtx 4070 ti super"),
    ("rtx-4080", "GeForce RTX 4080", "nvidia", 750, 820, "rtx 4080"),
    ("rtx-4080-super", "GeForce RTX 4080 Super", "nvidia", 750, 880, "rtx 4080 super"),
    ("rtx-4090", "GeForce RTX 4090", "nvidia", 850, 1500, "rtx 4090"),
    ("rtx-5070", "GeForce RTX 5070", "nvidia", 650, 520, "rtx 5070"),
    ("rtx-5070-ti", "GeForce RTX 5070 Ti", "nvidia", 750, 720, "rtx 5070 ti"),
    ("rtx-5080", "GeForce RTX 5080", "nvidia", 850, 950, "rtx 5080"),
    ("rtx-5090", "GeForce RTX 5090", "nvidia", 1000, 2300, "rtx 5090"),
    ("rx-6600", "Radeon RX 6600", "amd", 450, 160, "rx 6600"),
    ("rx-6700-xt", "Radeon RX 6700 XT", "amd", 650, 230, "rx 6700 xt"),
    ("rx-6800-xt", "Radeon RX 6800 XT", "amd", 750, 350, "rx 6800 xt"),
    ("rx-7600", "Radeon RX 7600", "amd", 550, 200, "rx 7600"),
    ("rx-7800-xt", "Radeon RX 7800 XT", "amd", 700, 400, "rx 7800 xt"),
    ("rx-7900-xt", "Radeon RX 7900 XT", "amd", 750, 550, "rx 7900 xt"),
    ("rx-7900-xtx", "Radeon RX 7900 XTX", "amd", 800, 750, "rx 7900 xtx"),
]
chips = []
for chip_id, chip_name, vendor, psu_w, price, alias in CHIPS:
    chips.append({"id": chip_id, "name": chip_name, "brand": vendor, "recommended_psu_w": psu_w})
    gpus.append({
        "id": "gpu-" + chip_id, "name": f"{chip_name} (card model not stated)", "brand": vendor, "chip_id": chip_id,
        "length_mm": None, "recommended_psu_w": psu_w, "generic": False, "used_price_usd": price,
        "aliases": spaced(alias),
    })


def card(pid, name, brand, chip_id, length, psu_w, price, aliases):
    gpus.append({
        "id": pid, "name": name, "brand": brand, "chip_id": chip_id, "length_mm": length,
        "recommended_psu_w": psu_w, "generic": False, "used_price_usd": price, "aliases": aliases,
    })


FE = [  # NVIDIA Founders Edition lengths (mm)
    ("rtx-3060-ti", 242, 240), ("rtx-3070", 242, 280), ("rtx-3080", 285, 390), ("rtx-3090", 313, 680),
    ("rtx-4060-ti", 244, 310), ("rtx-4070", 244, 440), ("rtx-4070-super", 244, 510), ("rtx-4080", 304, 840),
    ("rtx-4080-super", 304, 900), ("rtx-4090", 304, 1550), ("rtx-5070", 242, 530), ("rtx-5080", 304, 980),
    ("rtx-5090", 304, 2400),
]
chip_by_id = {row[0]: row for row in CHIPS}
for chip_id, length, price in FE:
    _cid, chip_name, _vendor, psu_w, _p, alias = chip_by_id[chip_id]
    short = alias.split(" ", 1)[1]
    card(f"nvidia-{chip_id}-founders-edition", f"NVIDIA {chip_name} Founders Edition", "nvidia", chip_id, length,
         psu_w, price, spaced(f"{alias} founders edition", f"{alias} founders", f"{alias} fe", f"{short} founders edition",
                              f"{short} fe"))
REFERENCE = [("rx-6700-xt", 267, 240), ("rx-6800-xt", 267, 360), ("rx-7600", 204, 205), ("rx-7800-xt", 267, 410),
             ("rx-7900-xt", 276, 560), ("rx-7900-xtx", 287, 760)]
for chip_id, length, price in REFERENCE:
    _cid, chip_name, _vendor, psu_w, _p, alias = chip_by_id[chip_id]
    card(f"amd-{chip_id}-reference", f"AMD {chip_name} (AMD reference card)", "amd", chip_id, length, psu_w, price,
         spaced(f"{alias} reference", f"{alias} reference edition", f"{alias} made by amd", f"amd reference {alias}"))
card("evga-rtx-3080-ftw3-ultra", "EVGA GeForce RTX 3080 FTW3 Ultra", "evga", "rtx-3080", 300, 750, 400,
     spaced("rtx 3080 ftw3 ultra", "rtx 3080 ftw3", "3080 ftw3 ultra", "3080 ftw3"))
card("msi-rtx-4060-ventus-2x-black-oc", "MSI GeForce RTX 4060 Ventus 2X Black 8G OC", "msi", "rtx-4060", 199, 550, 245,
     spaced("rtx 4060 ventus 2x black", "rtx 4060 ventus 2x", "4060 ventus 2x"))
card("gigabyte-rtx-4070-windforce-12g", "Gigabyte GeForce RTX 4070 Windforce 12G (3 fans)", "gigabyte", "rtx-4070",
     261, 650, 430, spaced("rtx 4070 windforce 12g", "rtx 4070 windforce oc 12g", "4070 windforce 12g",
                           "4070 windforce oc 12g"))
card("asus-rog-strix-rtx-4090-oc", "ASUS ROG Strix GeForce RTX 4090 OC", "asus", "rtx-4090", 358, 1000, 1650,
     spaced("rog strix rtx 4090", "strix rtx 4090", "rtx 4090 strix", "strix 4090"))
card("msi-rtx-4090-gaming-x-trio", "MSI GeForce RTX 4090 Gaming X Trio", "msi", "rtx-4090", 337, 850, 1550,
     spaced("rtx 4090 gaming x trio", "4090 gaming x trio"))
card("sapphire-pulse-rx-7800-xt", "Sapphire Pulse Radeon RX 7800 XT", "sapphire", "rx-7800-xt", 280, 700, 410,
     spaced("pulse rx 7800 xt", "rx 7800 xt pulse", "pulse 7800 xt"))

psus = []


def psu(pid, name, brand, watts, ff, price, aliases, generic=False):
    psus.append({"id": pid, "name": name, "brand": brand, "wattage_w": watts, "psu_form_factor_id": ff,
                 "generic": generic, "used_price_usd": price, "aliases": aliases})


psu("corsair-cv550", "Corsair CV550", "corsair", 550, "atx-psu", 35, ["cv550", "cv 550"])
psu("corsair-cx650m", "Corsair CX650M", "corsair", 650, "atx-psu", 45, ["cx650m", "cx650"])
psu("msi-mag-a650bn", "MSI MAG A650BN", "msi", 650, "atx-psu", 40, ["mag a650bn", "a650bn"])
psu("seasonic-focus-gx-650", "Seasonic Focus GX-650", "seasonic", 650, "atx-psu", 60, ["focus gx-650", "focus gx 650"])
psu("corsair-rm750x", "Corsair RM750x", "corsair", 750, "atx-psu", 70, ["rm750x", "rm750"])
psu("evga-supernova-750-g5", "EVGA SuperNOVA 750 G5", "evga", 750, "atx-psu", 60, ["supernova 750 g5", "750 g5"])
psu("bequiet-pure-power-12-m-750", "be quiet! Pure Power 12 M 750W", "bequiet", 750, "atx-psu", 70,
    ["pure power 12 m 750w", "pure power 12 m 750"])
psu("corsair-rm850x", "Corsair RM850x", "corsair", 850, "atx-psu", 85, ["rm850x", "rm850"])
psu("seasonic-focus-gx-850", "Seasonic Focus GX-850", "seasonic", 850, "atx-psu", 80, ["focus gx-850", "focus gx 850"])
psu("corsair-rm1000x", "Corsair RM1000x", "corsair", 1000, "atx-psu", 110, ["rm1000x", "rm1000"])
psu("corsair-sf750", "Corsair SF750 (SFX)", "corsair", 750, "sfx-psu", 110, ["sf750", "sf 750"])
psu("coolermaster-v850-sfx-gold", "Cooler Master V850 SFX Gold", "coolermaster", 850, "sfx-psu", 100,
    ["v850 sfx gold", "v850 sfx"])
for watts, price in ((450, 20), (500, 25), (550, 30), (600, 35), (650, 40), (700, 45), (750, 50), (800, 55),
                     (850, 60), (1000, 80), (1200, 100)):
    psu(f"generic-psu-{watts}", f"{watts} W ATX power supply (model not stated)", "unbranded", watts, "atx-psu", price,
        [f"{watts}w psu", f"{watts} w psu", f"{watts}w power supply", f"psu {watts}w", f"power supply {watts}w"], True)

cases = []


def case(pid, name, brand, ffs, psu_ffs, gpu_mm, cooler_mm, radiator_mm, price, aliases, keywords=None):
    cases.append({
        "id": pid, "name": name, "brand": brand, "form_factor_ids": ffs, "psu_form_factor_ids": psu_ffs,
        "max_gpu_length_mm": gpu_mm, "max_cooler_height_mm": cooler_mm, "max_radiator_mm": radiator_mm,
        "used_price_usd": price, "aliases": aliases,
    })


case("corsair-4000d-airflow", "Corsair 4000D Airflow", "corsair", ["atx", "matx", "itx"], ["atx-psu"], 360, 170, 360,
     70, ["4000d airflow", "4000d"])
case("nzxt-h5-flow-2022", "NZXT H5 Flow (2022)", "nzxt", ["atx", "matx", "itx"], ["atx-psu"], 365, 165, 280, 60,
     ["h5 flow 2022"])
case("nzxt-h5-flow-2024", "NZXT H5 Flow (2024)", "nzxt", ["atx", "matx", "itx"], ["atx-psu"], 410, 170, None, 80,
     ["h5 flow 2024"])
ambiguous.append({"alias": "h5 flow", "products": ["nzxt-h5-flow-2022", "nzxt-h5-flow-2024"]})
case("fractal-north", "Fractal Design North", "fractal", ["atx", "matx", "itx"], ["atx-psu"], 355, 170, 360, 100,
     ["fractal north", "fractal design north"])
case("lianli-lancool-216", "Lian Li Lancool 216", "lianli", ["atx", "matx", "itx"], ["atx-psu"], 392, 180, 360, 70,
     ["lancool 216"])
case("coolermaster-q300l", "Cooler Master MasterBox Q300L", "coolermaster", ["matx", "itx"], ["atx-psu"], 360, 157,
     240, 35, ["masterbox q300l", "q300l"])
case("coolermaster-nr200p", "Cooler Master MasterBox NR200P", "coolermaster", ["itx"], ["sfx-psu"], 330, 153, 280, 70,
     ["masterbox nr200p", "nr200p"])

coolers = []
ALL_SOCKETS = ["am4", "am5", "lga1700", "lga1851"]


def cooler(pid, name, brand, kind, height, radiator, sockets, price, aliases, kit_sockets=(), stock=False):
    coolers.append({
        "id": pid, "name": name, "brand": brand, "cooler_type": kind, "height_mm": height, "radiator_mm": radiator,
        "sockets": [{"socket_id": s, "mounting_kit": s in kit_sockets} for s in sockets], "stock": stock,
        "used_price_usd": price, "aliases": aliases,
    })


cooler("amd-wraith-stealth", "AMD Wraith Stealth (stock cooler)", "amd", "air", 54, None, ["am4", "am5"], 8,
       ["wraith stealth"], stock=True)
cooler("amd-wraith-prism", "AMD Wraith Prism (stock cooler)", "amd", "air", 93, None, ["am4", "am5"], 15,
       ["wraith prism"], stock=True)
cooler("intel-laminar-rm1", "Intel Laminar RM1 (stock cooler)", "intel", "air", 57, None, ["lga1700", "lga1851"], 8,
       ["laminar rm1", "laminar"], stock=True)
cooler("thermalright-peerless-assassin-120-se", "Thermalright Peerless Assassin 120 SE", "thermalright", "air", 155,
       None, ALL_SOCKETS, 30, ["peerless assassin 120 se", "peerless assassin 120", "peerless assassin"])
cooler("thermalright-phantom-spirit-120-se", "Thermalright Phantom Spirit 120 SE", "thermalright", "air", 154, None,
       ALL_SOCKETS, 30, ["phantom spirit 120 se", "phantom spirit 120", "phantom spirit"])
cooler("deepcool-ak400", "DeepCool AK400", "deepcool", "air", 155, None, ALL_SOCKETS, 25, ["ak400"])
cooler("deepcool-ak620", "DeepCool AK620", "deepcool", "air", 160, None, ALL_SOCKETS, 45, ["ak620"])
cooler("noctua-nh-d15", "Noctua NH-D15", "noctua", "air", 165, None, ALL_SOCKETS, 60, ["nh-d15"],
       kit_sockets=("lga1700", "lga1851"))
cooler("noctua-nh-d15-g2", "Noctua NH-D15 G2", "noctua", "air", 168, None, ALL_SOCKETS, 110, ["nh-d15 g2"])
cooler("noctua-nh-u12s", "Noctua NH-U12S", "noctua", "air", 158, None, ALL_SOCKETS, 45, ["nh-u12s"],
       kit_sockets=("lga1700", "lga1851"))
cooler("bequiet-dark-rock-pro-4", "be quiet! Dark Rock Pro 4", "bequiet", "air", 163, None, ALL_SOCKETS, 55,
       ["dark rock pro 4"], kit_sockets=("lga1700", "lga1851"))
cooler("arctic-freezer-34-esports-duo", "Arctic Freezer 34 eSports DUO", "arctic", "air", 157, None, ALL_SOCKETS, 25,
       ["freezer 34 esports duo", "freezer 34 esports", "freezer 34"], kit_sockets=("lga1700", "lga1851"))
cooler("arctic-liquid-freezer-ii-240", "Arctic Liquid Freezer II 240", "arctic", "aio", None, 240, ALL_SOCKETS, 50,
       ["liquid freezer ii 240"], kit_sockets=("lga1700", "lga1851"))
cooler("arctic-liquid-freezer-iii-360", "Arctic Liquid Freezer III 360", "arctic", "aio", None, 360, ALL_SOCKETS, 80,
       ["liquid freezer iii 360"])
cooler("nzxt-kraken-240-2023", "NZXT Kraken 240 (2023)", "nzxt", "aio", None, 240, ALL_SOCKETS, 80,
       ["kraken 240"])

storage = []


def drive(pid, name, brand, interfaces, capacity, price, aliases, generic=False):
    storage.append({"id": pid, "name": name, "brand": brand, "storage_interface_ids": interfaces,
                    "capacity_gb": capacity, "solid_state": "hard drive" not in name.lower(), "generic": generic,
                    "used_price_usd": price, "aliases": aliases})


drive("samsung-970-evo-plus", "Samsung 970 EVO Plus (NVMe)", "samsung", ["m2-nvme"], None, 50,
      ["samsung 970 evo plus", "970 evo plus"])
drive("samsung-980-pro", "Samsung 980 PRO (NVMe)", "samsung", ["m2-nvme"], None, 65, ["samsung 980 pro", "980 pro"])
drive("wd-black-sn770", "WD Black SN770 (NVMe)", "wd", ["m2-nvme"], None, 50, ["sn770"])
drive("wd-black-sn850x", "WD Black SN850X (NVMe)", "wd", ["m2-nvme"], None, 70, ["sn850x"])
drive("crucial-p3-plus", "Crucial P3 Plus (NVMe)", "crucial", ["m2-nvme"], None, 45, ["p3 plus", "crucial p3 plus"])
drive("kingston-nv2", "Kingston NV2 (NVMe)", "kingston", ["m2-nvme"], None, 40, ["nv2", "kingston nv2"])
drive("samsung-870-evo", "Samsung 870 EVO (SATA SSD)", "samsung", ["sata"], None, 55, ["samsung 870 evo", "870 evo"])
drive("crucial-mx500", "Crucial MX500 (SATA SSD)", "crucial", ["sata"], None, 45, ["mx500"])
drive("generic-nvme-ssd", "NVMe SSD (model not stated)", "unbranded", ["m2-nvme"], None, 40,
      ["nvme ssd", "m.2 ssd", "m2 ssd", "nvme drive", "m.2 nvme", "nvme"], True)
drive("generic-sata-ssd", "SATA SSD (model not stated)", "unbranded", ["sata"], None, 35,
      ["sata ssd", "2.5 ssd", "2.5 inch ssd"], True)
drive("generic-ssd", "SSD (NVMe or SATA, not stated)", "unbranded", ["m2-nvme", "sata"], None, 35, ["ssd"], True)
drive("generic-hdd", "Hard drive (model not stated)", "unbranded", ["sata"], None, 25,
      ["hdd", "hard drive", "hard disk"], True)


# ---------------------------------------------------------------- second pass: the most common used parts
# Added 2026-11-29. Same rules: verified numbers only; a fact the catalog cannot back stays null and is asked.

brands += [
    ("teamgroup", "TeamGroup", ["teamgroup", "team group", "t-force"]),
    ("thermaltake", "Thermaltake", ["thermaltake"]),
    ("skhynix", "SK hynix", ["sk hynix", "hynix"]),
    ("seagate", "Seagate", ["seagate"]),
]
sockets.append(("lga1200", "Intel LGA1200", ["lga1200", "lga 1200"]))
generations += [
    ("zen-plus", "Ryzen 2000 (Zen+)"),
    ("zen4-apu", "Ryzen 8000G (Zen 4 with graphics)"),
    ("comet-lake", "Intel Core 10th gen (Comet Lake)"),
    ("rocket-lake", "Intel Core 11th gen (Rocket Lake)"),
]
_support = {row[0]: row[3] for row in chipsets}
# Ryzen 2000 runs on 400- and X570 boards, never on B550 or A520 (AMD's B550/A520 support lists).
_support["b450"]["zen-plus"] = False
_support["x570"]["zen-plus"] = False
# Ryzen 8000G launched in January 2024, after B650/X670E; X870 and B850 boards ship with support.
for _chipset in ("b650", "b650e", "x670e"):
    _support[_chipset]["zen4-apu"] = True
for _chipset in ("x870", "b850"):
    _support[_chipset]["zen4-apu"] = False
chipsets += [
    ("a520", "AMD A520", "am4", {"zen2": False, "zen3": True}),
    ("h610", "Intel H610", "lga1700", {"alder-lake": False, "raptor-lake": True, "raptor-lake-refresh": True}),
    # Intel: B460 and H410 never run 11th gen; H470 and Z490 need a BIOS update for it.
    ("h410", "Intel H410", "lga1200", {"comet-lake": False}),
    ("b460", "Intel B460", "lga1200", {"comet-lake": False}),
    ("h470", "Intel H470", "lga1200", {"comet-lake": False, "rocket-lake": True}),
    ("z490", "Intel Z490", "lga1200", {"comet-lake": False, "rocket-lake": True}),
    ("h510", "Intel H510", "lga1200", {"comet-lake": False, "rocket-lake": False}),
    ("b560", "Intel B560", "lga1200", {"comet-lake": False, "rocket-lake": False}),
    ("z590", "Intel Z590", "lga1200", {"comet-lake": False, "rocket-lake": False}),
]

ryzen("2600", 5, "zen-plus", "am4", False, "amd-wraith-stealth", 65, 45)
ryzen("2700X", 7, "zen-plus", "am4", False, "amd-wraith-prism", 105, 70)
ryzen("3600X", 5, "zen2", "am4", False, "amd-wraith-spire", 95, 65)
ryzen("3900X", 9, "zen2", "am4", False, "amd-wraith-prism", 105, 150)
ryzen("5500", 5, "zen3", "am4", False, "amd-wraith-stealth", 65, 70)
ryzen("5600G", 5, "zen3", "am4", True, "amd-wraith-stealth", 65, 95)
ryzen("5700G", 7, "zen3", "am4", True, "amd-wraith-stealth", 65, 125)
ryzen("7700", 7, "zen4", "am5", True, "amd-wraith-prism", 65, 200)
ryzen("7900", 9, "zen4", "am5", True, "amd-wraith-prism", 65, 260)
ryzen("7900X", 9, "zen4", "am5", True, None, 170, 280)
ryzen("7950X3D", 9, "zen4-x3d", "am5", True, None, 120, 480)
ryzen("9900X", 9, "zen5", "am5", True, None, 120, 360)
ryzen("8600G", 5, "zen4-apu", "am5", True, "amd-wraith-stealth", 65, 170)
ryzen("8700G", 7, "zen4-apu", "am5", True, "amd-wraith-spire", 65, 240)
core("12600KF", 5, "alder-lake", False, None, 125, 125)
core("12700F", 7, "alder-lake", False, "intel-laminar-rm1", 65, 160)
core("12900K", 9, "alder-lake", True, None, 125, 260)
core("13100F", 3, "raptor-lake", False, "intel-laminar-rm1", 58, 75)
core("13400", 5, "raptor-lake", True, "intel-laminar-rm1", 65, 140)
core("13600KF", 5, "raptor-lake", False, None, 125, 185)
core("13700KF", 7, "raptor-lake", False, None, 125, 245)
core("14400", 5, "raptor-lake-refresh", True, "intel-laminar-rm1", 65, 160)
core("14600KF", 5, "raptor-lake-refresh", False, None, 125, 210)
core("14700KF", 7, "raptor-lake-refresh", False, None, 125, 285)
core("14900KF", 9, "raptor-lake-refresh", False, None, 125, 380)


def core_lga1200(model, tier, gen, igpu, stock, tdp, price):
    lower = model.lower()
    cpu("intel-core-i" + str(tier) + "-" + lower, f"Intel Core i{tier}-{model}", "intel", "lga1200", gen, igpu, stock,
        tdp, price, [f"core i{tier} {lower}", f"i{tier} {lower}", f"intel {lower}"]
        + ([lower] if any(ch.isalpha() for ch in lower) else []))


core_lga1200("10100F", 3, "comet-lake", False, "intel-stock-lga1200", 65, 50)
core_lga1200("10400", 5, "comet-lake", True, "intel-stock-lga1200", 65, 75)
core_lga1200("10400F", 5, "comet-lake", False, "intel-stock-lga1200", 65, 60)
core_lga1200("10600K", 5, "comet-lake", True, None, 125, 90)
core_lga1200("10700", 7, "comet-lake", True, "intel-stock-lga1200", 65, 120)
core_lga1200("10700K", 7, "comet-lake", True, None, 125, 140)
core_lga1200("10900K", 9, "comet-lake", True, None, 125, 210)
core_lga1200("11400", 5, "rocket-lake", True, "intel-stock-lga1200", 65, 90)
core_lga1200("11400F", 5, "rocket-lake", False, "intel-stock-lga1200", 65, 75)
core_lga1200("11600K", 5, "rocket-lake", True, None, 125, 110)
core_lga1200("11700K", 7, "rocket-lake", True, None, 125, 150)
core_lga1200("11900K", 9, "rocket-lake", True, None, 125, 190)

board("msi-b450-gaming-plus-max", "MSI B450 Gaming Plus Max", "msi", "am4", "b450", "atx", "ddr4", 4, 65,
      ["b450 gaming plus max"], bios_ready=("zen2",))
board("msi-b450m-pro-vdh-max", "MSI B450M PRO-VDH MAX", "msi", "am4", "b450", "matx", "ddr4", 4, 55,
      ["b450m pro-vdh max", "b450m pro vdh max"], bios_ready=("zen2",))
board("gigabyte-b450m-ds3h", "Gigabyte B450M DS3H", "gigabyte", "am4", "b450", "matx", "ddr4", 4, 50, ["b450m ds3h"])
board("asus-prime-b450m-a", "ASUS Prime B450M-A", "asus", "am4", "b450", "matx", "ddr4", 4, 50,
      ["prime b450m-a", "prime b450m a"])
board("gigabyte-b550m-ds3h", "Gigabyte B550M DS3H", "gigabyte", "am4", "b550", "matx", "ddr4", 4, 65, ["b550m ds3h"])
board("asus-tuf-gaming-b550m-plus", "ASUS TUF Gaming B550M-Plus", "asus", "am4", "b550", "matx", "ddr4", 4, 85,
      ["tuf gaming b550m-plus", "tuf b550m-plus", "tuf gaming b550m plus", "tuf b550m plus"])
board("msi-mag-b550m-mortar", "MSI MAG B550M Mortar", "msi", "am4", "b550", "matx", "ddr4", 4, 85,
      ["mag b550m mortar", "b550m mortar"])
board("asus-prime-b550m-a", "ASUS Prime B550M-A", "asus", "am4", "b550", "matx", "ddr4", 4, 65,
      ["prime b550m-a", "prime b550m a"])
board("msi-a520m-a-pro", "MSI A520M-A PRO", "msi", "am4", "a520", "matx", "ddr4", 2, 45, ["a520m-a pro", "a520m a pro"])
board("gigabyte-a520m-s2h", "Gigabyte A520M S2H", "gigabyte", "am4", "a520", "matx", "ddr4", 2, 45, ["a520m s2h"])
board("msi-pro-b650m-a-wifi", "MSI PRO B650M-A WIFI", "msi", "am5", "b650", "matx", "ddr5", 4, 110,
      ["pro b650m-a wifi", "b650m-a wifi", "pro b650m-a"])
board("gigabyte-b650m-ds3h", "Gigabyte B650M DS3H", "gigabyte", "am5", "b650", "matx", "ddr5", 4, 100, ["b650m ds3h"])
board("asus-tuf-gaming-b650m-plus-wifi", "ASUS TUF Gaming B650M-Plus WIFI", "asus", "am5", "b650", "matx", "ddr5", 4,
      125, ["tuf gaming b650m-plus", "tuf b650m-plus", "tuf gaming b650m plus", "tuf b650m plus"])
board("gigabyte-b650-gaming-x-ax", "Gigabyte B650 Gaming X AX", "gigabyte", "am5", "b650", "atx", "ddr5", 4, 125,
      ["b650 gaming x ax"])
board("msi-mag-b650-tomahawk-wifi", "MSI MAG B650 Tomahawk WIFI", "msi", "am5", "b650", "atx", "ddr5", 4, 150,
      ["mag b650 tomahawk", "b650 tomahawk"])
board("asrock-b650m-hdv-m2", "ASRock B650M-HDV/M.2", "asrock", "am5", "b650", "matx", "ddr5", 2, 85,
      ["b650m-hdv/m.2", "b650m-hdv m.2", "b650m-hdv"])
board("msi-pro-h610m-e-ddr4", "MSI PRO H610M-E DDR4", "msi", "lga1700", "h610", "matx", "ddr4", 2, 60,
      ["pro h610m-e ddr4", "h610m-e ddr4", "pro h610m-e d4", "h610m-e d4"])
board("asus-prime-b660m-a-d4", "ASUS Prime B660M-A D4", "asus", "lga1700", "b660", "matx", "ddr4", 4, 80,
      ["prime b660m-a d4", "prime b660m-a ddr4", "prime b660m-a wifi d4"])
board("gigabyte-b760m-ds3h", "Gigabyte B760M DS3H", "gigabyte", "lga1700", "b760", "matx", "ddr5", 4, 95,
      ["b760m ds3h ddr5", "b760m ds3h d5"])
board("gigabyte-b760m-ds3h-ddr4", "Gigabyte B760M DS3H DDR4", "gigabyte", "lga1700", "b760", "matx", "ddr4", 4, 85,
      ["b760m ds3h ddr4", "b760m ds3h d4"])
ambiguous.append({"alias": "b760m ds3h", "products": ["gigabyte-b760m-ds3h", "gigabyte-b760m-ds3h-ddr4"]})
board("msi-mag-b460m-mortar", "MSI MAG B460M Mortar", "msi", "lga1200", "b460", "matx", "ddr4", 4, 60,
      ["mag b460m mortar", "b460m mortar"])
board("asus-prime-b460m-a", "ASUS Prime B460M-A", "asus", "lga1200", "b460", "matx", "ddr4", 4, 50,
      ["prime b460m-a", "prime b460m a"])
board("msi-z490-a-pro", "MSI Z490-A PRO", "msi", "lga1200", "z490", "atx", "ddr4", 4, 80, ["z490-a pro", "z490 a pro"])
board("asus-tuf-gaming-z490-plus", "ASUS TUF Gaming Z490-Plus", "asus", "lga1200", "z490", "atx", "ddr4", 4, 90,
      ["tuf gaming z490-plus", "tuf z490-plus", "tuf gaming z490 plus", "tuf z490 plus"])
board("msi-mag-b560-tomahawk-wifi", "MSI MAG B560 Tomahawk WIFI", "msi", "lga1200", "b560", "atx", "ddr4", 4, 85,
      ["mag b560 tomahawk", "b560 tomahawk"])
board("msi-mag-b560m-mortar", "MSI MAG B560M Mortar", "msi", "lga1200", "b560", "matx", "ddr4", 4, 75,
      ["mag b560m mortar", "b560m mortar"])
board("gigabyte-b560m-ds3h", "Gigabyte B560M DS3H", "gigabyte", "lga1200", "b560", "matx", "ddr4", 4, 60, ["b560m ds3h"])
board("asus-prime-h510m-e", "ASUS Prime H510M-E", "asus", "lga1200", "h510", "matx", "ddr4", 2, 45,
      ["prime h510m-e", "prime h510m e"])
board("msi-mag-z590-tomahawk-wifi", "MSI MAG Z590 Tomahawk WIFI", "msi", "lga1200", "z590", "atx", "ddr4", 4, 110,
      ["mag z590 tomahawk", "z590 tomahawk"])

ram("corsair-vengeance-rgb-pro-16gb-ddr4-3200", "Corsair Vengeance RGB Pro 16GB (2x8GB) DDR4-3200", "corsair", "ddr4", 16,
    2, 3200, 35, ["vengeance rgb pro 16gb", "vengeance rgb pro 2x8gb"])
ram("corsair-vengeance-rgb-pro-32gb-ddr4-3600", "Corsair Vengeance RGB Pro 32GB (2x16GB) DDR4-3600", "corsair", "ddr4",
    32, 2, 3600, 60, ["vengeance rgb pro 32gb", "vengeance rgb pro 2x16gb"])
ram("gskill-trident-z-rgb-16gb-ddr4-3200", "G.Skill Trident Z RGB 16GB (2x8GB) DDR4-3200", "gskill", "ddr4", 16, 2,
    3200, 38, ["trident z rgb 16gb", "trident z rgb 2x8gb"])
ram("teamgroup-t-force-vulcan-z-16gb-ddr4-3200", "TeamGroup T-Force Vulcan Z 16GB (2x8GB) DDR4-3200", "teamgroup",
    "ddr4", 16, 2, 3200, 28, ["vulcan z 16gb", "vulcan z 2x8gb"])
ram("corsair-vengeance-rgb-32gb-ddr5-6000", "Corsair Vengeance RGB 32GB (2x16GB) DDR5-6000", "corsair", "ddr5", 32, 2,
    6000, 90, ["vengeance rgb 32gb ddr5", "vengeance rgb ddr5 32gb", "vengeance rgb 2x16gb ddr5"])

# Chips: NVIDIA "required system power"; AMD recommended supply; Intel Arc 600 W (Intel's figure for these cards).
NEW_CHIPS = [
    ("gtx-1660-super", "GeForce GTX 1660 Super", "nvidia", 450, 120, "gtx 1660 super"),
    ("gtx-1660-ti", "GeForce GTX 1660 Ti", "nvidia", 450, 125, "gtx 1660 ti"),
    ("gtx-1070", "GeForce GTX 1070", "nvidia", 500, 100, "gtx 1070"),
    ("gtx-1080", "GeForce GTX 1080", "nvidia", 500, 130, "gtx 1080"),
    ("gtx-1080-ti", "GeForce GTX 1080 Ti", "nvidia", 600, 180, "gtx 1080 ti"),
    ("rtx-2060", "GeForce RTX 2060", "nvidia", 500, 140, "rtx 2060"),
    ("rtx-2060-super", "GeForce RTX 2060 Super", "nvidia", 550, 160, "rtx 2060 super"),
    ("rtx-2070", "GeForce RTX 2070", "nvidia", 550, 170, "rtx 2070"),
    ("rtx-2070-super", "GeForce RTX 2070 Super", "nvidia", 650, 200, "rtx 2070 super"),
    ("rtx-2080", "GeForce RTX 2080", "nvidia", 650, 220, "rtx 2080"),
    ("rtx-2080-super", "GeForce RTX 2080 Super", "nvidia", 650, 240, "rtx 2080 super"),
    ("rtx-2080-ti", "GeForce RTX 2080 Ti", "nvidia", 650, 300, "rtx 2080 ti"),
    ("rtx-3050", "GeForce RTX 3050", "nvidia", 550, 150, "rtx 3050"),
    ("rtx-3070-ti", "GeForce RTX 3070 Ti", "nvidia", 750, 310, "rtx 3070 ti"),
    ("rtx-3080-ti", "GeForce RTX 3080 Ti", "nvidia", 750, 480, "rtx 3080 ti"),
    ("rtx-3090-ti", "GeForce RTX 3090 Ti", "nvidia", 850, 780, "rtx 3090 ti"),
    ("rx-6600-xt", "Radeon RX 6600 XT", "amd", 500, 180, "rx 6600 xt"),
    ("rx-6650-xt", "Radeon RX 6650 XT", "amd", 500, 190, "rx 6650 xt"),
    ("rx-6750-xt", "Radeon RX 6750 XT", "amd", 650, 260, "rx 6750 xt"),
    ("rx-6800", "Radeon RX 6800", "amd", 650, 300, "rx 6800"),
    ("rx-6900-xt", "Radeon RX 6900 XT", "amd", 850, 400, "rx 6900 xt"),
    ("rx-6950-xt", "Radeon RX 6950 XT", "amd", 850, 450, "rx 6950 xt"),
    ("rx-7700-xt", "Radeon RX 7700 XT", "amd", 700, 330, "rx 7700 xt"),
    ("rx-7900-gre", "Radeon RX 7900 GRE", "amd", 700, 450, "rx 7900 gre"),
    ("rx-9070", "Radeon RX 9070", "amd", 650, 520, "rx 9070"),
    ("rx-9070-xt", "Radeon RX 9070 XT", "amd", 750, 620, "rx 9070 xt"),
    ("arc-a750", "Arc A750", "intel", 600, 150, "arc a750"),
    ("arc-a770", "Arc A770", "intel", 600, 200, "arc a770"),
    ("arc-b580", "Arc B580", "intel", 600, 230, "arc b580"),
]
for chip_id, chip_name, vendor, psu_w, price, alias in NEW_CHIPS:
    chips.append({"id": chip_id, "name": chip_name, "brand": vendor, "recommended_psu_w": psu_w})
    chip_by_id[chip_id] = (chip_id, chip_name, vendor, psu_w, price, alias)
    extra = ["intel " + alias] if vendor == "intel" else []
    gpus.append({
        "id": "gpu-" + chip_id, "name": f"{chip_name} (card model not stated)", "brand": vendor, "chip_id": chip_id,
        "length_mm": None, "recommended_psu_w": psu_w, "generic": False, "used_price_usd": price,
        "aliases": spaced(alias, *extra),
    })
# Founders Edition lengths: 10-series and RTX 2080/2080 Ti 267 mm, RTX 2060/2070 229 mm; 30-series Ti as listed.
for chip_id, length, price in (("gtx-1070", 267, 105), ("gtx-1080", 267, 135), ("gtx-1080-ti", 267, 185),
                               ("rtx-2060", 229, 145), ("rtx-2070", 229, 175), ("rtx-2080", 267, 225),
                               ("rtx-2080-ti", 267, 310), ("rtx-3070-ti", 270, 320), ("rtx-3080-ti", 285, 490),
                               ("rtx-3090-ti", 313, 790)):
    _cid, chip_name, _vendor, psu_w, _p, alias = chip_by_id[chip_id]
    short = alias.split(" ", 1)[1]
    card(f"nvidia-{chip_id}-founders-edition", f"NVIDIA {chip_name} Founders Edition", "nvidia", chip_id, length,
         psu_w, price, spaced(f"{alias} founders edition", f"{alias} founders", f"{alias} fe", f"{short} founders edition",
                              f"{short} fe"))
for chip_id, length, price in (("rx-6800", 267, 310), ("rx-6900-xt", 267, 410)):
    _cid, chip_name, _vendor, psu_w, _p, alias = chip_by_id[chip_id]
    card(f"amd-{chip_id}-reference", f"AMD {chip_name} (AMD reference card)", "amd", chip_id, length, psu_w, price,
         spaced(f"{alias} reference", f"{alias} reference edition", f"{alias} made by amd", f"amd reference {alias}"))

psu("corsair-cx550m", "Corsair CX550M", "corsair", 550, "atx-psu", 40, ["cx550m", "cx550"])
psu("corsair-rm650x", "Corsair RM650x", "corsair", 650, "atx-psu", 65, ["rm650x", "rm650"])
psu("corsair-rm750e", "Corsair RM750e", "corsair", 750, "atx-psu", 65, ["rm750e"])
psu("corsair-rm850e", "Corsair RM850e", "corsair", 850, "atx-psu", 80, ["rm850e"])
psu("evga-600-br", "EVGA 600 BR", "evga", 600, "atx-psu", 30, ["evga 600 br", "600 br"])
psu("evga-650-bq", "EVGA 650 BQ", "evga", 650, "atx-psu", 40, ["evga 650 bq", "650 bq"])
psu("thermaltake-toughpower-gf1-750", "Thermaltake Toughpower GF1 750W", "thermaltake", 750, "atx-psu", 65,
    ["toughpower gf1 750w", "toughpower gf1 750"])
psu("msi-mag-a750gl", "MSI MAG A750GL", "msi", 750, "atx-psu", 60, ["mag a750gl", "a750gl"])

case("nzxt-h510", "NZXT H510", "nzxt", ["atx", "matx", "itx"], ["atx-psu"], 381, 165, None, 45,
     ["nzxt h510", "h510 elite", "h510i"])
case("nzxt-h7-flow-2022", "NZXT H7 Flow (2022)", "nzxt", ["atx", "matx", "itx"], ["atx-psu"], 400, 185, None, 75,
     ["h7 flow 2022"])
case("nzxt-h7-flow-2024", "NZXT H7 Flow (2024)", "nzxt", ["atx", "matx", "itx"], ["atx-psu"], 410, 185, None, 95,
     ["h7 flow 2024"])
ambiguous.append({"alias": "h7 flow", "products": ["nzxt-h7-flow-2022", "nzxt-h7-flow-2024"]})
case("corsair-5000d-airflow", "Corsair 5000D Airflow", "corsair", ["atx", "matx", "itx"], ["atx-psu"], 420, 170, 360,
     100, ["5000d airflow", "5000d"])
case("lianli-o11-dynamic-evo", "Lian Li O11 Dynamic EVO", "lianli", ["atx", "matx", "itx"], ["atx-psu"], 422, 167,
     360, 110, ["o11 dynamic evo", "o11d evo", "o11 evo"])
case("lianli-lancool-ii-mesh", "Lian Li Lancool II Mesh", "lianli", ["atx", "matx", "itx"], ["atx-psu"], 384, 176,
     360, 70, ["lancool ii mesh", "lancool 2 mesh"])
case("fractal-meshify-c", "Fractal Design Meshify C", "fractal", ["atx", "matx", "itx"], ["atx-psu"], 315, 170, None,
     55, ["meshify c"])
case("fractal-meshify-2", "Fractal Design Meshify 2", "fractal", ["atx", "matx", "itx"], ["atx-psu"], 445, 185, 360,
     110, ["meshify 2"])
case("fractal-pop-air", "Fractal Design Pop Air", "fractal", ["atx", "matx", "itx"], ["atx-psu"], 405, 170, None, 60,
     ["pop air"])
case("hyte-y60", "HYTE Y60", "hyte", ["atx", "matx", "itx"], ["atx-psu"], 375, 160, None, 120, ["hyte y60"])
case("coolermaster-nr200", "Cooler Master MasterBox NR200", "coolermaster", ["itx"], ["sfx-psu"], 330, 155, 280, 60,
     ["masterbox nr200", "nr200"])
brands.append(("hyte", "HYTE", ["hyte"]))

# Every current tower and AIO also mounts on LGA1200, the 115x hole pattern. Newer Arctic and Noctua G2 models
# ship without those brackets and need a separate kit.
_extra_sockets = {
    "thermalright-peerless-assassin-120-se": False, "thermalright-phantom-spirit-120-se": False,
    "deepcool-ak400": False, "deepcool-ak620": False, "noctua-nh-d15": False, "noctua-nh-u12s": False,
    "bequiet-dark-rock-pro-4": False, "arctic-freezer-34-esports-duo": False, "arctic-liquid-freezer-ii-240": False,
    "nzxt-kraken-240-2023": False, "noctua-nh-d15-g2": True, "arctic-liquid-freezer-iii-360": True,
}
for row in coolers:
    if row["id"] in _extra_sockets:
        row["sockets"].append({"socket_id": "lga1200", "mounting_kit": _extra_sockets[row["id"]]})
OLD_INTEL = ["am4", "am5", "lga1200", "lga1700", "lga1851"]
cooler("amd-wraith-spire", "AMD Wraith Spire (stock cooler)", "amd", "air", 71, None, ["am4", "am5"], 10,
       ["wraith spire"], stock=True)
cooler("intel-stock-lga1200", "Intel stock cooler (LGA1200)", "intel", "air", 47, None, ["lga1200"], 6,
       ["intel stock cooler lga1200"], stock=True)
cooler("coolermaster-hyper-212", "Cooler Master Hyper 212 (EVO / Black Edition)", "coolermaster", "air", 159, None,
       OLD_INTEL, 25, ["hyper 212 evo", "hyper 212 black edition", "hyper 212 black", "hyper 212"],
       kit_sockets=("am5", "lga1700", "lga1851"))
cooler("coolermaster-hyper-212-evo-v2", "Cooler Master Hyper 212 EVO V2", "coolermaster", "air", 154, None, OLD_INTEL,
       28, ["hyper 212 evo v2"], kit_sockets=("am5",))
cooler("arctic-freezer-36", "Arctic Freezer 36", "arctic", "air", 159, None, OLD_INTEL, 30, ["freezer 36"],
       kit_sockets=("lga1200",))
cooler("noctua-nh-u12a", "Noctua NH-U12A", "noctua", "air", 158, None, OLD_INTEL, 70, ["nh-u12a"],
       kit_sockets=("lga1700", "lga1851"))
cooler("deepcool-ag400", "DeepCool AG400", "deepcool", "air", 150, None, OLD_INTEL, 20, ["ag400"])
cooler("corsair-icue-h100i-elite", "Corsair iCUE H100i Elite (240 mm)", "corsair", "aio", None, 240, OLD_INTEL, 70,
       ["h100i elite", "h100i rgb elite", "h100i"], kit_sockets=("lga1700", "lga1851"))
cooler("corsair-icue-h150i-elite", "Corsair iCUE H150i Elite (360 mm)", "corsair", "aio", None, 360, OLD_INTEL, 100,
       ["h150i elite", "h150i elite capellix", "h150i"], kit_sockets=("lga1700", "lga1851"))
cooler("nzxt-kraken-x53", "NZXT Kraken X53 (240 mm)", "nzxt", "aio", None, 240, OLD_INTEL, 60, ["kraken x53"],
       kit_sockets=("lga1700", "lga1851"))
cooler("nzxt-kraken-x63", "NZXT Kraken X63 (280 mm)", "nzxt", "aio", None, 280, OLD_INTEL, 70, ["kraken x63"],
       kit_sockets=("lga1700", "lga1851"))

drive("samsung-990-pro", "Samsung 990 PRO (NVMe)", "samsung", ["m2-nvme"], None, 80, ["samsung 990 pro", "990 pro"])
drive("samsung-980", "Samsung 980 (NVMe)", "samsung", ["m2-nvme"], None, 45, ["samsung 980"])
drive("wd-blue-sn580", "WD Blue SN580 (NVMe)", "wd", ["m2-nvme"], None, 45, ["sn580"])
drive("crucial-t500", "Crucial T500 (NVMe)", "crucial", ["m2-nvme"], None, 60, ["crucial t500", "t500"])
drive("skhynix-platinum-p41", "SK hynix Platinum P41 (NVMe)", "skhynix", ["m2-nvme"], None, 65,
      ["platinum p41", "hynix p41"])
drive("kingston-kc3000", "Kingston KC3000 (NVMe)", "kingston", ["m2-nvme"], None, 60, ["kc3000"])
drive("seagate-barracuda", "Seagate BarraCuda hard drive", "seagate", ["sata"], None, 40, ["seagate barracuda", "barracuda"])
drive("wd-blue-hdd", "WD Blue hard drive", "wd", ["sata"], None, 25, ["wd blue hdd", "wd blue hard drive"])

# ---------------------------------------------------------------- third pass: parts named in real 2026 listings
# Added 2026-11-30 from tests/fixtures/real_listings_2026.json. A board's BIOS readiness stays empty unless its
# name says it (MSI "MAX" B450 boards run Ryzen 3000), so KITWISE asks about the BIOS instead of assuming it.

ryzen("5600X3D", 5, "zen3", "am4", False, None, 105, 240)
ryzen("5700X3D", 7, "zen3", "am4", False, None, 105, 280)
board("msi-b450-a-pro", "MSI B450-A PRO", "msi", "am4", "b450", "atx", "ddr4", 4, 70, ["b450-a pro"])
board("msi-b450-a-pro-max", "MSI B450-A PRO MAX", "msi", "am4", "b450", "atx", "ddr4", 4, 75, ["b450-a pro max"],
      bios_ready=("zen2",))
board("msi-mag-b550-tomahawk-max-wifi", "MSI MAG B550 Tomahawk MAX WIFI", "msi", "am4", "b550", "atx", "ddr4", 4, 120,
      ["mag b550 tomahawk max wifi", "b550 tomahawk max wifi", "mag b550 tomahawk max", "b550 tomahawk max"])
# The original B550-F Gaming, its Wi-Fi version and the 2021 "Wi-Fi II" share socket, size, memory and slots.
board("asus-rog-strix-b550-f-gaming", "ASUS ROG Strix B550-F Gaming (Wi-Fi or Wi-Fi II)", "asus", "am4", "b550", "atx",
      "ddr4", 4, 130, ["rog strix b550-f gaming wifi ii", "rog strix b550-f gaming wifi", "rog strix b550-f gaming",
                       "strix b550-f gaming", "strix b550-f", "b550-f gaming"])
board("asrock-x570-phantom-gaming-4", "ASRock X570 Phantom Gaming 4", "asrock", "am4", "x570", "atx", "ddr4", 4, 100,
      ["x570 phantom gaming 4", "x570 asrock phantom gaming 4"])
board("asus-tuf-gaming-b650-e-wifi", "ASUS TUF Gaming B650-E WIFI", "asus", "am5", "b650", "atx", "ddr5", 4, 160,
      ["tuf gaming b650-e wifi", "tuf gaming b650-e", "tuf b650-e"])

# Release years, so a graphics card suggested for a processor comes from the same era (spec §8.3).
CHIP_YEARS = {
    "gtx-1070": 2016, "gtx-1080": 2016, "gtx-1080-ti": 2017,
    "rtx-2070": 2018, "rtx-2080": 2018, "rtx-2080-ti": 2018, "rtx-2060": 2019, "rtx-2060-super": 2019,
    "rtx-2070-super": 2019, "rtx-2080-super": 2019, "gtx-1660-ti": 2019, "gtx-1660-super": 2019,
    "rtx-3060-ti": 2020, "rtx-3070": 2020, "rtx-3080": 2020, "rtx-3090": 2020, "rtx-3060": 2021, "rtx-3070-ti": 2021,
    "rtx-3080-ti": 2021, "rtx-3050": 2022, "rtx-3090-ti": 2022,
    "rtx-4080": 2022, "rtx-4090": 2022, "rtx-4060": 2023, "rtx-4060-ti": 2023, "rtx-4070": 2023, "rtx-4070-ti": 2023,
    "rtx-4070-super": 2024, "rtx-4070-ti-super": 2024, "rtx-4080-super": 2024,
    "rtx-5070": 2025, "rtx-5070-ti": 2025, "rtx-5080": 2025, "rtx-5090": 2025,
    "rx-6800": 2020, "rx-6800-xt": 2020, "rx-6900-xt": 2020, "rx-6600": 2021, "rx-6600-xt": 2021, "rx-6700-xt": 2021,
    "rx-6650-xt": 2022, "rx-6750-xt": 2022, "rx-6950-xt": 2022, "rx-7900-xt": 2022, "rx-7900-xtx": 2022,
    "rx-7600": 2023, "rx-7700-xt": 2023, "rx-7800-xt": 2023, "rx-7900-gre": 2023, "rx-9070": 2025, "rx-9070-xt": 2025,
    "arc-a750": 2022, "arc-a770": 2022, "arc-b580": 2024,
}
GENERATION_YEARS = {
    "zen-plus": 2018, "zen2": 2019, "zen3": 2020, "zen4": 2022, "zen4-x3d": 2023, "zen4-apu": 2024, "zen5": 2024,
    "zen5-x3d": 2024, "comet-lake": 2020, "rocket-lake": 2021, "alder-lake": 2021, "raptor-lake": 2022,
    "raptor-lake-refresh": 2023, "arrow-lake": 2024,
}
for _chip in chips:
    _chip["release_year"] = CHIP_YEARS[_chip["id"]]


# Sellers drop the brand prefix: "3060ti", "4070s", "4070 ti super", "6700xt". NVIDIA numbers never collide with a
# Ryzen number, so the bare form is safe; an AMD number is bare only with its XT/XTX/GRE suffix ("7600" is also a Ryzen).
def bare_forms(alias: str, vendor: str) -> list[str]:
    tail = alias.split(" ", 1)[1]
    if vendor == "amd" and not tail.endswith((" xt", " xtx", " gre")):
        return []
    if vendor not in ("nvidia", "amd"):
        return []
    forms = [tail, tail.replace(" ti", "ti").replace(" xt", "xt").replace(" gre", "gre")]
    if tail.endswith(" super"):
        base = tail[: -len(" super")]
        forms += [base + "s", base.replace(" ti", "ti") + " super", alias.split(" ", 1)[0] + " " + base + "s"]
    return [form for index, form in enumerate(forms) if form not in forms[:index]]


for gpu_row in gpus:
    if gpu_row["id"].startswith("gpu-"):
        _cid, _name, _vendor, _psu, _price, _alias = chip_by_id[gpu_row["chip_id"]]
        gpu_row["aliases"] += [form for form in bare_forms(_alias, _vendor) if form not in gpu_row["aliases"]]
    elif gpu_row["id"].endswith("-founders-edition"):
        _cid, _name, _vendor, _psu, _price, _alias = chip_by_id[gpu_row["chip_id"]]
        for form in bare_forms(_alias, _vendor):
            for extra in (form + " fe", form + " founders edition"):
                if extra not in gpu_row["aliases"]:
                    gpu_row["aliases"].append(extra)

for _group, _rows in (("cpus", cpus), ("motherboards", boards), ("memory", memory), ("gpus", gpus), ("psus", psus),
                      ("cases", cases), ("coolers", coolers), ("storage", storage)):
    _rows[:] = [apply(_row, price_for(_row, _group)) for _row in _rows]

catalog = {
    "brands": [{"id": i, "name": n, "keywords": k} for i, n, k in brands],
    "sockets": [{"id": i, "name": n, "keywords": k} for i, n, k in sockets],
    "cpu_generations": [{"id": i, "name": n, "release_year": GENERATION_YEARS[i]} for i, n in generations],
    "chipsets": [{"id": i, "name": n, "socket_id": s} for i, n, s, _support in chipsets],
    "chipset_support": [
        {"chipset_id": i, "generation_id": g, "bios_update": needs}
        for i, _n, _s, support in chipsets for g, needs in support.items()
    ],
    "memory_types": [{"id": i, "name": n} for i, n in memory_types],
    "form_factors": [{"id": i, "name": n} for i, n in form_factors],
    "psu_form_factors": [{"id": i, "name": n} for i, n in psu_form_factors],
    "storage_interfaces": [{"id": i, "name": n} for i, n in storage_interfaces],
    "gpu_chips": chips,
    "cpus": cpus,
    "motherboards": boards,
    "memory": memory,
    "gpus": gpus,
    "psus": psus,
    "cases": cases,
    "coolers": coolers,
    "storage": storage,
    "ambiguous_aliases": ambiguous,
}


def render() -> str:
    """Return the catalog JSON text exactly as it is committed."""
    return json.dumps(catalog, indent=2) + "\n"


def main(argv: list[str] | None = None) -> int:
    """Write the catalog JSON, or with ``--check`` report whether it is up to date."""
    args = list(sys.argv[1:] if argv is None else argv)
    text = render()
    if args == ["--check"]:
        if CATALOG_PATH.read_text(encoding="utf-8") != text:
            print("data/seed/pc_catalog.json is out of date: run python scripts/pc_catalog_source.py", file=sys.stderr)
            return 1
        print("pc_catalog.json OK")
        return 0
    if args:
        print("usage: python scripts/pc_catalog_source.py [--check]", file=sys.stderr)
        return 2
    CATALOG_PATH.write_text(text, encoding="utf-8")
    groups = ("cpus", "motherboards", "memory", "gpus", "psus", "cases", "coolers", "storage")
    print("wrote", CATALOG_PATH.relative_to(REPO_ROOT), "with", sum(len(catalog[g]) for g in groups), "products")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
