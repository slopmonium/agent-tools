#!/usr/bin/env bash
# Boot a dedicated Forge/NeoForge server headlessly with stdin on a FIFO, optionally run commands, stop it
# cleanly and summarise mod errors.
#
# Usage:
#   boot-server.sh [options] <server-dir>          one-shot: boot, run -c commands, stop, summarise
#   boot-server.sh -k [options] <server-dir>       boot and leave running; drive it with send-command.sh
#   boot-server.sh --stop [-m modid] <server-dir>  stop a server started with -k, clean up, summarise
#
# Options:
#   -c FILE   commands to send after "Done (": one per line. Blank lines and "#" comments are skipped.
#             "sleep N" pauses N seconds; "wait REGEX" waits (up to -W seconds) for a new log line matching REGEX.
#   -m MODID  also list every log line mentioning MODID (case-insensitive)
#   -l LOG    console log file (default: <server-dir>/boot.log)
#   -f        fresh world: delete <server-dir>/world before booting
#   -k        keep running after boot (and after -c commands)
#   -t SECS   boot timeout, waiting for "Done (" (default 300)
#   -s SECS   stop timeout, waiting for "All dimensions are saved" (default 120)
#   -W SECS   timeout for each "wait" line in the commands file (default 60)
#   -d SECS   pause after each command so its output lands before the next one (default 1)
#
# Launch command: $SERVER_CMD if set, else "bash run.sh nogui" (what the Forge/NeoForge installer writes).
#   Forge 1.20.1 example (Java 17), used in the real sessions:
#     SERVER_CMD='/usr/lib/jvm/java-17-openjdk-amd64/bin/java -Xmx3G @libraries/net/minecraftforge/forge/1.20.1-47.4.29/unix_args.txt --nogui'
#   The server dir needs eula.txt with eula=true (written if missing) and the mod jar(s) in mods/.
#
# Exit codes: 0 clean; 1 never reached "Done ("; 2 booted but unexpected ERROR/FATAL lines; 3 stop timed out; 64 usage.
set -u
SELF=$(realpath "$0"); HERE=$(dirname "$SELF")

usage() { sed -n '2,27p' "$SELF" | sed 's/^# \{0,1\}//'; exit 64; }

CMDS="" MODID="" LOG="" FRESH=0 KEEP=0 STOP_ONLY=0
BOOT_T=300 STOP_T=120 WAIT_T=60 DELAY=1
[ "${1:-}" = "--stop" ] && { STOP_ONLY=1; shift; }
while getopts ":c:m:l:fkt:s:W:d:h" o; do
  case $o in
    c) CMDS=$(realpath "$OPTARG") ;; m) MODID=$OPTARG ;; l) LOG=$OPTARG ;; f) FRESH=1 ;; k) KEEP=1 ;;
    t) BOOT_T=$OPTARG ;; s) STOP_T=$OPTARG ;; W) WAIT_T=$OPTARG ;; d) DELAY=$OPTARG ;; *) usage ;;
  esac
