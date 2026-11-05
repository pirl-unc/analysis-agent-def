from pathlib import Path

import json
import yaml
from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]


def validate(schema_rel, document_rel):
    schema = yaml.safe_load((ROOT / schema_rel).read_text())
    document = yaml.safe_load((ROOT / document_rel).read_text())
    Draft202012Validator(schema).validate(document)


def test_contract_lock_example():
    validate("schemas/contract-lock.schema.yaml", "examples/contract.lock.yaml")


def test_artifact_example():
    validate("schemas/artifact-manifest.schema.yaml", "examples/artifact/manifest.yaml")


def test_figure_example():
    validate("schemas/figure-manifest.schema.yaml", "examples/figure/manifest.yaml")


def test_audit_example():
    validate("schemas/audit-result.schema.yaml", "examples/audit/transformation_audit.yaml")


def test_claims_example():
    validate("schemas/claims.schema.yaml", "examples/claims/claims.yaml")


def test_claims_example_kinds_require_their_fields():
    schema = yaml.safe_load((ROOT / "schemas/claims.schema.yaml").read_text())
    doc = yaml.safe_load((ROOT / "examples/claims/claims.yaml").read_text())
    bad = dict(doc, claims=[dict(doc["claims"][0], statistic=None)])
    del bad["claims"][0]["statistic"]
    assert list(Draft202012Validator(schema).iter_errors(bad)), "an inferential claim needs a statistic"


def test_scientific_context_review_example():
    validate(
        "schemas/scientific-context-review.schema.yaml",
        "examples/scientific_context/review.yaml",
    )


def test_scientific_context_is_not_an_audit_type():
    audit = yaml.safe_load((ROOT / "schemas/audit-result.schema.yaml").read_text())
    assert "scientific_context" not in audit["properties"]["audit_type"]["enum"]


def test_step_kinds_match_between_manifest_schemas():
    artifact = yaml.safe_load((ROOT / "schemas/artifact-manifest.schema.yaml").read_text())
    figure = yaml.safe_load((ROOT / "schemas/figure-manifest.schema.yaml").read_text())
    assert (
        artifact["$defs"]["step"]["properties"]["kind"]["enum"]
        == figure["$defs"]["step"]["properties"]["kind"]["enum"]
    )


def test_every_step_kind_has_a_check_in_the_audit_contract():
    artifact = yaml.safe_load((ROOT / "schemas/artifact-manifest.schema.yaml").read_text())
    table = (ROOT / "contract/audit_contract.md").read_text()
    for kind in artifact["$defs"]["step"]["properties"]["kind"]["enum"]:
        assert f"| {kind} |" in table, kind


def test_a_check_may_declare_itself_closed():
    """`closed` means the auditor's own rules end the finding: the status and cause
    stand, and the tools that count what the analysis still owes skip it
    (audit_contract.md, "What each status means")."""
    schema = yaml.safe_load((ROOT / "schemas" / "audit-result.schema.yaml").read_text())
    doc = yaml.safe_load((ROOT / "examples" / "audit" / "transformation_audit.yaml").read_text())
    doc["checks"][0].update(status="WARN", cause="precision", closed=True)
    doc["status"] = "WARN"
    Draft202012Validator(schema).validate(doc)


def test_the_audit_view_names_the_findings_the_auditor_closed(tmp_path):
    """A reader sent to close the findings must be able to see which are not theirs.
    Before this, a precision WARN an auditor had already closed was indistinguishable
    from one the analysis owed, and the loop kept asking for it (2026-09-29)."""
    import subprocess, sys
    ws = tmp_path / "workspace"
    (ws / "figures" / "F01_x").mkdir(parents=True)
    (ws / "claims").mkdir()
    (ws / "figures" / "F01_x" / "manifest.yaml").write_text(
        "figure_id: F01\ncreated_at: 2026-09-01T00:00:00+0000\noutputs:\n- path: f.png\n  sha256: 'ffff'\n")
    d = ws / "audit" / "figures" / "F01"
    d.mkdir(parents=True)
    (d / "audit.yaml").write_text(
        "audit_type: figure\nstatus: WARN\nevaluated_at: 2026-09-30T00:00:00+0000\n"
        "subjects:\n- id: F01\n  sha256: 'ffff'\n"
        "checks:\n- check_id: F-F01-points-D\n  status: WARN\n  cause: precision\n  closed: true\n"
        "  description: x\n- check_id: F-F01-words\n  status: WARN\n  cause: declaration\n  description: y\n")
    (ws / "claims" / "claims.yaml").write_text(
        "claims:\n- claim_id: C001\n  importance: main\n  kind: descriptive\n  status: stated\n"
        "  evidence:\n  - id: F01\n")
    out = subprocess.run([sys.executable, str(ROOT / "tools" / "audit_view.py"), str(ws)],
                         capture_output=True, text=True, check=True).stdout
    assert "closed: 1 finding(s)" in out and "F-F01-points-D" in out, out
    assert "F-F01-words" not in out, out   # the open one is not named there


def test_audit_view_marks_changed_subjects_stale(tmp_path):
    import subprocess, sys
    ws = tmp_path / "workspace"
    (ws / "artifacts" / "A01_x").mkdir(parents=True)
    (ws / "figures" / "F01_x").mkdir(parents=True)
    (ws / "claims").mkdir()
    (ws / "artifacts" / "A01_x" / "manifest.yaml").write_text(
        "artifact_id: A01\ncreated_at: 2026-09-01T00:00:00+0000\noutput:\n  path: data.rds\n  sha256: 'aaaa'\n")
    (ws / "figures" / "F01_x" / "manifest.yaml").write_text(
        "figure_id: F01\ncreated_at: 2026-09-01T00:00:00+0000\noutputs:\n- path: f.png\n  sha256: 'ffff'\n")
    # F01's figure result predates the manifest (a declaration fix rewrote it); the others are later
    for t, sub, sid, sha, when in [("transformation", "transforms", "A01", "old", "2026-09-02T00:00:00+0000"),
                                   ("transformation", "transforms", "F01", "ffff", "2026-09-02T00:00:00+0000"),
                                   ("figure", "figures", "F01", "ffff", "2026-08-30T00:00:00+0000")]:
        d = ws / "audit" / sub / sid
        d.mkdir(parents=True, exist_ok=True)
        (d / "audit.yaml").write_text(
            f"audit_type: {t}\nstatus: PASS\nevaluated_at: {when}\nsubjects:\n- id: {sid}\n  sha256: '{sha}'\n")
    (ws / "claims" / "claims.yaml").write_text(
        "claims:\n- claim_id: C001\n  importance: main\n  kind: descriptive\n  status: stated\n"
        "  evidence:\n  - id: A01\n  - id: F01\n")
    out = subprocess.run([sys.executable, str(ROOT / "tools" / "audit_view.py"), str(ws), "--yaml"],
                         capture_output=True, text=True, check=True).stdout
    view = yaml.safe_load(out)
    subjects = {r["subject"]: r["audits"] for r in view["subjects"]}
    assert subjects["A01"]["transformation"] == "STALE"
    assert subjects["F01"]["transformation"] == "PASS"
    assert subjects["F01"]["figure"] == "STALE"  # same picture, manifest rewritten after the audit
    claim = view["claims"][0]
    assert claim["audits"]["transformation"] == "STALE"
    assert claim["overall"] == "STALE"


