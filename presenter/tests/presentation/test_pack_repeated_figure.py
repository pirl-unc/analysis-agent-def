#!/usr/bin/env python3
"""Tests that a figure pack shows a figure once for each slides.json entry that names it.

On 2026-10-28 the Dotti review pack's slides.json gave the preparation comparison two entries, one per
claim it supports. The builder kept one entry per figure, so both pages became the second claim's and the
measuring pass then read that one entry twice and stopped ("a figure pack's entry gives only ..."). Each
entry must now give its own text page, under the figure's one number, with a page name of its own.

The test runs --fit on a copy of the bound project's workspace and touches nothing under the real
presentations/. It is skipped when the bound project has no figure pack naming a figure twice.

    python3 -m pytest tests/presentation/test_pack_repeated_figure.py
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB, PRES, WS  # noqa: E402


def _pack_with_repeat():
    """(deck entry, repeated figure ID) for a figure pack of the bound project, or skip."""
    try:
        decks = json.loads((PRES / "decks.json").read_text())["decks"]
    except (OSError, KeyError):
        pytest.skip(f"{PRES} has no decks.json")
    for d in decks:
        if d.get("audience") != "figure_pack":
            continue
        slides = json.loads((PRES / d["dir"] / "slides.json").read_text())["slides"]
        twice = [f for f, n in Counter(s["figure"] for s in slides).items() if n > 1]
        if twice:
            return d, twice[0]
    pytest.skip("the bound project has no figure pack that names a figure twice")


def test_each_entry_of_a_repeated_figure_gets_its_own_text_page():
    deck, fid = _pack_with_repeat()
    with tempfile.TemporaryDirectory() as tmp:
        ws = Path(tmp) / "workspace"
        (ws / "presentations").mkdir(parents=True)
        (ws.parent / "contract.lock.yaml").symlink_to(WS.parent / "contract.lock.yaml")
        for p in WS.iterdir():
            if p.name != "presentations":
                (ws / p.name).symlink_to(p)
        shutil.copy(PRES / "decks.json", ws / "presentations" / "decks.json")
        dst = ws / "presentations" / deck["dir"]
        dst.mkdir()
        for f in (PRES / deck["dir"]).iterdir():
            if f.is_file() and f.suffix not in (".pptx", ".pdf"):
                shutil.copy(f, dst / f.name)
        r = subprocess.run([sys.executable, str(LIB / "build_deck.py"), "--project", str(ws.parent), deck["id"],
                            "--fit"], capture_output=True, text=True)
    out = r.stdout + r.stderr
    assert "a figure pack's entry gives only" not in out, out
    assert "slide name used twice" not in out, out
    pages = re.findall(rf"figure (\w+) \({fid}\) text page, legend column", out)
    assert len(pages) == 2 and len(set(pages)) == 1, out


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
