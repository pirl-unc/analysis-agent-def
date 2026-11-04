#!/usr/bin/env python3
"""The claims the review assesses, in one table.

    python3 tools/list_claims.py <project> [--yaml]

For every claim in the project's claims/claims.yaml with status `stated`: its kind
and importance, its interpretation when it has one, the figures and artifacts
it cites, whether the current review assesses it and with what relation, and
whether the claims file changed since that review (in which case every
assessment is of an earlier text), and, marked `!`, the claims whose statement
itself differs from the one assessed. The review starts from this table; every
row still needs the reviewer's reading against the literature.
"""
import argparse
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from review_result import claims_changed, current_review, load_claims  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project")
    ap.add_argument("--yaml", action="store_true")
    a = ap.parse_args()
    project = Path(a.project).resolve()
    review = current_review(project) or {}
    assessed = {x["claim_id"]: x for x in review.get("assessments") or []}
    changed = claims_changed(project)
    rows = []
    for cid, c in load_claims(project).items():
        if c.get("status", "stated") != "stated":
            continue
        rows.append({"claim_id": cid, "kind": c.get("kind"), "importance": c.get("importance"),
                     "has_interpretation": bool(c.get("interpretation")),
                     "evidence": [e.get("id") for e in c.get("evidence") or []],
                     "depends_on": list(c.get("depends_on") or []),
                     "assessed": assessed.get(cid, {}).get("relation"),
                     "statement_changed": cid in assessed and
                         str(assessed[cid].get("claim", "")).strip() != str(c.get("statement", "")).strip(),
                     "needs_review": changed or cid not in assessed})
    if a.yaml:
        print(yaml.safe_dump(rows, sort_keys=False))
        return
    print(f"{'claim':6s} {'kind':13s} {'imp':11s} {'interp':6s} {'assessed':12s} {'evidence'}")
    for r in rows:
        mark = "!" if r["statement_changed"] else "*" if r["needs_review"] else " "
        print(f"{r['claim_id']:6s} {r['kind'] or '-':13s} {r['importance'] or '-':11s} {'yes' if r['has_interpretation'] else '':6s} "
              f"{(r['assessed'] or '-') + mark:12s} {' '.join(map(str, r['evidence'])) or ('depends_on ' + ' '.join(r['depends_on']))}")
    n = sum(1 for r in rows if r["needs_review"])
    k = sum(1 for r in rows if r["statement_changed"])
    print(f"\n{len(rows)} stated claim(s); {n} need review, marked * or ! (no assessment, or the claims file changed "
          f"since the review{'; the current review is of an earlier claims file' if changed and review else ''}); "
          f"{k} marked ! (the statement itself differs from the one assessed; other fields are not compared).")


if __name__ == "__main__":
    main()
