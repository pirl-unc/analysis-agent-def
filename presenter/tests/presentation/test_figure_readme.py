#!/usr/bin/env python3
"""Tests of lib/presentation/lib/figure_readme.py: a figure pack's text page is the figure's README.

The Hess lab figure pack of 2026-10-23 was first built by a generator written for it; it is now built by
the library, which reads each figure's text from its README at build time and lets the pack's
slides.json only take IDs out (PRE-M14, PRE-U13). These tests hold the two README forms in use, the
question taken from the right place, and an edit that cannot restate a number.

    python3 tests/presentation/test_figure_readme.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB  # noqa: E402
sys.path.insert(0, str(LIB / "lib"))
from figure_readme import entry  # noqa: E402

RUNIN = """# F001: A flow

## Scientific question

Of the records, how many are placed?

## Slide text, moved off the figure

**Legend.** Records by `type`. Source: artifact `A005`, the 443 records.

**Context and caveats.** A record not placed is not thereby not a variant.

**Question and answer.** Of the records, how many are placed? Of 443, 280 are placed (claim C023).

## Figure-specific filters

None.

## Figure-specific transforms

One count per path.

## Limitations

Not on the page.
"""

SECTIONS = """# F006: Candidates by source

## Scientific question

For each clone, how many candidates does the run report? The numbers are the run's own.

## Legend

Reported candidates (`A042`), by source.

## Context and caveats

Kept apart.

Drawn beside {F003}.

## Question and answer

The run reports 347 candidates.
"""


def test_run_in_form_gives_every_block_with_marks_removed():
    e = entry(RUNIN, fid="F001")
    assert e["q"] == "Of the records, how many are placed?"
    assert e["answer"] == "Of 443, 280 are placed (claim C023)."
    assert e["legend"] == "Records by type. Source: artifact A005, the 443 records."
    assert e["limits"] == "A record not placed is not thereby not a variant."
    assert e["methods"] == ["Filters: None.", "Transforms: One count per path."]


def test_answer_without_a_question_takes_the_first_question_of_the_scientific_question():
    e = entry(SECTIONS, fid="F006")
    assert e["q"] == "For each clone, how many candidates does the run report?"
    assert e["answer"] == "The run reports 347 candidates."
    assert e["limits"] == "Kept apart. Drawn beside {F003}."
    assert e["methods"] == []


def test_edits_take_ids_out_and_keep_the_readme_numbers():
    e = entry(RUNIN, {"legend": [["artifact A005, the 443", "the 443"]],
                      "answer": [[" (claim C023)", ""]]}, fid="F001")
    assert e["legend"] == "Records by type. Source: the 443 records."
    assert e["answer"] == "Of 443, 280 are placed."


def test_an_edit_that_adds_a_number_is_refused():
    try:
        entry(RUNIN, {"answer": [["280 are placed", "281 are placed"]]}, fid="F001")
    except ValueError as e:
        assert "adds the number(s) 281" in str(e)
    else:
        raise AssertionError("an edit that restates a number was accepted")


def test_a_figure_reference_is_not_a_number():
    e = entry(RUNIN, {"limits": [["a variant.", "a variant, as {fig:F002} shows."]]}, fid="F001")
    assert e["limits"].endswith("as {fig:F002} shows.")


def test_an_edit_must_match_exactly_once():
    for edits in ({"legend": [["not in the text", ""]]}, {"legend": [["s", "z"]]}):
        try:
            entry(RUNIN, edits, fid="F001")
        except ValueError as e:
            assert "not once" in str(e)
        else:
            raise AssertionError(f"{edits} was accepted")


def test_a_readme_without_a_block_stops():
    try:
        entry("# F009\n\n**Legend.** Only a legend.\n", fid="F009")
    except ValueError as e:
        assert "Context and caveats" in str(e)
    else:
        raise AssertionError("a README without its blocks was accepted")


CONTRACT_SHAPE = """# F001: Morisita-Horn heatmap

## Scientific question

How much does each library share with each other one? Weighted by abundance.

## Population shown

All seven libraries, 49 tiles.

## Transforms

* The diagonal is set to NA.

## Axes and scale

* Fill: similarity, 0 to 1.
* Each tile prints its value.

## Limitations

* Descriptive only.
* A006 holds the unrounded values.
"""


def test_a_readme_without_slide_text_gives_its_own_sections_and_says_it_has_no_legend():
    e = entry(CONTRACT_SHAPE, {"limits": [["A006 holds", "The overlap table holds"]]}, fid="F001")
    assert e["has_legend"] is False
    assert e["q"] == "How much does each library share with each other one?"
    assert e["answer"] == ""
    assert e["legend"] == ("Population shown: All seven libraries, 49 tiles. Axes and scale: Fill: similarity, "
                           "0 to 1. Each tile prints its value.")
    assert e["limits"] == "Descriptive only. The overlap table holds the unrounded values."
    assert e["methods"] == ["The diagonal is set to NA."]


def test_a_readme_with_slide_text_has_a_legend():
    e = entry(RUNIN, fid="F001")
    assert e["has_legend"] is True
    assert "contract_shape" not in e


def test_a_contract_shaped_readme_with_a_legend_gives_the_legend_and_its_limitations():
    readme = CONTRACT_SHAPE.replace("## Population shown", "## Legend\n\nSimilarity of each pair, from `A006`.\n\n"
                                    "## Population shown")
    e = entry(readme, {"legend": [["from A006", "from the overlap table"]]}, fid="F001")
    assert e["has_legend"] is True and e["contract_shape"] is True
    assert e["legend"] == "Similarity of each pair, from the overlap table."
    assert e["limits"] == "Descriptive only. A006 holds the unrounded values."
    assert e["methods"] == ["The diagonal is set to NA."]


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
    print(f"{len(tests)} tests passed")
