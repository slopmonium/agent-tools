#!/usr/bin/env bash
# Downloads the official Godot editor for Linux x86_64 (used to export the
# game), checks it against the SHA-512 pinned in versions.env, and unpacks it.
#
#   build/get-godot-editor.sh <dir>
#
# Prints the path of the editor binary.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
# shellcheck source=versions.env
. "$here/versions.env"

dest=${1:?usage: get-godot-editor.sh <dir>}
name="Godot_v${GODOT_VERSION}_linux.x86_64"
url="https://github.com/godotengine/godot/releases/download/${GODOT_VERSION}/${name}.zip"

mkdir -p "$dest"
curl --fail --silent --show-error --location --proto '=https' --tlsv1.2 \
	--retry 4 --output "$dest/$name.zip" "$url"
echo "${GODOT_EDITOR_SHA512}  $dest/$name.zip" | sha512sum --check --strict >&2
unzip -q -o "$dest/$name.zip" -d "$dest"
rm "$dest/$name.zip"
chmod +x "$dest/$name"
echo "$dest/$name"
