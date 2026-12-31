import json
import os
import stat
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _util import run_hook, run_tests, sandbox, transcript  # noqa: E402

ENV = {"FM_WRAP_AT": "1000", "FM_REARM_AT": "500"}


def payload(path, event="UserPromptSubmit"):
    return {"hook_event_name": event, "transcript_path": path, "session_id": "test-session"}


def test_below_threshold_is_silent():
    home = sandbox()
    rc, out, _ = run_hook("context_guard.py", payload(transcript(home, [200, 800])), ENV, home)
    assert rc == 0 and out == "", out


def test_warns_once_then_stays_quiet():
    home = sandbox()
    path = transcript(home, [900, 1200])
    rc, out, _ = run_hook("context_guard.py", payload(path), ENV, home)
    assert rc == 0
    ctx = json.loads(out)["hookSpecificOutput"]
    assert ctx["hookEventName"] == "UserPromptSubmit"
    assert "Memory.md" in ctx["additionalContext"] and "handoff.md" in ctx["additionalContext"]
    assert "KEEP WORKING" in ctx["additionalContext"]
    rc, out, _ = run_hook("context_guard.py", payload(path), ENV, home)
    assert rc == 0 and out == "", "second call must be silent"


def test_post_tool_use_uses_json_form():
    home = sandbox()
    rc, out, _ = run_hook("context_guard.py", payload(transcript(home, [1500]), "PostToolUse"), ENV, home)
    assert json.loads(out)["hookSpecificOutput"]["hookEventName"] == "PostToolUse"


def test_rearms_after_compaction():
    home = sandbox()
    run_hook("context_guard.py", payload(transcript(home, [1500])), ENV, home)
    rc, out, _ = run_hook("context_guard.py", payload(transcript(home, [1500, 300])), ENV, home)
    assert out == ""
    rc, out, _ = run_hook("context_guard.py", payload(transcript(home, [300, 1600])), ENV, home)
    assert "context guard" in out, "must warn again after re-arming"


def test_ignores_sidechain_messages():
    home = sandbox()
    rc, out, _ = run_hook("context_guard.py", payload(transcript(home, [300], sidechain_last=5000)), ENV, home)
    assert out == "", "helper usage must not count as main context"


def test_fails_open_on_bad_input():
    rc, out, _ = run_hook("context_guard.py", None, ENV, raw="not json")
    assert rc == 0 and out == ""
    rc, out, _ = run_hook("context_guard.py", payload("missing.jsonl"), ENV)
    assert rc == 0 and out == ""


def test_can_be_turned_off():
    home = sandbox()
    env = dict(ENV, FM_CONTEXT_GUARD="0")
    rc, out, _ = run_hook("context_guard.py", payload(transcript(home, [5000])), env, home)
    assert out == ""


def test_default_state_dir_is_private_xdg_folder():
    home = sandbox()
    xdg = os.path.join(home, "xdg-state")
    env = dict(ENV, FM_STATE_DIR="", XDG_STATE_HOME=xdg)
    rc, out, _ = run_hook("context_guard.py", payload(transcript(home, [1500])), env, home)
    assert "context guard" in out, out
    folder = os.path.join(xdg, "frontier-mode")
    assert stat.S_IMODE(os.lstat(folder).st_mode) == 0o700, oct(os.lstat(folder).st_mode)
    marker = os.path.join(folder, "wrapped-test-session")
    assert stat.S_IMODE(os.lstat(marker).st_mode) == 0o600, oct(os.lstat(marker).st_mode)


def test_falls_back_to_local_state_under_home():
    home = sandbox()
    env = dict(ENV, FM_STATE_DIR="", XDG_STATE_HOME="relative/ignored")
    rc, out, _ = run_hook("context_guard.py", payload(transcript(home, [1500])), env, home)
    assert "context guard" in out, out
    assert os.path.isfile(os.path.join(home, ".local", "state", "frontier-mode", "wrapped-test-session"))
    assert not os.path.exists(os.path.join(home, "relative"))


