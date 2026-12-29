# Landing: pushes, worktrees and stale checkouts

## Autonomy level

`FM_AUTONOMY` (in `.crew/frontier-mode.md` or the environment):

- `gated` (default): pushes, deploys, releases and commits to shared branches wait for the user.
- `standard` (opt-in): the agent may push and deploy reviewed work, except money, legal, compliance and messages to
  people, which still wait. Migrations, live settings and production data keep their own checks.

## Before the first push of a session

- Run the project's quota check if it has one (`FM_QUOTA_CMD`): CI minutes left, deploys in the last 24 hours.
- On a deploy-quota alert, hold the push. On a CI-minutes alert, push and say so in one line.
- Batch: one push when the work is called final beats many small deploys.
- Notes and records never go to a deploying branch on their own. Commit them on a branch that does not deploy and
  land them with the next code push.

The opt-in `git-hooks/pre-push` template enforces the quota check, a protected-paths lock (`frontier.lockPaths`)
and the notes-only rule (`frontier.notesOnlyBlock`) per repo.

## Worktrees

- One worktree per parallel lane, cut from the fresh remote main, never from a stale shared checkout.
- Read current state with `git show origin/main:<path>` when the local checkout may be behind.
- Remove a worktree once `git cherry origin/main <branch>` shows no `+` line.
- Before removing anything shared (a linked dependency folder), check what depends on it.
- Land what only one checkout holds before resetting it.
