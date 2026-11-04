"""Where the presenter's library and the project under test are, for the tests in this folder.

The library is in this repository (/workspace/lib/presentation/). The project is given, never worked
out from a file's location: PRESENTER_PROJECT names its root (the directory holding contract.lock.yaml
and workspace/), and it defaults to /project, where a presenter session binds the project it presents.
"""
import os
import sys
from pathlib import Path

LIB = Path(__file__).resolve().parents[2] / "lib" / "presentation"
PROJECT = Path(os.environ.get("PRESENTER_PROJECT", "/project")).resolve()
sys.path.insert(0, str(LIB / "lib"))
from project import workspace_of, presentations_of  # noqa: E402
# Where the workspace is inside the project is the project's own shape, resolved through
# the contract, so these tests run against a project of either shape. The decks are the
# presenter's own folder where every agent has one, which is not under that workspace.
WS = workspace_of(PROJECT)
PRES = presentations_of(PROJECT)


def full_deck_slides():
    """The slides.json the bound project's full deck is built from. A test that reads a full deck's slide
    text is skipped, with the reason, when the bound project has none (a Hess session binds a project
    with only a figure pack); set PRESENTER_PROJECT to a project with a full deck to run it."""
    import json
    import sys
    sys.path.insert(0, str(LIB / "lib"))
    from project import slide_text_dir
    try:
        decks = json.loads((PRES / "decks.json").read_text())["decks"]
        full = next(d for d in decks if d.get("audience") == "full")
        return slide_text_dir(PRES, decks, full) / "slides.json"
    except (OSError, KeyError, StopIteration, SystemExit):
        import pytest
        pytest.skip(f"{PROJECT} has no full deck with slide text; this test reads one")


def stub_root(tmp, skip=("presentations",)):
    """A project root under `tmp` in the bound project's own shape, for a case that builds a deck
    from stub slide text; returns (root, workspace, presentations folder).

    The copy keeps the bound project's shape: one workspace, or one folder per agent with the decks
    in the presenter's own folder. A copy made in the other shape is not a project root to the
    builder, and the lock sits beside the root rather than beside the workspace
    (lib/presentation/lib/project.py). The workspace's entries are symlinked into the copy, except
    the names in `skip`, which the case writes itself.
    """
    from project import lock_of
    root = Path(tmp)
    per_agent = WS.name == "output" and WS.parent.name == "analysis"
    ws = root / ("analysis/output" if per_agent else "workspace")
    pres = root / ("presenter/output" if per_agent else "workspace/presentations")
    ws.mkdir(parents=True)
    pres.mkdir(parents=True, exist_ok=True)
    (root / "contract.lock.yaml").symlink_to(lock_of(PROJECT))
    for p in WS.iterdir():
        if p.name not in skip:
            (ws / p.name).symlink_to(p)
    return root, ws, pres
