# Headless client recipe (Xvfb, software rendering)

Recovered from two real cloud sessions (Ubuntu 24.04 container, no GPU, Mesa 25.2.8 / llvmpipe, LLVM 20).
Commands are as run there; anything not seen working is marked **unverified**.

## Forge 1.20.1 (OpenGL via llvmpipe): worked, 31 checks + 23 screenshots per run

- Java 17 (`/usr/lib/jvm/java-17-openjdk-amd64`; ForgeGradle/legacyforge tooling also wants 17).
- `Xvfb`/`xvfb-run` and Mesa were preinstalled. `+extension GLX` on the Xvfb screen; 24-bit depth;
  screen size = window size passed by the run config (`--width 1600 --height 900`).
- No `LIBGL_ALWAYS_SOFTWARE` was needed (llvmpipe is the only driver anyway).

```sh
rm -rf run-screenshots/screenshots            # so stale shots can't pass for new ones
L=$SCRATCH/shots.log
timeout 900 xvfb-run -a -s "-screen 0 1600x900x24 +extension GLX" \
  ./gradlew --no-daemon runScreenshots > $L 2>&1; echo "HARNESS_EXIT $?" >> $L
```

Run it with `run_in_background: true` (a full harness took about 6 minutes; one with GregTech loaded used
`-Xmx6G` via `jvmArgument` in the run config). Then wait on the log, not with sleeps:

```sh
until grep -q HARNESS_EXIT $L; do sleep 5; done   # itself in a background Bash call or Monitor
echo "PASS $(grep -c 'CHECK PASS' $L)  FAIL $(grep -c 'CHECK FAIL' $L)"; grep 'CHECK FAIL' $L
grep -c 'Saved screenshot' $L
grep -E "Could not enable|<modid>.*(ERROR|Exception)" $L | head
```

Start the server-side boot test (scripts/boot-server.sh) only after the harness finishes: running both at
once slows the client and makes timed checks flaky.

## NeoForge 26.3 (SDL3 window, Vulkan/OpenGL backends): Vulkan via lavapipe worked, OpenGL did not

- Java 25: `export JAVA_HOME=/usr/lib/jvm/java-25-openjdk-amd64`.
- Attempt 1, OpenGL, `LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a -s "-screen 0 1280x720x24" ./gradlew runClient`:
  **failed** in NeoForge's early loading window: `[EARLYDISPLAY/]: Failed to create window: Couldn't find
  matching GLX visual`, then a modal error dialog that hangs the JVM (kill it). `glxinfo -B` under the same Xvfb
  showed OpenGL 4.5 llvmpipe working, so plain GLX was fine.
- Attempt 2: `earlyWindowControl = false` in `run/config/fml.toml` got past the early window, but the game's
  own renderers then **failed**: OpenGL with the same GLX visual error (SDL3's GL attribute request does not
  match the Xvfb visuals) and Vulkan because no driver offered window surfaces.
- Attempt 3, **worked**: install Mesa's software Vulkan driver (lavapipe), keep `earlyWindowControl = false`,
  drop `LIBGL_ALWAYS_SOFTWARE`:

```sh
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq mesa-vulkan-drivers vulkan-tools
xvfb-run -a -s "-screen 0 1280x720x24" vulkaninfo --summary | grep -E "deviceName|VK_KHR_x(cb|lib)_surface"
#   expect: deviceName = llvmpipe (LLVM ...), VK_KHR_xcb_surface, VK_KHR_xlib_surface
sed -i 's/^earlyWindowControl = true/earlyWindowControl = false/' run/config/fml.toml  # exists after 1st run
export JAVA_HOME=/usr/lib/jvm/java-25-openjdk-amd64
timeout 1500 xvfb-run -a -s "-screen 0 1280x720x24" ./gradlew runClient --no-daemon --console=plain \
  > $SCRATCH/client_run.log 2>&1; echo "exit=$?" >> $SCRATCH/client_run.log
```

  The client then reached the title screen, created a world and ran the in-game self-test. Whether the
  game picked Vulkan by itself or needed a setting was not recorded (**unverified**); check the log for the
  backend it reports. Screenshots were not taken in that session (**unverified** on 26.x).
- Watch progress with Monitor on the log, e.g.
  `tail -n +1 -F client_run.log | grep -E --line-buffered "SELFTEST|exit=|FAILED|Exception in|crash report|Failed to create backend|\[ERROR"`.

## Capturing game audio (optional; worked on 26.3)

OpenAL Soft can write the mix to a WAV file instead of a sound card. `alsoft.conf`:

```
[general]
drivers = wave

[wave]
file = /abs/path/game_audio.wav
```

Run the client with `ALSOFT_CONF=/abs/path/alsoft.conf`. The WAV is only finalised when the client exits
(quit from the director with `mc.stop()`); then check it with `ffmpeg -af silencedetect` or correlate it
against the source clip.

## Screenshots: save, view, ship

- `Screenshot.grab(mc.gameDirectory, name, ...)` writes `<gameDir>/screenshots/<name>`; the log line
  `[shots] Saved screenshot as <name>` confirms it. Count them: `grep -c 'Saved screenshot' $L`.
- Look at each one with the Read tool (it displays images). A file existing proves nothing: shots can be
  black, show the title screen, a toast, or the wrong camera angle.
- README images: convert to JPEG and crop GUI shots, e.g.
  `python3 -c "from PIL import Image; Image.open('a.png').convert('RGB').save('docs/screenshots/a.jpg', quality=88)"`
  and `Image.open('b.png').crop((530,130,1325,475)).save(...)` for a menu close-up.
- To match a regenerated shot to an older README image, compare downscaled greyscale versions
  (`ImageChops.difference` sum at 160x90) and take the closest.

## Mouse under Xvfb

GLFW cursor warps don't reach the game under Xvfb. Hovering (tooltips) worked by setting `MouseHandler.xpos/ypos`
by reflection (frequency-lens) or by moving the X pointer with
`xdotool mousemove --window <GLFWNativeX11.glfwGetX11Window(handle)> x y` (crafty-storage-bus). Both are in
templates/ShotDirector.java. xdotool may need `apt-get install -y xdotool` (**unverified** whether it was preinstalled).
