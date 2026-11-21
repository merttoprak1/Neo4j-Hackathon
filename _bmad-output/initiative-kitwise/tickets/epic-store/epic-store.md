---
type: epic
title: "The committed store matches a fresh build"
parent: initiative-kitwise
covers: ["R4"]
sources: []
companions: ["CODEX_SPEC.md"]
after: []
refined: true
risk: high
---

# The committed store matches a fresh build

## Description

The seed files and the §6.2 and §6.3 Cypher are copied exactly, then the build script writes `data/kitwise.rl`. Build step 12 parses the 14 seed listings, so this epic includes that much of the rules parser. epic-parser adds the §15.1 tests and must not rewrite the build Cypher. epic-engine later adds the §8.3 text to the same queries.py. A second build into a temp file has the same content fingerprint, and a read-only store refuses a write. Parent: `_bmad-output/initiative-kitwise/initiative-kitwise.md`.

## Outcome

A judge who clones the repo can open one committed store and see 564 nodes and 815 relationships, matching a fresh build.

## Requirements

- R1 (parent R4): The committed store data/kitwise.rl has 564 nodes and 815 relationships, and a fresh build has the same content fingerprint.

## Constraints

- C1 (parent C1): The seed JSON and the build and inspection Cypher are copied exactly from CODEX_SPEC.md §5, §6.2, and §6.3.

## Done when

- The phase 1 gate prints `[{"nodes":564,"relationships":815}]` and the §4.5 label counts.
- `python -m unittest tests.test_store` passes, including equal fingerprints and a refused read-only write.
- Story 2.3 creates `data/kitwise.rl`. The git commit of that story tracks the file. epic-readme-submit only checks that the tracked file is clean.

## Boundaries

- Does not complete the rules parser, the evaluation Cypher, or any verdict. epic-parser owns §7. epic-engine owns §8.
- The rules parser here is what build step 12 needs to parse the 14 seed listings. The §15.1 golden suite is epic-parser. Evaluation Cypher is epic-engine, added without rewriting §6.2 or §6.3.

## References

- parent — _bmad-output/initiative-kitwise/initiative-kitwise.md, Requirements R4
- spec — CODEX_SPEC.md §4.5, §5, §6, §14 Phase 1

## Notes

- Decision: 2026-11-21 — The tracer is story 3, the phase 1 gate a person can count. It is third because it cannot run until the seed files and the build Cypher exist. Stories 1 and 2 share no files and can be built in parallel. A refactor sweep was not added: this epic has three stories.
