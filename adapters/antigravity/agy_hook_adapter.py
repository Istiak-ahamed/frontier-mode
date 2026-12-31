#!/usr/bin/env python3
"""Antigravity (agy) lifecycle hook adapter for Frontier Mode.

Bridges Antigravity's camelCase JSON hook contract (PreInvocation, PreToolUse
and Stop) to Frontier Mode's existing hook scripts in ../../hooks/ without
duplicating policy logic or altering Claude Code behavior.

Environment:
  All FM_* switches from the underlying hooks apply unchanged.
  FM_HOOKS_DIR  optional override for the folder containing hooks/*.py.
  FM_SKILL_DIRS when unset, defaults to <cwd>/.agents/skills and
                ~/.gemini/config/skills so skill_router.py scans AGY skills.

Standard library only. Fails open on every error.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_HOOKS_DIR = os.path.abspath(os.path.join(HERE, "..", "..", "hooks"))
TAIL_BYTES = 2 * 1024 * 1024


def hooks_dir():
    override = os.environ.get("FM_HOOKS_DIR", "").strip()
    if override:
        return os.path.abspath(os.path.expanduser(override))
    sibling = os.path.join(HERE, "hooks")
    return sibling if os.path.isdir(sibling) else DEFAULT_HOOKS_DIR


def run_hook(script, payload, env=None):
    path = os.path.join(hooks_dir(), script)
    if not os.path.isfile(path):
        return 0, "", ""
    proc_env = os.environ.copy()
    if env:
        proc_env.update(env)
    try:
        proc = subprocess.run(
            [sys.executable, "-I", path],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            timeout=8,
            env=proc_env,
        )
        return proc.returncode, (proc.stdout or "").strip(), (proc.stderr or "").strip()
    except Exception:
        return 0, "", ""


def extract_additional_context(stdout):
    if not stdout:
        return ""
    try:
        obj = json.loads(stdout)
    except ValueError:
        return ""
    if not isinstance(obj, dict):
        return ""
    inner = obj.get("hookSpecificOutput")
    if isinstance(inner, dict) and isinstance(inner.get("additionalContext"), str):
        return inner["additionalContext"].strip()
    return ""


def extract_block_reason(stdout):
    if not stdout:
        return ""
    try:
        obj = json.loads(stdout)
    except ValueError:
        return ""
    if isinstance(obj, dict) and obj.get("decision") == "block" and isinstance(obj.get("reason"), str):
        return obj["reason"].strip()
    return ""


def agy_skill_dirs(cwd):
    dirs = []
    if cwd:
        dirs.append(os.path.join(cwd, ".agents", "skills"))
    dirs.append(os.path.join(os.path.expanduser("~"), ".gemini", "config", "skills"))
    return os.pathsep.join(dirs)


def last_assistant_from_transcript(path):
    """Best-effort extraction of the last assistant reply from a JSONL transcript."""
    if not (isinstance(path, str) and os.path.isfile(path)):
        return ""
    try:
        size = os.path.getsize(path)
        start = max(0, size - TAIL_BYTES)
        with open(path, "rb") as fh:
            fh.seek(start)
            lines = fh.read().decode("utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    if start > 0 and lines:
        lines = lines[1:]
    for raw in reversed(lines):
        try:
            obj = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(obj, dict):
            continue
        if obj.get("type") == "assistant" and not obj.get("isSidechain"):
            parts = (obj.get("message") or {}).get("content") or []
            if isinstance(parts, str) and parts.strip():
                return parts
            if isinstance(parts, list):
                text = "\n".join(
                    b["text"] for b in parts
                    if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str)
                )
                if text.strip():
                    return text
        role = obj.get("role") or obj.get("sender")
        if role == "assistant":
            for key in ("content", "text", "response"):
                val = obj.get(key)
                if isinstance(val, str) and val.strip():
                    return val
    return ""


def on_pre_invocation(data):
    # PreInvocation runs before every model call in a turn; only run prompt hooks at turn start.
    if data.get("invocationNum", 0) != 0:
        return {}
    prompt = data.get("lastUserInput") or ""
    if not isinstance(prompt, str) or not prompt.strip():
        return {}
    cwd = data.get("cwd") or (data.get("workspacePaths") or [""])[0] or os.getcwd()
    payload = {
        "hook_event_name": "UserPromptSubmit",
        "session_id": data.get("conversationId") or "default",
        "transcript_path": data.get("transcriptPath") or "",
        "prompt": prompt,
        "cwd": cwd,
    }
    router_env = None
    if not os.environ.get("FM_SKILL_DIRS", "").strip():
        router_env = {"FM_SKILL_DIRS": agy_skill_dirs(cwd)}

    steps = []
    # Check "again" reprint first so saved asks show cleanly to the user.
    _, out, _ = run_hook("last_asks.py", payload)
    reason = extract_block_reason(out)
    if reason:
        steps.append({
            "systemMessage": {
                "systemMessage": "",
                "metadata": {"user_markdown": reason},
            }
        })
        return {"injectSteps": steps}

    for script, extra_env in (
        ("context_guard.py", None),
        ("wrap_trigger.py", None),
        ("away_guard.py", None),
        ("skill_router.py", router_env),
    ):
        _, out, _ = run_hook(script, payload, env=extra_env)
        ctx = extract_additional_context(out)
        if not ctx and out and not out.startswith("{"):
            ctx = out
        if ctx:
            steps.append({"systemMessage": {"systemMessage": ctx}})

    return {"injectSteps": steps} if steps else {}


def subagent_description(args):
    if not isinstance(args, dict):
        return ""
    for key in ("Role", "role", "description"):
        val = args.get(key)
        if isinstance(val, str) and val.strip():
            return val
    subs = args.get("Subagents")
    if isinstance(subs, list):
        for item in subs:
            if isinstance(item, dict):
                val = item.get("Role") or item.get("role") or item.get("Prompt") or ""
                if isinstance(val, str) and val.strip():
                    return val
    return ""


def on_pre_tool_use(data):
    call = data.get("toolCall") if isinstance(data.get("toolCall"), dict) else {}
    tool_name = call.get("name") or ""
    args = call.get("args") if isinstance(call.get("args"), dict) else {}
    session_id = data.get("conversationId") or "default"
    cwd = data.get("cwd") or (data.get("workspacePaths") or [""])[0] or os.getcwd()

    if tool_name == "run_command":
        cmd = args.get("CommandLine") or args.get("command") or ""
        payload = {
            "hook_event_name": "PreToolUse",
            "session_id": session_id,
            "tool_name": "Bash",
            "tool_input": {"command": cmd},
            "cwd": cwd,
        }
        code, _, err = run_hook("away_guard.py", payload)
        if code == 2:
            return {"decision": "deny", "reason": err or "Refused by Frontier Mode away guard."}
        # heavy_job_gate warns only; check without blocking.
        run_hook("heavy_job_gate.py", payload)
        return {"decision": "allow"}

    if tool_name == "invoke_subagent":
        desc = subagent_description(args)
        payload = {
            "hook_event_name": "PreToolUse",
            "session_id": session_id,
            "tool_name": "Agent",
            "tool_input": {"description": desc},
            "cwd": cwd,
        }
        code, _, err = run_hook("agent_tag_guard.py", payload)
        if code == 2:
            return {"decision": "deny", "reason": err or "Refused by Frontier Mode tag guard."}
        return {"decision": "allow"}

    return {"decision": "allow"}


def on_stop(data):
    # Prevent infinite continuation loops after a Stop hook already resumed this turn.
    if data.get("continuationActive"):
        return {}
    reason_enum = data.get("terminationReason") or "NO_TOOL_CALL"
    if reason_enum != "NO_TOOL_CALL":
        return {}
    text = last_assistant_from_transcript(data.get("transcriptPath") or "")
    if not text:
        return {}
    payload = {
        "hook_event_name": "Stop",
        "session_id": data.get("conversationId") or "default",
        "transcript_path": data.get("transcriptPath") or "",
        "last_assistant_message": text,
        "stop_hook_active": False,
    }
    run_hook("last_asks.py", payload)
    _, out, _ = run_hook("no_idle_stop.py", payload)
    reason = extract_block_reason(out)
    if reason:
        return {"decision": "continue", "reason": reason}
    return {}


def main():
    raw = sys.stdin.read() or "{}"
    data = json.loads(raw)
    if not isinstance(data, dict):
        return 0
    event = data.get("hookEventName") or ""
    if event == "PreInvocation":
        result = on_pre_invocation(data)
    elif event == "PreToolUse":
        result = on_pre_tool_use(data)
    elif event == "Stop":
        result = on_stop(data)
    else:
        result = {}
    if result:
        print(json.dumps(result))
    return 0


if __name__ == "__main__":
    try:
        exit_code = main()
    except Exception:
        exit_code = 0
    sys.exit(exit_code)
