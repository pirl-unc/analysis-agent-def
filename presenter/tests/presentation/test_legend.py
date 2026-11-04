#!/usr/bin/env python3
"""Tests of lib/presentation/lib/legend.py: a figure's legend is its manifest's, in the figure's
letter order, and a deck may only delete from it (D-207, D-208).

    python3 tests/presentation/test_legend.py
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB, PRES  # noqa: E402
sys.path.insert(0, str(LIB / "lib"))
from legend import legend, letters  # noqa: E402


def _man(**over):
    m = {"figure_id": "F99",
         "panels": [{"panel_id": "P012", "letter": "B"}, {"panel_id": "P011", "letter": "A"}],
         "legend": {"preamble": "T cells of five arms.   Each arm is one sample.",
                    "panels": {"P011": "Mean score per arm; grey line joins the two.",
                               "P012": "Rank change after thinning."}}}
    m.update(over)
    return m


def test_letter_order_and_whitespace():
    lg = legend(_man())
    assert lg["pre"] == "T cells of five arms. Each arm is one sample."
    assert lg["parts"] == [["A", "Mean score per arm; grey line joins the two."], ["B", "Rank change after thinning."]]


def test_cut_deletes_exact_span_only():
    lg = legend(_man(), {"P011": ["; grey line joins the two"], "preamble": ["Each arm is one sample."]})
    assert lg["parts"][0] == ["A", "Mean score per arm."]
    assert lg["pre"] == "T cells of five arms."


def test_cut_not_found_stops():
    with pytest.raises(ValueError, match="found 0 times"):
        legend(_man(), {"P011": ["a sentence the manifest does not hold"]})


def test_cut_unknown_panel_stops():
    with pytest.raises(ValueError, match="P077"):
        legend(_man(), {"P077": ["x"]})


def test_legend_panels_must_match_manifest_panels():
    m = _man()
    m["panels"] = m["panels"][:1]
    with pytest.raises(ValueError, match="not the manifest's panels"):
        legend(m)


def test_no_legend_stops():
    with pytest.raises(ValueError, match="no legend"):
        legend(_man(legend={}))


def test_one_panel_has_no_letter():
    m = _man(panels=[{"panel_id": "P060", "letter": "A"}], legend={"preamble": "Pre.", "panels": {"P060": "Table."}})
    assert legend(m) == {"pre": "Pre.", "parts": [], "post": "Table."}
    assert letters(m) == [""]
    assert letters(_man()) == ["A", "B"]


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
