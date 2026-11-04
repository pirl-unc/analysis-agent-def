#!/usr/bin/env python3
"""Tests of lib/presentation/lib/verification.py on a small synthetic statistics audit result.

    python3 tests/presentation/test_verification_lines.py

The result holds one check of each method and status that matters: only PASS checks by
independent_recompute, direct_calculation or source_implication may become lines; a
same_implementation check never may, whatever its status. Writes only to a temporary directory.
"""
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB, PRES  # noqa: E402
sys.path.insert(0, str(LIB / "lib"))
from verification import (HEADING, LABELS, STALE_NOTE, bound_lines, bound_statement, claim_lines,  # noqa: E402
                          declared_bounds, measures_bound, verification_lines)


def check(cid, status, method, expected, checked_by, observed="as expected"):
    return {"check_id": cid, "status": status, "method": method, "expected": expected,
            "description": f"If the statement is supported, {expected}. Checked by {checked_by}. "
                           f"Observed: {observed}",
            "observed": observed, "evidence": []}


AUDIT = {
    "audit_type": "statistics",
    "subjects": [{"id": "C900"}],
    "status": "PASS",
    "checks": [
        check("S-C900-numbers", "PASS", "independent_recompute",
              "the ratio 1.76 follows from A17's own object", "mean of A17 logcounts per cell, ratio of arm means"),
        check("S-C900-same", "PASS", "same_implementation",
              "the script reproduces its table", "rerunning scripts/17_tcell_states.R"),
        check("S-C900-unit", "PASS", "inspection",
              "the comparison is stated at the sample", "reading docs/ANALYSIS.md"),
        check("S-C900-evidence", "PASS", "direct_calculation",
              "A17's README names no cell-level test", "reading A17's README and manifest"),
        check("S-C900-source", "PASS", "source_implication",
              "the raw counts still imply the arm difference", "summing counts over the raw matrix"),
        check("S-C900-failed", "WARN", "independent_recompute",
              "the thinned ratio follows", "binomial thinning to 3,000"),
    ],
}


def test_only_qualifying_pass_checks():
    got = verification_lines(AUDIT)
    assert [r["check_id"] for r in got] == ["S-C900-numbers", "S-C900-evidence", "S-C900-source"], got
    assert all(r["method"] != "same_implementation" for r in got)


def test_entry_form():
    """PCI-V06: the heading, then Checked, Compared with and Audit, from the audit record."""
    r = verification_lines(AUDIT, claim_id="C900")[0]
    assert r["entry"] == [
        HEADING,
        "Checked: The ratio 1.76 follows from A17's own object.",
        "Compared with: Mean of A17 logcounts per cell, ratio of arm means.",
        "Audit: S-C900-numbers, independent recomputation, in the statistics audit of C900: PASS.",
    ], r["entry"]
    assert HEADING == "Independently verified observation by checking:"
    assert [ln.split(": ")[0] + ": " for ln in r["entry"][1:]] == list(LABELS)


def test_same_implementation_never_shown_even_alone():
    only = {"checks": [check("S-C901-same", "PASS", "same_implementation", "x", "rerunning the script")]}
    assert verification_lines(only) == []


def test_stale_is_marked():
    assert all(r["entry"][-1].endswith(STALE_NOTE + ".") for r in verification_lines(AUDIT, stale=True))


def test_fallback_without_checked_by():
    c = {"check_id": "S-C902-x", "status": "PASS", "method": "direct_calculation",
         "expected": "the count is 7", "description": "the count is 7", "evidence": ["verification/n.tsv"]}
    r = verification_lines({"checks": [c]})[0]
    assert r["entry"][1:3] == ["Checked: The count is 7.", "Compared with: verification/n.tsv."], r["entry"]


def test_no_ellipsis_in_an_entry():
    """PCI-V08: an entry is never cut short, however long the record's wording."""
    long = check("S-C903-numbers", "PASS", "independent_recompute", "every number " * 80, "the object " * 80)
    r = verification_lines({"checks": [long]})[0]
    text = "\n".join(r["entry"])
    assert "…" not in text and "..." not in text, text
    assert r["entry"][1] == "Checked: " + ("Every number " + "every number " * 79).strip() + "."
    assert r["entry"][2] == "Compared with: " + ("The object " + "the object " * 79).strip() + "."
    assert r["entry"][3].startswith("Audit: S-C903-numbers")


def test_group_labels_replaced_and_record_kept():
    """PCI-V09: the deck's group labels replace the record's old names; the record itself is kept."""
    c = check("S-C904-numbers", "PASS", "independent_recompute", "the carrying-group sizes are in A24's object",
              "rebuilding the carrying/background split with the struck genes removed")
    r = verification_lines({"checks": [c]})[0]
    assert r["entry"][1] == "Checked: The high-posterior-group sizes are in A24's object.", r["entry"]
    assert "carrying" not in r["entry"][2] and "struck" not in r["entry"][2], r["entry"]
    assert "carrying/background split" in r["record"]["description"]


def test_claim_lines_reads_the_audit_file():
    with tempfile.TemporaryDirectory() as ws:
        d = Path(ws) / "audit" / "statistics" / "C900"
        d.mkdir(parents=True)
        (d / "audit.yaml").write_text(yaml.safe_dump(AUDIT))
        assert len(claim_lines(ws, "C900")) == 3
        assert claim_lines(ws, "C999") == []            # no statistics audit, e.g. interpretive
        (d / "audit.yaml").write_text(yaml.safe_dump(dict(AUDIT, subjects=[{"id": "C901"}])))
        assert claim_lines(ws, "C900") == []            # a result about another claim


