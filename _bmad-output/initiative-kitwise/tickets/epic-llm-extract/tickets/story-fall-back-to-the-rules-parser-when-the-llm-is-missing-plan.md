---
title: 'Fall back to the rules parser when the LLM is missing'
type: feature
ticket: '1'
created: '2026-11-21'
status: built
baseline_revision: 'ee4caf7d2d0e7f82796b1f2298af3a45e9f9c8fc'
route: full
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** `--parser anthropic` is rejected, so a missing API key cannot fall back to the rules parser and say so.

**Approach:** Finish `parser_llm.py` from §7.4. Keep `available_providers()`. Tests monkeypatch the HTTP call and make no network calls. The CLI and the API accept `anthropic` and `openai`. With no key, `evaluate --parser anthropic` returns the rules verdict and each listing's `parser` starts with `rules (fallback`.

## Boundaries & Constraints

**Always:** Transport is `urllib.request` with a 30-second timeout and no SDK. The system prompt is the §7.4 text. Price comes from `PRICE_RE`. A missing provider, a network error, an HTTP error, bad JSON, or a schema error returns the rules parse with `parser` set to `rules (fallback: <provider> unavailable)` or `rules (fallback: <provider> failed: <ExceptionClass>)`. The Anthropic model defaults to `claude-opus-5-5`. OpenAI has no default model.

**Never:** Do not let the model decide compatibility, missing parts, or price. Do not make a real network call in tests or in the phase 7 gate. Do not edit the goldens or the rules parser's constants. Do not replace `available_providers()`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Anthropic success | A monkeypatched 200 response | The request URL, headers, and model `claude-opus-5-5` match §7.4, and mentions resolve through the catalog | A real socket fails the test |
| Code fence | The model wraps JSON in a Markdown fence | `validate_items` still reads the object | A fence left in place fails the test |
| Schema error | An item with an unknown kind | The rules parse is returned and `parser` names the failure | A raised exception fails the test |
| No key | `ANTHROPIC_API_KEY` unset | Every listing parser starts with `rules (fallback` and the verdict matches the rules parser | A network call fails the gate |
| OpenAI model | `OPENAI_API_KEY` set and `KITWISE_OPENAI_MODEL` unset | `available_providers()` says openai is unavailable and the reason names `KITWISE_OPENAI_MODEL` | Treating a key alone as enough fails the test |

</frozen-after-approval>

## Code Map

- `CODEX_SPEC.md` lines 991–1040 — `kitwise/parser_llm.py`. `available_providers()` is already there. Add the system prompt, `validate_items`, `parse_listing_from_items`, `parse_listing_llm`, and the urllib transport.
- `CODEX_SPEC.md` lines 2331–2345 — `tests/test_llm.py` and the phase 7 gate. The gate runs `evaluate --file examples/listings.txt --parser anthropic` with `ANTHROPIC_API_KEY` unset.
- `kitwise/cli.py` — `--parser` currently accepts `rules` only. Accept `anthropic` and `openai`, and call `parse_listing_llm` for those names. `rules` stays on `parse_listing`.
- `kitwise/server.py` — a posted `parser` of `anthropic` or `openai` currently still parses with rules and labels the listing `rules`. Use the same fallback string the CLI uses.
- `kitwise/parser_rules.py` — the fallback calls `parse_listing`. Do not change its constants.

## Tasks & Acceptance

**Execution:**
- [ ] `kitwise/parser_llm.py` -- the §7.4 extract path and fallback -- keep `available_providers()` and make no call unless a test stubs it
- [ ] `kitwise/cli.py` and `kitwise/server.py` -- accept `anthropic` and `openai` -- a missing key falls back and says so
- [ ] `tests/test_llm.py` -- success, fence stripping, schema error, no key, timeout, bad JSON, and the missing OpenAI model -- monkeypatch HTTP, do not open a socket

**Acceptance Criteria:**
- Given no `ANTHROPIC_API_KEY`, when `evaluate --file examples/listings.txt --parser anthropic --json` runs, then every listing `parser` starts with `rules (fallback` and the verdict equals the rules-parser verdict.
- Given a stubbed Anthropic 200, when a listing is parsed, then the request uses `https://api.anthropic.com/v1/messages`, header `anthropic-version: 2023-06-01`, and model `claude-opus-5-5`.
- Given a fenced or invalid model payload, when it is validated, then a fence is stripped and a schema error falls back instead of raising out of `parse_listing_llm`.
- Given `OPENAI_API_KEY` set and no `KITWISE_OPENAI_MODEL`, when `available_providers()` runs, then openai is unavailable and the reason names `KITWISE_OPENAI_MODEL`.
- Given the test run, when it finishes, then it made no network call.

## Implementation Notes

`DO_NOT_TRACK=1 .venv/bin/python -m unittest tests.test_llm -v` passed 10 tests. The phase 7 gate, with `ANTHROPIC_API_KEY` unset, printed `fallback ok` and verdict `READY`.

## Review Triage Log

- quick review, two findings.
- Patched: a not-included alias match now still records `unknown_variant` and `ambiguous` mentions. Only the offer is replaced by an exclusion, which is what §7.4 says.
- Declined: a not-included body with no alias is not recorded as unresolved. §7.4 records `no_match` for an included body or lens, and excludes a not-included lens. It does not make a refused unknown body into an ask-the-seller question.
- Also updated `test_missing_pages_and_unknown_paths`: the four web files now exist, so those routes return 200. Unknown paths stay 404.

## Plan Change Log

## Review Triage Log

## Design Notes

`available_providers()` already matches §7.4, including the missing OpenAI model. This story adds the transport beside it. The CLI today exits 2 for `--parser anthropic`. The gate cannot pass until that changes. The API must use the same fallback string, or a posted Anthropic request would still be labeled `rules` and hide the failure.

## Verification

**Commands:**
- `DO_NOT_TRACK=1 python -m unittest tests.test_llm -v` -- expected: all tests pass, and none open a socket
- `DO_NOT_TRACK=1 env -u ANTHROPIC_API_KEY python -m kitwise evaluate --file examples/listings.txt --parser anthropic --json` -- expected: every listing `parser` starts with `rules (fallback` and the command prints `fallback ok` when checked as in the phase 7 gate
