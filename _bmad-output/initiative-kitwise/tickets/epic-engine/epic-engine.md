---
type: epic
title: "Cypher returns the kit verdict and the cheapest fix"
parent: initiative-kitwise
covers: ["R1", "R3"]
sources: []
companions: ["CODEX_SPEC.md"]
after: []
refined: false
risk: high
---

# Cypher returns the kit verdict and the cheapest fix

## Description

Thin slice of §14. Requirements are filled when this epic is refined. Parent: `_bmad-output/initiative-kitwise/initiative-kitwise.md`.

## Outcome

For a parsed kit, Cypher says whether it is ready, what is missing, the cheapest fix, and the evidence path.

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
