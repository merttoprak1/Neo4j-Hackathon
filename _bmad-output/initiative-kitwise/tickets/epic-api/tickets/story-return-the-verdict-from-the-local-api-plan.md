---
title: 'Return the verdict from the local API'
type: feature
ticket: '1'
created: '2026-11-21'
status: built
baseline_revision: '68f68f91259fb6679a5e674ef7e9faac80ed442d'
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

**Problem:** The CLI can print a verdict, but a local client cannot ask the same question over HTTP.

**Approach:** Add `kitwise/server.py` from §10 and a `serve` command that binds `127.0.0.1`. Tests call `handle()` for every route and error code. `scripts/smoke_api.py` checks a running server and prints `API smoke ok`. Do not add the web page files.

## Boundaries & Constraints

**Always:** The server is `http.server.HTTPServer`, one thread, and opens one read-only store before `serve_forever()`. `handle(store, method, path, body)` returns `(status, content_type, bytes)`. Query strings are ignored. Headers are `Cache-Control: no-store` and no CORS header. The link-only regex is copied exactly. Validation runs before parsing. Errors are `{"error": {"code", "message"}}` and a 500 names the exception class, not a stack trace. `available_providers()` returns the §7.4 dict and makes no network call.

**Never:** Do not create `web/index.html`, `web/app.js`, `web/graph.js`, or `web/styles.css`. Do not bind a host other than `127.0.0.1`. Do not call an LLM. Do not change the engine, the CLI evaluate path, or the goldens.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Posted kit | `POST /api/evaluate` with the L04, L05, and L06 texts | `NEEDS_PARTS`, estimated 1367.0, parsed ids `P1`–`P3` | A different verdict fails the test |
| Link only | `{"listings": ["https://www.ebay.com/itm/123"]}` | 400 `link_only` | A parsed link fails the test |
| Both fields | `listings` and `text` together | 400 `missing_text` | A 200 fails the test |
| Too many | 21 listings | 413 `too_many_listings` | A 200 fails the test |
| Health | `GET /api/health` on the running server | 564 nodes and 815 relationships | A different count fails the smoke test |
| Kit-c | `GET /api/kits/kit-c/evaluate` | `NEEDS_PARTS`, fix ids `nikon-en-el15` and `generic-xqd` | A different fix fails the smoke test |
| Example file | `POST /api/evaluate` with `examples/listings.txt` and parser `rules` | report verdict `READY` | A different verdict fails the smoke test |
| Missing kit | `GET /api/kits/nope/evaluate` | 404 | A 200 fails the smoke test |

</frozen-after-approval>

## Code Map

- `CODEX_SPEC.md` lines 1734–1768 — `kitwise/server.py`. Routes, limits, and error codes are in those tables. Copy `LINK_ONLY_RE` exactly. A missing whitelisted page returns 404 `not_found`. Anything else under `/static/` returns 404.
- `CODEX_SPEC.md` lines 1001–1007 — `available_providers()` in `kitwise/parser_llm.py`. Return `rules` as available. For `anthropic` and `openai`, `available` is false and `reason` names the missing variable. Do not add the HTTP transport or the system prompt. Phase 7 fills those in.
- `CODEX_SPEC.md` lines 2288–2308 — `tests/test_server.py` and `scripts/smoke_api.py`. The smoke script uses `urllib`, talks only to `127.0.0.1`, prints one line per check, and exits 1 on the first failure.
- `kitwise/cli.py` — add `serve [--host 127.0.0.1] [--port 8765]`. Reject a host that is not `127.0.0.1`. `stats`, `query`, `evaluate`, `kits`, and `parse` stay as they are.
- `examples/listings.txt` and the seed listing texts — the tests read them. Do not edit them.

## Tasks & Acceptance

**Execution:**
- [ ] `kitwise/parser_llm.py` -- `available_providers()` only -- no network call
- [ ] `kitwise/server.py` -- `handle()` and the single-threaded server -- the static whitelist 404s until the pages exist
- [ ] `kitwise/cli.py` -- add `serve` -- do not change `evaluate`
- [ ] `tests/test_server.py` and `scripts/smoke_api.py` -- every route and error code, then the four smoke checks -- a failure is a server bug, not an engine change

**Acceptance Criteria:**
- Given the raw texts of L04, L05, and L06, when they are posted to `/api/evaluate`, then the verdict is `NEEDS_PARTS`, the estimated total is 1367.0, and the parsed ids are `P1`, `P2`, and `P3`.
- Given a listing that is only an eBay link, when it is posted, then the status is 400 and the code is `link_only`.
- Given both `listings` and `text`, when they are posted, then the status is 400 and the code is `missing_text`.
- Given 21 listings, when they are posted, then the status is 413 and the code is `too_many_listings`.
- Given a server on `127.0.0.1`, when `scripts/smoke_api.py` runs, then it prints `API smoke ok`.

## Implementation Notes

`DO_NOT_TRACK=1 .venv/bin/python -m unittest tests.test_server -v` passed 18 tests. `scripts/smoke_api.py --port 8765` printed `health ok`, `kit-c ok`, `example ok`, `missing kit ok`, and `API smoke ok`. The server was stopped afterward. `GET /api/health` reports relate version 1.2.0, 564 nodes, and 815 relationships.

## Plan Change Log

## Review Triage Log

- quick review, two findings. Both medium. A request line longer than 65536 bytes closed the socket with no JSON body, and `parse_request` failures used the stdlib HTML error page. Patched: both paths now send the JSON error shape with `Cache-Control: no-store`. A long request line returns 413 `too_large`. Re-ran the 18 server tests and the 13 CLI tests. They passed. The smoke test was already `API smoke ok`.

## Design Notes

`serve` belongs in this story because the phase 5 gate starts it. The page files stay out, so `/` and `/static/app.js` return 404 until epic-web adds them. `anthropic` and `openai` are legal parser names in §10. This story does not call them. A name outside `rules`, `anthropic`, and `openai` is 400 `bad_parser`. A request that names `anthropic` or `openai` uses the rules parser and does not claim an LLM ran. Phase 7 adds the fallback sentence and the real call.

## Verification

**Commands:**
- `DO_NOT_TRACK=1 python -m unittest tests.test_server -v` -- expected: all tests pass
- `DO_NOT_TRACK=1 python -m kitwise serve --port 8765` in the background, then `DO_NOT_TRACK=1 python scripts/smoke_api.py --port 8765` -- expected: the output ends with `API smoke ok`, then stop the server
