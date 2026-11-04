#!/usr/bin/env python3
"""Tests of lib/presentation/lib/retire.py: a stopped build retires the deck's last build once its
recorded inputs have moved, under names no reader can take for the current deck, and leaves a current
one alone.

    python3 -m pytest presentations/build/tests/test_retire.py
"""
import hashlib
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB, PRES  # noqa: E402
sys.path.insert(0, str(LIB / "lib"))
from retire import BANNER_HEAD, built_on, clear_superseded, moved_inputs, retire  # noqa: E402

STATUS = {"C001": ("PASS", {"figure": "PASS"}), "C002": ("ACCEPTED", {"rationale": "ACCEPTED"})}


def _deck(tmp_path, statuses=STATUS):
    snap = tmp_path / "audit_view_snapshot.yaml"
    snap.write_text("# taken 2026-10-12\n" + yaml.safe_dump(
        {"claims": [{"claim_id": c, "overall": o, "audits": a} for c, (o, a) in statuses.items()]}))
    (tmp_path / "deck.yaml").write_text(yaml.safe_dump({
        "claims": ["C001", "C002"],
        "inputs": {"audit_view_snapshot": {"path": snap.name, "taken_at": "2026-10-12T09:36:19Z",
                                           "sha256": hashlib.sha256(snap.read_bytes()).hexdigest()},
                   "claims_file": {"sha256": "c0"},
                   "figures": [{"id": "F31", "sha256": "f0"}]}}))
    for ext in ("pptx", "pdf"):
        (tmp_path / f"deck.{ext}").write_text(ext)
    (tmp_path / "README.md").write_text("# Figure deck\n")
    return tmp_path


def test_current_build_has_nothing_moved(tmp_path):
    d = _deck(tmp_path)
    assert moved_inputs(d, "c0", lambda f: "f0", STATUS) == []


def test_each_input_that_moves_is_named(tmp_path):
    d = _deck(tmp_path)
    now = dict(STATUS, C001=("WARN", {"figure": "WARN"}))
    got = moved_inputs(d, "c1", lambda f: "f1", now)
    assert got == ["claims.yaml has changed", "the manifest of F31 has changed",
                   "the audit status of C001 has changed"]


def test_overwritten_snapshot_is_moved(tmp_path):
    d = _deck(tmp_path)
    (d / "audit_view_snapshot.yaml").write_text("claims: []\n")
    assert moved_inputs(d, "c0", lambda f: "f0", STATUS) == ["its audit view snapshot was overwritten"]


def test_retire_renames_and_heads_readme(tmp_path):
    d = _deck(tmp_path)
    moved = retire(d, "deck", ["claims.yaml has changed"], built_on(d))
    assert sorted(p.name for p in moved) == ["deck.SUPERSEDED-built-2026-10-12.pdf",
                                            "deck.SUPERSEDED-built-2026-10-12.pptx"]
    assert not (d / "deck.pptx").exists() and not (d / "deck.pdf").exists()
    text = (d / "README.md").read_text()
    assert text.startswith(BANNER_HEAD) and "claims.yaml has changed" in text and text.endswith("# Figure deck\n")
    # a second stop replaces the banner rather than stacking another
    retire(d, "deck", ["the manifest of F31 has changed"], "2026-10-12")
    text = (d / "README.md").read_text()
    assert text.count(BANNER_HEAD) == 1 and "F31" in text and "claims.yaml has changed" not in text


def test_finished_build_clears_superseded(tmp_path):
    d = _deck(tmp_path)
    retire(d, "deck", ["x"], "2026-10-12")
    clear_superseded(d)
    assert not (d / "superseded").exists()
    clear_superseded(d)  # nothing to clear is not an error
