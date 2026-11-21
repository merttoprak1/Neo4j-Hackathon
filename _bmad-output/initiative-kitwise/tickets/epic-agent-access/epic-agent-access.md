---
type: epic
title: "Judges can open the store over MCP and Bolt"
parent: initiative-kitwise
covers: ["R6"]
sources: []
companions: ["CODEX_SPEC.md"]
after: []
refined: true
risk: medium
---

# Judges can open the store over MCP and Bolt

## Description

Thin slice of §14. Requirements are filled when this epic is refined. Parent: `_bmad-output/initiative-kitwise/initiative-kitwise.md`.

## Outcome

A judge with the relate CLI can query the committed store over MCP and see Bolt 5.4 on localhost. Without that CLI, the saved Browser queries still run through the app's read-only store.

## Requirements

- R1 (parent R6): A judge can inspect the committed store read-only with the relate CLI, over MCP, and in Neo4j Browser over Bolt on 127.0.0.1.

## Constraints

- C1 (parent C2): Bolt and MCP listen on 127.0.0.1 only. No real Neo4j push is run. neo4j-viz is not installed. neo4j.env is not committed.

## Done when

- The phase 8 gate prints MCP ok, Bolt ok: version 5.4, bolt gate ok, scripts ok, and dry-run ok when the relate CLI is installed.
- tests/test_browser_queries.py passes the §15.6 row counts.
- No real Neo4j push is run, and neo4j-viz is not installed.

## Boundaries

- Does not bind a host other than 127.0.0.1.
- Does not put real credentials in the repo. neo4j.env stays untracked.

## References

- parent — _bmad-output/initiative-kitwise/initiative-kitwise.md, Requirements
- spec — CODEX_SPEC.md §12 and §14 Phase 8
- spec — CODEX_SPEC.md §15.6

## Notes

- Decision: 2026-11-21 — One story, and it is the tracer. The scripts, the saved queries, and the dry-run fixture are one gate. The relate CLI is not installed here, so the MCP, Bolt, and dry-run lines are skipped and recorded. The seven Browser queries still run through Store. The README MCP section is written here and phase 9 must keep it. No refactor sweep: there is one story.
