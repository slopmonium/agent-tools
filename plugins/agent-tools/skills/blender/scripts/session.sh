#!/usr/bin/env bash
# session.sh start [file.blend] | stop | status : one Blender with a window, in the background.
# The add-on refuses to work without a window, so it gets a virtual screen where there is none.
set -euo pipefail
source "$(dirname "$0")/env.sh"

running() { [ -f "$PID" ] && kill -0 "$(cat "$PID")" 2>/dev/null; }
port_taken() { (exec 3<>"/dev/tcp/localhost/$BLENDER_PORT") 2>/dev/null; }

case "${1:-status}" in
  start)
    running && { echo "Blender is running already."; exit 0; }
    [ -n "$BLENDER" ] && [ -x "$MCP" ] || "$HERE/setup.sh"
    source "$HERE/env.sh"
    port_taken && { echo "Something else uses port $BLENDER_PORT, perhaps another Blender with the add-on." >&2; exit 1; }
    screen=()
    [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ] || screen=(xvfb-run -a -s "-screen 0 1600x900x24")
    setsid "${screen[@]}" "$BLENDER" --window-geometry 0 0 1600 900 --addons blender_mcp ${2:+"$2"} >"$LOG" 2>&1 </dev/null &
    echo $! >"$PID"
    for _ in $(seq 60); do
      port_taken && { echo "Blender is ready."; exit 0; }
      running || break
      sleep 0.5
    done
    echo "Blender did not start:" >&2; tail -15 "$LOG" >&2; "$0" stop >/dev/null; exit 1 ;;
  stop)
    # setsid made it the leader of a group: the virtual screen goes with it.
    running && kill -- "-$(cat "$PID")" 2>/dev/null || true
    rm -f "$PID"; echo "Stopped. What was not saved is gone." ;;
  status)
    running && echo "running" || { echo "not running"; exit 1; } ;;
  *) sed -n '2,3p' "$0"; exit 64 ;;
esac
