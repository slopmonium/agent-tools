#!/usr/bin/env bash
# Builds @TITLE@'s size-minimised Godot export template from source.
#
#   build/build-template.sh <linuxbsd|windows|macos|web> <work dir> <output dir>
#
# Fetches Godot at the commit pinned in versions.env into <work dir>/godot
# (checking out that exact commit), builds the release template with
# custom.py and @GAME@.gdbuild, and puts it in <output dir> under the name
# export_presets.cfg expects. Needs SCons (build/requirements.txt) and the
# platform's compiler: GCC on Linux, MSVC on Windows, Xcode on macOS, and for
# the web, Emscripten (build/get-emsdk.sh; source its emsdk_env.sh first).
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
# shellcheck source=versions.env
. "$here/versions.env"

platform=${1:?usage: build-template.sh <linuxbsd|windows|macos|web> <work dir> <output dir>}
work=${2:?work dir}
out=${3:?output dir}
mkdir -p "$work" "$out"
out=$(cd "$out" && pwd)
src="$work/godot"

if [ ! -d "$src/.git" ]; then
	git init --quiet "$src"
	git -C "$src" fetch --quiet --depth 1 https://github.com/godotengine/godot.git "$GODOT_COMMIT"
	git -C "$src" -c advice.detachedHead=false checkout --quiet FETCH_HEAD
fi
actual=$(git -C "$src" rev-parse HEAD)
if [ "$actual" != "$GODOT_COMMIT" ]; then
	echo "Godot source is at $actual, expected $GODOT_COMMIT" >&2
	exit 1
fi

# SCons runs on a native Python, which doesn't understand Git Bash's /c/...
# paths on Windows. It skips a profile= file it can't find without a word,
# so check that it can see both files.
native() { if command -v cygpath > /dev/null; then cygpath -m "$1"; else echo "$1"; fi; }
profile=$(native "$here/custom.py")
build_profile=$(native "$here/@GAME@.gdbuild")
"$(command -v python || command -v python3)" - "$profile" "$build_profile" <<'PY'
import os, sys
missing = [p for p in sys.argv[1:] if not os.path.isfile(p)]
sys.exit(f"SCons would not find: {missing}" if missing else 0)
PY

cd "$src"
# Make sure no editor code can end up in the template (as Godot's own CI does).
rm -rf editor
export BUILD_NAME=@GAME@
# Some options only take effect from the command line:
# - target: SConstruct reads it before it loads custom.py.
# - lto: production=yes resets it to its command-line value ("auto" if
#   absent, which means none with MSVC).
# - d3d12, metal: each platform's defaults (D3D12 on Windows, Metal on macOS)
#   override values from custom.py.
opts=(target=template_release lto=full d3d12=no metal=no
	profile="$profile" build_profile="$build_profile" progress=no)

case "$platform" in
linuxbsd)
	scons platform=linuxbsd arch=x86_64 "${opts[@]}"
	bin=bin/godot.linuxbsd.template_release.x86_64
	strip --strip-all "$bin"
	cp "$bin" "$out/"
	;;
windows)
	scons platform=windows arch=x86_64 "${opts[@]}"
	cp bin/godot.windows.template_release.x86_64.exe "$out/"
	;;
web)
	# Without threads: those need cross-origin isolation headers, which
	# GitHub Pages can't send.
	scons platform=web threads=no "${opts[@]}"
	cp bin/godot.web.template_release.wasm32.nothreads.zip "$out/"
	;;
macos)
	scons platform=macos arch=x86_64 "${opts[@]}"
	scons platform=macos arch=arm64 "${opts[@]}"
	lipo -create bin/godot.macos.template_release.x86_64 bin/godot.macos.template_release.arm64 \
		-output bin/godot.macos.template_release.universal
	strip -x bin/godot.macos.template_release.universal
	# The editor expects an app bundle skeleton in a zip.
	pkg=$(mktemp -d)
	cp -R misc/dist/macos_template.app "$pkg/"
	mkdir -p "$pkg/macos_template.app/Contents/MacOS"
	cp bin/godot.macos.template_release.universal "$pkg/macos_template.app/Contents/MacOS/godot_macos_release.universal"
	chmod +x "$pkg/macos_template.app/Contents/MacOS/godot_macos_release.universal"
	rm -f "$out/macos.zip"
	(cd "$pkg" && zip -q -X -r "$out/macos.zip" macos_template.app)
	rm -rf "$pkg"
	;;
*)
	echo "Unknown platform: $platform" >&2
	exit 2
	;;
esac

ls -l "$out"
