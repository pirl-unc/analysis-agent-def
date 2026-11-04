#!/usr/bin/env python3
"""Check question banks and build each into one self-contained HTML game.

    python3 tools/build.py                         # every bank/<project>/*.yaml -> games/<project>/<name>.html
    python3 tools/build.py --check                 # check every bank, build nothing
    python3 tools/build.py bank/brudno/x.yaml ...  # only these banks

A bank's folder is its project: `brudno`, `binder` or `hess` for a drill of that analysis's own
steps, `general` for biology and method that hold for any project. The game is written to the
folder of the same name under games/, so two projects can each have a game of one name.

A bank names its form (ordering, categorize, mcq). The build refuses a bank that fails a check
(GAM-M03) and writes nothing for it. The game inlines the form's shell from tools/, the one
stylesheet, the game logic, the drag helper and the bank as JSON, so it opens from the
filesystem with no server, no network and no package (GAM-F04). It also inlines the feedback
control and the game's name, bank file and build date, which every feedback file repeats so a
flag can be matched to the question it was about (GAM-F06 to GAM-F08).
"""
from __future__ import annotations

import datetime
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
BANK_DIR = ROOT / "bank"
GAMES_DIR = ROOT / "games"

SHELLS = {
    "ordering": "shell_ordering.html",
    "categorize": "shell_categorize.html",
    "mcq": "shell_mcq.html",
}
COMMON_KEYS = ("form", "title", "topic", "intro")

# GAM-Q07: a multiple-choice question's choices are close in length, so the longest is not
# the answer. The right choice may be at most this much longer than the longest wrong one,
# and no choice more than MAX_SPREAD times the length of the shortest.
MAX_RIGHT_OVER_WRONG = 1.15
MAX_SPREAD = 1.6


class BankError(ValueError):
    """A bank that must not be built, with every reason found."""


def _need_text(obj, key, where, errors):
    v = obj.get(key) if isinstance(obj, dict) else None
    if not isinstance(v, str) or not v.strip():
        errors.append(f"{where}: '{key}' must be non-empty text")
        return None
    return v


def _unique(values, what, errors):
    seen = set()
    for v in values:
        if v in seen:
            errors.append(f"duplicate {what}: {v!r}")
        seen.add(v)


def check_ordering(bank, errors):
    """One valid order: every step reads the step before it, so the chain admits no other."""
    steps = bank.get("steps")
    if not isinstance(steps, list) or len(steps) < 2:
        errors.append("an ordering needs a list of at least two 'steps'")
        return
    ids = []
    for i, s in enumerate(steps):
        where = f"step {i + 1}"
        sid = _need_text(s, "id", where, errors)
        _need_text(s, "label", where, errors)
        _need_text(s, "explanation", where, errors)
        reads = s.get("reads", []) if isinstance(s, dict) else []
        if not isinstance(reads, list):
            errors.append(f"{where}: 'reads' must be a list of step ids")
            reads = []
        for r in reads:
            if r not in ids:
                errors.append(f"{where} ({sid}): reads {r!r}, which is not an earlier step")
        if i > 0 and ids and ids[-1] not in reads:
            errors.append(
                f"{where} ({sid}): does not read the step before it ({ids[-1]}), so the two "
                "could swap and the drill would have more than one valid order")
        ids.append(sid)
    _unique(ids, "step id", errors)
    _unique([s.get("label") for s in steps if isinstance(s, dict)], "step label", errors)


def check_categorize(bank, errors):
    groups = bank.get("groups")
    items = bank.get("items")
    if not isinstance(groups, list) or len(groups) < 2:
        errors.append("a drag-to-category bank needs a list of at least two 'groups'")
        groups = []
    if not isinstance(items, list) or not items:
        errors.append("a drag-to-category bank needs a list of 'items'")
        items = []
    gids = []
    for i, g in enumerate(groups):
        gids.append(_need_text(g, "id", f"group {i + 1}", errors))
        _need_text(g, "label", f"group {i + 1}", errors)
        _need_text(g, "description", f"group {i + 1}", errors)
    _unique(gids, "group id", errors)
    used = set()
    for i, it in enumerate(items):
        where = f"item {i + 1}"
        _need_text(it, "id", where, errors)
        _need_text(it, "label", where, errors)
        _need_text(it, "explanation", where, errors)
        g = it.get("group") if isinstance(it, dict) else None
        if g not in gids:
            errors.append(f"{where} ({it.get('id') if isinstance(it, dict) else it}): group {g!r} is not a declared group")
        used.add(g)
    _unique([it.get("id") for it in items if isinstance(it, dict)], "item id", errors)
    _unique([it.get("label") for it in items if isinstance(it, dict)], "item label", errors)
    for g in gids:
        if g not in used:
            errors.append(f"group {g!r} has no item")


