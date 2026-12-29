# Token economy: where the tokens really go

## The big costs

- **Long dispatcher sessions.** Every step re-reads the whole history, so cost grows with session length. Wrap up at
  the threshold, then keep going; restart or compact rather than drag a huge session.
- **The starting load.** Instruction files, the memory index, skill and agent descriptions and tool server lists load
  on every step. Measure what loads before the first prompt. Keep always-loaded files to rules that must fire before
  any file is read; move the rest into parts read on demand, with a table of when to read each. Never import a part
  from a loaded file, and scope project-only rules to that project's folder.
- **Screenshots and big outputs.** They stay in history and are re-read on every later step. Browser automation,
  dashboard rebuilds and any job over about 15 steps go to a fresh helper with a short card.
- **Forks.** A fork carries the parent's whole history. The context guard refuses a fork above `FM_FORK_MAX`
  (default 70 percent of `FM_WRAP_AT`; for a 1M window about 150k is a sensible value). Brief a fresh helper instead.

## Measuring

- A helper's completion notice reports only its latest segment, so a run that peaked very high can look small.
  Judge size from a meter that reads the session logs; use the notice as a cross-check only.
- A useful meter is read-only and prints counts, tags, models and paths, never transcript text: runs past each limit,
  context re-read per task tag, whole-suite runs and messages sent to finished helpers. The task tag on every launch
  is what makes this countable.
- Duplicate whole-suite runs are a real cost; duplicate small file reads usually are not.

## Model and effort

Medium effort for small jobs, high by default, maximum only for security, money, legal, migrations, a new plan from
scratch or a bug that failed twice. Say a switch in one line.
