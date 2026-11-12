"""The two declared-input rules of artifact_contract.md, and what a narrow bind does."""

from pathlib import Path
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import declared_inputs  # noqa: E402


def artifact(ws, name, inputs):
    d = ws / "artifacts" / name
    d.mkdir(parents=True)
    (d / "manifest.yaml").write_text(yaml.safe_dump({
        "artifact_id": name.split("_")[0],
        "inputs": inputs,
        "output": {"path": "data.rds", "sha256": "a" * 64},
    }))
    return d


def workspace(tmp_path):
    ws = tmp_path / "workspace"
    (ws / "artifacts").mkdir(parents=True)
    (ws / "figures").mkdir(parents=True)
    return ws


def test_a_relative_path_inside_the_workspace_must_resolve(tmp_path):
    ws = workspace(tmp_path)
    artifact(ws, "A02_counts", [{"path": "../A01_source/data.rds", "sha256": "b" * 64}])
    problems = declared_inputs.problems(ws)
    assert len(problems) == 1
    assert "resolves to nothing inside the workspace" in problems[0]
    assert declared_inputs.notes(ws) == []


def test_a_resolving_relative_path_passes(tmp_path):
    ws = workspace(tmp_path)
    source = artifact(ws, "A01_source", [])
    (source / "data.rds").write_text("x")
    artifact(ws, "A02_counts", [{"path": "../A01_source/data.rds", "sha256": "b" * 64}])
    assert declared_inputs.problems(ws) == []


def test_an_upstream_manifest_is_an_admissible_input(tmp_path):
    ws = workspace(tmp_path)
    artifact(ws, "A12_evidence", [])
    artifact(ws, "A12d_lineage", [
        {"path": "../A12_evidence/manifest.yaml", "sha256": "c" * 64}])
    assert declared_inputs.problems(ws) == []


def test_an_outside_input_needs_an_origin_record(tmp_path):
    ws = workspace(tmp_path)
    store = tmp_path / "references" / "canis" / "liftover"
    store.mkdir(parents=True)
    (store / "chain.gz").write_text("x")
    artifact(ws, "A07_lifted", [{"path": str(store / "chain.gz"), "sha256": "d" * 64}])
    problems = declared_inputs.problems(ws)
    assert len(problems) == 1
    assert "no origin record" in problems[0]

    (store.parent / "BUILD.yaml").write_text("source_url: https://example/chain.gz\n")
    assert declared_inputs.problems(ws) == []


def test_an_outside_input_this_session_cannot_see_is_a_note(tmp_path):
    ws = workspace(tmp_path)
    artifact(ws, "A07_lifted", [{"path": "/references/absent/chain.gz",
                                 "sha256": "e" * 64}])
    assert declared_inputs.problems(ws) == []
    notes = declared_inputs.notes(ws)
    assert len(notes) == 1
    assert "not visible in this session" in notes[0]


def test_an_input_with_no_path_is_refused(tmp_path):
    ws = workspace(tmp_path)
    artifact(ws, "A02_counts", [{"sha256": "f" * 64}])
    assert declared_inputs.problems(ws) == ["A02_counts: a declared input has no path"]


def sources_file(ws, location, files, kind="prior_project"):
    (ws / "sources.yaml").write_text(yaml.safe_dump({"sources": [{
        "location": str(location),
        "kind": kind,
        "source": "The LINE-1 project of this lab, its own provenance there",
        "read_at": "2026-10-07",
        "files": files,
    }]}))


