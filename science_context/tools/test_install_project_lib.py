#!/usr/bin/env python3
"""Checks for install_lib.install_project_lib: the agent's own project code is copied
beside the shared code, listed with its hashes, and never allowed to replace it.

    python3 tools/test_install_project_lib.py
"""
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import install_lib  # noqa: E402

failed = 0


def check(name, ok):
    global failed
    print(("ok   " if ok else "FAIL ") + name)
    failed += 0 if ok else 1


with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    agent = t / "project" / "science_context"
    results, dest = agent / "output", agent / "output" / "lib"
    dest.mkdir(parents=True)

    note = install_lib.install_project_lib(results, dest, install_lib.FILES)
    check("an agent with no project code gets an empty listing", note == "; no project code"
          and (dest / "PROJECT_LIB").read_text().startswith("#"))

    (agent / "lib").mkdir()
    (agent / "lib" / "brudno_checks.py").write_text("def judge(): return 1\n")
    note = install_lib.install_project_lib(results, dest, install_lib.FILES)
    check("the project's own code is copied beside the shared code",
          (dest / "brudno_checks.py").read_text() == "def judge(): return 1\n")
    digest = hashlib.sha256(b"def judge(): return 1\n").hexdigest()
    check("and listed with its sha256", f"{digest}  brudno_checks.py" in (dest / "PROJECT_LIB").read_text())
    check("and the closing line counts it", "1 project file(s)" in note)

    one_workspace = t / "workspace" / "audit" / "science_context"
    (one_workspace / "lib").mkdir(parents=True)
    check("a project that keeps one workspace has no project code to copy",
          install_lib.install_project_lib(one_workspace, one_workspace / "lib", install_lib.FILES) == "")

    (agent / "lib" / install_lib.FILES[0]).write_text("# would replace the shared result class\n")
    run = subprocess.run([sys.executable, "-c",
                          "import sys; sys.path.insert(0, sys.argv[1]); import install_lib, pathlib; "
                          "install_lib.install_project_lib(pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]), install_lib.FILES)",
                          str(HERE), str(results), str(dest)], capture_output=True, text=True)
    check("a project file named like shared code is refused", run.returncode != 0 and "rename" in run.stderr)
    check("and the shared file in the results is left as it was",
          not (dest / install_lib.FILES[0]).exists()
          or "would replace" not in (dest / install_lib.FILES[0]).read_text())

print(f"\n{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
