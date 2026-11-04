#!/usr/bin/env python3
"""Tests of lib/presentation/lib/review_facts.py: review facts are read, not typed.

    python3 tests/presentation/test_review_facts.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB, PRES  # noqa: E402
sys.path.insert(0, str(LIB / "lib"))
from review_facts import check, facts, fill, fill_all  # noqa: E402

REVIEW = {"review_id": "SCR-20261001-2", "reviewed_at": "2026-10-01T21:10:33+0000",
          "assessments": [{"claim_id": "C001", "relation": "extends", "support": "data_supported"},
                          {"claim_id": "C002", "relation": "unclear", "support": "data_supported"},
                          {"claim_id": "C003", "relation": "consistent", "support": "data_supported"}]}


def test_facts_and_fill():
    v = facts(REVIEW)
    assert v == {"review_id": "SCR-20261001-2", "review_date": "2026-10-01", "review_n": "3"}
    assert fill("{review_n} assessments, {review_date} ({review_id})", v) == \
        "3 assessments, 2026-10-01 (SCR-20261001-2)"
    assert fill_all({"a": ["all {review_n}", 4]}, v) == {"a": ["all 3", 4]}


def test_check_agrees():
    assert check(REVIEW, {"relation": {"unclear": ["C002"], "extends": ["C001"]},
                          "all_data_supported": True}) == []


def test_check_reports_a_stale_list():
    p = check(REVIEW, {"relation": {"unclear": ["C002", "C003"]}})
    assert len(p) == 1 and "C003" in p[0]
    p = check(REVIEW, {"relation": {"extends": []}})
    assert len(p) == 1 and "C001" in p[0]


def test_check_reports_unsupported():
    r = dict(REVIEW, assessments=REVIEW["assessments"] + [{"claim_id": "C004", "relation": "unclear",
                                                           "support": "not_supported"}])
    assert any("C004" in x for x in check(r, {"all_data_supported": True}))


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
    print(f"{len(tests)} tests passed")
