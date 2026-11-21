---
type: epic
title: "Cypher returns the kit verdict and the cheapest fix"
parent: initiative-kitwise
covers: ["R1", "R3"]
sources: []
companions: ["CODEX_SPEC.md"]
after: []
refined: true
risk: high
---

# Cypher returns the kit verdict and the cheapest fix

## Description

Thin slice of §14. Requirements are filled when this epic is refined. Parent: `_bmad-output/initiative-kitwise/initiative-kitwise.md`.

## Outcome

For a parsed kit, Cypher says whether it is ready, what is missing, the cheapest fix, and the evidence path. The CLI does not print that report yet.

## Requirements

- R1 (parent R1): Pasted used-camera listings produce a kit verdict of READY, NEEDS_PARTS, UNKNOWN, or NO_BODY from the graph, including what is missing, the cheapest fix, and what to ask the seller.
- R2 (parent R3): Each body is checked for lens, battery, charging, and memory card, including whether an SD card is fast enough for that body's standard 4K.

## Constraints

- C1 (parent C1): The §8.3 Cypher and the §15.2–§15.5 goldens are copied exactly and are never edited to make a test pass. The §6.2 and §6.3 constants stay unchanged.

## Done when

- tests/test_engine.py passes the eight kit goldens, the evidence golden, the pasted-text cases, and the kit-b graph golden.
- The phase 3 adapter query returns the two EF-EOS R adapters, cheapest first.
- No golden file was edited to obtain that result.

## Boundaries

- Does not print the CLI report or serve HTTP. epic-cli and epic-api own those surfaces.
- Does not change the seed or the build Cypher. epic-store owns those.

## References

- parent — _bmad-output/initiative-kitwise/initiative-kitwise.md, Requirements
- spec — CODEX_SPEC.md §8 and §15.2–§15.5
- spec — CODEX_SPEC.md §14 Phase 3

## Notes

- Decision: 2026-11-21 — One story, and it is the tracer. The eight kit goldens, the evidence golden, the pasted-text cases, the kit-b graph, and the adapter query are one gate. No refactor sweep: there is one story.
