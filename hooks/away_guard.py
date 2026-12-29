#!/usr/bin/env python3
"""Away guard (UserPromptSubmit and PreToolUse on Bash).

UserPromptSubmit: when the WHOLE message is the away word (default "away"), an away marker is set
for this session and the agent is pointed at references/away-mode.md. The next message that is not
the away word means the user is back: the marker is cleared.

PreToolUse (Bash): while the marker is set, commands that match FM_AWAY_DENY are refused (exit 2),
with a note to write the command into the user's waiting list instead.

Environment:
  FM_AWAY_GUARD      set to 0 to turn the hook off
  FM_AWAY_WORD       the away word (default "away")
  FM_AWAY_DENY       a Python regular expression of refused commands (default: git push, git merge and
                     publish, deploy, release or migrate commands of common tools, matched at the start of
                     a command segment)
  FM_STATE_DIR       folder for the marker (same default as the context guard)

Standard library only. Fails open: bad input, a bad pattern or an unsafe state folder never blocks.
"""
import json
import os
import re
import stat
import sys

# Anchored to the start of a command segment, so reading or searching (grep deploy, cat migrations/x.sql) passes.
_SEG = r"(?:^|[;&|(]\s*|\bsudo\s+|\benv\s+\S+=\S+\s+)"
DEFAULT_DENY = (_SEG + r"(?:git\s+(?:push|merge)\b|"
                r"(?:npm|pnpm|yarn|bun|npx|cargo|twine|gh|wrangler|vercel|fly|firebase|netlify|supabase|prisma|"
                r"alembic|rails|python3?\s+manage\.py)\b[^;&|]*\b(?:publish|deploy|release|migrate|db\s+push)\b)")


def _state_dir():
    explicit = os.environ.get("FM_STATE_DIR", "").strip()
    if explicit:
        return os.path.abspath(os.path.expanduser(explicit))
    xdg = os.environ.get("XDG_STATE_HOME", "").strip()
    base = xdg if os.path.isabs(xdg) else os.path.join(os.path.expanduser("~"), ".local", "state")
    return os.path.join(base, "frontier-mode")


STATE_DIR = _state_dir()


def safe_state_dir(create=False):
    if create and not os.path.lexists(STATE_DIR):
        os.makedirs(os.path.dirname(STATE_DIR) or ".", exist_ok=True)
        try:
            os.mkdir(STATE_DIR, 0o700)
        except FileExistsError:
            pass
    try:
        st = os.lstat(STATE_DIR)
    except OSError:
        return False
    if not stat.S_ISDIR(st.st_mode):
        return False
    if hasattr(os, "getuid") and st.st_uid != os.getuid():
        return False
    return not (st.st_mode & (stat.S_IWGRP | stat.S_IWOTH))


def marker_path(session_id):
    name = "".join(ch for ch in str(session_id or "") if ch.isalnum() or ch in "-_")[:80]
    return os.path.join(STATE_DIR, "away-" + (name or "default"))


def on_prompt(data):
    word = (os.environ.get("FM_AWAY_WORD", "") or "away").strip().lower()
    prompt = data.get("prompt")
    if not isinstance(prompt, str):
        return 0
    marker = marker_path(data.get("session_id"))
    if prompt.strip().lower().rstrip(" .!") == word:
        if not safe_state_dir(create=True):
            return 0
        flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0)
        os.close(os.open(marker, flags, 0o600))
        text = ("[frontier-mode] Away mode is on. Follow references/away-mode.md: build every unblocked item "
                "on its own branch or worktree, never push, merge to a shared branch, deploy, migrate, change a "
                "live setting or take an open decision. Refused actions go into the one waiting list. When the "
                "user is back, report: landed, waiting on the user, next.")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": text}}))
    elif safe_state_dir() and os.path.lexists(marker):
        os.remove(marker)
    return 0


def on_bash(data):
    if data.get("tool_name") != "Bash":
        return 0
    marker = marker_path(data.get("session_id"))
    if not (safe_state_dir() and os.path.lexists(marker)):
        return 0
    args = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    command = args.get("command")
    if not isinstance(command, str):
        return 0
    try:
        deny = re.compile(os.environ.get("FM_AWAY_DENY", "") or DEFAULT_DENY, re.I)
    except re.error:
        return 0
    if deny.search(command):
        sys.stderr.write("[frontier-mode away guard] Refused while the user is away: this command changes "
                         "something shared or live. Add it to the waiting list for the user instead.\n")
        return 2
    return 0


def main():
    if os.environ.get("FM_AWAY_GUARD", "1") == "0":
        return 0
    data = json.loads(sys.stdin.read() or "{}")
    if not isinstance(data, dict):
        return 0
    event = data.get("hook_event_name")
    if event == "UserPromptSubmit":
        return on_prompt(data)
    if event == "PreToolUse":
        return on_bash(data)
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except Exception:
        code = 0
    sys.exit(code)
