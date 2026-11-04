#!/usr/bin/env python3
"""Merge every feedback file in a folder and print one table (GAM-M08). Reads only.

    python3 tools/feedback.py                     # feedback/incoming/
    python3 tools/feedback.py feedback/done/      # any other folder

For each game: one line for how it played overall, then each flagged question ID with how
many files flagged it and with which reasons, and its comments underneath. An ID the game's
current bank no longer holds is marked, never matched to another question by guessing. A
file that does not parse, or lacks the fields every feedback file carries, is named and left
out. Nothing is written, moved or changed.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

ROOT = build.ROOT
INCOMING = ROOT / "feedback" / "incoming"


def read_file(path: Path) -> dict:
    """One feedback file, checked for the shape the games write; raises ValueError if not."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ValueError(f"does not parse: {e}") from e
    if not isinstance(data, dict):
        raise ValueError("the top level is not an object")
    for key in ("game", "bank", "built"):
        if not isinstance(data.get(key), str) or not data[key]:
            raise ValueError(f"'{key}' is missing")
    if not isinstance(data.get("project", ""), str):
        raise ValueError("'project' is not text")
    if not isinstance(data.get("questions", []), list):
        raise ValueError("'questions' is not a list")
    overall = data.get("overall") or {}
    if not isinstance(overall, dict):
        raise ValueError("'overall' is not an object")
    return data


def bank_ids(bank_rel: str) -> list[str] | None:
    """The IDs the named bank holds now, or None when the bank cannot be read."""
    path = (ROOT / bank_rel).resolve()
    try:
        path.relative_to(ROOT)
        return build.question_ids(build.load_bank(path))
    except (ValueError, OSError, KeyError, build.BankError):
        return None


def merge(folder: Path) -> dict:
    """Everything in the folder's *.json files, grouped by game as <project>/<game>, since a game's
    name is unique only within its project."""
    games: dict = defaultdict(lambda: {
        "files": 0, "banks": set(), "built": set(), "lengths": Counter(), "overall": [],
        "flags": defaultdict(lambda: {"files": 0, "reasons": Counter(), "comments": []})})
    bad = []
    for path in sorted(folder.glob("*.json")):
        try:
            data = read_file(path)
        except ValueError as e:
            bad.append((path.name, str(e)))
            continue
        name = f"{data['project']}/{data['game']}" if data.get("project") else data["game"]
        g = games[name]
        g["files"] += 1
        g["banks"].add(data["bank"])
        g["built"].add(data["built"])
        overall = data.get("overall") or {}
        if overall.get("length"):
            g["lengths"][str(overall["length"])] += 1
        if str(overall.get("comment") or "").strip():
            g["overall"].append(str(overall["comment"]).strip())
        for q in data.get("questions", []):
            if not isinstance(q, dict) or not isinstance(q.get("id"), str):
                bad.append((path.name, f"a question entry has no id: {q!r}"))
                continue
            reasons = [r for r in q.get("reasons", []) if isinstance(r, str)]
            comment = str(q.get("comment") or "").strip()
            if not reasons and not comment:
                continue
            f = g["flags"][q["id"]]
            f["files"] += 1
            f["reasons"].update(reasons)
            if comment:
                f["comments"].append(comment)
    return {"games": games, "bad": bad}


def table(merged: dict) -> str:
    out = []
    games = merged["games"]
    if not games and not merged["bad"]:
        return "no feedback files\n"
    for name in sorted(games):
        g = games[name]
        lengths = ", ".join(f"{k} {v}" for k, v in sorted(g["lengths"].items())) or "not given"
        out.append(f"{name}  ({g['files']} file{'s' if g['files'] != 1 else ''}; "
                   f"bank {', '.join(sorted(g['banks']))}; built {', '.join(sorted(g['built']))})")
        out.append(f"  overall: length {lengths}"
                   + "".join(f'\n    - "{c}"' for c in g["overall"]))
        known = None
        for b in sorted(g["banks"]):
            ids = bank_ids(b)
            if ids is not None:
                known = (known or set()) | set(ids)
        if not g["flags"]:
            out.append("  no question flagged")
        else:
            out.append(f"  {'question':<24}{'flags':>5}  reasons")
            for qid in sorted(g["flags"], key=lambda q: (-g["flags"][q]["files"], q)):
                f = g["flags"][qid]
                reasons = ", ".join(f"{r} {n}" for r, n in sorted(f["reasons"].items())) or "comment only"
                note = ""
                if known is None:
                    note = "  [bank not readable: ID not checked]"
                elif qid not in known:
                    note = "  [no longer in the bank: ignored]"
                out.append(f"  {qid:<24}{f['files']:>5}  {reasons}{note}")
                out.extend(f'      - "{c}"' for c in f["comments"])
        out.append("")
    for name, why in merged["bad"]:
        out.append(f"SKIPPED {name}: {why}")
    return "\n".join(out).rstrip("\n") + "\n"


def main(argv: list[str]) -> int:
    folder = Path(argv[0]) if argv else INCOMING
    if not folder.is_dir():
        print(f"{folder} is not a folder", file=sys.stderr)
        return 1
    merged = merge(folder)
    sys.stdout.write(table(merged))
    return 1 if merged["bad"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
