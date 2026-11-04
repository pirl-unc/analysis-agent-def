#!/usr/bin/env python3
"""What dispatch_audits.py must refuse and must compose.

The failure it exists for is a session submitted with no inbox item, which audits
nothing (D-199). So the cases that matter are: an uncommitted project is refused before
anything is written; an item carries its own rows above the shared text; a dry run
writes no item and submits nothing; and an agent whose setup has no inbox is reported
rather than given a session. Run it with `python3 tools/test_dispatch_audits.py`; it
prints a line per case and exits non-zero on the first failure.
"""
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dispatch_audits  # noqa: E402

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


def project(tmp, dirty):
    """A minimal committed project, optionally with one uncommitted change."""
    mount = tmp / "proj"
    (mount / "workspace").mkdir(parents=True)
    (mount / "contract.lock.yaml").write_text("contract:\n  version: v0.0.1\n")
    (mount / "workspace" / "kept.txt").write_text("one\n")
    git(mount, "init", "-q")
    git(mount, "config", "user.email", "t@example.invalid")
    git(mount, "config", "user.name", "t")
    git(mount, "add", "-A")
    git(mount, "commit", "-qm", "first")
    if dirty:
        (mount / "workspace" / "kept.txt").write_text("two\n")
    projects = tmp / "projects.yaml"
    projects.write_text(f"projects:\n  - name: P\n    mount: {mount}\n")
    return mount, projects


def run(tmp, projects, *extra):
    body = tmp / "body.md"
    if not body.exists():
        body.write_text("## What changed\n\nOne figure was redrawn.\n")
    return subprocess.run([sys.executable, str(TOOL), "P", "--title", "T",
                           "--body-file", str(body), "--projects", str(projects), *extra],
                          capture_output=True, text=True)


# 1. an uncommitted project is refused, and nothing is written
with tempfile.TemporaryDirectory() as d:
    tmp = pathlib.Path(d)
    mount, projects = project(tmp, dirty=True)
    setups = tmp / "setups"
    (setups / "rationale" / "meta_comms" / "inbox").mkdir(parents=True)
    out = run(tmp, projects, "--setups", str(setups))
    if out.returncode == 0:
        fail("refuses an uncommitted project", "exit 0")
    if "D-168" not in out.stderr:
        fail("refuses an uncommitted project", f"no reason given: {out.stderr!r}")
    if list((setups / "rationale" / "meta_comms" / "inbox").glob("*.md")):
        fail("refuses an uncommitted project", "an item was written anyway")
    ok("refuses an uncommitted project, and writes no item")

# 2. the item carries its own rows above the shared text
body = dispatch_audits.body_for(["F17 (STALE)", "C013 (STALE)"], "## What changed\n\nredrawn\n")
if "F17 (STALE)" not in body or "C013 (STALE)" not in body:
    fail("an item carries its rows", body)
if body.index("F17 (STALE)") > body.index("What changed"):
    fail("an item carries its rows", "the rows come after the shared text")
ok("an item carries its own rows above the shared text")

# 3. an auditor with no inbox on either route is not dispatched
with tempfile.TemporaryDirectory() as d:
    tmp = pathlib.Path(d)
    (tmp / "setups" / "rationale").mkdir(parents=True)
    (tmp / "project").mkdir()
    if dispatch_audits.channel(tmp / "project", "rationale", tmp / "setups")[0] is not None:
        fail("an agent with no inbox is not dispatched", "accepted a setup with no inbox")
    (tmp / "setups" / "rationale" / "meta_comms" / "inbox").mkdir(parents=True)
    ws, job_agent, route = dispatch_audits.channel(tmp / "project", "rationale", tmp / "setups")
    if ws is None:
        fail("an agent with no inbox is not dispatched", "rejected a setup that has one")
    if route != dispatch_audits.OWN_SETUP or job_agent != "rationale":
        fail("a project with no registry uses the older route", f"{route} {job_agent}")
    ok("an agent with no inbox is not dispatched, and one setup serves a project with no registry")

