#!/usr/bin/env python3
"""Self-test of where lib/ and tools/ read and write, in projects of both shapes.

Builds, in a temporary directory, one tiny project of each shape the contract
knows, each with a lock, a claims file with one stated claim, and the figure it
cites:

  - single-workspace: everything under workspace/, and a pinned contract with no
    tools/paths.py (0.1.55 to 0.1.59), so the review goes to the fallback,
    workspace/scientific_context/;
  - one-folder-per-agent: the analysis under analysis/output/, this review under
    science_context/output/, and a stand-in for the contract's resolver
    (tools/paths.py, `for_agent(project, "review")`, contract 0.1.61 and later).

In each it runs install_lib.py, writes a review with lib/review_result.py, lists
the claims and validates the review, and checks every file lands in the folder
the shape names and nowhere else. A third contract carries a resolver whose
answer cannot be read, which must raise rather than fall back. The stand-in
contracts are found through SCR_CONTRACT_DIR, which replaces /contract. Ends
with `N expectation(s) failed`, in the shape of the contract's tests/test_paths.py.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "lib"))
import review_result as rr  # noqa: E402

SCHEMA = Path("/contract/schemas/scientific-context-review.schema.yaml")
failed = 0


def expect(check, what):
    """Count `what` as failed when `check()` is false or raises."""
    global failed
    try:
        ok = bool(check())
    except Exception as e:  # an old interface fails the expectation, not the run
        ok, what = False, f"{what} ({type(e).__name__}: {e})"
    print(("ok   " if ok else "FAIL ") + what)
    failed += 0 if ok else 1


def build(root, ws):
    """A lock at `root`, and under `ws` a claims file and the figure its claim cites."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "contract.lock.yaml").write_text(yaml.safe_dump({
        "contract": {"version": "v0.1.61", "commit": "0" * 40}, "skills": {"selected": []},
        "image": {"name": "agent_r", "version": "v0.1.10", "sha256": "2" * 64, "path": "/x/agent_r.sif"}}))
    f = ws / "figures" / "F01_counts"; f.mkdir(parents=True)
    (f / "figure.png").write_bytes(b"png")
    (f / "manifest.yaml").write_text(yaml.safe_dump({
        "figure_id": "F01", "outputs": [{"path": "figure.png", "sha256": rr.sha256_of(f / "figure.png")}]}))
    (ws / "claims").mkdir()
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump({
        "contract_version": "0.1.61", "project": "t", "updated_at": "now",
        "claims": [{"claim_id": "C001", "status": "stated", "importance": "main", "kind": "descriptive",
                    "statement": "7,587 cells pass QC", "evidence": [{"id": "F01", "role": "display"}]}]}))


def contract(root, resolver=None):
    """A stand-in contract directory, with `resolver` as tools/paths.py when given."""
    if resolver is not None:
        (root / "tools").mkdir(parents=True)
        (root / "tools" / "paths.py").write_text(resolver)
    else:
        root.mkdir(parents=True)
    return root


PER_AGENT = '''
from pathlib import Path
def for_agent(project, agent):
    if agent != "review":
        raise KeyError(agent)
    p = Path(project).resolve()
    out = str(p / "science_context" / "output")
    return {"project": str(p), "results": out, "review": out,
            "shape": "one-folder-per-agent", "workspace": str(p / "analysis" / "output")}
'''
PATH_OBJECTS = '''
from pathlib import Path
def for_agent(project, agent):
    p = Path(project).resolve()
    out = p / "workspace" / "scientific_context"
    return {"project": p, "results": out, "review": out,
            "shape": "single-workspace", "workspace": p / "workspace"}
'''
UNREADABLE = '''
def for_agent(project, agent):
    return {"results": "science_context/output"}
'''


def run(tool, *args, contract_dir):
    env = {**os.environ, "SCR_CONTRACT_DIR": str(contract_dir)}
    return subprocess.run([sys.executable, str(HERE / "tools" / tool), *map(str, args)],
                          capture_output=True, text=True, env=env)


def review_in(root, contract_dir):
    """Write a one-assessment review of `root` with the library, in-process."""
    rr.CONTRACT_DIR = contract_dir
    rv = rr.Review(root)
    rv.assess("C001", "consistent", "data_supported", "A count; background.")
    rv.summary("One claim, supported.")
    return rv


