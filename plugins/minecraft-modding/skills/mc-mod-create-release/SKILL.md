---
name: mc-mod-create-release
description: Create a new Minecraft mod project (Forge 1.20.1 or NeoForge 26.x) or add build/release automation to an existing one. Use when starting a mod, setting up Gradle, or adding CI/CD that builds a jar and publishes a GitHub release on a version tag.
---

# Create a mod and its release pipeline

Facts come from the slopmonium mods (frequency-lens, crafty-storage-bus) and item-callouts (NeoForge 26.3). Copyable files are in `templates/`.

## Targets and templates
| Loader | MC | Java | Gradle | Template | Based on |
|---|---|---|---|---|---|
| Forge, ForgeGradle `[6.0.16,6.2)` | 1.20.1 | 17 | 8.8 | `templates/forge-1.20.1/` | crafty-storage-bus (+ frequency-lens screenshots mod) |
| NeoForge, ModDevGradle `2.0.149` | 26.3 | 25 | 9.2.1 | `templates/neoforge-26.x/` | item-callouts, files as written in its session |
| (any) | | | | `templates/.github/workflows/build.yml` | frequency-lens + crafty-storage-bus release fix |

Alternative for Forge 1.20.1: frequency-lens uses ModDevGradle's `net.neoforged.moddev.legacyforge` 2.0.149 on Gradle 8.14.3 instead of ForgeGradle. Not templated; copy from that repo if wanted.

Template contents:
- `build.gradle`, `gradle.properties`, `settings.gradle`, `.gitignore`.
- `src/main/templates/META-INF/mods.toml` (Forge) or `neoforge.mods.toml` (NeoForge), expanded by the `generateModMetadata` task from `gradle.properties`.
- A minimal `@Mod` class in `src/main/java/com/example/modid/`.
- Forge only: `src/main/resources/pack.mcmeta` (pack_format 15), and the dev-only source sets `src/gametest` (GameTests, merged into the main mod in dev runs; ships an `empty` 8x4x8 structure) and `src/screenshots` (a separate `modid_shots` dev mod with its own static mods.toml).
- No Gradle wrapper. Generate it (`gradle wrapper --gradle-version <ver>`) or copy `gradlew`, `gradlew.bat`, `gradle/wrapper/` from a sibling mod and set `distributionUrl` to the Gradle version above.

### Placeholders to replace
| Placeholder | Where |
|---|---|
| `mod_id=modid`, `mod_name=Example Mod`, `mod_group_id`, `mod_authors`, `mod_description` | `gradle.properties` |
| package `com.example.modid`, class `ExampleMod`, `MOD_ID = "modid"` | `src/*/java/` (move the directories) |
| `modid_shots`, `modid.screenshots` | Forge `src/screenshots/` |
| `rootProject.name = 'example-mod'` | `settings.gradle` |
| `SLUG`, `slug_version`, `othermod` (commented compat examples) | `build.gradle`, `gradle.properties`, mods.toml |
| `JAVA_VERSION`, `ARTIFACT_NAME`, `RELEASE_TITLE` | `env:` at the top of `build.yml` |

Quick rename after copying (check the diff afterwards):
`grep -rlI --exclude-dir=.git --exclude-dir=.gradle 'modid' . | xargs sed -i 's/com\.example\.modid/net.you.yourmod/g; s/modid/yourmod/g'`, then move the `com/example/modid` package directory in each source set, and (Forge) `src/gametest/resources/data/modid` to the new mod id.

### Compat dependencies
- Forge: dependencies go through `fg.deobf(...)`. Required: `implementation` + `mandatory=true`. Optional: `compileOnly` + dev `runtimeOnly` (skipped with `-PnoCompatMods`) + `mandatory=false`, and guard calls with `ModList.get().isLoaded(...)`. Modrinth mods: `maven.modrinth:<slug>:<version>` behind an `exclusiveContent` filter.
- NeoForge: plain `compileOnly`/`runtimeOnly` (no deobf), `type = "optional"` in `neoforge.mods.toml`. The commented examples are unverified: item-callouts had no dependencies.
- Mods that bundle libraries via jar-in-jar (e.g. GregTech) need those libraries extracted for `compileOnly`; see the `extractGtceuLibraries` task in frequency-lens/build.gradle.

## Project conventions
- Keep `mod_version` in `gradle.properties`; `-Pmod_version=` overrides it, so CI sets the version from the tag.
- Dev-only code goes in extra source sets that the `jar` task never includes. Check the release jar: `unzip -l build/libs/*.jar` must show only `com/example/modid/...`, `META-INF/mods.toml`, `pack.mcmeta` and your assets/data.
- Forge runs: `runClient`, `runServer`, `runGameTestServer` (headless, runs GameTests and exits), `runScreenshots` (dev client with the screenshot mod, game dir `run-screenshots/`).
- NeoForge 26.x: the jar is `<mod_id>-<mc_version>-<mod_version>.jar`. A client-only mod sets `side = "CLIENT"` on its dependencies (item-callouts did); the template defaults to `BOTH`.
- Network: these hosts must be allowed in the cloud environment: maven.minecraftforge.net, maven.neoforged.net, libraries.minecraft.net, piston-meta.mojang.com, piston-data.mojang.com, launchermeta.mojang.com, services.gradle.org, plugins.gradle.org, modmaven.dev, api.modrinth.com. `files.minecraftforge.net` and `api.minecraftservices.com` were blocked and are not needed.
- JDKs in a cloud container: `apt-get install -y openjdk-17-jdk-headless` / `openjdk-25-jdk-headless` (run `apt-get update` first), then `JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 ./gradlew build`.

