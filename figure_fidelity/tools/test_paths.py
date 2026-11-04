#!/usr/bin/env python3
"""Self-test: this audit's tools find their folders from the project they are given.

    python3 tools/test_paths.py

Builds a tiny project of each shape in a temporary directory: one with a single
`workspace/` under a contract that has no `tools/paths.py`, and one with a folder
per agent under a stand-in contract whose `paths.for_agent()` answers as contract
0.1.61 does. In each it checks where `lib/figure_paths.py`, `Result`,
`tools/install_lib.py`, `tools/validate_result.py` and `lib/figure_data.R` read
and write; that a resolver whose answer cannot be read raises instead of falling
back; and that the tools work from a copy of lib/ and tools/ bound somewhere other
than /workspace. Needs Python with PyYAML and jsonschema, and Rscript with yaml for
the R part. Ends with "0 expectation(s) failed".
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "lib"))
sys.path.insert(0, str(HERE / "tools"))

failures = 0


def expect(ok, what, detail=""):
    """One expectation. Each line says what kind of path error it would catch."""
    global failures
    print(f"{'ok' if ok else 'FAIL':4} {what}{': ' + str(detail) if detail and not ok else ''}")
    failures += not ok


def attempt(fn):
    try:
        return fn()
    except (Exception, SystemExit) as e:  # a crash, or a tool's exit, is returned to be judged
        return e


# A stand-in for contract 0.1.61's resolver: one folder per agent, with the
# analysis's workspace under analysis/output and each audit's results in its own
# folder's output/. MODE picks a broken answer for the refusal tests.
STAND_IN = '''
import os
MODE = os.environ.get("STAND_IN_MODE", "good")
FOLDERS = {"figures": "figure_fidelity", "transforms": "transformation_fidelity"}

def for_agent(project, agent):
    if MODE == "raises":
        raise KeyError(agent)
    if MODE == "not_a_mapping":
        return [project]
    answer = {"project": project,
              "results": os.path.join(project, FOLDERS[agent], "output"),
              "review": os.path.join(project, "science_context", "output"),
              "shape": "one-folder-per-agent",
              "workspace": os.path.join(project, "analysis", "output")}
    if MODE == "relative":
        answer["results"] = os.path.join(FOLDERS[agent], "output")
    if MODE == "no_workspace":
        del answer["workspace"]
    if MODE == "pathlib":
        from pathlib import Path
        answer = {k: (v if k == "shape" else Path(v)) for k, v in answer.items()}
    return answer
'''


def make_project(root, workspace):
    """A project with one figure, F01, under <workspace>/figures, and a lock."""
    root.mkdir(parents=True)
    (root / "contract.lock.yaml").write_text(yaml.safe_dump(
        {"contract": {"version": "v0.1.61", "commit": "0" * 40, "path": "/nonexistent"}}))
    fig = workspace / "figures" / "F01_example"
    fig.mkdir(parents=True)
    (fig / "manifest.yaml").write_text("figure_id: F01\ncreated_at: 2026-10-28T00:00:00+0000\n"
                                       "outputs:\n- path: figure.png\n  sha256: 'ffff'\n")
    (fig / "README.md").write_text("# F01\n")
    return fig


def run_r(code):
    if not shutil.which("Rscript"):
        return None
    r = subprocess.run(["Rscript", "-e", code], capture_output=True, text=True)
    return r


def main():
    import importlib
    import types
    # Imported as attempts, so the test counts its failures against a lib/ that has
    # no figure_paths.py instead of stopping at the import.
    figure_paths = attempt(lambda: importlib.import_module("figure_paths"))
    if isinstance(figure_paths, Exception):
        def missing(*a, **k):
            raise NotImplementedError("lib/figure_paths.py is missing")
        figure_paths = types.SimpleNamespace(CONTRACT=None, resolve=missing)
    import figure_result as fr
    import install_lib
    import validate_result

    schema = Path("/contract/schemas/audit-result.schema.yaml")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        no_resolver = tmp / "contract_old"
        (no_resolver / "tools").mkdir(parents=True)
        stand_in = tmp / "contract_new"
        (stand_in / "tools").mkdir(parents=True)
        (stand_in / "tools" / "paths.py").write_text(STAND_IN)
        r_lib = (HERE / "lib" / "figure_data.R").as_posix()

        # --- One workspace, contract without tools/paths.py: the fallback ---------
        single = tmp / "single"
        fig = make_project(single, single / "workspace")
        figure_paths.CONTRACT = no_resolver
        where = attempt(lambda: figure_paths.resolve(single))
        ok = isinstance(where, dict)
        expect(ok and where["results"] == single / "workspace" / "audit" / "figures",
               "fallback: without paths.py the results are workspace/audit/figures (an old contract's project would lose its results)", where)
        expect(ok and where["workspace"] == single / "workspace",
               "fallback: without paths.py the workspace is <project>/workspace", where)
        dest = attempt(lambda: install_lib.main([str(single), "--contract", str(no_resolver)]))
        expect(dest == single / "workspace" / "audit" / "figures" / "lib" and (single / "workspace" / "audit" / "figures" / "lib" / "figure_paths.py").exists(),
               "fallback: install_lib.py copies lib/, figure_paths.py with it, into workspace/audit/figures/lib", dest)
        res = attempt(lambda: fr.Result("F01", single))
        expect(not isinstance(res, Exception) and res.figure_dir == fig.resolve(),
               "fallback: Result reads the figure from workspace/figures", res)
        expect(not isinstance(res, Exception) and res.subject_dir == (single / "workspace" / "audit" / "figures" / "F01").resolve(),
               "fallback: Result writes under workspace/audit/figures", getattr(res, "subject_dir", res))
        if schema.exists():
            code = attempt(lambda: validate_result.main([str(single), "--contract", str(no_resolver)]))
            index = single / "workspace" / "audit" / "figures" / "index.md"
            expect(index.exists() and "`workspace/figures/` held 1 figure(s)" in index.read_text(),
                   "fallback: validate_result.py given the project writes index.md in the results folder and counts its figures", code)
            if index.exists():
                index.write_text("")
            attempt(lambda: validate_result.main([str(single / "workspace" / "audit" / "figures")]))
            expect(index.exists() and "held 1 figure(s)" in index.read_text(),
                   "fallback: validate_result.py still takes the results folder itself, as the rule file's command passes it")
        r = run_r(f'source("{r_lib}"); cat(fig_dir("{single}", "F01", fig_workspace("{single}", "{no_resolver}")))')
        if r is not None:
            expect(r.returncode == 0 and Path(r.stdout.strip()) == fig,
                   "fallback: figure_data.R reads the figure from <project>/workspace/figures", r.stdout + r.stderr)

        # --- One folder per agent, contract with a resolver ----------------------
        split = tmp / "split"
        fig = make_project(split, split / "analysis" / "output")
        figure_paths.CONTRACT = stand_in
        where = attempt(lambda: figure_paths.resolve(split))
        ok = isinstance(where, dict)
        expect(ok and where["results"] == split / "figure_fidelity" / "output" and where["shape"] == "one-folder-per-agent",
               "resolver: the results are this agent's own output/ (a hard-coded workspace/audit/figures writes where no reader looks)", where)
        expect(ok and where["workspace"] == split / "analysis" / "output",
               "resolver: the workspace is the one the resolver names, not <project>/workspace", where)
        dest = attempt(lambda: install_lib.main([str(split), "--contract", str(stand_in)]))
        expect(dest == split / "figure_fidelity" / "output" / "lib" and (split / "figure_fidelity" / "output" / "lib" / "VERSION").exists(),
               "resolver: install_lib.py copies lib/ into figure_fidelity/output/lib", dest)
        expect(not (split / "workspace").exists(),
               "resolver: nothing creates a workspace/ folder the project does not keep")
        upstream = split / "transformation_fidelity" / "output" / "F01"
        upstream.mkdir(parents=True)
        (upstream / "audit.yaml").write_text(yaml.safe_dump({"status": "WARN", "audit_id": "T-F01-20261028"}))
        res = attempt(lambda: fr.Result("F01", split))
        good = not isinstance(res, Exception)
        expect(good and res.figure_dir == fig.resolve(),
               "resolver: Result reads the figure from analysis/output/figures", res)
        expect(good and res.subject_dir == (split / "figure_fidelity" / "output" / "F01").resolve(),
               "resolver: Result writes under figure_fidelity/output", getattr(res, "subject_dir", res))
        expect(good and res.doc["upstream"]["transformation"].get("status") == "WARN",
               "resolver: the upstream status is read from the transformation audit's own folder", getattr(res, "doc", res))
        expect(good and res.doc["subjects"][0]["path"] == "analysis/output/figures/F01_example",
               "resolver: the subject path is the figure's place in the project", getattr(res, "doc", res))
        version = split / "figure_fidelity" / "output" / "lib" / "VERSION"
        version.parent.mkdir(parents=True, exist_ok=True)
        version.write_text("abc123 clean\n")
        expect(attempt(lambda: fr.installed_commit(split)) == "abc123",
               "resolver: the installed commit is read from the results folder's lib/VERSION")
        script = split / "figure_fidelity" / "output" / "F01" / "verification" / "measure.py"
        script.parent.mkdir(parents=True)
        expect(attempt(lambda: fr.project_root_from(script)) == split.resolve(),
               "resolver: a verification script under output/<ID>/verification finds the project root")
        if schema.exists():
            attempt(lambda: validate_result.main([str(split), "--contract", str(stand_in)]))
            index = split / "figure_fidelity" / "output" / "index.md"
            expect(index.exists() and "`analysis/output/figures/` held 1 figure(s)" in index.read_text(),
                   "resolver: validate_result.py writes index.md in output/ and counts the resolver's workspace")
        r = run_r(f'source("{r_lib}"); cat(fig_dir("{split}", "F01", fig_workspace("{split}", "{stand_in}")))')
        if r is not None:
            expect(r.returncode == 0 and Path(r.stdout.strip()) == fig,
                   "resolver: figure_data.R reads the figure from analysis/output/figures", r.stdout + r.stderr)

        # --- A resolver whose answer cannot be read: raise, never fall back -------
        import os
        for mode, what in (("raises", "raises"), ("not_a_mapping", "answers a list"),
                           ("relative", "answers a relative results path"), ("no_workspace", "answers no workspace")):
            os.environ["STAND_IN_MODE"] = mode
            got = attempt(lambda: figure_paths.resolve(split))
            expect(isinstance(got, ValueError),
                   f"refusal: a resolver that {what} makes resolve() raise (a fallback would write an invisible result)", got)
        os.environ["STAND_IN_MODE"] = "raises"
        got = attempt(lambda: install_lib.main([str(split), "--contract", str(stand_in)]))
        expect(isinstance(got, ValueError), "refusal: install_lib.py raises rather than installing into workspace/audit/figures", got)
        r = run_r(f'source("{r_lib}"); fig_workspace("{split}", "{stand_in}")')
        if r is not None:
            expect(r.returncode != 0 and "gave no workspace" in r.stderr,
                   "refusal: figure_data.R stops on a resolver that raises", r.stderr)
        os.environ["STAND_IN_MODE"] = "good"

        # --- A resolver that answers Path objects, as the real 0.1.61 tool does --
        os.environ["STAND_IN_MODE"] = "pathlib"
        got = attempt(lambda: figure_paths.resolve(split))
        expect(isinstance(got, dict) and got.get("results") == split / "figure_fidelity" / "output",
               "pathlib: resolve() accepts absolute Path values (refusing them stops every audit on the real contract)", got)
        r = run_r(f'source("{r_lib}"); cat(fig_workspace("{split}", "{stand_in}"))')
        if r is not None:
            expect(r.returncode == 0 and Path(r.stdout.strip()) == split / "analysis" / "output",
                   "pathlib: figure_data.R accepts a Path workspace", r.stdout + r.stderr)
        os.environ["STAND_IN_MODE"] = "good"

        # --- lib/ and tools/ bound elsewhere, as at /agent_lib -------------------
        bound = tmp / "agent_lib"
        for d in ("lib", "tools"):
            shutil.copytree(HERE / d, bound / d, ignore=shutil.ignore_patterns("__pycache__"))
        (bound / "lib" / "figure_pixels.py").write_text((HERE / "lib" / "figure_pixels.py").read_text() + "\n# bound copy\n")
        r = subprocess.run([sys.executable, str(bound / "tools" / "install_lib.py"), str(split), "--contract", str(stand_in)],
                           capture_output=True, text=True)
        installed = split / "figure_fidelity" / "output" / "lib" / "figure_pixels.py"
        expect(r.returncode == 0 and installed.exists() and installed.read_text().endswith("# bound copy\n"),
               "bound: install_lib.py run from another folder copies the lib/ beside it, not /workspace/lib", r.stderr)

    print(f"\n{failures} expectation(s) failed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
