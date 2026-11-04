#!/usr/bin/env python3
"""Copy this agent's lib/ into the project's rationale results folder, with the commit it came from.

    python3 tools/install_lib.py <project root> [--same-session]

Writes <results>/lib/{rationale_result.py, figure_helpers.py, rationale_evidence.py,
VERSION, SESSION, CONTRACT}, where <results> is the folder the pinned contract's
tools/paths.py names for this audit, or workspace/audit/rationale under a contract
without one (`rationale_result.results_dir()`). This file's own lib/ is the source,
wherever this repository is bound. SESSION holds the time this session started, so a
result written today by an earlier session is archived, not replaced, when the
subject is audited again (`rationale_result.py`, module docstring); `--same-session`
keeps the existing SESSION, for a reinstall after a library fix mid-session, so the
results already written this session stay this session's. CONTRACT is a snapshot of
the lock's contract version and commit, taken when the lock is readable:
`Result()` falls back to it, with a limitation, when the single-file bind of the
lock has gone stale because the host replaced the file. The verification scripts
under <ID>/verification/ import the helpers from there, grounded on their own
location, so a reviewer can rerun any check on the host with the project alone:
the code a result depends on is in the project, not in this agent's container.
VERSION holds the commit and whether the working tree was clean. Run it at the
start of every session before writing a result; `rationale_result.py` records the
commit it finds there.

Where every agent has a folder in the project, this agent's own code for this project
is in that folder's lib/, beside output/; the shared lib/ is read-only to the agent. Its
.py files are copied into <results>/lib as well, and PROJECT_LIB lists each with its
sha256, so a verification script can import a project helper the same way as a shared
one. A project file with the name of a shared one is refused: it would replace the
shared code without anyone seeing it.
"""

import datetime as dt
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "lib"))
from rationale_result import LOCK, lock_listed, results_dir  # noqa: E402

FILES = ["rationale_result.py", "figure_helpers.py", "rationale_evidence.py"]


def install_project_lib(results, dest):
    """Copy this agent's project-specific lib/ (the folder beside output/) into dest.

    Returns the note for the closing line, empty where the project keeps one workspace
    or the agent has no project code. Exits on a name a shared file already has."""
    if results.name != "output":
        return ""
    own = results.parent / "lib"
    files = sorted(p for p in own.glob("*.py")) if own.is_dir() else []
    clash = [p.name for p in files if p.name in FILES]
    if clash:
        sys.exit(f"{own} has {', '.join(clash)}, the name of shared code; rename the project file")
    listing = []
    for p in files:
        shutil.copy2(p, dest / p.name)
        listing.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}")
    (dest / "PROJECT_LIB").write_text(
        "".join(line + "\n" for line in listing)
        + "# this agent's project-specific lib/, copied by tools/install_lib.py\n")
    return f"; {len(files)} project file(s) from {own}" if files else "; no project code"


def lib_commit(here=HERE, env=None):
    """(commit, state) of this repository: Git's answer when the repository is reachable,
    else the launcher's AGENT_COMMIT and AGENT_COMMIT_STATE (read on the host, where the
    repository is whole), else ("unknown", "clean") as before."""
    env = os.environ if env is None else env
    commit = subprocess.run(["git", "-C", str(here), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    if commit:
        dirty = subprocess.run(["git", "-C", str(here), "status", "--short", "lib"], capture_output=True, text=True).stdout.strip()
        return commit, "dirty" if dirty else "clean"
    if (env.get("AGENT_COMMIT") or "").strip():
        return env["AGENT_COMMIT"].strip(), (env.get("AGENT_COMMIT_STATE") or "").strip() or "unknown"
    return "unknown", "clean"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = set(sys.argv[1:]) - set(args)
    if len(args) != 1 or flags - {"--same-session"}:
        print(__doc__)
        sys.exit(2)
    project = Path(args[0]).resolve()
    if not lock_listed(project):
        sys.exit(f"{project} has no {LOCK}")
    dest = results_dir(project) / "lib"
    dest.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        shutil.copy2(HERE / "lib" / name, dest / name)
    project_note = install_project_lib(results_dir(project), dest)
    commit, state = lib_commit()
    dirty = state == "dirty"
    (dest / "VERSION").write_text(f"{commit} {state}\nrationale-audit lib/, copied by tools/install_lib.py\n")
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000")
    session = dest / "SESSION"
    if "--same-session" in flags and session.exists():
        started = session.read_text().split()[0]
    else:
        started = now
        session.write_text(f"{started}\nstart of the rationale-audit session, written by tools/install_lib.py\n")
    try:
        lock = yaml.safe_load((project / LOCK).read_text())
        (dest / "CONTRACT").write_text(yaml.safe_dump({
            "version": str(lock["contract"]["version"]), "commit": lock["contract"]["commit"], "read_at": now,
            "source": f"{LOCK} contract block, snapshot by tools/install_lib.py for when the lock bind goes stale"}))
        contract_note = "CONTRACT snapshot taken"
    except OSError as e:
        if not (dest / "CONTRACT").exists():
            sys.exit(f"{project / LOCK} is unreadable ({e.strerror}) and no earlier CONTRACT snapshot exists")
        contract_note = f"{LOCK} unreadable ({e.strerror}); the earlier CONTRACT snapshot is kept"
    print(f"installed {', '.join(FILES)} into {dest} at {commit[:7]}{' (lib/ had uncommitted changes)' if dirty else ''}; "
          f"session {started}; {contract_note}{project_note}")


if __name__ == "__main__":
    main()
