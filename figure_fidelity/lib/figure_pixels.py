#!/usr/bin/env python3
"""Measure a rendered ggplot figure: panels, gridlines, axis calibration, marks.

Pure Pillow, no numpy, so it runs in agent_r, agent_base, and on the host with any
Python that has Pillow. Every function takes pixel coordinates (x right, y down) and
returns pixel coordinates; `Calibration` maps them to data values.

The figures this audit sees are ggplot2 `theme_bw`: a white plot background, a dark
rectangular border around each panel, light grey gridlines at the labelled ticks
(major) and between them (minor), grey facet strips above facetted panels. The
functions below rely on those conventions and say so where they do.

The second half of the module holds the shapes that recurred in the first
session's per-figure scripts: `calibrate()` from the auditor's tick readings,
`extreme_points()` of a scatter, `distribution_profile()` of a violin and
`violin_profile()` with `violin_deviation()` (its outline against the declared
density curve),
`blobs()` (connected components), `legend_keys()`, `colour_bar()` with
`decode_colour()` and `decode_dots()` (the isolated dots of a continuous-colour
scatter, one fixed procedure), `isolated()` dots, `dot_centre()`, `disk_fit()`, `open_marker()` and `hollow_marks()` for
point markers, `colour_runs()` for stacked bars, and colour predicates built
by `near_colour()` and `hue_predicate()` or matched by `classify()`.

A check on a panel that draws no mark of its entry's kind states a measured
count: `reference_line_candidates()` (with `lines_text()`) for `lines`, and
`mark_census()` (with `census_text()`), which sorts the panel's ink into dots,
filled shapes, hollow frames and strokes, for `points` and `distributions`.

Command line, for a first look at a figure:

    python3 figure_pixels.py panels figure.png        # panels, strips, gridlines
"""

import functools
import inspect
import json
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

# Colour predicates. ggplot theme_bw: border/text grey20 (#333333), major gridlines
# #ebebeb, minor #f7f7f7 (theme_bw uses grey92 / grey97), strips grey85 (#d9d9d9).


def is_dark(p):
    """Border or axis line, including its antialiased rows (a 1 px grey20 line at
    300 dpi spreads over two rows of about 135 and 190)."""
    return max(p[:3]) < 200 and max(p[:3]) - min(p[:3]) <= 12


def is_light_grid(p):
    return all(215 <= c <= 250 for c in p[:3]) and max(p[:3]) - min(p[:3]) <= 6


def is_white(p):
    return min(p[:3]) >= 251


def is_strip_grey(p):
    return all(200 <= c <= 225 for c in p[:3]) and max(p[:3]) - min(p[:3]) <= 6


def is_red(p):
    r, g, b = p[:3]
    return r >= 180 and g <= 90 and b <= 90


def is_violin_fill(p):
    # grey85 to grey80 fill: 190-225, near-neutral
    return all(185 <= c <= 228 for c in p[:3]) and max(p[:3]) - min(p[:3]) <= 8


def is_coloured(p):
    """Any saturated pixel: a point or line in a colour scale, not grey/black/white."""
    r, g, b = p[:3]
    return max(r, g, b) - min(r, g, b) >= 40


def is_coloured_not_red(p):
    """Coloured but not red-hued: the points of a scatter, excluding a red
    reference line and the pink where it is antialiased against white."""
    r, g, b = p[:3]
    return is_coloured(p) and r - max(g, b) < 30


def load(path):
    return Image.open(path).convert("RGB")


@dataclass
class Rect:
    x0: int
    y0: int
    x1: int
    y1: int  # inclusive pixel bounds of the border

    @property
    def width(self):
        return self.x1 - self.x0 + 1

    @property
    def height(self):
        return self.y1 - self.y0 + 1

    def interior(self, pad=2):
        return Rect(self.x0 + pad, self.y0 + pad, self.x1 - pad, self.y1 - pad)

    def as_dict(self):
        return {"x0": self.x0, "y0": self.y0, "x1": self.x1, "y1": self.y1}


def _runs(flags, min_len):
    """Maximal runs of True in a boolean list, as (start, end) inclusive."""
    out, start = [], None
    for i, f in enumerate(flags + [False]):
        if f and start is None:
            start = i
        elif not f and start is not None:
            if i - start >= min_len:
                out.append((start, i - 1))
            start = None
    return out


