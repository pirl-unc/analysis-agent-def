#!/usr/bin/env python3
"""Validate every audit.yaml under an audit subtree and rewrite its index.md.

Usage:
  validate_result.py <project> [--schema /contract/schemas/audit-result.schema.yaml]
  validate_result.py <results folder> [--schema ...]

Given the project root (the folder holding contract.lock.yaml), the results folder is the
contract's answer for it (lib/project_paths.py): <project>/workspace/audit/statistics, or
<project>/statistics/output where every agent has a folder. A results folder given directly,
as before, is used as it is.

Each <ID>/audit.yaml is validated against the contract's audit-result schema and
against two rules of audit_contract.md ("Transformation verifier", shared by every verifier) that the schema
cannot express:

  - every check records its `method`;
  - a check whose method is `same_implementation` may not be PASS, because a rerun
    of the same code shows determinism, not that the declared operation was done; a
    statistics result does not use it at all (rule file STA-S04);
  - a figure result records `upstream.transformation.status` and does not use it as
    a reason for NOT_RUN ("Audits are orthogonal");
  - every non-PASS check records its `cause` ("What each status means");
  - in a result written under contract v0.1.40 or later, every check id is
    `S-<subject>-<entry>` with an entry of the statistics catalog ("Catalogs"), no
    entry appears twice, and `robustness` and `falsification` appear only when the
    subject is a `main` inferential claim. Results written before the catalog keep
    their numbered ids;
  - in a result written under contract v0.1.41 or later, the entries asked of every
    claim (`numbers`, `evidence`) are present: the `evidence` entry (the artifact is
    what it declares) is asked of descriptive claims too, and a disagreement is a
    check, never a limitation. An entry whose status is NOT_APPLICABLE counts as
    asked and carries no cause; it sits among `checks` like every other check, and a
    result written before that keeps it in a top-level `not_applicable` list, which is
    read here too so a stored result stays valid.

index.md then gets one line per subject: ID, status, evaluated_at, audit_id. The
status is the library's roll-up of the stored checks (`rollup()`); where the result
stored another status under an earlier roll-up (a PASS over a NOT_RUN `numbers`,
before 2026-10-16), the line says so. No stored result is rewritten.
Exit code 1 when any result fails; index.md is still rewritten from the valid ones.
"""

import argparse
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from statistics_result import (ASKED_OF_EVERY, CATALOG, CATALOG_SINCE, EVIDENCE_SINCE,  # noqa: E402
                               MAIN_INFERENTIAL_ONLY, PREFIX, contract_version_tuple, is_main_inferential,
                               results_dir, rollup)


def catalog_problems(doc):
    """Check ids name a catalog entry once each (audit_contract.md, "Catalogs")."""
    if doc.get("audit_type") != "statistics":
        return []
    version = contract_version_tuple((doc.get("contract") or {}).get("version", "0"))
    if version < CATALOG_SINCE:
        return []
    out, seen = [], set()
    subject = (doc.get("subjects") or [{}])[0]
    prefix = f"{PREFIX}-{subject.get('id')}-"
    for i, check in enumerate((doc.get("checks") or []) + (doc.get("not_applicable") or [])):
        cid = str(check.get("check_id", f"checks[{i}]"))
        if not cid.startswith(prefix):
            out.append(f"{cid}: a check id is {prefix}<entry>")
            continue
        entry = cid[len(prefix):]
        if entry not in CATALOG:
            out.append(f"{cid}: '{entry}' is not an entry of the statistics catalog ({', '.join(CATALOG)})")
        elif entry in seen:
            out.append(f"{cid}: entry '{entry}' appears twice; one check per entry")
        elif entry in MAIN_INFERENTIAL_ONLY and not is_main_inferential(subject):
            out.append(f"{cid}: '{entry}' is asked of main inferential claims only; the subject is "
                       f"{subject.get('importance')} {subject.get('kind')}")
        seen.add(entry)
    if version >= EVIDENCE_SINCE:
        for entry in ASKED_OF_EVERY:
            if entry not in seen:
                out.append(f"{prefix}{entry}: missing; '{entry}' is asked of every claim, descriptive ones too")
    return out


def contract_problems(doc):
    """Rules from audit_contract.md that the schema leaves open."""
    out = catalog_problems(doc)
    for i, check in enumerate(doc.get("checks") or []):
        cid = check.get("check_id", f"checks[{i}]")
        method = check.get("method")
        if not method:
            out.append(f"{cid}: no method; every check records how it reached its observation")
        elif method == "same_implementation" and doc.get("audit_type") == "statistics":
            out.append(f"{cid}: method same_implementation is not used by the statistics audit; "
                       "rerunning the project's script shows determinism, not support")
        elif method == "same_implementation" and check.get("status") == "PASS":
            out.append(f"{cid}: method same_implementation supports at most WARN, not PASS")
        if check.get("status") == "NOT_RUN" and "transformation" in (check.get("description") or "").lower():
            out.append(f"{cid}: NOT_RUN must not be justified by the transformation audit; audits are orthogonal")
    if doc.get("audit_type") == "figure":
        up = (doc.get("upstream") or {}).get("transformation") or {}
        version = contract_version_tuple((doc.get("contract") or {}).get("version", "0"))
        if version >= (0, 1, 21) and not up.get("status"):
            out.append("upstream.transformation.status: missing; the figure audit records the transformation status it read")
    for i, check in enumerate(doc.get("checks") or []):
        if check.get("status") not in ("PASS", "NOT_APPLICABLE") and not check.get("cause"):
            out.append(f"{check.get('check_id', f'checks[{i}]')}: a non-PASS check records its cause")
        if check.get("status") == "NOT_APPLICABLE":
            cid = check.get("check_id", f"checks[{i}]")
            if not str(check.get("observed") or "").strip():
                out.append(f"{cid}: a NOT_APPLICABLE check records its reason in `observed`")
            if check.get("cause"):
                out.append(f"{cid}: a NOT_APPLICABLE check records no cause; nothing was examined, "
                           "so nothing fell short")
    for i, item in enumerate(doc.get("not_applicable") or []):
        cid = item.get("check_id", f"not_applicable[{i}]")
        if item.get("status") != "NOT_APPLICABLE" or not str(item.get("reason") or "").strip():
            out.append(f"{cid}: a not_applicable entry has status NOT_APPLICABLE and its reason")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("subtree", type=Path, help="the project root, or the results folder itself")
    ap.add_argument("--schema", type=Path,
                    default=Path("/contract/schemas/audit-result.schema.yaml"))
    ap.add_argument("--title", default="Statistics audits")
    args = ap.parse_args()
    if (args.subtree / "contract.lock.yaml").exists():
        args.subtree = results_dir(args.subtree)

    validator = Draft202012Validator(yaml.safe_load(args.schema.read_text()))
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
        status = rollup(doc.get("checks") or [])
        if status != doc["status"]:
            status += f" (stored {doc['status']} under the earlier roll-up)"
        rows.append((result.parent.name, status, doc.get("evaluated_at", ""),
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
