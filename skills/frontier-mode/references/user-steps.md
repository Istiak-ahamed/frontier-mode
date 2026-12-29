# User steps: handing over a command, secrets and the "again" reprint

## Do it before asking

Before asking the user for a manual step, check the connected command-line tools, APIs, tool servers and the
stored credentials you are allowed to use. Do dashboard steps yourself in a browser where you can. Hand over only
what truly needs the user: a password, a passkey, a one-time code, a CAPTCHA or a payment, with the screen left
open on that step. Before any browser or account action, say which account and window you are in.

## Handing over a command

- One command per code block, with one line on what it does and what not to run.
- Prove it first with a dry run where one exists.
- Never include an interactive prompt: the client's shell escape has no keyboard input. Read a secret from the
  clipboard or the OS keychain at run time instead.
- Never place a secret in the command.
- When commands depend on each other, give them one at a time.
- If a permission rule or safety check refused you, do not look for a workaround: hand over the exact command and why.

## Clipboard safety (optional habit)

If you put a command on the clipboard, first check for another session's unrun command with a test that prints only
a count or yes or no. Never print clipboard contents: it often holds a secret the user just copied.

## The "again" reprint

Every command handed over and every open-question list is saved to one per-session file (the last asks hook does
this). When the user's whole message is the reprint word (`FM_AGAIN_WORD`, default "again"), the hook shows that
file word for word and spends no new reasoning.

## Secrets

- Never print, paste, repeat or commit a secret. Read keys from the environment or the OS keychain at run time.
- A secret that reaches a chat, a file or a commit is a severity-1 event: stop, do not repeat it, tell the user.
  Rotation is the user's step.
- Never go hunting for raw tokens. Use the supported login or switch command.
