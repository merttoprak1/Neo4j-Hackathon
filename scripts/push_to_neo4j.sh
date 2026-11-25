#!/usr/bin/env bash
# Optional, owner-run: copy data/kitwise.rl into a Neo4j Sandbox or Aura instance.
# relate push opens its --database for writing, so it reads a temporary copy and the
# committed store is never rewritten.
set -euo pipefail
cd "$(dirname "$0")/.."
export DO_NOT_TRACK=1
ENV_FILE="${1:-neo4j.env}"
[ -f "$ENV_FILE" ] || { echo "Create $ENV_FILE from neo4j.env.example first" >&2; exit 2; }
chmod 600 "$ENV_FILE"
EXTRA=()
if [ "${ALLOW_PLAINTEXT:-0}" = "1" ]; then EXTRA+=(--allow-plaintext); fi
COPY_DIR="$(mktemp -d)"
trap 'rm -rf "$COPY_DIR"' EXIT
cp data/kitwise.rl "$COPY_DIR/kitwise.rl"
relate push --to "$ENV_FILE" --database "$COPY_DIR/kitwise.rl" --dry-run
read -r -p "Push this plan for real? [y/N] " answer
[ "$answer" = "y" ] || { echo "Nothing pushed."; exit 0; }
# ${EXTRA[@]+...}: macOS bash 3.2 treats an empty array as unbound under set -u.
relate push --to "$ENV_FILE" --database "$COPY_DIR/kitwise.rl" ${EXTRA[@]+"${EXTRA[@]}"}
