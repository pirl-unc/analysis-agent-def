"""Text measurement and packing for the deck builder.

The builder never shrinks text to make it fit and never cuts it short (presentation-citations
PCI-V07, PCI-V08): a block of text that does not fit where it is placed goes to the next column,
and past the last column to a continuation slide. This module estimates how tall a paragraph
renders and packs paragraphs into columns; presentations/build/build_deck.py draws them.

The constants are calibrated against the rendered PDF rather than assumed: 12.5pt regular text
in a 5.95 in column wraps after about 62 characters, and 10.5pt in a 6.1 in column after about 76
(2026-09-28, LibreOffice export). The estimate is deliberately conservative, because over-estimating a block's height
only leaves white space, and under-estimating it runs text off the page.

Tested by presentations/build/tests/test_layout.py.
"""

CHAR_W_REGULAR = 0.0077   # width of an average character, in inches per point of font size
CHAR_W_BOLD = 0.0087
LINE = 1.2                # line height as a multiple of the font size


def lines_for(text, width_in, pt, bold=False, min_cpl=18):
    """Lines a paragraph of `text` wraps to in a column `width_in` inches wide at `pt`. A line is
    taken to hold at least `min_cpl` characters; a table cell narrower than that passes a smaller
    floor, or its wrapped values are under-counted (F28's redraw table, 2026-10-07: a range such
    as "1.11188 to 1.13421" in a 1.1 in cell was counted as one line and renders as two)."""
    cpl = max(min_cpl, int(width_in / (pt * (CHAR_W_BOLD if bold else CHAR_W_REGULAR))))
    n, cur = 1, 0
    for w in str(text).split():
        # A word longer than a line breaks across lines.
        if len(w) > cpl:
            k = -(-len(w) // cpl)
            n += (1 if cur else 0) + k - 1
            cur = len(w) - (k - 1) * cpl
            continue
        need = len(w) + (1 if cur else 0)
        if cur and cur + need > cpl:
            n, cur = n + 1, len(w)
        else:
            cur += need
    return n


def para_height_in(text, width_in, pt, bold=False, space_before_pt=0):
    """Inches one paragraph needs, including the space before it."""
    return lines_for(text, width_in, pt, bold) * pt * LINE / 72 + space_before_pt / 72


def block_height_in(blocks, width_in, pt, space_pt):
    """Inches a sequence of (text, bold) blocks needs at `pt`, including the space after each:
    `space_pt` points after every block, or a list giving the space after each block in turn."""
    lines = sum(lines_for(t, width_in, pt, b) for t, b in blocks)
    space = sum(space_pt) if isinstance(space_pt, (list, tuple)) else len(blocks) * space_pt
    return lines * pt * LINE / 72 + space / 72


def fit_pt(blocks, width_in, avail_in, ladder, space_pt):
    """The largest size in `ladder` (descending) whose blocks fit `avail_in`, or None if even the
    last does not: the caller then moves text elsewhere rather than set it smaller."""
    for pt in ladder:
        if block_height_in(blocks, width_in, pt, space_pt) <= avail_in:
            return pt
    return None


def pack_columns(heights, capacity, keep_with_next=()):
    """Pack items of the given heights, in order, into columns of `capacity`. An item never splits;
    one taller than a column gets a column of its own. An item whose index is in `keep_with_next`
    (a heading) moves with the item after it. Returns a list of columns, each a list of indices."""
    cols, cur, used = [], [], 0.0
    i = 0
    while i < len(heights):
        group = [i]
        while group[-1] in keep_with_next and group[-1] + 1 < len(heights):
            group.append(group[-1] + 1)
        h = sum(heights[j] for j in group)
        if cur and used + h > capacity:
            cols.append(cur)
            cur, used = [], 0.0
        cur.extend(group)
        used += h
        i = group[-1] + 1
    if cur:
        cols.append(cur)
    return cols
