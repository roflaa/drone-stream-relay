#!/usr/bin/env bash
# Start the drone-stream-relay supervisor (macOS / Linux).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$PROJECT_ROOT"

if [[ -f "$PROJECT_ROOT/venv/bin/activate" ]]; then
  # shellcheck source=/dev/null
  source "$PROJECT_ROOT/venv/bin/activate"
fi

exec python "$PROJECT_ROOT/server/relay_server.py" \
     --config "$PROJECT_ROOT/server/config.yaml"
