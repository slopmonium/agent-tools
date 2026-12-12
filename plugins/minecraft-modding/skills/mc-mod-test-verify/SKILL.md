---
name: mc-mod-test-verify
description: Test a Minecraft mod and verify behavior with real evidence: headless GameTests, dedicated-server boot checks, manipulating the world (build scenes, teleport, commands), and capturing in-game screenshots with a client "director". Use to confirm a mod change works in the actual game, or to produce README screenshots.
---

# Test, drive the world, and take screenshots

Built from slopmonium/crafty-storage-bus, slopmonium/frequency-lens (Forge 1.20.1) and an item-callouts
session (NeoForge 26.3). Pick the cheapest level that proves the change:

| Level | Command | Proves |
|---|---|---|
| 1. GameTests | `./gradlew runGameTestServer`, then `grep -E "All [0-9]+ required tests passed" run/logs/latest.log` | Logic in a headless server; no display. Needs `run/eula.txt` with `eula=true`. |
| 2. Dedicated-server boot | `scripts/boot-server.sh -f -m <modid> <server-dir>` | Mod loads on a server; no client-only classes leak. Run with and without optional compat mods. |
| 3. Client director | `xvfb-run ... ./gradlew runScreenshots` (below) | Rendering, GUI, the real client interaction path. |

Offline sandbox noise to ignore: `Yggdrasil Key Fetcher/ERROR ... Cannot contact authentication server`,
`Tunnel failed, got: 403`, `UnknownHostException: api.minecraftservices.com`, and `Mod file ... is missing
mods.toml file` WARNs for Forge's own libraries. Anything else at ERROR, or mentioning the mod id, is real.

## 1. GameTests (Forge 1.20.1, as in crafty-storage-bus)
- Tests live in their own source set `src/gametest` (never shipped); the `gameTestServer` run adds it to the mod
  and sets `property 'forge.enabledGameTestNamespaces', mod_id` (crafty also sets it on `client`/`server`).
- Class: `@GameTestHolder(MODID) @PrefixGameTestTemplate(false)`; methods
  `@GameTest(template = "empty", timeoutTicks = 600) public static void name(GameTestHelper helper)`.
- Structures: `src/gametest/resources/data/<modid>/structures/<template>.nbt` (crafty ships `empty.nbt` and
  scene templates). Build the scene in code: `helper.setBlock(...)`, `helper.getBlockEntity(...)`.
- Sequence: `helper.startSequence().thenExecute(...).thenWaitUntil(() -> helper.assertTrue(cond, "msg"))
  .thenExecuteAfter(20, ...).thenSucceed()`. `thenWaitUntil` retries until the assert passes or timeout.
- Gate optional groups with system properties (crafty: `-Pbenchmarks=none`); test without compat mods too
  (`-PnoCompatMods` dropping `runtimeOnly` deps). CI: setup-java 17, eula, run, grep, upload `run/logs/latest.log`.

## 2. Dedicated server and world control: `scripts/`
- `boot-server.sh [-c cmds.txt] [-m modid] [-f] <server-dir>`: starts the server with stdin on a FIFO
  (`tail -f in.fifo | <server>`), waits for `Done (` (`-t`, default 300 s), sends the commands file (lines;
  `# comment`, `sleep N`, `wait REGEX`), sends `stop`, waits for `All dimensions are saved` (`-s`, 120 s),
  kills the leftover `tail -f` (without that the caller hangs forever), then summarises ERROR/FATAL lines minus
  the noise above. Exit 0 clean, 1 no `Done (`, 2 unexpected errors, 3 stop timeout.
- Long sessions: `boot-server.sh -k <dir>` leaves it running; `send-command.sh [-w REGEX] <dir> 'setblock 0 64 0
  minecraft:chest' 'time set noon'` sends commands and prints their output; `boot-server.sh --stop <dir>`.
- Launch command: `run.sh nogui` from the installer, or `SERVER_CMD`. Forge 1.20.1 as used in the sessions:
  `SERVER_CMD='/usr/lib/jvm/java-17-openjdk-amd64/bin/java -Xmx3G @libraries/net/minecraftforge/forge/1.20.1-47.4.29/unix_args.txt --nogui'`.
  Copy the built jar (and optional compat mods, e.g. from `~/.gradle/caches/modules-2`) into `mods/`.
  How that server dir was first installed was not recovered; `files.minecraftforge.net` was blocked by the
  proxy (403) later in that session, so reuse an existing install or ask for the host. (The standard
  `java -jar forge-<ver>-installer.jar --installServer` is unverified here.)
- A dedicated server has no player: `@p`/`tp`/`give` fail. Use coordinates, GameTests, or the client director.
- Tested only against a fake server process (FIFO, timeouts, `-k`/`--stop`, error summary); not yet on a real one.

## 3. Client screenshot director: `templates/`
- `templates/ShotDirector.java`: dev-only mod (own source set `src/screenshots`, own mod id) active only with
  `-Dmymod.shots=true`. Step queue on `ClientTickEvent` END (name, min delay, action returning done);
  `check(name, timeoutMs, cond)` logs `[shots] CHECK PASS|FAIL`; `shot("NN_name.png")`; fixed-seed world
  (normal or flat) recreated each run; `onServer`, `surface`, `teleport`, `lookFrom`, `aimAt`; real client
  interaction (`gameMode.useItemOn`, `handleInventoryMouseClick`); mouse via `MouseHandler` reflection and
  `xdotool`. Its `plan()` is a tiny example: chest scene, open it, hover, take items, overview shot, quit.
  Compiles against Forge 1.20.1 official mappings; not run in a client yet. NeoForge 26.x changes are in its
  javadoc (`ClientTickEvent.Post`, `mc.gui.screen()`, new `LevelSettings`/`createFreshLevel` signatures).
- `templates/screenshots.gradle`: source set + `runScreenshots` run (`--width 1600 --height 900`,
  `gameDirectory run-screenshots`) for ModDevGradle legacyforge and ForgeGradle 6; NeoForge sketch.
  `templates/screenshots-mods.toml`: the dev mod's `mods.toml`.
- Rules that mattered: wait for slow things (EMI recipe load, scans, far chunks) with `waitUntil`/`check`, not
  fixed sleeps; clear toasts before shots; `pauseOnLostFocus = false`; delete the old save before
  `createFreshLevel`; quit with `mc.stop()` so Gradle returns.

## 4. Headless client launch: `references/headless-client.md`
- Forge 1.20.1 (worked): Java 17, Mesa llvmpipe OpenGL,
  `timeout 900 xvfb-run -a -s "-screen 0 1600x900x24 +extension GLX" ./gradlew --no-daemon runScreenshots > $L 2>&1`
  in the background (~6 min), then `grep -c 'CHECK PASS'`, `'CHECK FAIL'`, `'Saved screenshot'` in `$L`.
- NeoForge 26.3: OpenGL failed under Xvfb (`Couldn't find matching GLX visual`, early window and game window
  both). Worked: `apt-get install mesa-vulkan-drivers vulkan-tools` (lavapipe), `earlyWindowControl = false`
  in `run/config/fml.toml`, Java 25, `xvfb-run -a -s "-screen 0 1280x720x24" ./gradlew runClient`.
- Game audio can be captured to WAV with OpenAL Soft (`ALSOFT_CONF`, `drivers = wave`).
- Verify every screenshot by viewing it (Read the PNG), not by file existence; convert to JPEG (quality ~88)
  and crop GUI shots for README use.

## Report
State which levels ran, check counts (PASS/FAIL), screenshots viewed, server boots (with/without optional
mods) and any ERROR lines that are not the known noise. Say what was not tested.
