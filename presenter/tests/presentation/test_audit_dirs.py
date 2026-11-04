#!/usr/bin/env python3
"""Where a build reads each audit's results from, in a project with one workspace and in one with
one folder per agent. Read from the workspace alone in the per-agent shape, every audit result is
missing: the provenance tables say no audit has run and the independent-verification lines are
silently empty.

    python3 tests/presentation/test_audit_dirs.py
"""
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB  # noqa: E402
sys.path.insert(0, str(LIB / "lib"))
from project import audit_dir_of, audit_record_dirs_of  # noqa: E402
from verification import claim_lines  # noqa: E402

AUDIT = {"audit_type": "statistics", "status": "PASS",
         "subjects": [{"id": "C900"}],
         "checks": [{"check_id": "S-C900-recompute", "status": "PASS",
                     "method": "independent_recompute",
                     "expected": "the stated difference recomputes from the table",
                     "observed": "it recomputes to 2.1, as stated",
                     "description": "recomputed from the table the claim cites"}]}


def per_agent_project(tmp):
    """A project root with one folder per agent, holding one statistics audit result."""
    root = Path(tmp)
    (root / "analysis" / "output" / "scripts").mkdir(parents=True)
    (root / "contract.lock.yaml").write_text("contract: {}\n")
    d = root / "statistics" / "output" / "C900"
    d.mkdir(parents=True)
    (d / "audit.yaml").write_text(yaml.safe_dump(AUDIT))
    (root / "statistics" / "output" / "index.md").write_text("| C900 | PASS | 2026-11-03 | ab |\n")
    return root, root / "analysis" / "output"


def one_workspace_project(tmp):
    """A project root with one workspace, holding the same result where that shape keeps it."""
    root = Path(tmp)
    ws = root / "workspace"
    ws.mkdir()
    d = ws / "audit" / "statistics" / "C900"
    d.mkdir(parents=True)
    (d / "audit.yaml").write_text(yaml.safe_dump(AUDIT))
    return root, ws


def test_each_audit_resolves_to_the_agent_that_wrote_it():
    with tempfile.TemporaryDirectory() as tmp:
        root, ws = per_agent_project(tmp)
        assert audit_dir_of(ws, "statistics") == root / "statistics" / "output"
        assert audit_dir_of(ws, "transforms") == root / "transformation_fidelity" / "output"
        assert (audit_dir_of(ws, "statistics") / "index.md").is_file()


def test_one_workspace_keeps_its_own_audit_folder():
    with tempfile.TemporaryDirectory() as tmp:
        root, ws = one_workspace_project(tmp)
        assert audit_dir_of(ws, "statistics") == ws / "audit" / "statistics"
        # A project that has not been audited reads as one with no result, not as an error.
        assert audit_dir_of(ws, "figures") == ws / "audit" / "figures"


def test_every_audit_is_named_once_in_the_per_agent_shape():
    with tempfile.TemporaryDirectory() as tmp:
        root, ws = per_agent_project(tmp)
        got = dict(audit_record_dirs_of(ws))
        assert set(got) == {"rationale", "reproducibility", "transforms", "statistics", "figures"}
        assert got["figures"] == root / "figure_fidelity" / "output"


def test_a_claims_verification_lines_are_read_in_both_shapes():
    for make in (per_agent_project, one_workspace_project):
        with tempfile.TemporaryDirectory() as tmp:
            _, ws = make(tmp)
            got = claim_lines(ws, "C900")
            assert len(got) == 1, (make.__name__, got)
            assert got[0]["method"] == "independent_recompute"
            assert claim_lines(ws, "C999") == []


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
    print(f"{len(tests)} tests passed")
