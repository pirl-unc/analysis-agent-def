#!/usr/bin/env python3
"""Tests that this audit's library and tools read and write where the project's shape puts them.

    python3 tools/test_project_paths.py [--agent-lib DIR]

Builds a tiny project of each shape in a temporary directory, after the contract's
`tests/test_paths.py`: one with a single `workspace/` and a contract that has no
`tools/paths.py` (0.1.55 to 0.1.59), one with a single workspace and a stand-in resolver,
and one with a folder per agent (`analysis/output`, `statistics/output`) and a stand-in
resolver. For each it checks that `install_lib.py`, `list_subjects.py`, `validate_result.py`,
`Result`, `script_kit.Kit` and `statistics_checks.R` read the claims from the workspace and
write into the results folder the contract names, and nothing into a `workspace/audit` the
project does not keep. Then that a resolver which fails or answers without an absolute
`workspace` and `results` raises rather than falling back, and that the tools work from a
copy of lib/ and tools/ bound elsewhere (as at /agent_lib). `--agent-lib` names the folder
holding the lib/ and tools/ under test (default: this repository), so the test can be run
against an older commit's copy. Ends with the count of failed expectations.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--agent-lib", type=Path, default=Path(__file__).resolve().parents[1])
AGENT_LIB = ap.parse_args().agent_lib.resolve()
LIB, TOOLS = AGENT_LIB / "lib", AGENT_LIB / "tools"
sys.path.insert(0, str(LIB))
failed = 0

# A stand-in for the contract's tools/paths.py (0.1.61 on): it reads the project's shape
# from the folders it holds, as the real one does, and answers for one agent.
STAND_IN = '''
from pathlib import Path
def for_agent(project, agent):
    p = Path(project)
    if (p / "workspace").is_dir():
        ws = p / "workspace"
        return {"project": str(p), "shape": "single-workspace", "workspace": str(ws),
                "results": str(ws / "audit" / agent), "review": str(ws / "scientific_context")}
    return {"project": str(p), "shape": "one-folder-per-agent", "workspace": str(p / "analysis" / "output"),
            "results": str(p / agent / "output"), "review": str(p / "science_context" / "output")}
'''


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def attempt(fn, what):
    """An expectation whose code may raise: a raise is a failure, with its message."""
    try:
        expect(bool(fn()), what)
    except BaseException as e:  # noqa: BLE001  SystemExit from a tool counts too
        expect(False, f"{what}: {type(e).__name__}: {e}")


def contract(root, resolver):
    c = root / "contract"
    (c / "tools").mkdir(parents=True)
    if resolver is not None:
        (c / "tools" / "paths.py").write_text(resolver)
    return c


def project(root, ws_rel, results_rel):
    """A project with one stated descriptive claim (C001) citing one artifact (A01)."""
    p = root / "project"
    ws = p / ws_rel
    (p / "contract.lock.yaml").parent.mkdir(parents=True, exist_ok=True)
    (p / "contract.lock.yaml").write_text(yaml.safe_dump({"contract": {"version": "v0.1.55", "commit": "0" * 40}}))
    a = ws / "artifacts" / "A01_counts"; a.mkdir(parents=True)
    (a / "table.tsv").write_text("n\n7587\n")
    (a / "README.md").write_text("Cell counts after QC.\n")
    (a / "manifest.yaml").write_text(yaml.safe_dump({"artifact_id": "A01", "name": "counts",
                                                     "output": {"path": "table.tsv", "sha256": "1" * 64}}))
    (ws / "claims").mkdir()
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump({"claims": [
        {"claim_id": "C001", "status": "stated", "importance": "supporting", "kind": "descriptive",
         "statement": "7,587 cells pass QC", "evidence": [{"id": "A01", "role": "data"}]}]}))
    (p / results_rel).parent.mkdir(parents=True, exist_ok=True)
    return p, ws, p / results_rel


def run(*args, env):
    return subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, env=env)


def shape_tests(label, root, contract_dir, ws_rel, results_rel):
    p, ws, results = project(root, ws_rel, results_rel)
    env = dict(os.environ, CONTRACT_DIR=str(contract_dir))
    os.environ["CONTRACT_DIR"] = str(contract_dir)

    def resolved():
        from project_paths import for_project
        w = for_project(p)
        return Path(w["workspace"]) == ws.resolve() and Path(w["results"]) == results.resolve()
    attempt(resolved, f"{label}: project_paths.for_project names {ws_rel} and {results_rel}")

    r = run(TOOLS / "install_lib.py", p, env=env)
    expect(r.returncode == 0 and (results / "lib" / "statistics_result.py").exists()
           and (results / "lib" / "VERSION").exists(),
           f"{label}: install_lib.py copies lib/ into {results_rel}/lib {r.stderr.strip()[-200:]}")
    if results_rel != "workspace/audit/statistics":
        expect(not (p / "workspace").exists(), f"{label}: nothing written under a workspace/ the project does not keep")

    r = run(TOOLS / "list_subjects.py", p, env=env)
    expect(r.returncode == 0 and "C001" in r.stdout and "1 subject(s)" in r.stdout,
           f"{label}: list_subjects.py reads the claims from {ws_rel}/claims {r.stderr.strip()[-200:]}")

    # a verification script inside a subject imports the installed copy and writes its result there
    vdir = results / "C001" / "verification"; vdir.mkdir(parents=True, exist_ok=True)
    (vdir / "recompute.py").write_text(
        "import sys; from pathlib import Path\n"
        "sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lib'))\n"
        "import statistics_result as sr\n"
        "from script_kit import Kit\n"
        "k = Kit(__file__)\n"
        "k.cmp.agree('cells pass QC', 7587, 7587, digits=0, source='A01 table.tsv')\n"
        "k.numbers('7,587 cells pass QC', 'recounting A01')\n"
        "k.check('evidence', 'PASS', 'inspection', 'A01 is what it declares', 'reading', 'agrees')\n"
        "print(sr.__file__); print(k.steps[0]); print(k.res.write())\n")
    r = run(vdir / "recompute.py", env=env)
    out = r.stdout.splitlines()
    expect(r.returncode == 0 and out and Path(out[0]).resolve() == (results / "lib" / "statistics_result.py").resolve(),
           f"{label}: a subject's verification script imports the copy in {results_rel}/lib {r.stderr.strip()[-300:]}")
    expect(len(out) > 1 and out[1].startswith(f"python3 {results_rel}/C001/verification/recompute.py"),
           f"{label}: script_kit writes the script's own path ({out[1] if len(out) > 1 else 'none'})")
    audit = results / "C001" / "audit.yaml"
    doc = yaml.safe_load(audit.read_text()) if audit.exists() else {}
    expect(bool(doc) and doc["subjects"][0]["path"] == f"{ws_rel}/claims/claims.yaml",
           f"{label}: Result writes {results_rel}/C001/audit.yaml, its subject {ws_rel}/claims/claims.yaml")

    r = run(TOOLS / "validate_result.py", p, env=env)
    expect((results / "index.md").exists() and "C001" in (results / "index.md").read_text(),
           f"{label}: validate_result.py given the project writes {results_rel}/index.md {r.stdout.strip()[-200:]}")

    # statistics_checks.R: init_checks() finds the artifacts in the project's workspace
    if shutil.which("Rscript"):
        (vdir / "where.R").write_text(
            "source(file.path(dirname(sub('^--file=', '', grep('^--file=', commandArgs(FALSE), value = TRUE))),"
            " '..', '..', 'lib', 'statistics_checks.R'))\ninit_checks()\ncat(ARTIFACTS, artifact_dir('A01'), sep = '\\n')\n")
        r = subprocess.run(["Rscript", str(vdir / "where.R")], capture_output=True, text=True, env=env)
        lines = r.stdout.splitlines()
        expect(r.returncode == 0 and lines and Path(lines[0]).resolve() == (ws / "artifacts").resolve(),
               f"{label}: statistics_checks.R init_checks() reads artifacts from {ws_rel}/artifacts {r.stderr.strip()[-200:]}")
    else:
        print(f"skip {label}: Rscript is not on PATH")


def resolver_fault_tests(root):
    """A resolver that is present but gives no usable answer raises; it never falls back."""
    p, _, _ = project(root / "p", "workspace", "workspace/audit/statistics")
    faults = {
        "raises": "def for_agent(project, agent):\n    raise KeyError(agent)\n",
        "has no for_agent": "def paths_for(project):\n    return {}\n",
        "omits results": "def for_agent(project, agent):\n    return {'workspace': '/x'}\n",
        "gives a relative results": "def for_agent(project, agent):\n    return {'workspace': '/x', 'results': 'audit/statistics'}\n",
        "does not parse": "def for_agent(project, agent)\n",
    }
    for name, code in faults.items():
        c = contract(root / name.replace(" ", "_"), code)

        def raises(c=c):
            from project_paths import PathsError, for_project
            try:
                for_project(p, c)
            except PathsError:
                return True
            return False
        attempt(raises, f"a resolver that {name} raises PathsError, never the fallback")
    c = contract(root / "raising_tool", faults["raises"])
    r = run(TOOLS / "install_lib.py", p, env=dict(os.environ, CONTRACT_DIR=str(c)))
    expect(r.returncode != 0 and not (p / "workspace" / "audit" / "statistics" / "lib").exists(),
           "install_lib.py stops on a failing resolver and writes nothing")


def bound_elsewhere_tests(root, contract_dir):
    """lib/ and tools/ copied to another folder (as bound at /agent_lib) find each other there."""
    bound = root / "agent_lib"
    shutil.copytree(LIB, bound / "lib", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(TOOLS, bound / "tools", ignore=shutil.ignore_patterns("__pycache__", "fixtures"))
    p, _, results = project(root / "p", "analysis/output", "statistics/output")
    env = dict(os.environ, CONTRACT_DIR=str(contract_dir))
    r = run(bound / "tools" / "install_lib.py", p, env=env)
    expect(r.returncode == 0 and (results / "lib" / "project_paths.py").exists(),
           f"install_lib.py run from a copy at {bound.name}/tools installs that copy's lib/ {r.stderr.strip()[-200:]}")
    r = run(bound / "tools" / "list_subjects.py", p, env=env)
    expect(r.returncode == 0 and "C001" in r.stdout, "list_subjects.py run from the copy imports the copy's lib/")


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    no_resolver = contract(tmp / "c055", None)
    stand_in = contract(tmp / "c061", STAND_IN)
    shape_tests("one workspace, no resolver (fallback)", tmp / "s1", no_resolver,
                "workspace", "workspace/audit/statistics")
    shape_tests("one workspace, stand-in resolver", tmp / "s2", stand_in,
                "workspace", "workspace/audit/statistics")
    shape_tests("folder per agent, stand-in resolver", tmp / "s3", stand_in,
                "analysis/output", "statistics/output")
    # catches: rejecting the real 0.1.61 resolver, which answers with pathlib.Path values
    path_valued = contract(tmp / "c061_path", STAND_IN.replace("def for_agent(", "def _for_agent(")
                           + "def for_agent(project, agent):\n"
                             "    return {k: Path(v) for k, v in _for_agent(project, agent).items()}\n")
    shape_tests("one workspace, resolver answering with Path values", tmp / "s4", path_valued,
                "workspace", "workspace/audit/statistics")
    resolver_fault_tests(tmp / "faults")
    bound_elsewhere_tests(tmp / "bound", stand_in)

print(f"{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
