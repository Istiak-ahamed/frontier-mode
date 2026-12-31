# Frontier Mode for Antigravity (`agy`)

This folder adapts Frontier Mode's existing Python hooks and skill rules to
Antigravity's native plugin and hook specification without changing any Claude
Code behavior.

## What is included

- `plugin.json`: native Antigravity plugin manifest.
- `hooks.json`: lifecycle hook wiring for `PreInvocation`, `PreToolUse`
  (`run_command` and `invoke_subagent`) and `Stop`.
- `agy_hook_adapter.py`: standard-library, fail-open adapter that translates
  Antigravity's camelCase JSON payloads to the existing scripts in `hooks/`.

## Event mapping

| Antigravity event | Tool matcher | Frontier Mode hooks reused |
|---|---|---|
| `PreInvocation` (`invocationNum == 0`) | none | `last_asks.py` (`again` reprint), `context_guard.py`, `wrap_trigger.py`, `away_guard.py`, `skill_router.py` (scans `.agents/skills` and `~/.gemini/config/skills`) |
| `PreToolUse` | `run_command` | `away_guard.py` (denies push, merge, deploy, publish and migrate while away), `heavy_job_gate.py` |
| `PreToolUse` | `invoke_subagent` | `agent_tag_guard.py` (off unless `FM_TAG_GUARD=1`) |
| `Stop` (`NO_TOOL_CALL`, not `continuationActive`) | none | `last_asks.py` (save asks), `no_idle_stop.py` (returns `continue` once for unstarted `Next (me):`) |

## Install as a workspace plugin

Copy this repo's skill and adapter into `.agents/plugins/frontier-mode/`:

```bash
mkdir -p .agents/plugins/frontier-mode/skills .agents/plugins/frontier-mode/rules
cp adapters/antigravity/plugin.json adapters/antigravity/hooks.json adapters/antigravity/agy_hook_adapter.py .agents/plugins/frontier-mode/
cp -r hooks tools .agents/plugins/frontier-mode/
cp -r skills/frontier-mode .agents/plugins/frontier-mode/skills/
cp AGENTS.md .agents/plugins/frontier-mode/rules/AGENTS.md
```

The adapter automatically uses `hooks/` beside it when installed as a plugin
and falls back to `../../hooks` when run from this repo.

## Environment switches

Every `FM_*` variable documented in the root `README.md` applies unchanged
(`FM_TAG_GUARD`, `FM_AWAY_GUARD`, `FM_NO_IDLE`, `FM_CONTEXT_GUARD`,
`FM_WRAP_TRIGGER`, `FM_LAST_ASKS`, `FM_SKILL_ROUTER`, `FM_SKILL_DIRS`,
`FM_STATE_DIR` and `FM_HOOKS_DIR`).
