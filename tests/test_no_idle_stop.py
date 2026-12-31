import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _util import run_hook, run_tests, sandbox  # noqa: E402


def stop(text, active=False):
    return run_hook("no_idle_stop.py", {"hook_event_name": "Stop", "stop_hook_active": active,
                                        "last_assistant_message": text})


def blocked(out):
    return bool(out.strip()) and json.loads(out).get("decision") == "block"


def test_blocks_unstarted_own_work():
    rc, out, _ = stop("Report ready.\n\nNext (me): write the tests for the parser\nNext (you): nothing")
    assert rc == 0 and blocked(out), out


def test_blocks_bulleted_list():
    rc, out, _ = stop("Done with step one.\n\n**Next (me):**\n- build the export\n- update the docs")
    assert blocked(out), out


def test_allows_when_running():
    rc, out, _ = stop("Next (me): the test suite is running in the background; I will report when it ends.")
    assert not blocked(out)


def test_running_word_before_the_list_does_not_count():
    rc, out, _ = stop("I started by reading the config.\n\nNext (me): write the tests\nNext (you): nothing")
    assert blocked(out), out


def test_allows_blocked_reason():
    rc, out, _ = stop("Next (me): deploy the fix\nBLOCKED: needs your login to the hosting account.")
    assert not blocked(out)


def test_allows_nothing_left():
    rc, out, _ = stop("All done.\n\nNext (me): nothing\nNext (you): review the page")
    assert not blocked(out)


def test_allows_reply_without_next_block():
    rc, out, _ = stop("Here is the answer to your question.")
    assert not blocked(out)


def test_never_blocks_twice():
    rc, out, _ = stop("Next (me): write the tests", active=True)
    assert not blocked(out)


def test_reads_transcript_when_no_message_field():
    home = sandbox()
    path = os.path.join(home, "t.jsonl")
    with open(path, "w", encoding="utf-8") as fh:
        msg = {"type": "assistant", "message": {"content": [{"type": "text", "text": "Next (me): fix the bug"}]}}
        fh.write(json.dumps(msg) + "\n")
    rc, out, _ = run_hook("no_idle_stop.py", {"hook_event_name": "Stop", "transcript_path": path}, home=home)
    assert blocked(out), out


def test_not_started_is_not_running():
    for words in ("fix the menu (not started yet)", "fix the menu, it has not yet started"):
        rc, out, _ = run_hook("no_idle_stop.py", {"hook_event_name": "Stop", "last_assistant_message": "Next (me): " + words})
        assert "block" in out, words


def test_custom_label_and_off_switch():
    rc, out, _ = run_hook("no_idle_stop.py", {"last_assistant_message": "Todo for me: ship it"},
                          {"FM_SELF_LABELS": "Todo for me:"})
    assert blocked(out)
    rc, out, _ = run_hook("no_idle_stop.py", {"last_assistant_message": "Next (me): ship it"}, {"FM_NO_IDLE": "0"})
    assert not blocked(out)


def test_plain_me_label_is_not_read_by_default():
    rc, out, _ = stop("Me: I think the table is fine.\nYou: agreed.")
    assert not blocked(out), out
    rc, out, _ = run_hook("no_idle_stop.py", {"last_assistant_message": "Me: write the tests"},
                          {"FM_SELF_LABELS": "Next (me):|Me:"})
    assert blocked(out), out


def test_reads_only_the_tail_of_a_long_transcript():
    home = sandbox()
    path = os.path.join(home, "long.jsonl")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(("x" * 1000 + "\n") * 3000)  # about 3 MB of filler
        msg = {"type": "assistant", "message": {"content": [{"type": "text", "text": "Next (me): fix the bug"}]}}
        fh.write(json.dumps(msg) + "\n")
    rc, out, _ = run_hook("no_idle_stop.py", {"hook_event_name": "Stop", "transcript_path": path}, home=home)
    assert blocked(out), out


def test_fails_open():
    rc, out, _ = run_hook("no_idle_stop.py", None, raw="{broken")
    assert rc == 0 and out == ""


if __name__ == "__main__":
    sys.exit(run_tests(globals()))
