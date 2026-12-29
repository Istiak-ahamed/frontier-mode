import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _util import run_hook, run_tests  # noqa: E402


def test_prints_reload_steps_after_compact():
    rc, out, _ = run_hook("after_compact.py", {"hook_event_name": "SessionStart", "source": "compact"})
    assert rc == 0
    for word in ("Memory.md", "handoff.md", "updates.md", "Do not send them messages"):
        assert word in out, word


def test_silent_on_other_sources():
    rc, out, _ = run_hook("after_compact.py", {"hook_event_name": "SessionStart", "source": "startup"})
    assert rc == 0 and out == ""


def test_off_switch_and_bad_input():
    rc, out, _ = run_hook("after_compact.py", {"source": "compact"}, {"FM_AFTER_COMPACT": "0"})
    assert out == ""
    rc, out, _ = run_hook("after_compact.py", None, raw="nonsense")
    assert rc == 0


if __name__ == "__main__":
    sys.exit(run_tests(globals()))
