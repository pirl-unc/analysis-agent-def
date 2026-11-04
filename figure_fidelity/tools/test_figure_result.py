#!/usr/bin/env python3
"""Self-test of the status roll-up in lib/figure_result.py.

What it pins is the rule the user decided on 2026-10-30 (audit_contract.md, "A
result's status from its checks"): a result whose must-run entry could not be run is
NOT_RUN however many other checks passed, and a NOT_RUN elsewhere, such as one colour
among translucent overplotted marks, is recorded with its cause and leaves the status
to the rest. The must-run entries are `inputs`, `axes`, `groups` and `words`.

Red first: before the change `Result.overall()` returned PASS unless every check was
NOT_RUN, so a figure whose axes nobody could read was reported as a figure that passed.

No project, no image and no R are needed: the roll-up reads the result document and the
figure id, so the test builds a document and calls the method on it.

    python3 tools/test_figure_result.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import figure_result as fr  # noqa: E402

failed = 0


def expect(ok, what):
    global failed
    print(f"{'ok  ' if ok else 'FAIL'} {what}")
    if not ok:
        failed += 1


def result_with(figure_id, *checks):
    """A Result that holds these (entry, panel, status) checks and nothing else."""
    r = object.__new__(fr.Result)
    r.figure_id = figure_id
    r.doc = {"checks": [{"check_id": fr.check_id(figure_id, entry, panel), "status": status}
                        for entry, panel, status in checks]}
    return r


expect(fr.MUST_RUN == ("inputs", "axes", "groups", "words"),
       "the must-run entries are the file, each panel's axes and legend, and the words")
expect(result_with("F21", ("axes", "B", "NOT_RUN"), ("points", "B", "PASS")).overall() == "NOT_RUN",
       "a panel whose axes could not be read is NOT_RUN, not PASS")
expect(result_with("F21", ("inputs", None, "NOT_RUN"), ("words", None, "PASS")).overall() == "NOT_RUN",
       "a figure whose file or sources could not be checked is NOT_RUN")
expect(result_with("F21", ("axes", "B", "PASS"), ("points", "B", "NOT_RUN")).overall() == "PASS",
       "a mark the picture cannot show leaves the rest of the audit PASS")
expect(result_with("F21", ("axes", "B", "NOT_RUN"), ("points", "B", "FAIL")).overall() == "FAIL",
       "a failed check still outranks a must-run entry that could not be run")
expect(result_with("F21", ("axes", "B", "NOT_RUN"), ("groups", "B", "WARN")).overall() == "WARN",
       "a warning still outranks a must-run entry that could not be run")
expect(result_with("F21").overall() == "NOT_RUN", "a result with no check at all is NOT_RUN")
expect(result_with("F21", ("axes", "B", "PASS"), ("words", None, "PASS")).overall() == "PASS",
       "a figure whose must-run entries passed is PASS")

print(f"{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
