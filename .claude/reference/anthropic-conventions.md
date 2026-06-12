# `.claude/` Anthropic conventions — quick reference

Distilled from Anthropic's official Claude Code docs and `github.com/anthropics/skills`. **Authoritative source** is the official docs; this file only exists so we don't reinvent formats. Re-research if formats change.

- Skills: https://code.claude.com/docs/en/skills
- Hooks: https://code.claude.com/docs/en/hooks
- Sub-agents: https://code.claude.com/docs/en/sub-agents
- Settings: https://code.claude.com/docs/en/settings
- Settings JSON Schema: https://json.schemastore.org/claude-code-settings.json
- Examples: https://github.com/anthropics/skills

---

## Skills — `.claude/skills/<name>/SKILL.md`

Required: `name`, `description`. Everything else is optional.

```markdown
---
name: my-skill
description: What it does + when to use it. Description is keyword-matched for auto-discovery — front-load the trigger phrases ("audit", "red team", "critique"...).
allowed-tools: Bash(npm run *), Read, Write   # pre-approve specific tools/commands
disable-model-invocation: false                # true = user-invoked only
user-invocable: true                            # false = Claude-only
model: sonnet                                   # override session model
effort: high                                    # low | medium | high | xhigh | max
context: fork                                   # 'fork' = run in subagent
agent: Explore                                  # which subagent type if context: fork
paths: src/**/*.ts                              # auto-load when files matching glob are touched
argument-hint: "[label]"                        # CLI autocomplete hint
arguments: [label]                              # named positional args
---

# Skill body — the instructions Claude follows

Keep main SKILL.md focused (target ~500 lines max). For long supporting
material, bundle alongside and reference:

- `reference.md` — detailed docs, lazy-loaded
- `examples.md` — usage examples
- `scripts/<helper>.sh` — executable utilities
- `assets/<template>.md` — templates, data
```

**Two patterns in this repo:**

1. **Skill-as-prompt-template** (e.g. `red-team-review`, `design-critique`): SKILL.md body is a template Claude fills and sends to an `Agent`. No external scripts.
2. **Skill-as-shell-orchestrator** (e.g. `citation-audit`): SKILL.md body documents how Claude should invoke `curl` / scripts with sane defaults and enforced caps.

---

## Hooks — configured in `settings.json`, NOT separate files

Hooks live in `.claude/settings.json` under the `hooks` key. The `.claude/hooks/` directory holds *referenced* shell scripts.

```jsonc
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "if": "Bash(rm *)",
            "command": "./.claude/hooks/block-rm.sh",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

**Hook types:** `command`, `http`, `prompt`, `agent`.
**Event types:** `PreToolUse`, `PostToolUse`, `SessionStart`, `CwdChanged`, `FileChanged`, `UserPromptSubmit`, `Stop`.

Hooks are how you make automated behaviors stick — memory or skill prose alone can't make Claude run something deterministically.

---

## Sub-agents — `.claude/agents/<name>.md`

```markdown
---
name: code-reviewer
description: Reviews code for quality and best practices. Use after substantial changes.
tools: Read, Glob, Grep
disallowedTools: Write, Edit
model: sonnet
maxTurns: 5
isolation: worktree
---

You are a senior code reviewer...
```

Use a custom agent for *recurring* delegation patterns the user wants visible. Use inline `Agent` calls for one-off delegation.

---

## Settings — `.claude/settings.json` (committed) and `settings.local.json` (gitignored)

```jsonc
{
  "$schema": "https://json.schemastore.org/claude-code-settings.json",
  "permissions": {
    "allow": ["Bash(npm run *)", "Bash(curl *)"],
    "deny":  ["Read(./.env*)"]
  },
  "env":   { "NODE_ENV": "development" },
  "hooks": { /* see Hooks */ },
  "model": "sonnet"
}
```

**Scope precedence (higher wins):**

1. `~/.claude/settings.json` (user, all projects)
2. `.claude/settings.json` (project, committed)
3. `.claude/settings.local.json` (project, gitignored)
4. Org/managed settings

---

## When to update this file

- A skill, hook, agent, or settings field doesn't behave the way this doc says
- Anthropic ships a new artifact type or deprecates one
- A pattern in this repo diverges from the canonical shape and needs to be documented as a deliberate exception

If in doubt, re-fetch the official docs URLs at the top.
