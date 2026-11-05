#!/usr/bin/env python3
"""Is a chain step current, or must its script run again?

    python3 tools/step_current.py <project or workspace> <script>     # e.g. scripts/08_structure.R
    python3 tools/step_current.py <project or workspace> --all

A step is current when every artifact and figure whose manifest names the script
in generated_by.script has: its output file present with the manifest's checksum;
every input (artifact manifest) or source (figure manifest) with the checksum the
manifest recorded; and generated_by.code.script_sha256 and each sourced file's
sha256 equal to the files now (reproducibility.md, "When a step runs again"). A
script no manifest names, or a manifest without generated_by.code, is not current.
Exit 0 when current, 1 when not (the first reason is printed), 2 on a usage error.
The argument is resolved through tools/paths.py, so a project root of either shape
or the analysis agent's workspace reads the same manifests; --all on a workspace that
holds no manifest naming a script is not current, and says where it looked.
"""
import argparse
import hashlib
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paths  # noqa: E402


def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


VERIFY = False


def unchanged(path, rec):
    """True when the manifest's recorded size and modification time equal the file's now (checksum trusted)."""
    if VERIFY or not rec.get("size_bytes") or not rec.get("modified_at"):
        return False
    st = path.stat()
    if st.st_size != rec["size_bytes"]:
        return False
    return time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime(st.st_mtime)) == str(rec["modified_at"])


def matches(path, rec):
    """Does the file still have the checksum the manifest recorded? Cheap when size and time agree."""
    return unchanged(path, rec) or sha256(path) == rec.get("sha256")


def manifests(ws):
    for sub in ("artifacts", "figures"):
        for mf in sorted((ws / sub).glob("*/manifest.yaml")):
            try:
                m = yaml.safe_load(mf.read_text()) or {}
            except yaml.YAMLError:
                continue
            yield mf, m


def script_key(ws, mf, script):
    """The script path normalised to the workspace: manifests write it relative to their directory."""
    p = (mf.parent / script).resolve()
    try:
        return p.relative_to(ws.resolve()).as_posix()
    except ValueError:
        return p.as_posix()


def reasons(ws, mf, m):
    sid = m.get("artifact_id") or m.get("figure_id") or mf.parent.name
    code = (m.get("generated_by") or {}).get("code")
    if not code or not code.get("script_sha256"):
        yield f"{sid}: manifest records no code checksums (written before they were recorded)"
        return
    script = (m.get("generated_by") or {}).get("script")
    sp = (mf.parent / script).resolve()
    if not sp.exists():
        yield f"{sid}: script {script} not found"
        return
    if sha256(sp) != code["script_sha256"]:
        yield f"{sid}: script {script} changed"
    for src in code.get("sourced") or []:
        p = (sp.parent / src["path"]).resolve() if not Path(src["path"]).is_absolute() else Path(src["path"])
        if not p.exists():
            yield f"{sid}: sourced file {src['path']} not found"
        elif sha256(p) != src["sha256"]:
            yield f"{sid}: sourced file {src['path']} changed"
    outs = [m["output"]] if isinstance(m.get("output"), dict) else (m.get("outputs") or [])
    for o in outs:
        p = mf.parent / o["path"]
        if not p.exists():
            yield f"{sid}: output {o['path']} missing"
        elif not matches(p, o):
            yield f"{sid}: output {o['path']} does not match its manifest (unfinished or edited)"
    for key in ("inputs", "sources"):
        for r in m.get(key) or []:
            if not isinstance(r, dict) or not r.get("path"):
                continue
            p = mf.parent / r["path"]
            if not p.exists():
                yield f"{sid}: {key[:-1]} {r['path']} missing"
            elif r.get("sha256") and not matches(p, r):
                yield f"{sid}: {key[:-1]} {r['path']} changed since this output was made"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project", type=Path)
    ap.add_argument("script", nargs="?")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--verify", action="store_true", help="hash every file even when size and time are unchanged")
    a = ap.parse_args()
    global VERIFY
    VERIFY = a.verify
    ws = paths.workspace(a.project)
    if not a.script and not a.all:
        ap.error("give a script or --all")
    by_script = {}
    for mf, m in manifests(ws):
        script = (m.get("generated_by") or {}).get("script")
        if script:
            by_script.setdefault(script_key(ws, mf, script), []).append((mf, m))
    if a.all:
        # No manifest at all is a workspace the tool was not pointed at, not a project
        # whose every step is current: say so and fail, rather than print nothing and pass.
        if not by_script:
            print(f"NOT current: no artifact or figure manifest names a script under {ws}")
            return 1
        worst = 0
        for key in sorted(by_script):
            why = next((r for mf, m in by_script[key] for r in reasons(ws, mf, m)), None)
            print(f"{'current    ' if why is None else 'NOT current'} {key}" + (f"  ({why})" if why else ""))
            worst = worst or (1 if why else 0)
        return worst
    want = (ws / a.script).resolve()
    try:
        want = want.relative_to(ws.resolve()).as_posix()
    except ValueError:
        want = want.as_posix()
    entries = by_script.get(want)
    if not entries:
        print(f"NOT current: no manifest names {a.script}")
        return 1
    why = next((r for mf, m in entries for r in reasons(ws, mf, m)), None)
    if why:
        print(f"NOT current: {why}")
        return 1
    print(f"current: {a.script} ({len(entries)} output(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
