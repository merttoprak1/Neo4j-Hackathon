---
title: 'Open the store over MCP and Bolt'
type: feature
ticket: '1'
created: '2026-11-21'
status: built
baseline_revision: 'afe4cf55a03da86c52cee0c4bbc5e746f47d702e'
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

**Problem:** A judge can run the app, but cannot yet open the committed store from a coding agent or from Neo4j Browser.

**Approach:** Add the MCP config, the local Bolt server script, the handshake check, and the seven saved Browser queries. Add the optional push and snapshot scripts and check their syntax only. Run the seven queries through the read-only store and check the §15.6 row counts. Do not install neo4j-viz and do not push anywhere.

## Boundaries & Constraints

**Always:** Bolt and MCP listen on `127.0.0.1` only. `serve_bolt.sh` passes `--auth relate:kitwise-demo` and never `--host 0.0.0.0`. `check_bolt.py` sends the 20 handshake bytes from §12.3 and accepts a major version of 5. The seven queries are copied exactly and run read-only. `dummy.env` is the three lines in the phase 8 task. `render_graph_snapshot.py` imports `relate` and `relate.viz` inside `main()` so the file compiles without those packages.

**Never:** Do not run a real `relate push`. Do not install `neo4j-viz`. Do not commit `neo4j.env`, an auth token, or `docs/kitwise-graph.html`. Do not edit the store or the seed. Do not put a real password in any file.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Saved queries | The seven statements in `docs/browser-queries.cypher` | Row counts are 6, 2, 10, 3, 2, 3, and 70 | A different count fails the test |
| Handshake helper | Four response bytes whose fourth byte is 5 | Prints `Bolt ok: version 5.<third byte>` and exits 0 | A different major version exits 1 |
| Script syntax | The two shell scripts and the snapshot script | `bash -n` and `py_compile` succeed | A syntax error fails the gate |
| Dry-run fixture | `tests/fixtures/dummy.env` | Exactly the three dummy lines, and the URI host is `example.invalid` | A real host fails the review |
| Relate CLI absent | `relate` is not on `PATH` | MCP, Bolt, and dry-run lines are skipped and recorded. The Store tests still run | Pretending those lines passed fails the report |

</frozen-after-approval>

## Code Map

- `CODEX_SPEC.md` lines 1939–1950 — `.mcp.json`, copied exactly. `DO_NOT_TRACK` is set.
- `CODEX_SPEC.md` lines 1953–1999 — the README MCP and Bolt notes. Write them as `## For coding agents` in `README.md`. Phase 9 adds the required headings above this section and must not delete it.
- `CODEX_SPEC.md` lines 1979–2015 — `scripts/serve_bolt.sh` and `docs/browser-queries.cypher`, copied exactly. The query file's statements end with `;` on their own line.
- `CODEX_SPEC.md` lines 2017–2023 — `scripts/check_bolt.py`. The handshake bytes are `60 60 B0 17 00 00 04 05 00 00 00 05 00 00 04 04 00 00 00 04`.
- `CODEX_SPEC.md` lines 2032–2058 — `neo4j.env.example` and `scripts/push_to_neo4j.sh`, copied exactly. The script dry-runs, then asks before a real push. This story does not answer that prompt.
- `CODEX_SPEC.md` lines 2066–2079 — `requirements-docs.txt` and `scripts/render_graph_snapshot.py`. Do not run the snapshot.
- `CODEX_SPEC.md` lines 2639–2651 — the seven row counts.
- `.gitignore` — `.venv-docs/`, `*.auth-token`, and `neo4j.env` are already listed. Do not add them again.

## Tasks & Acceptance

**Execution:**
- [ ] `.mcp.json`, `scripts/serve_bolt.sh`, `scripts/check_bolt.py`, `docs/browser-queries.cypher` -- copy the spec texts -- Bolt stays on localhost
- [ ] `neo4j.env.example`, `scripts/push_to_neo4j.sh`, `requirements-docs.txt`, `scripts/render_graph_snapshot.py`, `tests/fixtures/dummy.env` -- copy the contracts -- do not run a push or a snapshot
- [ ] `README.md` -- the `## For coding agents` section from §12.2 and §12.3 -- phase 9 keeps this section
- [ ] `tests/test_browser_queries.py` -- run the seven statements through `Store` and assert the §15.6 counts -- a mismatch is a query or store bug, not an edited query

**Acceptance Criteria:**
- Given the seven saved queries, when each runs read-only, then the row counts are 6, 2, 10, 3, 2, 3, and 70.
- Given `bash -n` on the two shell scripts and `py_compile` on the snapshot script, when they run, then both succeed.
- Given `tests/fixtures/dummy.env`, when it is read, then it is the three dummy lines and the host is `example.invalid`.
- Given no relate CLI, when the phase 8 gate is attempted, then the MCP, Bolt, and dry-run lines are skipped in the report and the Store tests still pass.
- Given the repo, when it is searched, then `neo4j.env` and `docs/kitwise-graph.html` are absent.

## Implementation Notes

`DO_NOT_TRACK=1 .venv/bin/python -m unittest tests.test_browser_queries -v` passed 14 tests. Row counts are 6, 2, 10, 3, 2, 3, and 70. `bash -n` and `py_compile` printed `scripts ok`. The relate CLI is not installed, so the MCP, Bolt, and dry-run lines were skipped. `neo4j.env` and `docs/kitwise-graph.html` are absent. `neo4j-viz` was not installed.

## Review Triage Log

- quick review, one finding. Declined. `scripts/push_to_neo4j.sh` is the copied §12.4 text. On bash 3.2, `"${EXTRA[@]}"` is unbound when the array is empty, so a confirmed push without `ALLOW_PLAINTEXT=1` exits before `relate push`. This story does not run a real push. The dry-run line does not expand `EXTRA`. Changing the script would break the copy-exactly rule.

## Plan Change Log

## Review Triage Log

## Design Notes

The relate CLI is not installed in this environment. The spec says to skip the `relate` gate lines and say so. `check_bolt.py` can still be reviewed against the handshake bytes. A live Bolt 5.4 check waits until the owner installs the CLI. The demo login `relate` / `kitwise-demo` is the spec's local login, not a cloud credential.

## Verification

**Commands:**
- `DO_NOT_TRACK=1 python -m unittest tests.test_browser_queries -v` -- expected: all tests pass
- `bash -n scripts/serve_bolt.sh scripts/push_to_neo4j.sh && python -m py_compile scripts/render_graph_snapshot.py` -- expected: no output, exit 0
- `command -v relate || echo "relate CLI not installed: MCP, Bolt, and dry-run lines skipped"` -- expected: the skip sentence when the CLI is absent
