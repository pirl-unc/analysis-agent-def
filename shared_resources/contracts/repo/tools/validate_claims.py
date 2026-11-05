#!/usr/bin/env python3
"""Validate a project's workspace/claims/claims.yaml.

Checks the schema (schemas/claims.schema.yaml), that every claim_id is unique,
that every evidence ID names an existing artifact or figure directory
(workspace/artifacts/<ID>_* or workspace/figures/<ID>_*), that every depends_on
and superseded_by names a claim in the file, that an inferential claim
declares a statistic, that a main inferential claim declares the alternative
specifications it was checked against (statistic.robustness), and that every deck
under workspace/presentations/<deck>/deck.yaml (the presenter's output/<deck>/ in a
project with one folder per agent) declares an audience and names
only claims that are stated in the file and figures that exist
(presentation_provenance.md, "Decks and audiences"). It then runs the
quoted-number check: every number in a deck's slide text is one its cited claims
or their evidence hold. Exit status 1 on any problem; 0 when the file is absent
(claims are declared when the analysis makes them).

Usage: validate_claims.py <project or workspace> [--schema <claims.schema.yaml>]

The argument is the project root (the directory holding meta_data/, with the lock, beside
workspace/) or the workspace itself: the analysis agent's container binds only
the workspace, at /workspace, so it runs `validate_claims.py /workspace`; an
auditor runs `validate_claims.py /project`. Either is resolved through
tools/paths.py, so a project with one folder per agent reads its claims from
analysis/output/ and its decks from presenter/output/.
"""
import argparse
import functools
import json
import re
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paths  # noqa: E402


CLAIM_REF = re.compile(r"\bC\d{3,}\b")

# A number as a reader meets it in a sentence: thousands separators, a decimal part,
# an exponent. The lookbehind keeps an ID out (the 14 of A14c, the 001 of C001) and
# keeps the tail of a decimal from matching again as a number of its own.
NUMBER = re.compile(r"(?<![\w.])-?\d[\d,]*(?:\.\d+)?(?:[eE][+-]?\d+)?")
# The files under a subject that hold its values: its characterization tables, the
# manifest that declares them, and the README that reads them.
TABLE_SUFFIXES = (".md", ".yaml", ".yml", ".tsv", ".csv", ".json", ".txt")


# A DOI, a PMID and a URL carry digits that no reader reads as a quantity. They are
# removed before numbers are read, after the DOI 10.1002/adhm.202000275 in a deck's
# sources line was taken for a quoted number and raised the only false alarm the check
# has produced (D-127).
IDENTIFIER = re.compile(
    r"""(?ix)
    \b10\.\d{4,9}/\S+            # a DOI, bare or after "doi"
  | \bhttps?://\S+                # a URL
  | \bPMID[:\s]*\d+               # a PubMed id
  | \bPMCID?[:\s]*PMC\d+          # a PMC id
    """)


def without_identifiers(text):
    """`text` with every DOI, URL and literature id removed, so their digits are not
    read as quantities."""
    return IDENTIFIER.sub(" ", text or "")


def numbers(text):
    """Every number in `text`, each without its thousands separators or sign, so that
    a slide's `1,469` and a table's `1469` are the same number and `90.0` is not
    `89.96`: the deck states the table's value, not a rounding of it."""
    return {m.group(0).replace(",", "").lstrip("-")
            for m in NUMBER.finditer(without_identifiers(text))}


def claim_prose(claim):
    """The text of a claim that a reader of a deck sees: its statement, its reading of it,
    and the conditions it depends on. A reference to another claim inside this text is a
    reference the deck's reader will try to follow."""
    parts = [claim.get("statement") or "", claim.get("interpretation") or ""]
    parts += [str(c) for c in (claim.get("conditions") or [])]
    return " ".join(parts)


