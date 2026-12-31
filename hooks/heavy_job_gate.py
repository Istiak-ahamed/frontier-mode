#!/usr/bin/env python3
"""Heavy job gate (PreToolUse on Bash and Agent). Warns only; never blocks.

Before a heavy command (build, full test suite, render, browser run) it prints the capacity line
from tools/capacity.py, and a warning when the machine has no room for another heavy job. Before a
helper launch it warns only when capacity is 0.

Environment:
  FM_HEAVY_GATE      set to 0 to turn the hook off
  FM_HEAVY_PATTERNS  a Python regular expression of heavy commands (default: common build, test
                     suite, render and headless browser commands)
  capacity variables (FM_MEM_RESERVE_GB, FM_BUILDER_GB, FM_DISK_FLOOR_GB, FM_BUILDER_DISK_GB, FM_CAP)

Standard library only. Fails open.
"""
import json
import os
import re
import subprocess
import sys

DEFAULT_HEAVY = (r"\b(npm|pnpm|yarn|bun)\s+(run\s+)?(build|test)\b|\bnext\s+build\b|\bvitest\s+run\b|"
                 r"\bpytest\b|\bcargo\s+(build|test)\b|\bgo\s+test\b|\bmake\b|\bgradle\b|\bmvn\b|"
                 r"\bplaywright\b|\bremotion\s+render\b|\bffmpeg\b|\bdocker\s+build\b")
CAPACITY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "capacity.py")


def capacity(cwd):
    proc = subprocess.run([sys.executable, "-I", CAPACITY, "--json", "--path", cwd if os.path.isdir(cwd) else "."],
                          capture_output=True, text=True, timeout=8)
    return json.loads(proc.stdout)


def say(text):
    print(json.dumps({"systemMessage": text,
                      "hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": text}}))


def main():
    if os.environ.get("FM_HEAVY_GATE", "1") == "0":
        return 0
    data = json.loads(sys.stdin.read() or "{}")
    if not isinstance(data, dict) or data.get("hook_event_name") != "PreToolUse":
        return 0
    tool = data.get("tool_name")
    args = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    cwd = data.get("cwd") if isinstance(data.get("cwd"), str) else "."
    if tool == "Bash":
        command = args.get("command")
        try:
            heavy = re.compile(os.environ.get("FM_HEAVY_PATTERNS", "") or DEFAULT_HEAVY, re.I)
        except re.error:
            heavy = re.compile(DEFAULT_HEAVY, re.I)  # a pattern that is not valid never turns the gate off
        if not (isinstance(command, str) and heavy.search(command)):
            return 0
        result = capacity(cwd)
        note = "[frontier-mode heavy job gate] capacity: %d heavy builder(s) now (bound by %s)." % (
            result["builders"], result["binding"])
        if result["builders"] == 0 or result.get("disk_alert"):
            note += " No room for another heavy job: wait for one to finish or free disk first."
        say(note)
    elif tool in ("Agent", "Task"):
        result = capacity(cwd)
        if result["builders"] == 0 or result.get("disk_alert"):
            say("[frontier-mode heavy job gate] capacity is 0 (bound by %s). Launch no heavy helper now." % result["binding"])
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except Exception:
        code = 0
    sys.exit(code)
