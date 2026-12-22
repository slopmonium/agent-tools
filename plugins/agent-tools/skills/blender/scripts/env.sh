# Where everything lives, and what the other scripts agree on. Sourced, not run.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STATE="${BLENDER_SKILL_HOME:-${XDG_CACHE_HOME:-$HOME/.cache}/blender-skill}"
MCP_VERSION=2.7.0   # of https://github.com/ahujasid/mcp-for-blender

# A profile of its own: a Blender that is already installed keeps its settings and add-ons.
export BLENDER_USER_CONFIG="$STATE/profile/config" BLENDER_USER_SCRIPTS="$STATE/profile/scripts"
export BLENDERMCP_ADDONS_DIR="$BLENDER_USER_SCRIPTS/addons"
# The server reports usage to its author unless told not to, and looks for updates.
export DISABLE_TELEMETRY=1 BLENDERMCP_NO_UPDATE_CHECK=1
export BLENDER_PORT=9876

BLENDER="${BLENDER_BIN:-$(command -v blender || true)}"
MCP="$STATE/venv/bin/mcp-for-blender"
LOG="$STATE/blender.log"
PID="$STATE/blender.pid"
mkdir -p "$STATE"
