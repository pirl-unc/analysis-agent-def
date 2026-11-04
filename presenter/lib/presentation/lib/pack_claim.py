"""A declared claim beside a figure of a figure pack, read from claims.yaml and never reworded.

A figure pack may name, per figure, the claim the figure supports (slides.json `claim`), as the user's
working deck of the Dotti figures of 2026-10-28 does. The text page then carries the claim in its own
division (PRE-Q03): the statement as the result, the interpretation as the reading of it, and the
conditions it depends on, each under the label claims.yaml gives it, with the claim's ID, its status in
claims.yaml and its overall audit status from the audit view beside the statement (PRE-Q04, PRE-Q07).
The figure page carries no short name or status: only the question and the figure (PRE-U21).

The statement is never edited. `edits` may take an artifact ID out of the interpretation or the
conditions (PRE-U13), under figure_readme's rule: each `old` found once, and no number added.

A figure must be one the claim's evidence names, so a pairing the claims file does not record stops the
build rather than reach a slide.

Used by build_deck.py; tested by tests/presentation/test_pack_claim.py.
"""
from figure_readme import _edit, _flat

EDITABLE = ("interpretation", "conditions")


def blocks(claim, fid, overall, edits=None):
    """The claim's blocks for figure `fid`'s text page: {answer_label, answer, reading, conditions}.
    Raises ValueError where the claim's evidence does not name the figure, a block is missing, or an
    edit is not allowed."""
    cid = claim.get("claim_id", "?")
    edits = dict(edits or {})
    stray = sorted(set(edits) - set(EDITABLE))
    if stray:
        raise ValueError(f"{fid}: claim_edits names {', '.join(stray)}; only {', '.join(EDITABLE)} may be edited, "
                         "and only to take an ID out")
    if fid not in {e.get("id") for e in claim.get("evidence") or []}:
        raise ValueError(f"{fid}: {cid}'s evidence does not name this figure, so the pairing is not the claims "
                         "file's")
    for key in ("statement", "interpretation", "short_name", "status"):
        if not claim.get(key):
            raise ValueError(f"{fid}: {cid} has no '{key}'")
    conds = [_flat(c) for c in claim.get("conditions") or []]
    joined = _edit("\n".join(conds), edits.get("conditions"), f"{fid} {cid} conditions")
    conds = [x for x in joined.split("\n") if x.strip()]
    return {
        "answer_label": f"Claim {cid} (status {claim['status']}; audits: {overall}). ",
        "answer": _flat(claim["statement"]),
        "reading": _flat(_edit(_flat(claim["interpretation"]), edits.get("interpretation"),
                               f"{fid} {cid} interpretation")),
        "conditions": "  •  ".join(conds),
    }
