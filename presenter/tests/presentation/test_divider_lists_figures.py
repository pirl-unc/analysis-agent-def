#!/usr/bin/env python3
"""Tests that a deck with a story draws each section's divider, with the figures the section holds.

On 2026-10-29 a dry run of the Dotti full deck, on stub slide text, stopped inside divider_slide() with
"list indices must be integers or slices, not str": the commit of 2026-10-28 that lets a figure pack show
a figure once per entry made the per-figure map hold a list of entries, and the divider still read the
question from it as from one entry. Every deck with a story, the Brudno decks included, would have stopped
there. The divider now reads the entry the deck shows.

The test builds a one-figure full deck with a two-section story on a copy of the bound project's workspace,
with stub slide text and process table and the figure's legend in the panelled form the decks read, and
runs --fit, which measures the dividers. It touches nothing under the real project. It is skipped when the
bound project has no figure or no artifact manifest.

    python3 -m pytest tests/presentation/test_divider_lists_figures.py
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB, WS, stub_root  # noqa: E402


def _figure_and_claim():
    """(figure directory, a stated claim whose evidence names the figure), or skip."""
    try:
        claims = yaml.safe_load((WS / "claims" / "claims.yaml").read_text())["claims"]
    except (OSError, KeyError, TypeError):
        pytest.skip(f"{WS} has no claims file")
    for d in sorted((WS / "figures").glob("F*")):
        fid = d.name.split("_")[0]
        for c in claims:
            if c.get("status") == "stated" and any(e.get("id") == fid for e in c.get("evidence") or []):
                return d, c["claim_id"]
    pytest.skip(f"{WS} has no figure that a stated claim cites")


def test_a_story_deck_draws_its_dividers():
    fig_dir, cid = _figure_and_claim()
    fid = fig_dir.name.split("_")[0]
    with tempfile.TemporaryDirectory() as tmp:
        root, ws, pres = stub_root(tmp, skip=("presentations", "figures"))
        (pres / "deck").mkdir(parents=True)
        (ws / "figures").mkdir()
        # The figure's own folder is copied, so its manifest can carry a panelled legend.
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
        story = {"title": "Stub", "sections": [{"id": "1", "label": "Section 1", "title": "First", "notes": []},
                                               {"id": "2", "label": "Section 2", "title": "Second", "notes": []}]}
        (pres / "decks.json").write_text(json.dumps({
            "project": {"name": "Stub", "design_note": "stub design note"},
            "decks": [{"id": "deck", "dir": "deck", "audience": "full", "story": story}]}))
        entry = {"figure": fid, "claims": [cid], "q": "Stub question?", "ctx": "Stub.", "answer": "Stub.",
                 "limits": "Stub.", "caveat": "Stub.", "methods": ["Stub."], "panels": [["", "Q?", "R.", "A."]]}
        (pres / "deck" / "slides.json").write_text(json.dumps({
            "subtitle": "Stub.", "title_found": "Stub.", "closing_q": "Stub?", "closing_ctx": "Stub.",
            "closing": [["Stub.", "Stub."]], "closing_level": "Stub.", "claims": [],
            "guide": {"q": "Stub?", "ctx": "Stub.", "claims": [], "blocks": [["Stub?", "Stub."]]},
            "sections": [{"id": "1", "q": "First?", "slides": [fid]},
                         {"id": "2", "q": "Second?", "slides": [], "gap": "Stub gap."}],
            "slides": [entry]}))
        r = subprocess.run([sys.executable, str(LIB / "build_deck.py"), "--project", str(root), "deck", "--fit"],
                           capture_output=True, text=True)
    out = r.stdout + r.stderr
    assert r.returncode == 0, out
    assert "list indices must be integers" not in out, out
    assert "0 column(s) do not fit" in out, out


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
