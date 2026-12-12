#!/usr/bin/env bash
# Summarize a Minecraft (Forge/NeoForge/Fabric) latest.log or captured console log.
# usage: triage-log.sh [LOG] [MODID...]
#   LOG    defaults to run/logs/latest.log
#   MODID  mod ids / name fragments to pull out (case-insensitive), e.g. frequencylens itemcallouts
# Known offline-sandbox noise (Yggdrasil/authlib auth failures, proxy 403 tunnels, unreachable
# api.minecraftservices.com, "missing mods.toml" for FML's own language jars, EMI untranslated
# tags) is counted separately and left out of the other sections. Set SHOW_NOISE=1 to list it.
set -u
LOG=${1:-run/logs/latest.log}
[ $# -gt 0 ] && shift
[ -r "$LOG" ] || { echo "cannot read $LOG" >&2; exit 2; }

NOISE='Yggdrasil|authlib|AuthenticationUnavailableException|Cannot contact authentication server|Tunnel failed, got: 403|UnknownHostException: (api|sessionserver|authserver)\.(minecraftservices|mojang)\.com|(fmlcore|javafmllanguage|lowcodelanguage|mclanguage)-[^ ]*\.jar is missing mods\.toml|Untranslated tag #|agent-proxy'
LEVEL='/(ERROR|WARN|FATAL)\]'
TRACE='^[0-9]+:[[:space:]]+at '

section() { printf '\n== %s\n' "$1"; }
# original line numbers kept as an 'N:' prefix
clean() { grep -n '' "$LOG" | grep -Ev "$NOISE"; }

echo "log: $LOG ($(wc -l < "$LOG") lines)"

section "startup / shutdown"
grep -nE 'Done \([0-9.]+s\)!|Stopping server|All dimensions are saved|Sound engine started|OpenAL initialized|Backend library|Loading [0-9]+ mods|Forge mod loading|Mod loading' "$LOG" | cut -c1-200 | head -12
grep -q 'Done (' "$LOG" || echo "(no server 'Done (' line: server did not finish starting, or this is a client log)"
grep -nE 'Crash report saved to|crash report has been saved|---- Minecraft Crash Report ----|Failed to (start|load|create)' "$LOG" | cut -c1-200 | head -5

section "level counts (noise excluded)"
printf 'ERROR %s  WARN %s  FATAL %s  | noise lines %s\n' \
  "$(clean | grep -cE '/ERROR\]')" "$(clean | grep -cE '/WARN\]')" "$(clean | grep -cE '/FATAL\]')" \
  "$(grep -cE "$NOISE" "$LOG")"
grep -c "Can't keep up" "$LOG" | sed 's/^/"Can'"'"'t keep up" warnings: /'

section "ERROR/WARN by logger (top 15)"
clean | grep -E "$LEVEL" | sed -nE 's/^[0-9]+:\[[^]]*\] \[[^]]*\/(ERROR|WARN|FATAL)\] \[([^]]*)\].*/\1 \2/p' \
  | sort | uniq -c | sort -rn | head -15

for id in "$@"; do
  section "lines mentioning '$id' at ERROR/WARN, or exceptions in its packages"
  clean | grep -iE "$LEVEL" | grep -iF -- "$id" | cut -c1-240 | head -25
  clean | grep -E "$TRACE" | grep -iF -- "$id" | sort -t: -k2 -u | sort -n | cut -c1-200 | head -10
  echo "(all lines mentioning it: $(grep -ciF -- "$id" "$LOG"))"
done

section "distinct exceptions / causes (noise excluded, top 20)"
clean | grep -oE '((Caused by: )?([a-z_$][a-zA-Z0-9_$]*\.)+[A-Z][A-Za-z0-9_$]*(Exception|Error)([:].{0,140})?)' \
  | sed -E 's/[0-9a-f]{8,}/#/g' | sort | uniq -c | sort -rn | head -20

section "known failure signatures"
clean | grep -E 'Mixin apply|InvalidMixinException|MixinTransformerError|mixin.*(failed|could not|error)|Missing or unsupported mandatory dependencies|Mod .* requires|Missing (mods|dependencies)|NoClassDefFoundError|ClassNotFoundException|NoSuchMethodError|NoSuchFieldError|Attempted to load class .* for invalid dist|Registry Object not present|Unregistered|Registry.*(frozen|already)|Duplicate|Could not enable|Failed to create window|GLX|BackendCreationException' \
  | cut -c1-240 | head -25

if [ "${SHOW_NOISE:-0}" = 1 ]; then
  section "noise (SHOW_NOISE=1)"
  grep -nE "$NOISE" "$LOG" | cut -c1-200 | head -20
fi
exit 0
