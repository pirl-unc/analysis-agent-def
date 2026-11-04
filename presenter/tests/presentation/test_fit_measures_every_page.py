#!/usr/bin/env python3
"""Tests that `build_deck.py <deck> --fit` measures every text page a real build measures.

On 2026-10-14 context slide 2 of the full deck passed `--fit` and then stopped the real build
("does not fit at 10pt"): --fit stopped after the figures, before the context slides that follow
the sections, the guide slide a deck places at its end, and the audit statement, so none of them
was measured. Each test here lengthens one such page in a copy of the workspace and runs --fit on
that copy; the page must be reported as not fitting, and nothing under the real presentations/
is touched.

Each run lays out a whole deck, so these tests take about a minute each.

    python3 tests/presentation/test_fit_measures_every_page.py
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pytest

from _paths import LIB, PRES, PROJECT, full_deck_slides, stub_root  # noqa: E402
sys.path.insert(0, str(LIB / "lib"))
from project import review_dir_of  # noqa: E402
LONG = "This answer is lengthened by the test so that the page cannot fit at any size the builder allows. " * 40


def _fit(deck, mutate):
    """Run --fit on a copy of the workspace whose slides.json `mutate` has changed; returns its output.

    `deck` is an audience ("full", "collaborators") or a deck's own id. Each project names its decks
    itself, so the audience is resolved against decks.json rather than passed to the builder as an
    id: the builder takes ids, and a project whose full deck is called something else stopped with
    its usage line instead of running the case.
    """
    full_deck_slides()   # these cases need a project with a full deck's slide text
    decks = json.loads((PRES / "decks.json").read_text())["decks"]
    spec = next((d for d in decks if deck in (d.get("id"), d.get("audience"))), None)
    if spec is None:
        pytest.skip(f"{PROJECT} has no {deck} deck; this case builds one")
    deck = spec["id"]
    with tempfile.TemporaryDirectory() as tmp:
        root, ws, pres = stub_root(tmp)
        # The Scientific Context Review, which the deck's context slides are checked
        # against, sits beside the workspace in the per-agent shape and inside it in the
        # other; the copy keeps it where its own shape expects it.
        review = review_dir_of(PROJECT)
        if review.is_dir():
            dst = root / review.relative_to(PROJECT) if review.is_relative_to(PROJECT) else ws / review.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists():
                dst.symlink_to(review)
        shutil.copy(PRES / "decks.json", pres / "decks.json")
        for d in decks:
            src = PRES / d["dir"]
            dst = pres / d["dir"]
            dst.mkdir()
            for f in src.iterdir():
                if f.is_file() and f.suffix not in (".pptx", ".pdf"):
                    shutil.copy(f, dst / f.name)
        slides = pres / full_deck_slides().parent.name / "slides.json"
        s = json.loads(slides.read_text())
        mutate(s)
        slides.write_text(json.dumps(s, indent=1))
        # The library is given the copy's root, so it builds the copy and nothing under the real project.
        r = subprocess.run([sys.executable, str(LIB / "build_deck.py"), "--project", str(root), deck, "--fit"],
                           capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr


def test_unplaced_context_slide_is_measured():
    # The 2026-10-14 case: a context entry no section places is drawn after the sections.
    def mutate(s):
        placed = {x for sec in s.get("sections") or [] for x in sec.get("slides") or []}
        if not s.get("context"):
            pytest.skip(f"{PROJECT}'s slide text has no context slide; this case lengthens one")
        ctx = [c for c in s["context"] if c.get("id") not in placed]
        assert ctx, "the case needs a context entry no section places"
        ctx[0]["blocks"][0][1] = LONG
    code, out = _fit("full", mutate)
    assert code == 0, out
    assert "DOES NOT FIT: context slide" in out, out


def test_guide_placed_at_the_end_is_measured():
    def mutate(s):
        ov = ((s.get("audiences") or {}).get("collaborators")) or {}
        if not ov.get("guide_at_end"):
            pytest.skip(f"{PROJECT}'s slide text places no guide at the end of its "
                        f"collaborators deck; this case lengthens one")
        g = ov.setdefault("guide", {})
        g["blocks"] = [list(b) for b in g.get("blocks") or s["guide"]["blocks"]]
        g["blocks"][0][1] = LONG
    code, out = _fit("collaborators", mutate)
    assert code == 0, out
    assert "DOES NOT FIT: guide slide" in out, out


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
