#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if command -v python3.14 >/dev/null 2>&1; then
  exec python3.14 scripts/launch.py "$@"
elif command -v python3 >/dev/null 2>&1; then
  exec python3 scripts/launch.py "$@"
else
  echo "Python 3.14 is required. Install it and rerun ./run.sh." >&2
  exit 1
fi
