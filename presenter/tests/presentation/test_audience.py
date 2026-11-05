#!/usr/bin/env python3
"""Tests of lib/presentation/lib/audience.py and of the decks it governs: the collaborators deck
shows no independent check, the full deck shows every one (D-136, PRE-U11, PCI-V11).

    python3 tests/presentation/test_audience.py
"""
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB, PRES, full_deck_slides  # noqa: E402
from project import slide_text_dir  # noqa: E402
sys.path.insert(0, str(LIB / "lib"))
from audience import shows_checks, check_mentions, chain_traces, figure_count, MAX_FIGURE_SLIDES  # noqa: E402



def test_only_the_full_deck_shows_checks():
    assert shows_checks("full") is True
    assert shows_checks("collaborators") is False


def test_unknown_audience_stops():
    try:
        shows_checks("lab-head")
    except SystemExit:
        return
    raise AssertionError("an audience the contract does not name must stop the build")


def test_mentions_of_the_checks_are_found():
    for t in ["Independent verification: 3 checks in the statistics audit of C001 did not use the analysis's own code",
              "12 independent checks →",
              "Independent checks of this result (page 1 of 2)",
              "Independently verified observation by checking:",
              "What is an independent check?"]:
        assert check_mentions([t]) == [t], t


def test_other_uses_of_independent_are_not_mentions():
    assert check_mentions(["Each condition is one manufacturing sample, so these need independent replication",
                           "An independent Scientific Context Review read every claim",
                           "independently of reverse transcription and integration",
                           "Two independent Hallmark interferon sets name the interferon programme",
                           "Independent audit agents check the outputs."]) == []


def _guide(audience):
    # A project may keep one slide file per deck, or one with an `audiences` override: this audience's
    # own deck's file is read first, so the override is reached only where it is what the project uses.
    decks = json.loads((PRES / "decks.json").read_text())["decks"]
    own = next((d for d in decks if d.get("audience") == audience), None)
    path = slide_text_dir(PRES, decks, own) / "slides.json" if own else full_deck_slides()
    doc = json.loads(path.read_text())
    # An audience's guide is the top-level `audiences` override's `guide`, merged over the shared one.
    g = dict(doc["guide"], **(((doc.get("audiences") or {}).get(audience) or {}).get("guide") or {}))
    blocks = ((g.get("audiences") or {}).get(audience) or {}).get("blocks") or g["blocks"]
    return [g["q"], g.get("ctx", "")] + [q + "  " + a for q, a in blocks]


def test_guide_describes_the_checks_only_for_the_full_deck():
    assert check_mentions(_guide("full"))
    assert check_mentions(_guide("collaborators")) == []


def _built(audience):
    """The slide texts of the built deck for this audience, or None if it is not built."""
    for deck_yaml in PRES.glob("*/deck.yaml"):
        if (yaml.safe_load(deck_yaml.read_text()) or {}).get("audience") == audience:
            pptx = sorted(deck_yaml.parent.glob("*.pptx"))
            if not pptx:
                return None
            from pptx import Presentation
            return [sh.text_frame.text for s in Presentation(pptx[0]).slides for sh in s.shapes if sh.has_text_frame]
    return None


def test_built_collaborators_deck_shows_no_check():
    texts = _built("collaborators")
    if texts is not None:
        assert check_mentions(texts) == []


def test_built_full_deck_shows_the_checks():
    texts = _built("full")
    if texts is not None:
        assert any("Independently verified observation" in t for t in texts)


def test_chain_traces_find_ids_statuses_and_chain_slides():
    found = chain_traces([("Figure 1 F12", ["CD8A and HSPA1A rise; CD247 too", "as A12c calls (C017)"]),
                          ("Figure 2 F17", ["Status: PASS"]),
                          ("Audits", ["Every result passed; one is ACCEPTED"]),
                          ("Provenance 3 F20", ["x"])], audit_slide="Audits")
    assert any("A12c" in p for p in found) and any("C017" in p for p in found)
    assert any("PASS" in p for p in found) and not any("ACCEPTED" in p for p in found)
    assert any("Provenance 3" in p for p in found)
    assert not any("CD8A" in p or "HSPA1A" in p or "CD247" in p for p in found)
    assert MAX_FIGURE_SLIDES == 10


def test_three_digit_ids_are_found_and_hyphenated_requirement_ids_are_not():
    # The Hess project numbers its artifacts and figures with three digits; DH82-A01 is a requirement.
    found = chain_traces([("Figure 1 text F001", ["Source: artifact A005, as figure F001 uses (claims C073)",
                                                  "binding is not expression (DH82-A01, DH82-V03)"])],
                         audit_slide="Audits")
    assert any("A005" in p for p in found) and any("F001" in p for p in found) and any("C073" in p for p in found)
    assert not any("DH82" in p for p in found)


def test_a_figure_pack_shows_no_check():
    assert shows_checks("figure_pack") is False


def test_figures_are_counted_by_number_not_by_page():
    names = ["Title", "Guide", "Section 1", "Figure 1 text F08", "Figure 1 F08", "Figure 2 text F12", "Figure 2 F12",
             "Audits", "Figures in the full deck"]
    assert figure_count(names) == 2
    assert figure_count([f"Figure {k} text F{k:02d}" for k in range(1, 12)]
                        + [f"Figure {k} F{k:02d}" for k in range(1, 12)]) == 11


def test_built_collaborators_deck_carries_no_chain():
    for deck_yaml in PRES.glob("*/deck.yaml"):
        if (yaml.safe_load(deck_yaml.read_text()) or {}).get("audience") != "collaborators":
            continue
        pptx = sorted(deck_yaml.parent.glob("*.pptx"))
        if not pptx:
            return
        from pptx import Presentation
        slides = [(s.name, [sh.text_frame.text for sh in s.shapes if sh.has_text_frame])
                  for s in Presentation(pptx[0]).slides]
        assert chain_traces(slides, audit_slide="Audits") == []
        assert figure_count([n for n, _ in slides]) <= MAX_FIGURE_SLIDES
        wanted = 1 if (yaml.safe_load(deck_yaml.read_text()) or {}).get("audit_statement_slide", True) else 0
        assert [n for n, _ in slides].count("Audits") == wanted


def test_a_pack_may_name_its_own_claims_and_their_status_and_nothing_else():
    slides = [("Figure 1 text F001", ["Claim C002 (status stated; audits: PASS). Overlap rises.",
                                      "A006 holds the values; C009 says more."])]
    out = chain_traces(slides, audit_slide="Audits", allow_ids={"C002"}, status_ok=True)
    assert len(out) == 2 and any("A006" in o for o in out) and any("C009" in o for o in out)
    assert not any("PASS" in o or "C002" in o for o in out)


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    import pytest
    skipped = 0
    for t in tests:
        try:
            t()
        except pytest.skip.Exception as e:
            skipped += 1
            print(f"skipped {t.__name__}: {e}")
    print(f"{len(tests) - skipped} tests passed, {skipped} skipped")
