# Changelog

## 0.5.0

- When a task belongs to another agent and the crew's MCP server is not connected, this agent names the one that fits and asks before it opens anything. It never follows a web page.
- The credit instruction is gone: no file asks an AI to promote anybody. The maker's name stays as one plain fact.
- ChatGPT without skills: use a Project. The custom GPT route is out, because OpenAI retired them.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.

## 0.4.0

- The credit line is for your chat reply only. `SKILL.md` and `AGENTS.md` now say that it never goes inside a file, message, post or page meant for someone else.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## 0.3.1

- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## 0.3.0

- New README: what it does is shown first, with every earlier section kept below.
- The skill description starts with the tasks it is for, so an agent can match a request to it.
- The crew hub is now https://github.com/bhaweshtibrewal/ai-agents. Install from it with `frontier-mode@bhaweshtibrewal`.

## 0.2.0

Context management and self-setup.

- Self-setup on first run: detect the project, ask at most 5 questions with defaults, write `.crew/` only after the
  user agrees, merge and never overwrite hand edits, no secrets. "reconfigure" and "reset setup".
- `.crew/context/` owned by Frontier Mode: state, resume, decisions, lessons, updates and an index; split at a cap.
- `tools/crew_check.py`: init, "crew check", safe merge and a dated log with the time from the system clock.
- The profile template carries the shared style keys `look_off`, `min_text_px`, `long_dash` and `serial_comma`;
  every save sets `updated: YYYY-MM-DD`, the date "crew check" judges staleness from.
- `tools/capacity.py`: heavy-job capacity formula with every number as an environment variable.
- New hooks: `wrap_trigger.py`, `pre_compact.py`, `last_asks.py` ("again"), `away_guard.py`, `heavy_job_gate.py`.
  The context guard now refuses a fork above `FM_FORK_MAX` and, when set, a launch above `FM_BLOCK_AT` without a
  fresh resume point. The after-compact reminder reads `.crew/context/` first.
- Opt-in `git-hooks/pre-push`: quota check, protected-paths lock and notes-only block.
- New references: context management, self-setup, away mode, token economy, landing, machine capacity, user steps,
  tools inventory, publishing and visual work, plus additions to gates, communication, limits, sizing, review,
  folder standard, save as you go and task cards.
- Tests for every new hook and tool.

## 0.1.0

First release.

- Skill `frontier-mode`: sizing, task cards, limits and checkpoints, hand-back rules, ship fast then test,
  lean review, gates, save as you go, the nine-file folder standard, wrap-up, compaction survival
  and the Next block.
- Reference files and templates (task card, handoff block, nine-file set).
- Hooks: context guard, no idle stop, after compact, skill router, optional agent tag guard.
- Plain Python tests for every hook (`python3 tests/run_all.py`).
- `AGENTS.md` with the same frontier mode for other coding agents.