def test_audit_view_uses_the_identity_when_the_result_records_one(tmp_path):
    import subprocess, sys
    sys.path.insert(0, str(ROOT / "tools"))
    from subject_identity import identity
    ws = tmp_path / "workspace"
    d = ws / "artifacts" / "A01_x"; d.mkdir(parents=True)
    (ws / "figures").mkdir(); (ws / "claims").mkdir()
    (ws / "claims" / "claims.yaml").write_text("claims: []\n")
    manifest = ("artifact_id: A01\ncreated_at: 2026-09-01T00:00:00+0000\noutput:\n  path: data.rds\n  sha256: 'aaaa'\n"
                "  modified_at: 2026-09-01T00:00:00+0000\ngenerated_by:\n  script: ../../scripts/x.R\n  code:\n    script_sha256: 'cccc'\n"
                "  environment:\n    hostname: c1\n    run_at: 2026-09-01T00:00:00+0000\noperation:\n  rationale: because\n")
    (d / "manifest.yaml").write_text(manifest); (d / "README.md").write_text("# A01\n")
    ident = identity(d)
    r = ws / "audit" / "transforms" / "A01"; r.mkdir(parents=True)
    r.joinpath("audit.yaml").write_text(f"audit_type: transformation\nstatus: PASS\nevaluated_at: 2026-09-02T00:00:00+0000\n"
                                        f"subjects:\n- id: A01\n  sha256: 'aaaa'\n  identity_sha256: '{ident}'\n")

    def status():
        out = subprocess.run([sys.executable, str(ROOT / "tools" / "audit_view.py"), str(ws), "--yaml"],
                             capture_output=True, text=True, check=True).stdout
        return {x["subject"]: x["audits"] for x in yaml.safe_load(out)["subjects"]}["A01"]["transformation"]

    assert status() == "PASS"
    # the step ran again: same bytes, new times, another host -> the same identity, not STALE
    (d / "manifest.yaml").write_text(manifest.replace("2026-09-01", "2026-09-09").replace("hostname: c1", "hostname: c2"))
    assert identity(d) == ident
    assert status() == "PASS"
    # a declaration fix -> a new identity -> STALE, although the output is byte-identical
    (d / "manifest.yaml").write_text(manifest.replace("rationale: because", "rationale: because of the design"))
    assert identity(d) != ident
    assert status() == "STALE"
    (d / "manifest.yaml").write_text(manifest); (d / "README.md").write_text("# A01\n\nA new limitation.\n")
    assert status() == "STALE"
    # a changed script checksum with the same output: a new identity
    (d / "README.md").write_text("# A01\n")
    (d / "manifest.yaml").write_text(manifest.replace("'cccc'", "'dddd'"))
    assert status() == "STALE"
    out = subprocess.run([sys.executable, str(ROOT / "tools" / "subject_identity.py"), str(ws), "--all"],
                         capture_output=True, text=True, check=True).stdout
    assert out.split() == ["A01", identity(d)]


def test_step_current_decides_from_checksums(tmp_path):
    import hashlib, subprocess, sys
    sha = lambda b: hashlib.sha256(b).hexdigest()
    ws = tmp_path / "workspace"
    (ws / "scripts" / "lib").mkdir(parents=True)
    (ws / "artifacts" / "A01_x").mkdir(parents=True)
    (ws / "data").mkdir()
    (ws / "data" / "raw.rds").write_bytes(b"raw")
    (ws / "scripts" / "01.R").write_bytes(b"code")
    (ws / "scripts" / "lib" / "contract.R").write_bytes(b"lib")
    (ws / "artifacts" / "A01_x" / "data.rds").write_bytes(b"out")
    manifest = {"artifact_id": "A01",
                "inputs": [{"path": "../../data/raw.rds", "sha256": sha(b"raw")}],
                "output": {"path": "data.rds", "sha256": sha(b"out")},
                "generated_by": {"script": "../../scripts/01.R",
                                 "code": {"script_sha256": sha(b"code"), "sourced": [{"path": "lib/contract.R", "sha256": sha(b"lib")}]}}}
    mf = ws / "artifacts" / "A01_x" / "manifest.yaml"
    mf.write_text(yaml.safe_dump(manifest))
    tool = [sys.executable, str(ROOT / "tools" / "step_current.py"), str(ws)]
    run = lambda *a: subprocess.run(tool + list(a), capture_output=True, text=True)
    assert run("scripts/01.R").returncode == 0
    (ws / "scripts" / "lib" / "contract.R").write_bytes(b"lib2")
    r = run("scripts/01.R"); assert r.returncode == 1 and "sourced file lib/contract.R changed" in r.stdout
    (ws / "scripts" / "lib" / "contract.R").write_bytes(b"lib")
    (ws / "data" / "raw.rds").write_bytes(b"raw2")
    r = run("scripts/01.R"); assert r.returncode == 1 and "input ../../data/raw.rds changed" in r.stdout
    (ws / "data" / "raw.rds").write_bytes(b"raw")
    (ws / "artifacts" / "A01_x" / "data.rds").write_bytes(b"partial")
    r = run("scripts/01.R"); assert r.returncode == 1 and "does not match its manifest" in r.stdout
    (ws / "artifacts" / "A01_x" / "data.rds").write_bytes(b"out")
    # a recorded size and time that match the file mean the checksum is trusted without reading
    import os, time
    raw = ws / "data" / "raw.rds"
    st = raw.stat()
    manifest["inputs"][0].update({"sha256": "0" * 64, "size_bytes": st.st_size,
                                  "modified_at": time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime(st.st_mtime))})
    mf.write_text(yaml.safe_dump(manifest))
    assert run("scripts/01.R").returncode == 0            # wrong sha, but size and time say unchanged
    r = run("scripts/01.R", "--verify"); assert r.returncode == 1 and "raw.rds changed" in r.stdout
    os.utime(raw, (st.st_mtime - 5, st.st_mtime - 5))
    r = run("scripts/01.R"); assert r.returncode == 1 and "raw.rds changed" in r.stdout   # time differs: hashed
    manifest["inputs"][0] = {"path": "../../data/raw.rds", "sha256": sha(b"raw")}
    mf.write_text(yaml.safe_dump(manifest))
    del manifest["generated_by"]["code"]; mf.write_text(yaml.safe_dump(manifest))
    r = run("scripts/01.R"); assert r.returncode == 1 and "no code checksums" in r.stdout
    r = run("--all"); assert "NOT current scripts/01.R" in r.stdout
    assert run("scripts/nothing.R").returncode == 1


def test_validation_record_example():
    validate("schemas/validation-record.schema.yaml", "examples/validation/V001.yaml")


def _step(parameters):
    schema = yaml.safe_load((ROOT / "schemas/artifact-manifest.schema.yaml").read_text())
    step = {"$defs": schema["$defs"], **schema["$defs"]["step"]}
    doc = {"kind": "extract", "description": "d", "parameters": parameters}
    return not list(Draft202012Validator(step).iter_errors(doc))


