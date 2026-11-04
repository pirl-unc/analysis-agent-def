"""Tests of tools/build.py: the bank checks (GAM-M03) and the self-contained build (GAM-F04)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402

BANKS = sorted((ROOT / "bank").glob("*/*.yaml"))


def write(tmp_path: Path, bank: dict, name: str = "t.yaml") -> Path:
    p = tmp_path / name
    p.write_text(yaml.safe_dump(bank, sort_keys=False), encoding="utf-8")
    return p


def head(form: str) -> dict:
    return {"form": form, "title": "T", "topic": "t", "intro": "i"}


def ordering(n: int = 3) -> dict:
    steps = []
    for i in range(n):
        steps.append({"id": f"s{i}", "label": f"step {i}", "explanation": "e",
                      "reads": [f"s{i - 1}"] if i else []})
    return {**head("ordering"), "steps": steps}


def categorize() -> dict:
    return {**head("categorize"),
            "groups": [{"id": "a", "label": "A", "description": "d"},
                       {"id": "b", "label": "B", "description": "d"}],
            "items": [{"id": "x", "label": "X", "group": "a", "explanation": "e"},
                      {"id": "y", "label": "Y", "group": "b", "explanation": "e"}]}


def mcq() -> dict:
    return {**head("mcq"), "sections": [{"id": "s", "label": "S"}],
            "questions": [{"id": "q", "section": "s", "prompt": "p", "explanation": "e",
                           "choices": [{"text": "right", "correct": True},
                                       {"text": "wrong", "correct": False}]}]}


def embedded_bank(html: str) -> dict:
    m = re.search(r'<script type="application/json" id="bank">(.*?)</script>', html, re.S)
    assert m, "no embedded bank"
    return json.loads(m.group(1))


# ---- the real banks -----------------------------------------------------------------------

def test_two_banks_per_form():
    forms = sorted(build.load_bank(p)["form"] for p in BANKS)
    assert forms == ["categorize"] * 2 + ["mcq"] * 2 + ["ordering"] * 2


@pytest.mark.parametrize("path", BANKS, ids=lambda p: p.name)
def test_real_bank_passes_checks(path):
    build.load_bank(path)


@pytest.mark.parametrize("path", BANKS, ids=lambda p: p.name)
def test_real_bank_uses_project_vocabulary(path):
    """The project's retired terms (its BRU-G05 to G07) and artifact IDs (BRU-G08) never appear."""
    text = json.dumps(build.load_bank(path), ensure_ascii=False)
    for term in ("UMI counts", "read counts", "differential expression", "lymphocytes",
                 "white blood cells", "immune cells", "the T compartment"):
        assert term.lower() not in text.lower(), term
    assert not re.search(r"\b[AF]\d\d[a-g]?\b", text), "an artifact or figure ID appears"


def test_each_bank_sits_in_a_project_folder():
    """A bank's folder is its project; the general biology is apart from any one analysis."""
    where = {p.stem: p.parent.name for p in BANKS}
    assert where == {"pipeline_order": "brudno", "methods_car_calling": "brudno",
                     "parse_pipeline": "brudno", "parse_barcoding": "brudno",
                     "parse_concepts": "brudno", "tcell_states": "general"}


def test_build_writes_into_the_project_folder_and_names_it(tmp_path, monkeypatch):
    bank = tmp_path / "bank" / "binder" / "t.yaml"
    bank.parent.mkdir(parents=True)
    bank.write_text(yaml.safe_dump(mcq(), sort_keys=False), encoding="utf-8")
    monkeypatch.setattr(build, "GAMES_DIR", tmp_path / "games")
    out = build.build(bank, built="2026-10-08")
    assert out == tmp_path / "games" / "binder" / "t.html"
    meta = re.search(r'<script type="application/json" id="meta">(.*?)</script>',
                     out.read_text(encoding="utf-8"), re.S)
    assert json.loads(meta.group(1))["project"] == "binder"


def test_bank_sizes_match_the_request():
    by_name = {p.stem: build.load_bank(p) for p in BANKS}
    assert len(by_name["pipeline_order"]["steps"]) == 12
    items = by_name["tcell_states"]["items"]
    assert len(items) == 16
    for g in by_name["tcell_states"]["groups"]:
        assert sum(it["group"] == g["id"] for it in items) == 4
    qs = by_name["methods_car_calling"]["questions"]
    assert len(qs) == 20
    assert sorted(q["section"] for q in qs) == ["car"] * 10 + ["methods"] * 10
    # The Parse banks: about ten steps, about twelve items over four groups, about twelve questions.
    assert 9 <= len(by_name["parse_pipeline"]["steps"]) <= 12
    assert len(by_name["parse_barcoding"]["groups"]) == 4
    assert 10 <= len(by_name["parse_barcoding"]["items"]) <= 14
    assert 10 <= len(by_name["parse_concepts"]["questions"]) <= 14


