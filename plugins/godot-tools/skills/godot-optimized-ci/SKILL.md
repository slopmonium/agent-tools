---
name: godot-optimized-ci
description: Set up size-optimized, pinned, cached GitHub Actions CI/CD for any Godot 4 (GDScript) project and any Godot release: custom export templates compiled from source with unused engine features and classes removed, smoke tests, and tag-triggered GitHub releases (plus GitHub Pages for web). Use when asked to add Godot builds/CI/release automation, shrink a Godot export, or update the pinned Godot version of such a setup.
---

# Optimized Godot CI/CD

Generalized from slopmonium/slime-pet (Godot 4.7.2, Linux 73.5 MB -> 18.6 MB template). The scripts reproduce that project's pins and option set when pointed at it; they have been run end to end only as noted under "Verified".

Read `references/playbook.md` for the reasoning, option gotchas, cache design and troubleshooting. This file is the procedure.

## 1. Ask only what you can't find out
Platforms to ship (linux, windows, web, macos), whether releases go to GitHub Releases and/or Pages (web), and the Godot version if the project doesn't say (`config/features` in project.godot gives the minor version; the user picks the patch). Everything else comes from the project. GDScript only: stop if there is a `.csproj`.

The project needs an `export_presets.cfg` with a preset per platform (create them in the editor first if missing).

## 2. Scaffold
```bash
python3 -I scripts/scaffold.py <project dir> --godot 4.7.2 \
    [--platforms linux,windows,web] [--game snake_name] [--title "Display Name"] \
    [--generate-profile] [--dpi] [--force]
```
It writes `build/` (scripts, `versions.env`, `requirements.txt`, `python-version`, `custom.py`, `pinned-classes.txt`, `detect_classes.gd`, a copy of the audit in `build/audit/` for CI, and on Linux `check-pinned-classes.sh` + `pin-check/`), `.github/workflows/build.yml`, `.github/dependabot.yml`, edits `export_presets.cfg` and `.gitignore`, pins the Actions to commit SHAs, and with `--generate-profile` downloads the official editor and writes `build/<game>.gdbuild`. It commits nothing. Network needed: github.com, raw.githubusercontent.com, pypi.org, and (web) storage.googleapis.com.

