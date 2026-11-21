#!/usr/bin/env bash
# Serve data/kitwise.rl over Bolt so Neo4j Browser can draw it. Local only (127.0.0.1), read-only.
set -euo pipefail
cd "$(dirname "$0")/.."
export DO_NOT_TRACK=1
PORT="${1:-7687}"
echo "Neo4j Browser: open https://browser.neo4j.io (or Neo4j Desktop) and connect to bolt://localhost:${PORT}"
echo "Login: relate / kitwise-demo  (a local demo login; the server only listens on 127.0.0.1)"
echo "Then paste a query from docs/browser-queries.cypher. Stop with Ctrl+C."
exec relate serve --database ./data/kitwise.rl --read-only --bolt "${PORT}" --auth relate:kitwise-demo
