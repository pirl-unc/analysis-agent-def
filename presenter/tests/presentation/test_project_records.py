"""The review bundle reads a project's decisions and open questions from the YAML its documents are
rendered from, and from the Markdown only where the project keeps no YAML."""
import yaml

import _paths  # noqa: F401  (puts the library on the path)
from project_records import read_decisions, read_questions


def test_decisions_come_from_the_yaml_with_their_labels(tmp_path):
    (tmp_path / "DECISIONS.yaml").write_text(yaml.safe_dump({"decisions": [
        {"date": "2026-10-23", "title": "The assembler is MiXCR 4", "parts": [
            {"label": "Question", "text": "Which assembler?\n"},
            {"label": "Decision", "text": "MiXCR 4.\n"}]}]}))
    (tmp_path / "DECISIONS.md").write_text("## 2026-10-23. The assembler is MiXCR 4\n")
    assert read_decisions(tmp_path) == [{"date": "2026-10-23", "title": "The assembler is MiXCR 4",
                                         "fields": {"question": "Which assembler?", "decision": "MiXCR 4."}}]


def test_a_project_with_no_yaml_is_read_from_its_markdown(tmp_path):
    (tmp_path / "DECISIONS.md").write_text("## 2026-10-23 - A title\n\n**Decision.** Yes.\n\n---\n")
    (tmp_path / "QUESTIONS.md").write_text("### Q5. A question\n\nIts body.\n")
    assert read_decisions(tmp_path)[0]["fields"] == {"decision": "Yes."}
    assert read_questions(tmp_path) == [{"id": "Q5", "title": "A question", "body": "Its body."}]


def test_a_decided_question_is_not_an_open_one(tmp_path):
    (tmp_path / "QUESTIONS.yaml").write_text(yaml.safe_dump({"questions": [
        {"id": "Q1", "short": "Settled", "state": "Decided", "_body": "x"},
        {"id": "Q5", "short": "The floor", "state": "Open", "_body": "* **State:** Open.\n"}]}))
    assert read_questions(tmp_path) == [{"id": "Q5", "title": "The floor", "body": "* **State:** Open."}]
