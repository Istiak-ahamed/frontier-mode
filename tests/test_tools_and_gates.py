import json
import os
import shlex
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _util import ROOT, run_hook, run_tests, sandbox  # noqa: E402

TOOLS = os.path.join(ROOT, "tools")


def tool(name, *args, cwd=None, env=None):
    clean = {k: v for k, v in os.environ.items() if not k.startswith("FM_")}
    clean.update(env or {})
    proc = subprocess.run([sys.executable, "-I", os.path.join(TOOLS, name)] + list(args), capture_output=True,
                          text=True, timeout=30, cwd=cwd or sandbox(), env=clean)
    return proc.returncode, proc.stdout, proc.stderr


def test_capacity_formula_and_binding():
    rc, out, _ = tool("capacity.py", "--json", "--cores", "8", "--mem-gb", "12", "--disk-gb", "25")
    data = json.loads(out)
    assert data["limits"] == {"cores": 8, "cap": 3, "disk": 5, "memory": 4}, data
    assert data["builders"] == 3 and data["binding"] == "cap"
    rc, out, _ = tool("capacity.py", "--json", "--cores", "8", "--mem-gb", "12", "--disk-gb", "8")
    data = json.loads(out)
    assert data["builders"] == 0 and data["binding"] == "disk" and data["disk_alert"]
    rc, out, _ = tool("capacity.py", "--cores", "8", "--mem-gb", "12", "--disk-gb", "25", env={"FM_CAP": "10"})
    assert "4 heavy builder(s)" in out and "memory" in out, out


def test_capacity_measures_this_machine():
    rc, out, _ = tool("capacity.py")
    assert rc == 0 and out.startswith("capacity:"), out


def bash(cmd, cwd):
    return {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": cwd, "tool_input": {"command": cmd}}


def test_heavy_gate_warns_only_on_heavy_commands():
    home = sandbox()
    rc, out, _ = run_hook("heavy_job_gate.py", bash("ls -la", home), home=home)
    assert rc == 0 and out == ""
    rc, out, _ = run_hook("heavy_job_gate.py", bash("npm run build", home), home=home)
    assert rc == 0 and "capacity:" in json.loads(out)["systemMessage"]
    rc, out, _ = run_hook("heavy_job_gate.py", bash("npm run build", home), {"FM_DISK_FLOOR_GB": "999999"}, home)
    assert rc == 0 and "No room" in out, "warns, never blocks"
    rc, out, _ = run_hook("heavy_job_gate.py", bash("npm run build", home), {"FM_HEAVY_GATE": "0"}, home)
    assert out == ""


def test_crew_check_without_crew_folder():
    home = sandbox()
    rc, out, _ = tool("crew_check.py", "check", "--root", home)
    assert rc == 0 and "no .crew/ folder" in out


def test_crew_init_dry_run_then_write_never_overwrites():
    home = sandbox()
    rc, out, _ = tool("crew_check.py", "init", "--root", home)
    assert "would create .crew/profile.md" in out and not os.path.exists(os.path.join(home, ".crew"))
    tool("crew_check.py", "init", "--root", home, "--write")
    for name in ("state.md", "resume.md", "decisions.md", "lessons.md", "updates.md", "index.md"):
        assert os.path.isfile(os.path.join(home, ".crew", "context", name)), name
    with open(os.path.join(home, ".crew", "context", "state.md"), "w") as fh:
        fh.write("hand written")
    tool("crew_check.py", "init", "--root", home, "--write")
    assert open(os.path.join(home, ".crew", "context", "state.md")).read() == "hand written"
    rc, out, _ = tool("crew_check.py", "check", "--root", home)
    assert "missing: nothing" in out and "empty keys" in out, out


def test_crew_profile_template_has_shared_style_keys_and_updated():
    home = sandbox()
    tool("crew_check.py", "init", "--root", home, "--write")
    lines = open(os.path.join(home, ".crew", "profile.md")).read().split("\n\nNotes:")[0].splitlines()
    for key in ("look_off", "min_text_px", "long_dash", "serial_comma", "updated"):
        assert key + ":" in lines, key
    assert lines[-1] == "updated:", "updated stays the last key so it is easy to refresh"
    rc, out, _ = tool("crew_check.py", "check", "--root", home)
    assert rc == 0 and "long_dash" in out and "serial_comma" in out, out
    assert "updated" not in out.split("empty keys:")[1].splitlines()[0], "updated is never reported as empty"

def test_crew_merge_keeps_hand_edits_and_refuses_secrets():
    home = sandbox()
    path = os.path.join(home, "profile.md")
    with open(path, "w") as fh:
        fh.write("# Project profile\n\nname: Example Co\nstage:\n\nNotes:\n")
    rc, out, _ = tool("crew_check.py", "merge", path, "name=Other", "stage=seed", "voice=plain")
    assert "conflict, name: kept 'Example Co'" in out and "+stage: seed" in out
    assert "stage:\n" in open(path).read(), "dry run writes nothing"
    tool("crew_check.py", "merge", path, "stage=seed", "voice=plain", "--write")
    text = open(path).read()
    assert "name: Example Co" in text and "stage: seed" in text and "voice: plain" in text, text
    rc, _, err = tool("crew_check.py", "merge", path, "api=sk-abcdefghijklmnopqrstuv", "--write")
    assert rc == 2 and "secret" in err
    rc, _, err = tool("crew_check.py", "merge", path, "key_name=EXAMPLE_API_KEY", "--write")
    assert rc == 0, "an environment variable name is fine"


def test_crew_log_dates_from_clock_and_stale_flag():
    home = sandbox()
    rc, out, _ = tool("crew_check.py", "log", "picked option b", "--file", "decisions", "--root", home)
    text = open(os.path.join(home, ".crew", "context", "decisions.md")).read()
    assert "picked option b" in text and "- 20" in text, text
    with open(os.path.join(home, ".crew", "profile.md"), "w") as fh:
        fh.write("name: x\nupdated: 2000-01-01\n")
    rc, out, _ = tool("crew_check.py", "check", "--root", home)
    assert "STALE" in out, out


def git(cwd, *args):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="test-user", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="test-user", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    return subprocess.run(["git"] + list(args), cwd=cwd, capture_output=True, text=True, env=env)


def pre_push(cwd, files, remote_ref="refs/heads/main", env=None):
    git(cwd, "add", "-A")
    git(cwd, "commit", "-q", "-m", "c")
    sha = git(cwd, "rev-parse", "HEAD").stdout.strip()
    base = git(cwd, "rev-parse", "HEAD~1").stdout.strip()
    clean = {k: v for k, v in os.environ.items() if not k.startswith("FM_")}
    clean.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    clean.update(env or {})
    proc = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "git-hooks", "pre-push"), "origin", "x"],
                          input="refs/heads/main %s %s %s\n" % (sha, remote_ref, base), cwd=cwd,
                          capture_output=True, text=True, env=clean)
    return proc.returncode, proc.stderr


