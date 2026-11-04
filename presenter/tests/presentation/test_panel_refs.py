#!/usr/bin/env python3
"""Tests of lib/presentation/lib/panel_refs.py: a Methods bullet's panel letters are written from
the figure's manifest, and a typed letter stops the build.

The case is figure 2 (F12) on 2026-10-14: its panels were reordered and its Methods bullets kept the
old letters.

    python3 tests/presentation/test_panel_refs.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB, PRES, PROJECT, full_deck_slides  # noqa: E402
sys.path.insert(0, str(LIB / "lib"))
from panel_refs import bare_labels, fill, methods  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_fit_measures_every_page import _fit  # noqa: E402  (runs --fit on a copy of the workspace)


def _f12(order):
    """F12's manifest with its panels lettered in `order`, a list of panel IDs from A."""
    return {"figure_id": "F12", "panels": [{"panel_id": pid, "letter": "ABCD"[k]} for k, pid in enumerate(order)]}


BULLETS = ["{panel:P016}: CD8 is called when CD8B is detected and CD4 is not. {panel:P017}: the cell-type call "
           "repeated with the construct genes added to the T-cell markers.",
           "{panel:P015}: per gene, rate in T cells with an scFv UMI over those without."]


def test_letters_follow_the_manifest_after_a_reordering():
    before, _ = methods(BULLETS, _f12(["P015", "P016", "P017", "P018"]))
    after, problems = methods(BULLETS, _f12(["P016", "P017", "P015", "P018"]))
    assert problems == []
    assert before[0].startswith("B: CD8 is called") and ". C: the cell-type call" in before[0]
    assert before[1].startswith("A: per gene")
    assert after[0].startswith("A: CD8 is called") and ". B: the cell-type call" in after[0]
    assert after[1].startswith("C: per gene")


def test_a_typed_letter_is_refused():
    # The 2026-10-14 bullets, as typed: after the reordering nothing tied "C:" to the ratio panel.
    typed = ["A: CD8 is called when CD8B is detected and CD4 is not. B: the cell-type call repeated.",
             "C: per gene, rate in T cells with an scFv UMI over those without."]
    _, problems = methods(typed, _f12(["P016", "P017", "P015", "P018"]))
    assert len(problems) == 2
    assert "A, B" in problems[0] and "C" in problems[1]


def test_typed_label_forms():
    assert bare_labels("A, B: a cell is high on a signature") == ["A, B"]
    assert bare_labels("thinned 40 times from that seed. C: Spearman rho") == ["C"]
    assert bare_labels("{fig:F12}'s CD8B rule only shows it. D: scFv UMIs over all unique UMIs.") == ["D"]
    assert bare_labels("A–C: the same cells") == ["A–C"]


def test_ordinary_text_is_not_a_label():
    assert bare_labels("CD4 against CD8 module scores; ratio of rates per 10,000 unique UMIs") == []
    assert bare_labels("limma's cameraPR, which allows for correlation") == []
    assert bare_labels("Hallmark set: HALLMARK_MYC_TARGETS_V1") == []
    assert bare_labels("{panel:P016}: CD8 is called") == []


def test_unknown_panel_is_refused():
    _, problems = methods(["{panel:P079}: per gene"], _f12(["P015", "P016", "P017", "P018"]))
    assert len(problems) == 1 and "P079" in problems[0]
    try:
        fill("{panel:P079}", _f12(["P015"]))
    except ValueError:
        pass
    else:
        raise AssertionError("an unknown panel ID was filled")


def test_the_builder_refuses_a_typed_letter():
    # The builder itself, on a copy of the workspace, with one figure's first Methods bullet typing
    # its panel label as F12's bullets did on 2026-10-14. Whichever figure of the bound project
    # carries Methods bullets will do; naming F12 skipped every project of this tree that has no
    # figure of that number. About a minute.
    import pytest

    def mutate(s):
        entry = next((x for x in s["slides"] if x.get("methods")), None)
        if entry is None:
            pytest.skip(f"{PROJECT}'s slide text has no figure with a Methods bullet; this case types "
                        "a letter in one")
        entry["methods"] = ["A: this bullet types its panel label."] + entry["methods"][1:]
    code, out = _fit("full", mutate)
    assert code != 0 and "types the panel label(s) A" in out, out


def test_no_stored_bullet_types_a_letter():
    import json
    s = json.loads(full_deck_slides().read_text())
    typed = [(x["figure"], b[:40]) for x in s["slides"]
             for e in [x] + [v for v in (x.get("audiences") or {}).values() if v]
             for b in e.get("methods") or [] if bare_labels(b)]
    assert typed == [], typed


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
