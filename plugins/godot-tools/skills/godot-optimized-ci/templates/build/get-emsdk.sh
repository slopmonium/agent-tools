#!/usr/bin/env bash
# Installs the Emscripten SDK pinned in versions.env, for building the web
# template, and prints the path of its emsdk_env.sh (source it before SCons).
#
#   build/get-emsdk.sh <dir>
#
# emsdk is fetched by commit id. It would download Emscripten and Node.js
# without checking them, so this script downloads both archives first,
# checks their SHA-256 against versions.env, and puts them where emsdk looks
# (EMSDK_KEEP_DOWNLOADS makes it reuse them). Afterwards it checks that emsdk
# downloaded nothing else.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
# shellcheck source=versions.env
. "$here/versions.env"

dir=${1:?usage: get-emsdk.sh <dir>}
mkdir -p "$dir"
emsdk="$(cd "$dir" && pwd)/emsdk"

if [ ! -d "$emsdk/.git" ]; then
	git init --quiet "$emsdk"
	git -C "$emsdk" fetch --quiet --depth 1 https://github.com/emscripten-core/emsdk.git "$EMSDK_COMMIT"
	git -C "$emsdk" -c advice.detachedHead=false checkout --quiet FETCH_HEAD
fi
actual=$(git -C "$emsdk" rev-parse HEAD)
if [ "$actual" != "$EMSDK_COMMIT" ]; then
	echo "emsdk is at $actual, expected $EMSDK_COMMIT" >&2
	exit 1
fi

bucket=https://storage.googleapis.com/webassembly/emscripten-releases-builds
downloads="$emsdk/downloads"
mkdir -p "$downloads"
# File name (as emsdk names it), URL, SHA-256.
files=(
	"$EMSCRIPTEN_RELEASE-wasm-binaries.tar.xz" "$bucket/linux/$EMSCRIPTEN_RELEASE/wasm-binaries.tar.xz" "$EMSCRIPTEN_SHA256"
	"node-v$EMSDK_NODE_VERSION-linux-x64.tar.xz" "$bucket/deps/node-v$EMSDK_NODE_VERSION-linux-x64.tar.xz" "$EMSDK_NODE_SHA256"
)
for ((i = 0; i < ${#files[@]}; i += 3)); do
	name=${files[i]} url=${files[i + 1]} sum=${files[i + 2]}
	if ! echo "$sum  $downloads/$name" | sha256sum --check --status 2> /dev/null; then
		curl --fail --silent --show-error --location --retry 3 --output "$downloads/$name" "$url"
		echo "$sum  $downloads/$name" | sha256sum --check --quiet >&2
	fi
done

EMSDK_KEEP_DOWNLOADS=1 "$emsdk/emsdk" install "$EMSCRIPTEN_VERSION" >&2
"$emsdk/emsdk" activate "$EMSCRIPTEN_VERSION" >&2

# emsdk should have used only the archives checked above.
extra=$(cd "$downloads" && ls | grep -vxF -e "${files[0]}" -e "${files[3]}" || true)
if [ -n "$extra" ]; then
	echo "emsdk downloaded unchecked files: $extra" >&2
	exit 1
fi
for ((i = 0; i < ${#files[@]}; i += 3)); do
	echo "${files[i + 2]}  $downloads/${files[i]}" | sha256sum --check --quiet >&2
done
echo "$emsdk/emsdk_env.sh"
