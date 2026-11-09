"""A file the view cannot read is named, not skipped.

A result, a manifest or a claims file that will not parse used to be dropped in silence,
so the subject it records read in the grid exactly like one no auditor had reached: the
one reading that asks for nothing. Each is now recorded in `audit_view.unreadable`, which
the text summary prints last and `--yaml` carries, and the tool's status is 2.
"""
import pathlib
import sys
import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools"))
import audit_view


def project(tmp_path, result_text=None, manifest_text=None):
    """A workspace of the older shape with one figure, its manifest and one result."""
    ws = tmp_path / "workspace"
    (ws / "claims").mkdir(parents=True)
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump({"claims": [
        {"claim_id": "C001", "kind": "descriptive", "status": "stated",
         "evidence": [{"figure_id": "F01"}]}]}))
    fig = ws / "figures" / "F01_example"
    fig.mkdir(parents=True)
    fig.joinpath("manifest.yaml").write_text(manifest_text if manifest_text is not None else yaml.safe_dump(
        {"figure_id": "F01", "created_at": "2026-11-01T10:00:00+0000",
         "outputs": [{"path": "F01.png", "sha256": "a" * 64}]}))
    res = ws / "audit" / "figures" / "F01"
    res.mkdir(parents=True)
    res.joinpath("audit.yaml").write_text(result_text if result_text is not None else yaml.safe_dump(
        {"status": "PASS", "audit_type": "figure", "evaluated_at": "2026-11-02T10:00:00+0000",
         "subjects": [{"id": "F01"}], "checks": [{"check_id": "F-F01-a", "status": "PASS"}]}))
    return ws


def test_a_result_that_will_not_parse_is_named(tmp_path):
    audit_view.unreadable.clear()
    ws = project(tmp_path, result_text="status: [unclosed\n")
    audit_view.load_results(ws)
    bad = [p for p in audit_view.unreadable if p.endswith("audit.yaml")]
    assert bad, "the unparseable result is recorded"
    assert "result:" in audit_view.unreadable[bad[0]], "and says what went wrong"


def test_a_manifest_that_will_not_parse_is_named(tmp_path):
    audit_view.unreadable.clear()
    ws = project(tmp_path, manifest_text="outputs: [unclosed\n")
    audit_view.load_results(ws)
    bad = [p for p in audit_view.unreadable if p.endswith("manifest.yaml")]
    assert bad, "the unparseable manifest is recorded"
    assert "manifest:" in audit_view.unreadable[bad[0]], "and says what went wrong"


def test_nothing_is_recorded_when_every_file_reads(tmp_path):
    audit_view.unreadable.clear()
    ws = project(tmp_path)
    audit_view.load_results(ws)
    assert audit_view.unreadable == {}, "a project whose files all parse records nothing"


def test_an_empty_result_file_is_not_an_unreadable_one(tmp_path):
    """An empty result file is valid YAML: it parses to nothing and records no status,
    which is a result still being written rather than a file that could not be read."""
    audit_view.unreadable.clear()
    ws = project(tmp_path, result_text="")
    audit_view.load_results(ws)
    assert audit_view.unreadable == {}, "an empty file is read, so nothing is unreadable"