def test_a_slot_key_holding_a_list_of_names_must_say_the_direction():
    """A step parameter naming rowData, colData, metadata and the like, and holding a
    list of names, reads equally well as what was kept and as what was dropped. A17b
    declared `a17_rowdata` for the columns its extract step discards; an auditor read
    it as the columns to keep and failed the artifact for obeying its own declaration
    (D-88). Only a list of names is ambiguous this way."""
    assert not _step({"a17_rowdata": ["feature_id", "symbol"]})
    assert not _step({"metadata": ["a", "b"]})
    assert _step({"a17_rowdata_dropped": ["feature_id", "symbol"]})
    assert _step({"coldata_kept": ["condition"]})
    assert _step({"not_carried": ["rowData", "metadata"]})


def test_the_direction_rule_leaves_unambiguous_parameters_alone():
    """A string describes the slot rather than listing it, a list of numbers cannot be
    read as a keep-list, and a key naming no slot is not in scope. All three appear in
    real manifests and none may be rejected."""
    assert _step({"output_rowdata_columns": "none (0 columns); genes are identified by rownames"})
    assert _step({"metadata_pca_percentVar": "absent since A10 drops it"})
    assert _step({"metadata_variance": [12.3, 8.1]})
    assert _step({"base": 2, "pseudocount": 1, "fields": ["target", "seed"]})


def _result(audit_type, identity):
    schema = yaml.safe_load((ROOT / "schemas/audit-result.schema.yaml").read_text())
    doc = {
        "audit_id": "A-1", "audit_type": audit_type, "status": "PASS",
        "evaluator": {"name": "v", "commit": "abc"},
        "contract": {"version": "v0.1.42", "commit": "abc"},
        "subjects": [{"id": "A017", **({"identity": identity} if identity is not None else {})}],
        "checks": [{"check_id": "c1", "status": "PASS", "description": "d"}],
    }
    return not list(Draft202012Validator(schema).iter_errors(doc))


def test_a_result_lists_the_identity_components_its_audit_reads():
    """One identity hash for the whole subject staled all five audits whenever any part
    of the subject changed, so a clarified README sentence invalidated arithmetic that
    never read it (D-91). A result now lists the components its own audit read, and the
    schema holds each audit type to at least the parts its role reads."""
    h = "a" * 64
    assert _result("transformation", {"content": h, "execution": h,
                                      "declarations": h, "narrative": h})
    assert _result("rationale", {"declarations": h, "reasons": h, "narrative": h, "claims": h})
    # the rationale verifier answers its claims questions against claims.yaml, so a
    # result of its type that does not record `claims` never read what it judged (D-115)
    assert not _result("rationale", {"declarations": h, "reasons": h, "narrative": h})
    assert _result("reproducibility", {"content": h, "execution": h, "declarations": h})
    assert _result("figure", {"content": h, "declarations": h, "narrative": h})
    # more than the minimum is allowed
    assert _result("transformation", {"content": h, "execution": h, "declarations": h,
                                      "narrative": h, "reasons": h})
    # the transformation verifier's `code` check reads the generating script, so a
    # result of its type that does not record `execution` never read what it judged:
    # a script edited after the audit, whose output bytes do not change, would leave
    # the result showing PASS on a reading of a script that is gone (D-118)
    assert not _result("transformation", {"content": h, "declarations": h, "narrative": h})
    # and `counts` recomputes every count the README states, so `narrative` too
    assert not _result("transformation", {"content": h, "execution": h, "declarations": h})


def test_a_result_may_not_drop_a_component_its_audit_judged():
    """The floor is what stops an audit escaping staleness by recording less than it
    read: a rationale result that omitted `narrative` would keep showing PASS after the
    README it judged was rewritten."""
    h = "a" * 64
    assert not _result("rationale", {"declarations": h, "reasons": h})
    assert not _result("reproducibility", {"content": h, "execution": h})
    assert not _result("transformation", {"declarations": h})
    assert not _result("figure", {"content": h, "declarations": h})
    assert not _result("transformation", {})
    assert not _result("transformation", {"content": h, "declarations": h, "invented": h})


def test_a_result_written_before_components_still_validates():
    """Results written under 0.1.37 to 0.1.41 carry identity_sha256 and no components;
    the view compares those whole, and they must not fail the schema."""
    assert _result("transformation", None)


def test_identity_components_partition_the_subject():
    """Every part of a subject belongs to exactly one component, and a manifest key the
    module does not name falls to `declarations`, so a key added later is never
    invisible to a verifier that should see it."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import subject_identity as si

    named = si.CONTENT_KEYS | si.EXECUTION_KEYS | si.REASON_KEYS
    assert not (si.CONTENT_KEYS & si.EXECUTION_KEYS)
    assert not (si.CONTENT_KEYS & si.REASON_KEYS)
    assert not (si.EXECUTION_KEYS & si.REASON_KEYS)
    for schema_rel in ("schemas/artifact-manifest.schema.yaml", "schemas/figure-manifest.schema.yaml"):
        schema = yaml.safe_load((ROOT / schema_rel).read_text())
        for key in schema["properties"]:
            if key in named or key in si.VOLATILE_KEYS:
                continue
            assert key not in ("README",), key  # every other key is a declaration


def test_a_readme_edit_changes_only_the_narrative_component(tmp_path):
    """The case that prompted the split: editing a subject's README must leave the
    components the transformation and reproducibility verifiers read untouched."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import subject_identity as si

    d = tmp_path / "A017_example"
    d.mkdir()
    (d / "manifest.yaml").write_text(yaml.safe_dump({
        "contract_version": "0.1.42", "artifact_id": "A017", "artifact_type": "table",
        "name": "example", "created_at": "2026-01-01",
        "inputs": [{"id": "A016", "sha256": "b" * 64}],
        "output": {"path": "o.tsv", "sha256": "c" * 64},
        "generated_by": {"script": "scripts/01.R", "environment": {"host": "node01"}},
        "operation": {"description": "extract", "rationale": "because", "steps": [{"kind": "extract"}]},
        "assumptions": ["none"],
    }))
    (d / "README.md").write_text("# A017\n\nScientific purpose: to show the split.\n")
    before = si.components(d)
    (d / "README.md").write_text("# A017\n\nScientific purpose: to show the split clearly.\n")
    after = si.components(d)
    assert before["narrative"] != after["narrative"]
    for c in ("content", "execution", "declarations", "reasons"):
        assert before[c] == after[c], c


