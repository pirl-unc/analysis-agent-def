"""A figure's legend, as the decks render it, from the figure's own manifest (D-207, D-208).

The agent that draws a figure writes its legend in `manifest.yaml`: a `preamble` and one entry per
panel under `panels`, keyed by the panel's constant ID (P001 upward), and the manifest's own
`panels` list gives each ID's letter in the figure today. The decks render that text; they do not
write a legend of their own and do not paraphrase one.

A deck may shorten a legend for its audience and for its page, and only by deleting: a slide entry's
`legend_cut` maps "preamble" or a panel ID to the exact spans removed, each found once in that text.
Nothing can be added that way, and the build records every shortened legend in deck.yaml, as a
reworded slide is recorded (PRE-W03). Whether a cut loses a condition is the Presenter's judgment,
reported with the build; a legend that cannot be cut without losing one is a question for the
analysis agent, not a rewrite.

Used by presentations/build/build_deck.py; tested by presentations/build/tests/test_legend.py.
"""
import re


def _clean(text):
    text = " ".join(str(text or "").split())
    return re.sub(r"\s+([.,;:)])", r"\1", text).strip()


def _cut(text, spans, where):
    text = _clean(text)
    for span in spans or []:
        span = _clean(span)
        n = text.count(span)
        if not span or n != 1:
            raise ValueError(f"{where}: the cut {span[:60]!r} is found {n} times in the manifest's legend, not once")
        text = _clean(text.replace(span, " ", 1))
    if not text:
        raise ValueError(f"{where}: the cuts leave nothing")
    return text


def legend(manifest, cuts=None):
    """{pre, parts: [[letter, text]], post} from the manifest's legend, in the figure's letter order,
    with `cuts` deleted. A figure of one panel has no letter on the slide (its picture draws none), so
    its one entry follows the preamble as `post`. Raises ValueError on a manifest without a legend, a
    legend whose panel IDs differ from the manifest's panels, or a cut that is not found exactly once."""
    lg = manifest.get("legend") or {}
    fid = manifest.get("figure_id", "?")
    if not isinstance(lg, dict):
        # A legend written as one string cannot be split into the figure's panels, and a deck shows
        # each panel's entry beside its letter (DIF-G01 in the deck-input-files skill).
        raise ValueError(f"{fid}: the manifest's legend is one {type(lg).__name__}; it must be a mapping with a "
                         "'preamble' and 'panels', one entry per panel keyed by the panel_id of the manifest's "
                         "'panels' list")
    if not lg.get("preamble") and not lg.get("panels"):
        raise ValueError(f"{fid}: the manifest has no legend")
    letters = {p["panel_id"]: p["letter"] for p in manifest.get("panels") or []}
    entries = lg.get("panels") or {}
    if set(entries) != set(letters):
        raise ValueError(f"{fid}: the legend's panels {sorted(entries)} are not the manifest's panels {sorted(letters)}")
    cuts = dict(cuts or {})
    stray = sorted(set(cuts) - set(entries) - {"preamble"})
    if stray:
        raise ValueError(f"{fid}: legend_cut names {', '.join(stray)}, which is neither 'preamble' nor a panel of the figure")
    pre = _cut(lg.get("preamble"), cuts.get("preamble"), f"{fid} preamble") if lg.get("preamble") else ""
    parts = [[letters[pid], _cut(entries[pid], cuts.get(pid), f"{fid} {pid}")]
             for pid in sorted(entries, key=lambda k: letters[k])]
    if len(parts) == 1:
        return {"pre": pre, "parts": [], "post": parts[0][1]}
    return {"pre": pre, "parts": parts, "post": ""}


def letters(manifest):
    """The panel letters the figure draws today, in order; a one-panel figure draws none ([''])."""
    ls = sorted(p["letter"] for p in manifest.get("panels") or [])
    return [""] if len(ls) == 1 else ls
