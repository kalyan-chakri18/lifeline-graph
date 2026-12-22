#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export ALLOW_DEMO_LOGIN="${ALLOW_DEMO_LOGIN:-false}"
export PORT="${PORT:-8080}"
echo "Starting LIFELINE GRAPH on http://0.0.0.0:${PORT} ..."
exec python3 server.py "$PORT"
