import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _util import run_hook, run_tests, sandbox  # noqa: E402

REPLY = ("Done with the build.\n\nRun this in your terminal:\n```bash\nnpm login\n```\n"
         "Which name do you want for the release?\nNext (me): nothing\nNext (you): run the login above")


def stop(text, sid="s1"):
    return {"hook_event_name": "Stop", "session_id": sid, "last_assistant_message": text}


def prompt(text, sid="s1"):
    return {"hook_event_name": "UserPromptSubmit", "session_id": sid, "prompt": text}


def test_again_reprints_saved_asks():
    home = sandbox()
    rc, out, _ = run_hook("last_asks.py", stop(REPLY), home=home)
    assert rc == 0 and out == ""
    rc, out, _ = run_hook("last_asks.py", prompt("again"), home=home)
    data = json.loads(out)
    assert data["decision"] == "block"
    for word in ("npm login", "Which name", "Next (you): run the login"):
        assert word in data["reason"], word


def test_reply_without_asks_keeps_old_file():
    home = sandbox()
    run_hook("last_asks.py", stop(REPLY), home=home)
    run_hook("last_asks.py", stop("All done. Next (me): nothing\nNext (you): nothing"), home=home)
    rc, out, _ = run_hook("last_asks.py", prompt("Again."), home=home)
    assert "npm login" in out


def test_other_prompts_and_no_file_pass_through():
    home = sandbox()
    rc, out, _ = run_hook("last_asks.py", prompt("again"), home=home)
    assert out == "", "no saved file means the prompt goes through"
    run_hook("last_asks.py", stop(REPLY), home=home)
    rc, out, _ = run_hook("last_asks.py", prompt("try again with the other name"), home=home)
    assert out == ""
    rc, out, _ = run_hook("last_asks.py", prompt("again"), {"FM_LAST_ASKS": "0"}, home=home)
    assert out == ""


def bash(cmd, sid="s1"):
    return {"hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": sid, "tool_input": {"command": cmd}}


def test_away_guard_blocks_push_only_while_away():
    home = sandbox()
    rc, _, _ = run_hook("away_guard.py", bash("git push origin main"), home=home)
    assert rc == 0, "not away yet"
    rc, out, _ = run_hook("away_guard.py", prompt("away"), home=home)
    assert "Away mode is on" in out
    rc, _, err = run_hook("away_guard.py", bash("git push origin main"), home=home)
    assert rc == 2 and "away" in err
    rc, _, _ = run_hook("away_guard.py", bash("npm test"), home=home)
    assert rc == 0
    for safe in ("grep -r deploy .", "cat migrations/0001.sql", "echo release notes"):
        rc, _, _ = run_hook("away_guard.py", bash(safe), home=home)
        assert rc == 0, safe
    for risky in ("cd app && git push", "npm publish", "npx wrangler deploy"):
        rc, _, _ = run_hook("away_guard.py", bash(risky), home=home)
        assert rc == 2, risky
    run_hook("away_guard.py", prompt("I am back, what landed?"), home=home)
    rc, _, _ = run_hook("away_guard.py", bash("git push origin main"), home=home)
    assert rc == 0, "marker clears when the user is back"


def test_away_guard_custom_word_pattern_and_off():
    home = sandbox()
    env = {"FM_AWAY_WORD": "afk", "FM_AWAY_DENY": r"\bterraform\s+apply\b"}
    run_hook("away_guard.py", prompt("afk"), env, home)
    rc, _, _ = run_hook("away_guard.py", bash("terraform apply"), env, home)
    assert rc == 2
    rc, _, _ = run_hook("away_guard.py", bash("git push"), env, home)
    assert rc == 0
    rc, _, _ = run_hook("away_guard.py", bash("terraform apply"), dict(env, FM_AWAY_GUARD="0"), home)
    assert rc == 0
    rc, _, _ = run_hook("away_guard.py", None, raw="nope", home=home)
    assert rc == 0


if __name__ == "__main__":
    sys.exit(run_tests(globals()))
