#!/usr/bin/env python3
"""Dispatch the audits a project needs, each with the inbox item that tells it what to do.

A session request carries no work. The unattended prompt says to do the pending inbox
items and not to start other work, so an audit session whose inbox is empty reads it,
reports that there was nothing to do, and stops. That happened on 2026-10-10: five audit
sessions were submitted after `stale_audits.py` named them, with no items written, and all
five ended in under three minutes having audited nothing, leaving every row stale. The
figure auditor's report diagnosed it exactly. Writing the item and submitting the session
are one action, so they belong in one command (D-199).

    python3 tools/dispatch_audits.py Brudno_InVivoCART_2026 \\
        --title "Re-evaluate F17 after the findings were answered" --body-file changed.md
    python3 tools/dispatch_audits.py Brudno_InVivoCART_2026 --title T --body-file F --dry-run
    python3 tools/dispatch_audits.py Brudno_InVivoCART_2026 --title T --body-file F \\
        --agents rationale,figure_fidelity          # a subset of what is stale

What changed since the last round is the Meta-Agent's to write, and goes in `--body-file`.
What is stale is read from the audit view through `stale_audits.py`, never chosen by eye
(META-M15), and each agent's item carries its own rows above that shared text.

Where each auditor's item goes, and the name its session is submitted under, come from
the project itself. A project in the one-folder-per-agent tree declares its agents in
`agent_registry.yaml`: the item goes into that auditor's folder inside the project, and
the session is submitted as `<project short>-<agent short>`, a name that reaches this
project and no other, so no project key is passed. A project with one workspace has one
auditor setup under `--setups` serving every project, and there the round is pointed at
this project by key (`--project project:<name>`, job system 0.2.16, D-228): the key is
read from the running release's `site.yaml` and passed only where the auditor's default
project differs, so a round dispatched for Hess cannot quietly audit Brudno again.

The project must be committed first: an audit reads it at a commit, so dispatching while
the work sits uncommitted audits the previous state (D-168).
"""
import argparse
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from comms import inbox_dir

import yaml

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import agent_registry  # noqa: E402
import inbox  # noqa: E402
import stale_audits  # noqa: E402
from project_files import project_file  # noqa: E402

ROOT = HERE.parent
SETUPS = "/managed/auditing_agents"      # the older shape's one setup per auditor
# Which of the two routes an auditor is reached by, as channel() reports it.
IN_PROJECT = "in-project"      # its folder inside the project, named by the registry
OWN_SETUP = "its own setup"    # one setup serving every project, pointed by key
SESSION = "/managed/agent_resources/jobs/tools/session.py"
SPOOL = "/managed/agent_resources/jobs/spool"
RESOURCES = "/managed/agent_resources"


def rows_by_agent(mount, contract_path):
    """{agent: [row, ...]} for every agent with a stale or never-audited row."""
    view = stale_audits.view_rows(mount, contract_path)
    if view is None:
        return None
    stale = stale_audits.stale(view)[0]
    never = stale_audits.unaudited(view)[0]
    out = {}
    for src in (stale, never):
        for agent, items in src.items():
            out.setdefault(agent, []).extend(items)
    return out


def body_for(rows, shared):
    """The item an auditor reads: its own rows first, then what changed.

    With no rows the audit view had nothing to name, which is not the same as
    nothing to do: a result whose checks are NOT_RUN for cause `unmeasurable`
    rolls up as PASS, so a project whose inputs an auditor could not reach reads
    as current. --force dispatches those rounds, and the body says which rows to
    revisit."""
    if not rows:
        return (f"## The rows to evaluate\n\nThe audit view names none, because a "
                f"result that could not be measured still reads as current. The "
                f"rows to revisit are below.\n\n{shared.strip()}\n")
    listed = "\n".join(f"- {r}" for r in rows)
    return f"## The rows to evaluate\n\n{listed}\n\n{shared.strip()}\n"


