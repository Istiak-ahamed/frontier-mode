#!/usr/bin/env python3
"""Wrap trigger (UserPromptSubmit).

Injects the wrap-up protocol only when the WHOLE message is the trigger phrase, with an optional
"please" before or after it and trailing punctuation. A message that only mentions the phrase in a
longer sentence does nothing.

Environment:
  FM_WRAP_TRIGGER    set to 0 to turn the hook off
  FM_WRAP_PHRASE     the trigger phrase (default "wrap up everything")

Standard library only. Fails open: any error prints nothing and exits 0.
"""
import json
import os
import re
import sys

PROTOCOL = (
    "[frontier-mode] Wrap-up requested. This is a tidy-up of what is already saved, then keep working:\n"
    "1. For every folder touched this session: update Memory.md (Current state), add a dated line at the top of "
    "updates.md and write the resume point in handoff.md. When the project has .crew/context/, update state.md, "
    "resume.md and updates.md there as well.\n"
    "2. Record open decisions in decisions.md with the user's words, and anything that failed in lessons.md.\n"
    "3. Save work in progress (a commit only on a local branch the user owns, where the project allows it). "
    "Never push or deploy as part of a wrap-up unless the user's rules say so.\n"
    "4. Report in a few lines what was saved and where, then continue the task."
)


def normalise(text):
    text = re.sub(r"\s+", " ", text.strip().lower())
    text = text.rstrip(" .!?")
    text = re.sub(r"^please\s+", "", text)
    text = re.sub(r"[ ,]+please$", "", text)
    return text.strip()


def main():
    if os.environ.get("FM_WRAP_TRIGGER", "1") == "0":
        return 0
    data = json.loads(sys.stdin.read() or "{}")
    if not isinstance(data, dict) or data.get("hook_event_name", "UserPromptSubmit") != "UserPromptSubmit":
        return 0
    prompt = data.get("prompt")
    phrase = normalise(os.environ.get("FM_WRAP_PHRASE", "") or "wrap up everything")
    if not isinstance(prompt, str) or not phrase or normalise(prompt) != phrase:
        return 0
    out = {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": PROTOCOL}}
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except Exception:
        code = 0
    sys.exit(code)
