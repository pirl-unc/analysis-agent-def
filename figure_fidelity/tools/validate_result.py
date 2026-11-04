#!/usr/bin/env python3
"""Validate every audit.yaml under an audit subtree and rewrite its index.md.

Usage:
  validate_result.py <project> [--schema /contract/schemas/audit-result.schema.yaml]

The argument is the project root, and the results folder is the one the pinned
contract names for this audit in it (lib/figure_paths.py). A folder without
contract.lock.yaml is taken as the results folder itself, as earlier sessions
passed it, with the figures under the project's `workspace/figures/`.

Each <ID>/audit.yaml is validated against the contract's audit-result schema and
against rules of audit_contract.md that the schema cannot express:

  - every check records its `method` ("Transformation verifier", shared by every
    verifier);
  - a check whose method is `same_implementation` may not be PASS, because a rerun
    of the same code shows determinism, not that the declared operation was done;
  - the result records `upstream.transformation.status` and does not use it as a
    reason for NOT_RUN ("Audits are orthogonal");
  - under contract 0.1.40 and later, every check id is `F-<ID>-<entry>[-<panel>]`
    with an entry of the figure-fidelity catalog ("Catalogs"), and no id repeats.
    Results written under an earlier contract keep their ids;
  - a `words` check evaluated from 2026-09-20T12:00 UTC on records `assertions`,
    the tested assertions its title, subtitle and caption make about the plotted
    values (an empty list when they make none), and is FAIL when one does not hold
    (D-60; figure_result.Result.check);
  - under contract 0.1.24 and later, a WARN, FAIL or NOT_RUN check records its
    `cause` and a PASS check records none;
  - a `words` check evaluated from 2026-09-21T00:00 UTC on records `elements`, what
    the picture draws with the statement that describes each, and is not PASS when an
    informative element (a reference line, an annotation, a highlighted group) is
    undescribed (D-65);
  - under contract 0.1.43 and later, every check's `observed` carries a number: a
    check that a panel draws no mark of its entry's kind states what was measured,
    with its count ("Figure fidelity"; FIG-M13, FIG-M21);
  - a check of status `NOT_APPLICABLE` is `axes` or `groups`, carries no cause and
    states its reason in `observed`, which needs no number because nothing was
    measured; a result written before such an entry became a check keeps it in a
    top-level `not_applicable` list, which is read here too
    (Result.not_applicable()).

index.md then gets one line per subject: ID, status, evaluated_at, audit_id. With no
result at all it states how many figures the project's workspace held, so an
empty subtree reads as evaluated rather than unrun.
Exit code 1 when any result fails; index.md is still rewritten from the valid ones.
"""

import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import figure_paths  # noqa: E402
from figure_result import (CATALOG, CATALOG_SINCE, CAUSES, NOT_APPLICABLE_ENTRIES, OBSERVED_COUNT_SINCE,  # noqa: E402
                           WORDS_ASSERTIONS_SINCE, WORDS_ELEMENTS_SINCE, contract_version_tuple, parse_check_id)

# The contract version that gave checks a `cause`; earlier results have none.
CAUSES_SINCE = (0, 1, 24)
# A NOT_RUN justified by another audit's verdict names that audit; a check that merely
# mentions a transformation (an undeclared log transformation of the axis) does not.
UPSTREAM_REASON = re.compile(r"transformation (audit|verifier|fidelity)|upstream", re.IGNORECASE)


