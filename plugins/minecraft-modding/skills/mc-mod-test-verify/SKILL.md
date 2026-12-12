---
name: mc-mod-test-verify
description: Test a Minecraft mod and verify behavior with real evidence: headless GameTests, dedicated-server boot checks, manipulating the world (build scenes, teleport, commands), and capturing in-game screenshots with a client "director". Use to confirm a mod change works in the actual game, or to produce README screenshots.
---

# Test, drive the world, and take screenshots

> Skeleton from slopmonium/crafty-storage-bus and slopmonium/frequency-lens. TODO items still need writing up.

Pick the cheapest level that proves the change:

| Level | Command | Proves |
|---|---|---|
| 1. GameTests | `./gradlew runGameTestServer`, then `grep -E "All [0-9]+ required tests passed" run/logs/latest.log` | Logic in a headless server; no display needed. Needs `run/eula.txt` containing `eula=true`. |
| 2. Dedicated-server boot | Build the jar, copy it (plus optional compat mods) into a scratch server's `mods/`, boot, wait for `Done (`, stop, grep the log | Mod loads on a server; no client-only classes leak in. Run once with and once without optional mods. |
| 3. Client director | Dev client with a screenshot mod (below) | Rendering, GUI, real client interaction path. |

Offline sandbox noise to ignore: one `Yggdrasil Key Fetcher/ERROR ... Cannot contact authentication server`, `Tunnel failed, got: 403`, `UnknownHostException: api.minecraftservices.com`. Anything else mentioning the mod's id is real.

## Driving a server (world control)
- Dedicated server: start it with stdin from a FIFO (`mkfifo in.fifo; tail -f in.fifo | java ... nogui`), then `echo "<command>" > in.fifo` for `setblock`, `fill`, `tp`, `give`, `gamerule`, `time set`. Wait for output lines before the next command. To stop: send `stop`, wait for `All dimensions are saved`, then kill the leftover `tail -f in.fifo` (otherwise the script hangs).
- GameTests: build scenes with `GameTestHelper` and structure `.nbt` files in `src/gametest/resources/data/<modid>/structures/`.
- Client: a dev-only director mod can build scenes through the integrated server (see below). Prefer this over typing commands when the scene must exist at the same moment as a screenshot.

TODO: ready-to-use boot script under `scripts/`.

## Screenshot director pattern
Both Forge mods use a dev-only mod in its own source set (`src/screenshots` or `src/gametest`), active only with a system property (e.g. `-Dmymod.shots=true`), and a Gradle run config `runScreenshots` with `--width 1600 --height 900`.
- A queue of steps advanced on `ClientTickEvent` END; each step has a name, a minimum delay and an action returning done/not-done. Failures are logged and the queue continues.
- Sequence: wait for `TitleScreen` -> create a fixed-seed world -> wait until `mc.level`, `mc.player` and the singleplayer server exist -> build the scene -> aim camera -> clear toasts -> `shot("NN_name.png")` -> interact via the real client path (`gameMode.useItem`, container clicks).
- Add `check(name, timeoutMs, condition)` steps that wait for the result and log pass/fail; grep the log for failures. frequency-lens passed 31 such checks and saved 23 shots.
- Wait for slow things explicitly (e.g. EMI recipe load) instead of fixed sleeps.
- Mouse under Xvfb: GLFW cursor warps do not reach the game; move the X pointer with `xdotool mousemove --window <glfwGetX11Window> x y`.
- Verify screenshots by viewing them (Read the image), not just by file existence. Convert to JPEG for README use to keep size down.

Reference code: `frequency-lens/src/screenshots/.../ShotDirector.java`, `crafty-storage-bus/src/gametest/.../ScreenshotDirector.java`.

TODO: generalized `ShotDirector` template; the exact headless launch recipe (Xvfb display, software GL/Vulkan, Java version) has to be extracted from the item-callouts session, where OpenGL failed under software rendering and Vulkan worked on 26.x.
