#!/usr/bin/env python3
"""Tests of the built decks' figure labels (PRE-U18): each deck numbers its own figures, and beside
each full-deck figure the collaborators deck also shows, the full deck names that deck's number
for it. Read from the built .pptx files; skipped when a deck is not built.

    python3 tests/presentation/test_cross_ref.py
"""
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import PRES  # noqa: E402


def _slides(audience):
    for deck_yaml in PRES.glob("*/deck.yaml"):
        doc = yaml.safe_load(deck_yaml.read_text()) or {}
        if doc.get("audience") == audience:
            pptx = sorted(deck_yaml.parent.glob("*.pptx"))
            if pptx:
                from pptx import Presentation
                return doc, [(s.name, " ".join(sh.text_frame.text for sh in s.shapes if sh.has_text_frame))
                             for s in Presentation(pptx[0]).slides]
    return None, None


def test_full_deck_names_the_collaborators_number_of_each_shared_figure():
    full, fslides = _slides("full")
    collab, cslides = _slides("collaborators")
    if not fslides or not cslides:
        return
    # A figure the user split keeps one number with letters (9A to 9C) and counts once
    # (feedback/decisions.md, 2026-10-14).
    cnum = {}
    for name, _ in cslides:
        m = re.match(r"Figure (\d+[A-Z]?) (F\w+)$", name)
        if m:
            cnum[m.group(2)] = m.group(1)
    nums = sorted({int(re.match(r"\d+", v).group()) for v in cnum.values()})
    assert nums == list(range(1, len(nums) + 1))                       # 1 to N over its own figures
    for n in nums:
        letters = sorted(v[len(str(n)):] for v in cnum.values() if re.fullmatch(rf"{n}[A-Z]?", v))
        assert letters == [""] or letters == [chr(ord("A") + i) for i in range(len(letters))], (n, letters)
    assert set(cnum) == set(collab["figures"])
    fnum = {}
    for name, text in fslides:
        m = re.match(r"Analysis (\d+) text (F\w+)$", name)
        if not m:
            continue
        fid = m.group(2)
        fnum[fid] = int(m.group(1))
        assert text.startswith(f"Figure {m.group(1)}.")
        xr = re.findall(r"Collaborators deck, figure (\d+[A-Z]?)\b", text)
        assert xr == ([str(cnum[fid])] if fid in cnum else []), (fid, xr)
        assert not re.search(r"\bF\d{2}[a-z]?\b", text), f"{fid}'s text slide names a figure ID"
    assert sorted(fnum.values()) == list(range(1, len(fnum) + 1))


if __name__ == "__main__":
    test_full_deck_names_the_collaborators_number_of_each_shared_figure()
    print("ok")
