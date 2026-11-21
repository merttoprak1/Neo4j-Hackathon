---
title: 'Show the verdict and the graph path'
type: feature
ticket: '1'
created: '2026-11-21'
status: built
review: quick
review_source: pinned
lenses_ran: [quick]
baseline_revision: '5bf8fdfc346e9c5031b8efdc7dee35cd7aeef264'
route: full
route_source: auto
risk: medium
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The API can return a verdict, but a person cannot see it, or the graph path that justifies it, in a page.

**Approach:** Add the four files in `web/` from §11. The page loads only `/static/` assets, auto-selects kit-b, and shows NEEDS PARTS. `graph.js` draws `report.graph` and can highlight one evidence path. `tests/test_web_assets.py` checks the phase 6 file rules. Walk the §11.8 checklist on `127.0.0.1` and record each item.

## Boundaries & Constraints

**Always:** No CDN, font, script, or style from outside the repo. The only `http` string in `web/` is `xmlns="http://www.w3.org/2000/svg"`. Status is never color alone. `graph.js` stays under 400 lines, defines `window.KitwiseGraph` with `layout`, `render`, and `highlightFromEvidence`, and uses no physics and no randomness. The layout columns, box size, and Bézier edges are the ones in §11.9.

**Never:** Do not change the report JSON, the engine, or the API routes. Do not add a graph library. Do not bind a host other than `127.0.0.1`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Page load | `GET /` and the three static files | 200, and the HTML points at `/static/app.js`, `/static/graph.js`, and `/static/styles.css` | A 404 on `graph.js` fails the test |
| kit-b | The page's first evaluate call | Verdict NEEDS PARTS, and the lens row can show the five-node adapter path | A different first kit fails the checklist |
| Highlight | "Show graph path" on the kit-b lens row | The R6 → RF ← adapter → EF ← 50mm path is accented and the rest is dimmed. The LP-E17 stays disconnected | A highlighted battery edge fails the checklist |
| Offline | DevTools or the file test | No request leaves `127.0.0.1`, and no `http` URL except the SVG namespace | An external URL fails the test |
| Narrow | A 375px wide page | No horizontal scroll | A sideways scroll fails the checklist |

</frozen-after-approval>

## Code Map

- `CODEX_SPEC.md` lines 1774–1862 — §11.1 through §11.6. The page structure, the two tabs, the paste box `id="listings-input"`, the verdict `id="verdict"`, and the results panel.
- `CODEX_SPEC.md` lines 1863–1871 — theme tokens on `:root` and the dark scheme. System font stack. Status colors are not the only status signal.
- `CODEX_SPEC.md` lines 1872–1888 — the §11.8 checklist. Record each item in the plan after walking a server on `127.0.0.1`.
- `CODEX_SPEC.md` lines 1890–1933 — `web/graph.js`. Four columns, boxes 220×40 at `x = 24 + column × 268` and `y = 24 + row × 56`, `<section id="graph-view">`, and the highlight rules.
- `kitwise/server.py` — the static whitelist already maps `/`, `/index.html`, `/static/app.js`, `/static/graph.js`, and `/static/styles.css` onto `web/`. Do not change those routes. Adding the files is what turns the 404 into a 200.
- `GET /api/kits`, `GET /api/kits/{id}/evaluate`, `POST /api/evaluate`, and `GET /api/health` — the page calls these. It does not recompute a verdict.

## Tasks & Acceptance

**Execution:**
- [ ] `web/index.html`, `web/app.js`, `web/styles.css` -- the §11 page -- auto-select kit-b and keep every request on `127.0.0.1`
- [ ] `web/graph.js` -- `KitwiseGraph.layout`, `render`, and `highlightFromEvidence` -- under 400 lines, no library
- [ ] `tests/test_web_assets.py` -- the phase 6 file checks, including `GET /static/graph.js` returning 200 -- a failure is a page bug, not an engine change
- [ ] §11.8 checklist -- walk it on `python -m kitwise serve` and write each result in the plan -- do not skip the 375px and dark-theme items

**Acceptance Criteria:**
- Given the four web files, when `tests/test_web_assets.py` runs, then it passes, including no external URL except the SVG namespace and a 200 for `/static/graph.js`.
- Given a freshly opened page, when kit-b loads, then the verdict reads NEEDS PARTS.
- Given "Show graph path" on the kit-b lens row, when the graph draws, then the five-node adapter path is highlighted and the LP-E17 is not on that path.
- Given the network log of that session, when it is inspected, then every request stays on `127.0.0.1`.

## Implementation Notes

Phase 6 page is `web/index.html`, `web/app.js`, `web/styles.css`, and `web/graph.js`. The server routes were not changed. `tests/test_web_assets.py` checks the four files, the allowed SVG namespace, the required ids, `KitwiseGraph.layout` / `render` / `highlightFromEvidence`, a graph.js length under 400 lines, and `GET /static/graph.js` through `handle()`.