def own_project(agent, resources):
    """The project an auditor audits by default, from the running release's site.yaml, or
    None when it cannot be read (then no key is passed and the session runs as it always
    did)."""
    site = pathlib.Path(resources, "jobs", "versions", "current", "site.yaml")
    try:
        doc = yaml.safe_load(site.read_text()) or {}
    except OSError:
        return None
    return ((doc.get("agents") or {}).get(agent) or {}).get("project")


def channel(mount, agent, setups):
    """(the auditor's workspace, the job-system name, the project key) for this round.

    Two routes, because a project has one of two shapes. In a project with one folder
    per agent the auditor's folder is inside the project, the job system knows that
    agent by the project's and the agent's short names (`brudno-rationale`), and no
    project key is passed: the name resolves to this project and no other. In a project
    with one workspace the auditor has a single setup under `--setups` serving every
    project, so the round is pointed at this one by key (D-228). The workspace is None
    when neither route finds an inbox to write into.
    """
    inside = agent_registry.folder(mount, agent)
    if inside is not None and inbox_dir(inside).is_dir():
        return inside, agent_registry.job_name(mount, agent), IN_PROJECT
    ws = pathlib.Path(setups) / agent
    if not inbox_dir(ws).is_dir():
        return None, None, None
    return ws, agent, OWN_SETUP


def submit(agent, time_limit, project_key=None, after=None):
    """Ask the job system for one unattended session of this agent; its request id. The
    key names the project when it is not the one the auditor audits by default. `after`
    are requests this one waits for, so a second project's round is chained behind the
    first rather than refused for being the same agent (D-76)."""
    argv = [sys.executable, SESSION, agent, "--time", time_limit]
    if project_key:
        argv += ["--project", project_key]
    if after:
        argv += ["--after", *after]
    out = subprocess.run(argv, capture_output=True, text=True, timeout=300)
    if out.returncode != 0:
        return None, (out.stderr or out.stdout).strip()
    lines = [l.strip() for l in out.stdout.splitlines() if l.strip()]
    return (lines[-1] if lines else None), ""


