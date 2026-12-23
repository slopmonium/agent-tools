# agent-tools

<img src="assets/icon.png" alt="icon" width="92" align="right">

A Claude Code plugin marketplace with shared skills and reference docs for use across any repository.

## Layout

```
.claude-plugin/marketplace.json        marketplace manifest
plugins/agent-tools/                   the plugin
  .claude-plugin/plugin.json
  skills/repo-survey/                  example skill with a bundled script
  skills/shared-docs/                  cross-project docs, loaded on demand
  skills/blender/                      drive Blender through its MCP server, also without a screen
  skills/blender-characters/           make and convert stylised game characters: model, skeleton, moves, glTF
plugins/minecraft-modding/             Minecraft mod skills (separate plugin)
  skills/mc-mod-create-release/        scaffold + tag-triggered CI/CD
  skills/mc-mod-test-verify/           GameTests, server boot, world control, screenshots
  skills/mc-mod-debug/                 logs, profiling, audio verification
plugins/godot-tools/                   Godot tools (separate plugin)
  skills/godot-optimized-ci/           size-optimized pinned CI/CD for any Godot 4 version
```

## Use it in a project

Enable only the plugins a project needs (drop the `minecraft-modding` line for non-Minecraft repos). Commit this to the project's `.claude/settings.json`; cloud and local sessions then install the plugin automatically:

```json
{
  "extraKnownMarketplaces": {
    "agent-tools": {
      "source": { "source": "github", "repo": "slopmonium/agent-tools" }
    }
  },
  "enabledPlugins": {
    "agent-tools@agent-tools": true,
    "minecraft-modding@agent-tools": true,
    "godot-tools@agent-tools": true
  }
}
```

Or install manually:

```
/plugin marketplace add slopmonium/agent-tools
/plugin install agent-tools@agent-tools
```

## Adding things

- New skill: `plugins/agent-tools/skills/<name>/SKILL.md`
- New shared doc: add a file under `skills/shared-docs/reference/` and list it in that `SKILL.md`
- Bump `version` in `plugin.json` when you publish changes.
