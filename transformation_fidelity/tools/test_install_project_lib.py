#!/usr/bin/env python3
"""Checks for install_lib.py where every agent has a folder in the project: the agent's
own project code is installed beside the shared library and recorded, a project file
with a shared file's name is refused, and with no Git to ask the version the launcher
passes is recorded.

    python3 tools/test_install_project_lib.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
failed = 0


def check(name, ok, detail=""):
    global failed
    print(("ok   " if ok else "FAIL ") + name + (f"\n     {detail}" if not ok and detail else ""))
    failed += 0 if ok else 1


with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    # A copy of this auditor's code outside any repository, as the container sees it.
    code = t / "agent_lib"
    shutil.copytree(HERE.parent / "lib", code / "lib")
    shutil.copytree(HERE, code / "tools", ignore=shutil.ignore_patterns("__pycache__"))
    project = t / "project"
    agent = project / "transformation_fidelity"
    (agent / "output").mkdir(parents=True)
    env = dict(os.environ, AGENT_COMMIT="c0ffee1234567890", AGENT_COMMIT_STATE="clean")

    def install():
        return subprocess.run([sys.executable, str(code / "tools" / "install_lib.py"), str(project),
                               "--subtree", "transformation_fidelity/output"],
                              env=env, capture_output=True, text=True)

    r = install()
    record = yaml.safe_load((agent / "output" / "lib" / "INSTALL.yaml").read_text()) if r.returncode == 0 else {}
    check("with no Git, the version the launcher passes is recorded", record.get("commit") == "c0ffee1234567890",
          r.stdout + r.stderr)
    check("and it is clean", record.get("dirty") is False)
    check("an agent with no project code says so", "no project code" in r.stdout, r.stdout)

    (agent / "lib").mkdir()
    (agent / "lib" / "brudno_checks.R").write_text("judge <- function() 1\n")
    r = install()
    record = yaml.safe_load((agent / "output" / "lib" / "INSTALL.yaml").read_text())
    check("the project's own code is installed beside the shared library",
          (agent / "output" / "lib" / "brudno_checks.R").read_text() == "judge <- function() 1\n", r.stdout + r.stderr)
    check("and listed with its checksum", "brudno_checks.R" in record.get("files", {})
          and record.get("project_files") == ["brudno_checks.R"])
    check("and the closing line counts it", "1 project file(s)" in r.stdout, r.stdout)

    shared = sorted(p.name for p in (code / "lib").iterdir() if p.is_file())[0]
    (agent / "lib" / shared).write_text("# would replace the shared library\n")
    r = install()
    check("a project file named like shared code is refused", r.returncode != 0 and "rename" in r.stderr, r.stderr)
    check("and the shared file in the results is left as it was",
          "would replace" not in (agent / "output" / "lib" / shared).read_text())

print(f"\n{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
