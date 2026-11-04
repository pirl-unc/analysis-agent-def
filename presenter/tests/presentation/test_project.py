#!/usr/bin/env python3
"""Tests of lib/presentation/lib/project.py: a build is given its project and never guesses one.

The builder moved out of the Brudno project into the presenter's repository on 2026-10-23; from there
a path worked out from the library's own location names the presenter's repository, not a project.

    python3 tests/presentation/test_project.py
"""
import subprocess
import sys
import pathlib
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB  # noqa: E402
sys.path.insert(0, str(LIB / "lib"))
from project import take_project, slide_text_dir, project_text, presentations_of  # noqa: E402


def _refused(argv):
    try:
        take_project(argv, "build_deck.py")
    except SystemExit as e:
        return str(e)
    raise AssertionError(f"{argv} was accepted")


def test_root_is_taken_out_of_argv_and_its_workspace_returned():
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "contract.lock.yaml").write_text("{}\n")
        (Path(tmp) / "workspace").mkdir()
        argv = ["build_deck.py", "full", "--project", tmp, "--fit"]
        assert take_project(argv, "build_deck.py") == Path(tmp).resolve() / "workspace"
        assert argv == ["build_deck.py", "full", "--fit"]


def test_a_missing_flag_stops():
    assert "--project ROOT" in _refused(["build_deck.py", "full"])


def test_a_directory_that_is_not_a_project_stops():
    with tempfile.TemporaryDirectory() as tmp:
        assert "is not a project root" in _refused(["build_deck.py", "--project", tmp])


def test_both_builders_stop_without_a_project():
    for script in ("build_deck.py", "build_review_bundle.py"):
        r = subprocess.run([sys.executable, str(LIB / script), "--dry-run"], capture_output=True, text=True)
        assert r.returncode != 0 and "--project ROOT" in r.stderr, (script, r.stderr)


def _pres(tmp, folders):
    pres = Path(tmp)
    for f in folders:
        (pres / f).mkdir()
        (pres / f / "slides.json").write_text("{}")
    return pres


def test_a_deck_reads_its_own_folder_not_the_first_deck_listed():
    # The Hess project's first deck is a figure pack; a later deck must not be built from the pack's text.
    with tempfile.TemporaryDirectory() as tmp:
        pres = _pres(tmp, ["pack", "deck"])
        decks = [{"id": "pack", "dir": "pack", "audience": "figure_pack"},
                 {"id": "full", "dir": "deck", "audience": "full"}]
        assert slide_text_dir(pres, decks, decks[1]) == pres / "deck"
        assert slide_text_dir(pres, decks, decks[0]) == pres / "pack"


def test_a_subset_deck_shares_the_full_decks_text_wherever_the_full_deck_is_listed():
    with tempfile.TemporaryDirectory() as tmp:
        pres = _pres(tmp, ["car_figures"])
        (pres / "car_figures_collaborators").mkdir()
        decks = [{"id": "collaborators", "dir": "car_figures_collaborators", "audience": "collaborators"},
                 {"id": "full", "dir": "car_figures", "audience": "full"}]
        assert slide_text_dir(pres, decks, decks[0]) == pres / "car_figures"


def test_a_named_text_folder_wins_and_a_missing_one_stops():
    with tempfile.TemporaryDirectory() as tmp:
        pres = _pres(tmp, ["shared", "own"])
        spec = {"id": "x", "dir": "own", "audience": "collaborators", "text": "shared"}
        assert slide_text_dir(pres, [spec], spec) == pres / "shared"
        spec = {"id": "y", "dir": "none", "audience": "collaborators"}
        try:
            slide_text_dir(pres, [spec], spec)
        except SystemExit as e:
            assert "no slides.json" in str(e)
        else:
            raise AssertionError("a deck with no slide text was given a folder")


def test_project_wording_comes_from_decks_json_and_a_missing_key_stops():
    doc = {"project": {"design_note": "one sample per arm, descriptive"}}
    assert project_text(doc, "design_note", "the full deck") == "one sample per arm, descriptive"
    try:
        project_text(doc, "audit_scope_note", "the collaborators deck")
    except SystemExit as e:
        assert "project.audit_scope_note" in str(e)
    else:
        raise AssertionError("missing project wording was supplied by the library")




def _project(root, per_agent):
    """A project root of either shape, with a deck folder where that shape puts it."""
    root = pathlib.Path(root)
    (root / "contract.lock.yaml").write_text("{}\n")
    if per_agent:
        (root / "analysis" / "output").mkdir(parents=True)
        (root / "presenter" / "output" / "d").mkdir(parents=True)
    else:
        (root / "workspace" / "presentations" / "d").mkdir(parents=True)
    return root


def test_the_decks_are_the_presenters_folder_where_every_agent_has_one():
    # Red before 2026-11-02: this was workspace_of(root) / "presentations", the analysis
    # agent's output folder, which holds none of the project's decks.
    with tempfile.TemporaryDirectory() as tmp:
        root = _project(tmp, per_agent=True)
        assert presentations_of(root) == root / "presenter" / "output"
        argv = ["--project", str(root)]
        ws, pres, got = take_project(argv, "build_deck.py", presentations=True)
        assert ws == root / "analysis" / "output"
        assert pres == root / "presenter" / "output"
        assert got == root


def test_the_lock_is_found_at_the_root_or_in_the_projects_own_configuration():
    from project import lock_of
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / "analysis" / "output").mkdir(parents=True)
        (root / "meta_data").mkdir()
        (root / "meta_data" / "contract.lock.yaml").write_text("{}\n")
        # Red before 2026-11-02: the builders read it as workspace.parent/contract.lock.yaml,
        # which is <project>/analysis/ where every agent has a folder.
        assert lock_of(root) == root / "meta_data" / "contract.lock.yaml"
        (root / "contract.lock.yaml").write_text("{}\n")
        assert lock_of(root) == root / "contract.lock.yaml"
        # An empty file at the root is not the lock: a launch that binds the lock from meta_data/
        # left one in the Dotti project on 2026-11-02, and a build that read it had no contract
        # path to resolve.
        (root / "contract.lock.yaml").write_text("")
        assert lock_of(root) == root / "meta_data" / "contract.lock.yaml"


def test_the_decks_are_under_the_workspace_in_a_project_with_one():
    with tempfile.TemporaryDirectory() as tmp:
        root = _project(tmp, per_agent=False)
        assert presentations_of(root) == root / "workspace" / "presentations"
        ws, pres, got = take_project(["--project", str(root)], "build_deck.py", presentations=True)
        assert (ws, pres, got) == (root / "workspace", root / "workspace" / "presentations", root)

if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
    print(f"{len(tests)} tests passed")
