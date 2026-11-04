#!/usr/bin/env python3
"""Copy this agent's lib/ into the project's results folder, with the commit it came from.

    python3 tools/install_lib.py <project root> [--keep-session]

Writes <results>/lib/{review_result.py, VERSION, SESSION}, where <results> is the folder
the pinned contract names for this review (`review_result.locate()`):
workspace/scientific_context/ in a project with one workspace, science_context/output/
in a project with a folder per agent. lib/ is found beside this file's tools/, so the
same code runs from this repository or from a bind at /agent_lib.
SESSION holds the time this session started, so a review written today by an
earlier session is archived, not replaced, when the review is written again
(`review_result.py`, module docstring). Scripts under evidence/ import
the helpers from there, grounded on their own location, so a reviewer can rerun
the report on the host with the project alone: the code a result depends on is in
the project, not in this agent's container. VERSION holds the commit and whether
the working tree was clean. Run it at the start of every session before writing the
review; `review_result.py` records the commit it finds there. `--keep-session` leaves an
existing SESSION untouched, for a rerun after a library fix in the same session.

The lock is bound into the container as a single file, and a rewrite of it on the host
leaves that bind stale (OSError 116) for the rest of the session. The installer therefore
requires the project's analysis workspace rather than a readable lock, and says when the
lock cannot be read. A resolver whose answer cannot be read stops it before it writes.
"""

import datetime as dt
import os
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
FILES = ["review_result.py"]
sys.path.insert(0, str(HERE / "lib"))
from review_result import locate  # noqa: E402



def lib_version():
    """(commit, dirty) of the shared library: Git's answer where this folder is a
    repository's, else the launcher's AGENT_COMMIT and AGENT_COMMIT_STATE (the last
    commit of this code in the Meta-Agent's repository, read on the host), else
    ("unknown", "")."""
    def run(*a):
        return subprocess.run(["git", "-C", str(HERE), *a], capture_output=True, text=True).stdout.strip()
    commit = run("rev-parse", "HEAD")
    if commit:
        return commit, run("status", "--short", "lib")
    env = os.environ.get("AGENT_COMMIT", "").strip()
    if env:
        return env, ("dirty" if os.environ.get("AGENT_COMMIT_STATE", "").strip() == "dirty" else "")
    return "unknown", ""


def install_project_lib(results, dest, shared_names):
    """Copy this agent's project-specific lib/ (the folder beside output/) into dest.

    Where every agent has a folder in the project, the agent's own code for this
    project is in that folder's lib/, and the shared lib/ is read-only to it. Its .py
    and .R files are copied beside the shared ones and listed with their sha256 in
    PROJECT_LIB. A file with a shared file's name is refused, since it would replace
    the shared code unseen. Returns the note for the closing line; empty where the
    project keeps one workspace."""
    if results.name != "output":
        return ""
    own = results.parent / "lib"
    files = sorted(p for p in own.iterdir() if p.suffix in (".py", ".R")) if own.is_dir() else []
    clash = [p.name for p in files if p.name in shared_names]
    if clash:
        sys.exit(f"{own} has {', '.join(clash)}, the name of shared code; rename the project file")
    listing = []
    for p in files:
        shutil.copy2(p, dest / p.name)
        listing.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}")
    (dest / "PROJECT_LIB").write_text("".join(line + "\n" for line in listing)
                                      + "# this agent's project-specific lib/, copied by tools/install_lib.py\n")
    return f"; {len(files)} project file(s) from {own}" if files else "; no project code"

def main():
    args = [a for a in sys.argv[1:] if a != "--keep-session"]
    keep_session = "--keep-session" in sys.argv[1:]
    if len(args) != 1:
        print(__doc__)
        sys.exit(2)
    project = Path(args[0]).resolve()
    try:
        where = locate(project)
    except RuntimeError as e:
        sys.exit(str(e))
    if not Path(where["workspace"]).is_dir():
        sys.exit(f"{project} has no {where['workspace']} (the analysis workspace, {where['shape']})")
    try:
        (project / "contract.lock.yaml").read_text()
    except OSError as e:
        print(f"note: {project}/contract.lock.yaml cannot be read ({e.strerror or e}); "
              "pass the contract identity to Review(..., contract=...)")
    dest = Path(where["results"]) / "lib"
    dest.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        shutil.copy2(HERE / "lib" / name, dest / name)
    project_note = install_project_lib(dest.parent, dest, FILES)
    commit, dirty = lib_version()
    (dest / "VERSION").write_text(f"{commit} {'dirty' if dirty else 'clean'}\nscientific-context-review lib/, copied by tools/install_lib.py\n")
    session_file = dest / "SESSION"
    if keep_session and session_file.exists():
        started = session_file.read_text().split()[0] + " (kept)"
    else:
        started = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000")
        session_file.write_text(f"{started}\nstart of the scientific-context-review session, written by tools/install_lib.py\n")
    print(f"installed {', '.join(FILES)} into {dest} at {commit[:7]}{' (lib/ had uncommitted changes)' if dirty else ''}; session {started}{project_note}")


if __name__ == "__main__":
    main()
