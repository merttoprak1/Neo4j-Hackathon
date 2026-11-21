---
type: epic
title: "The web UI shows the verdict and the graph path"
parent: initiative-kitwise
covers: ["R5"]
sources: []
companions: ["CODEX_SPEC.md"]
after: []
refined: false
risk: medium
---

# The web UI shows the verdict and the graph path

## Description

Thin slice of §14. Requirements are filled when this epic is refined. Parent: `_bmad-output/initiative-kitwise/initiative-kitwise.md`.

## Outcome

A person can open the local page, see kit-b as NEEDS PARTS, and light the adapter path in the graph.

## Done when

- tests/test_web_assets.py passes.
- The §11.8 checklist is walked on a running server and each item is reported.
- No request from the page leaves 127.0.0.1.

## Boundaries

- Does not load a CDN or a graph library.
- Does not change the report JSON. epic-engine owns that shape.

## References

- parent — _bmad-output/initiative-kitwise/initiative-kitwise.md, Requirements
- spec — CODEX_SPEC.md §11 and §14 Phase 6
