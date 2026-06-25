# org-ai-tooling — Central Skills & Config Governance

Single source of truth for Claude Code across the org: shared **skills**, **slash
commands**, **conventions** (`CLAUDE.md`), and **telemetry/permission policy**
(`managed-settings.json`). Distributed as a **plugin marketplace** so every developer
gets the same governed setup with versioning and auto-update.

## Layout
```
.claude-plugin/marketplace.json     # marketplace catalog
plugins/org-standards/              # a plugin (skills + commands)
  .claude-plugin/plugin.json
  skills/secure-coding/SKILL.md
  commands/new-service.md
CLAUDE.md                           # org-wide conventions
managed-settings.json               # telemetry + plugin allow-list (MDM-enforced)
```

## Install (developer, self-service)
```
/plugin marketplace add org/ai-tooling      # this repo (git URL or org/name)
/plugin install org-standards@org-ai-tooling
```

## Govern org-wide (platform team)
Two enforcement layers, both via `managed-settings.json` deployed by MDM
(macOS: `/Library/Application Support/ClaudeCode/managed-settings.json`):

- **Auto-install** the marketplace + approved plugins for everyone.
- **Allow-list** plugins so only vetted ones can be installed (`disableAllExternal`
  + explicit `allowedPlugins`). See `managed-settings.json`.

This pairs with the **LiteLLM** plugin-marketplace governance for orgs routing
through the gateway (admins approve which plugins are available centrally).

## Adding a skill
1. Add `plugins/<plugin>/skills/<name>/SKILL.md` (YAML frontmatter: `name`, `description`).
2. Bump the plugin `version`.
3. PR → review → merge. Developers get it on next `/plugin update`.
