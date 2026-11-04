#!/usr/bin/env python3
"""Validate every audit.yaml under an audit subtree and rewrite its index.md.

Usage:
  validate_result.py <project> [--schema /contract/schemas/audit-result.schema.yaml]

<project> is the project root (it holds contract.lock.yaml); the results folder is
resolved from it (`repro_result.where()`). A results folder given directly, the form
the rule file names, is read as it is.

Each <ID>/audit.yaml is validated against the contract's audit-result schema and
against two rules of audit_contract.md ("Transformation verifier", shared by every verifier) that the schema
cannot express:

  - every check records its `method`;
  - a check whose method is `same_implementation` may not be PASS, because a rerun
    of the same code shows determinism, not that the declared operation was done;
  - a figure result records `upstream.transformation.status` and does not use it as
    a reason for NOT_RUN ("Audits are orthogonal");
  - every non-PASS check records its `cause` ("What each status means");
  - a check that records a `workaround` (outputs obtained only after a script was
    edited or a step invoked by hand) is FAIL (D-64);
  - in a result written under contract 0.1.40 or later, every check id is a
    catalog entry for its subject, `P-<ID>-<entry>` or `P-<ID>-lineage-<input>`,
    asked once ("Catalogs", Reproducibility). Results written under an earlier
    contract keep their numbered ids.

index.md then gets one line per subject: ID, status, evaluated_at, audit_id.
Exit code 1 when any result fails; index.md is still rewritten from the valid ones.
"""

import argparse
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import repro_result as rr  # noqa: E402
from repro_result import CATALOG_SINCE, check_id_problem, contract_version_tuple, results_dir  # noqa: E402


def catalog_problems(doc):
    """Check ids against the catalog, for a result written under a contract that has one."""
    if contract_version_tuple((doc.get("contract") or {}).get("version")) < CATALOG_SINCE:
        return []
    subjects = doc.get("subjects") or [{}]
    subject_id = str((subjects[0] or {}).get("id", ""))
    out, seen = [], set()
    for i, check in enumerate(doc.get("checks") or []):
        cid = check.get("check_id", f"checks[{i}]")
        problem = check_id_problem(subject_id, cid)
        if problem:
            out.append(problem)
        elif cid in seen:
            out.append(f"{cid}: asked twice; a catalog entry is asked once per subject")
        seen.add(cid)
    return out


def contract_problems(doc):
    """Rules from audit_contract.md that the schema leaves open."""
    out = catalog_problems(doc)
    for i, check in enumerate(doc.get("checks") or []):
        cid = check.get("check_id", f"checks[{i}]")
        method = check.get("method")
        if not method:
            out.append(f"{cid}: no method; every check records how it reached its observation")
        elif method == "same_implementation" and check.get("status") == "PASS":
            out.append(f"{cid}: method same_implementation supports at most WARN, not PASS")
        if check.get("status") == "NOT_RUN" and "transformation" in (check.get("description") or "").lower():
            out.append(f"{cid}: NOT_RUN must not be justified by the transformation audit; audits are orthogonal")
    if doc.get("audit_type") == "figure":
        up = (doc.get("upstream") or {}).get("transformation") or {}
        version = tuple(int(x) for x in str((doc.get("contract") or {}).get("version", "0")).lstrip("v").split(".") if x.isdigit())
        if version >= (0, 1, 21) and not up.get("status"):
            out.append("upstream.transformation.status: missing; the figure audit records the transformation status it read")
    for i, check in enumerate(doc.get("checks") or []):
        cid = check.get("check_id", f"checks[{i}]")
        if check.get("status") != "PASS" and not check.get("cause"):
            out.append(f"{cid}: a non-PASS check records its cause")
        if check.get("workaround") and check.get("status") != "FAIL":
            out.append(f"{cid}: outputs obtained only by a workaround are not reproduced by the documented procedure: FAIL, not {check.get('status')} (D-64)")
    return out


def result_schema():
    """The audit-result schema in the pinned contract, found the way the library finds the
    contract itself (rr.contract_dirs), so a session that points elsewhere than /contract
    (a test fixture, a clone) reads the schema beside the catalog it is already reading."""
    tried = []
    for d in rr.contract_dirs():
        for s in (d / "schemas" / "audit-result.schema.yaml",
                  d / "contract" / "schemas" / "audit-result.schema.yaml"):
            tried.append(s)
            if s.is_file():
                return s
    raise SystemExit("no audit-result schema under " + ", ".join(str(s) for s in tried) +
                     "; pass --schema")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("project", type=Path, help="the project root, or its results folder")
    ap.add_argument("--schema", type=Path, default=None,
                    help="the contract's audit-result schema; by default the one in the pinned "
                         "contract this agent's library finds")
    ap.add_argument("--title", default="Reproducibility audits")
    args = ap.parse_args()
    args.subtree = results_dir(args.project) if (args.project / "contract.lock.yaml").exists() else args.project

    schema = args.schema or result_schema()
    validator = Draft202012Validator(yaml.safe_load(schema.read_text()))
    rows, errors = [], 0
    for result in sorted(args.subtree.glob("*/audit.yaml")):
        doc = yaml.safe_load(result.read_text())
        problems = [("/".join(str(x) for x in p.path) or "<root>", p.message)
                    for p in sorted(validator.iter_errors(doc), key=lambda e: list(e.path))]
        problems += [("checks", msg) for msg in contract_problems(doc)]
        if problems:
            errors += 1
            for where, message in problems:
                print(f"{result}: {where}: {message}")
            continue
        rows.append((result.parent.name, doc["status"], doc.get("evaluated_at", ""),
                     doc["audit_id"]))

    lines = [f"# {args.title}", "",
             "One line per subject; the current result is `<ID>/audit.yaml`.", "",
             "| Subject | Status | Evaluated | Audit ID |", "|---|---|---|---|"]
    lines += [f"| {sid} | {st} | {ev} | {aid} |" for sid, st, ev, aid in rows]
    (args.subtree / "index.md").write_text("\n".join(lines) + "\n")
    print(f"{len(rows)} valid result(s), {errors} invalid; wrote {args.subtree / 'index.md'}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
