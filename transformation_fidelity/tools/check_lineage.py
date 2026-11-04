#!/usr/bin/env python3
"""List a project's artifacts and figures in dependency order and check their checksums.

Usage:
  check_lineage.py PROJECT              # every subject
  check_lineage.py PROJECT --subject A07 [--subject F06]

For each subject the tool reads manifest.yaml, resolves every declared input
(artifacts: `inputs`; figures: `sources`) and the declared output (artifacts:
`output`; figures: `outputs`), and compares each file's SHA-256 with the recorded
one. Paths in a manifest are relative to the subject directory; an absolute /data/...
path from before contract v0.1.14 is tried as given, then under the workspace's data/.

The workspace (where artifacts/ and figures/ are) and the results folder are the
ones the pinned contract names for this auditor (tools/project_paths.py):
<project>/workspace and workspace/audit/transforms in a single-workspace
project, analysis/output and transformation_fidelity/output in one with a folder
per agent.

Output is one line per file:

  A07  input   A06  ../A06_qc_filtered/data.rds  OK
  A07  output       data.rds                     OK

then one line per subject saying what the manifest declares for Stage 2:

  A08  steps         3 declared: normalize, log, standardize
  F20  steps         1 filter, 2 transforms; 3 without a kind

then one line per subject on the state of its transformation result under
<results>/<ID>/audit.yaml, a `*` marking a subject the audit
must take again (audit_contract.md, "The audit view"):

  A07  result        current  T-A07-20260919T0608
  A08  result   *    stale: output sha256 differs from the result's
  F06  result   *    missing

and a final summary. Exit code 1 when any file is missing or differs. A subject
without declared steps, or with steps that lack a `kind`, is still valid under
the contract; it is reported so the audit records the WARN check the contract
requires and derives the steps from the description instead.

This is the deterministic part of Stage 1 of the audit. It is a candidate for the
contract's tools/validate_project.py once it has run against more than one project.
"""

import argparse
import datetime as dt
import hashlib
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import project_paths  # noqa: E402


