---
title: 'Print the verdict from the command line'
type: feature
ticket: '1'
created: '2026-11-21'
status: built
baseline_revision: '402a15625c4b3b56772a52068d4267fbd783859d'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The engine can score a kit, but a person cannot ask for that verdict from the command line.

**Approach:** Add `kits`, `evaluate`, and `parse` to the existing CLI. `evaluate` prints the §9.2 text report, or the engine's JSON report with `--json`. `--file` splits pasted text. Each `--listing` is one whole listing and is not split. An unknown kit exits 4. A missing store exits 3. Leave `stats` and `query` working. Do not add `serve`.

## Boundaries & Constraints

**Always:** The store is opened read-only and honors `KITWISE_STORE`. `--kit`, `--file`, and `--listing` are mutually exclusive. The text report uses the engine's sentences. Status words in the text report are `ok`, `warn`, `MISSING`, and `UNKNOWN`, with requirement names padded to 12 characters and status words to 8. Exit codes stay 0, 1, 2, 3, and 4 as in §9.1.

**Never:** Do not change `engine.py`, the goldens, or the example files. Do not add HTTP routes or the web UI. Do not call an LLM. `--parser` accepts `rules` only. `anthropic` and `openai` wait for phase 7.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Demo kit text | `evaluate --kit kit-b` | The §9.2 report for kit-b, exit 0 | A changed sentence fails the test |
| Demo kit JSON | `evaluate --kit kit-b --json` | `verdict` is `NEEDS_PARTS` and `cost.estimated_total_usd` is 1367.0 | A different verdict fails the gate |
| Pasted file | `evaluate --file examples/messy.txt --json` | `UNKNOWN`, and the first did-you-mean product is `sony-fe-28-70` | A different product fails the gate |
| Ready example | `evaluate --file examples/listings.txt --json` | `READY` and estimated total 1260.0 | A different total fails the gate |
| Unknown file | `evaluate --file examples/unknown.txt --json` | `UNKNOWN` | A different verdict fails the gate |
| Listing flags | Three `--listing` strings from the phase 4 gate | `READY` and estimated total 1260.0, and the text is not split | A split listing fails the test |
| Unknown kit | `evaluate --kit nope` | Exit 4 | Exit 0 fails the gate |
| Missing store | `KITWISE_STORE` points at a missing file | Exit 3, and stderr names the build script | A missing message fails the test |

</frozen-after-approval>

## Code Map

- `CODEX_SPEC.md` lines 1653–1674 — the command table and exit codes. `stats` and `query` are already in `kitwise/cli.py`. This story adds `kits`, `evaluate`, and `parse`. `serve` is not added.
- `CODEX_SPEC.md` lines 1676–1709 — the text report layout. `evaluate` without `--json` prints that layout.
- `CODEX_SPEC.md` lines 1710–1728 — the example files. They already exist from the engine story. Do not rewrite them.
- `CODEX_SPEC.md` lines 2274–2283 — the phase 4 gate. The first command is the text report. The later commands print `kit-b ok`, `messy ok`, `example ok`, `unknown ok`, `listing flags ok`, and `exit 4 ok`.
- `kitwise/engine.py` — `evaluate`, `kit_from_store`, and `kit_from_parsed`. The CLI calls them. It does not recompute a verdict.
- `kitwise/parser_rules.py` — `split_listings` for `--file`, and `parse_listing` for each block or `--listing`. `--listing` must not call `split_listings`.

## Tasks & Acceptance

**Execution:**
- [ ] `kitwise/cli.py` -- add `kits`, `evaluate`, and `parse` -- keep `stats` and `query` working, and do not add `serve`
- [ ] `tests/test_cli.py` -- subprocess checks for exit codes 0, 3, and 4, the kit-b text lines, and the `--json` shapes in the phase 4 gate -- a failure is a CLI bug, not an engine change

**Acceptance Criteria:**
- Given `evaluate --kit kit-b --json`, when it runs, then the verdict is `NEEDS_PARTS` and the estimated total is 1367.0.
- Given `examples/messy.txt`, `examples/listings.txt`, and `examples/unknown.txt`, when each is evaluated as JSON, then the verdicts are `UNKNOWN`, `READY`, and `UNKNOWN`, and the messy did-you-mean product is `sony-fe-28-70`.
- Given the three `--listing` strings in the phase 4 gate, when they are evaluated together, then the verdict is `READY` and the estimated total is 1260.0.
- Given `--kit nope`, when evaluate runs, then the process exits 4.
- Given a missing store path, when a command runs, then the process exits 3 and stderr tells the user to run the build script.
- Given `evaluate --kit kit-b` without `--json`, when it runs, then the text report contains the kit-b headline and the lens, charging, and memory-card lines from §9.2.

## Implementation Notes

The phase 4 gate printed `kit-b ok`, `messy ok`, `example ok`, `unknown ok`, `listing flags ok`, and `exit 4 ok`. `DO_NOT_TRACK=1 .venv/bin/python -m unittest tests.test_cli -v` passed 13 tests.

## Plan Change Log

## Review Triage Log

- quick review reported no findings. The phase 4 gate printed kit-b ok, messy ok, example ok, unknown ok, listing flags ok, and exit 4 ok. The 13 CLI tests passed.

## Design Notes

`serve` needs `server.py`, which phase 5 adds. Putting it in this story would start the HTTP epic. `--parser anthropic` is the phase 7 fallback. Accepting it here and silently using rules would hide that fallback. This story accepts `rules` only.

## Verification

**Commands:**
- `DO_NOT_TRACK=1 python -m kitwise evaluate --kit kit-b --json` -- expected: verdict `NEEDS_PARTS` and estimated total 1367.0
- `DO_NOT_TRACK=1 python -m kitwise evaluate --file examples/messy.txt --json` -- expected: verdict `UNKNOWN` and did-you-mean `sony-fe-28-70`
- `DO_NOT_TRACK=1 python -m kitwise evaluate --file examples/listings.txt --json` -- expected: verdict `READY` and estimated total 1260.0
- `DO_NOT_TRACK=1 python -m kitwise evaluate --file examples/unknown.txt --json` -- expected: verdict `UNKNOWN`
- `DO_NOT_TRACK=1 python -m kitwise evaluate --kit nope` -- expected: exit code 4
- `DO_NOT_TRACK=1 python -m unittest tests.test_cli -v` -- expected: all tests pass
