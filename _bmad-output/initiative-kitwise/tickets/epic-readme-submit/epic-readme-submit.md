---
type: epic
title: "A fresh clone passes and the README tells a judge how to run it"
parent: initiative-kitwise
covers: ["R7", "R8"]
sources: []
companions: ["CODEX_SPEC.md"]
after: []
refined: true
risk: medium
---

# A fresh clone passes and the README tells a judge how to run it

## Description

Thin slice of §14. Requirements are filled when this epic is refined. Parent: `_bmad-output/initiative-kitwise/initiative-kitwise.md`.

## Outcome

A judge follows the README, installs one dependency, and reaches a first verdict offline. Making the repo public, the topics, the video, and the Devpost submit stay owner steps.

## Requirements

- R1 (parent R7): Every §14 phase gate passes in order, and the §15 goldens pass without editing the expectations or the seed facts.
- R2 (parent R8): The README has the required headings and a judge can follow it to a first result; making the repo public, the GitHub topics, the demo video, and the Devpost submit stay owner steps.

## Constraints

- C1: Keep the `## For coding agents` section that phase 8 wrote. Do not change product behavior, goldens, or seed facts to satisfy the README.

## Done when

- python scripts/check_readme.py prints README OK.
- python -m unittest discover -s tests passes.
- scripts/smoke_fresh_clone.sh rebuilds to the committed store's fingerprint.

## Boundaries

- Does not make the repo public, add GitHub topics, record the video, or submit on Devpost. Those stay owner steps listed in the README.
- Does not change product behavior to satisfy the README.

## References

- parent — _bmad-output/initiative-kitwise/initiative-kitwise.md, Requirements
- spec — CODEX_SPEC.md §13, §16, §17, and §14 Phase 9

## Notes

- Decision: 2026-11-21 — One story, and it is the tracer. The README check, the full test suite, and the fresh-clone fingerprint are one gate. Owner submission steps are listed and not performed. No refactor sweep: there is one story.