def sha256_of(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def load_subjects(workspace):
    """Return {id: {"kind", "dir", "manifest"}} for every artifact and figure."""
    subjects = {}
    for kind, sub, key in (("artifact", "artifacts", "artifact_id"),
                           ("figure", "figures", "figure_id")):
        base = workspace / sub
        if not base.is_dir():
            continue
        for d in sorted(base.iterdir()):
            mf = d / "manifest.yaml"
            if not mf.is_file():
                continue
            m = yaml.safe_load(mf.read_text()) or {}
            sid = m.get(key) or d.name.split("_", 1)[0]
            subjects[sid] = {"kind": kind, "dir": d, "manifest": m}
    return subjects


def declared_inputs(subject):
    m = subject["manifest"]
    entries = m.get("inputs" if subject["kind"] == "artifact" else "sources") or []
    return [e for e in entries if isinstance(e, dict) and e.get("path")]


def declared_outputs(subject):
    m = subject["manifest"]
    if subject["kind"] == "artifact":
        out = m.get("output")
        return [out] if isinstance(out, dict) and out.get("path") else []
    return [o for o in (m.get("outputs") or []) if isinstance(o, dict) and o.get("path")]


def declared_steps(subject):
    """Steps the manifest declares: artifacts in operation.steps, figures in
    filters and transforms. Returns (label, kinds, n_without_kind)."""
    m = subject["manifest"]
    if subject["kind"] == "artifact":
        steps = (m.get("operation") or {}).get("steps") or []
        steps = [s for s in steps if isinstance(s, dict)]
        if not steps:
            return "none declared in operation.steps", [], 0
        kinds = [s.get("kind") for s in steps]
        return f"{len(steps)} declared", kinds, sum(k is None for k in kinds)
    filters = [s for s in (m.get("filters") or []) if isinstance(s, dict)]
    transforms = [s for s in (m.get("transforms") or []) if isinstance(s, dict)]
    if not filters and not transforms:
        return "none declared in filters or transforms", [], 0
    kinds = [s.get("kind") for s in filters + transforms]
    return (f"{len(filters)} filter(s), {len(transforms)} transform(s)",
            kinds, sum(k is None for k in kinds))


def dependency_order(subjects):
    """Artifacts before the subjects that cite them; figures after their sources."""
    order, seen = [], set()

    def visit(sid, stack=()):
        if sid in seen or sid not in subjects:
            return
        if sid in stack:
            raise SystemExit(f"cycle in declared inputs: {' -> '.join(stack + (sid,))}")
        for e in declared_inputs(subjects[sid]):
            dep = e.get("artifact_id")
            if dep:
                visit(dep, stack + (sid,))
        seen.add(sid)
        order.append(sid)

    for sid in sorted(subjects, key=lambda s: (subjects[s]["kind"] != "artifact", s)):
        visit(sid)
    return order


# Manifests written before contract v0.1.14 name the source data as /data/...;
# since then the data are bound at <workspace>/data. Try the old path as given,
# then the new location.
LEGACY_DATA_PREFIX = "/data/"


def resolve_path(declared, subject_dir):
    p = Path(declared)
    if not p.is_absolute():
        return subject_dir / p
    if not p.exists() and declared.startswith(LEGACY_DATA_PREFIX):
        workspace = subject_dir.resolve().parents[1]    # <workspace>/artifacts/<subject>
        return workspace / "data" / declared[len(LEGACY_DATA_PREFIX):]
    return p


def check_file(subject_dir, entry):
    path = resolve_path(entry["path"], subject_dir)
    if not path.is_file():
        return "MISSING", None
    recorded = entry.get("sha256")
    if not recorded:
        return "NO_SHA256", None
    observed = sha256_of(path)
    return ("OK" if observed == recorded else "DIFFERS"), observed


def as_time(value):
    """A timestamp as an aware datetime, None when absent or unreadable. YAML
    loads `...Z` or `...+00:00` as a datetime and `...+0000` as a string, and two
    strings with other offsets or a space for the T do not order as times."""
    if isinstance(value, dt.datetime):
        t = value
    elif isinstance(value, dt.date):
        t = dt.datetime(value.year, value.month, value.day)
    elif value:
        text = str(value).strip().replace("Z", "+00:00")
        try:
            t = dt.datetime.fromisoformat(text)
        except ValueError:
            try:
                t = dt.datetime.strptime(text, "%Y-%m-%dT%H:%M:%S%z")
            except ValueError:
                return None
    else:
        return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def result_state(results, subject, sid):
    """State of the subject's current transformation result: ("current", note),
    ("stale", why) or ("missing", ""). A result is stale when the output checksum
    its manifest lists now differs from the one the result recorded, or when the
    manifest's created_at is later than the result's evaluated_at (a declaration
    fix with byte-identical output); audit_contract.md, "The audit view"."""
    path = results / sid / "audit.yaml"
    if not path.is_file():
        return "missing", ""
    result = yaml.safe_load(path.read_text()) or {}
    recorded = next((s.get("sha256") for s in result.get("subjects") or []
                     if isinstance(s, dict) and s.get("id") == sid), None)
    outputs = declared_outputs(subject)
    current = outputs[0].get("sha256") if outputs else None
    if recorded != current:
        return "stale", "output sha256 differs from the result's"
    created = subject["manifest"].get("created_at")
    evaluated = result.get("evaluated_at")
    c, e = as_time(created), as_time(evaluated)
    if c is not None and e is not None and c > e:
        return "stale", f"manifest created_at {created} is later than evaluated_at {evaluated}"
    return "current", str(result.get("audit_id") or "")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("project", type=Path)
    ap.add_argument("--subject", action="append", default=[],
                    help="audit only this ID (repeatable)")
    args = ap.parse_args()

    where = project_paths.resolve(args.project)
    workspace, results = Path(where["workspace"]), Path(where["results"])
    subjects = load_subjects(workspace)
    if not subjects:
        raise SystemExit(f"no manifests under {workspace}/{{artifacts,figures}}")
    order = dependency_order(subjects)
    wanted = args.subject or order
    unknown = [s for s in wanted if s not in subjects]
    if unknown:
        raise SystemExit(f"unknown subject(s): {', '.join(unknown)}")

    bad = undeclared = to_audit = 0
    for sid in (s for s in order if s in wanted):
        subj = subjects[sid]
        for e in declared_inputs(subj):
            state, observed = check_file(subj["dir"], e)
            bad += state != "OK"
            src = e.get("artifact_id", "")
            print(f"{sid:<6} input   {src:<5} {e['path']:<60} {state}")
            if state == "DIFFERS":
                print(f"{'':<6}         recorded {e['sha256']}\n{'':<6}         observed {observed}")
        for o in declared_outputs(subj):
            state, observed = check_file(subj["dir"], o)
            bad += state != "OK"
            print(f"{sid:<6} output        {o['path']:<60} {state}")
            if state == "DIFFERS":
                print(f"{'':<6}         recorded {o['sha256']}\n{'':<6}         observed {observed}")
        label, kinds, without = declared_steps(subj)
        named = ", ".join(k for k in kinds if k)
        note = f": {named}" if named else ""
        if without:
            note += f"; {without} without a kind"
        undeclared += not kinds or without > 0
        print(f"{sid:<6} steps         {label}{note}")
        state, why = result_state(results, subj, sid)
        mark = " " if state == "current" else "*"
        detail = f"{state}: {why}" if state == "stale" else (f"{state}  {why}" if why else state)
        print(f"{sid:<6} result   {mark}    {detail}")
        to_audit += state != "current"

    print()
    print("dependency order:", " ".join(order))
    print(f"{bad} file(s) missing, without a recorded checksum, or differing")
    print(f"{undeclared} subject(s) without fully declared steps (each earns a WARN check)")
    print(f"{to_audit} subject(s) marked * (result stale or missing)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
