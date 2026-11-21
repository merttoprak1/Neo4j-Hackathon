---
type: epic
title: "The CLI prints the verdict"
parent: initiative-kitwise
covers: ["R5"]
sources: []
companions: ["CODEX_SPEC.md"]
after: []
refined: true
risk: medium
---

# The CLI prints the verdict

## Description

Thin slice of §14. Requirements are filled when this epic is refined. Parent: `_bmad-output/initiative-kitwise/initiative-kitwise.md`.

## Outcome

A person can run python -m kitwise evaluate and read the verdict for a demo kit or a pasted file. The web UI and the HTTP API do not exist yet.

## Requirements

- R1 (parent R5): The same verdict is available from the CLI, a local web UI with a graph view, and a JSON API, with no network after install.

## Constraints

- C1 (parent C1): The text report uses the §8.6 sentences. This epic does not change the engine, the goldens, or the example files that already match §9.3.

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

## Notes

- Decision: 2026-11-21 — One story, and it is the tracer. `kits`, `evaluate`, and `parse` are the remaining commands this gate runs. `serve` waits for the API epic because it needs `server.py`. `stats` and `query` already exist. No refactor sweep: there is one story.
