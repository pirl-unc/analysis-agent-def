#!/usr/bin/env python3
"""Install this auditor's lib/ into a project's audit subtree.

Usage:
  install_lib.py /project [--subtree workspace/audit/transforms] [--allow-dirty]

The subtree is the results folder the pinned contract names for this auditor
(tools/project_paths.py): workspace/audit/transforms in a single-workspace
project, transformation_fidelity/output in one with a folder per agent.

A verification script under <subtree>/<ID>/verification/ reruns from the project
alone (audit_contract.md, "Audit subtree layout"): it sources audit_helpers.R
from <subtree>/lib/, a copy of this repository's lib/ made here, never from the
auditor's container path. The copy carries INSTALL.yaml with the commit it was
copied at, which audit_session() records as the evaluator commit of every result
the copy produces, plus the SHA-256 of each file so a later reader can tell
whether the copy is the one that commit describes.

lib/ must be committed before it is installed, so the recorded commit describes
the copied code; --allow-dirty overrides that and records `dirty: true`. Run the
installer at the start of every session, after any change to lib/; an unchanged
copy is left as it is.
"""

import argparse
import hashlib
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import project_paths  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "lib"


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], check=True, text=True,
                          capture_output=True).stdout.strip()


def lib_version():
    """(commit, dirty) of the shared library: Git's answer where this folder is a
    repository's, else the launcher's AGENT_COMMIT and AGENT_COMMIT_STATE (the last
    commit of this code in the Meta-Agent's repository, read on the host), else
    ("unknown", False)."""
    def run(*a):
        return subprocess.run(["git", "-C", str(REPO), *a], text=True, capture_output=True).stdout.strip()
    commit = run("rev-parse", "HEAD")
    if commit:
        return commit, bool(run("status", "--short", "--", "lib"))
    env = os.environ.get("AGENT_COMMIT", "").strip()
    if env:
        return env, os.environ.get("AGENT_COMMIT_STATE", "").strip() == "dirty"
    return "unknown", False


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("project", type=Path)
    ap.add_argument("--subtree", default=None,
                    help="the auditor's subtree, relative to the project; default: the results "
                         "folder the pinned contract names (tools/project_paths.py)")
    ap.add_argument("--allow-dirty", action="store_true",
                    help="install uncommitted lib/ changes and record dirty: true")
    args = ap.parse_args()

    files = sorted(p for p in SOURCE.rglob("*") if p.is_file())
    if not files:
        sys.exit(f"nothing to install: {SOURCE} holds no files")
    commit, dirty = lib_version()
    if dirty and not args.allow_dirty:
        sys.exit("lib/ has uncommitted changes; commit them so the installed copy names its "
                 "commit, or pass --allow-dirty to record dirty: true")

    subtree = (args.project / args.subtree if args.subtree
               else Path(project_paths.resolve(args.project)["results"]))
    dest = subtree / "lib"
    record = dest / "INSTALL.yaml"
    checksums = {str(p.relative_to(SOURCE)): sha256(p) for p in files}
    # Where every agent has a folder, this agent's own code for this project is in that
    # folder's lib/, beside output/; the shared lib/ is read-only to it. Its files are
    # installed beside the shared ones, and one with a shared file's name is refused,
    # since it would replace the shared code unseen.
    own = subtree.parent / "lib" if subtree.name == "output" else None
    project_files = sorted(p for p in own.iterdir() if p.is_file() and p.suffix in (".py", ".R")) \
        if own and own.is_dir() else []
    clash = [p.name for p in project_files if p.name in checksums]
    if clash:
        sys.exit(f"{own} has {', '.join(clash)}, the name of shared code; rename the project file")
    project_checksums = {p.name: sha256(p) for p in project_files}
    checksums.update(project_checksums)
    if record.exists():
        old = yaml.safe_load(record.read_text()) or {}
        same = (old.get("commit") == commit and bool(old.get("dirty")) == dirty
                and old.get("files") == checksums
                and all((dest / f).exists() and sha256(dest / f) == s for f, s in checksums.items()))
        if same:
            print(f"{dest}: already at {commit[:12]}, {len(files)} file(s) unchanged")
            return

    dest.mkdir(parents=True, exist_ok=True)
    for stale in sorted(p for p in dest.rglob("*") if p.is_file() and p != record):
        if str(stale.relative_to(dest)) not in checksums:
            stale.unlink()
    for p in files:
        target = dest / p.relative_to(SOURCE)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(p.read_bytes())
    for p in project_files:
        (dest / p.name).write_bytes(p.read_bytes())
    record.write_text(yaml.safe_dump({
        "repository": "transformation_fidelity",
        "commit": commit,
        "dirty": dirty,
        "installed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S%z"),
        "files": checksums,
        "project_files": sorted(project_checksums),
    }, sort_keys=False))
    print(f"{dest}: installed {len(files)} file(s) from commit {commit[:12]}"
          + (" (lib/ dirty)" if dirty else "")
          + (f"; {len(project_files)} project file(s) from {own}" if project_files
             else ("; no project code" if own else "")))


if __name__ == "__main__":
    main()