def test_every_question_id_is_unique_across_banks():
    """A feedback file names a question by ID, so no ID may mean two questions (GAM-F08)."""
    seen = {}
    for p in BANKS:
        for qid in build.question_ids(build.load_bank(p)):
            assert qid not in seen, f"{qid} is in both {seen.get(qid)} and {p.name}"
            seen[qid] = p.name


def test_parse_banks_point_to_the_project_chain():
    """Each Parse game says it is general and that the project's chain starts where it ends."""
    for p in BANKS:
        bank = build.load_bank(p)
        if bank["topic"] != "parse":
            continue
        assert "in general" in bank["intro"], p.name
        assert "the all-cells object" in bank["intro"], p.name


# ---- the checks refuse what they should ----------------------------------------------------

def test_unparseable_yaml_is_refused(tmp_path):
    p = tmp_path / "bad.yaml"
    p.write_text("form: mcq\nquestions: [unclosed\n", encoding="utf-8")
    with pytest.raises(build.BankError, match="does not parse"):
        build.load_bank(p)


def test_unknown_form_is_refused(tmp_path):
    with pytest.raises(build.BankError, match="form"):
        build.load_bank(write(tmp_path, {**head("matching")}))


@pytest.mark.parametrize("flags,count", [((True, True), 2), ((False, False), 0)])
def test_mcq_needs_exactly_one_correct(tmp_path, flags, count):
    b = mcq()
    for c, f in zip(b["questions"][0]["choices"], flags):
        c["correct"] = f
    with pytest.raises(build.BankError, match=f"has {count} correct choices"):
        build.load_bank(write(tmp_path, b))


def test_mcq_correct_must_be_boolean(tmp_path):
    b = mcq()
    b["questions"][0]["choices"][0]["correct"] = "yes"
    with pytest.raises(build.BankError, match="true or false"):
        build.load_bank(write(tmp_path, b))


def test_mcq_undeclared_section_is_refused(tmp_path):
    b = mcq()
    b["questions"][0]["section"] = "nowhere"
    with pytest.raises(build.BankError, match="not a declared section"):
        build.load_bank(write(tmp_path, b))


def test_ordering_with_two_valid_orders_is_refused(tmp_path):
    b = ordering(3)
    b["steps"][2]["reads"] = ["s0"]  # s1 and s2 both read only s0, so they could swap
    with pytest.raises(build.BankError, match="more than one valid order"):
        build.load_bank(write(tmp_path, b))


def test_ordering_reading_a_later_step_is_refused(tmp_path):
    b = ordering(3)
    b["steps"][1]["reads"] = ["s0", "s2"]
    with pytest.raises(build.BankError, match="not an earlier step"):
        build.load_bank(write(tmp_path, b))


def test_ordering_duplicate_label_is_refused(tmp_path):
    b = ordering(3)
    b["steps"][2]["label"] = b["steps"][1]["label"]
    with pytest.raises(build.BankError, match="duplicate step label"):
        build.load_bank(write(tmp_path, b))


def test_categorize_item_in_undeclared_group_is_refused(tmp_path):
    b = categorize()
    b["items"][1]["group"] = "c"
    with pytest.raises(build.BankError, match="not a declared group"):
        build.load_bank(write(tmp_path, b))


def test_categorize_empty_group_is_refused(tmp_path):
    b = categorize()
    b["items"][1]["group"] = "a"
    with pytest.raises(build.BankError, match="has no item"):
        build.load_bank(write(tmp_path, b))


def test_missing_explanation_is_refused(tmp_path):
    b = categorize()
    del b["items"][0]["explanation"]
    with pytest.raises(build.BankError, match="explanation"):
        build.load_bank(write(tmp_path, b))


def test_mcq_right_choice_much_longer_is_refused(tmp_path):
    b = mcq()
    b["questions"][0]["choices"][0]["text"] = "a right answer that is far longer than the other"
    b["questions"][0]["choices"][1]["text"] = "a wrong answer that is short"
    with pytest.raises(build.BankError, match="GAM-Q07"):
        build.load_bank(write(tmp_path, b))


def test_mcq_choices_spread_too_far_is_refused(tmp_path):
    b = mcq()
    b["questions"][0]["choices"] = [{"text": "short one", "correct": True},
                                    {"text": "a wrong choice much longer than that", "correct": False},
                                    {"text": "tiny", "correct": False}]
    with pytest.raises(build.BankError, match="close in length"):
        build.load_bank(write(tmp_path, b))


