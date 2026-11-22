---
title: 'Optional local Ollama extractor'
type: feature
ticket: ''
created: '2026-11-22'
status: built
baseline_revision: '056a667002e4f39a51af55d52d36ef6c1b5e214f'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 1
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Cloud extractors need a network and an API key, so the hackathon demo cannot show an LLM reading a listing while the machine stays offline. The rules parser already works offline. A local model would show the same boundary: the model only names parts, and the graph still decides.

**Approach:** Add `ollama` as a third opt-in extractor beside `anthropic` and `openai`. It calls a loopback Ollama server with the existing system prompt, resolves mentions through the catalog, and falls back to the rules parser on any failure. Rules stay the default. No new package and no live model in tests.

## Boundaries & Constraints

**Always:** Python 3.9, `urllib` only, the exact `SYSTEM_PROMPT`, price from the listing text, `parser` recorded as `ollama:<model>`. `available_providers()` makes no network call. A missing model, a non-loopback URL, a timeout, an HTTP error, bad JSON, or a schema error returns the rules parse and does not raise. Listing text for this provider goes only to loopback.

**Never:** Do not install Ollama, call a running model from tests, edit `CODEX_SPEC.md`, `tests/golden/*`, or seed facts. Do not let the model judge compatibility, price, or missing parts. Do not change the Anthropic or OpenAI request shape. Do not read `KITWISE_LLM_PROVIDER`. Do not rebuild `data/kitwise.rl`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Happy path | `KITWISE_OLLAMA_MODEL=llama-demo`, stubbed `message.content` with the R6 items JSON | One POST to `http://127.0.0.1:11434/api/chat`, `stream: false`, `format: "json"`, no auth header, same system prompt; `parser` is `ollama:llama-demo`; offers match the rules parse of that listing | No error expected |
| Model missing | `KITWISE_OLLAMA_MODEL` empty | No HTTP call. `available` is false, reason `set KITWISE_OLLAMA_MODEL`. Parse is rules with `rules (fallback: ollama unavailable)` | Fallback, no exception |
| URL leaves the machine | Model set, `KITWISE_OLLAMA_URL=http://example.com` | No HTTP call. Unavailable, reason names `KITWISE_OLLAMA_URL` and localhost | Fallback, no exception |
| Custom loopback | Model set, URL `http://localhost:11435` | POST goes to `http://localhost:11435/api/chat` | No error expected |
| Bad model output | Timeout, HTTP 503, non-JSON, or a bad `kind` | Rules parse, `parser` is `rules (fallback: ollama failed: <ExceptionClass>)` | Fallback, no exception |
| CLI and API | `--parser ollama` or POST `parser: ollama` with no model | Exit 0 or HTTP 200. Verdict matches `--parser rules`. Each listing records the unavailable fallback | `--parser llm` stays usage exit 2. Unknown API parser stays 400 `bad_parser` |
| Privacy | Parser select is Ollama | Note says the listing text stays on this machine and is sent only to local Ollama. Anthropic and OpenAI still say they send text to that provider | Note hidden for rules |

</frozen-after-approval>

## Code Map

