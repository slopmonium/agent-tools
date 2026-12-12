---
name: mc-mod-debug
description: Debug a Minecraft mod: read logs and crash reports, diagnose loading failures, performance problems (profiling), and verify sound mods by recording game audio to a WAV and analysing it. Use when a mod crashes, fails to load, lags, or its sound/visual output needs objective verification.
---

# Debug a Minecraft mod

> Skeleton from earlier sessions. TODO items need detail.

## Logs first
- Dev runs write to `run*/logs/latest.log`; crash reports to `run*/crash-reports/`. Capture the log to a file and grep, do not stream it: `grep -nE "Done \(|ERROR|Exception|<modid>" log`.
- "Mod file ... is missing mods.toml" warnings for fmlcore/javafmllanguage/lowcodelanguage/mclanguage are normal.
- If a boot script hangs after "Stopping server", a leftover `tail -f in.fifo` is the usual cause.

## Performance
- Reference: GameTest benchmarks in `crafty-storage-bus` (`BenchmarkGameTests`, `TickTimer`, `SystemBench`) measure tick cost headlessly.
- spark profiler (`spark.lucko.me`) is reachable from the cloud network; use it for tick-lag diagnosis.
- Distinguish full-tick spikes, sync bursts, GC and GPU-bound stretches before blaming the mod (see the "Star Technology framerate optimization" session).

## Verifying sound
Run the client with OpenAL recording to a WAV, then check that expected clips played at expected times: cut each window with `ffmpeg`, resample to 16 kHz mono, and cross-correlate against the source clip. Always include a control: correlate against a different clip as a baseline. Source: "Minecraft item voice clips mod" session.

TODO: concrete OpenAL recording flags, crash-report triage checklist, mixin and registry error patterns.
