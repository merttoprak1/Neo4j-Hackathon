---
type: epic
title: "Package boots on Relate 1.2.0"
parent: initiative-kitwise
covers: ["R9"]
sources: []
companions: ["CODEX_SPEC.md"]
after: []
refined: false
risk: low
---

# Package boots on Relate 1.2.0

## Description

The repo has a kitwise package, requirements.txt pinned to relate-db==1.2.0, an Apache-2.0 license, and an empty tests folder. This is the platform baseline the later epics import. Parent: `_bmad-output/initiative-kitwise/initiative-kitwise.md`.

## Outcome

A developer on Python 3.9 or newer can import Relate 1.2.0 and run RETURN 1 in memory.

## Done when

- `python -c "import relate; print(relate.__version__)"` prints 1.2.0.
- An in-memory `RETURN 1` returns `[{'ok': 1}]`.
- The phase 0 gate commands have been run and their output kept in the phase report.

## Boundaries

- Does not build the store, the parser, or any product behavior. Those belong to the later epics.
- The relate CLI may be absent. The gate records that and later epics use `python -m kitwise query`.

## References

- parent — _bmad-output/initiative-kitwise/initiative-kitwise.md, Requirements R9
- spec — CODEX_SPEC.md §14 Phase 0
