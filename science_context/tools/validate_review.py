#!/usr/bin/env python3
"""Validate a project's review.yaml against the contract's scientific-context-review schema.

Usage:
  validate_review.py <project> [--schema /contract/schemas/scientific-context-review.schema.yaml]

The review is the one in the project's results folder, which the pinned contract
names (`review_result.locate()`): workspace/scientific_context/ in a project with one
workspace, science_context/output/ in a project with a folder per agent. The schema
defaults to the one in that contract.

Beyond the schema, the rules of audit_contract.md ("Scientific Context Review") and
of the rule file:

  - every stated claim in claims.yaml has exactly one assessment, and no assessment
    names a claim that is not stated (a withdrawn or superseded claim is not reviewed);
  - every figure and artifact a stated claim cites is recorded under `figures` or
    `artifacts` (contract 0.1.43 added `artifacts`);
  - the review is of the current claims file (its recorded checksum matches) and each
    assessment quotes its claim's current statement;
  - the contract recorded is the one the project's lock pins, when the lock is readable;
  - the summary is not empty;
  - no statement repeats a paragraph (a carried-forward text appended twice);
  - a reference's `evidence` path, when given, exists under evidence/ and stays there.

Exit code 1 when the review is invalid or missing.
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import review_result  # noqa: E402
from review_result import claims_path, locate, repeated_paragraphs, sha256_of  # noqa: E402


def problems(doc, project):
    out = []
    subtree = Path(locate(project)["results"])
    assessments = doc.get("assessments") or []
    claims_file = claims_path(project)
    if claims_file.exists():
        claims = (yaml.safe_load(claims_file.read_text()) or {}).get("claims") or []
        stated = {c["claim_id"]: c for c in claims if c.get("status", "stated") == "stated"}
        assessed = {a.get("claim_id") for a in assessments}
        for cid in sorted(set(stated) - assessed):
            out.append(f"stated claim {cid} has no assessment")
        for cid in sorted(assessed - set(stated)):
            out.append(f"assessment names {cid}, which is not a stated claim")
        for key, prefix in (("figures", "F"), ("artifacts", "A")):
            listed = {r.get("id") for r in doc.get(key) or []}
            cited = {e.get("id", "") for c in stated.values() for e in c.get("evidence") or []}
            for sid in sorted(x for x in cited if x.startswith(prefix) and x not in listed):
                out.append(f"{sid} is cited by a stated claim but not recorded under {key}")
        recorded = (doc.get("claims_file") or {}).get("sha256")
        if recorded and recorded != sha256_of(claims_file):
            out.append("claims_file.sha256 is not the current claims.yaml: the review is of an earlier claims file")
        for a in assessments:
            c = stated.get(a.get("claim_id"))
            if c is not None and str(a.get("claim", "")).strip() != str(c.get("statement", "")).strip():
                out.append(f"{a.get('claim_id')}: `claim` is not the current statement in claims.yaml")
    for cid, n in sorted(Counter(a.get("claim_id") for a in assessments).items()):
        if n > 1:
            out.append(f"{cid} has {n} assessments")
    lock = lock_contract(project)
    if lock and {k: str(lock.get(k)) for k in ("version", "commit")} != {k: str((doc.get("contract") or {}).get(k)) for k in ("version", "commit")}:
        out.append(f"contract {doc.get('contract')} is not the one the lock pins ({lock.get('version')}, {lock.get('commit')})")
    if not str(doc.get("summary") or "").strip():
        out.append("summary is empty")
    for a in assessments:
        for p in repeated_paragraphs(a.get("statement")):
            out.append(f"{a.get('claim_id')}: statement repeats a paragraph: {p[:80]!r}")
        for r in a.get("references") or []:
            ev = r.get("evidence")
            if not ev:
                continue
            path = evidence_path(subtree, ev)
            if (subtree / "evidence").resolve() not in path.resolve().parents:
                out.append(f"{a.get('claim_id')}: reference evidence {ev} lies outside evidence/")
            elif not path.exists():
                out.append(f"{a.get('claim_id')}: reference evidence {ev} does not exist under evidence/")
    return out


def lock_contract(project):
    """The contract block of the project's lock, or None when the lock cannot be read (stale bind)."""
    try:
        return (yaml.safe_load((project / "contract.lock.yaml").read_text()) or {}).get("contract")
    except OSError:
        return None


def evidence_path(subtree, ev):
    """The file a reference's `evidence` names: `evidence/<file>` or a bare `<file>`, both under evidence/."""
    rel = ev[len("evidence/"):] if ev.startswith("evidence/") else ev
    return subtree / "evidence" / rel


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project", type=Path, help="the project root, /project")
    ap.add_argument("--schema", type=Path, default=review_result.CONTRACT_DIR / "schemas" / "scientific-context-review.schema.yaml")
    a = ap.parse_args()
    project = a.project.resolve()
    try:
        subtree = Path(locate(project)["results"])
    except RuntimeError as e:
        sys.exit(str(e))
    path = subtree / "review.yaml"
    if not path.exists():
        sys.exit(f"no review.yaml under {subtree}")
    schema = yaml.safe_load(a.schema.read_text())
    doc = yaml.safe_load(path.read_text()) or {}
    errors = [f"schema: {e.json_path}: {e.message}" for e in Draft202012Validator(schema).iter_errors(doc)]
    errors += problems(doc, project)
    for e in errors:
        print(f"FAIL {e}")
    if errors:
        sys.exit(1)
    print(f"PASS {path}: {len(doc.get('assessments') or [])} assessment(s), review {doc.get('review_id')}")


if __name__ == "__main__":
    main()
