#!/usr/bin/env python3
"""What in a project's audits needs a person: one PDF, worst first.

The audit view answers "what is the status of everything" in a table the width of a
terminal. What a reader wants before they sit down with a project is shorter: what has
failed, what warning nobody has acted on, what has not been audited at all, and what is
stale and why, each named in words with what it is asking of them.

    python3 /agent_lib/tools/review_list.py [--out FILE.pdf] [--svg-only]

It reads the project this session is bound to. Where that project's workspace is, and
so which folder each audit's results are in, is resolved by the contract's own
tools/paths.py, and the audit view that reads them is the one this session binds at
/contract, so the statuses are the ones this project's agents see.

The PDF is drawn as one sheet, as tall as the content, and converted with cairosvg,
because this image has no way to join two PDF pages. Nothing here
judges an audit: every line is read from the audit view, `claims.yaml`, the manifests and
`dispositions.yaml`, and a claim's own words are quoted rather than summarized.
"""
import argparse
import html
import pathlib
import subprocess
import sys
import tempfile
import time
import zoneinfo

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import manager_paths as mp  # noqa: E402

ORDER = ["FAIL", "WARN", "NOT_RUN", "STALE", "ACCEPTED"]
WHAT = {
    "FAIL": ("Failed an audit", "An audit found this wrong. Nothing that rests on it can be "
             "shown until it is fixed or withdrawn."),
    "WARN": ("A warning nobody has accepted or acted on", "An audit raised it and the "
             "project has neither answered it nor recorded a decision to accept it. This is "
             "the list that wants you."),
    "NOT_RUN": ("Not audited", "An audit of this has not run, so nothing is known either "
                "way."),
    "STALE": ("Audited before the analysis changed", "Nothing was found wrong; the audits "
              "ran before the subject was last edited and have to run again. A rerun, not a "
              "decision."),
    "ACCEPTED": ("A warning the project accepted", "Recorded with who accepted it and why, "
                 "for you to revisit rather than to answer."),
}


def lock_contract(root, contract=mp.CONTRACT):
    """The audit view this project is read by, and the contract version it is.

    The contract a project's lock pins is what this session binds at /contract, so the
    tool is taken from there rather than searched for among the released versions: a
    manager reads its project by the same contract its agents do."""
    tool = pathlib.Path(contract) / "tools" / "audit_view.py"
    if not tool.is_file():
        raise SystemExit(f"{tool} is missing, so the audit view cannot be read")
    return tool, mp.contract_version(root) or "the contract this session binds"


def audit_view(project, root, contract=mp.CONTRACT):
    tool, version = lock_contract(root, contract)
    out = subprocess.run([sys.executable, str(tool), str(project), "--yaml"],
                         capture_output=True, text=True, timeout=600)
    if out.returncode != 0:
        raise SystemExit(f"the audit view failed: {(out.stderr or '')[:400]}")
    return yaml.safe_load(out.stdout) or {}, version


def claim_words(project):
    f = project / "claims" / "claims.yaml"
    doc = yaml.safe_load(f.read_text()) if f.is_file() else {}
    out = {}
    for c in (doc.get("claims") or []):
        out[c.get("claim_id")] = (c.get("short_name") or "").strip() or (c.get("statement") or "").strip()
    return out


def subject_names(project):
    out = {}
    for kind in ("artifacts", "figures"):
        for m in sorted((project / kind).glob("*/manifest.yaml")):
            d = yaml.safe_load(m.read_text()) or {}
            sid = d.get("artifact_id") or d.get("figure_id")
            if sid:
                out[sid] = (d.get("name") or "").strip()
    return out


def dispositions(project):
    f = project / "dispositions.yaml"
    doc = yaml.safe_load(f.read_text()) if f.is_file() else {}
    rows = doc.get("dispositions") or doc.get("entries") or (doc if isinstance(doc, list) else [])
    out = {}
    for d in rows or []:
        out.setdefault(d.get("subject"), []).append(d)
    return out


def rows_by_status(view, claims, names, disp):
    """[(status, [(what it is, which audits, the note beside it)])], worst first."""
    out = []
    for status in ORDER:
        rows = []
        for c in view.get("claims") or []:
            hit = sorted(a for a, s in (c.get("audits") or {}).items() if s == status)
            if not hit:
                continue
            words = claims.get(c["claim_id"]) or c["claim_id"]
            note = ""
            if status == "NOT_RUN" and c.get("unchecked"):
                note = f"{c['unchecked']} of {c.get('checks')} checks on its evidence could not be run"
            rows.append((f"the result “{words}”", ", ".join(hit), note))
        for s in view.get("subjects") or []:
            hit = sorted(a for a, st in (s.get("audits") or {}).items() if st == status)
            if not hit:
                continue
            sid = s["subject"]
            words = names.get(sid) or sid
            note = ""
            if status == "ACCEPTED":
                for d in disp.get(sid) or []:
                    who, when = d.get("decided_by") or "?", str(d.get("decided_at") or "")
                    note = f"accepted by {who} on {when}: {(d.get('reason') or '').strip()}"
                    break
            rows.append((f"the analysis step “{words}”", ", ".join(hit), note))
        if rows:
            out.append((status, rows))
    return out


