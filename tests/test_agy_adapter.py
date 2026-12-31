#!/usr/bin/env python3
"""Tests for the Antigravity (agy) lifecycle hook adapter."""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ADAPTER = os.path.abspath(os.path.join(HERE, "..", "adapters", "antigravity", "agy_hook_adapter.py"))


def run_adapter(payload, env=None):
    proc_env = os.environ.copy()
    if env:
        proc_env.update(env)
    proc = subprocess.run(
        [sys.executable, "-I", ADAPTER],
        input=payload if isinstance(payload, str) else json.dumps(payload),
        capture_output=True,
        text=True,
        timeout=10,
        env=proc_env,
    )
    out = (proc.stdout or "").strip()
    return proc.returncode, (json.loads(out) if out else {})


def write_transcript(path, assistant_text):
    rec = {
        "type": "assistant",
        "message": {"content": [{"type": "text", "text": assistant_text}]},
    }
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")


def test_pre_invocation_skips_followup_calls():
    with tempfile.TemporaryDirectory() as tmp:
        env = {"FM_STATE_DIR": tmp}
        code, data = run_adapter({
            "hookEventName": "PreInvocation",
            "invocationNum": 2,
            "conversationId": "conv-1",
            "lastUserInput": "wrap up everything",
        }, env=env)
        assert code == 0 and data == {}, (code, data)


def test_pre_invocation_wrap_trigger():
    with tempfile.TemporaryDirectory() as tmp:
        env = {"FM_STATE_DIR": tmp}
        code, data = run_adapter({
            "hookEventName": "PreInvocation",
            "invocationNum": 0,
            "conversationId": "conv-wrap",
            "lastUserInput": "wrap up everything",
            "cwd": tmp,
        }, env=env)
        assert code == 0
        steps = data.get("injectSteps") or []
        assert len(steps) == 1
        msg = steps[0]["systemMessage"]["systemMessage"]
        assert "Wrap-up requested" in msg, msg


def test_away_guard_end_to_end():
    with tempfile.TemporaryDirectory() as tmp:
        state_dir = os.path.join(tmp, "state")
        os.mkdir(state_dir, 0o700)
        env = {"FM_STATE_DIR": state_dir}
        code, data = run_adapter({
            "hookEventName": "PreInvocation",
            "invocationNum": 0,
            "conversationId": "conv-away",
            "lastUserInput": "away",
            "cwd": tmp,
        }, env=env)
        assert code == 0
        assert "Away mode is on" in json.dumps(data)

        code, data = run_adapter({
            "hookEventName": "PreToolUse",
            "conversationId": "conv-away",
            "cwd": tmp,
            "toolCall": {"name": "run_command", "args": {"CommandLine": "git push origin main"}},
        }, env=env)
        assert code == 0 and data.get("decision") == "deny", (code, data)

        code, data = run_adapter({
            "hookEventName": "PreToolUse",
            "conversationId": "conv-away",
            "cwd": tmp,
            "toolCall": {"name": "run_command", "args": {"CommandLine": "git status"}},
        }, env=env)
        assert code == 0 and data.get("decision") == "allow", (code, data)


def test_invoke_subagent_tag_guard():
    with tempfile.TemporaryDirectory() as tmp:
        env_off = {"FM_STATE_DIR": tmp, "FM_TAG_GUARD": "0"}
        code, data = run_adapter({
            "hookEventName": "PreToolUse",
            "conversationId": "conv-tag",
            "cwd": tmp,
            "toolCall": {"name": "invoke_subagent", "args": {"Subagents": [{"Role": "Helper without tag"}]}},
        }, env=env_off)
        assert code == 0 and data.get("decision") == "allow", (code, data)

        env_on = {"FM_STATE_DIR": tmp, "FM_TAG_GUARD": "1"}
        code, data = run_adapter({
            "hookEventName": "PreToolUse",
            "conversationId": "conv-tag",
            "cwd": tmp,
            "toolCall": {"name": "invoke_subagent", "args": {"Subagents": [{"Role": "Helper without tag"}]}},
        }, env=env_on)
        assert code == 0 and data.get("decision") == "deny", (code, data)

        code, data = run_adapter({
            "hookEventName": "PreToolUse",
            "conversationId": "conv-tag",
            "cwd": tmp,
            "toolCall": {"name": "invoke_subagent", "args": {"Subagents": [{"Role": "[task:docs-1] Helper"}]}},
        }, env=env_on)
        assert code == 0 and data.get("decision") == "allow", (code, data)


def test_stop_blocks_idle_once_and_respects_continuation_active():
    with tempfile.TemporaryDirectory() as tmp:
        state_dir = os.path.join(tmp, "state")
        os.mkdir(state_dir, 0o700)
        transcript = os.path.join(tmp, "transcript.jsonl")
        write_transcript(transcript, "Done planning.\n\nNext (me): run the unit tests\nNext (you): nothing")
        env = {"FM_STATE_DIR": state_dir}

        code, data = run_adapter({
            "hookEventName": "Stop",
            "conversationId": "conv-stop",
            "transcriptPath": transcript,
            "terminationReason": "NO_TOOL_CALL",
            "continuationActive": False,
        }, env=env)
        assert code == 0 and data.get("decision") == "continue", (code, data)
        assert "Next (me)" in data.get("reason", "")

        code, data = run_adapter({
            "hookEventName": "Stop",
            "conversationId": "conv-stop",
            "transcriptPath": transcript,
            "terminationReason": "NO_TOOL_CALL",
            "continuationActive": True,
        }, env=env)
        assert code == 0 and data == {}, (code, data)


def test_again_reprints_saved_asks_as_user_markdown():
    with tempfile.TemporaryDirectory() as tmp:
        state_dir = os.path.join(tmp, "state")
        os.mkdir(state_dir, 0o700)
        transcript = os.path.join(tmp, "transcript.jsonl")
        write_transcript(transcript, "Next (me): nothing\nNext (you): Approve the release?")
        env = {"FM_STATE_DIR": state_dir}

        code, _ = run_adapter({
            "hookEventName": "Stop",
            "conversationId": "conv-again",
            "transcriptPath": transcript,
            "terminationReason": "NO_TOOL_CALL",
            "continuationActive": False,
        }, env=env)
        assert code == 0

        code, data = run_adapter({
            "hookEventName": "PreInvocation",
            "invocationNum": 0,
            "conversationId": "conv-again",
            "lastUserInput": "again",
            "cwd": tmp,
        }, env=env)
        assert code == 0
        steps = data.get("injectSteps") or []
        assert len(steps) == 1
        md = steps[0]["systemMessage"]["metadata"]["user_markdown"]
        assert "Approve the release?" in md, md


def test_fails_open_on_bad_input():
    code, data = run_adapter("{not valid json")
    assert code == 0 and data == {}, (code, data)


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in tests:
        fn()
        print("PASS", fn.__name__)
    print("%d passed, 0 failed" % len(tests))
