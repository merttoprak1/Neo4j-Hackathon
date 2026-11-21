#!/usr/bin/env bash
# Clone this checkout (not a GitHub URL), install, test, and compare fingerprints.
set -euo pipefail

export DO_NOT_TRACK=1
unset KITWISE_STORE

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"
CLONE="$TMP/kitwise"

cleanup() {
  status=$?
  if [ -z "$TMP" ] || [ "$TMP" = "/" ]; then
    echo "refusing to remove temp directory" >&2
    exit 1
  fi
  cd "$ROOT"
  rm -rf "$TMP"
  if [ -e "$TMP" ]; then
    echo "temp directory still present: $TMP" >&2
    status=1
  else
    echo "temp directory removed"
  fi
  exit "$status"
}
trap cleanup EXIT

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 is required" >&2
  exit 1
fi

git clone "$ROOT" "$CLONE"
cd "$CLONE"

python3 -m venv .venv
VENV_PY="$CLONE/.venv/bin/python"
"$VENV_PY" -m pip install -r requirements.txt
"$VENV_PY" -m unittest discover -s tests
"$VENV_PY" -m kitwise stats > "$TMP/committed.json"
"$VENV_PY" scripts/build_graph.py --out "$TMP/fresh.rl" > "$TMP/fresh.json"
"$VENV_PY" - "$TMP/committed.json" "$TMP/fresh.json" <<'PY'
import json
import sys

committed_path, fresh_path = sys.argv[1], sys.argv[2]
with open(committed_path, encoding="utf-8") as handle:
    committed = json.load(handle)["fingerprint"]
with open(fresh_path, encoding="utf-8") as handle:
    fresh = json.load(handle)["fingerprint"]
if committed != fresh:
    sys.stderr.write("fingerprint mismatch\n")
    sys.stderr.write("committed: %s\n" % committed)
    sys.stderr.write("fresh: %s\n" % fresh)
    raise SystemExit(1)
print("fingerprints match")
print(committed)
PY
