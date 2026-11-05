"""Both project shapes read the same, and the tools find the records in each.

A project built before the one-folder-per-agent layout keeps everything under one
`workspace/`; a project in the layout gives every agent a folder and everything it
produces sits in its `output/`. Every tool resolves through `tools/paths.py`, so what
is pinned here is that each shape resolves to the right places, that the audit view
and the dispositions reader find a result in either, and that a subtree the contract
does not name is still read in the older shape rather than passed over.
"""
from pathlib import Path
import json
import subprocess
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import audit_view  # noqa: E402
import dispositions  # noqa: E402
import paths  # noqa: E402

RESULT = {
    "contract_version": "0.1.60",
    "audit_id": "T-A017-1",
    "audit_type": "transformation",
    "subjects": [{"id": "A017"}],
    "status": "PASS",
    "evaluated_at": "2026-10-27T12:00:00Z",
    "checks": [{"check_id": "T-A017-shape", "status": "WARN", "expected": "two columns"}],
}


def _artifact(ws):
    """One artifact and one claim in a workspace, enough for the view to have a row."""
    d = ws / "artifacts" / "A017_example"
    d.mkdir(parents=True)
    (d / "manifest.yaml").write_text(yaml.safe_dump({
        "contract_version": "0.1.42", "artifact_id": "A017", "artifact_type": "table",
        "name": "example", "inputs": [], "output": {"path": "o.tsv", "sha256": "c" * 64},
        "generated_by": {"script": "scripts/01.R"},
        "operation": {"description": "extract", "rationale": "because",
                      "steps": [{"kind": "extract"}]},
    }))
    (d / "README.md").write_text("# A017\n\nScientific purpose: to show the split.\n")
    (ws / "claims").mkdir()
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump({
        "contract_version": "0.1.42", "project": "p", "claims": [
            {"claim_id": "C001", "status": "stated", "importance": "main",
             "kind": "descriptive", "statement": "s",
             "evidence": [{"id": "A017", "role": "data"}]}]}))
    (ws / "scripts").mkdir()
    return d


def one_workspace(tmp_path):
    """A project of the older shape, with its transformation result in place."""
    project = tmp_path / "old_project"
    ws = project / "workspace"
    ws.mkdir(parents=True)
    _artifact(ws)
    (project / "contract.lock.yaml").write_text("contract:\n  version: v0.1.60\n")
    a = ws / "audit" / "transforms" / "A017"
    a.mkdir(parents=True)
    (a / "audit.yaml").write_text(yaml.safe_dump(RESULT))
    return project


def per_agent(tmp_path):
    """The same project in the layout: the analysis agent's output/, the auditor's own."""
    project = tmp_path / "new_project"
    ws = project / "analysis" / "output"
    ws.mkdir(parents=True)
    _artifact(ws)
    (project / "contract.lock.yaml").write_text("contract:\n  version: v0.1.60\n")
    a = project / "transformation_fidelity" / "output" / "A017"
    a.mkdir(parents=True)
    (a / "audit.yaml").write_text(yaml.safe_dump(RESULT))
    return project


def test_each_shape_resolves_to_its_own_places(tmp_path):
    old, new = one_workspace(tmp_path), per_agent(tmp_path)
    assert paths.shape(old) == paths.ONE_WORKSPACE
    assert paths.shape(new) == paths.PER_AGENT
    assert paths.workspace(old) == old / "workspace"
    assert paths.workspace(new) == new / "analysis" / "output"
    assert paths.audit_dir(old, "transforms") == old / "workspace" / "audit" / "transforms"
    assert paths.audit_dir(new, "transforms") == new / "transformation_fidelity" / "output"
    assert paths.review_dir(old) == old / "workspace" / "scientific_context"
    assert paths.review_dir(new) == new / "science_context" / "output"
    assert paths.owned_dir(old, "presentations") == old / "workspace" / "presentations"
    assert paths.owned_dir(new, "presentations") == new / "presenter" / "output"


def test_a_workspace_resolves_without_its_project_root(tmp_path):
    """A session may mount the workspace alone, and the tools are given that path."""
    old, new = one_workspace(tmp_path), per_agent(tmp_path)
    assert paths.shape(old / "workspace") == paths.ONE_WORKSPACE
    assert paths.root(old / "workspace") == old
    assert paths.shape(new / "analysis" / "output") == paths.PER_AGENT
    assert paths.root(new / "analysis" / "output") == new


def test_the_view_finds_the_result_in_either_shape(tmp_path):
    for project in (one_workspace(tmp_path), per_agent(tmp_path)):
        ws = paths.workspace(project)
        assert audit_view.load_results(ws)["transformation"]["A017"] == "PASS"


def test_a_disposition_keys_by_the_contract_subtree_in_either_shape(tmp_path):
    """In the layout the folder above a subject is `output`, so the subtree name has to
    come from the resolver: keyed by the folder, no disposition would ever match."""
    for project in (one_workspace(tmp_path), per_agent(tmp_path)):
        ws = paths.workspace(project)
        assert ("transforms", "A017", "T-A017-shape") in dispositions.checks(ws)


def test_a_subtree_the_contract_does_not_name_is_still_read(tmp_path):
    """The older shape's view read every directory under audit/, and still does."""
    project = one_workspace(tmp_path)
    a = project / "workspace" / "audit" / "transformation" / "A018"
    a.mkdir(parents=True)
    result = dict(RESULT, audit_id="T-A018-1", subjects=[{"id": "A018"}])
    (a / "audit.yaml").write_text(yaml.safe_dump(result))
    found = audit_view.load_results(paths.workspace(project))
    assert found["transformation"]["A018"] == "PASS"