def find_panels(im, min_size=120):
    """Rectangles drawn with a dark border: panels and facet strips.

    A rectangle is a top and a bottom horizontal dark run with the same x extent,
    joined by dark columns at both ends. Strips are the rectangles whose interior is
    mostly grey85; panels are the rest. Returns (panels, strips), each a list of
    Rect sorted top-to-bottom, left-to-right.
    """
    px = im.load()
    w, h = im.size
    horiz = {}  # y -> list of (x0, x1)
    for y in range(h):
        runs = _runs([is_dark(px[x, y]) for x in range(w)], min_size)
        if runs:
            horiz[y] = runs
    rects = []
    ys = sorted(horiz)
    # An axis tick mark touching a border row extends its run by a few pixels, so
    # two runs of one edge agree within a tick length; the border is the shorter.
    tick = 10
    for i, y0 in enumerate(ys):
        for (x0, x1) in horiz[y0]:
            # A border is 1-3 px thick; skip rows that continue the same edge.
            if y0 - 1 in horiz and any(abs(a - x0) <= tick and abs(b - x1) <= tick for a, b in horiz[y0 - 1]):
                continue
            for y1 in ys[i + 1:]:
                if y1 - y0 < 20:
                    continue
                match = [(a, b) for a, b in horiz[y1] if abs(a - x0) <= tick and abs(b - x1) <= tick]
                if not match:
                    continue
                x0, x1 = max(x0, match[0][0]), min(x1, match[0][1])
                # Vertical edges must be dark along most of the height.
                def edge_dark(x):
                    n = sum(1 for y in range(y0, y1 + 1) if any(is_dark(px[xx, y]) for xx in range(max(0, x - 1), min(w, x + 2))))
                    return n >= 0.9 * (y1 - y0 + 1)
                if edge_dark(x0) and edge_dark(x1):
                    # Take the thickest bottom edge: extend y1 while rows stay dark.
                    rects.append(Rect(x0, y0, x1, y1))
                    break
    # A strip sits directly above its panel, so the strip's bottom edge and the
    # panel's bottom edge also form a rectangle: the union of the two. Drop any
    # rectangle that contains another with the same x extent, and duplicates from
    # a border more than one pixel thick.
    def same_x(a, b):
        return abs(a.x0 - b.x0) <= tick and abs(a.x1 - b.x1) <= tick
    rects = [r for r in rects if not any(same_x(r, o) and o is not r and o.y0 - r.y0 > 2 and o.y1 <= r.y1 + 1
                                         for o in rects)]
    cleaned = []
    for r in rects:
        if any(same_x(o, r) and abs(o.y0 - r.y0) <= 2 and abs(o.y1 - r.y1) <= 2 for o in cleaned):
            continue
        cleaned.append(r)
    # A rectangle inside another one is a mark (an outlined bar, a legend key), not
    # a panel; return those separately so bar heights can be read from them.
    def inside(a, b):
        return a.x0 >= b.x0 and a.x1 <= b.x1 and a.y0 >= b.y0 and a.y1 <= b.y1 and a is not b
    marks = [r for r in cleaned if any(inside(r, o) for o in cleaned)]
    cleaned = [r for r in cleaned if r not in marks]
    panels, strips = [], []
    for r in cleaned:
        inner = r.interior(3)
        sample = [px[x, y] for y in range(inner.y0, inner.y1 + 1, max(1, inner.height // 12))
                  for x in range(inner.x0, inner.x1 + 1, max(1, inner.width // 12))]
        grey = sum(1 for p in sample if is_strip_grey(p)) / max(1, len(sample))
        (strips if grey > 0.6 else panels).append(r)
    key = lambda r: (r.y0 // 20, r.x0)
    if not panels:
        panels = find_panels_by_gridlines(im)
    return sorted(panels, key=key), sorted(strips, key=key), sorted(marks, key=key)


def background(im):
    """The most common colour, sampled on a grid."""
    px = im.load()
    w, h = im.size
    counts = {}
    for y in range(0, h, 7):
        for x in range(0, w, 7):
            counts[px[x, y]] = counts.get(px[x, y], 0) + 1
    return max(counts, key=counts.get)


def find_panels_by_gridlines(im, min_frac=0.12, ground_run=8):
    """Panels of a theme without a border (theme_minimal, theme_classic with a grid).

    Horizontal gridlines that share an x extent belong to one panel and give its
    x0 and x1; the vertical gridlines inside that extent give y0 and y1 from their
    own span. Works for any light neutral gridline colour on any near-uniform
    background. Returns a list of Rect.

    A gap in a gridline is bridged when the marks drawn over it fill it: inside a
    panel a gridline's gap holds no ground. A gap holding a run of `ground_run` or
    more ground pixels lies between panels, however short it is (F36: 122 px of
    which 82 are ground, between two panels; 171 px of dots and 0 ground inside
    one). A mark filled exactly in the ground colour (a label box on its own
    ground) also splits a line, so lower `ground_run` only with that in view.
    """
    px = im.load()
    w, h = im.size
    bg = background(im)

    def gridlike(p):
        return p != bg and _is_major(p)

    def merged_runs(pixels, gap, min_len):
        """Runs of gridline pixels, joining runs separated by at most `gap` other
        pixels that hold no run of `ground_run` ground pixels: points and labels sit
        on top of gridlines and break them. Pieces shorter than 30 px are ignored
        first, so the light edges of antialiased text (a tick label's minus sign lies
        on its gridline's row) do not chain into the line."""
        flags = [gridlike(p) for p in pixels]
        out = []
        for a, b in _runs(flags, 30):
            if out and a - out[-1][1] <= gap and not _runs([p == bg for p in pixels[out[-1][1] + 1:a]], ground_run):
                out[-1] = (out[-1][0], b)
            else:
                out.append((a, b))
        return [(a, b) for a, b in out if b - a + 1 >= min_len]

    hlines = []  # (y, x0, x1)
    for y in range(h):
        for a, b in merged_runs([px[x, y] for x in range(w)], int(0.08 * w), int(min_frac * w)):
            hlines.append((y, a, b))
    vlines = []  # (x, y0, y1)
    for x in range(w):
        for a, b in merged_runs([px[x, y] for y in range(h)], int(0.08 * h), int(min_frac * h)):
            vlines.append((x, a, b))
    # group horizontal lines by extent, then merge groups that overlap on x
    groups = []
    tol = int(0.03 * w)
    for y, a, b in hlines:
        for g in groups:
            if abs(g["x0"] - a) <= tol and abs(g["x1"] - b) <= tol:
                g["ys"].append(y)
                g["x0"], g["x1"] = min(g["x0"], a), max(g["x1"], b)
                break
        else:
            groups.append({"x0": a, "x1": b, "ys": [y]})
    merged = []
    for g in sorted(groups, key=lambda g: g["x0"]):
        for m in merged:
            overlap = min(m["x1"], g["x1"]) - max(m["x0"], g["x0"])
            if overlap > 0.8 * min(m["x1"] - m["x0"], g["x1"] - g["x0"]):
                m["ys"] += g["ys"]
                m["x0"], m["x1"] = min(m["x0"], g["x0"]), max(m["x1"], g["x1"])
                break
        else:
            merged.append(dict(g))
    groups = merged
    panels = []
    for g in groups:
        if len(g["ys"]) < 2:
            continue
        vs = [(x, a, b) for x, a, b in vlines if g["x0"] - 4 <= x <= g["x1"] + 4
              and a <= min(g["ys"]) + 4 and b >= max(g["ys"]) - 4]
        if vs:
            y0, y1 = min(a for _, a, _ in vs), max(b for _, _, b in vs)
        else:
            y0, y1 = min(g["ys"]), max(g["ys"])
        panels.append(Rect(g["x0"], y0, g["x1"], y1))
    return panels


def gridlines(im, panel, axis="y", min_frac=0.35, max_thickness=6):
    """Gridlines inside a panel, as dicts {pos, thickness}.

    axis 'y' returns rows (horizontal lines), 'x' returns columns. In theme_bw the
    major and minor gridlines share one colour (grey92) and differ in width: the
    major line is drawn at twice the minor's, so `thickness` (in pixels) tells them
    apart; the labelled ticks are the thick ones. A line counts when its colour runs
    over at least `min_frac` of the interior, which is low because violins, bars
    and points hide part of every line. `pos` is the line's centre.

    A grey fill (a violin, a bar) is the same light neutral as a gridline, so rows
    through it look like lines too. A gridline row stands out from its neighbours,
    so a row counts only when its grey count is at least 1.5 times the median count
    of the rows within 8 px of it; any run thicker than `max_thickness` is dropped.
    """
    px = im.load()
    inner = panel.interior(3)
    if axis == "y":
        counts = [sum(1 for x in range(inner.x0, inner.x1 + 1) if _is_major(px[x, y]))
                  for y in range(inner.y0, inner.y1 + 1)]
        base, length = inner.y0, inner.width
    else:
        counts = [sum(1 for y in range(inner.y0, inner.y1 + 1) if _is_major(px[x, y]))
                  for x in range(inner.x0, inner.x1 + 1)]
        base, length = inner.x0, inner.height
    hits = []
    for i, n in enumerate(counts):
        near = sorted(counts[max(0, i - 8):i] + counts[i + 1:i + 9])
        baseline = near[len(near) // 2] if near else 0
        hits.append(n >= min_frac * length and n >= 1.5 * baseline)
    return [{"pos": base + (a + b) / 2, "thickness": b - a + 1} for a, b in _runs(hits, 1)
            if b - a + 1 <= max_thickness]


def snap_ticks(candidates, approx_positions, values, scale="linear"):
    """Calibrate an axis from tick labels read off the image.

    The agent reads each labelled tick and its rough pixel position from the picture
    (a reading is good to about a quarter of the gridline spacing); `candidates` are
    the gridline positions measured by `gridlines()`. Each label snaps to the nearest
    measured line, and the Calibration is fitted on the snapped positions. Equally
    spaced gridlines cannot be paired with labels any other way, because every
    order-preserving subset fits equally well. Raises when two labels snap to the
    same line or a label is farther than half the spacing from every line.
    """
    cand = []
    for c in sorted(candidates):  # a line broken by a mark comes back in pieces
        if cand and c - cand[-1] <= 3:
            cand[-1] = (cand[-1] + c) / 2
        else:
            cand.append(c)
    if len(cand) < 2:
        raise ValueError("need at least two gridlines")
    gaps = sorted(b - a for a, b in zip(cand, cand[1:]))
    spacing = gaps[len(gaps) // 2]
    # A straight line through the rough readings averages out their errors; each
    # label then snaps to the measured line nearest its fitted position.
    rough = Calibration(list(approx_positions), list(values), scale)
    snapped = []
    for v in values:
        fitted = rough.to_pixel(v)
        near = min(cand, key=lambda c: abs(c - fitted))
        if abs(near - fitted) > spacing / 2:
            raise ValueError(f"label {v} fitted at {fitted:.0f} px is {abs(near - fitted):.0f} px from the nearest gridline; spacing is {spacing:.0f}")
        snapped.append(near)
    if len(set(snapped)) != len(snapped):
        raise ValueError("two labels snapped to the same gridline")
    cal = Calibration(snapped, list(values), scale)
    if cal.residual_px > 1.5:
        raise ValueError(f"snapped calibration residual {cal.residual_px:.1f} px; the readings do not fit one axis")
    return cal


def major_gridlines(im, panel, axis="y"):
    """Positions of the thick (labelled) gridlines only. A theme_bw heuristic: its
    minor lines are half the major width. Other themes draw one width for all
    ticks and a thicker zero line; use `gridlines()` with `match_ticks()` there."""
    g = gridlines(im, panel, axis)
    if not g:
        return []
    thin = min(l["thickness"] for l in g)
    return [l["pos"] for l in g if l["thickness"] > thin] or [l["pos"] for l in g]


def _is_major(p):
    """A gridline pixel of any light neutral grey (theme_bw grey92, theme_minimal on
    an off-white ground, a zero line in grey80); never the background."""
    return 190 <= max(p[:3]) <= 246 and max(p[:3]) - min(p[:3]) <= 12


@dataclass
class Calibration:
    """Linear map between data values (or their log10) and pixel position."""
    pixels: list
    values: list
    scale: str = "linear"  # or "log10"
    slope: float = field(init=False)
    intercept: float = field(init=False)
    residual_px: float = field(init=False)

    def __post_init__(self):
        if len(self.pixels) != len(self.values) or len(self.pixels) < 2:
            raise ValueError("need at least two (pixel, value) pairs of equal length")
        t = [self._t(v) for v in self.values]
        n = len(t)
        mt, mp = sum(t) / n, sum(self.pixels) / n
        sxx = sum((a - mt) ** 2 for a in t)
        self.slope = sum((a - mt) * (b - mp) for a, b in zip(t, self.pixels)) / sxx
        self.intercept = mp - self.slope * mt
        self.residual_px = max(abs(self.to_pixel(v) - p) for v, p in zip(self.values, self.pixels))

    def _t(self, v):
        return math.log10(v) if self.scale == "log10" else v

    def to_pixel(self, value):
        return self.intercept + self.slope * self._t(value)

    def to_value(self, pixel):
        t = (pixel - self.intercept) / self.slope
        return 10 ** t if self.scale == "log10" else t

    def as_dict(self):
        return {"scale": self.scale, "pixels": self.pixels, "values": self.values,
                "slope": self.slope, "intercept": self.intercept, "residual_px": self.residual_px}


def lines(im, panel, predicate=is_red, axis="y", min_frac=0.25):
    """Rows (axis 'y') or columns ('x') where `predicate` pixels span at least
    `min_frac` of the panel interior: reference lines such as a dashed threshold.
    A dashed line covers about half its length, hence the low default fraction.
    """
    px = im.load()
    inner = panel.interior(3)
    hits = []
    if axis == "y":
        for y in range(inner.y0, inner.y1 + 1):
            hits.append(sum(1 for x in range(inner.x0, inner.x1 + 1) if predicate(px[x, y])) >= min_frac * inner.width)
        base = inner.y0
    else:
        for x in range(inner.x0, inner.x1 + 1):
            hits.append(sum(1 for y in range(inner.y0, inner.y1 + 1) if predicate(px[x, y])) >= min_frac * inner.height)
        base = inner.x0
    return [base + (a + b) / 2 for a, b in _runs(hits, 1)]


def is_line_ink(p):
    """A pixel a reference line can be drawn in: any saturated colour, or a dark or
    mid neutral grey (grey50 and darker, a dashed `geom_hline` default), but not a
    theme_bw gridline (grey92) or the white ground."""
    return is_coloured(p) or max(p[:3]) < 200 and max(p[:3]) - min(p[:3]) <= 12


def reference_line_candidates(im, panel, predicate=is_line_ink, min_frac=0.25, max_thickness=6):
    """Every straight line of `predicate` pixels across a panel that could be a
    reference or threshold line: rows (`y`) and columns (`x`) where the pixels of
    one colour span at least `min_frac` of the interior, in runs of at most
    `max_thickness` px so a bar or a filled band is not counted. Returns {"y":
    [{pos, thickness, rgb}], "x": [...]}.

    A row's colour is its most frequent ink colour (each channel in steps of 32),
    and consecutive rows form one run only while that colour stays the same. So a
    grey line drawn across coral bars is a run of its own, 1 to 3 rows thick,
    not part of the 80 rows where coral dominates (counted by ink alone, the bars
    and the line were one thick run and the line was lost: F14d panel A,
    2026-09-26). Adjacent thin runs (a line's antialiased rows, whose blended
    colour differs from its core) are merged while the merged run stays within
    `max_thickness`. A run is a line only when it holds more ink than the rows
    2 px beyond it on either side, by at least half of `min_frac` of the
    interior: the antialiased bottom row of a set of bars has a colour of its
    own but at most a one-row bar's width more ink than the bars above it (F14b
    panel B, 50 px of 1035), while F14d's line adds 41% of the width. A line
    drawn across bars that fill nearly the whole width is therefore not found.

    The count is the measurement behind a `lines` check on a panel that declares
    no line: "0 rows and 0 columns of line ink span a quarter of the panel" is an
    observation; "no lines declared" is not, and an undeclared line drawn there
    would pass unseen."""
    px = im.load()
    inner = panel.interior(3)
    out = {}
    for axis in ("y", "x"):
        if axis == "y":
            lanes = [[px[x, y] for x in range(inner.x0, inner.x1 + 1)] for y in range(inner.y0, inner.y1 + 1)]
            base, span = inner.y0, inner.width
        else:
            lanes = [[px[x, y] for y in range(inner.y0, inner.y1 + 1)] for x in range(inner.x0, inner.x1 + 1)]
            base, span = inner.x0, inner.height
        tags = []   # the dominant ink colour of each lane when it spans min_frac, else None
        for lane in lanes:
            hist = {}
            for p in lane:
                if predicate(p):
                    k = (p[0] // 32, p[1] // 32, p[2] // 32)
                    hist[k] = hist.get(k, 0) + 1
            k = max(hist, key=hist.get) if hist else None
            tags.append(k if k is not None and hist[k] >= min_frac * span else None)
        runs, start = [], None
        for i, t in enumerate(tags + [None]):
            if start is not None and t == tags[start]:
                continue
            if start is not None:
                runs.append([start, i - 1])
            start = i if t is not None else None
        thin = [r for r in runs if r[1] - r[0] + 1 <= max_thickness]
        merged = []
        for r in thin:
            if merged and r[0] == merged[-1][1] + 1 and r[1] - merged[-1][0] + 1 <= max_thickness:
                merged[-1][1] = r[1]
            else:
                merged.append(list(r))
        ink = [sum(predicate(p) for p in lane) for lane in lanes]
        found = []
        for a, b in merged:
            core = max(range(a, b + 1), key=lambda i: ink[i])
            beyond = max(ink[a - 2] if a >= 2 else 0, ink[b + 2] if b + 2 < len(ink) else 0)
            if ink[core] < beyond + min_frac / 2 * span:
                continue    # little more ink than 2 px beyond it: the edge of a bar or band, not a line
            k = tags[core]
            found.append({"pos": base + (a + b) / 2, "thickness": b - a + 1,
                          "rgb": [c * 32 + 16 for c in k]})
        out[axis] = found
    return out


def is_mark_ink(p):
    """Any pixel a data mark can be drawn in: not the white ground and not a
    theme_bw gridline (grey92, grey97) or its antialiased edge.

    On an off-white ground this alone takes a gridline's antialiased rows for ink:
    (251, 251, 249) on F36's (252, 252, 251) is neither is_white() nor
    is_light_grid(). Every function here that takes an image and a predicate
    therefore reads `is_mark_ink` as `mark_ink(im)`, which also excludes the
    image's own ground; call `mark_ink(im)` yourself where you test pixels
    directly."""
    return not is_white(p) and not is_light_grid(p)


GROUND_TOL = 4  # per channel: a pixel this close to the image's ground is ground


def mark_ink(im):
    """is_mark_ink() relative to this image's ground (background(), cached on the
    image): a pixel within GROUND_TOL of the ground in every channel is not ink.
    On a white ground it is is_mark_ink() exactly, so a white figure's
    measurements do not move; on Brudno's off-white figures it drops from 1,409
    (F30) to 18,572 (F33) pixels of ground and gridline edge that is_mark_ink()
    counted."""
    ground = im.info.get("_ground")
    if ground is None:
        ground = im.info["_ground"] = background(im)[:3]

    def predicate(p):
        return is_mark_ink(p) and not all(abs(a - b) <= GROUND_TOL for a, b in zip(p[:3], ground))
    return predicate


def _ground_aware(fn):
    """Read an `is_mark_ink` argument as `mark_ink(im)` (im the first argument)."""
    sig = inspect.signature(fn)

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        bound = sig.bind(*args, **kwargs)
        bound.apply_defaults()
        swap = [k for k, v in bound.arguments.items() if v is is_mark_ink]
        if swap:
            ink = mark_ink(bound.arguments["im"])
            for k in swap:
                bound.arguments[k] = ink
        return fn(*bound.args, **bound.kwargs)
    return wrapper


@_ground_aware
def mark_census(im, panel, predicate=is_mark_ink, max_dot=24, min_area=6):
    """The connected components (4-neighbour) of mark ink inside the panel
    interior, each sorted into one kind by its bounding box and how much of the
    box it fills:

    - `dot`: at most `max_dot` px across, sides within 3 px of each other, and
      filling at least half its box (a filled disk fills 0.785 of it);
    - `filled`: at least 4 px in both directions, larger than a dot, and filling
      at least half its box (a bar, a histogram bin, a filled violin or box);
    - `frame`: at least 8 px in both directions and filling less than half its
      box, but with ink on at least 80% of the box's perimeter (a hollow box);
    - `stroke`: everything else (a line, a path, an interval, a glyph).

    A component's colour is `achromatic` when its mean RGB channels lie within 12
    of each other (text, a black point or line). Returns {"counts": {kind: n},
    "achromatic": {kind: n}, "components": [...]}.

    The counts are the measurement behind a `points` or `distributions` check on
    a panel that draws no mark of that kind: "0 dot-shaped components among 14"
    is an observation; "bars only" is not. Marks that touch merge into one
    component, so a dense scatter reads as a few filled clusters, and a '.' in a
    value label reads as an achromatic dot; the caller says which it saw."""
    px = im.load()
    inner = panel.interior(3)
    seen = set()
    comps = []
    for y in range(inner.y0, inner.y1 + 1):
        for x in range(inner.x0, inner.x1 + 1):
            if (x, y) in seen or not predicate(px[x, y]):
                continue
            stack, comp = [(x, y)], []
            seen.add((x, y))
            while stack:
                cx, cy = stack.pop()
                comp.append((cx, cy))
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if (inner.x0 <= nx <= inner.x1 and inner.y0 <= ny <= inner.y1
                            and (nx, ny) not in seen and predicate(px[nx, ny])):
                        seen.add((nx, ny))
                        stack.append((nx, ny))
            if len(comp) < min_area:
                continue
            xs, ys = [a for a, _ in comp], [b for _, b in comp]
            x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
            w, h, n = x1 - x0 + 1, y1 - y0 + 1, len(comp)
            fill = n / (w * h)
            if w <= max_dot and h <= max_dot and abs(w - h) <= 3 and fill >= 0.5:
                kind = "dot"
            elif min(w, h) >= 4 and fill >= 0.5:
                kind = "filled"
            elif min(w, h) >= 8:
                pts = set(comp)
                edge = ([(a, y0) for a in range(x0, x1 + 1)] + [(a, y1) for a in range(x0, x1 + 1)]
                        + [(x0, b) for b in range(y0 + 1, y1)] + [(x1, b) for b in range(y0 + 1, y1)])
                kind = "frame" if sum(p in pts for p in edge) >= 0.8 * len(edge) else "stroke"
            else:
                kind = "stroke"
            rgb = [round(sum(px[a, b][i] for a, b in comp) / n) for i in range(3)]
            comps.append({"kind": kind, "x0": x0, "y0": y0, "x1": x1, "y1": y1, "w": w, "h": h,
                          "area": n, "fill": round(fill, 3), "rgb": rgb,
                          "achromatic": max(rgb) - min(rgb) <= 12})
    kinds = ("dot", "filled", "frame", "stroke")
    return {"counts": {k: sum(c["kind"] == k for c in comps) for k in kinds},
            "achromatic": {k: sum(c["kind"] == k and c["achromatic"] for c in comps) for k in kinds},
            "components": comps}


def census_text(census):
    """One sentence of a census's counts, for an observation."""
    c, a = census["counts"], census["achromatic"]
    names = {"dot": "dot-shaped", "filled": "filled (bar or area)", "frame": "hollow frame", "stroke": "stroke"}
    parts = [f"{c[k]} {names[k]}" + (f" ({a[k]} achromatic)" if a[k] else "")
             for k in ("dot", "filled", "frame", "stroke")]
    return f"mark_census(): {sum(c.values())} components of mark ink: " + ", ".join(parts)


def lines_text(cands):
    """One sentence of reference_line_candidates()'s counts, for an observation."""
    ys = ", ".join(f"{c['pos']:.1f}" for c in cands["y"])
    xs = ", ".join(f"{c['pos']:.1f}" for c in cands["x"])
    return (f"reference_line_candidates(): {len(cands['y'])} row(s)" + (f" at y {ys}" if ys else "")
            + f" and {len(cands['x'])} column(s)" + (f" at x {xs}" if xs else "")
            + " of line ink spanning a quarter of the panel")


@_ground_aware
def extent(im, panel, predicate, x0=None, x1=None, y0=None, y1=None):
    """Bounding box of `predicate` pixels within a sub-rectangle of the panel.

    Use a column band (x0, x1) for one violin or box, or the whole interior for a
    scatter's extreme points. Returns dict with xmin, xmax, ymin, ymax and count,
    or None when nothing matched.
    """
    px = im.load()
    inner = panel.interior(3)
    x0 = inner.x0 if x0 is None else max(inner.x0, int(x0))
    x1 = inner.x1 if x1 is None else min(inner.x1, int(x1))
    y0 = inner.y0 if y0 is None else max(inner.y0, int(y0))
    y1 = inner.y1 if y1 is None else min(inner.y1, int(y1))
    xmin = ymin = None
    xmax = ymax = None
    n = 0
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if predicate(px[x, y]):
                n += 1
                xmin = x if xmin is None else min(xmin, x)
                xmax = x if xmax is None else max(xmax, x)
                ymin = y if ymin is None else min(ymin, y)
                ymax = y if ymax is None else max(ymax, y)
    if n == 0:
        return None
    return {"xmin": xmin, "xmax": xmax, "ymin": ymin, "ymax": ymax, "count": n}


@_ground_aware
def horizontal_segments(im, panel, predicate, x0, x1, min_len=8):
    """Rows within a column band where `predicate` runs at least `min_len` long:
    a boxplot's median line and box edges, a bar's top. Consecutive rows are one
    segment; returns the centre row of each."""
    px = im.load()
    inner = panel.interior(3)
    x0, x1 = max(inner.x0, int(x0)), min(inner.x1, int(x1))
    flags = [bool(_runs([predicate(px[x, y]) for x in range(x0, x1 + 1)], min_len))
             for y in range(inner.y0, inner.y1 + 1)]
    return [inner.y0 + (a + b) / 2 for a, b in _runs(flags, 1)]


@_ground_aware
def area_quantile_rows(im, panel, predicate, x0, x1, probs=(0.25, 0.5, 0.75), stroke=0):
    """Rows where the cumulative area of a filled mark (a violin) within a column
    band reaches each of `probs` of its total, plus its top and bottom rows and
    its area in pixels. A violin's width per row is its density, so the row
    halving its area is the density's median. Rows grow downward, so the first
    probability reached is the highest value. `widest_row` is the density's
    mode. Where the data pile against a bound (scores at 0), the kernel's mass
    beyond it is trimmed and the area rows shift away from the bound; the widest
    row does not.

    A row's width is the span from the first `predicate` pixel to the last, so a
    hole in the fill (a median marker) does not lose area. `stroke` is
    subtracted from every row's span: with a predicate that matches the outline
    as well as the fill (`is_violin_fill` or `is_dark`) and `stroke` one line
    width (each outline line is centred on the path, so a row's span exceeds
    the curve's width by half a line on each side), the width is the curve's
    own, including the tail rows where the fill is narrower than the outline
    and would otherwise count as empty. `top` and `bottom` are the first and
    last rows with any `predicate` pixel, before the subtraction."""
    px = im.load()
    inner = panel.interior(3)
    x0, x1 = max(inner.x0, int(x0)), min(inner.x1, int(x1))
    widths, rows = [], []
    for y in range(inner.y0, inner.y1 + 1):
        xs = [x for x in range(x0, x1 + 1) if predicate(px[x, y])]
        if xs:
            rows.append(y)
        widths.append((y, max(0, max(xs) - min(xs) + 1 - stroke) if xs else 0))
    total = sum(w for _, w in widths)
    if not rows:
        return None
    out, acc = {}, 0
    for y, w in widths:
        acc += w
        for q in probs:
            if q not in out and acc >= q * total:
                out[q] = y
    widest = max(widths, key=lambda yw: yw[1])
    return {"top": min(rows), "bottom": max(rows), "area_px": total,
            "widest_row": widest[0], "widest_px": widest[1],
            "rows": {q: out[q] for q in probs}}


@_ground_aware
def bars(im, panel, predicate, min_width=2, direction="up"):
    """Bars of a histogram or bar chart: for each column (direction 'up', bars
    rising from the panel's bottom) the top row of `predicate` pixels;
    consecutive columns whose top agrees within 1 px form one bar. Returns dicts
    {x0, x1, top, base}: `base` is the lowest predicate row in the bar, `top` the
    highest (the bar's height is base - top + 1 px). With direction 'right' the
    bars grow from the left edge along rows: the dicts are {y0, y1, end, base}
    with `end` the rightmost predicate column and `base` the leftmost."""
    px = im.load()
    inner = panel.interior(3)
    # The bar in a lane is the longest run of predicate pixels, so a stray
    # pixel of the colour elsewhere in the lane (a label's antialiased edge
    # above the bar) does not move the bar's end.
    if direction == "up":
        lanes = range(inner.x0, inner.x1 + 1)
        def span(lane):
            runs = _runs([predicate(px[lane, y]) for y in range(inner.y0, inner.y1 + 1)], 1)
            if not runs:
                return None
            a, b = max(runs, key=lambda r: r[1] - r[0])
            return (inner.y0 + a, inner.y0 + b)      # (end, base): the top row and the bottom row
    else:
        lanes = range(inner.y0, inner.y1 + 1)
        def span(lane):
            runs = _runs([predicate(px[x, lane]) for x in range(inner.x0, inner.x1 + 1)], 1)
            if not runs:
                return None
            a, b = max(runs, key=lambda r: r[1] - r[0])
            return (inner.x0 + b, inner.x0 + a)      # (end, base): the rightmost column and the leftmost
    tops = [span(lane) for lane in lanes]
    out, start = [], None
    base0 = lanes[0]
    for i, t in enumerate(tops + [None]):
        if t is not None and start is not None and abs(t[0] - tops[start][0]) <= 1:
            continue
        if start is not None and i - start >= min_width:
            seg = tops[start:i]
            if direction == "up":
                out.append({"x0": base0 + start, "x1": base0 + i - 1,
                            "top": min(a for a, _ in seg), "base": max(b for _, b in seg)})
            else:
                out.append({"y0": base0 + start, "y1": base0 + i - 1,
                            "end": max(a for a, _ in seg), "base": min(b for _, b in seg)})
        start = i if t is not None else None
    return out


@_ground_aware
def run_through(im, panel, x, y, predicate, along):
    """Extent of the `predicate` run through (x, y) along a row ('x') or column
    ('y'), as (start, end) inclusive."""
    px = im.load()
    inner = panel.interior(3)
    if along == "x":
        a = b = x
        while a - 1 >= inner.x0 and predicate(px[a - 1, y]):
            a -= 1
        while b + 1 <= inner.x1 and predicate(px[b + 1, y]):
            b += 1
    else:
        a = b = y
        while a - 1 >= inner.y0 and predicate(px[x, a - 1]):
            a -= 1
        while b + 1 <= inner.y1 and predicate(px[x, b + 1]):
            b += 1
    return a, b


@_ground_aware
def edge_dots(im, panel, ext, edge, predicate, radius=None):
    """The dots touching one edge of a scatter's bounding box `ext` (from
    `extent()`): one entry per run of `predicate` pixels along that edge row or
    column, with the dot centre one radius inward from the edge and at the middle
    of the run along it. Two dots on one edge give two entries. `radius` is the
    dot radius in pixels; when None it is half the run through the dot, which
    overestimates it where dots overlap."""
    px = im.load()
    inner = panel.interior(3)
    dots = []
    if edge in ("xmin", "xmax"):
        x = ext[edge]
        flags = [predicate(px[x, y]) for y in range(inner.y0, inner.y1 + 1)]
        for a, b in _runs(flags, 1):
            yc = inner.y0 + (a + b) / 2
            r0, r1 = run_through(im, panel, x, round(yc), predicate, "x")
            r = (r1 - r0 + 1) / 2 if radius is None else radius
            dots.append({"x_px": x + r - 0.5 if edge == "xmin" else x - r + 0.5, "y_px": yc,
                         "run_radius": (r1 - r0 + 1) / 2})
    else:
        y = ext[edge]
        flags = [predicate(px[x, y]) for x in range(inner.x0, inner.x1 + 1)]
        for a, b in _runs(flags, 1):
            xc = inner.x0 + (a + b) / 2
            r0, r1 = run_through(im, panel, round(xc), y, predicate, "y")
            r = (r1 - r0 + 1) / 2 if radius is None else radius
            dots.append({"x_px": xc, "y_px": y + r - 0.5 if edge == "ymin" else y - r + 0.5,
                         "run_radius": (r1 - r0 + 1) / 2})
    return dots


@_ground_aware
def dot_radius(im, panel, predicate, max_area=80, sample=400):
    """Radius of a scatter's dots, from isolated ones: connected components of
    `predicate` pixels with at most `max_area` pixels, taken as the median half
    of their larger side. Scans up to `sample` components. Returns None when no
    isolated dot exists (every dot overlaps another)."""
    px = im.load()
    inner = panel.interior(3)
    seen = set()
    sizes = []
    for y in range(inner.y0, inner.y1 + 1):
        for x in range(inner.x0, inner.x1 + 1):
            if (x, y) in seen or not predicate(px[x, y]):
                continue
            stack, comp = [(x, y)], []
            seen.add((x, y))
            while stack and len(comp) <= max_area:
                cx, cy = stack.pop()
                comp.append((cx, cy))
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if inner.x0 <= nx <= inner.x1 and inner.y0 <= ny <= inner.y1 and (nx, ny) not in seen and predicate(px[nx, ny]):
                        seen.add((nx, ny))
                        stack.append((nx, ny))
            if len(comp) <= max_area and not stack:
                w = max(a for a, _ in comp) - min(a for a, _ in comp) + 1
                h = max(b for _, b in comp) - min(b for _, b in comp) + 1
                if abs(w - h) <= 2:  # round, not a line of two dots
                    sizes.append(max(w, h) / 2)
            else:  # a large blob: mark the rest so it is not rescanned
                while stack:
                    cx, cy = stack.pop()
                    for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                        if inner.x0 <= nx <= inner.x1 and inner.y0 <= ny <= inner.y1 and (nx, ny) not in seen and predicate(px[nx, ny]):
                            seen.add((nx, ny))
                            stack.append((nx, ny))
            if len(sizes) >= sample:
                break
        if len(sizes) >= sample:
            break
    if not sizes:
        return None
    sizes.sort()
    return sizes[len(sizes) // 2]


def category_bands(panel, n, axis="x"):
    """Equal bands for `n` discrete categories along the x axis (or the y axis
    with axis 'y'): ggplot places discrete categories at equal spacing with 0.6
    units of padding each side. Returns (low, high, centre) per category in
    pixels, in category order: left to right on x, top to bottom on y (ggplot
    draws the first level of a discrete y axis at the bottom, so pass the
    levels reversed when the figure does not reverse them)."""
    inner = panel.interior(3)
    span = n + 0.2
    if axis == "x":
        def pos(i):
            return inner.x0 + (i - 0.4) / span * inner.width
    else:
        def pos(i):
            return inner.y0 + (i - 0.4) / span * inner.height
    return [(pos(i + 0.5), pos(i + 1.5), pos(i + 1)) for i in range(n)]  # (low, high, centre)


# ---------------------------------------------------------------------------
# Recurring shapes of the per-figure measure.py scripts (session of 2026-09-17),
# so an audit script declares its readings and calls these.


def calibrate(im, panel, readings, axis="y", scale="linear", shift=0):
    """Calibrate one axis of a panel from the auditor's readings: `readings` are
    (tick value, rough pixel position) pairs read off the picture, `shift` a
    pixel offset when the readings were taken on another facet of the same axis
    (a facet column's x0 minus the first column's). The gridlines are measured
    with `gridlines()` and each label snapped to one by `snap_ticks()`. Returns
    (Calibration, gridline candidates)."""
    cands = [g["pos"] for g in gridlines(im, panel, axis)]
    cal = snap_ticks(cands, [p + shift for _, p in readings], [v for v, _ in readings], scale)
    return cal, cands


def hue(p):
    """(hue in degrees, saturation, value) of a pixel."""
    import colorsys
    r, g, b = [c / 255 for c in p[:3]]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    return h * 360, s, v


def hue_dist(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


def rgb_dist(a, b):
    return sum((x - y) ** 2 for x, y in zip(a[:3], b[:3])) ** 0.5


def near_colour(rgb, tol=40):
    """A predicate matching pixels within `tol` (RGB distance) of one colour: an
    opaque mark of a known palette entry. Translucent or antialiased marks need
    a hue predicate instead (`hue_predicate`)."""
    def pred(p):
        return rgb_dist(p, rgb) <= tol
    return pred


def hue_predicate(h0, h1, min_sat=0.25, min_val=0.2):
    """A predicate matching saturated pixels whose hue lies in [h0, h1] degrees
    (wrapping at 360): a mark at any opacity over white keeps its hue."""
    def pred(p):
        h, s, v = hue(p)
        if s < min_sat or v < min_val:
            return False
        return h0 <= h <= h1 if h0 <= h1 else (h >= h0 or h <= h1)
    return pred


def classify(p, palette, by="rgb", min_sat=0.15):
    """Which palette entry a pixel is: `palette` maps a label to an RGB triple.
    `by` 'rgb' takes the nearest colour (opaque marks), 'hue' the nearest hue
    (translucent marks that darken where they overlap but keep their hue; a grey
    entry cannot be matched this way). Returns None for a pixel too unsaturated
    to carry a hue when matching by hue; when matching by RGB a grey palette
    entry (Input's grey) is matched like any other."""
    if by == "hue":
        h, s, v = hue(p)
        if s < min_sat:
            return None
        return min(palette, key=lambda k: hue_dist(hue(palette[k])[0], h))
    return min(palette, key=lambda k: rgb_dist(palette[k], p))


def darkest(px, x, y, reach=1):
    """The darkest pixel within `reach` of (x, y): a dot's body rather than its
    antialiased rim when the rounded position falls on the rim."""
    return min((px[x + dx, y + dy] for dx in range(-reach, reach + 1) for dy in range(-reach, reach + 1)),
               key=lambda q: sum(q[:3]))


@_ground_aware
def blobs(im, rect, predicate, min_area=6, max_area=None):
    """Connected components (4-neighbour) of `predicate` pixels inside `rect` (a
    Rect; its full extent, not the interior): centre of mass, area, bounding box
    width and height, and the mean colour. A filled dot is one blob; dots that
    touch merge into one, so `w` and `h` tell an isolated dot from a cluster."""
    px = im.load()
    seen, out = set(), []
    for y in range(rect.y0, rect.y1 + 1):
        for x in range(rect.x0, rect.x1 + 1):
            if (x, y) in seen or not predicate(px[x, y]):
                continue
            stack, comp = [(x, y)], []
            seen.add((x, y))
            while stack:
                cx, cy = stack.pop()
                comp.append((cx, cy))
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if rect.x0 <= nx <= rect.x1 and rect.y0 <= ny <= rect.y1 and (nx, ny) not in seen and predicate(px[nx, ny]):
                        seen.add((nx, ny))
                        stack.append((nx, ny))
            n = len(comp)
            if n < min_area or (max_area is not None and n > max_area):
                continue
            xs, ys = [a for a, _ in comp], [b for _, b in comp]
            cols = [px[a, b][:3] for a, b in comp]
            out.append({"x": sum(xs) / n, "y": sum(ys) / n, "area": n,
                        "xmin": min(xs), "xmax": max(xs), "ymin": min(ys), "ymax": max(ys),
                        "w": max(xs) - min(xs) + 1, "h": max(ys) - min(ys) + 1,
                        "rgb": [round(sum(c[i] for c in cols) / n) for i in range(3)]})
    return out


def hollow_marks(im, rect, predicate=is_white, min_d=5, max_d=20):
    """Open or white-filled point marks inside `rect`: the blobs of `predicate`
    (white) pixels enclosed by a mark's outline, round (bounding box sides
    within 2 px of each other) and between `min_d` and `max_d` px across. The
    white ground outside a mark is one huge blob and is excluded by size; a
    white gap between a fill and a gridline is not round. Each mark: x, y
    (the hole's centre of mass), w, h, area."""
    out = []
    for b in blobs(im, rect, predicate, min_area=min_d * min_d // 2, max_area=max_d * max_d):
        if min_d <= b["w"] <= max_d and min_d <= b["h"] <= max_d and abs(b["w"] - b["h"]) <= 2:
            out.append({"x": b["x"], "y": b["y"], "w": b["w"], "h": b["h"], "area": b["area"]})
    return out


EDGE_LABELS = (("xmin", "min_x"), ("xmax", "max_x"), ("ymax", "min_y"), ("ymin", "max_y"))


@_ground_aware
def extreme_points(im, panel, predicate, radius=None):
    """The extreme dots of a scatter: the dots on each edge of the bounding box
    of `predicate` pixels, labelled min_x, max_x, min_y (the lowest row is the
    largest y pixel) and max_y, each centred one dot radius inward from the
    edge. `radius` defaults to `dot_radius()` (isolated dots), then to the
    median run radius on the edges when no dot is isolated. Returns
    {extent, dot_radius_px, points: {label: [dots]}}; convert a dot's x_px and
    y_px with the panel's calibrations."""
    ext = extent(im, panel, predicate)
    if ext is None:
        return None
    pts = {label: edge_dots(im, panel, ext, edge, predicate) for edge, label in EDGE_LABELS}
    if radius is None:
        radius = dot_radius(im, panel, predicate)
    if radius is None:
        radii = sorted(d["run_radius"] for dots in pts.values() for d in dots)
        radius = radii[len(radii) // 2]
    for label, dots in pts.items():
        for d in dots:
            if label == "min_x":
                d["x_px"] = ext["xmin"] + radius - 0.5
            elif label == "max_x":
                d["x_px"] = ext["xmax"] - radius + 0.5
            elif label == "max_y":
                d["y_px"] = ext["ymin"] + radius - 0.5
            else:
                d["y_px"] = ext["ymax"] - radius + 0.5
    return {"extent": ext, "dot_radius_px": radius, "points": pts}


@_ground_aware
def outline_stroke(im, panel, predicate, x0, x1, row, window=2):
    """The two line widths of an outlined mark: on each row within `window` of
    `row`, the run of `predicate` (the outline's colour) inward from the first
    matching pixel plus the run inward from the last, within the column band;
    the smallest such sum. Where the outline runs obliquely its run along a row
    is longer than the line is wide, so the rows around a violin's widest, where
    the outline is nearly vertical, give the width at their minimum."""
    px = im.load()
    inner = panel.interior(3)
    x0, x1 = max(inner.x0, int(x0)), min(inner.x1, int(x1))
    best = None
    for y in range(max(inner.y0, row - window), min(inner.y1, row + window) + 1):
        xs = [x for x in range(x0, x1 + 1) if predicate(px[x, y])]
        if not xs:
            continue
        a, b = min(xs), max(xs)
        left = right = 0
        while a + left <= b and predicate(px[a + left, y]):
            left += 1
        while b - right >= a and predicate(px[b - right, y]):
            right += 1
        if best is None or left + right < best:
            best = left + right
    return best or 0


@_ground_aware
def distribution_profile(im, panel, predicate, x0, x1, cal, outline=None):
    """A violin's (or box's fill) extent and area quartiles within a column band,
    in pixels and in the values of `cal` (the y calibration): top, bottom,
    q25, median, q75 (rows grow downward, so the 0.75 area row is the first
    quartile of the values) and the widest row, the density's mode.

    With `outline`, a predicate for the mark's outline colour (`is_dark`), the
    extent is the outline's, the width per row is the span of fill or outline
    less one line width (half the two strokes measured on the widest row by
    `outline_stroke`, since each line is centred on the path), and `stroke_px`
    records the two strokes: the tails of a violin are narrower than the
    outline and vanish from the fill alone, which shifts the area quantiles
    toward the body. On F06 the corrected widths follow the declared density
    to 0.01 of the widest row along the tails."""
    if outline is None:
        q = area_quantile_rows(im, panel, predicate, x0, x1)
        stroke = 0
    else:
        both = lambda p: predicate(p) or outline(p)
        widest = area_quantile_rows(im, panel, both, x0, x1)
        if widest is None:
            return None
        stroke = outline_stroke(im, panel, outline, x0, x1, widest["widest_row"])
        q = area_quantile_rows(im, panel, both, x0, x1, stroke=stroke / 2)
    if q is None:
        return None
    rows = {"top": q["top"], "bottom": q["bottom"], "q25_row": q["rows"][0.75],
            "median_row": q["rows"][0.5], "q75_row": q["rows"][0.25], "widest_row": q["widest_row"]}
    out = dict(rows, area_px=q["area_px"], widest_px=q["widest_px"], stroke_px=stroke)
    for k, r in rows.items():
        out["value_" + k.replace("_row", "")] = cal.to_value(r)
    return out


@_ground_aware
def violin_profile(im, panel, fill, outline, x0, x1, exclude=is_red, margin=2):
    """The span of a violin on every row of a column band, outline to outline:
    a list of (row, span) for the rows holding any `fill` or `outline` pixel,
    and the two line widths on the widest row (`outline_stroke`). A row holding
    an `exclude` pixel (a red threshold line crossing the violin covers its fill
    and outline), and the `margin` rows on either side of it, where the line's
    antialiased edge covers the fill without being red, are left out and counted
    in `excluded_rows`. Feed the result to `violin_deviation()` with the
    declared density curve."""
    px = im.load()
    inner = panel.interior(3)
    x0, x1 = max(inner.x0, int(x0)), min(inner.x1, int(x1))
    both = lambda p: fill(p) or outline(p)
    rows = {y: [px[x, y] for x in range(x0, x1 + 1)] for y in range(inner.y0, inner.y1 + 1)}
    crossed = {y for y, row in rows.items() if exclude is not None and any(exclude(p) for p in row)}
    skip = {y + d for y in crossed for d in range(-margin, margin + 1)}
    spans = []
    for y, row in rows.items():
        if y in skip:
            continue
        xs = [x for x, p in zip(range(x0, x1 + 1), row) if both(p)]
        if xs:
            spans.append((y, max(xs) - min(xs) + 1))
    if not spans:
        return None
    widest = max(spans, key=lambda rs: rs[1])
    return {"spans": spans, "widest_row": widest[0], "widest_span": widest[1],
            "excluded_rows": len(skip & set(rows)),
            "stroke_px": outline_stroke(im, panel, outline, x0, x1, widest[0])}


def violin_deviation(profile, cal, curve, line_px=None):
    """How far a drawn violin's outline lies from the declared density curve.

    `profile` is `violin_profile()`'s result, `cal` the y calibration, `curve` a
    list of (value, rel) pairs, the density relative to its maximum on a grid
    from the minimum to the maximum (figure_data.R, fig_violin_curve). The
    predicted span on a row is `line + (widest - line) * rel(value)`, `line`
    one line width (half the two strokes measured on the widest row, since each
    outline line is centred on the path, or `line_px` when given), because the
    two outline lines add one width to the curve's own. Rows beyond the curve's
    range are predicted at its end. Returns `outline_deviation()`'s list on the
    half-widths, largest first: (distance px, row, measured half-width,
    predicted half-width). A stroke misjudged by 1 px moves a prediction by at
    most 1 px, unlike an area quantile, which sums the error over every row.
    """
    line = profile["stroke_px"] / 2 if line_px is None else line_px
    xs = [v for v, _ in curve]
    rels = [r for _, r in curve]
    lo, hi = min(xs), max(xs)

    def rel_at(v):
        if v <= lo:
            return rels[xs.index(lo)]
        if v >= hi:
            return rels[xs.index(hi)]
        # linear interpolation on the grid
        for i in range(1, len(xs)):
            if xs[i] >= v:
                a, b = xs[i - 1], xs[i]
                t = (v - a) / (b - a) if b != a else 0
                return rels[i - 1] + t * (rels[i] - rels[i - 1])
        return rels[-1]
    widest = profile["widest_span"]

    def predict(row):
        return (line + (widest - line) * rel_at(cal.to_value(row))) / 2
    return outline_deviation([(row, span / 2) for row, span in profile["spans"]], predict)


def outline_deviation(profile, predict):
    """How far a drawn outline lies from the one a declared curve gives.

    `profile` is a list of (row, half-width) measured down a mark's column band
    (a violin, a ribbon) and `predict(row)` the half-width the declared curve
    gives that row. The stroke is drawn on the path, so where the outline runs
    nearly horizontally its width spreads sideways and a horizontal difference
    overstates the distance; dividing by sqrt(1 + slope^2), the slope of the
    predicted half-width per row, measures the distance across the curve
    instead. Returns (distance, row, measured, predicted) per row, largest
    first; compare the first entry with the picture's own precision.
    """
    out = []
    for i, (row, w) in enumerate(profile):
        p = predict(row)
        a = profile[max(0, i - 1)][0]
        b = profile[min(len(profile) - 1, i + 1)][0]
        slope = (predict(b) - predict(a)) / (b - a) if b != a else 0.0
        out.append(((w - p) / math.hypot(1.0, slope), row, w, p))
    return sorted(((abs(d), r, w, p) for d, r, w, p in out), reverse=True)


@_ground_aware
def legend_keys(im, rect, labels, predicate=is_coloured):
    """The colour of each key in a vertical legend: within `rect` (a Rect
    around the key column, not the text) the rows holding `predicate` pixels
    form one run per key, read top to bottom and paired with `labels` as read
    off the picture. Each key: x, y (its centre), rgb, hue, label."""
    px = im.load()
    rows = [any(predicate(px[x, y]) for x in range(rect.x0, rect.x1 + 1)) for y in range(rect.y0, rect.y1 + 1)]
    keys = []
    for a, b in _runs(rows, 1):
        yc = rect.y0 + (a + b) // 2
        xs = [x for x in range(rect.x0, rect.x1 + 1) if predicate(px[x, yc])]
        xc = (min(xs) + max(xs)) // 2
        keys.append({"x": xc, "y": yc, "rgb": list(px[xc, yc][:3]), "hue": hue(px[xc, yc])[0]})
    if len(keys) != len(labels):
        raise ValueError(f"{len(keys)} keys found for {len(labels)} labels {labels}")
    for k, lab in zip(keys, labels):
        k["label"] = lab
    return keys


def key_row(im, y0, y1, labels, colours, text, min_area=100, join=24, x0=0, x1=None):
    """The entries of a horizontal key, read left to right, with the glyphs each
    one shows. The rows `y0`..`y1` are searched across the whole image width (or
    `x0`..`x1`), never from where the text was read to begin, so a glyph left of
    its entry's text cannot fall outside the search. The key's text is the
    columns holding `text` ink, joined across gaps up to `join` px into one run
    per entry and paired with `labels` as read off the picture. The glyphs are the
    blobs of each predicate in `colours` (name -> predicate) of at least
    `min_area` px; a glyph belongs to the entry whose text starts next at or right
    of it. Refused when the runs and labels differ in number, or when a glyph
    touches the searched rectangle's edge (the window clips it).
    Returns {"extent": (xmin, xmax) of all ink found, "entries": [{label, text_x0,
    text_x1, glyphs: [{colour, x, area, xmin, xmax, ymin, ymax}]}], "unassigned":
    glyphs right of the last entry's text}."""
    x1 = im.size[0] - 1 if x1 is None else x1
    rect = Rect(x0, y0, x1, y1)
    glyphs = []
    for name, pred in colours.items():
        for b in blobs(im, rect, pred, min_area=min_area):
            if b["xmin"] == x0 or b["xmax"] == x1 or b["ymin"] == y0 or b["ymax"] == y1:
                raise ValueError(f"{name} glyph at x {b['xmin']}-{b['xmax']}, y {b['ymin']}-{b['ymax']} touches the search rectangle {rect.as_dict()}")
            glyphs.append({"colour": name, "x": round(b["x"], 1), "area": b["area"],
                           "xmin": b["xmin"], "xmax": b["xmax"], "ymin": b["ymin"], "ymax": b["ymax"]})
    px = im.load()
    in_glyph = lambda x, y: any(g["xmin"] <= x <= g["xmax"] and g["ymin"] <= y <= g["ymax"] for g in glyphs)
    cols = [any(text(px[x, y]) and not in_glyph(x, y) for y in range(y0, y1 + 1)) for x in range(x0, x1 + 1)]
    runs = []
    for i, on in enumerate(cols):
        if not on:
            continue
        if runs and x0 + i - runs[-1][1] <= join:
            runs[-1][1] = x0 + i
        else:
            runs.append([x0 + i, x0 + i])
    if len(runs) != len(labels):
        raise ValueError(f"{len(runs)} text runs {runs} found for {len(labels)} labels {labels}")
    entries = [{"label": lab, "text_x0": a, "text_x1": b, "glyphs": []} for lab, (a, b) in zip(labels, runs)]
    unassigned = []
    for g in sorted(glyphs, key=lambda g: g["xmin"]):
        owner = next((e for e in entries if e["text_x0"] >= g["xmax"] - 1), None)
        (owner["glyphs"] if owner else unassigned).append(g)
    ink = [x0 + i for i, on in enumerate(cols) if on] + [g["xmin"] for g in glyphs] + [g["xmax"] for g in glyphs]
    return {"extent": (min(ink), max(ink)) if ink else None, "entries": entries, "unassigned": unassigned}


@_ground_aware
def colour_bar(im, panel, labels, predicate=is_coloured, reach=160, orientation="vertical", scale="linear"):
    """A vertical continuous colour bar right of `panel`: the column with the
    longest run of `predicate` pixels within `reach` px of the panel's right
    edge. Its ticks are short white lines across the bar's left edge; a tick
    row is markedly lighter than the rows two above and below it. `labels` are
    the tick values read off the picture, bottom to top. Returns the bar's
    column, edges, tick rows, a Calibration of row to value, and `ramp`, the
    colour and value of every row, for `decode_colour()`.

    `orientation="horizontal"` reads a bar below `panel` instead (F36 panel B),
    within `reach` px of its bottom edge, its `labels` read left to right.
    `left`, `right`, `top` and `bottom` are then the bar's edges as drawn, and the
    keys along the ramp hold columns where they held rows (`tick_rows` the tick
    columns, `column` the row the ramp is read on, each ramp entry's `row` a
    column), so decode_colour() and decode_dots() take either. `scale` is the
    bar's scale, "linear" or "log10", as the auditor read it; `value_per_px` is
    in its units (log10 units for a log bar)."""
    if orientation == "horizontal":
        return _horizontal_colour_bar(im, panel, labels, predicate, reach, scale)
    if orientation != "vertical":
        raise ValueError(f"orientation {orientation!r}; a colour bar is 'vertical' or 'horizontal'")
    px = im.load()
    w, h = im.size
    best = None
    for x in range(panel.x1 + 10, min(w, panel.x1 + reach)):
        ys = [y for y in range(panel.y0, panel.y1) if predicate(px[x, y])]
        if len(ys) > 100 and (best is None or len(ys) > best[1]):
            best = (x, len(ys), min(ys), max(ys))
    if best is None:
        raise ValueError("no colour bar right of the panel")
    x, n, y0, y1 = best
    # The bar's edges: a tick row is white at the left edge, so take the
    # leftmost and rightmost predicate columns reached from any row.
    left, right = x, x
    for y in range(y0, y1 + 1):
        lx = rx = x
        while lx - 1 >= 0 and predicate(px[lx - 1, y]):
            lx -= 1
        while rx + 1 < w and predicate(px[rx + 1, y]):
            rx += 1
        left, right = min(left, lx), max(right, rx)
    col = left + 3

    def light(y):
        return min(px[col, y][:3])
    ticks = {y for y in range(y0 + 2, y1 - 1) if light(y) - (light(y - 2) + light(y + 2)) / 2 > 40}
    tick_rows = [(a + b) / 2 + y0 for a, b in _runs([y in ticks for y in range(y0, y1 + 1)], 1)]
    if len(tick_rows) != len(labels):
        raise ValueError(f"{len(tick_rows)} tick rows {tick_rows} for {len(labels)} labels {labels}")
    cal = Calibration(tick_rows, list(reversed(labels)), scale)  # rows grow downward, labels were read upward
    # The ramp is read at the bar's middle column, clear of the tick marks that
    # cross its edges; a tick row is still flagged, because on F08 the tick's
    # antialiased end lightened the ramp there ((110, 175, 175) between rows of
    # (43, 140, 138)) and a translucent dot matched by RGB landed on it.
    mid = (left + right) // 2
    ramp = [{"row": y, "rgb": list(px[mid, y][:3]), "hue": hue(px[mid, y])[0], "sat": hue(px[mid, y])[1],
             "value": cal.to_value(y), "tick": any(abs(y - t) <= 1.5 for t in tick_rows)} for y in range(y0, y1 + 1)]
    return {"column": mid, "left": left, "right": right, "top": y0, "bottom": y1, "tick_rows": tick_rows,
            "labels": labels, "calibration": cal, "value_per_px": 1 / abs(cal.slope), "ramp": ramp}


def _horizontal_colour_bar(im, panel, labels, predicate, reach, scale):
    """colour_bar() turned 90 degrees: the row with the longest run of `predicate`
    pixels within `reach` px below the panel, its ticks columns markedly lighter
    than the columns two either side on the bar's second row and than their own
    middle row (F36's verification/measure.py horizontal_bar(), moved here)."""
    px = im.load()
    w, h = im.size
    best = None
    for y in range(panel.y1 + 10, min(h, panel.y1 + reach)):
        xs = [x for x in range(panel.x0, panel.x1) if predicate(px[x, y])]
        if len(xs) > 100 and (best is None or len(xs) > best[1]):
            best = (y, len(xs), min(xs), max(xs))
    if best is None:
        raise ValueError("no colour bar below the panel")
    y, n, x0, x1 = best
    upper, lower = y, y
    for x in range(x0, x1 + 1):
        uy = ly = y
        while uy - 1 >= 0 and predicate(px[x, uy - 1]):
            uy -= 1
        while ly + 1 < h and predicate(px[x, ly + 1]):
            ly += 1
        upper, lower = min(upper, uy), max(lower, ly)
    row, mid = upper + 1, (upper + lower) // 2

    def light(x, y=row):
        return min(px[min(max(x, 0), w - 1), y][:3])
    # A tick crosses the bar's edges only, so its column is lighter on the edge row
    # than in the middle; the bar's antialiased end column is as light in both. That
    # keeps a tick on the bar's end (F36: 1,000 at the left end, column 2113) and
    # drops the end itself.
    ticks = {x for x in range(x0 - 1, x1 + 2)
             if light(x) - (light(x - 2) + light(x + 2)) / 2 > 40 and light(x) - light(x, mid) > 40}
    tick_cols = [(a + b) / 2 + x0 for a, b in _runs([x in ticks for x in range(x0, x1 + 1)], 1)]
    if len(tick_cols) != len(labels):
        raise ValueError(f"{len(tick_cols)} tick columns {tick_cols} for {len(labels)} labels {labels}")
    cal = Calibration(tick_cols, list(labels), scale)
    ramp = [{"row": x, "rgb": list(px[x, mid][:3]), "hue": hue(px[x, mid])[0], "sat": hue(px[x, mid])[1],
             "value": cal.to_value(x), "tick": any(abs(x - t) <= 1.5 for t in tick_cols)} for x in range(x0, x1 + 1)]
    return {"orientation": "horizontal", "column": mid, "left": x0, "right": x1, "top": upper, "bottom": lower,
            "tick_rows": tick_cols, "labels": labels, "calibration": cal, "value_per_px": 1 / abs(cal.slope),
            "ramp": ramp}


def decode_colour(bar, p, by="hue", min_sat=0.15):
    """The value a colour-bar row gives to pixel `p`: by nearest hue among the
    ramp rows that are not tick rows (`by` 'hue', the default), or by nearest
    RGB (`by` 'rgb', for an opaque mark only). Returns (value, row), or (None,
    None) for a pixel with no hue (saturation under `min_sat`: white, grey).

    Hue is the only reading that survives translucency: a dot drawn at alpha
    0.6 over white keeps its hue exactly and loses 40% of its saturation, so it
    is lighter than every ramp row and an RGB match lands 10 to 36 rows away
    on the lightest rows (the tick rows, F08 run 034754 against run 020142).
    Earlier versions fell back to RGB below saturation 0.3, which the darker
    viridis dots reach at alpha 0.6; there is no fallback now.
    """
    h, sat, v = hue(p)
    if sat < min_sat:
        return None, None
    rows = [r for r in bar["ramp"] if not r.get("tick")] or bar["ramp"]
    if by == "hue":
        r = min((r for r in rows if r["sat"] >= min_sat), key=lambda r: hue_dist(r["hue"], h))
    else:
        r = min(rows, key=lambda r: rgb_dist(r["rgb"], p))
    return r["value"], r["row"]


def decode_dots(im, bar, positions, values, radius, labels=None, n=20, reach=1):
    """The colour-bar value of the isolated dots of a continuous-colour scatter,
    one fixed procedure so two audits of one picture read the same dots the same
    way. `positions` are every mark's pixel (x, y) from the calibrations,
    `values` the declared value of each, `radius` the dot radius in px. A dot at
    least 2 * radius px from every other touches at most and overlaps none, so
    the pixels around its centre are its own colour; the `n` farthest such dots
    are read at the darkest pixel within `reach` of the rounded position (the
    body, not the antialiased rim) and decoded by hue with `decode_colour()`. Each entry: index, label, x, y, rgb,
    sat, nearest_other_px, actual, decoded, rows_off (the decoded row minus the
    row the actual value has on the bar; a mark's own colour is within about 2
    rows), farthest first; a dot whose pixel has no hue is listed with decoded
    None. `worst_rows` is the largest |rows_off| over the decoded dots."""
    px = im.load()
    w, h = im.size
    cal = bar["calibration"]
    out = []
    for i, dist in isolated(positions, min_dist=2 * radius, n=n):
        X, Y = round(positions[i][0]), round(positions[i][1])
        X, Y = min(max(X, reach), w - 1 - reach), min(max(Y, reach), h - 1 - reach)
        p = darkest(px, X, Y, reach)
        val, row = decode_colour(bar, p)
        actual = float(values[i])
        out.append({"index": i, "label": None if labels is None else labels[i], "x": X, "y": Y, "rgb": list(p[:3]),
                    "sat": hue(p)[1], "nearest_other_px": dist, "actual": actual, "decoded": val,
                    "rows_off": None if row is None else row - cal.to_pixel(actual)})
    decoded = [d for d in out if d["decoded"] is not None]
    return {"dots": out, "n_decoded": len(decoded), "min_dist_px": 2 * radius,
            "worst_rows": max((abs(d["rows_off"]) for d in decoded), default=None)}


def isolated(positions, min_dist=8, n=None):
    """Indices of the positions (pixel (x, y) pairs) at least `min_dist` px from
    every other, farthest first, at most `n`, as (index, distance) pairs. A dot
    that overlaps no other carries its own colour, so its decoded value is its
    own. The search covers 2 x `min_dist` around each point, so a distance
    beyond that is reported as that bound."""
    cell = max(1, int(2 * min_dist))
    grid = {}
    for i, (X, Y) in enumerate(positions):
        grid.setdefault((int(X) // cell, int(Y) // cell), []).append(i)

    def nearest(i):
        X, Y = positions[i]
        best = float("inf")
        for gx in range(int(X) // cell - 1, int(X) // cell + 2):
            for gy in range(int(Y) // cell - 1, int(Y) // cell + 2):
                for j in grid.get((gx, gy), []):
                    if j != i:
                        best = min(best, ((positions[j][0] - X) ** 2 + (positions[j][1] - Y) ** 2) ** 0.5)
        return best
    dists = sorted(((min(nearest(i), cell), i) for i in range(len(positions))), reverse=True)
    out = [(i, d) for d, i in dists if d >= min_dist]
    return out[:n] if n else out


@_ground_aware
def dot_centre(im, panel, pos, predicate, along="y"):
    """Centre of the largest run of `predicate` pixels along one column (`along`
    'y': `pos` is the column) or one row ('x'): a filled dot on a line, which is
    wider than the line through it. Returns (centre, run length) or (None, 0)."""
    px = im.load()
    inner = panel.interior(3)
    if along == "y":
        flags = [predicate(px[pos, y]) for y in range(inner.y0, inner.y1 + 1)]
        base = inner.y0
    else:
        flags = [predicate(px[x, pos]) for x in range(inner.x0, inner.x1 + 1)]
        base = inner.x0
    runs = _runs(flags, 1)
    if not runs:
        return None, 0
    a, b = max(runs, key=lambda r: r[1] - r[0])
    return base + (a + b) / 2, b - a + 1


@_ground_aware
def disk_fit(im, predicate, x_exp, y_exp, radius, window=8):
    """The centre near (x_exp, y_exp) whose disk of `radius` - 1 holds the most
    `predicate` pixels: a filled dot fills its disk, while a series line, a dashed
    reference line or an error bar through the window does not. Ties go to the
    centre nearest the expectation. Returns (x, y, fill), `fill` the fraction of
    the disk matched; a fill under about 0.8 means no dot of that colour is there
    (hidden under a later-drawn mark, or absent). Used where dots sit on lines
    (F13, F17), touch each other (F20) or share a row with other marks (F22, F23)."""
    px = im.load()
    w, h = im.size
    # a dot under 2 px across has no interior; its disk is the single pixel
    r = max(2, int(round(radius)))
    offs = [(dx, dy) for dx in range(-r + 1, r) for dy in range(-r + 1, r) if dx * dx + dy * dy <= (r - 1) ** 2]
    best = None
    for cx in range(round(x_exp) - window, round(x_exp) + window + 1):
        for cy in range(round(y_exp) - window, round(y_exp) + window + 1):
            n = sum(1 for dx, dy in offs if 0 <= cx + dx < w and 0 <= cy + dy < h and predicate(px[cx + dx, cy + dy]))
            key = (n, -math.hypot(cx - x_exp, cy - y_exp))
            if best is None or key > best[0]:
                best = (key, cx, cy, n / len(offs))
    return best[1], best[2], best[3]


@_ground_aware
def open_marker(im, panel, x, y, predicate, search=12):
    """Centre of an open (ring) marker near (x, y): the hole inside the ring is
    the gap of non-`predicate` pixels containing the point along its row and
    its column, bounded by ring pixels within `search` px; the centre is the
    gap's middle, refined once. A line or error bar entering the ring lies
    outside the hole, and another series' line or ring crossing the hole is
    not the ring's colour, so neither moves the centre. Returns
    {x_px, y_px, hole_w, hole_h} or None when no ring encloses the point."""
    px = im.load()
    inner = panel.interior(3)
    x, y = round(x), round(y)

    def gap(cx, cy, along):
        if along == "x":
            a = b = cx
            if predicate(px[cx, cy]):
                return None
            while a - 1 >= max(inner.x0, cx - search) and not predicate(px[a - 1, cy]):
                a -= 1
            while b + 1 <= min(inner.x1, cx + search) and not predicate(px[b + 1, cy]):
                b += 1
            ok = a - 1 >= inner.x0 and b + 1 <= inner.x1 and predicate(px[a - 1, cy]) and predicate(px[b + 1, cy])
        else:
            a = b = cy
            if predicate(px[cx, cy]):
                return None
            while a - 1 >= max(inner.y0, cy - search) and not predicate(px[cx, a - 1]):
                a -= 1
            while b + 1 <= min(inner.y1, cy + search) and not predicate(px[cx, b + 1]):
                b += 1
            ok = a - 1 >= inner.y0 and b + 1 <= inner.y1 and predicate(px[cx, a - 1]) and predicate(px[cx, b + 1])
        return (a, b) if ok else None
    for _ in range(2):
        gx, gy = gap(x, y, "x"), gap(x, y, "y")
        if gx is None or gy is None:
            return None
        x, y = round((gx[0] + gx[1]) / 2), round((gy[0] + gy[1]) / 2)
    gx, gy = gap(x, y, "x"), gap(x, y, "y")
    if gx is None or gy is None:  # the refined centre fell on ring colour (a line through the hole)
        return None
    return {"x_px": (gx[0] + gx[1]) / 2, "y_px": (gy[0] + gy[1]) / 2,
            "hole_w": gx[1] - gx[0] + 1, "hole_h": gy[1] - gy[0] + 1}


def colour_runs(im, panel, pos, palette, along="y", min_len=3, tol=40):
    """The runs of each palette colour along one column (`along` 'y', `pos` the
    column) or row ('x'): the segments of a stacked bar, or the bars a lane
    crosses. Each run: label, start, end (inclusive), length. Pixels farther
    than `tol` from every palette colour break a run."""
    px = im.load()
    inner = panel.interior(3)
    if along == "y":
        seq = [(y, px[pos, y]) for y in range(inner.y0, inner.y1 + 1)]
    else:
        seq = [(x, px[x, pos]) for x in range(inner.x0, inner.x1 + 1)]
    labels = []
    for _, p in seq:
        k = min(palette, key=lambda k: rgb_dist(palette[k], p))
        labels.append(k if rgb_dist(palette[k], p) <= tol else None)
    out, start = [], 0
    for i in range(1, len(labels) + 1):
        if i == len(labels) or labels[i] != labels[start]:
            if labels[start] is not None and i - start >= min_len:
                out.append({"label": labels[start], "start": seq[start][0], "end": seq[i - 1][0], "length": i - start})
            start = i
    return out


def group_by(items, key, tol):
    """Group items whose `key` values agree within `tol`, in key order: the dots
    of one category row, the bars of one column. Returns lists of items."""
    groups = []
    for it in sorted(items, key=key):
        if groups and abs(key(it) - key(groups[-1][-1])) <= tol:
            groups[-1].append(it)
        else:
            groups.append([it])
    return groups


def read_tsv(path):
    """Rows of a tab-separated table as dicts of strings."""
    import csv
    with open(path) as f:
        return list(csv.DictReader(f, delimiter="\t"))


def summarize(path):
    im = load(path)
    panels, strips, marks = find_panels(im)
    out = {"size": im.size, "background": background(im), "panels": [],
           "strips": [s.as_dict() for s in strips], "marks": [m.as_dict() for m in marks]}
    for p in panels:
        out["panels"].append({**p.as_dict(),
                              "y_gridlines": gridlines(im, p, "y"),
                              "x_gridlines": gridlines(im, p, "x")})
    return out


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "panels":
        print(json.dumps(summarize(sys.argv[2]), indent=1))
    else:
        print(__doc__)
        sys.exit(2)