## CI/CD by default
`templates/.github/workflows/build.yml`:
1. Triggers on push to `main`, `v*` tags, pull requests and `workflow_dispatch`.
2. Version: on tags, the tag minus `v`, validated as `X.Y.Z` with optional `-suffix`/`+suffix`; otherwise `mod_version` from `gradle.properties`.
3. Builds with `./gradlew build -Pmod_version=$VERSION --no-daemon` on `JAVA_VERSION` and uploads `build/libs/*.jar` as artifact `<ARTIFACT_NAME>-<version>`.
4. On tags only, the `release` job (`contents: write`) uploads the jar with `--clobber` if the release exists (drafted on GitHub first), else creates it with generated notes, marked prerelease when the version has a `-suffix`.

Known pitfall, fixed in the template: `softprops/action-gh-release` "create release" (frequency-lens) fails when the release was drafted on GitHub first, leaving it without a jar. crafty-storage-bus's `gh release view` / `upload --clobber` / `create` step handles both cases.

## Checklist: new mod, end to end
1. Copy `templates/<loader>/` into the new repo, plus `templates/.github/`. Remove `src/gametest` / `src/screenshots` (and their `sourceSets`/runs) if not wanted.
2. Replace the placeholders (table above); set `JAVA_VERSION` in `build.yml` to 17 (Forge) or 25 (NeoForge).
3. Add the Gradle wrapper for the version in the table; `chmod +x gradlew`; commit `gradle/wrapper/gradle-wrapper.jar`.
4. Check the newest loader build on maven.neoforged.net / maven.minecraftforge.net and update `forge_version` / `neo_version` if needed.
5. `./gradlew build -Pmod_version=0.0.1-test`; confirm the jar name and that `unzip -l` shows no gametest/screenshots classes.
6. Run `runClient` (and `runGameTestServer` on Forge) to check the mod loads.
7. Add README and LICENSE (MIT in the slopmonium mods), commit and push to `main`; check the Actions run is green.
8. Release as described below.

## Checklist: add CI to an existing mod
1. Make sure `gradle.properties` has `mod_version=` and `build.gradle` reads it (`version = mod_version`, and mods.toml uses `${mod_version}`); otherwise `-Pmod_version` has no effect.
2. Make sure `gradlew` is committed and executable, and the wrapper jar is committed.
3. Copy `templates/.github/workflows/build.yml`; set `JAVA_VERSION`, `ARTIFACT_NAME`, `RELEASE_TITLE`. Change `branches: [main]` if the default branch differs.
4. If the build needs secrets or private mavens, add them to the workflow; the template assumes public repositories.
5. Validate: `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/build.yml'))"`; push and check the run.
6. If an older workflow publishes releases with `softprops/action-gh-release`, replace that step with the template's `gh release` step.

## Releasing from a cloud session
- Bump `mod_version`, commit and push to `main`.
- Cloud sessions get HTTP 403 pushing tags. Ask the user to publish a release on GitHub (Releases, Draft a new release, tag `vX.Y.Z`, target `main`); the workflow then attaches the jar. Afterwards confirm with `gh release view vX.Y.Z` that the jar is attached.
- If a release changes the network protocol, say so: server and clients need the same jar.

## Verification status (Dec 2026)
- Verified in a cloud container: both templates as shipped build with `-Pmod_version=1.2.3` (Forge: JDK 17, Gradle 8.8, Forge 47.4.29 -> `modid-1.2.3.jar`; NeoForge: JDK 25, Gradle 9.2.1, NeoForge 26.3.0.118 -> `modid-26.3-1.2.3.jar`). Each jar has only the `@Mod` class, the expanded mods.toml (version 1.2.3) and, for Forge, pack.mcmeta. Forge `gametest`/`screenshots` compile, and `runGameTestServer` passes the example test.
- Not verified: `runClient`/`runScreenshots` for either template; the commented compat-dependency examples; NeoForge GameTests/extra source sets (item-callouts had none); the workflow on GitHub itself (YAML parsed with `yaml.safe_load`, and the version regex and prerelease logic were checked in bash only).
- NeoForge versions are what item-callouts used (recovered from its session transcript); newer 26.x builds may need a different ModDevGradle or Gradle version.
- Template gotcha: `expand` treats every `$` in a mods.toml template as Groovy, comments included. A literal `${...}` in a comment fails the build.
