#!/usr/bin/env python3
"""Tests of the title slide, the figure page and the slide text's checksum in deck.yaml.

On 2026-10-29 the user reviewed the Dotti collaborators deck and asked for the figure page to carry
the question and the figure and nothing else (PRE-U21): the answer and the main caveat had been
drawn on it, and the caveat now goes on the text page. The same review found the title slide's
subtitle and "What we found" line drawn over a title that wrapped to five lines, because they sat
at fixed positions; they are now placed under the title's measured height. And a deck had been
drawn from slide text that changed two minutes before its build finished, with nothing in
deck.yaml to show it, so deck.yaml now records the checksum of the slides.json bytes the build read.

On 2026-11-02 the user put the figure's main finding at the bottom of its text page, under both
columns, where it had opened the right column; the case below reads the geometry a fit run prints.

Each test builds a one-figure full deck on a copy of the bound project's workspace, with stub
slide text, and touches nothing under the real project. They are skipped when the bound project
has no figure that a stated claim cites, or no artifact manifest.

    python3 -m pytest tests/presentation/test_title_and_figure_page.py
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB, WS, stub_root  # noqa: E402
from test_divider_lists_figures import _figure_and_claim  # noqa: E402

LONG_TITLE = ("A deck title long enough to wrap to several lines on the title slide, as the Dotti collaborators "
              "deck's title did on 2026-10-29, so that a fixed position under it would be drawn over it")


def _stub_project(tmp, title):
    """A one-figure full deck on a copy of the bound workspace, in that project's own shape; returns
    the project root and the folder the deck is built into."""
    fig_dir, cid = _figure_and_claim()
    fid = fig_dir.name.split("_")[0]
    root, ws, pres = stub_root(tmp, skip=("presentations", "figures"))
    (pres / "deck").mkdir(parents=True)
    (ws / "figures").mkdir()
    dst = ws / "figures" / fig_dir.name
    shutil.copytree(fig_dir, dst, symlinks=True)
    m = yaml.safe_load((dst / "manifest.yaml").read_text())
    m["legend"] = {"preamble": "Stub preamble.", "panels": {"P001": "Stub panel."}}
    m["panels"] = [{"panel_id": "P001", "letter": "A"}]
    (dst / "manifest.yaml").write_text(yaml.safe_dump(m, sort_keys=False))
    process = {}
    for a in sorted((WS / "artifacts").glob("A*/manifest.yaml")):
        am = yaml.safe_load(a.read_text())
        status = am["operation"].get("method_status")
        process[a.parent.name.split("_")[0]] = {
            "stage": "Stub stage", "summary": "Stub.", "what": ["Stub."], "why": "Stub.",
            "approach": "Standard" if status == "standard" else "Project choice", "because": "Stub.",
            "cite": [c["id"] for c in am["operation"].get("citations") or []]}
    if not process:
        pytest.skip(f"{WS} has no artifact manifest")
    (pres / "deck" / "process.json").write_text(json.dumps(process))
    story = {"title": title, "sections": [{"id": "1", "label": "Section 1", "title": "First", "notes": []}]}
    (pres / "decks.json").write_text(json.dumps({
        "project": {"name": "Stub", "design_note": "stub design note"},
        "decks": [{"id": "deck", "dir": "deck", "audience": "full", "audience_note": "stub", "story": story}]}))
    entry = {"figure": fid, "claims": [cid], "q": "Stub question?", "ctx": "Stub.", "answer": "Stub answer.",
             "limits": "Stub.", "caveat": "Stub caveat.", "methods": ["Stub."], "panels": [["", "Q?", "R.", "A."]]}
    (pres / "deck" / "slides.json").write_text(json.dumps({
        "subtitle": "A stub subtitle that runs to more than one line on the title slide, so that its height "
                    "counts too when the line under it is placed.",
        "title_found": "Stub finding.", "closing_q": "Stub?", "closing_ctx": "Stub.",
        "closing": [["Stub.", "Stub."]], "closing_level": "Stub.", "claims": [],
        "guide": {"q": "Stub?", "ctx": "Stub.", "claims": [], "blocks": [["Stub?", "Stub."]]},
        "sections": [{"id": "1", "q": "First?", "slides": [fid]}],
        "slides": [entry]}))
    return root, pres


def _run(root, *args):
    r = subprocess.run([sys.executable, str(LIB / "build_deck.py"), "--project", str(root), "deck", *args],
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def test_a_long_title_pushes_the_lines_under_it_down():
    with tempfile.TemporaryDirectory() as tmp:
        root, _ = _stub_project(tmp, LONG_TITLE)
        code, out = _run(root, "--fit")
    assert code == 0, out
    lay = re.search(r"title slide, title ([\d.]+) pt at ([\d.]+) to ([\d.]+) in; subtitle [\d.]+ pt at ([\d.]+) to "
                    r"([\d.]+) in; found [\d.]+ pt at ([\d.]+) to ([\d.]+) in", out)
    assert lay, out
    _, t0, t1, s0, s1, f0, f1 = map(float, lay.groups())
    assert t1 - t0 > 1.5, "the case needs a title of three lines or more"
    assert t1 <= s0 and s1 <= f0 and f1 < 6.8, out


def test_the_main_finding_is_the_last_block_of_the_narrative_column():
    # The user's layout of 2026-11-03, relayed by the Dotti manager: the narrative column runs
    # context, methods, the panel entries, the limitations, and the main finding last. The finding
    # was a band across the bottom of both columns from 2026-11-02 until then, and opened the
    # column before that (PRE-U21, PRE-U27).
    with tempfile.TemporaryDirectory() as tmp:
        root, _ = _stub_project(tmp, "Stub title")
        code, out = _run(root, "--fit")
    assert code == 0, out
    lay = re.search(r"text page, columns ([\d.]+) to ([\d.]+) in, main finding last in the narrative column", out)
    assert lay, out
    columns_top, columns_end = map(float, lay.groups())
    assert columns_top < columns_end, out
    assert 6.5 < columns_end <= 7.3, out                 # both columns run to the floor the page shares
    assert "main finding " not in out.replace("main finding last", ""), out   # no band of its own


def test_the_figure_page_holds_the_question_and_the_figure_and_deck_yaml_the_slide_text():
    pptx = pytest.importorskip("pptx")
    with tempfile.TemporaryDirectory() as tmp:
        root, pres = _stub_project(tmp, "Stub title")
        slides = pres / "deck" / "slides.json"
        want = hashlib.sha256(slides.read_bytes()).hexdigest()
        code, out = _run(root)
        for tool in ("soffice", "qpdf"):
            if code != 0 and tool in out.lower():
                pytest.skip(f"no {tool} in this image, which the build needs: " + out[-300:])
        assert code == 0, out
        deck = pres / "deck"
        rec = yaml.safe_load((deck / "deck.yaml").read_text())
        assert rec["inputs"]["slide_text"] == {"path": "slides.json", "sha256": want}
        prs = pptx.Presentation(str(next(deck.glob("*.pptx"))))
    by_name = {s.name: s for s in prs.slides}
    fig = next(s for n, s in by_name.items() if n.startswith("Analysis 1 figure"))
    text = [sh.text_frame.text for sh in fig.shapes if sh.has_text_frame and sh.text_frame.text.strip()]
    pictures = [sh for sh in fig.shapes if sh.shape_type == 13]
    assert len(pictures) == 1 and len(text) == 1 and "Stub question?" in text[0], text
    page = next(s for n, s in by_name.items() if n.startswith("Analysis 1 text"))
    words = " ".join(sh.text_frame.text for sh in page.shapes if sh.has_text_frame)
    # The limitations carry the main caveat, and the context opens the column (the user, 2026-11-03).
    assert "Limitations." in words and "Stub caveat." in words and "Stub answer." in words
    assert "Main caveat." not in words and "Why we asked." not in words
    assert "Context." in words


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
