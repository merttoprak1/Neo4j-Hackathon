from __future__ import annotations

import ast
import json
import re
import unittest
from pathlib import Path

import kitwise.queries as queries
from kitwise.engine import evaluate, kit_from_parsed, kit_from_store
from kitwise.parser_rules import Vocabulary, parse_listing, split_listings
from kitwise.store import Store

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "CODEX_SPEC.md"
KITS = ROOT / "tests" / "golden" / "kits.json"
PARSED = ROOT / "tests" / "golden" / "parsed_listings.json"
EXAMPLES = ROOT / "examples"

ADAPTER_QUERY = (
    "MATCH p = (b:Body {id: $body})-[:HAS_MOUNT]->(:Mount)<-[:FITS_BODY_MOUNT]-(a:Adapter)"
    "-[:ACCEPTS_LENS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(l:Lens {id: $lens}) "
    "RETURN a.name AS adapter, a.used_price_usd AS price_usd, "
    "size(relationships(p)) AS hops ORDER BY price_usd, adapter"
)

DETAILS = {
    ("kit-b", "lens"): "Canon EF 50mm f/1.8 STM needs Canon Mount Adapter EF-EOS R to fit Canon EOS R6.",
    ("kit-b", "charging"): "No charger, but Canon EOS R6 can charge its battery in camera over USB.",
    ("kit-b", "memory_card"): (
        "Canon EOS R6 needs a memory card: SD / SDHC / SDXC. "
        "For 4K video, an SD card must be U3 / V30 or faster."
    ),
    ("kit-c", "lens"): (
        "Nikon AF 50mm f/1.8D fits Nikon Z6 through Nikon Mount Adapter FTZ. "
        "Nikon AF 50mm f/1.8D has no focus motor, so through Nikon Mount Adapter FTZ "
        "it is manual focus only."
    ),
    ("kit-c", "memory_card"): "Nikon Z6 needs a memory card: CFexpress Type B or XQD.",
    ("kit-d", "memory_card"): (
        "SD card (unspecified model) fits Fujifilm X-T3, but its speed rating is unknown; "
        "4K video needs U3 / V30 or faster."
    ),
    ("kit-g", "memory_card"): (
        "Kingston Canvas Select Plus SDXC 64GB (V10) fits Sony a7 III, but it is rated "
        "below U3 / V30, the minimum for 4K video."
    ),
    ("kit-h", "lens"): (
        "Tamron 28-75mm f/2.8 Di III VXD G2 (Nikon Z) mounts directly on Nikon Z6 II (Nikon Z)."
    ),
}

ASK_SELLER = {
    "kit-d": (
        "Ask the seller which version it is: Sigma 30mm f/1.4 DC DN Contemporary (Sony E) "
        "or Sigma 30mm f/1.4 DC DN Contemporary (Fujifilm X)."
    ),
    "kit-e": "Ask the seller for the exact model of 'a 16-50 kit lens'.",
    "kit-g": "Ask the seller for the exact model of 'w/ 28-70 kit lens'.",
}

KIT_B_EVIDENCE = [
    (
        [
            "Canon EOS R6/Body",
            "Canon RF/Mount",
            "Canon Mount Adapter EF-EOS R/Adapter",
            "Canon EF/Mount",
            "Canon EF 50mm f/1.8 STM/Lens",
        ],
        ["HAS_MOUNT/true", "FITS_BODY_MOUNT/false", "ACCEPTS_LENS_MOUNT/true", "HAS_MOUNT/false"],
    ),
    (
        [
            "Canon EF 50mm f/1.8 STM/Lens",
            "Full frame/SensorFormat",
            "Full frame/SensorFormat",
            "Canon EOS R6/Body",
        ],
        ["COVERS/true", "IMAGE_CIRCLE_COVERS/true", "HAS_SENSOR/false"],
    ),
]

KIT_B_NODES = {
    ("kit", "Body:canon-eos-r6"),
    ("kit", "Lens:canon-ef-50-f18-stm"),
    ("kit", "Battery:canon-lp-e17"),
    ("fix", "Adapter:canon-ef-eos-r"),
    ("fix", "MemoryCard:sandisk-extreme-sd-64"),
    ("reference", "BatteryStandard:canon-lp-e17"),
    ("reference", "BatteryStandard:canon-lp-e6"),
    ("reference", "CardFormat:sd"),
    ("reference", "Mount:canon-ef"),
    ("reference", "Mount:canon-ef-s"),
    ("reference", "Mount:canon-rf"),
    ("reference", "SensorFormat:full-frame"),
    ("reference", "SpeedClass:v30"),
}

