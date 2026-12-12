---
name: mc-mod-debug
description: Debug a Minecraft mod: read logs and crash reports, diagnose loading failures, performance problems (spark profiles, headless tick benchmarks), rendering/particle questions, and verify sound mods by recording game audio to a WAV and cross-correlating it with the source clips. Use when a mod crashes, fails to load, lags, or its sound/visual output needs objective verification.
---

# Debug a Minecraft mod

Scripts (run from anywhere; paths relative to this skill):
- `scripts/triage-log.sh [LOG] [MODID...]`: summary of a `latest.log` or captured console log: Done/stop lines, ERROR/WARN counts by logger, lines for your mod ids, distinct exceptions, known failure signatures. Offline-sandbox noise is excluded (`SHOW_NOISE=1` lists it).
- `scripts/verify_audio.py WAV START:CLIP... [--control CLIP]`: checks that clips really play in a recording (see Audio). Run it with `python3 -I`.

## 1. Log and crash-report triage

Where to look: dev runs write `run*/logs/latest.log` (and `debug.log`) and crash reports go to `run*/crash-reports/`. A dedicated server writes to `logs/latest.log` in its own directory. Write the console to a file and grep that file; do not stream it into your context.

Checklist:
1. `scripts/triage-log.sh run/logs/latest.log <modid>`. Did it reach `Done (Ns)!` (server) or the title screen/world (client)? Is there a crash report?
2. Read the **first** ERROR or exception, and the last `Caused by:` of its trace. Later errors are usually consequences.
3. Forge stack frames end with `{re:mixin,pl:mixin:APP:<config>.mixins.json:<MixinClass>,...}`. This lists which mixins were applied to that class, so a crash in a vanilla method can still be traced to the mod that patched it.
4. Check that the build step really passed. `./gradlew build | grep -v ...; echo $?` reports grep's exit code, not Gradle's. Use `echo "gradle_exit=${PIPESTATUS[0]}"`. A session missed a compile error this way.
5. Proof that the mod loaded: its config file appears (e.g. `config/<modid>-common.toml`) and no `<modid>` ERROR lines.
6. For mods that ship server-side, boot a dedicated server with the release jar. Boot it once with only the hard dependencies and once with each optional integration (e.g. GregTech). This catches client-only classes loaded on the server.

Known noise in an offline/cloud sandbox (not your bug):
- `[Yggdrasil Key Fetcher/ERROR] ... Failed to request yggdrasil public key` + `AuthenticationUnavailableException`, `java.io.IOException: Tunnel failed, got: 403`, `UnknownHostException: api.minecraftservices.com`.
- `Mod file .../fmlcore|javafmllanguage|lowcodelanguage|mclanguage-*.jar is missing mods.toml file` (WARN).
- `[EMI/]: [EMI] Untranslated tag #gtceu:...` ERRORs in packs with GregTech. Also `FluidStorageKey{gtceu:liquid} already has an associated fluid` WARNs from GregTech.

