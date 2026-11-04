#!/usr/bin/env python3
"""Dispatch the audits this project needs, each with the inbox item that tells it what to do.

A session request carries no work. The unattended prompt says to do the pending inbox
items and not to start other work, so an audit session whose inbox is empty reads it,
reports that there was nothing to do, and stops. That happened on 2026-10-10: five audit
sessions were submitted after the stale-audit list named them, with no items written, and
all five ended in under three minutes having audited nothing, leaving every row stale. The
figure auditor's report diagnosed it exactly. Writing the item and submitting the session
are one action, so they belong in one command.

    python3 /agent_lib/tools/dispatch_audits.py \\
        --title "Re-evaluate F17 after the findings were answered" --body-file changed.md
    python3 /agent_lib/tools/dispatch_audits.py --title T --body-file F --dry-run
    python3 /agent_lib/tools/dispatch_audits.py --title T --body-file F \\
        --agents rationale,figure_fidelity          # a subset of what is stale

What changed since the last round is this manager's to write, and goes in `--body-file`.
What is stale is read from the audit view through the stale-audit list beside this file,
never chosen by eye, and each agent's item carries its own rows above that shared text.

Where each auditor's item goes, and the name its session is submitted under, come from
the project's own `agent_registry.yaml`: the item goes into that auditor's folder inside
the project, and the session is submitted as `<project short>-<agent short>`, a name that
reaches this project and no other, so no project key is passed. An agent the registry
does not declare, or whose inbox this session does not bind, is reported and not
dispatched, because a manager may commission only the agents its registry gives it a
channel to.

The project must be committed first: an audit reads it at a commit, so dispatching while
the work sits uncommitted audits the previous state.
"""
import argparse
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import manager_paths as mp  # noqa: E402
import stale_audits  # noqa: E402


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


def submit(agent, time_limit, after=None):
    """Ask the job system for one unattended session of this agent; its request id.

    `after` are requests this one waits for, so a round is chained behind a session
    the same agent is already running rather than refused for being a second session
    of it."""
    argv = [sys.executable, mp.SESSION, agent, "--time", time_limit]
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
    ap.add_argument("--project", default=str(mp.PROJECT),
                    help="the project this session is bound to")
    ap.add_argument("--contract", default=str(mp.CONTRACT),
                    help="the contract this project's lock pins, as this session binds it")
    ap.add_argument("--title", required=True, help="the inbox item's title, shared by every agent")
    ap.add_argument("--body-file", required=True,
                    help="what changed since the last round, in Markdown; each agent's rows are added above it")
    ap.add_argument("--agents", help="comma-separated subset of the agents the stale-audit list names")
    ap.add_argument("--time", default="8:00:00")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--after", metavar="REQUEST", nargs="+", default=None,
                    help="requests each session waits for, as <agent>/<request id>. "
                         "The token AGENT stands for the agent being dispatched, and "
                         "the token LATEST for that agent's newest session, so "
                         "--after LATEST chains this round behind the one that agent "
                         "is already running")
    ap.add_argument("--spool", default=mp.SPOOL)
    ap.add_argument("--force", action="store_true",
                    help="dispatch the agents --agents names even when the view has "
                         "nothing stale for them; for a round whose last results were "
                         "NOT_RUN because the auditor could not reach its inputs, "
                         "which the view cannot tell from a pass. Needs --agents.")
    a = ap.parse_args()

    project = pathlib.Path(a.project)
    if not project.is_dir():
        sys.exit(f"{project} is not a directory, so there is no project to dispatch for")
    if mp.audits_held(project):
        sys.exit("this project's audit rounds are held until the analysis is final, by "
                 "the user's decision recorded in its own registry; nothing dispatched")

    dirty = mp.uncommitted(project)
    if dirty is None:
        sys.exit(f"the Git state of {project} could not be read; commit before dispatching")
    if dirty:
        sys.exit(f"{len(dirty)} uncommitted change(s) in {project}; an audit reads the "
                 f"project at a commit, so commit the work first")

    rows = rows_by_agent(project, a.contract)
    if rows is None:
        sys.exit("the audit view would not run, so what is stale could not be read")
    if a.force and not a.agents:
        sys.exit("--force needs --agents: name the audits to run, since the view "
                 "names none")
    if not rows and not a.force:
        print("every audit is current; nothing dispatched")
        return

    wanted = [s.strip() for s in a.agents.split(",")] if a.agents else sorted(rows)
    if a.force:
        for w in wanted:
            rows.setdefault(w, [])
    unknown = [w for w in wanted if w not in rows]
    if unknown:
        sys.exit(f"nothing stale for: {', '.join(unknown)} (stale: {', '.join(sorted(rows))})")

    shared = pathlib.Path(a.body_file).read_text()
    for agent in wanted:
        folder = mp.inbox_dir(agent, project)
        job_agent = mp.job_name(agent, project)
        if folder is None or not folder.is_dir() or job_agent is None:
            print(f"{agent}: this project's registry gives this session no inbox and no "
                  f"job name for it, so it was not dispatched")
            continue
        body = body_for(rows[agent], shared)
        waits = resolve_after(a.after, job_agent, a.spool)
        if a.dry_run:
            print(f"{agent}: would write an item of {len(body)} chars for "
                  f"{len(rows[agent])} row(s) into {folder} and submit a session of "
                  f"{job_agent}" + (f" after {', '.join(waits)}" if waits else ""))
            continue
        item = mp.write_item(agent, a.title, body, "before-other-work", project)
        if item is None or not item.is_file():
            print(f"{agent}: the item did not land, so no session was submitted")
            continue
        job, err = submit(job_agent, a.time, waits)
        print(f"{agent}: {len(rows[agent])} row(s), session {job} of {job_agent}" if job
              else f"{agent}: the item is written but the session was refused: {err}")


if __name__ == "__main__":
    main()
