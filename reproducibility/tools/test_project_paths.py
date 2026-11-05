#!/usr/bin/env python3
"""Self-test of where this agent's code reads and writes, in a project of either shape.

    python3 tools/test_project_paths.py [--root <checkout>]

The contract's project_layout.md has two shapes: one `workspace/` holding the analysis
outputs and `workspace/audit/reproducibility`, or one folder per agent, the analysis
outputs in `analysis/output/` and this agent's results in `reproducibility/output/`.
Contract 0.1.61 and later answer which with `tools/paths.py`'s `for_agent()`; earlier
contracts have no such tool and keep one workspace (Meta-Agent inbox 2026-10-28).

Builds, in a temporary directory, a project of each shape with one artifact and a
contract beside it ($REPRO_CONTRACT_DIR), a stand-in resolver for the folder-per-agent
one and none for the single-workspace one, and a clone of the folder-per-agent project.
Then runs lib/repro_result.py and tools/install_lib.py, list_subjects.py,
compare_outputs.py and validate_result.py on each and checks each reads and writes the
folder its project's shape keeps, and nothing under a `workspace/` the project lacks.
Then a resolver whose answer cannot be read, which must raise, and the tools run from a
copy of lib/ and tools/ outside this repository, as they are where bound at /agent_lib.

`--root` runs the same expectations against another checkout's lib/ and tools/ (a past
commit in a temporary directory), to show a test red before its change (D-58). Ends with
`N expectation(s) failed`.
"""
import importlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(sys.argv[sys.argv.index("--root") + 1]).resolve() if "--root" in sys.argv else Path(__file__).resolve().parents[1]
failed = 0

RESOLVER = '''
from pathlib import Path
def for_agent(project, agent):
    p = Path(project).resolve()
    if (p / "workspace").is_dir():
        return {"project": str(p), "shape": "single-workspace", "workspace": str(p / "workspace"),
                "results": str(p / "workspace" / "audit" / agent), "review": str(p / "workspace" / "audit" / "science_context")}
    return {"project": str(p), "shape": "one-folder-per-agent", "workspace": str(p / "analysis" / "output"),
            "results": str(p / agent / "output"), "review": str(p / "science_context" / "output")}
'''


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def skip(what):
    print("skip " + what)


# The audit catalog comes from the pinned contract, which an auditor's session binds at
# /contract. Where no contract is reachable, the fixture has no catalog and the
# expectations that need one are skipped rather than failed: the suite then still answers
# what it is for, which is where this agent's code reads and writes.
CATALOG_SOURCE = next((c for c in (Path(os.environ.get("REPRO_TEST_CONTRACT", "/nowhere")) / "audit_contract.md",
                                   Path("/contract/contract/audit_contract.md"),
                                   Path("/contract/audit_contract.md")) if c.is_file()), None)
# The result schema the validator reads, beside that catalog or at the contract's root.
SCHEMA_SOURCE = next((s for s in ([CATALOG_SOURCE.parent / "schemas",
                                   CATALOG_SOURCE.parent.parent / "schemas"] if CATALOG_SOURCE else [])
                      if (s / "audit-result.schema.yaml").is_file()), None)
# The contract's own resolver, rather than the stand-in below: its answer's values are
# `Path` objects, and a library that took only strings refused them and stopped a whole
# audit round, which no stand-in returning strings would have caught.
REAL_CONTRACT = next((d for d in ([CATALOG_SOURCE.parent, CATALOG_SOURCE.parent.parent]
                                  if CATALOG_SOURCE else []) if (d / "tools" / "paths.py").is_file()), None)


class SkipCatalog(Exception):
    """No contract is reachable, so the checks that read its catalog are skipped."""


def sh(*args, cwd=None, env=None):
    return subprocess.run([str(a) for a in args], cwd=cwd, capture_output=True, text=True, env=env)


