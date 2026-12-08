#!/usr/bin/env python3
"""Checks for tools/lock_paths.py: a lock that names a tool and the image by version
alone resolves on the host, inside a container, and from a lock of the older form."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "tools"))
import lock_paths  # noqa: E402

FAILED = 0


def expect(name, got, want):
    global FAILED
    ok = got == want
    FAILED += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f": got {got!r}, wanted {want!r}"))


os.environ.pop("AGENT_TOOLS", None)
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp) / "agent_work"
    project = root / "analyses" / "P"
    project.mkdir(parents=True)
    (root / "system").mkdir()
    (root / "system" / "config.yaml").write_text(f"root: {root}\n")
    (root / "system" / "tools" / "bcftools" / "versions" / "v1.24").mkdir(parents=True)
    images = root / lock_paths.IMAGES / "v0.1.22"
    images.mkdir(parents=True)
    (images / "agent_r.sif").write_text("")
    (project / "contract.lock.yaml").write_text(
        "tools:\n  bcftools: {version: v1.24}\n  old: {version: v2, path: /elsewhere/old/versions/v2}\n"
        "image: {name: agent_r, version: v0.1.22, file: agent_r.sif}\n")
    want = root / "system" / "tools" / "bcftools" / "versions" / "v1.24"
    expect("on the host, the store is found from config.yaml above the project",
           lock_paths.tool_dir(project, "bcftools"), want)
    expect("the image is found by its version in the machine's image store",
           lock_paths.image_file(project), images / "agent_r.sif")
    expect("a lock of the older form still resolves to its own path",
           lock_paths.tool_dir(project, "old"), Path("/elsewhere/old/versions/v2"))
    moved = Path(tmp) / "moved_store"
    (moved / "bcftools" / "versions" / "v1.24").mkdir(parents=True)
    os.environ["AGENT_TOOLS"] = str(moved)
    expect("inside a container, AGENT_TOOLS names the store",
           lock_paths.tool_dir(project, "bcftools"), moved / "bcftools" / "versions" / "v1.24")
    os.environ.pop("AGENT_TOOLS")
    try:
        lock_paths.tool_dir(project, "samtools")
        expect("a tool the lock does not pin is refused", "resolved", "refused")
    except KeyError:
        expect("a tool the lock does not pin is refused", "refused", "refused")
    if subprocess.run(["which", "Rscript"], capture_output=True).returncode == 0:
        r = subprocess.run(["Rscript", "-e", f"source('{HERE}/tools/lock_paths.R'); "
                            f"cat(lock_tool_dir('{project}', 'bcftools'))"],
                           capture_output=True, text=True)
        expect("the R resolver gives the same directory", r.stdout.strip(), str(want))

print(f"{FAILED} expectation(s) failed")
sys.exit(1 if FAILED else 0)
