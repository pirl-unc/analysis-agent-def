"""A claim concerns a subject through its evidence, and nothing else (0.1.51)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import subject_identity  # noqa: E402

CLAIMS = """
claims:
  - claim_id: C001
    statement: A12 is cited properly here.
    evidence:
      - id: A12
        role: data
  - claim_id: C002
    statement: This sentence names A12 in prose and cites nothing of it.
    evidence:
      - id: A07
        role: data
"""


def test_only_evidence_matches(tmp_path):
    ws = tmp_path / "workspace"
    (ws / "claims").mkdir(parents=True)
    (ws / "claims" / "claims.yaml").write_text(CLAIMS)
    subject = ws / "artifacts" / "A12_car_evidence"
    subject.mkdir(parents=True)
    (subject / "manifest.yaml").write_text("artifact_id: A12\n")
    got = subject_identity.claims_about(subject)
    assert sorted(got) == ["C001"], got


def test_prose_only_subject_matches_nothing(tmp_path):
    ws = tmp_path / "workspace"
    (ws / "claims").mkdir(parents=True)
    (ws / "claims" / "claims.yaml").write_text(CLAIMS)
    subject = ws / "artifacts" / "A07_depth"
    subject.mkdir(parents=True)
    (subject / "manifest.yaml").write_text("artifact_id: A07\n")
    assert sorted(subject_identity.claims_about(subject)) == ["C002"]
