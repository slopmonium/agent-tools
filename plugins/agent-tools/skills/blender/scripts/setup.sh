#!/usr/bin/env bash
# Installs what is missing: Blender, the MCP server, and its add-on. Safe to run again.
set -euo pipefail
source "$(dirname "$0")/env.sh"

if [ -z "$BLENDER" ]; then
  if ! command -v apt-get >/dev/null || [ "$(id -u)" != 0 ]; then
    echo "No Blender here. Install it (blender.org), or set BLENDER_BIN to its program." >&2; exit 1
  fi
  echo "Installing Blender from the system's packages ..."
  export DEBIAN_FRONTEND=noninteractive
  packages="blender python3-numpy python3-requests xvfb xauth libgl1-mesa-dri"
  { apt-get install -y --no-install-recommends $packages || { apt-get update && apt-get install -y --no-install-recommends $packages; }; } >"$STATE/apt.log" 2>&1 \
    || { tail -5 "$STATE/apt.log" >&2; exit 1; }
  BLENDER="$(command -v blender)"
fi

command -v uv >/dev/null || { echo "This needs uv: https://docs.astral.sh/uv/" >&2; exit 1; }
if ! "$STATE/venv/bin/python" -c "from importlib.metadata import version as v; assert v('mcp-for-blender') == '$MCP_VERSION'" 2>/dev/null; then
  uv venv -q --clear --python ">=3.11" "$STATE/venv"
  uv pip install -q --python "$STATE/venv/bin/python" "mcp-for-blender==$MCP_VERSION"
fi
mkdir -p "$BLENDERMCP_ADDONS_DIR" "$BLENDER_USER_CONFIG"
"$MCP" install-addon >/dev/null

"$BLENDER" --version | head -1
echo "mcp-for-blender $MCP_VERSION"
