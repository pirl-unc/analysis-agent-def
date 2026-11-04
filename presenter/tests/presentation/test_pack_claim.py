#!/usr/bin/env python3
"""Tests of lib/presentation/lib/pack_claim.py: a figure pack shows the claim its figure supports as the
claims file states it, in the claim's own division, and only where the claim's evidence names the figure.

The Dotti review deck of 2026-10-28 is the first pack to carry claims: one slide per figure with the
figure, its legend and its claim as stated.

    python3 tests/presentation/test_pack_claim.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB  # noqa: E402
sys.path.insert(0, str(LIB / "lib"))
from pack_claim import blocks  # noqa: E402

CLAIM = {
    "claim_id": "C002", "status": "stated", "short_name": "Overlap rises after treatment",
    "statement": "Morisita-Horn is 0.008, 0.038 and 0.068.",
    "interpretation": "Some of the largest clones are shared.",
    "conditions": ["The hybrid preparation stands for the sample.",
                   "A006's check found the shared clonotypes at comparable shares."],
    "evidence": [{"id": "A006", "role": "data"}, {"id": "F001", "role": "display"}],
}


def test_the_claim_keeps_its_division_its_id_and_its_status():
    b = blocks(CLAIM, "F001", "not audited")
    assert b["answer_label"] == "Claim C002 (status stated; audits: not audited). "
    assert b["answer"] == CLAIM["statement"]
    assert b["reading"] == CLAIM["interpretation"]
    assert b["conditions"].startswith("The hybrid preparation") and "  •  " in b["conditions"]
    # No block for the figure page: it carries the question and the figure, and no short name or
    # status joins the picture (PRE-U21).
    assert "fig_answer" not in b and "fig_answer_label" not in b


def test_an_edit_takes_an_artifact_id_out_of_a_condition():
    b = blocks(CLAIM, "F001", "not audited", {"conditions": [["A006's check", "The overlap table's check"]]})
    assert "A006" not in b["conditions"] and "The overlap table's check" in b["conditions"]


def test_the_statement_cannot_be_edited():
    try:
        blocks(CLAIM, "F001", "not audited", {"statement": [["0.068", "0.07"]]})
    except ValueError as e:
        assert "statement" in str(e)
    else:
        raise AssertionError("an edit of the statement was accepted")


def test_a_figure_the_claim_does_not_cite_stops():
    try:
        blocks(CLAIM, "F002", "not audited")
    except ValueError as e:
        assert "does not name this figure" in str(e)
    else:
        raise AssertionError("a pairing the claims file does not record was accepted")


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
    print(f"{len(tests)} tests passed")
