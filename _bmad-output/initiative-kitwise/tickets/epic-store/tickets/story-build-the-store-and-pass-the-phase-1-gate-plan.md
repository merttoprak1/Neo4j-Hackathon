---
title: 'Build the store and pass the phase 1 gate'
type: feature
ticket: '3'
created: '2026-11-21'
status: built
baseline_revision: 'a993d5ed6f3d6ab3d41d5723dc6f820a6d496802'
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

**Problem:** The seed files and the Cypher constants exist, but nothing builds `data/kitwise.rl`. A person cannot yet count 564 nodes and 815 relationships.

**Approach:** Add the store wrapper, the build script, enough of the rules parser to parse the 14 seed listings, and the `stats` and `query` commands. Run the build. The phase 1 gate and `tests/test_store.py` are the proof. Commit `data/kitwise.rl` with this story.

## Boundaries & Constraints

**Always:** Follow the §6.1 write order. Build into a temp file whose name ends in `.rl`, then replace the target. `SCHEMA_STATEMENTS` and the 27 existing Cypher constants stay byte-for-byte. The §7.1 constant block is copied exactly. `ALIAS_VOCABULARY` and `BRAND_KEYWORDS` are added to `queries.py` the same way as the other `// NAME` constants, because `Vocabulary.from_store` calls them. `python -m kitwise stats` and `python -m kitwise query` open the store read-only.

**Never:** Do not edit the seed JSON or `CODEX_SPEC.md`. Do not add the rest of §8.3, `test_parser.py`, or the §15.1 golden file. Do not run a write through the read-only app path. Do not reformat existing Cypher strings.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Fresh build | `python scripts/build_graph.py --force` | `data/kitwise.rl` exists and stdout JSON has 564 nodes and 815 relationships | A bad `--out` suffix or an existing target without `--force` exits 2 |
| Label counts | The totals and label queries | Labels match the §4.5 table, including Product 105 and Alias 391 | A mismatch fails the test |
| Fingerprint | Two builds into temp `.rl` files, and one more against the committed store | All three fingerprints are equal | A difference fails the test |
| Read-only write | `Store` opened read-only | A `CREATE` raises | A successful write fails the test |
| Stats and query | `python -m kitwise stats` and `python -m kitwise query` | Stats JSON and the query envelope both report 564 and 815 | A missing store exits 3 |

</frozen-after-approval>

## Code Map

- `CODEX_SPEC.md` §4.5, lines 353–376 — the label and relationship counts the test asserts. Totals are 564 and 815.
- `CODEX_SPEC.md` §6.1, lines 632–657 — `scripts/build_graph.py`. Step 12 loads `Vocabulary` and parses each seed listing. Steps 13–16 write the parse result. Step 17 writes the kits.
- `CODEX_SPEC.md` §6.4, lines 855–868 — `kitwise/store.py`.
- `CODEX_SPEC.md` §7.1–§7.3, lines 876–979 — `kitwise/parser_rules.py`. Copy the constant fence exactly. Implement `normalize`, `suggestion_tokens`, `Vocabulary`, and `parse_listing`. Skip §7.5. Phase 2 adds the golden tests.
- `CODEX_SPEC.md` lines 1107–1121 — only `ALIAS_VOCABULARY` and `BRAND_KEYWORDS`. Add them to `kitwise/queries.py`. Leave `LIST_KITS` and everything after it for epic-engine.
- `CODEX_SPEC.md` §9.1 — this story implements `stats` and `query` only. `kitwise/__main__.py` must call `cli.main`, or the gate command cannot run. The bootstrap stub did not import `cli` because `cli.py` did not exist yet.
- `data/seed/catalog.json`, `data/seed/listings.json`, and the 28 constants already in `kitwise/queries.py` — read them, do not rewrite them.
- `data/kitwise.rl` does not exist yet. `.gitignore` ignores `data/.building-*.rl` and does not ignore the finished store.

## Tasks & Acceptance

**Execution:**
- [ ] `kitwise/queries.py` -- append `ALIAS_VOCABULARY` and `BRAND_KEYWORDS` only -- existing constants stay unchanged
- [ ] `kitwise/parser_rules.py` -- §7.1 constants copied exactly, plus the §7.2 parser the build calls -- no §15.1 tests
- [ ] `kitwise/store.py` -- the §6.4 wrapper -- read-only is the default
- [ ] `scripts/build_graph.py` -- the §6.1 contract, including the temp `.rl` file and `--force` -- stdout is the sorted JSON summary
- [ ] `kitwise/cli.py` and `kitwise/__main__.py` -- `stats` and `query` only -- a missing store exits 3
- [ ] `tests/test_store.py` -- §4.5 counts, equal fingerprints, refused read-only write -- then run `python scripts/build_graph.py --force` so `data/kitwise.rl` exists

**Acceptance Criteria:**
- Given the build script with `--force`, when it finishes, then `data/kitwise.rl` exists and the summary has 564 nodes and 815 relationships.
- Given that store, when the label query runs, then every count matches §4.5.
- Given two temporary builds and the committed store, when their fingerprints are compared, then all three are equal.
- Given a read-only `Store`, when a `CREATE` is run, then it raises.
- Given `python -m kitwise stats` and `python -m kitwise query`, when the store exists, then both report 564 and 815.

## Implementation Notes

The relate CLI is not installed. The two envelope gates ran through `python -m kitwise query`. `python -m kitwise stats` and the totals query both reported 564 nodes and 815 relationships. The label counts match §4.5. Fingerprint `f5a9d0e277134a38aa86ebd161e35ff3c28568d3ee793896ef4a73f746070c86`. `tests.test_store` passed 6 tests. A read-only `CREATE` raises `relate.OperationalError`.

## Plan Change Log

## Review Triage Log

- quick review reported no findings. The build reports 564 nodes and 815 relationships, the label counts match §4.5, and the six store tests passed.

## Design Notes

The node count includes listings, offers, unresolved mentions, and suggestions. A parser that only loads the catalog cannot reach 564. The two vocabulary queries are the part of §8.3 the build calls. Copying them now, and leaving the rest, is what lets epic-engine add §8.3 later without rewriting §6.2 or §6.3.

The relate CLI is not installed here. The phase 1 gate's two `relate --mode envelope` lines are the same Cypher as `python -m kitwise query`. Run those through `query` when `relate` is absent, and record which path ran.

## Verification

**Commands:**
- `DO_NOT_TRACK=1 python scripts/build_graph.py --force` -- expected: stdout JSON has `"nodes": 564` and `"relationships": 815`
- `DO_NOT_TRACK=1 python -m kitwise stats` -- expected: the same two counts
- `DO_NOT_TRACK=1 python -m kitwise query "CALL () { MATCH (n) RETURN count(n) AS nodes } CALL () { MATCH ()-[r]->() RETURN count(r) AS relationships } RETURN nodes, relationships"` -- expected: a row with nodes 564 and relationships 815
- `DO_NOT_TRACK=1 python -m unittest tests.test_store -v` -- expected: all tests pass