def test_failed_bank_writes_no_game(tmp_path):
    b = mcq()
    b["questions"][0]["choices"][1]["correct"] = True
    with pytest.raises(build.BankError):
        build.build(write(tmp_path, b), out_dir=tmp_path)
    assert not (tmp_path / "t.html").exists()


# ---- the build ------------------------------------------------------------------------------

@pytest.mark.parametrize("make", [ordering, categorize, mcq], ids=["ordering", "categorize", "mcq"])
def test_build_is_self_contained(tmp_path, make):
    out = build.build(write(tmp_path, make()), out_dir=tmp_path)
    html = out.read_text(encoding="utf-8")
    assert "@@" not in html, "a placeholder was left unfilled"
    assert not re.search(r"<(script|link|img|iframe)[^>]*\b(src|href)=", html, re.I)
    assert "http://" not in html and "https://" not in html
    assert "import " not in html and "require(" not in html
    assert "window.GameLogic" in html or "root.GameLogic" in html


@pytest.mark.parametrize("make", [ordering, categorize], ids=["ordering", "categorize"])
def test_dragging_uses_pointer_events_only(tmp_path, make):
    html = build.build(write(tmp_path, make()), out_dir=tmp_path).read_text(encoding="utf-8")
    assert "pointerdown" in html and "pointerup" in html
    for api in ("dragstart", "dragover", "dragend", "ondrop", "dataTransfer", 'draggable="true"'):
        assert api not in html, api


def test_embedded_bank_round_trips(tmp_path):
    b = mcq()
    b["questions"][0]["prompt"] = "Does </script><b>&amp; survive?"
    html = build.build(write(tmp_path, b), out_dir=tmp_path).read_text(encoding="utf-8")
    assert embedded_bank(html) == build.load_bank(tmp_path / "t.yaml")
    assert html.count("</script>") == 5  # bank, meta, logic, feedback, game code: no early close


def test_title_is_escaped(tmp_path):
    b = ordering()
    b["title"] = "A <b> & C"
    html = build.build(write(tmp_path, b), out_dir=tmp_path).read_text(encoding="utf-8")
    assert "<title>A &lt;b&gt; &amp; C</title>" in html


def embedded_meta(html: str) -> dict:
    m = re.search(r'<script type="application/json" id="meta">(.*?)</script>', html, re.S)
    assert m, "no embedded meta"
    return json.loads(m.group(1))


def test_built_games_match_their_banks():
    """games/ holds what the current banks and tools build (GAM-M02: never edited by hand)."""
    for p in BANKS:
        out = ROOT / "games" / p.parent.name / f"{p.stem}.html"
        assert out.exists(), f"{out.name} not built; run python3 tools/build.py"
        html = out.read_text(encoding="utf-8")
        built = embedded_meta(html)["built"]
        assert html == build.render(build.load_bank(p), build.game_meta(p, built)), out.name


def test_meta_names_game_bank_and_build_date(tmp_path):
    """GAM-F08: every feedback file names the game, its project, its bank file and the build date."""
    for p in BANKS:
        meta = embedded_meta((ROOT / "games" / p.parent.name / f"{p.stem}.html").read_text(encoding="utf-8"))
        assert meta["game"] == p.stem
        assert meta["project"] == p.parent.name
        assert meta["bank"] == f"bank/{p.parent.name}/{p.name}"
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", meta["built"])
    out = build.build(write(tmp_path, mcq()), out_dir=tmp_path, built="2026-01-02")
    assert embedded_meta(out.read_text(encoding="utf-8"))["built"] == "2026-01-02"


@pytest.mark.parametrize("make", [ordering, categorize, mcq], ids=["ordering", "categorize", "mcq"])
def test_every_game_carries_the_feedback_control(tmp_path, make):
    html = build.build(write(tmp_path, make()), out_dir=tmp_path).read_text(encoding="utf-8")
    assert "window.Feedback.init(" in html and "FB.control(" in html and "FB.panel(" in html
    assert 'id="fb-panel"' in html
    for reason in ("wrong answer", "ambiguous wording", "too easy", "too hard", "awkward interaction"):
        assert reason in html, reason
    assert "Save feedback file" in html and "Copy feedback" in html
    assert "feedback/incoming/" in html
    # The page never sends feedback anywhere.
    for api in ("fetch(", "XMLHttpRequest", "sendBeacon", "WebSocket", "EventSource"):
        assert api not in html, api


def test_main_check_reports_failure(tmp_path, capsys):
    b = categorize()
    b["items"][0]["group"] = "zzz"
    assert build.main(["--check", str(write(tmp_path, b))]) == 1
    assert "FAILED" in capsys.readouterr().err
