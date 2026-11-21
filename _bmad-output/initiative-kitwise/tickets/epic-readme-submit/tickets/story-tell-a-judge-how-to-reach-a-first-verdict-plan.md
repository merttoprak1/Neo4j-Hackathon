---
title: 'Tell a judge how to reach a first verdict'
type: feature
ticket: '1'
created: '2026-11-22'
status: built
baseline_revision: '00cfcf0eae257dea76c7263734d919a2ac37768a'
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

**Problem:** A judge who clones the repo cannot yet follow a README to a first verdict, and nothing checks that a fresh build matches the committed store.

**Approach:** Put the required §13 headings at the top of `README.md` and keep `## For coding agents`. Add `## See the graph` with the two mermaid diagrams and `scripts/serve_bolt.sh`. Add `scripts/check_readme.py` and `scripts/smoke_fresh_clone.sh`. The full test suite must pass. Do not make the repo public, add topics, record the video, or submit on Devpost.

## Boundaries & Constraints

**Always:** The first line is `# KITWISE`. The first four `##` headings are `Use case`, `How it uses Relate`, `Setup and run`, and `Where the data lives`, in that order. The Mode line contains `single file`. `## See the graph` contains at least two mermaid blocks and the text `scripts/serve_bolt.sh`. The existing `## For coding agents` section stays. The smoke script clones this checkout, installs `requirements.txt` in a new venv, runs the tests, and compares a temp build's fingerprint with `python -m kitwise stats` on the committed store. `data/kitwise.rl` stays a clean tracked file.

**Never:** Do not change product code, goldens, or seed facts to make the README true. Do not make the GitHub repo public. Do not add GitHub topics. Do not record the video. Do not submit on Devpost. Do not commit `neo4j.env`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| README check | The finished `README.md` | `scripts/check_readme.py` prints `README OK` and exits 0 | A missing heading exits 1 with a clear message |
| Full suite | `python -m unittest discover -s tests` | Every test passes | A failure is fixed without editing a golden |
| Fresh clone | `bash scripts/smoke_fresh_clone.sh` | The temp build's fingerprint equals the committed store | A mismatch fails the script |
| Store file | `git status --porcelain data/kitwise.rl` | Prints nothing | A dirty store file fails the gate |
| Owner steps | The README | Public repo, topics, video, and Devpost are listed as owner steps | Performing them is out of this story |

</frozen-after-approval>

## Code Map

- `CODEX_SPEC.md` lines 2092–2163 — the README opening, the later section order, and the two mermaid diagrams. Copy the diagrams exactly into `## See the graph`.
- `CODEX_SPEC.md` lines 2165–2175 — `scripts/check_readme.py`. Print `README OK` only when every check holds.
- `CODEX_SPEC.md` lines 2384–2398 — `scripts/smoke_fresh_clone.sh`. Clone the local checkout that contains the script, not a hardcoded GitHub URL, so the gate covers this commit. Use a temp directory and delete it when finished.
- `README.md` — today it starts with `## For coding agents`. Move that section below the required headings. Do not delete the MCP or Bolt notes inside it.
- `data/kitwise.rl` — already tracked. Do not rebuild it unless the smoke script's temp build is the only new file, and that temp file is not committed.

## Tasks & Acceptance

**Execution:**
- [ ] `README.md` -- required headings first, then `## See the graph`, and keep `## For coding agents` -- list the owner steps and do not perform them
- [ ] `scripts/check_readme.py` -- the §13.2 checks -- print `README OK`
- [ ] `scripts/smoke_fresh_clone.sh` -- clone, install, test, and compare fingerprints -- do not leave the temp directory behind

**Acceptance Criteria:**
- Given `README.md`, when `scripts/check_readme.py` runs, then it prints `README OK`.
- Given the test suite, when `python -m unittest discover -s tests` runs, then every test passes.
- Given the smoke script, when it finishes, then the temp build's fingerprint equals the committed store.
- Given `data/kitwise.rl`, when `git status --porcelain data/kitwise.rl` runs, then it prints nothing.
- Given the README, when it is read, then the public repo, the topics `relate` and `relate-neo4j-hackathon`, the demo video, and the Devpost submit are named as owner steps and have not been done by this story.

## Implementation Notes

`DO_NOT_TRACK=1 .venv/bin/python scripts/check_readme.py` printed `README OK`. `python -m unittest discover -s tests` passed 83 tests. `bash scripts/smoke_fresh_clone.sh` printed `fingerprints match` (`f5a9d0e277134a38aa86ebd161e35ff3c28568d3ee793896ef4a73f746070c86`) and `temp directory removed`. `git status --porcelain data/kitwise.rl` printed nothing.

## Review Triage Log

- quick review, four findings. All patched.
- The smoke script now leaves the clone directory before deleting the temp tree, so macOS can remove it.
- The Use case no longer says any unresolved mention makes the whole kit UNKNOWN. A missing part still makes the kit NEEDS PARTS.
- The Demo now says the server opens on kit-b (NEEDS PARTS). Load example is the READY file.
- Limitations now say a mount hint has to be in the same phrase.

## Plan Change Log

## Review Triage Log

## Design Notes

The smoke script clones the local checkout because this commit may not be on the remote yet. A hardcoded `git clone` of GitHub `main` would test the previous pull request and miss this README. The script still uses `git clone`, a new venv, and `pip install -r requirements.txt`, which is what a judge does.

## Verification

**Commands:**
- `DO_NOT_TRACK=1 python scripts/check_readme.py` -- expected: prints `README OK`
- `DO_NOT_TRACK=1 python -m unittest discover -s tests` -- expected: all tests pass
- `DO_NOT_TRACK=1 bash scripts/smoke_fresh_clone.sh` -- expected: the fingerprints match and the temp directory is removed
- `git status --porcelain data/kitwise.rl` -- expected: no output
