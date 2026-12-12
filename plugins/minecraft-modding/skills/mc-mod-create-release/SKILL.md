---
name: mc-mod-create-release
description: Create a new Minecraft mod project (Forge 1.20.1 or NeoForge 26.x) or add build/release automation to an existing one. Use when starting a mod, setting up Gradle, or adding CI/CD that builds a jar and publishes a GitHub release on a version tag.
---

# Create a mod and its release pipeline

> Skeleton: facts below come from the slopmonium mods (frequency-lens, crafty-storage-bus, item-callouts). Items marked TODO are not yet written up or verified.

## Targets seen so far
| Loader | MC | Java | Reference repo |
|---|---|---|---|
| Forge (ForgeGradle) | 1.20.1 | 17 | slopmonium/frequency-lens, slopmonium/crafty-storage-bus |
| NeoForge | 26.x | 25 | item-callouts (not in a repo yet) |

TODO: project templates per loader (`build.gradle`, `gradle.properties`, `mods.toml` / `neoforge.mods.toml`).

## Project conventions
- Keep `mod_version` in `gradle.properties`; the build accepts `-Pmod_version=` so CI can override it from the tag.
- Put dev-only code in extra source sets that are never bundled in the release jar: `src/gametest` (GameTests) and `src/screenshots` (screenshot director). Verify the release jar contains none of it: `unzip -l build/libs/*.jar`.
- Generate `mods.toml` from a template under `src/main/templates` so the version stays in one place.
- Network: Forge/NeoForge/Mojang/Modrinth maven hosts must be allowed in the cloud environment (maven.minecraftforge.net, libraries.minecraft.net, piston-meta/data.mojang.com, launchermeta.mojang.com, maven.neoforged.net, modmaven.dev, api.modrinth.com). `files.minecraftforge.net` and `api.minecraftservices.com` were blocked and are not needed.

## CI/CD by default
Every new mod gets `.github/workflows/build.yml` that:
1. Triggers on push to `main`, `v*` tags, pull requests and `workflow_dispatch`.
2. Derives the version: from the tag (strip `v`, validate `X.Y.Z[-suffix]`) on tags, else from `gradle.properties`.
3. Builds with `./gradlew build -Pmod_version=$VERSION --no-daemon` on the right JDK and uploads the jar as an artifact.
4. On tags only, a `release` job (`contents: write`) publishes the jar to a GitHub release.

Reference implementation: `slopmonium/frequency-lens/.github/workflows/build.yml`.

**Known pitfall:** if the release was drafted on GitHub first, the tag already has a release and "create release" fails, leaving it without a jar. Make the release step upload to an existing release, or create it if missing (`gh release view` then `gh release upload --clobber` / `gh release create`), as `slopmonium/crafty-storage-bus` does.

## Releasing from a cloud session
- Bump `mod_version`, commit and push to `main`.
- Cloud sessions get HTTP 403 pushing tags. Ask the user to publish a release on GitHub (Releases, Draft a new release, tag `vX.Y.Z`, target `main`); the workflow then attaches the jar. Afterwards confirm with `gh release view vX.Y.Z` that the jar is attached.
- If a release changes the network protocol, say so: server and clients need the same jar.

TODO: add template workflow files under `templates/`.
