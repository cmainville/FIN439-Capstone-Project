#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if command -v python3.14 >/dev/null 2>&1; then
  PYTHON=python3.14
elif command -v python3 >/dev/null 2>&1; then
  PYTHON=python3
else
  echo "Python 3.14 is required. Install it and rerun this script." >&2
  exit 1
fi

if ! "$PYTHON" -c 'import sys; sys.exit(0 if sys.version_info[:2] == (3, 14) else 1)'; then
  echo "Python 3.14 is required by the pinned dependency set." >&2
  exit 1
fi
if [ ! -x .venv/bin/python ]; then
  "$PYTHON" -m venv .venv
elif ! .venv/bin/python -c 'import sys; sys.exit(0 if sys.version_info[:2] == (3, 14) else 1)'; then
  echo "Existing .venv uses a different Python version; rename it and rerun." >&2
  exit 1
fi
if ! .venv/bin/python -c 'from importlib.metadata import version; from pathlib import Path; req=[line.strip().split("==",1) for line in Path("requirements.txt").read_text().splitlines() if "==" in line]; assert all(version(name)==pinned for name,pinned in req)' >/dev/null 2>&1; then
  .venv/bin/python -m pip install -r requirements.txt
fi
PORT="${FIN439_PORT:-8765}"
echo "Open http://127.0.0.1:${PORT} in your browser. Press Ctrl+C to stop."
exec .venv/bin/python -m uvicorn webapp.server:app --host 127.0.0.1 --port "$PORT" --no-access-log "$@"
