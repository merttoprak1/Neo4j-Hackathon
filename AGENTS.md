# AGENTS.md: KITWISE repository rules

KITWISE checks whether used camera parts bought from marketplace listings will work together. It reports what is missing, the cheapest way to complete the kit, and what it cannot know yet. It is an entry for the Relate by Neo4j Hackathon.

- **`CODEX_SPEC.md`** is the build plan: what to build, in which order, and how each phase is verified.
- **This file** is the rulebook: how to work in the repo. If the two disagree on a rule, this file wins. If they disagree on scope, the spec wins.

## Environment

- **Python 3.9 or newer.** Code must run on 3.9: put `from __future__ import annotations` at the top of every module, and avoid `match`, `zip(strict=...)`, `typing.TypeAlias` and other 3.10+ features.
- **Runtime dependency:** only `relate-db==1.2.0` (import name `relate`). Everything else comes from the standard library. The LLM calls use `urllib`, not an SDK.
- **Tests:** the standard library's `unittest`. Do not add pytest or any other package.
- **relate CLI 1.2.0:** used for the inspection gates. The repo owner installs it with the pinned, signature-checked setup in `CODEX_SPEC.md` §19. **Do not download or install it yourself.** Check it with:
  ```bash
  relate --version                 # expect: Relate v1.2.0
  ```
  If `relate` is not on `PATH`, replace every `relate --database ... --read-only --mode envelope "<Q>"` gate with `python -m kitwise query "<Q>"`, which prints the same `{columns, rows}` shape.
- **Telemetry:** run every gate with `DO_NOT_TRACK=1` set. Without it, the relate CLI sends anonymous usage data.

## RelateDB rules and commands

- **Database path:** `./data/kitwise.rl` is a single-file Relate store committed to git. Only `python scripts/build_graph.py --force` writes it.
- **PC parts store:** `./data/pc.rl` is the second committed store. Only `python scripts/build_pc_graph.py --force` writes it. Its Cypher lives in `kitwise/pc/queries.py`, and the same rule applies: the graph decides.
- **Version checks:**
  - `relate --version`
  - `python -c "import relate; print(relate.__version__)"` should print `1.2.0`.
- **Read-only inspection:** always pass `--read-only --mode envelope`. Rows come back as objects keyed by column name:
  ```bash
  relate --database ./data/kitwise.rl --read-only --mode envelope \
    "MATCH (n) UNWIND labels(n) AS label RETURN label, count(*) AS nodes ORDER BY label"
  ```
  Products carry two labels (for example `:Product:Body`), so count with `UNWIND labels(n)`, never `labels(n)[0]`.
- **Parameterized queries:** never interpolate user text into Cypher. Always bind `$param` values.
  - CLI: `--param 'ids=["canon-eos-r6","nikon-z6"]'`. Values are JSON; a bare word is a string.
  - Python: `conn.execute(query, {"ids": [...]})`.
- **Exit codes (relate CLI):**

  | Code | Meaning |
  |---|---|
  | 0 | success |
  | 1 | runtime error |
  | 2 | usage error |
  | 5 | write conflict or locked store |
  | 6 | rejected statement: syntax, semantic or type error, including a write on a read-only store |
  | 7 | timeout |
- **Single writer:** a `.rl` file accepts one writing process. Readers can share it with each other, but not with a writer.
  - The app and every gate open the store read-only.
  - Stop `python -m kitwise serve` before rebuilding.
- **Thread affinity:** a relate connection may only be used on the thread that opened it.
  - The web server is `http.server.HTTPServer`, never `ThreadingHTTPServer`.
  - Never share a `Store` across threads.
- **Rebuilds:** the `.rl` bytes change on every rebuild even when the content is identical.
  - Rebuild only when `data/seed/*`, the parser or the build script changed.
  - Verify a rebuild with the content fingerprint (`python -m kitwise stats`), not the file hash.
- **Never commit:** `data/.building-*.rl`, scratch stores, `.relate/` or `.cypherlite/` folders, `*.auth-token` files, `neo4j.env`, or `kitwise.env` (API keys). Never print, log or paste an API key.
- **Neo4j tools:**
  - `scripts/serve_bolt.sh` serves the store read-only over Bolt on `127.0.0.1` with the fixed demo login `relate` / `kitwise-demo`, so Neo4j Browser can draw it.
  - Never bind another host, and never put real credentials in any file.
  - `scripts/push_to_neo4j.sh` and `scripts/render_graph_snapshot.py` are **owner-run**. Write them and check their syntax, but never run a real push, and never install `neo4j-viz` (spec §12.4–§12.5).