def test_refuses_symlinked_state_dir():
    home = sandbox()
    real = os.path.join(home, "elsewhere")
    os.mkdir(real, 0o700)
    link = os.path.join(home, "state-link")
    os.symlink(real, link)
    rc, out, _ = run_hook("context_guard.py", payload(transcript(home, [1500])), dict(ENV, FM_STATE_DIR=link), home)
    assert rc == 0 and out == "", out
    assert os.listdir(real) == [], "nothing may be written through a symlinked folder"


def test_refuses_group_writable_state_dir():
    home = sandbox()
    folder = os.path.join(home, "shared")
    os.mkdir(folder)
    os.chmod(folder, 0o770)
    rc, out, _ = run_hook("context_guard.py", payload(transcript(home, [1500])), dict(ENV, FM_STATE_DIR=folder), home)
    assert rc == 0 and out == "", out
    assert os.listdir(folder) == []


def test_planted_marker_symlink_leaves_target_untouched():
    home = sandbox()
    folder = os.path.join(home, "state")
    os.mkdir(folder, 0o700)
    target = os.path.join(home, "victim.txt")
    with open(target, "w", encoding="utf-8") as fh:
        fh.write("keep me")
    os.symlink(target, os.path.join(folder, "wrapped-test-session"))
    env = dict(ENV, FM_STATE_DIR=folder)
    run_hook("context_guard.py", payload(transcript(home, [1500])), env, home)
    run_hook("context_guard.py", payload(transcript(home, [1500, 300])), env, home)
    with open(target, encoding="utf-8") as fh:
        assert fh.read() == "keep me", "the link target must never be written or removed"


def launch(path, subagent_type="general-purpose", cwd=None):
    return {"hook_event_name": "PreToolUse", "tool_name": "Agent", "transcript_path": path, "session_id": "s",
            "cwd": cwd or os.path.dirname(path),
            "tool_input": {"description": "[task:x] job", "prompt": "p", "subagent_type": subagent_type}}


def test_limits_are_read_with_separators_and_k():
    for limit in ("60k", "60,000", "60_000", "60000"):
        home = sandbox()
        path = transcript(home, [70000])
        rc, out, _ = run_hook("context_guard.py", {"hook_event_name": "UserPromptSubmit", "session_id": "k",
                                                   "transcript_path": path}, {"FM_WRAP_AT": limit}, home)
        assert "60k" in out, limit


def test_refuses_fork_above_fork_max():
    home = sandbox()
    env = dict(ENV, FM_FORK_MAX="700")
    rc, out, err = run_hook("context_guard.py", launch(transcript(home, [900]), "fork"), env, home)
    assert rc == 2 and "fork" in err, (rc, err)
    rc, _, _ = run_hook("context_guard.py", launch(transcript(home, [600]), "fork"), env, home)
    assert rc == 0, "a small fork is allowed"
    rc, _, _ = run_hook("context_guard.py", launch(transcript(home, [900]), "general-purpose"), env, home)
    assert rc == 0, "a fresh helper is allowed"


def test_block_at_needs_fresh_resume_point():
    home = sandbox()
    env = dict(ENV, FM_BLOCK_AT="800", FM_FORK_MAX="0")
    path = transcript(home, [900])
    rc, _, err = run_hook("context_guard.py", launch(path), env, home)
    assert rc == 2 and "resume point" in err, err
    os.makedirs(os.path.join(home, ".crew", "context"))
    open(os.path.join(home, ".crew", "context", "resume.md"), "w").write("next step")
    rc, _, _ = run_hook("context_guard.py", launch(path), env, home)
    assert rc == 0, "a fresh resume point lets the launch through"


def test_launch_block_off_switch():
    home = sandbox()
    env = dict(ENV, FM_FORK_MAX="700", FM_CONTEXT_BLOCK="0")
    rc, _, _ = run_hook("context_guard.py", launch(transcript(home, [900]), "fork"), env, home)
    assert rc == 0


if __name__ == "__main__":
    sys.exit(run_tests(globals()))