`DO_NOT_TRACK=1 .venv/bin/python -m unittest tests.test_web_assets -v` — 6 tests, OK.
`GET http://127.0.0.1:8765/static/graph.js` — 200, body defines `KitwiseGraph`. `web/graph.js` is 395 lines.

Walked on `python -m kitwise serve --port 8765` at `http://127.0.0.1:8765` (stopped after the walk).

§11.8:

- [x] kit-a READY, kit-b NEEDS PARTS, kit-c NEEDS PARTS, kit-d UNKNOWN, kit-e NEEDS PARTS, kit-f NO BODY, kit-g UNKNOWN, kit-h NEEDS PARTS. Fresh load auto-selects kit-b and shows NEEDS PARTS, estimated $1,367.
- [x] kit-e lists "Did you mean Fujifilm XC 16-50mm f/3.5-5.6 OIS II? Fits Fujifilm X-T2" first. kit-g memory row is WARN, badge "4K video U3 / V30", and the Kingston sentence says it is rated below U3 / V30.
- [x] kit-b lens evidence strip is Canon EOS R6 —HAS_MOUNT→ Canon RF ←FITS_BODY_MOUNT— Canon Mount Adapter EF-EOS R —ACCEPTS_LENS_MOUNT→ Canon EF ←HAS_MOUNT— Canon EF 50mm f/1.8 STM, plus the coverage strip.
- [x] kit-d what-if table: Sony E version incompatible, Fujifilm X version fits, on Fujifilm X-T3.
- [x] Load example creates three cards and updates to READY, estimated $1,260, with no Check kit click.
- [x] Pasting L04, then L05, then L06 creates three cards and ends at NEEDS PARTS, estimated $1,367.
- [x] Pasting only `https://www.ebay.com/itm/123` creates no card and shows the paste-the-text message.
- [x] One card holding L01 and L04 shows "This looks like more than one listing — paste them one at a time for accurate prices and accessories."
- [x] Removing the last card with ✕ clears it immediately and shows the empty state within the 400 ms check (observed under 1 s).
- [x] Keyboard: the selected tab, kit cards, path toggles, copy buttons, and graph nodes are in tab order. ArrowRight moves from Demo kits to Paste listings. A focused control uses a 3px solid accent outline. Enter on the EF 50mm node shows "Canon EF 50mm f/1.8 STM · Lens · in kit". The automated browser did not deliver Tab keypresses (an extension was stealing input); the order above was taken from the focusable sequence and in-page key handlers.
- [x] At 375px, light and dark: `documentElement.scrollWidth` equals `clientWidth` (360) and no element extends past the viewport. No horizontal scroll.
- [x] Light and dark contrast, text on background and status chips on their fills, measured from computed colors: all at least 6.37:1 (WCAG AA is 4.5:1). Status chips include the words READY, NEEDS PARTS, UNKNOWN, NO BODY, OK, WARN, and MISSING.
- [x] Page requests stay on `127.0.0.1:8765` (`/`, `/static/*`, `/api/health`, `/api/parsers`, `/api/kits`, `/api/kits/{id}/evaluate`, `/api/evaluate`). No 4xx from those. The browser also loaded its own Adobe extension (`chrome-extension://…`); the page does not reference it. `<link rel="icon" href="data:,">` stops a favicon fetch; a direct `GET /favicon.ico` is still the whitelist 404.
- [x] kit-b graph: "13 nodes · 13 relationships", aria-label "Graph of 13 nodes and 13 relationships for this kit". Show graph path on the lens row accents R6, Canon RF, EF-EOS R, Canon EF, and EF 50mm (accent stroke `#1d4ed8`, 3px) and the second evidence segment's Full frame node. Everything outside that evidence, including the LP-E17 battery and the Canon LP-E17 standard, is opacity 0.25. Those two have no edge to the camera. A hidden list repeats every edge as text.

## Plan Change Log

## Review Triage Log

- quick review, four findings.
- Patched: the adapter command is single-quoted so `$body` and `$lens` are not expanded by the shell.
- Patched: an empty highlight set no longer dims the whole graph. A Set is truthy even when its size is 0.
- Patched: an empty graph clears the hidden edge list instead of leaving the previous kit's edges.
- Declined: highlighting the Full frame node on the kit-b lens row. That node is the second evidence segment. §11.9 highlights the row's evidence. The LP-E17 battery stays dimmed and is not connected to the camera.

## Design Notes

The server already whitelists the four paths. This story fills those files. The checklist is part of the phase 6 gate, so the plan's implementation notes are the phase report. Items that need a browser are walked there. Items the file test can prove, such as the forbidden URLs, are not repeated as guesses.

## Verification

**Commands:**
- `DO_NOT_TRACK=1 python -m unittest tests.test_web_assets -v` -- expected: all tests pass. Observed: 6 tests, OK (`python` is `python3` via `.venv/bin/python`).
- `DO_NOT_TRACK=1 python -m kitwise serve --port 8765`, then `GET /static/graph.js` -- expected: status 200 and a body that defines `KitwiseGraph`. Observed: 200, one `KitwiseGraph` definition. Server stopped after the §11.8 walk.
