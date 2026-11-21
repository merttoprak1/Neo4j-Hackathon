---
type: epic
title: "Package boots on Relate 1.2.0"
parent: initiative-kitwise
covers: ["R9"]
sources: []
companions: ["CODEX_SPEC.md"]
after: []
refined: true
risk: low
---

# Package boots on Relate 1.2.0

## Description

The repo has a kitwise package, requirements.txt pinned to relate-db==1.2.0, an Apache-2.0 license, and an empty tests folder. This is the platform baseline the later epics import. Parent: `_bmad-output/initiative-kitwise/initiative-kitwise.md`.

## Outcome

A developer on Python 3.9 or newer can import Relate 1.2.0 and run RETURN 1 in memory.

## Requirements

- R1 (parent R9): On Python 3.9 or newer, relate-db 1.2.0 imports and RETURN 1 runs in memory.

## Constraints

- C1 (parent C2): The only dependency is relate-db==1.2.0. Package modules start with `from __future__ import annotations` and stay on Python 3.9.

## Done when

- `python -c "import relate; print(relate.__version__)"` prints 1.2.0.
- An in-memory `RETURN 1` returns `[{'ok': 1}]`.
- The phase 0 gate commands have been run and their output kept in the phase report.

## Boundaries

- Does not build the store, the parser, the evaluation engine, or cli.py. Those belong to the later epics.
- `__main__.py` must not import cli.py. That import arrives with epic-cli. Importing the kitwise package must succeed without it.
- The relate CLI may be absent. The gate records that. epic-store adds `python -m kitwise query`.

## References

- parent — _bmad-output/initiative-kitwise/initiative-kitwise.md, Requirements R9
- spec — CODEX_SPEC.md §3 and §14 Phase 0

## Notes

- Decision: 2026-11-21 — One story, and it is the tracer. The epic is one session: the pin, the license, the ignore file, and the package skeleton. Splitting those was declined. No refactor sweep: there is one story.
