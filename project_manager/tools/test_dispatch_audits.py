#!/usr/bin/env python3
"""What dispatch_audits.py must refuse and must compose.

The failure it exists for is a session submitted with no inbox item, which audits
nothing (D-199). So the cases that matter are: an uncommitted project is refused before
anything is written; a project whose rounds the user has held is refused; an item
carries its own rows above the shared text; an agent the project's registry gives this
session no channel to is reported rather than given a session; and the job name that
reaches the job system is the one the project declares. Run it with
`python3 /agent_lib/tools/test_dispatch_audits.py`; it prints a line per case and exits
non-zero on the first failure.
"""
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dispatch_audits  # noqa: E402
import manager_paths as mp  # noqa: E402

TOOL = HERE / "dispatch_audits.py"
PASS = 0


def ok(name):
    global PASS
    PASS += 1
    print(f"ok   {name}")


def fail(name, why):
    print(f"FAIL {name}: {why}")
    sys.exit(1)


def git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def project(tmp, dirty=False, held=False):
    """A minimal committed project with one auditor declared, as a manager sees one."""
    mount = tmp / "proj"
    (mount / "meta_data").mkdir(parents=True)
    (mount / "rationale" / "comms" / "inbox").mkdir(parents=True)
    (mount / "meta_data" / "contract.lock.yaml").write_text("contract:\n  version: v0.0.1\n")
    (mount / "meta_data" / "agent_registry.yaml").write_text(
        "short: proj\n"
        + ("audits: when_final\n" if held else "")
        + "agents:\n"
        "- {name: rationale, type: rationale, short: rationale}\n"
        "- {name: statistics, type: statistics, short: stats}\n")
    (mount / "kept.txt").write_text("one\n")
    git(mount, "init", "-q")
    git(mount, "config", "user.email", "t@example.invalid")
    git(mount, "config", "user.name", "t")
    git(mount, "add", "-A")
    git(mount, "commit", "-qm", "first")
    if dirty:
        (mount / "kept.txt").write_text("two\n")
    return mount


def run(tmp, mount, *extra):
    body = tmp / "body.md"
    if not body.exists():
        body.write_text("## What changed\n\nOne figure was redrawn.\n")
    return subprocess.run([sys.executable, str(TOOL), "--project", str(mount),
                           "--title", "T", "--body-file", str(body), *extra],
                          capture_output=True, text=True)


# 1. an uncommitted project is refused, and nothing is written
with tempfile.TemporaryDirectory() as d:
    tmp = pathlib.Path(d)
    mount = project(tmp, dirty=True)
    out = run(tmp, mount)
    if out.returncode == 0:
        fail("refuses an uncommitted project", "exit 0")
    if "at a commit" not in out.stderr:
        fail("refuses an uncommitted project", f"no reason given: {out.stderr!r}")
    if list((mount / "rationale" / "comms" / "inbox").glob("*.md")):
        fail("refuses an uncommitted project", "an item was written anyway")
    ok("refuses an uncommitted project, and writes no item")

# 2. a project whose audit rounds the user has held is refused before any work is read
with tempfile.TemporaryDirectory() as d:
    tmp = pathlib.Path(d)
    mount = project(tmp, held=True)
    out = run(tmp, mount)
    if out.returncode == 0 or "held until the analysis is final" not in out.stderr:
        fail("refuses a held project", f"{out.returncode} {out.stderr!r}")
    if list((mount / "rationale" / "comms" / "inbox").glob("*.md")):
        fail("refuses a held project", "an item was written anyway")
    ok("refuses a project whose rounds the user has held, and writes no item")

# 3. the item carries its own rows above the shared text
body = dispatch_audits.body_for(["F17 (STALE)", "C013 (STALE)"], "## What changed\n\nredrawn\n")
if "F17 (STALE)" not in body or "C013 (STALE)" not in body:
    fail("an item carries its rows", body)
if body.index("F17 (STALE)") > body.index("What changed"):
    fail("an item carries its rows", "the rows come after the shared text")
ok("an item carries its own rows above the shared text")

# 4. the channel comes from the project's own registry: the agent's folder in the
# project and the name the job system knows it by, with no project key anywhere
with tempfile.TemporaryDirectory() as d:
    tmp = pathlib.Path(d)
    mount = project(tmp)
    if mp.inbox_dir("rationale", mount) != mount / "rationale" / "comms" / "inbox":
        fail("the registry names the channel", str(mp.inbox_dir("rationale", mount)))
    if mp.job_name("rationale", mount) != "proj-rationale":
        fail("the registry names the channel", f"the job name was {mp.job_name('rationale', mount)}")
    # Declared, but this session binds no inbox folder for it: not dispatchable.
    if (mount / "statistics").exists():
        fail("the registry names the channel", "the fixture gave statistics a folder")
    if mp.inbox_dir("statistics", mount).is_dir():
        fail("the registry names the channel", "statistics has an inbox it should not")
    # Not declared at all: no job name, so nothing could be submitted for it.
    if mp.job_name("figure_fidelity", mount) is not None:
        fail("the registry names the channel", "an undeclared agent got a job name")
    ok("the channel and the job name come from the project's own registry")

# 5. the agent name reaches session.py, and no project key is ever passed
with tempfile.TemporaryDirectory() as d:
    tmp = pathlib.Path(d)
    fake = tmp / "session.py"
    fake.write_text("import sys, pathlib\n"
                    "pathlib.Path(sys.argv[0]).with_name('argv.txt').write_text(' '.join(sys.argv[1:]))\n"
                    "print('20260101_000000_session')\n")
    saved = mp.SESSION
    mp.SESSION = str(fake)
    try:
        job, err = dispatch_audits.submit("proj-rationale", "8:00:00")
        argv = (tmp / "argv.txt").read_text()
        if job != "20260101_000000_session":
            fail("the agent name reaches session.py", f"{job!r} {err!r}")
        if "proj-rationale" not in argv or "--project" in argv:
            fail("the agent name reaches session.py", f"{argv!r}")
        dispatch_audits.submit("proj-rationale", "8:00:00", ["proj-rationale/20260101_x"])
        if "--after proj-rationale/20260101_x" not in (tmp / "argv.txt").read_text():
            fail("the agent name reaches session.py", "the wait was not passed")
    finally:
        mp.SESSION = saved
    ok("the job name reaches session.py with its waits, and no project key is passed")

print(f"\n{PASS} case(s) passed")
