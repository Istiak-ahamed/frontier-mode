import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _util import run_hook, run_tests  # noqa: E402

ON = {"FM_TAG_GUARD": "1"}


def launch(desc, tool="Agent"):
    return {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": {"description": desc, "prompt": "x"}}


def test_off_by_default():
    rc, _, _ = run_hook("agent_tag_guard.py", launch("Fix the login"))
    assert rc == 0


def test_refuses_untagged_launch():
    rc, _, err = run_hook("agent_tag_guard.py", launch("Fix the login"), ON)
    assert rc == 2 and "[task:" in err


def test_refuses_untagged_task_tool():
    rc, _, _ = run_hook("agent_tag_guard.py", launch("Fix the login", "Task"), ON)
    assert rc == 2


def test_allows_tagged_launch():
    rc, _, _ = run_hook("agent_tag_guard.py", launch("[task:login-fix] Fix the login"), ON)
    assert rc == 0


def test_ignores_other_tools_and_fails_open():
    rc, _, _ = run_hook("agent_tag_guard.py", launch("anything", "Bash"), ON)
    assert rc == 0
    rc, _, _ = run_hook("agent_tag_guard.py", launch(""), ON)
    assert rc == 0
    rc, _, _ = run_hook("agent_tag_guard.py", None, ON, raw="??")
    assert rc == 0


if __name__ == "__main__":
    sys.exit(run_tests(globals()))
