#!/usr/bin/env bash
# macOS: double-click this file in Finder to start KITWISE. Close the window (or press Ctrl+C) to stop.
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
  echo "KITWISE needs Python 3.9 or newer. Install Python 3 (python.org), then double-click this file again."
  read -r -p "Press Return to close." _
  exit 1
fi
python3 start.py "$@"
status=$?
if [ "$status" -ne 0 ]; then
  read -r -p "Press Return to close." _
fi
exit "$status"
