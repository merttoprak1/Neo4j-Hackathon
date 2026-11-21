---
type: initiative
title: "A hobbyist learns whether used camera listings make a working kit"
sources: ["CODEX_SPEC.md"]
companions: ["CODEX_SPEC.md"]
risk: high
---

# A hobbyist learns whether used camera listings make a working kit

## Description

KITWISE tells a hobbyist, from a graph, whether used camera listings form a working kit, what is missing, the cheapest fix, and what to ask the seller. The build follows `CODEX_SPEC.md` in its §14 order. The deadline in that spec is 2026-12-12 05:00 GMT+3. This initiative is done when a judge can clone the repo, run the gates, and see the graph without asking the authors anything.

## Outcome

A hobbyist pasting used listings gets a verdict they can trust, because the graph either shows the relationship or says UNKNOWN.

## Requirements

- R1 (§1.1): Pasted used-camera listings produce a kit verdict of READY, NEEDS_PARTS, UNKNOWN, or NO_BODY from the graph, including what is missing, the cheapest fix, and what to ask the seller.
- R2 (§1.2): A mention that does not resolve to exactly one catalog product is UNKNOWN, with an ask-the-seller line and did-you-mean suggestions checked against the kit.
- R3 (§1.3): Each body is checked for lens, battery, charging, and memory card, including whether an SD card is fast enough for that body's standard 4K.
- R4 (§1.3, §4.5, §6.4): The committed store data/kitwise.rl has 564 nodes and 815 relationships, and a fresh build has the same content fingerprint.
- R5 (§1.3): The same verdict is available from the CLI, a local web UI with a graph view, and a JSON API, with no network after install.
- R6 (§12): A judge can inspect the committed store read-only with the relate CLI, over MCP, and in Neo4j Browser over Bolt on 127.0.0.1.
- R7 (§14, §15): Every §14 phase gate passes in order, and the §15 goldens pass without editing the expectations or the seed facts.
- R8 (§13, §16, §17): The README has the required headings and a judge can follow it to a first result; making the repo public, the GitHub topics, the demo video, and the Devpost submit stay owner steps.
- R9 (§14 phase 0): On Python 3.9 or newer, relate-db 1.2.0 imports and RETURN 1 runs in memory.
- R10 (§7.4): With no API key, evaluation still returns the rules-parser verdict and says the LLM path fell back.

## Constraints

- C1 (§0.2): The seed JSON, the Cypher in §6.2 and §8.3, the regexes in §7.1, the sentence templates in §8.6, and the §15 goldens are copied exactly. Goldens and seed facts are never edited to make a test pass.
- C2 (§2): Runtime is Python 3.9 or newer, the standard library, and relate-db==1.2.0 only. The app opens data/kitwise.rl read-only. Only scripts/build_graph.py writes it. The server is http.server.HTTPServer, one thread.
- C3 (§2, §7.4): An LLM may only extract mentions, through urllib. Any failure falls back to the rules parser. Price always comes from the regex. The default path needs no network and no API key.
- C4 (§1.4): No marketplace scraping, accounts, or live prices. No DSLR bodies, flashes, grips, filters, or firmware-level battery nuance. Prices in the UI are illustrative. Anything outside the catalog is UNKNOWN.
- C5 (§11): The web UI loads no external font, script, or style. The only allowed http string in web files is the SVG xmlns.
- C6 (§0.1, §14): Phases run in §14 order. A phase does not start until the previous phase gate has passed. Ambiguity is resolved by the simplest reading that keeps every §15 golden passing.
- C7 (§1.5): Status words stay the locked vocabulary: requirement OK WARN MISSING UNKNOWN; kit READY NEEDS_PARTS UNKNOWN NO_BODY; and the lens, caveat, unresolved, and fix-action words in that table.

## Done when

- `python -m kitwise evaluate --kit kit-b` reports NEEDS_PARTS and an estimated total of 1367.
- The web UI at http://127.0.0.1:8765 shows kit-b and the adapter path in the graph view, and no request leaves 127.0.0.1.
- `data/kitwise.rl` is committed, `python -m kitwise stats` reports 564 nodes and 815 relationships, and a fresh build has the same fingerprint.
- `python -m unittest discover -s tests` passes, including the §15 goldens unchanged.
- `python scripts/check_readme.py` prints README OK.
- The owner-only steps in §14 phase 9 are listed in the README and are not claimed as done by the code.

## Boundaries

- Out: marketplace scraping, accounts, live prices, DSLR bodies, flashes, grips, filters, firmware-level battery facts, and high-bitrate video modes beyond standard 4K. The catalog is the 105 products in §5; anything else is UNKNOWN.
- Out of the build, owner-run: installing the pinned relate CLI, a real Neo4j push, the NVL snapshot, making the repo public, the GitHub topics, the demo video, and the Devpost submit.
- Touch point: relate CLI — Cypher inspection gates may use `python -m kitwise query` when the CLI is absent; the phase 8 MCP, Bolt, and dry-run lines cannot be replaced and are skipped when the CLI is absent, as §14 says. Owner: epic-bootstrap records the absence; epic-store adds the query command; epic-agent-access owns the lines that need the CLI.
- Touch point: Neo4j Sandbox or Aura, and neo4j-viz — scripts are written and syntax-checked only; owner: epic-agent-access.
- Touch point: AGENTS.md — already the rulebook and not rewritten; owner: epic-bootstrap.
- Tracer path: paste kit-b, see NEEDS_PARTS, and light the path Canon EOS R6 to Canon RF to the cheapest EF-EOS R adapter to Canon EF to the EF 50mm.

## References

- spec — CODEX_SPEC.md, Contents, §1, §2, §14, §15
- rules — AGENTS.md
- architecture — CODEX_SPEC.md §2 and §4, adopted as the spine; no second architecture file

## Notes

- Decision: 2026-11-21 — Slice into one epic per §14 phase. The method would fold phase 0 into the store epic, merge the CLI, API, and web into one surfaces epic, and make the LLM path and the README closing stories. The user chose the §14 phases instead.
- Decision: 2026-11-21 — Phase 1 stays one epic. Its stories are the seed JSON, the build and inspection Cypher, and the store build plus the phase 1 gate. The seed and the Cypher are not lumped into the gate story.
- Decision: 2026-11-21 — CODEX_SPEC.md is the architecture spine. A second architecture document was declined for this slice.
- Decision: 2026-11-21 — The phase 1 tracer is the gate story (the built store a person can count). It sits third because it cannot run until the seed files and the build Cypher exist. Those two can be built in parallel.
- Assumption: 2026-11-21 — Story 2.3 creates data/kitwise.rl. Committing that file is the git commit of that story, not a later epic. epic-readme-submit only checks that the tracked file is clean.