# The page: 8.5 inches wide at 96 pixels to the inch, and as tall as the content needs.
# This image carries cairosvg and no way to join two PDFs, so one sheet it is; a viewer
# scrolls it, and nothing is lost but the page breaks.
W, M = 816, 48
COLS = (0.44, 0.22, 0.34)
ESC = {"&": "&amp;", "<": "&lt;", ">": "&gt;"}


def esc(s):
    return "".join(ESC.get(c, c) for c in str(s))


def wrap(s, width_px, size):
    """`s` broken into lines that fit `width_px` at `size`, by Helvetica's average width."""
    import textwrap
    chars = max(8, int(width_px / (size * 0.52)))
    return textwrap.wrap(str(s), chars) or [""]


def page(project, root, view, version, sections):
    now = __import__("datetime").datetime.now(zoneinfo.ZoneInfo("America/New_York"))
    when = now.strftime("%Y-%m-%d %-I:%M %p").replace("AM", "am").replace("PM", "pm")
    worst = {}
    for c in view.get("claims") or []:
        worst[c.get("overall")] = worst.get(c.get("overall"), 0) + 1
    summary = ", ".join(f"{v} {k.lower().replace('_', ' ')}" for k, v in sorted(worst.items()))
    body, y = [], M + 8

    def line(text, size, colour="#111111", weight="normal", dy=None, x=M):
        nonlocal y
        y += dy if dy is not None else size * 1.45
        body.append(f'<text x="{x}" y="{y:.0f}" font-family="Helvetica" font-size="{size}" '
                    f'fill="{colour}" font-weight="{weight}">{esc(text)}</text>')

    line(f"{root.name}: what needs a person", 17, weight="bold", dy=17)
    line(f"{len(view.get('claims') or [])} stated results, {summary}.", 10.5, "#555555")
    line(f"Read with the contract the project pins, {version}, at {when} Eastern.",
         10.5, "#555555")
    for status, rows in sections:
        title, why = WHAT[status]
        y += 10
        line(f"{title} ({len(rows)})", 13, weight="bold")
        for part in wrap(why, W - 2 * M, 10):
            line(part, 10, "#444444")
        y += 4
        for what, audits, note in rows:
            body.append(f'<line x1="{M}" y1="{y + 5:.0f}" x2="{W - M}" y2="{y + 5:.0f}" '
                        f'stroke="#dddddd" stroke-width="0.7"/>')
            top, cells = y, []
            for i, (text, size, colour) in enumerate(((what, 10.5, "#111111"),
                                                      (audits, 10, "#444444"),
                                                      (note, 9.5, "#555555"))):
                wpx = (W - 2 * M) * COLS[i] - 10
                x = M + sum(COLS[:i]) * (W - 2 * M)
                cells.append((wrap(text, wpx, size), size, colour, x))
            tallest = max(len(c[0]) for c in cells)
            for lines_, size, colour, x in cells:
                y = top + 8
                for part in lines_:
                    line(part, size, colour, x=x)
            y = top + 8 + tallest * 10.5 * 1.35
    height = int(y + M)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" '
            f'viewBox="0 0 {W} {height}">'
            f'<rect width="{W}" height="{height}" fill="#ffffff"/>'
            + "".join(body) + "</svg>")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", default=str(mp.PROJECT),
                    help="the project this session is bound to")
    ap.add_argument("--contract", default=str(mp.CONTRACT),
                    help="the contract this project's lock pins, as this session binds it")
    ap.add_argument("--out", default="")
    ap.add_argument("--svg-only", action="store_true")
    a = ap.parse_args()
    where = mp.where(pathlib.Path(a.project).resolve(), a.contract)
    project, root = where["workspace"], where["project"]
    if not (project / "claims").is_dir():
        raise SystemExit(f"{project} is not a project workspace: it has no claims/")
    view, version = audit_view(project, root, a.contract)
    sections = rows_by_status(view, claim_words(project), subject_names(project),
                              dispositions(project))
    doc = page(project, root, view, version, sections)
    out = pathlib.Path(a.out or (root.name + "_review.pdf")).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    if a.svg_only:
        out = out.with_suffix(".svg")
        out.write_text(doc)
        print(out)
        return
    import cairosvg
    cairosvg.svg2pdf(bytestring=doc.encode("utf-8"), write_to=str(out))
    print(out)


if __name__ == "__main__":
    main()
