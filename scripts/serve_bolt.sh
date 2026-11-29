#!/usr/bin/env bash
# Serve a KITWISE store over Bolt so Neo4j Browser can draw it. Local only (127.0.0.1), read-only.
#   bash scripts/serve_bolt.sh            cameras:  data/kitwise.rl on port 7687
#   bash scripts/serve_bolt.sh 7688 pc    PC parts: data/pc.rl on port 7688
set -euo pipefail
cd "$(dirname "$0")/.."
export DO_NOT_TRACK=1
PORT="${1:-7687}"
CATALOG="${2:-camera}"
case "$CATALOG" in
  camera) STORE=./data/kitwise.rl; QUERIES=docs/browser-queries.cypher ;;
  pc) STORE=./data/pc.rl; QUERIES=docs/pc-browser-queries.cypher ;;
  *) echo "usage: bash scripts/serve_bolt.sh [port] [camera|pc]" >&2; exit 2 ;;
esac
echo "Neo4j Browser: open https://browser.neo4j.io (or Neo4j Desktop) and connect to bolt://localhost:${PORT}"
echo "Login: relate / kitwise-demo  (a local demo login; the server only listens on 127.0.0.1)"
echo "Then paste a query from ${QUERIES}. Stop with Ctrl+C."
exec relate serve --database "${STORE}" --read-only --bolt "${PORT}" --auth relate:kitwise-demo
