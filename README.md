# KITWISE
Paste listings for used camera gear or PC parts. KITWISE answers from a graph, not a guess: whether the parts form a working kit, what's missing, the cheapest fix, and what to ask the seller. Cameras and PCs are two catalogs checked by one engine, each in its own Relate file.

## Use case

A hobbyist is building one camera kit from several used listings (eBay, Facebook Marketplace, a local classified). The usual misses are a lens for the wrong mount, an adapter that drops autofocus, a battery from the wrong family, a body that cannot charge over USB sold without a charger, an SD card bundled with a camera that only takes XQD, or a "fast enough" card that is too slow for 4K. Listings are short: "A7III w/ 2 batts + chrgr, $1.1k obo", or a lens named only by its zoom range.

KITWISE answers from typed relationships. It checks, for each body, a lens (including a multi-hop adapter path and sensor coverage), a battery, charging, and a memory card (including whether an SD card meets that body's standard 4K speed). When a mention does not resolve to exactly one catalog product, that mention stays unresolved and the report says what to ask the seller. Once a body is known, a missing part makes the kit NEEDS PARTS even if another mention is still unresolved.

The same hobbyist building a PC from used parts (r/hardwareswap, eBay, a local classified) hits the same kind of miss. A Ryzen 7000 chip doesn't fit an AM4 board. DDR5 doesn't fit a DDR4 board. A Ryzen 5000 chip on an early B550 board needs a BIOS update. A 358 mm RTX 4090 doesn't fit a 330 mm case. A 650 W supply is too weak for a card that asks for 850 W. Here the listings are "3060ti + 5600x + b550m ds3h + 16gb ddr4 bundle 380$" or "[H] RTX 3080 FE [W] PayPal". For each motherboard, KITWISE checks the processor (socket, and chipset support with or without a BIOS update), RAM, graphics, storage, cooling (including Intel mounting kits), the case (board size, card length, cooler height, radiator, supply size) and power.

## How it uses Relate

- Mode: single file per catalog (`data/kitwise.rl` for cameras, `data/pc.rl` for PC parts)
- Why this mode: each catalog is one file a judge can clone and open with `relate --read-only`. The same artifact serves the app, the CLI and MCP, and the app opens both files read-only. Camera and PC parts share no nodes, so each catalog stays a separate file.
- What the graph models: for cameras, the product labels Body, Lens, Adapter, Battery, Charger and MemoryCard, plus Mount, SensorFormat, BatteryStandard, CardFormat, SpeedClass, Alias, Listing and Kit. Fit is a path. A body and a lens share a mount, or an adapter sits between them (`FITS_BODY_MOUNT` / `ACCEPTS_LENS_MOUNT`) and the lens image circle covers the sensor. Battery family, charger, card format and 4K speed class are relationships too. For PC parts, the labels are Cpu, Motherboard, Memory, Gpu, Psu, Case, Cooler and Storage, plus Socket, Chipset, CpuGeneration, MemoryType, FormFactor, PsuFormFactor, StorageInterface and GpuChip. A processor fits when it shares the board's socket and the board's chipset `SUPPORTS_GENERATION` of it, with or without a BIOS update. Clearances (card length, cooler height, radiator size) are properties checked in Cypher. In both catalogs, UNKNOWN is a first-class answer, not a guess.

## Setup and run

Python 3.9 or newer (64-bit on Windows). The only runtime dependency is `relate-db==1.2.0`.

**Quickest way: one command.** From the project folder:

| System | Run this, or double-click |
| --- | --- |
| macOS | `python3 start.py`, or double-click `start.command` |
| Windows | `py start.py`, or double-click `start.bat` |
| Linux | `python3 start.py` |

The first run creates `.venv` and installs `requirements.txt`, which needs internet once. Every run starts KITWISE on http://127.0.0.1:8765 and opens your browser. Keep the window open while you use it; press Ctrl+C or close the window to stop. If KITWISE is already running, the launcher only opens the browser. If port 8765 is taken by something else, it picks the next free port. Options: `--port 8800`, `--no-browser`.

On macOS, a `start.command` from a downloaded ZIP may be blocked the first time: right-click it, choose Open, then confirm.

**Optional, for better reading:** put a free Gemini API key in `kitwise.env` before you start (see [Reading listings with Gemini](#reading-listings-with-gemini-optional)). Without one, everything still works with the offline rules parser.

**Step by step**, if you prefer to do it yourself:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export DO_NOT_TRACK=1
python -m kitwise evaluate --kit kit-b
python -m kitwise pc evaluate --kit pc-c
python -m kitwise serve
```

The web UI and API listen on http://127.0.0.1:8765: the camera check is at `/` and the PC check at `/pc`, with one menu across both. Both stores are already committed, so a first verdict does not need a rebuild. Stop `python -m kitwise serve` before rebuilding. Only `python scripts/build_graph.py --force` writes `data/kitwise.rl`, and only `python scripts/build_pc_graph.py --force` writes `data/pc.rl`.

`DO_NOT_TRACK=1` matters once the relate CLI is on `PATH`. Without it, the CLI sends anonymous usage data.

The relate CLI is optional. `python -m kitwise` and the tests do not need it. Neo4j Browser does (`bash scripts/serve_bolt.sh`). Install Relate CLI **v1.2.0**. The official `install.sh` installs the latest release, which this repo does not target. `relate --version` should print `Relate v1.2.0`. Without the CLI, `python -m kitwise query "CYPHER"` prints the same `{columns, rows}` envelope as `relate --database ./data/kitwise.rl --read-only --mode envelope`.

## Where the data lives

`data/kitwise.rl`: the committed single-file Relate store (1,743 nodes, 2,673 relationships), built by `python scripts/build_graph.py --force` from `data/seed/catalog.json` and `data/seed/listings.json`.

The file is the catalog (310 products), 1357 aliases, 14 demo listings, and 8 demo kits. Every product has a researched used-price range (see [docs/price-sources.md](docs/price-sources.md)). Rebuilding changes the file bytes even when the content is the same. Compare `python -m kitwise stats` fingerprints, not a hash of the file. Do not commit a scratch store, `neo4j.env` or `kitwise.env`.

`data/pc.rl`: the PC parts store (1,805 nodes, 2,773 relationships), built by `python scripts/build_pc_graph.py --force` from `data/seed/pc_catalog.json` and `data/seed/pc_listings.json`. It holds 343 PC parts, 1,288 aliases, 29 demo listings and 6 demo builds. `scripts/pc_catalog_source.py` writes the catalog JSON and lists where its numbers come from. See [PC parts](#pc-parts).

## Demo

Try the [KITWISE online demo](https://merttoprak1.github.io/Neo4j-Hackathon/) to explore the camera and PC reports, graph paths and seller confirmations. Use the local app to check your own listings.

**Try the seller confirmation demo.** Run `python3 start.py` and open `http://127.0.0.1:8765/#kit=kit-d`. The Fujifilm X-T3 and Sigma 30mm start at `UNKNOWN` because the listing omits the lens mount.

1. In **Ask the seller**, select the **Fujifilm X** version. The kit is `READY` at **$810**. The report still flags the unknown SD card speed for 4K.
2. Choose **Clear confirmation**, then select the **Sony E** version. The report returns `NEEDS_PARTS` and finds a compatible lens for about $125–175. It flags the $210 Sony E listing as avoidable spend.

The same controls work with pasted listings. For a first verdict from the command line, run:

```bash
export DO_NOT_TRACK=1
python -m kitwise evaluate --kit kit-b
```

Kit-b is a Canon EOS R6 with a Canon EF 50mm f/1.8 STM. The verdict is `NEEDS_PARTS`. The lens needs the Canon Mount Adapter EF-EOS R, the cheapest fix at about $75–105, and the body still needs a memory card. The same path is the second diagram in See the graph.

A kit that is already complete:

```bash
python -m kitwise evaluate --file examples/listings.txt
```

That file evaluates to `READY`.

**PC parts demo.** Open `http://127.0.0.1:8765/pc#kit=pc-e`. The listing names the MSI PRO B760M-A WIFI, which comes in a DDR4 and a DDR5 version. The report shows that the DDR5 version won't take the listed DDR4 RAM and the DDR4 version fits. Select the DDR4 version and the build is `READY`. The six PC demo builds are listed under [PC parts](#pc-parts).

In the browser, the site opens on its home page. Choose Check a camera kit to see kit-b, which is NEEDS PARTS, or choose Paste listings, then Try an example, to see this file's READY verdict and its graph path.

## See the graph

Four diagrams of the models the verdicts use: two for cameras, two for PC parts. GitHub renders them. The web UI loads nothing from a CDN; its fonts ship in `web/fonts`.

### Cameras

The camera graph (`data/kitwise.rl`):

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
  Body -- SUPPORTS_BATTERY --> Battery
  Charger -- CHARGES --> BatteryStandard
  Body -- ACCEPTS_CARD --> CardFormat
  MemoryCard -- IS_FORMAT --> CardFormat
  MemoryCard -- RATED --> SpeedClass
  Body -- NEEDS_FOR_4K --> SpeedClass
  SpeedClass -- MEETS --> SpeedClass
  Product -- MADE_BY --> Brand
  Kit -- INCLUDES --> Listing
  Listing -- OFFERS --> Product
  Listing -- HAS_UNRESOLVED --> UnresolvedMention
  UnresolvedMention -- CANDIDATE --> Product
  UnresolvedMention -- SUGGESTED --> Product
  Alias -- ALIAS_OF --> Product
```

`Product` stands for every part label: Body, Lens, Adapter, Battery, Charger and MemoryCard. The example below is kit-b: an EF lens fits the RF-mount EOS R6 only through an adapter, which is the cheapest fix.

```mermaid
flowchart LR
  R6["Canon EOS R6"] -- HAS_MOUNT --> RF(["Canon RF"])
  ADP["Canon Mount Adapter EF-EOS R<br/>cheapest fix, ~$75–105"] -- FITS_BODY_MOUNT --> RF
  ADP -- ACCEPTS_LENS_MOUNT --> EF(["Canon EF"])
  L50["Canon EF 50mm f/1.8 STM"] -- HAS_MOUNT --> EF
```

### PC parts

The PC parts graph (`data/pc.rl`):

```mermaid
flowchart LR
  Cpu -- USES_SOCKET --> Socket
  Motherboard -- USES_SOCKET --> Socket
  Motherboard -- HAS_CHIPSET --> Chipset
  Chipset -- FOR_SOCKET --> Socket
  Cpu -- OF_GENERATION --> CpuGeneration
  Chipset -- SUPPORTS_GENERATION --> CpuGeneration
  Motherboard -- BIOS_READY_FOR --> CpuGeneration
  Cpu -- SHIPS_WITH --> Cooler
  Cooler -- FITS_SOCKET --> Socket
  Motherboard -- USES_MEMORY --> MemoryType
  Memory -- IS_MEMORY_TYPE --> MemoryType
  Motherboard -- HAS_FORM_FACTOR --> FormFactor
  Case -- FITS_BOARD --> FormFactor
  Case -- FITS_PSU --> PsuFormFactor
  Psu -- HAS_PSU_FORM_FACTOR --> PsuFormFactor
  Gpu -- USES_CHIP --> GpuChip
  Motherboard -- HAS_STORAGE_PORT --> StorageInterface
  Storage -- USES_INTERFACE --> StorageInterface
  Product -- MADE_BY --> Brand
  Kit -- INCLUDES --> Listing
  Listing -- OFFERS --> Product
  Listing -- HAS_UNRESOLVED --> UnresolvedMention
  UnresolvedMention -- CANDIDATE --> Product
  UnresolvedMention -- SUGGESTED --> Product
  Alias -- ALIAS_OF --> Product
```

`Product` stands for Cpu, Motherboard, Memory, Gpu, Psu, Case, Cooler and Storage. Two relationships carry a property the verdict reads:
- `SUPPORTS_GENERATION.bios_update` is true when the chipset launched before the processor generation.
- `FITS_SOCKET.mounting_kit` is true when older cooler boxes lack the bracket for that socket.

Sizes are node properties that Cypher compares: card length against the case's limit, cooler height, radiator size, supply wattage against the card's recommended system power. The example below is pc-b: an AM5 processor and DDR5 RAM listed with an AM4, DDR4 board. Both are "won't work", and the cheapest fixes take the board's socket and RAM type.

```mermaid
flowchart LR
  B550["MSI MAG B550 Tomahawk"] -- USES_SOCKET --> AM4(["AMD AM4"])
  X3D["AMD Ryzen 7 7800X3D<br/>won't work"] -- USES_SOCKET --> AM5(["AMD AM5"])
  R3600["AMD Ryzen 5 3600<br/>cheapest fix, ~$60–70"] -- USES_SOCKET --> AM4
  B550 -- USES_MEMORY --> DDR4(["DDR4"])
  TZ5["G.Skill Trident Z5 RGB 32GB DDR5<br/>won't work"] -- IS_MEMORY_TYPE --> DDR5(["DDR5"])
  VZ["TeamGroup T-Force Vulcan Z 16GB DDR4<br/>cheapest fix, ~$65–90"] -- IS_MEMORY_TYPE --> DDR4
```

### In the app

`python -m kitwise serve` opens http://127.0.0.1:8765. After you evaluate a kit or paste listings, the page draws the nodes and edges for that answer. Picking a requirement highlights the path that decided it. The PC check at `/pc` draws its build the same way, with the parts on the left, the sockets, chipsets and sizes in the middle, and the motherboard on the right.

### Neo4j Browser

Relate speaks Bolt, so Neo4j Browser can draw `data/kitwise.rl` with nothing uploaded. Relate 1.2.0 agrees to Bolt 5.4. This needs the relate CLI on `PATH`. From the repo root:

```bash
export DO_NOT_TRACK=1
bash scripts/serve_bolt.sh
```

The script listens on `127.0.0.1` only. Paste a query from `docs/browser-queries.cypher`. For the PC parts graph, run `bash scripts/serve_bolt.sh 7688 pc` and paste a query from `docs/pc-browser-queries.cypher`. The camera server can keep running on 7687. While it is running, `python scripts/check_bolt.py --port 7687` checks the handshake.

- Connect with the URL `bolt://localhost:7687`, user `relate`, password `kitwise-demo`.
- If the hosted Browser can't reach localhost in your web browser, use Neo4j Desktop's Browser instead.
- If a strict tool rejects the server, add `--bolt-identity Neo4j/5.26.0` to the `relate serve` line. That's a documented Relate flag. Tools then accept the server without it claiming full Neo4j feature parity.
- Without `--auth`, Relate generates a token and saves it as `<store>.auth-token`. The script always passes `--auth`, and `.gitignore` excludes `*.auth-token`.
- Never pass `--host 0.0.0.0`: `serve` has no TLS.

### Optional push to Neo4j

The owner can copy the store to a Neo4j Sandbox or Aura instance. Copy `neo4j.env.example` to `neo4j.env` (mode 600, gitignored) and run `bash scripts/push_to_neo4j.sh`. It prints a dry-run plan and asks before a real push. Never commit `neo4j.env`. A Sandbox expires after a few days. Judges do not need it. This repository does not run a real push.

### Optional NVL snapshot

On Python 3.11 or newer, the owner can render one self-contained HTML file with NVL. Use a separate virtual environment, install `requirements-docs.txt`, and run `python scripts/render_graph_snapshot.py`. It writes `docs/kitwise-graph.html`. That package is not part of the demo install, and this repository does not install `neo4j-viz` or render the snapshot.

## Explore the graph yourself

No relate CLI required:

```bash
export DO_NOT_TRACK=1
python -m kitwise stats
python -m kitwise kits
python -m kitwise query "MATCH (b:Body) RETURN b.name AS body ORDER BY body"
python -m kitwise pc stats
python -m kitwise pc query "MATCH (c:Chipset)-[s:SUPPORTS_GENERATION]->(g:CpuGeneration) WHERE s.bios_update RETURN c.name AS chipset, g.name AS needs_bios_for ORDER BY chipset"
```

The same read, if `relate` v1.2.0 is installed:

```bash
export DO_NOT_TRACK=1
relate --database ./data/kitwise.rl --read-only --mode envelope \
  "MATCH (b:Body) RETURN b.name AS body ORDER BY body"
```

`docs/browser-queries.cypher` has seven saved drawings: one body and its edges, the kit-b adapter path, every adapter bridge, cards fast enough for the a7 III's 4K, one ambiguous lens name in two mounts, kit-b's listings, and the catalog by mount.

An agent can open the same file over MCP. The configuration, the two tools (`read_cypher` and `get_schema`), and the Bolt login notes are in For coding agents. The graph can answer "Which adapters let Canon EF lenses work on mirrorless bodies?" and "Which bodies can use a Nikon AF 50mm f/1.8D, and do they autofocus?" The agent reads. It does not decide compatibility.

## How KITWISE decides

The graph decides. The listing readers (the offline rules parser, plus Gemini when you add a key) only extract mentions from listing text. Every compatibility verdict, missing part, cheapest fix, cost, and UNKNOWN comes from the Cypher in `kitwise/queries.py` (cameras) or `kitwise/pc/queries.py` (PC parts). Python builds the parameters, applies the precedence below, and fills fixed sentences. A mention that does not resolve to exactly one catalog product stays UNKNOWN, with an ask-the-seller line.

Checked in this order:

| Situation | Verdict |
| --- | --- |
| No resolved body, and a body mention did not resolve | `UNKNOWN` |
| No resolved body, and no unresolved body mention | `NO_BODY` |
| A body resolved, and any requirement is `MISSING` | `NEEDS_PARTS` |
| A body resolved, and a requirement is `UNKNOWN` or a body mention is still unresolved | `UNKNOWN` |
| Otherwise | `READY` |

`MISSING` wins over `UNKNOWN` once a body is known. `READY` means the kit has enough compatible parts for basic shooting. The report shows limits such as a slow 4K card or incompatible extra items. A card with an unknown format stays `UNKNOWN` if the kit has no confirmed compatible card.

The cheapest fix uses catalog estimates and accounts for compatible parts already in the kit, including adapters.

A PC build uses the same table, with a motherboard in place of the body. Its fixes build on each other in a fixed order: processor, RAM, graphics, storage, cooling, case, then power. So a case fix holds the suggested graphics card, and a power fix fits the suggested case.

## Reading listings with Gemini (optional)

Without a key, KITWISE reads listings with its offline rules parser. With a free Gemini API key, it also reads them with Google Gemini, which understands odd wording ("charger? nah"), spelled-out names ("Zed 6 mark two") and other languages. The graph still decides everything:

- Gemini only lists the items a listing mentions, with whether each is included. It never judges compatibility, prices or missing parts.
- An item counts only if its words are in the listing, so the model can't invent a product. Its standard product name is accepted only if it is a catalog name in full; "Canon EOS R5 C" does not become the EOS R5.
- The rules parser runs too, and the two readings are merged. Gemini can add what the rules missed but can't remove what they found. When the readings disagree, the report asks the seller.
- A missing key, a used-up free quota, a timeout or a bad answer falls back to the rules parser, and the listing records that fallback. While the local server waits for Gemini, it can answer other kit checks. A second Gemini request uses Rules and shows `gemini busy`. The server starts new Gemini readings within a 45-second budget per batch.

**Turn it on in three steps:**

1. Get a free key at [Google AI Studio](https://aistudio.google.com/apikey).
2. Copy `kitwise.env.example` to `kitwise.env` and put the key after `GEMINI_API_KEY=`. `kitwise.env` is gitignored; never commit it.
3. Start KITWISE with `python3 start.py` (or `py start.py` on Windows). It prints "Gemini key found", and the page's Reading mode shows **Gemini + rules (recommended)**.

The listing text then goes to Google. On Gemini's free tier, Google may use it to improve its products; the page says so whenever Gemini is selected. KITWISE tries the fast `gemini-2.5-flash` first. When a model is busy, out of free quota or slow, it moves on to the next Flash model your key can use, and after 45 seconds without an answer it falls back to the rules. `KITWISE_GEMINI_MODEL` (comma-separated) sets your own order.

| Variable | Role |
| --- | --- |
| `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) | turns on Gemini |
| `KITWISE_GEMINI_MODEL` | optional; models to try first, comma-separated (default `gemini-2.5-flash`, `gemini-flash-lite-latest`, `gemini-flash-latest`, then the key's other Flash models) |

```bash
python -m kitwise evaluate --file examples/messy.txt --parser gemini
```

With no key, `--parser gemini` returns the rules verdict without contacting the network. Gemini is the only LLM reader; an earlier version also offered Anthropic, OpenAI and a local Ollama model.

**How well each reader does.** `python scripts/compare_readers.py` scores the rules parser on 80 unusual listings with known answers (`tests/fixtures/reader_cases.json`); add `--llm gemini` to score Gemini alone and Gemini merged with the rules (`--cached-only` rescores saved answers without new calls). Each detail (body, lens, battery, charger, memory card) is correct, asked (UNKNOWN or a question for the seller), missed, or wrong.

On 2026-11-25, Gemini answered 49 of the listings (all 30 of set A and 19 of set B) before the free quota ran out: 19 by `gemini-2.5-flash`, then 30 by `gemini-flash-lite-latest`.

| Reader, 49 listings (152 details) | Correct | Asked | Missed | Wrong |
| --- | --- | --- | --- | --- |
| Rules parser | 112 | 32 | 7 | 1 |
| Gemini alone | 131 | 21 | 0 | 0 |
| Gemini + rules (what KITWISE uses) | 130 | 22 | 0 | 0 |

In that run, the merge sent one extra question to the seller when the two readers disagreed about a charger. Most remaining questions came from short lens names that match multiple products. Set C was outside that Gemini run. The current rules parser scores as follows across the repository's 80 fixtures:

| Reader set | Correct | Asked | Missed | Wrong |
| --- | --- | --- | --- | --- |
| A | 70 | 17 | 4 | 0 |
| B | 75 | 18 | 3 | 0 |
| C | 58 | 8 | 2 | 0 |

**Free quota.** Google limits free requests per model per day. In the run above, `gemini-2.5-flash` refused after roughly two dozen requests, and KITWISE moved on to the next Flash model by itself. When every model is out of quota, KITWISE reads with the rules alone and the listing says so. A demo or a day of normal use fits easily in the free tier.

## PC parts

KITWISE also checks used PC parts: processor, motherboard, RAM, graphics card, drive, CPU cooler, case and power supply. It is the same model with a second graph. The rules parser reads the listings and resolves each mention against the graph's aliases. Every verdict, missing part, cheapest fix and question comes from the Cypher in `kitwise/pc/queries.py`, run against `data/pc.rl`.

```bash
export DO_NOT_TRACK=1
python -m kitwise pc evaluate --kit pc-c
python -m kitwise pc evaluate --listing "Ryzen 7 7800X3D + MSI MAG B550 Tomahawk, \$400"
python -m kitwise serve            # then open http://127.0.0.1:8765/pc
```

For each motherboard, the graph checks seven requirements:

| Check | What the graph follows |
| --- | --- |
| Processor | Processor and board share a socket. The board's chipset supports the processor's generation, or needs a BIOS update for it. |
| RAM | The RAM type matches the board (DDR4 or DDR5, desktop or laptop). There are no more sticks than slots. |
| Graphics | A graphics card, or a processor with built-in graphics. |
| Storage | A drive with a port the board has. |
| Cooling | The cooler mounts on the socket. Older boxes need a separate Intel mounting kit. |
| Case | The board size, card length, cooler height, radiator size and power supply size fit the case. |
| Power | The supply gives at least the graphics card's recommended system power. |

Fixes build on each other. A case fix takes the graphics card fix, and a power fix uses the size the new case takes. A graphics card fix comes from the processor's era: the cheapest card whose chip is at most a year older than the processor's generation (an RTX 2060 for a Ryzen 5000, not a GTX 1070). An older card is suggested only when no card of that era fits the case and the power supply.

What KITWISE asks the seller instead of guessing:
- The BIOS version, when a chipset launched before the processor did (a Ryzen 5000 on B550, a Core 14th gen on Z790). "BIOS updated" in the listing settles it, and so does a board that shipped ready, such as MSI's B450 MAX boards for Ryzen 3000. A chipset that never runs a generation is a "won't work", not a question: no Ryzen 2000 on B550 or A520, and no Intel 11th gen on B460 or H410.
- Whether the Intel mounting kit is in the cooler's box.
- The card model or length, when a listing names only the chip. "RTX 3080" covers partner cards up to 10 cm apart in length.
- Which version it is, when one name covers two products. Examples: the MSI PRO B760M-A WIFI in DDR4 and DDR5, and the NZXT H5 Flow 2022 and 2024. The report shows what each version would do, and you can select the one the seller confirms.
- Variants, models and RAM the catalog does not know: "RTX 3080 Ti", "RX 7900 GRE", "16GB RAM" with no DDR type, "Lian Li O11 Dynamic EVO". A part a listing names twice ("B650" in the title, "B650-E" below) is asked about once, and a chipset in the title is not asked about when the description names the board. A board the seller names exactly but the catalog lacks ("Gigabyte B650 Eagle AX") is quoted whole, and the question asks for its memory type and size instead of a model name the seller already gave; a chipset alone ("B550", "ASUS B650") still asks which board it is.
- The full parts list of a complete PC. A listing that says so ("gaming PC", "custom PC", "full build"), or that sells a processor, a graphics card and another part together ("7800X3D | RTX 4070 Super | 32GB DDR5 | 1TB SSD"), most likely includes a case and a power supply it does not name. KITWISE asks about those parts instead of telling you to buy them. A combo or bundle, a "[H]" swap post, a listing with a price per part, or "pulled from my gaming PC" is not a complete PC. A part the listing excludes ("no GPU") is still a fix.

The parser also reads "[H] … [W] …" swap posts (the wanted half is not for sale). It reads "GPU: none" and "❌ RAM" as left out, "stock cooler" as the cooler that processor ships with, and "bent pins", "artifacting" or "doesn't post" as a fault to confirm.

| Demo build | Verdict |
| --- | --- |
| `pc-a` AM4 gaming build | `READY` |
| `pc-b` AM5 chip on an AM4 board | `NEEDS_PARTS`: the 7800X3D and the DDR5 do not fit the B550 board |
| `pc-c` Small case, big parts | `NEEDS_PARTS`: a 358 mm RTX 4090, a 360 mm radiator and an ATX supply do not fit an NR200P |
| `pc-d` Ask the seller | `UNKNOWN`: BIOS version, cooler mounting kit, card length |
| `pc-e` Which version of the board? | `UNKNOWN`, then `READY` when the seller confirms the DDR4 version |
| `pc-f` No motherboard yet | `NO_BODY`, with the cheapest boards that fit every listed part |

In the browser, `/pc#kit=pc-e` opens a build directly.

## Tests

From the repo root, with the virtual environment activated:

```bash
export DO_NOT_TRACK=1
python -m unittest discover -s tests -v
python scripts/check_readme.py
python scripts/pc_catalog_source.py --check
python scripts/camera_prices.py --check
bash scripts/smoke_fresh_clone.sh
python scripts/compare_readers.py
```

`scripts/check_readme.py` prints `README OK` when this file has the required opening and a See the graph section. `scripts/smoke_fresh_clone.sh` clones this checkout into a temp directory, installs `requirements.txt` in a new virtual environment, runs the tests, builds a temporary store, and checks that its content fingerprint equals `python -m kitwise stats` on the committed `data/kitwise.rl`. It deletes the temp directory when it finishes.

The PC parts side has 111 tests. Three groups check the whole catalog, not examples:

- **Recognition** (`tests/test_pc_recognition.py`): each of the 1,288 aliases of the 343 parts is read alone, in capitals inside a sentence, after its brand, with hyphens, and in a "GPU: ..." line. Then 400 seeded random listings of 2 to 6 parts must find every part and add none.
- **Oracle** (`tests/test_pc_oracle.py`): each rule is written a second time in plain Python from the catalog JSON. About 14,000 part pairs are checked against the Cypher, and the two must agree. The pairs are every processor on every board, every RAM kit, cooler, drive and case on every board, and every card, cooler and supply in every case. The cheapest fix for every bare board is checked too.
- **Recommendations** (`tests/test_pc_recommendations.py`): every board plus its fixes must be `READY`, and every board suggested for a processor must take it. Of 300 random compatible builds, every one must be `READY`, and so must 200 more written as priced listings. Across 300 random builds, the "won't work" list must match the oracle, and buying the fixes must leave nothing missing.

**Prices** (`tests/test_prices.py`): every one of the 653 products (310 camera, 343 PC) has a valid range, with the low end below the typical price and the typical price below the high end, and no range wider than a buyer can use. The tests check that both stores hold the same ranges as the catalogs, and that each report's fixes, totals and headline add those ranges up.

**Real listings** (`tests/test_real_listings.py`): 30 real used listings from 2026 (18 PC builds from Jawa.gg, 12 camera kits from GearFocus, Fred Miranda, Swappa, Adorama and B&H), each with its source URL in [the fixture](tests/fixtures/real_listings_2026.json). Every answer was checked by hand. Real single-item asking prices land within 30% of the catalog ranges. A second set of 25 real listings ([holdout](tests/fixtures/real_listings_holdout_2026.json)), collected after the rules were set, checks them on text they were not built from.

The [public listing sample](tests/fixtures/public_listing_titles.json) contains 24 used-gear titles across Sony E, Canon RF, Nikon Z, and Fujifilm X. The rules parser matches all 16 catalog models and leaves all 8 out-of-catalog models unresolved. The sample tests product names and variants. It does not measure accessory extraction or overall marketplace coverage.

## Limitations

- Most battery checks use the family. On the EOS R5 Mark II and R6 Mark III, KITWISE checks the model. LP-E6P has full support, LP-E6N and LP-E6NH have limited support, and the original LP-E6 is incompatible. [R5 Mark II manual](https://cam.start.canon/en/C017/manual/html/UG-00_Before_0080.html), [R6 Mark III manual](https://cam.start.canon/en/C022/manual/html/UG-11_Reference_0090.html).
- Catalog prices are used-price ranges from US listings, collected on 29 November 2026 ([sources](docs/price-sources.md)). Asking prices are the listings live that day, and PC sold prices cover the 30 or 90 days before it, back to 31 August 2026. Used Camera Hub, the camera source, does not publish the period behind its prices. Every report repeats this in its `prices` field. They are not live: 240 of 310 camera products and 230 of 343 PC parts use market data, and the rest are marked as estimates. For pasted listings, KITWISE extracts the USD asking price and skips separate shipping charges, deposits and previous prices. If it cannot identify one sale price, it leaves the listing unpriced and marks the total as partial.
- An accessory listing such as “cage for Canon EOS R6” contributes no camera body. When a seller says the camera will not power on, the report asks for a working test.
- Generic cards (`generic: true`) mean "a card of this format, model unknown". They have no speed rating, so a 4K body flags them `speed_unknown`.
- USB charging is unknown on purpose where the maker does not clearly document it: the Canon EOS RP, EOS R10, EOS R3 and EOS R1, and the Fujifilm X-H1. Charging stays UNKNOWN unless a charger is in the kit. The Canon EOS R100 cannot charge over USB.
- 4K card speed is the minimum for each body's standard 4K recording (U3/V30 for every 4K body here). Higher-bitrate modes can need V60 or V90. The a6000 and a7 II record no 4K. The Nikon Z6, Z7 and Z9 and the Canon EOS R1 take no SD cards, so they have no SD speed requirement. The Nikon Zf's second slot is microSD, which the catalog does not model.
- The rules parser reads "no charger", "w/o battery", "charger and battery not included", and lists that start with "Not included:". It also reads "Charger? nah" and "everything but the charger" as exclusions. A plain "no" applies to the next item, so in "no charger, battery" the battery counts as included. Phrases such as "battery charges over USB" and "dual SD card slots" describe the camera. When an accessory is unclear, as in "I lost the charger", the report asks the seller.
- A lens named only by its spec is read by the camera sold with it. "Nikon Z6 II with 24-70mm f/4 lens" becomes the Nikon Z 24-70mm f/4 S, because it is the only catalog lens with that focal length and aperture that mounts on a Z6 II; the report says "Read … as …" so you can check it. Several such lenses become a "which version?" question. A focal length alone ("Z5 with 24-50mm lens") is never read as a product, but when one catalog lens fits, the question names it for the seller to confirm. Cameras listed after "for" ("lens for Nikon Z5, Z6, Z7") are what the item fits, not cameras for sale. A range written with a space or a typographic dash ("kit w 24 50mm", "24–50mm", "24 - 50 mm") reads as "24-50mm"; a count ("2 50mm lenses"), a price or a list of primes ("35 50 85mm") does not.
- The rules parser accepts common model spellings such as "R6 mk2" and "x-t 3". A bare number after a model name ("Z6 2") or an unmatched model code ("G9 II") stays UNKNOWN. The EOS R5 C stays UNKNOWN in both reading modes. Gemini can help with other languages and unusual wording. Each listing's Includes and Excluded lines show what KITWISE read.
- The Sigma 30mm f/1.4 is sold in Sony E and Fujifilm X mounts, and the Tamron 28-75mm G2 in Sony E and Nikon Z. A mount hint in the same phrase picks one. A hint in another clause leaves the name ambiguous, and the answer is UNKNOWN.
- The catalog is curated: 107 bodies (72 mirrorless Sony E, Canon RF, Nikon Z and Fujifilm X bodies covering the current generations from 2018 to the Sony a7R VI of May 2026, 5 Canon EOS M bodies, and 30 popular Canon EF/EF-S and Nikon F DSLRs) and 141 lenses, plus the adapters, batteries, chargers, and cards that go with them. Older DSLRs (the original 5D and 7D, the D800 and D7100), most Nikon E-type lenses, Fujifilm GFX, cinema-only bodies such as the Nikon ZR, flashes, grips, and filters are not covered. Anything outside the catalog is UNKNOWN, with an ask-the-seller line and the closest catalog products.
- The PC catalog is curated: 343 parts from 30 brands. That is 73 processors (Ryzen 2000 to 9000 on AM4 and AM5; Intel 10th to 14th gen and Core Ultra on LGA1200, LGA1700 and LGA1851) and 65 motherboards. It has 91 graphics cards: one per chip whose card model is not stated (GTX 10 to RTX 50, RX 6000 to 9000, Arc), plus Founders Edition, AMD reference and popular partner cards. The rest are 19 RAM kits, 20 drives, 26 coolers, 18 cases and 31 power supplies. BIOS support is set per chipset, so a board made after a processor launched can still be asked about. Some ATX cases take an SFX supply with a bracket. The catalog does not model that, so it never suggests it. Older sockets (LGA1200, AM3), laptops, and case or GPU sag accessories are not covered. The parser reads one item per named part: "2x Vengeance LPX 16GB" counts as one kit, and a second, unnamed drive in a clause that already names one ("870 EVO SSD and a 2TB hard drive") is not listed.
- No marketplace scraping, accounts, or logins. The app never writes the store.

## License

Apache License 2.0. See `LICENSE`.

The web UI's fonts are served from `web/fonts` so the page works offline: Newsreader (headings), IBM Plex Sans (text) and IBM Plex Mono (numbers and labels), each under the SIL Open Font License 1.1, with its license file beside it.

## Owner steps

These are for the repository owner. They are not done. Nothing in this repository makes the GitHub repo public, adds topics, records a video, or submits the project.

- Make the GitHub repository public.
- Add the GitHub topics `relate` and `relate-neo4j-hackathon`.
- Record the seller confirmation demo (about 1:45) and add the link under Demo. [Recording script](CODEX_SPEC.md#16-demo-video-script-about-145-the-owner-records-it)
- Submit the project on Devpost.

## For coding agents

Owners paste this into their own Codex configuration file, as described in the Codex MCP documentation. Codex never edits configuration outside the repo (`AGENTS.md`, "Stay inside the repo").

Claude Code reads `.mcp.json` from the repo root. It starts `relate serve` on `./data/kitwise.rl` with `--read-only` and `--mcp stdio`, and sets `DO_NOT_TRACK=1`. The server speaks stdio to the agent. It does not bind a public host.

```toml
[mcp_servers.kitwise-graph]
command = "relate"
args = ["serve", "--database", "/ABSOLUTE/PATH/TO/repo/data/kitwise.rl", "--read-only", "--mcp", "stdio"]
env = { DO_NOT_TRACK = "1" }
```

**Verified behavior.** In read-only mode the server exposes two tools:
- `read_cypher`, with arguments `{"statement": str, "parameters": object}`;
- `get_schema`, with argument `{"sample_size": int}`.

Example questions:
- "Which adapters let Canon EF lenses work on mirrorless bodies?"
- "Which bodies can use a Nikon AF 50mm f/1.8D, and do they autofocus?"

### Neo4j Browser

Relate speaks Bolt, so Neo4j Browser can draw `data/kitwise.rl` with nothing uploaded. Relate 1.2.0 agrees to Bolt 5.4. Start the loopback server with `bash scripts/serve_bolt.sh`, then paste a query from `docs/browser-queries.cypher`. While it is running, `python scripts/check_bolt.py --port 7687` checks the handshake.

- Connect with the URL `bolt://localhost:7687`, user `relate`, password `kitwise-demo`.
- If the hosted Browser can't reach localhost in your web browser, use Neo4j Desktop's Browser instead.
- If a strict tool rejects the server, add `--bolt-identity Neo4j/5.26.0` to the `relate serve` line. That's a documented Relate flag. Tools then accept the server without it claiming full Neo4j feature parity.
- Without `--auth`, Relate generates a token and saves it as `<store>.auth-token`. The script always passes `--auth`, and `.gitignore` excludes `*.auth-token`.
- Never pass `--host 0.0.0.0`: `serve` has no TLS.