def test_a_reworded_rationale_changes_only_the_reasons_component(tmp_path):
    """The mirror case: the rationale verifier's result stales, the reproducibility and
    transformation verifiers' results do not."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import subject_identity as si

    d = tmp_path / "A017_example"
    d.mkdir()
    manifest = {
        "contract_version": "0.1.42", "artifact_id": "A017", "artifact_type": "table",
        "name": "example", "inputs": [], "output": {"path": "o.tsv", "sha256": "c" * 64},
        "generated_by": {"script": "scripts/01.R"},
        "operation": {"description": "extract", "rationale": "because", "steps": [{"kind": "extract"}]},
    }
    (d / "manifest.yaml").write_text(yaml.safe_dump(manifest))
    (d / "README.md").write_text("# A017\n")
    before = si.components(d)
    manifest["operation"]["rationale"] = "because the design pairs the arms"
    (d / "manifest.yaml").write_text(yaml.safe_dump(manifest))
    after = si.components(d)
    assert before["reasons"] != after["reasons"]
    for c in ("content", "execution", "declarations", "narrative"):
        assert before[c] == after[c], c


def test_the_environment_stays_out_of_every_component(tmp_path):
    """A rerun on another node rewrites generated_by.environment and the README's
    environment sentence; neither may stale any result."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import subject_identity as si

    d = tmp_path / "A017_example"
    d.mkdir()
    manifest = {
        "contract_version": "0.1.42", "artifact_id": "A017", "artifact_type": "table",
        "name": "example", "inputs": [], "output": {"path": "o.tsv", "sha256": "c" * 64},
        "created_at": "2026-01-01",
        "generated_by": {"script": "scripts/01.R", "environment": {"host": "node01"}},
        "operation": {"description": "extract"},
    }
    (d / "manifest.yaml").write_text(yaml.safe_dump(manifest))
    (d / "README.md").write_text("# A017\n\nRun in container agent_r on node01.\n\nPurpose.\n")
    before = si.components(d)
    manifest["created_at"] = "2026-02-02"
    manifest["generated_by"]["environment"] = {"host": "node07"}
    (d / "manifest.yaml").write_text(yaml.safe_dump(manifest))
    (d / "README.md").write_text("# A017\n\nRun in container agent_r on node07.\n\nPurpose.\n")
    assert si.components(d) == before


def _mini_workspace(tmp_path):
    """A workspace with one artifact, one claim, and a transformation result that
    recorded only the components its audit read."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import subject_identity as si

    ws = tmp_path / "workspace"
    d = ws / "artifacts" / "A017_example"
    d.mkdir(parents=True)
    (d / "manifest.yaml").write_text(yaml.safe_dump({
        "contract_version": "0.1.42", "artifact_id": "A017", "artifact_type": "table",
        "name": "example", "inputs": [], "output": {"path": "o.tsv", "sha256": "c" * 64},
        "generated_by": {"script": "scripts/01.R"},
        "operation": {"description": "extract", "rationale": "because", "steps": [{"kind": "extract"}]},
    }))
    (d / "README.md").write_text("# A017\n\nScientific purpose: to show the split.\n")
    (ws / "claims").mkdir()
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump({
        "contract_version": "0.1.42", "project": "p", "claims": [
            {"claim_id": "C001", "status": "stated", "importance": "main", "kind": "descriptive",
             "statement": "s", "evidence": [{"id": "A017", "role": "data"}]}]}))
    parts = si.components(d)
    a = ws / "audit" / "transformation" / "A017"
    a.mkdir(parents=True)
    (a / "audit.yaml").write_text(yaml.safe_dump({
        "audit_id": "T-1", "audit_type": "transformation", "status": "PASS",
        "evaluated_at": "2026-01-01T00:00:00+0000",
        "evaluator": {"name": "v", "commit": "abc"},
        "contract": {"version": "v0.1.42", "commit": "abc"},
        "subjects": [{"id": "A017", "sha256": "c" * 64,
                      "identity": {k: parts[k] for k in
                                   ("content", "execution", "declarations", "narrative")}}],
        "checks": [{"check_id": "c1", "status": "PASS", "description": "d"}],
    }))
    return ws, d


def _rationale_result(ws, d):
    """A rationale result on A017 recording the components its audit reads, claims among
    them."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import subject_identity as si

    parts = si.components(d)
    a = ws / "audit" / "rationale" / "A017"
    a.mkdir(parents=True, exist_ok=True)
    (a / "audit.yaml").write_text(yaml.safe_dump({
        "audit_id": "R-1", "audit_type": "rationale", "status": "PASS",
        "evaluated_at": "2026-01-01T00:00:00+0000",
        "evaluator": {"name": "v", "commit": "abc"},
        "contract": {"version": "v0.1.45", "commit": "abc"},
        "subjects": [{"id": "A017", "sha256": "c" * 64,
                      "identity": {c: parts[c] for c in ("declarations", "reasons", "narrative", "claims")}}],
        "checks": [{"check_id": "R-A017-claims", "status": "PASS", "description": "d"}],
    }))


def _write_claims(ws, claims):
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump(
        {"contract_version": "0.1.45", "project": "p", "claims": claims}))


def test_a_claim_edit_stales_the_rationale_result_of_the_subject_it_names(tmp_path):
    """The rationale verifier answers its claims questions against claims.yaml, so an
    edit there can turn its answer without touching the subject. On 2026-09-29 the
    analysis reworded three claims to close three rationale findings, the verifier ran
    afterwards, and it skipped all three subjects because their own files had not
    changed; the findings stayed open against text that no longer said it (D-115)."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import audit_view

    ws, d = _mini_workspace(tmp_path)
    _rationale_result(ws, d)
    assert audit_view.load_results(ws)["rationale"]["A017"] == "PASS"

    _write_claims(ws, [{"claim_id": "C001", "status": "stated", "importance": "main",
                        "kind": "descriptive", "statement": "s, reworded",
                        "evidence": [{"id": "A017", "role": "data"}]}])
    assert audit_view.load_results(ws)["rationale"]["A017"] == "STALE"


def test_a_claim_that_only_names_the_subject_does_not_stale_it(tmp_path):
    """Supersedes the rule D-115 put here, that a claim naming a subject in its prose
    belonged to that subject's component. 0.1.51 decided a claim concerns a subject
    through its `evidence` and nothing else, so an identity does not move when a project
    rewrites a sentence (D-143, D-184). What D-115 wanted found is still found, by the
    rationale audit's own check on a claim that reads a subject it does not cite; it is
    no longer a reason to re-audit."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import audit_view

    ws, d = _mini_workspace(tmp_path)
    _rationale_result(ws, d)
    _write_claims(ws, [
        {"claim_id": "C001", "status": "stated", "importance": "main", "kind": "descriptive",
         "statement": "s", "evidence": [{"id": "A017", "role": "data"}]},
        {"claim_id": "C002", "status": "stated", "importance": "supporting", "kind": "interpretive",
         "statement": "the background rises with the carried fraction (A017).", "evidence": []}])
    assert audit_view.load_results(ws)["rationale"]["A017"] == "PASS"


def test_an_unrelated_claim_edit_leaves_the_result_current(tmp_path):
    """Only the claims that concern the subject are hashed, so one claim's edit does not
    send every subject back through the audit."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import audit_view

    ws, d = _mini_workspace(tmp_path)
    _rationale_result(ws, d)
    _write_claims(ws, [
        {"claim_id": "C001", "status": "stated", "importance": "main", "kind": "descriptive",
         "statement": "s", "evidence": [{"id": "A017", "role": "data"}]},
        {"claim_id": "C002", "status": "stated", "importance": "supporting", "kind": "descriptive",
         "statement": "something about another artifact entirely", "evidence": []}])
    assert audit_view.load_results(ws)["rationale"]["A017"] == "PASS"


def test_a_claim_edit_leaves_the_transformation_result_current(tmp_path):
    """The transformation verifier never reads claims.yaml and records no claims
    component, so a reworded claim leaves its arithmetic result alone (D-91)."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import audit_view

    ws, d = _mini_workspace(tmp_path)
    _write_claims(ws, [{"claim_id": "C001", "status": "stated", "importance": "main",
                        "kind": "descriptive", "statement": "s, reworded",
                        "evidence": [{"id": "A017", "role": "data"}]}])
    assert audit_view.load_results(ws)["transformation"]["A017"] == "PASS"


