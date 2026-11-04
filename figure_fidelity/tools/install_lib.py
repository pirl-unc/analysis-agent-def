#!/usr/bin/env python3
"""Copy this agent's lib/ into a project's audit subtree, with the commit it came from.

    python3 tools/install_lib.py <project root>

Writes <results>/lib/{figure_pixels.py, figure_result.py, figure_paths.py,
figure_data.R, VERSION}, where <results> is the folder the pinned contract names
for this audit in the project (lib/figure_paths.py): <project>/workspace/audit/figures
in a project with one workspace, this agent's own output/ where every agent has a
folder. This file finds lib/ beside its own tools/ folder, wherever that is
bound. The verification scripts under <ID>/verification/ import the helpers
from there, grounded on their own location, so a reviewer can rerun any check
on the host with the project alone: the code a result depends on is in
the project, not in this agent's container. VERSION holds the commit and whether
the working tree was clean. Run it at the start of every session before writing a
result; `figure_result.py` records the commit it finds there.
"""

import argparse
import os
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
FILES = ["figure_pixels.py", "figure_result.py", "figure_paths.py", "figure_data.R"]
sys.path.insert(0, str(HERE / "lib"))
import figure_paths  # noqa: E402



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

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("project", type=Path)
    ap.add_argument("--contract", type=Path, default=figure_paths.CONTRACT,
                    help="the pinned contract, whose tools/paths.py names the results folder")
    args = ap.parse_args(argv)
    project = args.project.resolve()
    if not (project / "contract.lock.yaml").exists():
        sys.exit(f"{project} has no contract.lock.yaml")
    dest = figure_paths.results_dir(project, contract=args.contract) / "lib"
    dest.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        shutil.copy2(HERE / "lib" / name, dest / name)
    project_note = install_project_lib(dest.parent, dest, FILES)
    commit, dirty = lib_version()
    (dest / "VERSION").write_text(f"{commit} {'dirty' if dirty else 'clean'}\nfigure-fidelity-audit lib/, copied by tools/install_lib.py\n")
    print(f"installed {', '.join(FILES)} into {dest} at {commit[:7]}{' (lib/ had uncommitted changes)' if dirty else ''}{project_note}")
    return dest


if __name__ == "__main__":
    main()