def slide_text_file(deck_path, deck):
    """The file holding a deck's slide text: what `deck.yaml` declares under
    `slide_text`, relative to the deck directory, or `slides.json` beside it. Two
    decks built for two audiences may name the same file."""
    named = deck.get("slide_text")
    if named:
        return (deck_path.parent / named).resolve()
    beside = deck_path.parent / "slides.json"
    return beside if beside.exists() else None


def scoped_text(node, scope, out):
    """Every string in a slide-text document, each with the claims and figures in
    scope where it sits. An object that carries `claims` or `figure` scopes the
    strings inside it; anything outside one keeps the deck's own lists. This reads
    the structure the deck builder wrote without dictating it."""
    if isinstance(node, dict):
        cl = node.get("claims") if isinstance(node.get("claims"), list) else None
        fig = node.get("figure") if isinstance(node.get("figure"), str) else None
        here = (tuple(cl) if cl else scope[0], (fig,) if fig else scope[1])
        for v in node.values():
            scoped_text(v, here, out)
    elif isinstance(node, list):
        for v in node:
            scoped_text(v, scope, out)
    elif isinstance(node, str) and any(ch.isdigit() for ch in node):
        out.append((scope, node))


def quoted_number_problems(ws, deck_path, deck, by_id):
    """Every number a deck's slide text names that no table it cites holds
    (presentation_provenance.md, "Decks and audiences"). The tables a slide may take
    a number from are those of the claims it states and of the artifacts and figures
    those claims give as evidence, plus the figure the slide shows and the project's
    scientific context review, which the context slides quote. Returns (problems,
    checked): `checked` is False when the deck names no slide text, so a caller does
    not report a check that did not run."""
    path = slide_text_file(deck_path, deck)
    if path is None or not path.exists():
        return [], False
    try:
        doc = json.loads(path.read_text())
    except (OSError, ValueError) as e:
        return [f"deck {deck_path.parent.name}: slide text {path.name} cannot be read ({e})"], False

    def subject_dir(sid):
        for sub in ("artifacts", "figures"):
            for d in (ws / sub).glob(f"{sid}_*"):
                if d.is_dir():
                    return d
        return None

    @functools.lru_cache(maxsize=None)
    def subject_numbers(sid):
        d = subject_dir(sid)
        if d is None:
            return frozenset()
        found = set()
        for f in [d / "README.md", d / "manifest.yaml"] + sorted((d / "characterization").rglob("*")):
            if f.is_file() and f.suffix.lower() in TABLE_SUFFIXES:
                try:
                    found |= numbers(f.read_text(errors="replace"))
                except OSError:
                    pass
        return frozenset(found)

    @functools.lru_cache(maxsize=None)
    def claim_numbers(cid):
        c = by_id.get(cid)
        return frozenset(numbers(yaml.safe_dump(c, allow_unicode=True))) if c else frozenset()

    context = set()
    for f in sorted(paths.review_dir(ws).glob("review.*")):
        if f.is_file() and f.suffix.lower() in TABLE_SUFFIXES:
            try:
                context |= numbers(f.read_text(errors="replace"))
            except OSError:
                pass

    texts = []
    scoped_text(doc, (tuple(deck.get("claims") or []), tuple(deck.get("figures") or [])), texts)
    problems, seen = [], set()
    for (cids, figs), text in texts:
        held = set(context)
        for cid in cids:
            held |= claim_numbers(cid)
            for ev in (by_id.get(cid) or {}).get("evidence") or []:
                held |= subject_numbers(ev.get("id"))
        for fid in figs:
            held |= subject_numbers(fid)
        for n in sorted(numbers(text) - held):
            if n in seen:
                continue
            seen.add(n)
            where = text if len(text) <= 90 else text[:87] + "..."
            problems.append(f"deck {deck_path.parent.name}: slide text names {n}, which no claim or table "
                            f"it cites holds, in {where!r}")
    return problems, True


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project", type=Path)
    ap.add_argument("--schema", type=Path,
                    default=Path(__file__).resolve().parents[1] / "schemas" / "claims.schema.yaml")
    args = ap.parse_args()
    ws = paths.workspace(args.project)
    path = ws / "claims" / "claims.yaml"
    if not path.exists():
        print(f"no claims file at {path}; nothing to validate")
        return 0
    doc = yaml.safe_load(path.read_text()) or {}
    problems = [f"{'/'.join(str(x) for x in e.path) or '<root>'}: {e.message}"
                for e in sorted(Draft202012Validator(yaml.safe_load(args.schema.read_text())).iter_errors(doc),
                                key=lambda e: list(e.path))]
    claims = doc.get("claims") or []
    ids = [c.get("claim_id") for c in claims]
    for cid in sorted({i for i in ids if ids.count(i) > 1}):
        problems.append(f"{cid}: claim_id used {ids.count(cid)} times")
    known = set(ids)
    subjects = {d.name.split("_")[0] for sub in ("artifacts", "figures")
                for d in (ws / sub).glob("*") if d.is_dir()}
    for c in claims:
        cid = c.get("claim_id", "?")
        for ev in c.get("evidence") or []:
            if ev.get("id") not in subjects:
                problems.append(f"{cid}: evidence {ev.get('id')} is not an artifact or figure of this project")
        for ref in (c.get("depends_on") or []) + ([c["superseded_by"]] if c.get("superseded_by") else []):
            if ref not in known:
                problems.append(f"{cid}: refers to {ref}, which is not a claim in this file")
            if ref == cid:
                problems.append(f"{cid}: refers to itself")
        if c.get("kind") == "inferential" and c.get("importance") == "main" and c.get("status", "stated") == "stated" \
                and not (c.get("statistic") or {}).get("robustness"):
            problems.append(f"{cid}: a main inferential claim declares statistic.robustness, the alternative specifications it was checked against")
    stated = {c.get("claim_id") for c in claims if c.get("status", "stated") == "stated"}
    by_id = {c.get("claim_id"): c for c in claims}
    decks = unchecked = 0
    for deck in sorted(paths.owned_dir(ws, "presentations").glob("*/deck.yaml")):
        d = yaml.safe_load(deck.read_text()) or {}
        name = deck.parent.name
        decks += 1
        if d.get("audience") not in ("full", "collaborators"):
            problems.append(f"deck {name}: audience is {d.get('audience')!r}, not full or collaborators")
        shown = set(d.get("claims") or [])
        # A claim's slide text may be reworded per audience to drop a reference; the deck
        # lists the IDs it reworded away, so the check below knows they are not dangling.
        reworded = set(d.get("reworded") or [])
        for cid in d.get("claims") or []:
            if cid not in stated:
                problems.append(f"deck {name}: states {cid}, which is not a stated claim of this project")
            for ref in sorted(set(CLAIM_REF.findall(claim_prose(by_id.get(cid, {}))))):
                if ref != cid and ref in known and ref not in shown and ref not in reworded:
                    problems.append(f"deck {name}: states {cid}, which cites {ref}, which this deck omits; "
                                    f"show {ref} too or reword {cid} for this audience and list {ref} in reworded")
        for fid in d.get("figures") or []:
            if fid not in subjects:
                problems.append(f"deck {name}: shows {fid}, which is not a figure of this project")
        if not d.get("built_by"):
            problems.append(f"deck {name}: built_by names no script")
        found, checked = quoted_number_problems(ws, deck, d, by_id)
        problems += found
        unchecked += not checked
    for p in problems:
        print(f"{path}: {p}")
    counted = decks - unchecked
    numbers_line = ""
    if decks:
        numbers_line = (f"; quoted numbers checked in {counted} of {decks} deck(s)"
                        + (f", {unchecked} name no slide text" if unchecked else ""))
    print(f"{len(claims)} claim(s), {len(problems)} problem(s){numbers_line}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
