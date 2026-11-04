"""A figure's text page, read from the figure's own README.md, for a deck that states no claim.

A figure pack (audience `figure_pack`, PRE-M14) goes to a reader outside the project before the
project's deck exists, so there is no slide text of the Presenter's own: every sentence on a figure's
text page is the README's, read at build time, so the page cannot drift from the README.

    question  the question that opens the README's "Question and answer"; where that block opens with
              its answer instead, the README's "Scientific question"
    answer    the rest of "Question and answer"
    legend    "Legend"
    limits    "Context and caveats"
    methods   the "Figure-specific filters and transforms" section, one bullet per item, or the
              "Figure-specific filters" and "Figure-specific transforms" sections, one bullet each;
              none where the README has neither

Each block is a run-in paragraph (`**Legend.** ...`) or a `## Legend` section; both forms are in use.

A README in the contract's own shape, with neither "Context and caveats" nor "Question and answer" (the
Dotti figures of 2026-10-28), has no slide text, and `contract_shape` is True. Its page holds what the
README does say, under labels that say what it is:

    question     the first question of "Scientific question"; answer empty
    legend       "Legend", where the README has one (the Dotti figures from the evening of 2026-10-28),
                 and `has_legend` is True
    description  where it has none, in place of the legend: "Population shown", "Order and grouping" and
                 the axes section, each under its own heading's name, and `has_legend` is False
    limits       "Limitations"
    methods      "Filters and transforms", "Filters" or "Transforms", one bullet per item

No sentence is written for such a figure; a deck that needs a legend asks the agent that drew it.
Markdown marks (backticks, bold) are removed and the lines are joined.

A slide entry's `edits` maps a block to [[old, new], ...]: each `old` must be found exactly once in that
block, and a `new` may hold no number that `old` does not, except a `{fig:F001}` reference, which the
builder writes as the figure's number in the pack, so an edit can take out an ID or a clause and can never
restate a number. The pack carries no artifact, figure or claim ID (PRE-U13, PRE-U17), and the builder reads every
built slide back for one; an edit is how an ID the README writes is taken out.

Used by build_deck.py; tested by tests/presentation/test_figure_readme.py.
"""
import re
from collections import Counter

BLOCKS = ("q", "answer", "legend", "limits", "methods")
# The contract-shaped README's sections the legend column quotes, in this order, where present.
DESCRIBE = ("Population shown", "Order and grouping", "Axes and scale", "Panels, axes and order", "Axes")
# A README holding either of these is in the slide-text form, which needs "Legend" as well.
SLIDE_TEXT = ("Context and caveats", "Question and answer")
FIG_REF = re.compile(r"\{fig:[A-Z]\d+[a-z]?\}")
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def _flat(text):
    text = re.sub(r"\*\*|`", "", str(text or ""))
    return re.sub(r"\s+([.,;:)])", r"\1", " ".join(text.split())).strip()


def _section(text, header):
    """The body of a `## header` section, up to the next `## ` header, or None."""
    m = re.search(rf"^## {re.escape(header)}\s*$", text, re.M)
    if not m:
        return None
    rest = text[m.end():]
    nxt = re.search(r"^## ", rest, re.M)
    return (rest[:nxt.start()] if nxt else rest).strip()


def _runin(text, label):
    """The paragraph that opens `**label.** `, without the label, or None."""
    m = re.search(rf"^\*\*{re.escape(label)}\.\*\* ", text, re.M)
    if not m:
        return None
    rest = text[m.end():]
    end = re.search(r"\n\s*\n", rest)
    return (rest[:end.start()] if end else rest).strip()


def _block(text, label):
    body = _runin(text, label)
    if body is None:
        body = _section(text, label)
    return None if body is None else _flat(body)


def _methods(text):
    both = _section(text, "Figure-specific filters and transforms")
    if both is not None:
        items = re.split(r"^\s*- ", both, flags=re.M)
        return [_flat(i) for i in items if _flat(i)]
    out = []
    for label, header in (("Filters", "Figure-specific filters"), ("Transforms", "Figure-specific transforms")):
        body = _section(text, header)
        if body is not None:
            out.append(f"{label}: {_flat(body)}")
    return out


def _items(body):
    """A section's text as items: one per `* ` or `- ` bullet, or the whole text where it has none."""
    parts = [x for x in re.split(r"^\s*[*-] ", body, flags=re.M)]
    items = [_flat(x) for x in parts if _flat(x)]
    return items