KIT_B_EDGES = {
    ("Adapter:canon-ef-eos-r", "ACCEPTS_LENS_MOUNT", "Mount:canon-ef"),
    ("Adapter:canon-ef-eos-r", "ACCEPTS_LENS_MOUNT", "Mount:canon-ef-s"),
    ("Adapter:canon-ef-eos-r", "FITS_BODY_MOUNT", "Mount:canon-rf"),
    ("Battery:canon-lp-e17", "IS_STANDARD", "BatteryStandard:canon-lp-e17"),
    ("Body:canon-eos-r6", "ACCEPTS_CARD", "CardFormat:sd"),
    ("Body:canon-eos-r6", "HAS_MOUNT", "Mount:canon-rf"),
    ("Body:canon-eos-r6", "HAS_SENSOR", "SensorFormat:full-frame"),
    ("Body:canon-eos-r6", "NEEDS_FOR_4K", "SpeedClass:v30"),
    ("Body:canon-eos-r6", "USES_BATTERY", "BatteryStandard:canon-lp-e6"),
    ("Lens:canon-ef-50-f18-stm", "COVERS", "SensorFormat:full-frame"),
    ("Lens:canon-ef-50-f18-stm", "HAS_MOUNT", "Mount:canon-ef"),
    ("MemoryCard:sandisk-extreme-sd-64", "IS_FORMAT", "CardFormat:sd"),
    ("MemoryCard:sandisk-extreme-sd-64", "RATED", "SpeedClass:v30"),
}

_BUILD_CONSTANTS = (
    "CREATE_BRANDS",
    "CREATE_MOUNTS",
    "CREATE_SENSOR_FORMATS",
    "CREATE_IMAGE_CIRCLE_COVERS",
    "CREATE_BATTERY_STANDARDS",
    "CREATE_CARD_FORMATS",
    "CREATE_SPEED_CLASSES",
    "CREATE_SPEED_CLASS_MEETS",
    "CREATE_BODIES",
    "CREATE_BODY_EXTRA_MOUNTS",
    "CREATE_BODY_4K_NEEDS",
    "CREATE_LENSES",
    "CREATE_ADAPTERS",
    "CREATE_BATTERIES",
    "CREATE_BATTERY_SUPPORT",
    "CREATE_CHARGERS",
    "CREATE_MEMORY_CARDS",
    "CREATE_CARD_RATINGS",
    "CREATE_ALIASES",
    "CREATE_LISTINGS",
    "CREATE_OFFERS",
    "CREATE_UNRESOLVED",
    "CREATE_SUGGESTIONS",
    "CREATE_KITS",
)

_INSPECTION_CONSTANTS = (
    "STATS_LABELS",
    "STATS_RELATIONSHIPS",
    "STATS_TOTALS",
    "FINGERPRINT_NODES",
    "FINGERPRINT_RELATIONSHIPS",
)


def _spec_text() -> str:
    return SPEC.read_text(encoding="utf-8")


def _section(text: str, start: str, end: str) -> str:
    return text[text.find(start):text.find(end)]


def _cypher_blocks(section: str) -> dict[str, str]:
    fence = chr(96) * 3
    body = re.search(fence + r"cypher\n(.*?)" + fence, section, re.S).group(1)
    blocks = {}
    for block in re.split(r"\n\n", body.strip("\n")):
        name = block.splitlines()[0].split()[1]
        blocks[name] = block if block.endswith("\n") else block + "\n"
    return blocks


def _requirement(report: dict, requirement: str) -> dict:
    for body in report["bodies"]:
        for item in body["requirements"]:
            if item["requirement"] == requirement:
                return item
    raise AssertionError(requirement)


def _req_pairs(report: dict) -> dict:
    return {
        body["body_id"]: [
            [item["status"], item["reason"]] for item in body["requirements"]
        ]
        for body in report["bodies"]
    }


def _caveats(report: dict) -> dict:
    found = {}
    for body in report["bodies"]:
        flagged = {
            item["requirement"]: list(item["caveats"])
            for item in body["requirements"]
            if item["caveats"]
        }
        if flagged:
            found[body["body_id"]] = flagged
    return found