Error patterns:
- **Headless client window** (seen): `[EARLYDISPLAY/]: Failed to create window: Couldn't find matching GLX visual` under Xvfb. Set `earlyWindowControl = false` in `run/config/fml.toml`. The error dialog keeps the JVM alive, so kill it. On MC 26.x the OpenGL backend failed the same way, and installing `mesa-vulkan-drivers` (lavapipe) let the Vulkan backend start (check with `vulkaninfo --summary` under `xvfb-run`).
- **Mixin** (no example in the sessions; standard Mixin wording): `Mixin apply failed <cfg>.mixins.json:<Mixin>`, `InvalidInjectionException: Critical injection failure` (the target method's name or signature changed: check the mappings/version), `MixinTransformerError`.
- **Missing dependency / wrong side / registry** (no example in the sessions; standard loader wording, check against your loader version): `Missing or unsupported mandatory dependencies`, `NoClassDefFoundError`/`ClassNotFoundException` for an optional mod's class (an integration class is loaded without a `ModList.get().isLoaded(...)` guard), `Attempted to load class ... for invalid dist DEDICATED_SERVER` (client class reached from common code), `Registry Object not present` (used before registration, or registered on the wrong bus).

### Boot script for a dedicated server (from the "Ender Drawer locator" session)
```bash
cd "$SERVER"; rm -rf world; mkfifo in.fifo 2>/dev/null
( tail -f in.fifo | timeout 300 bash run.sh nogui > "$LOG" 2>&1 ) & pid=$!
exec 3>in.fifo
until grep -q 'Done (' "$LOG" || ! kill -0 $pid 2>/dev/null; do sleep 1; done
sleep 3; echo stop >&3
until grep -q 'All dimensions are saved' "$LOG" || ! kill -0 $pid 2>/dev/null; do sleep 1; done
sleep 2; pkill -f 'tail -f in.fifo'; wait; exec 3>&-; rm -f in.fifo
```
Wait for `Done (`, not `Exception|Error`: the auth noise matches those within seconds. If the script hangs after "Stopping server", a leftover `tail -f in.fifo` is the usual cause. Use `online-mode=false` in `server.properties`.

## 2. Performance diagnosis

**spark profile from a user** (`https://spark.lucko.me/<id>`): download the raw JSON with `curl -sS -o raw.json "https://spark.lucko.me/<id>?raw=1&full=true"`. The data host is `spark-usercontent.lucko.me`. If the proxy returns 403, ask for both hosts to be allowed through the environment tools. Structure:
- `threads[0]` (usually "Render thread" for a client): `children` is a flat node list (`className`, `methodName`, `times[]` per time window, `childrenRefs`), and the roots are `threads[0].childrenRefs`. Total = sum of the roots' `times`.
- `classSources` maps class to mod id. `metadata.sources` is the list of mods actually loaded, with versions. It is more reliable than a modpack page.
- `timeWindowStatistics` (per minute: tps, msptMedian/Max, chunks, entities), `metadata.numberOfTicks`, `metadata.platform` (loader/MC version).

Write small `python3 -I` helpers: (a) an inclusive tree above a threshold; (b) a per-mod total (the first frame owned by each mod); (c) find by name substring; (d) the callers of a hot leaf (e.g. `glBufferData`: walk up to the first frame outside blaze3d/lwjgl); (e) the **share per time window** of each method, to find work that comes and goes.

Reading it:
- CPU or GPU bound: GPU wait is `glfwSwapBuffers` / `drmSyncobjTimelineWait` under `flipFrame`. A few % means CPU-bound, so lowering resolution or shaders will not help.
- `RenderSystem.limitDisplayFPS` (`glfwWaitEventsTimeout`) is deliberate waiting in the frame cap or FPS Reducer, not a cost.
- spark aggregates all frames into one total and cannot show single slow frames. For "low minimum FPS", look for intermittent work: the client tick (20/s; on Forge 1.20.1 `Minecraft.m_91398_`, ~5 ms added to the frame it lands in), `SoundEngine` play calls blocking on `CompletableFuture.join` (sound-start stalls), packet bursts (`BlockableEventLoop`), and windows where the GPU wait jumps.
- Usual suspects in big packs: block-entity renderers (and `getRenderBoundingBox` cost even when culled), particle lighting, custom skies, and HUD item rendering. Report each as a share of frame time with the config option that reduces it.
- Rule out and say so: GC (`GC_active`, `SafepointSynchronize`, old-gen collections), chunk rebuilds (Embeddium builds in the background), class loading/mixin transform, shader packs (Oculus in no-shader mode).
- Vanilla F3+L profiles report only averages over ~10 s, so short stutters disappear. A singleplayer zip may also have a `server` folder. Ask for a spark profile (`/sparkc profiler start`, reproduce the problem, then `/sparkc profiler stop`) taken while the lag happens.

**Headless tick benchmark** (pattern from `crafty-storage-bus/src/gametest/.../TickTimer.java`, `SystemBenchmarkGameTests.java`):
- `TickTimer` subscribes to `ServerTickEvent`/`LevelTickEvent` at `EventPriority.HIGHEST` and `LOWEST`. It brackets the normal-priority handlers, records whole-tick and handler nanos per tick, and reports mean/median/p95.
- Phases in a GameTest sequence: settle, then baseline (empty server), build the scene, idle, warm up (100 ticks), measure (600-1200 ticks). Assert that work actually happened (items moved, items crafted).
- Run each variant and its control (e.g. a regular storage bus) in its own `batch` so they never overlap. Use `required = false`, and gate optional groups behind a system property (`-Pbenchmarks=systems`, read by `BenchmarkFilter`). Log one greppable line, prefixed `[benchmark]`.
- Run `./gradlew runGameTestServer -Pbenchmarks=<group>` and grep the log for `[benchmark`. AE2 exposes per-node time via `TickManagerService.MONITORING_ENABLED` and `getOverallTime(node)`.

## 3. Rendering and particle questions

- Answer from the mod's source for the user's MC version. Run `git ls-remote --heads <repo>` to find the version branch, then `git clone -q --depth 1 --filter=blob:none -b <branch>`, then grep `ForgeConfigSpec|define(|@ConfigVal|@Comment`. If only another version's source is available, say so.
- Whether a particle obeys the Particles video setting: check its `ParticleType` constructor. `super(false, ...)` means `overrideLimiter=false`, so Minimal hides it and Decreased drops some. Particles spawned with `clientLevel.addParticle` from a server packet still cost CPU when another mod hides them.
- Lasers/beams drawn by a block-entity renderer are not particles, and particle settings do not affect them.
- Distance knobs: Chloride/Embeddium++ `culling.tileEntityDistanceX` is a *squared* distance (4096 = 64 blocks). Chloride's `particles.disabled` list takes ids or `modid:all`. Per-mod render ranges (e.g. Functional Storage `DRAWER_RENDER_RANGE`) live in `config/<mod>-client.toml`.
- For visual confirmation in game, use the screenshot director in the `mc-mod-test-verify` skill.

## 4. Verifying sound output (OpenAL to WAV)

OpenAL Soft can write its mix to a file instead of a device:
```bash
printf '[general]\ndrivers = wave\n\n[wave]\nfile = %s/game_audio.wav\n' "$SP" > "$SP/alsoft.conf"
export ALSOFT_CONF=$SP/alsoft.conf   # LIBGL_ALWAYS_SOFTWARE=1 too if using Mesa GL
timeout 1500 xvfb-run -a -s "-screen 0 1280x720x24" ./gradlew runClient --no-daemon --console=plain > "$SP/client_run.log" 2>&1
```
- In `run/options.txt`, mute every category except the one under test (`soundCategory_master:1.0`, `soundCategory_voice:1.0`, and the others `0.0`). Also set `narrator:0`, `pauseOnLostFocus:false`, `onboardAccessibility:false`, `tutorialStep:none`, and enable your resource pack via `resourcePacks:[...]`.
- Drive the client with a scratch-only `ClientTickEvent` self-test class (keep it out of the release jar). It creates a world from the title screen, triggers the sounds at fixed tick counts, logs `SELFTEST ... t=<ms>` lines and `getSoundManager().getChannelDebugString()` (e.g. `Sounds: 1/247` proves a channel started), then calls `mc.stop()`.
- Watch progress with a filtered `tail -F` (`SELFTEST|exit=|FAILED|Exception in|crash report|OpenAL|Sound engine|Unable to play|\[ERROR`). **Wait for the client to exit** before analysing, so OpenAL closes the WAV. The recording was `pcm_f32le`, 48 kHz, stereo.
- Find when sounds played: `python3 -I scripts/verify_audio.py game_audio.wav --regions` (ffmpeg `silencedetect`, -45 dB, 0.4 s). Then verify, starting each window slightly before its region:
  `python3 -I scripts/verify_audio.py game_audio.wav 14.0:flint_and_steel_1.ogg 18.9:diamond_sword_1.ogg 28.9:iron_sword_1.ogg --control crafting_table_1.ogg`
- Always include a control: a clip that should *not* be there. Session result: own clip 0.86-1.00 against control 0.17-0.29. Script defaults: PASS at own >= 0.6 and at least 0.3 above the best control. These thresholds are heuristics from that one run. Items with no clip should produce no new non-silent region.
- `verify_audio.py` needs ffmpeg and numpy. It exits with a hint if numpy is missing, and `--install-numpy` installs it with pip.
