---
type: epic
title: "The CLI prints the verdict"
parent: initiative-kitwise
covers: ["R5"]
sources: []
companions: ["CODEX_SPEC.md"]
after: []
refined: false
risk: medium
---

# The CLI prints the verdict

## Description

Thin slice of §14. Requirements are filled when this epic is refined. Parent: `_bmad-output/initiative-kitwise/initiative-kitwise.md`.

## Outcome

A person can run python -m kitwise evaluate and read the verdict for a demo kit or a pasted file.

## Done when

- The phase 4 gate prints kit-b ok, messy ok, example ok, unknown ok, listing flags ok, and exit 4 ok.
- tests/test_cli.py passes.
- This epic delivers the CLI part of R5 only.

## Boundaries

- Does not add HTTP routes or the web UI.
- Does not change verdict rules. epic-engine owns those.

## References

- parent — _bmad-output/initiative-kitwise/initiative-kitwise.md, Requirements
- spec — CODEX_SPEC.md §9 and §14 Phase 4
