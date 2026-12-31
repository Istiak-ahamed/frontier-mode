# Changelog

## 0.5.2

- Fixed: while you were away, the away guard let through `twine upload`, `alembic upgrade` and `downgrade`, `wrangler d1 migrations apply`, `wrangler rollback`, `supabase migration up`, `eas submit`, `eas update`, `vercel promote` and `vercel rollback`. They are refused now. With `--local` a migration still runs. It also looks behind `python -m`, `uv run` and `poetry run`.
- Fixed: a quota command in `FM_QUOTA_CMD` that was missing or mistyped ended the pre-push hook before it looked at the protected paths, and the push went through. The hook names the command now and goes on with the other checks. The hook is a copy in your repo: copy `git-hooks/pre-push` again to get this.

## 0.5.1

- Fixed: while you were away, the away guard let through `git -C folder push`, `git --no-pager push`, `FOO=1 git push`, a push on the second line of a command and a push inside `bash -c`, `$(...)`, `if` or `sudo -u`. It reads every part of the command now.
- Fixed: the away guard did not know `gh pr merge`, `terraform apply`, `kubectl apply`, `helm upgrade`, `docker push`, `vercel --prod` or a script named deploy, release, publish or migrate. The text now says what it still does not see: aliases, web requests and scripts with other names.
- Fixed: an `FM_AWAY_DENY` or `FM_HEAVY_PATTERNS` that is no valid pattern turned the hook off without a word. The built-in list stays on now. When the away guard cannot be switched on, it says so.
- The away guard takes a second look at the whole text when a command holds `$(...)`, backticks, a here-document or `$'...'`. It may refuse a text that only mentions a push. The note says how to go on. It is a seat belt against mistakes, not a wall against somebody who wants around it.
- Fixed: the away guard refused `git merge-base`, which changes nothing.
- Fixed: the pre-push hook did not see protected files in the first commit of a repo, files moved out of a protected folder, names with an accent or changes on top of a remote commit that was never fetched. In that last case it refuses and asks for `git fetch`.
- Fixed: `crew_check.py merge` read a note further down the file as the setting. It reads keys only above the notes. A key with a bullet or a capital counts. Windows line ends stay.
- Fixed: "not started" in the Next (me) line counted as started for the no idle stop.
- Fixed: a limit written as `300k` or `300,000` was ignored and the default was used.
- `again` says when the saved text was cut. `crew_check.py check` on a folder that does not exist ends with exit code 2.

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
