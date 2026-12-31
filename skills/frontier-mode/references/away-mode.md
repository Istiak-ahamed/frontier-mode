# Away mode: keep building while the user is away

Away mode starts only when the user says the trigger word (`FM_AWAY_WORD`, default "away"). Never call ordinary
work an away run unless the user used the word. The away guard hook sets a marker and clears it when the user is back.

## While away

- Walk the project's backlog before going quiet. Anything that is not money, legal wording, a message to a person
  or the user's own click gets built, behind an off switch (a feature flag) where it touches live behaviour, or
  drafted as a spec plus one question.
- Fill helpers up to the capacity limit (`references/machine-capacity.md`), not one at a time.
- Each lane works on its own branch or worktree.
- Never push, merge into a shared branch, apply a live migration, change a live setting, take an open decision or
  mark anything verified live. The away guard refuses the common commands; the rule covers the rest. It does not see an
  alias, a script whose name does not say deploy, release, publish or migrate, a web request (`curl`, `gh api`) or a tool
  it does not know.
- A refused action becomes a written command in the one waiting list, with one line on what it does.

## The one waiting list

The user's waiting steps live in ONE list (`.crew/context/state.md`, section "Waiting on the user"). Name it once
when the user is back. `Next (you)` points to the list; it never restates it in every reply.

## On return

A short report, in this order: what landed (with paths and checks), what waits on the user (the list), what is next.
