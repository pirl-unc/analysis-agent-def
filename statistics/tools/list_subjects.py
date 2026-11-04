#!/usr/bin/env python3
"""The claims this audit takes as subjects, in one table.

    python3 tools/list_subjects.py <project> [--yaml]

For every claim in the workspace's claims/claims.yaml (where the project keeps its
workspace is the contract's answer, lib/project_paths.py) with status `stated`: its kind
and importance; whether it is a subject of this audit (an inferential claim, or a
descriptive claim whose statement gives a number; an interpretive claim is not,
it inherits its dependencies' results in the audit view); whether a `statistic`
block is declared and which of its fields (unit, n, method, effect, uncertainty,
multiplicity) are present; its evidence IDs with their roles; and whether its
current result is missing or stale (the claim's block or an evidence checksum
changed since). The audit starts from this table; every row still needs the
agent's reading of the claim against its evidence.
"""
import argparse
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from statistics_result import current_result, load_claims, needs_audit  # noqa: E402

STATISTIC_FIELDS = ["unit", "n", "method", "effect", "uncertainty", "multiplicity"]
# A number the statement gives; not the digits of an identifier (CD8, C005) or of a
# hyphenated name (IL-2, HLA-A2, SARS-CoV-2).
NUMBER = re.compile(r"(?<![A-Za-z])(?<![A-Za-z]-)[-+]?\d+(?:[.,]\d+)?\s*%?")


def is_subject(claim):
    """Inferential always; descriptive when the statement states a number; interpretive never."""
    kind = claim.get("kind")
    if kind == "inferential":
        return True
    if kind == "descriptive":
        return bool(NUMBER.search(str(claim.get("statement", ""))))
    return False


def claim_row(project, claim):
    cid = claim["claim_id"]
    stat = claim.get("statistic") or {}
    old = current_result(project, cid)
    return {
        "claim_id": cid,
        "kind": claim.get("kind"),
        "importance": claim.get("importance"),
        "subject": is_subject(claim),
        "statistic_fields": [f for f in STATISTIC_FIELDS if stat.get(f) not in (None, "", [], {})],
        "evidence": [f"{e.get('id')}:{e.get('role')}" for e in claim.get("evidence") or []],
        "depends_on": list(claim.get("depends_on") or []),
        "result": (old or {}).get("status"),
        "needs_audit": needs_audit(project, cid) if is_subject(claim) else False,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project")
    ap.add_argument("--yaml", action="store_true")
    a = ap.parse_args()
    project = Path(a.project).resolve()
    rows = [claim_row(project, c) for c in load_claims(project).values() if c.get("status", "stated") == "stated"]
    if a.yaml:
        print(yaml.safe_dump(rows, sort_keys=False))
        return
    print(f"{'claim':6s} {'kind':13s} {'imp':11s} {'subj':4s} {'statistic fields':40s} {'result':8s} {'evidence'}")
    for r in rows:
        mark = "*" if r["needs_audit"] else ("" if r["subject"] else "-")
        print(f"{r['claim_id']:6s} {r['kind']:13s} {r['importance']:11s} {mark:4s} "
              f"{','.join(r['statistic_fields']) or ('(none)' if r['kind'] == 'inferential' else ''):40s} "
              f"{r['result'] or '-':8s} {' '.join(r['evidence']) or ('depends_on ' + ' '.join(r['depends_on']))}")
    n = sum(1 for r in rows if r["subject"]); todo = sum(1 for r in rows if r["needs_audit"])
    print(f"\n{len(rows)} stated claim(s); {n} subject(s) of this audit, {todo} marked * (no current result, or the claim or its evidence changed); - is not a subject.")


if __name__ == "__main__":
    main()
