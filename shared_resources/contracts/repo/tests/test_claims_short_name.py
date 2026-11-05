"""A claim's short name is outside every audited identity, the per-subject `claims`
component included.

`audit_view.claim_block_sha256` left `short_name` out from 0.1.58, but
`subject_identity.components` hashed each claim citing a subject whole, so storing 49
short names in the Brudno copy staled 57 rationale results whose subjects had not
changed (that project's analysis agent, 2026-10-28). Results written in that whole form
stay current until the claims change: 57 in the Brudno copy, 43 in Hess and 8 in Dotti
when the fix was written.
"""
from pathlib import Path
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import audit_view  # noqa: E402
import subject_identity  # noqa: E402


def claim(cid, **extra):
    block = {"claim_id": cid, "importance": "supporting", "kind": "descriptive",
             "status": "stated", "statement": f"{cid} says something",
             "evidence": [{"id": "A12", "role": "data"}]}
    block.update(extra)
    return block


def project(tmp_path, blocks):
    """A one-workspace project with subject A12 and the given claims; returns (ws, subject)."""
    ws = tmp_path / "workspace"
    subject = ws / "artifacts" / "A12_car_evidence"
    subject.mkdir(parents=True)
    (subject / "manifest.yaml").write_text(yaml.safe_dump({
        "artifact_id": "A12", "artifact_type": "table",
        "output": {"path": "a12.tsv", "sha256": "ab" * 32}}))
    (subject / "README.md").write_text("# A12\n\nWhat it holds.\n")
    write_claims(ws, blocks)
    return ws, subject


def write_claims(ws, blocks):
    (ws / "claims").mkdir(parents=True, exist_ok=True)
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump({"claims": blocks}))


def rationale_result(ws, subject, claims_hash):
    """A PASS rationale result on A12 that recorded the given `claims` hash."""
    parts = subject_identity.components(subject)
    d = ws / "audit" / "rationale" / "A12"
    d.mkdir(parents=True, exist_ok=True)
    (d / "audit.yaml").write_text(yaml.safe_dump({
        "audit_id": "R-A12-1", "audit_type": "rationale",
        "evaluated_at": "2026-10-29T00:00:00+0000",
        "subjects": [{"id": "A12", "sha256": "ab" * 32, "identity": {
            "declarations": parts["declarations"], "reasons": parts["reasons"],
            "narrative": parts["narrative"], "claims": claims_hash}}],
        "status": "PASS",
        "checks": [{"check_id": "R-A12-reason", "status": "PASS"}]}))


def rationale_status(ws):
    return audit_view.load_results(ws)["rationale"]["A12"]


def test_adding_a_short_name_leaves_the_claims_component(tmp_path):
    ws, subject = project(tmp_path, [claim("C001")])
    before = subject_identity.components(subject)["claims"]
    write_claims(ws, [claim("C001", short_name="A12 holds the evidence")])
    assert subject_identity.components(subject)["claims"] == before


def test_rewording_a_claim_still_changes_the_claims_component(tmp_path):
    ws, subject = project(tmp_path, [claim("C001", short_name="A12 holds the evidence")])
    before = subject_identity.components(subject)["claims"]
    write_claims(ws, [claim("C001", short_name="A12 holds the evidence",
                            statement="C001 says something else")])
    assert subject_identity.components(subject)["claims"] != before


def test_the_two_forms_differ_only_where_a_claim_has_a_short_name(tmp_path):
    ws, subject = project(tmp_path, [claim("C001")])
    assert (subject_identity.components(subject)
            == subject_identity.components(subject, legacy=True))
    write_claims(ws, [claim("C001", short_name="A12 holds the evidence")])
    current = subject_identity.components(subject)
    legacy = subject_identity.components(subject, legacy=True)
    assert current["claims"] != legacy["claims"]
    assert {c: h for c, h in current.items() if c != "claims"} == \
        {c: h for c, h in legacy.items() if c != "claims"}


def test_a_result_in_the_whole_claim_form_stays_current(tmp_path):
    """The 108 results written under 0.1.53 to 0.1.62 after short names were stored."""
    ws, subject = project(tmp_path, [claim("C001", short_name="A12 holds the evidence")])
    rationale_result(ws, subject, subject_identity.components(subject, legacy=True)["claims"])
    assert rationale_status(ws) == "PASS"


def test_a_result_in_the_whole_claim_form_goes_stale_when_a_claim_is_reworded(tmp_path):
    ws, subject = project(tmp_path, [claim("C001", short_name="A12 holds the evidence")])
    rationale_result(ws, subject, subject_identity.components(subject, legacy=True)["claims"])
    write_claims(ws, [claim("C001", short_name="A12 holds the evidence",
                            statement="C001 says something else")])
    assert rationale_status(ws) == "STALE"


def test_a_result_in_the_current_form_survives_a_short_name_change(tmp_path):
    """Adding, rewording or removing a short name leaves a result in the current form."""
    ws, subject = project(tmp_path, [claim("C001")])
    rationale_result(ws, subject, subject_identity.components(subject)["claims"])
    for name in ("A12 holds the evidence", "Evidence held in A12"):
        write_claims(ws, [claim("C001", short_name=name)])
        assert rationale_status(ws) == "PASS"
    write_claims(ws, [claim("C001")])
    assert rationale_status(ws) == "PASS"


def test_a_result_in_the_whole_claim_form_goes_stale_when_a_short_name_changes(tmp_path):
    """The stated limit: the older form recorded the name itself, so renaming the claim
    leaves neither form matching. The next audit records the current form."""
    ws, subject = project(tmp_path, [claim("C001", short_name="A12 holds the evidence")])
    rationale_result(ws, subject, subject_identity.components(subject, legacy=True)["claims"])
    write_claims(ws, [claim("C001", short_name="Evidence held in A12")])
    assert rationale_status(ws) == "STALE"
