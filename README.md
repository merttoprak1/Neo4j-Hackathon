# KITWISE

<h3 align="center"><a href="https://kitwiseapp.netlify.app">Try it live: kitwiseapp.netlify.app</a></h3>
<p align="center">Paste your own listings and get an answer. Nothing to install, no account.</p>

<p align="center">
  <a href="https://kitwiseapp.netlify.app"><img src="docs/kitwise-site.jpg" alt="The KITWISE website: Will these used parts work together?" width="100%"></a>
</p>

Check whether used camera gear or PC parts will work together before you buy. KITWISE shows what fits, what’s missing, the lowest-cost fix in its catalog, and what to ask the seller.

**[Try the camera demo](https://merttoprak1.github.io/Neo4j-Hackathon/#kit=kit-d)** · [Try the PC demo](https://merttoprak1.github.io/Neo4j-Hackathon/pc.html#kit=pc-e) · [Watch the walkthrough](https://youtu.be/Wz1324iPt4Y) · [Run locally](#setup-and-run)

## Use case

You find a used Fujifilm X-T3 and a Sigma 30mm lens. The lens listing leaves out the mount. KITWISE asks which version the seller has. The Fujifilm X version completes the kit. The Sony E version leaves you looking for another lens.

The same problem comes up when buying PC parts. A motherboard sold under one name can have DDR4 and DDR5 variants. KITWISE checks the variant and shows the graph path behind the result.

## How it uses Relate

- Mode: one embedded, read-only single file per catalog, `data/kitwise.rl` for cameras and `data/pc.rl` for PCs.
- Why this mode: the app, CLI, and MCP can inspect the same committed data. Both graphs come with the repository.
- What the graph models: camera mounts, adapters, sensor coverage, batteries, charging, and memory cards. The PC graph connects parts through sockets, chipsets, memory types, dimensions, and power requirements.

Cypher can follow an EF lens through an adapter to a Canon RF body, then use the catalog’s price ranges to find the lowest-cost fix. If a listing leaves out the version needed for a decision, the report can return `UNKNOWN` and ask the seller.

## Setup and run

The [online demo](https://merttoprak1.github.io/Neo4j-Hackathon/) includes 8 camera kits and 6 PC builds. To check your own listings without installing anything, use [kitwiseapp.netlify.app](https://kitwiseapp.netlify.app). It runs the same engine and graphs in your browser, so the text you paste stays on your device.

To run KITWISE locally, you need Python 3.9 or newer (64-bit on Windows).

```bash
python3 start.py
```

On Windows, run `py start.py`. The launcher installs the pinned `relate-db==1.2.0` dependency in `.venv` on first run and opens [KITWISE](http://127.0.0.1:8765). After installation, the default rules parser works offline without an API key.

<details>
<summary>Manual setup and CLI examples</summary>

Create and activate a virtual environment with `python3 -m venv .venv` and `source .venv/bin/activate`. On Windows PowerShell, use `py -m venv .venv` and `.venv\Scripts\Activate.ps1`.

```bash
python -m pip install -r requirements.txt
export DO_NOT_TRACK=1
python -m kitwise evaluate --kit kit-b
python -m kitwise pc evaluate --kit pc-c
python -m kitwise serve
```

In PowerShell, set telemetry opt-out with `$env:DO_NOT_TRACK = "1"`. Open [the camera checker](http://127.0.0.1:8765/#/check) or [the PC checker](http://127.0.0.1:8765/pc). The Relate CLI v1.2.0 is optional and is used for Bolt and MCP.

</details>

## Where the data lives

| Store | Contents | Source |
| --- | --- | --- |
| [`data/kitwise.rl`](data/kitwise.rl) | 310 camera products, 8 demo kits | [Camera catalog](data/seed/catalog.json) and [listings](data/seed/listings.json) |
| [`data/pc.rl`](data/pc.rl) | 343 PC parts, 6 demo builds | [PC catalog](data/seed/pc_catalog.json) and [listings](data/seed/pc_listings.json) |

Both stores are committed and open read-only in the app. GitHub Pages serves reports generated from these files at build time. See the [used-price sources](docs/price-sources.md) and [build instructions](CODEX_SPEC.md#14-phased-build-plan-and-verification-gates).

## Demo

1. Open the [Sigma lens demo](https://merttoprak1.github.io/Neo4j-Hackathon/#kit=kit-d). The result starts at `UNKNOWN`.
2. Under **Ask the seller**, select **Fujifilm X**. The kit becomes `READY` at **$810**. Use **Show graph path** on a check to see the relationships behind it.
3. Clear the confirmation and select **Sony E**. The kit needs a compatible lens, and the report flags the $210 listing as avoidable spend.

The [PC demo](https://merttoprak1.github.io/Neo4j-Hackathon/pc.html#kit=pc-e) shows the same flow for a motherboard sold in DDR4 and DDR5 versions.

![Graph view showing the Canon EF lens, adapter, and EOS R6 connection](docs/kitwise-graph.png)

## See the graph

Select **Show graph path** in a report to highlight the nodes and edges behind that check.

<details>
<summary>Camera graph model and the Canon EF adapter path</summary>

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

`Product` stands for every part label: Body, Lens, Adapter, Battery, Charger and MemoryCard. In kit-b, an EF lens fits the RF-mount EOS R6 only through an adapter, which is the cheapest fix:

```mermaid
flowchart LR
  R6["Canon EOS R6"] -- HAS_MOUNT --> RF(["Canon RF"])
  ADP["Canon Mount Adapter EF-EOS R<br/>cheapest fix, ~$75–105"] -- FITS_BODY_MOUNT --> RF
  ADP -- ACCEPTS_LENS_MOUNT --> EF(["Canon EF"])
  L50["Canon EF 50mm f/1.8 STM"] -- HAS_MOUNT --> EF
```

</details>

<details>
<summary>PC graph model and the AM5 chip on an AM4 board</summary>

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

`Product` stands for Cpu, Motherboard, Memory, Gpu, Psu, Case, Cooler and Storage. `SUPPORTS_GENERATION.bios_update` is true when the chipset launched before the processor generation, and `FITS_SOCKET.mounting_kit` is true when older cooler boxes lack the bracket for that socket. Sizes (card length, cooler height, radiator, wattage) are node properties that Cypher compares. In pc-b, an AM5 processor and DDR5 RAM are listed with an AM4, DDR4 board:

```mermaid
flowchart LR
  B550["MSI MAG B550 Tomahawk"] -- USES_SOCKET --> AM4(["AMD AM4"])
  X3D["AMD Ryzen 7 7800X3D<br/>won't work"] -- USES_SOCKET --> AM5(["AMD AM5"])
  R3600["AMD Ryzen 5 3600<br/>cheapest fix, ~$60–70"] -- USES_SOCKET --> AM4
  B550 -- USES_MEMORY --> DDR4(["DDR4"])
  TZ5["G.Skill Trident Z5 RGB 32GB DDR5<br/>won't work"] -- IS_MEMORY_TYPE --> DDR5(["DDR5"])
  VZ["TeamGroup T-Force Vulcan Z 16GB DDR4<br/>cheapest fix, ~$65–90"] -- IS_MEMORY_TYPE --> DDR4
```

</details>

<details>
<summary>Open the graph in Neo4j Browser</summary>

With Relate CLI v1.2.0 on your PATH, start the read-only Bolt server on localhost.

```bash
export DO_NOT_TRACK=1
bash scripts/serve_bolt.sh
```

In Neo4j Browser, connect to `bolt://localhost:7687` with username `relate` and password `kitwise-demo`. Try the [camera queries](docs/browser-queries.cypher). For the PC graph, run `bash scripts/serve_bolt.sh 7688 pc` and use the [PC queries](docs/pc-browser-queries.cypher).

The build spec also covers an [optional Neo4j export](CODEX_SPEC.md#124-optional-push-to-a-neo4j-sandbox-or-aura-the-owner-runs-it) and an [NVL snapshot](CODEX_SPEC.md#125-optional-an-nvl-snapshot-for-the-readme-the-owner-runs-it-python-311).

</details>

## Explore the graph yourself

```bash
export DO_NOT_TRACK=1
python -m kitwise stats
python -m kitwise query "MATCH (b:Body) RETURN b.name AS body ORDER BY body"
python -m kitwise pc stats
```

For agent access, [the MCP configuration](.mcp.json) opens the camera store read-only and exposes Cypher reads and schema inspection.

## How KITWISE decides

Listing readers extract candidate parts. Cypher evaluates compatibility, missing parts, and fixes using the catalog. Python applies the verdict order below and renders the report. An unresolved part can lead to a seller question.

| Situation | Verdict |
| --- | --- |
| No resolved body or motherboard, and a candidate is ambiguous | `UNKNOWN` |
| No resolved body or motherboard, and no ambiguous candidate | `NO_BODY` |
| A required part is missing or incompatible | `NEEDS_PARTS` |
| A requirement is still uncertain | `UNKNOWN` |
| All essential checks pass | `READY` |

## Reading listings with Gemini (optional)

The default reader uses offline rules. To try Google Gemini locally, copy [`kitwise.env.example`](kitwise.env.example) to `kitwise.env`, set `GEMINI_API_KEY`, and restart the app. The default model is `gemini-2.5-flash`. Set `KITWISE_GEMINI_MODEL` to change the model order.

Gemini reads the listing text and returns candidate mentions. KITWISE checks that the mentions occur in the listing, resolves them against the graph, and merges them with the rules output. If Gemini fails, the rules reader still runs. When Gemini is enabled, listing text is sent to Google. Keep the key file local.

## Tests

```bash
export DO_NOT_TRACK=1
python -m unittest discover -s tests -v
python scripts/check_readme.py
```

The tests cover parser output, graph verdicts and costs, and recommendations. The [real-listing fixtures](tests/fixtures/real_listings_2026.json) and [holdout fixtures](tests/fixtures/real_listings_holdout_2026.json) include camera and PC examples. For a fresh-clone check, run `bash scripts/smoke_fresh_clone.sh`.

## Limitations

- KITWISE checks a curated catalog. Missing model numbers, BIOS versions, and accessory details may need seller confirmation.
- Prices are estimated ranges from [US used-market sources](docs/price-sources.md): 240 of 310 camera products and 230 of 343 PC parts use market data, and the rest are marked as estimates. The app can show a partial total when it cannot read a listing price.
- The GitHub Pages demo uses prepared kits. Check new listings at [kitwiseapp.netlify.app](https://kitwiseapp.netlify.app) or locally.

## License

[Apache License 2.0](LICENSE). The bundled fonts use SIL Open Font License 1.1.

## For coding agents

<details>
<summary>MCP configuration, tools and the Bolt login</summary>

Claude Code reads [`.mcp.json`](.mcp.json) from the repo root. It starts `relate serve` on `./data/kitwise.rl` with `--read-only` and `--mcp stdio`, and sets `DO_NOT_TRACK=1`. The server speaks stdio to the agent and binds no public host. For Codex, add the same server to your own Codex configuration:

```toml
[mcp_servers.kitwise-graph]
command = "relate"
args = ["serve", "--database", "/ABSOLUTE/PATH/TO/repo/data/kitwise.rl", "--read-only", "--mcp", "stdio"]
env = { DO_NOT_TRACK = "1" }
```

In read-only mode the server exposes two tools: `read_cypher` (`{"statement": str, "parameters": object}`) and `get_schema` (`{"sample_size": int}`). The agent reads the graph; it does not decide compatibility.

For Neo4j Browser, start `bash scripts/serve_bolt.sh` and connect to `bolt://localhost:7687` as `relate` / `kitwise-demo`. Never pass `--host 0.0.0.0`: `serve` has no TLS.

</details>
