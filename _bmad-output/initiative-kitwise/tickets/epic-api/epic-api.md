---
type: epic
title: "The local API returns the same verdict"
parent: initiative-kitwise
covers: ["R5"]
sources: []
companions: ["CODEX_SPEC.md"]
after: []
refined: true
risk: medium
---

# The local API returns the same verdict

## Description

Thin slice of §14. Requirements are filled when this epic is refined. Parent: `_bmad-output/initiative-kitwise/initiative-kitwise.md`.

## Outcome

A local client can POST listings and GET a demo kit, and receive the same verdict the engine computed. The page files do not exist yet.

## Requirements

- R1 (parent R5): The same verdict is available from the CLI, a local web UI with a graph view, and a JSON API, with no network after install.

## Constraints

- C1 (parent C2): The server is `http.server.HTTPServer`, one thread, bound to `127.0.0.1`. It opens one read-only store. It loads no page from the network.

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

## Notes

- Decision: 2026-11-21 — One story, and it is the tracer. The routes, the error codes, and the smoke test are one gate. `serve` is added here because the gate runs it. The page files stay with epic-web. The LLM transport stays with phase 7. `available_providers()` returns the §7.4 shape and does not call the network. No refactor sweep: there is one story.