def test_a_rationale_result_written_before_claims_were_tracked_is_stale(tmp_path):
    """The one-time cost of the change: a result that recorded an identity without the
    component its audit type now requires never read what it judged, so it cannot speak
    for the subject and the verifier audits it again."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import audit_view, subject_identity as si

    ws, d = _mini_workspace(tmp_path)
    _rationale_result(ws, d)
    a = ws / "audit" / "rationale" / "A017" / "audit.yaml"
    doc = yaml.safe_load(a.read_text())
    del doc["subjects"][0]["identity"]["claims"]
    a.write_text(yaml.safe_dump(doc))
    assert audit_view.load_results(ws)["rationale"]["A017"] == "STALE"


def test_the_view_keeps_a_result_current_when_a_part_it_never_read_changes(tmp_path):
    """The whole point of the split, seen where the user sees it: the audit view. A
    reworded rationale must leave a transformation result PASS, because the
    transformation verifier never reads one (D-91)."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import audit_view

    ws, d = _mini_workspace(tmp_path)
    assert audit_view.load_results(ws)["transformation"]["A017"] == "PASS"

    m = yaml.safe_load((d / "manifest.yaml").read_text())
    m["operation"]["rationale"] = "because the design pairs the arms"
    (d / "manifest.yaml").write_text(yaml.safe_dump(m))
    assert audit_view.load_results(ws)["transformation"]["A017"] == "PASS"


def test_a_readme_edit_stales_the_transformation_result(tmp_path):
    """It did not before D-118, and that was wrong: the `counts` check recomputes every
    count the README states and `code` matches each operation against the manifest or
    the README, so the audit does depend on that text."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import audit_view

    ws, d = _mini_workspace(tmp_path)
    (d / "README.md").write_text("# A017\n\nScientific purpose: to show the split clearly.\n")
    assert audit_view.load_results(ws)["transformation"]["A017"] == "STALE"


def test_an_edited_script_stales_the_transformation_result(tmp_path):
    """The defect that prompted D-118: a script edited after the audit, whose output
    bytes do not change, left the `code` check showing PASS on a reading of a script
    that was no longer there (the Brudno project, 2026-09-29)."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import audit_view

    ws, d = _mini_workspace(tmp_path)
    m = yaml.safe_load((d / "manifest.yaml").read_text())
    m["generated_by"] = {"script": "scripts/01.R", "code": {"script_sha256": "f" * 64}}
    (d / "manifest.yaml").write_text(yaml.safe_dump(m))
    assert audit_view.load_results(ws)["transformation"]["A017"] == "STALE"


def test_the_view_stales_a_result_when_a_part_it_read_changes(tmp_path):
    """The split must not let a real change through: a changed declared step is exactly
    what the transformation verifier judged."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import audit_view

    ws, d = _mini_workspace(tmp_path)
    m = yaml.safe_load((d / "manifest.yaml").read_text())
    m["operation"]["steps"] = [{"kind": "filter"}]
    (d / "manifest.yaml").write_text(yaml.safe_dump(m))
    assert audit_view.load_results(ws)["transformation"]["A017"] == "STALE"


def test_the_view_stales_every_audit_when_the_output_changes(tmp_path):
    """Whatever an audit read, it read it about these bytes."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import audit_view

    ws, d = _mini_workspace(tmp_path)
    m = yaml.safe_load((d / "manifest.yaml").read_text())
    m["output"]["sha256"] = "e" * 64
    (d / "manifest.yaml").write_text(yaml.safe_dump(m))
    assert audit_view.load_results(ws)["transformation"]["A017"] == "STALE"


def _deck_workspace(tmp_path, deck):
    """A workspace with two claims, one citing the other, and one deck."""
    ws = tmp_path / "workspace"
    (ws / "claims").mkdir(parents=True)
    (ws / "artifacts").mkdir()
    (ws / "figures").mkdir()
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump({
        "contract_version": "0.1.42", "project": "p", "updated_at": "2026-09-25T00:00:00+0000",
        "claims": [
            {"claim_id": "C012", "status": "stated", "importance": "supporting",
             "kind": "descriptive", "statement": "Depth explains 0.42 of PC1.", "evidence": []},
            {"claim_id": "C020", "status": "stated", "importance": "supporting",
             "kind": "descriptive", "evidence": [],
             "statement": "No correctable within-arm technical variable exists (C012)."}]}))
    d = ws / "presentations" / "collaborators"
    d.mkdir(parents=True)
    (d / "deck.yaml").write_text(yaml.safe_dump(deck))
    return ws


def _validate_claims(ws):
    import subprocess, sys
    return subprocess.run([sys.executable, str(ROOT / "tools" / "validate_claims.py"), str(ws)],
                          capture_output=True, text=True)


def test_a_deck_may_not_state_a_claim_that_cites_a_claim_it_omits():
    """A limited deck's reader cannot look up an ID the deck does not show. C020's
    statement cites C012, so a collaborator deck showing C020 without C012 leaves a
    dangling reference (2026-09-25)."""
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        ws = _deck_workspace(Path(t), {"audience": "collaborators", "claims": ["C020"],
                                       "figures": [], "built_by": "scripts/15.py"})
        r = _validate_claims(ws)
        assert r.returncode == 1 and "cites C012, which this deck omits" in r.stdout


def test_showing_both_claims_satisfies_the_citation_rule():
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        ws = _deck_workspace(Path(t), {"audience": "collaborators", "claims": ["C012", "C020"],
                                       "figures": [], "built_by": "scripts/15.py"})
        r = _validate_claims(ws)
        assert r.returncode == 0, r.stdout


def test_a_deck_that_rewords_the_reference_away_declares_it():
    """The escape the contract allows: a per-audience wording that does not name the
    absent claim. The deck lists what it reworded away, so the reference is not dangling
    and the check can tell the two cases apart."""
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        ws = _deck_workspace(Path(t), {"audience": "collaborators", "claims": ["C020"],
                                       "reworded": ["C012"], "figures": [], "built_by": "scripts/15.py"})
        r = _validate_claims(ws)
        assert r.returncode == 0, r.stdout


def _slides(ws, doc, name="slides.json"):
    (ws / "presentations" / "collaborators" / name).write_text(json.dumps(doc))