done
shift $((OPTIND - 1))
[ $# -eq 1 ] || usage
DIR=$(realpath "$1") || exit 64
[ -d "$DIR" ] || { echo "no such dir: $DIR" >&2; exit 64; }
STATE="$DIR/.mcserver"
FIFO="$STATE/in.fifo"
if [ -z "$LOG" ] && [ -f "$STATE/log" ]; then LOG=$(cat "$STATE/log"); fi
LOG=$(realpath -m "${LOG:-$DIR/boot.log}")

# Offline sandbox noise: Mojang auth/services are unreachable. Anything else at ERROR is worth reading.
NOISE='Yggdrasil|authlib|Cannot contact authentication server|Tunnel failed|minecraftservices\.com|AuthenticationUnavailable'

log_has() { grep -qE "$1" "$LOG" 2>/dev/null; }
alive() { [ -f "$STATE/pid" ] && kill -0 "$(cat "$STATE/pid")" 2>/dev/null; }

# Wait until a log line matches $1, the server dies, or $2 seconds pass. Returns 0 only on a match.
wait_for() {
  local re=$1 t=$2 from=${3:-0} i=0
  while [ "$i" -lt "$t" ]; do
    tail -n +"$((from + 1))" "$LOG" 2>/dev/null | grep -qE "$re" && return 0
    alive || { tail -n +"$((from + 1))" "$LOG" 2>/dev/null | grep -qE "$re"; return $?; }
    sleep 1; i=$((i + 1))
  done
  return 1
}

send() { timeout 5 bash -c 'printf "%s\n" "$1" > "$2"' _ "$1" "$FIFO" || echo "!! could not write to $FIFO" >&2; }

cleanup() {
  # The java side exits on "stop", but "tail -f in.fifo" never notices: kill it or the caller hangs.
  pkill -f "tail -f $FIFO" 2>/dev/null
  if alive; then kill "$(cat "$STATE/pid")" 2>/dev/null; sleep 2; fi
  pkill -9 -f "tail -f $FIFO" 2>/dev/null
  rm -rf "$STATE"
}

summary() {
  echo "=== summary ($LOG)"
  grep -E 'Done \(|Stopping (the )?server|All dimensions are saved' "$LOG" | head -5
  local errs
  errs=$(grep -nE '/(ERROR|FATAL)\]|^Exception|Exception in server tick|Crash report|Could not enable|Failed to load|ModLoadingException' "$LOG" | grep -vE "$NOISE")
  if [ -n "$MODID" ]; then
    echo "--- lines mentioning '$MODID' (first 20):"
    grep -niE "$MODID" "$LOG" | grep -vE "$NOISE" | head -20
  fi
  if [ -n "$errs" ]; then
    echo "--- unexpected ERROR/FATAL lines ($(printf '%s\n' "$errs" | wc -l)); first 20:"
    printf '%s\n' "$errs" | head -20
    return 2
  fi
  echo "--- no unexpected ERROR/FATAL lines (offline-auth noise ignored)"
  return 0
}

stop_server() {
  local rc=0 from
  from=$(wc -l < "$LOG" 2>/dev/null || echo 0)
  if alive; then
    send stop
    if ! wait_for 'All dimensions are saved' "$STOP_T" "$from"; then
      echo "!! no 'All dimensions are saved' within ${STOP_T}s" >&2; rc=3
    fi
    sleep 2
  fi
  cleanup
  summary || { [ $rc -eq 0 ] && rc=2; }
  return $rc
}

if [ $STOP_ONLY -eq 1 ]; then
  [ -d "$STATE" ] || { echo "no running server state in $STATE" >&2; exit 64; }
  stop_server; exit $?
fi

if [ -d "$STATE" ] && alive; then echo "a server already runs from $DIR (pid $(cat "$STATE/pid")); use --stop" >&2; exit 64; fi
rm -rf "$STATE"; mkdir -p "$STATE"
cd "$DIR" || exit 64
[ -f eula.txt ] && grep -q 'eula=true' eula.txt || echo 'eula=true' > eula.txt
[ $FRESH -eq 1 ] && rm -rf world
CMD=${SERVER_CMD:-}
if [ -z "$CMD" ]; then
  [ -f run.sh ] || { echo "no run.sh in $DIR and SERVER_CMD unset" >&2; rm -rf "$STATE"; exit 64; }
  CMD="bash run.sh nogui"
fi
mkfifo "$FIFO"
echo "$LOG" > "$STATE/log"
: > "$LOG"
echo "booting: $CMD  (log: $LOG)"
# setsid: the server survives the end of this script in -k mode. Inside, $! is the server stage's pid (the
# last stage of the pipeline), so "alive" goes false as soon as the server exits even though tail lingers.
setsid bash -c 'tail -f "$1" | exec $2 > "$3" 2>&1 & echo $! > "$4"; wait' _ "$FIFO" "$CMD" "$LOG" "$STATE/pid" \
  < /dev/null > /dev/null 2>&1 &   # detach from our stdout, or "boot-server.sh -k | tail" never sees EOF
for _ in 1 2 3 4 5; do [ -s "$STATE/pid" ] && break; sleep 0.2; done
trap 'echo "interrupted"; cleanup; exit 130' INT TERM

if ! wait_for 'Done \(' "$BOOT_T"; then
  echo "!! server did not reach 'Done (' within ${BOOT_T}s (or exited)" >&2
  tail -n 30 "$LOG"
  cleanup; summary; exit 1
fi
grep -m1 'Done (' "$LOG"

if [ -n "$CMDS" ]; then
  while IFS= read -r line || [ -n "$line" ]; do
    line=${line%$'\r'}
    case $line in
      ''|'#'*) continue ;;
      'sleep '*) sleep "${line#sleep }" ;;
      'wait '*)
        re=${line#wait }
        wait_for "$re" "$WAIT_T" "${mark:-0}" && echo "<< matched: $re" || echo "!! timed out waiting for: $re" >&2 ;;
      *)
        mark=$(wc -l < "$LOG")
        echo ">> $line"; send "$line"; sleep "$DELAY"
        tail -n +"$((mark + 1))" "$LOG" | sed 's/^/   /' | head -20 ;;
    esac
  done < "$CMDS"
fi

if [ $KEEP -eq 1 ]; then
  trap - INT TERM
  echo "server left running (pid $(cat "$STATE/pid")). Send commands with:"
  echo "  $HERE/send-command.sh $DIR 'say hi'"
  echo "Stop it with:  $SELF --stop $DIR"
  exit 0
fi
stop_server; exit $?