- `kitwise/parser_llm.py` — `_LLM_PROVIDERS`, `available_providers`, `_model`, `_complete`, `_answer`. Reuse `validate_items`, `parse_listing_from_items`, and the fallback helpers. Do not send the Ollama POST through `_post_json`: that helper uses `urlopen`, and a set `http_proxy` forwards the body off the machine. Open Ollama with `ProxyHandler({})`. The `else` branch of `_complete` is OpenAI; Ollama must not fall through to it. `urlparse` raising `ValueError` is an unavailable URL, not an exception from `available_providers`.
- `kitwise/cli.py` — both `--parser` `choices` tuples at the evaluate and parse commands. Help text lists the three names.
- `kitwise/server.py` — `_PARSERS` and the `bad_parser` message. `_parse_text` already forwards any non-rules name to `parse_listing_llm`.
- `web/app.js` — `PARSER_LABELS` and `updatePrivacy`. Options come from `PARSER_LABELS`, so a new key appears in the select.
- `tests/test_llm.py` — stub `urllib.request.urlopen`. `_BLANK_LLM` must also clear `KITWISE_OLLAMA_MODEL` and `KITWISE_OLLAMA_URL`. Add the matrix cases here. Do not open a socket.
- `tests/test_server.py` — `test_health_stats_parsers_and_kits` asserts per key, so add the Ollama key. Add one evaluate POST that falls back with no socket.
- `tests/test_cli.py` — `test_missing_llm_key_matches_the_rules_verdict` is the pattern. Add an Ollama run with the model cleared. `test_unknown_parser_is_a_usage_error` stays on `llm`.
- `README.md` — under `## Optional LLM parsing` only. `scripts/check_readme.py` locks the first four `##` headings; do not add or reorder headings.
- Do not change `kitwise/engine.py`, `kitwise/queries.py`, `parser_rules.py`, or the web graph.

## Tasks & Acceptance

**Execution:**
- [ ] `kitwise/parser_llm.py` -- add the Ollama provider, loopback check, and `/api/chat` response read. Post with an empty `ProxyHandler` so a proxy cannot carry the listing. A `ValueError` from `urlparse` makes the provider unavailable and does not raise. Cloud calls still use `_post_json`.
- [ ] `kitwise/cli.py` and `kitwise/server.py` -- accept `ollama` and reject every other new name -- the allowlists are duplicated
- [ ] `web/app.js` -- show Ollama and the on-machine privacy sentence -- the select is the judge-facing switch
- [ ] `tests/test_llm.py`, `tests/test_server.py`, `tests/test_cli.py` -- cover the matrix with stubbed HTTP -- proves no socket and no verdict change
- [ ] `README.md` -- document `KITWISE_OLLAMA_MODEL`, optional `KITWISE_OLLAMA_URL`, and `--parser ollama` -- judges can try it without reading code

**Acceptance Criteria:**
- Given no Ollama env and `--parser rules`, when the user evaluates `examples/listings.txt`, then the report is unchanged and no code tries to reach port 11434.
- Given `ollama` selected and the local server down or the model unset, when the user evaluates a kit, then the verdict matches the rules parser and the listing says the fallback happened.
- Given a stubbed local model that returns mention JSON, when parsing runs, then alias resolution and the catalog price are the only sources of product ids and `price_usd`.

## Implementation Notes

- Ollama is an opt-in extractor. `_ollama_chat_url` rejects any origin that is not `http` or `https` on `localhost`, `127.0.0.1`, or `::1`, and any URL that already has a path, query, fragment, or userinfo.
- Verification on 2026-11-22: 55 tests passed (`tests.test_llm`, `tests.test_cli`, `tests.test_server`, `tests.test_web_assets`). `check_readme.py` printed `README OK`. With `KITWISE_OLLAMA_MODEL` unset, `--parser ollama` matched the rules report except for `rules (fallback: ollama unavailable)`.
- Browser: without the model, Ollama is disabled with `set KITWISE_OLLAMA_MODEL`. With `KITWISE_OLLAMA_MODEL=llama-demo` and a dummy Anthropic key, selecting Ollama shows the on-machine note, selecting Anthropic shows "Listing text will be sent to Anthropic.", and Rules hides the note. Load example on Rules returned READY. No live Ollama process was called.
- Re-derived after review pass 1. The Ollama POST uses `ProxyHandler({})`. `urlparse` `ValueError` returns None. Re-ran the four test modules: 55 passed, then `test_parser_privacy_copy` passed. `check_readme.py` printed `README OK`. Unset-model evaluate still matches the rules report aside from the fallback parser label. Browser again: Ollama, Anthropic, and Rules show the three privacy states above. Playwright's own click timed out on stability; the page handlers ran through the tab click and the select `change` event. Console noise was the Zotero extension, not the app.