def new_repo():
    repo = sandbox()
    git(repo, "init", "-q")
    open(os.path.join(repo, "app.py"), "w").write("x = 1\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "init")
    return repo


def test_pre_push_locks_protected_paths():
    repo = new_repo()
    git(repo, "config", "--add", "frontier.lockPaths", "billing/*")
    os.makedirs(os.path.join(repo, "billing"))
    open(os.path.join(repo, "billing", "plans.py"), "w").write("PRICE = 1\n")
    rc, err = pre_push(repo, None)
    assert rc == 1 and "protected paths" in err, err
    open(os.path.join(repo, "billing", "plans.py"), "w").write("PRICE = 2\n")
    rc, err = pre_push(repo, None, env={"FM_PUSH_OVERRIDE": "1"})
    assert rc == 0, err


def test_pre_push_notes_only_and_quota():
    repo = new_repo()
    git(repo, "config", "frontier.notesOnlyBlock", "true")
    open(os.path.join(repo, "NOTES.md"), "w").write("note\n")
    rc, err = pre_push(repo, None)
    assert rc == 1 and "only notes" in err, err
    open(os.path.join(repo, "NOTES.md"), "w").write("note 2\n")
    rc, err = pre_push(repo, None, remote_ref="refs/heads/notes")
    assert rc == 0, "notes on a non-deploying branch are fine"
    open(os.path.join(repo, "app.py"), "w").write("x = 2\n")
    quota = "%s -c \"import sys; sys.exit(3)\"" % shlex.quote(sys.executable)
    rc, err = pre_push(repo, None, env={"FM_QUOTA_CMD": quota})
    assert rc == 1 and "deploy quota" in err, err
    open(os.path.join(repo, "app.py"), "w").write("x = 3\n")
    quota = "%s -c \"import sys; sys.exit(4)\"" % shlex.quote(sys.executable)
    rc, err = pre_push(repo, None, env={"FM_QUOTA_CMD": quota})
    assert rc == 0 and "CI minutes" in err, err


def test_pre_push_quota_command_that_cannot_start_does_not_open_the_protected_paths():
    repo = new_repo()
    git(repo, "config", "--add", "frontier.lockPaths", "billing/*")
    os.makedirs(os.path.join(repo, "billing"))
    for n, quota in enumerate(("nosuchcmd x", "python3 'no end")):
        open(os.path.join(repo, "billing", "plans.py"), "w").write("PRICE = %d\n" % n)
        rc, err = pre_push(repo, None, env={"FM_QUOTA_CMD": quota})
        assert rc == 1 and "protected paths" in err and "quota was not checked" in err, err
    open(os.path.join(repo, "app.py"), "w").write("x = 9\n")
    assert pre_push(repo, None, env={"FM_QUOTA_CMD": "nosuchcmd x"})[0] == 0


def test_crew_merge_reads_keys_only_above_the_notes():
    home = sandbox()
    path = os.path.join(home, "profile.md")
    for mark in ("## Notes", "Notes:"):
        with open(path, "w") as fh:
            fh.write("# P\n\nlong_dash: flag\nstage:\n\n%s\n\nlong_dash: keep\nstage: a note\n" % mark)
        rc, out, _ = tool("crew_check.py", "merge", path, "long_dash=allow", "stage=seed", "voice=plain", "--write")
        text = open(path).read()
        assert "kept 'flag'" in out and "stage: seed\n" in text.split(mark)[0] and "stage: a note" in text, (out, text)
        assert "voice: plain" in text.split(mark)[0], text


def test_crew_merge_sees_a_bulleted_key_and_keeps_windows_line_ends():
    path = os.path.join(sandbox(), "profile.md")
    with open(path, "wb") as fh:
        fh.write(b"\xef\xbb\xbf- Voice: warm\r\n- stage:\r\n")
    rc, out, _ = tool("crew_check.py", "merge", path, "voice=cold", "stage=seed", "--write")
    raw = open(path, "rb").read()
    assert "kept 'warm'" in out and b"- stage: seed\r\n" in raw and b"cold" not in raw and raw.count(b"\n") == raw.count(b"\r\n"), raw


def test_crew_check_missing_folder_is_exit_2():
    assert tool("crew_check.py", "check", "--root", "/no/such/folder")[0] == 2


def push_line(repo, base, ref="refs/heads/main", env=None):
    sha = git(repo, "rev-parse", "HEAD").stdout.strip()
    clean = {k: v for k, v in os.environ.items() if not k.startswith("FM_")}
    clean.update(env or {}, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    proc = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "git-hooks", "pre-push"), "origin", "x"],
                          input="refs/heads/main %s %s %s\n" % (sha, ref, base), cwd=repo, capture_output=True, text=True, env=clean)
    return proc.returncode, proc.stderr


