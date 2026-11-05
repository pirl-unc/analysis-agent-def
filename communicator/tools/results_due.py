#!/usr/bin/env python3
"""The audit results of one project whose written-up text is missing or older.

    results_due.py                                  # one line per result due
    results_due.py --root DIR --written DIR
    results_due.py --all                            # every result, due or not

One communicator belongs to one project, so one pass covers one project: the results
are under `/project`, every one in the folder of the agent that audited it, and the
text is under this agent's own `output/`.

A pass writes its text to `<written>/<audit_type>/<subject_id>.yaml`, which records the
project, the `audit_id` and the `evaluated_at` it was written from. A result is due when
there is no such file, when its own `evaluated_at` differs from the one recorded there,
or when the file carries no passage for the reader who is shown no identifiers
(`for_readers`), which every written file holds: a file written before that passage was
asked for is due again, so the next pass fills it rather than leaving it missing for
ever. A result under a hidden folder or a `scratch/` folder is a copy of an audit tree
rather than the project's own, so it is passed over.

No pass keeps a timestamp of its own. A run that stops halfway leaves the results it
reached not due and the rest due, so the next run continues rather than starting again,
and a result audited a second time becomes due again by itself.
"""
import argparse
import pathlib
import sys

import yaml

PROJECT = pathlib.Path("/project")
WRITTEN = PROJECT / "communicator" / "output"


def load(path: pathlib.Path):
    try:
        return yaml.safe_load(path.read_text(errors="replace")) or {}
    except (yaml.YAMLError, OSError):
        return None


def written_for(written_root: pathlib.Path, result: dict) -> pathlib.Path:
    """Where the text for one result lives: its audit type and its subject.

    The project leads no part of the path because the folder is one project's. A subject
    id repeats across projects, and each project's text is in that project.
    """
    subjects = result.get("subjects") or []
    subject = str((subjects[0] or {}).get("id", "UNKNOWN")) if subjects else "UNKNOWN"
    return (written_root / str(result.get("audit_type", "unknown"))
            / f"{subject}.yaml")


def hidden(root: pathlib.Path, path: pathlib.Path) -> bool:
    """Whether the result sits where a copy sits, under a hidden or a `scratch/` folder.

    A project keeps superseded trees under `.trash/`, an agent keeps temporary copies under
    `scratch/` (`GEN-T01`), and a copy of an audit tree holds results with the same subject
    ids as the live one, so a pass that wrote them up would report them due for ever
    against text written from the live result.
    """
    try:
        parts = path.resolve().relative_to(pathlib.Path(root).resolve()).parts
    except ValueError:
        parts = path.parts
    return any(part.startswith(".") or part == "scratch" for part in parts[:-1])


def rows(roots, written_root: pathlib.Path, every: bool = False):
    """One row per result under the roots, with whether its text is due."""
    out = []
    for root in roots:
        for path in sorted(pathlib.Path(root).rglob("audit.yaml")):
            if hidden(root, path):
                continue
            result = load(path)
            if not isinstance(result, dict) or not result.get("evaluated_at"):
                out.append({"result": path, "due": True, "why": "unreadable or undated"})
                continue
            target = written_for(written_root, result)
            text = load(target) if target.is_file() else None
            if text is None:
                out.append({"result": path, "written": target,
                            "due": True, "why": "no text written yet"})
                continue
            was = str((text.get("source") or {}).get("evaluated_at", ""))
            now = str(result["evaluated_at"])
            if was != now:
                out.append({"result": path, "written": target, "due": True,
                            "why": f"written from {was or 'an unrecorded result'}, now {now}"})
            elif not str(text.get("for_readers") or "").strip():
                out.append({"result": path, "written": target, "due": True,
                            "why": "no passage for the reader who is shown no identifiers"})
            elif every:
                out.append({"result": path, "written": target, "due": False,
                            "why": f"written from this result, {now}"})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", action="append", type=pathlib.Path,
                    help=f"a folder to search for audit results, {PROJECT} by default; "
                         f"repeat for several")
    ap.add_argument("--written", type=pathlib.Path, default=WRITTEN,
                    help=f"where this agent's written-up text lives, {WRITTEN} by default")
    ap.add_argument("--all", action="store_true", dest="every",
                    help="list every result, with whether it is due")
    a = ap.parse_args(argv)
    roots = a.root or [PROJECT]
    missing = [str(r) for r in roots if not r.is_dir()]
    if missing:
        sys.stderr.write(f"results_due: no such folder: {', '.join(missing)}\n")
        return 64
    rs = rows(roots, a.written, a.every)
    due = [r for r in rs if r["due"]]
    for r in rs:
        print(f"{'due ' if r['due'] else 'done'}  {r['result']}: {r['why']}")
    print(f"\n{len(due)} result(s) due of {len(rs)} seen")
    return 0


if __name__ == "__main__":
    sys.exit(main())
