#!/usr/bin/env python3
"""Self-test: this auditor's tools find their folders from the project path.

  python3 /workspace/tools/test_project_paths.py

A project keeps its analysis and this auditor's results in one of two shapes:
single-workspace (`<project>/workspace`, results in `workspace/audit/transforms`)
or one-folder-per-agent (the analysis in `analysis/output`, results in
`transformation_fidelity/output`). The pinned contract's `tools/paths.py`, from
0.1.61, says which with `paths.for_agent(project, "transforms")`; an older
contract has no such file, and its own layout is single-workspace.

In the shape of the contract's tests/test_paths.py, this builds one tiny project
of each shape in a temporary directory, each with a contract directory beside it
(a stand-in resolver for the one that has it, none for the other), points the
tools at that contract through AUDIT_CONTRACT, and checks that:

  - project_paths.resolve() answers with the resolver's folders, takes the
    single-workspace fallback when the contract has no resolver, and raises
    when the resolver is there but its answer cannot be read;
  - check_lineage.py finds the subjects under the resolved workspace and reads
    each one's result from the resolved results folder;
  - install_lib.py installs lib/ into <results>/lib;
  - validate_result.py validates <results>/*/audit.yaml and writes
    <results>/index.md.

Exit status is non-zero when any expectation fails.
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

failures = 0


def expect(label, ok):
    global failures
    print(("ok   " if ok else "FAIL ") + label)
    failures += not ok


def run(tool, *args, contract):
    env = dict(os.environ, AUDIT_CONTRACT=str(contract))
    return subprocess.run([sys.executable, str(TOOLS / tool), *map(str, args)],
                          capture_output=True, text=True, env=env)


STAND_IN = '''\
from pathlib import Path

def for_agent(project, agent):
    p = Path(project).resolve()
    folders = {"transforms": "transformation_fidelity"}
    return {"project": str(p),
            "results": str(p / folders[agent] / "output"),
            "review": str(p / "science_context" / "output"),
            "shape": "one-folder-per-agent",
            "workspace": str(p / "analysis" / "output")}
'''

# The audit view as far as these cases need it: A01 reads as the contract's view would
# have it, and a marker file stands for a part of the subject changing with the output
# bytes untouched, which is the case a comparison of checksums cannot see.
VIEW_STAND_IN = '''\
from pathlib import Path

def load_results(ws):
    stale = (Path(ws) / "artifacts" / "A01_x" / "IDENTITY_CHANGED").exists()
    return {"transformation": {"A01": "STALE" if stale else "PASS"}}
'''

BROKEN = {
    "a resolver that raises": "def for_agent(project, agent):\n    raise KeyError(agent)\n",
    "an answer without results": "def for_agent(project, agent):\n    return {'workspace': '/x', 'shape': 's'}\n",
    "a relative results path": ("def for_agent(project, agent):\n"
                                "    return {'project': '/p', 'results': 'out', 'review': '/r',"
                                " 'shape': 's', 'workspace': '/w'}\n"),
    "a resolver without for_agent": "x = 1\n",
}


def make_project(root, workspace, results):
    """A project with one artifact A01 under <workspace>/artifacts and a current
    result for it under <results>/A01/audit.yaml."""
    root.mkdir(parents=True)
    (root / "contract.lock.yaml").write_text(yaml.safe_dump(
        {"contract": {"version": "test", "commit": "0", "path": "/nowhere"}}))
    sub = workspace / "artifacts" / "A01_x"
    sub.mkdir(parents=True)
    (sub / "data.rds").write_bytes(b"x")
    sha = "2d711642b726b04401627ca9fbac32f5c8530fb1903cc4db02258717921a4881"
    (sub / "manifest.yaml").write_text(yaml.safe_dump({
        "artifact_id": "A01", "created_at": "2026-09-01T00:00:00+00:00",
        "output": {"path": "data.rds", "sha256": sha},
        "operation": {"steps": [{"kind": "filter"}]}}))
    (results / "A01").mkdir(parents=True)
    (results / "A01" / "audit.yaml").write_text(yaml.safe_dump({
        "audit_id": "T-A01-x", "audit_type": "transformation",
        "evaluated_at": "2026-09-20T00:00:00+00:00",
        "evaluator": {"name": "t", "commit": "0"},
        "contract": {"version": "v0.1.40", "commit": "0"},
        "subjects": [{"id": "A01", "sha256": sha}], "status": "PASS",
        "checks": [{"check_id": f"T-A01-{e}", "status": "PASS", "description": "d",
                    "method": "inspection"} for e in ("inputs", "code")]}))


def check_tools(shape, project, contract, workspace, results):
    lineage = run("check_lineage.py", project, contract=contract)
    expect(f"{shape}: check_lineage finds A01 under {workspace.relative_to(project)}",
           lineage.returncode == 0 and "A01    output" in lineage.stdout)
    expect(f"{shape}: check_lineage reads A01's result from {results.relative_to(project)}",
           "A01    result        current  T-A01-x" in lineage.stdout)
    marker = workspace / "artifacts" / "A01_x" / "IDENTITY_CHANGED"
    marker.write_text("")
    stale = run("check_lineage.py", project, contract=contract)
    expect(f"{shape}: check_lineage marks what the audit view calls STALE with the output unchanged",
           "A01    result   *    stale: the contract's audit view shows STALE" in stale.stdout
           and "1 subject(s) marked *" in stale.stdout)
    marker.rename(project.parent / f"{shape}_marker")
    install = run("install_lib.py", project, "--allow-dirty", contract=contract)
    expect(f"{shape}: install_lib installs lib/ into {results.relative_to(project)}/lib",
           install.returncode == 0 and (results / "lib" / "INSTALL.yaml").is_file()
           and (results / "lib" / "audit_helpers.R").is_file())
    schema = project.parent / "schema.yaml"
    schema.write_text("{}\n")
    valid = run("validate_result.py", project, "--schema", schema, contract=contract)
    expect(f"{shape}: validate_result validates and indexes {results.relative_to(project)}",
           valid.returncode == 0 and "1 valid result(s), 0 invalid" in valid.stdout
           and "| A01 | PASS |" in (results / "index.md").read_text()
           if (results / "index.md").is_file() else False)


def main():
    tmp = Path(tempfile.mkdtemp(prefix="paths"))

    # Single-workspace under a contract without tools/paths.py: the fallback.
    old = tmp / "contract_old"
    (old / "tools").mkdir(parents=True)
    (old / "tools" / "audit_view.py").write_text(VIEW_STAND_IN)
    single = tmp / "single" / "project"
    make_project(single, single / "workspace", single / "workspace" / "audit" / "transforms")

    # One folder per agent under a contract with the resolver.
    new = tmp / "contract_new"
    (new / "tools").mkdir(parents=True)
    (new / "tools" / "paths.py").write_text(STAND_IN)
    (new / "tools" / "audit_view.py").write_text(VIEW_STAND_IN)
    copy = tmp / "copy" / "project"
    make_project(copy, copy / "analysis" / "output", copy / "transformation_fidelity" / "output")

    try:
        import project_paths
    except ImportError as e:
        expect(f"tools/project_paths.py imports ({e})", False)
        project_paths = None

    if project_paths:
        w = project_paths.resolve(single, contract=old)
        expect("resolve: no resolver in the contract gives single-workspace, workspace/audit/transforms",
               w["shape"] == "single-workspace" and w["workspace"] == str(single / "workspace")
               and w["results"] == str(single / "workspace" / "audit" / "transforms"))
        w = project_paths.resolve(copy, contract=new)
        expect("resolve: the resolver's one-folder-per-agent answer is taken as given",
               w["shape"] == "one-folder-per-agent"
               and w["results"] == str(copy.resolve() / "transformation_fidelity" / "output")
               and w["workspace"] == str(copy.resolve() / "analysis" / "output"))
        # Catches a resolver answer typed pathlib.Path (contract 0.1.61) refused as not a path.
        typed = tmp / "contract_pathlib"
        (typed / "tools").mkdir(parents=True)
        (typed / "tools" / "paths.py").write_text(STAND_IN.replace("str(p", "(p"))
        try:
            w = project_paths.resolve(copy, contract=typed)
            ok = w["results"] == str(copy.resolve() / "transformation_fidelity" / "output")
        except project_paths.ResolverError:
            ok = False
        expect("resolve: a resolver answering pathlib.Path values is read as their strings", ok)
        for i, (label, text) in enumerate(BROKEN.items()):
            bad = tmp / f"contract_bad{i}"
            (bad / "tools").mkdir(parents=True)
            (bad / "tools" / "paths.py").write_text(text)
            try:
                project_paths.resolve(single, contract=bad)
                raised = False
            except project_paths.ResolverError:
                raised = True
            expect(f"resolve: {label} raises rather than fall back", raised)

    check_tools("single-workspace", single, old, single / "workspace",
                single / "workspace" / "audit" / "transforms")
    check_tools("one-folder-per-agent", copy, new, copy / "analysis" / "output",
                copy / "transformation_fidelity" / "output")

    print(f"\n{failures} expectation(s) failed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
