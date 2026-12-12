# agent-tools

A Claude Code plugin marketplace with shared skills and reference docs for use across any repository.

## Layout

```
.claude-plugin/marketplace.json        marketplace manifest
plugins/agent-tools/                   the plugin
  .claude-plugin/plugin.json
  skills/repo-survey/                  example skill with a bundled script
  skills/shared-docs/                  cross-project docs, loaded on demand
```

## Use it in a project

Commit this to the project's `.claude/settings.json`; cloud and local sessions then install the plugin automatically:

```json
{
  "extraKnownMarketplaces": {
    "agent-tools": {
      "source": { "source": "github", "repo": "slopmonium/agent-tools" }
    }
  },
  "enabledPlugins": {
    "agent-tools@agent-tools": true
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
