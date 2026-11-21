#!/usr/bin/env bash
# Optional, owner-run: copy data/kitwise.rl into a Neo4j Sandbox or Aura instance.
set -euo pipefail
cd "$(dirname "$0")/.."
export DO_NOT_TRACK=1
ENV_FILE="${1:-neo4j.env}"
[ -f "$ENV_FILE" ] || { echo "Create $ENV_FILE from neo4j.env.example first" >&2; exit 2; }
chmod 600 "$ENV_FILE"
EXTRA=()
if [ "${ALLOW_PLAINTEXT:-0}" = "1" ]; then EXTRA+=(--allow-plaintext); fi
relate push --to "$ENV_FILE" --database ./data/kitwise.rl --dry-run
read -r -p "Push this plan for real? [y/N] " answer
[ "$answer" = "y" ] || { echo "Nothing pushed."; exit 0; }
relate push --to "$ENV_FILE" --database ./data/kitwise.rl "${EXTRA[@]}"
