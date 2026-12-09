# CODEX_SPEC: KITWISE

<!-- shard-pro:contents -->
## Contents

Line numbers are lines of this file; read a section by its range. Edits shift the ranges, so when a range does not start at its section, find the section by its title nearby. When you add a section, add its line here, as `- L<first line> <title>`.

**Scope, architecture, layout**
- L105-113 Preamble: deadline, Relate 1.2.0, and copy-exactly rules
- L114-128 0. How to use this spec
- L129-130 1. Scope lock
- L131-134 1.1 Product
- L135-150 1.2 User and problem
- L151-164 1.3 MVP scope (locked)
- L165-175 1.4 Non-goals
- L176-190 1.5 Status vocabulary (locked)
- L191-217 2. Architecture
- L218-283 3. Repository layout

**Graph model and seed data**
- L284-285 4. Graph model
- L286-308 4.1 Node labels
- L309-335 4.2 Relationships
- L336-361 4.3 What the graph encodes (compatibility semantics)
- L362-365 4.4 Constraints
- L366-395 4.5 Expected counts (gate values)
- L396-397 5. Seed data (copy exactly)
- L398-839 5.1 `data/seed/catalog.json`
- L840-874 5.2 `data/seed/listings.json`
- L875-900 5.3 Data notes (put a short version in the README's limitations)

**Build, parsing, evaluation**
- L901-902 6. Build pipeline
- L903-929 6.1 `scripts/build_graph.py`: behavior contract
- L930-1121 6.2 Build Cypher (`kitwise/queries.py`, copy exactly)
- L1122-1149 6.3 Inspection and fingerprint Cypher (copy exactly)
- L1150-1166 6.4 `kitwise/store.py`: contract
- L1167-1170 7. Parsing
- L1171-1256 7.1 Constants (`kitwise/parser_rules.py`, copy exactly)
- L1257-1328 7.2 Rules parser: `parse_listing(listing_id, raw_text, vocab) -> ParsedListing`
- L1329-1338 7.3 `ParsedListing` (JSON contract)
- L1339-1391 7.4 Gemini reading, merged with the rules
- L1392-1397 7.5 Pasted text
- L1398-1399 8. Evaluation engine: `kitwise/engine.py`
- L1400-1407 8.1 Inputs
- L1408-1441 8.2 Parameters and query sequence
- L1442-1925 8.3 Evaluation Cypher (`kitwise/queries.py`, copy exactly)
- L1926-1948 8.4 Verdict precedence (the only decision logic in Python)
- L1949-1990 8.5 Report JSON (the shape for the API, `--json` and the UI)
- L1991-2102 8.6 Sentence templates (exact strings)

**CLI, API, web, agents, README**
- L2103-2104 9. CLI: `python -m kitwise <command>`
- L2105-2129 9.1 Commands
- L2130-2164 9.2 Text report format
- L2165-2186 9.3 Example files
- L2187-2230 10. HTTP API: `kitwise/server.py`
- L2231-2232 11. Web UI: `web/index.html`, `web/app.js`, `web/styles.css`
- L2233-2239 11.1 Principles
- L2240-2252 11.2 Layout
- L2253-2277 11.3 Input panel
- L2278-2308 11.4 Results panel, top to bottom
- L2309-2317 11.5 Evidence strip
- L2318-2323 11.6 States
- L2324-2332 11.7 Theme tokens
- L2333-2350 11.8 Manual QA checklist (include it in your phase 6 report)
- L2351-2397 11.9 Graph view: `web/graph.js` (no libraries)
- L2398-2399 12. Agent and Neo4j tool access
- L2400-2413 12.1 `.mcp.json` (Claude Code project config)
- L2414-2432 12.2 Codex configuration (a README snippet for humans)
- L2433-2485 12.3 Neo4j Browser on the Relate store
- L2486-2528 12.4 Optional: push to a Neo4j Sandbox or Aura (the owner runs it)
- L2529-2556 12.5 Optional: an NVL snapshot for the README (the owner runs it; Python 3.11+)
- L2557-2558 13. README
- L2559-2631 13.1 Required structure
- L2632-2645 13.2 `scripts/check_readme.py`

**Phases and golden tests**
- L2646-2652 14. Phased build plan and verification gates
- L2653-2667 Phase 0: Bootstrap
- L2668-2693 Phase 1: Seed data, store and build
- L2694-2709 Phase 2: Rules parser
- L2710-2731 Phase 3: Evaluation engine
- L2732-2752 Phase 4: CLI
- L2753-2778 Phase 5: HTTP API
- L2779-2795 Phase 6: Web UI
- L2796-2809 Phase 7: Optional LLM extraction
- L2810-2844 Phase 8: Agent and Neo4j tool access
- L2845-2870 Phase 9: README, fresh-clone smoke test and submission
- L2871-2872 15. Acceptance tests and golden expectations
- L2873-2909 15.1 `tests/golden/parsed_listings.json`
- L2910-3051 15.2 `tests/golden/kits.json`
- L3052-3058 15.3 Evidence golden (kit-b, lens requirement)
- L3059-3068 15.4 Pasted-text cases
- L3069-3101 15.5 Graph golden (kit-b, `report["graph"]`)
- L3102-3117 15.6 Saved Neo4j Browser queries (`tests/test_browser_queries.py`)

**Demo, submission, handoff**
- L3118-3130 16. Demo video script (about 1:45; the owner records it)
- L3131-3158 17. Devpost submission checklist
- L3159-3178 18. Risks and mitigations
- L3179-3230 19. Codex handoff prompt
<!-- /shard-pro:contents -->

**This is the build plan for OpenAI Codex. Read `AGENTS.md` first; it holds the rules.**

- **Project:** KITWISE, an entry for the Relate by Neo4j Hackathon. The deadline is 2026-12-12 05:00 GMT+3.
- **Scope lock:** 2026-11-20.
- **Engine:** Relate 1.2.0, using the `relate-db` Python package and the `relate` CLI.
- **Verified:** every Cypher statement in this spec was run against Relate 1.2.0 (relate-db 1.2.0, Python 3.9.6, macOS arm64). The results it produced are the golden expectations in §15.

---

## 0. How to use this spec

1. Build the phases in §14 in order. Each phase ends with a gate: shell commands you run and whose output you report. Do not start a phase until the previous gate passes.
2. These blocks must be copied **exactly**:
   - the seed JSON (§5),
   - the Cypher (§6.2 and §8.3),
   - the regex constants (§7.1),
   - the sentence templates (§8.6),
   - the golden expectations (§15).

   Everything else is a contract: implement it as described.
3. Do not add features, labels, relationships or dependencies that are not in this spec. If something is ambiguous, choose the simplest reading that keeps every §15 golden passing, and note it in your phase report.

---

## 1. Scope lock

### 1.1 Product

> **KITWISE:** paste used-camera listings, and the graph tells you whether the parts make a working kit, what is missing, the cheapest fix, and what to ask the seller. It answers from a graph, not a guess.

### 1.2 User and problem

**User:** a hobbyist building a camera kit from several used listings (eBay, Facebook Marketplace, local classifieds).

**Typical mistakes:**
- a lens for the wrong mount;
- an adapter that loses autofocus;
- a battery of the wrong family;
- a body that cannot charge over USB, sold without a charger;
- a bundled SD card for a camera that only takes XQD;
- a cheap SD card that is too slow for the camera's 4K video, even though the seller says it is "fast enough";
- a lens listing that does not say which mount it is, or names a lens only by its zoom range ("28-70 kit lens");
- shorthand listings such as "A7III w/ 2 batts + chrgr, $1.1k obo".

Chatbots answer these questions with confident guesses. KITWISE answers from typed relationships in a graph and says **UNKNOWN** when the listing does not let it know. When it says UNKNOWN, it still helps: it tells you what to ask the seller and suggests the closest catalog products ("Did you mean …?"), each checked against your kit.

### 1.3 MVP scope (locked)

| Item | Locked value |
|---|---|
| Domain | Interchangeable-lens camera kits: bodies, lenses, mount adapters, batteries, chargers, memory cards |
| Requirements checked per body | `lens`, `battery`, `charging`, `memory_card` (including whether an SD card is fast enough for the body's 4K video) |
| Catalog | 310 products: 107 bodies (mirrorless Sony E, Canon RF, Nikon Z, Fujifilm X and Canon EF-M; Canon EF/EF-S and Nikon F DSLRs), 141 lenses (native, adapted Canon EF/EF-S and Nikon F, and third-party lenses sold in several mounts), 9 adapters, 19 batteries, 15 chargers, 19 memory cards |
| Reference nodes | 8 mounts, 2 sensor formats, 15 battery standards, 5 card formats, 4 card speed classes, 17 brands, 1357 aliases |
| Demo data | 14 listings (`L01`–`L14`, including realistic shorthand) and 8 kits (`kit-a`–`kit-h`) |
| Store | `data/kitwise.rl`, single file: **1,743 nodes, 2,673 relationships** |
| Surfaces | CLI, local web UI with an interactive **graph view**, JSON API, MCP for agents, and **Neo4j Browser** over Bolt (both through `relate serve`) |
| Graph visuals | In-app graph view (§11.9); Neo4j Browser with saved queries (§12.3); Mermaid diagrams in the README (§13.1); optional NVL snapshot (§12.5) and optional push to Neo4j Sandbox or Aura (§12.4), both run by the owner |
| Runtime | Python 3.9+ standard library plus `relate-db==1.2.0`; fully offline |

### 1.4 Non-goals

- No marketplace scraping, accounts or logins.
- The app never writes to the store; only the build script does.
- No live prices. Catalog prices are used-price ranges researched on 2026-11-29 (`docs/price-sources.md`), and the UI says so.
- No DSLR bodies. Canon EF/EF-S and Nikon F lenses appear as lenses adapted to mirrorless bodies.
- No flashes, grips, filters or third-party battery quirks.
- No firmware-level nuance: battery and USB-charging facts are kept at the family and body level (§5.3).
- Video speed checks cover each body's standard 4K recording only, not every high-bitrate mode (§5.3).
- The catalog is curated, not exhaustive. Anything outside it is UNKNOWN, with suggestions.

### 1.5 Status vocabulary (locked)

| Scope | Values |
|---|---|
| Requirement status | `OK`, `WARN`, `MISSING`, `UNKNOWN` |
| Lens/body pair status | `OK`, `WARN`, `NEEDS_ADAPTER`, `INCOMPATIBLE` |
| Lens route | `direct`, `adapter_in_kit`, `adapter_needed`, `none` |
| Lens caveats | `crop_mode`, `af_limited`, `manual_focus_only`, `af_p_limited` |
| Memory card caveats | `too_slow_for_4k`, `speed_unknown` |
| Kit verdict | `READY`, `NEEDS_PARTS`, `UNKNOWN`, `NO_BODY` |
| Unresolved reason | `ambiguous`, `unknown_variant`, `no_match`, `generic_without_body`, `unclear`, `body_condition`, `item_condition`, `not_for_sale` |
| Fix action | `buy_lens`, `buy_adapter`, `buy_battery`, `buy_charger`, `buy_memory_card` |

---

## 2. Architecture

```
 listing text ─► parser ─────────────────────────────► ParsedListing JSON (§7.3)
                 rules (offline, default)                     │
                 or LLM extract → same resolver               │
                      ▲  alias + brand vocabulary (Cypher)    ▼
                      │                              evaluation queries (Cypher, §8.3)
                 ┌────┴─────────────────────────┐            │
                 │  data/kitwise.rl  (read-only) │◄───────────┘
                 └────▲─────────────────────────┘     report JSON (§8.5) ─► CLI · web UI · JSON API
                      │ writes only here
      scripts/build_graph.py  ◄── data/seed/catalog.json + listings.json  (deterministic)
      relate CLI / relate serve --mcp  ◄── judges and coding agents (read-only)
```

| Decision | Choice | Why |
|---|---|---|
| Relate mode | **single file** `data/kitwise.rl` | Judges clone the repo and inspect one file with `relate --read-only`. It moves with git, and the app, CLI and MCP all open the same artifact. |
| Writes | only `scripts/build_graph.py` | One writer per `.rl` file. The app opens read-only, so readers never collide. |
| Determinism | content fingerprint (§6.4) | `.rl` bytes differ between identical builds; the content hash does not. |
| Server | `http.server.HTTPServer`, single-threaded | A relate connection is thread-affine, and this needs no dependencies. |
| Dependencies | `relate-db==1.2.0` only | Zero-friction setup for judges. |
| LLM | optional, extraction only, `urllib` | Enforces the core rule in `AGENTS.md`; works offline. |

---

## 3. Repository layout

```
.
├── AGENTS.md                      rules for agents (exists)
├── CODEX_SPEC.md                  this plan (exists)
├── README.md                      §13 (exact headings)
├── LICENSE                        Apache-2.0
├── start.py  start.command  start.bat   one-command launcher: .venv + install + serve + open browser
├── kitwise.env.example            template for the gitignored kitwise.env (API keys, §7.4)
├── requirements.txt               exactly: relate-db==1.2.0
├── requirements-docs.txt          optional snapshot only (§12.5): relate-db==1.2.0, neo4j-viz>=1.13.0 (Python 3.11+)
├── .gitignore                     __pycache__/, *.pyc, .venv/, .venv-docs/, data/.building-*.rl, *.auth-token, neo4j.env, kitwise.env, .DS_Store
├── .mcp.json                      §12.1
├── neo4j.env.example              §12.4 template; the real neo4j.env is never committed
├── docs/
│   ├── browser-queries.cypher     §12.3, copy exactly: saved Neo4j Browser queries
│   └── kitwise-graph.html         optional, generated by the owner (§12.5)
├── data/
│   ├── kitwise.rl                 committed store (built by scripts/build_graph.py)
│   └── seed/
│       ├── catalog.json           §5.1, copy exactly
│       └── listings.json          §5.2, copy exactly
├── examples/
│   ├── listings.txt               §9.3
│   ├── unknown.txt                §9.3
│   └── messy.txt                  §9.3
├── kitwise/
│   ├── __init__.py                __version__ = "1.0.0"
│   ├── __main__.py                from .cli import main; raise SystemExit(main())
│   ├── queries.py                 every Cypher statement as a module constant (§6.2, §8.3)
│   ├── store.py                   Store wrapper: run, envelope, stats, fingerprint (§6.4)
│   ├── parser_rules.py            normalize, rules parser, item resolver, split_listings (§7)
│   ├── negation.py                "not included" lists, the doubt rule, feature words (§7.2)
│   ├── spelling.py                spelling-tolerant alias patterns, numbers after a body name (§7.1)
│   ├── parser_llm.py              LLM reading: validate, ground, resolve (§7.4)
│   ├── llm_providers.py           the Gemini call and its model fallback (§7.4)
│   ├── llm_merge.py               merge an LLM reading with the rules parser's (§7.4)
│   ├── engine.py                  evaluate() → report (§8)
│   ├── cli.py                     python -m kitwise … (§9)
│   └── server.py                  router handle() + serve() (§10)
├── scripts/
│   ├── build_graph.py             §6.3
│   ├── check_readme.py            §13.2
│   ├── smoke_api.py               §14, Phase 5
│   ├── compare_readers.py         §7.4: score readers on held-out listings
│   ├── serve_bolt.sh              §12.3: Relate as a Bolt server for Neo4j Browser
│   ├── check_bolt.py              §12.3: standard-library Bolt handshake check
│   ├── push_to_neo4j.sh           §12.4: optional, owner-run push to Sandbox/Aura
│   ├── render_graph_snapshot.py   §12.5: optional, owner-run NVL snapshot
│   └── smoke_fresh_clone.sh       §14, Phase 9
├── tests/
│   ├── golden/parsed_listings.json   §15.1
│   ├── golden/kits.json              §15.2
│   ├── fixtures/dummy.env            §14 Phase 8: fake credentials for the dry-run push gate
│   ├── fixtures/reader_cases.json    §7.4: 80 held-out listings and their right answers
│   ├── test_store.py   test_parser.py   test_engine.py   test_cli.py
│   ├── test_server.py  test_llm.py      test_web_assets.py
│   ├── test_negation.py  test_spelling.py  test_start.py  test_gemini.py
│   └── test_browser_queries.py       §15.6
└── web/
    ├── index.html   app.js   graph.js   styles.css   (§11; no external URLs)
```

---

## 4. Graph model

### 4.1 Node labels

Every product node carries `:Product` plus exactly one kind label.

| Label | Key | Properties |
|---|---|---|
| `Product:Body` | `id` | `kind:'body'`, `name`, `used_price_usd:FLOAT`, `generic:false`, `usb_charging:BOOLEAN` (null = unknown), `mount_id` (the body's own mount), `screw_drive_af:BOOLEAN` (true = the body drives screw-drive AF lenses; null or false = it does not), `af_p:'full'\|'limited'\|'none'` (how a Nikon F body handles AF-P lenses; null on other mounts) |
| `Product:Lens` | `id` | `kind:'lens'`, `name`, `used_price_usd`, `generic:false`, `focus_motor:'in_lens'\|'screw_drive'\|'af_p'` (`af_p`: a stepping motor that only some bodies can drive) |
| `Product:Adapter` | `id` | `kind:'adapter'`, `name`, `used_price_usd`, `generic:false`, `af_support:'full'\|'limited'\|'in_lens_motor_only'` |
| `Product:Battery` | `id` | `kind:'battery'`, `name`, `used_price_usd`, `generic:false`, `usb_charge:BOOLEAN` (false = this battery cannot be charged inside a camera over USB; null = it can, when the body supports USB charging) |
| `Product:Charger` | `id` | `kind:'charger'`, `name`, `used_price_usd`, `generic:false` |
| `Product:MemoryCard` | `id` | `kind:'memory_card'`, `name`, `used_price_usd`, `generic:BOOLEAN` |
| `Brand` | `id` | `name`, `keywords:LIST<STRING>` (used for unknown-brand detection) |
| `Mount` | `id` | `name`, `keywords:LIST<STRING>` (used to resolve ambiguous mentions from mount hints) |
| `SensorFormat` | `id` | `name` |
| `BatteryStandard` | `id` | `name` |
| `CardFormat` | `id` | `name` |
| `SpeedClass` | `id` | `name` (`v10` "Class 10 / U1 / V10", `v30` "U3 / V30", `v60` "V60", `v90` "V90") |
| `Alias` | `text` | `text` is the **normalized** alias (§7.1 `normalize`) |
| `Listing` | `id` | `title`, `raw_text`, `price_usd:FLOAT` (absent if unpriced), `parser`, `source`, `excluded:LIST<STRING>` |
| `UnresolvedMention` | `id` | `text`, `kind_hint` (nullable), `reason` |
| `Kit` | `id` | `name`, `blurb` |

### 4.2 Relationships

| Type | From → To | Properties | Meaning |
|---|---|---|---|
| `MADE_BY` | Product → Brand | | maker |
| `HAS_MOUNT` | Body/Lens → Mount | | physical mount; a Canon APS-C DSLR (EF-S) also has one to Canon EF, because EF lenses mount on it natively (`also_mounts` in the catalog) |
| `HAS_SENSOR` | Body → SensorFormat | | sensor size |
| `COVERS` | Lens → SensorFormat | | image circle |
| `IMAGE_CIRCLE_COVERS` | SensorFormat → SensorFormat | | a circle for A also covers B (FF→FF, FF→APS-C, APS-C→APS-C) |
| `FITS_BODY_MOUNT` | Adapter → Mount | | body side of the adapter |
| `ACCEPTS_LENS_MOUNT` | Adapter → Mount | | lens side of the adapter |
| `USES_BATTERY` | Body → BatteryStandard | | battery family |
| `IS_STANDARD` | Battery → BatteryStandard | | battery family |
| `SUPPORTS_BATTERY` | Body → Battery | `level:'full'\|'limited'` | supported battery models when the family alone is insufficient |
| `CHARGES` | Charger → BatteryStandard | | charger family |
| `ACCEPTS_CARD` | Body → CardFormat | | card slots |
| `IS_FORMAT` | MemoryCard → CardFormat | | card type |
| `RATED` | MemoryCard → SpeedClass | | the card's video speed rating (SD cards only; absent = unknown) |
| `MEETS` | SpeedClass → SpeedClass | | a faster class also meets the slower one (V90→V60→V30→V10) |
| `NEEDS_FOR_4K` | Body → SpeedClass | | minimum SD speed for the body's standard 4K recording (absent = no 4K or no SD slot) |
| `ALIAS_OF` | Alias → Product | | 2+ edges on one alias = ambiguous |
| `OFFERS` | Listing → Product | `position:INT`, `includes:LIST<STRING>` | a listing sells this product; `includes` holds accessory kinds bundled with a body |
| `HAS_UNRESOLVED` | Listing → UnresolvedMention | | a mention the parser refused to guess |
| `CANDIDATE` | UnresolvedMention → Product | | the possible products behind an ambiguous mention |
| `SUGGESTED` | UnresolvedMention → Product | `rank:INT` | "Did you mean …?" suggestions for a mention that matched no product (§7.2, step 5) |
| `INCLUDES` | Kit → Listing | `position:INT` | demo kit membership |

### 4.3 What the graph encodes (compatibility semantics)

- **Direct fit:** `(Body)-[:HAS_MOUNT]->(m)<-[:HAS_MOUNT]-(Lens)`.
- **Adapter fit:** `(Body)-[:HAS_MOUNT]->(:Mount)<-[:FITS_BODY_MOUNT]-(Adapter)-[:ACCEPTS_LENS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(Lens)`.
- **Coverage:** `(Lens)-[:COVERS]->(:SensorFormat)-[:IMAGE_CIRCLE_COVERS]->(:SensorFormat)<-[:HAS_SENSOR]-(Body)`. Without this path the camera shoots in crop mode, which gives the `crop_mode` caveat.
- **Autofocus through an adapter:**
  - `af_support='limited'` gives the `af_limited` caveat.
  - `'in_lens_motor_only'` with a lens whose `focus_motor='screw_drive'` gives `manual_focus_only`.
- **Autofocus on a body without an AF motor:** a screw-drive lens mounted directly on a body whose `screw_drive_af` is not true (the Nikon D3x00 and D5x00 series) also gives `manual_focus_only`.
- **AF-P lenses on Nikon F bodies:** `af_p='full'` works normally; `'limited'` gives the `af_p_limited` caveat (current firmware needed, some lens controls such as VR on or off may not work); `'none'` means the body cannot focus the lens at all, even manually, so the lens does not fit that body (the lens requirement has no direct route, the lens is listed as incompatible, and the body is not suggested for it). The FTZ adapters drive AF-P lenses normally.
- **Cheapest lens fix:** never a lens that would be manual focus only on that body, either directly or through the adapter already in the kit, and an AF-P lens only for a body with `af_p='full'`.
- **Battery:** follow `(Body)-[:USES_BATTERY]->(s)<-[:IS_STANDARD]-(Battery)`. If the body has `SUPPORTS_BATTERY` edges, the battery must also have that edge. Limited support gives `WARN`. A bundled battery of unknown model gives `UNKNOWN` for those bodies.
- **Charging:**
  - `OK` if a kit charger `CHARGES` the body's battery standard, or a charger is included in the body's listing.
  - `WARN` if there is no charger but `usb_charging = true`.
  - `MISSING` instead when the kit's only batteries for that body have `usb_charge = false` (the original LP-E6, the original EN-EL15 and the EN-EL15a) and no battery comes with the body: they cannot be charged in the camera, so a charger is needed.
  - `UNKNOWN` if `usb_charging` is null, or an unidentified charger is mentioned.
  - `MISSING` otherwise.
- **Memory card:** follow `(Body)-[:ACCEPTS_CARD]->(f)<-[:IS_FORMAT]-(MemoryCard)`. A bundled card of unknown format gives `UNKNOWN` when the kit has no confirmed compatible card.
- **Card speed for 4K video** applies only to SD cards in bodies with a `NEEDS_FOR_4K` edge:
  - Fast enough: `(MemoryCard)-[:RATED]->(:SpeedClass)-[:MEETS*0..3]->(required)<-[:NEEDS_FOR_4K]-(Body)`.
  - Rated, but no such path: the `too_slow_for_4k` caveat. A compatible card with no rating gives the `speed_unknown` caveat.
  - Either caveat makes the memory-card requirement `WARN`, not `MISSING`: the card works for photos.
  - CompactFlash cards are checked the same way as SD cards: an unrated CF card on a 4K body gives `speed_unknown`.
  - The cheapest-fix query only suggests SD and CF cards that meet the body's 4K minimum. XQD and CFexpress cards always qualify.

### 4.4 Constraints

Eleven uniqueness constraints: Product, Brand, Mount, SensorFormat, BatteryStandard, CardFormat, SpeedClass, Listing, UnresolvedMention and Kit on `id`, and Alias on `text`. The statements are in §6.2.

### 4.5 Expected counts (gate values)

| Nodes per label | | Relationships per type | |
|---|---|---|---|
| Adapter | 9 | ACCEPTS_CARD | 140 |
| Alias | 1357 | ACCEPTS_LENS_MOUNT | 12 |
| Battery | 19 | ALIAS_OF | 1383 |
| BatteryStandard | 15 | CANDIDATE | 2 |
| Body | 107 | CHARGES | 15 |
| Brand | 17 | COVERS | 141 |
| CardFormat | 5 | FITS_BODY_MOUNT | 9 |
| Charger | 15 | HAS_MOUNT | 261 |
| Kit | 8 | HAS_SENSOR | 107 |
| Lens | 141 | HAS_UNRESOLVED | 3 |
| Listing | 14 | IMAGE_CIRCLE_COVERS | 3 |
| MemoryCard | 19 | INCLUDES | 16 |
| Mount | 8 | IS_FORMAT | 19 |
| Product | 310 | IS_STANDARD | 19 |
| SensorFormat | 2 | MADE_BY | 310 |
| SpeedClass | 4 | MEETS | 3 |
| UnresolvedMention | 3 | NEEDS_FOR_4K | 78 |
| **Total distinct nodes** | **1743** | OFFERS | 19 |
| | | RATED | 9 |
| | | SUGGESTED | 5 |
| | | SUPPORTS_BATTERY | 12 |
| | | USES_BATTERY | 107 |
| | | **Total relationships** | **2673** |

---

## 5. Seed data (copy exactly)

### 5.1 `data/seed/catalog.json`

```json
{
  "brands": [
    {"id": "sony", "name": "Sony", "keywords": ["sony"]},
    {"id": "canon", "name": "Canon", "keywords": ["canon"]},
    {"id": "nikon", "name": "Nikon", "keywords": ["nikon", "nikkor"]},
    {"id": "fujifilm", "name": "Fujifilm", "keywords": ["fujifilm", "fuji", "fujinon"]},
    {"id": "sigma", "name": "Sigma", "keywords": ["sigma"]},
    {"id": "tamron", "name": "Tamron", "keywords": ["tamron"]},
    {"id": "sandisk", "name": "SanDisk", "keywords": ["sandisk"]},
    {"id": "kingston", "name": "Kingston", "keywords": ["kingston"]},
    {"id": "prograde", "name": "ProGrade Digital", "keywords": ["prograde"]},
    {"id": "fringer", "name": "Fringer", "keywords": ["fringer"]},
    {"id": "metabones", "name": "Metabones", "keywords": ["metabones"]},
    {"id": "viltrox", "name": "Viltrox", "keywords": ["viltrox"]},
    {"id": "samyang", "name": "Samyang", "keywords": ["samyang", "rokinon"]},
    {"id": "lexar", "name": "Lexar", "keywords": ["lexar"]},
    {"id": "panasonic", "name": "Panasonic", "keywords": ["panasonic", "lumix"]},
    {"id": "om-system", "name": "OM System", "keywords": ["olympus", "om system"]},
    {"id": "generic", "name": "Unbranded", "keywords": []}
  ],
  "mounts": [
    {"id": "sony-e", "name": "Sony E", "keywords": ["sony e", "e mount", "e-mount", "fe mount", "for sony"]},
    {"id": "canon-rf", "name": "Canon RF", "keywords": ["rf mount", "rf-mount", "canon rf", "for canon", "rf"]},
    {"id": "canon-ef", "name": "Canon EF", "keywords": ["ef mount", "ef-mount", "canon ef", "for canon", "ef"]},
    {"id": "canon-ef-s", "name": "Canon EF-S", "keywords": ["ef-s mount", "canon ef-s", "for canon"]},
    {"id": "canon-ef-m", "name": "Canon EF-M", "keywords": ["ef-m mount", "canon ef-m", "for canon"]},
    {"id": "nikon-z", "name": "Nikon Z", "keywords": ["z mount", "z-mount", "nikon z", "for nikon"]},
    {"id": "nikon-f", "name": "Nikon F", "keywords": ["f mount", "f-mount", "nikon f", "for nikon"]},
    {"id": "fujifilm-x", "name": "Fujifilm X", "keywords": ["fujifilm x", "fuji x", "x mount", "x-mount", "for fuji", "for fujifilm"]}
  ],
  "sensor_formats": [
    {"id": "full-frame", "name": "Full frame"},
    {"id": "aps-c", "name": "APS-C"}
  ],
  "image_circle_covers": [
    ["full-frame", "full-frame"],
    ["full-frame", "aps-c"],
    ["aps-c", "aps-c"]
  ],
  "battery_standards": [
    {"id": "sony-np-fz100", "name": "Sony NP-FZ100"},
    {"id": "sony-np-fw50", "name": "Sony NP-FW50"},
    {"id": "canon-lp-e6", "name": "Canon LP-E6 family"},
    {"id": "canon-lp-e17", "name": "Canon LP-E17"},
    {"id": "nikon-en-el15", "name": "Nikon EN-EL15 family"},
    {"id": "nikon-en-el25", "name": "Nikon EN-EL25 family"},
    {"id": "fujifilm-np-w126", "name": "Fujifilm NP-W126 family"},
    {"id": "fujifilm-np-w235", "name": "Fujifilm NP-W235"},
    {"id": "canon-lp-e19", "name": "Canon LP-E19"},
    {"id": "nikon-en-el18", "name": "Nikon EN-EL18 family"},
    {"id": "sony-np-sa100", "name": "Sony NP-SA100"},
    {"id": "canon-lp-e8", "name": "Canon LP-E8"},
    {"id": "canon-lp-e10", "name": "Canon LP-E10"},
    {"id": "canon-lp-e12", "name": "Canon LP-E12"},
    {"id": "nikon-en-el14", "name": "Nikon EN-EL14 family"}
  ],
  "card_formats": [
    {"id": "sd", "name": "SD / SDHC / SDXC"},
    {"id": "xqd", "name": "XQD"},
    {"id": "cfexpress-b", "name": "CFexpress Type B"},
    {"id": "cfexpress-a", "name": "CFexpress Type A"},
    {"id": "cf", "name": "CompactFlash"}
  ],
  "speed_classes": [
    {"id": "v10", "name": "Class 10 / U1 / V10"},
    {"id": "v30", "name": "U3 / V30"},
    {"id": "v60", "name": "V60"},
    {"id": "v90", "name": "V90"}
  ],
  "speed_class_meets": [
    ["v90", "v60"],
    ["v60", "v30"],
    ["v30", "v10"]
  ],
  "bodies": [
    {"id": "sony-a6000", "brand": "sony", "name": "Sony a6000", "used_price_usd": 390, "used_price_low_usd": 330, "used_price_high_usd": 460, "price_basis": "market", "mount": "sony-e", "sensor": "aps-c", "battery": "sony-np-fw50", "cards": ["sd"], "usb_charging": true, "sd_4k_min": null, "aliases": ["sony a6000", "a6000", "ilce-6000", "alpha 6000"]},
    {"id": "sony-a6100", "brand": "sony", "name": "Sony a6100", "used_price_usd": 570, "used_price_low_usd": 480, "used_price_high_usd": 660, "price_basis": "market", "mount": "sony-e", "sensor": "aps-c", "battery": "sony-np-fw50", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony a6100", "a6100", "ilce-6100", "alpha 6100"]},
    {"id": "sony-a6400", "brand": "sony", "name": "Sony a6400", "used_price_usd": 710, "used_price_low_usd": 600, "used_price_high_usd": 820, "price_basis": "market", "mount": "sony-e", "sensor": "aps-c", "battery": "sony-np-fw50", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony a6400", "a6400", "ilce-6400", "alpha 6400"]},
    {"id": "sony-a6600", "brand": "sony", "name": "Sony a6600", "used_price_usd": 890, "used_price_low_usd": 750, "used_price_high_usd": 1050, "price_basis": "market", "mount": "sony-e", "sensor": "aps-c", "battery": "sony-np-fz100", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony a6600", "a6600", "ilce-6600", "alpha 6600"]},
    {"id": "sony-zv-e10", "brand": "sony", "name": "Sony ZV-E10", "used_price_usd": 550, "used_price_low_usd": 460, "used_price_high_usd": 640, "price_basis": "market", "mount": "sony-e", "sensor": "aps-c", "battery": "sony-np-fw50", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony zv-e10", "zv-e10", "zve10"]},
    {"id": "sony-a7-ii", "brand": "sony", "name": "Sony a7 II", "used_price_usd": 470, "used_price_low_usd": 400, "used_price_high_usd": 550, "price_basis": "market", "mount": "sony-e", "sensor": "full-frame", "battery": "sony-np-fw50", "cards": ["sd"], "usb_charging": true, "sd_4k_min": null, "aliases": ["sony a7 ii", "sony a7ii", "a7 ii", "a7ii", "a7m2", "ilce-7m2", "alpha 7 ii", "a7 mark ii"]},
    {"id": "sony-a7-iii", "brand": "sony", "name": "Sony a7 III", "used_price_usd": 980, "used_price_low_usd": 830, "used_price_high_usd": 1150, "price_basis": "market", "mount": "sony-e", "sensor": "full-frame", "battery": "sony-np-fz100", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony a7 iii", "sony a7iii", "a7 iii", "a7iii", "a7m3", "ilce-7m3", "alpha 7 iii", "a7 mark iii"]},
    {"id": "sony-a7-iv", "brand": "sony", "name": "Sony a7 IV", "used_price_usd": 1700, "used_price_low_usd": 1400, "used_price_high_usd": 1950, "price_basis": "market", "mount": "sony-e", "sensor": "full-frame", "battery": "sony-np-fz100", "cards": ["sd", "cfexpress-a"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony a7 iv", "sony a7iv", "a7 iv", "a7iv", "a7m4", "ilce-7m4", "alpha 7 iv", "a7 mark iv"]},
    {"id": "sony-a7c", "brand": "sony", "name": "Sony a7C", "used_price_usd": 1050, "used_price_low_usd": 900, "used_price_high_usd": 1250, "price_basis": "market", "mount": "sony-e", "sensor": "full-frame", "battery": "sony-np-fz100", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony a7c", "a7c", "ilce-7c", "alpha 7c"]},
    {"id": "canon-eos-r6", "brand": "canon", "name": "Canon EOS R6", "used_price_usd": 1400, "used_price_low_usd": 1150, "used_price_high_usd": 1650, "price_basis": "market", "mount": "canon-rf", "sensor": "full-frame", "battery": "canon-lp-e6", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["canon eos r6", "canon r6", "eos r6"]},
    {"id": "canon-eos-r6-ii", "brand": "canon", "name": "Canon EOS R6 Mark II", "used_price_usd": 1750, "used_price_low_usd": 1500, "used_price_high_usd": 2050, "price_basis": "market", "mount": "canon-rf", "sensor": "full-frame", "battery": "canon-lp-e6", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["canon eos r6 mark ii", "canon r6 mark ii", "eos r6 mark ii", "r6 mark ii", "canon r6 mk ii", "r6 mk ii", "r6 mkii", "eos r6 ii", "r6 ii", "r6m2"]},
    {"id": "canon-eos-rp", "brand": "canon", "name": "Canon EOS RP", "used_price_usd": 530, "used_price_low_usd": 450, "used_price_high_usd": 610, "price_basis": "market", "mount": "canon-rf", "sensor": "full-frame", "battery": "canon-lp-e17", "cards": ["sd"], "usb_charging": null, "sd_4k_min": "v30", "aliases": ["canon eos rp", "canon rp", "eos rp"]},
    {"id": "canon-eos-r10", "brand": "canon", "name": "Canon EOS R10", "used_price_usd": 900, "used_price_low_usd": 760, "used_price_high_usd": 1050, "price_basis": "market", "mount": "canon-rf", "sensor": "aps-c", "battery": "canon-lp-e17", "cards": ["sd"], "usb_charging": null, "sd_4k_min": "v30", "aliases": ["canon eos r10", "canon r10", "eos r10"]},
    {"id": "nikon-z5", "brand": "nikon", "name": "Nikon Z5", "used_price_usd": 710, "used_price_low_usd": 600, "used_price_high_usd": 820, "price_basis": "market", "mount": "nikon-z", "sensor": "full-frame", "battery": "nikon-en-el15", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["nikon z5", "nikon z 5", "z5"]},
    {"id": "nikon-z6", "brand": "nikon", "name": "Nikon Z6", "used_price_usd": 660, "used_price_low_usd": 560, "used_price_high_usd": 770, "price_basis": "market", "mount": "nikon-z", "sensor": "full-frame", "battery": "nikon-en-el15", "cards": ["xqd", "cfexpress-b"], "usb_charging": true, "sd_4k_min": null, "aliases": ["nikon z6", "nikon z 6", "z6"]},
    {"id": "nikon-z6-ii", "brand": "nikon", "name": "Nikon Z6 II", "used_price_usd": 970, "used_price_low_usd": 820, "used_price_high_usd": 1150, "price_basis": "market", "mount": "nikon-z", "sensor": "full-frame", "battery": "nikon-en-el15", "cards": ["xqd", "cfexpress-b", "sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["nikon z6 ii", "nikon z 6 ii", "nikon z6ii", "z6 ii", "z6ii"]},
    {"id": "nikon-z7", "brand": "nikon", "name": "Nikon Z7", "used_price_usd": 1100, "used_price_low_usd": 920, "used_price_high_usd": 1250, "price_basis": "market", "mount": "nikon-z", "sensor": "full-frame", "battery": "nikon-en-el15", "cards": ["xqd", "cfexpress-b"], "usb_charging": true, "sd_4k_min": null, "aliases": ["nikon z7", "nikon z 7", "z7"]},
    {"id": "nikon-z50", "brand": "nikon", "name": "Nikon Z50", "used_price_usd": 490, "used_price_low_usd": 410, "used_price_high_usd": 570, "price_basis": "market", "mount": "nikon-z", "sensor": "aps-c", "battery": "nikon-en-el25", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["nikon z50", "nikon z 50", "z50"]},
    {"id": "nikon-zfc", "brand": "nikon", "name": "Nikon Zfc", "used_price_usd": 650, "used_price_low_usd": 540, "used_price_high_usd": 750, "price_basis": "market", "mount": "nikon-z", "sensor": "aps-c", "battery": "nikon-en-el25", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["nikon zfc", "nikon z fc", "zfc", "z fc"]},
    {"id": "fujifilm-x-t2", "brand": "fujifilm", "name": "Fujifilm X-T2", "used_price_usd": 590, "used_price_low_usd": 500, "used_price_high_usd": 680, "price_basis": "market", "mount": "fujifilm-x", "sensor": "aps-c", "battery": "fujifilm-np-w126", "cards": ["sd"], "usb_charging": false, "sd_4k_min": "v30", "aliases": ["fujifilm x-t2", "fuji x-t2", "fujifilm xt2", "fuji xt2", "x-t2", "xt2"]},
    {"id": "fujifilm-x-t3", "brand": "fujifilm", "name": "Fujifilm X-T3", "used_price_usd": 790, "used_price_low_usd": 670, "used_price_high_usd": 920, "price_basis": "market", "mount": "fujifilm-x", "sensor": "aps-c", "battery": "fujifilm-np-w126", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["fujifilm x-t3", "fuji x-t3", "fujifilm xt3", "fuji xt3", "x-t3", "xt3"]},
    {"id": "fujifilm-x-t4", "brand": "fujifilm", "name": "Fujifilm X-T4", "used_price_usd": 1100, "used_price_low_usd": 910, "used_price_high_usd": 1250, "price_basis": "market", "mount": "fujifilm-x", "sensor": "aps-c", "battery": "fujifilm-np-w235", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["fujifilm x-t4", "fuji x-t4", "fujifilm xt4", "fuji xt4", "x-t4", "xt4"]},
    {"id": "fujifilm-x-t30", "brand": "fujifilm", "name": "Fujifilm X-T30", "used_price_usd": 660, "used_price_low_usd": 560, "used_price_high_usd": 770, "price_basis": "market", "mount": "fujifilm-x", "sensor": "aps-c", "battery": "fujifilm-np-w126", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["fujifilm x-t30", "fuji x-t30", "fujifilm xt30", "fuji xt30", "x-t30", "xt30"]},
    {"id": "fujifilm-x-s10", "brand": "fujifilm", "name": "Fujifilm X-S10", "used_price_usd": 830, "used_price_low_usd": 700, "used_price_high_usd": 950, "price_basis": "market", "mount": "fujifilm-x", "sensor": "aps-c", "battery": "fujifilm-np-w126", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["fujifilm x-s10", "fuji x-s10", "fujifilm xs10", "fuji xs10", "x-s10", "xs10"]},
    {"id": "canon-eos-r", "brand": "canon", "name": "Canon EOS R", "used_price_usd": 770, "used_price_low_usd": 650, "used_price_high_usd": 890, "price_basis": "market", "mount": "canon-rf", "sensor": "full-frame", "battery": "canon-lp-e6", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["canon eos r", "eos r body", "canon r body"]},
    {"id": "canon-eos-r5", "brand": "canon", "name": "Canon EOS R5", "used_price_usd": 2000, "used_price_low_usd": 1700, "used_price_high_usd": 2350, "price_basis": "market", "mount": "canon-rf", "sensor": "full-frame", "battery": "canon-lp-e6", "cards": ["cfexpress-b", "sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["canon eos r5", "canon r5", "eos r5"]},
    {"id": "canon-eos-r5-ii", "brand": "canon", "name": "Canon EOS R5 Mark II", "used_price_usd": 3450, "used_price_low_usd": 2900, "used_price_high_usd": 4000, "price_basis": "market", "mount": "canon-rf", "sensor": "full-frame", "battery": "canon-lp-e6", "cards": ["cfexpress-b", "sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["canon eos r5 mark ii", "canon r5 mark ii", "eos r5 mark ii", "r5 mark ii", "canon r5 mk ii", "r5 mk ii", "r5 mkii", "eos r5 ii", "r5 ii", "r5m2"]},
    {"id": "canon-eos-r6-iii", "brand": "canon", "name": "Canon EOS R6 Mark III", "used_price_usd": 2500, "used_price_low_usd": 2100, "used_price_high_usd": 2900, "price_basis": "market", "mount": "canon-rf", "sensor": "full-frame", "battery": "canon-lp-e6", "cards": ["cfexpress-b", "sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["canon eos r6 mark iii", "canon r6 mark iii", "eos r6 mark iii", "r6 mark iii", "canon r6 mk iii", "r6 mk iii", "r6 mkiii", "eos r6 iii", "r6 iii", "r6m3"]},
    {"id": "canon-eos-r3", "brand": "canon", "name": "Canon EOS R3", "used_price_usd": 3150, "used_price_low_usd": 2650, "used_price_high_usd": 3650, "price_basis": "market", "mount": "canon-rf", "sensor": "full-frame", "battery": "canon-lp-e19", "cards": ["cfexpress-b", "sd"], "usb_charging": null, "sd_4k_min": "v30", "aliases": ["canon eos r3", "canon r3", "eos r3"]},
    {"id": "canon-eos-r1", "brand": "canon", "name": "Canon EOS R1", "used_price_usd": 5400, "used_price_low_usd": 5000, "used_price_high_usd": 5800, "price_basis": "estimate", "mount": "canon-rf", "sensor": "full-frame", "battery": "canon-lp-e19", "cards": ["cfexpress-b"], "usb_charging": null, "sd_4k_min": null, "aliases": ["canon eos r1", "canon r1", "eos r1"]},
    {"id": "canon-eos-r8", "brand": "canon", "name": "Canon EOS R8", "used_price_usd": 1150, "used_price_low_usd": 970, "used_price_high_usd": 1350, "price_basis": "market", "mount": "canon-rf", "sensor": "full-frame", "battery": "canon-lp-e17", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["canon eos r8", "canon r8", "eos r8"]},
    {"id": "canon-eos-r7", "brand": "canon", "name": "Canon EOS R7", "used_price_usd": 1350, "used_price_low_usd": 1100, "used_price_high_usd": 1550, "price_basis": "market", "mount": "canon-rf", "sensor": "aps-c", "battery": "canon-lp-e6", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["canon eos r7", "canon r7", "eos r7"]},
    {"id": "canon-eos-r50", "brand": "canon", "name": "Canon EOS R50", "used_price_usd": 620, "used_price_low_usd": 530, "used_price_high_usd": 720, "price_basis": "market", "mount": "canon-rf", "sensor": "aps-c", "battery": "canon-lp-e17", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["canon eos r50", "canon r50", "eos r50"]},
    {"id": "canon-eos-r50-v", "brand": "canon", "name": "Canon EOS R50 V", "used_price_usd": 520, "used_price_low_usd": 440, "used_price_high_usd": 610, "price_basis": "market", "mount": "canon-rf", "sensor": "aps-c", "battery": "canon-lp-e17", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["canon eos r50 v", "canon r50 v", "eos r50 v", "r50 v", "r50v"]},
    {"id": "canon-eos-r100", "brand": "canon", "name": "Canon EOS R100", "used_price_usd": 330, "used_price_low_usd": 280, "used_price_high_usd": 380, "price_basis": "market", "mount": "canon-rf", "sensor": "aps-c", "battery": "canon-lp-e17", "cards": ["sd"], "usb_charging": false, "sd_4k_min": "v30", "aliases": ["canon eos r100", "canon r100", "eos r100"]},
    {"id": "nikon-z7-ii", "brand": "nikon", "name": "Nikon Z7 II", "used_price_usd": 1400, "used_price_low_usd": 1150, "used_price_high_usd": 1650, "price_basis": "market", "mount": "nikon-z", "sensor": "full-frame", "battery": "nikon-en-el15", "cards": ["xqd", "cfexpress-b", "sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["nikon z7 ii", "nikon z 7 ii", "nikon z7ii", "z7 ii", "z7ii"]},
    {"id": "nikon-z6-iii", "brand": "nikon", "name": "Nikon Z6 III", "used_price_usd": 1850, "used_price_low_usd": 1550, "used_price_high_usd": 2200, "price_basis": "market", "mount": "nikon-z", "sensor": "full-frame", "battery": "nikon-en-el15", "cards": ["xqd", "cfexpress-b", "sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["nikon z6 iii", "nikon z 6 iii", "nikon z6iii", "z6 iii", "z6iii"]},
    {"id": "nikon-z5-ii", "brand": "nikon", "name": "Nikon Z5 II", "used_price_usd": 1450, "used_price_low_usd": 1350, "used_price_high_usd": 1600, "price_basis": "estimate", "mount": "nikon-z", "sensor": "full-frame", "battery": "nikon-en-el15", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["nikon z5 ii", "nikon z 5 ii", "nikon z5ii", "z5 ii", "z5ii"]},
    {"id": "nikon-zf", "brand": "nikon", "name": "Nikon Zf", "used_price_usd": 1600, "used_price_low_usd": 1350, "used_price_high_usd": 1850, "price_basis": "market", "mount": "nikon-z", "sensor": "full-frame", "battery": "nikon-en-el15", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["nikon zf", "nikon z f"]},
    {"id": "nikon-z8", "brand": "nikon", "name": "Nikon Z8", "used_price_usd": 2900, "used_price_low_usd": 2400, "used_price_high_usd": 3350, "price_basis": "market", "mount": "nikon-z", "sensor": "full-frame", "battery": "nikon-en-el15", "cards": ["xqd", "cfexpress-b", "sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["nikon z8", "nikon z 8", "z8"]},
    {"id": "nikon-z9", "brand": "nikon", "name": "Nikon Z9", "used_price_usd": 3600, "used_price_low_usd": 3000, "used_price_high_usd": 4150, "price_basis": "market", "mount": "nikon-z", "sensor": "full-frame", "battery": "nikon-en-el18", "cards": ["xqd", "cfexpress-b"], "usb_charging": true, "sd_4k_min": null, "aliases": ["nikon z9", "nikon z 9", "z9"]},
    {"id": "nikon-z30", "brand": "nikon", "name": "Nikon Z30", "used_price_usd": 410, "used_price_low_usd": 350, "used_price_high_usd": 480, "price_basis": "market", "mount": "nikon-z", "sensor": "aps-c", "battery": "nikon-en-el25", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["nikon z30", "nikon z 30", "z30"]},
    {"id": "nikon-z50-ii", "brand": "nikon", "name": "Nikon Z50 II", "used_price_usd": 750, "used_price_low_usd": 680, "used_price_high_usd": 820, "price_basis": "estimate", "mount": "nikon-z", "sensor": "aps-c", "battery": "nikon-en-el25", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["nikon z50 ii", "nikon z 50 ii", "nikon z50ii", "z50 ii", "z50ii"]},
    {"id": "sony-a7-v", "brand": "sony", "name": "Sony a7 V", "used_price_usd": 2700, "used_price_low_usd": 2250, "used_price_high_usd": 3100, "price_basis": "market", "mount": "sony-e", "sensor": "full-frame", "battery": "sony-np-fz100", "cards": ["cfexpress-a", "sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony a7 v", "sony a7v", "a7 v", "a7v", "a7m5", "ilce-7m5", "alpha 7 v", "a7 mark v"]},
    {"id": "sony-a7c-ii", "brand": "sony", "name": "Sony a7C II", "used_price_usd": 1850, "used_price_low_usd": 1550, "used_price_high_usd": 2150, "price_basis": "market", "mount": "sony-e", "sensor": "full-frame", "battery": "sony-np-fz100", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony a7c ii", "sony a7cii", "a7c ii", "a7cii", "a7cm2", "ilce-7cm2", "alpha 7c ii"]},
    {"id": "sony-a7cr", "brand": "sony", "name": "Sony a7CR", "used_price_usd": 2350, "used_price_low_usd": 1950, "used_price_high_usd": 2750, "price_basis": "market", "mount": "sony-e", "sensor": "full-frame", "battery": "sony-np-fz100", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony a7cr", "a7cr", "ilce-7cr", "alpha 7cr", "sony a7c r", "a7c r"]},
    {"id": "sony-a7r-iv", "brand": "sony", "name": "Sony a7R IV", "used_price_usd": 1650, "used_price_low_usd": 1350, "used_price_high_usd": 1900, "price_basis": "market", "mount": "sony-e", "sensor": "full-frame", "battery": "sony-np-fz100", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony a7r iv", "sony a7riv", "a7r iv", "a7riv", "a7rm4", "ilce-7rm4", "a7r mark iv", "alpha 7r iv", "a7r iva", "a7rm4a", "ilce-7rm4a"]},
    {"id": "sony-a7r-v", "brand": "sony", "name": "Sony a7R V", "used_price_usd": 2650, "used_price_low_usd": 2200, "used_price_high_usd": 3050, "price_basis": "market", "mount": "sony-e", "sensor": "full-frame", "battery": "sony-np-fz100", "cards": ["cfexpress-a", "sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony a7r v", "sony a7rv", "a7r v", "a7rv", "a7rm5", "ilce-7rm5", "a7r mark v", "alpha 7r v"]},
    {"id": "sony-a7r-vi", "brand": "sony", "name": "Sony a7R VI", "used_price_usd": 4200, "used_price_low_usd": 3550, "used_price_high_usd": 4850, "price_basis": "market", "mount": "sony-e", "sensor": "full-frame", "battery": "sony-np-sa100", "cards": ["cfexpress-a", "sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony a7r vi", "sony a7rvi", "a7r vi", "a7rvi", "a7rm6", "ilce-7rm6", "a7r mark vi", "alpha 7r vi"]},
    {"id": "sony-a7s-iii", "brand": "sony", "name": "Sony a7S III", "used_price_usd": 2650, "used_price_low_usd": 2200, "used_price_high_usd": 3050, "price_basis": "market", "mount": "sony-e", "sensor": "full-frame", "battery": "sony-np-fz100", "cards": ["cfexpress-a", "sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony a7s iii", "sony a7siii", "a7s iii", "a7siii", "a7sm3", "ilce-7sm3", "a7s mark iii", "alpha 7s iii"]},
    {"id": "sony-a9-ii", "brand": "sony", "name": "Sony a9 II", "used_price_usd": 1750, "used_price_low_usd": 1450, "used_price_high_usd": 2050, "price_basis": "market", "mount": "sony-e", "sensor": "full-frame", "battery": "sony-np-fz100", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony a9 ii", "sony a9ii", "a9 ii", "a9ii", "a9m2", "ilce-9m2", "a9 mark ii", "alpha 9 ii"]},
    {"id": "sony-a9-iii", "brand": "sony", "name": "Sony a9 III", "used_price_usd": 4700, "used_price_low_usd": 3950, "used_price_high_usd": 5400, "price_basis": "market", "mount": "sony-e", "sensor": "full-frame", "battery": "sony-np-fz100", "cards": ["cfexpress-a", "sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony a9 iii", "sony a9iii", "a9 iii", "a9iii", "a9m3", "ilce-9m3", "a9 mark iii", "alpha 9 iii"]},
    {"id": "sony-a1", "brand": "sony", "name": "Sony a1", "used_price_usd": 3250, "used_price_low_usd": 2750, "used_price_high_usd": 3750, "price_basis": "market", "mount": "sony-e", "sensor": "full-frame", "battery": "sony-np-fz100", "cards": ["cfexpress-a", "sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony a1", "sony alpha 1", "alpha 1", "ilce-1"]},
    {"id": "sony-a1-ii", "brand": "sony", "name": "Sony a1 II", "used_price_usd": 6000, "used_price_low_usd": 5050, "used_price_high_usd": 6900, "price_basis": "market", "mount": "sony-e", "sensor": "full-frame", "battery": "sony-np-fz100", "cards": ["cfexpress-a", "sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony a1 ii", "sony a1ii", "sony alpha 1 ii", "alpha 1 ii", "ilce-1m2", "a1 ii", "a1 mark ii"]},
    {"id": "sony-zv-e1", "brand": "sony", "name": "Sony ZV-E1", "used_price_usd": 1850, "used_price_low_usd": 1550, "used_price_high_usd": 2150, "price_basis": "market", "mount": "sony-e", "sensor": "full-frame", "battery": "sony-np-fz100", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony zv-e1", "zv-e1", "zve1"]},
    {"id": "sony-fx3", "brand": "sony", "name": "Sony FX3", "used_price_usd": 3700, "used_price_low_usd": 3150, "used_price_high_usd": 4300, "price_basis": "market", "mount": "sony-e", "sensor": "full-frame", "battery": "sony-np-fz100", "cards": ["cfexpress-a", "sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony fx3", "fx3", "ilme-fx3"]},
    {"id": "sony-a6700", "brand": "sony", "name": "Sony a6700", "used_price_usd": 1300, "used_price_low_usd": 1100, "used_price_high_usd": 1550, "price_basis": "market", "mount": "sony-e", "sensor": "aps-c", "battery": "sony-np-fz100", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony a6700", "a6700", "ilce-6700", "alpha 6700"]},
    {"id": "sony-zv-e10-ii", "brand": "sony", "name": "Sony ZV-E10 II", "used_price_usd": 970, "used_price_low_usd": 820, "used_price_high_usd": 1150, "price_basis": "market", "mount": "sony-e", "sensor": "aps-c", "battery": "sony-np-fz100", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony zv-e10 ii", "zv-e10 ii", "zv-e10ii", "zve10 ii", "zv-e10m2", "zv-e10 mark ii"]},
    {"id": "sony-fx30", "brand": "sony", "name": "Sony FX30", "used_price_usd": 1700, "used_price_low_usd": 1450, "used_price_high_usd": 2000, "price_basis": "market", "mount": "sony-e", "sensor": "aps-c", "battery": "sony-np-fz100", "cards": ["cfexpress-a", "sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["sony fx30", "fx30", "ilme-fx30"]},
    {"id": "fujifilm-x-t5", "brand": "fujifilm", "name": "Fujifilm X-T5", "used_price_usd": 1500, "used_price_low_usd": 1250, "used_price_high_usd": 1750, "price_basis": "market", "mount": "fujifilm-x", "sensor": "aps-c", "battery": "fujifilm-np-w235", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["fujifilm x-t5", "fuji x-t5", "fujifilm xt5", "fuji xt5", "x-t5", "xt5"]},
    {"id": "fujifilm-x-h2", "brand": "fujifilm", "name": "Fujifilm X-H2", "used_price_usd": 1650, "used_price_low_usd": 1350, "used_price_high_usd": 1900, "price_basis": "market", "mount": "fujifilm-x", "sensor": "aps-c", "battery": "fujifilm-np-w235", "cards": ["cfexpress-b", "sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["fujifilm x-h2", "fuji x-h2", "fujifilm xh2", "fuji xh2", "x-h2", "xh2"]},
    {"id": "fujifilm-x-h2s", "brand": "fujifilm", "name": "Fujifilm X-H2S", "used_price_usd": 2000, "used_price_low_usd": 1700, "used_price_high_usd": 2350, "price_basis": "market", "mount": "fujifilm-x", "sensor": "aps-c", "battery": "fujifilm-np-w235", "cards": ["cfexpress-b", "sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["fujifilm x-h2s", "fuji x-h2s", "fujifilm xh2s", "fuji xh2s", "x-h2s", "xh2s", "x-h2 s"]},
    {"id": "fujifilm-x-s20", "brand": "fujifilm", "name": "Fujifilm X-S20", "used_price_usd": 1300, "used_price_low_usd": 1050, "used_price_high_usd": 1500, "price_basis": "market", "mount": "fujifilm-x", "sensor": "aps-c", "battery": "fujifilm-np-w235", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["fujifilm x-s20", "fuji x-s20", "fujifilm xs20", "fuji xs20", "x-s20", "xs20"]},
    {"id": "fujifilm-x-t30-ii", "brand": "fujifilm", "name": "Fujifilm X-T30 II", "used_price_usd": 850, "used_price_low_usd": 720, "used_price_high_usd": 990, "price_basis": "market", "mount": "fujifilm-x", "sensor": "aps-c", "battery": "fujifilm-np-w126", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["fujifilm x-t30 ii", "fuji x-t30 ii", "fujifilm xt30 ii", "fuji xt30 ii", "x-t30 ii", "xt30 ii", "x-t30ii", "xt30ii"]},
    {"id": "fujifilm-x-t30-iii", "brand": "fujifilm", "name": "Fujifilm X-T30 III", "used_price_usd": 980, "used_price_low_usd": 830, "used_price_high_usd": 1150, "price_basis": "market", "mount": "fujifilm-x", "sensor": "aps-c", "battery": "fujifilm-np-w126", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["fujifilm x-t30 iii", "fuji x-t30 iii", "fujifilm xt30 iii", "fuji xt30 iii", "x-t30 iii", "xt30 iii", "x-t30iii", "xt30iii"]},
    {"id": "fujifilm-x-t50", "brand": "fujifilm", "name": "Fujifilm X-T50", "used_price_usd": 1350, "used_price_low_usd": 1100, "used_price_high_usd": 1600, "price_basis": "market", "mount": "fujifilm-x", "sensor": "aps-c", "battery": "fujifilm-np-w126", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["fujifilm x-t50", "fuji x-t50", "fujifilm xt50", "fuji xt50", "x-t50", "xt50"]},
    {"id": "fujifilm-x-e4", "brand": "fujifilm", "name": "Fujifilm X-E4", "used_price_usd": 940, "used_price_low_usd": 790, "used_price_high_usd": 1100, "price_basis": "market", "mount": "fujifilm-x", "sensor": "aps-c", "battery": "fujifilm-np-w126", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["fujifilm x-e4", "fuji x-e4", "fujifilm xe4", "fuji xe4", "x-e4", "xe4"]},
    {"id": "fujifilm-x-e5", "brand": "fujifilm", "name": "Fujifilm X-E5", "used_price_usd": 1450, "used_price_low_usd": 1200, "used_price_high_usd": 1700, "price_basis": "market", "mount": "fujifilm-x", "sensor": "aps-c", "battery": "fujifilm-np-w126", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["fujifilm x-e5", "fuji x-e5", "fujifilm xe5", "fuji xe5", "x-e5", "xe5"]},
    {"id": "fujifilm-x-m5", "brand": "fujifilm", "name": "Fujifilm X-M5", "used_price_usd": 720, "used_price_low_usd": 650, "used_price_high_usd": 800, "price_basis": "estimate", "mount": "fujifilm-x", "sensor": "aps-c", "battery": "fujifilm-np-w126", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["fujifilm x-m5", "fuji x-m5", "fujifilm xm5", "fuji xm5", "x-m5", "xm5"]},
    {"id": "fujifilm-x-pro3", "brand": "fujifilm", "name": "Fujifilm X-Pro3", "used_price_usd": 1750, "used_price_low_usd": 1450, "used_price_high_usd": 2000, "price_basis": "market", "mount": "fujifilm-x", "sensor": "aps-c", "battery": "fujifilm-np-w126", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["fujifilm x-pro3", "fuji x-pro3", "fujifilm xpro3", "fuji xpro3", "x-pro3", "xpro3", "x-pro 3"]},
    {"id": "fujifilm-x-h1", "brand": "fujifilm", "name": "Fujifilm X-H1", "used_price_usd": 660, "used_price_low_usd": 560, "used_price_high_usd": 760, "price_basis": "market", "mount": "fujifilm-x", "sensor": "aps-c", "battery": "fujifilm-np-w126", "cards": ["sd"], "usb_charging": null, "sd_4k_min": "v30", "aliases": ["fujifilm x-h1", "fuji x-h1", "fujifilm xh1", "fuji xh1", "x-h1", "xh1"]},
    {"id": "fujifilm-x-t200", "brand": "fujifilm", "name": "Fujifilm X-T200", "used_price_usd": 600, "used_price_low_usd": 510, "used_price_high_usd": 700, "price_basis": "market", "mount": "fujifilm-x", "sensor": "aps-c", "battery": "fujifilm-np-w126", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["fujifilm x-t200", "fuji x-t200", "fujifilm xt200", "fuji xt200", "x-t200", "xt200"]},
    {"id": "canon-eos-5d-ii", "brand": "canon", "name": "Canon EOS 5D Mark II", "used_price_usd": 240, "used_price_low_usd": 200, "used_price_high_usd": 280, "price_basis": "market", "mount": "canon-ef", "sensor": "full-frame", "battery": "canon-lp-e6", "cards": ["cf"], "usb_charging": false, "sd_4k_min": null, "aliases": ["canon eos 5d mark ii", "canon 5d mark ii", "eos 5d mark ii", "5d mark ii", "5d2"]},
    {"id": "canon-eos-5d-iii", "brand": "canon", "name": "Canon EOS 5D Mark III", "used_price_usd": 430, "used_price_low_usd": 360, "used_price_high_usd": 500, "price_basis": "market", "mount": "canon-ef", "sensor": "full-frame", "battery": "canon-lp-e6", "cards": ["cf", "sd"], "usb_charging": false, "sd_4k_min": null, "aliases": ["canon eos 5d mark iii", "canon 5d mark iii", "eos 5d mark iii", "5d mark iii", "5d3"]},
    {"id": "canon-eos-5d-iv", "brand": "canon", "name": "Canon EOS 5D Mark IV", "used_price_usd": 830, "used_price_low_usd": 700, "used_price_high_usd": 960, "price_basis": "market", "mount": "canon-ef", "sensor": "full-frame", "battery": "canon-lp-e6", "cards": ["cf", "sd"], "usb_charging": false, "sd_4k_min": "v90", "aliases": ["canon eos 5d mark iv", "canon 5d mark iv", "eos 5d mark iv", "5d mark iv", "5d4"]},
    {"id": "canon-eos-6d", "brand": "canon", "name": "Canon EOS 6D", "used_price_usd": 320, "used_price_low_usd": 270, "used_price_high_usd": 370, "price_basis": "market", "mount": "canon-ef", "sensor": "full-frame", "battery": "canon-lp-e6", "cards": ["sd"], "usb_charging": false, "sd_4k_min": null, "aliases": ["canon eos 6d", "canon 6d", "eos 6d", "6d"]},
    {"id": "canon-eos-6d-ii", "brand": "canon", "name": "Canon EOS 6D Mark II", "used_price_usd": 620, "used_price_low_usd": 520, "used_price_high_usd": 720, "price_basis": "market", "mount": "canon-ef", "sensor": "full-frame", "battery": "canon-lp-e6", "cards": ["sd"], "usb_charging": false, "sd_4k_min": null, "aliases": ["canon eos 6d mark ii", "canon 6d mark ii", "eos 6d mark ii", "6d mark ii", "6d2"]},
    {"id": "canon-eos-7d-ii", "brand": "canon", "name": "Canon EOS 7D Mark II", "used_price_usd": 510, "used_price_low_usd": 430, "used_price_high_usd": 590, "price_basis": "market", "mount": "canon-ef-s", "also_mounts": ["canon-ef"], "sensor": "aps-c", "battery": "canon-lp-e6", "cards": ["cf", "sd"], "usb_charging": false, "sd_4k_min": null, "aliases": ["canon eos 7d mark ii", "canon 7d mark ii", "eos 7d mark ii", "7d mark ii", "7d2"]},
    {"id": "canon-eos-90d", "brand": "canon", "name": "Canon EOS 90D", "used_price_usd": 800, "used_price_low_usd": 670, "used_price_high_usd": 920, "price_basis": "market", "mount": "canon-ef-s", "also_mounts": ["canon-ef"], "sensor": "aps-c", "battery": "canon-lp-e6", "cards": ["sd"], "usb_charging": false, "sd_4k_min": "v30", "aliases": ["canon eos 90d", "canon 90d", "eos 90d", "90d"]},
    {"id": "canon-eos-80d", "brand": "canon", "name": "Canon EOS 80D", "used_price_usd": 430, "used_price_low_usd": 360, "used_price_high_usd": 500, "price_basis": "market", "mount": "canon-ef-s", "also_mounts": ["canon-ef"], "sensor": "aps-c", "battery": "canon-lp-e6", "cards": ["sd"], "usb_charging": false, "sd_4k_min": null, "aliases": ["canon eos 80d", "canon 80d", "eos 80d", "80d"]},
    {"id": "canon-eos-70d", "brand": "canon", "name": "Canon EOS 70D", "used_price_usd": 310, "used_price_low_usd": 260, "used_price_high_usd": 360, "price_basis": "market", "mount": "canon-ef-s", "also_mounts": ["canon-ef"], "sensor": "aps-c", "battery": "canon-lp-e6", "cards": ["sd"], "usb_charging": false, "sd_4k_min": null, "aliases": ["canon eos 70d", "canon 70d", "eos 70d", "70d"]},
    {"id": "canon-eos-77d", "brand": "canon", "name": "Canon EOS 77D", "used_price_usd": 380, "used_price_low_usd": 320, "used_price_high_usd": 450, "price_basis": "market", "mount": "canon-ef-s", "also_mounts": ["canon-ef"], "sensor": "aps-c", "battery": "canon-lp-e17", "cards": ["sd"], "usb_charging": false, "sd_4k_min": null, "aliases": ["canon eos 77d", "canon 77d", "eos 77d", "77d"]},
    {"id": "canon-eos-850d", "brand": "canon", "name": "Canon EOS Rebel T8i (850D)", "used_price_usd": 600, "used_price_low_usd": 510, "used_price_high_usd": 700, "price_basis": "market", "mount": "canon-ef-s", "also_mounts": ["canon-ef"], "sensor": "aps-c", "battery": "canon-lp-e17", "cards": ["sd"], "usb_charging": false, "sd_4k_min": "v30", "aliases": ["canon eos rebel t8i", "canon rebel t8i", "rebel t8i", "canon t8i", "canon eos 850d", "canon 850d", "eos 850d", "850d", "t8i"]},
    {"id": "canon-eos-800d", "brand": "canon", "name": "Canon EOS Rebel T7i (800D)", "used_price_usd": 500, "used_price_low_usd": 420, "used_price_high_usd": 580, "price_basis": "market", "mount": "canon-ef-s", "also_mounts": ["canon-ef"], "sensor": "aps-c", "battery": "canon-lp-e17", "cards": ["sd"], "usb_charging": false, "sd_4k_min": null, "aliases": ["canon eos rebel t7i", "canon rebel t7i", "rebel t7i", "canon t7i", "canon eos 800d", "canon 800d", "eos 800d", "800d", "t7i"]},
    {"id": "canon-eos-750d", "brand": "canon", "name": "Canon EOS Rebel T6i (750D)", "used_price_usd": 350, "used_price_low_usd": 300, "used_price_high_usd": 410, "price_basis": "market", "mount": "canon-ef-s", "also_mounts": ["canon-ef"], "sensor": "aps-c", "battery": "canon-lp-e17", "cards": ["sd"], "usb_charging": false, "sd_4k_min": null, "aliases": ["canon eos rebel t6i", "canon rebel t6i", "rebel t6i", "canon t6i", "canon eos 750d", "canon 750d", "eos 750d", "750d", "t6i"]},
    {"id": "canon-eos-250d", "brand": "canon", "name": "Canon EOS Rebel SL3 (250D)", "used_price_usd": 470, "used_price_low_usd": 400, "used_price_high_usd": 550, "price_basis": "market", "mount": "canon-ef-s", "also_mounts": ["canon-ef"], "sensor": "aps-c", "battery": "canon-lp-e17", "cards": ["sd"], "usb_charging": false, "sd_4k_min": "v30", "aliases": ["canon eos rebel sl3", "canon rebel sl3", "rebel sl3", "canon sl3", "canon eos 250d", "canon 250d", "eos 250d", "250d", "sl3", "canon eos 200d mark ii", "eos 200d mark ii", "200d mark ii"]},
    {"id": "canon-eos-200d", "brand": "canon", "name": "Canon EOS Rebel SL2 (200D)", "used_price_usd": 310, "used_price_low_usd": 260, "used_price_high_usd": 360, "price_basis": "market", "mount": "canon-ef-s", "also_mounts": ["canon-ef"], "sensor": "aps-c", "battery": "canon-lp-e17", "cards": ["sd"], "usb_charging": false, "sd_4k_min": null, "aliases": ["canon eos rebel sl2", "canon rebel sl2", "rebel sl2", "canon sl2", "canon eos 200d", "canon 200d", "eos 200d", "200d", "sl2"]},
    {"id": "canon-eos-2000d", "brand": "canon", "name": "Canon EOS Rebel T7 (2000D)", "used_price_usd": 250, "used_price_low_usd": 210, "used_price_high_usd": 290, "price_basis": "market", "mount": "canon-ef-s", "also_mounts": ["canon-ef"], "sensor": "aps-c", "battery": "canon-lp-e10", "cards": ["sd"], "usb_charging": false, "sd_4k_min": null, "aliases": ["canon eos rebel t7", "canon rebel t7", "rebel t7", "canon t7", "canon eos 2000d", "canon 2000d", "eos 2000d", "2000d", "canon eos 1500d", "canon 1500d", "eos 1500d", "1500d"]},
    {"id": "canon-eos-1300d", "brand": "canon", "name": "Canon EOS Rebel T6 (1300D)", "used_price_usd": 100, "used_price_low_usd": 85, "used_price_high_usd": 120, "price_basis": "market", "mount": "canon-ef-s", "also_mounts": ["canon-ef"], "sensor": "aps-c", "battery": "canon-lp-e10", "cards": ["sd"], "usb_charging": false, "sd_4k_min": null, "aliases": ["canon eos rebel t6", "canon rebel t6", "rebel t6", "canon t6", "canon eos 1300d", "canon 1300d", "eos 1300d", "1300d"]},
    {"id": "canon-eos-700d", "brand": "canon", "name": "Canon EOS Rebel T5i (700D)", "used_price_usd": 200, "used_price_low_usd": 170, "used_price_high_usd": 240, "price_basis": "market", "mount": "canon-ef-s", "also_mounts": ["canon-ef"], "sensor": "aps-c", "battery": "canon-lp-e8", "cards": ["sd"], "usb_charging": false, "sd_4k_min": null, "aliases": ["canon eos rebel t5i", "canon rebel t5i", "rebel t5i", "canon t5i", "canon eos 700d", "canon 700d", "eos 700d", "700d", "t5i"]},
    {"id": "canon-eos-m50", "brand": "canon", "name": "Canon EOS M50", "used_price_usd": 330, "used_price_low_usd": 280, "used_price_high_usd": 390, "price_basis": "market", "mount": "canon-ef-m", "sensor": "aps-c", "battery": "canon-lp-e12", "cards": ["sd"], "usb_charging": null, "sd_4k_min": "v30", "aliases": ["canon eos m50", "canon m50", "eos m50", "m50"]},
    {"id": "canon-eos-m50-ii", "brand": "canon", "name": "Canon EOS M50 Mark II", "used_price_usd": 410, "used_price_low_usd": 340, "used_price_high_usd": 480, "price_basis": "market", "mount": "canon-ef-m", "sensor": "aps-c", "battery": "canon-lp-e12", "cards": ["sd"], "usb_charging": null, "sd_4k_min": "v30", "aliases": ["canon eos m50 mark ii", "canon m50 mark ii", "eos m50 mark ii", "m50 mark ii"]},
    {"id": "canon-eos-m6-ii", "brand": "canon", "name": "Canon EOS M6 Mark II", "used_price_usd": 650, "used_price_low_usd": 550, "used_price_high_usd": 750, "price_basis": "market", "mount": "canon-ef-m", "sensor": "aps-c", "battery": "canon-lp-e17", "cards": ["sd"], "usb_charging": true, "sd_4k_min": "v30", "aliases": ["canon eos m6 mark ii", "canon m6 mark ii", "eos m6 mark ii", "m6 mark ii"]},
    {"id": "canon-eos-m200", "brand": "canon", "name": "Canon EOS M200", "used_price_usd": 440, "used_price_low_usd": 370, "used_price_high_usd": 510, "price_basis": "market", "mount": "canon-ef-m", "sensor": "aps-c", "battery": "canon-lp-e12", "cards": ["sd"], "usb_charging": null, "sd_4k_min": "v30", "aliases": ["canon eos m200", "canon m200", "eos m200", "m200"]},
    {"id": "canon-eos-m100", "brand": "canon", "name": "Canon EOS M100", "used_price_usd": 420, "used_price_low_usd": 360, "used_price_high_usd": 490, "price_basis": "market", "mount": "canon-ef-m", "sensor": "aps-c", "battery": "canon-lp-e12", "cards": ["sd"], "usb_charging": null, "sd_4k_min": null, "aliases": ["canon eos m100", "canon m100", "eos m100", "m100"]},
    {"id": "nikon-d850", "brand": "nikon", "name": "Nikon D850", "used_price_usd": 1400, "used_price_low_usd": 1150, "used_price_high_usd": 1600, "price_basis": "market", "mount": "nikon-f", "sensor": "full-frame", "battery": "nikon-en-el15", "cards": ["xqd", "sd"], "usb_charging": false, "screw_drive_af": true, "af_p": "full", "sd_4k_min": "v30", "aliases": ["nikon d850", "d850"]},
    {"id": "nikon-d810", "brand": "nikon", "name": "Nikon D810", "used_price_usd": 680, "used_price_low_usd": 570, "used_price_high_usd": 790, "price_basis": "market", "mount": "nikon-f", "sensor": "full-frame", "battery": "nikon-en-el15", "cards": ["cf", "sd"], "usb_charging": false, "screw_drive_af": true, "af_p": "limited", "sd_4k_min": null, "aliases": ["nikon d810", "d810"]},
    {"id": "nikon-d780", "brand": "nikon", "name": "Nikon D780", "used_price_usd": 1250, "used_price_low_usd": 1050, "used_price_high_usd": 1450, "price_basis": "market", "mount": "nikon-f", "sensor": "full-frame", "battery": "nikon-en-el15", "cards": ["sd"], "usb_charging": null, "screw_drive_af": true, "af_p": "full", "sd_4k_min": "v30", "aliases": ["nikon d780", "d780"]},
    {"id": "nikon-d750", "brand": "nikon", "name": "Nikon D750", "used_price_usd": 530, "used_price_low_usd": 440, "used_price_high_usd": 610, "price_basis": "market", "mount": "nikon-f", "sensor": "full-frame", "battery": "nikon-en-el15", "cards": ["sd"], "usb_charging": false, "screw_drive_af": true, "af_p": "limited", "sd_4k_min": null, "aliases": ["nikon d750", "d750"]},
    {"id": "nikon-d610", "brand": "nikon", "name": "Nikon D610", "used_price_usd": 350, "used_price_low_usd": 290, "used_price_high_usd": 410, "price_basis": "market", "mount": "nikon-f", "sensor": "full-frame", "battery": "nikon-en-el15", "cards": ["sd"], "usb_charging": false, "screw_drive_af": true, "af_p": "none", "sd_4k_min": null, "aliases": ["nikon d610", "d610"]},
    {"id": "nikon-d500", "brand": "nikon", "name": "Nikon D500", "used_price_usd": 880, "used_price_low_usd": 740, "used_price_high_usd": 1050, "price_basis": "market", "mount": "nikon-f", "sensor": "aps-c", "battery": "nikon-en-el15", "cards": ["xqd", "sd"], "usb_charging": false, "screw_drive_af": true, "af_p": "full", "sd_4k_min": "v30", "aliases": ["nikon d500", "d500"]},
    {"id": "nikon-d7500", "brand": "nikon", "name": "Nikon D7500", "used_price_usd": 600, "used_price_low_usd": 500, "used_price_high_usd": 690, "price_basis": "market", "mount": "nikon-f", "sensor": "aps-c", "battery": "nikon-en-el15", "cards": ["sd"], "usb_charging": false, "screw_drive_af": true, "af_p": "full", "sd_4k_min": "v30", "aliases": ["nikon d7500", "d7500"]},
    {"id": "nikon-d7200", "brand": "nikon", "name": "Nikon D7200", "used_price_usd": 500, "used_price_low_usd": 420, "used_price_high_usd": 580, "price_basis": "market", "mount": "nikon-f", "sensor": "aps-c", "battery": "nikon-en-el15", "cards": ["sd"], "usb_charging": false, "screw_drive_af": true, "af_p": "limited", "sd_4k_min": null, "aliases": ["nikon d7200", "d7200"]},
    {"id": "nikon-d5600", "brand": "nikon", "name": "Nikon D5600", "used_price_usd": 360, "used_price_low_usd": 300, "used_price_high_usd": 420, "price_basis": "market", "mount": "nikon-f", "sensor": "aps-c", "battery": "nikon-en-el14", "cards": ["sd"], "usb_charging": false, "screw_drive_af": false, "af_p": "full", "sd_4k_min": null, "aliases": ["nikon d5600", "d5600"]},
    {"id": "nikon-d5300", "brand": "nikon", "name": "Nikon D5300", "used_price_usd": 310, "used_price_low_usd": 260, "used_price_high_usd": 360, "price_basis": "market", "mount": "nikon-f", "sensor": "aps-c", "battery": "nikon-en-el14", "cards": ["sd"], "usb_charging": false, "screw_drive_af": false, "af_p": "limited", "sd_4k_min": null, "aliases": ["nikon d5300", "d5300"]},
    {"id": "nikon-d3500", "brand": "nikon", "name": "Nikon D3500", "used_price_usd": 280, "used_price_low_usd": 240, "used_price_high_usd": 330, "price_basis": "market", "mount": "nikon-f", "sensor": "aps-c", "battery": "nikon-en-el14", "cards": ["sd"], "usb_charging": false, "screw_drive_af": false, "af_p": "full", "sd_4k_min": null, "aliases": ["nikon d3500", "d3500"]},
    {"id": "nikon-d3400", "brand": "nikon", "name": "Nikon D3400", "used_price_usd": 220, "used_price_low_usd": 190, "used_price_high_usd": 260, "price_basis": "market", "mount": "nikon-f", "sensor": "aps-c", "battery": "nikon-en-el14", "cards": ["sd"], "usb_charging": false, "screw_drive_af": false, "af_p": "full", "sd_4k_min": null, "aliases": ["nikon d3400", "d3400"]}
  ],
  "lenses": [
    {"id": "sony-fe-50-f18", "brand": "sony", "name": "Sony FE 50mm f/1.8", "used_price_usd": 130, "used_price_low_usd": 110, "used_price_high_usd": 155, "price_basis": "market", "mount": "sony-e", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["sony fe 50mm f1.8", "fe 50mm f1.8", "fe 50 f1.8", "sel50f18f"]},
    {"id": "sony-fe-85-f18", "brand": "sony", "name": "Sony FE 85mm f/1.8", "used_price_usd": 320, "used_price_low_usd": 270, "used_price_high_usd": 370, "price_basis": "market", "mount": "sony-e", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["sony fe 85mm f1.8", "fe 85mm f1.8", "fe 85 f1.8", "sel85f18"]},
    {"id": "sony-fe-28-70", "brand": "sony", "name": "Sony FE 28-70mm f/3.5-5.6 OSS", "used_price_usd": 135, "used_price_low_usd": 110, "used_price_high_usd": 155, "price_basis": "market", "mount": "sony-e", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["sony fe 28-70mm", "fe 28-70mm", "fe 28-70", "sel2870"]},
    {"id": "sony-fe-28-60", "brand": "sony", "name": "Sony FE 28-60mm f/4-5.6", "used_price_usd": 240, "used_price_low_usd": 200, "used_price_high_usd": 280, "price_basis": "market", "mount": "sony-e", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["sony fe 28-60mm", "fe 28-60mm", "fe 28-60", "sel2860"]},
    {"id": "sony-fe-24-105-g", "brand": "sony", "name": "Sony FE 24-105mm f/4 G OSS", "used_price_usd": 730, "used_price_low_usd": 620, "used_price_high_usd": 850, "price_basis": "market", "mount": "sony-e", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["sony fe 24-105mm f4", "fe 24-105mm f4", "fe 24-105 f4", "sel24105g"]},
    {"id": "sony-e-pz-16-50", "brand": "sony", "name": "Sony E PZ 16-50mm f/3.5-5.6 OSS", "used_price_usd": 80, "used_price_low_usd": 65, "used_price_high_usd": 95, "price_basis": "market", "mount": "sony-e", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["e pz 16-50mm", "pz 16-50mm", "pz 16-50", "selp1650"]},
    {"id": "sony-e-18-135", "brand": "sony", "name": "Sony E 18-135mm f/3.5-5.6 OSS", "used_price_usd": 350, "used_price_low_usd": 290, "used_price_high_usd": 410, "price_basis": "market", "mount": "sony-e", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["sony e 18-135mm", "e 18-135mm", "e 18-135", "sel18135"]},
    {"id": "sony-e-35-f18", "brand": "sony", "name": "Sony E 35mm f/1.8 OSS", "used_price_usd": 240, "used_price_low_usd": 200, "used_price_high_usd": 280, "price_basis": "market", "mount": "sony-e", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["sony e 35mm f1.8", "e 35mm f1.8", "e 35 f1.8", "sel35f18"]},
    {"id": "tamron-28-75-g2-e", "brand": "tamron", "name": "Tamron 28-75mm f/2.8 Di III VXD G2 (Sony E)", "used_price_usd": 670, "used_price_low_usd": 560, "used_price_high_usd": 770, "price_basis": "market", "mount": "sony-e", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["tamron 28-75mm f2.8 di iii vxd g2 sony e", "tamron 28-75mm f2.8 g2 sony e", "tamron 28-75 g2 e mount"]},
    {"id": "tamron-28-75-g2-z", "brand": "tamron", "name": "Tamron 28-75mm f/2.8 Di III VXD G2 (Nikon Z)", "used_price_usd": 710, "used_price_low_usd": 600, "used_price_high_usd": 820, "price_basis": "market", "mount": "nikon-z", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["tamron 28-75mm f2.8 di iii vxd g2 nikon z", "tamron 28-75mm f2.8 g2 nikon z", "tamron 28-75 g2 z mount"]},
    {"id": "sigma-30-f14-dcdn-e", "brand": "sigma", "name": "Sigma 30mm f/1.4 DC DN Contemporary (Sony E)", "used_price_usd": 270, "used_price_low_usd": 230, "used_price_high_usd": 320, "price_basis": "market", "mount": "sony-e", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["sigma 30mm f1.4 dc dn sony e", "sigma 30mm f1.4 dc dn e mount", "sigma 30mm f1.4 sony e", "sigma 30mm f1.4 e mount"]},
    {"id": "sigma-30-f14-dcdn-x", "brand": "sigma", "name": "Sigma 30mm f/1.4 DC DN Contemporary (Fujifilm X)", "used_price_usd": 270, "used_price_low_usd": 230, "used_price_high_usd": 320, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["sigma 30mm f1.4 dc dn fujifilm x", "sigma 30mm f1.4 dc dn x mount", "sigma 30mm f1.4 fuji x", "sigma 30mm f1.4 x mount"]},
    {"id": "canon-rf-50-f18", "brand": "canon", "name": "Canon RF 50mm f/1.8 STM", "used_price_usd": 160, "used_price_low_usd": 135, "used_price_high_usd": 185, "price_basis": "market", "mount": "canon-rf", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon rf 50mm f1.8", "rf 50mm f1.8", "rf 50 f1.8", "rf 50mm stm"]},
    {"id": "canon-rf-35-f18", "brand": "canon", "name": "Canon RF 35mm f/1.8 Macro IS STM", "used_price_usd": 400, "used_price_low_usd": 330, "used_price_high_usd": 460, "price_basis": "market", "mount": "canon-rf", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon rf 35mm f1.8", "rf 35mm f1.8", "rf 35 f1.8"]},
    {"id": "canon-rf-16-f28", "brand": "canon", "name": "Canon RF 16mm f/2.8 STM", "used_price_usd": 240, "used_price_low_usd": 195, "used_price_high_usd": 280, "price_basis": "market", "mount": "canon-rf", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon rf 16mm f2.8", "rf 16mm f2.8", "rf 16 f2.8"]},
    {"id": "canon-rf-24-105-stm", "brand": "canon", "name": "Canon RF 24-105mm f/4-7.1 IS STM", "used_price_usd": 300, "used_price_low_usd": 250, "used_price_high_usd": 340, "price_basis": "market", "mount": "canon-rf", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["rf 24-105mm f4-7.1", "rf 24-105 f4-7.1", "rf 24-105mm stm", "rf 24-105 stm"]},
    {"id": "canon-rf-24-105-l", "brand": "canon", "name": "Canon RF 24-105mm f/4L IS USM", "used_price_usd": 1000, "used_price_low_usd": 860, "used_price_high_usd": 1200, "price_basis": "market", "mount": "canon-rf", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon rf 24-105mm f4l", "rf 24-105mm f4l", "rf 24-105 f4l", "rf 24-105mm f4 l"]},
    {"id": "canon-rf-s-18-45", "brand": "canon", "name": "Canon RF-S 18-45mm f/4.5-6.3 IS STM", "used_price_usd": 60, "used_price_low_usd": 50, "used_price_high_usd": 70, "price_basis": "market", "mount": "canon-rf", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["canon rf-s 18-45mm", "rf-s 18-45mm", "rf-s 18-45"]},
    {"id": "canon-rf-s-18-150", "brand": "canon", "name": "Canon RF-S 18-150mm f/3.5-6.3 IS STM", "used_price_usd": 400, "used_price_low_usd": 330, "used_price_high_usd": 460, "price_basis": "market", "mount": "canon-rf", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["canon rf-s 18-150mm", "rf-s 18-150mm", "rf-s 18-150"]},
    {"id": "canon-ef-50-f18-stm", "brand": "canon", "name": "Canon EF 50mm f/1.8 STM", "used_price_usd": 110, "used_price_low_usd": 90, "used_price_high_usd": 130, "price_basis": "market", "mount": "canon-ef", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon ef 50mm f1.8 stm", "ef 50mm f1.8 stm", "ef 50 f1.8 stm", "ef 50mm stm"]},
    {"id": "canon-ef-85-f18", "brand": "canon", "name": "Canon EF 85mm f/1.8 USM", "used_price_usd": 230, "used_price_low_usd": 190, "used_price_high_usd": 270, "price_basis": "market", "mount": "canon-ef", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon ef 85mm f1.8", "ef 85mm f1.8", "ef 85 f1.8"]},
    {"id": "canon-ef-24-105-l", "brand": "canon", "name": "Canon EF 24-105mm f/4L IS USM", "used_price_usd": 370, "used_price_low_usd": 310, "used_price_high_usd": 430, "price_basis": "market", "mount": "canon-ef", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon ef 24-105mm f4l", "ef 24-105mm f4l", "ef 24-105 f4l", "ef 24-105mm f4 l"]},
    {"id": "canon-ef-70-200-f4l", "brand": "canon", "name": "Canon EF 70-200mm f/4L USM", "used_price_usd": 520, "used_price_low_usd": 440, "used_price_high_usd": 600, "price_basis": "market", "mount": "canon-ef", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon ef 70-200mm f4l", "ef 70-200mm f4l", "ef 70-200 f4l"]},
    {"id": "canon-ef-s-18-55-stm", "brand": "canon", "name": "Canon EF-S 18-55mm f/3.5-5.6 IS STM", "used_price_usd": 75, "used_price_low_usd": 60, "used_price_high_usd": 90, "price_basis": "market", "mount": "canon-ef-s", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["ef-s 18-55mm f3.5-5.6 is stm", "ef-s 18-55mm stm", "ef-s 18-55 stm"]},
    {"id": "canon-ef-s-10-18", "brand": "canon", "name": "Canon EF-S 10-18mm f/4.5-5.6 IS STM", "used_price_usd": 185, "used_price_low_usd": 155, "used_price_high_usd": 220, "price_basis": "market", "mount": "canon-ef-s", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["canon ef-s 10-18mm", "ef-s 10-18mm", "ef-s 10-18"]},
    {"id": "canon-ef-s-24-f28", "brand": "canon", "name": "Canon EF-S 24mm f/2.8 STM", "used_price_usd": 125, "used_price_low_usd": 105, "used_price_high_usd": 145, "price_basis": "market", "mount": "canon-ef-s", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["canon ef-s 24mm f2.8", "ef-s 24mm f2.8", "ef-s 24 f2.8"]},
    {"id": "canon-ef-m-15-45", "brand": "canon", "name": "Canon EF-M 15-45mm f/3.5-6.3 IS STM", "used_price_usd": 65, "used_price_low_usd": 55, "used_price_high_usd": 80, "price_basis": "market", "mount": "canon-ef-m", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["ef-m 15-45mm", "ef-m 15-45"]},
    {"id": "nikon-z-50-f18-s", "brand": "nikon", "name": "Nikon Z 50mm f/1.8 S", "used_price_usd": 410, "used_price_low_usd": 340, "used_price_high_usd": 470, "price_basis": "market", "mount": "nikon-z", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["nikon z 50mm f1.8 s", "nikkor z 50mm f1.8", "z 50mm f1.8 s", "z 50mm f1.8", "50mm f1.8 s"]},
    {"id": "nikon-z-40-f2", "brand": "nikon", "name": "Nikon Z 40mm f/2", "used_price_usd": 195, "used_price_low_usd": 160, "used_price_high_usd": 230, "price_basis": "market", "mount": "nikon-z", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["nikon z 40mm f2", "nikkor z 40mm f2", "z 40mm f2"]},
    {"id": "nikon-z-24-70-f4", "brand": "nikon", "name": "Nikon Z 24-70mm f/4 S", "used_price_usd": 400, "used_price_low_usd": 340, "used_price_high_usd": 470, "price_basis": "market", "mount": "nikon-z", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["nikon z 24-70mm f4 s", "nikkor z 24-70mm f4", "z 24-70mm f4 s", "z 24-70mm f4", "z 24-70 f4", "24-70mm f4 s"]},
    {"id": "nikon-z-24-200", "brand": "nikon", "name": "Nikon Z 24-200mm f/4-6.3 VR", "used_price_usd": 520, "used_price_low_usd": 440, "used_price_high_usd": 600, "price_basis": "market", "mount": "nikon-z", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["nikon z 24-200mm", "nikkor z 24-200mm", "z 24-200mm", "z 24-200"]},
    {"id": "nikon-z-dx-16-50", "brand": "nikon", "name": "Nikon Z DX 16-50mm f/3.5-6.3 VR", "used_price_usd": 95, "used_price_low_usd": 80, "used_price_high_usd": 115, "price_basis": "market", "mount": "nikon-z", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["nikon z dx 16-50mm", "nikkor z dx 16-50mm", "z dx 16-50mm", "z dx 16-50"]},
    {"id": "nikon-z-dx-50-250", "brand": "nikon", "name": "Nikon Z DX 50-250mm f/4.5-6.3 VR", "used_price_usd": 230, "used_price_low_usd": 190, "used_price_high_usd": 270, "price_basis": "market", "mount": "nikon-z", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["nikon z dx 50-250mm", "nikkor z dx 50-250mm", "z dx 50-250mm", "z dx 50-250"]},
    {"id": "nikon-af-s-50-f18g", "brand": "nikon", "name": "Nikon AF-S 50mm f/1.8G", "used_price_usd": 120, "used_price_low_usd": 100, "used_price_high_usd": 140, "price_basis": "market", "mount": "nikon-f", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["af-s nikkor 50mm f1.8g", "af-s 50mm f1.8g", "50mm f1.8g"]},
    {"id": "nikon-af-s-85-f18g", "brand": "nikon", "name": "Nikon AF-S 85mm f/1.8G", "used_price_usd": 290, "used_price_low_usd": 240, "used_price_high_usd": 340, "price_basis": "market", "mount": "nikon-f", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["af-s nikkor 85mm f1.8g", "af-s 85mm f1.8g", "85mm f1.8g"]},
    {"id": "nikon-af-s-24-70-f28g", "brand": "nikon", "name": "Nikon AF-S 24-70mm f/2.8G ED", "used_price_usd": 480, "used_price_low_usd": 410, "used_price_high_usd": 560, "price_basis": "market", "mount": "nikon-f", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["af-s nikkor 24-70mm f2.8g", "af-s 24-70mm f2.8g", "24-70mm f2.8g"]},
    {"id": "nikon-af-s-dx-18-55", "brand": "nikon", "name": "Nikon AF-S DX 18-55mm f/3.5-5.6G VR", "used_price_usd": 60, "used_price_low_usd": 50, "used_price_high_usd": 70, "price_basis": "market", "mount": "nikon-f", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["af-s dx nikkor 18-55mm", "af-s dx 18-55mm", "af-s dx 18-55"]},
    {"id": "nikon-af-50-f18d", "brand": "nikon", "name": "Nikon AF 50mm f/1.8D", "used_price_usd": 80, "used_price_low_usd": 65, "used_price_high_usd": 95, "price_basis": "market", "mount": "nikon-f", "covers": "full-frame", "focus_motor": "screw_drive", "aliases": ["af nikkor 50mm f1.8d", "af 50mm f1.8d", "50mm f1.8d"]},
    {"id": "nikon-af-85-f18d", "brand": "nikon", "name": "Nikon AF 85mm f/1.8D", "used_price_usd": 175, "used_price_low_usd": 145, "used_price_high_usd": 210, "price_basis": "market", "mount": "nikon-f", "covers": "full-frame", "focus_motor": "screw_drive", "aliases": ["af nikkor 85mm f1.8d", "af 85mm f1.8d", "85mm f1.8d"]},
    {"id": "fujifilm-xf-35-f2", "brand": "fujifilm", "name": "Fujifilm XF 35mm f/2 R WR", "used_price_usd": 280, "used_price_low_usd": 230, "used_price_high_usd": 330, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["xf 35mm f2 r wr", "xf 35mm f2", "xf 35 f2", "xf35 f2"]},
    {"id": "fujifilm-xf-23-f2", "brand": "fujifilm", "name": "Fujifilm XF 23mm f/2 R WR", "used_price_usd": 330, "used_price_low_usd": 270, "used_price_high_usd": 380, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["xf 23mm f2 r wr", "xf 23mm f2", "xf 23 f2", "xf23 f2"]},
    {"id": "fujifilm-xf-56-f12", "brand": "fujifilm", "name": "Fujifilm XF 56mm f/1.2 R", "used_price_usd": 390, "used_price_low_usd": 330, "used_price_high_usd": 450, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["xf 56mm f1.2 r", "xf 56mm f1.2", "xf 56 f1.2", "xf56 f1.2"]},
    {"id": "fujifilm-xf-18-55", "brand": "fujifilm", "name": "Fujifilm XF 18-55mm f/2.8-4 R LM OIS", "used_price_usd": 330, "used_price_low_usd": 270, "used_price_high_usd": 380, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["fujifilm xf 18-55mm", "xf 18-55mm", "xf 18-55", "xf18-55"]},
    {"id": "fujifilm-xf-16-80", "brand": "fujifilm", "name": "Fujifilm XF 16-80mm f/4 R OIS WR", "used_price_usd": 470, "used_price_low_usd": 400, "used_price_high_usd": 550, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["xf 16-80mm f4", "xf 16-80mm", "xf 16-80", "xf16-80"]},
    {"id": "fujifilm-xc-15-45", "brand": "fujifilm", "name": "Fujifilm XC 15-45mm f/3.5-5.6 OIS PZ", "used_price_usd": 150, "used_price_low_usd": 125, "used_price_high_usd": 175, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["xc 15-45mm", "xc 15-45", "xc15-45"]},
    {"id": "fujifilm-xc-16-50", "brand": "fujifilm", "name": "Fujifilm XC 16-50mm f/3.5-5.6 OIS II", "used_price_usd": 190, "used_price_low_usd": 160, "used_price_high_usd": 220, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["fujifilm xc 16-50mm", "xc 16-50mm", "xc 16-50", "xc16-50"]},
    {"id": "sony-fe-28-70-ii", "brand": "sony", "name": "Sony FE 28-70mm f/3.5-5.6 OSS II", "used_price_usd": 250, "used_price_low_usd": 210, "used_price_high_usd": 290, "price_basis": "market", "mount": "sony-e", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["sony fe 28-70mm f3.5-5.6 oss ii", "fe 28-70mm f3.5-5.6 oss ii", "sony fe 28-70mm ii", "fe 28-70mm ii", "fe 28-70 ii", "fe 28-70mm oss ii"]},
    {"id": "sony-fe-24-70-gm-ii", "brand": "sony", "name": "Sony FE 24-70mm f/2.8 GM II", "used_price_usd": 2000, "used_price_low_usd": 1700, "used_price_high_usd": 2350, "price_basis": "market", "mount": "sony-e", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["sony fe 24-70mm f2.8 gm ii", "fe 24-70mm f2.8 gm ii", "fe 24-70mm gm ii", "fe 24-70 gm ii", "sel2470gm2"]},
    {"id": "sony-fe-20-70-f4", "brand": "sony", "name": "Sony FE 20-70mm f/4 G", "used_price_usd": 960, "used_price_low_usd": 810, "used_price_high_usd": 1150, "price_basis": "market", "mount": "sony-e", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["sony fe 20-70mm f4", "fe 20-70mm f4", "fe 20-70 f4", "sel2070g"]},
    {"id": "sony-fe-pz-16-35-f4", "brand": "sony", "name": "Sony FE PZ 16-35mm f/4 G", "used_price_usd": 920, "used_price_low_usd": 780, "used_price_high_usd": 1100, "price_basis": "market", "mount": "sony-e", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["sony fe pz 16-35mm f4", "fe pz 16-35mm", "fe pz 16-35", "selp1635g"]},
    {"id": "sony-fe-70-200-f4-g", "brand": "sony", "name": "Sony FE 70-200mm f/4 G OSS", "used_price_usd": 880, "used_price_low_usd": 740, "used_price_high_usd": 1050, "price_basis": "market", "mount": "sony-e", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["sony fe 70-200mm f4 g oss", "fe 70-200mm f4 g oss", "sel70200g"]},
    {"id": "sony-fe-200-600", "brand": "sony", "name": "Sony FE 200-600mm f/5.6-6.3 G OSS", "used_price_usd": 1550, "used_price_low_usd": 1300, "used_price_high_usd": 1800, "price_basis": "market", "mount": "sony-e", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["sony fe 200-600mm", "fe 200-600mm", "fe 200-600", "sel200600g"]},
    {"id": "sony-fe-20-f18", "brand": "sony", "name": "Sony FE 20mm f/1.8 G", "used_price_usd": 640, "used_price_low_usd": 540, "used_price_high_usd": 740, "price_basis": "market", "mount": "sony-e", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["sony fe 20mm f1.8", "fe 20mm f1.8", "fe 20 f1.8", "sel20f18g"]},
    {"id": "sony-fe-35-f18", "brand": "sony", "name": "Sony FE 35mm f/1.8", "used_price_usd": 470, "used_price_low_usd": 390, "used_price_high_usd": 540, "price_basis": "market", "mount": "sony-e", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["sony fe 35mm f1.8", "fe 35mm f1.8", "fe 35 f1.8", "sel35f18f"]},
    {"id": "sony-fe-90-macro", "brand": "sony", "name": "Sony FE 90mm f/2.8 Macro G OSS", "used_price_usd": 580, "used_price_low_usd": 490, "used_price_high_usd": 680, "price_basis": "market", "mount": "sony-e", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["sony fe 90mm f2.8 macro", "fe 90mm f2.8 macro", "fe 90mm macro", "sel90m28g"]},
    {"id": "sony-e-11-f18", "brand": "sony", "name": "Sony E 11mm f/1.8", "used_price_usd": 390, "used_price_low_usd": 330, "used_price_high_usd": 460, "price_basis": "market", "mount": "sony-e", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["sony e 11mm f1.8", "e 11mm f1.8", "sel11f18"]},
    {"id": "sony-e-pz-10-20", "brand": "sony", "name": "Sony E PZ 10-20mm f/4 G", "used_price_usd": 580, "used_price_low_usd": 490, "used_price_high_usd": 680, "price_basis": "market", "mount": "sony-e", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["sony e pz 10-20mm", "e pz 10-20mm", "pz 10-20mm", "pz 10-20", "selp1020g"]},
    {"id": "sony-e-16-55-f28", "brand": "sony", "name": "Sony E 16-55mm f/2.8 G", "used_price_usd": 800, "used_price_low_usd": 670, "used_price_high_usd": 920, "price_basis": "market", "mount": "sony-e", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["sony e 16-55mm f2.8", "e 16-55mm f2.8", "e 16-55 f2.8", "sel1655g"]},
    {"id": "sony-e-70-350", "brand": "sony", "name": "Sony E 70-350mm f/4.5-6.3 G OSS", "used_price_usd": 780, "used_price_low_usd": 660, "used_price_high_usd": 900, "price_basis": "market", "mount": "sony-e", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["sony e 70-350mm", "e 70-350mm", "e 70-350", "sel70350g"]},
    {"id": "canon-rf-24-70-f28l", "brand": "canon", "name": "Canon RF 24-70mm f/2.8L IS USM", "used_price_usd": 2150, "used_price_low_usd": 1800, "used_price_high_usd": 2500, "price_basis": "market", "mount": "canon-rf", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon rf 24-70mm f2.8l", "rf 24-70mm f2.8l", "rf 24-70 f2.8l", "rf 24-70mm f2.8 l"]},
    {"id": "canon-rf-15-35-f28l", "brand": "canon", "name": "Canon RF 15-35mm f/2.8L IS USM", "used_price_usd": 1800, "used_price_low_usd": 1500, "used_price_high_usd": 2100, "price_basis": "market", "mount": "canon-rf", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon rf 15-35mm f2.8l", "rf 15-35mm f2.8l", "rf 15-35 f2.8l", "rf 15-35mm f2.8 l"]},
    {"id": "canon-rf-70-200-f28l", "brand": "canon", "name": "Canon RF 70-200mm f/2.8L IS USM", "used_price_usd": 2600, "used_price_low_usd": 2200, "used_price_high_usd": 3000, "price_basis": "market", "mount": "canon-rf", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon rf 70-200mm f2.8l", "rf 70-200mm f2.8l", "rf 70-200 f2.8l", "rf 70-200mm f2.8 l"]},
    {"id": "canon-rf-70-200-f4l", "brand": "canon", "name": "Canon RF 70-200mm f/4L IS USM", "used_price_usd": 1350, "used_price_low_usd": 1100, "used_price_high_usd": 1550, "price_basis": "market", "mount": "canon-rf", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon rf 70-200mm f4l", "rf 70-200mm f4l", "rf 70-200 f4l", "rf 70-200mm f4 l"]},
    {"id": "canon-rf-24-240", "brand": "canon", "name": "Canon RF 24-240mm f/4-6.3 IS USM", "used_price_usd": 760, "used_price_low_usd": 640, "used_price_high_usd": 880, "price_basis": "market", "mount": "canon-rf", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon rf 24-240mm", "rf 24-240mm", "rf 24-240"]},
    {"id": "canon-rf-24-50", "brand": "canon", "name": "Canon RF 24-50mm f/4.5-6.3 IS STM", "used_price_usd": 110, "used_price_low_usd": 95, "used_price_high_usd": 130, "price_basis": "market", "mount": "canon-rf", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon rf 24-50mm", "rf 24-50mm", "rf 24-50"]},
    {"id": "canon-rf-100-400", "brand": "canon", "name": "Canon RF 100-400mm f/5.6-8 IS USM", "used_price_usd": 680, "used_price_low_usd": 570, "used_price_high_usd": 790, "price_basis": "market", "mount": "canon-rf", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon rf 100-400mm", "rf 100-400mm", "rf 100-400"]},
    {"id": "canon-rf-28-f28", "brand": "canon", "name": "Canon RF 28mm f/2.8 STM", "used_price_usd": 260, "used_price_low_usd": 220, "used_price_high_usd": 300, "price_basis": "market", "mount": "canon-rf", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon rf 28mm f2.8", "rf 28mm f2.8", "rf 28 f2.8"]},
    {"id": "canon-rf-85-f2", "brand": "canon", "name": "Canon RF 85mm f/2 Macro IS STM", "used_price_usd": 490, "used_price_low_usd": 410, "used_price_high_usd": 570, "price_basis": "market", "mount": "canon-rf", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon rf 85mm f2", "rf 85mm f2", "rf 85 f2"]},
    {"id": "canon-rf-s-10-18", "brand": "canon", "name": "Canon RF-S 10-18mm f/4.5-6.3 IS STM", "used_price_usd": 280, "used_price_low_usd": 230, "used_price_high_usd": 320, "price_basis": "market", "mount": "canon-rf", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["canon rf-s 10-18mm", "rf-s 10-18mm", "rf-s 10-18"]},
    {"id": "canon-rf-s-55-210", "brand": "canon", "name": "Canon RF-S 55-210mm f/5-7.1 IS STM", "used_price_usd": 230, "used_price_low_usd": 195, "used_price_high_usd": 270, "price_basis": "market", "mount": "canon-rf", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["canon rf-s 55-210mm", "rf-s 55-210mm", "rf-s 55-210"]},
    {"id": "nikon-z-24-70-f28-s", "brand": "nikon", "name": "Nikon Z 24-70mm f/2.8 S", "used_price_usd": 1400, "used_price_low_usd": 1150, "used_price_high_usd": 1650, "price_basis": "market", "mount": "nikon-z", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["nikon z 24-70mm f2.8 s", "nikkor z 24-70mm f2.8", "z 24-70mm f2.8 s", "z 24-70mm f2.8", "z 24-70 f2.8", "24-70mm f2.8 s"]},
    {"id": "nikon-z-24-120-f4-s", "brand": "nikon", "name": "Nikon Z 24-120mm f/4 S", "used_price_usd": 820, "used_price_low_usd": 700, "used_price_high_usd": 950, "price_basis": "market", "mount": "nikon-z", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["nikon z 24-120mm f4 s", "nikkor z 24-120mm f4", "z 24-120mm f4 s", "z 24-120mm f4", "z 24-120 f4", "z 24-120mm", "24-120mm f4 s"]},
    {"id": "nikon-z-14-30-f4-s", "brand": "nikon", "name": "Nikon Z 14-30mm f/4 S", "used_price_usd": 920, "used_price_low_usd": 780, "used_price_high_usd": 1100, "price_basis": "market", "mount": "nikon-z", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["nikon z 14-30mm f4 s", "nikkor z 14-30mm f4", "z 14-30mm f4", "z 14-30 f4", "z 14-30mm"]},
    {"id": "nikon-z-70-200-f28-s", "brand": "nikon", "name": "Nikon Z 70-200mm f/2.8 VR S", "used_price_usd": 1500, "used_price_low_usd": 1250, "used_price_high_usd": 1750, "price_basis": "market", "mount": "nikon-z", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["nikon z 70-200mm f2.8", "nikkor z 70-200mm f2.8", "z 70-200mm f2.8", "z 70-200 f2.8"]},
    {"id": "nikon-z-100-400-s", "brand": "nikon", "name": "Nikon Z 100-400mm f/4.5-5.6 VR S", "used_price_usd": 2100, "used_price_low_usd": 1750, "used_price_high_usd": 2400, "price_basis": "market", "mount": "nikon-z", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["nikon z 100-400mm", "nikkor z 100-400mm", "z 100-400mm", "z 100-400"]},
    {"id": "nikon-z-180-600", "brand": "nikon", "name": "Nikon Z 180-600mm f/5.6-6.3 VR", "used_price_usd": 1800, "used_price_low_usd": 1500, "used_price_high_usd": 2100, "price_basis": "market", "mount": "nikon-z", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["nikon z 180-600mm", "nikkor z 180-600mm", "z 180-600mm", "z 180-600"]},
    {"id": "nikon-z-24-50", "brand": "nikon", "name": "Nikon Z 24-50mm f/4-6.3", "used_price_usd": 190, "used_price_low_usd": 160, "used_price_high_usd": 220, "price_basis": "market", "mount": "nikon-z", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["nikon z 24-50mm", "nikkor z 24-50mm", "z 24-50mm", "z 24-50"]},
    {"id": "nikon-z-35-f18-s", "brand": "nikon", "name": "Nikon Z 35mm f/1.8 S", "used_price_usd": 520, "used_price_low_usd": 430, "used_price_high_usd": 600, "price_basis": "market", "mount": "nikon-z", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["nikon z 35mm f1.8 s", "nikkor z 35mm f1.8", "z 35mm f1.8 s", "z 35mm f1.8", "35mm f1.8 s"]},
    {"id": "nikon-z-85-f18-s", "brand": "nikon", "name": "Nikon Z 85mm f/1.8 S", "used_price_usd": 600, "used_price_low_usd": 500, "used_price_high_usd": 690, "price_basis": "market", "mount": "nikon-z", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["nikon z 85mm f1.8 s", "nikkor z 85mm f1.8", "z 85mm f1.8 s", "z 85mm f1.8", "85mm f1.8 s"]},
    {"id": "nikon-z-28-f28", "brand": "nikon", "name": "Nikon Z 28mm f/2.8", "used_price_usd": 180, "used_price_low_usd": 150, "used_price_high_usd": 210, "price_basis": "market", "mount": "nikon-z", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["nikon z 28mm f2.8", "nikkor z 28mm f2.8", "z 28mm f2.8"]},
    {"id": "nikon-z-dx-18-140", "brand": "nikon", "name": "Nikon Z DX 18-140mm f/3.5-6.3 VR", "used_price_usd": 420, "used_price_low_usd": 350, "used_price_high_usd": 490, "price_basis": "market", "mount": "nikon-z", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["nikon z dx 18-140mm", "nikkor z dx 18-140mm", "z dx 18-140mm", "z dx 18-140"]},
    {"id": "nikon-z-dx-24-f17", "brand": "nikon", "name": "Nikon Z DX 24mm f/1.7", "used_price_usd": 240, "used_price_low_usd": 200, "used_price_high_usd": 280, "price_basis": "market", "mount": "nikon-z", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["nikon z dx 24mm f1.7", "nikkor z dx 24mm f1.7", "z dx 24mm f1.7"]},
    {"id": "fujifilm-xf-16-55-f28", "brand": "fujifilm", "name": "Fujifilm XF 16-55mm f/2.8 R LM WR", "used_price_usd": 640, "used_price_low_usd": 540, "used_price_high_usd": 750, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["xf 16-55mm f2.8 r lm wr", "xf 16-55mm f2.8", "xf 16-55 f2.8", "xf16-55"]},
    {"id": "fujifilm-xf-16-50", "brand": "fujifilm", "name": "Fujifilm XF 16-50mm f/2.8-4.8 R LM WR", "used_price_usd": 590, "used_price_low_usd": 500, "used_price_high_usd": 680, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["fujifilm xf 16-50mm", "xf 16-50mm", "xf 16-50", "xf16-50"]},
    {"id": "fujifilm-xf-10-24", "brand": "fujifilm", "name": "Fujifilm XF 10-24mm f/4 R OIS WR", "used_price_usd": 330, "used_price_low_usd": 280, "used_price_high_usd": 390, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["xf 10-24mm f4", "xf 10-24mm", "xf 10-24", "xf10-24"]},
    {"id": "fujifilm-xf-50-140", "brand": "fujifilm", "name": "Fujifilm XF 50-140mm f/2.8 R LM OIS WR", "used_price_usd": 1100, "used_price_low_usd": 910, "used_price_high_usd": 1250, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["xf 50-140mm f2.8", "xf 50-140mm", "xf 50-140", "xf50-140"]},
    {"id": "fujifilm-xf-70-300", "brand": "fujifilm", "name": "Fujifilm XF 70-300mm f/4-5.6 R LM OIS WR", "used_price_usd": 800, "used_price_low_usd": 680, "used_price_high_usd": 930, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["fujifilm xf 70-300mm", "xf 70-300mm", "xf 70-300", "xf70-300"]},
    {"id": "fujifilm-xf-18-f14", "brand": "fujifilm", "name": "Fujifilm XF 18mm f/1.4 R LM WR", "used_price_usd": 670, "used_price_low_usd": 570, "used_price_high_usd": 780, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["xf 18mm f1.4 r lm wr", "xf 18mm f1.4", "xf 18 f1.4", "xf18 f1.4"]},
    {"id": "fujifilm-xf-27-f28", "brand": "fujifilm", "name": "Fujifilm XF 27mm f/2.8 R WR", "used_price_usd": 370, "used_price_low_usd": 310, "used_price_high_usd": 430, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["xf 27mm f2.8 r wr", "xf 27mm f2.8", "xf 27 f2.8", "xf27 f2.8"]},
    {"id": "fujifilm-xf-33-f14", "brand": "fujifilm", "name": "Fujifilm XF 33mm f/1.4 R LM WR", "used_price_usd": 690, "used_price_low_usd": 580, "used_price_high_usd": 790, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["xf 33mm f1.4 r lm wr", "xf 33mm f1.4", "xf 33 f1.4", "xf33 f1.4"]},
    {"id": "fujifilm-xc-50-230", "brand": "fujifilm", "name": "Fujifilm XC 50-230mm f/4.5-6.7 OIS II", "used_price_usd": 310, "used_price_low_usd": 260, "used_price_high_usd": 360, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["fujifilm xc 50-230mm", "xc 50-230mm", "xc 50-230", "xc50-230"]},
    {"id": "sigma-16-f14-dcdn-e", "brand": "sigma", "name": "Sigma 16mm f/1.4 DC DN Contemporary (Sony E)", "used_price_usd": 260, "used_price_low_usd": 220, "used_price_high_usd": 300, "price_basis": "market", "mount": "sony-e", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["sigma 16mm f1.4 dc dn sony e", "sigma 16mm f1.4 dc dn e mount", "sigma 16mm f1.4 sony e", "sigma 16mm f1.4 e mount"]},
    {"id": "sigma-16-f14-dcdn-x", "brand": "sigma", "name": "Sigma 16mm f/1.4 DC DN Contemporary (Fujifilm X)", "used_price_usd": 260, "used_price_low_usd": 220, "used_price_high_usd": 300, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["sigma 16mm f1.4 dc dn fujifilm x", "sigma 16mm f1.4 dc dn x mount", "sigma 16mm f1.4 fuji x", "sigma 16mm f1.4 x mount"]},
    {"id": "sigma-56-f14-dcdn-e", "brand": "sigma", "name": "Sigma 56mm f/1.4 DC DN Contemporary (Sony E)", "used_price_usd": 330, "used_price_low_usd": 270, "used_price_high_usd": 380, "price_basis": "market", "mount": "sony-e", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["sigma 56mm f1.4 dc dn sony e", "sigma 56mm f1.4 dc dn e mount", "sigma 56mm f1.4 sony e", "sigma 56mm f1.4 e mount"]},
    {"id": "sigma-56-f14-dcdn-x", "brand": "sigma", "name": "Sigma 56mm f/1.4 DC DN Contemporary (Fujifilm X)", "used_price_usd": 330, "used_price_low_usd": 270, "used_price_high_usd": 380, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["sigma 56mm f1.4 dc dn fujifilm x", "sigma 56mm f1.4 dc dn x mount", "sigma 56mm f1.4 fuji x", "sigma 56mm f1.4 x mount"]},
    {"id": "sigma-18-50-f28-dcdn-e", "brand": "sigma", "name": "Sigma 18-50mm f/2.8 DC DN Contemporary (Sony E)", "used_price_usd": 450, "used_price_low_usd": 380, "used_price_high_usd": 520, "price_basis": "market", "mount": "sony-e", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["sigma 18-50mm f2.8 dc dn sony e", "sigma 18-50mm f2.8 dc dn e mount", "sigma 18-50mm f2.8 sony e", "sigma 18-50mm f2.8 e mount"]},
    {"id": "sigma-18-50-f28-dcdn-x", "brand": "sigma", "name": "Sigma 18-50mm f/2.8 DC DN Contemporary (Fujifilm X)", "used_price_usd": 450, "used_price_low_usd": 380, "used_price_high_usd": 520, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["sigma 18-50mm f2.8 dc dn fujifilm x", "sigma 18-50mm f2.8 dc dn x mount", "sigma 18-50mm f2.8 fuji x", "sigma 18-50mm f2.8 x mount"]},
    {"id": "tamron-17-70-e", "brand": "tamron", "name": "Tamron 17-70mm f/2.8 Di III-A VC RXD (Sony E)", "used_price_usd": 570, "used_price_low_usd": 480, "used_price_high_usd": 660, "price_basis": "market", "mount": "sony-e", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["tamron 17-70mm f2.8 sony e", "tamron 17-70mm f2.8 e mount", "tamron 17-70 sony e", "tamron 17-70 e mount"]},
    {"id": "tamron-17-70-x", "brand": "tamron", "name": "Tamron 17-70mm f/2.8 Di III-A VC RXD (Fujifilm X)", "used_price_usd": 570, "used_price_low_usd": 480, "used_price_high_usd": 660, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["tamron 17-70mm f2.8 fujifilm x", "tamron 17-70mm f2.8 x mount", "tamron 17-70 fuji x", "tamron 17-70 x mount"]},
    {"id": "viltrox-23-f14-e", "brand": "viltrox", "name": "Viltrox AF 23mm f/1.4 E (Sony E)", "used_price_usd": 230, "used_price_low_usd": 190, "used_price_high_usd": 270, "price_basis": "market", "mount": "sony-e", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["viltrox af 23mm f1.4 e", "viltrox 23mm f1.4 sony e", "viltrox 23mm f1.4 e mount"]},
    {"id": "viltrox-23-f14-x", "brand": "viltrox", "name": "Viltrox AF 23mm f/1.4 XF (Fujifilm X)", "used_price_usd": 175, "used_price_low_usd": 145, "used_price_high_usd": 210, "price_basis": "market", "mount": "fujifilm-x", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["viltrox af 23mm f1.4 xf", "viltrox 23mm f1.4 fujifilm x", "viltrox 23mm f1.4 fuji x", "viltrox 23mm f1.4 x mount"]},
    {"id": "viltrox-23-f14-z", "brand": "viltrox", "name": "Viltrox AF 23mm f/1.4 Z (Nikon Z)", "used_price_usd": 155, "used_price_low_usd": 130, "used_price_high_usd": 180, "price_basis": "market", "mount": "nikon-z", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["viltrox af 23mm f1.4 z", "viltrox 23mm f1.4 nikon z", "viltrox 23mm f1.4 z mount"]},
    {"id": "samyang-af-35-f18-fe", "brand": "samyang", "name": "Samyang AF 35mm f/1.8 FE (Sony E)", "used_price_usd": 280, "used_price_low_usd": 230, "used_price_high_usd": 320, "price_basis": "market", "mount": "sony-e", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["samyang af 35mm f1.8 fe", "samyang 35mm f1.8 fe", "rokinon af 35mm f1.8 fe"]},
    {"id": "samyang-af-75-f18-fe", "brand": "samyang", "name": "Samyang AF 75mm f/1.8 FE (Sony E)", "used_price_usd": 195, "used_price_low_usd": 165, "used_price_high_usd": 230, "price_basis": "market", "mount": "sony-e", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["samyang af 75mm f1.8 fe", "samyang 75mm f1.8 fe", "rokinon af 75mm f1.8 fe"]},
    {"id": "canon-ef-50-f14", "brand": "canon", "name": "Canon EF 50mm f/1.4 USM", "used_price_usd": 115, "used_price_low_usd": 95, "used_price_high_usd": 135, "price_basis": "market", "mount": "canon-ef", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon ef 50mm f1.4", "ef 50mm f1.4", "ef 50 f1.4"]},
    {"id": "canon-ef-40-f28-stm", "brand": "canon", "name": "Canon EF 40mm f/2.8 STM", "used_price_usd": 170, "used_price_low_usd": 140, "used_price_high_usd": 195, "price_basis": "market", "mount": "canon-ef", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon ef 40mm f2.8", "ef 40mm f2.8", "ef 40 f2.8"]},
    {"id": "canon-ef-35-f2-is", "brand": "canon", "name": "Canon EF 35mm f/2 IS USM", "used_price_usd": 530, "used_price_low_usd": 450, "used_price_high_usd": 620, "price_basis": "market", "mount": "canon-ef", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon ef 35mm f2 is", "ef 35mm f2 is", "ef 35 f2 is"]},
    {"id": "canon-ef-24-70-f28l-ii", "brand": "canon", "name": "Canon EF 24-70mm f/2.8L II USM", "used_price_usd": 1250, "used_price_low_usd": 1000, "used_price_high_usd": 1450, "price_basis": "market", "mount": "canon-ef", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon ef 24-70mm f2.8l ii", "ef 24-70mm f2.8l ii", "ef 24-70 f2.8l ii"]},
    {"id": "canon-ef-70-200-f28l-is-ii", "brand": "canon", "name": "Canon EF 70-200mm f/2.8L IS II USM", "used_price_usd": 1550, "used_price_low_usd": 1300, "used_price_high_usd": 1800, "price_basis": "market", "mount": "canon-ef", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon ef 70-200mm f2.8l is ii", "ef 70-200mm f2.8l is ii", "ef 70-200 f2.8l is ii"]},
    {"id": "canon-ef-16-35-f4l-is", "brand": "canon", "name": "Canon EF 16-35mm f/4L IS USM", "used_price_usd": 560, "used_price_low_usd": 470, "used_price_high_usd": 650, "price_basis": "market", "mount": "canon-ef", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon ef 16-35mm f4l", "ef 16-35mm f4l", "ef 16-35 f4l"]},
    {"id": "canon-ef-100-f28l-macro", "brand": "canon", "name": "Canon EF 100mm f/2.8L Macro IS USM", "used_price_usd": 600, "used_price_low_usd": 510, "used_price_high_usd": 690, "price_basis": "market", "mount": "canon-ef", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon ef 100mm f2.8l macro", "ef 100mm f2.8l macro", "ef 100mm f2.8l", "ef 100 f2.8l"]},
    {"id": "canon-ef-24-105-stm", "brand": "canon", "name": "Canon EF 24-105mm f/3.5-5.6 IS STM", "used_price_usd": 290, "used_price_low_usd": 240, "used_price_high_usd": 340, "price_basis": "market", "mount": "canon-ef", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon ef 24-105mm f3.5-5.6", "ef 24-105mm f3.5-5.6", "ef 24-105mm stm", "ef 24-105 stm"]},
    {"id": "canon-ef-70-300-is-ii", "brand": "canon", "name": "Canon EF 70-300mm f/4-5.6 IS II USM", "used_price_usd": 350, "used_price_low_usd": 300, "used_price_high_usd": 420, "price_basis": "estimate", "mount": "canon-ef", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["canon ef 70-300mm f4-5.6 is ii", "ef 70-300mm f4-5.6 is ii", "ef 70-300 is ii"]},
    {"id": "canon-ef-s-18-135-stm", "brand": "canon", "name": "Canon EF-S 18-135mm f/3.5-5.6 IS STM", "used_price_usd": 160, "used_price_low_usd": 135, "used_price_high_usd": 185, "price_basis": "market", "mount": "canon-ef-s", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["canon ef-s 18-135mm f3.5-5.6 is stm", "ef-s 18-135mm f3.5-5.6 is stm", "ef-s 18-135mm stm", "ef-s 18-135 stm"]},
    {"id": "canon-ef-s-55-250-stm", "brand": "canon", "name": "Canon EF-S 55-250mm f/4-5.6 IS STM", "used_price_usd": 280, "used_price_low_usd": 240, "used_price_high_usd": 330, "price_basis": "market", "mount": "canon-ef-s", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["canon ef-s 55-250mm f4-5.6 is stm", "ef-s 55-250mm f4-5.6 is stm", "ef-s 55-250mm stm", "ef-s 55-250 stm"]},
    {"id": "canon-ef-s-17-55-f28", "brand": "canon", "name": "Canon EF-S 17-55mm f/2.8 IS USM", "used_price_usd": 480, "used_price_low_usd": 410, "used_price_high_usd": 560, "price_basis": "market", "mount": "canon-ef-s", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["canon ef-s 17-55mm f2.8", "ef-s 17-55mm f2.8", "ef-s 17-55 f2.8"]},
    {"id": "canon-ef-s-10-22", "brand": "canon", "name": "Canon EF-S 10-22mm f/3.5-4.5 USM", "used_price_usd": 135, "used_price_low_usd": 110, "used_price_high_usd": 155, "price_basis": "market", "mount": "canon-ef-s", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["canon ef-s 10-22mm", "ef-s 10-22mm", "ef-s 10-22"]},
    {"id": "canon-ef-s-15-85", "brand": "canon", "name": "Canon EF-S 15-85mm f/3.5-5.6 IS USM", "used_price_usd": 250, "used_price_low_usd": 210, "used_price_high_usd": 290, "price_basis": "market", "mount": "canon-ef-s", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["canon ef-s 15-85mm", "ef-s 15-85mm", "ef-s 15-85"]},
    {"id": "canon-ef-s-18-55-is-ii", "brand": "canon", "name": "Canon EF-S 18-55mm f/3.5-5.6 IS II", "used_price_usd": 65, "used_price_low_usd": 55, "used_price_high_usd": 75, "price_basis": "market", "mount": "canon-ef-s", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["canon ef-s 18-55mm f3.5-5.6 is ii", "ef-s 18-55mm f3.5-5.6 is ii", "ef-s 18-55mm is ii", "ef-s 18-55 is ii"]},
    {"id": "canon-ef-m-22-f2", "brand": "canon", "name": "Canon EF-M 22mm f/2 STM", "used_price_usd": 240, "used_price_low_usd": 200, "used_price_high_usd": 280, "price_basis": "market", "mount": "canon-ef-m", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["canon ef-m 22mm f2", "ef-m 22mm f2", "ef-m 22 f2"]},
    {"id": "canon-ef-m-11-22", "brand": "canon", "name": "Canon EF-M 11-22mm f/4-5.6 IS STM", "used_price_usd": 230, "used_price_low_usd": 190, "used_price_high_usd": 270, "price_basis": "market", "mount": "canon-ef-m", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["canon ef-m 11-22mm", "ef-m 11-22mm", "ef-m 11-22"]},
    {"id": "canon-ef-m-55-200", "brand": "canon", "name": "Canon EF-M 55-200mm f/4.5-6.3 IS STM", "used_price_usd": 250, "used_price_low_usd": 210, "used_price_high_usd": 290, "price_basis": "market", "mount": "canon-ef-m", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["canon ef-m 55-200mm", "ef-m 55-200mm", "ef-m 55-200"]},
    {"id": "canon-ef-m-18-150", "brand": "canon", "name": "Canon EF-M 18-150mm f/3.5-6.3 IS STM", "used_price_usd": 400, "used_price_low_usd": 340, "used_price_high_usd": 470, "price_basis": "market", "mount": "canon-ef-m", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["canon ef-m 18-150mm", "ef-m 18-150mm", "ef-m 18-150"]},
    {"id": "canon-ef-m-32-f14", "brand": "canon", "name": "Canon EF-M 32mm f/1.4 STM", "used_price_usd": 410, "used_price_low_usd": 350, "used_price_high_usd": 480, "price_basis": "market", "mount": "canon-ef-m", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["canon ef-m 32mm f1.4", "ef-m 32mm f1.4", "ef-m 32 f1.4"]},
    {"id": "nikon-af-s-dx-35-f18g", "brand": "nikon", "name": "Nikon AF-S DX 35mm f/1.8G", "used_price_usd": 140, "used_price_low_usd": 115, "used_price_high_usd": 160, "price_basis": "market", "mount": "nikon-f", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["af-s dx nikkor 35mm f1.8g", "af-s dx 35mm f1.8g", "dx 35mm f1.8g"]},
    {"id": "nikon-af-s-dx-18-140", "brand": "nikon", "name": "Nikon AF-S DX 18-140mm f/3.5-5.6G ED VR", "used_price_usd": 155, "used_price_low_usd": 130, "used_price_high_usd": 180, "price_basis": "market", "mount": "nikon-f", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["af-s dx nikkor 18-140mm", "af-s dx 18-140mm", "af-s dx 18-140"]},
    {"id": "nikon-af-s-dx-18-105", "brand": "nikon", "name": "Nikon AF-S DX 18-105mm f/3.5-5.6G ED VR", "used_price_usd": 100, "used_price_low_usd": 80, "used_price_high_usd": 115, "price_basis": "market", "mount": "nikon-f", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["af-s dx nikkor 18-105mm", "af-s dx 18-105mm", "af-s dx 18-105"]},
    {"id": "nikon-af-s-70-200-f4g", "brand": "nikon", "name": "Nikon AF-S 70-200mm f/4G ED VR", "used_price_usd": 450, "used_price_low_usd": 380, "used_price_high_usd": 520, "price_basis": "market", "mount": "nikon-f", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["af-s nikkor 70-200mm f4g", "af-s 70-200mm f4g", "70-200mm f4g"]},
    {"id": "nikon-af-s-24-120-f4g", "brand": "nikon", "name": "Nikon AF-S 24-120mm f/4G ED VR", "used_price_usd": 400, "used_price_low_usd": 330, "used_price_high_usd": 460, "price_basis": "market", "mount": "nikon-f", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["af-s nikkor 24-120mm f4g", "af-s 24-120mm f4g", "24-120mm f4g"]},
    {"id": "nikon-af-s-70-300-vr", "brand": "nikon", "name": "Nikon AF-S 70-300mm f/4.5-5.6G ED VR", "used_price_usd": 260, "used_price_low_usd": 220, "used_price_high_usd": 310, "price_basis": "market", "mount": "nikon-f", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["af-s nikkor 70-300mm f4.5-5.6g", "af-s 70-300mm f4.5-5.6g", "70-300mm f4.5-5.6g"]},
    {"id": "nikon-af-s-14-24-f28g", "brand": "nikon", "name": "Nikon AF-S 14-24mm f/2.8G ED", "used_price_usd": 570, "used_price_low_usd": 480, "used_price_high_usd": 670, "price_basis": "market", "mount": "nikon-f", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["af-s nikkor 14-24mm f2.8g", "af-s 14-24mm f2.8g", "14-24mm f2.8g"]},
    {"id": "nikon-af-s-28-f18g", "brand": "nikon", "name": "Nikon AF-S 28mm f/1.8G", "used_price_usd": 310, "used_price_low_usd": 260, "used_price_high_usd": 360, "price_basis": "market", "mount": "nikon-f", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["af-s nikkor 28mm f1.8g", "af-s 28mm f1.8g", "28mm f1.8g"]},
    {"id": "nikon-af-s-105-micro", "brand": "nikon", "name": "Nikon AF-S VR Micro 105mm f/2.8G IF-ED", "used_price_usd": 470, "used_price_low_usd": 390, "used_price_high_usd": 540, "price_basis": "market", "mount": "nikon-f", "covers": "full-frame", "focus_motor": "in_lens", "aliases": ["af-s vr micro-nikkor 105mm f2.8g", "af-s micro 105mm f2.8g", "micro-nikkor 105mm f2.8g", "micro 105mm f2.8g"]},
    {"id": "nikon-af-35-f2d", "brand": "nikon", "name": "Nikon AF 35mm f/2D", "used_price_usd": 180, "used_price_low_usd": 140, "used_price_high_usd": 220, "price_basis": "estimate", "mount": "nikon-f", "covers": "full-frame", "focus_motor": "screw_drive", "aliases": ["af nikkor 35mm f2d", "af 35mm f2d", "35mm f2d"]},
    {"id": "nikon-af-80-200-f28d", "brand": "nikon", "name": "Nikon AF 80-200mm f/2.8D ED", "used_price_usd": 350, "used_price_low_usd": 290, "used_price_high_usd": 410, "price_basis": "market", "mount": "nikon-f", "covers": "full-frame", "focus_motor": "screw_drive", "aliases": ["af nikkor 80-200mm f2.8d", "af 80-200mm f2.8d"]},
    {"id": "sigma-18-35-f18-art-ef", "brand": "sigma", "name": "Sigma 18-35mm f/1.8 DC HSM Art (Canon EF)", "used_price_usd": 490, "used_price_low_usd": 410, "used_price_high_usd": 570, "price_basis": "market", "mount": "canon-ef", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["sigma 18-35mm f1.8 dc hsm art canon ef", "sigma 18-35mm f1.8 art canon ef", "sigma 18-35mm f1.8 canon ef", "sigma 18-35mm f1.8 ef mount"]},
    {"id": "sigma-18-35-f18-art-f", "brand": "sigma", "name": "Sigma 18-35mm f/1.8 DC HSM Art (Nikon F)", "used_price_usd": 490, "used_price_low_usd": 410, "used_price_high_usd": 570, "price_basis": "market", "mount": "nikon-f", "covers": "aps-c", "focus_motor": "in_lens", "aliases": ["sigma 18-35mm f1.8 dc hsm art nikon f", "sigma 18-35mm f1.8 art nikon f", "sigma 18-35mm f1.8 nikon f", "sigma 18-35mm f1.8 f mount"]},
    {"id": "nikon-af-p-dx-18-55", "brand": "nikon", "name": "Nikon AF-P DX 18-55mm f/3.5-5.6G (VR or non-VR)", "used_price_usd": 60, "used_price_low_usd": 50, "used_price_high_usd": 80, "price_basis": "estimate", "mount": "nikon-f", "covers": "aps-c", "focus_motor": "af_p", "aliases": ["af-p dx nikkor 18-55mm f3.5-5.6g vr", "af-p dx nikkor 18-55mm f3.5-5.6g", "af-p dx nikkor 18-55mm", "af-p dx 18-55mm", "af-p dx 18-55", "af-p 18-55mm", "af-p 18-55"]},
    {"id": "nikon-af-p-dx-70-300", "brand": "nikon", "name": "Nikon AF-P DX 70-300mm f/4.5-6.3G ED (VR or non-VR)", "used_price_usd": 180, "used_price_low_usd": 150, "used_price_high_usd": 210, "price_basis": "market", "mount": "nikon-f", "covers": "aps-c", "focus_motor": "af_p", "aliases": ["af-p dx nikkor 70-300mm f4.5-6.3g ed vr", "af-p dx nikkor 70-300mm f4.5-6.3g ed", "af-p dx nikkor 70-300mm", "af-p dx 70-300mm", "af-p dx 70-300"]},
    {"id": "nikon-af-p-70-300-fx", "brand": "nikon", "name": "Nikon AF-P 70-300mm f/4.5-5.6E ED VR", "used_price_usd": 450, "used_price_low_usd": 380, "used_price_high_usd": 520, "price_basis": "estimate", "mount": "nikon-f", "covers": "full-frame", "focus_motor": "af_p", "aliases": ["af-p nikkor 70-300mm f4.5-5.6e ed vr", "af-p nikkor 70-300mm f4.5-5.6e", "af-p 70-300mm f4.5-5.6e", "70-300mm f4.5-5.6e"]},
    {"id": "nikon-af-p-dx-10-20", "brand": "nikon", "name": "Nikon AF-P DX 10-20mm f/4.5-5.6G VR", "used_price_usd": 230, "used_price_low_usd": 195, "used_price_high_usd": 270, "price_basis": "market", "mount": "nikon-f", "covers": "aps-c", "focus_motor": "af_p", "aliases": ["af-p dx nikkor 10-20mm f4.5-5.6g vr", "af-p dx nikkor 10-20mm", "af-p dx 10-20mm", "af-p dx 10-20", "af-p 10-20mm", "af-p 10-20"]}
  ],
  "adapters": [
    {"id": "canon-ef-eos-r", "brand": "canon", "name": "Canon Mount Adapter EF-EOS R", "used_price_usd": 90, "used_price_low_usd": 75, "used_price_high_usd": 105, "price_basis": "estimate", "lens_mounts": ["canon-ef", "canon-ef-s"], "body_mount": "canon-rf", "af_support": "full", "aliases": ["mount adapter ef-eos r", "ef-eos r adapter", "ef-eos r", "ef to rf adapter", "ef-rf adapter"]},
    {"id": "canon-ef-eos-r-control-ring", "brand": "canon", "name": "Canon Control Ring Mount Adapter EF-EOS R", "used_price_usd": 155, "used_price_low_usd": 130, "used_price_high_usd": 180, "price_basis": "estimate", "lens_mounts": ["canon-ef", "canon-ef-s"], "body_mount": "canon-rf", "af_support": "full", "aliases": ["control ring mount adapter ef-eos r", "ef-eos r control ring", "control ring adapter"]},
    {"id": "nikon-ftz", "brand": "nikon", "name": "Nikon Mount Adapter FTZ", "used_price_usd": 150, "used_price_low_usd": 120, "used_price_high_usd": 180, "price_basis": "estimate", "lens_mounts": ["nikon-f"], "body_mount": "nikon-z", "af_support": "in_lens_motor_only", "aliases": ["mount adapter ftz", "ftz adapter", "ftz"]},
    {"id": "nikon-ftz-ii", "brand": "nikon", "name": "Nikon Mount Adapter FTZ II", "used_price_usd": 180, "used_price_low_usd": 150, "used_price_high_usd": 210, "price_basis": "estimate", "lens_mounts": ["nikon-f"], "body_mount": "nikon-z", "af_support": "in_lens_motor_only", "aliases": ["mount adapter ftz ii", "ftz ii adapter", "ftz ii", "ftz2"]},
    {"id": "sigma-mc-11-ef-e", "brand": "sigma", "name": "Sigma MC-11 Mount Converter (EF to Sony E)", "used_price_usd": 180, "used_price_low_usd": 150, "used_price_high_usd": 210, "price_basis": "estimate", "lens_mounts": ["canon-ef"], "body_mount": "sony-e", "af_support": "limited", "aliases": ["sigma mc-11", "mc-11", "mc11"]},
    {"id": "metabones-ef-e-v", "brand": "metabones", "name": "Metabones EF to E Smart Adapter V", "used_price_usd": 290, "used_price_low_usd": 250, "used_price_high_usd": 330, "price_basis": "estimate", "lens_mounts": ["canon-ef"], "body_mount": "sony-e", "af_support": "limited", "aliases": ["metabones ef to e", "metabones ef-e", "metabones smart adapter"]},
    {"id": "fringer-ef-fx-pro-ii", "brand": "fringer", "name": "Fringer EF-FX Pro II (EF to Fujifilm X)", "used_price_usd": 260, "used_price_low_usd": 220, "used_price_high_usd": 300, "price_basis": "estimate", "lens_mounts": ["canon-ef"], "body_mount": "fujifilm-x", "af_support": "limited", "aliases": ["fringer ef-fx pro ii", "ef-fx pro ii", "fringer ef-fx", "ef-fx pro"]},
    {"id": "fringer-ef-nz", "brand": "fringer", "name": "Fringer EF-NZ (EF to Nikon Z)", "used_price_usd": 195, "used_price_low_usd": 170, "used_price_high_usd": 220, "price_basis": "estimate", "lens_mounts": ["canon-ef"], "body_mount": "nikon-z", "af_support": "limited", "aliases": ["fringer ef-nz", "ef-nz"]},
    {"id": "canon-ef-eos-m", "brand": "canon", "name": "Canon Mount Adapter EF-EOS M", "used_price_usd": 100, "used_price_low_usd": 80, "used_price_high_usd": 130, "price_basis": "estimate", "lens_mounts": ["canon-ef", "canon-ef-s"], "body_mount": "canon-ef-m", "af_support": "full", "aliases": ["mount adapter ef-eos m", "ef-eos m adapter", "ef-eos m", "ef to ef-m adapter"]}
  ],
  "batteries": [
    {"id": "sony-np-fz100", "brand": "sony", "name": "Sony NP-FZ100 battery", "used_price_usd": 50, "used_price_low_usd": 35, "used_price_high_usd": 65, "price_basis": "estimate", "standard": "sony-np-fz100", "aliases": ["np-fz100", "npfz100", "fz100"]},
    {"id": "sony-np-fw50", "brand": "sony", "name": "Sony NP-FW50 battery", "used_price_usd": 25, "used_price_low_usd": 15, "used_price_high_usd": 35, "price_basis": "estimate", "standard": "sony-np-fw50", "aliases": ["np-fw50", "npfw50", "fw50"]},
    {"id": "canon-lp-e6", "brand": "canon", "name": "Canon LP-E6N / LP-E6NH battery", "used_price_usd": 55, "used_price_low_usd": 40, "used_price_high_usd": 70, "price_basis": "estimate", "standard": "canon-lp-e6", "aliases": ["lp-e6nh", "lpe6nh", "lp-e6n", "lpe6n"]},
    {"id": "canon-lp-e6-original", "brand": "canon", "name": "Canon LP-E6 battery", "used_price_usd": 55, "used_price_low_usd": 40, "used_price_high_usd": 70, "price_basis": "estimate", "standard": "canon-lp-e6", "usb_charge": false, "aliases": ["lp-e6", "lpe6"]},
    {"id": "canon-lp-e6p", "brand": "canon", "name": "Canon LP-E6P battery", "used_price_usd": 55, "used_price_low_usd": 40, "used_price_high_usd": 70, "price_basis": "estimate", "standard": "canon-lp-e6", "aliases": ["lp-e6p", "lpe6p"]},
    {"id": "canon-lp-e17", "brand": "canon", "name": "Canon LP-E17 battery", "used_price_usd": 35, "used_price_low_usd": 25, "used_price_high_usd": 45, "price_basis": "estimate", "standard": "canon-lp-e17", "aliases": ["lp-e17", "lpe17"]},
    {"id": "nikon-en-el15", "brand": "nikon", "name": "Nikon EN-EL15b / EN-EL15c battery", "used_price_usd": 45, "used_price_low_usd": 30, "used_price_high_usd": 60, "price_basis": "estimate", "standard": "nikon-en-el15", "aliases": ["en-el15c", "en-el15b", "enel15c", "enel15b"]},
    {"id": "nikon-en-el15a", "brand": "nikon", "name": "Nikon EN-EL15a battery", "used_price_usd": 45, "used_price_low_usd": 30, "used_price_high_usd": 60, "price_basis": "estimate", "standard": "nikon-en-el15", "usb_charge": false, "aliases": ["en-el15a", "enel15a"]},
    {"id": "nikon-en-el15-original", "brand": "nikon", "name": "Nikon EN-EL15 battery", "used_price_usd": 45, "used_price_low_usd": 30, "used_price_high_usd": 60, "price_basis": "estimate", "standard": "nikon-en-el15", "usb_charge": false, "aliases": ["en-el15", "enel15"]},
    {"id": "nikon-en-el25", "brand": "nikon", "name": "Nikon EN-EL25 / EN-EL25a battery", "used_price_usd": 40, "used_price_low_usd": 30, "used_price_high_usd": 50, "price_basis": "estimate", "standard": "nikon-en-el25", "aliases": ["en-el25a", "en-el25", "enel25"]},
    {"id": "fujifilm-np-w126", "brand": "fujifilm", "name": "Fujifilm NP-W126 / NP-W126S battery", "used_price_usd": 35, "used_price_low_usd": 25, "used_price_high_usd": 45, "price_basis": "estimate", "standard": "fujifilm-np-w126", "aliases": ["np-w126s", "np-w126", "npw126s", "npw126"]},
    {"id": "fujifilm-np-w235", "brand": "fujifilm", "name": "Fujifilm NP-W235 battery", "used_price_usd": 50, "used_price_low_usd": 35, "used_price_high_usd": 65, "price_basis": "estimate", "standard": "fujifilm-np-w235", "aliases": ["np-w235", "npw235"]},
    {"id": "canon-lp-e19", "brand": "canon", "name": "Canon LP-E19 battery", "used_price_usd": 110, "used_price_low_usd": 90, "used_price_high_usd": 140, "price_basis": "estimate", "standard": "canon-lp-e19", "aliases": ["lp-e19", "lpe19"]},
    {"id": "nikon-en-el18", "brand": "nikon", "name": "Nikon EN-EL18d / EN-EL18c battery", "used_price_usd": 120, "used_price_low_usd": 90, "used_price_high_usd": 140, "price_basis": "estimate", "standard": "nikon-en-el18", "aliases": ["en-el18d", "en-el18c", "enel18d", "enel18c"]},
    {"id": "sony-np-sa100", "brand": "sony", "name": "Sony NP-SA100 battery", "used_price_usd": 120, "used_price_low_usd": 90, "used_price_high_usd": 140, "price_basis": "estimate", "standard": "sony-np-sa100", "aliases": ["np-sa100", "npsa100"]},
    {"id": "canon-lp-e8", "brand": "canon", "name": "Canon LP-E8 battery", "used_price_usd": 25, "used_price_low_usd": 15, "used_price_high_usd": 35, "price_basis": "estimate", "standard": "canon-lp-e8", "aliases": ["lp-e8", "lpe8"]},
    {"id": "canon-lp-e10", "brand": "canon", "name": "Canon LP-E10 battery", "used_price_usd": 20, "used_price_low_usd": 15, "used_price_high_usd": 30, "price_basis": "estimate", "standard": "canon-lp-e10", "aliases": ["lp-e10", "lpe10"]},
    {"id": "canon-lp-e12", "brand": "canon", "name": "Canon LP-E12 battery", "used_price_usd": 25, "used_price_low_usd": 15, "used_price_high_usd": 35, "price_basis": "estimate", "standard": "canon-lp-e12", "aliases": ["lp-e12", "lpe12"]},
    {"id": "nikon-en-el14a", "brand": "nikon", "name": "Nikon EN-EL14a battery", "used_price_usd": 30, "used_price_low_usd": 20, "used_price_high_usd": 40, "price_basis": "estimate", "standard": "nikon-en-el14", "aliases": ["en-el14a", "enel14a"]}
  ],
  "battery_support": [
    {"body": "canon-eos-r5-ii", "battery": "canon-lp-e6p", "level": "full"},
    {"body": "canon-eos-r5-ii", "battery": "canon-lp-e6", "level": "limited"},
    {"body": "canon-eos-r6-iii", "battery": "canon-lp-e6p", "level": "full"},
    {"body": "canon-eos-r6-iii", "battery": "canon-lp-e6", "level": "limited"},
    {"body": "nikon-z5-ii", "battery": "nikon-en-el15", "level": "full"},
    {"body": "nikon-z5-ii", "battery": "nikon-en-el15a", "level": "full"},
    {"body": "nikon-z6-iii", "battery": "nikon-en-el15", "level": "full"},
    {"body": "nikon-z6-iii", "battery": "nikon-en-el15a", "level": "full"},
    {"body": "nikon-zf", "battery": "nikon-en-el15", "level": "full"},
    {"body": "nikon-zf", "battery": "nikon-en-el15a", "level": "full"},
    {"body": "nikon-z8", "battery": "nikon-en-el15", "level": "full"},
    {"body": "nikon-z8", "battery": "nikon-en-el15a", "level": "full"}
  ],
  "chargers": [
    {"id": "sony-bc-qz1", "brand": "sony", "name": "Sony BC-QZ1 charger", "used_price_usd": 50, "used_price_low_usd": 35, "used_price_high_usd": 65, "price_basis": "estimate", "charges": "sony-np-fz100", "aliases": ["bc-qz1", "bcqz1", "np-fz100 charger", "np-fz100 battery charger", "npfz100 charger", "npfz100 battery charger", "fz100 charger", "fz100 battery charger"]},
    {"id": "sony-bc-trw", "brand": "sony", "name": "Sony BC-TRW charger", "used_price_usd": 25, "used_price_low_usd": 15, "used_price_high_usd": 35, "price_basis": "estimate", "charges": "sony-np-fw50", "aliases": ["bc-trw", "bctrw", "np-fw50 charger", "np-fw50 battery charger", "npfw50 charger", "npfw50 battery charger", "fw50 charger", "fw50 battery charger"]},
    {"id": "canon-lc-e6", "brand": "canon", "name": "Canon LC-E6 charger", "used_price_usd": 35, "used_price_low_usd": 25, "used_price_high_usd": 45, "price_basis": "estimate", "charges": "canon-lp-e6", "aliases": ["lc-e6e", "lc-e6", "lce6", "lp-e6nh charger", "lp-e6nh battery charger", "lpe6nh charger", "lpe6nh battery charger", "lp-e6n charger", "lp-e6n battery charger", "lpe6n charger", "lpe6n battery charger", "lp-e6 charger", "lp-e6 battery charger", "lpe6 charger", "lpe6 battery charger", "lp-e6p charger", "lp-e6p battery charger", "lpe6p charger", "lpe6p battery charger"]},
    {"id": "canon-lc-e17", "brand": "canon", "name": "Canon LC-E17 charger", "used_price_usd": 30, "used_price_low_usd": 20, "used_price_high_usd": 40, "price_basis": "estimate", "charges": "canon-lp-e17", "aliases": ["lc-e17e", "lc-e17", "lce17", "lp-e17 charger", "lp-e17 battery charger", "lpe17 charger", "lpe17 battery charger"]},
    {"id": "nikon-mh-25a", "brand": "nikon", "name": "Nikon MH-25a charger", "used_price_usd": 40, "used_price_low_usd": 30, "used_price_high_usd": 50, "price_basis": "estimate", "charges": "nikon-en-el15", "aliases": ["mh-25a", "mh25a", "mh-25", "en-el15c charger", "en-el15c battery charger", "en-el15b charger", "en-el15b battery charger", "enel15c charger", "enel15c battery charger", "enel15b charger", "enel15b battery charger", "en-el15a charger", "en-el15a battery charger", "enel15a charger", "enel15a battery charger", "en-el15 charger", "en-el15 battery charger", "enel15 charger", "enel15 battery charger"]},
    {"id": "nikon-mh-32", "brand": "nikon", "name": "Nikon MH-32 charger", "used_price_usd": 35, "used_price_low_usd": 25, "used_price_high_usd": 45, "price_basis": "estimate", "charges": "nikon-en-el25", "aliases": ["mh-32", "mh32", "en-el25a charger", "en-el25a battery charger", "en-el25 charger", "en-el25 battery charger", "enel25 charger", "enel25 battery charger"]},
    {"id": "fujifilm-bc-w126s", "brand": "fujifilm", "name": "Fujifilm BC-W126S charger", "used_price_usd": 30, "used_price_low_usd": 20, "used_price_high_usd": 40, "price_basis": "estimate", "charges": "fujifilm-np-w126", "aliases": ["bc-w126s", "bcw126s", "bc-w126", "np-w126s charger", "np-w126s battery charger", "np-w126 charger", "np-w126 battery charger", "npw126s charger", "npw126s battery charger", "npw126 charger", "npw126 battery charger"]},
    {"id": "fujifilm-bc-w235", "brand": "fujifilm", "name": "Fujifilm BC-W235 charger", "used_price_usd": 45, "used_price_low_usd": 35, "used_price_high_usd": 55, "price_basis": "estimate", "charges": "fujifilm-np-w235", "aliases": ["bc-w235", "bcw235", "np-w235 charger", "np-w235 battery charger", "npw235 charger", "npw235 battery charger"]},
    {"id": "canon-lc-e19", "brand": "canon", "name": "Canon LC-E19 charger", "used_price_usd": 150, "used_price_low_usd": 120, "used_price_high_usd": 180, "price_basis": "estimate", "charges": "canon-lp-e19", "aliases": ["lc-e19", "lce19", "lp-e19 charger", "lp-e19 battery charger", "lpe19 charger", "lpe19 battery charger"]},
    {"id": "nikon-mh-33", "brand": "nikon", "name": "Nikon MH-33 charger", "used_price_usd": 110, "used_price_low_usd": 90, "used_price_high_usd": 130, "price_basis": "estimate", "charges": "nikon-en-el18", "aliases": ["mh-33", "mh33", "en-el18d charger", "en-el18d battery charger", "en-el18c charger", "en-el18c battery charger", "enel18d charger", "enel18d battery charger", "enel18c charger", "enel18c battery charger"]},
    {"id": "sony-bc-sad1", "brand": "sony", "name": "Sony BC-SAD1 charger", "used_price_usd": 130, "used_price_low_usd": 100, "used_price_high_usd": 160, "price_basis": "estimate", "charges": "sony-np-sa100", "aliases": ["bc-sad1", "bcsad1", "np-sa100 charger", "np-sa100 battery charger", "npsa100 charger", "npsa100 battery charger"]},
    {"id": "canon-lc-e8", "brand": "canon", "name": "Canon LC-E8 charger", "used_price_usd": 20, "used_price_low_usd": 15, "used_price_high_usd": 30, "price_basis": "estimate", "charges": "canon-lp-e8", "aliases": ["lc-e8e", "lc-e8", "lce8", "lp-e8 charger", "lp-e8 battery charger", "lpe8 charger", "lpe8 battery charger"]},
    {"id": "canon-lc-e10", "brand": "canon", "name": "Canon LC-E10 charger", "used_price_usd": 15, "used_price_low_usd": 10, "used_price_high_usd": 20, "price_basis": "estimate", "charges": "canon-lp-e10", "aliases": ["lc-e10e", "lc-e10", "lce10", "lp-e10 charger", "lp-e10 battery charger", "lpe10 charger", "lpe10 battery charger"]},
    {"id": "canon-lc-e12", "brand": "canon", "name": "Canon LC-E12 charger", "used_price_usd": 15, "used_price_low_usd": 10, "used_price_high_usd": 20, "price_basis": "estimate", "charges": "canon-lp-e12", "aliases": ["lc-e12e", "lc-e12", "lce12", "lp-e12 charger", "lp-e12 battery charger", "lpe12 charger", "lpe12 battery charger"]},
    {"id": "nikon-mh-24", "brand": "nikon", "name": "Nikon MH-24 charger", "used_price_usd": 20, "used_price_low_usd": 15, "used_price_high_usd": 30, "price_basis": "estimate", "charges": "nikon-en-el14", "aliases": ["mh-24", "mh24", "en-el14a charger", "en-el14a battery charger", "enel14a charger", "enel14a battery charger"]}
  ],
  "memory_cards": [
    {"id": "sandisk-extreme-pro-sd-128", "brand": "sandisk", "name": "SanDisk Extreme PRO SDXC 128GB (V30)", "used_price_usd": 25, "used_price_low_usd": 18, "used_price_high_usd": 35, "price_basis": "estimate", "format": "sd", "generic": false, "speed_class": "v30", "aliases": ["sandisk extreme pro sdxc", "sandisk extreme pro"]},
    {"id": "sandisk-extreme-sd-64", "brand": "sandisk", "name": "SanDisk Extreme SDXC 64GB (V30)", "used_price_usd": 12, "used_price_low_usd": 8, "used_price_high_usd": 18, "price_basis": "estimate", "format": "sd", "generic": false, "speed_class": "v30", "aliases": ["sandisk extreme sdxc", "sandisk extreme 64gb", "sandisk extreme"]},
    {"id": "kingston-canvas-select-plus-64", "brand": "kingston", "name": "Kingston Canvas Select Plus SDXC 64GB (V10)", "used_price_usd": 8, "used_price_low_usd": 5, "used_price_high_usd": 12, "price_basis": "estimate", "format": "sd", "generic": false, "speed_class": "v10", "aliases": ["kingston canvas select plus", "canvas select plus"]},
    {"id": "sony-tough-sd-64", "brand": "sony", "name": "Sony TOUGH SF-G 64GB SDXC (V90)", "used_price_usd": 60, "used_price_low_usd": 45, "used_price_high_usd": 80, "price_basis": "estimate", "format": "sd", "generic": false, "speed_class": "v90", "aliases": ["sony tough sf-g", "sony tough", "sf-g64t"]},
    {"id": "sony-cfexpress-a-80", "brand": "sony", "name": "Sony CEA-G80T CFexpress Type A 80GB", "used_price_usd": 120, "used_price_low_usd": 90, "used_price_high_usd": 150, "price_basis": "estimate", "format": "cfexpress-a", "generic": false, "speed_class": null, "aliases": ["sony cfexpress type a", "sony cfexpress a", "cea-g80t"]},
    {"id": "sony-xqd-g-64", "brand": "sony", "name": "Sony XQD G Series 64GB", "used_price_usd": 60, "used_price_low_usd": 45, "used_price_high_usd": 80, "price_basis": "estimate", "format": "xqd", "generic": false, "speed_class": null, "aliases": ["sony xqd g", "sony xqd", "qd-g64f"]},
    {"id": "prograde-cfexpress-b-128", "brand": "prograde", "name": "ProGrade Digital CFexpress Type B 128GB", "used_price_usd": 80, "used_price_low_usd": 60, "used_price_high_usd": 110, "price_basis": "estimate", "format": "cfexpress-b", "generic": false, "speed_class": null, "aliases": ["prograde cfexpress type b", "prograde cfexpress"]},
    {"id": "generic-sd", "brand": "generic", "name": "SD card (unspecified model)", "used_price_usd": 10, "used_price_low_usd": 5, "used_price_high_usd": 15, "price_basis": "estimate", "format": "sd", "generic": true, "speed_class": null, "aliases": ["sd memory card", "sdxc card", "sdhc card", "sd card"]},
    {"id": "generic-xqd", "brand": "generic", "name": "XQD card (unspecified model)", "used_price_usd": 40, "used_price_low_usd": 28, "used_price_high_usd": 55, "price_basis": "estimate", "format": "xqd", "generic": true, "speed_class": null, "aliases": ["xqd card", "xqd"]},
    {"id": "generic-cfexpress-b", "brand": "generic", "name": "CFexpress Type B card (unspecified model)", "used_price_usd": 50, "used_price_low_usd": 35, "used_price_high_usd": 70, "price_basis": "estimate", "format": "cfexpress-b", "generic": true, "speed_class": null, "aliases": ["cfexpress type b", "cfexpress b"]},
    {"id": "generic-cfexpress-a", "brand": "generic", "name": "CFexpress Type A card (unspecified model)", "used_price_usd": 90, "used_price_low_usd": 65, "used_price_high_usd": 120, "price_basis": "estimate", "format": "cfexpress-a", "generic": true, "speed_class": null, "aliases": ["cfexpress type a", "cfexpress a"]},
    {"id": "lexar-professional-sd-64", "brand": "lexar", "name": "Lexar Professional 1066x SDXC 64GB (V30)", "used_price_usd": 15, "used_price_low_usd": 10, "used_price_high_usd": 22, "price_basis": "estimate", "format": "sd", "generic": false, "speed_class": "v30", "aliases": ["lexar professional 1066x", "lexar 1066x"]},
    {"id": "lexar-cfexpress-b-128", "brand": "lexar", "name": "Lexar Professional CFexpress Type B 128GB", "used_price_usd": 90, "used_price_low_usd": 65, "used_price_high_usd": 120, "price_basis": "estimate", "format": "cfexpress-b", "generic": false, "speed_class": null, "aliases": ["lexar professional cfexpress type b", "lexar cfexpress type b", "lexar cfexpress b"]},
    {"id": "sandisk-extreme-pro-cf-64", "brand": "sandisk", "name": "SanDisk Extreme PRO CompactFlash 64GB (UDMA 7)", "used_price_usd": 35, "used_price_low_usd": 25, "used_price_high_usd": 48, "price_basis": "estimate", "format": "cf", "generic": false, "speed_class": null, "aliases": ["sandisk extreme pro compactflash", "sandisk extreme pro cf"]},
    {"id": "generic-cf", "brand": "generic", "name": "CompactFlash card (unspecified model)", "used_price_usd": 15, "used_price_low_usd": 10, "used_price_high_usd": 25, "price_basis": "estimate", "format": "cf", "generic": true, "speed_class": null, "aliases": ["compactflash card", "compact flash card", "cf card", "compactflash"]},
    {"id": "generic-sd-v10", "brand": "generic", "name": "SD card rated Class 10 / U1 / V10 (unspecified model)", "used_price_usd": 9, "used_price_low_usd": 5, "used_price_high_usd": 15, "price_basis": "estimate", "format": "sd", "generic": true, "speed_class": "v10", "aliases": ["v10 sd card", "u1 sd card", "class 10 sd card"]},
    {"id": "generic-sd-v30", "brand": "generic", "name": "SD card rated U3 / V30 (unspecified model)", "used_price_usd": 15, "used_price_low_usd": 10, "used_price_high_usd": 22, "price_basis": "estimate", "format": "sd", "generic": true, "speed_class": "v30", "aliases": ["v30 sd card", "u3 sd card"]},
    {"id": "generic-sd-v60", "brand": "generic", "name": "SD card rated V60 (unspecified model)", "used_price_usd": 30, "used_price_low_usd": 20, "used_price_high_usd": 40, "price_basis": "estimate", "format": "sd", "generic": true, "speed_class": "v60", "aliases": ["v60 sd card"]},
    {"id": "generic-sd-v90", "brand": "generic", "name": "SD card rated V90 (unspecified model)", "used_price_usd": 65, "used_price_low_usd": 45, "used_price_high_usd": 90, "price_basis": "estimate", "format": "sd", "generic": true, "speed_class": "v90", "aliases": ["v90 sd card"]}
  ],
  "ambiguous_aliases": [
    {"alias": "sigma 30mm f1.4 dc dn", "products": ["sigma-30-f14-dcdn-e", "sigma-30-f14-dcdn-x"]},
    {"alias": "sigma 30mm f1.4", "products": ["sigma-30-f14-dcdn-e", "sigma-30-f14-dcdn-x"]},
    {"alias": "tamron 28-75mm f2.8 di iii vxd g2", "products": ["tamron-28-75-g2-e", "tamron-28-75-g2-z"]},
    {"alias": "tamron 28-75mm f2.8 di iii", "products": ["tamron-28-75-g2-e", "tamron-28-75-g2-z"]},
    {"alias": "tamron 28-75mm f2.8 g2", "products": ["tamron-28-75-g2-e", "tamron-28-75-g2-z"]},
    {"alias": "tamron 28-75mm f2.8", "products": ["tamron-28-75-g2-e", "tamron-28-75-g2-z"]},
    {"alias": "tamron 28-75 g2", "products": ["tamron-28-75-g2-e", "tamron-28-75-g2-z"]},
    {"alias": "sigma 16mm f1.4 dc dn", "products": ["sigma-16-f14-dcdn-e", "sigma-16-f14-dcdn-x"]},
    {"alias": "sigma 16mm f1.4", "products": ["sigma-16-f14-dcdn-e", "sigma-16-f14-dcdn-x"]},
    {"alias": "sigma 56mm f1.4 dc dn", "products": ["sigma-56-f14-dcdn-e", "sigma-56-f14-dcdn-x"]},
    {"alias": "sigma 56mm f1.4", "products": ["sigma-56-f14-dcdn-e", "sigma-56-f14-dcdn-x"]},
    {"alias": "sigma 18-50mm f2.8 dc dn", "products": ["sigma-18-50-f28-dcdn-e", "sigma-18-50-f28-dcdn-x"]},
    {"alias": "sigma 18-50mm f2.8", "products": ["sigma-18-50-f28-dcdn-e", "sigma-18-50-f28-dcdn-x"]},
    {"alias": "tamron 17-70mm f2.8 di iii-a vc rxd", "products": ["tamron-17-70-e", "tamron-17-70-x"]},
    {"alias": "tamron 17-70mm f2.8", "products": ["tamron-17-70-e", "tamron-17-70-x"]},
    {"alias": "tamron 17-70", "products": ["tamron-17-70-e", "tamron-17-70-x"]},
    {"alias": "viltrox af 23mm f1.4", "products": ["viltrox-23-f14-e", "viltrox-23-f14-x", "viltrox-23-f14-z"]},
    {"alias": "viltrox 23mm f1.4", "products": ["viltrox-23-f14-e", "viltrox-23-f14-x", "viltrox-23-f14-z"]},
    {"alias": "sigma 18-35mm f1.8 dc hsm art", "products": ["sigma-18-35-f18-art-ef", "sigma-18-35-f18-art-f"]},
    {"alias": "sigma 18-35mm f1.8 art", "products": ["sigma-18-35-f18-art-ef", "sigma-18-35-f18-art-f"]},
    {"alias": "sigma 18-35mm f1.8", "products": ["sigma-18-35-f18-art-ef", "sigma-18-35-f18-art-f"]},
    {"alias": "sigma 18-35 f1.8", "products": ["sigma-18-35-f18-art-ef", "sigma-18-35-f18-art-f"]},
    {"alias": "canon 24-105mm f4l", "products": ["canon-ef-24-105-l", "canon-rf-24-105-l"]},
    {"alias": "24-105mm f4l", "products": ["canon-ef-24-105-l", "canon-rf-24-105-l"]}
  ]
}
```

### 5.2 `data/seed/listings.json`

The listing texts are fictional demo listings, not real sellers.

```json
{
  "listings": [
    {"id": "L01", "source": "demo", "raw_text": "Sony a7 III body - low shutter count (~8k)\nComes with 1 battery and charger. No lens.\nAsking $950"},
    {"id": "L02", "source": "demo", "raw_text": "Sony FE 50mm f/1.8 prime lens, great condition, caps included. $140"},
    {"id": "L03", "source": "demo", "raw_text": "SanDisk Extreme PRO 128GB SDXC card - barely used - $22"},
    {"id": "L04", "source": "demo", "raw_text": "Canon EOS R6 body only, battery included, NO charger. $1,150 firm"},
    {"id": "L05", "source": "demo", "raw_text": "Canon EF 50mm f/1.8 STM - $85"},
    {"id": "L06", "source": "demo", "raw_text": "Genuine Canon LP-E17 battery, $30"},
    {"id": "L07", "source": "demo", "raw_text": "Nikon Z6 + FTZ adapter + Nikon AF 50mm f/1.8D\nIncludes 64GB SD card. $1,000"},
    {"id": "L08", "source": "demo", "raw_text": "Fujifilm X-T2 body w/ 2 batteries, no charger\nAlso have a 16-50 kit lens if you want it\n$430"},
    {"id": "L09", "source": "demo", "raw_text": "Fujifilm X-T3 body, battery, charger and 64GB SD card included. $600"},
    {"id": "L10", "source": "demo", "raw_text": "Sigma 30mm f/1.4 DC DN Contemporary, mint, with hood. $210"},
    {"id": "L11", "source": "demo", "raw_text": "🔥 SONY A7III w/ 28-70 kit lens + 2 batts + chrgr!! $1.1k obo"},
    {"id": "L12", "source": "demo", "raw_text": "Kingston Canvas Select Plus 64GB SD card, $8 - fast enough for anything!!"},
    {"id": "L13", "source": "demo", "raw_text": "Nikon Z6 II body, 2x EN-EL15c, MH-25a charger. $1,150"},
    {"id": "L14", "source": "demo", "raw_text": "Tamron 28-75mm f/2.8 G2 for Nikon Z mount, $600"}
  ],
  "kits": [
    {"id": "kit-a", "name": "Sony a7 III starter", "listing_ids": ["L01", "L02", "L03"], "blurb": "Body, lens and card from three sellers. Does it all work together?"},
    {"id": "kit-b", "name": "Canon R6 with an EF lens", "listing_ids": ["L04", "L05", "L06"], "blurb": "A full-frame Canon body, a cheap EF lens and a spare battery."},
    {"id": "kit-c", "name": "Nikon Z6 adapter bundle", "listing_ids": ["L07"], "blurb": "A Z6 bundle with an adapter, an older lens and an SD card."},
    {"id": "kit-d", "name": "Fujifilm X-T3 and a Sigma prime", "listing_ids": ["L09", "L10"], "blurb": "An X-T3 with everything included, plus a Sigma prime of unstated mount."},
    {"id": "kit-e", "name": "Fujifilm X-T2 body deal", "listing_ids": ["L08"], "blurb": "An older Fujifilm body without a charger and a vague kit lens."},
    {"id": "kit-f", "name": "Two lenses, no body yet", "listing_ids": ["L02", "L05"], "blurb": "Two 50mm lenses for different systems and no camera yet."},
    {"id": "kit-g", "name": "Messy real-world listings", "listing_ids": ["L11", "L12"], "blurb": "Shorthand, emoji and a seller who says the card is fast enough."},
    {"id": "kit-h", "name": "Nikon Z6 II with a third-party zoom", "listing_ids": ["L13", "L14"], "blurb": "A Tamron zoom sold in two mounts; the listing names the mount."}
  ]
}
```

### 5.3 Data notes (put a short version in the README's limitations)

- **Battery families:** most batteries are modeled per family. The LP-E6 and EN-EL15 catalogs separate variants whose compatibility differs. USB charging is recorded per body.
- **In-camera USB charging:** Nikon Z bodies charge only the EN-EL15b and EN-EL15c in the camera; the EN-EL15a and the original EN-EL15 need the MH-25a charger ([Z6III manual](https://onlinemanual.nikonimglib.com/z6III/en/charging_the_battery_24.html), [Nikon USB charging guide](https://www.nikonusa.com/learn-and-explore/c/tips-and-techniques/how-to-charge-a-nikon-z-series-mirrorless-camera-using-usb)). Canon's original LP-E6 cannot be charged in the camera. Whether a Canon body charges the LP-E6N in camera varies by model and was not verified, so the LP-E6N / LP-E6NH product is treated as chargeable.
- **EN-EL15 bodies:** the Nikon Z5II, Z6III, Zf and Z8 take the EN-EL15c, EN-EL15b and EN-EL15a but not the original EN-EL15, so they have `battery_support` rows. The other EN-EL15 bodies, including the DSLRs, take every variant ([EN-EL15c compatibility](https://onlinemanual.nikonimglib.com/notice/en-el15c/en/), [Z5II manual](https://onlinemanual.nikonimglib.com/z5II/en/compatible_accessories_375.html)).
- **EN-EL14 bodies:** Nikon lists only the EN-EL14a for the D3400, D3500, D5300 and D5600, so the catalog has no plain EN-EL14 product. A listing that says "EN-EL14" stays UNKNOWN.
- **Prices:** each product has `used_price_low_usd` and `used_price_high_usd`, a used-price range researched on 2026-11-29, and `used_price_usd`, the typical price inside it; `price_basis` is `market` or `estimate`. `scripts/camera_prices.py` writes them from its table (sources in `docs/price-sources.md`).
- **Generic cards:** these products (`generic: true`) stand for "a card of this format, model unknown". They are only matched when no specific card was named in the same clause (§7.2, step 3). They carry no speed rating, so a 4K body flags them with `speed_unknown`.
- **USB charging unknown:** the Canon EOS RP, EOS R10, EOS R3 and EOS R1, the Canon EOS M50, M50 Mark II, M200 and M100, the Nikon D780 (it charges only an EN-EL15b or EN-EL15c in camera) and the Fujifilm X-H1 have `usb_charging: null` on purpose, because the maker does not clearly document in-camera USB charging. KITWISE reports charging as UNKNOWN for them unless a charger is in the kit, instead of claiming a fact that wasn't verified. The Canon EOS R100 and every Canon and Nikon DSLR except the D780 have `usb_charging: false`. The Canon EOS M6 Mark II charges its LP-E17 over USB ([manual](https://cam.start.canon/en/C006/manual/html/UG-11_Reference_0030.html)).
- **LP-E6P bodies:** the Canon EOS R5 Mark II and R6 Mark III support LP-E6P fully and LP-E6N/LP-E6NH with limits. The original LP-E6 is incompatible. [R5 Mark II manual](https://cam.start.canon/en/C017/manual/html/UG-00_Before_0080.html), [R6 Mark III manual](https://cam.start.canon/en/C022/manual/html/UG-11_Reference_0090.html).
- **4K card speed:** `sd_4k_min` is the minimum SD rating for each body's *standard* 4K recording (U3/V30 for every 4K body here, from the makers' card pages, for example the [EOS 90D](https://hk.canon/en/support/8204576200) and [D850](https://onlinemanual.nikonimglib.com/d850/en/19_technical_notes_12.html)). The exception is the Canon EOS 5D Mark IV, whose 4K Motion JPEG needs a 90 MB/s UHS-I card, so it is V90 ([card page](https://hk.canon/en/support/8203014100)). Higher-bitrate modes, such as ALL-I or 4K 120p, can need V60 or V90. The a6000 and a7 II record no 4K, and the Nikon Z6, Z7 and Z9 and the Canon EOS R1 take no SD cards, so they have no requirement.
- **Third-party lenses in two mounts:** the Sigma 30mm f/1.4 (Sony E and Fujifilm X), the Tamron 28-75mm G2 (Sony E and Nikon Z) and the Sigma 18-35mm f/1.8 Art (Canon EF and Nikon F) share ambiguous aliases. A mount hint in the same phrase ("for Nikon Z", "(Canon EF)") picks the version; without one the answer is UNKNOWN.
- **DSLR mounts and autofocus:**
  - Canon APS-C DSLRs list `also_mounts: ["canon-ef"]`: EF lenses mount on them natively. EF-S lenses do not mount on full-frame EF bodies.
  - Nikon DX lenses mount on FX bodies and give `crop_mode`.
  - `screw_drive_af: true` marks Nikon bodies with the AF motor that AF and AF-D lenses need. The D3x00 and D5x00 bodies have `false`, so those lenses are manual focus only there.
  - AF-P lenses (the DX 18-55mm, DX 70-300mm, DX 10-20mm and the FX 70-300mm E) follow Nikon's compatibility list: full on the D850, D780, D500, D7500, D5600, D3500 and D3400; limited on the D810, D750, D7200 and D5300 (firmware update needed); none on the D610. The VR and non-VR versions of the DX zooms behave the same, so each is one product. Other E-type lenses are left out.
- **CompactFlash:** the Canon 5D Mark II takes only CF cards; the 5D Mark III, 5D Mark IV, 7D Mark II and Nikon D810 take CF and SD. CF cards, like XQD and CFexpress, carry no speed rating, so they are not checked for 4K.
- **Adding a product:**
  1. Add it to `catalog.json` with lowercase aliases.
  2. Rebuild.
  3. Run `python scripts/catalog_format.py` to copy the catalog into §5.1 (a test checks they match).
  4. Update the §4.5 counts and the goldens only if the change is intended.

---

## 6. Build pipeline

### 6.1 `scripts/build_graph.py`: behavior contract

- **CLI:**
  - `python scripts/build_graph.py [--out PATH] [--force]`. The default `--out` is `data/kitwise.rl`.
  - Exit 2 if `--out` does not end in `.rl`.
  - Exit 2 if the target exists and `--force` is not given.
- **Build into a temp file:** build into `<dir>/.building-<name>.rl` in the same directory, then `os.replace` it onto the target. The temp name **must end in `.rl`**: Relate picks the store layout from the path, and any other suffix creates a directory store. Delete a stale temp file first.
- **Write order (all through the `Store` wrapper, autocommit):**
  1. `SCHEMA_STATEMENTS`
  2. `CREATE_BRANDS` (`rows=catalog.brands`)
  3. `CREATE_MOUNTS`
  4. `CREATE_SENSOR_FORMATS`
  5. `CREATE_IMAGE_CIRCLE_COVERS` (`pairs=catalog.image_circle_covers`)
  6. `CREATE_BATTERY_STANDARDS`
  7. `CREATE_CARD_FORMATS`
  8. `CREATE_SPEED_CLASSES` (`rows=catalog.speed_classes`), then `CREATE_SPEED_CLASS_MEETS` (`pairs=catalog.speed_class_meets`)
  9. `CREATE_BODIES`, `CREATE_BODY_EXTRA_MOUNTS`, `CREATE_LENSES`, `CREATE_ADAPTERS`, `CREATE_BATTERIES`, `CREATE_BATTERY_SUPPORT` (`rows=catalog.battery_support`), `CREATE_CHARGERS`, `CREATE_MEMORY_CARDS`
  10. `CREATE_BODY_4K_NEEDS` (`rows=catalog.bodies`), then `CREATE_CARD_RATINGS` (`rows=catalog.memory_cards`)
  11. `CREATE_ALIASES`. The rows are the **sorted, de-duplicated** pairs `(normalize(alias), product_id)` over every product alias plus every `ambiguous_aliases` entry, each passed as `{"text", "product_id"}`.
  12. Load `Vocabulary` from the graph (§7.2). Parse each seed listing with the **rules parser** and set `source` from the seed.
  13. `CREATE_LISTINGS` (fields `id, title, raw_text, price_usd, parser, source, excluded`).
  14. `CREATE_OFFERS` (`listing_id, product_id, position, includes`).
  15. `CREATE_UNRESOLVED` (`listing_id, id, text, kind_hint, reason, candidates`).
  16. `CREATE_SUGGESTIONS`. One row `{unresolved_id, product_id, rank}` per entry of each unresolved mention's `suggestions`, with `rank` 0, 1, 2 in list order.
  17. `CREATE_KITS` (`rows=seed.kits`).
- **Output:** a sorted-keys JSON summary on stdout: `store`, `nodes`, `relationships`, `labels`, `relationship_types`, `fingerprint`. Compute it before closing.

### 6.2 Build Cypher (`kitwise/queries.py`, copy exactly)

```python
SCHEMA_STATEMENTS = (
    "CREATE CONSTRAINT product_id IF NOT EXISTS FOR (n:Product) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT brand_id IF NOT EXISTS FOR (n:Brand) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT mount_id IF NOT EXISTS FOR (n:Mount) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT sensor_format_id IF NOT EXISTS FOR (n:SensorFormat) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT battery_standard_id IF NOT EXISTS FOR (n:BatteryStandard) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT card_format_id IF NOT EXISTS FOR (n:CardFormat) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT speed_class_id IF NOT EXISTS FOR (n:SpeedClass) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT alias_text IF NOT EXISTS FOR (n:Alias) REQUIRE n.text IS UNIQUE",
    "CREATE CONSTRAINT listing_id IF NOT EXISTS FOR (n:Listing) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT unresolved_id IF NOT EXISTS FOR (n:UnresolvedMention) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT kit_id IF NOT EXISTS FOR (n:Kit) REQUIRE n.id IS UNIQUE",
)
```

```cypher
// CREATE_BRANDS
UNWIND $rows AS r
CREATE (:Brand {id: r.id, name: r.name, keywords: r.keywords})

// CREATE_MOUNTS
UNWIND $rows AS r
CREATE (:Mount {id: r.id, name: r.name, keywords: r.keywords})

// CREATE_SENSOR_FORMATS
UNWIND $rows AS r
CREATE (:SensorFormat {id: r.id, name: r.name})

// CREATE_IMAGE_CIRCLE_COVERS
UNWIND $pairs AS pair
MATCH (a:SensorFormat {id: pair[0]}), (b:SensorFormat {id: pair[1]})
CREATE (a)-[:IMAGE_CIRCLE_COVERS]->(b)

// CREATE_BATTERY_STANDARDS
UNWIND $rows AS r
CREATE (:BatteryStandard {id: r.id, name: r.name})

// CREATE_CARD_FORMATS
UNWIND $rows AS r
CREATE (:CardFormat {id: r.id, name: r.name})

// CREATE_SPEED_CLASSES
UNWIND $rows AS r
CREATE (:SpeedClass {id: r.id, name: r.name})

// CREATE_SPEED_CLASS_MEETS
UNWIND $pairs AS pair
MATCH (a:SpeedClass {id: pair[0]}), (b:SpeedClass {id: pair[1]})
CREATE (a)-[:MEETS]->(b)

// CREATE_BODIES
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (m:Mount {id: r.mount}), (s:SensorFormat {id: r.sensor}),
      (bs:BatteryStandard {id: r.battery})
CREATE (p:Product:Body {id: r.id, kind: 'body', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                        generic: false, usb_charging: r.usb_charging, mount_id: r.mount,
                        screw_drive_af: r.screw_drive_af, af_p: r.af_p})
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:HAS_MOUNT]->(m)
CREATE (p)-[:HAS_SENSOR]->(s)
CREATE (p)-[:USES_BATTERY]->(bs)
WITH p, r
UNWIND r.cards AS card_format_id
MATCH (cf:CardFormat {id: card_format_id})
CREATE (p)-[:ACCEPTS_CARD]->(cf)

// CREATE_BODY_EXTRA_MOUNTS
UNWIND $rows AS r
UNWIND coalesce(r.also_mounts, []) AS mount_id
MATCH (b:Body {id: r.id}), (m:Mount {id: mount_id})
CREATE (b)-[:HAS_MOUNT]->(m)

// CREATE_BODY_4K_NEEDS
UNWIND $rows AS r
WITH r WHERE r.sd_4k_min IS NOT NULL
MATCH (b:Body {id: r.id}), (s:SpeedClass {id: r.sd_4k_min})
CREATE (b)-[:NEEDS_FOR_4K]->(s)

// CREATE_LENSES
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (m:Mount {id: r.mount}), (s:SensorFormat {id: r.covers})
CREATE (p:Product:Lens {id: r.id, kind: 'lens', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                        generic: false, focus_motor: r.focus_motor})
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:HAS_MOUNT]->(m)
CREATE (p)-[:COVERS]->(s)

// CREATE_ADAPTERS
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (bm:Mount {id: r.body_mount})
CREATE (p:Product:Adapter {id: r.id, kind: 'adapter', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                           generic: false, af_support: r.af_support})
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:FITS_BODY_MOUNT]->(bm)
WITH p, r
UNWIND r.lens_mounts AS lens_mount_id
MATCH (lm:Mount {id: lens_mount_id})
CREATE (p)-[:ACCEPTS_LENS_MOUNT]->(lm)

// CREATE_BATTERIES
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (bs:BatteryStandard {id: r.standard})
CREATE (p:Product:Battery {id: r.id, kind: 'battery', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                           generic: false, usb_charge: r.usb_charge})
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:IS_STANDARD]->(bs)

// CREATE_BATTERY_SUPPORT
UNWIND $rows AS r
MATCH (b:Body {id: r.body})-[:USES_BATTERY]->(:BatteryStandard)<-[:IS_STANDARD]-(x:Battery {id: r.battery})
CREATE (b)-[:SUPPORTS_BATTERY {level: r.level}]->(x)

// CREATE_CHARGERS
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (bs:BatteryStandard {id: r.charges})
CREATE (p:Product:Charger {id: r.id, kind: 'charger', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                           generic: false})
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:CHARGES]->(bs)

// CREATE_MEMORY_CARDS
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (cf:CardFormat {id: r.format})
CREATE (p:Product:MemoryCard {id: r.id, kind: 'memory_card', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                              generic: r.generic})
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:IS_FORMAT]->(cf)

// CREATE_CARD_RATINGS
UNWIND $rows AS r
WITH r WHERE r.speed_class IS NOT NULL
MATCH (m:MemoryCard {id: r.id}), (s:SpeedClass {id: r.speed_class})
CREATE (m)-[:RATED]->(s)

// CREATE_ALIASES
UNWIND $rows AS r
MERGE (a:Alias {text: r.text})
WITH a, r
MATCH (p:Product {id: r.product_id})
CREATE (a)-[:ALIAS_OF]->(p)

// CREATE_LISTINGS
UNWIND $rows AS r
CREATE (:Listing {id: r.id, title: r.title, raw_text: r.raw_text, price_usd: r.price_usd,
                  parser: r.parser, source: r.source, excluded: r.excluded})

// CREATE_OFFERS
UNWIND $rows AS r
MATCH (l:Listing {id: r.listing_id}), (p:Product {id: r.product_id})
CREATE (l)-[:OFFERS {position: r.position, includes: r.includes}]->(p)

// CREATE_UNRESOLVED
UNWIND $rows AS r
MATCH (l:Listing {id: r.listing_id})
CREATE (l)-[:HAS_UNRESOLVED]->(u:UnresolvedMention {id: r.id, text: r.text, kind_hint: r.kind_hint,
                                                     reason: r.reason})
WITH u, r
UNWIND r.candidates AS candidate_id
MATCH (c:Product {id: candidate_id})
CREATE (u)-[:CANDIDATE]->(c)

// CREATE_SUGGESTIONS
UNWIND $rows AS r
MATCH (u:UnresolvedMention {id: r.unresolved_id}), (p:Product {id: r.product_id})
CREATE (u)-[:SUGGESTED {rank: r.rank}]->(p)

// CREATE_KITS
UNWIND $rows AS r
CREATE (k:Kit {id: r.id, name: r.name, blurb: r.blurb})
WITH k, r
UNWIND range(0, size(r.listing_ids) - 1) AS i
MATCH (l:Listing {id: r.listing_ids[i]})
CREATE (k)-[:INCLUDES {position: i}]->(l)
```

Store each `// NAME` block as a Python string constant with that name in `kitwise/queries.py`. Put all Cypher in that module and nowhere else.

### 6.3 Inspection and fingerprint Cypher (copy exactly)

```cypher
// STATS_LABELS
MATCH (n)
UNWIND labels(n) AS label
RETURN label, count(*) AS nodes
ORDER BY label

// STATS_RELATIONSHIPS
MATCH ()-[r]->()
RETURN type(r) AS type, count(*) AS relationships
ORDER BY type

// STATS_TOTALS
CALL () { MATCH (n) RETURN count(n) AS nodes }
CALL () { MATCH ()-[r]->() RETURN count(r) AS relationships }
RETURN nodes, relationships

// FINGERPRINT_NODES
MATCH (n)
RETURN labels(n) AS labels, properties(n) AS props

// FINGERPRINT_RELATIONSHIPS
MATCH (a)-[r]->(b)
RETURN coalesce(a.id, a.text) AS from_key, type(r) AS type, properties(r) AS props, coalesce(b.id, b.text) AS to_key
```

### 6.4 `kitwise/store.py`: contract

- **`store_path()`:** returns `$KITWISE_STORE` if set, else `<repo>/data/kitwise.rl`.
- **`Store(path=None, read_only=True)`:**
  - Opens with `relate.connect(path, read_only=read_only)`.
  - In read-only mode, raises `FileNotFoundError("Relate store not found at <path>. Run: python scripts/build_graph.py")` when the path is missing.
  - It is a context manager.
- **`run(cypher, params=None) -> list[dict]`:** returns `[dict(row) for row in conn.execute(cypher, params or {}).fetchall()]`.
- **`envelope(cypher, params=None)`:** returns `{"columns": [d[0] for d in cursor.description or []], "rows": [row.to_dict() for row in rows]}`. This mirrors `relate --mode envelope`.
- **`stats()`:** returns `{"nodes", "relationships", "labels": {label: n}, "relationship_types": {type: n}}`.
- **`fingerprint()`:** the SHA-256 hex digest of `"\n".join(N + ["--"] + R)`, where:
  - `N` is `sorted(json.dumps({"labels": sorted(r["labels"]), "props": r["props"]}, sort_keys=True))` over `FINGERPRINT_NODES`;
  - `R` is `sorted(json.dumps(r, sort_keys=True))` over `FINGERPRINT_RELATIONSHIPS`.
- **`relate_version()`:** returns `relate.__version__`.

---

## 7. Parsing

The parser only extracts mentions and maps them to catalog products through the graph's `Alias` nodes. It never decides compatibility.

### 7.1 Constants (`kitwise/parser_rules.py`, copy exactly)

```python
CLAUSE_SPLIT_RE = re.compile(r"[\n;!?()]|(?<!\d),|,(?!\d{3}(?!\d))|(?<!\d)\.(?!\d)|\s-\s")
PARAGRAPH_SPLIT_RE = re.compile(r"\n[ \t]*\n")
PRICE_RE = re.compile(
    r"\$\s?(?P<k>\d+(?:\.\d+)?)\s?k\b"
    r"|\$\s?(?P<d>\d{1,3}(?:,\d{3})+|\d{1,3}(?:\.\d{3})+(?!\d)|\d+)(?:\.(?P<dc>\d{1,2}))?"
    r"|(?P<u>\d{1,3}(?:,\d{3})+|\d{1,3}(?:\.\d{3})+(?!\d)|\d+)(?:\.(?P<uc>\d{1,2}))?\s?(?:usd|dollars)\b"
    r"|\busd\s?(?P<v>\d{1,3}(?:,\d{3})+|\d{1,3}(?:\.\d{3})+(?!\d)|\d+)(?:\.(?P<vc>\d{1,2}))?"
    # "450$": a standalone number, not the end of a model code ("LP-E6 $30") or the start of the next price.
    r"|(?<![a-z0-9.\-])(?P<a>\d{1,3}(?:,\d{3})+|\d{1,3}(?:\.\d{3})+(?!\d)|\d+)(?:\.(?P<ac>\d{1,2}))?\s?\$(?!\s?\d)",
    re.IGNORECASE,
)
GENERATION_SUFFIX_RE = re.compile(
    r"^\s*(?:s\s+)?(?:(?:mark|mk)\.?\s*(?:ii|iii|iv|v|2|3|4|5)|ii|iii|iv|m[2-5])(?![a-z0-9])"
)
LENS_LIKE_RE = re.compile(
    r"(?<![a-z0-9.])\d{1,3}(?:-\d{1,3})?mm(?![a-z0-9])|(?<![a-z0-9.])\d{2,3}-\d{2,3}(?![a-z0-9])"
)
GENERIC_KEYWORD_RES = (
    ("battery", re.compile(r"(?<![a-z0-9])(?:bat{1,2}[ae]?r{1,2}(?:y|ies|ys)|batts?)(?![a-z0-9])")),
    ("charger", re.compile(r"(?<![a-z0-9])(?:cha?r?ge?rs?)(?![a-z0-9])")),
    ("memory_card", re.compile(r"(?<![a-z0-9])(?:memory cards?|\d+\s?gb cards?)(?![a-z0-9])")),
    ("adapter", re.compile(r"(?<![a-z0-9])adapters?(?![a-z0-9])")),
)
EXCLUDES_LENS_RE = re.compile(
    r"(?<![a-z0-9])(?:body only|no lens|no lenses|without lens|without a lens)(?![a-z0-9])"
    r"(?! (?:adapters?|caps?|hoods?|cloth|pen|bag|case|filters?|mount))"
)
BODY_WORD_RE = re.compile(r"(?<![a-z0-9])(?:body|camera)(?![a-z0-9])")
LENS_WORD_RE = re.compile(r"(?<![a-z0-9])lens(?![a-z0-9])")
ACCESSORY_KINDS = ("battery", "charger", "memory_card")
LLM_KINDS = ("body", "lens", "adapter", "battery", "charger", "memory_card", "other")
SUGGEST_STOPWORDS = frozenset({
    "a", "an", "the", "and", "with", "w/", "for", "kit", "lens", "body", "camera", "only", "new", "used",
    "mint", "mount", "adapter", "battery", "batteries", "charger", "card", "also", "have", "if", "you",
    "want", "it", "is", "in", "of",
})
SUGGEST_LIMIT = 3
```

**`normalize(text)`** applies these steps in order:
1. Replace `α` and `Α` with `a`, then lowercase.
2. `re.sub(r"\bf/\s*(?=\d)", "f", t)`, so `f/1.8` becomes `f1.8`; then `85/1.8` becomes `85 f1.8` and `1:1.8` becomes `f1.8`.
3. `re.sub(r"(\d)\s+mm\b", r"\1mm", t)`, so `50 mm` becomes `50mm`.
4. `re.sub(r"[^a-z0-9./+\-]+", " ", t)`.
5. Collapse whitespace and strip.

Phrase matching for mount and brand keywords uses `(?<![a-z0-9])` + `re.escape(phrase)` + `(?![a-z0-9])`. Alias patterns come from `kitwise/spelling.py` (`alias_pattern`), which keeps the same boundaries but accepts common spellings, so the catalog does not need every one:
- **Generations:** an alias that ends in a Roman numeral, such as "a7 iii", also matches "a7 mark iii", "a7 mk3", "a7 mk 3", "a7 m3", "a7iii" and "a7 lll". A bare digit ("z6 2") is not accepted.
- **Separators:** a space in an alias also matches a hyphen ("eos-r6"); a hyphen next to a letter is optional ("xt3", "x t3"); a space may sit between a digit and the next letter ("f4 l"); in a hyphenated model code, a space or hyphen may sit between a letter and the next digit ("x-t 3", "xt-4").
- **Apertures:** "f1.4" also matches "1.4" ("EF 50mm 1.4").
- **Focal lengths:** "50mm" also matches "50" ("Nikkor Z 50 1.8 S").
- **Stabilization:** "IS" may come before STM or USM ("ef-s 18-135mm stm" matches "EF-S 18-135mm IS STM").

Seller shorthand the rules parser reads (each case has a test in `tests/test_listing_edge_cases.py`):
- "16gb sd" or "64GB SDXC" without the word "card" is an SD card.
- "Charger: no" is read like "Charger? no": not included. "Sold separately" counts as not included even when the price follows it.
- "with everything" and "everything included" cover the battery and charger (not a memory card) unless the listing names them; "everything works" says nothing about accessories.
- A listing that says an accessory is both included and not included asks the seller instead of picking one.
- "450$" is a price; the digits of a model code ("LP-E6 $30") are not.
- A question for the seller never quotes the price ("rf 24-105 lens", not "rf 24-105 lens usd 500").
- "$1.100" and "1.200$" use a dot as the thousands separator: $1,100 and $1,200.
- **Faulty items:** in a listing without a camera, a fault (`ITEM_FAULT_RE`: "for parts", "as-is", "not working", "untested", "broken", "fungus", "haze", "separation", "AF not working", …) turns every lens and accessory in it into an `item_condition` mention with that product as its candidate, and adds the product to `excluded_product_ids` so a Gemini reading cannot add it back. "No fungus, haze or scratches", "fungus free" and "never broken" are not faults.
- "kit lens", "stock lens" or "standard lens" with no named lens is an unresolved lens (`no_match`): the seller is asked which lens.
- A focal length with an aperture ("Sony 85 1.8") that matches no product is an unresolved lens, never silently dropped. A thread size next to a cap, filter or hood ("58mm lens cap", "UV filter 49mm") is not a lens.
- Checklists: "❌ charger" or "charger ❌" is not included; "✅ battery" or "battery ✅" is.
- A title that starts with "SOLD", "WTB", "wanted", "ISO" or "looking for" (or ends in "sold") is not an offer: its products are blocked and a `not_for_sale` mention is recorded. "Charger sold separately" is not such a title.
- "USD 650" is a price.
- Apertures written "85/1.8", "24-70/4" or "1:1.8G" read as "85 f1.8", "24-70 f4" and "f1.8g" (`normalize`).
- A camera error code ("Err 20", "error 70") in a statement about the camera is a `body_condition`; in a lens or accessory listing it is an `item_condition`.
- In a listing that also sells the camera, a fault in a clause that names the lens ("Lens has fungus.") makes the lens an `item_condition`; "lens cap broken" does not.
- "(EF)", "(EF-S)", "(RF)" next to a lens name are mount hints; "ef" and "rf" are mount keywords of Canon EF and RF, and "24-105 f4L" without a mount is ambiguous between the EF and RF lenses.
- A generic SD card with a stated speed class ("SDXC 64GB U3", "SD card V30", "V90 SD card") is the generic SD card of that class (`generic-sd-v10`, `-v30`, `-v60`, `-v90`), so the 4K check uses the stated speed. A named card keeps its own rating.
- A battery code followed by "charger" or "battery charger" ("LP-E6 battery charger") is a charger for that battery family: each first-party charger carries those aliases.
- "dummy", "replica" and "display model" next to a camera name mean it is not a working camera.
- **Mount hints:** "for Canon" and "for Nikon" are mount keywords of the Canon and Nikon mounts. When a mention stays ambiguous in its clause, a mount keyword elsewhere in the same listing settles it if exactly one candidate's mount is named ("Sigma 30mm f1.4 DC DN. Fits Sony E mount.").

The negation and doubt constants live in `kitwise/negation.py`; its module docstring and §7.2 describe them.

**`suggestion_tokens(text)`** turns text into tokens for "Did you mean …?":
1. Split `normalize(text)` on spaces.
2. Strip a trailing `mm` from any token longer than 2 characters, so `16-50mm` becomes `16-50`.
3. Drop tokens shorter than 2 characters, tokens in `SUGGEST_STOPWORDS`, and repeats. Keep the order.

### 7.2 Rules parser: `parse_listing(listing_id, raw_text, vocab) -> ParsedListing`

**Vocabulary.** `Vocabulary.from_store(store)` loads:
- `aliases`: the rows of `ALIAS_VOCABULARY` (§8.3), kept in the order returned: alias length descending, then alias ascending. Each row has `alias`, `product_ids` (sorted), `kinds`, `generic`, and `mount_keywords` (one list per product id).
- `brand_keywords`: from `BRAND_KEYWORDS`.
- For each alias row, `tokens = set(suggestion_tokens(alias))`, precomputed once.
- `list_words`: `LIST_WORDS` plus every word of every alias and brand keyword, minus `CUE_WORDS`. These are the words that may sit between a cue and its item ("no original Sony NP-FZ100 battery or charger").

**`Vocabulary.suggest(text, kind_hint) -> list[str]`** produces the "Did you mean …?" candidates. It is the parser's job, not a compatibility decision:
1. `mention = set(suggestion_tokens(text))`.
2. Go over every **non-generic** alias row. If `kind_hint` is not null, skip rows whose `kinds` don't contain it.
3. `hits = mention ∩ row.tokens`. Skip the row unless at least one hit contains a digit. This stops "canon" alone from suggesting every Canon product.
4. Each product of the row scores `len(hits)`, keeping its best score over all its aliases.
5. Return up to `SUGGEST_LIMIT` product ids, sorted by score descending, then id ascending.

**Steps:**

1. **Price:** Select one USD asking price from the listing. Skip shipping, deposits, historical prices and amounts marked with a different currency. Prefer a labeled asking price. If the remaining amounts disagree, return `None`.
   - Group `k`, as in `$1.1k`, is `float(k) * 1000`, rounded to 2 decimals.
   - Otherwise use the `d`/`dc` or `u`/`uc` groups, with commas removed.
2. **Title:** the first non-empty line, stripped, cut to 80 characters.
3. **Clauses:** split the raw text with `CLAUSE_SPLIT_RE`, `normalize` each part, and drop empty parts. Keep a trailing parenthesized mount with its lens name. A dollar amount following a camera name is a price. Each clause also gets a context:
   - **Sentence:** clauses joined only by commas form one sentence. A clause's context holds the tokens of the clauses before and after it in its sentence, with `,` tokens between them.
   - **Header list:** within a paragraph (paragraphs are split by `PARAGRAPH_SPLIT_RE`), a clause that is only a negative cue, such as "Not included:" or "Does not come with", opens a list. Every later clause of the paragraph is inside it, until a clause that starts with a positive cue such as "Included" or "Comes with".

   A camera named as the target of a cage, case or box does not count as an offered body. A body described as faulty or untested adds a seller question. The Gemini merge respects these exclusions.

   An item, either an accepted alias match or a generic keyword, is **negated** when, in this order:
   1. Its own clause says so: after skipping list words, the text right after it is a negative cue that ends the clause ("charger and battery not included", "charger is not included"), or the text right before it ends with a negative cue ("no charger", "w/o battery", "does not come with a charger"). Then it is negated.
   2. Otherwise, a positive cue right after it ("battery included") or right before it ("with battery", "+ 2 batts") means it is not negated.
   3. Otherwise, it is negated if its clause is inside a header list, if the sentence before it ends with a list cue (every negative cue except `no`) that is followed by an item, after skipping list words ("NOT included: charger, battery", "without battery, charger or card", but not "battery is not included, charger is"), or, for accessory kinds only, if the sentence after it starts with a negative cue that ends a clause ("battery, charger not included", but not the camera in "A6700, battery is not included").
   4. Last, for accessory kinds only (the **doubt rule**): it is **unclear** if a word in `DOUBT_WORDS` ("not", "lost", "except", "needs", "dead", …) sits within `DOUBT_WINDOW` (4) tokens before or after it, with no word from `DOUBT_BARRIERS` ("but", "with", "included", …) in between. A doubt word after the item does not count when the next noun after it is in `OTHER_NOUNS` ("3 batts no charger", "battery, no issues"). An unclear accessory makes no offer and no hit; it is recorded as unresolved with `text = clause[:80]`, `kind_hint` = its kind and `reason` `unclear`. The evaluation Cypher then treats the kind like any unresolved mention, so the graph decides what it means: charging is `UNKNOWN` on a body that needs a charger and `WARN` on one that charges over USB. This rule does not read the sentence; it only refuses to claim an accessory is included when the words around it cast doubt, so an unusual phrasing ends in a question for the seller, never in a false `ok`.

   An item word of an accessory kind is a **feature**, not an item, when the next word is in `FEATURE_WORDS` ("battery charges over USB", "battery grip", "dual SD card slots"). A feature is skipped: no offer, no hit, but its span stays taken.

   For each clause, in order:
   - **Alias matching, two passes over the vocabulary.**
     - Pass 1 uses only non-generic aliases. Pass 2 uses only generic aliases, and skips any alias whose kind already has an unambiguous non-generic match in this clause.
     - Within a pass, aliases are taken longest-first. Every occurrence is accepted unless it overlaps an already accepted span.
     - Process the accepted matches in position order:
       - **Feature, negated or unclear:** skip a feature. A negated match adds its kind to `excluded` and makes no offer. An unclear match becomes an `unclear` unresolved mention (rule 4 above).
       - **Variant suffix:** after a match, check for a generation suffix or the rest of a lens aperture. For a body alias without a generation, the rules also check a following number with `spelling.number_after`. A suffix that extends the match produces an `unknown_variant` mention and records the matched product ids as `base_product_ids`.
       - **More than one product:** keep the candidates whose mount `keywords` appear as phrases in the clause. If exactly one remains, resolve to it. Otherwise the match becomes unresolved with `reason` `ambiguous`, `text` = the alias, and `candidates` = the sorted product ids.
       - **Otherwise:** add an offer `{product_id, kind}`.
   - **Generic keywords** (`GENERIC_KEYWORD_RES`, in that order). Skip any occurrence that overlaps a span, or whose kind already has an unambiguous match in this clause. For the rest:
     - Skip it if it is a feature. Otherwise it is `negated` by the rules above.
     - Record `{kind, negated, text}`, where `text` is one token before the keyword plus the keyword.
     - Add its span.
   - **Lens exclusion:** if `EXCLUDES_LENS_RE` matches the clause, add `lens` to `excluded`.
   - **Unknown lenses:** each `LENS_LIKE_RE` match outside the spans becomes unresolved with `kind_hint` `lens` and `reason` `no_match`. Its `text` is one token before, the match, and two tokens after (for example "a 16-50 kit lens"). Add its span.
   - **Brand rule:** applies only if the clause had no lens-like match and no body or lens alias match, and either no alias match at all or a token that looks like a model code (`MODEL_CODE_RE`, for example "a7r3") outside every span.
   - **Unread model codes:** in such a clause, when the brand rule records nothing, every token that matches `MODEL_CODE_RE` outside every span and is not next to a word in `ACCESSORY_NEIGHBORS` ("DMW-BLK22 battery") becomes a candidate: `text` is the code, with a brand keyword before it and up to two `GENERATION_WORDS` after it ("panasonic g9 ii"); `kind_hint` is `lens` if the clause has `LENS_WORD_RE`, else `body`; `reason` is `no_match`. At finalize, the candidates are added to the unresolved mentions only when the listing has no body offer and no unresolved body mention, so a model KITWISE cannot read ends as `UNKNOWN`, not as "no camera body".
     - If a brand keyword appears together with `BODY_WORD_RE`, record unresolved `body` with `no_match` and `text = clause[:80]`.
     - Otherwise, if a brand keyword appears together with `LENS_WORD_RE`, record unresolved `lens` the same way.
4. **Finalize:**
   - **Offers:** de-duplicate by `product_id`, keeping the first occurrence, and number them with `position` 0…n-1. `body_ids` are the offers whose kind is `body`.
   - **Generic hits**, in order:
     - Negated: add the kind to `excluded` (no duplicates).
     - An accessory kind with exactly one body in the listing: add the kind to `includes` (no duplicates).
     - `adapter`: ignore it if the listing has an adapter offer. Otherwise record unresolved `adapter` with `no_match`.
     - Anything else: record unresolved with that kind and `generic_without_body`.
   - **Includes:** `includes` is set only on the single body's offer. Every other offer gets `[]`.
   - **Lens specs** (before finalize): a `lens` `no_match` mention with a focal length and a maximum aperture (`LENS_SPEC_RE`: "24-70mm f4", "50 f 1.8"; a whole-number aperture needs its "f") is compared with the catalog lenses that mount on a body offered in the same listing (`LENS_SPECS`). Its other words, up to "lens", must be in the lens's name, aliases or mount keywords. Exactly one such lens becomes an offer and a `read_as` note `{text, product_id, body_id}`; several make the mention `ambiguous` with them as candidates. A focal length alone is never an offer: with exactly one such lens it becomes `ambiguous` with that one candidate, so the question names it. Before any of this, `normalize` joins a focal range written with a space or any dash ("24 50mm", "24 – 50 mm", "24–50mm") into "24-50mm", and a typographic dash in an aperture range ("f/3.5–5.6") into "-". The space form is joined only when the short end is 8mm or more, the long end is at least 1.5 times it and at most 800mm, and the word before is not a number of up to three digits, "x" or "usd", so "2 50mm lenses", "$24 50mm" and "35 50 85mm" stay apart. " - " splits clauses except between a number and "NNmm".
   - **Camera lists after "for":** a body that follows a body marked `reference` ("lens for Nikon Z5"), with only joining words or brand names between them ("Z6, Z7 and Z8"), is a `reference` too.
   - **Unresolved mentions:** de-duplicate by `(text, kind_hint, reason)`, then assign ids `"<listing_id>-U<n>"` starting at 1. Joining words at the end of `text` ("and", "with", "or") are dropped. The merge keeps a variant unresolved when the model returns only one of its base products.
   - `parser = "rules"`.
5. **Suggestions:** every unresolved mention gets `suggestions`.
   - For reasons `no_match` and `unknown_variant`: `vocab.suggest(text, kind_hint)`.
   - For `ambiguous`, `generic_without_body` and `unclear`: `[]`. Ambiguous mentions already have `candidates`.

   Examples: "a 16-50 kit lens" → `["fujifilm-xc-16-50", "fujifilm-xf-16-50", "nikon-z-dx-16-50"]`; "canon eos r6 mark iv" → `["canon-eos-r6-ii", "canon-eos-r6-iii", "canon-eos-r6"]`.

### 7.3 `ParsedListing` (JSON contract)

```json
{"id": "L08", "title": "Fujifilm X-T2 body w/ 2 batteries, no charger", "raw_text": "…", "price_usd": 430.0,
 "parser": "rules", "excluded": ["charger"],
 "offers": [{"product_id": "fujifilm-x-t2", "position": 0, "includes": ["battery"]}],
 "unresolved": [{"id": "L08-U1", "text": "a 16-50 kit lens", "kind_hint": "lens", "reason": "no_match", "candidates": [],
                 "suggestions": ["fujifilm-xc-16-50", "fujifilm-xf-16-50", "nikon-z-dx-16-50"]}]}
```

### 7.4 LLM reading, merged with the rules: `kitwise/parser_llm.py`, `llm_providers.py`, `llm_merge.py`

An LLM reads the listing; the graph still decides. The rules parser always runs as well, and the two readings are merged so that the LLM can add what the rules missed but cannot remove what they found. Without a key, KITWISE runs on the rules parser alone.

**Configuration** (environment variables; `start.py` also reads them from the gitignored `kitwise.env`, see `kitwise.env.example`, without overriding the shell):

| Env var | Meaning |
|---|---|
| `GEMINI_API_KEY` (or `GOOGLE_API_KEY`), `KITWISE_GEMINI_MODEL` | Gemini; `KITWISE_GEMINI_MODEL` may list several models, separated by commas, to try first (a leading `models/` is dropped). By default KITWISE tries `gemini-2.5-flash`, `gemini-flash-lite-latest`, then `gemini-flash-latest`. When a model answers 404, 429, 500, 502, 503 or 504, or times out (15 s), the next is tried; once those are used up, the key's own stable Flash models are listed (`GET /v1beta/models`, newest first, lite last). At most 5 models within 45 seconds. Thinking is kept low: `thinkingBudget: 0` for Gemini 2.5 Flash, `thinkingLevel: low` for Gemini 3 Flash models, nothing for aliases. |

**`available_providers()`** (no network call) returns `rules` and `gemini`, each `{available, reason}`; without a key, Gemini's `reason` is `"set GEMINI_API_KEY"`. Gemini is the only LLM reader: an earlier version also had Anthropic, OpenAI and a local Ollama server, removed to keep one reader to document, test and demo. Any other parser name is a 400 `bad_parser` (API) or a usage error (CLI).

**Transport** (`kitwise/llm_providers.py`): `urllib.request`, a 30-second timeout, no SDKs.
- **Gemini:** `POST https://generativelanguage.googleapis.com/v1beta/models/<model>:generateContent` with headers `x-goog-api-key` (the key never goes in the URL) and `content-type: application/json`. The body is `{systemInstruction: {parts: [{text: SYSTEM_PROMPT}]}, contents: [{role: "user", parts: [{text: raw_text}]}], generationConfig: {responseMimeType: "application/json", responseSchema: GEMINI_SCHEMA, temperature: 0}}`. `GEMINI_SCHEMA` requires `items[]` with `text`, `kind` (enum `LLM_KINDS`) and `included`, and allows `unclear` and `name`. The answer is the concatenation of `candidates[0].content.parts[*].text`, skipping parts marked `thought`.

**System prompt (exact):**
```text
You extract camera-gear mentions from one used-marketplace listing, which can be in any language. Return ONLY a JSON object: {"items": [{"text": string, "kind": "body"|"lens"|"adapter"|"battery"|"charger"|"memory_card"|"other", "included": boolean, "unclear": boolean, "name": string}]}. text: copy the item's words exactly as written in the listing (brand, model, focal length, aperture). included: false when the listing says the item is not included, missing, lost, broken or sold separately (for example 'no charger'). unclear: true when the listing does not make clear whether the item is included. name: the standard brand and model name of a camera body, lens or adapter (for example 'Nikon Z6 II' for 'zed 6 mark two'), whenever the listing identifies the model, even misspelled, abbreviated or spelled out; leave it out when the model is not identified, and never add a model number or generation the listing does not give. Only extract: do not assess compatibility, and list only items the listing mentions.
```

**Validation, in `validate_items(payload)`.** Raise `ValueError` on any violation.
- Strip a leading and trailing Markdown code fence, then parse the JSON.
- The payload must be an object with an `items` list. Keep at most 30 items.
- Each item: `text` is a non-empty string of at most 160 characters; `kind` is in `LLM_KINDS`; `included` is a boolean, defaulting to true; `unclear`, if present, is a boolean (kept only when true); `name`, if present, is a string (kept when non-blank and at most 120 characters).

**Grounding, in `llm_merge.grounded(items, raw_text)`.** An item counts only when every word of `normalize(text)` is a word of the normalized listing, or when its text without spaces and hyphens appears in the listing written the same way ("A7 III" in "A7III", "64GB" in "64 GB"). Other items are ignored and listed in `llm_notes.ignored`, so a model cannot invent a product.

**Resolution, in `parse_listing_from_items(listing_id, raw_text, items, vocab, parser_name)`.** For each grounded item, `clause = normalize(item.text)`, then:
- **Kind `other`:** ignore it.
- **`unclear` is true:** record unresolved with `reason` `unclear` and `kind_hint` = the kind.
- **Alias matches found:** apply them as in §7.2 step 3. If `included` is false, add the item's kind to `excluded` instead of creating an offer.
- **A body name that disagrees:** when the words resolved to one body and the item has a `name`, the name must agree: `vocab.exact_product(name)` is that body, or `vocab.same_product(name, body)` (the name only rewords one of the body's catalog names, ignoring brand words, `NAME_DESCRIPTORS`, "mark" and "mk"). Otherwise the body is a **conflict**: no offer, the body id goes to `llm_notes.conflicts`, and the item is unresolved: `ambiguous` with both candidates when the name is another catalog body, else `unknown_variant` with `text = name` ("Canon EOS R5 C").
- **No offer from the words, a `name`, kind not an accessory:** if `vocab.exact_product(name, kind)` finds the one product whose alias matches the whole name (also after dropping `NAME_DESCRIPTORS` such as "IS USM" or "OSS"), offer it and add `{text, name, product_id}` to `llm_notes.read_as`. A name that is not a catalog name in full never resolves.
- **No match, and the kind is an accessory kind or `adapter`:** record a generic hit with `negated = not included`.
- **No match, kind `body` or `lens`, included:** record unresolved with `no_match`.
- **No match, kind `lens`, not included:** add `lens` to `excluded`.

Then apply `EXCLUDES_LENS_RE` over the raw text's clauses, and finalize as in §7.2 steps 4–5 (suggestions included). The price **always** comes from `PRICE_RE`, never from the LLM.

**Merge, in `llm_merge.merge_parses(rules, llm, items, ignored, vocab, parser_name)`:**
- **Offers:** the rules parse's offers, then the LLM's offers the rules didn't have, minus `llm_notes.conflicts`. Positions are renumbered.
- **Accessories:** for each of battery, charger and memory card, each reading's state is `in` (an `includes` entry or an accessory offer), `out` (in `excluded`), `unclear` (an `unclear` mention) or `none`; several at once count as `unclear`. `combine(rules, llm)`: agreement stands; `none` defers to the other; `in` against `out` is `unclear`; `out` against `unclear` is `out`; rules `unclear` with LLM `in` is `in`; rules `in` with LLM `unclear` is `unclear`. Then: `in` keeps accessory offers and puts the kind in the single body's `includes` when either reading had it there; `out` drops accessory offers and adds the kind to `excluded`; `unclear` drops them and adds one `unclear` mention (its text is the first unclear mention's text, else the LLM item's text).
- **Excluded:** the non-accessory kinds of both readings, then the `out` accessory kinds.
- **Unresolved:** both readings' mentions except `unclear` ones (rebuilt above), dropping a rules mention whose candidates or suggestions include an offer only the LLM added, an LLM mention covered by a rules offer, an LLM mention of the same kind that shares a digit-bearing token with an earlier mention, and `generic_without_body` once there is a body. Ids are renumbered `<listing_id>-U<n>`.
- **Notes:** `llm_notes = {read_as (for offers only the LLM added), ignored, conflicts}`. The engine passes `read_as` (with `product_name`) and `ignored` into the report's listing when present.
- `parser` is `"<provider>:<model>"`.

**Fallback.** In `parse_listing_llm(listing_id, raw_text, vocab, provider)`, the following all return the rules parse with `parser` set to `"rules (fallback: <provider> unavailable)"` or `"rules (fallback: <provider> failed: <ExceptionClass>)"`: the provider is unavailable; a network error; an HTTP error (including a free tier's 429); a JSON error; a schema error.

**Privacy:** when Gemini is selected, the UI says that the listing text is sent to Google Gemini to pick out the items, that the graph still decides, and that on the free tier Google may use the text to improve its products.

**Measuring readers:** `scripts/compare_readers.py` scores the rules parser, an LLM alone and the merge on `tests/fixtures/reader_cases.json` (80 held-out listings with their right answers). It caches LLM answers (`--cached-only` rescores saved answers with no calls), reports which models answered, and never prints a key. Don't tune the parser to these listings.

### 7.5 Pasted text

`split_listings(text)` splits on lines that contain only 3 or more dashes (`^\s*-{3,}\s*$`, multiline) and drops empty blocks. Pasted listings get the ids `P1`, `P2`, … in order.

---

## 8. Evaluation engine: `kitwise/engine.py`

### 8.1 Inputs

`evaluate(store, kit)` takes `kit = {"kit_id", "kit_name", "source": "demo"|"pasted", "listings": [...]}`.
- **Demo kits:** `kit_from_store(store, kit_id)` builds the kit from `KIT_LISTINGS` and raises `KeyError` for an unknown id.
- **Pasted text:** `kit_from_parsed(parsed, name="Pasted listings")`.

A listing's id is `listing["listing_id"]` (from the store) or `listing["id"]` (from the parser).

### 8.2 Parameters and query sequence

1. **Collect from the listings:**
   - `product_ids`: distinct, in order of first appearance across all offers.
   - `included`: `{body_id, kind, listing_id}` for each entry in an offer's `includes`.
   - `unresolved`: every unresolved mention, tagged with its `listing_id`.
   - `unresolved_kinds`: the sorted, distinct, non-null `kind_hint`s.
2. Run `KIT_PRODUCTS`. `body_ids` are the products of kind `body`, in that order.
3. **If `body_ids` is non-empty:**
   - Run `LENS_REQUIREMENT`, `BATTERY_REQUIREMENT`, `CHARGING_REQUIREMENT` and `MEMORY_CARD_REQUIREMENT` with `base = {product_ids, body_ids, included, unresolved_kinds}`.
   - Collect `needs = [{body_id, requirement}]` for every `MISSING` requirement.
   - Run `INCOMPATIBLE_ITEMS`.
   - Add a seller question for each bundled accessory whose requirement returns `battery_model_unknown` or `card_format_unknown`. Use the listing id returned by the query.
4. **If `needs` is non-empty:** run `CHEAPEST_FIXES`. Each fix is attached to its body requirement and also listed in `fixes`.
5. **For each unresolved mention:**
   - candidate names come from `KIT_PRODUCTS(candidates)`;
   - `what_if` comes from `CANDIDATE_FIT`, run only when there are candidates and bodies;
   - `did_you_mean` comes from the mention's `suggestions`:
     - names come from `KIT_PRODUCTS(suggestions)`, kept in suggestion order;
     - when there are bodies, each suggestion gets `fit = [{body_id, body_name, outcome}]` from `CANDIDATE_FIT(suggestions)`;
     - otherwise `fit = []`.

     The graph, not the parser, decides whether a suggestion fits.
6. **If `body_ids` is empty:** run `BODY_SUGGESTIONS`.
7. **Cost:** run `KIT_COST` with:
   - `listings = [{listing_id, price_usd, product_ids, unresolved_count}]`,
   - `fix_product_ids` (one per fix),
   - `incompatible_ids`.
8. **Graph for the graph view:** run `KIT_SUBGRAPH` with `items`:
   - first every kit product, with `{"id", "role": "kit"}`, in `product_ids` order;
   - then every fix product that isn't already in the kit, with `"role": "fix"`, in fix order, without duplicates.

   Put the single result row in `report["graph"] = {"nodes": [...], "edges": [...]}`. With no items, the result is `{"nodes": [], "edges": []}`.

### 8.3 Evaluation Cypher (`kitwise/queries.py`, copy exactly)

Parameters shared by the four requirement queries:

| Parameter | Type | Meaning |
|---|---|---|
| `$body_ids` | list | the bodies in the kit |
| `$product_ids` | list | every resolved product in the kit |
| `$included` | list | `{body_id, kind, listing_id}` |
| `$unresolved_kinds` | list | kind hints of unresolved mentions |

Evidence is returned as **path segments**: `{nodes: [{name, label}], rels: [{type, forward}]}`. `rels[i]` joins `nodes[i]` and `nodes[i+1]`, and `forward` is true when the stored direction is `nodes[i] → nodes[i+1]`.

```cypher
// ALIAS_VOCABULARY
MATCH (a:Alias)-[:ALIAS_OF]->(p:Product)
WITH a, p, reduce(words = [], keywords IN [(p)-[:HAS_MOUNT]->(m:Mount) | m.keywords] | words + keywords) AS mount_keywords
ORDER BY p.id
WITH a, collect(p.id) AS product_ids, collect(DISTINCT p.kind) AS kinds,
     collect(p.generic) AS generic_flags, collect(mount_keywords) AS mount_keywords
RETURN a.text AS alias, product_ids, kinds, all(g IN generic_flags WHERE g = true) AS generic, mount_keywords
ORDER BY size(a.text) DESC, alias ASC

// BRAND_KEYWORDS
MATCH (b:Brand)
UNWIND b.keywords AS keyword
RETURN keyword, b.id AS brand_id
ORDER BY size(keyword) DESC, keyword ASC

// LIST_KITS
MATCH (k:Kit)
RETURN k.id AS kit_id, k.name AS name, k.blurb AS blurb, COUNT { (k)-[:INCLUDES]->(:Listing) } AS listings
ORDER BY kit_id

// KIT_LISTINGS
MATCH (k:Kit {id: $kit_id})-[inc:INCLUDES]->(l:Listing)
CALL (l) {
  OPTIONAL MATCH (l)-[o:OFFERS]->(p:Product)
  WITH o, p ORDER BY o.position
  RETURN collect(CASE WHEN p IS NULL THEN null ELSE {product_id: p.id, includes: o.includes} END) AS offers
}
CALL (l) {
  OPTIONAL MATCH (l)-[:HAS_UNRESOLVED]->(u:UnresolvedMention)
  WITH u ORDER BY u.id
  RETURN collect(CASE WHEN u IS NULL THEN null ELSE {
           id: u.id, text: u.text, kind_hint: u.kind_hint, reason: u.reason,
           candidates: COLLECT { MATCH (u)-[:CANDIDATE]->(c:Product) RETURN c.id ORDER BY c.id },
           suggestions: COLLECT { MATCH (u)-[s:SUGGESTED]->(c:Product) RETURN c.id ORDER BY s.rank }
         } END) AS unresolved
}
RETURN k.name AS kit_name, l.id AS listing_id, l.title AS title, l.raw_text AS raw_text,
       l.price_usd AS price_usd, l.parser AS parser, l.excluded AS excluded, offers, unresolved
ORDER BY inc.position

// KIT_PRODUCTS
UNWIND range(0, size($product_ids) - 1) AS i
MATCH (p:Product {id: $product_ids[i]})
RETURN p.id AS product_id, p.kind AS kind, p.name AS name, p.used_price_usd AS used_price_usd
ORDER BY i

// LENS_REQUIREMENT
UNWIND $body_ids AS body_id
MATCH (b:Body {id: body_id})
CALL (b) {
  OPTIONAL MATCH (l:Lens) WHERE l.id IN $product_ids
  CALL (b, l) {
    OPTIONAL MATCH p = (b)-[:HAS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(l)
    WHERE NOT (l.focus_motor = 'af_p' AND coalesce(b.af_p, 'none') = 'none')
    RETURN p AS direct_path LIMIT 1
  }
  CALL (b, l) {
    OPTIONAL MATCH p = (b)-[:HAS_MOUNT]->(:Mount)<-[:FITS_BODY_MOUNT]-(a:Adapter)-[:ACCEPTS_LENS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(l)
    WHERE a.id IN $product_ids
    RETURN p AS kit_adapter_path, a AS kit_adapter ORDER BY a.id LIMIT 1
  }
  CALL (b, l) {
    OPTIONAL MATCH p = (b)-[:HAS_MOUNT]->(:Mount)<-[:FITS_BODY_MOUNT]-(a:Adapter)-[:ACCEPTS_LENS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(l)
    RETURN p AS catalog_adapter_path, a AS catalog_adapter ORDER BY a.used_price_usd, a.id LIMIT 1
  }
  CALL (b, l) {
    OPTIONAL MATCH p = (l)-[:COVERS]->(:SensorFormat)-[:IMAGE_CIRCLE_COVERS]->(:SensorFormat)<-[:HAS_SENSOR]-(b)
    RETURN p AS coverage_path LIMIT 1
  }
  WITH b, l, direct_path, kit_adapter_path, kit_adapter, catalog_adapter_path, catalog_adapter, coverage_path,
       CASE WHEN direct_path IS NOT NULL THEN 'direct'
            WHEN kit_adapter_path IS NOT NULL THEN 'adapter_in_kit'
            WHEN catalog_adapter_path IS NOT NULL THEN 'adapter_needed'
            ELSE 'none' END AS route
  WITH b, l, route, kit_adapter, catalog_adapter, coverage_path,
       CASE route WHEN 'direct' THEN direct_path
                  WHEN 'adapter_in_kit' THEN kit_adapter_path
                  WHEN 'adapter_needed' THEN catalog_adapter_path
                  ELSE null END AS route_path,
       [c IN [CASE WHEN coverage_path IS NULL THEN 'crop_mode' END,
              CASE WHEN route = 'adapter_in_kit' AND kit_adapter.af_support = 'limited' THEN 'af_limited' END,
              CASE WHEN route = 'direct' AND l.focus_motor = 'af_p' AND b.af_p = 'limited' THEN 'af_p_limited' END,
              CASE WHEN l.focus_motor = 'screw_drive'
                        AND ((route = 'direct' AND coalesce(b.screw_drive_af, false) = false)
                             OR (route = 'adapter_in_kit' AND kit_adapter.af_support = 'in_lens_motor_only'))
                   THEN 'manual_focus_only' END]
        WHERE c IS NOT NULL] AS caveats
  WITH b, l, route, caveats, kit_adapter, catalog_adapter,
       CASE WHEN route IN ['direct', 'adapter_in_kit'] AND size(caveats) = 0 THEN 'OK'
            WHEN route IN ['direct', 'adapter_in_kit'] THEN 'WARN'
            WHEN route = 'adapter_needed' THEN 'NEEDS_ADAPTER'
            ELSE 'INCOMPATIBLE' END AS pair_status,
       CASE WHEN route_path IS NULL THEN [] ELSE [{
              nodes: [n IN nodes(route_path) | {name: n.name, label: labels(n)[-1]}],
              rels: [i IN range(0, size(relationships(route_path)) - 1) |
                     {type: type(relationships(route_path)[i]),
                      forward: startNode(relationships(route_path)[i]) = nodes(route_path)[i]}]
            }] END
       + CASE WHEN coverage_path IS NOT NULL THEN [{
              nodes: [n IN nodes(coverage_path) | {name: n.name, label: labels(n)[-1]}],
              rels: [i IN range(0, size(relationships(coverage_path)) - 1) |
                     {type: type(relationships(coverage_path)[i]),
                      forward: startNode(relationships(coverage_path)[i]) = nodes(coverage_path)[i]}]
            }]
              WHEN l IS NULL THEN []
              ELSE [(l)-[r:COVERS]->(x:SensorFormat) |
                      {nodes: [{name: l.name, label: 'Lens'}, {name: x.name, label: 'SensorFormat'}],
                       rels: [{type: type(r), forward: true}]}]
                 + [(b)-[r:HAS_SENSOR]->(x:SensorFormat) |
                      {nodes: [{name: b.name, label: 'Body'}, {name: x.name, label: 'SensorFormat'}],
                       rels: [{type: type(r), forward: true}]}]
         END AS evidence
  ORDER BY CASE pair_status WHEN 'OK' THEN 0 WHEN 'WARN' THEN 1 WHEN 'NEEDS_ADAPTER' THEN 2 ELSE 3 END, l.id
  RETURN collect(CASE WHEN l IS NULL THEN null ELSE {
           lens_id: l.id, lens_name: l.name, route: route, status: pair_status, caveats: caveats,
           adapter_id: kit_adapter.id, adapter_name: kit_adapter.name,
           needed_adapter_id: CASE WHEN route = 'adapter_needed' THEN catalog_adapter.id END,
           needed_adapter_name: CASE WHEN route = 'adapter_needed' THEN catalog_adapter.name END,
           needed_adapter_price_usd: CASE WHEN route = 'adapter_needed' THEN catalog_adapter.used_price_usd END,
           af_p_blocked: l.focus_motor = 'af_p' AND coalesce(b.af_p, 'none') = 'none'
                         AND EXISTS { (b)-[:HAS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(l) },
           evidence: evidence
         } END) AS pairs
}
WITH b, pairs, [x IN pairs WHERE x.status IN ['OK', 'WARN']] AS usable
RETURN b.id AS body_id, b.name AS body_name,
       [(b)-[:HAS_MOUNT]->(m:Mount) WHERE m.id = b.mount_id | m.name][0] AS mount_name,
       pairs,
       CASE WHEN size([x IN usable WHERE x.status = 'OK']) > 0 THEN 'OK'
            WHEN size(usable) > 0 THEN 'WARN'
            WHEN 'lens' IN $unresolved_kinds THEN 'UNKNOWN'
            WHEN 'adapter' IN $unresolved_kinds AND size([x IN pairs WHERE x.status = 'NEEDS_ADAPTER']) > 0 THEN 'UNKNOWN'
            ELSE 'MISSING' END AS status,
       CASE WHEN size(usable) > 0 THEN usable[0] ELSE null END AS best
ORDER BY body_id

// BATTERY_REQUIREMENT
UNWIND $body_ids AS body_id
MATCH (b:Body {id: body_id})-[:USES_BATTERY]->(s:BatteryStandard)
WITH b, s, EXISTS { (b)-[:SUPPORTS_BATTERY]->(:Battery) } AS restricted
CALL (b, s, restricted) {
  OPTIONAL MATCH p = (b)-[:USES_BATTERY]->(s)<-[:IS_STANDARD]-(x:Battery)
  WHERE x.id IN $product_ids AND (NOT restricted OR EXISTS { (b)-[:SUPPORTS_BATTERY]->(x) })
  OPTIONAL MATCH (b)-[support:SUPPORTS_BATTERY]->(x)
  RETURN p AS kit_path, x AS kit_item, support.level AS level
  ORDER BY CASE WHEN support.level = 'limited' THEN 1 ELSE 0 END, x.id LIMIT 1
}
WITH b, s, restricted, kit_path, kit_item, level,
     [i IN $included WHERE i.body_id = b.id AND i.kind = 'battery'][0] AS bundled
RETURN b.id AS body_id, b.name AS body_name, s.name AS standard_name,
       kit_item.id AS item_id, kit_item.name AS item_name, bundled IS NOT NULL AS included,
       bundled.listing_id AS bundled_listing_id,
       COLLECT {
         MATCH (b)-[support:SUPPORTS_BATTERY]->(x:Battery)
         RETURN x.name ORDER BY CASE WHEN support.level = 'full' THEN 0 ELSE 1 END, x.name
       } AS supported_models,
       CASE WHEN level = 'limited' THEN 'WARN'
            WHEN kit_item IS NOT NULL THEN 'OK'
            WHEN bundled IS NOT NULL AND NOT restricted THEN 'OK'
            WHEN bundled IS NOT NULL THEN 'UNKNOWN'
            WHEN 'battery' IN $unresolved_kinds THEN 'UNKNOWN'
            ELSE 'MISSING' END AS status,
       CASE WHEN level = 'limited' THEN 'limited_battery'
            WHEN kit_item IS NOT NULL THEN 'kit_item'
            WHEN bundled IS NOT NULL AND restricted THEN 'battery_model_unknown'
            WHEN bundled IS NOT NULL THEN 'included_with_body'
            WHEN 'battery' IN $unresolved_kinds THEN 'unresolved_mention'
            ELSE 'none_in_kit' END AS reason,
       CASE WHEN level IS NOT NULL THEN [{
              nodes: [{name: b.name, label: 'Body'}, {name: kit_item.name, label: 'Battery'}],
              rels: [{type: 'SUPPORTS_BATTERY', forward: true}]
            }]
            WHEN kit_path IS NOT NULL THEN [{
              nodes: [n IN nodes(kit_path) | {name: n.name, label: labels(n)[-1]}],
              rels: [i IN range(0, size(relationships(kit_path)) - 1) |
                     {type: type(relationships(kit_path)[i]),
                      forward: startNode(relationships(kit_path)[i]) = nodes(kit_path)[i]}]
            }]
            ELSE [(b)-[r:USES_BATTERY]->(x:BatteryStandard) |
                    {nodes: [{name: b.name, label: 'Body'}, {name: x.name, label: 'BatteryStandard'}],
                     rels: [{type: type(r), forward: true}]}]
       END AS evidence
ORDER BY body_id

// CHARGING_REQUIREMENT
UNWIND $body_ids AS body_id
MATCH (b:Body {id: body_id})-[:USES_BATTERY]->(s:BatteryStandard)
CALL (b, s) {
  OPTIONAL MATCH p = (b)-[:USES_BATTERY]->(s)<-[:CHARGES]-(x:Charger)
  WHERE x.id IN $product_ids
  RETURN p AS kit_path, x AS kit_item ORDER BY x.id LIMIT 1
}
WITH b, s, kit_path, kit_item,
     EXISTS { (b)-[:SUPPORTS_BATTERY]->(:Battery) } AND
       NOT EXISTS { MATCH (b)-[:SUPPORTS_BATTERY]->(x:Battery) WHERE x.id IN $product_ids } AS needs_supported_battery,
     size([i IN $included WHERE i.body_id = b.id AND i.kind = 'charger']) > 0 AS included,
     size([i IN $included WHERE i.body_id = b.id AND i.kind = 'battery']) > 0 AS battery_bundled,
     COLLECT { MATCH (s)<-[:IS_STANDARD]-(x:Battery)
               WHERE x.id IN $product_ids
                 AND (NOT EXISTS { (b)-[:SUPPORTS_BATTERY]->(:Battery) } OR EXISTS { (b)-[:SUPPORTS_BATTERY]->(x) })
               RETURN {name: x.name, usb: coalesce(x.usb_charge, true)} ORDER BY x.id } AS kit_batteries
WITH b, s, kit_path, kit_item, needs_supported_battery, included,
     size(kit_batteries) > 0 AND NOT battery_bundled AND all(x IN kit_batteries WHERE x.usb = false) AS usb_blocked,
     [x IN kit_batteries WHERE x.usb = false | x.name][0] AS blocked_battery
RETURN b.id AS body_id, b.name AS body_name, s.name AS standard_name,
       kit_item.id AS item_id, kit_item.name AS item_name, included, b.usb_charging AS usb_charging,
       CASE WHEN usb_blocked THEN blocked_battery END AS usb_blocked_battery,
       CASE WHEN kit_item IS NOT NULL OR included THEN 'OK'
            WHEN b.usb_charging = true AND usb_blocked THEN 'MISSING'
            WHEN b.usb_charging = true THEN 'WARN'
            WHEN 'charger' IN $unresolved_kinds OR b.usb_charging IS NULL THEN 'UNKNOWN'
            ELSE 'MISSING' END AS status,
       CASE WHEN kit_item IS NOT NULL THEN 'kit_item'
            WHEN included THEN 'included_with_body'
            WHEN b.usb_charging = true AND usb_blocked THEN 'battery_not_usb_chargeable'
            WHEN b.usb_charging = true AND needs_supported_battery THEN 'usb_with_supported_battery'
            WHEN b.usb_charging = true THEN 'usb_in_camera_only'
            WHEN 'charger' IN $unresolved_kinds THEN 'unresolved_mention'
            WHEN b.usb_charging IS NULL THEN 'usb_charging_unknown'
            ELSE 'none_in_kit' END AS reason,
       CASE WHEN kit_path IS NOT NULL THEN [{
              nodes: [n IN nodes(kit_path) | {name: n.name, label: labels(n)[-1]}],
              rels: [i IN range(0, size(relationships(kit_path)) - 1) |
                     {type: type(relationships(kit_path)[i]),
                      forward: startNode(relationships(kit_path)[i]) = nodes(kit_path)[i]}]
            }]
            ELSE [(b)-[r:USES_BATTERY]->(x:BatteryStandard) |
                    {nodes: [{name: b.name, label: 'Body'}, {name: x.name, label: 'BatteryStandard'}],
                     rels: [{type: type(r), forward: true}]}]
       END AS evidence
ORDER BY body_id

// MEMORY_CARD_REQUIREMENT
UNWIND $body_ids AS body_id
MATCH (b:Body {id: body_id})
OPTIONAL MATCH (b)-[:NEEDS_FOR_4K]->(req:SpeedClass)
CALL (b, req) {
  OPTIONAL MATCH p = (b)-[:ACCEPTS_CARD]->(f:CardFormat)<-[:IS_FORMAT]-(x:MemoryCard)
  WHERE x.id IN $product_ids
  WITH p, x, f,
       CASE WHEN x IS NULL THEN null
            WHEN req IS NULL OR f.id IN ['xqd', 'cfexpress-a', 'cfexpress-b'] THEN 'ok'
            WHEN EXISTS { (x)-[:RATED]->(:SpeedClass)-[:MEETS*0..3]->(req) } THEN 'ok'
            WHEN EXISTS { (x)-[:RATED]->(:SpeedClass) } THEN 'too_slow_for_4k'
            ELSE 'speed_unknown' END AS speed
  RETURN p AS kit_path, x AS kit_item, speed, f.id AS kit_format
  ORDER BY CASE speed WHEN 'ok' THEN 0 WHEN 'speed_unknown' THEN 1 ELSE 2 END, x.id
  LIMIT 1
}
CALL (b, req, kit_item) {
  OPTIONAL MATCH sp = (kit_item)-[:RATED]->(:SpeedClass)-[:MEETS*0..3]->(req)<-[:NEEDS_FOR_4K]-(b)
  RETURN sp AS speed_path LIMIT 1
}
WITH b, req, kit_path, kit_item, speed, kit_format, speed_path,
     [i IN $included WHERE i.body_id = b.id AND i.kind = 'memory_card'][0] AS bundled
WITH b, req, kit_path, kit_item, speed, kit_format, speed_path, bundled,
     CASE WHEN kit_item IS NOT NULL AND speed <> 'ok' THEN [speed] ELSE [] END AS caveats
RETURN b.id AS body_id, b.name AS body_name, kit_item.id AS item_id, kit_item.name AS item_name,
       kit_format, bundled IS NOT NULL AS included, bundled.listing_id AS bundled_listing_id,
       req.name AS required_speed_4k, caveats,
       COLLECT { MATCH (b)-[:ACCEPTS_CARD]->(f:CardFormat) RETURN f.name ORDER BY f.name } AS accepted_formats,
       CASE WHEN kit_item IS NOT NULL AND size(caveats) = 0 THEN 'OK'
            WHEN kit_item IS NOT NULL THEN 'WARN'
            WHEN bundled IS NOT NULL OR 'memory_card' IN $unresolved_kinds THEN 'UNKNOWN'
            ELSE 'MISSING' END AS status,
       CASE WHEN kit_item IS NOT NULL THEN 'kit_item'
            WHEN bundled IS NOT NULL THEN 'card_format_unknown'
            WHEN 'memory_card' IN $unresolved_kinds THEN 'unresolved_mention'
            ELSE 'none_in_kit' END AS reason,
       CASE WHEN kit_path IS NOT NULL THEN [{
              nodes: [n IN nodes(kit_path) | {name: n.name, label: labels(n)[-1]}],
              rels: [i IN range(0, size(relationships(kit_path)) - 1) |
                     {type: type(relationships(kit_path)[i]),
                      forward: startNode(relationships(kit_path)[i]) = nodes(kit_path)[i]}]
            }]
            ELSE [(b)-[r:ACCEPTS_CARD]->(x:CardFormat) |
                    {nodes: [{name: b.name, label: 'Body'}, {name: x.name, label: 'CardFormat'}],
                     rels: [{type: type(r), forward: true}]}]
       END
       + CASE WHEN speed_path IS NOT NULL THEN [{
              nodes: [n IN nodes(speed_path) | {name: n.name, label: labels(n)[-1]}],
              rels: [i IN range(0, size(relationships(speed_path)) - 1) |
                     {type: type(relationships(speed_path)[i]),
                      forward: startNode(relationships(speed_path)[i]) = nodes(speed_path)[i]}]
            }]
              WHEN kit_item IS NOT NULL AND req IS NOT NULL THEN
                   [(kit_item)-[r:RATED]->(x:SpeedClass) |
                      {nodes: [{name: kit_item.name, label: 'MemoryCard'}, {name: x.name, label: 'SpeedClass'}],
                       rels: [{type: type(r), forward: true}]}]
                 + [(b)-[r:NEEDS_FOR_4K]->(x:SpeedClass) |
                      {nodes: [{name: b.name, label: 'Body'}, {name: x.name, label: 'SpeedClass'}],
                       rels: [{type: type(r), forward: true}]}]
              ELSE [] END AS evidence
ORDER BY body_id

// CHEAPEST_FIXES   ($needs: list<{body_id, requirement}>)
UNWIND $needs AS need
MATCH (b:Body {id: need.body_id})
CALL (b, need) {
  MATCH (b)-[:HAS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(x:Lens)
  WHERE need.requirement = 'lens'
    AND EXISTS { (x)-[:COVERS]->(:SensorFormat)-[:IMAGE_CIRCLE_COVERS]->(:SensorFormat)<-[:HAS_SENSOR]-(b) }
    AND NOT (x.focus_motor = 'screw_drive' AND coalesce(b.screw_drive_af, false) = false)
    AND NOT (x.focus_motor = 'af_p' AND coalesce(b.af_p, 'none') <> 'full')
  RETURN x AS option, 'buy_lens' AS action, null AS for_product_id
  UNION
  MATCH (b)-[:HAS_MOUNT]->(:Mount)<-[:FITS_BODY_MOUNT]-(a:Adapter)-[:ACCEPTS_LENS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(x:Lens)
  WHERE need.requirement = 'lens' AND a.id IN $product_ids
    AND EXISTS { (x)-[:COVERS]->(:SensorFormat)-[:IMAGE_CIRCLE_COVERS]->(:SensorFormat)<-[:HAS_SENSOR]-(b) }
    AND NOT (a.af_support = 'in_lens_motor_only' AND x.focus_motor = 'screw_drive')
  RETURN DISTINCT x AS option, 'buy_lens' AS action, null AS for_product_id
  UNION
  MATCH (b)-[:HAS_MOUNT]->(:Mount)<-[:FITS_BODY_MOUNT]-(x:Adapter)-[:ACCEPTS_LENS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(kl:Lens)
  WHERE need.requirement = 'lens' AND kl.id IN $product_ids
  RETURN x AS option, 'buy_adapter' AS action, kl.id AS for_product_id
  UNION
  MATCH (b)-[:USES_BATTERY]->(:BatteryStandard)<-[:IS_STANDARD]-(x:Battery)
  WHERE need.requirement = 'battery'
    AND (NOT EXISTS { (b)-[:SUPPORTS_BATTERY]->(:Battery) } OR EXISTS { (b)-[:SUPPORTS_BATTERY]->(x) })
  RETURN x AS option, 'buy_battery' AS action, null AS for_product_id
  UNION
  MATCH (b)-[:USES_BATTERY]->(:BatteryStandard)<-[:CHARGES]-(x:Charger)
  WHERE need.requirement = 'charging'
  RETURN x AS option, 'buy_charger' AS action, null AS for_product_id
  UNION
  MATCH (b)-[:ACCEPTS_CARD]->(f:CardFormat)<-[:IS_FORMAT]-(x:MemoryCard)
  WHERE need.requirement = 'memory_card'
    AND (f.id IN ['xqd', 'cfexpress-a', 'cfexpress-b']
         OR NOT EXISTS { (b)-[:NEEDS_FOR_4K]->(:SpeedClass) }
         OR EXISTS { (x)-[:RATED]->(:SpeedClass)-[:MEETS*0..3]->(:SpeedClass)<-[:NEEDS_FOR_4K]-(b) })
  RETURN x AS option, 'buy_memory_card' AS action, null AS for_product_id
}
WITH b, need, option, action, for_product_id
ORDER BY option.used_price_usd ASC,
         CASE WHEN EXISTS { (b)-[:SUPPORTS_BATTERY {level: 'limited'}]->(option) } THEN 1 ELSE 0 END,
         option.id ASC
WITH need, collect({product_id: option.id, name: option.name, kind: option.kind,
                    used_price_usd: option.used_price_usd, used_price_low_usd: option.used_price_low_usd,
                    used_price_high_usd: option.used_price_high_usd, price_basis: option.price_basis,
                    action: action, for_product_id: for_product_id})[0] AS fix
RETURN need.body_id AS body_id, need.requirement AS requirement, fix
ORDER BY body_id, requirement

// INCOMPATIBLE_ITEMS
UNWIND $product_ids AS product_id
MATCH (p:Product {id: product_id})
WHERE p.kind <> 'body'
WITH p,
  CASE p.kind
    WHEN 'lens' THEN
         EXISTS { MATCH (p)-[:HAS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(b:Body)
                  WHERE b.id IN $body_ids AND NOT (p.focus_motor = 'af_p' AND coalesce(b.af_p, 'none') = 'none') }
      OR EXISTS { MATCH (p)-[:HAS_MOUNT]->(:Mount)<-[:ACCEPTS_LENS_MOUNT]-(:Adapter)-[:FITS_BODY_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(b:Body)
                  WHERE b.id IN $body_ids }
    WHEN 'adapter' THEN
         EXISTS { MATCH (p)-[:FITS_BODY_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(b:Body) WHERE b.id IN $body_ids }
    WHEN 'battery' THEN
         EXISTS { MATCH (p)-[:IS_STANDARD]->(:BatteryStandard)<-[:USES_BATTERY]-(b:Body)
                  WHERE b.id IN $body_ids AND (NOT EXISTS { (b)-[:SUPPORTS_BATTERY]->(:Battery) }
                                              OR EXISTS { (b)-[:SUPPORTS_BATTERY]->(p) }) }
    WHEN 'charger' THEN
         EXISTS { MATCH (p)-[:CHARGES]->(:BatteryStandard)<-[:USES_BATTERY]-(b:Body) WHERE b.id IN $body_ids }
    WHEN 'memory_card' THEN
         EXISTS { MATCH (p)-[:IS_FORMAT]->(:CardFormat)<-[:ACCEPTS_CARD]-(b:Body) WHERE b.id IN $body_ids }
    ELSE false
  END AS fits_a_kit_body
WHERE NOT fits_a_kit_body
RETURN p.id AS product_id, p.name AS name, p.kind AS kind,
       p.kind = 'lens' AND p.focus_motor = 'af_p' AND EXISTS {
         MATCH (p)-[:HAS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(b:Body) WHERE b.id IN $body_ids
       } AS af_p_unsupported,
       p.kind = 'battery' AND EXISTS {
         MATCH (p)-[:IS_STANDARD]->(:BatteryStandard)<-[:USES_BATTERY]-(b:Body)
         WHERE b.id IN $body_ids
       } AS battery_model_mismatch,
       [(p)-[r:HAS_MOUNT|FITS_BODY_MOUNT|IS_STANDARD|CHARGES|IS_FORMAT]->(x) |
          {nodes: [{name: p.name, label: labels(p)[-1]}, {name: x.name, label: labels(x)[-1]}],
           rels: [{type: type(r), forward: true}]}] AS evidence
ORDER BY product_id

// CANDIDATE_FIT   (what-if for an ambiguous mention)
UNWIND $candidate_ids AS candidate_id
MATCH (c:Product {id: candidate_id})
UNWIND $body_ids AS body_id
MATCH (b:Body {id: body_id})
RETURN c.id AS product_id, c.name AS name, b.id AS body_id, b.name AS body_name,
  CASE c.kind
    WHEN 'lens' THEN CASE
      WHEN EXISTS { (c)-[:HAS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(b) }
           AND NOT (c.focus_motor = 'af_p' AND coalesce(b.af_p, 'none') = 'none') THEN 'fits'
      WHEN EXISTS { MATCH (c)-[:HAS_MOUNT]->(:Mount)<-[:ACCEPTS_LENS_MOUNT]-(a:Adapter)-[:FITS_BODY_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(b)
                    WHERE a.id IN $product_ids } THEN 'fits_with_kit_adapter'
      WHEN EXISTS { (c)-[:HAS_MOUNT]->(:Mount)<-[:ACCEPTS_LENS_MOUNT]-(:Adapter)-[:FITS_BODY_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(b) }
           THEN 'needs_adapter'
      ELSE 'incompatible' END
    WHEN 'body' THEN 'is_a_body'
    WHEN 'adapter' THEN CASE WHEN EXISTS { (c)-[:FITS_BODY_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(b) } THEN 'fits' ELSE 'incompatible' END
    WHEN 'battery' THEN CASE
      WHEN EXISTS { (c)-[:IS_STANDARD]->(:BatteryStandard)<-[:USES_BATTERY]-(b) }
       AND (NOT EXISTS { (b)-[:SUPPORTS_BATTERY]->(:Battery) } OR EXISTS { (b)-[:SUPPORTS_BATTERY]->(c) })
        THEN 'fits' ELSE 'incompatible' END
    WHEN 'charger' THEN CASE WHEN EXISTS { (c)-[:CHARGES]->(:BatteryStandard)<-[:USES_BATTERY]-(b) } THEN 'fits' ELSE 'incompatible' END
    WHEN 'memory_card' THEN CASE WHEN EXISTS { (c)-[:IS_FORMAT]->(:CardFormat)<-[:ACCEPTS_CARD]-(b) } THEN 'fits' ELSE 'incompatible' END
  END AS outcome
ORDER BY product_id, body_id

// BODY_SUGGESTIONS   (no body in the kit)
MATCH (b:Body)
WITH b,
  COLLECT { MATCH (b)-[:HAS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(l:Lens)
            WHERE l.id IN $product_ids AND NOT (l.focus_motor = 'af_p' AND coalesce(b.af_p, 'none') = 'none')
            RETURN DISTINCT l.id ORDER BY l.id } AS direct_lens_ids,
  COLLECT { MATCH (b)-[:HAS_MOUNT]->(:Mount)<-[:FITS_BODY_MOUNT]-(:Adapter)-[:ACCEPTS_LENS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(l:Lens)
            WHERE l.id IN $product_ids RETURN DISTINCT l.id ORDER BY l.id } AS adaptable_lens_ids
WITH b, direct_lens_ids, [x IN adaptable_lens_ids WHERE NOT x IN direct_lens_ids] AS adapter_lens_ids
WITH b, direct_lens_ids, adapter_lens_ids, size(direct_lens_ids) + size(adapter_lens_ids) AS usable_lenses
WHERE usable_lenses > 0
RETURN b.id AS body_id, b.name AS body_name, b.used_price_usd AS used_price_usd,
       b.used_price_low_usd AS used_price_low_usd, b.used_price_high_usd AS used_price_high_usd,
       direct_lens_ids, adapter_lens_ids, usable_lenses
ORDER BY usable_lenses DESC, size(direct_lens_ids) DESC, used_price_usd ASC, body_id ASC
LIMIT 3

// KIT_COST   ($listings: list<{listing_id, price_usd, product_ids, unresolved_count}>)
CALL () {
  UNWIND $fix_product_ids AS fix_id
  MATCH (p:Product {id: fix_id})
  RETURN sum(p.used_price_usd) AS fixes_total_usd, sum(p.used_price_low_usd) AS fixes_low_usd,
         sum(p.used_price_high_usd) AS fixes_high_usd
}
WITH fixes_total_usd, fixes_low_usd, fixes_high_usd,
  reduce(t = 0.0, l IN [x IN $listings WHERE x.price_usd IS NOT NULL] | t + l.price_usd) AS listed_total_usd,
  size([x IN $listings WHERE x.price_usd IS NULL]) AS unpriced_listings,
  reduce(t = 0.0, l IN [x IN $listings WHERE x.price_usd IS NOT NULL AND size(x.product_ids) > 0
                        AND x.unresolved_count = 0
                        AND all(pid IN x.product_ids WHERE pid IN $incompatible_ids)] | t + l.price_usd)
    AS avoidable_spend_usd
RETURN listed_total_usd, unpriced_listings, toFloat(fixes_total_usd) AS fixes_total_usd,
       toFloat(fixes_low_usd) AS fixes_low_usd, toFloat(fixes_high_usd) AS fixes_high_usd,
       listed_total_usd + toFloat(fixes_total_usd) AS estimated_total_usd,
       listed_total_usd + toFloat(fixes_low_usd) AS estimated_low_usd,
       listed_total_usd + toFloat(fixes_high_usd) AS estimated_high_usd, avoidable_spend_usd

// KIT_SUBGRAPH   ($items: list<{id, role}>, role 'kit' or 'fix'; node keys are '<Label>:<id>')
UNWIND $items AS item
MATCH (p:Product {id: item.id})
OPTIONAL MATCH (p)-[r:HAS_MOUNT|HAS_SENSOR|COVERS|USES_BATTERY|IS_STANDARD|CHARGES|ACCEPTS_CARD|IS_FORMAT|FITS_BODY_MOUNT|ACCEPTS_LENS_MOUNT|NEEDS_FOR_4K|RATED]->(x)
WITH collect(DISTINCT {key: labels(p)[-1] + ':' + p.id, name: p.name, label: labels(p)[-1], role: item.role}) AS product_nodes,
     collect(DISTINCT CASE WHEN x IS NULL THEN null
                           ELSE {key: labels(x)[-1] + ':' + x.id, name: x.name, label: labels(x)[-1], role: 'reference'} END) AS reference_nodes,
     collect(DISTINCT CASE WHEN x IS NULL THEN null
                           ELSE {source: labels(p)[-1] + ':' + p.id, target: labels(x)[-1] + ':' + x.id, type: type(r)} END) AS product_edges,
     collect(DISTINCT x) AS reference_list, collect(DISTINCT p) AS product_list
CALL (product_list) {
  UNWIND product_list AS b
  MATCH (b:Body)-[r:SUPPORTS_BATTERY]->(x:Battery)
  WHERE x IN product_list
  RETURN collect(DISTINCT {source: 'Body:' + b.id, target: 'Battery:' + x.id, type: type(r)}) AS battery_edges
}
CALL (reference_list) {
  UNWIND reference_list AS a
  MATCH (a)-[r:IMAGE_CIRCLE_COVERS|MEETS]->(b)
  WHERE b IN reference_list AND a <> b
  RETURN collect(DISTINCT {source: labels(a)[-1] + ':' + a.id, target: labels(b)[-1] + ':' + b.id, type: type(r)}) AS reference_edges
}
RETURN product_nodes + reference_nodes AS nodes, product_edges + reference_edges + battery_edges AS edges
```

Node keys carry the label (`Battery:canon-lp-e17` vs `BatteryStandard:canon-lp-e17`), because a battery product and its battery type share an id.

### 8.4 Verdict precedence (the only decision logic in Python)

```text
has_unresolved_body = any unresolved mention with kind_hint == "body"
if no body_ids:                        verdict = "UNKNOWN" if has_unresolved_body else "NO_BODY"
elif any requirement status MISSING:   verdict = "NEEDS_PARTS"
elif any requirement status UNKNOWN or has_unresolved_body:   verdict = "UNKNOWN"
else:                                  verdict = "READY"
cost.complete = unpriced_listings == 0 and no requirement is UNKNOWN and verdict != "UNKNOWN"
```

**Lens requirement `reason`:**
- `best.route` when a usable pair exists;
- otherwise `adapter_needed` if any pair is `NEEDS_ADAPTER`;
- otherwise `none_in_kit`.

**Lens `evidence`:**
- the best pair's evidence;
- otherwise the first `NEEDS_ADAPTER` pair's evidence;
- otherwise `[]`.

**Lens `pairs`:** included in the lens requirement view as-is.

### 8.5 Report JSON (the shape for the API, `--json` and the UI)

```json
{
  "kit": {"id": "kit-b", "name": "Canon R6 with an EF lens", "source": "demo"},
  "verdict": "NEEDS_PARTS",
  "headline": "Not ready: 2 parts missing, about $83–123 more to complete.",
  "listings": [{"listing_id": "L04", "title": "…", "price_usd": 1150.0, "parser": "rules", "excluded": ["lens", "charger"],
                "offers": [{"product_id": "canon-eos-r6", "name": "Canon EOS R6", "kind": "body", "includes": ["battery"]}],
                "unresolved": [{"text": "…", "kind_hint": "lens", "reason": "no_match"}]}],
  "bodies": [{"body_id": "canon-eos-r6", "name": "Canon EOS R6", "requirements": [
     {"requirement": "lens", "status": "MISSING", "reason": "adapter_needed", "caveats": [], "detail": "…",
      "evidence": [segment, …], "pairs": [ … ], "fix": {fix} },
     {"requirement": "battery", "status": "OK", "reason": "included_with_body", "caveats": [], "detail": "…", "evidence": [ … ], "fix": null},
     {"requirement": "charging", … },
     {"requirement": "memory_card", "status": "MISSING", "reason": "none_in_kit", "caveats": [], "required_speed_4k": "U3 / V30", … }]}],
  "fixes": [{"body_id", "requirement", "product_id", "name", "kind", "used_price_usd", "used_price_low_usd", "used_price_high_usd",
             "price_basis", "action", "for_product_id", "label"}],
  "incompatible_items": [{"product_id", "name", "kind", "listing_ids": ["L06"], "detail", "evidence": [segment]}],
  "unknowns": [{"id", "listing_id", "text", "kind_hint", "reason", "candidates": [{"product_id", "name"}], "ask_seller",
                "what_if": [{"product_id", "name", "body_id", "body_name", "outcome"}],
                "did_you_mean": [{"product_id", "name", "fit": [{"body_id", "body_name", "outcome"}]}]}],
  "body_suggestions": [{"body_id", "body_name", "used_price_usd", "used_price_low_usd", "used_price_high_usd", "direct_lens_ids",
                        "adapter_lens_ids", "usable_lenses"}],
  "cost": {"listed_total_usd", "unpriced_listings", "fixes_total_usd", "fixes_low_usd", "fixes_high_usd", "estimated_total_usd",
           "estimated_low_usd", "estimated_high_usd", "avoidable_spend_usd", "complete"},
  "prices": {"kind": "used", "region": "US", "period_start": "2026-08-31", "period_end": "2026-11-29", "collected": "2026-11-29",
             "note": "Used-price ranges from US listings, collected 29 November 2026; the sold prices behind them go back to 31 August 2026."},
  "graph": {"nodes": [{"key": "Body:canon-eos-r6", "name": "Canon EOS R6", "label": "Body", "role": "kit"}, …],
            "edges": [{"source": "Body:canon-eos-r6", "target": "Mount:canon-rf", "type": "HAS_MOUNT"}, …]},
  "store": {"path": "…/data/kitwise.rl", "relate_version": "1.2.0"}
}
```

Requirements always appear in the order `lens`, `battery`, `charging`, `memory_card`. Bodies appear in kit order.

When the user confirms a candidate, `confirmations` records its `mention_id`, `listing_id`, `text`, `product_id`, and catalog `name`. The report uses the confirmed product when it evaluates the kit.

A listing whose lens the rules parser read by its spec (§7.2) also carries `"read_as": [{"text", "product_id", "product_name", "body_id", "body_name"}]`. The UI shows each as `Read “{text}” as {product_name}: the only catalog lens with that focal length and aperture that mounts on the {body_name}. Confirm the exact model with the seller.`

`caveats` comes from the best lens pair or the memory-card query. The battery requirement adds `limited_battery` when the query reports limited support. Charging has no caveats. The `memory_card` view also carries `required_speed_4k`, a speed-class name or null.

### 8.6 Sentence templates (exact strings)

`{money}` renders as `$1,234`, with no decimals. `{money range}` renders a low and high price as `$1,150–1,650` (one en dash, one dollar sign), or as `{money}` when both ends are equal. Fix labels use the product's `used_price_low_usd` and `used_price_high_usd`.

**Lens:**

| Case | Template |
|---|---|
| direct | `{lens} mounts directly on {body} ({mount}).` |
| adapter in kit | `{lens} fits {body} through {adapter}.` |
| `crop_mode` (appended) | `It is an APS-C lens on a full-frame body, so the camera shoots in crop mode.` |
| `af_limited` (appended) | `Autofocus through {adapter} can be slow or limited.` |
| `manual_focus_only` (appended) | `{lens} has no focus motor, so through {adapter} it is manual focus only.` |
| charging, `battery_not_usb_chargeable` | `No charger, and {battery} cannot be charged in {body} over USB.` |
| memory card, `speed_unknown` on a CompactFlash card | `{item} fits {body}, but its speed is unknown; 4K video on a CompactFlash card needs UDMA 7, 100 MB/s or faster.` |
| `manual_focus_only`, direct (appended) | `{lens} has no focus motor and {body} cannot drive it, so it is manual focus only.` |
| `af_p_limited` (appended) | `{body} supports AF-P lenses only with limits: it needs current firmware, and some lens controls, such as VR on or off, may not work.` |
| no usable lens, an AF-P lens the body cannot focus | `{lens} is an AF-P lens, and {body} cannot focus it, even manually.` |
| incompatible lens, AF-P | `{name} is an AF-P lens; no body in this kit can focus it, even manually.` |
| UNKNOWN | `A lens or adapter in these listings could not be identified, so KITWISE will not guess whether it fits.` |
| NEEDS_ADAPTER | `{lens} needs {needed_adapter} to fit {body}.` |
| all pairs incompatible | `No lens in this kit fits {body} ({mount}), even with an adapter.` |
| no lens | `There is no lens in this kit for {body} ({mount}).` |

**Battery** (by `reason`):

| Reason | Template |
|---|---|
| `kit_item` | `{item} is a {standard} battery, which {body} uses.` |
| `limited_battery` | `{item} powers {body}, with limits on some camera functions.` |
| `included_with_body` | `The {body} listing includes a battery ({standard}).` |
| `battery_model_unknown` | `{body} lists a battery. Ask the seller for its exact model to check compatibility.` |
| `unresolved_mention` | `A battery is mentioned, but KITWISE cannot tell which one or whether it is included. {body} needs {standard}.` |
| `none_in_kit` with model requirements | `{body} needs a supported battery: {models joined with " or "}.` |
| `none_in_kit` | `{body} needs a {standard} battery.` |

**Charging:**

| Reason | Template |
|---|---|
| `kit_item` | `{item} charges {standard} batteries.` |
| `included_with_body` | `The {body} listing includes a charger.` |
| `usb_in_camera_only` | `No charger, but {body} can charge its battery in camera over USB.` |
| `usb_with_supported_battery` | `No charger. {body} can charge a supported battery in camera over USB.` |
| `unresolved_mention` | `A charger is mentioned, but KITWISE cannot tell which one or whether it is included.` |
| `usb_charging_unknown` | `No charger, and KITWISE has no USB-charging record for {body}.` |
| `none_in_kit` | `{body} cannot charge over USB and no charger is included.` |

**Memory card:**

| Reason | Template |
|---|---|
| `kit_item`, caveat `too_slow_for_4k` | `{item} fits {body}, but it is rated below {req}, the minimum for 4K video.` |
| `kit_item`, caveat `speed_unknown` | `{item} fits {body}, but its speed rating is unknown; 4K video needs {req} or faster.` |
| `kit_item`, caveats empty | `{item} fits {body}.` |
| `card_format_unknown` | `The {body} listing includes a memory card. Ask the seller for its format. {body} accepts {formats joined with " or "}.` |
| `unresolved_mention` | `A memory card is mentioned, but KITWISE cannot tell which one or whether it is included.` |
| `none_in_kit` | `{body} needs a memory card: {formats joined with " or "}.`, followed, when `{req}` is not null, by ` For 4K video, an SD card must be {req} or faster.` |

`{req}` is `required_speed_4k`, for example `U3 / V30`.

**Fix labels:**

| Action | Template |
|---|---|
| `buy_adapter` | `Buy {name} (~{money range}) so {lens name} fits {body}` |
| all other actions | `Buy {name} (~{money range}) for {body}` |

**Incompatible items.** `{target}` is the second node of the first evidence segment.

| Kind | Template |
|---|---|
| lens | `{name} uses the {target} mount; no body in this kit takes it, even with an adapter.` |
| adapter | `{name} does not fit any body in this kit.` |
| battery | `{name} is the {target} type; no body in this kit uses it.` |
| unsupported battery model in the right family | `No body in this kit accepts the {name} model.` |
| charger | `{name} charges {target} batteries; no body in this kit uses them.` |
| memory_card | `{name} uses the {target} format; no body in this kit takes it.` |

**Ask the seller:**

| Reason | Template |
|---|---|
| `ambiguous`, one candidate (a focal length alone, §7.2) | `Ask the seller to confirm the lens is the {candidate name}: it is the only lens in the KITWISE catalog that matches '{text}' and mounts on this camera.` |
| `ambiguous` | `Ask the seller which version it is: {candidate names joined with " or "}.` |
| `unknown_variant` | `Ask the seller to confirm the exact model: '{text}'. KITWISE has no catalog entry for this variant.` |
| `battery_model_unknown` | `Ask the seller for the exact battery model.` |
| `card_format_unknown` | `Ask the seller for the memory card format.` |
| `unclear` | `Ask the seller whether the {kind label} is included. The listing says: '{text}'.` |
| `item_condition` | `Ask the seller to confirm that {product name} works. The listing says: '{text}'.` |
| `not_for_sale` | `Check that this is really for sale: the listing says '{text}'.` |
| `generic_without_body` | `Ask the seller which camera the {kind label} is for.` (labels: battery, charger, memory card, adapter, lens, camera body) |
| `no_match`, a lens with no digits in `text` ("the lens") | `Ask the seller which lens comes with it: the listing says '{text}' but does not name the model.` |
| `no_match` | `Ask the seller for the exact model of '{text}'.` |

**Headlines:**

| Verdict | Template |
|---|---|
| READY with incompatible items | `Ready for basic shooting. Some listed items are incompatible.` |
| READY with unresolved items | `Ready for basic shooting. Some listed items still need confirmation.` |
| READY with a slow 4K card | `Ready for photos. 4K video needs a faster card.` |
| READY with an unrated 4K card | `Ready for photos. Confirm the card speed for 4K video.` |
| READY with other warnings | `Ready for basic shooting. Review the limits below.` |
| READY without concerns | `Ready to shoot: every part in these listings works together.` |
| NEEDS_PARTS | `Not ready: {n} part(s) missing, about {money range fixes_low–fixes_high} more to complete.` ("part" when n = 1, otherwise "parts") |
| UNKNOWN | `Can't confirm yet: {n} item needs / items need an answer from the seller.` (n = number of unknowns) |
| NO_BODY, nothing recognized | `Nothing in these listings matches the KITWISE catalog.` |
| NO_BODY, otherwise | `No camera body in these listings yet.` |

---

## 9. CLI: `python -m kitwise <command>`

### 9.1 Commands

| Command | Behavior |
|---|---|
| `stats` | JSON: `nodes`, `relationships`, `labels`, `relationship_types`, `store`, `fingerprint` |
| `kits` | JSON: the `LIST_KITS` rows |
| `evaluate --kit ID [--json]` | evaluate a demo kit; prints the text report (§9.2), or the full report with `--json` |
| `evaluate --file PATH\|- [--parser rules\|gemini] [--json]` | split and parse pasted listings (§7.5), then evaluate |
| `evaluate --listing TEXT [--listing TEXT …] [--parser …] [--json]` | each `--listing` is one whole listing, exactly as copied, never split. `--kit`, `--file` and `--listing` are mutually exclusive |
| `parse --file PATH [--parser …]` | JSON: list of `ParsedListing` |
| `query "CYPHER" [--param NAME=JSON …]` | read-only `{columns, rows}` envelope. Values that are not valid JSON are treated as strings. This is the fallback for the relate CLI. |
| `serve [--host 127.0.0.1] [--port 8765]` | web UI and API (§10) |

**Exit codes:**

| Code | Meaning |
|---|---|
| 0 | ok |
| 1 | runtime or Cypher error, with a message on stderr |
| 2 | usage error |
| 3 | store missing, with a message that says to run the build script |
| 4 | unknown kit |

The store is always opened read-only, honoring `KITWISE_STORE`.

### 9.2 Text report format

`evaluate` without `--json` prints exactly this layout. Status words are `ok`, `warn`, `MISSING` and `UNKNOWN`. Requirement names are padded to 12 characters and status words to 8.

```text
KITWISE | Canon R6 with an EF lens | NEEDS_PARTS
Not ready: 2 parts missing, about $83–123 more to complete.

Canon EOS R6
  lens         MISSING  Canon EF 50mm f/1.8 STM needs Canon Mount Adapter EF-EOS R to fit Canon EOS R6.
                        path: Canon EOS R6 -HAS_MOUNT-> Canon RF <-FITS_BODY_MOUNT- Canon Mount Adapter EF-EOS R -ACCEPTS_LENS_MOUNT-> Canon EF <-HAS_MOUNT- Canon EF 50mm f/1.8 STM
                        path: Canon EF 50mm f/1.8 STM -COVERS-> Full frame -IMAGE_CIRCLE_COVERS-> Full frame <-HAS_SENSOR- Canon EOS R6
  battery      ok       The Canon EOS R6 listing includes a battery (Canon LP-E6 family).
                        path: Canon EOS R6 -USES_BATTERY-> Canon LP-E6 family
  charging     warn     No charger, but Canon EOS R6 can charge its battery in camera over USB.
                        path: Canon EOS R6 -USES_BATTERY-> Canon LP-E6 family
  memory_card  MISSING  Canon EOS R6 needs a memory card: SD / SDHC / SDXC. For 4K video, an SD card must be U3 / V30 or faster.
                        path: Canon EOS R6 -ACCEPTS_CARD-> SD / SDHC / SDXC

Cheapest fixes
  + Buy Canon Mount Adapter EF-EOS R (~$75–105) so Canon EF 50mm f/1.8 STM fits Canon EOS R6
  + Buy SanDisk Extreme SDXC 64GB (V30) (~$8–18) for Canon EOS R6

Won't work
  ! Canon LP-E17 battery is the Canon LP-E17 type; no body in this kit uses it.

Cost: listed $1,265 | to complete +$83–123 | estimated $1,348–1,388 | avoidable $30
Used-price ranges from US listings, collected 29 November 2026; the sold prices behind them go back to 31 August 2026.
```

Additional rules:
- **Unknowns:** printed under `Ask the seller`, as `? {ask_seller}`, with one line per what-if: `      if it is {name}: {outcome} on {body_name}`, and one line per did-you-mean suggestion: `      did you mean {name}? {outcome} on {body_name}`. With no bodies, the suggestion line ends at the question mark.
- **Body suggestions:** printed under `Bodies that would use these lenses`, as `  * {body_name} (~$330–460): 2 usable lens(es)`.
- **Incomplete cost:** when `cost.complete` is false, the cost line ends with ` | not final: unknowns or unpriced listings`.

### 9.3 Example files

`examples/listings.txt` should evaluate to **READY**, with an estimated total of **$1,260**:
```text
Canon EOS R6 body, battery and charger included, $1,100
---
Canon RF 50mm f/1.8 STM $140
---
SanDisk Extreme PRO 128GB SDXC $20
```

`examples/unknown.txt` should evaluate to **UNKNOWN**. The Sony a7R III (2017) is older than the catalog covers, so KITWISE doesn't guess: it suggests the a7R IV, a7R V and a7R VI. The mount hint resolves the Tamron to its Nikon Z version.
```text
Sony a7R III body, mint, $2,100
---
Tamron 28-75mm f/2.8 Di III for Nikon Z, $550
```

`examples/messy.txt` holds the text of L11 and L12 (§5.2), separated by `---`. It should evaluate to **UNKNOWN**: the "28-70 kit lens" gets did-you-mean suggestions of the Sony FE 28-70mm and FE 28-70mm II, which both fit, and the Kingston card is flagged `too_slow_for_4k`.

---

## 10. HTTP API: `kitwise/server.py`

- **Server:** stdlib `HTTPServer`, single-threaded, bound to `127.0.0.1:8765` by default. It opens one read-only `Store` on the main thread before `serve_forever()`. A background worker reads one Gemini batch using only the extracted vocabulary. The main thread serves other requests while it waits. An overlapping Gemini request uses the rules parser and records the reason.
- **Router:** a pure function `handle(store, method, path, body) -> (status, content_type, bytes)`, which tests call directly. Query strings are ignored.
- **Logging:** one line per request.
- **Headers:** `Cache-Control: no-store`, and no CORS headers.

| Method and path | Response |
|---|---|
| `GET /`, `GET /index.html` | `web/index.html` |
| `GET /static/app.js`, `GET /static/graph.js`, `GET /static/styles.css` | the file. This is a whitelist: anything else under `/static/` returns 404. |
| `GET /api/health` | `{"ok": true, "store": "data/kitwise.rl", "relate_version": "1.2.0", "nodes": 1743, "relationships": 2673}` |
| `GET /api/stats` | the `stats()` result plus `fingerprint` |
| `GET /api/parsers` | `available_providers()` |
| `GET /api/kits` | the `LIST_KITS` rows |
| `GET /api/kits/{id}/evaluate` | the report (§8.5). The id must match `[a-z0-9-]{1,40}`; an unknown kit returns 404 `unknown_kit`. |
| `POST /api/kits/{id}/evaluate` | the report for the same demo kit with the requested seller confirmations applied. |
| `POST /api/evaluate` | body `{"listings": [str, …], "parser": …}` (**preferred**; each string is one listing, never split), or `{"text": str, "parser": …}` (split on `---` lines, §7.5). Send exactly one of `listings` or `text`. Parser: `"rules"` (default) or `"gemini"` (§7.4); any other parser is a 400 `bad_parser`. Returns `{"parsed": [ParsedListing…], "report": {…}}`, with listing ids `P1`, `P2`, … in order |

**Errors** are JSON: `{"error": {"code", "message"}}`.

Both POST evaluation routes accept an optional `confirmations` array. Each entry has the `mention_id` and `text` from a current ambiguous mention, plus a `product_id` from its candidates. Send the full set of choices each time. The server validates the choices and runs the usual evaluation queries. Pasted listings also return the original `parsed` result. Confirmations apply to the current evaluation only.

| Status | Codes |
|---|---|
| 400 | `bad_json`, `missing_text` (neither, or both, of `listings`/`text`, or an empty or non-string entry), `bad_parser`, `bad_confirmations` (invalid shape or duplicate mention), `link_only` (a listing is only a link; message: "Paste the listing's text (title and description), not its link — KITWISE works offline.") |
| 404 | `not_found`, `unknown_kit` |
| 405 | `method_not_allowed` |
| 409 | `confirmation_conflict` (the mention changed or the product is outside its candidates) |
| 413 | `too_large` (body over 64 KiB, total text over 20,000 characters, or one listing over 5,000 characters), `too_many_listings` (more than 20) |
| 500 | `internal`, with the exception class and message; never a stack trace |

**Link-only detection (`kitwise/server.py`, copy exactly):**
```python
LINK_ONLY_RE = re.compile(r"^\s*(?:(?:https?://|www\.)\S+\s*)+$", re.IGNORECASE)
```
A listing string is link-only when it is non-empty after stripping and `LINK_ONLY_RE` matches it. Verified results:
- link-only: `https://www.ebay.com/itm/1234567890`, `www.facebook.com/marketplace/item/123`, two links on two lines;
- **not** link-only: `Canon EOS R6 body https://ebay.com/itm/1`. That text is parsed normally, and the link is ignored.

Validation runs before any parsing. Mixing a link-only entry with real listings still returns 400 `link_only`, naming the 1-based position of the entry.

---

## 11. Web UI: `web/index.html`, `web/app.js`, `web/styles.css`

### 11.1 Principles

- **Offline:** no external URLs at all (no CDNs, fonts or analytics). Use vanilla JS and plain CSS.
- **Paths:** the page loads `/static/styles.css` and `/static/app.js`.
- **Graph evidence is the hero.** Every verdict can be expanded into the exact graph path that justifies it.
- **Readable for everyone:** status is never shown by color alone; every status chip carries its word.

### 11.2 Layout

- **Header:**
  - wordmark **KITWISE**;
  - tagline "Will these used camera parts work together? Answers from a graph, not a guess.";
  - store badge from `/api/health`: `data/kitwise.rl · Relate 1.2.0 · 1743 nodes · 2673 relationships · read-only`.
- **Main area:**
  - Width of 1024px or more: two columns, a 380px input panel and a fluid results panel.
  - Narrower: one column.
  - Never scroll horizontally.
- **Footer:** "Prices are used-price ranges from US listings collected on 29 November 2026, not live quotes. Facts are curated for this demo; verify before buying."
- **Site pages:** hash-routed views inside `index.html` (the server serves only whitelisted files): Home `#/`, Check a kit `#/check` (also `#kit=<id>` and `#paste`), How it works `#/how`, Guide `#/guide` (four steps, reading the report, tips, and what KITWISE can't read yet), About `#/about`, and Disclaimer & privacy `#/legal`.

### 11.3 Input panel

The panel has two tabs (buttons with `role="tab"`): **Demo kits** and **Paste listings**.

- **Demo kits:** one card per kit from `/api/kits`, showing the name, the blurb and "N listings". Clicking a card calls `GET /api/kits/{id}/evaluate`. On page load, auto-select **kit-b**.
- **Paste listings.** Zero effort is the design goal: the user pastes each listing *exactly as copied*, and that's all. There is no format, no separator and no field to fill in.
  - **The paste box** (`id="listings-input"`, 6 rows) has the placeholder "Paste a listing here — the whole thing, as it is. Paste the next one when you're ready." The helper text is "Title, description, price: copy everything. Messy is fine."
  - **Paste-to-add.**
    - When text is pasted into an empty box, the pasted text immediately becomes a new **listing card**, and the box clears for the next paste.
    - Typed text becomes a card when the user presses Ctrl/Cmd+Enter or clicks **Add listing**.
    - Power users may still paste several listings at once with `---` lines between them; each block becomes its own card.
  - **Link-only pastes** (the pasted text matches `LINK_ONLY_RE`, §10) don't become cards. The box shows: "Paste the listing's text (title and description), not its link — KITWISE works offline."
  - **Each listing card** (`class="listing-card"`, labeled "Listing 1", "Listing 2", …) shows:
    - the first 3 lines of the raw text, with "show all";
    - the recognized items as chips, from that listing's `parsed` entry;
    - the price found, or "no price found — cost will be marked not final";
    - unresolved mentions as dashed chips;
    - **Edit**, which reopens the text in place, and **✕**, which removes the card.
  - **More than one listing in a card:** if a card's parse resolves 2 or more products of kind `body`, the card shows the note "This looks like more than one listing — paste them one at a time for accurate prices and accessories." It's a note, not a blocker.
  - **Auto-check:** every time the cards change (add, edit, remove, or a parser change), the UI waits 400 ms, then sends one `POST /api/evaluate` with `{"listings": [card texts…], "parser": …}`. Results update in place.
    - A visible **Check kit** button sends the same request, for keyboard users.
    - **Clear all** removes every card.
  - **A parser `<select>`** ("Reading mode") filled from `/api/parsers`. Unavailable options are disabled and show their reason, for example "Gemini (set GEMINI_API_KEY)". When Gemini is available it is selected by default and labelled "Gemini + rules (recommended)"; otherwise "Rules (offline)" is. A privacy note appears when an LLM is selected (§7.4).
  - **Load example** creates the three §9.3 `listings.txt` listings as cards. The text is embedded in `app.js`.

### 11.4 Results panel, top to bottom

1. **Verdict card** (`id="verdict"`):
   - a large status pill (READY, NEEDS PARTS, UNKNOWN, NO BODY);
   - the headline;
   - a cost row: Listed, To complete, Estimated, and Avoidable (shown only when greater than 0);
   - a "Not final" note when `cost.complete` is false.
2. **Per-body cards:** four rows: Lens, Battery, Charging, Memory card. Each row has:
   - a status chip and the `detail` sentence;
   - a fix line ("Cheapest fix: …") when present;
   - a "Show graph path" toggle that opens the evidence strips (§11.5).
3. **Cheapest fixes:** `fixes[].label`.
4. **Won't work:** `incompatible_items[].detail`, plus their evidence strips and source listing ids.
5. **Ask the seller:** `unknowns[].ask_seller`, plus:
   - a what-if table (candidate, then outcome for each body) when present;
   - a "Did you mean …?" list from `did_you_mean`. Each suggestion shows its fit outcome per body, and suggestions that fit come first.
6. **Memory card speed:** when the memory-card caveats include `too_slow_for_4k` or `speed_unknown`, the Memory card row shows a "4K video" badge with `required_speed_4k`.
7. **Bodies that would use these lenses:** `body_suggestions`, shown only for NO_BODY.
8. **What KITWISE read** (collapsible). One block per listing:
   - title, price and a parser badge;
   - recognized items as chips (name and kind);
   - "includes: …";
   - "excluded: …";
   - unresolved mentions as dashed chips;
   - after an LLM reading, its notes: "AI read “<text>” as <product>. The graph confirmed it is a catalog product." for each `read_as`, and "Ignored “<text>”: the AI named it, but the listing doesn't contain it." for each `ignored`.
9. **Explore it in Relate:** copyable commands, each with a copy button:
   - the §14 Phase 1 count query;
   - the §14 Phase 3 adapter-path query;
   - `relate serve --database ./data/kitwise.rl --read-only --mcp stdio`;
   - **Open in Neo4j Browser:** `bash scripts/serve_bolt.sh`, with the connection details (`bolt://localhost:7687`, `relate` / `kitwise-demo`) and queries 2 and 3 from `docs/browser-queries.cypher`.

### 11.5 Evidence strip

- Render each segment as one horizontal, wrapping strip:
  - a node chip (a colored dot for its `label`, plus its name);
  - then `—TYPE→` when `forward`, or `←TYPE—` when not;
  - then the next node.
- Give each strip an `aria-label` sentence: "Canon EOS R6, HAS_MOUNT, Canon RF, FITS_BODY_MOUNT from Canon Mount Adapter EF-EOS R, …".
- Label colors: one token per label, covering Body, Lens, Adapter, Mount, SensorFormat, BatteryStandard, CardFormat, Battery, Charger and MemoryCard.

### 11.6 States

- **Loading:** a skeleton in the results panel, with the input buttons disabled.
- **API error:** a red alert showing `error.message`.
- **Empty:** "Pick a demo kit or paste listings."

### 11.7 Theme tokens

Define the colors as CSS variables on `:root`, with dark values under `@media (prefers-color-scheme: dark)`:
- `--bg`, `--surface`, `--text`, `--muted`, `--border`, `--accent`;
- status colors: `--ok` (green), `--warn` (amber), `--missing` (red), `--unknown` (violet), `--nobody` (slate);
- one variable per graph label.

Use the system font stack. Contrast must meet WCAG AA in both themes.

### 11.8 Manual QA checklist (include it in your phase 6 report)

- [ ] Every kit `kit-a` to `kit-h` renders the verdict from §15.2.
- [ ] kit-e shows "Did you mean Fujifilm XC 16-50mm…? Fits Fujifilm X-T2" first, and kit-g flags the Kingston card as too slow for 4K.
- [ ] The kit-b lens row shows the five-node adapter path strip.
- [ ] kit-d shows the what-if table: E version incompatible, X version fits.
- [ ] Paste → Load example gives three listing cards, and the results update to READY and $1,260 with no button click.
- [ ] Pasting L04's text, then L05's, then L06's (§5.2) into the box one by one creates three cards and ends at NEEDS PARTS with $1,367. No separators are typed.
- [ ] Pasting only `https://www.ebay.com/itm/123` creates no card and shows the "paste the text, not the link" message.
- [ ] One card holding both L01 and L04 shows the "looks like more than one listing" note.
- [ ] Removing a card with ✕ updates the results within about half a second.
- [ ] Keyboard only: tabs, kit cards, toggles and copy buttons are reachable and visibly focused.
- [ ] At 375px wide there is no horizontal scroll.
- [ ] Both light and dark themes are readable.
- [ ] DevTools → Network: no requests leave `127.0.0.1`.
- [ ] kit-b's graph view shows 13 nodes and 13 relationships. "Show graph path" on the lens row highlights `Canon EOS R6 → Canon RF ← EF-EOS R → Canon EF ← EF 50mm` and dims everything else. The LP-E17 battery and its battery type are visibly disconnected from the camera.
- [ ] Graph nodes can be reached with Tab, and Enter shows their details.

### 11.9 Graph view: `web/graph.js` (no libraries)

The results panel has a **Graph** card (`<section id="graph-view">`) right after the per-body cards. It draws `report.graph` as an SVG with plain JavaScript; `web/graph.js` stays under 400 lines.

**API.** `graph.js` defines `window.KitwiseGraph` with three functions:
- `layout(graph) -> {nodes, edges, width, height}`: pure and deterministic, with no randomness and no physics simulation.
- `render(svgElement, graph, highlight)`: draws the graph. `highlight` is `null` or `{nodeKeys: Set, edgeKeys: Set}`.
- `highlightFromEvidence(graph, segments) -> {nodeKeys, edgeKeys}`: turns a requirement's `evidence` into highlight sets.

**Layout.** Nodes sit in four columns by label:

| Column | Labels, in this order |
|---|---|
| 0 | `Lens`, `Battery`, `Charger`, `MemoryCard` |
| 1 | `Adapter` |
| 2 | `Mount`, `SensorFormat`, `BatteryStandard`, `CardFormat`, `SpeedClass` |
| 3 | `Body` |

- Within a column, sort by label order from the table, then role (`kit`, `fix`, `reference`), then name.
- Each node box is 220 × 40, at `x = 24 + column × 268` and `y = 24 + row × 56`.
- The SVG uses a `viewBox` with `width="100%"`, so it scales down on phones without horizontal scrolling.
- Edges are cubic Bézier curves from the side of the source box that faces the target, ending in an arrowhead. The relationship type is shown at the midpoint on hover or focus, and always on highlighted edges.

**Node style:**
- every node has the surface color and a 6px left bar in its label's color (§11.5 tokens);
- the name is cut to 30 characters, with a `<title>` holding the full name and label;
- `fix` nodes have a dashed outline and a small "to buy" badge;
- `reference` nodes are pills (`rx = 20`) with muted text.

A legend shows the label colors and the three roles.

**Highlighting:**
- "Show graph path" on any requirement row or incompatible item calls `highlightFromEvidence` with that row's `evidence`.
- Each segment node `{name, label}` maps to the graph node with the same `label` and `name`.
- Each `rels[i]` maps to the edge between the mapped nodes `i` and `i + 1` with the same `type`. When `forward` is true the source is node `i`; otherwise it is node `i + 1`.
- Highlighted items use `--accent` with a 3px stroke, and everything else gets `opacity: .25`.
- A "Show whole kit" button clears the highlight.
- Evidence nodes that aren't in the graph are ignored. That can't happen for the demo kits, because cheapest-fix products are included.

**Accessibility:**
- The SVG has `role="img"` and an `aria-label` such as "Graph of 13 nodes and 13 relationships for this kit".
- A visually hidden list repeats every edge as text, such as "Canon EOS R6 HAS_MOUNT Canon RF".
- Each node is a focusable `<g tabindex="0">`. Enter or click shows "name · label · in kit / to buy / reference" below the graph.
- An empty graph shows "Nothing to draw yet."

---

## 12. Agent and Neo4j tool access

### 12.1 `.mcp.json` (Claude Code project config)

```json
{
  "mcpServers": {
    "kitwise-graph": {
      "command": "relate",
      "args": ["serve", "--database", "./data/kitwise.rl", "--read-only", "--mcp", "stdio"],
      "env": {"DO_NOT_TRACK": "1"}
    }
  }
}
```

### 12.2 Codex configuration (a README snippet for humans)

Owners paste this into their own Codex configuration file, as described in the Codex MCP documentation. Codex never edits configuration outside the repo (`AGENTS.md`, "Stay inside the repo").

```toml
[mcp_servers.kitwise-graph]
command = "relate"
args = ["serve", "--database", "/ABSOLUTE/PATH/TO/repo/data/kitwise.rl", "--read-only", "--mcp", "stdio"]
env = { DO_NOT_TRACK = "1" }
```

**Verified behavior.** In read-only mode the server exposes two tools:
- `read_cypher`, with arguments `{"statement": str, "parameters": object}`;
- `get_schema`, with argument `{"sample_size": int}`.

The README gives two example agent questions:
- "Which adapters let Canon EF lenses work on mirrorless bodies?"
- "Which bodies can use a Nikon AF 50mm f/1.8D, and do they autofocus?"

### 12.3 Neo4j Browser on the Relate store

Relate speaks Bolt, so the real **Neo4j Browser** can draw `data/kitwise.rl` with nothing uploaded. Verified with Relate 1.2.0:
- it agrees to Bolt 5.4;
- the official Neo4j Python driver gets nodes, relationships and paths back;
- with a login set, Bolt-over-WebSocket accepts `https://browser.neo4j.io` and `https://console.neo4j.io` by default.

**`scripts/serve_bolt.sh` (copy exactly):**
```bash
#!/usr/bin/env bash
# Serve data/kitwise.rl over Bolt so Neo4j Browser can draw it. Local only (127.0.0.1), read-only.
set -euo pipefail
cd "$(dirname "$0")/.."
export DO_NOT_TRACK=1
PORT="${1:-7687}"
echo "Neo4j Browser: open https://browser.neo4j.io (or Neo4j Desktop) and connect to bolt://localhost:${PORT}"
echo "Login: relate / kitwise-demo  (a local demo login; the server only listens on 127.0.0.1)"
echo "Then paste a query from docs/browser-queries.cypher. Stop with Ctrl+C."
exec relate serve --database ./data/kitwise.rl --read-only --bolt "${PORT}" --auth relate:kitwise-demo
```

**Notes for the README:**
- Connect with the URL `bolt://localhost:7687`, user `relate`, password `kitwise-demo`.
- If the hosted Browser can't reach localhost in your web browser, use Neo4j Desktop's Browser instead.
- If a strict tool rejects the server, add `--bolt-identity Neo4j/5.26.0` to the `relate serve` line. That's a documented Relate flag. Tools then accept the server without it claiming full Neo4j feature parity.
- Without `--auth`, Relate generates a token and saves it as `<store>.auth-token`. The script always passes `--auth`, and `.gitignore` excludes `*.auth-token`.
- Never pass `--host 0.0.0.0`: `serve` has no TLS.

**`docs/browser-queries.cypher` (copy exactly).** Statements are separated by `;` at the end of a line, and `//` lines are comments:
```text
// 1. One camera and everything it connects to
MATCH (b:Body {id: 'canon-eos-r6'})-[r]->(x) RETURN b, r, x;
// 2. The adapter path that makes an EF lens fit an RF body (kit-b's story)
MATCH p = (:Body {id: 'canon-eos-r6'})-[:HAS_MOUNT]->(:Mount)<-[:FITS_BODY_MOUNT]-(:Adapter)-[:ACCEPTS_LENS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(:Lens {id: 'canon-ef-50-f18-stm'}) RETURN p;
// 3. Every adapter bridge between mounts
MATCH p = (:Mount)<-[:ACCEPTS_LENS_MOUNT]-(:Adapter)-[:FITS_BODY_MOUNT]->(:Mount) RETURN p;
// 4. Which cards are fast enough for the a7 III's 4K video
MATCH p = (:MemoryCard)-[:RATED]->(:SpeedClass)-[:MEETS*0..3]->(:SpeedClass)<-[:NEEDS_FOR_4K]-(:Body {id: 'sony-a7-iii'}) RETURN p;
// 5. One ambiguous name, two real lenses in two mounts
MATCH p = (:Alias {text: 'sigma 30mm f1.4 dc dn'})-[:ALIAS_OF]->(:Lens)-[:HAS_MOUNT]->(:Mount) RETURN p;
// 6. A demo kit: its listings and what they offer
MATCH p = (:Kit {id: 'kit-b'})-[:INCLUDES]->(:Listing)-[:OFFERS]->(:Product) RETURN p;
// 7. The whole catalog by mount
MATCH p = (:Product)-[:HAS_MOUNT]->(:Mount) RETURN p LIMIT 300;
```

**`scripts/check_bolt.py`** (standard library only):
- **Usage:** `python scripts/check_bolt.py [--port 7687]`.
- **What it sends:** it connects to `127.0.0.1:PORT` with a 5-second timeout, then sends these exact bytes: `60 60 B0 17 00 00 04 05 00 00 00 05 00 00 04 04 00 00 00 04`. That's the Bolt magic, then proposals for versions 5.4, 5.0, 4.4 and 4.0.
- **What it checks:** it reads 4 bytes. When the 4th byte (the major version) is 5, it prints `Bolt ok: version 5.<3rd byte>` and exits 0. Otherwise it exits 1.

Relate 1.2.0 answers `00 00 04 05`, which is Bolt 5.4.

### 12.4 Optional: push to a Neo4j Sandbox or Aura (the owner runs it)

`relate push` copies the store into a real Neo4j over the HTTP Query API v2, for Neo4j Browser, Explore or Bloom in the cloud.
- Merge keys come from the store's uniqueness constraints. The verified dry-run plan keys every label on `id`, or `text` for `Alias`.
- Codex writes these files but **never runs a real push**.
- A Sandbox expires after a few days. Use it only for the video and screenshots, never as something the project depends on.

**`neo4j.env.example` (copy exactly).** The owner copies it to `neo4j.env`, which is gitignored, and fills it in:
```text
# Copy to neo4j.env (gitignored) and fill in. Never commit real credentials.
# Aura:    NEO4J_URI=https://<instance-id>.databases.neo4j.io
# Sandbox: NEO4J_URI=http://<sandbox-ip>:7474   (plaintext; run with ALLOW_PLAINTEXT=1)
NEO4J_URI=
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=
```

**`scripts/push_to_neo4j.sh` (copy exactly):**
```bash
#!/usr/bin/env bash
# Optional, owner-run: copy data/kitwise.rl into a Neo4j Sandbox or Aura instance.
# relate push opens its --database for writing, so it reads a temporary copy and the
# committed store is never rewritten.
set -euo pipefail
cd "$(dirname "$0")/.."
export DO_NOT_TRACK=1
ENV_FILE="${1:-neo4j.env}"
[ -f "$ENV_FILE" ] || { echo "Create $ENV_FILE from neo4j.env.example first" >&2; exit 2; }
chmod 600 "$ENV_FILE"
EXTRA=()
if [ "${ALLOW_PLAINTEXT:-0}" = "1" ]; then EXTRA+=(--allow-plaintext); fi
COPY_DIR="$(mktemp -d)"
trap 'rm -rf "$COPY_DIR"' EXIT
cp data/kitwise.rl "$COPY_DIR/kitwise.rl"
relate push --to "$ENV_FILE" --database "$COPY_DIR/kitwise.rl" --dry-run
read -r -p "Push this plan for real? [y/N] " answer
[ "$answer" = "y" ] || { echo "Nothing pushed."; exit 0; }
# ${EXTRA[@]+...}: macOS bash 3.2 treats an empty array as unbound under set -u.
relate push --to "$ENV_FILE" --database "$COPY_DIR/kitwise.rl" ${EXTRA[@]+"${EXTRA[@]}"}
```

`relate push` opens its `--database` for writing, so the script pushes a temporary copy and `data/kitwise.rl` keeps its committed bytes. `--dry-run` prints the plan without touching the remote. That was verified with an unreachable host: it exits 0 and lists every label with its merge key. The target must support the Query API v2. If a real push fails with HTTP 404, that Neo4j is too old, and a free Aura instance is the way to go.

### 12.5 Optional: an NVL snapshot for the README (the owner runs it; Python 3.11+)

`relate.viz` renders a query result with **NVL, Neo4j's own visualization library**, as one self-contained HTML file. The verified output was 3.9 MB for 70 paths and loaded nothing from the network. The `neo4j-viz` package needs Python 3.11 or newer, so it lives outside the main requirements.

`requirements-docs.txt` holds exactly:
```text
relate-db==1.2.0
neo4j-viz>=1.13.0
```

**`scripts/render_graph_snapshot.py` contract:**
- Import `relate` and `relate.viz` inside `main()`, so the file compiles even without the docs packages.
- Open `data/kitwise.rl` read-only.
- Run query 7 from `docs/browser-queries.cypher`, or the statement given with `--query`.
- Then call:
  - `relate.viz.to_visualization_graph(cursor.fetchall(), node_caption={"Mount": "name"})`;
  - `relate.viz.render_html(vg, width="100%", height="700px")`.
- Write the result to `docs/kitwise-graph.html` and print the node and relationship counts.

The owner runs:
```bash
python3.11 -m venv .venv-docs && .venv-docs/bin/pip install -r requirements-docs.txt
.venv-docs/bin/python scripts/render_graph_snapshot.py
```
Commit `docs/kitwise-graph.html` only if it is under 5 MB.

---

## 13. README

### 13.1 Required structure

The first heading and the first four `##` sections must be exactly these, in this order. Add more sections only after them.

```markdown
# KITWISE
Paste used-camera listings. KITWISE tells you, from a graph and not a guess, whether the parts form a working kit, what's missing, the cheapest fix, and what to ask the seller.

## Use case
<problem, user, which relationships matter: mounts, adapters, sensor coverage, battery families, charging, card formats>

## How it uses Relate
- Mode: single file (`data/kitwise.rl`)
- Why this mode: <one file judges can clone and open with `relate --read-only`; same artifact for the app, CLI and MCP; app opens it read-only>
- What the graph models: <labels and relationship types from §4, the multi-hop adapter path, UNKNOWN as a first-class answer>

## Setup and run
<Python 3.9+; `pip install -r requirements.txt`; `python -m kitwise evaluate --kit kit-b`; `python -m kitwise serve` → http://127.0.0.1:8765; optional relate CLI install and DO_NOT_TRACK=1>

## Where the data lives
`data/kitwise.rl`: the committed single-file Relate store (1,743 nodes, 2,673 relationships), built by `python scripts/build_graph.py --force` from `data/seed/catalog.json` and `data/seed/listings.json`.
```

Recommended sections after those, in this order:
- `## Demo` (video link and a screenshot of the graph view)
- `## See the graph` (**required**; checked by §13.2). It contains:
  1. the two Mermaid diagrams below, copied exactly;
  2. a short note on the in-app graph view;
  3. the Neo4j Browser steps from §12.3, with `bash scripts/serve_bolt.sh` and `docs/browser-queries.cypher`;
  4. the optional push (§12.4) and snapshot (§12.5).
- `## Explore the graph yourself` (the §14 queries plus MCP)
- `## How KITWISE decides` (the core rule and the verdict table)
- `## Optional LLM parsing`
- `## Tests`
- `## Limitations` (§5.3)
- `## License`

**Mermaid diagram 1, the graph model (copy exactly into `## See the graph`).** GitHub renders it automatically:
````markdown
```mermaid
flowchart LR
  Lens -- HAS_MOUNT --> Mount
  Body -- HAS_MOUNT --> Mount
  Adapter -- FITS_BODY_MOUNT --> Mount
  Adapter -- ACCEPTS_LENS_MOUNT --> Mount
  Lens -- COVERS --> SensorFormat
  Body -- HAS_SENSOR --> SensorFormat
  SensorFormat -- IMAGE_CIRCLE_COVERS --> SensorFormat
  Body -- USES_BATTERY --> BatteryStandard
  Battery -- IS_STANDARD --> BatteryStandard
  Charger -- CHARGES --> BatteryStandard
  Body -- ACCEPTS_CARD --> CardFormat
  MemoryCard -- IS_FORMAT --> CardFormat
  MemoryCard -- RATED --> SpeedClass
  Body -- NEEDS_FOR_4K --> SpeedClass
  SpeedClass -- MEETS --> SpeedClass
  Kit -- INCLUDES --> Listing
  Listing -- OFFERS --> Product
  Alias -- ALIAS_OF --> Product
```
````

**Mermaid diagram 2, kit-b's answer as a path (copy exactly):**
````markdown
```mermaid
flowchart LR
  R6["Canon EOS R6"] -- HAS_MOUNT --> RF(["Canon RF"])
  ADP["Canon Mount Adapter EF-EOS R<br/>cheapest fix, ~$75–105"] -- FITS_BODY_MOUNT --> RF
  ADP -- ACCEPTS_LENS_MOUNT --> EF(["Canon EF"])
  L50["Canon EF 50mm f/1.8 STM"] -- HAS_MOUNT --> EF
```
````

### 13.2 `scripts/check_readme.py`

Exit 1 with a clear message unless all of these hold:
- the first line is `# KITWISE`;
- the first four `## ` headings are exactly `Use case`, `How it uses Relate`, `Setup and run` and `Where the data lives`, in that order;
- the "How it uses Relate" section contains lines starting with `- Mode:`, `- Why this mode:` and `- What the graph models:`;
- the Mode line contains `single file`;
- "Where the data lives" contains `data/kitwise.rl`;
- a `## See the graph` section exists and contains at least two ```` ```mermaid ```` blocks plus the text `scripts/serve_bolt.sh`.

Print `README OK` when it passes.

---

## 14. Phased build plan and verification gates

**How to run the gates:**
- Run from the repo root with `DO_NOT_TRACK=1` exported.
- Paste each gate's output into your phase report.
- If the relate CLI is unavailable, replace `relate --database ./data/kitwise.rl --read-only --mode envelope "<Q>"` with `python -m kitwise query "<Q>"`, where available from Phase 1 on.

### Phase 0: Bootstrap

**Tasks:**
- `requirements.txt` (`relate-db==1.2.0`), `.gitignore`, `LICENSE` (Apache-2.0).
- The `kitwise/` package skeleton (`__init__.py` with `__version__`, `__main__.py`).
- Empty `tests/`.

**Gate:**
```bash
python -c "import sys; assert sys.version_info >= (3, 9), sys.version; import relate; print('relate-db', relate.__version__)"
python -c "import relate; print(relate.connect(':memory:').execute('RETURN 1 AS ok').fetchall())"
relate --version || echo "relate CLI not installed: use python -m kitwise query for later gates"
```
**Pass when:** it prints `relate-db 1.2.0` and `[{'ok': 1}]`.

### Phase 1: Seed data, store and build

**Tasks:**
- `data/seed/*.json` (§5), `kitwise/queries.py` (build and inspection Cypher), `kitwise/store.py` (§6.4).
- `kitwise/parser_rules.py`, needed by the build (it can be completed in Phase 2, but the build needs it).
- `scripts/build_graph.py`.
- The `stats` and `query` CLI commands.
- `tests/test_store.py`, which checks:
  - the §4.5 counts;
  - two builds into temporary `.rl` files have equal fingerprints;
  - the committed store's fingerprint equals a fresh build's;
  - a write through a read-only `Store` raises.

**Gate:**
```bash
python scripts/build_graph.py --force
relate --database ./data/kitwise.rl --read-only --mode envelope "CALL () { MATCH (n) RETURN count(n) AS nodes } CALL () { MATCH ()-[r]->() RETURN count(r) AS relationships } RETURN nodes, relationships"
relate --database ./data/kitwise.rl --read-only --mode envelope "MATCH (n) UNWIND labels(n) AS label RETURN label, count(*) AS nodes ORDER BY label"
python -m kitwise stats
python -m unittest tests.test_store -v
```
**Pass when:**
- `rows` is `[{"nodes":1743,"relationships":2673}]`;
- the label counts equal §4.5;
- the tests pass.

### Phase 2: Rules parser

**Tasks:**
- Complete `parser_rules.py` (§7.1–§7.3, §7.5).
- Create `tests/golden/parsed_listings.json` from §15.1.
- `tests/test_parser.py`, which checks:
  - all 26 golden cases (price, excluded, offers with includes, and unresolved mentions with ids `<case>-U<n>`, candidates and suggestions);
  - `parse_price("$1.1k obo")` returns `1100.0`, and `suggestion_tokens("a 16-50mm kit lens")` returns `["16-50"]`;
  - `split_listings`;
  - `normalize("Sony α6400 f/1.8 50 mm")` returns `"sony a6400 f1.8 50mm"`.

**Gate:**
```bash
python -m unittest tests.test_parser -v
```

### Phase 3: Evaluation engine

**Tasks:**
- The evaluation Cypher (§8.3) and `engine.py` (§8.1–§8.6).
- Create `tests/golden/kits.json` from §15.2.
- `tests/test_engine.py`, which checks:
  - the eight kit goldens;
  - the evidence golden (§15.3);
  - the pasted-text cases (§15.4);
  - the kit-b graph golden (§15.5): node keys, roles and edge triples, compared as sets;
  - every edge in every kit's `report["graph"]` references an existing node key.

**Gate:**
```bash
python -m unittest tests.test_engine -v
relate --database ./data/kitwise.rl --read-only --mode envelope --param 'body="canon-eos-r6"' --param 'lens="canon-ef-50-f18-stm"' \
  'MATCH p = (b:Body {id: $body})-[:HAS_MOUNT]->(:Mount)<-[:FITS_BODY_MOUNT]-(a:Adapter)-[:ACCEPTS_LENS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(l:Lens {id: $lens}) RETURN a.name AS adapter, a.used_price_usd AS price_usd, size(relationships(p)) AS hops ORDER BY price_usd, adapter'
```
**Pass when:**
- the tests pass;
- `rows` is `[{"adapter":"Canon Mount Adapter EF-EOS R","price_usd":90.0,"hops":4},{"adapter":"Canon Control Ring Mount Adapter EF-EOS R","price_usd":155.0,"hops":4}]`: two real adapters bridge EF to RF, cheapest first.

### Phase 4: CLI

**Tasks:**
- The remaining commands (§9.1), the text report (§9.2), and `examples/*.txt` (§9.3).
- `tests/test_cli.py`, which runs `python -m kitwise …` with `subprocess` and checks:
  - the exit codes 0, 3 (with `KITWISE_STORE=/nonexistent.rl`) and 4;
  - text report lines;
  - `--json` shapes.

**Gate:**
```bash
python -m kitwise evaluate --kit kit-b
python -m kitwise evaluate --kit kit-b --json | python -c "import json,sys; r=json.load(sys.stdin); assert r['verdict']=='NEEDS_PARTS' and r['cost']['estimated_total_usd']==1367.0; print('kit-b ok')"
python -m kitwise evaluate --file examples/messy.txt --json | python -c "import json,sys; r=json.load(sys.stdin); assert r['verdict']=='UNKNOWN' and r['unknowns'][0]['did_you_mean'][0]['product_id']=='sony-fe-28-70'; print('messy ok')"
python -m kitwise evaluate --file examples/listings.txt --json | python -c "import json,sys; r=json.load(sys.stdin); assert r['verdict']=='READY' and r['cost']['estimated_total_usd']==1260.0; print('example ok')"
python -m kitwise evaluate --file examples/unknown.txt --json | python -c "import json,sys; r=json.load(sys.stdin); assert r['verdict']=='UNKNOWN'; print('unknown ok')"
python -m kitwise evaluate --listing "Canon EOS R6 body, battery and charger included, \$1,100" --listing "Canon RF 50mm f/1.8 STM \$140" --listing "SanDisk Extreme PRO 128GB SDXC \$20" --json | python -c "import json,sys; r=json.load(sys.stdin); assert r['verdict']=='READY' and r['cost']['estimated_total_usd']==1260.0; print('listing flags ok')"
python -m kitwise evaluate --kit nope; test $? -eq 4 && echo "exit 4 ok"
python -m unittest tests.test_cli -v
```

### Phase 5: HTTP API

**Tasks:**
- `server.py` (§10).
- `tests/test_server.py`, which calls `handle()` directly for every route and error code, using the test assets. It must include:
  - `{"listings": [L04, L05, L06 raw texts]}` gives verdict `NEEDS_PARTS`, estimated `1367.0`, and parsed ids `P1`–`P3`;
  - `{"listings": ["https://www.ebay.com/itm/123"]}` gives 400 `link_only`;
  - sending both `listings` and `text` gives 400 `missing_text`;
  - 21 listings give 413 `too_many_listings`.
- `scripts/smoke_api.py --port N`: a standard-library (`urllib`) smoke test against a running server. It sends only to `127.0.0.1`, prints one line per check, and exits 1 on the first failure. It checks four things:
  1. `GET /api/health` reports 1743 nodes and 2673 relationships.
  2. `GET /api/kits/kit-c/evaluate` returns verdict `NEEDS_PARTS`, with fix product ids `['nikon-en-el15', 'generic-xqd']`.
  3. `POST /api/evaluate` with the text of `examples/listings.txt` and parser `rules` returns report verdict `READY`.
  4. `GET /api/kits/nope/evaluate` returns status 404.

  It then prints `API smoke ok`.

**Gate:**
```bash
python -m unittest tests.test_server -v
python -m kitwise serve --port 8765 & SERVER=$!; sleep 2
python scripts/smoke_api.py --port 8765; STATUS=$?
kill $SERVER; test $STATUS -eq 0 && echo "gate ok"
```
**Pass when:** the tests pass, and the output ends with `API smoke ok` and `gate ok`.

### Phase 6: Web UI

**Tasks:**
- `web/*` (§11), including the graph view `web/graph.js` (§11.9), and the `graph.js` entry in the server's static whitelist.
- `tests/test_web_assets.py`, which checks:
  - the four files exist: `index.html`, `app.js`, `graph.js` and `styles.css`;
  - no `http://` or `https://` appears in any web file, except the `xmlns="http://www.w3.org/2000/svg"` namespace string, which is allowed;
  - `index.html` references `/static/app.js`, `/static/graph.js` and `/static/styles.css`, and contains `id="verdict"`, `id="listings-input"` and `id="graph-view"`;
  - `graph.js` defines `KitwiseGraph` with `layout`, `render` and `highlightFromEvidence`;
  - `GET /static/graph.js` through `handle()` returns 200.

**Gate:**
```bash
python -m unittest tests.test_web_assets -v
```
Then go through the manual QA checklist in §11.8 with `python -m kitwise serve`, and report each item.

### Phase 7: Optional LLM extraction

**Tasks:**
- `parser_llm.py`, `llm_providers.py` and `llm_merge.py` (§7.4); `scripts/compare_readers.py` and `tests/fixtures/reader_cases.json`.
- `tests/test_gemini.py`: the Gemini request (URL, `x-goog-api-key`, schema, thinking settings, no key in the URL), moving to the next model, fallbacks (no key, 429, timeout, empty or blocked answer, bad schema), grounding, a name resolved through the catalog, the merge keeping every rules finding, a disagreement becoming a question, and a body-name conflict.
- `tests/test_llm.py`, with **no network calls**: the exact prompt, that only `rules` and `gemini` are offered, code-fence stripping, answer validation (including `unclear` and `name`), and catalog resolution with the price taken from the listing.

**Gate:**
```bash
python -m unittest tests.test_llm tests.test_gemini -v
env -u GEMINI_API_KEY -u GOOGLE_API_KEY python -m kitwise evaluate --file examples/listings.txt --parser gemini --json | \
  python -c "import json,sys; r=json.load(sys.stdin); assert all(l['parser'].startswith('rules (fallback') for l in r['listings']); print('fallback ok')"
```

### Phase 8: Agent and Neo4j tool access

**Tasks:**
- `.mcp.json` (§12.1) and the README MCP section.
- `scripts/serve_bolt.sh`, `scripts/check_bolt.py` and `docs/browser-queries.cypher` (§12.3).
- `neo4j.env.example` and `scripts/push_to_neo4j.sh` (§12.4).
- `tests/fixtures/dummy.env`, holding exactly these three lines:
  - `NEO4J_URI=https://example.invalid:7473`
  - `NEO4J_USERNAME=neo4j`
  - `NEO4J_PASSWORD=dummy`
- `requirements-docs.txt` and `scripts/render_graph_snapshot.py` (§12.5). Write them, but **do not install `neo4j-viz` or run the snapshot**: the owner does that.
- `tests/test_browser_queries.py`. It splits `docs/browser-queries.cypher` into statements, runs each read-only through `Store`, and asserts the row counts in §15.6.
- Add `.venv-docs/`, `*.auth-token` and `neo4j.env` to `.gitignore`.

**Gate:**
```bash
# MCP: the server exposes the tools on the committed store
{ printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"gate","version":"0"}}}' '{"jsonrpc":"2.0","method":"notifications/initialized"}' '{"jsonrpc":"2.0","id":2,"method":"tools/list"}'; sleep 2; } \
  | relate serve --database ./data/kitwise.rl --read-only --mcp stdio 2>/dev/null \
  | python -c "import json,sys; names=[t['name'] for l in sys.stdin if l.strip() for m in [json.loads(l)] if m.get('id')==2 for t in m['result']['tools']]; assert 'read_cypher' in names, names; print('MCP ok', names)"
# Neo4j Browser path: Relate answers a Bolt handshake on the committed store
bash scripts/serve_bolt.sh 7699 > /tmp/kitwise-bolt.log 2>&1 & BOLT=$!; sleep 2
python scripts/check_bolt.py --port 7699; STATUS=$?; kill $BOLT; test $STATUS -eq 0 && echo "bolt gate ok"
# Saved Neo4j Browser queries all run, with the expected row counts
python -m unittest tests.test_browser_queries -v
# Optional scripts are valid, and a dry-run push contacts nothing
bash -n scripts/serve_bolt.sh scripts/push_to_neo4j.sh && python -m py_compile scripts/render_graph_snapshot.py && echo "scripts ok"
chmod 600 tests/fixtures/dummy.env && relate push --to tests/fixtures/dummy.env --database ./data/kitwise.rl --dry-run | grep -E "^Body:Product +24 " && echo "dry-run ok"
```
**Pass when:**
- the output shows `MCP ok`, `Bolt ok: version 5.4`, `bolt gate ok`, `scripts ok` and `dry-run ok`;
- the browser-query tests pass.

The `relate`-based lines need the relate CLI. Without it, skip them and say so in the report.

### Phase 9: README, fresh-clone smoke test and submission

**Tasks:**
- `README.md` (§13), `scripts/check_readme.py`.
- `scripts/smoke_fresh_clone.sh`, which:
  1. clones the repo with `git clone` into a temp dir;
  2. creates a venv and runs `pip install -r requirements.txt`;
  3. runs `python -m unittest discover -s tests`;
  4. builds into a temp `.rl` and asserts its fingerprint equals `python -m kitwise stats` on the committed store.

**Gate:**
```bash
python scripts/check_readme.py
python -m unittest discover -s tests -v
bash scripts/smoke_fresh_clone.sh
git status --porcelain data/kitwise.rl   # must print nothing after commit
```

**Manual steps for the owner, not Codex:**
- Make the repo public.
- Add the GitHub topics `relate` and `relate-neo4j-hackathon`.
- Record the demo video (§16).
- Submit on Devpost (§17).

---

## 15. Acceptance tests and golden expectations

### 15.1 `tests/golden/parsed_listings.json`

There are 26 cases. The `L*` cases use `raw_text` from §5.2. Expected values use these shapes:
- `offers`: `[product_id, includes]`;
- `unresolved`: `[text, kind_hint, reason, candidates, suggestions]`.

```json
{
  "L01": {"price_usd": 950.0, "excluded": ["lens"], "offers": [["sony-a7-iii", ["battery", "charger"]]], "unresolved": []},
  "L02": {"price_usd": 140.0, "excluded": [], "offers": [["sony-fe-50-f18", []]], "unresolved": []},
  "L03": {"price_usd": 22.0, "excluded": [], "offers": [["sandisk-extreme-pro-sd-128", []]], "unresolved": []},
  "L04": {"price_usd": 1150.0, "excluded": ["lens", "charger"], "offers": [["canon-eos-r6", ["battery"]]], "unresolved": []},
  "L05": {"price_usd": 85.0, "excluded": [], "offers": [["canon-ef-50-f18-stm", []]], "unresolved": []},
  "L06": {"price_usd": 30.0, "excluded": [], "offers": [["canon-lp-e17", []]], "unresolved": []},
  "L07": {"price_usd": 1000.0, "excluded": [], "offers": [["nikon-z6", []], ["nikon-ftz", []], ["nikon-af-50-f18d", []], ["generic-sd", []]], "unresolved": []},
  "L08": {"price_usd": 430.0, "excluded": ["charger"], "offers": [["fujifilm-x-t2", ["battery"]]], "unresolved": [["a 16-50 kit lens", "lens", "no_match", [], ["fujifilm-xc-16-50", "fujifilm-xf-16-50", "nikon-z-dx-16-50"]]]},
  "L09": {"price_usd": 600.0, "excluded": [], "offers": [["fujifilm-x-t3", ["battery", "charger"]], ["generic-sd", []]], "unresolved": []},
  "L10": {"price_usd": 210.0, "excluded": [], "offers": [], "unresolved": [["sigma 30mm f1.4 dc dn", "lens", "ambiguous", ["sigma-30-f14-dcdn-e", "sigma-30-f14-dcdn-x"], []]]},
  "L11": {"price_usd": 1100.0, "excluded": [], "offers": [["sony-a7-iii", ["battery", "charger"]]], "unresolved": [["w/ 28-70 kit lens", "lens", "no_match", [], ["sony-fe-28-70", "sony-fe-28-70-ii"]]]},
  "L12": {"price_usd": 8.0, "excluded": [], "offers": [["kingston-canvas-select-plus-64", []]], "unresolved": []},
  "L13": {"price_usd": 1150.0, "excluded": [], "offers": [["nikon-z6-ii", []], ["nikon-en-el15", []], ["nikon-mh-25a", []]], "unresolved": []},
  "L14": {"price_usd": 600.0, "excluded": [], "offers": [["tamron-28-75-g2-z", []]], "unresolved": []},
  "E1": {"raw_text": "Canon EOS R6 Mark IV body, mint, $2,100", "price_usd": 2100.0, "excluded": [], "offers": [], "unresolved": [["canon eos r6 mark iv", "body", "unknown_variant", [], ["canon-eos-r6-ii", "canon-eos-r6-iii", "canon-eos-r6"]]]},
  "E2": {"raw_text": "Nikon Z6 II + 2x EN-EL15c, $1,100", "price_usd": 1100.0, "excluded": [], "offers": [["nikon-z6-ii", []], ["nikon-en-el15", []]], "unresolved": []},
  "E3": {"raw_text": "Tamron 28-75mm f/2.8 Di III for Sony E, $550", "price_usd": 550.0, "excluded": [], "offers": [["tamron-28-75-g2-e", []]], "unresolved": []},
  "E4": {"raw_text": "Sony α6400 with E PZ 16-50mm OSS kit lens and 2 batteries. No charger. $650", "price_usd": 650.0, "excluded": ["charger"], "offers": [["sony-a6400", ["battery"]], ["sony-e-pz-16-50", []]], "unresolved": []},
  "E5": {"raw_text": "Fujifilm X-T3 body w/o battery, $580", "price_usd": 580.0, "excluded": ["battery"], "offers": [["fujifilm-x-t3", []]], "unresolved": []},
  "E6": {"raw_text": "Sigma 30mm f/1.4 DC DN for Sony E mount - $199", "price_usd": 199.0, "excluded": [], "offers": [["sigma-30-f14-dcdn-e", []]], "unresolved": []},
  "E7": {"raw_text": "Nikon Z5 body + Viltrox adapter + 64GB memory card. Price 900 USD", "price_usd": 900.0, "excluded": [], "offers": [["nikon-z5", ["memory_card"]]], "unresolved": [["viltrox adapter", "adapter", "no_match", [], []]]},
  "E8": {"raw_text": "Canon RF 50mm f/1.8 STM, $1,234.50", "price_usd": 1234.5, "excluded": [], "offers": [["canon-rf-50-f18", []]], "unresolved": []},
  "E9": {"raw_text": "Lens cap and strap bundle €20", "price_usd": null, "excluded": [], "offers": [], "unresolved": []},
  "E10": {"raw_text": "Sony a7 III body only, no battery, charger included. $900", "price_usd": 900.0, "excluded": ["lens", "battery"], "offers": [["sony-a7-iii", ["charger"]]], "unresolved": []},
  "E11": {"raw_text": "Canon R6 mk ii body + LP-E6NH x2 + LC-E6 charger, $1,650 OBO", "price_usd": 1650.0, "excluded": [], "offers": [["canon-eos-r6-ii", []], ["canon-lp-e6", []], ["canon-lc-e6", []]], "unresolved": []},
  "E12": {"raw_text": "Fuji XT4 + xf 18-55, 3 batts no chrgr - $1.2k", "price_usd": 1200.0, "excluded": ["charger"], "offers": [["fujifilm-x-t4", ["battery"]], ["fujifilm-xf-18-55", []]], "unresolved": []}
}
```

### 15.2 `tests/golden/kits.json`

Field shapes:
- `req`: per body, `[status, reason]` for lens, battery, charging and memory_card.
- `caveats`: per body, the requirements with non-empty caveats only.
- `fixes`: `[body_id, requirement, product_id, action, used_price_usd]`.
- `incompatible`: `[product_id, listing_ids]`.
- `unknowns`: `[listing_id, text, reason]`.
- `what_if`: `[product_id, body_id, outcome]`.
- `did_you_mean`: `[product_id, [outcome per kit body]]`.
- `suggestions`: `[body_id, direct_lens_ids, adapter_lens_ids, usable_lenses]`.
- `cost`: `[listed, fixes, estimated, avoidable, unpriced, complete]`.

```json
{
  "kit-a": {
    "verdict": "READY",
    "headline": "Ready to shoot: every part in these listings works together.",
    "req": {"sony-a7-iii": [["OK", "direct"], ["OK", "included_with_body"], ["OK", "included_with_body"], ["OK", "kit_item"]]},
    "caveats": {},
    "fixes": [],
    "incompatible": [],
    "unknowns": [],
    "what_if": [],
    "did_you_mean": [],
    "suggestions": [],
    "cost": [1112.0, 0.0, 1112.0, 0.0, 0, true]
  },
  "kit-b": {
    "verdict": "NEEDS_PARTS",
    "headline": "Not ready: 2 parts missing, about $83–123 more to complete.",
    "req": {"canon-eos-r6": [["MISSING", "adapter_needed"], ["OK", "included_with_body"], ["WARN", "usb_in_camera_only"], ["MISSING", "none_in_kit"]]},
    "caveats": {},
    "fixes": [["canon-eos-r6", "lens", "canon-ef-eos-r", "buy_adapter", 90.0], ["canon-eos-r6", "memory_card", "sandisk-extreme-sd-64", "buy_memory_card", 12.0]],
    "incompatible": [["canon-lp-e17", ["L06"]]],
    "unknowns": [],
    "what_if": [],
    "did_you_mean": [],
    "suggestions": [],
    "cost": [1265.0, 102.0, 1367.0, 30.0, 0, true]
  },
  "kit-c": {
    "verdict": "NEEDS_PARTS",
    "headline": "Not ready: 2 parts missing, about $58–115 more to complete.",
    "req": {"nikon-z6": [["WARN", "adapter_in_kit"], ["MISSING", "none_in_kit"], ["WARN", "usb_in_camera_only"], ["MISSING", "none_in_kit"]]},
    "caveats": {"nikon-z6": {"lens": ["manual_focus_only"]}},
    "fixes": [["nikon-z6", "battery", "nikon-en-el15", "buy_battery", 45.0], ["nikon-z6", "memory_card", "generic-xqd", "buy_memory_card", 40.0]],
    "incompatible": [["generic-sd", ["L07"]]],
    "unknowns": [],
    "what_if": [],
    "did_you_mean": [],
    "suggestions": [],
    "cost": [1000.0, 85.0, 1085.0, 0.0, 0, true]
  },
  "kit-d": {
    "verdict": "UNKNOWN",
    "headline": "Can't confirm yet: 1 item needs an answer from the seller.",
    "req": {"fujifilm-x-t3": [["UNKNOWN", "none_in_kit"], ["OK", "included_with_body"], ["OK", "included_with_body"], ["WARN", "kit_item"]]},
    "caveats": {"fujifilm-x-t3": {"memory_card": ["speed_unknown"]}},
    "fixes": [],
    "incompatible": [],
    "unknowns": [["L10", "sigma 30mm f1.4 dc dn", "ambiguous"]],
    "what_if": [["sigma-30-f14-dcdn-e", "fujifilm-x-t3", "incompatible"], ["sigma-30-f14-dcdn-x", "fujifilm-x-t3", "fits"]],
    "did_you_mean": [],
    "suggestions": [],
    "cost": [810.0, 0.0, 810.0, 0.0, 0, false]
  },
  "kit-e": {
    "verdict": "NEEDS_PARTS",
    "headline": "Not ready: 2 parts missing, about $28–58 more to complete.",
    "req": {"fujifilm-x-t2": [["UNKNOWN", "none_in_kit"], ["OK", "included_with_body"], ["MISSING", "none_in_kit"], ["MISSING", "none_in_kit"]]},
    "caveats": {},
    "fixes": [["fujifilm-x-t2", "charging", "fujifilm-bc-w126s", "buy_charger", 30.0], ["fujifilm-x-t2", "memory_card", "sandisk-extreme-sd-64", "buy_memory_card", 12.0]],
    "incompatible": [],
    "unknowns": [["L08", "a 16-50 kit lens", "no_match"]],
    "what_if": [],
    "did_you_mean": [["fujifilm-xc-16-50", ["fits"]], ["fujifilm-xf-16-50", ["fits"]], ["nikon-z-dx-16-50", ["incompatible"]]],
    "suggestions": [],
    "cost": [430.0, 42.0, 472.0, 0.0, 0, false]
  },
  "kit-f": {
    "verdict": "NO_BODY",
    "headline": "No camera body in these listings yet.",
    "req": {},
    "caveats": {},
    "fixes": [],
    "incompatible": [],
    "unknowns": [],
    "what_if": [],
    "did_you_mean": [],
    "suggestions": [["sony-a6000", ["sony-fe-50-f18"], ["canon-ef-50-f18-stm"], 2], ["sony-a7-ii", ["sony-fe-50-f18"], ["canon-ef-50-f18-stm"], 2], ["sony-zv-e10", ["sony-fe-50-f18"], ["canon-ef-50-f18-stm"], 2]],
    "cost": [225.0, 0.0, 225.0, 0.0, 0, true]
  },
  "kit-g": {
    "verdict": "UNKNOWN",
    "headline": "Can't confirm yet: 1 item needs an answer from the seller.",
    "req": {"sony-a7-iii": [["UNKNOWN", "none_in_kit"], ["OK", "included_with_body"], ["OK", "included_with_body"], ["WARN", "kit_item"]]},
    "caveats": {"sony-a7-iii": {"memory_card": ["too_slow_for_4k"]}},
    "fixes": [],
    "incompatible": [],
    "unknowns": [["L11", "w/ 28-70 kit lens", "no_match"]],
    "what_if": [],
    "did_you_mean": [["sony-fe-28-70", ["fits"]], ["sony-fe-28-70-ii", ["fits"]]],
    "suggestions": [],
    "cost": [1108.0, 0.0, 1108.0, 0.0, 0, false]
  },
  "kit-h": {
    "verdict": "NEEDS_PARTS",
    "headline": "Not ready: 1 part missing, about $8–18 more to complete.",
    "req": {"nikon-z6-ii": [["OK", "direct"], ["OK", "kit_item"], ["OK", "kit_item"], ["MISSING", "none_in_kit"]]},
    "caveats": {},
    "fixes": [["nikon-z6-ii", "memory_card", "sandisk-extreme-sd-64", "buy_memory_card", 12.0]],
    "incompatible": [],
    "unknowns": [],
    "what_if": [],
    "did_you_mean": [],
    "suggestions": [],
    "cost": [1750.0, 12.0, 1762.0, 0.0, 0, true]
  }
}
```

**Exact detail strings to assert:**

| Where | Expected string |
|---|---|
| kit-b lens | `Canon EF 50mm f/1.8 STM needs Canon Mount Adapter EF-EOS R to fit Canon EOS R6.` |
| kit-b charging | `No charger, but Canon EOS R6 can charge its battery in camera over USB.` |
| kit-b memory_card | `Canon EOS R6 needs a memory card: SD / SDHC / SDXC. For 4K video, an SD card must be U3 / V30 or faster.` |
| kit-b fix 2 label | `Buy SanDisk Extreme SDXC 64GB (V30) (~$8–18) for Canon EOS R6` |
| kit-b incompatible | `Canon LP-E17 battery is the Canon LP-E17 type; no body in this kit uses it.` |
| kit-b fix 1 label | `Buy Canon Mount Adapter EF-EOS R (~$75–105) so Canon EF 50mm f/1.8 STM fits Canon EOS R6` |
| kit-c lens | `Nikon AF 50mm f/1.8D fits Nikon Z6 through Nikon Mount Adapter FTZ. Nikon AF 50mm f/1.8D has no focus motor, so through Nikon Mount Adapter FTZ it is manual focus only.` |
| kit-c memory_card | `Nikon Z6 needs a memory card: CFexpress Type B or XQD.` |
| kit-d ask_seller | `Ask the seller which version it is: Sigma 30mm f/1.4 DC DN Contemporary (Sony E) or Sigma 30mm f/1.4 DC DN Contemporary (Fujifilm X).` |
| kit-e ask_seller | `Ask the seller for the exact model of 'a 16-50 kit lens'.` |
| kit-d memory_card | `SD card (unspecified model) fits Fujifilm X-T3, but its speed rating is unknown; 4K video needs U3 / V30 or faster.` |
| kit-g memory_card | `Kingston Canvas Select Plus SDXC 64GB (V10) fits Sony a7 III, but it is rated below U3 / V30, the minimum for 4K video.` |
| kit-g ask_seller | `Ask the seller for the exact model of 'w/ 28-70 kit lens'.` |
| kit-h lens | `Tamron 28-75mm f/2.8 Di III VXD G2 (Nikon Z) mounts directly on Nikon Z6 II (Nikon Z).` |
| kit-h headline | `Not ready: 1 part missing, about $8–18 more to complete.` |

### 15.3 Evidence golden (kit-b, lens requirement)

`evidence` holds exactly two segments.

1. nodes `[Canon EOS R6/Body, Canon RF/Mount, Canon Mount Adapter EF-EOS R/Adapter, Canon EF/Mount, Canon EF 50mm f/1.8 STM/Lens]`, rels `[HAS_MOUNT/true, FITS_BODY_MOUNT/false, ACCEPTS_LENS_MOUNT/true, HAS_MOUNT/false]`;
2. nodes `[Canon EF 50mm f/1.8 STM/Lens, Full frame/SensorFormat, Full frame/SensorFormat, Canon EOS R6/Body]`, rels `[COVERS/true, IMAGE_CIRCLE_COVERS/true, HAS_SENSOR/false]`.

### 15.4 Pasted-text cases

| Input | Expected |
|---|---|
| `examples/listings.txt` | `READY`, estimated `1260.0`, cost complete |
| `examples/unknown.txt` | `UNKNOWN` (no resolved body; the Sony a7R III is not in the catalog (`no_match`), with did-you-mean `sony-a7r-iv`, `sony-a7r-v`, `sony-a7r-vi`; the Tamron resolves to `tamron-28-75-g2-z`); estimated `2650.0` |
| `examples/messy.txt` | `UNKNOWN`; did-you-mean `sony-fe-28-70` first, then `sony-fe-28-70-ii`, both with outcome `fits`; memory_card caveats `["too_slow_for_4k"]`; estimated `1108.0` |
| E1 alone | `UNKNOWN`, headline `Can't confirm yet: 1 item needs an answer from the seller.` |
| E9 alone | `NO_BODY`, headline `Nothing in these listings matches the KITWISE catalog.` |

### 15.5 Graph golden (kit-b, `report["graph"]`)

Items are the kit products `canon-eos-r6`, `canon-ef-50-f18-stm` and `canon-lp-e17` (role `kit`), plus the fixes `canon-ef-eos-r` and `sandisk-extreme-sd-64` (role `fix`). The result has **13 nodes and 13 edges**, compared as sets.

```json
{
  "nodes": [
    ["kit", "Body:canon-eos-r6"], ["kit", "Lens:canon-ef-50-f18-stm"], ["kit", "Battery:canon-lp-e17"],
    ["fix", "Adapter:canon-ef-eos-r"], ["fix", "MemoryCard:sandisk-extreme-sd-64"],
    ["reference", "BatteryStandard:canon-lp-e17"], ["reference", "BatteryStandard:canon-lp-e6"],
    ["reference", "CardFormat:sd"], ["reference", "Mount:canon-ef"], ["reference", "Mount:canon-ef-s"],
    ["reference", "Mount:canon-rf"], ["reference", "SensorFormat:full-frame"], ["reference", "SpeedClass:v30"]
  ],
  "edges": [
    ["Adapter:canon-ef-eos-r", "ACCEPTS_LENS_MOUNT", "Mount:canon-ef"],
    ["Adapter:canon-ef-eos-r", "ACCEPTS_LENS_MOUNT", "Mount:canon-ef-s"],
    ["Adapter:canon-ef-eos-r", "FITS_BODY_MOUNT", "Mount:canon-rf"],
    ["Battery:canon-lp-e17", "IS_STANDARD", "BatteryStandard:canon-lp-e17"],
    ["Body:canon-eos-r6", "ACCEPTS_CARD", "CardFormat:sd"],
    ["Body:canon-eos-r6", "HAS_MOUNT", "Mount:canon-rf"],
    ["Body:canon-eos-r6", "HAS_SENSOR", "SensorFormat:full-frame"],
    ["Body:canon-eos-r6", "NEEDS_FOR_4K", "SpeedClass:v30"],
    ["Body:canon-eos-r6", "USES_BATTERY", "BatteryStandard:canon-lp-e6"],
    ["Lens:canon-ef-50-f18-stm", "COVERS", "SensorFormat:full-frame"],
    ["Lens:canon-ef-50-f18-stm", "HAS_MOUNT", "Mount:canon-ef"],
    ["MemoryCard:sandisk-extreme-sd-64", "IS_FORMAT", "CardFormat:sd"],
    ["MemoryCard:sandisk-extreme-sd-64", "RATED", "SpeedClass:v30"]
  ]
}
```

kit-g's graph has 8 nodes and 8 edges. Empty items return `{"nodes": [], "edges": []}`.

### 15.6 Saved Neo4j Browser queries (`tests/test_browser_queries.py`)

Row counts on the committed store, in file order:

| # | Query | Rows |
|---|---|---|
| 1 | one camera and everything it connects to | 6 |
| 2 | EF lens to RF body through an adapter | 2 |
| 3 | every adapter bridge | 12 |
| 4 | cards fast enough for the a7 III's 4K video | 7 |
| 5 | the ambiguous Sigma name | 2 |
| 6 | kit-b, its listings and offers | 3 |
| 7 | the catalog by mount | 261 |

---

## 16. Demo video script (about 1:45; the owner records it)

| Time | Shot | Line |
|---|---|---|
| 0:00 | Open `/#kit=kit-d`. Show the X-T3, the Sigma and the $810 estimate. | "Two used listings. An X-T3 and a Sigma 30mm cost $810. Can I use them together?" |
| 0:15 | Show `UNKNOWN` and the two rows in **Ask the seller**. Copy the question. | "The Sigma comes in Fujifilm X and Sony E versions. The seller left out the mount. Here is the exact question to ask." |
| 0:31 | Select **Fujifilm X**. Show `READY`, $810 and the 4K card warning. | "If the seller confirms Fujifilm X, the kit is ready for photos at $810. The card speed still needs confirmation for 4K." |
| 0:51 | Open **Show graph path** on the lens check. | "Relate follows the lens and body to the same mount. It also checks that the lens covers the sensor." |
| 1:06 | Clear the confirmation. Select **Sony E**. Show `NEEDS_PARTS`, the $125–175 fix and $210 avoidable spend. | "If the seller confirms Sony E, that lens will not fit. Relate finds a $125–175 replacement and flags the $210 listing I can skip." |
| 1:29 | Show the read-only Relate store and the README quick start. | "Both results come from the same embedded Relate file. The demo runs locally without an API key." |

---

## 17. Devpost submission checklist

| Requirement | Where it is satisfied |
|---|---|
| Project description: the use case and what connects to what | README `## Use case` and `## How it uses Relate`; §4 graph model |
| Public GitHub repo with a setup README | README §13 and Phase 9 smoke test |
| GitHub topic `relate` (required), plus `relate-neo4j-hackathon` | Owner adds them under the repo's About → Topics |
| Persistent Relate store | `data/kitwise.rl`, committed (1,743 nodes, 2,673 relationships) |
| Working code with Relate running | `python -m kitwise evaluate --kit kit-b`; the web UI and its graph view; the relate CLI gates |
| "Explore in the browser", "connect when needed" (Relate features the hackathon highlights) | Neo4j Browser on the store over Bolt (§12.3); optional `relate push` to Neo4j (§12.4) |
| Demo video up to 2 minutes or link to a working demo | §16 |

### Devpost description draft

**KITWISE · Will these used parts work together?**

A seller lists a Sigma 30mm lens for $210. You’ve found a $600 Fujifilm X-T3. The lens name looks right, but the seller left out its mount. KITWISE asks one question that changes the purchase. Confirm Fujifilm X and the $810 kit is ready for photos. Confirm Sony E and KITWISE flags the $210 you can skip, finds a compatible alternative for $125–175 and shows the graph path behind the decision.

KITWISE reads secondhand camera and PC listings. It checks mounts, adapters, sensor coverage, batteries and cards for cameras, and sockets, BIOS support, memory, clearances and power for PCs. If a mention is ambiguous, the buyer can compare versions and see the cost of each choice.

We embedded Relate 1.2.0 in Python and committed two read-only, single-file graphs with 653 products. Cypher evaluates compatibility, missing parts and catalog fixes. The browser draws each path with JavaScript and SVG. The offline reader needs no key. Optional Google Gemini (`gemini-2.5-flash` with Flash fallbacks) extracts mentions from camera listings, which are checked against the text and graph aliases. OpenAI Codex assisted with development, testing and deployment.

[Watch the 1:51 demo](https://youtu.be/Wz1324iPt4Y) · [Try the lens example](https://merttoprak1.github.io/Neo4j-Hackathon/#kit=kit-d) · [Compare DDR4 and DDR5 boards](https://merttoprak1.github.io/Neo4j-Hackathon/pc.html#kit=pc-e)

The online demo serves 14 examples evaluated by Relate at build time. To check your own listings, [clone the repository](https://github.com/merttoprak1/Neo4j-Hackathon#setup-and-run) and run `python3 start.py` or `py start.py` on Windows. The README explains how to inspect both stores and enable Gemini.

---

## 18. Risks and mitigations

| Risk | Mitigation |
|---|---|
| A Relate release changes behavior before the judges test | Pin `relate-db==1.2.0` and install the CLI binary pinned to v1.2.0 (§19), because the official `install.sh` installs the latest release. The README names v1.2.0, and the gates assert the version. |
| An agent runs remote install scripts or edits files outside the repo | `AGENTS.md` forbids it; the owner runs the verified setup in §19. |
| Neo4j credentials leak into git | Credentials live only in a gitignored `neo4j.env` (mode 600). `serve_bolt.sh` uses a fixed, loopback-only demo login, so no token file is created. `*.auth-token` is gitignored. |
| The Sandbox expires before judging | The Sandbox is used only for video shots. Everything judges run is local: the graph view, Neo4j Browser over Bolt, and the CLI. |
| `.rl` bytes change on every rebuild | Rebuild only when seeds or the parser change; compare fingerprints, not file hashes. |
| The app holds the store while you rebuild | Stop the server first. The app is read-only, and the build writes to a temp `.rl` and swaps it in. |
| Windows locks a `.rl` file held by a writer | The app never writes; document "stop the server before rebuild". |
| Judges don't have the relate CLI | `python -m kitwise query` gives the same envelope; the README shows both. |
| Python 3.9 is end-of-life | Support 3.9 for the widest audience; recommend 3.11+ in the README. |
| Camera-fact errors | Facts are curated at family level (§5.3). Unverified facts stay null and become UNKNOWN (the RP's and R10's USB charging). The README carries a disclaimer. The owner spot-checks §5.1 before submitting. |
| Judges paste listings outside the catalog | The catalog covers the most-traded used mirrorless systems and the popular Canon and Nikon DSLRs (310 products). Anything else gets UNKNOWN plus did-you-mean suggestions checked against the kit, so it isn't a dead end. |
| LLM model names change, or a free tier's quota runs out | The LLM path is optional and merged with the rules; Gemini tries `gemini-2.5-flash`, then other Flash models when one is busy, out of quota or slow (`KITWISE_GEMINI_MODEL` sets the order); any failure, including HTTP 429, falls back to rules. |
| An API key leaks | Keys live only in the environment or the gitignored `kitwise.env`; the Gemini key goes in a header, never a URL; `compare_readers.py` never prints it. |

---

## 19. Codex handoff prompt

The owner pastes this into Codex as the first task. It is repeated in the chat reply.

```text
You are building KITWISE in this repository. Read AGENTS.md (rules) and CODEX_SPEC.md (plan) completely before writing code.

Work strictly phase by phase through CODEX_SPEC.md §14 (Phase 0 → Phase 9). For each phase:
1. Implement only that phase's tasks. Copy the blocks marked "copy exactly" (seed JSON §5, Cypher §6.2/§6.3/§8.3, regexes §7.1, templates §8.6, goldens §15) without changes.
2. Run the phase's gate commands from the repo root with DO_NOT_TRACK=1 exported, and paste their full output.
3. If a gate fails, fix the code, never the golden expectations or the seed facts. If you believe a golden value is wrong, stop and explain.
4. Stop after each phase with a short report: files changed, gate output, open questions. Wait for "continue" before the next phase.

Hard rules: Python 3.9-compatible stdlib code + relate-db==1.2.0 only; every Cypher statement parameterized and kept in kitwise/queries.py; the app opens data/kitwise.rl read-only; LLMs only extract mentions (never compatibility); the web UI loads nothing from the internet.

Start with Phase 0.
```

**Environment setup (run by the owner, never by Codex).** Use it as the Codex cloud setup script, with internet enabled during setup, or run it once on your own machine. It installs the relate CLI **pinned to v1.2.0**, with the same signed-manifest and SHA-256 checks as the official installer. The official `install.sh` always installs the *latest* release.

```bash
set -euo pipefail
pip install -r requirements.txt || pip install relate-db==1.2.0

V=v1.2.0
case "$(uname -s)-$(uname -m)" in
  Linux-x86_64)  A=relate-linux-amd64 ;;
  Linux-aarch64) A=relate-linux-arm64 ;;
  Darwin-arm64)  A=relate-darwin-arm64 ;;
  Darwin-x86_64) A=relate-darwin-amd64 ;;
  *) echo "unsupported platform: $(uname -s)-$(uname -m)" >&2; exit 1 ;;
esac
B="https://github.com/relatedb/relate/releases/download/$V"
T="$(mktemp -d)"
curl -sSfL -o "$T/SHA256SUMS" "$B/SHA256SUMS"
curl -sSfL -o "$T/SHA256SUMS.sig" "$B/SHA256SUMS.sig"
curl -sSfL -o "$T/$A" "$B/$A"
# Public release key, copied from the official install.sh
echo 'relate-release ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIHgv/GHY5mtv/HopH/J/T7KrTT7eOVFEG2ueT4iRKwbK relate-release' > "$T/allowed_signers"
ssh-keygen -Y verify -f "$T/allowed_signers" -I relate-release -n relate-release -s "$T/SHA256SUMS.sig" < "$T/SHA256SUMS"
if command -v sha256sum >/dev/null; then SUM="sha256sum"; else SUM="shasum -a 256"; fi
(cd "$T" && grep -E "  $A\$" SHA256SUMS | $SUM -c -)
DEST=/usr/local/bin; [ -w "$DEST" ] || { DEST="$HOME/.local/bin"; mkdir -p "$DEST"; }
install -m 0755 "$T/$A" "$DEST/relate"
"$DEST/relate" --version
```

Then set two variables in the environment's own settings, not in shell startup files:
- `DO_NOT_TRACK=1`;
- if the binary landed in `~/.local/bin`, add that folder to `PATH`.

The release manifest and the four asset names above were checked against the v1.2.0 GitHub release.
