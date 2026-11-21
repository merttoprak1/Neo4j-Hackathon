---
title: 'Return the kit verdict and the cheapest fix'
type: feature
ticket: '1'
created: '2026-11-21'
status: built
baseline_revision: 'f20c847aa9bf6abebc909ace98d852972337c604'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The store and the parser exist, but nothing says whether a kit is ready, what is missing, or the cheapest fix.

**Approach:** Add the remaining §8.3 Cypher to `queries.py`. Implement `kitwise/engine.py` from §8.1 through §8.6. Copy the kit golden and add the example files the pasted-text cases name. `tests/test_engine.py` checks §15.2 through §15.5 and the adapter query. Do not print a CLI report.

## Boundaries & Constraints

**Always:** New Cypher constants use the same rule as the existing ones: the `// NAME` line plus the statement lines, a trailing newline, and not the blank separator. `ALIAS_VOCABULARY` and `BRAND_KEYWORDS` stay byte-for-byte, as do the §6.2 and §6.3 constants. Sentence templates in §8.6 are exact. Goldens are not edited to make a test pass. Python only applies the §8.4 precedence and fills the templates.

**Never:** Do not edit the seed, `CODEX_SPEC.md`, or the parser goldens. Do not add `evaluate` to the CLI, the HTTP API, or the web UI. Do not copy `LIST_KITS` into a second place.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Eight kits | `evaluate` on kit-a through kit-h | Verdict, headline, requirements, fixes, cost, and the other §15.2 fields match `kits.json` | A mismatch fails the test. The golden is not edited |
| Kit-b lens evidence | The lens requirement of kit-b | The two path segments in §15.3 | A different path fails the test |
| Pasted text | The three example files, plus E1 alone and E9 alone | The verdicts and headlines in §15.4 | A different verdict fails the test |
| Kit-b graph | `report["graph"]` for kit-b | 13 nodes and 13 edges, compared as sets, matching §15.5 | An edge to a missing node fails the test |
| Adapter query | R6 body and EF 50mm lens | EF-EOS R at 90, then Control Ring at 180, each with 4 hops | A missing or reordered adapter fails the test |

</frozen-after-approval>

## Code Map

- `CODEX_SPEC.md` lines 1093–1502 — §8.3. `ALIAS_VOCABULARY` and `BRAND_KEYWORDS` are already in `kitwise/queries.py`. Add the other 13 blocks, in order: `LIST_KITS`, `KIT_LISTINGS`, `KIT_PRODUCTS`, `LENS_REQUIREMENT`, `BATTERY_REQUIREMENT`, `CHARGING_REQUIREMENT`, `MEMORY_CARD_REQUIREMENT`, `CHEAPEST_FIXES`, `INCOMPATIBLE_ITEMS`, `CANDIDATE_FIT`, `BODY_SUGGESTIONS`, `KIT_COST`, `KIT_SUBGRAPH`. The constant name is the first word of the `//` line. The string keeps the whole comment line, including the parameter note.
- `CODEX_SPEC.md` lines 1052–1648 — `kitwise/engine.py`. §8.2 is the query order. §8.4 is the only verdict logic in Python. §8.5 is the report shape. §8.6 is the sentence text.
- `CODEX_SPEC.md` lines 2460 through the end of the §15.2 JSON fence — copy that body to `tests/golden/kits.json`.
- `CODEX_SPEC.md` lines 2589–2638 — §15.3, §15.4, and §15.5. The test asserts these values. They are not a second JSON file.
- `CODEX_SPEC.md` lines 1712–1726 — `examples/listings.txt` and `examples/unknown.txt`, copied exactly. `examples/messy.txt` is the `raw_text` of L11, then a line `---`, then the `raw_text` of L12.
- `kitwise/parser_rules.py` and `data/kitwise.rl` — the engine reads them. Do not change them.
- The relate CLI is absent. Run the adapter Cypher through `Store` when `relate` is missing. The expected rows are `Canon Mount Adapter EF-EOS R` at 90.0 and `Canon Control Ring Mount Adapter EF-EOS R` at 180.0.

## Tasks & Acceptance

**Execution:**
- [ ] `kitwise/queries.py` -- append the 13 §8.3 constants -- do not rewrite the constants already in the file
- [ ] `kitwise/engine.py` -- §8.1 through §8.6 -- Cypher decides, Python fills the sentences
- [ ] `tests/golden/kits.json` and `examples/listings.txt`, `examples/unknown.txt`, `examples/messy.txt` -- copy the spec texts -- do not re-serialize the JSON
- [ ] `tests/test_engine.py` -- §15.2 through §15.5 and the adapter query -- a failure is an engine bug, not a golden edit

**Acceptance Criteria:**
- Given kit-a through kit-h, when each is evaluated, then the report matches `kits.json`.
- Given kit-b, when the lens evidence and the graph are read, then they match §15.3 and §15.5.
- Given the three example files, E1 alone, and E9 alone, when each is evaluated, then the verdicts and headlines match §15.4.
- Given the R6 body and the EF 50mm, when the adapter query runs, then the $90 adapter comes before the $180 adapter and both have 4 hops.
- Given `queries.py`, when the §6.2 and §6.3 constants are compared with the spec, then they are unchanged.

## Implementation Notes

`DO_NOT_TRACK=1 .venv/bin/python -m unittest tests.test_engine -v` passed 10 tests. The kits golden check printed `kits golden ok`. The relate CLI is absent, so the adapter query ran through `Store` and returned the EF-EOS R adapter at 90.0, then the Control Ring adapter at 180.0, each with 4 hops.

## Plan Change Log

## Review Triage Log

- quick review reported no findings. The eight kit goldens, the kit-b evidence and graph, the pasted-text cases, and the adapter query passed. The §6.2 and §6.3 constants were unchanged.

## Design Notes

This story is one gate. The Cypher block is long, and splitting the goldens into a later story would leave the engine without a check. `examples/messy.txt` is not a fence. Build it from L11 and L12 so the pasted-text case has its input. epic-cli later prints the report. It should not rewrite these files.

## Verification

**Commands:**
- `DO_NOT_TRACK=1 python -m unittest tests.test_engine -v` -- expected: all tests pass
- `python3 -c "import pathlib,re; t=pathlib.Path('CODEX_SPEC.md').read_text(); c=t[t.find('### 15.2'):t.find('### 15.3')]; f=chr(96)*3; body=re.search(f+'json\\n(.*?)'+f, c, re.S).group(1); assert pathlib.Path('tests/golden/kits.json').read_text(encoding='utf-8')==body; print('kits golden ok')"` -- expected: prints `kits golden ok`
