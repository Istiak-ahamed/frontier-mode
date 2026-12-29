#!/usr/bin/env python3
"""After compact (SessionStart, matcher "compact").

Right after a compaction, the summary is all the agent has. This hook tells it to rebuild its
state from the task files first, and to trust those files over the summary.

Environment:
  FM_AFTER_COMPACT   set to 0 to turn the hook off

Standard library only. Fails open.
"""
import json
import os
import sys

TEXT = """[frontier-mode] A compaction just happened. The summary is lossy, so rebuild state from disk first:
1. If the project has .crew/context/, read resume.md and state.md there first. Then find the task folder(s) the summary mentions. In each one, read the state section of Memory.md, the resume section of handoff.md and the top entry of updates.md. If the summary disagrees with those files, the files win.
2. Helpers the summary describes as finished stay finished. Do not send them messages. Brief a new helper with the handoff for any follow-up work.
3. Add one line to updates.md with the time, the words "context compacted" and the file you resumed from.
4. Then carry on with the task. Anything that needs the user's yes (a push, a deploy, spending, legal wording, a message) still waits for it."""


def main():
    if os.environ.get("FM_AFTER_COMPACT", "1") == "0":
        return 0
    raw = sys.stdin.read()
    try:
        data = json.loads(raw or "{}")
    except ValueError:
        data = {}
    source = data.get("source") if isinstance(data, dict) else None
    if source not in (None, "compact"):
        return 0
    print(TEXT)
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except Exception:
        code = 0
    sys.exit(code)
