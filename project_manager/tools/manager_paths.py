#!/usr/bin/env python3
"""Where a manager's own session sees the project, the contract and the job system.

Every tool in this folder runs inside a project manager's container, which binds the
project at `/project`, the contract its lock pins at `/contract`, the job system at
`/jobs`, and one inbox and one request folder per agent it may commission. So nothing
here searches for a path or resolves a version: the binds already decided both, and a
tool that asked again could answer differently from the session it runs in.

    import manager_paths as mp
    mp.inbox_dir("rationale")                 # /project/rationale/comms/inbox
    mp.job_name("rationale")                  # 'brudno-rationale'
    mp.where()["workspace"]                   # from the contract's own tools/paths.py

What each folder of a project holds is the contract's to say, so `where()` loads
`/contract/tools/paths.py` and asks it, rather than carrying a second copy of that
table. A contract without that module is an error here, not a fallback: every project
with a manager pins one that has it.
"""
import datetime as dt
import importlib.util
import pathlib
import re
import subprocess
import sys

import yaml

PROJECT = pathlib.Path("/project")
CONTRACT = pathlib.Path("/contract")
SESSION = "/jobs/tools/session.py"
SPOOL = "/jobs/spool"

_MODULE = {}


def config(name, project=PROJECT):
    """One of the three files the Meta-Agent writes for a project, wherever it sits.

    They belong in `meta_data/`, and a project whose manager has not moved one yet
    keeps it at the project root (the same rule as the Meta-Agent's
    tools/project_files.py, which no session of a manager can import)."""
    project = pathlib.Path(project)
    moved = project / "meta_data" / name
    return moved if moved.exists() else project / name


def registry(project=PROJECT):
    """The project's own `agent_registry.yaml`, or {} when it cannot be read."""
    path = config("agent_registry.yaml", project)
    if not path.is_file():
        return {}
    try:
        return yaml.safe_load(path.read_text()) or {}
    except (OSError, yaml.YAMLError):
        return {}


def agents(project=PROJECT):
    """{agent name: its entry} for every agent the project declares."""
    doc = registry(project)
    return {a["name"]: a for a in doc.get("agents") or [] if a.get("name")}


def job_name(agent, project=PROJECT):
    """The name the job system knows this agent by, `<project short>-<agent short>`."""
    doc = registry(project)
    short = doc.get("short")
    entry = agents(project).get(agent) or {}
    return f"{short}-{entry['short']}" if short and entry.get("short") else None


def agent_folder(agent, project=PROJECT):
    """The agent's own folder in the project, or None when it declares no such agent."""
    return pathlib.Path(project) / agent if agent in agents(project) else None


def inbox_dir(agent, project=PROJECT):
    """The folder an item for this agent goes in, or None when it has no folder."""
    folder = agent_folder(agent, project)
    return None if folder is None else folder / "comms" / "inbox"


def audits_held(project=PROJECT):
    """Whether the user has held this project's audit rounds until the work is final.

    `audits: when_final` in the project's own registry. A round dispatched under a
    hold is work the user asked not to be done yet, and listing its rows reads as
    work owed today, which is how one round came to be offered twice in an evening."""
    return str(registry(project).get("audits", "")).strip() == "when_final"


def contract_module(contract=CONTRACT):
    """The contract's `tools/paths.py` as a module, or None when it carries none."""
    path = pathlib.Path(contract) / "tools" / "paths.py"
    key = str(path)
    if key not in _MODULE:
        module = None
        if path.is_file():
            spec = importlib.util.spec_from_file_location("contract_paths", path)
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                try:
                    spec.loader.exec_module(module)
                except Exception:
                    module = None
        _MODULE[key] = module
    return _MODULE[key]


def where(project=PROJECT, contract=CONTRACT):
    """{shape, project, workspace, audits, review} from the contract's own module."""
    module = contract_module(contract)
    if module is None:
        raise SystemExit(f"{contract}/tools/paths.py is missing, so where this project "
                         f"keeps each thing cannot be read from the contract it pins")
    project = str(pathlib.Path(project))
    shape, root, ws = module.resolve(project)
    return {"shape": shape, "project": pathlib.Path(root), "workspace": pathlib.Path(ws),
            "audits": {s: pathlib.Path(d) for s, d in module.audit_dirs(project).items()},
            "review": pathlib.Path(module.review_dir(project))}


def contract_version(project=PROJECT, contract=CONTRACT):
    """The version of the contract this session reads, for a line of output.

    No lock pins a contract: every project reads the newest release, so the version is
    the bound release's own, and the lock is read only where it still names one.
    """
    released = pathlib.Path(contract) / "VERSION"
    if released.exists():
        try:
            version = released.read_text().strip()
        except OSError:
            version = ""
        if version:
            return version if version.startswith("v") else f"v{version}"
    lock = config("contract.lock.yaml", project)
    try:
        doc = yaml.safe_load(lock.read_text()) or {}
    except (OSError, yaml.YAMLError):
        return ""
    return str((doc.get("contract") or {}).get("version") or "").strip()


def uncommitted(project=PROJECT):
    """How many tracked files differ from HEAD, or None when Git cannot be read.

    An audit reads the project at a commit: every result records the commit it judged,
    and the Reproducibility Audit resets a clone to production's head. Dispatching
    while the work sits uncommitted audits the previous state and reports nothing
    about the change, which happened three times before this check existed."""
    try:
        out = subprocess.run(["git", "-C", str(project), "status", "--porcelain"],
                             capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        return None
    return [line.strip() for line in out.stdout.splitlines() if line.strip()]


def write_item(agent, title, body, priority="before-other-work", project=PROJECT,
               sender="project_manager"):
    """Write one inbox item for an agent of this project; the file written.

    The shape is the one a manager's own rule on commissioning work states: a Markdown
    file with `title`, `from` and `date` front matter, then the instruction. The
    agent's SessionStart hook prints it, and `before-other-work` is what puts it ahead
    of whatever else is waiting."""
    folder = inbox_dir(agent, project)
    if folder is None or not folder.is_dir():
        return None
    slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:60]
    today = dt.date.today().isoformat()
    path = folder / f"{today}_{slug}.md"
    n = 2
    while path.exists():
        path = folder / f"{today}_{slug}_{n}.md"
        n += 1
    path.write_text(f"---\ntitle: {title}\nfrom: {sender}\ndate: {today}\n"
                    f"priority: {priority}\n---\n\n{body.rstrip()}\n")
    return path


def main(argv=None):
    """What this session's binds say about the project, for a person checking."""
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--project", default=str(PROJECT),
                    help="the project this session is bound to")
    project = pathlib.Path(ap.parse_args(argv).project)
    doc = registry(project)
    if not doc:
        print(f"{project} declares no agents: {config('agent_registry.yaml', project)} "
              f"could not be read")
        return 1
    print(f"project short name: {doc.get('short')}")
    print(f"contract version:   {contract_version(project) or 'unreadable'}")
    print(f"audit rounds:       {'held until the work is final' if audits_held(project) else 'open'}")
    for name in sorted(agents(project)):
        print(f"  {name:24} job name {job_name(name, project)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