def _contract_shape(readme, fid):
    """The blocks of a README with no slide text, from the sections the contract's figure README has."""
    sq = _block(readme, "Scientific question")
    if not sq:
        raise ValueError(f"{fid}: the README has no slide text ('Context and caveats', 'Question and answer') "
                         "and no 'Scientific question'")
    m = re.match(r"^(.*?\?)(?:\s|$)", sq)
    out = {"q": m.group(1) if m else sq, "answer": "", "contract_shape": True}
    legend = _block(readme, "Legend")
    out["has_legend"] = bool(legend)
    if legend:
        out["legend"] = legend
    else:
        desc = []
        for header in DESCRIBE:
            body = _section(readme, header)
            if body:
                desc.append(f"{header}: " + " ".join(_items(body)))
        if not desc:
            raise ValueError(f"{fid}: the README has no 'Legend' and none of the sections {', '.join(DESCRIBE)} "
                             "to describe the figure with")
        out["legend"] = " ".join(desc)
    lim = _section(readme, "Limitations")
    if not lim:
        raise ValueError(f"{fid}: the README has no 'Limitations'")
    out["limits"] = " ".join(_items(lim))
    meth = None
    for header in ("Filters and transforms", "Figure-specific filters and transforms", "Transforms", "Filters"):
        meth = _section(readme, header)
        if meth is not None:
            break
    out["methods"] = _items(meth) if meth else []
    return out


def _edit(text, edits, where):
    """`text` with each [old, new] of `edits` applied; `old` must be found exactly once."""
    for pair in edits or []:
        if not (isinstance(pair, list) and len(pair) == 2 and all(isinstance(x, str) for x in pair)):
            raise ValueError(f"{where}: an edit is not [old, new]: {pair!r}")
        old, new = pair
        # A replacement keeps the README's own numbers and adds none: every number in it is one the
        # replaced text holds. A figure is named by {fig:F001}, which the builder writes as its number
        # in the pack (PRE-U18).
        added = Counter(NUMBER.findall(FIG_REF.sub("", new))) - Counter(NUMBER.findall(old))
        if added:
            raise ValueError(f"{where}: the edit's replacement {new!r} adds the number(s) {', '.join(sorted(added))}, "
                             "which the replaced text does not hold; an edit may not restate a number")
        n = text.count(old)
        if not old or n != 1:
            raise ValueError(f"{where}: {old[:60]!r} is found {n} times in the README's text, not once")
        text = text.replace(old, new, 1)
    return text


def entry(readme, edits=None, fid="?"):
    """The text page's blocks for one figure, from its README text, with `edits` applied.

    Returns {q, answer, legend, limits, methods, has_legend}, and contract_shape True for a README in the
    contract's shape; raises ValueError naming the figure where the README
    lacks a block, or an edit is malformed, not found once, or restates a number."""
    edits = dict(edits or {})
    stray = sorted(set(edits) - set(BLOCKS))
    if stray:
        raise ValueError(f"{fid}: edits names {', '.join(stray)}, which is not one of {', '.join(BLOCKS)}")
    if not any(_block(readme, label) for label in SLIDE_TEXT):
        out = _contract_shape(readme, fid)
        for key in BLOCKS:
            if key == "methods":
                joined = _edit("\n".join(out["methods"]), edits.get("methods"), f"{fid} methods")
                out["methods"] = [_flat(x) for x in joined.split("\n") if _flat(x)]
            else:
                out[key] = _flat(_edit(out[key], edits.get(key), f"{fid} {key}"))
        return out
    out = {"has_legend": True}
    for key, label in (("legend", "Legend"), ("limits", "Context and caveats"), ("qa", "Question and answer")):
        body = _block(readme, label)
        if not body:
            raise ValueError(f"{fid}: the README has no '{label}'")
        out[key] = body
    qa = out.pop("qa")
    m = re.match(r"^(.*?\?)\s+(.*)$", qa)
    if m:
        out["q"], out["answer"] = m.group(1), m.group(2)
    else:
        sq = _block(readme, "Scientific question")
        if not sq:
            raise ValueError(f"{fid}: 'Question and answer' opens with no question and the README has no "
                             "'Scientific question'")
        # The question is the section's first sentence that ends in a question mark.
        m = re.match(r"^(.*?\?)(?:\s|$)", sq)
        out["q"], out["answer"] = (m.group(1) if m else sq), qa
    out["methods"] = _methods(readme)
    for key in BLOCKS:
        if key == "methods":
            # The bullets are edited together, so an `old` may lie in any one of them.
            joined = _edit("\n".join(out["methods"]), edits.get("methods"), f"{fid} methods")
            out["methods"] = [_flat(x) for x in joined.split("\n") if _flat(x)]
        else:
            out[key] = _flat(_edit(out[key], edits.get(key), f"{fid} {key}"))
    return out
