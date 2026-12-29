#!/usr/bin/env python3
"""Agent tag guard (PreToolUse, matcher "Agent|Task"). Optional, off by default.

When on, a helper launch is refused unless its description STARTS with a task tag such as
"[task:login-fix] Fix the login redirect". One tag per deliverable chain lets you count what each
piece of work cost and spot duplicate launches.

Environment:
  FM_TAG_GUARD       set to 1 to turn the guard on (default off)

Refusal = exit 2 with the reason on stderr. Fails open: bad input or an empty description is allowed.
Standard library only.
"""
import json
import os
import re
import sys

TAG = re.compile(r"^\s*\[task:[\w.-]{1,64}\]", re.ASCII)


def main():
    if os.environ.get("FM_TAG_GUARD", "0") != "1":
        return 0
    data = json.loads(sys.stdin.read() or "{}")
    if not isinstance(data, dict) or data.get("tool_name") not in ("Agent", "Task"):
        return 0
    args = data.get("tool_input")
    desc = args.get("description") if isinstance(args, dict) else None
    if not isinstance(desc, str) or not desc.strip() or TAG.match(desc):
        return 0
    sys.stderr.write(
        "[frontier-mode tag guard] Blocked: open the helper description with a tag like "
        "\"[task:login-fix] Fix the login redirect\". The id may use letters, digits, dots, underscores "
        "and hyphens. Give every deliverable chain its own id, then send the launch again.\n")
    return 2


if __name__ == "__main__":
    try:
        code = main()
    except Exception:
        code = 0
    sys.exit(code)