def contract_problems(doc):
    """Rules from audit_contract.md that the schema leaves open."""
    out = []
    version = contract_version_tuple((doc.get("contract") or {}).get("version", "0"))
    subject = str(((doc.get("subjects") or [{}])[0]).get("id", ""))
    seen = set()
    for i, check in enumerate(doc.get("checks") or []):
        cid = check.get("check_id", f"checks[{i}]")
        method = check.get("method")
        if not method:
            out.append(f"{cid}: no method; every check records how it reached its observation")
        elif method == "same_implementation" and check.get("status") == "PASS":
            out.append(f"{cid}: method same_implementation supports at most WARN, not PASS")
        if check.get("status") == "NOT_RUN" and UPSTREAM_REASON.search(check.get("description") or ""):
            out.append(f"{cid}: NOT_RUN must not be justified by the transformation audit; audits are orthogonal")
        if version >= CAUSES_SINCE:
            if check.get("status") in ("WARN", "FAIL", "NOT_RUN") and not check.get("cause"):
                out.append(f"{cid}: a {check.get('status')} check records its cause ({', '.join(CAUSES)})")
            elif check.get("status") in ("PASS", "NOT_APPLICABLE") and check.get("cause"):
                out.append(f"{cid}: a {check.get('status')} check records no cause")
        if check.get("status") == "NOT_APPLICABLE":
            if parse_check_id(subject, cid) and parse_check_id(subject, cid)[0] not in NOT_APPLICABLE_ENTRIES:
                out.append(f"{cid}: not applicable only for {', '.join(NOT_APPLICABLE_ENTRIES)}; every other entry "
                           "has something to examine on every panel")
            if not str(check.get("observed") or "").strip():
                out.append(f"{cid}: a NOT_APPLICABLE check states in `observed` why the entry cannot fire")
        # Nothing was measured on a check with no instance to examine, so its observation
        # carries a reason and no count.
        if (version >= OBSERVED_COUNT_SINCE and check.get("status") != "NOT_APPLICABLE"
                and not any(ch.isdigit() for ch in str(check.get("observed", "")))):
            out.append(f"{cid}: the observation has no number; a check states what it measured, and one that a "
                       "panel draws no such mark states the count that shows it")
        if version >= CATALOG_SINCE:
            if parse_check_id(subject, cid) is None:
                out.append(f"{cid}: not F-{subject}-<entry>[-<panel>] with a catalog entry "
                           f"({', '.join(CATALOG)}); a question the catalog lacks is a proposed entry, not a check")
            elif cid in seen:
                out.append(f"{cid}: repeated; one check per entry and panel")
            seen.add(cid)
            parsed = parse_check_id(subject, cid)
            if parsed and parsed[0] == "words" and str(doc.get("evaluated_at", "")) >= WORDS_ASSERTIONS_SINCE:
                tested = check.get("assertions")
                if not isinstance(tested, list):
                    out.append(f"{cid}: no `assertions`; a words check states what the title, subtitle and caption "
                               "assert about the plotted values and tests each against the measured values ([] when none)")
                elif any(not a.get("holds", True) for a in tested) and check.get("status") != "FAIL":
                    out.append(f"{cid}: an assertion of the words does not hold on the measured values; the check is FAIL, cause defect")
            if parsed and parsed[0] == "words" and str(doc.get("evaluated_at", "")) >= WORDS_ELEMENTS_SINCE:
                drawn = check.get("elements")
                if not isinstance(drawn, list):
                    out.append(f"{cid}: no `elements`; a words check lists what the picture draws, each element with what "
                               "was measured of it and the statement that describes it or none")
                elif any(e.get("informative") and not e.get("described") for e in drawn) and check.get("status") == "PASS":
                    out.append(f"{cid}: an informative drawn element carries information no statement describes; "
                               "the check is WARN, cause declaration")
    checked = {c.get("check_id") for c in doc.get("checks") or []}
    for i, na in enumerate(doc.get("not_applicable") or []):
        cid = na.get("check_id", f"not_applicable[{i}]")
        parsed = parse_check_id(subject, cid)
        if parsed is None or parsed[0] not in NOT_APPLICABLE_ENTRIES:
            out.append(f"{cid}: not applicable only for {', '.join(NOT_APPLICABLE_ENTRIES)}; every other entry "
                       "has something to examine on every panel")
        if cid in checked:
            out.append(f"{cid}: both checked and not applicable")
        if not str(na.get("reason") or "").strip():
            out.append(f"{cid}: not applicable without a reason; the record says why the entry cannot fire")
    up = (doc.get("upstream") or {}).get("transformation") or {}
    if version >= (0, 1, 21) and not up.get("status"):
        out.append("upstream.transformation.status: missing; the figure audit records the transformation status it read")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("project", type=Path, help="the project root (or, as before, its results folder)")
    ap.add_argument("--contract", type=Path, default=figure_paths.CONTRACT,
                    help="the pinned contract, whose tools/paths.py names the results folder")
    ap.add_argument("--schema", type=Path,
                    default=Path("/contract/schemas/audit-result.schema.yaml"))
    ap.add_argument("--title", default="Figure fidelity audits")
    args = ap.parse_args(argv)
    if (args.project / "contract.lock.yaml").exists():
        where = figure_paths.resolve(args.project, contract=args.contract)
        project, args.subtree, figures = where["project"], where["results"], where["workspace"] / "figures"
    else:
        args.subtree = args.project
        project = args.subtree.resolve().parents[2]
        figures = project / "workspace" / "figures"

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
        rows.append((result.parent.name, doc["status"], doc.get("evaluated_at", ""),
                     doc["audit_id"]))

    lines = [f"# {args.title}", "",
             "One line per subject; the current result is `<ID>/audit.yaml`.", "",
             "| Subject | Status | Evaluated | Audit ID |", "|---|---|---|---|"]
    lines += [f"| {sid} | {st} | {ev} | {aid} |" for sid, st, ev, aid in rows]
    if not rows and not errors:
        # An audit with no subject in its field says so, so the next round can tell an
        # empty subtree from an unrun one.
        held = sorted(p.name for p in figures.iterdir() if p.is_dir()) if figures.is_dir() else []
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        lines += ["", f"No subject: `{figures.relative_to(project)}/` held {len(held)} figure(s) at {now}, "
                  "so this audit had nothing to evaluate."]
    (args.subtree / "index.md").write_text("\n".join(lines) + "\n")
    print(f"{len(rows)} valid result(s), {errors} invalid; wrote {args.subtree / 'index.md'}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
