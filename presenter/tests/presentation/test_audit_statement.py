#!/usr/bin/env python3
"""Tests of lib/presentation/lib/audit_statement.py: the collaborators deck's one statement
about its audits is read from the snapshot and the dispositions, and stops on any other status
(PRE-U17; contract 0.1.55, D-193).

    python3 tests/presentation/test_audit_statement.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB, PRES  # noqa: E402
sys.path.insert(0, str(LIB / "lib"))
from audit_statement import statement, _figures  # noqa: E402

AV_SUBJECTS = {"A21": {"rationale": "ACCEPTED", "transformation": "PASS"}, "A20": {"rationale": "PASS"}}
DISP = [{"audit": "rationale", "subject": "A21", "check_id": "R-A21-reason", "decided_by": "A. User",
         "decided_at": "2026-10-01", "reason": "No verdict depends on\n the choice."}]
SHORT = {"A21": "Pathway enrichment", "A20": "Effect sizes"}


def _claims(**over):
    rows = {"C001": {"overall": "PASS", "evidence": ["A20"], "checks": 100, "unchecked": 5},
            "C003": {"overall": "ACCEPTED", "evidence": ["A21", "A20"], "checks": 140, "unchecked": 2},
            "C004": {"overall": "ACCEPTED", "evidence": ["A21"], "checks": 146, "unchecked": 0}}
    rows.update(over)
    return rows


def test_all_pass():
    paras = statement(["C001"], _claims(), AV_SUBJECTS, DISP, {}, {"C001": [2]}, SHORT)
    assert paras[0] == "Every result this deck shows, 1 in all, passed every audit run on it."


def test_accepted_claims_are_named_with_what_was_accepted_and_by_whom():
    paras = statement(["C001", "C003", "C004"], _claims(), AV_SUBJECTS, DISP,
                      {"C003": "the interferon gene sets", "C004": "the metabolic gene sets"},
                      {"C003": [5], "C004": [5, 6]}, SHORT)
    assert "except 2 of the 3" in paras[0]
    acc = paras[1]
    assert "the interferon gene sets (figure 5) and the metabolic gene sets (figures 5 and 6)" in acc
    assert "pathway enrichment analysis" in acc and "rationale audit" in acc
    assert "A. User accepted the warning on 2026-10-01" in acc
    assert "“No verdict depends on the choice.”" in acc   # the record's words, whitespace closed up
    assert "C003" not in " ".join(paras) and "A21" not in " ".join(paras)   # no ID reaches the slide
    assert "For 2 of the 3 results" in paras[2] and "2 to 5 of the 100 to 140" in paras[2]


def test_a_claim_neither_pass_nor_accepted_stops_the_statement():
    for status in ("WARN", "FAIL", "STALE", "not audited"):
        try:
            statement(["C001"], _claims(C001={"overall": status, "evidence": []}), AV_SUBJECTS, DISP, {}, {}, SHORT)
        except ValueError as e:
            assert "C001" in str(e)
            continue
        raise AssertionError(f"{status} must stop the build")


def test_an_accepted_claim_without_a_name_or_a_disposition_stops():
    for names, disp in (({}, DISP), ({"C004": "x"}, [])):
        try:
            statement(["C004"], _claims(), AV_SUBJECTS, disp, names, {"C004": [1]}, SHORT)
        except ValueError:
            continue
        raise AssertionError("an accepted claim the statement cannot account for must stop the build")


WARNED = {"C010": {"overall": "WARN", "evidence": ["A20"], "audits": {"rationale": "WARN"}},
          "C011": {"overall": "WARN", "evidence": ["A20"], "audits": {"figure": "WARN"}},
          "C012": {"overall": "WARN", "evidence": ["A20"], "audits": {"statistics": "WARN"}}}
WARN_NAMES = {"C010": "the hybrid preparation", "C011": "the gene usage", "C012": "the read depth"}
WARN_FIGS = {"C010": [1], "C011": [2], "C012": [3]}


def test_what_a_warning_means_is_said_once_however_many_groups_are_named():
    paras = statement(list(WARNED), _claims(**WARNED), AV_SUBJECTS, DISP, WARN_NAMES, WARN_FIGS, SHORT)
    text = " ".join(paras)
    assert text.count("falls short of the audit's standard") == 1
    assert sum("raised a warning." in para for para in paras) == 3   # one paragraph per group
    assert paras[-1].startswith("A warning says something falls short")


def test_one_group_of_warned_results_keeps_the_explanation_in_its_own_paragraph():
    one = {"C010": WARNED["C010"]}
    paras = statement(["C010"], _claims(**one), AV_SUBJECTS, DISP, WARN_NAMES, WARN_FIGS, SHORT)
    warn = [para for para in paras if "raised a warning" in para]
    assert len(warn) == 1 and "falls short of the audit's standard" in warn[0]
    assert len(paras) == 2   # the lead and that one paragraph


def test_one_number_where_the_low_and_high_counts_are_equal():
    rows = {"C020": {"overall": "PASS", "evidence": ["A20"], "checks": 84, "unchecked": 1},
            "C021": {"overall": "PASS", "evidence": ["A20"], "checks": 84, "unchecked": 1}}
    paras = statement(list(rows), rows, AV_SUBJECTS, DISP, {}, {}, SHORT)
    assert "could not perform 1 of the 84 checks" in paras[-1]
    assert "1 to 1" not in paras[-1] and "84 to 84" not in paras[-1]


def test_figure_labels_sort_by_number_then_letter():
    assert _figures([10, "9B", "9A", 2]) == "figures 2, 9A, 9B and 10"


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
    print(f"{len(tests)} tests passed")
