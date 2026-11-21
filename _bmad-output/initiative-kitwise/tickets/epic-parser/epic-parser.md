---
type: epic
title: "Listing text resolves or stays UNKNOWN"
parent: initiative-kitwise
covers: ["R2"]
sources: []
companions: ["CODEX_SPEC.md"]
after: []
refined: true
risk: high
---

# Listing text resolves or stays UNKNOWN

## Description

Thin slice of §14. Requirements are filled when this epic is refined. Parent: `_bmad-output/initiative-kitwise/initiative-kitwise.md`.

## Outcome

A pasted listing becomes catalog products, or an unresolved mention with candidates and did-you-mean suggestions. The ask-the-seller sentence is epic-engine.

## Requirements

- R1 (parent R2): A mention that does not resolve to exactly one catalog product is UNKNOWN, with an ask-the-seller line and did-you-mean suggestions checked against the kit.

## Constraints

- C1 (parent C1): `tests/golden/parsed_listings.json` is copied from §15.1 and is never edited to make a test pass. The §7.1 constants stay as copied.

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

## Notes

- Decision: 2026-11-21 — One story, and it is the tracer. The 26 goldens, `split_listings`, and the phase 2 examples are one gate. This epic's part of R2 is the unresolved mention, its candidates, and its suggestions. The ask-the-seller sentence is epic-engine. No refactor sweep: there is one story.
