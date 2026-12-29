#!/usr/bin/env python3
"""Pre compact (PreCompact, manual and auto).

The client uses this hook's output as extra instructions for the compaction summary. It asks the
summary to keep the resume pointers in full, so the next turn starts from the files on disk and
not from a lossy memory of the chat.

Environment:
  FM_PRE_COMPACT     set to 0 to turn the hook off

Standard library only. Fails open: any error prints nothing and exits 0.
"""
import os
import sys

TEXT = """[frontier-mode] Compaction summary guide. Carry these over in full, since the next turn starts from them:
- Resume pointers: for each task folder touched, name the file and section to open first (.crew/context/resume.md and state.md when present, otherwise handoff.md and the state part of Memory.md).
- Helpers: list each [task:<id>] with its purpose and its state (running, stopped or handed back). Say whether its handoff was read. A handed-back helper is DONE; send it nothing more.
- The user's own instructions and decisions from this session, quoted in their exact words, each with its system-clock time.
- Open asks: commands and questions still waiting for the user.
- Git: each commit hash with its branch and worktree (pushed or local) plus the worktrees in use.
- Jobs still running in the background (what each is, how to stop it) and promises not yet kept.
Drop file contents and anything that can be read again from disk: command output, diffs, logs, quoted documents."""


def main():
    if os.environ.get("FM_PRE_COMPACT", "1") == "0":
        return 0
    try:
        sys.stdin.read()
    except Exception:
        pass
    print(TEXT)
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except Exception:
        code = 0
    sys.exit(code)
