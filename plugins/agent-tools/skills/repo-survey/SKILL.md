---
name: repo-survey
description: Quickly survey an unfamiliar repository (languages, build/test entry points, CI, docs). Use when starting work in a repo you haven't seen, or when asked to orient or summarize a codebase.
---

# Repo survey

Run the bundled script from the repository root, then summarize the output:

```bash
bash "${CLAUDE_PLUGIN_ROOT}/skills/repo-survey/scripts/survey.sh"
```

Report: primary languages, how to build and run tests, CI setup, and where the docs live. Flag anything missing (no README, no tests, no CI). Keep the summary under 15 lines.
