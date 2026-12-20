#!/usr/bin/env bash
# Checks that a built Linux export template has every engine class the game
# pins (build/pinned-classes.txt, written by the audit from `# godot-ci: keep`
# comments and build/keep.txt). Release templates can't run a script or a
# project folder, only a .pck next to the binary, so this packs the tiny
# project in build/pin-check with the editor and runs it on a copy of the
# template.
#
#   bash build/check-pinned-classes.sh <godot editor> <linux template binary> [pinned-classes.txt]
set -euo pipefail

editor=$1
template=$2
list=$(realpath "${3:-build/pinned-classes.txt}")
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

cp -r "$here/pin-check" "$work/project"
"$editor" --headless --path "$work/project" --import > "$work/import.log" 2>&1 || { cat "$work/import.log"; exit 1; }
"$editor" --headless --path "$work/project" --export-pack Linux "$work/check.pck" > "$work/pack.log" 2>&1 || { cat "$work/pack.log"; exit 1; }
cp "$template" "$work/check.x86_64"
chmod +x "$work/check.x86_64"
"$work/check.x86_64" --headless -- "$list"
