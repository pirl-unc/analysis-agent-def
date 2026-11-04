#!/usr/bin/env python3
"""Which audits a project has stale, unrun, or never-run results for.

Read from the audit view. Two failures this prevents, each seen once:

* **Reading the subject rows alone** dispatched too few audits twice on 2026-10-07:
  the statistics and figure columns show '-' for a subject they do not evaluate,
  while the claim rows carried STALE in those columns. A claim's row is the one that
  spans every audit, so the set to dispatch is read from both kinds of row.
* **Reading only for staleness** called a project with no audit at all "every audit
  is current" (2026-10-08, Hess_DH82_Neoantigen_2026: 34 claims, 0 audited). A
  result that does not exist cannot be stale. A row every audit shows null for has
  never been audited, which is reported separately from a stale one.

Null in one column of a row that other audits have evaluated means the audit does
not apply there, so only a row null in every column counts as never audited. Which
audits would evaluate such a row cannot be read from a view holding no results at
all; then every audit is named, erring towards auditing.

    python3 tools/stale_audits.py                      # every mounted project
    python3 tools/stale_audits.py --project Brudno_InVivoCART_2026
    python3 tools/stale_audits.py --names              # just the agent names, to loop over

Exit status 1 when there is audit work, stale or never run, 0 when there is none, 2
when no view could be read. A status of 1 is the normal case after a change; it is
not an error.
"""
import argparse
import pathlib
import subprocess
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from project_paths import contract_dir  # noqa: E402,F401  (callers use stale_audits.contract_dir)
from project_files import project_file  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
# The view's column names, and the agent each one is dispatched to.
AGENT = {"rationale": "rationale", "reproduci": "reproducibility", "transform":
         "transformation_fidelity", "statistic": "statistics", "figure": "figure_fidelity"}
NEEDS = ("STALE", "NOT_RUN")