def sha(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# The audit view as far as these cases need it: a marker file beside a subject stands for
# a part of it changing with its output bytes untouched.
VIEW_STAND_IN = '''\
from pathlib import Path

def load_results(ws):
    return {"reproducibility": {"A01": "STALE"} if list(Path(ws).glob("artifacts/*/IDENTITY_CHANGED")) else {}}
'''


def contract(tmp, name, resolver):
    """A contract directory with tools/paths.py (`resolver` text) or without (None), and the
    real audit_contract.md where one is reachable, so the catalog the library reads is the
    contract's own rather than a copy that drifts."""
    c = tmp / name
    (c / "tools").mkdir(parents=True)
    if resolver is not None:
        (c / "tools" / "paths.py").write_text(resolver)
    (c / "tools" / "audit_view.py").write_text(VIEW_STAND_IN)
    if CATALOG_SOURCE:
        shutil.copyfile(CATALOG_SOURCE, c / "audit_contract.md")
    if SCHEMA_SOURCE:
        shutil.copytree(SCHEMA_SOURCE, c / "schemas", dirs_exist_ok=True)
    return c


def project(root, ws_rel):
    """A git repository with one artifact under `ws_rel` (`workspace` or `analysis/output`)."""
    ws = root / ws_rel
    (ws / "scripts").mkdir(parents=True)
    (ws / "scripts" / "01_make.R").write_text("cat('make')\n")
    (ws / "scripts" / "run_chain.sh").write_text("Rscript scripts/01_make.R\n")
    (root / "contract.lock.yaml").write_text(yaml.safe_dump({
        "contract": {"version": "v0.1.55", "commit": "0" * 40},
        "image": {"name": "agent_r", "version": "v0.1.10", "sha256": "2" * 64, "software_sha256": "9" * 64}}))
    a = ws / "artifacts" / "A01_thing"
    a.mkdir(parents=True)
    (a / "data.rds").write_bytes(b"object-v1")
    (a / "manifest.yaml").write_text(yaml.safe_dump({
        "artifact_id": "A01", "name": "thing",
        "generated_by": {"script": "../../scripts/01_make.R", "code": {"script_sha256": sha(ws / "scripts" / "01_make.R")},
                         "image": {"name": "agent_r", "version": "v0.1.10", "software_sha256": "9" * 64}},
        "output": {"path": "data.rds", "sha256": sha(a / "data.rds")}}))
    sh("git", "init", "-q", cwd=root)
    sh("git", "add", "-A", cwd=root)
    sh("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "start", cwd=root)
    return ws


def load_lib(root, contract_dir):
    os.environ["REPRO_CONTRACT_DIR"] = str(contract_dir)
    sys.path.insert(0, str(root / "lib"))
    sys.modules.pop("repro_result", None)
    try:
        return importlib.import_module("repro_result")
    finally:
        sys.path.pop(0)


def lib_answer(pr, name, proj):
    fn = getattr(pr, name, None)
    if fn is None:
        print(f"     repro_result has no {name}()")
        return None
    try:
        return Path(fn(proj))
    except Exception as e:
        print(f"     {name}(): {e}")
        return None


def run_tools(root, proj, clone, env, results, ws_rel, label):
    """install_lib, list_subjects, compare_outputs and validate_result on `proj`, each given the project path."""
    r = sh(sys.executable, root / "tools" / "install_lib.py", proj, env=env)
    expect(r.returncode == 0 and (results / "lib" / "repro_result.py").exists() and (results / "lib" / "VERSION").exists(),
           f"{label}: install_lib.py <project> copies lib/ into {results.relative_to(proj)}/lib")
    r = sh(sys.executable, root / "tools" / "list_subjects.py", proj, "--yaml", env=env)
    doc = yaml.safe_load(r.stdout) if r.returncode == 0 else {}
    subjects = [s["subject"] for s in (doc or {}).get("subjects") or []]
    expect(subjects == ["A01"] and ((doc or {}).get("subjects") or [{}])[0].get("code_current") is True,
           f"{label}: list_subjects.py <project> finds A01 and its script in the analysis workspace (got {subjects}, {r.stderr.strip()[-120:]})")
    subject = next(proj.rglob("artifacts/A01*"))
    stem = label.replace(" ", "_")
    sha = (yaml.safe_load((subject / "manifest.yaml").read_text())["output"]).get("sha256")
    held = results / "A01" / "audit.yaml"
    held.parent.mkdir(parents=True, exist_ok=True)
    held.write_text(yaml.safe_dump({"audit_id": "P-A01-x", "status": "PASS", "subjects": [{"id": "A01", "sha256": sha}]}))

    def row():
        r = sh(sys.executable, root / "tools" / "list_subjects.py", proj, "--yaml", env=env)
        return ((yaml.safe_load(r.stdout) if r.returncode == 0 else {}) or {}).get("subjects", [{}])[0]
    expect(row().get("needs_audit") is False, f"{label}: list_subjects.py leaves a current result unmarked")
    marker = subject / "IDENTITY_CHANGED"
    marker.write_text("")
    now = row()
    expect(now.get("needs_audit") is True and now.get("stale_reason") == "another part this audit reads changed",
           f"{label}: list_subjects.py marks what the audit view calls STALE with the output unchanged (got {now})")
    marker.rename(proj.parent / f"{stem}_marker")
    held.rename(proj.parent / f"{stem}_result.yaml")
    expect(any(i == f"{ws_rel}/scripts/run_chain.sh" for i in (doc or {}).get("project", {}).get("instructions") or []),
           f"{label}: list_subjects.py finds run_chain.sh under {ws_rel}")
    if clone:
        out = results / "PROJECT" / "verification" / "comparison.tsv"
        r = sh(sys.executable, root / "tools" / "compare_outputs.py", proj, clone, "--out", out, env=env)
        rows = out.read_text().splitlines()[1:] if out.exists() else []
        expect(r.returncode == 0 and len(rows) == 1 and "\tchecksum_equal\t" in rows[0],
               f"{label}: compare_outputs.py <project> <clone> compares A01 in both analysis workspaces (got {rows}, {r.stderr.strip()[-160:]})")
    if not (CATALOG_SOURCE and SCHEMA_SOURCE):
        skip(f"{label}: validate_result.py needs the contract's catalog and result schema, "
             f"and no contract is reachable here")
        return
    r = sh(sys.executable, root / "tools" / "validate_result.py", proj, env=env)
    expect((results / "index.md").exists(),
           f"{label}: validate_result.py <project> writes index.md in {results.relative_to(proj)} ({r.stdout.strip()[-120:]}{r.stderr.strip()[-120:]})")


def main():
    tmp = Path(tempfile.mkdtemp(prefix="repro_paths_"))
    try:
        # A project with one workspace whose contract has no resolver: the older contract's own layout.
        single = tmp / "single"
        project(single, "workspace")
        old_contract = contract(tmp, "contract_0155", None)
        pr = load_lib(ROOT, old_contract)
        res = lib_answer(pr, "results_dir", single)
        expect(res == single / "workspace" / "audit" / "reproducibility",
               "no tools/paths.py in the pinned contract: results fall back to workspace/audit/reproducibility")
        expect(lib_answer(pr, "workspace_dir", single) == single / "workspace",
               "no tools/paths.py: the analysis workspace is workspace/")
        env = dict(os.environ, REPRO_CONTRACT_DIR=str(old_contract))
        run_tools(ROOT, single, None, env, single / "workspace" / "audit" / "reproducibility", "workspace", "single-workspace")

        # A project that gives every agent a folder, with the stand-in resolver, and a clone of it.
        per = tmp / "per_agent"
        project(per, "analysis/output")
        clone = tmp / "rerun"
        sh("git", "clone", "-q", per, clone)
        (clone / "analysis" / "output" / "artifacts" / "A01_thing" / "data.rds").write_bytes(b"object-v1")
        m = clone / "analysis" / "output" / "artifacts" / "A01_thing" / "manifest.yaml"
        m.write_text(m.read_text() + "created_at: clone-rerun\n")  # the clone's rerun rewrote the manifest
        new_contract = contract(tmp, "contract_0161", RESOLVER)
        pr = load_lib(ROOT, new_contract)
        results = per / "reproducibility" / "output"
        expect(lib_answer(pr, "results_dir", per) == results,
               "tools/paths.py present: results are the resolver's reproducibility/output")
        expect(lib_answer(pr, "workspace_dir", clone) == clone / "analysis" / "output",
               "the clone is resolved with the same call: its analysis workspace is analysis/output")
        env = dict(os.environ, REPRO_CONTRACT_DIR=str(new_contract))
        run_tools(ROOT, per, clone, env, results, "analysis/output", "one-folder-per-agent")
        tracked = tmp / "clone_with_the_lock_in_meta_data"
        (tracked / "meta_data").mkdir(parents=True)
        (tracked / "contract.lock.yaml").write_text("")      # what a launch leaves at the root
        (tracked / "meta_data" / "contract.lock.yaml").write_text(yaml.safe_dump({"image": {"name": "agent_r"}}))
        expect(pr.rerun_block(tracked, clean=True)["image"] == {"name": "agent_r"},
               "rerun_block reads the lock from meta_data/ when the clone's root holds none")
        try:
            if not CATALOG_SOURCE:
                raise SkipCatalog()
            r = pr.Result("PROJECT", per, rerun=pr.rerun_block(clone, clean=True))
            r.check("clean", "PASS", "direct_calculation", claim="c", checked_by="b", observed="o")
            out = r.write()
            expect(out == results / "PROJECT" / "audit.yaml" and pr.current_result(per, "PROJECT") is not None,
                   "Result.write() and current_result() use reproducibility/output/PROJECT/audit.yaml")
            expect(r.doc["subjects"][0]["path"] == "analysis/output/scripts",
                   f"PROJECT's subject path is the analysis workspace's scripts/ (got {r.doc['subjects'][0]['path']})")
        except SkipCatalog:
            skip("Result in the one-folder-per-agent project: it reads the contract's catalog, "
                 "and no contract is reachable here")
        except Exception as e:
            expect(False, f"Result in the one-folder-per-agent project: {e}")
        # The contract's own tools/paths.py, where one is reachable: the answer it gives is
        # read as it comes, whatever type its values have.
        if REAL_CONTRACT:
            pr_real = load_lib(ROOT, REAL_CONTRACT)
            got = (lib_answer(pr_real, "results_dir", per), lib_answer(pr_real, "workspace_dir", per))
            expect(got == (per / "reproducibility" / "output", per / "analysis" / "output"),
                   f"the contract's own resolver is read, whatever type its paths have (got {got})")
        else:
            skip("the contract's own resolver: no contract with tools/paths.py is reachable here")

        # The subject records tool, which each subject's verification/records.py is a copy
        # of, resolves the clone as it resolves production. Red-first outcome (D-58): with
        # `clone / "workspace"` in its place, the clone's script is not found and its
        # record reads `actual: None`.
        rec_dir = results / "A01" / "verification"
        rec_dir.mkdir(parents=True, exist_ok=True)
        for root in (per, clone):
            (root / "analysis" / "output" / "artifacts" / "A01_thing" / "README.md").write_text(
                "# A01\n\nIt makes a thing.\n")
        shutil.copyfile(ROOT / "tools" / "subject_records.py", rec_dir / "records.py")
        r = sh(sys.executable, rec_dir / "records.py", clone, env=env)
        rec = yaml.safe_load((rec_dir / "records.yaml").read_text()) if (rec_dir / "records.yaml").exists() else {}
        cs = (rec.get("clone_script") or [{}])[0]
        expect(r.returncode == 0 and cs.get("actual") and cs.get("actual") == cs.get("recorded"),
               f"records.py finds the clone's script in its analysis workspace (got {cs}, {r.stderr.strip()[-160:]})")

        script = results / "A01" / "verification" / "check.py"
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_text("import sys\nfrom pathlib import Path\n"
                          "sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lib'))\n"
                          "import repro_result as pr\nroot = pr.project_root_from(__file__)\n"
                          "print(pr.__file__); print(pr.lib_dir_from(root))\n")
        r = sh(sys.executable, script, env=env)
        lines = r.stdout.split()
        expect(r.returncode == 0 and lines[:1] == [str(results / "lib" / "repro_result.py")] and lines[1:2] == [str(results / "lib")],
               f"a verification script imports the installed copy in reproducibility/output/lib (got {lines}, {r.stderr.strip()[-120:]})")
        expect(not (per / "workspace").exists() and not (clone / "workspace").exists(),
               "nothing is written under a workspace/ the folder-per-agent project lacks")

        # A resolver whose answer cannot be read raises; it does not fall back.
        for name, text in (("answers_relative", "def for_agent(project, agent):\n    return {'results': 'out', 'workspace': 'ws'}\n"),
                           ("lacks_results", "def for_agent(project, agent):\n    return {'workspace': '/x'}\n"),
                           ("raises", "def for_agent(project, agent):\n    raise KeyError('shape')\n")):
            bad = contract(tmp, f"contract_{name}", text)
            pr = load_lib(ROOT, bad)
            try:
                got = pr.results_dir(per)
                expect(False, f"a resolver that {name.replace('_', ' ')} raises (got {got})")
            except AttributeError as e:
                expect(False, f"a resolver that {name.replace('_', ' ')} raises ({e})")
            except Exception:
                expect(True, f"a resolver that {name.replace('_', ' ')} raises rather than falling back")
        r = sh(sys.executable, ROOT / "tools" / "install_lib.py", per, env=dict(os.environ, REPRO_CONTRACT_DIR=str(tmp / "contract_raises")))
        expect(r.returncode != 0 and not (per / "workspace").exists(),
               "install_lib.py stops on an unreadable resolver and writes no fallback folder")

        # lib/ and tools/ bound elsewhere, as at /agent_lib: the tools find lib/ beside themselves.
        bound = tmp / "agent_lib"
        shutil.copytree(ROOT / "lib", bound / "lib", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(ROOT / "tools", bound / "tools", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.rmtree(results / "lib", ignore_errors=True)
        r = sh(sys.executable, bound / "tools" / "install_lib.py", per, env=env)
        installed = results / "lib" / "repro_result.py"
        expect(r.returncode == 0 and installed.exists() and installed.read_bytes() == (bound / "lib" / "repro_result.py").read_bytes(),
               f"install_lib.py run from a copy outside this repository installs that copy's lib/ ({r.stderr.strip()[-120:]})")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"{failed} expectation(s) failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