def test_a_prior_projects_output_is_attributed_by_the_sources_record(tmp_path):
    # Nothing can write a record into a store it does not own: 36 declared inputs under
    # an earlier project's stores were refused in the Hess project, across seven
    # artifacts (that project's manager, 2026-10-16, D-239).
    ws = workspace(tmp_path)
    store = tmp_path / "archive" / "Hess_LINE1_2026" / "calls"
    store.mkdir(parents=True)
    (store / "variants.vcf.gz").write_text("x")
    artifact(ws, "A02_variants", [{"path": str(store / "variants.vcf.gz"),
                                   "sha256": "d" * 64}])
    assert "no origin record" in declared_inputs.problems(ws)[0]

    sources_file(ws, store.parent, [{"path": "calls/variants.vcf.gz",
                                     "sha256": "d" * 64}])
    assert declared_inputs.problems(ws) == []


def test_a_sources_entry_at_another_checksum_is_refused(tmp_path):
    ws = workspace(tmp_path)
    store = tmp_path / "archive" / "prior" / "calls"
    store.mkdir(parents=True)
    (store / "variants.vcf.gz").write_text("x")
    artifact(ws, "A02_variants", [{"path": str(store / "variants.vcf.gz"),
                                   "sha256": "d" * 64}])
    sources_file(ws, store, [{"path": "variants.vcf.gz", "sha256": "e" * 64}])
    problems = declared_inputs.problems(ws)
    assert len(problems) == 1
    assert "sources.yaml at eeeeeeeeeeee" in problems[0]
    assert "declares dddddddddddd" in problems[0]


def test_a_file_the_sources_record_does_not_list_is_refused(tmp_path):
    ws = workspace(tmp_path)
    store = tmp_path / "archive" / "prior"
    store.mkdir(parents=True)
    (store / "listed.vcf.gz").write_text("x")
    (store / "unlisted.vcf.gz").write_text("y")
    artifact(ws, "A02_variants", [
        {"path": str(store / "listed.vcf.gz"), "sha256": "d" * 64},
        {"path": str(store / "unlisted.vcf.gz"), "sha256": "e" * 64}])
    sources_file(ws, store, [{"path": "listed.vcf.gz", "sha256": "d" * 64}])
    problems = declared_inputs.problems(ws)
    assert len(problems) == 1
    assert "unlisted.vcf.gz" in problems[0] and "no entry in sources.yaml" in problems[0]


def test_correspondence_is_attributed_the_same_way(tmp_path):
    # An email has no command that would fetch it again, so its record names the party
    # it came from and the date it arrived (the Hess project manager, 2026-10-19).
    ws = workspace(tmp_path)
    mail = tmp_path / "data" / "communications"
    mail.mkdir(parents=True)
    (mail / "Hess_email_20261006.pdf").write_text("x")
    artifact(ws, "A001_input_inventory", [
        {"path": str(mail / "Hess_email_20261006.pdf"), "sha256": "a" * 64}])
    assert "no origin record" in declared_inputs.problems(ws)[0]

    sources_file(ws, mail, [{"path": "Hess_email_20261006.pdf", "sha256": "a" * 64}],
                 kind="received")
    assert declared_inputs.problems(ws) == []


def test_a_relative_location_is_resolved_against_the_workspace(tmp_path, monkeypatch):
    # A project reaches another project's store by the workspace's own name for it, a
    # link in the workspace, never by a host path. Resolved against the process working
    # directory, every input attributed that way read as unattributed from anywhere but
    # the workspace: 41 of them in one project (the Hess analysis agent, 2026-10-21).
    ws = workspace(tmp_path)
    store = tmp_path / "archive" / "Hess_LINE1_2026"
    (store / "calls").mkdir(parents=True)
    (store / "calls" / "variants.vcf.gz").write_text("x")
    (ws / "prior_line1_archive").symlink_to(store)
    artifact(ws, "A02_variants", [{"path": "../../prior_line1_archive/calls/variants.vcf.gz",
                                   "sha256": "d" * 64}])
    sources_file(ws, "prior_line1_archive", [{"path": "calls/variants.vcf.gz",
                                              "sha256": "d" * 64}])
    monkeypatch.chdir(ws)
    assert declared_inputs.problems(ws) == []
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    assert declared_inputs.problems(ws) == []
