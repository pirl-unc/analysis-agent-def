"""The roll-up of depends_on belongs to interpretive claims only."""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools"))
import audit_view

def test_descriptive_claim_keeps_its_own_status():
    claims = [
        {"claim_id": "C001", "kind": "descriptive", "status": "stated", "evidence": []},
        {"claim_id": "C002", "kind": "descriptive", "status": "stated", "evidence": [],
         "depends_on": ["C001"]},
        {"claim_id": "C003", "kind": "interpretive", "status": "stated", "evidence": [],
         "depends_on": ["C001"]},
    ]
    results = {t: {} for t in audit_view.TYPES}
    results["statistics"] = {"C001": "FAIL", "C002": "PASS", "C003": "PASS"}
    rows = {r["claim_id"]: r for r in audit_view.claim_rows(claims, results)}
    assert rows["C002"]["audits"]["statistics"] == "PASS", "a descriptive claim keeps its own"
    assert rows["C003"]["audits"]["statistics"] == "FAIL", "an interpretive claim rolls up"
    assert rows["C003"]["own"]["statistics"] == "PASS", "and keeps its own beside it"
