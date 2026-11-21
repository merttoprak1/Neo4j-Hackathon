---
title: 'Make the 26 listing goldens pass'
type: feature
ticket: '1'
created: '2026-11-21'
status: built
baseline_revision: '272dd18ed1f4dbd82214bd32fed8a267c8a5b541'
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

**Problem:** The rules parser already runs inside the store build, but nothing checks it against the 26 §15.1 cases, and pasted text cannot be split into listings.

**Approach:** Copy the §15.1 fence into `tests/golden/parsed_listings.json`. Add `split_listings` from §7.5. Add `tests/test_parser.py` for the 26 cases and the phase 2 examples. Change `parser_rules.py` only if a case fails, and never by editing the golden or the §7.1 constants.

## Boundaries & Constraints

**Always:** The golden file bytes equal the §15.1 fence. `L*` cases use `raw_text` from `data/seed/listings.json`. `E*` cases use the `raw_text` in the golden. Offers are compared as `[product_id, includes]`. Unresolved mentions are compared as `[text, kind_hint, reason, candidates, suggestions]`. `split_listings(text)` splits on lines that are only three or more dashes, drops empty blocks, and returns `{"id": "P1", "raw_text": ...}` onward.

**Never:** Do not edit `CODEX_SPEC.md`, the seed JSON, or the golden to make a test pass. Do not add the evaluation engine, sentence templates, or an LLM parser.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| 26 goldens | Each case parsed with the store vocabulary | Price, excluded, offers, and unresolved match §15.1 | A mismatch fails the test. The golden is not edited |
| Price example | `parse_price("$1.1k obo")` | `1100.0` | A different number fails the test |
| Token example | `suggestion_tokens("a 16-50mm kit lens")` | `["16-50"]` | A different list fails the test |
| Normalize example | `normalize("Sony α6400 f/1.8 50 mm")` | `"sony a6400 f1.8 50mm"` | A different string fails the test |
| Pasted split | Text with a line of only dashes, plus an empty block | Non-empty blocks only, ids `P1`, `P2`, … | An empty block or a wrong id fails the test |

</frozen-after-approval>

## Code Map

- `CODEX_SPEC.md` lines 2416–2444 — the §15.1 JSON fence. Copy that body to `tests/golden/parsed_listings.json`. 26 cases, `L01`–`L14` and `E1`–`E12`.
- `CODEX_SPEC.md` line 1046 — `split_listings`. The regex is `^\s*-{3,}\s*$` with multiline. It does not take a vocabulary argument, so it returns id and raw text, and does not parse.
- `kitwise/parser_rules.py` — `parse_listing`, `parse_price`, `suggestion_tokens`, and `normalize` already exist. A check against all 26 cases matched before this plan. `split_listings` does not exist yet. Do not rewrite the §7.1 constants.
- `data/seed/listings.json` — source of `raw_text` for the `L*` cases. Do not edit it.
- `data/kitwise.rl` — `Vocabulary.from_store` needs this store. The tests open it read-only.

## Tasks & Acceptance

**Execution:**
- [ ] `tests/golden/parsed_listings.json` -- copy the §15.1 fence body exactly -- do not re-serialize it
- [ ] `kitwise/parser_rules.py` -- add `split_listings` -- leave the §7.1 constants unchanged
- [ ] `tests/test_parser.py` -- the 26 cases plus the four examples -- a failure is a parser bug, not a golden edit

**Acceptance Criteria:**
- Given the golden file, when it is compared with the §15.1 fence, then the texts are equal.
- Given each of the 26 cases, when it is parsed, then price, excluded, offers, and unresolved match the golden.
- Given `"$1.1k obo"`, `"a 16-50mm kit lens"`, and `"Sony α6400 f/1.8 50 mm"`, when the three helpers run, then the results are `1100.0`, `["16-50"]`, and `"sony a6400 f1.8 50mm"`.
- Given pasted text with a dash separator and an empty block, when `split_listings` runs, then only the non-empty blocks remain and their ids are `P1`, `P2`, and so on.

## Implementation Notes

A pre-check of the current parser against all 26 cases failed none. `parse_price("$1.1k obo")`, the token example, and the normalize example already match. The new code is the golden file, `split_listings`, and the test.

`DO_NOT_TRACK=1 .venv/bin/python -m unittest tests.test_parser -v` passed 5 tests. The §15.1 byte check printed `golden ok`.

## Plan Change Log

## Review Triage Log

- quick review, one finding. Verdict medium. `tests/test_parser.py` read the golden and the seed with the locale encoding, so a Python 3.9 run under a non-UTF-8 locale would fail on `α`, `€`, and the L11 emoji. Patched: both reads use `encoding="utf-8"`. Re-ran the 5 tests, including `LANG=C`, and they passed.

## Design Notes

The current parser matched the goldens, so this story should not need a parser rewrite. If a test fails after the golden is copied, fix `parser_rules.py` and leave the golden alone.

## Verification

**Commands:**
- `DO_NOT_TRACK=1 python -m unittest tests.test_parser -v` -- expected: all tests pass
- `python3 -c "import pathlib,re; t=pathlib.Path('CODEX_SPEC.md').read_text(); c=t[t.find('### 15.1'):]; f=chr(96)*3; body=re.search(f+'json\\n(.*?)'+f, c, re.S).group(1); assert pathlib.Path('tests/golden/parsed_listings.json').read_text()==body; print('golden ok')"` -- expected: prints `golden ok`
