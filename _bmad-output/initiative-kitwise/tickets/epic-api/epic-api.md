---
type: epic
title: "The local API returns the same verdict"
parent: initiative-kitwise
covers: ["R5"]
sources: []
companions: ["CODEX_SPEC.md"]
after: []
refined: false
risk: medium
---

# The local API returns the same verdict

## Description

Thin slice of §14. Requirements are filled when this epic is refined. Parent: `_bmad-output/initiative-kitwise/initiative-kitwise.md`.

## Outcome

A local client can POST listings and GET a demo kit, and receive the same verdict the engine computed.

## Done when

- tests/test_server.py passes, including the 400 and 413 cases in the phase 5 task.
- scripts/smoke_api.py prints API smoke ok against 127.0.0.1.
- This epic delivers the API part of R5 only.

## Boundaries

- Does not draw the graph. epic-web owns the static UI.
- The server stays single-threaded.

## References

- parent — _bmad-output/initiative-kitwise/initiative-kitwise.md, Requirements
- spec — CODEX_SPEC.md §10 and §14 Phase 5
