# KITWISE
Paste used-camera listings. KITWISE tells you, from a graph and not a guess, whether the parts form a working kit, what's missing, the cheapest fix, and what to ask the seller.

## Use case

A hobbyist is building one camera kit from several used listings (eBay, Facebook Marketplace, a local classified). The usual misses are a lens for the wrong mount, an adapter that drops autofocus, a battery from the wrong family, a body that cannot charge over USB sold without a charger, an SD card bundled with a camera that only takes XQD, or a "fast enough" card that is too slow for 4K. Listings are short: "A7III w/ 2 batts + chrgr, $1.1k obo", or a lens named only by its zoom range.

KITWISE answers from typed relationships. It checks, for each body, a lens (including a multi-hop adapter path and sensor coverage), a battery, charging, and a memory card (including whether an SD card meets that body's standard 4K speed). When a mention does not resolve to exactly one catalog product, that mention stays unresolved and the report says what to ask the seller. Once a body is known, a missing part makes the kit NEEDS PARTS even if another mention is still unresolved.

## How it uses Relate

- Mode: single file (`data/kitwise.rl`)
- Why this mode: one file a judge can clone and open with `relate --read-only`; the same artifact for the app, the CLI, and MCP; the app opens it read-only.
- What the graph models: product labels Body, Lens, Adapter, Battery, Charger, and MemoryCard, plus Mount, SensorFormat, BatteryStandard, CardFormat, SpeedClass, Alias, Listing, and Kit. Fit is a path: a body and a lens share a mount, or an adapter sits between them (`FITS_BODY_MOUNT` / `ACCEPTS_LENS_MOUNT`) and the lens image circle covers the sensor. Battery family, charger, card format, and 4K speed class are relationships too. UNKNOWN is a first-class answer, not a guess.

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
python -m kitwise serve
```

The web UI and API listen on http://127.0.0.1:8765. The store is already committed, so a first verdict does not need a rebuild. Stop `python -m kitwise serve` before rebuilding. Only `python scripts/build_graph.py --force` writes `data/kitwise.rl`.

`DO_NOT_TRACK=1` matters once the relate CLI is on `PATH`. Without it, the CLI sends anonymous usage data.

The relate CLI is optional. `python -m kitwise` and the tests do not need it. Neo4j Browser does (`bash scripts/serve_bolt.sh`). Install Relate CLI **v1.2.0**. The official `install.sh` installs the latest release, which this repo does not target. `relate --version` should print `Relate v1.2.0`. Without the CLI, `python -m kitwise query "CYPHER"` prints the same `{columns, rows}` envelope as `relate --database ./data/kitwise.rl --read-only --mode envelope`.

## Where the data lives

`data/kitwise.rl`: the committed single-file Relate store (1,204 nodes, 1,851 relationships), built by `python scripts/build_graph.py --force` from `data/seed/catalog.json` and `data/seed/listings.json`.

The file is the catalog (219 products), 914 aliases, 14 demo listings, and 8 demo kits. Prices in the catalog are illustrative. Rebuilding changes the file bytes even when the content is the same. Compare `python -m kitwise stats` fingerprints, not a hash of the file. Do not commit a scratch store or `neo4j.env`.

## Demo

The demo video is not recorded yet. Recording it, and submitting the project, are owner steps listed under Owner steps. There is no graph screenshot in the repo.

Until that video exists, this is a first verdict, offline:

```bash
export DO_NOT_TRACK=1
python -m kitwise evaluate --kit kit-b
```

Kit-b is a Canon EOS R6 with a Canon EF 50mm f/1.8 STM. The verdict is `NEEDS_PARTS`. The lens needs the Canon Mount Adapter EF-EOS R, the cheapest fix at about $90, and the body still needs a memory card. The same path is the second diagram in See the graph.

A kit that is already complete:

```bash
python -m kitwise evaluate --file examples/listings.txt
```

That file evaluates to `READY`. In the browser, the site opens on its home page. Choose Check a kit to see kit-b, which is NEEDS PARTS, or choose Paste listings, then Try an example, to see this file's READY verdict and its graph path.

## See the graph

Two diagrams of the same model the verdict uses. GitHub renders them. The web UI loads nothing from a CDN.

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

```mermaid
flowchart LR
  R6["Canon EOS R6"] -- HAS_MOUNT --> RF(["Canon RF"])
  ADP["Canon Mount Adapter EF-EOS R<br/>cheapest fix, about $90"] -- FITS_BODY_MOUNT --> RF
  ADP -- ACCEPTS_LENS_MOUNT --> EF(["Canon EF"])
  L50["Canon EF 50mm f/1.8 STM"] -- HAS_MOUNT --> EF
```

### In the app

`python -m kitwise serve` opens http://127.0.0.1:8765. After you evaluate a kit or paste listings, the page draws the nodes and edges for that answer. Picking a requirement highlights the path that decided it.

### Neo4j Browser

Relate speaks Bolt, so Neo4j Browser can draw `data/kitwise.rl` with nothing uploaded. Relate 1.2.0 agrees to Bolt 5.4. This needs the relate CLI on `PATH`. From the repo root:

```bash
export DO_NOT_TRACK=1
bash scripts/serve_bolt.sh
```

The script listens on `127.0.0.1` only. Paste a query from `docs/browser-queries.cypher`. While it is running, `python scripts/check_bolt.py --port 7687` checks the handshake.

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

The graph decides. An LLM, if you turn one on, only extracts mentions from listing text. Every compatibility verdict, missing part, cheapest fix, cost, and UNKNOWN comes from the Cypher in `kitwise/queries.py`. Python builds the parameters, applies the precedence below, and fills fixed sentences. A mention that does not resolve to exactly one catalog product stays UNKNOWN, with an ask-the-seller line.

Checked in this order:

| Situation | Verdict |
| --- | --- |
| No resolved body, and a body mention did not resolve | `UNKNOWN` |
| No resolved body, and no unresolved body mention | `NO_BODY` |
| A body resolved, and any requirement is `MISSING` | `NEEDS_PARTS` |
| A body resolved, and a requirement is `UNKNOWN` or a body mention is still unresolved | `UNKNOWN` |
| Otherwise | `READY` |

`MISSING` wins over `UNKNOWN` once a body is known. A `WARN` does not block `READY`: USB charging with no charger, or an SD card that works for photos but is slow for 4K. Requirements are lens, battery, charging, and memory card. The cheapest fix is the lowest catalog price that closes a `MISSING` requirement, not a live marketplace quote.

## Reading listings with Gemini (optional)

Without a key, KITWISE reads listings with its offline rules parser. With a free Gemini API key, it also reads them with Google Gemini, which understands odd wording ("charger? nah"), spelled-out names ("Zed 6 mark two") and other languages. The graph still decides everything:

- Gemini only lists the items a listing mentions, with whether each is included. It never judges compatibility, prices or missing parts.
- An item counts only if its words are in the listing, so the model can't invent a product. Its standard product name is accepted only if it is a catalog name in full; "Canon EOS R5 C" does not become the EOS R5.
- The rules parser runs too, and the two readings are merged. Gemini can add what the rules missed but can't remove what they found. When the readings disagree, the report asks the seller.
- A missing key, a used-up free quota, a timeout or a bad answer falls back to the rules parser, and the listing records that fallback.

**Turn it on in three steps:**

1. Get a free key at [Google AI Studio](https://aistudio.google.com/apikey).
2. Copy `kitwise.env.example` to `kitwise.env` and put the key after `GEMINI_API_KEY=`. `kitwise.env` is gitignored; never commit it.
3. Start KITWISE with `python3 start.py` (or `py start.py` on Windows). It prints "Gemini key found", and the page's Reading mode shows **Gemini + rules (recommended)**.

The listing text then goes to Google. On Gemini's free tier, Google may use it to improve its products; the page says so whenever Gemini is selected. KITWISE tries the fast `gemini-2.5-flash` first. When a model is busy, out of free quota or slow, it moves on to the next Flash model your key can use, and after 45 seconds without an answer it falls back to the rules. `KITWISE_GEMINI_MODEL` (comma-separated) sets your own order.

Other providers work the same way:

| Variable | Role |
| --- | --- |
| `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) | turns on Gemini |
| `KITWISE_GEMINI_MODEL` | optional; models to try first, comma-separated (default `gemini-2.5-flash`, `gemini-flash-lite-latest`, `gemini-flash-latest`, then the key's other Flash models) |
| `ANTHROPIC_API_KEY` | required for Anthropic |
| `KITWISE_ANTHROPIC_MODEL` | optional; default `claude-opus-5-5` |
| `OPENAI_API_KEY` | required for OpenAI |
| `KITWISE_OPENAI_MODEL` | required for OpenAI; there is no default |
| `KITWISE_OLLAMA_MODEL` | required for Ollama; there is no default model |
| `KITWISE_OLLAMA_URL` | optional origin; default `http://127.0.0.1:11434`. Only `http` or `https` on `localhost`, `127.0.0.1`, or `::1` |

```bash
python -m kitwise evaluate --file examples/messy.txt --parser gemini
python -m kitwise evaluate --file examples/listings.txt --parser ollama
```

With no key, `--parser gemini` returns the rules verdict without contacting the network. Ollama listing text stays on this machine.

**How well each reader does.** `python scripts/compare_readers.py` scores the rules parser on 80 unusual listings with known answers (`tests/fixtures/reader_cases.json`); add `--llm gemini` to score Gemini alone and Gemini merged with the rules (`--cached-only` rescores saved answers without new calls). Each detail (body, lens, battery, charger, memory card) is correct, asked (UNKNOWN or a question for the seller), missed, or wrong.

On 2026-11-25, Gemini answered 49 of the listings (all 30 of set A and 19 of set B) before the free quota ran out: 19 by `gemini-2.5-flash`, then 30 by `gemini-flash-lite-latest`.

| Reader, 49 listings (152 details) | Correct | Asked | Missed | Wrong |
| --- | --- | --- | --- | --- |
| Rules parser | 112 | 32 | 7 | 1 |
| Gemini alone | 131 | 21 | 0 | 0 |
| Gemini + rules (what KITWISE uses) | 130 | 22 | 0 | 0 |

The merge gives up one detail to caution: in "Battery yes. Charger? no", the rules read the charger as included and Gemini didn't, so KITWISE asks the seller. Most remaining questions are short lens names such as "18-45" or "24-70 GM2" that fit more than one catalog lens; the report then suggests the ones that fit the body. Set C, written after the rules were final, was not reached that day. With the rules parser alone it scores:

| Reader, set C (68 details) | Correct | Asked | Missed | Wrong |
| --- | --- | --- | --- | --- |
| Rules parser | 50 | 12 | 3 | 3 |

**Free quota.** Google limits free requests per model per day. In the run above, `gemini-2.5-flash` refused after roughly two dozen requests, and KITWISE moved on to the next Flash model by itself. When every model is out of quota, KITWISE reads with the rules alone and the listing says so. A demo or a day of normal use fits easily in the free tier.

## Tests

From the repo root, with the virtual environment activated:

```bash
export DO_NOT_TRACK=1
python -m unittest discover -s tests -v
python scripts/check_readme.py
bash scripts/smoke_fresh_clone.sh
python scripts/compare_readers.py
```

`scripts/check_readme.py` prints `README OK` when this file has the required opening and a See the graph section. `scripts/smoke_fresh_clone.sh` clones this checkout into a temp directory, installs `requirements.txt` in a new virtual environment, runs the tests, builds a temporary store, and checks that its content fingerprint equals `python -m kitwise stats` on the committed `data/kitwise.rl`. It deletes the temp directory when it finishes.

## Limitations

- Batteries are modeled per family (for example LP-E6 / LP-E6N / LP-E6NH), because the members fit the listed bodies. USB charging is recorded per body. Some bodies charge in camera only with the newest family member.
- `used_price_usd` values are illustrative estimates for the demo, not market data.
- Generic cards (`generic: true`) mean "a card of this format, model unknown". They have no speed rating, so a 4K body flags them `speed_unknown`.
- USB charging is unknown on purpose where the maker does not clearly document it: the Canon EOS RP, EOS R10, EOS R3 and EOS R1, and the Fujifilm X-H1. Charging stays UNKNOWN unless a charger is in the kit. The Canon EOS R100 cannot charge over USB.
- The Canon EOS R5 Mark II and R6 Mark III ship with the LP-E6P and are modeled on the LP-E6 family. Canon rates the older LP-E6N and LP-E6NH as working with limits on them, and the R5 Mark II does not accept the original LP-E6.
- 4K card speed is the minimum for each body's standard 4K recording (U3/V30 for every 4K body here). Higher-bitrate modes can need V60 or V90. The a6000 and a7 II record no 4K. The Nikon Z6, Z7 and Z9 and the Canon EOS R1 take no SD cards, so they have no SD speed requirement. The Nikon Zf's second slot is microSD, which the catalog does not model.
- The rules parser reads "not included" wording: "no charger", "w/o battery", "NOT included: charger, battery", "charger and battery not included", and a "Not included:" line followed by a list. A plain "no" covers only the next item, so in "no charger, battery" the battery counts as included. Words that only describe the camera, such as "battery charges over USB", "battery grip" or "dual SD card slots", are not counted as items. When an unusual phrasing puts a doubt word next to an accessory ("I lost the charger", "everything except the charger"), the accessory is not counted and the report asks the seller about it. Question-and-answer lines ("Charger? nah") and "everything but the charger" can still be read as included. Common model spellings are accepted ("R6 mk2", "a7 lll", "eos-r6", "x-t 3"); a bare number after a model name ("Z6 2") stays UNKNOWN, and an unmatched model code ("R8", "G9 II") is reported as UNKNOWN instead of "no camera body". A close variant outside the catalog can be read as its base model (the EOS R5 C as the EOS R5). These are limits of the offline rules parser, which reads English only. With a Gemini key, odd wording and other languages are read by Gemini and merged with the rules (see Reading listings with Gemini). The web app's Guide page lists these limits, and each listing's Includes and Excluded lines show what was read.
- The Sigma 30mm f/1.4 is sold in Sony E and Fujifilm X mounts, and the Tamron 28-75mm G2 in Sony E and Nikon Z. A mount hint in the same phrase picks one. A hint in another clause leaves the name ambiguous, and the answer is UNKNOWN.
- The catalog is curated: 72 mirrorless bodies (Sony E, Canon RF, Nikon Z, Fujifilm X, covering the current generations from 2018 to the Sony a7R VI of May 2026) and 104 lenses, plus the adapters, batteries, chargers, and cards that go with them. No DSLR bodies, Canon EF-M bodies, Fujifilm GFX, cinema-only bodies such as the Nikon ZR, flashes, grips, or filters. Anything outside the catalog is UNKNOWN, with an ask-the-seller line and the closest catalog products.
- No marketplace scraping, accounts, or logins. The app never writes the store.

## License

Apache License 2.0. See `LICENSE`.

## Owner steps

These are for the repository owner. They are not done. Nothing in this repository makes the GitHub repo public, adds topics, records a video, or submits the project.

- Make the GitHub repository public.
- Add the GitHub topics `relate` and `relate-neo4j-hackathon`.
- Record the demo video (about 1:55) and add the link under Demo.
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