The individual tools, usable alone:
| Script | Does |
|---|---|
| `resolve_godot.py <ver> [--web] --out DIR` | Commit of the tag, editor SHA-512, SCons version + wheel SHA-256 (what Godot's own CI uses), the Python version to build with (`python-version`: 3.14 for Godot 4.8+, whose build needs zstd), and for web the Emscripten/emsdk/Node pins |
| `audit_project.py <proj> --godot-version 4.7.2 --emit custom.py --emit-pins pinned-classes.txt` | Step 1 of the playbook: which engine features the project uses, drafts the SCons profile (details below). `--check` (CI) checks the committed build files against the pins. Exits 3 on errors |
| `check_options.py <godot src> custom.py --fix` | Flags options that don't exist in that Godot version (physics-disable options, `sdl`, `wayland` ... differ by version) |
| `pin_actions.py <workflow>` | `uses: x@vN` -> `@<sha> # vN.x.y` |

### How the audit decides
It reads the project, not text patterns. Comments, strings and the project's own names (variables, functions, `class_name`s) never switch a feature on.
- `gdscript_tokenizer.py` lexes every `.gd` file and built-in script. `resource_parser.py` parses `.tscn`/`.tres` structurally and reads `project.godot` as settings. `project_scan.py` collects the engine names, members, scene property keys, assets and settings they use, with file:line.
- `engine_api.py` loads that Godot version's class reference: the docs XML gives classes, parents, members and the module each lives in. The `#ifndef *_DISABLED` guards around class registration in `register_*_types.cpp` say which `disable_*` option removes which class. So the mapping is derived from the source, not hand-written, and follows each version. `godot_source.py` sparse-fetches just those files for the tag's commit (about 17 MB, 1 s) into `~/.cache/godot-api/<commit>`. Pass `--godot-source DIR` to use a full checkout instead.
- `feature_rules.py` turns the facts into options. A class counts as used when it is named in code or as a node/resource type. A method or property counts only when every class defining it is optional; it then keeps those classes (any of them). Members of `@GDScript`/`@GlobalScope` and of always-compiled classes are never evidence. Classes that compile physics/navigation inside themselves (TileSet layers, CSG `use_collision`, MeshLibrary shapes) need them only when a property or member says so. Modules come from the classes used plus asset files (`.ogg`, `.mp3`, image formats).
- `profile_writer.py` renders `build/custom.py` and `build/pinned-classes.txt`. GDExtensions are listed under "Check by hand".
- Tests: `python3 -I -m unittest discover -s tests -t tests` (tokenizer, parser, guard parsing, pins, dynamic lines, profile check, false-positive fixtures).

### Pins: what no scan can see
`dynamic_sites.py` finds lines that pick classes or methods at run time:
- `ClassDB.instantiate`, `can_instantiate`, `class_exists` and `class_call_static`.
- `load()` / `ResourceLoader.load()` of a path that isn't a `"res://..."` string or a const holding one. Project files are scanned anyway.
- `str_to_var`, `bytes_to_var_with_objects`, `dict_to_inst`, `JSON.to_native` and `Expression`.
- `call`/`callv`/`call_deferred` on self, `has_method` and `Callable(obj, name)` with a name that isn't a literal. `obj.call(x)` isn't flagged, because it can't be told from `Callable.call(x)`.

Each such line is an error until a pin comment covers it, either on the line or on the comment lines directly above it (a blank line ends a pin's reach). A pin above a multi-line statement covers the whole statement:
```gdscript
# godot-ci: keep Area2D, RigidBody2D      <- engine classes
# godot-ci: keep physics_3d, regex        <- features (physics_2d/3d, navigation_2d/3d, xr, advanced_gui, 3d) or modules
var body = ClassDB.instantiate(kind)
var data = str_to_var(text)  # godot-ci: keep none   <- checked, needs nothing
```
`build/keep.txt` (one name per line, `#` comments) pins needs that come from data rather than a line of code. A name that isn't a class, feature or module of the pinned Godot version is an error, so typos fail. Pins only ever keep things; strings never do.

The error surfaces:
1. **The audit** exits 3 and lists each unpinned line (as GitHub annotations in Actions).
2. **CI's "Check pins" step** runs the vendored `build/audit/audit_project.py --check`. It fails on an unpinned line, a bad pin, a pin that the committed `custom.py` or `.gdbuild` would strip (with the option or class that does it), or a stale `pinned-classes.txt`.
3. **`detect_classes.gd`** keeps every class in `pinned-classes.txt` in the build profile.
4. **"Pinned classes (Linux template)"** runs `build/check-pinned-classes.sh` after export. Release templates can't run `--script` or a project folder (path overrides are compiled out), only a `.pck` next to the binary. So the script packs `build/pin-check/` with the editor and runs it on a copy of the template, which checks `ClassDB.class_exists` for each pinned class. Web-only projects have no Linux template and rely on step 2.

After adding or changing pins: rerun the audit with `--emit build/custom.py --emit-pins build/pinned-classes.txt`, regenerate the `.gdbuild` (step 4), and commit all three.

## 3. Review what the audit guessed
Open `build/custom.py`. Lines marked `CANDIDATE` (e.g. `disable_advanced_gui`) are off by default because they fail silently when wrong (slime-pet's right-click menu needed advanced GUI although no script names a PopupMenu). Things the audit cannot see: GDExtensions (listed under "Check by hand"), and whatever dynamic lines and data files need. The audit makes those errors until they are pinned (see Pins), so go through each one with the user rather than pinning `none` blindly. `disable_3d` is reported (with the 3D classes found) but never set: it removes 155 classes in 4.7, and neither slime-pet nor juice-game uses it, so it has not been tried. A pure 2D game can try it by hand and run step 5. Ask the user about audio/gamepad/accessibility needs the project may add later.

## 4. Generate the build profile (if not done with --generate-profile)
```bash
EDITOR=$(bash build/get-godot-editor.sh /tmp/godot)
$EDITOR --headless --path . --import
$EDITOR --headless --path . --script res://build/detect_classes.gd -- build/<game>.gdbuild
```
Run it twice and `git diff`: it must be deterministic. CI regenerates it and fails when it is stale, so tell the user to regenerate it whenever the game starts using a new engine class.

## 5. Verify before calling it done (playbook step 8)
A Linux container is enough for Linux and web. Install SCons into a Python of the version in `build/python-version` (Godot 4.8+ stops with "The Python `zstandard` module is needed" on Python 3.13 or older; `uv python install 3.14` gets one).
1. `bash build/build-template.sh linuxbsd ../godot-build build/templates` from a clean dir (needs `build-essential pkg-config libx11-dev libxcursor-dev libxinerama-dev libxi-dev libxrandr-dev libgl-dev libudev-dev`; ~minutes on 4 cores).
2. Export with the official editor and run the headless smoke test (the workflow's commands).
3. **Run the whole game** on the custom template under Xvfb, driving every screen, and compare screenshots with the official template. Missing icons, fonts, menus are classes/modules left out. This step is not optional.
4. Push to a branch and start the workflow by hand (workflow_dispatch) before tagging.
After the first `main` run, check Actions > Caches has one `template-*` entry per platform.

## 6. Hand over
Tell the user (cloud sessions cannot do these):
- Create the release tag `vX.Y.Z` on GitHub (tag pushes from sessions get 403); the workflow adds files to a release that already exists.
- Web: Settings > Pages > Source = GitHub Actions, and a `v*` **tag** rule on the `github-pages` environment.
- Unsigned Windows/macOS builds: SmartScreen "More info > Run anyway"; macOS right-click > Open.
- macOS is optional (`--platforms ...,macos`): hosted macOS runners were often unavailable.

## Updating Godot later
Re-run `resolve_godot.py <new version> --out build` (it also updates `build/python-version`), then `check_options.py` on the new source, regenerate the profile with the new editor, re-run verification. Update the Windows DPI manifest script if used (it fails loudly if Godot's manifest changed).

## Verified / not verified
- Verified: `resolve_godot.py` for 4.7.2 reproduces slime-pet's commit, editor hash, SCons wheel hash, Emscripten release and archive hash exactly (emsdk is pinned at Emscripten's release tag, so its commit and Node.js version differ from slime-pet's newer emsdk commit). `audit_project.py` (tokenizer version) yields the same option set as slime-pet's hand-written `custom.py` (4.7.2). On juice-game (4.8) it matches the hand-written profile except `javascript_eval`: the game calls `JavaScriptBridge.eval()`, which that profile switches off (the audit is right there). It also runs on 4.4.1 sources, where it reports the `disable_*` physics/navigation/XR options as not existing. Neither game has a dynamic line (their `load()`s use `res://` consts, their `.call()`s are Callables), so the pin check passes on both without a pin. Pins, on a scaffolded toy project with 4.7.2: an unpinned `ClassDB.instantiate(kind)` makes the scaffold print NEXT and the vendored `--check` fail with a GitHub annotation; after pinning, `--check` fails until `custom.py`, the `.gdbuild` and `pinned-classes.txt` are regenerated, then passes; a hand edit that strips the pinned feature fails it again. `check-pinned-classes.sh` fails on a template built with the pinned feature stripped, and passes on one built from the regenerated profiles (`build-template.sh linuxbsd`, 19.8 MB with 2D physics kept; export and smoke test passed). Unit tests: 64 passing (Python 3.11-3.13). `pin_actions.py` reproduces slime-pet's SHAs. `check_options.py` accepts all options on 4.7.2 and flags the missing ones on 4.2.2. `scaffold.py --generate-profile` ran on a toy project with 4.7.2 (editor download, import, profile).
- Verified end to end on a toy project (Godot 4.7.2, Linux only): scaffold, then `build-template.sh linuxbsd` (4.5 min on 4 cores; template 18.9 MB, in line with slime-pet's 18.6 MB), export with the official editor, headless smoke test passed ("ready", no errors). The toy game is one Label, so this proves the pipeline, not that the audit's option choices suit a larger game (step 5.3).
- Verified end to end on a 3D game (slopmonium/juice-game, Godot 4.8-stable, web only): scaffold, `build-template.sh web` with the pinned Emscripten 6.0.12 (template zip 4.2 MB), export, the web smoke test with the stock HTML shell, a Playwright run of the game's input on the custom template, and the whole workflow on GitHub Actions (workflow_dispatch: tests, profile check, web template in 10 min, export and smoke test). That run used Python 3.14 set directly in the workflow; the `python-version-file: build/python-version` step that replaced it has only been checked locally (scaffold output, `resolve_godot.py` for 4.8 and 4.7.2).
- Unverified: Windows/macOS template builds, the workflow on GitHub Actions for desktop platforms and tag releases, Godot versions other than 4.7.2, 4.8 and 4.2.2 for option checks, `detect_classes.gd` on Godot older than 4.7 (it uses ClassDB methods that may not exist).
