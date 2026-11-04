#!/usr/bin/env python3
"""The project's subjects for this audit, in one table.

    python3 tools/list_subjects.py <project> [--yaml]

`PROJECT` first: the repository's HEAD, whether the working tree is clean (a clone
of a dirty tree is a WARN on runnability, since nobody else could obtain that
state), the run instructions found (`scripts/run_chain.sh`, a README section),
and whether the current `PROJECT` result exists. Then every artifact and figure:
whether the script its manifest's `generated_by.code` records still has that
checksum in the project (the code on disk is the code that made the output; a
clone of HEAD then reruns the same code), the image it records and whether its
`software_sha256` matches the lock's, and
whether the current reproduction result is missing or stale, by the contract's
rule (`audit_contract.md`, "The audit view"): the output checksum in the manifest
differs from the one the result recorded, or the manifest's `created_at` is later
than the result's `evaluated_at` (the script ran again; the output may be
byte-identical, but the result says nothing about the manifest as it is now).
"""
import argparse
import subprocess
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from repro_result import current_result, manifest_outputs, run_identity, sha256_of, workspace_dir  # noqa: E402


def git(path, *args):
    r = subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project")
    ap.add_argument("--yaml", action="store_true")
    a = ap.parse_args()
    project = Path(a.project).resolve()
    ws = workspace_dir(project)
    lock = yaml.safe_load((project / "contract.lock.yaml").read_text()) or {}
    lock_sw = (lock.get("image") or {}).get("software_sha256")
    head = git(project, "rev-parse", "--short", "HEAD")
    dirty = git(project, "status", "--short")
    instructions = [p.relative_to(project).as_posix() for p in (ws / "scripts" / "run_chain.sh", ws / "README.md", project / "README.md")
                    if p.exists()]
    proj = {"subject": "PROJECT", "head": head, "clean": (dirty == "") if dirty is not None else None,
            "instructions": instructions, "result": (current_result(project, "PROJECT") or {}).get("status")}
    rows = []
    for sub in ("artifacts", "figures"):
        for d in sorted((ws / sub).glob("*")):
            if not d.is_dir() or not (d / "manifest.yaml").exists():
                continue
            m = yaml.safe_load((d / "manifest.yaml").read_text()) or {}
            sid = d.name.split("_")[0]
            gb = m.get("generated_by") or {}
            code = gb.get("code") or {}
            script = gb.get("script")
            script_path = (d / script).resolve() if script else None
            code_current = None
            if script_path and script_path.exists() and code.get("script_sha256"):
                code_current = sha256_of(script_path) == code["script_sha256"]
            img = gb.get("image") or {}
            outs = manifest_outputs(m)
            old = current_result(project, sid)
            recorded = ((old or {}).get("subjects") or [{}])[0].get("sha256")
            # The same string comparison the contract's audit_view.py makes: both stamps are
            # written in the one format the contract prescribes, so the text order is the time order.
            created, evaluated = str(m.get("created_at") or ""), str((old or {}).get("evaluated_at") or "")
            output_changed = bool(outs) and recorded != outs[0].get("sha256")
            rerun_since = bool(created) and bool(evaluated) and created > evaluated
            # The same identity as the current result recorded: the rerun would repeat
            # that result; a new result cites it instead of running (D-50).
            old_ident = ((old or {}).get("subjects") or [{}])[0].get("run_identity")
            unchanged_since = (old or {}).get("audit_id") if old_ident and old_ident == run_identity(m) else None
            rows.append({"subject": sid, "kind": sub[:-1], "script": Path(script).name if script else None,
                         "code_current": code_current,
                         "image": f"{img.get('name', '?')} {img.get('version', '?')}" if img else None,
                         "software_matches_lock": (img.get("software_sha256") == lock_sw) if img.get("software_sha256") and lock_sw else None,
                         "result": (old or {}).get("status"),
                         "needs_audit": old is None or output_changed or rerun_since,
                         "unchanged_since": unchanged_since,
                         "stale_reason": None if old is None else "output changed" if output_changed
                         else "manifest rewritten since the result" if rerun_since else None})
    if a.yaml:
        print(yaml.safe_dump({"project": proj, "subjects": rows}, sort_keys=False))
        return
    print(f"PROJECT  HEAD {proj['head']}  tree {'clean' if proj['clean'] else 'DIRTY' if proj['clean'] is False else '?'}  "
          f"instructions {', '.join(proj['instructions']) or 'none found'}  result {proj['result'] or '-'}")
    print(f"\n{'subject':8s} {'kind':9s} {'script':28s} {'code':8s} {'image':16s} {'sw=lock':8s} {'result':8s}")
    for r in rows:
        mark = "=" if r["needs_audit"] and r["unchanged_since"] else "*" if r["needs_audit"] else ""
        sw = "" if r["software_matches_lock"] is None else ("yes" if r["software_matches_lock"] else "NO")
        code = "" if r["code_current"] is None else ("same" if r["code_current"] else "CHANGED")
        print(f"{r['subject']:8s} {r['kind']:9s} {r['script'] or '-':28s} {code:8s} {r['image'] or '-':16s} {sw:8s} {(r['result'] or '-') + mark:8s}")
    # The = count follows the mark: a subject whose current result is not stale carries no mark
    # whether or not its run identity is the recorded one.
    n = sum(1 for r in rows if r["needs_audit"])
    n_eq = sum(1 for r in rows if r["needs_audit"] and r["unchanged_since"])
    print(f"\n{len(rows)} subject(s); {n} marked * (no current result, the output changed since, or the manifest "
          f"was rewritten since: {sum(1 for r in rows if r['stale_reason'] == 'output changed')} changed, "
          f"{sum(1 for r in rows if r['stale_reason'] == 'manifest rewritten since the result')} rewritten); "
          f"{n_eq} of them marked = instead (same inputs, outputs, code, image, "
          f"parameters and seed as the current result: cite it, do not rerun); "
          f"{sum(1 for r in rows if r['code_current'] is False)} whose recorded script changed since; "
          f"{sum(1 for r in rows if r['software_matches_lock'] is None)} with no software record to compare.")


if __name__ == "__main__":
    main()
