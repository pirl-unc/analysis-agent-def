"""A finding the auditor's own rules close shows as closed, not as unaudited.

F14c and F14d each carried one precision WARN the Figure Fidelity Audit had closed under
its own rule, beside checks it could not measure at all. The view ranked the unmeasurable
checks above the closed one and printed NOT_RUN, which reads as "no audit looked at this"
(D-127). The unchecked share is reported in its own column instead.
"""

from pathlib import Path
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import audit_view  # noqa: E402


def figure_subject(ws, fid, sha):
    d = ws / "figures" / f"{fid}_panel"
    d.mkdir(parents=True)
    (d / "manifest.yaml").write_text(yaml.safe_dump({
        "figure_id": fid, "outputs": [{"path": f"{fid}.png", "sha256": sha}]}))


def result(ws, fid, sha, checks, status):
    d = ws / "audit" / "figures" / fid
    d.mkdir(parents=True)
    (d / "audit.yaml").write_text(yaml.safe_dump({
        "audit_id": f"F-{fid}-1", "audit_type": "figure",
        "evaluated_at": "2026-10-08T00:00:00+0000",
        "subjects": [{"id": fid, "sha256": sha}],
        "status": status, "checks": checks}))


def row_for(ws, fid):
    results = audit_view.load_results(ws)
    return next(r for r in audit_view.subject_rows(ws, results) if r["subject"] == fid)


def test_a_closed_warn_beside_unmeasurable_checks_shows_accepted(tmp_path):
    ws = tmp_path / "workspace"
    sha = "a" * 64
    figure_subject(ws, "F14c", sha)
    result(ws, "F14c", sha, [
        {"check_id": "F-F14c-axes-A", "status": "PASS"},
        {"check_id": "F-F14c-points-B", "status": "NOT_RUN", "cause": "unmeasurable"},
        {"check_id": "F-F14c-points-D", "status": "WARN", "cause": "precision",
         "closed": True},
    ], "WARN")
    row = row_for(ws, "F14c")
    assert row["audits"]["figure"] == "ACCEPTED"
    assert (row["unchecked"], row["checks"]) == (1, 3)


def test_an_open_warn_still_shows(tmp_path):
    ws = tmp_path / "workspace"
    sha = "b" * 64
    figure_subject(ws, "F20", sha)
    result(ws, "F20", sha, [
        {"check_id": "F-F20-axes-A", "status": "PASS"},
        {"check_id": "F-F20-points-B", "status": "WARN", "cause": "precision"},
    ], "WARN")
    assert row_for(ws, "F20")["audits"]["figure"] == "WARN"


def test_a_not_run_with_another_cause_still_shows(tmp_path):
    ws = tmp_path / "workspace"
    sha = "c" * 64
    figure_subject(ws, "F21", sha)
    result(ws, "F21", sha, [
        {"check_id": "F-F21-axes-A", "status": "NOT_RUN", "cause": "upstream"},
        {"check_id": "F-F21-points-B", "status": "WARN", "closed": True},
    ], "WARN")
    assert row_for(ws, "F21")["audits"]["figure"] == "NOT_RUN"


def test_a_must_run_check_nobody_could_run_is_not_lifted(tmp_path):
    """A mark the picture cannot show lets a closed finding stand as the row's status
    (above), and a check the audit must run does not: a figure whose axes nobody could
    read has not been audited, whatever its other findings settled
    (audit_contract.md, "A result's status from its checks")."""
    ws = tmp_path / "workspace"
    sha = "d" * 64
    figure_subject(ws, "F22", sha)
    result(ws, "F22", sha, [
        {"check_id": "F-F22-axes-A", "status": "NOT_RUN", "cause": "unmeasurable"},
        {"check_id": "F-F22-points-B", "status": "WARN", "cause": "precision", "closed": True},
    ], "NOT_RUN")
    assert row_for(ws, "F22")["audits"]["figure"] == "NOT_RUN"


def test_an_unmeasurable_mark_beside_a_closed_finding_still_lifts(tmp_path):
    """The case the must-run rule must not disturb: the only check that could not be run
    is a mark the picture cannot show, so the closed WARN is what the row says."""
    ws = tmp_path / "workspace"
    sha = "e" * 64
    figure_subject(ws, "F23", sha)
    result(ws, "F23", sha, [
        {"check_id": "F-F23-axes-A", "status": "PASS"},
        {"check_id": "F-F23-colours-B", "status": "NOT_RUN", "cause": "unmeasurable"},
        {"check_id": "F-F23-points-B", "status": "WARN", "cause": "precision", "closed": True},
    ], "NOT_RUN")
    assert row_for(ws, "F23")["audits"]["figure"] == "ACCEPTED"