def resolve_after(after, agent, spool):
    """The waits for one agent. AGENT is its name; LATEST is its newest request, which
    is how a second project's round is chained behind the one already queued."""
    if not after:
        return None
    out = []
    for token in after:
        if token == "LATEST":
            # The newest *session*, not the newest request: a session submits jobs of
            # its own, and waiting on one of those would let this round start while
            # the session that spawned it is still running, which the job system then
            # refuses for being a second session of the same agent (D-76).
            here = pathlib.Path(spool) / agent
            runs = sorted((d.name for d in here.iterdir()
                           if d.is_dir() and d.name.endswith("_session")),
                          reverse=True) if here.is_dir() else []
            if not runs:
                continue
            out.append(runs[0])
        else:
            out.append(token.replace("AGENT", agent))
    return out or None


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project")
    ap.add_argument("--title", required=True, help="the inbox item's title, shared by every agent")
    ap.add_argument("--body-file", required=True,
                    help="what changed since the last round, in Markdown; each agent's rows are added above it")
    ap.add_argument("--agents", help="comma-separated subset of the agents stale_audits names")
    ap.add_argument("--time", default="8:00:00")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--after", metavar="REQUEST", nargs="+", default=None,
                    help="requests each session waits for, as <agent>/<request id>. "
                         "The token AGENT stands for the agent being dispatched, and "
                         "the token LATEST for that agent's newest session, so "
                         "--after LATEST chains a second project's round behind the "
                         "round each auditor is already running (D-76)")
    ap.add_argument("--spool", default=SPOOL)
    ap.add_argument("--force", action="store_true",
                    help="dispatch the agents --agents names even when the view has "
                         "nothing stale for them; for a round whose last results were "
                         "NOT_RUN because the auditor could not reach its inputs, "
                         "which the view cannot tell from a pass. Needs --agents.")
    ap.add_argument("--setups", default=SETUPS)
    ap.add_argument("--projects", default=str(ROOT / "docs" / "projects.yaml"))
    ap.add_argument("--resources", default=RESOURCES)
    a = ap.parse_args()

    listed = yaml.safe_load(pathlib.Path(a.projects).read_text()) or {}
    entry = next((p for p in (listed.get("projects") or []) if p.get("name") == a.project), None)
    if entry is None:
        sys.exit(f"{a.project} is not in {a.projects}")
    mount = pathlib.Path(str(entry.get("mount") or ""))
    if not mount.is_dir():
        sys.exit(f"{a.project} is not mounted here ({mount})")

    dirty = stale_audits.uncommitted(mount)
    if dirty is None:
        sys.exit(f"the Git state of {mount} could not be read; commit before dispatching (D-168)")
    if dirty:
        sys.exit(f"{len(dirty)} uncommitted change(s) in {mount}; an audit reads the project "
                 f"at a commit, so commit the work first (D-168)")

    lock = yaml.safe_load(project_file(mount, "contract.lock.yaml").read_text()) or {}
    contract_path = stale_audits.contract_dir(lock, a.resources)
    rows = rows_by_agent(mount, contract_path)
    if rows is None:
        sys.exit("the audit view would not run, so what is stale could not be read")
    if a.force and not a.agents:
        sys.exit("--force needs --agents: name the audits to run, since the view "
                 "names none")
    if not rows and not a.force:
        print(f"{a.project}: every audit is current; nothing dispatched")
        return

    wanted = [s.strip() for s in a.agents.split(",")] if a.agents else sorted(rows)
    if a.force:
        for w in wanted:
            rows.setdefault(w, [])
    unknown = [w for w in wanted if w not in rows]
    if unknown:
        sys.exit(f"nothing stale for: {', '.join(unknown)} (stale: {', '.join(sorted(rows))})")

    shared = pathlib.Path(a.body_file).read_text()
    routes = {agent: channel(mount, agent, a.setups) for agent in wanted}
    keys = {}
    for agent in wanted:
        ws, job_agent, route = routes[agent]
        keys[agent] = None
        if ws is None or route != OWN_SETUP:
            continue
        base = own_project(job_agent, a.resources)
        keys[agent] = None if base in (None, a.project) else f"project:{a.project}"
        if base is None:
            print(f"{agent}: the running release's site.yaml could not be read, so this "
                  f"session runs against the project that entry names, not necessarily {a.project}")
    for agent in wanted:
        ws, job_agent, route = routes[agent]
        if ws is None:
            print(f"{agent}: no inbox in {mount}/{agent} and none under "
                  f"{a.setups}/{agent}; not dispatched")
            continue
        body = body_for(rows[agent], shared)
        if a.dry_run:
            waits = resolve_after(a.after, job_agent, a.spool) or []
            print(f"{agent}: would write an item of {len(body)} chars for "
                  f"{len(rows[agent])} row(s) into {inbox_dir(ws)} and submit a "
                  f"session of {job_agent}"
                  + (f" against {keys[agent]}" if keys[agent] else "")
                  + (f" after {', '.join(waits)}" if waits else ""))
            continue
        inbox.add(ws, a.title, body, "before-other-work")
        pending = sorted(inbox_dir(ws).glob("*.md"))
        if not pending:
            print(f"{agent}: the item did not land, so no session was submitted")
            continue
        after = resolve_after(a.after, job_agent, a.spool)
        job, err = submit(job_agent, a.time, keys[agent], after)
        where = f" against {keys[agent]}" if keys[agent] else ""
        print(f"{agent}: {len(rows[agent])} row(s), session {job} of {job_agent}{where}" if job
              else f"{agent}: item written, session of {job_agent} refused: {err}")


if __name__ == "__main__":
    main()