## Core rule: the graph decides, never the LLM

1. **LLMs only extract.** An LLM may turn listing text into candidate mentions (JSON) and nothing else. Never ask an LLM about compatibility, prices or missing parts. LLM output must always go through grounding (its words must be in the listing) and alias resolution against the graph, and it is merged with the rules parser so it can add findings but never remove them (spec §7.4).
2. **Cypher decides.** Every compatibility verdict, missing part, cheapest fix, cost and `UNKNOWN` comes from the Cypher in `kitwise/queries.py`, run against `./data/kitwise.rl`. Python may only:
   - build query parameters,
   - apply the fixed verdict precedence (spec §8.4),
   - render the fixed sentence templates (spec §8.6).
3. **Never guess.** If a mention does not resolve to exactly one catalog product, the answer is `UNKNOWN` plus an "ask the seller" line.
4. **Works without keys.** With no network and no API keys, the app runs on the rules parser. With a Gemini key (from the environment or the gitignored `kitwise.env`), it reads listings with Gemini merged with the rules parser. Gemini is the only LLM reader. Any LLM failure falls back to the rules parser. This is the project's choice so judges can run it with no setup; the hackathon itself does not require offline use.

## Working agreement

- **Stay inside the repo:**
  - The only install you may run is `pip install -r requirements.txt` in the project's virtual environment.
  - Do not install other software or download and run remote scripts.
  - Do not edit anything outside the repository: shell startup files, the home directory, or agent configuration.
  - If something is missing, stop and ask the owner.
- **Phases:** build in the phase order of spec §14. End every phase by running its gate commands and pasting their output. Do not start the next phase until the gate passes.
- **Golden files:** never edit `tests/golden/*` or the expectations in spec §15 to make a test pass. If an expectation looks wrong, stop and explain why.
- **Seed data:** do not change camera facts in `data/seed/catalog.json` unless a task asks for it. They are curated. Prices are researched ranges: change them in `scripts/camera_prices.py` or `scripts/pc_prices.py` (see `docs/price-sources.md`), never by hand.
- **No CDNs:** never load external fonts, scripts or styles in `web/`. Judges must be able to run the demo offline.
- **README:** keep the exact section headings from spec §13. `python scripts/check_readme.py` enforces them.
- **Style:**
  - small modules,
  - type hints and docstrings on public functions,
  - no global mutable state except the server's single `Store`,
  - no new dependencies.

## Command cheat sheet

```bash
pip install -r requirements.txt
python scripts/build_graph.py --force            # rebuild data/kitwise.rl (stop the server first)
python -m kitwise stats                          # counts + content fingerprint
python -m kitwise kits                           # demo kits stored in the graph
python -m kitwise evaluate --kit kit-b           # human-readable report
python -m kitwise evaluate --file examples/listings.txt --json
python -m kitwise query "MATCH (b:Body) RETURN b.name AS body ORDER BY body"
python -m kitwise serve                          # http://127.0.0.1:8765 (includes the graph view)
python scripts/build_pc_graph.py --force         # rebuild data/pc.rl, the PC parts store (stop the server first)
python scripts/pc_catalog_source.py --check      # data/seed/pc_catalog.json matches its source
python -m kitwise pc evaluate --kit pc-c         # PC parts: same commands under "pc" (stats, kits, query, parse)
python3 start.py                                 # one command for humans: .venv + install + serve + open browser (py start.py on Windows)
bash scripts/serve_bolt.sh                       # Neo4j Browser → bolt://localhost:7687, relate / kitwise-demo
python scripts/check_bolt.py --port 7687         # Bolt handshake check (with serve_bolt.sh running)
python -m unittest discover -s tests -v
python scripts/compare_readers.py               # score the rules parser on 80 held-out listings (add --llm gemini with a key)
python scripts/check_readme.py
python scripts/spec_contents.py                  # rebuild CODEX_SPEC.md's contents line ranges (--check to verify)
```

## Definition of done

- Every gate in spec §14 passes on a fresh clone with Python 3.9+ and `relate-db==1.2.0`. No API keys and no network after install.
- `data/kitwise.rl` is committed, and its fingerprint equals the fingerprint of a fresh build.
- The README matches spec §13, and the repo has the GitHub topics `relate` and `relate-neo4j-hackathon`.
