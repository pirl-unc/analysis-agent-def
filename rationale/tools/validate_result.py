#!/usr/bin/env python3
"""Validate every audit.yaml in the rationale results folder and rewrite its index.md.

Usage:
  validate_result.py <project> [--schema /contract/schemas/audit-result.schema.yaml]
  validate_result.py <results folder> [--schema ...]

Given the project, the results folder is the one the pinned contract's tools/paths.py
names, or workspace/audit/rationale under a contract without one
(`rationale_result.results_dir()`). A folder that is not a project root is taken as the
results folder itself, and its project is the nearest directory above it with a lock.

Each <ID>/audit.yaml is validated against the contract's audit-result schema and
against two rules of audit_contract.md ("Transformation verifier", shared by every verifier) that the schema
cannot express:

  - every check records its `method`;
  - a check whose method is `same_implementation` may not be PASS, because a rerun
    of the same code shows determinism, not that the declared operation was done;
  - a figure result records `upstream.transformation.status` and does not use it as
    a reason for NOT_RUN ("Audits are orthogonal");
  - every non-PASS check records its `cause`, bar a `NOT_APPLICABLE` one, which takes
    none and carries its reason in `observed` ("What each status means");
  - every check id names an entry of the rationale catalog, `R-<ID>-<entry>`, once
    ("Catalogs"). A result written under a contract before v0.1.40 may carry the
    positional form `R-<ID>-<nnn>` it was written with; results keep their ids. An
    entry with nothing to examine is a check of status `NOT_APPLICABLE`; a result
    written before that keeps it in a top-level `not_applicable` list, which is read
    here too, with its reason and no check beside it;
  - the `claims` check of a result written under contract v0.1.46 or later names every
    claim that names its subject in the project's current `claims.yaml`, whether or not
    that claim lists the subject in its evidence. Until contract 0.1.53 those claims were
    the subject's `claims` identity component (D-115); from 0.1.53 the component is
    evidence-only and the `claims` check is the only place a claim that reads a subject
    it does not cite is found (D-184), so the rule stays. The rule is skipped when no `claims.yaml` is reachable
    from the results folder, since then there is nothing to check against.

index.md then gets one line per subject: ID, status, evaluated_at, audit_id.
Exit code 1 when any result fails; index.md is still rewritten from the valid ones.
"""

import argparse
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import rationale_result as rr  # noqa: E402
import rationale_evidence as re_  # noqa: E402

# The contract version from which the claims that concern a subject are part of its
# identity, so a result must account for the ones that name it (D-115).
CLAIMS_COMPONENT_VERSION = (0, 1, 46)


def catalog_problems(doc):
    """Every check id names a catalog entry, and each entry at most once ("Catalogs")."""
    out, seen = [], {}
    subject_id = str(((doc.get("subjects") or [{}])[0] or {}).get("id", ""))
    version = rr.version_tuple((doc.get("contract") or {}).get("version"))
    for i, check in enumerate(doc.get("checks") or []):
        cid = str(check.get("check_id", f"checks[{i}]"))
        entry, form = rr.parse_check_id(cid, subject_id)
        if entry is None:
            out.append(f"{cid}: not R-{subject_id}-<entry> with an entry of the rationale catalog "
                       f"({', '.join(rr.ENTRIES)})")
            continue
        if form == "positional" and version >= rr.CATALOG_ID_VERSION:
            out.append(f"{cid}: positional id on a result under contract v{'.'.join(map(str, version))}; "
                       f"from v0.1.40 the id names its entry (R-{subject_id}-{entry})")
        if entry in seen:
            out.append(f"{cid}: a second check for entry {entry!r} (first: {seen[entry]}); one check per entry")
        seen.setdefault(entry, cid)
    # An entry with nothing to examine is recorded under `not_applicable` with its reason,
    # instead of a check, and never beside one.
    for i, rec in enumerate(doc.get("not_applicable") or []):
        cid = str((rec or {}).get("check_id", f"not_applicable[{i}]"))
        entry, form = rr.parse_check_id(cid, subject_id)
        if entry is None or form != "catalog" or (rec or {}).get("catalog_entry") != entry:
            out.append(f"{cid}: a not-applicable record names R-{subject_id}-<entry> and its catalog_entry")
            continue
        if not str((rec or {}).get("reason") or "").strip():
            out.append(f"{cid}: recorded as not applicable without a reason")
        if entry in seen:
            out.append(f"{cid}: recorded as not applicable and as a check ({seen[entry]})")
        seen.setdefault(entry, cid)
    return out


