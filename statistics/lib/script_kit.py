#!/usr/bin/env python3
"""What every claim's verification script repeats, kept once: the result, the comparisons table,
and the three checks whose shape does not depend on the claim (`numbers` from the comparisons,
`consistency` from other claims' statements, `evidence` from the artifact's own rule).

    from script_kit import Kit
    k = Kit(__file__)
    k.cmp.agree("windows called", 299, n, digits=0, source="A027 cta_called_candidates.tsv")
    k.numbers("299 of 11,988 windows ...", "recounting A027 from A025's scores")
    k.consistency([("C048", "The 299 candidate windows", 299, n)], ["A027"])
    k.evidence(A027, rule_ok, "A027's call rule is the one its rows carry", "...", "0 rows ...")
    print(k.res.write())
"""
import os
from pathlib import Path

from claim_consistency import against_claims
from statistics_result import (Result, artifact_inference_vs_claim, load_claims, project_root_from,
                               read_declarations, results_dir)
from table_checks import Comparisons

CAUSE = {"FAIL": "defect", "NOT_RUN": "unmeasurable", "WARN": "declaration"}


class Kit:
    def __init__(self, script_path):
        here = Path(script_path).resolve().parent
        self.here = here
        self.root = project_root_from(script_path)
        self.res = Result(here.parent.name, self.root)
        self.cmp = Comparisons(here)
        rel = os.path.relpath(results_dir(self.root) / here.parent.name / "verification" / "recompute.py", self.root)
        self.steps = [f"python3 {Path(rel).as_posix()} (from the project root)"]

    def check(self, entry, status, method, claim, checked_by, observed, evidence=(), cause=None):
        self.res.check(entry, status, method, claim=claim, checked_by=checked_by, observed=observed,
                       evidence=list(evidence), reproduction_steps=self.steps,
                       cause=cause if cause is not None or status in ("PASS", "NOT_APPLICABLE") else CAUSE.get(status))

    def numbers(self, claim, checked_by, extra="", evidence=()):
        """`numbers` from the comparisons made so far: PASS when every one agrees at its precision."""
        tsv = self.cmp.write()
        ok = self.cmp.all_agree()
        self.check("numbers", "PASS" if ok else "FAIL", "direct_calculation", claim, checked_by,
                   self.cmp.summary() + extra, evidence=[tsv] + list(evidence), cause=None if ok else "defect")
        return ok

    def consistency(self, items, artifacts):
        """`consistency` (STA-M29) against every other stated claim whose evidence names one of
        `artifacts`; `items` are (claim, phrase, stated, found) for lib/claim_consistency.py.
        No such claim is NOT_APPLICABLE; a sharing claim with no item stops the script."""
        mine = self.res.claim["claim_id"]
        others = sorted(c for c, x in load_claims(self.root).items() if c != mine and x.get("status") == "stated"
                        and set(artifacts) & {e["id"] for e in x.get("evidence") or []})
        items = [i for i in items if i[0] != mine]
        names = ", ".join(artifacts)
        if not others:
            self.check("consistency", "NOT_APPLICABLE", "inspection",
                       f"the claim agrees with every other stated claim that reads {names}",
                       f"listing the stated claims whose evidence names {names}",
                       f"no other stated claim names {names} in its evidence, so there is no second statement to compare")
            return
        missing = sorted(set(others) - {i[0] for i in items})
        if missing:
            raise SystemExit(f"stated claims {missing} also read {names}: give their counts to the consistency check")
        f = against_claims(self.root, items)
        self.check("consistency", f["status"], "direct_calculation",
                   f"the counts the other stated claims reading {names} ({', '.join(others)}) give about the same sets agree with the evidence and so with this claim",
                   "finding each count in the other claim's current statement and recomputing it from the evidence (lib/claim_consistency.py)",
                   f["observed"])

    def evidence(self, art_dir, rule_ok, claim, checked_by, observed, design_unit="cell line", n_arms=1,
                 finer_units=None, arms=()):
        """`evidence`: the artifact's declared rule holds (`rule_ok`, computed by the script) and the
        artifact asserts no inference the claim does not declare. The defaults are a design of one
        cell line with no arms; a project with arms passes its unit, arm count, arm names and the
        units finer than its own (a pooled library's clonotypes, molecules and reads)."""
        kw = {"finer_units": finer_units} if finer_units else {}
        inf = artifact_inference_vs_claim(read_declarations(art_dir), self.res.claim, design_unit=design_unit,
                                          n_arms=n_arms, arms=arms, **kw)
        bad = (not rule_ok) or bool(inf.get("disagree"))
        self.check("evidence", "FAIL" if bad else "PASS", "direct_calculation", claim, checked_by,
                   observed + ("; not applicable, and not counted: " if inf.get("not_applicable") else "; ") + inf["observed"],
                   cause="defect" if bad else None)
        return not bad
