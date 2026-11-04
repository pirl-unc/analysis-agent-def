"""How many characters a slide slot holds, from the deck builder's own measurement.

Seven slots of a deck cannot flow onto another slide: a context slide's column, the audit
statement slide, a figure text page's legend and narrative columns, the what-we-found block,
a figure's table and a section divider. The main finding is no longer a slot of its own: it is
the last block of the narrative column (the user's layout of 2026-11-03). Text too long for one of those stops the build, and
the builder neither shrinks nor cuts it (presentation-citations PCI-V07, PCI-V08; PRE-M10),
so whoever writes the text has to know the budget before writing it.

The budget is computed, never written down: `lines_for()` is the same estimate the builder
lays out with, so a limit here moves when the template, the column or the floor size moves.
It is the characters of ordinary prose that fit at the smallest readable size, found by
bisection against that estimate, with the words of a real sentence rather than one long
token, because a word that will not fit a line moves whole to the next one.

build_deck.py records each slot as it measures it and writes the table beside deck.yaml;
the agent that writes the text reads it from there.

Tested by tests/presentation/test_slot_limits.py.
"""
from layout import block_height_in

# A word of this many characters, which is about the average of the audit prose the slots
# carry, so the bisection loses what real wrapping loses.
WORD = 6


def filler(n, word=WORD):
    """`n` characters of prose: whole words of `word` letters, separated by spaces."""
    if n <= 0:
        return ""
    out = []
    while sum(len(w) + 1 for w in out) < n:
        out.append("w" * word)
    return " ".join(out)[:n].rstrip()


def characters_that_fit(width_in, avail_in, pt, space_pt, blocks=1):
    """The largest number of characters of prose that fits a slot, at `pt` and `space_pt`.

    `blocks` is how many paragraphs the slot carries, because each one is spaced from the
    last: the characters are divided between them, as the text they hold will be.
    """
    if width_in <= 0 or avail_in <= 0 or pt <= 0:
        return 0

    def fits(n):
        each = max(1, n // max(1, blocks))
        return block_height_in([(filler(each), False)] * max(1, blocks),
                               width_in, pt, space_pt) <= avail_in

    if not fits(1):
        return 0
    low, high = 1, 2
    while fits(high) and high < 1 << 20:
        low, high = high, high * 2
    while high - low > 1:
        mid = (low + high) // 2
        if fits(mid):
            low = mid
        else:
            high = mid
    return low


def table(slots):
    """The document written beside deck.yaml, from [(where, width_in, avail_in, floor_pt,
    space_pt, blocks)] as the builder measured each slot."""
    rows = []
    for where, width_in, avail_in, floor_pt, space_pt, blocks in slots:
        rows.append({
            "slot": where,
            "characters": characters_that_fit(width_in, avail_in, floor_pt, space_pt, blocks),
            "blocks": blocks,
            "width_in": round(float(width_in), 3),
            "height_in": round(float(avail_in), 3),
            "floor_pt": floor_pt,
        })
    return {"slots": rows}