def test_the_quoted_number_check_places_a_number_its_claim_holds():
    """The check the contract promises: every number in the slide text is one the
    claims it states, or their evidence, hold. C012 says 0.42, so a slide that says
    0.42 is clean (presentation_provenance.md, "Decks and audiences")."""
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        ws = _deck_workspace(Path(t), {"audience": "collaborators", "claims": ["C012"],
                                       "figures": [], "built_by": "scripts/15.py"})
        _slides(ws, {"slides": [{"claims": ["C012"], "results": "Depth explains 0.42 of PC1."}]})
        r = _validate_claims(ws)
        assert r.returncode == 0, r.stdout
        assert "quoted numbers checked in 1 of 1 deck(s)" in r.stdout, r.stdout


def test_the_quoted_number_check_catches_a_number_from_nowhere():
    """The failure it exists for: a slide states a magnitude no cited table holds. The
    validator reported '0 problem(s)' on decks it had never read, which said nothing
    about their numbers (2026-09-26, the Presenter's outbox)."""
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        ws = _deck_workspace(Path(t), {"audience": "collaborators", "claims": ["C012"],
                                       "figures": [], "built_by": "scripts/15.py"})
        _slides(ws, {"slides": [{"claims": ["C012"], "results": "Depth explains 0.87 of PC1."}]})
        r = _validate_claims(ws)
        assert r.returncode == 1 and "slide text names 0.87" in r.stdout, r.stdout


def test_the_quoted_number_check_treats_a_rounding_as_a_number_the_table_lacks():
    """A deck states the table's value, not a rounding of it: the slide that said 90.0%
    where the table held 89.96 is the case this pins (2026-09-26)."""
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        ws = _deck_workspace(Path(t), {"audience": "collaborators", "claims": ["C012"],
                                       "figures": [], "built_by": "scripts/15.py"})
        _slides(ws, {"slides": [{"claims": ["C012"], "results": "Depth explains 0.4 of PC1."}]})
        r = _validate_claims(ws)
        assert r.returncode == 1 and "slide text names 0.4" in r.stdout, r.stdout


def test_a_deck_may_name_the_slide_text_it_shares():
    """Two audiences are built from one slide-text file, so the file is named in
    deck.yaml rather than assumed to sit beside it."""
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        ws = _deck_workspace(Path(t), {"audience": "collaborators", "claims": ["C012"],
                                       "figures": [], "built_by": "scripts/15.py",
                                       "slide_text": "shared.json"})
        _slides(ws, {"slides": [{"claims": ["C012"], "results": "Depth explains 0.87 of PC1."}]},
                name="shared.json")
        r = _validate_claims(ws)
        assert r.returncode == 1 and "slide text names 0.87" in r.stdout, r.stdout


def test_a_deck_with_no_slide_text_is_reported_as_unchecked():
    """An unchecked deck must never read as a clean one: that is the whole of the
    finding this check answers."""
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        ws = _deck_workspace(Path(t), {"audience": "collaborators", "claims": ["C012"],
                                       "figures": [], "built_by": "scripts/15.py"})
        r = _validate_claims(ws)
        assert r.returncode == 0, r.stdout
        assert "1 name no slide text" in r.stdout, r.stdout


def test_the_review_audience_is_gone():
    """Two human audiences remain, the full deck and the collaborator deck; the lab-head
    deck was dropped on 2026-09-25 and the agent review bundle takes its place beside
    them."""
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        ws = _deck_workspace(Path(t), {"audience": "review", "claims": ["C012", "C020"],
                                       "figures": [], "built_by": "scripts/15.py"})
        r = _validate_claims(ws)
        assert r.returncode == 1 and "not full or collaborators" in r.stdout


def test_source_implication_is_a_recorded_check_method():
    """The transformation verifier's end-to-end check against the raw data: local checks
    on each step cannot catch a declaration that is wrong self-consistently, an input
    exchanged for another, or an error introduced and then faithfully declared (D-92)."""
    schema = yaml.safe_load((ROOT / "schemas/audit-result.schema.yaml").read_text())
    methods = schema["properties"]["checks"]["items"]["properties"]["method"]["enum"]
    assert "source_implication" in methods
    doc = {
        "audit_id": "T-1", "audit_type": "transformation", "status": "PASS",
        "evaluator": {"name": "v", "commit": "abc"},
        "contract": {"version": "v0.1.42", "commit": "abc"},
        "subjects": [{"id": "A017", "identity": {"content": "a" * 64, "execution": "e" * 64,
                                                 "declarations": "b" * 64, "narrative": "n" * 64}}],
        "checks": [{
            "check_id": "T017-source", "status": "PASS", "method": "source_implication",
            "description": "The arm ordering the output states survives to the source.",
            "expected": "If Drydux exceeds RT_unexpanded in the output's module mean, the "
                        "same ordering holds on raw per-cell counts of the module's genes.",
            "observed": "It holds; the ratio is 1.4 raw against 1.76 in the output.",
        }],
    }
    assert not list(Draft202012Validator(schema).iter_errors(doc))


def test_the_contract_keeps_same_implementation_out_of_the_prominent_line():
    """A reader cannot tell determinism from verification, so the deck line is reserved
    for the methods that reach the observation independently (2026-09-25)."""
    text = (ROOT / "contract/presentation_provenance.md").read_text()
    section = text.split("## Traceability and independent verification", 1)[1].split("## Transparency", 1)[0]
    for method in ("independent_recompute", "direct_calculation", "source_implication"):
        assert method in section, method
    assert "`same_implementation` does not qualify" in section


def test_a_collaborators_deck_leaves_the_independent_checks_out():
    """The user decided on 2026-10-06 that the collaborators deck shows no independent
    checks, while the full deck and the review bundle keep them (D-136)."""
    text = (ROOT / "contract/presentation_provenance.md").read_text()
    section = text.split("## Traceability and independent verification", 1)[1].split("## Transparency", 1)[0]
    assert "A result slide in a\n`full` deck shows every such check" in section
    assert "A `collaborators` deck shows none of these checks" in section


def _step_doc(doc):
    schema = yaml.safe_load((ROOT / "schemas/artifact-manifest.schema.yaml").read_text())
    step = {"$defs": schema["$defs"], **schema["$defs"]["step"]}
    return not list(Draft202012Validator(step).iter_errors(doc))


def test_an_embedding_and_a_clustering_are_their_own_step_kinds():
    """UMAP and Louvain were declared as `model` steps, whose route is an independent fit,
    which is meaningless for a stochastic embedding. The project bought determinism
    instead — pinned threads, and PCA scores rounded to 4 decimals so the embedding would
    land the same way — which is a price the science did not need (D-93)."""
    assert _step_doc({"kind": "embed", "description": "UMAP of the 40 PCs"})
    assert _step_doc({"kind": "cluster", "description": "Louvain on the SNN graph"})


def test_a_varying_step_declares_its_source_and_its_bound():
    """The bound is what lets the verifier check the property instead of the values, so a
    declaration without one says nothing a check can use."""
    good = {"kind": "embed", "description": "UMAP",
            "nondeterminism": {"source": "uwot SGD, thread count",
                               "controlled_by": "seed 20260914, n_sgd_threads = 1",
                               "bound": "20-nearest-neighbour overlap with the PCA space at least 0.6"}}
    assert _step_doc(good)
    assert not _step_doc({"kind": "embed", "description": "UMAP",
                          "nondeterminism": {"source": "uwot SGD"}})
    assert not _step_doc({"kind": "embed", "description": "UMAP",
                          "nondeterminism": {"bound": "overlap at least 0.6"}})
    assert not _step_doc({"kind": "embed", "description": "UMAP",
                          "nondeterminism": {"source": "s", "bound": "b", "invented": 1}})


