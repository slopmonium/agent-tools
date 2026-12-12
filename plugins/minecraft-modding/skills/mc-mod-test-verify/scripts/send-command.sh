#!/usr/bin/env bash
# Send console commands to a server started with "boot-server.sh -k <server-dir>" and show what it printed.
#
# Usage: send-command.sh [-w REGEX] [-t SECS] <server-dir> <command> [<command> ...]
#   -w REGEX  after the last command, wait until a new log line matches REGEX (exit 1 on timeout)
#   -t SECS   timeout for -w (default 30)
#   -d SECS   pause after each command before printing its output (default 1)
#
# Commands are typed without the leading slash, e.g.:
#   send-command.sh run-srv 'setblock 0 64 0 minecraft:chest' 'fill 0 63 0 4 63 4 minecraft:stone'
#   send-command.sh -w 'Changed the block' run-srv 'setblock 1 64 1 minecraft:gold_block'
#   send-command.sh run-srv 'gamerule doDaylightCycle false' 'time set noon' 'weather clear'
# There is no player on a dedicated server unless a client joins: commands that need one (tp @p, give @p)
# report "No player was found". Use coordinates and execute-in, or a GameTest/client director instead.
set -u
W="" T=30 D=1
while getopts ":w:t:d:" o; do
  case $o in w) W=$OPTARG ;; t) T=$OPTARG ;; d) D=$OPTARG ;; *) sed -n '2,14p' "$0"; exit 64 ;; esac
done
shift $((OPTIND - 1))
[ $# -ge 2 ] || { sed -n '2,14p' "$0"; exit 64; }
DIR=$(realpath "$1"); shift
STATE="$DIR/.mcserver"; FIFO="$STATE/in.fifo"
[ -p "$FIFO" ] || { echo "no FIFO at $FIFO: start the server with boot-server.sh -k $DIR" >&2; exit 64; }
LOG=$(cat "$STATE/log")
kill -0 "$(cat "$STATE/pid")" 2>/dev/null || { echo "server is not running" >&2; exit 1; }

start=$(wc -l < "$LOG")
for cmd in "$@"; do
  mark=$(wc -l < "$LOG")
  # A FIFO write blocks forever if nobody reads it; the timeout turns that into an error.
  timeout 5 bash -c 'printf "%s\n" "$1" > "$2"' _ "$cmd" "$FIFO" || { echo "!! write to FIFO timed out" >&2; exit 1; }
  echo ">> $cmd"
  sleep "$D"
  tail -n +"$((mark + 1))" "$LOG" | sed 's/^/   /' | head -30
done
if [ -n "$W" ]; then
  for _ in $(seq "$T"); do
    tail -n +"$((start + 1))" "$LOG" | grep -qE "$W" && { echo "<< matched: $W"; exit 0; }
    sleep 1
  done
  echo "!! no line matching '$W' within ${T}s" >&2; exit 1
fi
