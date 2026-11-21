---
type: epic
title: "Listing text resolves or stays UNKNOWN"
parent: initiative-kitwise
covers: ["R2"]
sources: []
companions: ["CODEX_SPEC.md"]
after: []
refined: false
risk: high
---

# Listing text resolves or stays UNKNOWN

## Description

Thin slice of §14. Requirements are filled when this epic is refined. Parent: `_bmad-output/initiative-kitwise/initiative-kitwise.md`.

## Outcome

A pasted listing becomes catalog products, or UNKNOWN with an ask-the-seller line and did-you-mean suggestions.

## Done when

- tests/test_parser.py passes the 26 §15.1 cases.
- parse_price("$1.1k obo") returns 1100.0 and the normalize example in the phase 2 gate holds.
- The phase 2 gate output is kept in the phase report.

## Boundaries

- Does not score compatibility or prices. epic-engine owns that.
- Does not call an LLM. epic-llm-extract owns the optional extract path.

## References

- parent — _bmad-output/initiative-kitwise/initiative-kitwise.md, Requirements
- spec — CODEX_SPEC.md §7 and §15.1
- spec — CODEX_SPEC.md §14 Phase 2