def _fixes(report: dict) -> list:
    return [
        [
            item["body_id"],
            item["requirement"],
            item["product_id"],
            item["action"],
            item["used_price_usd"],
        ]
        for item in report["fixes"]
    ]


def _incompatible(report: dict) -> list:
    return [
        [item["product_id"], item["listing_ids"]]
        for item in report["incompatible_items"]
    ]


def _unknowns(report: dict) -> list:
    return [
        [item["listing_id"], item["text"], item["reason"]]
        for item in report["unknowns"]
    ]


def _what_if(report: dict) -> list:
    return [
        [row["product_id"], row["body_id"], row["outcome"]]
        for item in report["unknowns"]
        for row in item["what_if"]
    ]


def _did_you_mean(report: dict) -> list:
    return [
        [row["product_id"], [fit["outcome"] for fit in row["fit"]]]
        for item in report["unknowns"]
        for row in item["did_you_mean"]
    ]


def _suggestions(report: dict) -> list:
    return [
        [
            item["body_id"],
            list(item["direct_lens_ids"]),
            list(item["adapter_lens_ids"]),
            item["usable_lenses"],
        ]
        for item in report["body_suggestions"]
    ]


def _cost(report: dict) -> list:
    cost = report["cost"]
    return [
        cost["listed_total_usd"],
        cost["fixes_total_usd"],
        cost["estimated_total_usd"],
        cost["avoidable_spend_usd"],
        cost["unpriced_listings"],
        cost["complete"],
    ]


def _segments(evidence: list) -> list:
    rendered = []
    for segment in evidence:
        nodes = [node["name"] + "/" + node["label"] for node in segment["nodes"]]
        rels = [
            rel["type"] + "/" + str(bool(rel["forward"])).lower()
            for rel in segment["rels"]
        ]
        rendered.append((nodes, rels))
    return rendered


def _graph_sets(report: dict) -> tuple[set, set, set]:
    nodes = report["graph"]["nodes"]
    edges = report["graph"]["edges"]
    keys = {node["key"] for node in nodes}
    node_set = {(node["role"], node["key"]) for node in nodes}
    edge_set = {(edge["source"], edge["type"], edge["target"]) for edge in edges}
    return keys, node_set, edge_set


def _evaluate_text(store: Store, vocab: Vocabulary, text: str) -> dict:
    parsed = [
        parse_listing(block["id"], block["raw_text"], vocab)
        for block in split_listings(text)
    ]
    return evaluate(store, kit_from_parsed(parsed))


