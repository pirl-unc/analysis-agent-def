#!/usr/bin/env python3
"""Tests of lib/presentation/lib/story.py: a deck is ordered by the user's story.

    python3 tests/presentation/test_story.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB, PRES  # noqa: E402
sys.path.insert(0, str(LIB / "lib"))
from story import plan, subsections, figure_order, deck_numbers, number_figures  # noqa: E402
import pytest  # noqa: E402

STORY = {"title": "T", "sections": [
    {"id": "1", "label": "Section 1", "title": "first?", "notes": ["a note"]},
    {"id": "3", "label": "Section 3", "title": "third?", "notes": []},
    {"id": "3a", "label": "section 3a", "title": "third a?", "notes": []},
]}
SECTIONS = [{"id": "1", "slides": ["F2", "F1"]}, {"id": "3", "slides": []},
            {"id": "3a", "slides": ["rules", "F3"]}]


def test_slides_follow_the_story_not_the_file():
    p = plan(STORY, SECTIONS, ["F1", "F2", "F3"], {"F1", "F2", "F3"}, {"rules"})
    assert [s["id"] for s in p] == ["1", "3", "3a"]
    assert p[0]["items"] == [("fig", "F2"), ("fig", "F1")]
    assert p[2]["items"] == [("ctx", "rules"), ("fig", "F3")]
    assert p[0]["notes"] == ["a note"] and p[0]["q"] == "first?"


def test_an_unplaced_slide_goes_to_additional_results():
    p = plan(STORY, SECTIONS, ["F1", "F2", "F3", "F9"], {"F1", "F2", "F3", "F9"}, {"rules"})
    assert p[-1]["id"] == "extra" and p[-1]["items"] == [("fig", "F9")]


def test_a_slide_the_audience_drops_leaves_its_section_empty():
    p = plan(STORY, SECTIONS, ["F1", "F2"], {"F1", "F2", "F3"}, {"rules"})
    assert p[2]["items"] == [("ctx", "rules")]


def test_mismatches_stop_the_build():
    for sections, figs in ((SECTIONS[:2], {"F1", "F2", "F3"}),                       # a story section missing
                           ([{"id": "1", "slides": ["F1", "F1"]}] + SECTIONS[1:], {"F1", "F2", "F3"}),  # placed twice
                           (SECTIONS, {"F1", "F2"})):                                   # no such slide
        try:
            plan(STORY, sections, sorted(figs), figs, {"rules"})
        except ValueError:
            continue
        raise AssertionError(f"no error for {sections}")


def test_subsections():
    p = plan(STORY, SECTIONS, ["F1", "F2", "F3"], {"F1", "F2", "F3"}, {"rules"})
    assert [s["id"] for s in subsections(p, "3")] == ["3a"]
    assert subsections(p, "1") == []


def test_the_supplement_follows_the_story_in_its_own_order():
    sup = {"label": "Supplement", "q": "Supplementary figures", "ctx": "c", "slides": ["F9", "F8"]}
    p = plan(STORY, SECTIONS, ["F1", "F2", "F3", "F8", "F9"], {"F1", "F2", "F3", "F8", "F9"}, {"rules"},
             supplement=sup)
    assert [s["id"] for s in p] == ["1", "3", "3a", "S"]
    assert p[-1]["items"] == [("fig", "F9"), ("fig", "F8")] and p[-1]["label"] == "Supplement"
    assert figure_order(p) == ["F2", "F1", "F3", "F9", "F8"]


def test_a_deck_without_the_supplement_figures_has_no_supplement():
    sup = {"q": "Supplementary figures", "slides": ["F9"]}
    p = plan(STORY, SECTIONS, ["F1", "F2"], {"F1", "F2", "F3", "F9"}, {"rules"}, supplement=sup)
    assert [s["id"] for s in p] == ["1", "3", "3a"]


def test_a_context_entry_the_deck_leaves_out_is_skipped():
    p = plan(STORY, SECTIONS, ["F1", "F2", "F3"], {"F1", "F2", "F3"}, set(), all_ctx={"rules"})
    assert p[2]["items"] == [("fig", "F3")]
    try:
        plan(STORY, SECTIONS, ["F1", "F2", "F3"], {"F1", "F2", "F3"}, set())
    except ValueError:
        return
    raise AssertionError("a context id no entry has must stop the build")


def test_another_decks_numbers_follow_its_own_figures_and_overrides():
    doc = {"slides": [{"figure": f} for f in ("F1", "F2", "F3", "F9")],
           "context": [{"id": "rules", "audiences": {"collaborators": {"omit": True}}}],
           "sections": [{"id": "1", "slides": ["F2", "F1"]}, {"id": "3", "slides": []},
                        {"id": "3a", "slides": ["rules", "F3"],
                         "audiences": {"collaborators": {"slides": ["F9", "F3"]}}}],
           "supplement": {"q": "S", "slides": []}}
    deck = {"audience": "collaborators", "figures": ["F1", "F3", "F9"], "story": STORY}
    # F2 is not the deck's, the omitted rules entry is skipped, and 3a's override reorders it.
    assert deck_numbers(deck, doc, {"F1", "F2", "F3", "F9"}, {"rules"}) == {"F1": 1, "F9": 2, "F3": 3}


def test_no_story_keeps_the_file_order():
    p = plan(None, None, ["F1", "F2"], {"F1", "F2"}, set())
    assert len(p) == 1 and p[0]["items"] == [("fig", "F1"), ("fig", "F2")]


def test_number_figures_plain():
    assert number_figures(["F1", "F2", "F3"]) == {"F1": 1, "F2": 2, "F3": 3}


def test_number_figures_group_shares_one_number():
    # The user's 9A, 9B and 9C (2026-10-14): one figure over three slides, and the next is 10.
    got = number_figures(["F1", "F31", "F33", "F34", "F32"], [["F31", "F33", "F34"]])
    assert got == {"F1": 1, "F31": "2A", "F33": "2B", "F34": "2C", "F32": 3}


def test_number_figures_group_not_shown_is_skipped():
    assert number_figures(["F1", "F2"], [["F8", "F9"]]) == {"F1": 1, "F2": 2}


def test_number_figures_group_must_be_consecutive_and_whole():
    with pytest.raises(ValueError, match="not consecutive"):
        number_figures(["F1", "F2", "F3"], [["F1", "F3"]])
    with pytest.raises(ValueError, match="shows only"):
        number_figures(["F1", "F2"], [["F2", "F9"]])


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