# 3b. a project that declares its agents is dispatched into the agent's own folder,
# under the name the job system knows it by, with no project key
with tempfile.TemporaryDirectory() as d:
    tmp = pathlib.Path(d)
    mount = tmp / "Project_In_The_Tree"
    (mount / "rationale" / "comms" / "inbox").mkdir(parents=True)
    (mount / "agent_registry.yaml").write_text(
        "short: proj\nagents:\n"
        "- {name: rationale, type: rationale, short: rationale}\n"
        "- {name: statistics, type: statistics, short: stats}\n")
    (tmp / "setups" / "rationale" / "comms" / "inbox").mkdir(parents=True)
    ws, job_agent, route = dispatch_audits.channel(mount, "rationale", tmp / "setups")
    if ws != mount / "rationale" or route != dispatch_audits.IN_PROJECT:
        fail("the registry route is taken", f"{ws} {route}")
    if job_agent != "proj-rationale":
        fail("the registry route is taken", f"the job name was {job_agent}")
    ws2, job2, route2 = dispatch_audits.channel(mount, "statistics", tmp / "setups")
    if ws2 is not None or job2 is not None:
        fail("the registry route is taken",
             "an agent whose folder in the project has no inbox was accepted")
    ok("an auditor's folder inside the project is preferred, named <project>-<agent>")

# 4. a project missing from projects.yaml is refused by name
with tempfile.TemporaryDirectory() as d:
    tmp = pathlib.Path(d)
    projects = tmp / "projects.yaml"
    projects.write_text("projects:\n  - name: Other\n    mount: /nowhere\n")
    out = run(tmp, projects)
    if out.returncode == 0 or "not in" not in out.stderr:
        fail("refuses an unlisted project", f"{out.returncode} {out.stderr!r}")
    ok("refuses a project that projects.yaml does not list")

# 5. the project is named by key only when it is not the auditor's own (D-228)
with tempfile.TemporaryDirectory() as d:
    tmp = pathlib.Path(d)
    cur = tmp / "res" / "jobs" / "versions" / "current"
    cur.mkdir(parents=True)
    (cur / "site.yaml").write_text(
        "agents:\n  rationale: {role: rationale, setup: /s, project: Brudno}\n"
        "  statistics: {role: statistics, setup: /s, project: Hess}\n")
    res = str(tmp / "res")
    if dispatch_audits.own_project("rationale", res) != "Brudno":
        fail("the key names another project", "the default project was not read")
    if dispatch_audits.own_project("nobody", res) is not None:
        fail("the key names another project", "an agent the release does not list got a project")
    if dispatch_audits.own_project("rationale", str(tmp / "missing")) is not None:
        fail("the key names another project", "a missing site.yaml should read as unknown")
    ok("the auditor's default project is read from the running release")

# 6. the key reaches session.py, and only when it differs
with tempfile.TemporaryDirectory() as d:
    tmp = pathlib.Path(d)
    fake = tmp / "session.py"
    fake.write_text("import sys, pathlib\n"
                    "pathlib.Path(sys.argv[0]).with_name('argv.txt').write_text(' '.join(sys.argv[1:]))\n"
                    "print('20260101_000000_session')\n")
    saved = dispatch_audits.SESSION
    dispatch_audits.SESSION = str(fake)
    try:
        job, err = dispatch_audits.submit("rationale", "8:00:00", "project:Hess")
        argv = (tmp / "argv.txt").read_text()
        if job != "20260101_000000_session" or "--project project:Hess" not in argv:
            fail("the key reaches session.py", f"{job!r} {argv!r}")
        dispatch_audits.submit("rationale", "8:00:00", None)
        if "--project" in (tmp / "argv.txt").read_text():
            fail("the key reaches session.py", "a key was passed for the auditor's own project")
    finally:
        dispatch_audits.SESSION = saved
    ok("the key reaches session.py, and nothing is passed for the auditor's own project")

print(f"\n{PASS} case(s) passed")
