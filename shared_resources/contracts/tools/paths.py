#!/usr/bin/env python3
"""Where a project keeps each thing, in either project shape.

A project has one of two shapes, and every tool here reads both.

* **One workspace.** Everything is under `project/workspace/`: the analysis agent's
  `scripts/`, `artifacts/`, `figures/`, `claims/`, `docs/` and `references/`, each
  evaluator's results under `workspace/audit/<subtree>/`, and the review's under
  `workspace/scientific_context/`.
* **One folder per agent.** Every agent has a folder of its own in the project, and
  everything an agent produces is in its `output/`. The analysis agent's workspace is
  `project/analysis/output/`, holding exactly what it held before, the project
  documents included; each evaluator's results are `project/<agent>/output/`, and the
  review's are `project/science_context/output/`.

So the paths inside the analysis agent's workspace are the same in both shapes, and
what moves is where the evaluators and the review write. A tool resolves through this
module rather than naming a path, and an auditor's own code asks here where to write,
so neither has to know which shape the project it was pointed at has.

    python3 tools/paths.py <project or workspace>      # print what resolved

Resolution takes the first of these that holds: a directory `analysis/output` under the
path (one folder per agent, the path is the project), a directory `workspace` under it
(one workspace, the path is the project), a path named `output` whose grandparent holds
the lock or whose own folder holds `scripts/` (one folder per agent, the path is the
workspace), a path named `workspace` (one workspace, the path is the workspace), and
otherwise the path is read as a project of the older shape, which is what every tool
did before this module existed.
"""

from pathlib import Path

PER_AGENT = "one-folder-per-agent"
ONE_WORKSPACE = "single-workspace"

ANALYSIS_AGENT = "analysis"
REVIEW_AGENT = "science_context"

# The audit subtree names are the contract's and do not change with the shape; in a
# project with one folder per agent each one is written by the agent named here, in
# that agent's own `output/`.
SUBTREE_AGENT = {
    "rationale": "rationale",
    "reproducibility": "reproducibility",
    "transforms": "transformation_fidelity",
    "statistics": "statistics",
    "figures": "figure_fidelity",
}


# A folder inside one workspace that one agent owns, and the agent that owns it. In a
# project with one folder per agent each one is that agent's `output/`.
OWNED_AGENT = {
    "presentations": "presenter",
    "schedule": "project_manager",
    "pipeline": "raft",
}


def resolve(path):
    """(shape, project root, the analysis agent's workspace) for a project or workspace."""
    p = Path(path)
    if (p / ANALYSIS_AGENT / "output").is_dir():
        return PER_AGENT, p, p / ANALYSIS_AGENT / "output"
    if (p / "workspace").is_dir():
        return ONE_WORKSPACE, p, p / "workspace"
    if p.name == "output" and (
            (p.parent.parent / "contract.lock.yaml").exists()
            or (p.parent.parent / "meta_data" / "contract.lock.yaml").exists()
            or (p / "scripts").is_dir()):
        return PER_AGENT, p.parent.parent, p
    if p.name == "workspace":
        return ONE_WORKSPACE, p.parent, p
    return ONE_WORKSPACE, p, p / "workspace"


def shape(path):
    return resolve(path)[0]


def root(path):
    return resolve(path)[1]


def workspace(path):
    """The folder holding scripts/, artifacts/, figures/, claims/, docs/, references/."""
    return resolve(path)[2]


def audit_dir(path, subtree):
    """Where the named audit subtree's results live."""
    kind, project, ws = resolve(path)
    if kind == PER_AGENT:
        return project / SUBTREE_AGENT.get(subtree, subtree) / "output"
    return ws / "audit" / subtree


def audit_dirs(path):
    """{subtree: directory} for every audit subtree the contract names."""
    return {s: audit_dir(path, s) for s in SUBTREE_AGENT}


def owned_dir(path, name):
    """Where the folder one agent owns lives: `presentations`, `schedule` or `pipeline`."""
    kind, project, ws = resolve(path)
    if kind == PER_AGENT and name in OWNED_AGENT:
        return project / OWNED_AGENT[name] / "output"
    return ws / name


def audit_record_dirs(path):
    """[(subtree, directory)] to read audit results from, in the order they are named.

    In a project with one workspace this is every directory under `workspace/audit/`,
    named by itself, so a subtree the contract does not name is still read rather than
    passed over in silence. In a project with one folder per agent it is the five the
    contract names, in the agent folder that writes each one.
    """
    kind, project, ws = resolve(path)
    if kind == PER_AGENT:
        return [(s, project / a / "output") for s, a in sorted(SUBTREE_AGENT.items())]
    audit = ws / "audit"
    found = sorted(d for d in audit.glob("*") if d.is_dir()) if audit.is_dir() else []
    named = [(d.name, d) for d in found]
    for subtree in sorted(SUBTREE_AGENT):
        if not any(n == subtree for n, _ in named):
            named.append((subtree, audit / subtree))
    return named


def review_dir(path):
    """Where the Scientific Context Review writes."""
    kind, project, ws = resolve(path)
    if kind == PER_AGENT:
        return project / REVIEW_AGENT / "output"
    return ws / "scientific_context"


def for_agent(path, subtree=None):
    """One answer for one agent: where it reads and where it writes, in this project.

    `{"shape", "project", "workspace", "results", "review"}`, every path absolute.
    `subtree` is the audit subtree the caller writes (`rationale`, `reproducibility`,
    `transforms`, `statistics`, `figures`), or `review` for the Scientific Context
    Review, or None for a caller that writes nothing; `results` is that folder, and None
    where no subtree was named. This is the call an evaluator's own code makes, so that
    one line replaces every path it would otherwise build for itself:

        import sys; sys.path.insert(0, "/contract/tools")
        import paths
        where = paths.for_agent("/project", "rationale")
        results, workspace = where["results"], where["workspace"]
    """
    kind, project, ws = resolve(path)
    if subtree in (None, ""):
        results = None
    elif subtree == "review" or subtree == REVIEW_AGENT:
        results = review_dir(path)
    else:
        results = audit_dir(path, subtree)
    return {"shape": kind, "project": project, "workspace": ws,
            "results": results, "review": review_dir(path)}


def main(argv=None):
    import sys
    args = list(sys.argv[1:] if argv is None else argv)
    subtree, as_yaml = None, False
    rest = []
    while args:
        a = args.pop(0)
        if a == "--agent":
            subtree = args.pop(0) if args else None
        elif a in ("--yaml", "--json"):
            as_yaml = True
        else:
            rest.append(a)
    if len(rest) != 1 or (subtree is None and "--agent" in (sys.argv if argv is None else argv)):
        print(__doc__.strip().splitlines()[0], file=sys.stderr)
        print("usage: paths.py <project or workspace> [--agent <subtree>] [--yaml]",
              file=sys.stderr)
        return 64
    if as_yaml:
        import json
        where = for_agent(rest[0], subtree)
        print(json.dumps({k: (str(v) if v is not None else None)
                          for k, v in where.items()}, indent=2, sort_keys=True))
        return 0
    args = rest
    kind, project, ws = resolve(args[0])
    print(f"shape:     {kind}")
    print(f"project:   {project}")
    print(f"workspace: {ws}")
    for subtree, d in sorted(audit_dirs(args[0]).items()):
        print(f"audit {subtree:16} {d}")
    print(f"review:    {review_dir(args[0])}")
    for name in sorted(OWNED_AGENT):
        print(f"{name + ':':11}{' ' * max(1, 11 - len(name))}{owned_dir(args[0], name)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
