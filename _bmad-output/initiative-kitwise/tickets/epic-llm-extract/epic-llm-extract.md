---
type: epic
title: "LLM extraction falls back to the rules parser"
parent: initiative-kitwise
covers: ["R10"]
sources: []
companions: ["CODEX_SPEC.md"]
after: []
refined: true
risk: low
---

# LLM extraction falls back to the rules parser

## Description

Thin slice of §14. Requirements are filled when this epic is refined. Parent: `_bmad-output/initiative-kitwise/initiative-kitwise.md`.

## Outcome

With no API key, asking for the Anthropic parser still returns the rules verdict and says the LLM path fell back. The model never decides compatibility or price.

## Requirements

- R1 (parent R10): With no API key, evaluation still returns the rules-parser verdict and says the LLM path fell back.

## Constraints

- C1 (parent C3): The LLM may only extract mentions, through urllib. Any failure falls back to the rules parser. Price always comes from the regex. Tests make no network calls.

## Done when

- tests/test_llm.py passes with no network calls.
- The phase 7 gate prints fallback ok.
- A failed or missing LLM never changes a compatibility verdict.

## Boundaries

- Does not let the model decide compatibility, price, or missing parts.
- Does not require an API key to pass the gate.

## References

- parent — _bmad-output/initiative-kitwise/initiative-kitwise.md, Requirements
- spec — CODEX_SPEC.md §7.4 and §14 Phase 7

## Notes

- Decision: 2026-11-21 — One story, and it is the tracer. The success path, the schema checks, and the no-key fallback are one gate. `available_providers()` already exists and is not replaced. No refactor sweep: there is one story.
