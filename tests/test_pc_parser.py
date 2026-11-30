"""The PC rules parser: what it reads from used PC part listings, and what it refuses to guess."""

from __future__ import annotations

import unittest
from pathlib import Path

from kitwise.pc.parser import parse_pc_listing, pc_vocabulary
from kitwise.store import Store

ROOT = Path(__file__).resolve().parents[1]


class PcParserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.store = Store(str(ROOT / "data" / "pc.rl"))
        cls.vocab = pc_vocabulary(cls.store)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.store.close()

    def parse(self, text: str) -> dict:
        return parse_pc_listing("T", text, self.vocab)

    def offers(self, text: str) -> list[str]:
        return [offer["product_id"] for offer in self.parse(text)["offers"]]

    def asks(self, text: str) -> list[tuple[str, str]]:
        return [(item["reason"], item["kind_hint"]) for item in self.parse(text)["unresolved"]]

    # --- names -------------------------------------------------------------------------------

    def test_a_full_spec_list(self) -> None:
        parsed = self.parse(
            "Gaming PC – i5-13600K, Z790 Tomahawk WiFi DDR4, 32GB DDR4, RX 6800 XT reference, 2TB NVMe, "
            "850W PSU, 4000D Airflow, Peerless Assassin. $1000"
        )
        self.assertEqual([offer["product_id"] for offer in parsed["offers"]], [
            "intel-core-i5-13600k", "msi-mag-z790-tomahawk-wifi-ddr4", "generic-ddr4", "amd-rx-6800-xt-reference",
            "generic-nvme-ssd", "generic-psu-850", "corsair-4000d-airflow", "thermalright-peerless-assassin-120-se",
        ])
        self.assertEqual(parsed["unresolved"], [])
        self.assertEqual(parsed["price_usd"], 1000.0)

    def test_key_value_lines_and_a_none_answer(self) -> None:
        parsed = self.parse(
            "GPU: none\nCPU: Ryzen 7 7800X3D\nMotherboard: ASUS TUF Gaming B650-Plus WIFI\nRAM: 32GB DDR5 6000\n"
            "Case: NZXT H5 Flow (2024)\nPSU: Corsair RM850x\nCooler: Thermalright Peerless Assassin 120 SE\n"
            "Storage: 2TB NVMe\n$1100"
        )
        self.assertEqual(set(offer["product_id"] for offer in parsed["offers"]), {
            "amd-ryzen-7-7800x3d", "asus-tuf-gaming-b650-plus-wifi", "generic-ddr5", "nzxt-h5-flow-2024",
            "corsair-rm850x", "thermalright-peerless-assassin-120-se", "generic-nvme-ssd",
        })
        self.assertEqual(parsed["excluded"], ["gpu"])

    def test_geforce_and_radeon_words_do_not_hide_the_card_model(self) -> None:
        self.assertEqual(self.offers("NVIDIA GeForce RTX 3070 Founders Edition $280"),
                         ["nvidia-rtx-3070-founders-edition"])
        self.assertEqual(self.offers("GeForce RTX 3070 FE, no artifacts $260"), ["nvidia-rtx-3070-founders-edition"])
        self.assertEqual(self.offers("Sapphire Pulse Radeon RX 7800 XT 16GB $410"), ["sapphire-pulse-rx-7800-xt"])

    def test_a_chip_name_alone_is_the_card_model_not_stated(self) -> None:
        self.assertEqual(self.offers("MSI RTX 3080 Gaming X Trio 10GB $380"), ["gpu-rtx-3080"])
        self.assertEqual(self.offers("RTX 4070 Windforce $420"), ["gpu-rtx-4070"])  # the 2X OC is 201 mm, the 3-fan 261 mm

    def test_parenthesized_qualifiers_stay_with_the_name(self) -> None:
        self.assertEqual(self.offers("H5 Flow (2022) white + Kraken 240 $120"),
                         ["nzxt-h5-flow-2022", "nzxt-kraken-240-2023"])
        self.assertEqual(self.offers("Corsair Vengeance LPX 16GB (2x8GB) DDR4 3200MHz $30"),
                         ["corsair-vengeance-lpx-16gb-ddr4-3200"])

    def test_unnamed_parts_by_type(self) -> None:
        self.assertEqual(self.offers("16GB DDR4 SODIMM laptop RAM $25"), ["generic-ddr4-sodimm"])
        self.assertEqual(self.offers("OBO. 16 GB DDR4 3200 CL16 (2x8), $60"), ["generic-ddr4"])
        self.assertEqual(self.offers("Power supply: 600 W, 80+ bronze $35"), ["generic-psu-600"])
        self.assertEqual(self.offers("1TB SSD $40"), ["generic-ssd"])

    def test_the_second_ddr4_is_the_ram(self) -> None:
        # The first "DDR4" belongs to the board's name.
        self.assertEqual(self.offers("MSI PRO Z690-A WIFI DDR4 + 32GB DDR4 3600, no cooler, $300"),
                         ["msi-pro-z690-a-wifi-ddr4", "generic-ddr4"])

    def test_stock_cooler_is_the_one_the_processor_ships_with(self) -> None:
        self.assertEqual(self.offers("i5 12400 with Intel stock cooler $90"),
                         ["intel-core-i5-12400", "intel-laminar-rm1"])
        self.assertEqual(self.asks("Intel i5-13600K with box cooler $180"), [("no_match", "cooler")])

    # --- what it refuses to guess -----------------------------------------------------------

    def test_variants_the_catalog_does_not_have(self) -> None:
        self.assertEqual(self.asks("RTX 3050 Ti, works great $200"), [("unknown_variant", "gpu")])
        self.assertEqual(self.asks("RX 7600 XT 16GB $250"), [("unknown_variant", "gpu")])
        self.assertEqual(self.offers("RTX 3080 Ti Founders Edition, works great $500"),
                         ["nvidia-rtx-3080-ti-founders-edition"])
        self.assertEqual(self.offers("RX 6600 XT 8GB $170"), ["gpu-rx-6600-xt"])
        self.assertEqual(self.asks("Fractal North XL case, like new $90"), [("unknown_variant", "case")])

    def test_two_versions_under_one_name(self) -> None:
        parsed = self.parse("MSI PRO B760M-A WIFI motherboard + Intel Core i5-13400F, tested. $190")
        self.assertEqual([offer["product_id"] for offer in parsed["offers"]], ["intel-core-i5-13400f"])
        self.assertEqual(parsed["unresolved"][0]["candidates"], ["msi-pro-b760m-a-wifi", "msi-pro-b760m-a-wifi-ddr4"])
        self.assertEqual(self.asks("NZXT H5 Flow RGB $70"), [("ambiguous", "case")])

    def test_ram_without_a_type_is_asked_about(self) -> None:
        self.assertEqual(self.asks("16GB RAM stick $20"), [("no_match", "memory")])
        self.assertEqual(self.offers("16GB RAM stick $20"), [])

    def test_unknown_part_shapes_are_asked_about(self) -> None:
        self.assertEqual(self.asks("GTX 1650 Super $120"), [("no_match", "gpu")])
        self.assertEqual(self.asks("i5-9400F and B365 board $70"), [("no_match", "cpu"), ("no_match", "motherboard")])
        self.assertEqual(self.asks("i5-10400F and H410 board $70"), [("no_match", "motherboard")])
        self.assertEqual(self.asks("Selling a Lian Li O11 Air Mini, white $100"), [("no_match", None)])
        self.assertEqual(self.offers("Selling a Lian Li O11 Dynamic EVO, white $100"), ["lianli-o11-dynamic-evo"])
        self.assertEqual(self.asks("1300W PSU $150"), [("no_match", "psu")])
        self.assertEqual(self.asks("SFX 750W PSU, unbranded $40"), [("no_match", "psu")])

    def test_a_prebuilt_without_a_board_model_asks_for_it(self) -> None:
        self.assertIn(("prebuilt", "motherboard"), self.asks("Prebuilt: Ryzen 5 5600, RTX 4060, 16GB, 1TB SSD, 650W $600"))
        # the ask quotes the words that say "complete PC", not the whole title
        parsed = self.parse("intel core i5 12600k and evga rtx 3070 gaming pc")
        self.assertEqual([(item["reason"], item["text"]) for item in parsed["unresolved"]], [("prebuilt", "gaming pc")])

    def test_descriptions_are_not_parts(self) -> None:
        parsed = self.parse("MSI MAG B550 Tomahawk, AM4 socket, supports Ryzen 5000 after BIOS update, $80")
        self.assertEqual([offer["product_id"] for offer in parsed["offers"]], ["msi-mag-b550-tomahawk"])
        self.assertEqual(parsed["unresolved"], [])
        self.assertEqual(self.offers("MSI B550M PRO-VDH WIFI, 2x M.2 NVMe slots, DDR4 support $70"),
                         ["msi-b550m-pro-vdh-wifi"])
        self.assertEqual(self.parse("Cooler Master MasterBox Q300L micro ATX case $30")["unresolved"], [])
        self.assertEqual(self.parse("RTX 3060 12GB memory, $200")["unresolved"], [])

    def test_parts_named_only_as_a_reference_are_not_for_sale(self) -> None:
        self.assertEqual(self.offers("B550 Tomahawk for sale. Previously used with a 5600X. $85"),
                         ["msi-mag-b550-tomahawk"])
        self.assertEqual(self.offers("ASUS TUF Gaming B650-Plus WIFI. Tested with a 7800X3D, works. $120"),
                         ["asus-tuf-gaming-b650-plus-wifi"])
        self.assertEqual(self.offers("RTX 4080 Super FE - upgraded to an RTX 5090, works 100%. $850"),
                         ["nvidia-rtx-4080-super-founders-edition"])
        self.assertEqual(self.offers("Will trade my RTX 3070 for an RX 6800 XT"), ["gpu-rtx-3070"])
        self.assertEqual(self.offers("RTX 3070 FE, works with any 650W PSU, $250"), ["nvidia-rtx-3070-founders-edition"])
        self.assertEqual(self.offers("RTX 3080 FE, recommended 750W PSU, $350"), ["nvidia-rtx-3080-founders-edition"])
        parsed = self.parse("MSI MAG B550 Tomahawk, supports up to 128GB DDR4, $85")
        self.assertEqual([offer["product_id"] for offer in parsed["offers"]], ["msi-mag-b550-tomahawk"])
        self.assertEqual(parsed["unresolved"], [])

    def test_boxed_cooler_phrasings(self) -> None:
        self.assertEqual(self.offers("Ryzen 5 8600G, boxed with cooler $160"), ["amd-ryzen-5-8600g", "amd-wraith-stealth"])
        self.assertEqual(self.offers("i5-10400F, stock cooler, works fine $60"),
                         ["intel-core-i5-10400f", "intel-stock-lga1200"])

    def test_one_price_for_each_of_several_parts_is_not_a_total(self) -> None:
        parsed = self.parse("Selling: Kingston KC3000 1TB, Crucial T500 1TB, SK hynix P41 1TB. $50 each")
        self.assertEqual(len(parsed["offers"]), 3)
        self.assertIsNone(parsed["price_usd"])
        self.assertEqual(self.parse("Samsung 990 Pro 2TB, $90 each or both for $170")["offers"][0]["product_id"],
                         "samsung-990-pro")

    def test_short_card_spellings(self) -> None:
        self.assertEqual(self.offers("3060ti + 5600x + b550m ds3h + 16gb ddr4 bundle 380$")[0], "gpu-rtx-3060-ti")
        self.assertEqual(self.offers("rtx 4070s fe"), ["nvidia-rtx-4070-super-founders-edition"])
        self.assertEqual(self.offers("4070 ti super, msi ventus"), ["gpu-rtx-4070-ti-super"])
        self.assertEqual(self.offers("Sapphire 6700xt Nitro $230"), ["gpu-rx-6700-xt"])
        self.assertEqual(self.offers("Ryzen 5 7600, $3080 obo")[:1], ["amd-ryzen-5-7600"])
        self.assertNotIn("gpu-rtx-3080", self.offers("Ryzen 5 7600, $3080 obo"))  # a price, not a card

    def test_turkish_listing_words(self) -> None:
        parsed = self.parse("Ekran kartı RTX 3070 FE, arızalı, görüntü vermiyor. 5000 TL")
        self.assertEqual(parsed["excluded_product_ids"], ["nvidia-rtx-3070-founders-edition"])
        self.assertIsNone(parsed["price_usd"])  # lira, not dollars
        parsed = self.parse("i5 13400f + b760m ds3h ddr4, bios güncel")
        self.assertEqual(parsed["offers"][1]["includes"], ["bios_updated"])

    def test_more_cues(self) -> None:
        self.assertEqual(self.asks("NZXT H510 Flow white $60"), [("unknown_variant", "case")])
        self.assertEqual(self.offers("Trade: my RX 6800 XT for your RTX 3080, can add cash"), ["gpu-rx-6800-xt"])
        self.assertIn("generic-psu-650", self.offers("Gaming PC i7-12700F RTX 3070 16GB DDR4 1TB NVMe 650W gold"))
        self.assertEqual(self.parse("Ryzen 5 5600X, gold pins clean, $90")["unresolved"], [])
        self.assertEqual(self.asks("PC: 16gb 3200, rx 6600"), [("no_match", "memory")])
        self.assertEqual(self.asks("Samsung 980 PRO 1TB, 7000 MB/s, $60"), [])
        self.assertEqual(self.asks("ASUS ROG Strix Z690-A Gaming WiFi D4 $160"), [("no_match", "motherboard")])

    def test_slash_separated_lists(self) -> None:
        # The camera reader turns "85/16" into an aperture; a PC list uses the slash as a separator.
        self.assertEqual(self.offers("Prices: 5600X $90 / B550 Tomahawk $85 / 16GB DDR4 $25. Bundle $190."),
                         ["amd-ryzen-5-5600x", "msi-mag-b550-tomahawk", "generic-ddr4"])
        self.assertEqual(self.offers("13600k / z790 tomahawk ddr4 / 32gb ddr4 3600"),
                         ["intel-core-i5-13600k", "msi-mag-z790-tomahawk-wifi-ddr4", "generic-ddr4"])
        self.assertEqual(self.offers("ASRock B650M-HDV/M.2 $85"), ["asrock-b650m-hdv-m2"])

    def test_ram_sizes_written_as_sticks(self) -> None:
        self.assertEqual(self.offers("Strix B550-I + 4x8GB DDR4 + Ryzen 5 5600, BIOS updated $250"),
                         ["asus-rog-strix-b550-i-gaming", "amd-ryzen-5-5600", "generic-ddr4"])

    # --- negation, faults, sale status --------------------------------------------------------

    def test_left_out_parts(self) -> None:
        self.assertEqual(self.parse("MSI PRO Z690-A WIFI board, no CPU, no RAM, no GPU. $110")["excluded"],
                         ["cpu", "memory", "gpu"])
        self.assertEqual(self.parse("✅ Ryzen 5 7600\n✅ ASRock B650M Pro RS\n❌ RAM\n❌ cooler\n$230")["excluded"],
                         ["memory", "cooler"])
        parsed = self.parse("Included: Ryzen 5 5600X, B550 Tomahawk, 16GB DDR4.\nNot included: GPU, PSU, case, storage\n$220")
        self.assertEqual(set(parsed["excluded"]), {"gpu", "psu", "case", "storage"})
        self.assertEqual(len(parsed["offers"]), 3)
        parsed = self.parse("Selling GPU only, CPU sold. RTX 3080 FE $380")
        self.assertEqual(parsed["excluded"], ["cpu"])
        self.assertEqual(parsed["unresolved"], [])

    def test_faults_block_only_the_part_they_name(self) -> None:
        parsed = self.parse(
            "Selling RTX 4070 Windforce and Ryzen 5 7600 with stock cooler. CPU has bent pins, GPU works perfectly. $600"
        )
        self.assertEqual(parsed["excluded_product_ids"], ["amd-ryzen-5-7600"])
        self.assertIn("gpu-rtx-4070", [offer["product_id"] for offer in parsed["offers"]])
        parsed = self.parse("PC for parts, doesn't post: i7-12700K, Z690-A WIFI DDR4, 32GB DDR4 $200")
        self.assertEqual(parsed["offers"], [])
        self.assertEqual(len(parsed["excluded_product_ids"]), 3)
        self.assertEqual(self.parse("RTX 3070 - artifacting in games, sold as is, $120")["excluded_product_ids"],
                         ["gpu-rtx-3070"])

    def test_praise_is_not_a_fault(self) -> None:
        for text in ("PSU dead silent, Corsair RM850x $80", "GeForce RTX 3070 FE, no artifacts, never crashed, $260",
                     "RX 7900 XTX reference — coil whine but works perfectly, $680", "Ryzen 7 5800X3D, no bent pins $250"):
            parsed = self.parse(text)
            self.assertNotIn("excluded_product_ids", parsed, text)
            self.assertEqual(len(parsed["offers"]), 1, text)

    def test_wanted_and_sold_posts(self) -> None:
        for text in ("WTB: Ryzen 7 5800X3D, paying $200", "Looking for an RTX 3080 FE", "Sold: RTX 3060 Ti FE"):
            parsed = self.parse(text)
            self.assertEqual(parsed["offers"], [], text)
            self.assertEqual(parsed["unresolved"][-1]["reason"], "not_for_sale", text)

    def test_hardwareswap_have_and_want(self) -> None:
        parsed = self.parse("[USA-CA] [H] EVGA RTX 3080 FTW3 Ultra [W] PayPal, RTX 4090 FE\n$420 shipped")
        self.assertEqual([offer["product_id"] for offer in parsed["offers"]], ["evga-rtx-3080-ftw3-ultra"])
        self.assertEqual(parsed["price_usd"], 420.0)

    def test_bios_and_mounting_kit_notes(self) -> None:
        parsed = self.parse("Ryzen 5 5600X + MSI MAG B550 Tomahawk combo, BIOS updated, $250")
        self.assertEqual(parsed["offers"][1]["includes"], ["bios_updated"])
        parsed = self.parse("B450 Tomahawk Max + Ryzen 7 5800X3D. Needs BIOS update to run the 5800X3D. $280")
        self.assertEqual([offer["includes"] for offer in parsed["offers"]], [[], []])
        parsed = self.parse("Arctic Liquid Freezer II 240 with LGA1700 kit included $45")
        self.assertEqual(parsed["offers"][0]["includes"], ["mounting_kit"])
        parsed = self.parse("Noctua NH-U12S, no LGA1700 bracket $40")
        self.assertEqual(parsed["offers"][0]["includes"], [])
        parsed = self.parse("Intel Core i7-13700K, Noctua NH-D15 + NM-i17xx-MP83 kit $300")
        self.assertEqual(parsed["offers"][1]["includes"], ["mounting_kit"])

    def test_prices(self) -> None:
        self.assertIsNone(self.parse("Ryzen 5 5600X — €120")["price_usd"])
        self.assertEqual(self.parse("ASUS ROG Strix RTX 4090 OC, original box. $1,600")["price_usd"], 1600.0)
        self.assertEqual(self.parse("Corsair RM850x 850W PSU, fully modular. $85")["price_usd"], 85.0)


if __name__ == "__main__":
    unittest.main()