## Plan Change Log

- Trigger: review pass 1, `_post_json` plus `http_proxy`. `proxy_bypass("127.0.0.1")` is false when `http_proxy` is set and `no_proxy` is unset, so the listing body would leave the machine. The code map had said to reuse `_post_json`.
- Amended: the `parser_llm.py` code-map line and the first execution task. Ollama opens with `ProxyHandler({})`. `urlparse` `ValueError` is unavailable, because that raise sits outside `parse_listing_llm`'s fallback and turns `GET /api/parsers` into HTTP 500.
- Known-bad state avoided: a local extract that is proxied off-box, and a bracketed `KITWISE_OLLAMA_URL` that takes down the rules UI.
- KEEP: provider id `ollama`; `KITWISE_OLLAMA_MODEL` required; `KITWISE_OLLAMA_URL` optional; hosts `localhost`, `127.0.0.1`, `::1`; default `http://127.0.0.1:11434`; exact `SYSTEM_PROMPT`; `parser` value `ollama:<model>`; the same fallback sentences; CLI and server allowlists; the on-machine privacy sentence; stubbed tests with no socket; rules stay the default; do not edit `CODEX_SPEC.md` or `tests/golden/*`; do not install or call a live model.

## Review Triage Log

### Pass 1

Counts: high 0, medium 2, low 0, false 0, maybe-false 0.

- medium, bad_plan. `kitwise/parser_llm.py` `_post_json`. With `http_proxy=http://10.1.2.3:8888` and no `no_proxy`, this machine's `proxy_bypass("127.0.0.1")` is false, so `urlopen` would send the listing to the proxy. The frozen rule says Ollama text stays on loopback. The code map had required reusing `_post_json`.
- medium, patch, not applied on its own because the bad_plan loop re-derives the code. `kitwise/parser_llm.py` `_ollama_chat_url`. `urlparse("http://[::1")` raises `ValueError` before `parse_listing_llm` enters its `try`. `GET /api/parsers` calls `available_providers()` and `kitwise/server.py` `handle` returns 500 `internal`. `http://example.com` still returns `None`. The amended task now says that raise is unavailable.

### Pass 2

Counts: high 0, medium 0, low 0, false 0, maybe-false 0.

The Quick lens reported no findings on the re-derived diff.

## Design Notes

Ollama's native chat API is the one local path. `POST {origin}/api/chat` with `format: "json"` returns `message.content`. The origin defaults to `http://127.0.0.1:11434` and may be `http` or `https` only when the host is `localhost`, `127.0.0.1`, or `::1`. A trailing slash is stripped before appending `/api/chat`. The model name is required because a hidden default would pretend a model exists. Cloud providers stay key-gated and are not treated as local.

The UI cannot know the origin without changing the `{available, reason}` object, so the privacy sentence does not include the URL.

Ollama does not call `_post_json`. Build an opener with `urllib.request.ProxyHandler({})` and open the loopback POST through that, so `http_proxy` cannot forward the body. Leave Anthropic and OpenAI on `_post_json`. Wrap `urlparse` so `ValueError` returns `None` and `available_providers()` does not raise.

## Verification

**Commands:**
- `python -m unittest tests.test_llm tests.test_cli tests.test_server tests.test_web_assets -v` -- expected: all pass, and the LLM tests still open no sockets
- `python scripts/check_readme.py` -- expected: exit 0
- `DO_NOT_TRACK=1 python -m kitwise evaluate --file examples/listings.txt --parser ollama --json` -- expected: exit 0, verdict matches `--parser rules`, each listing parser starts with `rules (fallback: ollama unavailable)` when `KITWISE_OLLAMA_MODEL` is unset

**Manual checks (if no CLI):**
- With `python -m kitwise serve`, the parser select shows Ollama disabled until `KITWISE_OLLAMA_MODEL` is set. Selecting it shows the on-machine privacy note. Rules hides that note. Anthropic still says listing text will be sent to Anthropic.
