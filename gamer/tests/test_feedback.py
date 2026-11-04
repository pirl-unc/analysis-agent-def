"""Tests of tools/feedback.py: it merges a folder of feedback files into one table, reads only."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import feedback  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures" / "feedback"


def run(folder: Path, capsys) -> tuple[int, str]:
    code = feedback.main([str(folder)])
    return code, capsys.readouterr().out


def test_merge_counts_files_and_reasons_per_question():
    g = feedback.merge(FIXTURES)["games"]
    s07 = g["brudno/pipeline_order"]["flags"]["s07"]
    assert s07["files"] == 2
    assert s07["reasons"] == {"wrong answer": 2, "too easy": 1}
    assert s07["comments"] == ["doublet removal comes before this"]
    assert g["brudno/pipeline_order"]["flags"]["s21"]["comments"] == ["say which sets"]
    assert g["brudno/pipeline_order"]["lengths"] == {"about right": 1, "too long": 1}


def test_table_has_one_overall_line_per_game_and_comments_underneath(capsys):
    code, out = run(FIXTURES, capsys)
    assert code == 0
    assert sum(line.startswith("  overall:") for line in out.splitlines()) == 2
    assert "brudno/pipeline_order  (2 files" in out
    assert '- "doublet removal comes before this"' in out
    assert '- "dragging felt good on the trackpad"' in out


def test_question_no_longer_in_the_bank_is_marked_not_guessed(capsys):
    _, out = run(FIXTURES, capsys)
    line = next(line for line in out.splitlines() if line.strip().startswith("Q99"))
    assert "no longer in the bank" in line
    s07 = next(line for line in out.splitlines() if line.strip().startswith("s07"))
    assert "no longer" not in s07


def test_empty_questions_list_gives_an_overall_line_only(capsys):
    _, out = run(FIXTURES, capsys)
    block = out.split("general/tcell_states  (")[1]
    assert "length too short 1" in block
    assert "no question flagged" in block


def test_unreadable_file_is_named_and_skipped(tmp_path, capsys):
    for f in FIXTURES.glob("*.json"):
        shutil.copy(f, tmp_path)
    (tmp_path / "broken.json").write_text("{not json", encoding="utf-8")
    (tmp_path / "nogame.json").write_text(json.dumps({"bank": "b", "built": "d"}), encoding="utf-8")
    code, out = run(tmp_path, capsys)
    assert code == 1
    assert "SKIPPED broken.json: does not parse" in out
    assert "SKIPPED nogame.json: 'game' is missing" in out
    assert "brudno/pipeline_order  (2 files" in out


def test_empty_folder(tmp_path, capsys):
    assert run(tmp_path, capsys) == (0, "no feedback files\n")


def test_reads_only(tmp_path, capsys):
    for f in FIXTURES.glob("*.json"):
        shutil.copy(f, tmp_path)
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    run(tmp_path, capsys)
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == before