def exercise(root, contract_dir, results, ws, name):
    expect(lambda: rr.locate(root, contract_dir)["results"] == str(results) and rr.locate(root, contract_dir)["workspace"] == str(ws),
           f"{name}: locate() names the results folder and the analysis workspace")
    inst = run("install_lib.py", root, contract_dir=contract_dir)
    expect(lambda: inst.returncode == 0 and (results / "lib" / "review_result.py").exists() and (results / "lib" / "SESSION").exists(),
           f"{name}: install_lib.py copies lib/ into the results folder: {(inst.stdout + inst.stderr).strip()[-160:]}")
    rv = None

    def write():
        nonlocal rv
        rv = review_in(root, contract_dir)
        return rv.write() == results / "review.yaml" and (results / "review.md").exists()
    expect(write, f"{name}: Review.write() writes review.yaml and review.md into the results folder")
    rel = os.path.relpath(ws, root)
    expect(lambda: rv.doc["claims_file"]["path"] == f"{rel}/claims/claims.yaml" and rv.doc["figures"][0]["path"] == f"{rel}/figures/F01_counts"
           and rv.doc["figures"][0].get("sha256"), f"{name}: the review records the claims file and the figure where the project keeps them")
    expect(lambda: rv.doc["evaluator"]["commit"] != "unknown", f"{name}: the review records the commit install_lib.py left in the results folder")
    ls = run("list_claims.py", root, contract_dir=contract_dir)
    expect(lambda: ls.returncode == 0 and "consistent" in ls.stdout and "0 need review" in ls.stdout,
           f"{name}: list_claims.py reads the claims and the current review: {(ls.stdout + ls.stderr).strip()[-160:]}")
    if SCHEMA.exists():
        v = run("validate_review.py", root, "--schema", SCHEMA, contract_dir=contract_dir)
        expect(lambda: v.returncode == 0 and str(results / "review.yaml") in v.stdout,
               f"{name}: validate_review.py takes the project path and passes the review: {(v.stdout + v.stderr).strip()[-160:]}")
    script = results / "evidence" / "write_review.py"
    script.parent.mkdir(parents=True, exist_ok=True); script.write_text("# builder\n")
    expect(lambda: rr.project_root_from(script) == root.resolve(), f"{name}: project_root_from() finds the project from a script in evidence/")


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp).resolve()

    # a project with one workspace, pinning a contract with no resolver: the fallback
    root = tmp / "single"; ws = root / "workspace"
    build(root, ws)
    old = contract(tmp / "contract_0.1.55")
    exercise(root, old, ws / "scientific_context", ws, "single-workspace, no resolver")
    expect(lambda: rr.locate(root, old)["shape"] == "single-workspace", "single-workspace, no resolver: the fallback names its shape")

    # a project with a folder per agent, answered by the resolver
    root = tmp / "per_agent"; ws = root / "analysis" / "output"
    build(root, ws)
    new = contract(tmp / "contract_0.1.61", PER_AGENT)
    exercise(root, new, root / "science_context" / "output", ws, "one-folder-per-agent")
    expect(lambda: not (root / "workspace").exists() and not (root / "scientific_context").exists(),
           "one-folder-per-agent: nothing is written under a workspace/ the project does not keep")

    # a resolver answering with Path objects, as contract 0.1.61's paths.py does
    root = tmp / "path_objects"; ws = root / "workspace"
    build(root, ws)
    po = contract(tmp / "contract_path_objects", PATH_OBJECTS)
    exercise(root, po, ws / "scientific_context", ws, "resolver answering with Path objects")
    expect(lambda: all(isinstance(v, str) for v in rr.locate(root, po).values()),
           "resolver answering with Path objects: locate() hands back every path as a str")

    # a resolver whose answer cannot be read: raise, never fall back
    root = tmp / "unreadable"; build(root, root / "analysis" / "output")
    bad = contract(tmp / "contract_bad", UNREADABLE)

    def raises():
        try:
            rr.locate(root, bad)
        except RuntimeError as e:
            return "paths.py" in str(e)
        return False
    expect(raises, "an unreadable resolver answer: locate() raises, naming the resolver")
    inst = run("install_lib.py", root, contract_dir=bad)
    expect(lambda: inst.returncode != 0 and not (root / "workspace").exists() and not (root / "science_context").exists(),
           "an unreadable resolver answer: install_lib.py stops and writes nothing")

print(f"{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