def test_the_view_says_how_much_of_a_subject_could_not_be_checked(tmp_path):
    """A NOT_RUN check is recorded and ranks above nothing, so without a count a subject
    whose relevant check could not be performed reads exactly like one checked
    throughout. In the project 47 of 299 figure checks were unmeasurable, spread over
    every claim-bearing figure, and nothing said so (2026-09-25)."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import audit_view

    ws, d = _mini_workspace(tmp_path)
    a = ws / "audit" / "figures" / "A017"
    a.mkdir(parents=True)
    (a / "audit.yaml").write_text(yaml.safe_dump({
        "audit_id": "F-1", "audit_type": "figure", "status": "PASS",
        "evaluated_at": "2026-01-01T00:00:00+0000",
        "evaluator": {"name": "v", "commit": "abc"},
        "contract": {"version": "v0.1.42", "commit": "abc"},
        "subjects": [{"id": "A017"}],
        "checks": [{"check_id": "f1", "status": "PASS", "description": "d"},
                   {"check_id": "f2", "status": "NOT_RUN", "cause": "unmeasurable", "description": "d"},
                   {"check_id": "f3", "status": "NOT_RUN", "cause": "unmeasurable", "description": "d"}],
    }))
    audit_view.load_results(ws)
    rows = {r["subject"]: r for r in audit_view.subject_rows(ws, audit_view.load_results(ws))}
    assert rows["A017"]["unchecked"] == 2
    assert rows["A017"]["checks"] == 4  # one transformation check in the fixture, three here


def test_transparency_names_what_governed_the_prose():
    """A deck that named a writing-style file by hand went on naming it for three days
    after the file was replaced by two skills, pointing readers at something that was
    not there. The names are read from the lock and the checkout, not typed in
    (2026-09-25)."""
    text = (ROOT / "contract/presentation_provenance.md").read_text()
    section = text.split("## Transparency", 1)[1]
    assert "communication-style" in section and "scientific-writing" in section
    assert "skills.selected" in section
    assert "does not pin it" in section


def test_the_reproducibility_catalog_checks_the_clone_before_it_blames_the_analysis():
    """A25 was FAILed for a defect in its script on 2026-09-25 when the clone had been
    running an intermediate editing state of that script: the audit compared production's
    script against production's own tree and passed, and no check looked at the clone's
    (D-94). A comparison that presupposes the same code must verify it."""
    audit = (ROOT / "contract/audit_contract.md").read_text()
    section = audit.split("### Reproducibility (`P`)", 1)[1].split("### Transformation", 1)[0]
    assert "`clone-commit`" in section
    assert "`clone-script`" in section
    # the difference must not be reported against the analysis
    assert "NOT_RUN` with `cause: unmeasurable` rather than `FAIL`" in section
    repro = (ROOT / "contract/reproducibility.md").read_text()
    assert "presupposes that the clone holds the same code" in repro


def test_a_statistics_result_goes_stale_when_any_recorded_output_changes(tmp_path):
    """A statistics result recorded only an artifact's first output checksum, so a
    regenerated second output (the table a claim quotes) left the result current
    (statistics auditor, 2026-09-26). It now records every output as sha256s."""
    import subprocess, sys
    sys.path.insert(0, str(ROOT / "tools"))
    import audit_view
    ws = tmp_path / "workspace"
    (ws / "artifacts" / "A01_x").mkdir(parents=True)
    (ws / "claims").mkdir()
    (ws / "artifacts" / "A01_x" / "manifest.yaml").write_text(
        "artifact_id: A01\ncreated_at: 2026-09-01T00:00:00+0000\noutputs:\n"
        "- path: data.rds\n  sha256: 'aaaa'\n- path: summary.tsv\n  sha256: 'new2'\n")
    claim = {"claim_id": "C001", "importance": "main", "kind": "descriptive", "status": "stated",
             "evidence": [{"id": "A01"}]}
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump({"claims": [claim]}))
    block = audit_view.claim_block_sha256(claim)
    d = ws / "audit" / "statistics" / "C001"
    d.mkdir(parents=True)

    def status_with(evidence):
        (d / "audit.yaml").write_text(yaml.safe_dump({
            "audit_type": "statistics", "status": "PASS", "evaluated_at": "2026-09-02T00:00:00+0000",
            "subjects": [{"id": "C001", "sha256": block, "evidence": evidence}]}))
        out = subprocess.run([sys.executable, str(ROOT / "tools" / "audit_view.py"), str(ws), "--yaml"],
                             capture_output=True, text=True, check=True).stdout
        return yaml.safe_load(out)["claims"][0]["audits"]["statistics"]

    assert status_with([{"id": "A01", "sha256s": ["aaaa", "old2"]}]) == "STALE"
    assert status_with([{"id": "A01", "sha256s": ["aaaa", "new2"]}]) == "PASS"
    assert status_with([{"id": "A01", "sha256": "aaaa"}]) == "PASS"  # written before 0.1.43


def test_a_review_may_record_the_artifacts_it_consulted():
    schema = yaml.safe_load((ROOT / "schemas/scientific-context-review.schema.yaml").read_text())
    assert schema["properties"]["artifacts"]["items"]["required"] == ["id", "path"]


def test_dispositions_example():
    validate("schemas/dispositions.schema.yaml", "examples/dispositions.yaml")


def _project_with_a_warn(tmp_path, *, status="WARN", expected="markers within 3 px",
                         limitation="accepted at eight pixels"):
    """A one-figure project whose figure audit holds one check of the given status."""
    (tmp_path / "contract.lock.yaml").write_text("contract:\n  version: 0.1.47\n")
    ws = tmp_path / "workspace"
    (ws / "scripts").mkdir(parents=True)
    (ws / "figures" / "F01_x").mkdir(parents=True)
    (ws / "claims").mkdir()
    (ws / "figures" / "F01_x" / "manifest.yaml").write_text(
        "figure_id: F01\ncreated_at: 2026-09-01T00:00:00+0000\n"
        "outputs:\n- path: f.png\n  sha256: 'ffff'\n"
        f"limitations:\n- {limitation}\n")
    d = ws / "audit" / "figures" / "F01"
    d.mkdir(parents=True)
    (d / "audit.yaml").write_text(
        f"audit_type: figure\nstatus: {status}\nevaluated_at: 2026-09-30T00:00:00+0000\n"
        "subjects:\n- id: F01\n  sha256: 'ffff'\n"
        f"checks:\n- check_id: F-F01-points\n  status: {status}\n  cause: precision\n"
        f"  description: d\n  expected: {expected}\n")
    (ws / "claims" / "claims.yaml").write_text(
        "claims:\n- claim_id: C001\n  importance: main\n  kind: descriptive\n  status: stated\n"
        "  evidence:\n  - id: F01\n")
    return ws


def _dispose(ws, **over):
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import dispositions as D
    check = D.checks(ws)[("figures", "F01", "F-F01-points")]
    entry = {"audit": "figures", "subject": "F01", "check_id": "F-F01-points",
             "question_sha256": D.question_sha256(check.get("expected")),
             "decided_by": "A. Researcher", "decided_at": "2026-10-01",
             "reason": "accepted at eight pixels"}
    entry.update(over)
    (ws / "dispositions.yaml").write_text(yaml.safe_dump({"dispositions": [entry]}))


def _view(ws):
    import subprocess, sys
    out = subprocess.run([sys.executable, str(ROOT / "tools" / "audit_view.py"), str(ws), "--yaml"],
                         capture_output=True, text=True, check=True).stdout
    return yaml.safe_load(out)


def _validate_project(ws):
    """The validator takes the project root; the view takes either."""
    import subprocess, sys
    return subprocess.run([sys.executable, str(ROOT / "tools" / "validate_project.py"),
                           str(Path(ws).parent)], capture_output=True, text=True)


def test_the_lock_may_be_in_meta_data(tmp_path):
    """validate_project.py finds the lock in meta_data/, and still names it missing when it is in neither place."""
    ws = _project_with_a_warn(tmp_path)
    (tmp_path / "meta_data").mkdir()
    (tmp_path / "contract.lock.yaml").rename(tmp_path / "meta_data" / "contract.lock.yaml")
    assert "contract.lock.yaml" not in _validate_project(ws).stdout
    (tmp_path / "meta_data" / "contract.lock.yaml").rename(tmp_path / "elsewhere.yaml")
    assert "contract.lock.yaml" in _validate_project(ws).stdout


def test_a_disposed_warn_reads_accepted_in_the_view(tmp_path):
    """The project answered the finding, so the row no longer reads as work owed. The
    check keeps its own WARN; only the roll-up moves (audit_contract.md, "The project's
    dispositions")."""
    ws = _project_with_a_warn(tmp_path)
    assert _view(ws)["claims"][0]["overall"] == "WARN"
    _dispose(ws)
    view = _view(ws)
    assert view["claims"][0]["overall"] == "ACCEPTED"
    assert view["subjects"][0]["audits"]["figure"] == "ACCEPTED"


def test_the_view_names_the_findings_the_project_accepted(tmp_path):
    import subprocess, sys
    ws = _project_with_a_warn(tmp_path)
    _dispose(ws)
    out = subprocess.run([sys.executable, str(ROOT / "tools" / "audit_view.py"), str(ws)],
                         capture_output=True, text=True, check=True).stdout
    assert "accepted: 1 finding(s)" in out and "F-F01-points" in out, out


def test_a_disposition_lapses_when_the_question_changes(tmp_path):
    """The digest is of the check's `expected` text, so a rewritten catalog entry sends
    the decision back to the user; a disposition cannot be written ahead of a finding."""
    ws = _project_with_a_warn(tmp_path)
    _dispose(ws, question_sha256="0" * 64)
    assert _view(ws)["claims"][0]["overall"] == "WARN"
    result = _validate_project(ws)
    assert result.returncode == 1 and "lapsed" in result.stdout, result.stdout


def test_a_reason_the_subject_does_not_state_is_refused(tmp_path):
    """Accepting a shortfall costs a stated limitation of the science, which is what
    stops disposition being cheaper than thinking."""
    ws = _project_with_a_warn(tmp_path, limitation="something else entirely")
    _dispose(ws)
    result = _validate_project(ws)
    assert result.returncode == 1 and "not stated in the subject's limitations" in result.stdout


def test_a_reason_rewrapped_in_the_limitations_still_counts(tmp_path):
    ws = _project_with_a_warn(tmp_path, limitation="accepted\n  at eight\n  pixels")
    _dispose(ws)
    assert _validate_project(ws).returncode == 0


def test_only_a_warn_may_be_disposed_of(tmp_path):
    """A FAIL says the subject is wrong and is not the project's to accept."""
    ws = _project_with_a_warn(tmp_path, status="FAIL")
    _dispose(ws)
    result = _validate_project(ws)
    assert result.returncode == 1 and "only a WARN may be disposed of" in result.stdout
    assert _view(ws)["claims"][0]["overall"] == "FAIL"


def test_a_disposition_naming_no_such_check_is_refused(tmp_path):
    ws = _project_with_a_warn(tmp_path)
    _dispose(ws, check_id="F-F01-nothing")
    result = _validate_project(ws)
    assert result.returncode == 1 and "no such check" in result.stdout


def test_a_result_whose_only_shortfall_is_closed_reads_accepted(tmp_path):
    """D-114's flag and a disposition are the two ways a finding stops being owed, and
    the view shows both the same way."""
    ws = _project_with_a_warn(tmp_path)
    path = ws / "audit" / "figures" / "F01" / "audit.yaml"
    path.write_text(path.read_text() + "  closed: true\n")
    assert _view(ws)["claims"][0]["overall"] == "ACCEPTED"


def test_a_project_with_no_dispositions_file_is_unchanged(tmp_path):
    ws = _project_with_a_warn(tmp_path)
    assert _validate_project(ws).returncode == 0
    assert _view(ws)["claims"][0]["overall"] == "WARN"

def test_lock_tool_entry_needs_a_version():
    schema = yaml.safe_load((ROOT / "schemas/contract-lock.schema.yaml").read_text())
    doc = yaml.safe_load((ROOT / "examples/contract.lock.yaml").read_text())
    bad = dict(doc, tools={"picard": {"path": "/users/example/agent_resources/tools/picard/versions/v2.27.5"}})
    assert list(Draft202012Validator(schema).iter_errors(bad)), "a pinned tool must name its version"


def test_lock_tool_entry_takes_no_unknown_field():
    schema = yaml.safe_load((ROOT / "schemas/contract-lock.schema.yaml").read_text())
    doc = yaml.safe_load((ROOT / "examples/contract.lock.yaml").read_text())
    bad = dict(doc, tools={"picard": {"version": "v2.27.5", "sha256": "0" * 64}})
    assert list(Draft202012Validator(schema).iter_errors(bad)), (
        "a tool's checksums belong in its immutable BUILD.yaml, not in the lock"
    )


def test_lock_workflows_section_is_optional_and_checked():
    """A project with no workflow run pins none, and a pinned one needs a version.

    D-190: the lock had no place for the release a run executes, so the Hess
    canine run's modules were recorded only in the run's own provenance.
    """
    import pytest
    from jsonschema import ValidationError
    schema = yaml.safe_load((ROOT / "schemas/contract-lock.schema.yaml").read_text())
    lock = yaml.safe_load((ROOT / "examples/contract.lock.yaml").read_text())
    without = {k: v for k, v in lock.items() if k != "workflows"}
    Draft202012Validator(schema).validate(without)
    bad = dict(lock, workflows={"path": "/users/example/workflows/versions/v0.1.5"})
    with pytest.raises(ValidationError):
        Draft202012Validator(schema).validate(bad)
    worse = dict(lock, workflows=dict(lock["workflows"], table_commit="not-a-commit"))
    with pytest.raises(ValidationError):
        Draft202012Validator(schema).validate(worse)
