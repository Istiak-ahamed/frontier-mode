import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _util import run_hook, run_tests  # noqa: E402


def test_pre_compact_keeps_resume_pointers():
    rc, out, _ = run_hook("pre_compact.py", {"hook_event_name": "PreCompact", "trigger": "auto"})
    assert rc == 0
    for word in (".crew/context/resume.md", "handoff.md", "DONE", "exact words", "Drop file contents"):
        assert word in out, word


def test_pre_compact_off_and_bad_input():
    rc, out, _ = run_hook("pre_compact.py", {}, {"FM_PRE_COMPACT": "0"})
    assert out == ""
    rc, out, _ = run_hook("pre_compact.py", None, raw="nonsense")
    assert rc == 0


def prompt(text):
    return {"hook_event_name": "UserPromptSubmit", "prompt": text, "session_id": "s"}


def test_wrap_trigger_whole_message_only():
    for text in ("wrap up everything", "Wrap up everything.", "please wrap up everything!", "wrap up everything please"):
        rc, out, _ = run_hook("wrap_trigger.py", prompt(text))
        ctx = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        assert "Wrap-up requested" in ctx and "resume.md" in ctx, text
    for text in ("can you wrap up everything in the docs folder", "wrap up", "do not wrap up everything yet ok"):
        rc, out, _ = run_hook("wrap_trigger.py", prompt(text))
        assert out == "", text


def test_wrap_trigger_custom_phrase_and_off():
    rc, out, _ = run_hook("wrap_trigger.py", prompt("save all"), {"FM_WRAP_PHRASE": "save all"})
    assert "Wrap-up requested" in out
    rc, out, _ = run_hook("wrap_trigger.py", prompt("wrap up everything"), {"FM_WRAP_TRIGGER": "0"})
    assert out == ""
    rc, out, _ = run_hook("wrap_trigger.py", None, raw="{bad")
    assert rc == 0 and out == ""


if __name__ == "__main__":
    sys.exit(run_tests(globals()))
