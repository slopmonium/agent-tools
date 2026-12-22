#!/usr/bin/env bash
# call.sh [tool arguments]... : see call.py. Starts Blender first if it is not running.
set -euo pipefail
source "$(dirname "$0")/env.sh"
"$HERE/session.sh" status >/dev/null || "$HERE/session.sh" start >&2
exec "$STATE/venv/bin/python" "$HERE/call.py" --server "$MCP" --pictures "${BLENDER_PICTURES:-$STATE/pictures}" "$@"
