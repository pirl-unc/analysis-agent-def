#!/usr/bin/env python3
"""Validate every audit.yaml under an audit subtree and rewrite its index.md.

Usage:
  validate_result.py /project [--schema SCHEMA]
  validate_result.py --results DIR [--schema SCHEMA]

The results folder is the one the pinned contract names for this auditor
(tools/project_paths.py); --results names one directly, as a test does for a
tree of results outside any project. The schema defaults to the contract's
schemas/audit-result.schema.yaml.

Each <ID>/audit.yaml is validated against the contract's audit-result schema and
against three rules of audit_contract.md that the schema cannot express:

  - every check records its `method` ("Transformation verifier");
  - a check whose method is `same_implementation` may not be PASS, because a rerun
    of the same code shows determinism, not that the declared operation was done;
  - every check id is `T-<subject>-<entry>` with the entry in the transformation
    fidelity catalog ("Catalogs", contract v0.1.40, `source` added v0.1.42):
    inputs, step-<n>, shape, counts, sample, population, summary, code, source;
    and no id repeats within a result. A result written under an earlier
    contract keeps its serial ids, as the contract says results written before
    the catalog do;
  - under the catalog, a result holds its `inputs` check (Stage 1) and its `code`
    check (Stage 3): a pass that ran recompute.R but not stage3.R otherwise
    validates with the code reading silently absent;
  - the result's `status` is the one its checks give (FAIL > WARN > NOT_RUN >
    PASS), as audit_overall_status() computes it, so a hand edit of one check
    cannot leave the headline status behind.

index.md then gets one line per subject: ID, status, evaluated_at, audit_id.
Exit code 1 when any result fails; index.md is still rewritten from the valid ones.
"""

import argparse
import re
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).resolve().parent))
import project_paths  # noqa: E402

# The catalog's entries (audit_contract.md, "Catalogs", Transformation fidelity),
# and the contract version that introduced it. `source` (Stage 4, once per
# chain) was added in v0.1.42, `precision` (every stored rounding declared) in v0.1.57.
CATALOG = ("inputs", "shape", "counts", "sample", "population", "summary", "code", "precision", "source")
STEP_ENTRY = re.compile(r"^step-[1-9][0-9]*$")
CATALOG_SINCE = (0, 1, 40)
# Entries every result under the catalog holds: Stage 1 and Stage 3.
REQUIRED = ("inputs", "code")


def contract_version(doc):
    """The (major, minor, patch) tuple of the contract a result records; None when unreadable."""
    m = re.match(r"^v?(\d+)\.(\d+)\.(\d+)", str((doc.get("contract") or {}).get("version", "")))
    return tuple(int(x) for x in m.groups()) if m else None


def catalog_problems(doc):
    """Every check id names the result's subject and a catalog entry, once."""
    version = contract_version(doc)
    if version is None or version < CATALOG_SINCE:
        return []
    subjects = doc.get("subjects") or []
    subject = str(subjects[0].get("id", "")) if subjects else ""
    prefix = f"T-{subject}-"
    out, seen = [], set()
    for i, check in enumerate(doc.get("checks") or []):
        cid = str(check.get("check_id", f"checks[{i}]"))
        if not cid.startswith(prefix):
            out.append(f"{cid}: a check id is T-<subject>-<entry>; the subject here is {subject}")
            continue
        entry = cid[len(prefix):]
        if entry not in CATALOG and not STEP_ENTRY.match(entry):
            out.append(f"{cid}: entry '{entry}' is not in the transformation fidelity catalog "
                       f"({', '.join(CATALOG)}, step-<n>)")
        elif cid in seen:
            out.append(f"{cid}: repeated; an entry is asked once per subject (step-<n> once per step)")
        seen.add(cid)
    for entry in REQUIRED:
        if f"{prefix}{entry}" not in seen:
            out.append(f"{prefix}{entry}: absent; every result holds its {entry} check")
    return out


def overall_status(checks):
    """FAIL > WARN > NOT_RUN > PASS, as lib/audit_helpers.R's audit_overall_status();
    a NOT_APPLICABLE check is absent from the rollup."""
    s = [c.get("status") for c in checks if c.get("status") != "NOT_APPLICABLE"]
    if "FAIL" in s:
        return "FAIL"
    if "WARN" in s:
        return "WARN"
    if not s or all(x == "NOT_RUN" for x in s):
        return "NOT_RUN"
    return "PASS"


def contract_problems(doc):
    """Rules from audit_contract.md that the schema leaves open."""
    out = []
    for i, check in enumerate(doc.get("checks") or []):
        cid = check.get("check_id", f"checks[{i}]")
        method = check.get("method")
        if not method:
            out.append(f"{cid}: no method; every check records how it reached its observation")
        elif method == "same_implementation" and check.get("status") == "PASS":
            out.append(f"{cid}: method same_implementation supports at most WARN, not PASS")
    checks = [c for c in (doc.get("checks") or []) if isinstance(c, dict)]
    if checks and doc.get("status") != overall_status(checks):
        out.append(f"status {doc.get('status')} is not the {overall_status(checks)} its checks give")
    return out + catalog_problems(doc)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("project", type=Path, nargs="?")
    ap.add_argument("--results", type=Path,
                    help="validate this folder of results instead of the project's")
    ap.add_argument("--schema", type=Path,
                    default=project_paths.contract_dir() / "schemas" / "audit-result.schema.yaml")
    args = ap.parse_args()
    if (args.project is None) == (args.results is None):
        ap.error("give the project path or --results, not both or neither")
    args.subtree = args.results or Path(project_paths.resolve(args.project)["results"])

    validator = Draft202012Validator(yaml.safe_load(args.schema.read_text()))
    rows, errors = [], 0
    for result in sorted(args.subtree.glob("*/audit.yaml")):
        doc = yaml.safe_load(result.read_text())
        if not isinstance(doc, dict):
            errors += 1
            print(f"{result}: <root>: not a YAML mapping")
            continue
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

    lines = ["# Transformation fidelity audits", "",
             "One line per subject; the current result is `<ID>/audit.yaml`.", "",
             "| Subject | Status | Evaluated | Audit ID |", "|---|---|---|---|"]
    lines += [f"| {sid} | {st} | {ev} | {aid} |" for sid, st, ev, aid in rows]
    (args.subtree / "index.md").write_text("\n".join(lines) + "\n")
    print(f"{len(rows)} valid result(s), {errors} invalid; wrote {args.subtree / 'index.md'}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