def _bound_project(ws):
    """A synthetic artifact A90 whose step 2 declares a bound, and its transformation audit."""
    a = Path(ws) / "artifacts" / "A90_thing"
    a.mkdir(parents=True)
    (a / "manifest.yaml").write_text(yaml.safe_dump({"artifact_id": "A90", "operation": {"steps": [
        {"kind": "normalize"},
        {"kind": "cluster", "nondeterminism": {"bound": "adjusted Rand index between two seeds at least "
                                                        "0.6. Measured directly: 0.79."}},
        {"kind": "embed", "nondeterminism": {"source": "uwot"}}]}}))
    t = Path(ws) / "audit" / "transforms" / "A90"
    t.mkdir(parents=True)
    checks = [
        {"check_id": "T-A90-step-1", "status": "PASS", "method": "independent_recompute",
         "expected": "within the declared bound [1, 2]", "observed": "1"},          # no bound declared
        {"check_id": "T-A90-step-2", "status": "PASS", "method": "independent_recompute",
         "description": "cluster step and the declared seed-stability bound",
         "expected": "12 clusters; ARI >= 0.60", "observed": "12 clusters; seed-stability ARI 0.928"},
        {"check_id": "T-A90-step-3", "status": "PASS", "method": "independent_recompute",
         "expected": "finite", "observed": "finite"},                                # no bound declared
        {"check_id": "T-A90-shape", "status": "PASS", "method": "direct_calculation",
         "expected": "the declared bound", "observed": "ok"},                        # not a step check
    ]
    (t / "audit.yaml").write_text(yaml.safe_dump({"audit_type": "transformation", "subjects": [{"id": "A90"}],
                                                  "evaluated_at": "2026-10-08T19:53:09+0000", "checks": checks}))
    return t / "audit.yaml", checks


def test_declared_bound_check_selected_by_the_contract_rule():
    """Contract 0.1.52 and 0.1.53: a transformation check is on a claim only where the step it checks
    declares nondeterminism.bound and the check's observed reports a value for every quantity it names."""
    with tempfile.TemporaryDirectory() as ws:
        _bound_project(ws)
        assert set(declared_bounds(ws, "A90")) == {2}
        got = bound_lines(ws, "A90", ["C011", "C013"], name="T compartment")
        assert [r["check_id"] for r in got] == ["T-A90-step-2"], got
        r = got[0]
        assert r["entry"] == [
            HEADING,
            "Checked: The bound declared for the cluster step (step 2) of \u201cT compartment\u201d: "
            "\u201cadjusted Rand index between two seeds at least 0.6\u201d.",
            "Compared with: The auditor's independent recomputation of the step, which observed: "
            "12 clusters; seed-stability ARI 0.928.",
            "Audit: T-A90-step-2, independent recomputation, in the transformation audit of 2026-10-08 of "
            "\u201cT compartment\u201d, evidence for C011 and C013: PASS.",
        ], r["entry"]
        assert r["kind"] == "bound" and r["bound"].endswith("Measured directly: 0.79.")


def test_declared_bound_check_not_shown_when_failed_unmeasured_or_same_implementation():
    with tempfile.TemporaryDirectory() as ws:
        path, checks = _bound_project(ws)
        doc = yaml.safe_load(path.read_text())
        for change in ({"status": "WARN"}, {"method": "same_implementation"},
                       {"observed": "12 clusters"}):
            doc["checks"] = [dict(c, **change) if c["check_id"] == "T-A90-step-2" else c for c in checks]
            path.write_text(yaml.safe_dump(doc))
            assert bound_lines(ws, "A90") == [], change
        assert bound_lines(ws, "A91") == []                 # no manifest, no audit


def test_bound_measured_only_when_every_quantity_has_a_value():
    """Contract 0.1.53: one of two quantities measured does not qualify; equality between two runs is
    never measured by a transformation check; a bound naming no known quantity qualifies nothing."""
    two = ("neighbour agreement: at least 0.90 of them (observed on this run: 0.976). "
           "Between seeds: adjusted Rand index between two runs at least 0.6. Measured directly: 0.85.")
    both = "neighbour agreement: 0.980 of 500 sampled units agree with their plurality label; seed-stability ARI 0.715"
    assert measures_bound(two, both)
    assert not measures_bound(two, "neighbour agreement: 0.976 of 500 sampled units agree with their plurality label")
    assert not measures_bound("pb_prop_std equal between two runs byte for byte.", "max |diff| 0/0/0")
    assert not measures_bound("some other quantity at least 0.5.", "value 0.7")
    assert measures_bound("median k = 20 nearest-neighbour overlap at least 0.15.",
                          "median 0.350, mean 0.355, 5th pct 0.100 over 500 sampled units")


def test_bound_statement_quotes_the_clauses_naming_its_quantities():
    assert bound_statement("median k = 20 nearest-neighbour overlap at least 0.15. Measured directly on this run: 0.25.") == \
        "median k = 20 nearest-neighbour overlap at least 0.15"
    assert bound_statement("neighbour agreement: the `cluster_k20` label agrees for at least 0.90; this is the bound. "
                           "Between seeds: adjusted Rand index at least 0.6. Measured directly: 0.85.") == \
        "neighbour agreement: the cluster_k20 label agrees for at least 0.90\u201d and \u201cBetween seeds: adjusted Rand index at least 0.6"
    assert bound_statement("an unknown quantity at least 0.5. More.") == "an unknown quantity at least 0.5"


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
    print(f"{len(tests)} tests passed")