class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.store = Store()
        cls.vocab = Vocabulary.from_store(cls.store)
        cls.golden = json.loads(KITS.read_text(encoding="utf-8"))
        cls.reports = {
            kit_id: evaluate(cls.store, kit_from_store(cls.store, kit_id))
            for kit_id in cls.golden
        }

    @classmethod
    def tearDownClass(cls) -> None:
        cls.store.close()

    def test_demo_kits(self) -> None:
        self.assertEqual(list(self.reports), ["kit-a", "kit-b", "kit-c", "kit-d", "kit-e", "kit-f", "kit-g", "kit-h"])
        for kit_id, expected in self.golden.items():
            report = self.reports[kit_id]
            with self.subTest(kit_id=kit_id):
                self.assertEqual(report["verdict"], expected["verdict"])
                self.assertEqual(report["headline"], expected["headline"])
                self.assertEqual(
                    [item["requirement"] for body in report["bodies"] for item in body["requirements"]],
                    ["lens", "battery", "charging", "memory_card"] * len(report["bodies"]),
                )
                self.assertEqual([body["body_id"] for body in report["bodies"]], list(expected["req"]))
                self.assertEqual(_req_pairs(report), expected["req"])
                self.assertEqual(_caveats(report), expected["caveats"])
                self.assertEqual(_fixes(report), expected["fixes"])
                self.assertEqual(_incompatible(report), expected["incompatible"])
                self.assertEqual(_unknowns(report), expected["unknowns"])
                self.assertEqual(_what_if(report), expected["what_if"])
                self.assertEqual(_did_you_mean(report), expected["did_you_mean"])
                self.assertEqual(_suggestions(report), expected["suggestions"])
                self.assertEqual(_cost(report), expected["cost"])
                self.assertEqual(
                    report["store"],
                    {"path": self.store.path, "relate_version": "1.2.0"},
                )
                keys, _nodes, edges = _graph_sets(report)
                for source, _rel, target in edges:
                    self.assertIn(source, keys)
                    self.assertIn(target, keys)

    def test_detail_strings(self) -> None:
        for (kit_id, requirement), expected in DETAILS.items():
            with self.subTest(kit_id=kit_id, requirement=requirement):
                self.assertEqual(
                    _requirement(self.reports[kit_id], requirement)["detail"],
                    expected,
                )
        kit_b = self.reports["kit-b"]
        self.assertEqual(
            kit_b["fixes"][0]["label"],
            "Buy Canon Mount Adapter EF-EOS R (~$75–105) so Canon EF 50mm f/1.8 STM fits Canon EOS R6",
        )
        self.assertEqual(
            kit_b["fixes"][1]["label"],
            "Buy SanDisk Extreme SDXC 64GB (V30) (~$8–18) for Canon EOS R6",
        )
        self.assertEqual(
            kit_b["incompatible_items"][0]["detail"],
            "Canon LP-E17 battery is the Canon LP-E17 type; no body in this kit uses it.",
        )
        for kit_id, expected in ASK_SELLER.items():
            self.assertEqual(self.reports[kit_id]["unknowns"][0]["ask_seller"], expected)
        self.assertEqual(
            self.reports["kit-h"]["headline"],
            "Not ready: 1 part missing, about $8–18 more to complete.",
        )

    def test_kit_b_lens_evidence(self) -> None:
        evidence = _requirement(self.reports["kit-b"], "lens")["evidence"]
        self.assertEqual(len(evidence), 2)
        self.assertEqual(_segments(evidence), KIT_B_EVIDENCE)

    def test_kit_b_graph(self) -> None:
        graph = self.reports["kit-b"]["graph"]
        self.assertEqual(len(graph["nodes"]), 13)
        self.assertEqual(len(graph["edges"]), 13)
        _keys, nodes, edges = _graph_sets(self.reports["kit-b"])
        self.assertEqual(nodes, KIT_B_NODES)
        self.assertEqual(edges, KIT_B_EDGES)

    def test_kit_g_graph_size(self) -> None:
        graph = self.reports["kit-g"]["graph"]
        self.assertEqual(len(graph["nodes"]), 8)
        self.assertEqual(len(graph["edges"]), 8)

    def test_pasted_text(self) -> None:
        ready = _evaluate_text(self.store, self.vocab, (EXAMPLES / "listings.txt").read_text(encoding="utf-8"))
        self.assertEqual(ready["verdict"], "READY")
        self.assertEqual(ready["cost"]["estimated_total_usd"], 1260.0)
        self.assertTrue(ready["cost"]["complete"])

        unknown = _evaluate_text(self.store, self.vocab, (EXAMPLES / "unknown.txt").read_text(encoding="utf-8"))
        self.assertEqual(unknown["verdict"], "UNKNOWN")
        self.assertEqual(unknown["bodies"], [])
        self.assertEqual(
            [row["product_id"] for item in unknown["unknowns"] for row in item["did_you_mean"]],
            ["sony-a7r-iv", "sony-a7r-v", "sony-a7r-vi"],
        )
        self.assertEqual(unknown["unknowns"][0]["reason"], "no_match")
        offered = [
            offer["product_id"]
            for listing in unknown["listings"]
            for offer in listing["offers"]
        ]
        self.assertIn("tamron-28-75-g2-z", offered)
        self.assertEqual(unknown["cost"]["estimated_total_usd"], 2650.0)

        messy = _evaluate_text(self.store, self.vocab, (EXAMPLES / "messy.txt").read_text(encoding="utf-8"))
        self.assertEqual(messy["verdict"], "UNKNOWN")
        suggestion = messy["unknowns"][0]["did_you_mean"][0]
        self.assertEqual(suggestion["product_id"], "sony-fe-28-70")
        self.assertEqual([fit["outcome"] for fit in suggestion["fit"]], ["fits"])
        self.assertEqual(_caveats(messy)["sony-a7-iii"]["memory_card"], ["too_slow_for_4k"])
        self.assertEqual(messy["cost"]["estimated_total_usd"], 1108.0)

        parsed = json.loads(PARSED.read_text(encoding="utf-8"))
        alone = evaluate(
            self.store,
            kit_from_parsed([parse_listing("E1", parsed["E1"]["raw_text"], self.vocab)]),
        )
        self.assertEqual(alone["verdict"], "UNKNOWN")
        self.assertEqual(alone["headline"], "Can't confirm yet: 1 item needs an answer from the seller.")

        nothing = evaluate(
            self.store,
            kit_from_parsed([parse_listing("E9", parsed["E9"]["raw_text"], self.vocab)]),
        )
        self.assertEqual(nothing["verdict"], "NO_BODY")
        self.assertEqual(nothing["headline"], "Nothing in these listings matches the KITWISE catalog.")
        self.assertEqual(nothing["graph"], {"nodes": [], "edges": []})

    def test_adapter_query(self) -> None:
        rows = self.store.run(
            ADAPTER_QUERY,
            {"body": "canon-eos-r6", "lens": "canon-ef-50-f18-stm"},
        )
        self.assertEqual(
            rows,
            [
                {"adapter": "Canon Mount Adapter EF-EOS R", "price_usd": 90.0, "hops": 4},
                {
                    "adapter": "Canon Control Ring Mount Adapter EF-EOS R",
                    "price_usd": 155.0,
                    "hops": 4,
                },
            ],
        )

    def test_unknown_kit(self) -> None:
        with self.assertRaises(KeyError):
            kit_from_store(self.store, "nope")

    def test_canon_bodies_check_exact_battery_support(self) -> None:
        cases = (
            ("body only\n---\nCanon LP-E6 $30", "NEEDS_PARTS", "MISSING"),
            ("body only\n---\nCanon LP-E6NH $55", "READY", "WARN"),
            ("body only\n---\nCanon LP-E6P $55", "READY", "OK"),
            ("body with battery", "UNKNOWN", "UNKNOWN"),
        )
        for body in ("Canon EOS R5 Mark II", "Canon EOS R6 Mark III"):
            for listing, verdict, status in cases:
                with self.subTest(body=body, listing=listing):
                    self._check_battery_support(body, listing, verdict, status)

    def _check_battery_support(self, body: str, listing: str, verdict: str, status: str) -> None:
        text = f"{body} {listing}\n---\nCanon RF 50mm f/1.8 STM $140\n---\nSanDisk Extreme PRO SDXC 128GB V30 $30"
        report = _evaluate_text(self.store, self.vocab, text)
        battery = _requirement(report, "battery")
        self.assertEqual(report["verdict"], verdict)
        self.assertEqual(battery["status"], status)
        if status == "MISSING":
            self.assertEqual(battery["fix"]["product_id"], "canon-lp-e6p")
            self.assertEqual(_incompatible(report), [["canon-lp-e6-original", ["P2"]]])
            self.assertEqual(report["cost"]["avoidable_spend_usd"], 30.0)
        elif status == "WARN":
            self.assertEqual(battery["caveats"], ["limited_battery"])
            self.assertEqual(battery["evidence"][0]["rels"][0]["type"], "SUPPORTS_BATTERY")
        elif status == "UNKNOWN":
            self.assertEqual(report["unknowns"][0]["ask_seller"], "Ask the seller for the exact battery model.")

    def test_cheapest_lens_uses_an_adapter_in_the_kit(self) -> None:
        base = (
            "Canon EOS R6 with battery and charger $1100"
            "\n---\nSanDisk Extreme PRO SDXC 128GB V30 $30"
        )
        for adapter, lens, price in (
            ("", "canon-rf-24-50", 110.0),
            # with the adapter the EF 50mm ($110) ties the RF 24-50mm; the product id breaks the tie
            ("\n---\nCanon Mount Adapter EF-EOS R $90", "canon-ef-50-f18-stm", 110.0),
        ):
            with self.subTest(adapter=adapter):
                report = _evaluate_text(self.store, self.vocab, base + adapter)
                self.assertEqual(report["verdict"], "NEEDS_PARTS")
                self.assertEqual(report["fixes"][0]["product_id"], lens)
                self.assertEqual(report["cost"]["fixes_total_usd"], price)

    def test_nikon_z6_bundled_card_needs_a_format(self) -> None:
        for card, verdict, status in (
            ("128GB memory card", "UNKNOWN", "UNKNOWN"),
            ("128GB SD card", "NEEDS_PARTS", "MISSING"),
            ("128GB XQD card", "READY", "OK"),
        ):
            with self.subTest(card=card):
                report = _evaluate_text(
                    self.store, self.vocab,
                    f"Nikon Z6 with EN-EL15 battery, MH-25a charger and a {card} $800"
                    "\n---\nNikkor Z 40mm f/2 $200",
                )
                self.assertEqual(report["verdict"], verdict)
                self.assertEqual(_requirement(report, "memory_card")["status"], status)
                if verdict == "UNKNOWN":
                    self.assertEqual(report["unknowns"][0]["listing_id"], "P1")
                    self.assertEqual(report["unknowns"][0]["ask_seller"], "Ask the seller for the memory card format.")

    def test_negative_battery_answer_does_not_make_a_kit_ready(self) -> None:
        report = _evaluate_text(
            self.store, self.vocab,
            "Nikon Z6 II with Nikkor Z 40mm f/2, XQD card, and MH-25a charger. Battery? nope. $800",
        )
        self.assertEqual(report["verdict"], "NEEDS_PARTS")
        self.assertEqual(_requirement(report, "battery")["status"], "MISSING")

    def test_r5_c_is_not_treated_as_an_r5(self) -> None:
        for model in ("EOS R5 C", "EOS R5C"):
            with self.subTest(model=model):
                report = _evaluate_text(
                    self.store, self.vocab,
                    f"Canon {model} body with battery and charger $900"
                    "\n---\nCanon RF 50mm f/1.8 STM $140"
                    "\n---\nSanDisk Extreme PRO SDXC 128GB V30 $30",
                )
                self.assertEqual(report["verdict"], "UNKNOWN")
                self.assertEqual(report["bodies"], [])
                self.assertEqual(report["unknowns"][0]["text"], "Canon EOS R5 C")

    def test_ready_headline_reflects_incompatible_items_and_4k_limits(self) -> None:
        base = "Canon EOS R6 with battery and charger\n---\nCanon RF 50mm f/1.8 STM\n---\n"
        report = _evaluate_text(
            self.store, self.vocab,
            base + "SanDisk Extreme PRO SDXC 128GB V30\n---\nCanon LP-E17 battery",
        )
        self.assertEqual(report["verdict"], "READY")
        self.assertIn("Some listed items are incompatible", report["headline"])
        report = _evaluate_text(self.store, self.vocab, base + "Kingston Canvas Select Plus SDXC 64GB")
        self.assertEqual(report["verdict"], "READY")
        self.assertIn("Ready for photos", report["headline"])
        self.assertIn("4K video", report["headline"])

    def test_build_cypher_unchanged(self) -> None:
        text = _spec_text()
        build = _cypher_blocks(_section(text, "### 6.2", "### 6.3"))
        inspection = _cypher_blocks(_section(text, "### 6.3", "### 6.4"))
        self.assertEqual(tuple(build), _BUILD_CONSTANTS)
        self.assertEqual(tuple(inspection), _INSPECTION_CONSTANTS)
        for name, statement in {**build, **inspection}.items():
            self.assertEqual(getattr(queries, name), statement)
        schema_section = _section(text, "### 6.2", "### 6.3")
        fence = chr(96) * 3
        python_block = re.search(fence + r"python\n(.*?)" + fence, schema_section, re.S).group(1)
        module = ast.parse(python_block)
        assignment = module.body[0]
        self.assertIsInstance(assignment, ast.Assign)
        self.assertEqual(queries.SCHEMA_STATEMENTS, ast.literal_eval(assignment.value))

    def test_evaluation_cypher_matches_spec(self) -> None:
        blocks = _cypher_blocks(_section(_spec_text(), "### 8.3", "### 8.4"))
        self.assertEqual(
            tuple(blocks),
            (
                "ALIAS_VOCABULARY",
                "BRAND_KEYWORDS",
                "LIST_KITS",
                "KIT_LISTINGS",
                "KIT_PRODUCTS",
                "LENS_REQUIREMENT",
                "BATTERY_REQUIREMENT",
                "CHARGING_REQUIREMENT",
                "MEMORY_CARD_REQUIREMENT",
                "CHEAPEST_FIXES",
                "INCOMPATIBLE_ITEMS",
                "CANDIDATE_FIT",
                "BODY_SUGGESTIONS",
                "KIT_COST",
                "KIT_SUBGRAPH",
            ),
        )
        for name, statement in blocks.items():
            self.assertEqual(getattr(queries, name), statement)
