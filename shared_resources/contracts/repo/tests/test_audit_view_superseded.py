"""A claim the project no longer states is owed no audit, so its result is not STALE.

Superseding a claim edits its own block (`status`, `superseded_by`), which made its
statistics result stale the moment it was superseded. The auditors list only stated
claims, and a superseded claim's verification script no longer runs against a rewritten
artifact, so every reader of the view asked for an audit nobody would ever run: the
Brudno loop of 2026-10-14 counted C041, C043 and C044 as owed work in both passes and
stopped on "no progress". A stated claim whose block changed is still STALE.
"""

from pathlib import Path
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import audit_view  # noqa: E402


def claims_file(ws, blocks):
    (ws / "claims").mkdir(parents=True, exist_ok=True)
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump({"claims": blocks}))


def claim(cid, status="stated", **extra):
    block = {"claim_id": cid, "importance": "supporting", "kind": "descriptive",
             "status": status, "statement": f"{cid} says something", "evidence": []}
    block.update(extra)
    return block


def statistics_result(ws, cid, sha, status="PASS"):
    d = ws / "audit" / "statistics" / cid
    d.mkdir(parents=True, exist_ok=True)
    (d / "audit.yaml").write_text(yaml.safe_dump({
        "audit_id": f"S-{cid}-1", "audit_type": "statistics",
        "evaluated_at": "2026-10-13T00:00:00+0000",
        "subjects": [{"id": cid, "sha256": sha}],
        "status": status,
        "checks": [{"check_id": f"S-{cid}-numbers", "status": status}]}))


def view(ws):
    results = audit_view.load_results(ws)
    claims = (yaml.safe_load((ws / "claims" / "claims.yaml").read_text()) or {})["claims"]
    rows = {r["claim_id"]: r for r in audit_view.claim_rows(claims, results)}
    return rows


def test_a_presentation_only_field_does_not_restale_a_claim():
    """A short name is what a slide calls the claim and no audit reads it, so adding one
    leaves every result standing. Adding 49 of them turned every claim's rationale and
    statistics columns STALE, which is a round of five auditors over unchanged work
    (2026-10-17)."""
    plain = {"claim_id": "C001", "status": "stated", "statement": "a thing is so"}
    named = dict(plain, short_name="A thing is so")
    assert audit_view.claim_block_sha256(plain) == audit_view.claim_block_sha256(named)
    reworded = dict(plain, statement="a thing is not so")
    assert audit_view.claim_block_sha256(plain) != audit_view.claim_block_sha256(reworded)


def test_superseded_claim_is_not_stale(tmp_path):
    """Its result stays as evaluated, and the view names it as superseded."""
    ws = tmp_path / "workspace"
    stated = claim("C001")
    superseded = claim("C002", status="superseded", superseded_by="C003")
    # The result was written while C002 was still stated, so it recorded that block.
    was_stated = dict(superseded, status="stated")
    was_stated.pop("superseded_by")
    claims_file(ws, [stated, superseded])
    statistics_result(ws, "C001", audit_view.claim_block_sha256(stated))
    statistics_result(ws, "C002", audit_view.claim_block_sha256(was_stated))

    rows = view(ws)
    assert rows["C002"]["audits"]["statistics"] == "PASS"
    assert rows["C002"]["overall"] == "PASS"
    assert audit_view.superseded_claims == ["C002"]
    assert rows["C001"]["audits"]["statistics"] == "PASS"


def test_a_stated_claim_whose_block_changed_is_still_stale(tmp_path):
    """The rule the change narrows is otherwise untouched."""
    ws = tmp_path / "workspace"
    reworded = claim("C001", statement="C001 now says something else")
    claims_file(ws, [reworded])
    statistics_result(ws, "C001", audit_view.claim_block_sha256(claim("C001")))

    rows = view(ws)
    assert rows["C001"]["audits"]["statistics"] == "STALE"
    assert audit_view.superseded_claims == []


def test_a_withdrawn_claim_is_not_stale_either(tmp_path):
    """`stated` is the condition, not the word `superseded`."""
    ws = tmp_path / "workspace"
    withdrawn = claim("C001", status="withdrawn")
    claims_file(ws, [withdrawn])
    statistics_result(ws, "C001", audit_view.claim_block_sha256(claim("C001")), status="WARN")

    rows = view(ws)
    assert rows["C001"]["audits"]["statistics"] == "WARN"
    assert audit_view.superseded_claims == ["C001"]


def test_a_superseded_claim_with_no_result_is_not_a_subject(tmp_path):
    """It reads n/a, not the "-" that means a subject nobody has audited.

    Three of them sent every statistics session to the same rows: the rule is
    to audit every subject the view shows as "-", and a superseded claim is not
    one (statistics outbox, 2026-10-15).
    """
    ws = tmp_path / "workspace"
    stated = claim("C001")
    superseded = claim("C002", status="superseded", superseded_by="C003")
    claims_file(ws, [stated, superseded])
    statistics_result(ws, "C001", audit_view.claim_block_sha256(stated))

    rows = view(ws)
    assert rows["C002"]["audits"]["statistics"] == "n/a"
    assert rows["C002"]["overall"] == "n/a"
    assert rows["C001"]["overall"] == "PASS"