def uncommitted(mount):
    """How many tracked files differ from HEAD in this project, or None if unreadable.

    An audit reads the project at a commit: the Reproducibility Audit resets a clone to
    production's HEAD, and every result records the commit it judged. Dispatching while
    the work sits uncommitted audits the previous state and reports nothing about the
    change. That happened three times, on 2026-10-02 (twice) and 2026-10-03, each time
    reported by the auditor rather than noticed here.
    """
    try:
        out = subprocess.run(["git", "-C", str(mount), "status", "--porcelain"],
                             capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        return None
    return [line.strip() for line in out.stdout.splitlines() if line.strip()]


def view_rows(mount, contract_path):
    """The audit view's YAML: its claims and subjects, or None when it cannot run.

    The project's own directory is what is passed, not a path inside it: the view
    resolves where the project keeps its workspace and each audit's results from the
    project itself (the contract's tools/paths.py), so a project with one folder per
    agent and one with a single workspace are both read by the same call.
    """
    if contract_path is None:
        return None
    tool = pathlib.Path(contract_path) / "tools" / "audit_view.py"
    if not tool.exists():
        return None
    try:
        out = subprocess.run([sys.executable, str(tool), str(mount), "--yaml"],
                             capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        return None
    return yaml.safe_load(out.stdout) or {}


def closed_subjects(mount, contract_path):
    """Subjects whose only outstanding finding the auditor's own rules close.

    The view's text output ends with a `closed:` line naming those findings; its YAML
    does not carry them. A subject named there shows NOT_RUN only because of the
    `audit_view.py` defect held against the freeze (D-127), so it is not work to
    dispatch. Anything this cannot read stays reported, which errs towards auditing.
    """
    tool = pathlib.Path(contract_path) / "tools" / "audit_view.py"
    try:
        out = subprocess.run([sys.executable, str(tool), str(mount)],
                             capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    for line in out.stdout.splitlines():
        if line.startswith("closed:"):
            return line
    return ""


def stale(view, closed_line=""):
    """({agent: [what is stale]}, {agent: [what the auditor's rules close]})."""
    out, closed = {}, {}
    for kind, key in (("claims", "claim_id"), ("subjects", "subject")):
        for row in view.get(kind) or []:
            name = str(row.get(key, "?"))
            for col, status in (row.get("audits") or {}).items():
                if str(status).upper() not in NEEDS:
                    continue
                agent = AGENT.get(col[:9], col)
                where = out
                if str(status).upper() == "NOT_RUN" and name and name in closed_line:
                    where = closed
                where.setdefault(agent, []).append(f"{name} ({status})")
    return out, closed


NONE = (None, "", "-")


def unaudited(view):
    """({agent: [rows no audit has evaluated]}, whether applicability could be read).

    A row whose every audit column is null has never been audited; a null column on a
    row other audits have evaluated means that audit does not apply there. The audits
    to dispatch are those that have produced a result somewhere on the same kind of
    row. When no row of that kind has any result, applicability is unreadable and
    every audit is named, which errs towards auditing.
    """
    out, known = {}, True
    for kind, key in (("claims", "claim_id"), ("subjects", "subject")):
        rows = view.get(kind) or []
        evaluated = {col for row in rows for col, status in (row.get("audits") or {}).items()
                     if status not in NONE}
        never = [str(row.get(key, "?")) for row in rows
                 if (row.get("audits") or {})
                 and all(status in NONE for status in (row.get("audits") or {}).values())]
        if not never:
            continue
        columns = evaluated or set(AGENT)
        if not evaluated:
            known = False
        for col in columns:
            agent = AGENT.get(col[:9], col)
            out.setdefault(agent, []).extend(f"{name} (never audited)" for name in never)
    return out, known


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--projects", default=str(ROOT / "docs" / "projects.yaml"))
    ap.add_argument("--project", help="one project by name")
    ap.add_argument("--names", action="store_true",
                    help="print only the agent names, one per line")
    ap.add_argument("--resources", default="/managed/agent_resources")
    args = ap.parse_args()

    doc = yaml.safe_load(pathlib.Path(args.projects).read_text()) or {}
    read, any_stale, held = 0, False, 0
    for project in doc.get("projects") or []:
        if args.project and project["name"] != args.project:
            continue
        # The user may hold a project's audit round until the work it reads is
        # final. Listing its rows then reads as work owed today, which is how
        # the same round came to be offered to him twice in one evening (D-275).
        if str(project.get("audits", "")).strip() == "when_final":
            held += 1
            if not args.names:
                print(f"{project['name']}: audits are held until the analysis is "
                      "final, by the user's decision of 2026-10-17 (D-275); its "
                      "rows are not listed and nothing is to be dispatched")
            continue
        lock = project_file(project["mount"], "contract.lock.yaml")
        if not lock.exists():
            if not args.names:
                print(f"{project['name']}: not mounted here")
            continue
        cdir = contract_dir(yaml.safe_load(lock.read_text()) or {}, args.resources)
        view = view_rows(project["mount"], cdir)
        if view is None:
            if not args.names:
                print(f"{project['name']}: the audit view would not run")
            continue
        read += 1
        s, closed = stale(view, closed_subjects(project["mount"], cdir))
        never, known = unaudited(view)
        any_stale = any_stale or bool(s) or bool(never)
        dirty = uncommitted(project["mount"])
        if args.names:
            if dirty:
                continue
            for agent in sorted(set(s) | set(never)):
                print(agent)
            continue
        if not s and not never:
            print(f"{project['name']}: every audit is current")
        else:
            counts = []
            if s:
                counts.append(f"{len(s)} with stale or unrun rows")
            if never:
                counts.append(f"{len(never)} with rows no audit has evaluated")
            print(f"{project['name']}: {len(set(s) | set(never))} audit(s) to dispatch, "
                  + " and ".join(counts))
            for agent, items in sorted(s.items()):
                shown = ", ".join(items[:8]) + (f", and {len(items) - 8} more"
                                                if len(items) > 8 else "")
                print(f"  - {agent}: {len(items)} row(s): {shown}")
            for agent, items in sorted(never.items()):
                shown = ", ".join(items[:4]) + (f", and {len(items) - 4} more"
                                                if len(items) > 4 else "")
                print(f"  - {agent}: {len(items)} row(s) never audited: {shown}")
            if never and not known:
                print("  (no audit has run in this project, so which audits evaluate "
                      "which rows cannot be read from the view; every audit is named)")
        if dirty and (s or never):
            shown = "; ".join(dirty[:3]) + (f"; and {len(dirty) - 3} more"
                                            if len(dirty) > 3 else "")
            print(f"  NOT DISPATCHABLE: {len(dirty)} uncommitted change(s) in "
                  f"{project['mount']} ({shown}). An audit reads the project at a "
                  f"commit, so commit the work first (D-168).")
        elif dirty is None:
            print("  (this project's Git state could not be read; commit before "
                  "dispatching)")
        for agent, items in sorted(closed.items()):
            print(f"  ({agent}: {len(items)} row(s) the auditor's own rules close, shown "
                  f"NOT_RUN by the audit_view.py defect held under D-127: "
                  f"{', '.join(items)})")
    if not read:
        # A held project is answered, not unreadable: saying nothing could be
        # read would send the reader looking for a fault (D-275).
        if held:
            return 0
        print("no audit view could be read")
        return 2
    return 1 if any_stale else 0


if __name__ == "__main__":
    sys.exit(main())
