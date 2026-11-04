#!/usr/bin/env python3
"""Self-test of where the tools write: the project path in, the results folder out.

Builds a tiny project of each shape in a temporary directory, in the manner of the
contract's tests/test_paths.py, and runs the tools on each through the project path:

  one workspace     the lock pins a contract without tools/paths.py, so the fallback is
                    taken: results under workspace/audit/rationale.
  agent folders     the lock pins a contract whose tools/paths.py answers on its command
                    line: the workspace is analysis/ and the results rationale/output/,
                    and nothing is written under a workspace/ the project does not have.
  function form     a resolver that answers through a `resolve(project, agent)` function
                    with an `agents` block is read the same way.
  unreadable        a resolver whose answer names no results folder raises, and the
                    fallback is not taken.
  bound library     lib/ and tools/ copied to an `agent_lib/` folder elsewhere install
                    from there, and the verification script imports the copy in the
                    results folder, not the bound original.

RATIONALE_CONTRACT_BIND points at a folder that does not exist, so the /contract bind
of the container this runs in never stands for the pinned contract here. The fake
resolvers are written to the interface lib/rationale_result.py reads
(`_ask_resolver()`); the real 0.1.60 tool was not visible when this was written.
Ends with `N expectation(s) failed`.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "lib"))
import rationale_result as rr  # noqa: E402

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


CLI_RESOLVER = '''import argparse, yaml
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("--agent")
ap.add_argument("--yaml", action="store_true")
a = ap.parse_args()
p = Path(a.project)
out = {"shape": "agent-folders", "workspace": str(p / "analysis")}
if a.agent:
    out["results"] = str(p / a.agent / "output")
print(yaml.safe_dump(out))
'''

FUNCTION_RESOLVER = '''from pathlib import Path
def resolve(project, agent):
    p = Path(project)
    return {"shape": "agent-folders", "workspace": "analysis",
            "agents": {agent: {"folder": agent, "output": f"{agent}/output"}}}
'''

UNREADABLE_RESOLVER = '''import sys
print("shape agent-folders")
'''

SCRIPT = '''import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "lib"))
import rationale_result
from rationale_result import Result, project_root_from
print("LIB", Path(rationale_result.__file__).resolve())
res = Result("A01", project_root_from(__file__))
res.check("reason", "PASS", "inspection", claim="c", checked_by="b", observed="o")
print("WROTE", res.write())
'''


def project(root, workspace, resolver):
    """A project at root with one artifact and a claim in `workspace`, its lock pinning a
    contract folder whose tools/paths.py is `resolver` (none when None)."""
    contract = root / "contract_pinned"
    (contract / "tools").mkdir(parents=True)
    if resolver:
        (contract / "tools" / "paths.py").write_text(resolver)
    (root / "contract.lock.yaml").write_text(yaml.safe_dump({
        "contract": {"version": "v0.1.60" if resolver else "v0.1.59", "commit": "0" * 40, "path": str(contract)}}))
    a = workspace / "artifacts" / "A01_thing"
    a.mkdir(parents=True)
    (a / "data.rds").write_bytes(b"data")
    (a / "manifest.yaml").write_text(yaml.safe_dump({
        "artifact_id": "A01", "name": "thing",
        "operation": {"description": "d", "method_status": "descriptive", "rationale": "because"},
        "output": {"path": "data.rds", "sha256": rr.sha256_of(a / "data.rds")}}))
    (a / "README.md").write_text("# A01\n\n## Why it was done\n\nbecause\n")
    (workspace / "claims").mkdir()
    (workspace / "claims" / "claims.yaml").write_text(yaml.safe_dump({"claims": [
        {"claim_id": "C001", "importance": "main", "statement": "s", "evidence": [{"id": "A01"}]}]}))
    return root


def paths(root):
    """rr.project_paths(), or {} from a library that predates it, so a red run reports."""
    return rr.project_paths(root) if hasattr(rr, "project_paths") else {}


def run(tools, *args):
    return subprocess.run([sys.executable, str(tools / args[0]), *map(str, args[1:])],
                          capture_output=True, text=True, env=ENV)


def tools_end_to_end(root, results, tools=HERE / "tools", lib=HERE / "lib"):
    """install_lib, a verification script, validate_result and list_subjects, each given
    the project path; True for each that put its output in `results`."""
    r_install = run(tools, "install_lib.py", root)
    installed = (results / "lib" / "rationale_result.py").is_file() and (results / "lib" / "SESSION").is_file()
    script = results / "A01" / "verification" / "audit_rationale.py"
    script.parent.mkdir(parents=True)
    script.write_text(SCRIPT)
    r_script = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, env=ENV)
    used_lib = f"LIB {(results / 'lib' / 'rationale_result.py').resolve()}" in r_script.stdout
    wrote = (results / "A01" / "audit.yaml").is_file()
    r_help = subprocess.run([sys.executable, str(script), "--help"], capture_output=True, text=True, env=ENV)
    refused = r_help.returncode != 0 and "refused" in r_help.stderr
    r_list = run(tools, "list_subjects.py", root)
    listed = any(line.startswith("A01") and "PASS" in line for line in r_list.stdout.splitlines())
    return {"install": installed and r_install.returncode == 0, "script": wrote and r_script.returncode == 0,
            "lib": used_lib, "refused": refused, "list": listed, "out": r_install.stdout + r_install.stderr
            + r_script.stdout + r_script.stderr + r_list.stdout + r_list.stderr}


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    ENV = dict(os.environ, RATIONALE_CONTRACT_BIND=str(tmp / "no_bind"))
    os.environ["RATIONALE_CONTRACT_BIND"] = ENV["RATIONALE_CONTRACT_BIND"]

    # One workspace, a contract with no resolver: the older contract's own layout.
    one = project(tmp / "one", tmp / "one" / "workspace", None)
    p = paths(one)
    expect(p.get("resolver", 0) is None and p["results"] == (one / "workspace/audit/rationale").resolve()
           and p["workspace"] == (one / "workspace").resolve(),
           "a contract without tools/paths.py falls back to workspace/audit/rationale")
    got = tools_end_to_end(one, one / "workspace/audit/rationale")
    expect(got["install"], "one workspace: install_lib.py given the project installs lib/ in the fallback folder")
    expect(got["script"] and got["lib"], "one workspace: a verification script writes its result beside the installed lib")
    expect(got["refused"], "one workspace: the script refuses an argument")
    expect(got["list"], "one workspace: list_subjects.py reads the result from the fallback folder")
    r = run(HERE / "tools", "validate_result.py", one)
    expect(r.returncode == 0 and (one / "workspace/audit/rationale/index.md").is_file(),
           "one workspace: validate_result.py given the project validates and writes index.md there")
    r = run(HERE / "tools", "validate_result.py", one / "workspace/audit/rationale")
    expect(r.returncode == 0, "one workspace: validate_result.py still takes the results folder itself")
    if failed:
        print(got["out"][-1500:])

    # A folder per agent, a resolver that answers on its command line.
    agents = project(tmp / "agents", tmp / "agents" / "analysis", CLI_RESOLVER)
    out = agents / "rationale" / "output"
    p = paths(agents)
    expect(p.get("resolver") == agents / "contract_pinned/tools/paths.py" and p["shape"] == "agent-folders"
           and p["results"] == out.resolve() and p["workspace"] == (agents / "analysis").resolve(),
           "a contract with tools/paths.py is asked, and its workspace and results folder are taken")
    got = tools_end_to_end(agents, out)
    expect(got["install"], "agent folders: install_lib.py installs lib/ in rationale/output")
    expect(got["script"] and got["lib"], "agent folders: a verification script writes its result in rationale/output")
    expect(got["refused"], "agent folders: the script refuses an argument outside audit/rationale too")
    expect(got["list"], "agent folders: list_subjects.py reads subjects from analysis/ and the result from rationale/output")
    r = run(HERE / "tools", "validate_result.py", agents)
    expect(r.returncode == 0 and (out / "index.md").is_file() and "1 valid" in r.stdout,
           "agent folders: validate_result.py given the project writes index.md in rationale/output")
    expect(not (agents / "workspace").exists(), "agent folders: nothing is written under a workspace/ the project lacks")
    if failed:
        print(got["out"][-1500:])

    # The same shape, a resolver that answers through a function with an agents block.
    fn = project(tmp / "fn", tmp / "fn" / "analysis", FUNCTION_RESOLVER)
    p = paths(fn)
    expect(p.get("results") == (fn / "rationale/output").resolve() and p["workspace"] == (fn / "analysis").resolve(),
           "a resolver function's relative answer is read under the project root")

    # A resolver whose answer names no results folder: an error, not the fallback.
    bad = project(tmp / "bad", tmp / "bad" / "analysis", UNREADABLE_RESOLVER)
    try:
        rr.project_paths(bad)
        raised = False
    except AttributeError:
        raised = False
    except RuntimeError as e:
        raised = "paths.py" in str(e)
    expect(raised, "a resolver that cannot be read raises rather than falling back")
    r = run(HERE / "tools", "install_lib.py", bad)
    expect(r.returncode != 0 and not (bad / "workspace").exists(),
           "install_lib.py refuses a project whose resolver cannot be read and writes nothing")

    # lib/ and tools/ bound elsewhere, as at /agent_lib/: located from the running file.
    bound = tmp / "agent_lib"
    shutil.copytree(HERE / "lib", bound / "lib", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(HERE / "tools", bound / "tools", ignore=shutil.ignore_patterns("__pycache__"))
    copy = project(tmp / "copy", tmp / "copy" / "analysis", CLI_RESOLVER)
    got = tools_end_to_end(copy, copy / "rationale/output", tools=bound / "tools", lib=bound / "lib")
    expect(got["install"] and got["script"] and got["list"],
           "bound at agent_lib/: the tools install, write and list through the project path")
    expect(got["lib"] and "agent_lib" not in got["out"].split("LIB ", 1)[-1].splitlines()[0],
           "bound at agent_lib/: the verification script imports the results folder's copy, not the bound lib")
    if failed:
        print(got["out"][-1500:])

print(f"{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