def test_one_call_answers_for_one_agent(tmp_path):
    """What an evaluator's own code asks: where it reads and where it writes, in one
    call, so it builds no path of its own and probes no interface."""
    for project, results in ((one_workspace(tmp_path), "workspace/audit/transforms"),
                             (per_agent(tmp_path), "transformation_fidelity/output")):
        where = paths.for_agent(project, "transforms")
        assert where["results"] == project / results
        assert where["workspace"] == paths.workspace(project)
        assert where["project"] == project
        assert where["shape"] == paths.shape(project)
        assert where["review"] == paths.review_dir(project)
        # The review asks by its own name, and a caller that writes nothing asks for none.
        assert paths.for_agent(project, "review")["results"] == paths.review_dir(project)
        assert paths.for_agent(project)["results"] is None


def test_the_one_call_answer_is_machine_readable(tmp_path):
    """The same answer on the command line, for a caller that runs the tool instead of
    importing it."""
    project = per_agent(tmp_path)
    done = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "paths.py"), str(project),
         "--agent", "rationale", "--yaml"], capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr
    got = json.loads(done.stdout)
    assert got["results"] == str(project / "rationale" / "output")
    assert got["workspace"] == str(project / "analysis" / "output")
    assert got["shape"] == paths.PER_AGENT


def test_the_view_runs_on_a_project_root_in_either_shape(tmp_path):
    """The command, not the function: the view was given a project root and worked the
    workspace out itself, so in a project with one folder per agent it read nothing and
    said 0 subjects where the results sat (the Rationale Audit, 2026-10-27)."""
    for project in (one_workspace(tmp_path), per_agent(tmp_path)):
        done = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "audit_view.py"), str(project)],
            capture_output=True, text=True)
        assert done.returncode in (0, 1), done.stdout + done.stderr
        assert "1 claim(s)" in done.stdout, done.stdout
        assert "1 subject(s)" in done.stdout, done.stdout
        assert "A017" in done.stdout, done.stdout


def test_the_validator_passes_on_a_project_of_either_shape(tmp_path):
    for project in (one_workspace(tmp_path), per_agent(tmp_path)):
        done = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "validate_project.py"), str(project)],
            capture_output=True, text=True)
        assert done.returncode == 0, done.stdout + done.stderr
        assert "has the minimum required project layout" in done.stdout


def _run(tool, *args):
    return subprocess.run([sys.executable, str(ROOT / "tools" / tool), *map(str, args)],
                          capture_output=True, text=True)


def test_step_currency_reads_the_manifests_from_a_project_root_in_either_shape(tmp_path):
    """Given a project root with one folder per agent, the step-currency tool read the
    root as the workspace, found no manifest and exited 0 having printed nothing, which
    a caller reads as every step current (the reader session Bill, 2026-10-29)."""
    for project in (one_workspace(tmp_path), per_agent(tmp_path)):
        done = _run("step_current.py", project, "--all")
        assert "A017" in done.stdout and "01.R" in done.stdout, done.stdout + done.stderr
        assert done.returncode == 1, done.stdout       # the example records no code checksums


def test_step_currency_with_no_manifest_is_not_current_and_says_where_it_looked(tmp_path):
    empty = tmp_path / "somewhere"
    empty.mkdir()
    done = _run("step_current.py", empty, "--all")
    assert done.returncode == 1, done.stdout + done.stderr
    assert "no artifact or figure manifest" in done.stdout and "somewhere" in done.stdout


def test_subject_identity_lists_every_subject_from_a_project_root_in_either_shape(tmp_path):
    for project in (one_workspace(tmp_path), per_agent(tmp_path)):
        done = _run("subject_identity.py", project, "--all")
        assert done.returncode == 0, done.stdout + done.stderr
        assert done.stdout.split()[0] == "A017", done.stdout
    empty = tmp_path / "nothing_here"
    empty.mkdir()
    done = _run("subject_identity.py", empty, "--all")
    assert done.returncode == 1 and "no artifact or figure manifest" in done.stderr


def test_the_claims_validator_finds_the_claims_and_the_decks_in_either_shape(tmp_path):
    """In a project with one folder per agent the claims are the analysis agent's and the
    decks the presenter's; the validator read neither from the project root, said
    'nothing to validate' and passed."""
    deck = {"audience": "neither", "claims": ["C001"]}
    for project, decks in ((one_workspace(tmp_path), "workspace/presentations"),
                           (per_agent(tmp_path), "presenter/output")):
        d = project / decks / "talk"
        d.mkdir(parents=True)
        (d / "deck.yaml").write_text(yaml.safe_dump(deck))
        done = _run("validate_claims.py", project)
        assert "nothing to validate" not in done.stdout, done.stdout
        assert "deck talk: audience is 'neither'" in done.stdout, done.stdout + done.stderr
        assert done.returncode == 1


def test_a_lock_in_meta_data_marks_the_project_root(tmp_path):
    """A project whose manager moved the lock into meta_data/ resolves as it did with the lock at the root."""
    project = per_agent(tmp_path)
    (project / "meta_data").mkdir()
    (project / "contract.lock.yaml").rename(project / "meta_data" / "contract.lock.yaml")
    ws = project / "analysis" / "output"
    assert paths.root(ws) == project
    assert paths.workspace(ws) == ws