def check_mcq(bank, errors):
    sections = bank.get("sections", [])
    if not isinstance(sections, list):
        errors.append("'sections' must be a list")
        sections = []
    sids = []
    for i, s in enumerate(sections):
        sids.append(_need_text(s, "id", f"section {i + 1}", errors))
        _need_text(s, "label", f"section {i + 1}", errors)
    _unique(sids, "section id", errors)
    questions = bank.get("questions")
    if not isinstance(questions, list) or not questions:
        errors.append("a multiple-choice bank needs a list of 'questions'")
        return
    for i, q in enumerate(questions):
        where = f"question {i + 1}"
        qid = _need_text(q, "id", where, errors)
        where = f"{where} ({qid})"
        _need_text(q, "prompt", where, errors)
        _need_text(q, "explanation", where, errors)
        if sids and q.get("section") not in sids:
            errors.append(f"{where}: section {q.get('section')!r} is not a declared section")
        choices = q.get("choices")
        if not isinstance(choices, list) or len(choices) < 2:
            errors.append(f"{where}: needs at least two choices")
            continue
        n_right = 0
        for j, c in enumerate(choices):
            _need_text(c, "text", f"{where} choice {j + 1}", errors)
            flag = c.get("correct", False) if isinstance(c, dict) else None
            if not isinstance(flag, bool):
                errors.append(f"{where} choice {j + 1}: 'correct' must be true or false")
            elif flag:
                n_right += 1
        if n_right != 1:
            errors.append(f"{where}: has {n_right} correct choices; exactly one is required")
        else:
            _check_lengths(choices, where, errors)
        _unique([c.get("text") for c in choices if isinstance(c, dict)], f"choice in {where}", errors)
    _unique([q.get("id") for q in questions if isinstance(q, dict)], "question id", errors)


def _check_lengths(choices, where, errors):
    texts = [(c.get("text"), c.get("correct") is True) for c in choices if isinstance(c, dict)]
    if any(not isinstance(t, str) or not t.strip() for t, _ in texts):
        return
    lengths = [len(t) for t, _ in texts]
    right = max(n for (_, ok), n in zip(texts, lengths) if ok)
    wrong = max(n for (_, ok), n in zip(texts, lengths) if not ok)
    if right > MAX_RIGHT_OVER_WRONG * wrong:
        errors.append(f"{where}: the right choice ({right} characters) is much longer than the "
                      f"longest wrong one ({wrong}), so length gives it away (GAM-Q07)")
    if max(lengths) > MAX_SPREAD * min(lengths):
        errors.append(f"{where}: choices run from {min(lengths)} to {max(lengths)} characters; "
                      "keep them close in length (GAM-Q07)")


def question_ids(bank: dict) -> list[str]:
    """The IDs a feedback file may name for this bank: steps, items or questions, in bank order."""
    key = {"ordering": "steps", "categorize": "items", "mcq": "questions"}[bank["form"]]
    return [q["id"] for q in bank[key]]


CHECKS = {"ordering": check_ordering, "categorize": check_categorize, "mcq": check_mcq}


def load_bank(path: Path) -> dict:
    """Parse and check one bank; raise BankError naming every problem found."""
    try:
        bank = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise BankError(f"{path.name}: does not parse: {e}") from e
    if not isinstance(bank, dict):
        raise BankError(f"{path.name}: the top level must be a mapping")
    errors: list[str] = []
    for k in COMMON_KEYS:
        _need_text(bank, k, "bank", errors)
    form = bank.get("form")
    if form not in CHECKS:
        errors.append(f"bank: form {form!r} is not one of {sorted(CHECKS)}")
    else:
        CHECKS[form](bank, errors)
    if errors:
        raise BankError(f"{path.name}:\n  " + "\n  ".join(errors))
    return bank


def bank_json(bank: dict) -> str:
    """The bank as JSON that is safe inside a <script> element."""
    text = json.dumps(bank, ensure_ascii=False, separators=(",", ":"))
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def game_meta(path: Path, built: str | None = None) -> dict:
    """What a feedback file names: the game, its project, its bank file and its build date."""
    try:
        bank_rel = path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        bank_rel = path.name
    return {"game": path.stem, "project": path.parent.name, "bank": bank_rel,
            "built": built or datetime.date.today().isoformat()}


def render(bank: dict, meta: dict) -> str:
    shell = (TOOLS / SHELLS[bank["form"]]).read_text(encoding="utf-8")
    title = (bank["title"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
    parts = {
        "@@STYLE@@": (TOOLS / "style.css").read_text(encoding="utf-8"),
        "@@LOGIC@@": (TOOLS / "game_logic.js").read_text(encoding="utf-8"),
        "@@DRAG@@": (TOOLS / "drag.js").read_text(encoding="utf-8"),
        "@@FEEDBACK@@": (TOOLS / "feedback.js").read_text(encoding="utf-8"),
        "@@BANK@@": bank_json(bank),
        "@@META@@": bank_json(meta),
        "@@TITLE@@": title,
    }
    # One pass, so a placeholder-like string inside inlined text is never substituted again.
    pattern = re.compile("|".join(re.escape(k) for k in parts))
    html = pattern.sub(lambda m: parts[m.group(0)], shell)
    return html


def build(path: Path, out_dir: Path | None = None, built: str | None = None) -> Path:
    """Build one bank into out_dir, by default games/<project>/ for the bank's folder."""
    bank = load_bank(path)
    if out_dir is None:
        out_dir = GAMES_DIR / path.parent.name
        out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{path.stem}.html"
    out.write_text(render(bank, game_meta(path, built)), encoding="utf-8")
    return out


def main(argv: list[str]) -> int:
    check_only = "--check" in argv
    paths = [Path(a) for a in argv if a != "--check"] or sorted(BANK_DIR.glob("*/*.yaml"))
    if not paths:
        print("no bank files found", file=sys.stderr)
        return 1
    failed = 0
    for p in paths:
        try:
            if check_only:
                load_bank(p)
                print(f"ok     {p}")
            else:
                print(f"built  {build(p).relative_to(ROOT)}  from {p}")
        except BankError as e:
            failed += 1
            print(f"FAILED {e}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