def claims_named_problems(doc, claims):
    """The `claims` check names every claim that names the subject (D-115).

    `claims` is the project's current claim list, or None when none is reachable. The
    generated script's `judge_claims_naming()` puts each such claim id in the check's
    observation; a script written before that helper existed, or regenerated by a
    generator that does not emit the call, leaves them out, and this is what says so."""
    if claims is None:
        return []
    version = rr.version_tuple((doc.get("contract") or {}).get("version"))
    if version < CLAIMS_COMPONENT_VERSION:
        return []
    sid = str(((doc.get("subjects") or [{}])[0] or {}).get("id", ""))
    if not sid:
        return []
    named = re_.claims_naming(claims, sid)
    if not named:
        return []
    check = next((c for c in doc.get("checks") or []
                  if c.get("catalog_entry") == "claims"), None)
    if check is None:
        return [f"R-{sid}-claims: absent, but {len(named)} claim(s) name {sid} in their text "
                f"({', '.join(sorted(named))})"]
    text = " ".join(str(check.get(k) or "") for k in ("expected", "observed", "description"))
    missing = [cid for cid in sorted(named) if cid not in text]
    if missing:
        one = len(missing) == 1
        return [f"{check.get('check_id', f'R-{sid}-claims')}: does not name "
                f"{', '.join(missing)}, which name{'s' if one else ''} {sid} in "
                f"{'its' if one else 'their'} text; the claims that concern a subject are "
                f"part of its identity and the check must account for each (D-115)"]
    return []


def contract_problems(doc, claims=None):
    """Rules from audit_contract.md that the schema leaves open."""
    out = catalog_problems(doc) + claims_named_problems(doc, claims)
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
        version = rr.version_tuple((doc.get("contract") or {}).get("version"))
        if version >= (0, 1, 21) and not up.get("status"):
            out.append("upstream.transformation.status: missing; the figure audit records the transformation status it read")
    for i, check in enumerate(doc.get("checks") or []):
        if check.get("status") not in ("PASS", "NOT_APPLICABLE") and not check.get("cause"):
            out.append(f"{check.get('check_id', f'checks[{i}]')}: a non-PASS check records its cause")
        if check.get("status") == "NOT_APPLICABLE" and not str(check.get("observed") or "").strip():
            out.append(f"{check.get('check_id', f'checks[{i}]')}: a NOT_APPLICABLE check records its reason in `observed`")
    return out


def locate(target):
    """(project root or None, results folder) for the argument: a project root, or a
    results folder inside a project or (a test copy) outside any."""
    target = Path(target).resolve()
    if rr.lock_listed(target):
        return target, rr.results_dir(target)
    try:
        return rr.project_root_from(target / "audit.yaml"), target
    except FileNotFoundError:
        return None, target


def project_claims(project):
    """The project's current claim list, from the workspace's `claims/claims.yaml`; None
    when there is no project or no such file is readable, which is how a results folder
    outside a project (a test copy) skips the claims rule."""
    if project is None:
        return None
    path = rr.workspace_dir(project) / "claims" / "claims.yaml"
    if not path.is_file():
        return None
    try:
        return (yaml.safe_load(path.read_text()) or {}).get("claims") or []
    except (OSError, yaml.YAMLError):
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("target", type=Path, help="the project root, or the results folder itself")
    ap.add_argument("--schema", type=Path,
                    default=Path("/contract/schemas/audit-result.schema.yaml"))
    ap.add_argument("--title", default="Rationale audits")
    args = ap.parse_args()

    validator = Draft202012Validator(yaml.safe_load(args.schema.read_text()))
    project, subtree = locate(args.target)
    claims = project_claims(project)
    rows, errors = [], 0
    for result in sorted(subtree.glob("*/audit.yaml")):
        doc = yaml.safe_load(result.read_text())
        problems = [("/".join(str(x) for x in p.path) or "<root>", p.message)
                    for p in sorted(validator.iter_errors(doc), key=lambda e: list(e.path))]
        problems += [("checks", msg) for msg in contract_problems(doc, claims)]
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
    (subtree / "index.md").write_text("\n".join(lines) + "\n")
    print(f"{len(rows)} valid result(s), {errors} invalid; wrote {subtree / 'index.md'}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
