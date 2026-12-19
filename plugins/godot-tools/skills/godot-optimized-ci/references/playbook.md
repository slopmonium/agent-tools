<!-- Copied from slopmonium/slime-pet docs/godot-ci-playbook.md. Links to Slime Buddy's files point at that repo.
     The scripts in ../scripts and ../templates automate steps 1-7 of this playbook; the reasoning, gotchas,
     verification (step 8) and troubleshooting here still apply. -->

# Playbook: small, cached, pinned Godot builds on GitHub Actions

This is a set of instructions for an agent (or a person) setting up release builds for **any Godot 4 project**:

- export templates compiled from source with everything the game doesn't use left out;
- a GitHub Actions workflow that builds those templates, caches them, exports the game, smoke-tests it and publishes a release (and, optionally, a web version on GitHub Pages);
- a pinned supply chain with nothing unverified downloaded.

It was written from building [Slime Buddy](https://github.com/slopmonium/slime-pet/blob/main/README.md) with Godot 4.7.2. Slime Buddy's own files are the reference implementation: [`build/`](https://github.com/slopmonium/slime-pet/blob/main/build/), [`.github/workflows/build.yml`](https://github.com/slopmonium/slime-pet/blob/main/.github/workflows/build.yml) and [`docs/building.md`](https://github.com/slopmonium/slime-pet/blob/main/docs/building.md). Everything here is generic. Where something is specific to one Godot version, it says so and tells you how to check.

**What it achieved for Slime Buddy (a 2D/3D desktop pet, OpenGL renderer, no physics engine, no audio):**

| | Size |
| --- | --- |
| Official Linux release template | 73.5 MB |
| Built with the build options below (`custom.py`) | 25.3 MB |
| Plus the build profile (unused classes removed) | 18.6 MB (−26% more) |
| Web: engine `.wasm` / template zip | 17.8 MB / 4.5 MB |

The Linux template compiles in about 4 minutes on a 4-core runner; Windows (MSVC) and the web take longer. With the cache, a release build with unchanged template inputs takes only as long as the export.

---

## 0. How to use this playbook (for agents)

Work through the steps in order. Don't copy option values blindly: **step 1 decides what the project needs, and every later step follows from it.** The things that break are rarely compile errors. They are features that silently vanish: a missing icon, no sound, a font that falls back, a menu that won't open. So verification (step 8) is not optional.

Ask the user only for things you can't find out:

- which platforms they want (Linux, Windows, macOS, web);
- whether releases should go to GitHub Releases and/or GitHub Pages;
- the output file names.

Find out everything else from the project.

Files you will create (paths are a suggestion; keep them together under `build/`):

| File | What it is |
| --- | --- |
| `build/versions.env` | Every pinned version, commit id and hash, in one place |
| `build/requirements.txt` | SCons, pinned by hash |
| `build/python-version` | The Python to build with, read by the workflow's `setup-python` (3.14 for Godot 4.8+, see the gotchas) |
| `build/custom.py` | SCons build options for the templates |
| `build/<game>.gdbuild` | Build profile: the engine classes to leave out (generated) |
| `build/detect_classes.gd` | Generates the build profile from the project |
| `build/build-template.sh` | Fetches Godot's source at the pinned commit and builds one platform's template |
| `build/get-godot-editor.sh` | Downloads the official editor (to export with) and checks its hash |
| `build/get-emsdk.sh` | Web only: installs pinned Emscripten, checking every download |
| `build/web-smoke-test.mjs` | Web only: opens the build in headless Chrome and waits for it to start |
| `.github/workflows/build.yml` | The workflow |
| `.github/dependabot.yml` | Keeps the pinned actions current |
| `export_presets.cfg` | Each preset points at its custom template |
| `.gitignore` | `/build/templates/`, `/dist/` |

---

## 1. Audit what the project uses

Read `project.godot`, every script, scene and resource, and the export presets. Answer these questions, with evidence, before writing any build option:

| Question | Where to look | Decides |
| --- | --- | --- |
| Which renderer? | `rendering/renderer/rendering_method` (and `.mobile`) | `opengl3` / `vulkan` / `d3d12` / `metal` |
| 2D physics: any `RigidBody2D`, `CharacterBody2D`, `Area2D`, `PhysicsServer2D`, `move_and_slide`, raycasts, collision shapes? | Scripts, scenes | `disable_physics_2d` |
| 3D physics: the same for 3D? | Scripts, scenes | `disable_physics_3d` |
| Navigation: `NavigationAgent*`, `NavigationRegion*`, `NavigationServer*`? | Scripts, scenes | `disable_navigation_2d/3d` |
| XR / OpenXR? | Project settings | `disable_xr`, `module_openxr_enabled` |
| Audio: any `AudioStreamPlayer*`, `.ogg/.wav/.mp3` files? | Scripts, assets | Audio drivers (`alsa`, `pulseaudio`) and the `ogg`/`vorbis`/`minimp3` modules |
| Gamepads / joypad input? | Input map, `Input.get_joy_*` | `sdl` |
| Text: right-to-left scripts, complex shaping, ligatures, translations into such languages? | Fonts, translations | `text_server_adv` (HarfBuzz/ICU, several MB) vs `text_server_fb` |
| Fonts: `.ttf/.otf` only, or `.woff2`? The **default theme font is WOFF2**. | Assets, theme | `brotli` (keep it if any WOFF2 font is used, including the default) |
| SVG: any `.svg` assets? The **default theme's icons** (menu arrows, checkboxes, radio dots, scrollbar arrows) are SVGs rendered at run time. | Assets; whether any built-in Control with icons is used | `module_svg_enabled` (about 140 KB; keep it unless you are sure) |
| Image formats at run time: WebP (the default lossless import compression), JPG, `Image.load_*_from_buffer`? | Import settings, scripts | `module_webp_enabled`, `module_jpg_enabled`; set `rendering/textures/lossless_compression/force_png=true` to avoid needing WebP |
| Advanced GUI: `PopupMenu`, `RichTextLabel`, `TextEdit`, `CodeEdit`, `Tree`, `GraphEdit`, color pickers, file dialogs? | Scenes, scripts | `disable_advanced_gui` (only if **none** of the GUI it removes is used, including indirectly) |
| Networking: `HTTPRequest`, WebSocket, multiplayer, ENet, `JavaScriptBridge`? | Scripts | `module_enet_enabled`, `module_websocket_enabled`, `module_mbedtls_enabled` (TLS) |
| `JavaScriptBridge.eval()` on the web? | Scripts | `javascript_eval` |
| C#? | `.csproj` | **This playbook assumes GDScript.** C# needs `module_mono_enabled` and a different export. |
| GDExtensions? | `.gdextension` files | Keep the features they call; they can't be detected from scripts |
| Linux desktop integration: dark mode (`DisplayServer.is_dark_mode()`), screen reader, system fonts? | Scripts | `dbus` (the XDG portal for dark mode), `speechd`, `fontconfig` |
| Wayland? Does the game force X11 (`display/display_server/driver.linuxbsd="x11"`)? | Project settings | `wayland`, `libdecor` |
| Video (`VideoStreamPlayer`, `.ogv`)? | Scenes | `module_theora_enabled` |
| Data packs: does the game load `.pck`/`.zip` at run time, or is the pack embedded? | Export presets (`binary_format/embed_pck`), scripts | `minizip` |

Write the answers into the comments of `custom.py` (step 2). The next person to add a feature needs to know what was switched off and why.

---

## 2. Build options (`custom.py`)

`custom.py` is a SCons *profile*: a Python file of `option = "value"` lines, passed with `profile=<path>`. Option names change between Godot versions, so **check each one against the pinned source**. In the checked-out Godot source, run `scons platform=<platform> --help` (it lists every option with its default), and read `SConstruct`, `platform/<platform>/detect.py` and `modules/*/config.py`.

A starting point. Remove what step 1 says the game needs from the "switched off" lines:

```python
# SCons profile for <Game>'s export templates (Godot <version>).
# Every option here aims at the smallest binary that still runs the game.
# If the game starts using a feature switched off here, switch it back on
# (and regenerate the build profile).

target = "template_release"   # Also passed on the command line (see below).
production = "yes"            # Static C++ runtime, no debug symbols.
optimize = "size_extra"       # -Os / /O1 and no forced inlining. ("size" if size_extra doesn't exist in your version.)
deprecated = "no"             # No compatibility shims for removed APIs.

# Renderer: only what the project uses. Example: Compatibility (OpenGL) only.
opengl3 = "yes"
vulkan = "no"
angle = "no"                  # Needs prebuilt third-party libraries to build; native GL is used instead.

# Engine features the game doesn't use (from step 1).
disable_physics_2d = "yes"
disable_physics_3d = "yes"
disable_navigation_2d = "yes"
disable_navigation_3d = "yes"
disable_xr = "yes"
minizip = "no"                # Only if the pack is embedded and no zip is read at run time.
accesskit = "no"              # Screen-reader bridge; needs a prebuilt SDK.
sdl = "no"                    # Gamepads.

# Modules: start from none, add what's needed.
modules_enabled_by_default = "no"
module_gdscript_enabled = "yes"
module_text_server_fb_enabled = "yes"   # Or text_server_adv for complex scripts.
module_freetype_enabled = "yes"         # Font rasterising; any text needs it.
module_svg_enabled = "yes"              # Default theme icons, SVG assets.
# module_ogg_enabled / module_vorbis_enabled = "yes"  # If the game plays .ogg.
# module_regex_enabled = "yes"          # If scripts use RegEx.
# module_webp_enabled = "yes"           # Unless textures import as PNG (force_png).

# Linux.
x11 = "yes"
wayland = "no"                # Only if the game forces X11 or doesn't need Wayland.
libdecor = "no"
dbus = "yes"                  # Dark-mode detection via the XDG portal; libdbus is loaded at run time.
speechd = "no"
fontconfig = "no"             # System fonts.
udev = "no"                   # Gamepad hotplug.
alsa = "no"                   # No audio: the engine falls back to a dummy driver.
pulseaudio = "no"

# Windows.
winrt = "no"                  # Only used for text-to-speech.

# Web.
javascript_eval = "no"        # The game never calls JavaScriptBridge.eval().
```

### Gotchas (each one cost a failed or silently wrong build)

- **Some options are ignored in a profile file. Pass them on the command line:**
  - `target`: `SConstruct` reads it before it loads the profile.
  - `lto`: `production=yes` resets `lto` to its *command-line* value, `auto` if absent. With MSVC, `auto` means **no LTO at all**; GCC happened to get it anyway, so the bug only showed in the Windows size. Pass `lto=full`.
  - `d3d12=no`, `metal=no`: the Windows and macOS platform defaults override the profile. Without `d3d12=no`, the Windows build wanted the D3D12 SDK; without `metal=no`, macOS compiles in the Metal renderer.
- **A profile path SCons can't find is skipped without a word.** This happens on Windows, where Git Bash paths (`/c/...`) mean nothing to the native Python that runs SCons. Convert with `cygpath -m`, then check that both files exist from Python before calling SCons (see `build-template.sh`).
- **`modules_enabled_by_default = "no"` also drops things you didn't know you used.** Examples: `regex` (`RegEx` in scripts), `svg` (theme icons), `webp` (imported textures), `jpg`, `ogg`/`vorbis`. Grep the scripts for each module's classes.
- **WebP:** Godot imports lossless textures as WebP by default. Set `rendering/textures/lossless_compression/force_png=true` in `project.godot` and re-import, and the WebP module can stay out.
- **Brotli** is needed to read WOFF2 fonts, and Godot's own default font is WOFF2. Leave it on.
- **Prebuilt SDKs:** ANGLE, AccessKit, D3D12 (its Agility SDK and DirectX headers), MoltenVK/Vulkan SDK and SDL all need downloads from outside Godot's tree. Switching them off keeps the build reproducible and the supply chain small. Switch one on only if step 1 needs it, and pin and verify its download the way `get-emsdk.sh` does.
- **Don't strip Windows or web binaries with `strip`.** Strip the Linux one (`strip --strip-all`) and macOS (`strip -x` after `lipo`). With `production=yes`, MSVC builds carry no debug info anyway.
- **Delete `editor/` from the source tree before building**, as Godot's own CI does, so no editor code can end up in a template.
- **Godot 4.8+ needs zstd at build time** (it compresses generated data such as the GDExtension interface dump). It uses Python's built-in `compression.zstd` (Python 3.14+) or else the `zstandard` package, and stops with "The Python `zstandard` module is needed" without either. Build with Python 3.14 rather than pinning a second package: Godot's own CI installs `zstandard` only for Pythons older than 3.14. `resolve_godot.py` writes `build/python-version` accordingly.

---

## 3. Build profile: leave out unused classes

A *build profile* (`build_profile=<file>`) is a JSON file listing engine classes not to compile:

```json
{
	"type": "build_profile",
	"disabled_classes": ["AnimationTree", "CPUParticles3D", "..."]
}
```

Listing a class also disables everything that derives from it. In Slime Buddy it removed 26% of what was left after step 2.

The editor can make one (**Project ▸ Tools ▸ Engine Compilation Configuration Editor ▸ Detect from Project**), but that needs a GUI and resolves names in context, so it can drop classes that are reached indirectly. Use a script instead, run headless, that **keeps a class whenever in doubt**. CI reruns it and fails when the committed file is stale. [Appendix A](#appendix-a-detect_classesgd) has a generic version.

How it decides what to keep:

1. Each file that loads as a resource keeps its own class. `type="..."` in scenes and resources keeps those classes.
2. Each identifier in any script or scene that names an engine class keeps it.
3. Then, until nothing changes: for each kept class, each of its methods, properties and signals **whose name appears anywhere in the project** keeps the classes it returns, holds or passes. This is how `CylinderMesh` or `SurfaceTool` users keep `PrimitiveMesh`, and `get_viewport().get_texture()` keeps `ViewportTexture`.
4. Each kept class keeps its parents.
5. The classes the editor always keeps: `Font`, `InputEvent`, `ShaderInclude`, `StyleBox`, `Window` and their subclasses.
6. A hand-written list of classes the engine needs but the project never names (below).

Only classes deriving from `Node` or `Resource` are disabled, and only the topmost class of each unused branch is listed. That's what the editor does too. Sort the output so diffs are clean.

### Classes the project doesn't name but needs

These are the dangerous ones. The symptom is never a crash at start-up; something is quietly missing. A disabled class can still be created by the engine (it is registered on first use), but only *after* its constructor has run, which skips the project settings that some classes define. Start from this list and extend it by testing (step 8):

| Class | Why |
| --- | --- |
| `Image` | Registers the image loaders; the window icon is loaded at start-up |
| `Shader` | Registers the `.gdshader` loader |
| `World2D`, `World3D` | Every viewport has one |
| `StandardMaterial3D` | The scene tree's default material |
| `Label` | Tooltips |
| `ImageTexture` | SVG theme icons are rendered into it. Without it, menu arrows, checkboxes and radio dots vanish |
| `Timer`, `Panel`, `PanelContainer`, `ScrollContainer`, `HScrollBar`, `VScrollBar`, `VBoxContainer`, `LineEdit`, `TextureRect` | Created inside `PopupMenu` (and similar compound controls) |

If the game uses another compound node (`OptionButton`, `MenuButton`, `ColorPicker`, `FileDialog`, `Tree`, `TextEdit`...), read its constructor in `scene/gui/<name>.cpp` for the classes it creates, and add them.

### Rules

- Run it with the **same official editor version** as the pinned source, after `--import` (resource types come from the imported files).
- Skip files imported with the `keep` or `skip` importer (an icon exported as-is, say). They aren't resources, and loading them only prints errors.
- Respect `.gdignore`, and skip `.import` and `.uid` files.
- **When the code starts using a new engine class, the profile must be regenerated and committed.** CI enforces this. Say so in the project's docs, with the two commands.
- If a test harness or other script that isn't part of the game sits in the project folder, remove it before regenerating. Otherwise it keeps classes the game doesn't need.

---

## 4. The template build script

`build/build-template.sh <platform> <work dir> <output dir>`, the same script locally and in CI. Slime Buddy's [`build/build-template.sh`](https://github.com/slopmonium/slime-pet/blob/main/build/build-template.sh) is generic apart from `BUILD_NAME`. In outline:

1. Source `versions.env`.
2. Fetch Godot **by commit id**, not tag: `git init`, `git fetch --depth 1 https://github.com/godotengine/godot.git $GODOT_COMMIT`, `git checkout FETCH_HEAD`. Then check `git rev-parse HEAD` equals the pin. Put the work dir **outside** the project checkout (`../godot-build`), or Godot's import will see it.
3. Convert the profile paths with `cygpath -m` when it exists, then check both files from Python (see step 2).
4. `rm -rf editor`.
5. Build with the shared command-line options:
   ```bash
   opts=(target=template_release lto=full d3d12=no metal=no
         profile="$profile" build_profile="$build_profile" progress=no)
   ```
6. Per platform:
   - `linuxbsd`: `scons platform=linuxbsd arch=x86_64 "${opts[@]}"`, then `strip --strip-all`.
   - `windows`: the same with `platform=windows`. Run it from Git Bash on a Windows runner (MSVC). Cross-compiling with MinGW works too, but gives a different binary from Godot's official one.
   - `web`: `scons platform=web threads=no ...`. **Build without threads unless you control the web server's headers.** Threads need `SharedArrayBuffer`, which needs cross-origin isolation headers (COOP/COEP), and GitHub Pages can't send them. The output is `godot.web.template_release.wasm32.nothreads.zip`.
   - `macos`: build `arch=x86_64` and `arch=arm64`, `lipo -create` them into a universal binary, `strip -x`, and zip it inside a copy of `misc/dist/macos_template.app`. The binary goes at `Contents/MacOS/godot_macos_release.universal`.
7. Copy the result into the output dir under the name the export preset expects.

Set `BUILD_NAME=<game>` in the environment to tag the binary's version string.

---

## 5. Export presets

For each preset in `export_presets.cfg`:

```ini
custom_template/debug=""
custom_template/release="build/templates/godot.linuxbsd.template_release.x86_64"
binary_format/embed_pck=true   ; one file to ship (desktop)
```

The release template names:

| Platform | Template |
| --- | --- |
| Linux | `build/templates/godot.linuxbsd.template_release.x86_64` |
| Windows | `build/templates/godot.windows.template_release.x86_64.exe` |
| macOS | `build/templates/macos.zip` |
| Web | `build/templates/godot.web.template_release.wasm32.nothreads.zip` (and set the preset's thread support off to match) |

Export with the **official editor** of the same version, headless:

```bash
godot --headless --path . --import
godot --headless --path . --export-release "<Preset name>" dist/linux/<game>.x86_64
```

Tell users how to export with the standard templates instead: clear **Custom Template ▸ Release**.

### Platform fix-ups

- **Windows per-monitor DPI.** Godot's export manifest asks only for *system* DPI awareness. On a monitor whose scaling differs from the main one, Windows then stretches the window like a bitmap. If the game handles DPI itself, patch the manifest in the exported `.exe` after export: swap Godot's exact manifest for one of the same length declaring `PerMonitorV2`, and fail if Godot's manifest isn't found exactly once. See [`build/windows-dpi-manifest.py`](https://github.com/slopmonium/slime-pet/blob/main/build/windows-dpi-manifest.py). It has to be updated whenever Godot changes the manifest (`platform/windows/export/template_modifier.cpp`).
- **Windows code signing** isn't covered here. Unsigned builds work, but SmartScreen asks first. Tell users: **More info ▸ Run anyway**.
- **macOS** builds come out ad-hoc signed and not notarized. Users open them the first time with right-click ▸ **Open**.

---

## 6. The workflow

Shape (see [Appendix B](#appendix-b-workflow-skeleton) for a skeleton):

```
build-profile ──► template (matrix: linuxbsd, windows, web[, macos]) ──► export ──► release
  (regenerate       restore from cache, or build + save                   (export,     (checksums,
   and diff)        upload as artifact                                     smoke tests, attestations,
                                                                           package)     GitHub release)
                                                                                    └─► pages (web)
```

### Triggers

- `push: tags: ["v*"]`: a release.
- `push: branches: [main]` with `paths:` limited to the template inputs (`build/versions.env`, `requirements.txt`, `python-version`, `custom.py`, `*.gdbuild`, `build-template.sh`, `get-emsdk.sh`, the workflow itself). This fills the cache; see below. **Path filters don't apply to tag pushes**, so the same `push` block can hold both.
- `schedule`: twice a week (say Monday and Thursday), to keep the cache alive.
- `workflow_dispatch`: try a build by hand without releasing. Its builds are attached to the run as artifacts.
- Don't build on every push: templates are slow, and users get builds from releases. **Never use `pull_request_target`.**

### Template cache (the part that saves the most time)

- **Key:** `template-<platform>-<runner os>-<hashFiles(every template input)>`. When any input changes, the key changes and the template is rebuilt.
- Use `actions/cache/restore` and `actions/cache/save` separately, not `actions/cache`, so you decide when to save.
- **GitHub scopes caches by ref.** A cache saved by a tag run can only be read by *that tag*, so `v1.2.4` can't use what `v1.2.3` saved. Every run, tags included, can read the **default branch's** caches. So:
  - tag runs only **restore** (never save: that entry would be useless);
  - runs on `main` save: the push that changes a template input, the scheduled runs and manual runs from `main`.
- **Entries unused for 7 days are deleted.** The twice-weekly scheduled run restores each one, which counts as use, and rebuilds any that are missing. Skip the export job on scheduled runs.
- GitHub **disables scheduled workflows in public repositories after 60 days without activity.** The cache then expires, and the next tag just rebuilds from scratch. Mention it in the docs; it's harmless.
- A tag pushed before the `main` run that changed the inputs has finished won't find a cache, and builds its own templates.
- To force a rebuild, delete the `template-*` entries under **Actions ▸ Caches**.
- Hand templates from the template jobs to the export job with `upload-artifact` and `download-artifact` (pattern `template-*`, `merge-multiple: true`). Don't rely on the cache for that.

### Runners

- Linux templates on **`ubuntu-22.04`**, the oldest supported runner, for an old glibc baseline (as Godot's own CI does). Its GCC 11 is what Godot's CI uses. Export and smoke tests can run on `ubuntu-24.04`.
- Windows on `windows-2025` (MSVC). Use `defaults: run: shell: bash` so every step runs Git Bash with `-eo pipefail` on every OS. Pass relative work dirs (`../godot-build`), not `$RUNNER_TEMP`, whose Windows path confuses tools inside Git Bash.
- macOS hosted runners were often **not available** ("not acquired by Runner of type hosted even after multiple attempts"), and a stuck job holds up the whole release. Keep the macOS matrix entry commented out, with the export and release steps including macOS output only `if` a macOS template exists. Then turning it on is one uncomment.
- Set `timeout-minutes` on every job: 90 for templates, 10–20 for the rest. Use `fail-fast: false` on the matrix.
- `concurrency: group: ${{ github.workflow }}-${{ github.ref }}`, with `cancel-in-progress` true except for tags.

### Making failures readable

Builds fail deep inside long logs. Pipe the build and the export through `tee`, and on failure emit the last 40 lines as an error annotation, so the cause shows on the run's summary page:

```bash
status=0
bash build/build-template.sh "$PLATFORM" ../godot-build build/templates 2>&1 | tee template.log || status=$?
if [ "$status" -ne 0 ]; then
  echo "::error title=Template build failed::$(tail -n 40 template.log | tr -d '\r' | sed 's/%/%25/g' | awk '{printf "%s%%0A", $0}')"
fi
exit "$status"
```

### Smoke tests (in the export job)

- **Desktop (Linux):** `timeout 120 dist/linux/<game>.x86_64 --headless --quit-after 240 2>&1 | tee smoke.log`, then fail if the log matches `SCRIPT ERROR|^ERROR|Parse Error`. **Godot exits 0 even after script errors**, so the exit code alone proves nothing. If the game logs a harmless error under `--headless` (no audio device, say), allow that one line explicitly rather than weakening the check.
- **Web:** serve `dist/web` on localhost, open it in headless Chrome over the DevTools protocol, and wait for the page's loading screen to go away. Fail on a timeout, a page exception, or an engine error printed to the console. [`build/web-smoke-test.mjs`](https://github.com/slopmonium/slime-pet/blob/main/build/web-smoke-test.mjs) does this with Node alone, without Puppeteer or Playwright. Points to note:
  - Chrome needs `--use-angle=swiftshader --enable-unsafe-swiftshader` for WebGL 2 without a GPU.
  - Node 20 (the runner's default) needs `--experimental-websocket`; Node 22 has it built in.
  - What "started" means depends on the HTML shell: check how yours hides its loading screen (Slime Buddy's custom shell removes `#status`) and wait for that.
  - `index.html` doesn't work when opened from `file://`; it needs a server.

### Packaging and release

- One archive per platform (`tar.gz` for Linux, which keeps the executable bit; `zip -X` for Windows), plus `SHA256SUMS.txt`.
- `actions/attest-build-provenance` on the packages. Users verify with `gh attestation verify <file> --repo <owner>/<repo>`.
- **Creating a release on GitHub's web page also creates its tag, which starts the workflow.** So the release job must *add files to* an existing release rather than fail trying to create it again:
  ```bash
  if gh release view "$TAG" --repo "$GITHUB_REPOSITORY" > /dev/null 2>&1; then
    gh release upload "$TAG" --repo "$GITHUB_REPOSITORY" "${files[@]}"
  else
    gh release create "$TAG" --repo "$GITHUB_REPOSITORY" --title "<Game> $TAG" --generate-notes "${files[@]}"
  fi
  ```
  Don't pass `--clobber`: a release's files shouldn't change after publishing.
- Pass `github.ref_name` through `env:` (`TAG: ${{ github.ref_name }}`), never directly inside `run:`. Expanding text into a shell script is how workflows get injected.

### GitHub Pages (web version)

- Upload `dist/web` with `actions/upload-pages-artifact` in the export job, then deploy with `actions/deploy-pages` in its own job, with `environment: github-pages` and `permissions: pages: write, id-token: write`.
- Two settings the user must make once (the agent can't):
  1. **Settings ▸ Pages ▸ Source:** *GitHub Actions*.
  2. **Settings ▸ Environments ▸ github-pages ▸ Deployment branches and tags:** add a **tag** rule `v*`. At first only the default branch may deploy there, so a deploy from a tag run is rejected.
- Without threads, no special headers are needed. If you build with threads, Pages won't work; you'd need a host that can send COOP/COEP headers, or a service-worker workaround.

---

## 7. Supply chain

Aim: everything downloaded is pinned and checked, and nothing a pull request can influence reaches a release.

- **Godot source** by commit id (the commit the release tag points at), checked after checkout.
- **The official editor** used to export: download the release zip and check it against the SHA-512 in the release's `SHA512-SUMS.txt`, pinned in `versions.env`.
- **SCons** is the only Python package (on Python 3.14+, which Godot 4.8+ needs for zstd; see step 2's gotchas). Install it with `pip install --require-hashes --only-binary :all: --no-deps -r build/requirements.txt`, with one wheel pinned by SHA-256. Use the SCons version Godot's own CI uses for that release.
- **Emscripten** (web only):
  - fetch `emsdk` by commit id;
  - download the two archives it would install (the Emscripten release build and its Node.js) yourself, check their SHA-256, and put them in `emsdk/downloads/` under emsdk's file names, so emsdk installs them with `EMSDK_KEEP_DOWNLOADS=1`;
  - fail if emsdk downloaded anything else, and check the archives' hashes again afterwards;
  - use the Emscripten version Godot's CI uses for that release.

  See [`build/get-emsdk.sh`](https://github.com/slopmonium/slime-pet/blob/main/build/get-emsdk.sh).
- **Actions:** only GitHub's own (`actions/*`), each pinned to a **full commit SHA** with the version in a comment. Add a Dependabot config for `github-actions`, with a 7-day `cooldown` and one group. Look up current SHAs when setting up (`git ls-remote https://github.com/actions/checkout 'refs/tags/v*'`; for an annotated tag, use the `^{}` line); don't copy them from an old file.
- **Workflow permissions:** `contents: read` at the top. Only the release job gets `contents: write`, `id-token: write` and `attestations: write`; only the Pages job gets `pages: write` and `id-token: write`. Use `persist-credentials: false` on every checkout.
- **Cache poisoning:** release builds use cached templates only because these hold: only `main` runs of this workflow save them, tag runs never write, there is no `pull_request` workflow that could write a cache, and the key hashes every input. If you add a `pull_request` workflow that builds templates, give it a different key prefix and never save from it.
- Keep every pin in `versions.env`, read by the scripts, so updating Godot is a one-file change plus the profile.

---

## 8. Verify before calling it done

Do all of these locally (a Linux container is enough for Linux and web) before the first tag:

1. `build/build-template.sh linuxbsd` from a **clean** work dir. This checks the fetch by commit, the build and the strip.
2. Regenerate the profile, then check that `git diff` is empty on a second run (it must be deterministic).
3. Export with the custom template and run the smoke test.
4. **Run the whole game on the custom template**, not just the start-up. Visit every screen, open every menu, trigger every feature. Under Xvfb (`Xvfb :99 &` then `DISPLAY=:99`), drive it with a script and take screenshots. Compare them with the same run on the official template; differences are classes or modules you left out. Slime Buddy caught missing theme icons (needed `ImageTexture` and the SVG module) this way.
5. Web: build with the pinned Emscripten, export, and run the web smoke test, with a screenshot.
6. Lint the workflow if you can (`actionlint`), then trigger it by hand (**Run workflow**) before pushing a tag. Check every job, the artifacts and the annotations.
7. After the first `main` run, check **Actions ▸ Caches** has one `template-*` entry per platform. Then push a tag and check the template jobs report a cache hit.

---

## 9. Maintenance

**Updating Godot:**

1. Update `GODOT_VERSION`, `GODOT_COMMIT` (the commit the new tag points at: `git ls-remote https://github.com/godotengine/godot refs/tags/<version>`) and `GODOT_EDITOR_SHA512` (from the release's `SHA512-SUMS.txt`).
2. Update SCons, Emscripten and the Python version to what that Godot release's CI uses (`.github/workflows/*` and `.github/actions/godot-deps/action.yml` in its source; if the latter installs `zstandard`, build with Python 3.14+). `resolve_godot.py` does all three.
3. Re-check every `custom.py` option against the new source (`scons --help`).
4. Regenerate the build profile with the new editor.
5. Check any patched data: the Windows manifest script fails loudly if Godot's manifest changed.
6. Run step 8 again.

**When the game changes:**

- A new engine class (a node type, a resource) means regenerating the profile, or CI fails at the first job.
- A new engine feature (physics, audio, a module) means turning it back on in `custom.py`. Nothing detects that automatically, so step 8's full run is the check.

---

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| The Windows template is much bigger than expected | `lto` set only in `custom.py`; pass `lto=full` on the command line |
| The Windows build asks for the D3D12 SDK, or macOS compiles Metal | `d3d12=no` / `metal=no` must be on the command line |
| Options in `custom.py` have no effect on Windows | SCons didn't find the profile (Git Bash path); use `cygpath -m` and check the file exists |
| Menu arrows, checkboxes or radio buttons are invisible | SVG module off, or `ImageTexture` disabled in the profile |
| Text renders in a fallback font or not at all | `freetype` or `brotli` (WOFF2) left out |
| Textures fail to load | WebP module off without `force_png`, or textures imported before setting it (re-import) |
| A compound control (menu, dropdown) misbehaves on the custom template only | A class it creates internally is disabled; add it to the detector's keep list |
| The `build-profile` job fails | The game uses a new class; regenerate and commit the profile |
| A tag build rebuilds the templates although nothing changed | No `main`-branch cache entry (expired, or the `main` run hadn't finished). Check **Actions ▸ Caches** |
| The release job fails with "release already exists" | The release was created on GitHub first; use the view-then-upload logic |
| The Pages deploy is rejected | The `github-pages` environment needs a `v*` tag rule |
| The web build stays on the loading screen on Pages | A threaded template; build with `threads=no` |
| The macOS job waits forever | Hosted macOS runner unavailable; keep macOS optional |
| The smoke test passes but the game is broken | Godot exits 0 after script errors; grep the log for errors |

---

## Appendix A: `detect_classes.gd`

A generic version of [`build/detect_classes.gd`](https://github.com/slopmonium/slime-pet/blob/main/build/detect_classes.gd). It was written against Godot 4.7; it uses `ClassDB.class_get_api_type`, so on an older 4.x, check that every `ClassDB` method it calls exists. Extend `ALWAYS_KEEP` as section 3 describes.

```gdscript
extends SceneTree
## Writes a Godot build profile listing the engine classes this project never
## uses, so the export templates can leave them out. Keeps a class whenever in
## doubt. Run with the official editor of the pinned version, after --import:
##
##     godot --headless --path . --import
##     godot --headless --path . --script res://build/detect_classes.gd -- build/game.gdbuild

## The editor always keeps these and everything deriving from them.
const ALWAYS_KEEP_TREES: Array[String] = ["Font", "InputEvent", "ShaderInclude", "StyleBox", "Window"]

## Classes the engine needs that a project doesn't name: loaders registered by
## class, defaults every viewport creates, and classes created inside nodes the
## game uses (a disabled class created by the engine skips its constructor's
## project settings). Extend by testing the whole game on the custom template.
const ALWAYS_KEEP: Array[String] = [
	"Image",  # Registers the image loaders.
	"Shader",  # Registers the .gdshader loader.
	"World2D",
	"World3D",
	"StandardMaterial3D",  # Default material.
	"Label",  # Tooltips.
	"ImageTexture",  # SVG theme icons are rendered into it.
	# Inside PopupMenu and its ScrollContainer (remove if no PopupMenu is used).
	"HScrollBar", "LineEdit", "Panel", "PanelContainer", "ScrollContainer",
	"TextureRect", "Timer", "VBoxContainer", "VScrollBar",
]

var _used := {}
var _words := {}
var _members := {}


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
		printerr("usage: godot --headless --path . --script res://build/detect_classes.gd -- <output.gdbuild>")
		quit(2)
		return

	var files: Array[String] = []
	_walk("res://", files)
	for path in files:
		_scan_file(path)
	for word in _words:
		_use(word)
	for root in ALWAYS_KEEP_TREES:
		_use(root)
		for c in ClassDB.get_inheriters_from_class(root):
			_use(c)
	for c in ALWAYS_KEEP:
		_use(c)

	_index_members()
	var changed := true
	while changed:
		changed = false
		for c in _used.keys():
			var p := String(ClassDB.get_parent_class(c))
			if p != "" and not _used.has(p):
				_used[p] = true
				changed = true
			var members: Dictionary = _members.get(c, {})
			for member in members:
				if not _words.has(member):
					continue
				for k in members[member]:
					if not _used.has(k):
						_used[k] = true
						changed = true

	var disabled: Array[String] = []
	for c in ClassDB.get_class_list():
		if not _is_runtime(c) or _used.has(c):
			continue
		if c != "Node" and c != "Resource" and not ClassDB.is_parent_class(c, "Node") and not ClassDB.is_parent_class(c, "Resource"):
			continue
		var parent := String(ClassDB.get_parent_class(c))
		if parent == "" or _used.has(parent):
			disabled.append(c)
	disabled.sort()

	var out_path := args[0]
	if out_path.is_relative_path():
		out_path = ProjectSettings.globalize_path("res://").path_join(out_path)
	var f := FileAccess.open(out_path, FileAccess.WRITE)
	if f == null:
		printerr("Can't write %s: %s" % [out_path, error_string(FileAccess.get_open_error())])
		quit(1)
		return
	f.store_string(JSON.stringify({"type": "build_profile", "disabled_classes": disabled}, "\t") + "\n")
	f.close()
	print("Kept %d classes; disabled %d unused class trees in %s" % [_used.size(), disabled.size(), out_path])
	quit(0)


func _is_runtime(c: String) -> bool:
	return ClassDB.class_exists(c) and ClassDB.class_get_api_type(c) == ClassDB.API_CORE


func _use(c: String) -> void:
	if _is_runtime(c):
		_used[c] = true


func _walk(dir_path: String, out: Array[String]) -> void:
	if FileAccess.file_exists(dir_path.path_join(".gdignore")):
		return
	var dir := DirAccess.open(dir_path)
	if dir == null:
		return
	for file in dir.get_files():
		if file.get_extension() not in ["import", "uid"]:
			out.append(dir_path.path_join(file))
	for sub in dir.get_directories():
		if not sub.begins_with("."):
			_walk(dir_path.path_join(sub), out)


func _scan_file(path: String) -> void:
	var import := ConfigFile.new()
	var importer := ""
	if import.load(path + ".import") == OK:
		importer = import.get_value("remap", "importer", "")
	if importer not in ["keep", "skip"] and ResourceLoader.exists(path):
		var res := ResourceLoader.load(path)
		if res != null:
			_use(res.get_class())

	var ext := path.get_extension()
	if ext not in ["gd", "tscn", "tres"]:
		return
	var text := FileAccess.get_file_as_string(path)
	if ext != "gd":
		var types := RegEx.create_from_string("(?:type=\"|Object\\()(\\w+)")
		for m in types.search_all(text):
			_use(m.get_string(1))
	var ident := RegEx.create_from_string("[A-Za-z_][A-Za-z0-9_]*")
	for m in ident.search_all(text):
		_words[m.get_string()] = true


func _index_members() -> void:
	for c in ClassDB.get_class_list():
		if not _is_runtime(c):
			continue
		var members := {}
		for m in ClassDB.class_get_method_list(c, true):
			_index(members, m.name, m.return)
		for p in ClassDB.class_get_property_list(c, true):
			_index(members, p.name, p)
		for s in ClassDB.class_get_signal_list(c, true):
			for a in s.args:
				_index(members, s.name, a)
		if not members.is_empty():
			_members[String(c)] = members


func _index(members: Dictionary, member: String, info: Dictionary) -> void:
	var names: Array[String] = [String(info.get("class_name", ""))]
	for part in String(info.get("hint_string", "")).split(",", false):
		names.append(part.get_slice(":", part.get_slice_count(":") - 1).strip_edges())
	for n in names:
		if _is_runtime(n):
			if not members.has(member):
				members[member] = []
			if not members[member].has(n):
				members[member].append(n)
```

If the project uses C# or other script languages, extend `_scan_file` to read those files' identifiers too.

---

## Appendix B: workflow skeleton

Replace `<game>`, the preset names and the `<sha> # vN` pins (look up the current full commit SHA of each action's latest release). Slime Buddy's complete, working version is [`.github/workflows/build.yml`](https://github.com/slopmonium/slime-pet/blob/main/.github/workflows/build.yml).

```yaml
name: Build

on:
  push:
    tags: ["v*"]
    branches: [main]
    paths: # Ignored for tags.
      - build/versions.env
      - build/requirements.txt
      - build/python-version
      - build/custom.py
      - build/<game>.gdbuild
      - build/build-template.sh
      - build/get-emsdk.sh
      - .github/workflows/build.yml
  schedule:
    - cron: "17 4 * * 1,4" # Keeps the template cache from expiring (7 days unused).
  workflow_dispatch:

permissions:
  contents: read

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: ${{ !startsWith(github.ref, 'refs/tags/') }}

defaults:
  run:
    shell: bash

jobs:
  build-profile:
    runs-on: ubuntu-24.04
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@<sha> # vN
        with: { persist-credentials: false }
      - run: echo "GODOT=$(bash build/get-godot-editor.sh "$RUNNER_TEMP/godot")" >> "$GITHUB_ENV"
      - run: |
          "$GODOT" --headless --path . --import
          "$GODOT" --headless --path . --script res://build/detect_classes.gd -- build/<game>.gdbuild
          git diff --exit-code build/<game>.gdbuild || { echo "::error::Regenerate build/<game>.gdbuild and commit it."; exit 1; }

  template:
    needs: build-profile
    runs-on: ${{ matrix.os }}
    timeout-minutes: 90
    strategy:
      fail-fast: false
      matrix:
        include:
          - { platform: linuxbsd, os: ubuntu-22.04 }
          - { platform: windows, os: windows-2025 }
          - { platform: web, os: ubuntu-24.04 }
          # - { platform: macos, os: macos-26 }  # Hosted macOS runners are often unavailable.
    steps:
      - uses: actions/checkout@<sha> # vN
        with: { persist-credentials: false }
      - id: cache
        uses: actions/cache/restore@<sha> # vN
        with:
          path: build/templates
          key: template-${{ matrix.platform }}-${{ matrix.os }}-${{ hashFiles('build/versions.env', 'build/requirements.txt', 'build/python-version', 'build/custom.py', 'build/<game>.gdbuild', 'build/build-template.sh', 'build/get-emsdk.sh') }}
      - if: steps.cache.outputs.cache-hit != 'true'
        uses: actions/setup-python@<sha> # vN
        with: { python-version-file: build/python-version }
      - if: steps.cache.outputs.cache-hit != 'true'
        run: python -m pip install --disable-pip-version-check --require-hashes --only-binary :all: --no-deps -r build/requirements.txt
      - if: steps.cache.outputs.cache-hit != 'true'
        env: { PLATFORM: "${{ matrix.platform }}" }
        run: |
          if [ "$PLATFORM" = web ]; then source "$(bash build/get-emsdk.sh "$RUNNER_TEMP/emsdk")"; fi
          status=0
          bash build/build-template.sh "$PLATFORM" ../godot-build build/templates 2>&1 | tee template.log || status=$?
          [ "$status" -eq 0 ] || echo "::error title=Template build failed::$(tail -n 40 template.log | tr -d '\r' | sed 's/%/%25/g' | awk '{printf "%s%%0A", $0}')"
          exit "$status"
      - if: ${{ steps.cache.outputs.cache-hit != 'true' && !startsWith(github.ref, 'refs/tags/') }}
        uses: actions/cache/save@<sha> # vN
        with:
          path: build/templates
          key: ${{ steps.cache.outputs.cache-primary-key }}
      - if: github.event_name != 'schedule'
        uses: actions/upload-artifact@<sha> # vN
        with: { name: "template-${{ matrix.platform }}", path: build/templates/, if-no-files-found: error, retention-days: 7 }

  export:
    if: github.event_name != 'schedule'
    needs: template
    runs-on: ubuntu-24.04
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@<sha> # vN
        with: { persist-credentials: false }
      - uses: actions/download-artifact@<sha> # vN
        with: { pattern: "template-*", path: build/templates, merge-multiple: true }
      - run: echo "GODOT=$(bash build/get-godot-editor.sh "$RUNNER_TEMP/godot")" >> "$GITHUB_ENV"
      - run: |
          chmod +x build/templates/godot.linuxbsd.template_release.x86_64
          mkdir -p dist/linux dist/windows dist/web
          "$GODOT" --headless --path . --import
          "$GODOT" --headless --path . --export-release Linux dist/linux/<game>.x86_64
          "$GODOT" --headless --path . --export-release Windows dist/windows/<game>.exe
          "$GODOT" --headless --path . --export-release Web dist/web/index.html
      - name: Smoke test (Linux)
        run: |
          timeout 120 dist/linux/<game>.x86_64 --headless --quit-after 240 2>&1 | tee smoke.log
          if grep -E "SCRIPT ERROR|^ERROR|Parse Error" smoke.log; then exit 1; fi
      - name: Smoke test (web)
        run: node --experimental-websocket build/web-smoke-test.mjs dist/web
      - run: |
          mkdir -p packages
          tar -C dist/linux -czf packages/<game>-linux-x86_64.tar.gz <game>.x86_64
          (cd dist/windows && zip -q -X ../../packages/<game>-windows-x86_64.zip <game>.exe)
          (cd packages && sha256sum -- * > SHA256SUMS.txt)
      - uses: actions/upload-artifact@<sha> # vN
        with: { name: builds, path: packages/, if-no-files-found: error }
      - if: startsWith(github.ref, 'refs/tags/v')
        uses: actions/upload-pages-artifact@<sha> # vN
        with: { path: dist/web }

  release:
    if: startsWith(github.ref, 'refs/tags/v')
    needs: export
    runs-on: ubuntu-24.04
    timeout-minutes: 10
    permissions: { contents: write, id-token: write, attestations: write }
    steps:
      - uses: actions/download-artifact@<sha> # vN
        with: { name: builds, path: packages }
      - uses: actions/attest-build-provenance@<sha> # vN
        with: { subject-path: "packages/<game>-*" }
      - env: { GH_TOKEN: "${{ github.token }}", TAG: "${{ github.ref_name }}" }
        run: |
          files=(packages/<game>-* packages/SHA256SUMS.txt)
          if gh release view "$TAG" --repo "$GITHUB_REPOSITORY" > /dev/null 2>&1; then
            gh release upload "$TAG" --repo "$GITHUB_REPOSITORY" "${files[@]}"
          else
            gh release create "$TAG" --repo "$GITHUB_REPOSITORY" --title "<Game> $TAG" --generate-notes "${files[@]}"
          fi

  pages:
    if: startsWith(github.ref, 'refs/tags/v')
    needs: export
    runs-on: ubuntu-24.04
    timeout-minutes: 10
    permissions: { pages: write, id-token: write }
    environment: { name: github-pages, url: "${{ steps.deploy.outputs.page_url }}" }
    concurrency: { group: pages, cancel-in-progress: false }
    steps:
      - id: deploy
        uses: actions/deploy-pages@<sha> # vN
```

`.github/dependabot.yml`:

```yaml
version: 2
updates:
  - package-ecosystem: github-actions
    directory: /
    schedule: { interval: monthly }
    cooldown: { default-days: 7 }
    groups:
      actions: { patterns: ["*"] }
```
