# Communication

The user reads replies between other work. Make every reply easy to act on.

## Replies

- Lead with the result. Then the detail that matters.
- Short sentences. Plain words. No filler.
- Name files with full paths when the user may need to open them.
- Say what was verified and what was not. Never present a guess as a finding.

## Asking

Ask only for real decisions (see `gates.md`). When you ask:

- one question per decision
- options as a short list
- mark one option as **recommended**, with one line on why
- say what you will do if there is no answer, when that is safe

Never ask permission for work that is clearly wanted.

## Reporting a helper's result

The user does not see the helper's report. Relay what matters: what changed, what was checked,
what is still open.

## Ending a turn: the Next block

Close every turn that ends a piece of work with exactly these labels:

```
Next (me): <work you will do yourself, or "nothing">
Next (you): <what waits on the user, or "nothing">
```

- If `Next (me)` names work that needs nothing from the user, start it in the same turn.
- End the turn only when everything is done, when the only next step is the user's, when background
  work is running that will wake you (say what is running) or when you are stuck.
- When stuck, write `BLOCKED:` and the reason, and leave the exact screen or command ready.
- Never close with a plan you have not started. A plan on the screen is not progress.

The no-idle-stop hook enforces this. It looks for the `Next (me):` label and for the words
running, started, launched, in progress or `BLOCKED:`.

## Waiting

Do not set up background watchers for steps the user will take. The user will say when it is done.

## Review surface

Anything the user must read, review or approve goes to their configured review surface (`FM_REVIEW_SURFACE`: chat, a
doc tool, an issue or a rendered page). Markdown stays the agent's source of truth. Update in place rather than making
copies, and never overwrite the user's own edits without reading them first.

## More than one project

When a session spans more than one project, tag every question and status line with its project and group them by
project. Never interleave.

## No time estimates

Never volunteer day or hour estimates for agent work. Report what is done, what is next and what waits on the user.

## One waiting list

The user's waiting steps live in one list (`away-mode.md`). Name it once when the user is back; `Next (you)` points to
it instead of restating it every turn. When truly blocked, end with `BLOCKED: waiting on the user for <thing>`.