def test_pre_push_sees_first_push_moved_accented_and_unfetched_files():
    repo = sandbox()
    git(repo, "init", "-q")
    git(repo, "config", "--add", "frontier.lockPaths", "billing/*")
    os.makedirs(os.path.join(repo, "billing"))
    open(os.path.join(repo, "billing", "caf\u00e9.py"), "w").write("PRICE = 1\n" * 9)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "first")
    assert push_line(repo, "0" * 40)[0] == 1, "the first commit of a new repo"
    base = git(repo, "rev-parse", "HEAD").stdout.strip()
    git(repo, "mv", "billing/caf\u00e9.py", "elsewhere.py")
    git(repo, "commit", "-q", "-m", "move")
    assert push_line(repo, base)[0] == 1, "a file moved out of a protected folder"
    assert push_line(repo, "1" * 40)[0] == 1, "a remote commit that is not here"
    assert push_line(repo, base, env={"FM_PUSH_OVERRIDE": "1"})[0] == 0


def test_heavy_gate_bad_pattern_keeps_the_built_in_list():
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "npm run build"}, "cwd": "."}
    rc, out, _ = run_hook("heavy_job_gate.py", payload, {"FM_HEAVY_PATTERNS": "("})
    assert rc == 0 and "capacity" in out


if __name__ == "__main__":
    sys.exit(run_tests(globals()))
