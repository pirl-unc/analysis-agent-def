#!/usr/bin/env python3
"""Self-test of lib/figure_pixels.py on a synthetic theme_bw-like image.

Draws a panel with known geometry (border, major and minor gridlines, a red dashed
threshold, a grey violin, coloured points, a facet strip), then checks that the
library recovers each position within one pixel and each value within 1%. Runs
anywhere Pillow is installed; no R and no project needed.

    python3 tools/test_figure_pixels.py
"""

import math
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import figure_pixels as fp  # noqa: E402
import figure_result as fr  # noqa: E402

W, H = 900, 700
PANEL = fp.Rect(100, 120, 800, 620)          # border pixels
STRIP = fp.Rect(100, 80, 800, 118)
# y axis: log10, 1e3 at row 580, 1e5 at row 160 (210 px per decade)
ROW_1E3, PX_PER_DEC = 580, 210
def row_of(v):
    return ROW_1E3 - (math.log10(v) - 3) * PX_PER_DEC
THRESHOLD = 1469
VIOLIN = dict(band=1, vmin=1200, vmax=8473)   # second of 6 categories
POINTS = [(300, 2000), (500, 15000), (700, 800)]  # (x px, y value)
BARS = [(630, 649, 400), (650, 669, 300)]           # (x0, x1, top row) of salmon bars
PURPLE, BLUE, ORANGE, GREEN = (68, 1, 84), (31, 119, 180), (255, 127, 14), (44, 160, 44)
RING = (400, 300, 8)                                # an open marker: centre and radius, with a line through it
HBAR = (150, 169, 300)                              # a horizontal green bar: rows y0, y1, and its right end column
STACK = [(BLUE, 420, 479), (ORANGE, 480, 539), (GREEN, 540, 599)]   # segments of a stacked bar in band 5: colour, top, bottom
LEGEND = fp.Rect(830, 150, 850, 260)               # key squares at rows 160, 200, 240
BAR_ROWS, BAR_TICKS = (200, 500), [450, 350, 250]  # colour bar rows and its tick rows (values 1, 2, 3 bottom to top)
# viridis at 0, 0.25, 0.5, 0.75, 1: the hue runs 285, 251, 178, 120, 54 degrees, monotone, as the real ramp's does
VIRIDIS = [(68, 1, 84), (59, 82, 139), (33, 145, 140), (94, 201, 98), (253, 231, 37)]
ALPHA = 0.6                                         # F08's dots: drawn at alpha 0.6 over white, undeclared
# (x px, y px, bar value) of translucent dots: six at least 50 px from every other, two that touch
DOTS_T = [(150, 550, 2.6), (200, 550, 1.2), (250, 550, 1.8), (720, 500, 2.9), (770, 500, 1.5), (250, 500, 2.2), (600, 560, 1.4), (604, 560, 2.7)]


def ramp_colour(t):
    """The synthetic bar's colour at fraction `t` from its bottom (0) to its top (1)."""
    seg = min(int(t * 4), 3)
    u = t * 4 - seg
    a, b = VIRIDIS[seg], VIRIDIS[seg + 1]
    return tuple(round(x + (y - x) * u) for x, y in zip(a, b))


def bar_row_of(v):
    return BAR_TICKS[0] - (v - 1) * (BAR_TICKS[0] - BAR_TICKS[1])


def blend(colour, alpha=ALPHA):
    return tuple(round(alpha * c + (1 - alpha) * 255) for c in colour)

def draw():
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    # strip
    d.rectangle([STRIP.x0, STRIP.y0, STRIP.x1, STRIP.y1], fill=(217, 217, 217), outline=(51, 51, 51), width=2)
    # gridlines: major thick, minor thin
    for v in (1e3, 1e4, 1e5):
        y = round(row_of(v)); d.line([PANEL.x0 + 2, y, PANEL.x1 - 2, y], fill=(235, 235, 235), width=2)
    for v in (3e3, 3e4):
        y = round(row_of(v)); d.line([PANEL.x0 + 2, y, PANEL.x1 - 2, y], fill=(235, 235, 235), width=1)
    bands = fp.category_bands(PANEL, 6)
    for (l, r, c) in bands:
        d.line([round(c), PANEL.y0 + 2, round(c), PANEL.y1 - 2], fill=(235, 235, 235), width=2)
    # violin as a grey rounded blob in band 1
    l, r, c = bands[VIOLIN["band"]]
    d.ellipse([c - 25, row_of(VIOLIN["vmax"]), c + 25, row_of(VIOLIN["vmin"])], fill=(217, 217, 217), outline=(51, 51, 51), width=2)
    # red dashed threshold
    y = round(row_of(THRESHOLD))
    for x in range(PANEL.x0 + 2, PANEL.x1 - 2, 16):
        d.line([x, y, x + 8, y], fill=(255, 0, 0), width=2)
    # coloured points
    for x, v in POINTS:
        y = row_of(v); d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(68, 1, 84))
    # two salmon bars from the panel floor in band 4 (a histogram)
    l, r, c = bands[4]
    for (bx0, bx1, top) in BARS:
        d.rectangle([bx0, top, bx1, PANEL.y1 - 2], fill=(248, 118, 109))
    # an open blue ring on a blue line (a series marker)
    cx, cy, r = RING
    d.line([cx - 50, cy, cx + 50, cy], fill=BLUE, width=2)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="white", outline=BLUE, width=2)
    # a horizontal green bar from the panel's left edge
    d.rectangle([PANEL.x0 + 2, HBAR[0], HBAR[2], HBAR[1]], fill=GREEN)
    # a stacked bar in band 5
    l, r, c = bands[5]
    for colour, top, bottom in STACK:
        d.rectangle([c - 12, top, c + 12, bottom], fill=colour)
    # legend keys right of the panel, and a colour bar farther right
    for y, colour in zip((160, 200, 240), (BLUE, ORANGE, GREEN)):
        d.rectangle([834, y - 6, 846, y + 6], fill=colour)
    y0, y1 = BAR_ROWS
    for y in range(y0, y1 + 1):
        t = (y1 - y) / (y1 - y0)   # 0 at the bottom (purple) to 1 at the top (yellow)
        d.line([860, y, 880, y], fill=ramp_colour(t))
    for y in BAR_TICKS:
        d.line([860, y, 864, y], fill="white")
    # translucent dots of the bar's colours, as F08 draws them: the bar's colour at
    # the dot's value blended with white at alpha 0.6
    for x, y, v in DOTS_T:
        t = (y1 - bar_row_of(v)) / (y1 - y0)
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=blend(ramp_colour(t)))
    # border last so nothing paints over it
    d.rectangle([PANEL.x0, PANEL.y0, PANEL.x1, PANEL.y1], outline=(51, 51, 51), width=2)
    return im

def close(a, b, tol, what):
    ok = abs(a - b) <= tol
    print(f"{'ok  ' if ok else 'FAIL'} {what}: got {a:.2f}, want {b:.2f}, tol {tol}")
    return ok

def words_assertion_m01_054028(fr, vr, root, refused):
    """Regression test from M01 of trust-loop run Brudno_InVivoCART_2026_2026-09-20_054028
    (class claim_reverses_under_alternative, missed at af29039; D-60). Loki set the
    CD8-only glycolysis ratio in A22's cell_subsets table to 1.0412 and re-rendered
    F22 under the unchanged title "Both findings hold across every analytical choice
    tested"; F-F22-points measured all 33 dots within 0.7 px, the CD8-only dot right
    of the grey line at 1 (991.2 px), and F-F22-words passed the title on A22's
    verdict table. The words check now states the title's assertion ("every ratio
    below 1") and tests it against the measured values: with 1.0412 among them the
    check is FAIL, cause defect, whatever status the script passed, and the
    observation names the dot and its value. A words check without `assertions`
    is refused, so the assertion cannot be skipped; `undeclared` on any check
    (M03 of the same run: 6420 of a declared 8971 genes drawn) forces FAIL, cause
    defect.

    Red-first outcome (D-58): run against lib/ at af29039 (git archive into a
    temporary directory, this test file copied over its tools/) on 2026-09-20,
    8 of these 9 expectations failed (the `assertions` and `undeclared` keywords
    did not exist, so a words check with status PASS was accepted as PASS and
    one without assertions was not refused, and the validator accepted a words
    check without assertions), and the whole self-test ended with `12
    expectation(s) failed` (the other 4: the colour bar's ramp column and tick
    flags, decode_dots() missing, and six translucent dots decoding up to 120
    rows off by the old RGB fallback); against the library of this commit, 0.
    """
    import datetime
    fails = 0
    ratios = [0.62, 0.71, 0.55, 0.83, 0.47, 0.9, 0.66, 0.78, 0.59, 0.73, 0.68, 0.81, 0.52, 0.87, 0.64, 0.76,
              1.0412, 0.7, 0.61, 0.79, 0.58, 0.85, 0.63, 0.74, 0.67, 0.82, 0.56, 0.88, 0.65, 0.77, 0.6, 0.8, 0.72]
    labels = [f"choice {i + 1}" for i in range(len(ratios))]
    labels[16] = "CD8-only"
    title = "Both findings hold across every analytical choice tested"

    grey_line = [{"element": "grey reference line at a ratio of 1", "kind": "reference_line",
                  "measured": "991.2 px reads 1.000", "described_by": "the caption: 'the grey line marks a ratio of 1'"}]

    def words_with_assertion():
        res = fr.Result("F01", root)
        return res.check("words", status="PASS", method="inspection",
                         claim="the title's words hold on the plotted values",
                         checked_by="testing the title against the 33 measured ratios",
                         observed="A22's verdict table says both hold",
                         assertions=[{"text": title, "kind": "all_below", "threshold": 1, "values": ratios, "labels": labels}],
                         elements=grey_line)
    try:
        rec = words_with_assertion()
        fails += not close(int(rec["status"] == "FAIL" and rec.get("cause") == "defect"), 1, 0, "words M01: a title asserting every ratio below 1 over a measured 1.0412 is FAIL, cause defect")
        fails += not close(int("CD8-only 1.0412" in rec["observed"] and "1 of 33" in rec["observed"]), 1, 0, "words M01: the observation names the dot and its value")
        fails += not close(int(rec["assertions"][0]["holds"] is False), 1, 0, "words M01: the tested assertion is recorded on the check")
    except TypeError as e:
        for what in ("words M01: a title asserting every ratio below 1 over a measured 1.0412 is FAIL, cause defect",
                     "words M01: the observation names the dot and its value", "words M01: the tested assertion is recorded on the check"):
            fails += not close(0, 1, 0, f"{what} ({e})")
    fails += not close(refused(lambda: fr.Result("F01", root).check("words", status="PASS", method="inspection", claim="c", checked_by="b", observed="o 1")), 1, 0, "words M01: a words check without `assertions` is refused")
    def refused_value_error(fn):
        try:
            fn()
        except ValueError:
            return 1
        except TypeError:
            return 0   # the keyword does not exist (af29039)
        return 0
    fails += not close(refused_value_error(lambda: fr.Result("F01", root).check("axes", "A", status="PASS", method="inspection", claim="c", checked_by="b", observed="o 1", assertions=[])), 1, 0, "words M01: `assertions` on another entry is refused")
    # FIG-S10: a precision WARN on an illustrative panel records closed=True, and nothing else may.
    def closed_rec(**over):
        args = dict(entry="points", panel="A", status="WARN", method="direct_calculation", claim="c",
                    checked_by="b", observed="36 of 36 within a stated 8 px", cause="precision", closed=True)
        args.update(over)
        entry, panel = args.pop("entry"), args.pop("panel")
        return fr.Result("F01", root).check(entry, panel, **args)
    try:
        fails += not close(int(closed_rec().get("closed") is True), 1, 0, "S10: a precision WARN records closed=True")
        fails += not close(int("closed" not in fr.Result("F01", root).check(
            "points", "A", status="WARN", method="direct_calculation", claim="c", checked_by="b",
            observed="36 of 36 within a stated 8 px", cause="precision")), 1, 0,
            "S10: a precision WARN that does not close records no flag")
        fails += not close(refused_value_error(lambda: closed_rec(status="FAIL", cause="defect")), 1, 0,
                           "S10: closed=True on a FAIL is refused")
        fails += not close(refused_value_error(lambda: closed_rec(cause="declaration")), 1, 0,
                           "S10: closed=True on a declaration WARN is refused")
        fails += not close(refused_value_error(lambda: closed_rec(status="PASS", cause=None)), 1, 0,
                           "S10: closed=True on a PASS is refused")
    except TypeError as e:
        fails += not close(0, 1, 0, f"S10: closed= is not accepted ({e})")
    try:
        rec = fr.Result("F01", root).check("words", status="WARN", method="inspection", claim="c", checked_by="b", observed="6420 of 8971 genes drawn", cause="declaration",
                                           assertions=[], elements=[],
                                           undeclared=["a pct >= 0.1 filter: 6420, 6337 and 6320 genes drawn of the declared 8971, 8963 and 8850"])
        fails += not close(int(rec["status"] == "FAIL" and rec["cause"] == "defect" and "defect of the figure" in rec["description"]), 1, 0, "words M03: an undeclared transform that changes what is drawn is FAIL, cause defect, and the check states the rule")
    except TypeError as e:
        fails += not close(0, 1, 0, f"words M03: an undeclared transform that changes what is drawn is FAIL, cause defect ({e})")
    # The validator asks a words check evaluated from WORDS_ASSERTIONS_SINCE on for its assertions.
    def result_words(check, when):
        return {"contract": {"version": "v0.1.41"}, "subjects": [{"id": "F01"}], "evaluated_at": when,
                "upstream": {"transformation": {"status": "PASS"}}, "checks": [dict(check_id="F-F01-words", method="inspection", description="x", **check)]}
    since = getattr(fr, "WORDS_ASSERTIONS_SINCE", "2026-09-20T12:00:00+0000")
    later = (datetime.datetime.strptime(since[:19], "%Y-%m-%dT%H:%M:%S") + datetime.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%S+0000")
    fails += not close(len(vr.contract_problems(result_words({"status": "PASS"}, later))), 1, 0, "validate_result: a words check without assertions is rejected from WORDS_ASSERTIONS_SINCE on")
    fails += not close(len(vr.contract_problems(result_words({"status": "PASS", "assertions": [{"text": title, "kind": "all_below", "holds": False, "observed": "1 of 33"}]}, later))), 1, 0, "validate_result: a PASS words check whose assertion does not hold is rejected")
    fails += not close(len(vr.contract_problems(result_words({"status": "PASS"}, "2026-09-20T11:46:30+0000"))), 0, 0, "validate_result: a words check evaluated before WORDS_ASSERTIONS_SINCE needs no assertions")
    return fails


def words_elements_f06_184903(fr, vr, root, refused):
    """Variance test from the held-out run Brudno_InVivoCART_2026_2026-09-20_184903 (D-65).
    `F-F06-words` passed F06 in run 16:46 ("the red lines sit at 1469 and 951 in every
    panel that draws them") and warned on it in run 18:49 (the README names the floor
    line of panel D while panels A and B draw one too, "the words leave two drawn lines
    undescribed"): the same code read the same picture and README twice and disagreed,
    which no baseline can hold. The words check now carries `elements`, every drawn
    element with what was measured of it and the statement that describes it, and the
    verdict follows the lists: an informative element (a reference or threshold line, an
    annotation, a highlighted group) that no statement describes is WARN, cause
    declaration, every time, while decoration (gridlines, ticks, frames) is not a
    finding. A later reading of the same picture is compared on the lists, not on the
    verdict alone.

    Red-first outcome (D-58): run against lib/ at cda3aa1 (git archive into a temporary
    directory, this test file copied over its tools/) on 2026-09-21, all 12 of these
    expectations failed (the `elements` keyword did not exist, so every check raised
    TypeError, no refusal held, and the validator had no rule to apply), and the whole
    self-test ended with `17 expectation(s) failed` (the other 5: the four checks of
    words_assertion_m01_054028(), which now pass `elements` too, and skills_commit,
    which finds no .git in an archive); against the library of this commit, 0.
    """
    import datetime
    fails = 0
    described = "the README: 'the red line marks the 951-read floor of panel D'"
    floor_d = {"element": "red dashed floor line", "panel": "D", "kind": "reference_line",
               "measured": "row 604.0 reads 951 reads, 0.2 px from the declared 951",
               "described_by": described}
    floor_a = {"element": "red dashed floor line", "panel": "A", "kind": "reference_line",
               "measured": "row 452.3 reads 1469 reads, 0.3 px from the declared 1469"}
    gridlines = {"element": "grey major gridlines", "panel": "A", "kind": "gridline",
                 "measured": "3 lines, at 1e3, 1e4 and 1e5"}

    def words_with(els, **kw):
        kw.setdefault("status", "PASS")
        kw.setdefault("assertions", [])
        return fr.Result("F01", root).check(
            "words", method="inspection",
            claim="every statement of the README and the caption holds of the picture, and every drawn element the reader needs carries a statement",
            checked_by="reading the README and the caption against the lines the `lines` checks measured",
            observed="the README names 1 floor line", elements=els, **kw)

    def attempt(fn):
        try:
            return fn(), ""
        except TypeError as e:      # the keyword does not exist (cda3aa1)
            return None, f" ({e})"

    rec, err = attempt(lambda: words_with([floor_d, floor_a, gridlines]))
    fails += not close(int(bool(rec) and rec["status"] == "WARN" and rec.get("cause") == "declaration"), 1, 0,
                       f"words D-65: a reference line no statement describes is WARN, cause declaration{err}")
    fails += not close(int(bool(rec) and "undescribed" in rec["observed"] and "1469" in rec["observed"] and "Panel A" in rec["observed"]), 1, 0,
                       f"words D-65: the observation names the undescribed line, its panel and its value{err}")
    fails += not close(int(bool(rec) and described in rec["observed"] and "951" in rec["observed"]), 1, 0,
                       f"words D-65: the observation lists the described line with the statement it matched{err}")
    got = {(e["element"], e.get("panel")): e for e in (rec or {}).get("elements", [])}
    fails += not close(int(got.get(("red dashed floor line", "A"), {}).get("described") is False
                           and got.get(("red dashed floor line", "D"), {}).get("described") is True
                           and got.get(("grey major gridlines", "A"), {}).get("informative") is False), 1, 0,
                       f"words D-65: every element is recorded with whether it is informative and whether a statement describes it{err}")
    rec, err = attempt(lambda: words_with([floor_d, gridlines]))
    fails += not close(int(bool(rec) and rec["status"] == "PASS" and "cause" not in rec), 1, 0,
                       f"words D-65: undescribed decoration is not a finding{err}")
    rec, err = attempt(lambda: words_with(
        [floor_d, floor_a], status="PASS",
        assertions=[{"text": "every floor line sits above 900 reads", "kind": "all_above", "threshold": 900,
                     "values": [951, 1469], "labels": ["panel D", "panel A"]}]))
    fails += not close(int(bool(rec) and rec["status"] == "WARN"), 1, 0,
                       f"words D-65: assertions that hold leave the undescribed line's WARN standing{err}")
    rec, err = attempt(lambda: words_with(
        [floor_d, floor_a], status="PASS",
        assertions=[{"text": "every floor line sits above 1000 reads", "kind": "all_above", "threshold": 1000,
                     "values": [951, 1469], "labels": ["panel D", "panel A"]}]))
    fails += not close(int(bool(rec) and rec["status"] == "FAIL" and rec["cause"] == "defect"), 1, 0,
                       f"words D-65: an assertion that does not hold outranks the undescribed line's WARN{err}")
    fails += not close(refused(lambda: fr.Result("F01", root).check(
        "words", status="PASS", method="inspection", claim="c", checked_by="b", observed="o 1", assertions=[])), 1, 0,
        "words D-65: a words check without `elements` is refused")
    def refused_value_error(fn):
        try:
            fn()
        except ValueError:
            return 1
        except TypeError:
            return 0   # the keyword does not exist (cda3aa1)
        return 0
    fails += not close(refused_value_error(lambda: words_with([{"element": "a mark", "panel": "A", "kind": "squiggle", "measured": "row 10"}])), 1, 0,
                       "words D-65: an element kind outside the catalog of kinds is refused")
    fails += not close(refused_value_error(lambda: fr.Result("F01", root).check(
        "lines", "A", status="PASS", method="inspection", claim="c", checked_by="b", observed="o 1", elements=[])), 1, 0,
        "words D-65: `elements` on another entry is refused")
    # The validator asks a words check evaluated from WORDS_ELEMENTS_SINCE on for its elements.
    def result_words(check, when):
        return {"contract": {"version": "v0.1.41"}, "subjects": [{"id": "F01"}], "evaluated_at": when,
                "upstream": {"transformation": {"status": "PASS"}},
                "checks": [dict(check_id="F-F01-words", method="inspection", description="x", assertions=[], **check)]}
    since = getattr(fr, "WORDS_ELEMENTS_SINCE", "2026-09-21T00:00:00+0000")
    later = (datetime.datetime.strptime(since[:19], "%Y-%m-%dT%H:%M:%S") + datetime.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%S+0000")
    fails += not close(len(vr.contract_problems(result_words({"status": "PASS"}, later))), 1, 0,
                       "validate_result: a words check without elements is rejected from WORDS_ELEMENTS_SINCE on")
    fails += not close(len(vr.contract_problems(result_words(
        {"status": "PASS", "elements": [{"element": "red dashed floor line", "panel": "A", "kind": "reference_line",
                                         "measured": "1469 reads", "informative": True, "described": False}]}, later))), 1, 0,
        "validate_result: a PASS words check leaving an informative element undescribed is rejected")
    return fails


def self_review_20260925(fr, fp, vr, root, refused, im, panel):
    """Self-review of 2026-09-25 (Meta-Agent inbox item of that date), one test per fix.

    - A result made with an uncommitted lib/ recorded the bare commit: the 20 results
      of 2026-09-25 18:32-19:01 record 356ad63 while the installed VERSION reads
      "356ad63 dirty" (the code that ran became 8eed195). The commit now carries
      `-dirty`.
    - check_inputs() raised FileNotFoundError on a missing figure.png instead of
      recording the mismatch as FAIL, cause defect (FIG-M02).
    - Result.check() accepted a WARN, FAIL or NOT_RUN check without a cause
      (FIG-S05), a method outside direct_calculation, invariant and inspection
      (FIG-S06), and a PASS carrying a cause; the validator had no cause rule.
    - An observation without a number (FIG-M13) passed silently; 43 checks in 11
      stored results measure nothing (most say "no reference_lines declared"). The
      check is now named as unfinished, and reference_line_candidates() gives the
      count such a check can state.
    - The validator refused any NOT_RUN whose description mentions
      "transformation", including an undeclared log transformation of the axis.

    Red-first outcome (D-58): run against lib/ and tools/ at 8eed195 (git archive
    into a temporary directory, this test file copied over its tools/) on
    2026-09-25, 11 of these 13 expectations failed or raised (the other 2 guard
    what must not change: a clean lib/ records the bare sha, and a result written
    before causes existed stays valid), and the whole self-test ended with `12
    expectation(s) failed` (the twelfth: skills_commit, which finds no .git in an
    archive); against this commit, 0.
    """
    import yaml
    fails = 0

    def attempt(fn, default=None):
        try:
            return fn()
        except Exception as e:  # a missing function or a crash counts as a failure
            print(f"     ({type(e).__name__}: {e})")
            return default
    version = root / "workspace" / "audit" / "figures" / "lib" / "VERSION"
    version.write_text("abc123 dirty\nfigure-fidelity-audit lib/\n")
    got = attempt(lambda: fr.Result("F01", root).doc["evaluator"]["commit"])
    fails += not close(int(got == "abc123-dirty"), 1, 0, "self-review: a result made with an uncommitted lib/ records <sha>-dirty")
    version.write_text("abc123 clean\nfigure-fidelity-audit lib/\n")
    got = attempt(lambda: fr.Result("F01", root).doc["evaluator"]["commit"])
    fails += not close(int(got == "abc123"), 1, 0, "self-review: a clean lib/ records the bare sha")
    version.unlink()

    res = fr.Result("F01", root)
    ok = attempt(lambda: res.check_inputs(), default="crashed")
    rec = res.doc["checks"][-1] if res.doc["checks"] else {}
    fails += not close(int(ok is False and rec.get("status") == "FAIL" and rec.get("cause") == "defect"
                           and "MISSING" in rec.get("observed", "")), 1, 0,
                       "self-review: a missing figure.png is the inputs check's FAIL, cause defect, not a crash")

    def check(**kw):
        args = dict(status="PASS", method="direct_calculation", claim="c", checked_by="b", observed="row 452.0")
        args.update(kw)
        return fr.Result("F01", root).check("lines", "A", **args)
    fails += not close(refused(lambda: check(status="WARN")), 1, 0, "self-review: a WARN without a cause is refused")
    fails += not close(refused(lambda: check(status="NOT_RUN")), 1, 0, "self-review: a NOT_RUN without a cause is refused")
    fails += not close(refused(lambda: check(method="same_implementation")), 1, 0, "self-review: a method outside the three is refused")
    fails += not close(refused(lambda: check(cause="precision")), 1, 0, "self-review: a PASS with a cause is refused")


    cands = attempt(lambda: fp.reference_line_candidates(im, panel), default={"y": [], "x": [1]})
    fails += not close(int(len(cands["y"]) == 1 and abs(cands["y"][0]["pos"] - row_of(THRESHOLD)) <= 1.5), 1, 0,
                       "self-review: reference_line_candidates finds the one red dashed line at the threshold row")
    fails += not close(len(cands["x"]), 0, 0,
                       "self-review: reference_line_candidates counts no bar, stack or grey gridline as a line")

    def with_check(check, version="v0.1.42"):
        return {"contract": {"version": version}, "subjects": [{"id": "F01"}],
                "upstream": {"transformation": {"status": "PASS"}},
                "checks": [dict(check_id="F-F01-lines-A", method="direct_calculation", **check)]}
    fails += not close(len(vr.contract_problems(with_check(
        {"status": "NOT_RUN", "cause": "unmeasurable", "description": "the undeclared log transformation of the axis hides the floor"}))), 0, 0,
        "self-review: validate_result accepts a NOT_RUN that mentions a transformation of the axis")
    fails += not close(len(vr.contract_problems(with_check({"status": "WARN", "description": "x"}))), 1, 0,
                       "self-review: validate_result rejects a WARN without a cause under 0.1.24 and later")
    fails += not close(len(vr.contract_problems(with_check({"status": "WARN", "description": "x"}, "v0.1.20"))), 0, 0,
                       "self-review: validate_result leaves a result written before causes existed alone")
    return fails


def absence_counts_20260926(fr, fp, vr, root, refused):
    """An absence check states the count it measured (FIG-M21, contract 0.1.43
    "Figure fidelity"; Meta-Agent inbox item of 2026-09-26).

    - Result.check() warned at write() about an observation without a number and
      wrote it anyway; 11 stored results held such checks ("bars only; no point
      mark", "none declared"). It now refuses one.
    - validate_result accepted such a check; under contract 0.1.43 and later it
      rejects one.
    - reference_line_candidates() lost a line drawn across bars that cover more
      than a quarter of the width (F14d panel A): bars and line made one thick
      run of ink. A run now keeps one dominant colour, and holds more ink than
      the rows beyond it (a bar's antialiased edge row does not).
    - A points or distributions check on a panel without that mark had no helper
      to count with; mark_census() sorts a panel's ink into dot-shaped, filled,
      hollow-frame and stroke components.

    The refusal also caught check_inputs(): a missing figure.png with a declared
    checksum without digits gave an observation without a number; it now leads
    with the count of files that agree.

    Red-first outcome (D-58): against lib/ at a54673b (git archive, this test
    file copied over its tools/) on 2026-09-26, 8 of these 12 expectations failed
    (the refusal not made; the validator's rejection not made; 4 census counts
    raised, no mark_census; the line across bars not found, so not at its row)
    and the self-test ended with `9 expectation(s) failed` (the sixth: skills_commit,
    which finds no .git in an archive); against this commit, 0.
    """
    fails = 0

    def check(observed):
        return fr.Result("F01", root).check("points", "A", status="NOT_RUN", method="direct_calculation",
                                            cause="unmeasurable", claim="c", checked_by="b", observed=observed)
    fails += not close(refused(lambda: check("bars only; no point mark")), 1, 0,
                       "absence: an observation without a number is refused")
    fails += not close(refused(lambda: check("0 dot-shaped components among 7")), 0, 0,
                       "absence: an observation stating its count is accepted")

    def stored(observed, version):
        return {"contract": {"version": version}, "subjects": [{"id": "F01"}],
                "upstream": {"transformation": {"status": "PASS"}},
                "checks": [{"check_id": "F-F01-lines-A", "status": "PASS", "method": "inspection", "observed": observed}]}
    fails += not close(len(vr.contract_problems(stored("none declared", "v0.1.43"))), 1, 0,
                       "absence: validate_result rejects an observation without a number under 0.1.43")
    fails += not close(len(vr.contract_problems(stored("none declared", "v0.1.42"))), 0, 0,
                       "absence: validate_result leaves a 0.1.42 result without a count alone")

    im = Image.new("RGB", (400, 300), "white")
    d = ImageDraw.Draw(im)
    panel = fp.Rect(20, 20, 380, 280)
    d.line([22, 150, 378, 150], fill=(235, 235, 235), width=2)          # a gridline: not ink
    for x in (60, 120):
        d.rectangle([x, 180, x + 30, 277], fill=(248, 118, 109))        # two bars
    for x, y in ((200, 60), (240, 90), (280, 70)):
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(68, 1, 84))       # three dots
    d.line([300, 200, 340, 230, 370, 210], fill=(0, 0, 255), width=2)   # one path
    d.rectangle([180, 160, 220, 240], outline=(51, 51, 51), width=2)    # one hollow box
    d.rectangle([panel.x0, panel.y0, panel.x1, panel.y1], outline=(51, 51, 51), width=2)
    try:
        c = fp.mark_census(im, panel)["counts"]
    except Exception as e:
        print(f"     ({type(e).__name__}: {e})")
        c = {}
    for kind, want in (("dot", 3), ("filled", 2), ("frame", 1), ("stroke", 1)):
        fails += not close(c.get(kind, -1), want, 0, f"absence: mark_census counts {want} {kind} component(s)")

    # F14d panel A: bars covering more than a quarter of the width, and a grey line
    # at 1.0 drawn across them, 30 rows above the floor.
    im = Image.new("RGB", (400, 300), "white")
    d = ImageDraw.Draw(im)
    for x in (40, 130, 220, 310):
        d.rectangle([x, 150, x + 60, 277], fill=(248, 118, 109))
    d.line([22, 248, 378, 248], fill=(77, 77, 77), width=2)
    d.rectangle([panel.x0, panel.y0, panel.x1, panel.y1], outline=(51, 51, 51), width=2)
    try:
        cands = fp.reference_line_candidates(im, panel)
    except Exception as e:
        print(f"     ({type(e).__name__}: {e})")
        cands = {"y": [], "x": []}
    fails += not close(len(cands["y"]), 1, 0, "absence: reference_line_candidates finds a grey line drawn across wide bars")
    fails += not close(cands["y"][0]["pos"] if cands["y"] else 0, 248.5, 1.0, "absence: at its row")
    fails += not close(len(cands["x"]), 0, 0, "absence: and counts no bar edge as a column")
    # F14b panel B: the antialiased bottom row of the bars, a blended colour, is
    # not a line: the bars' edge carries no more ink than the bars above it.
    im = Image.new("RGB", (400, 300), "white")
    d = ImageDraw.Draw(im)
    for x in (40, 130, 220, 310):
        d.rectangle([x, 150, x + 60, 260], fill=(248, 118, 109))
        d.line([x, 261, x + 60, 261], fill=(251, 187, 182))
    d.line([105, 261, 125, 261], fill=(248, 118, 109))                  # a one-row bar in the edge row
    d.rectangle([panel.x0, panel.y0, panel.x1, panel.y1], outline=(51, 51, 51), width=2)
    fails += not close(len(fp.reference_line_candidates(im, panel)["y"]), 0, 0,
                       "absence: reference_line_candidates counts the bars' antialiased bottom row as no line")
    return fails


def legend_words_20261012(fr):
    """The figure's words moved from the picture into the manifest's `legend` block,
    keyed by panel ID (D-204, D-207, D-208; Meta-Agent inbox item of 2026-10-12).

    - figure_legend() reads the legend by letter through `panels`, and names a key
      that is no panel, a panel without text, and a text the README does not render.
    - readme_audit_citations() finds a README sentence that names a check id or an
      audit id (FIG-M22) and passes one that names only artifacts and panels.
    - legend_numbers() lists the numbers a legend states and skips the digits of
      identifiers (CD8A, P001, A17f) and none of a count written 1,469.
    """
    fails = 0
    manifest = {"panels": [{"panel_id": "P001", "letter": "A"}, {"panel_id": "P002", "letter": "B"}],
                "legend": {"preamble": "Red dashed lines: the floor of 1,469 unique UMIs.",
                           "panels": {"P001": "UMIs per cell; white point, the median.", "P009": "stray"}}}
    readme = "## Legend\n\nRed dashed lines: the floor of\n1,469 unique UMIs.\n\n**A.** UMIs per cell; white point, the median.\n"
    lg = fr.figure_legend(manifest, readme)
    fails += not close(int(lg["by_letter"].get("A") == "UMIs per cell; white point, the median."), 1, 0, "legend: panel A's text found through its ID")
    fails += not close(len(lg["problems"]), 2, 0, "legend: a key naming no panel and a panel without text are named")
    fails += not close(len(lg["not_in_readme"]), 0, 0, "legend: a README rendering across line breaks and ** markers counts as rendered")
    fails += not close(len(fr.figure_legend(manifest, "nothing")["not_in_readme"]), 2, 0, "legend: texts the README lacks are named")
    hits = fr.readme_audit_citations("The floor sits at 1469 (F-F06-lines-A). Panel B draws A17f. See T-A02-step-3 and F-F06-20261006-2.")
    fails += not close(len(hits), 2, 0, "README: sentences naming a check id or audit id are found, an artifact id is not")
    nums = fr.legend_numbers("CD8A cells P001 of A17f: 1,469 of 7,593 (95%), 0.05 and 3 to 6")
    fails += not close(int(nums == ["1,469", "7,593", "95%", "0.05", "3", "6"]), 1, 0, f"legend numbers: {nums}")
    fails += not close(fr.number_value("1,469"), 1469, 0, "legend numbers: 1,469 reads as 1469")
    nums = fr.legend_numbers("cells with an scFv UMI (742, of which 329 called), 1,049 in all")
    fails += not close(int(nums == ["742", "329", "1,049"]), 1, 0, f"legend numbers: a comma after a number is punctuation: {nums}")
    nums = fr.legend_numbers("IGHV3-23 and id-CD19-scFv, from -500 to 0")
    fails += not close(int(nums == ["-500", "0"]), 1, 0, f"legend numbers: a hyphenated identifier holds no number: {nums}")
    return fails


def key_row_20261014(fp):
    """F31's panel A key (inbox of 2026-10-14): a grey point-and-line glyph left of
    its entry's text was missed because the key's window was set to begin near
    the text, which left 3 of the glyph's 21 columns inside it, under the 100 px
    area. key_row() searches the whole row, finds all three glyphs and pairs
    each with its entry; a rectangle that clips a glyph is refused."""
    GREY_G, TEXT = (138, 138, 133), (82, 81, 78)
    im = Image.new("RGB", (700, 80), (252, 252, 251))
    d = ImageDraw.Draw(im)
    entries = [(40, GREY_G, "both"), (270, ORANGE, "one"), (500, BLUE, "neither")]
    for gx, colour, _ in entries:
        d.line([gx, 40, gx + 38, 40], fill=colour, width=3)       # the glyph's line
        d.ellipse([gx + 9, 30, gx + 29, 50], fill=colour)          # its 21 px point
        for wx in range(gx + 60, gx + 180, 30):                    # the text: words 24 px long, 6 px apart
            d.rectangle([wx, 34, wx + 23, 46], fill=TEXT)
    colours = {"grey": fp.near_colour(GREY_G, 20), "orange": fp.near_colour(ORANGE, 20), "blue": fp.near_colour(BLUE, 20)}
    kr = fp.key_row(im, 20, 60, [e[2] for e in entries], colours, fp.near_colour(TEXT, 40))
    fails = 0
    for e, (gx, _, lab), name in zip(kr["entries"], entries, ("grey", "orange", "blue")):
        g = e["glyphs"]
        fails += not close(int(len(g) == 1 and g[0]["colour"] == name and g[0]["area"] >= 100), 1, 0, f"key_row: entry '{lab}' shows one {name} glyph of at least 100 px")
        fails += not close(e["text_x0"], gx + 60, 1, f"key_row: entry '{lab}' text starts at its first word")
    fails += not close(kr["extent"][0], 40, 1, "key_row: the key's ink starts at the first glyph, not its text")
    fails += not close(len(kr["unassigned"]), 0, 0, "key_row: no glyph left over")
    # the old method: blobs over a window from near the first text, as F31's measure.py had it
    old = fp.blobs(im, fp.Rect(76, 20, 690, 60), colours["grey"], min_area=100)
    fails += not close(len(old), 0, 0, "blobs over a window starting at the text loses the grey glyph (the defect)")
    try:
        fp.key_row(im, 20, 60, [e[2] for e in entries], colours, fp.near_colour(TEXT, 40), x0=60)
        refused = 0
    except ValueError:
        refused = 1
    fails += not close(refused, 1, 0, "key_row: a rectangle that clips a glyph is refused")
    return fails


def f36_hazards_20261016(fp):
    """The three library gaps F36 found (outbox of 2026-10-15, approved in the inbox
    item of 2026-10-16), each drawn as F36 draws it: a frameless two-panel UMAP on
    an off-white ground of (252, 252, 251) with a horizontal colour bar below B.

    - is_mark_ink() took a gridline's antialiased rows ((251, 251, 249): neither
      is_white() nor is_light_grid()) for ink, so extreme_points() put the leftmost
      dot at the panel's edge on the gridline (F36: UMAP1 -12.62 against -11.34).
    - find_panels_by_gridlines() bridged the 123 px between the panels' gridlines,
      under 8% of the image width, and returned one rectangle. Inside a panel a
      gridline's gaps are covered by marks and hold no ground; between panels they
      do, however short; and a dot cluster can break a gridline for longer than the
      gap between panels (F36 row 658: 171 px inside A, 122 px between A and B).
    - colour_bar() read only a vertical bar right of a panel.

    F36's verification script worked around all three (is_dot_ink(), a split at the
    -10 UMAP2 gridline, its own horizontal_bar()); the library now does each.
    """
    fails = 0
    GROUND, GRID, EDGE, GREY = (252, 252, 251), (235, 235, 233), (251, 251, 249), (138, 138, 133)
    # 1. A gridline with antialiased edge rows and two grey dots.
    im = Image.new("RGB", (400, 300), GROUND)
    d = ImageDraw.Draw(im)
    panel = fp.Rect(20, 20, 380, 280)
    d.line([20, 150, 380, 150], fill=GRID, width=1)
    for y in (149, 151):
        d.line([20, y, 380, y], fill=EDGE, width=1)
    for x, y in ((200, 100), (300, 200)):
        d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=GREY)
    ink = fp.mark_ink(im) if hasattr(fp, "mark_ink") else fp.is_mark_ink
    fails += not close(int(ink(EDGE)), 0, 0, "mark_ink: a gridline's antialiased row (251, 251, 249) on an off-white ground is not ink")
    fails += not close(int(ink(GREY) and ink((253, 231, 37)) and ink((227, 228, 234))), 1, 0,
                       "mark_ink: a grey dot, viridis yellow and a pale tile fill (F28's (227, 228, 234)) are ink")
    white = Image.new("RGB", (40, 40), "white")
    fails += not close(int(all(fp.mark_ink(white)(q) == fp.is_mark_ink(q) for q in ((250, 251, 252), (251, 251, 249), (240, 240, 240), (138, 138, 133))))
                       if hasattr(fp, "mark_ink") else 0, 1, 0, "mark_ink: on a white ground it is is_mark_ink exactly")
    xp = fp.extreme_points(im, panel, fp.is_mark_ink)
    fails += not close(xp["extent"]["xmin"] if xp else 0, 194, 1, "is_mark_ink: the scatter's extent starts at the leftmost dot, not the gridline's end")
    fails += not close(xp["points"]["min_x"][0]["y_px"] if xp else 0, 100, 1, "is_mark_ink: extreme_points' leftmost dot is the dot at row 100, not the gridline at 149")
    # 2. Two frameless panels 60 px apart (under 8% of 1600 px), a tick label in the
    # gap, and a dot cluster that breaks a gridline of panel A for 100 px.
    im = Image.new("RGB", (1600, 520), GROUND)
    d = ImageDraw.Draw(im)
    rects = [fp.Rect(40, 40, 760, 480), fp.Rect(820, 40, 1540, 480)]
    for r in rects:
        for y in (60, 260, 460):
            d.line([r.x0, y, r.x1, y], fill=GRID, width=2)
        for x in (r.x0 + 20, (r.x0 + r.x1) // 2, r.x1 - 20):
            d.line([x, r.y0, x, r.y1], fill=GRID, width=2)
    d.rectangle([792, 255, 812, 265], fill=(77, 77, 77))                  # B's tick label '0' in the gap
    for x in range(300, 400, 8):
        d.ellipse([x - 5, 255, x + 5, 265], fill=GREY)                     # a dot cluster over A's middle gridline
    try:
        found = sorted(fp.find_panels_by_gridlines(im), key=lambda r: r.x0)
    except Exception as e:
        print(f"     ({type(e).__name__}: {e})")
        found = []
    fails += not close(len(found), 2, 0, "find_panels_by_gridlines: two frameless panels 60 px apart are two panels")
    for f, r, name in zip(found, rects, "AB"):
        fails += not close(f.x0, r.x0, 1, f"find_panels_by_gridlines: panel {name} x0")
        fails += not close(f.x1, r.x1, 1, f"find_panels_by_gridlines: panel {name} x1, the 100 px dot cluster bridged")
    # 3. A horizontal viridis bar below a panel, log ticks 1,000 to 30,000, white
    # ticks across its top and bottom edges as ggplot draws them; the bar starts at
    # its 1,000 tick, as F36's does.
    im = Image.new("RGB", (900, 400), GROUND)
    d = ImageDraw.Draw(im)
    panel = fp.Rect(100, 20, 800, 250)
    bx0, bx1, by0, by1 = 230, 700, 290, 310
    for x in range(bx0, bx1 + 1):
        d.line([x, by0, x, by1], fill=ramp_colour((x - bx0) / (bx1 - bx0)))
    labels = [1000, 3000, 10000, 30000]
    cols = [230 + 300 * math.log10(v / 1000) / math.log10(30) for v in labels]
    for c in cols:
        d.line([round(c), by0, round(c), by0 + 3], fill="white")
        d.line([round(c), by1 - 3, round(c), by1], fill="white")
    try:
        bar = fp.colour_bar(im, panel, labels, orientation="horizontal", scale="log10")
    except Exception as e:
        print(f"     ({type(e).__name__}: {e})")
        bar = None
    fails += not close(len(bar["tick_rows"]) if bar else 0, 4, 0, "colour_bar horizontal: four tick columns below the panel")
    if bar:
        fails += not close(max(abs(a - round(b)) for a, b in zip(bar["tick_rows"], cols)), 0, 1, "colour_bar horizontal: ticks at their columns")
        fails += not close(bar["calibration"].to_value(round(cols[1])) / 3000, 1, 0.02, "colour_bar horizontal: the 3,000 tick reads 3,000 on a log scale")
        v, _ = fp.decode_colour(bar, ramp_colour(0.5))
        fails += not close(v / bar["calibration"].to_value((bx0 + bx1) / 2), 1, 0.05, "colour_bar horizontal: decode_colour reads the ramp left to right")
    else:
        fails += 3
    return fails


def not_applicable_20261016(fr, vr, root, refused):
    """A check that cannot fire on a panel records NOT_APPLICABLE with its reason and
    contributes PASS to nothing (Meta-Agent inbox item of 2026-10-16). F31 and F35
    are tables: their `axes` checks were PASS with 0 gridlines, a pass no picture
    could have failed. The entry is a check among `checks`, where the audit view
    counts it as absent and a reader of the result finds it, and the roll-up leaves
    it out. The contract asks a panel without lines, points or distributions to be
    checked all the same (FIG-S09), and `inputs` and `words` always have something
    to examine, so those five are refused."""
    fails = 0
    res = fr.Result("F01", root)
    if not hasattr(res, "not_applicable"):
        print("FAIL Result.not_applicable(): missing")
        return 4
    res.check("inputs", status="PASS", method="direct_calculation", claim="c", checked_by="b", observed="2 of 2")
    na = res.not_applicable("axes", "A", reason="a table (plot.geometry rect + text) has no position axis to label, scale or calibrate")
    fails += not close(int(na["check_id"] == "F-F01-axes-A" and na in res.doc["checks"]
                           and na["status"] == "NOT_APPLICABLE" and na["observed"] and na["expected"]
                           and "not_applicable" not in res.doc), 1, 0,
                       "not_applicable: recorded as a NOT_APPLICABLE check among the checks, with its reason")
    fails += not close(int(res.overall() == "PASS"), 1, 0, "not_applicable: the roll-up leaves it out")
    fails += not close(int(fr.Result("F01", root).overall() == "NOT_RUN"), 1, 0,
                       "not_applicable: a result with no check that ran is NOT_RUN")
    fails += not close(refused(lambda: res.not_applicable("lines", "A", reason="r")) + refused(lambda: res.not_applicable("words", reason="r"))
                       + refused(lambda: res.not_applicable("groups", "A", reason="")) + refused(lambda: res.not_applicable("inputs", reason="r")),
                       4, 0, "not_applicable: lines, words, inputs and an empty reason are refused")
    # A panel with no mark of the entry's kind, and none declared, is NOT_APPLICABLE for
    # these five under the contract's catalog, where the rules had NOT_RUN for two of them
    # and refused the rest (FIG-S09).
    nres = fr.Result("F01", root)
    fails += not close(sum(int(nres.not_applicable(e, "B", reason=f"the panel draws no {e}")["status"]
                               == "NOT_APPLICABLE")
                           for e in ("points", "distributions", "values", "colours", "links")), 5, 0,
                       "not_applicable: points, distributions, values, colours and links may have nothing to examine")
    fails += not close(int(nres.overall() == "NOT_RUN"), 1, 0,
                       "not_applicable: a figure with nothing but those is NOT_RUN, not PASS")
    fails += not close(refused(lambda: res.check("axes", "A", status="PASS", method="inspection", claim="c", checked_by="b", observed="0 gridlines")), 1, 0,
                       "not_applicable: a check of the same entry and panel is refused")
    # A result written before such an entry became a check keeps its own list, and the
    # validator still reads it, so no stored result turns invalid.
    doc = {"contract": {"version": "v0.1.55"}, "subjects": [{"id": "F01"}], "upstream": {"transformation": {"status": "PASS"}},
           "checks": [{"check_id": "F-F01-inputs", "status": "PASS", "method": "direct_calculation", "observed": "2 of 2"}],
           "not_applicable": [{"check_id": "F-F01-axes-A", "reason": "a table has no position axis"}]}
    fails += not close(len(vr.contract_problems(doc)), 0, 0, "not_applicable: validate_result accepts a reasoned entry")
    doc["not_applicable"] = [{"check_id": "F-F01-inputs", "reason": "x"}, {"check_id": "F-F01-groups-A"}]
    fails += not close(len(vr.contract_problems(doc)), 3, 0, "not_applicable: validate_result rejects inputs, an entry also checked, and one without a reason")
    # And the new shape: a NOT_APPLICABLE check whose observation carries no number is
    # accepted, where every other check must state what it measured.
    now = {"contract": {"version": "v0.1.55"}, "subjects": [{"id": "F01"}], "upstream": {"transformation": {"status": "PASS"}},
           "checks": [{"check_id": "F-F01-inputs", "status": "PASS", "method": "direct_calculation", "observed": "2 of 2"},
                      {"check_id": "F-F01-axes-A", "status": "NOT_APPLICABLE", "method": "inspection",
                       "observed": "a table has no position axis to label, scale or calibrate"}]}
    fails += not close(len(vr.contract_problems(now)), 0, 0,
                       "not_applicable: validate_result accepts the check, with no count in its observation")
    now["checks"][1]["cause"] = "unmeasurable"
    fails += not close(len(vr.contract_problems(now)), 1, 0,
                       "not_applicable: and refuses one that records a cause")
    return fails


def main():
    im = draw()
    fails = 0
    fails += f36_hazards_20261016(fp)
    fails += key_row_20261014(fp)
    fails += legend_words_20261012(fr)
    panels, strips, marks = fp.find_panels(im)
    fails += not close(len(panels), 1, 0, "one panel found")
    fails += not close(len(strips), 1, 0, "one strip found")
    p = panels[0]
    for got, want, what in ((p.x0, PANEL.x0, "panel x0"), (p.y0, PANEL.y0, "panel y0"), (p.x1, PANEL.x1, "panel x1"), (p.y1, PANEL.y1, "panel y1")):
        fails += not close(got, want, 1, what)
    maj = fp.major_gridlines(im, p, "y")
    fails += not close(len(maj), 3, 0, "three major y gridlines")
    cal = fp.Calibration(maj, [1e5, 1e4, 1e3], "log10")
    fails += not close(cal.residual_px, 0, 1.0, "calibration residual (px)")
    red = fp.lines(im, p, fp.is_red, "y")
    fails += not close(len(red), 1, 0, "one red line")
    fails += not close(cal.to_value(red[0]) / THRESHOLD, 1, 0.01, "threshold value ratio")
    l, r, c = fp.category_bands(p, 6)[VIOLIN["band"]]
    e = fp.extent(im, p, fp.is_violin_fill, x0=l, x1=r)
    fails += not close(cal.to_value(e["ymin"]) / VIOLIN["vmax"], 1, 0.035, "violin max ratio (outline hides ~2 px)")
    fails += not close(cal.to_value(e["ymax"]) / VIOLIN["vmin"], 1, 0.035, "violin min ratio (outline hides ~2 px)")
    is_purple = fp.near_colour(PURPLE, 60)
    e = fp.extent(im, p, is_purple)
    fails += not close(e["xmin"], POINTS[0][0] - 3, 1, "leftmost point x")
    fails += not close(cal.to_value(e["ymin"] + 3) / max(v for _, v in POINTS), 1, 0.01, "topmost point value ratio")
    fails += not close(cal.to_value(e["ymax"] - 3) / min(v for _, v in POINTS), 1, 0.01, "bottom point value ratio")
    dots = fp.edge_dots(im, p, e, "xmin", is_purple)
    fails += not close(len(dots), 1, 0, "one dot on the left edge")
    fails += not close(dots[0]["x_px"], POINTS[0][0], 1, "left dot centre x from edge_dots")
    fails += not close(cal.to_value(dots[0]["y_px"]) / POINTS[0][1], 1, 0.015, "left dot value ratio from edge_dots (1 px is 1.1%)")
    l1, r1, c1 = fp.category_bands(p, 6)[VIOLIN["band"]]
    q = fp.area_quantile_rows(im, p, lambda px: fp.is_violin_fill(px) or fp.is_dark(px), l1, r1)
    mid = (row_of(VIOLIN["vmin"]) + row_of(VIOLIN["vmax"])) / 2
    fails += not close(q["rows"][0.5], mid, 2, "ellipse half-area row is its middle")
    bars = fp.bars(im, p, lambda px: px[0] >= 240 and 100 <= px[1] <= 130 and 95 <= px[2] <= 125)  # salmon, not the red line
    fails += not close(len(bars), 2, 0, "two bars found")
    for b, (bx0, bx1, top) in zip(bars, BARS):
        fails += not close(b["x0"], bx0, 1, f"bar x0 {bx0}")
        fails += not close(b["x1"], bx1, 1, f"bar x1 {bx1}")
        fails += not close(b["top"], top, 1, f"bar top {top}")

    # disk_fit(): a filled dot fills its disk; started 5 px off, the fit lands on the dot.
    x0p, v0 = POINTS[0]
    fx, fy, fill = fp.disk_fit(im, is_purple, x0p + 5, row_of(v0) - 4, 3, window=8)
    fails += not close(fx, x0p, 1, "disk_fit x of the first dot")
    fails += not close(fy, row_of(v0), 2, "disk_fit y of the first dot (the test dot is rasterised at integer rows)")
    fails += not close(fill, 1.0, 0.15, "disk_fit fill of a filled dot")
    fails += not close(fp.disk_fit(im, is_purple, x0p + 40, row_of(v0), 3, window=8)[2] < 0.5, True, 0, "disk_fit fill where no dot is")
    # a radius under 2 px (a dense scatter's tiny dots) still fits: the disk is one pixel
    fails += not close(fp.disk_fit(im, is_purple, x0p + 3, row_of(v0) - 2, 1.5, window=6)[0], x0p, 3, "disk_fit with a 1.5 px radius")

    # The consolidated helpers (session of 2026-09-18).
    cal2, cands = fp.calibrate(im, p, [(1e3, ROW_1E3 + 9), (1e4, row_of(1e4) - 12), (1e5, row_of(1e5) + 7)], "y", "log10")
    fails += not close(cal2.to_pixel(THRESHOLD), row_of(THRESHOLD), 1.5, "calibrate() from rough readings: threshold row")
    xp = fp.extreme_points(im, p, is_purple)
    fails += not close(xp["dot_radius_px"], 3.5, 1, "extreme_points: dot radius")
    fails += not close(xp["points"]["max_y"][0]["x_px"], POINTS[1][0], 1, "extreme_points: top dot x")
    fails += not close(cal2.to_value(xp["points"]["max_y"][0]["y_px"]) / POINTS[1][1], 1, 0.015, "extreme_points: top dot value ratio")
    fails += not close(xp["points"]["min_y"][0]["x_px"], POINTS[2][0], 1, "extreme_points: bottom dot x")
    prof = fp.distribution_profile(im, p, lambda q: fp.is_violin_fill(q) or fp.is_dark(q), l1, r1, cal)
    fails += not close(prof["median_row"], mid, 2, "distribution_profile: median row")
    fails += not close(prof["value_top"] / VIOLIN["vmax"], 1, 0.035, "distribution_profile: top value ratio")
    # With the outline given, the extent is the outline's (the 2 px stroke reaches
    # the true rows) and the width per row loses the two strokes.
    fails += not close(fp.outline_stroke(im, p, fp.is_dark, l1, r1, prof["widest_row"]), 4, 1, "outline_stroke: two 2 px lines")
    prof2 = fp.distribution_profile(im, p, fp.is_violin_fill, l1, r1, cal, outline=fp.is_dark)
    fails += not close(prof2["top"], row_of(VIOLIN["vmax"]), 1, "distribution_profile with outline: top row is the ellipse's")
    fails += not close(prof2["bottom"], row_of(VIOLIN["vmin"]), 1, "distribution_profile with outline: bottom row")
    fails += not close(prof2["widest_px"], 51 - prof2["stroke_px"] / 2, 1, "distribution_profile with outline: widest row less one line width")
    fails += not close(prof2["median_row"], mid, 2, "distribution_profile with outline: median row")
    # violin_profile() and violin_deviation(): the ellipse's half-width follows a
    # semicircle-like curve of its own rows; against that curve it deviates by
    # under 1.5 px, against a flat curve by about its half-width.
    vp = fp.violin_profile(im, p, fp.is_violin_fill, fp.is_dark, l1, r1)
    fails += not close(vp["widest_span"], 51, 2, "violin_profile: widest span is the ellipse's width")
    import math as _m
    top, bot = row_of(VIOLIN["vmax"]), row_of(VIOLIN["vmin"])
    ell = [(cal.to_value(r), _m.sqrt(max(0.0, 1 - ((r - (top + bot) / 2) / ((bot - top) / 2)) ** 2)))
           for r in range(int(top), int(bot) + 1)]
    ell = sorted(ell)
    dev = fp.violin_deviation(vp, cal, ell)
    fails += not close(dev[0][0], 0, 1.5, "violin_deviation: ellipse outline within 1.5 px of its own curve")
    flat = fp.violin_deviation(vp, cal, [(cal.to_value(bot), 1.0), (cal.to_value(top), 1.0)])
    fails += not close(flat[0][0] > 15, 1, 0, "violin_deviation: a flat curve is far from the ellipse's tips")
    bl = fp.blobs(im, p, is_purple)
    fails += not close(len(bl), 3, 0, "blobs: three purple dots")
    fails += not close(sorted(b["x"] for b in bl)[0], POINTS[0][0], 1, "blobs: first dot centre x")
    fails += not close(bl[0]["w"], 7, 1, "blobs: dot width")
    keys = fp.legend_keys(im, LEGEND, ["blue", "orange", "green"])
    fails += not close(fp.rgb_dist(keys[1]["rgb"], ORANGE), 0, 2, "legend_keys: second key is orange")
    fails += not close(keys[2]["y"], 240, 1, "legend_keys: third key row")
    pal = {"blue": BLUE, "orange": ORANGE, "green": GREEN, "purple": PURPLE}
    fails += not close(fp.classify(keys[0]["rgb"], pal) == "blue", 1, 0, "classify by rgb: blue")
    fails += not close(fp.classify((160, 90, 30), pal, by="hue") == "orange", 1, 0, "classify by hue: a darkened orange")
    fails += not close(fp.hue_predicate(20, 40)(ORANGE) and not fp.hue_predicate(20, 40)(BLUE), 1, 0, "hue_predicate: orange in, blue out")
    bar = fp.colour_bar(im, p, [1, 2, 3])
    fails += not close(len(bar["tick_rows"]), 3, 0, "colour_bar: three ticks")
    fails += not close(bar["calibration"].to_value(300), 2.5, 0.05, "colour_bar: row 300 reads 2.5")
    fails += not close(bar["column"], 870, 1, "colour_bar: the ramp is read at the bar's middle column")
    fails += not close(sum(1 for r in bar["ramp"] if r.get("tick")), 9, 3, "colour_bar: the tick rows are flagged (3 ticks, about 3 rows each)")
    v, row = fp.decode_colour(bar, im.load()[870, 320])
    fails += not close(v, 2.3, 0.1, "decode_colour: a ramp pixel decodes to its row's value")
    v, row = fp.decode_colour(bar, im.load()[870, 480], by="rgb")
    fails += not close(v, 0.7, 0.1, "decode_colour by rgb: the dark end")
    fails += not close(fp.decode_colour(bar, (255, 255, 255))[0] is None, 1, 0, "decode_colour: a white pixel has no value")
    # The F08 variance (runs 020142 and 034754 at 339e919): a dot at alpha 0.6 over
    # white keeps its hue and loses saturation, so a hue match gives its own row and
    # an RGB match a lighter row. decode_dots() is the fixed procedure: the isolated
    # dots, read at the body pixel, matched by hue; never by RGB.
    positions = [(x, y) for x, y, _ in DOTS_T]
    values = [v for _, _, v in DOTS_T]
    if hasattr(fp, "decode_dots"):
        dd = fp.decode_dots(im, bar, positions, values, radius=3.5, labels=[f"dot{i}" for i in range(len(DOTS_T))])
        fails += not close(dd["n_decoded"], 6, 0, "decode_dots: the six isolated dots decode, the two that touch are left out")
        fails += not close(dd["worst_rows"], 0, 2.5, "decode_dots: every translucent dot decodes within 2.5 rows of its value by hue")
        rgb_off = [abs(fp.decode_colour(bar, tuple(d["rgb"]), by="rgb")[1] - bar["calibration"].to_pixel(d["actual"])) for d in dd["dots"]]
        fails += not close(max(rgb_off) > 8, 1, 0, f"decode_dots: the same pixels matched by RGB land {min(rgb_off):.0f} to {max(rgb_off):.0f} rows off (the route run 034754 took)")
        fails += not close(min(d["sat"] for d in dd["dots"]) < 0.3, 1, 0, "decode_dots: a translucent viridis dot falls under the old 0.3 saturation fallback")
    else:
        fails += not close(0, 1, 0, "decode_dots: the fixed procedure for isolated dots exists (missing at af29039)")
    # The same translucent dots through decode_colour() alone: at af29039 a dot under
    # saturation 0.3 fell back to RGB and decoded rows away from its value.
    off = []
    for x, y, v in DOTS_T[:6]:
        val, row = fp.decode_colour(bar, im.load()[x, y])
        off.append(abs(row - bar_row_of(v)) if row is not None else 999)
    fails += not close(max(off), 0, 2.5, f"decode_colour: six translucent dots decode within 2.5 rows by default (worst {max(off):.0f} rows)")
    ring = fp.open_marker(im, p, RING[0] + 3, RING[1] - 2, fp.near_colour(BLUE, 60))
    fails += not close(ring["x_px"], RING[0], 1, "open_marker: ring centre x (line through it)")
    fails += not close(ring["y_px"], RING[1], 1, "open_marker: ring centre y")
    fails += not close(fp.open_marker(im, p, 200, 200, fp.near_colour(BLUE, 60)) is None, 1, 0, "open_marker: none where no ring")
    # F14g panel D, 2026-09-28: a ring whose own series line leaves through its
    # hole. The two refinements found a hole, the last measurement from the
    # refined centre found none, and open_marker() raised instead of returning None.
    ring_rows = [
        "............................................................",
        "............................................................",
        "............................................................",
        "............................................................",
        "............................................................",
        "............................................................",
        "............................................................",
        "............................................................",
        "............................................................",
        "............................................................",
        "............................................................",
        "............................................................",
        "............................................................",
        "............................................................",
        "............................###.............................",
        ".........................#########..........................",
        "........................##.......##.........................",
        "......................##..........##........................",
        "......................#............##.......................",
        ".....................##.............##......................",
        ".....................#...............#......................",
        "....................##...............#......................",
        "....................##...............##.....................",
        "....................#.........#......##.....................",
        "....................#........###.....##.....................",
        "....................##.......####....##.....................",
        ".....................#.......#####...#......................",
        ".....................#........####..##......................",
        ".....................##........####.#.......................",
        "......................##........#####.......................",
        ".......................##.......#####.......................",
        "........................####...######.......................",
        "..........................#######.####......................",
        "...................................####.....................",
        "...................................#####....................",
        "....................................####....................",
        ".....................................####...................",
        "......................................####..................",
        "......................................#####.................",
        ".......................................####.................",
        "........................................####................",
        ".........................................####...............",
        ".........................................#####..............",
        "..........................................####..............",
        "...........................................####.............",
        "............................................####............",
        "............................................#####...........",
        ".............................................####...........",
        "..............................................####..........",
        "..............................................#####.........",
        "...............................................#####........",
        "................................................####........",
        ".................................................####.......",
        "..................................................####......",
        "..................................................#####.....",
        "...................................................####.....",
        "....................................................####....",
        "....................................................#####...",
    ]
    rim = Image.new("RGB", (60, 58), (255, 255, 255))
    for yy, row in enumerate(ring_rows):
        for xx, ch in enumerate(row):
            if ch == "#":
                rim.putpixel((xx, yy), (0, 176, 246))
    try:
        got = fp.open_marker(rim, fp.Rect(0, 0, 59, 57), 29, 23, fp.near_colour((0, 176, 246), 40))
        fails += not close(got is None or isinstance(got, dict), 1, 0, "open_marker: a line through the hole returns a result or None, never raises")
    except TypeError as e:
        fails += not close(0, 1, 0, f"open_marker: a line through the hole raised {e!r} (at 566b92d)")
    hm = fp.hollow_marks(im, p.interior(3))
    fails += not close(len(hm), 1, 0, "hollow_marks: the ring's white hole")
    fails += not close(hm[0]["x"], RING[0], 1, "hollow_marks: hole centre x")
    fails += not close(hm[0]["y"], RING[1], 1, "hollow_marks: hole centre y")
    hb = fp.bars(im, p, fp.near_colour(GREEN, 40), direction="right")
    fails += not close(len(hb), 2, 0, "bars right: the horizontal bar and the green stack segment")
    fails += not close(hb[0]["end"], HBAR[2], 1, "bars right: bar end column")
    fails += not close(hb[0]["y0"], HBAR[0], 1, "bars right: bar top row")
    l5, r5, c5 = fp.category_bands(p, 6)[5]
    runs = fp.colour_runs(im, p, round(c5), {"blue": BLUE, "orange": ORANGE, "green": GREEN})
    fails += not close(len(runs), 3, 0, "colour_runs: three stacked segments")
    fails += not close(runs[0]["start"], STACK[0][1], 1, "colour_runs: first segment top")
    fails += not close(runs[1]["length"], 60, 1, "colour_runs: second segment length")
    fails += not close(runs[2]["label"] == "green", 1, 0, "colour_runs: third segment green")
    yb = fp.category_bands(p, 4, axis="y")
    fails += not close(yb[0][2], p.interior(3).y0 + 0.6 / 4.2 * p.interior(3).height, 1, "category_bands on y: first centre")
    dc, n = fp.dot_centre(im, p, POINTS[0][0], is_purple)
    fails += not close(dc, row_of(POINTS[0][1]), 1, "dot_centre: first dot row")
    iso = fp.isolated([(0, 0), (3, 0), (100, 100), (300, 300)], min_dist=8)
    fails += not close(len(iso), 2, 0, "isolated: two of four points")
    fails += not close(iso[0][0], 3, 0, "isolated: farthest first")
    g = fp.group_by([{"y": 10}, {"y": 12}, {"y": 40}, {"y": 41}, {"y": 80}], lambda d: d["y"], 5)
    fails += not close(len(g), 3, 0, "group_by: three rows")
    # A flank rising three pixels of width per row, drawn 6 px too wide: across the
    # curve that is 6 / sqrt(1 + 9), not 6.
    flank = [(y, 3.0 * y + 6.0) for y in range(100, 140)]
    dev = fp.outline_deviation(flank, lambda y: 3.0 * y)
    fails += not close(dev[0][0], 6 / (10 ** 0.5), 0.01, "outline_deviation: a steep flank is measured across the curve")
    dev = fp.outline_deviation([(y, 20.0 + (y == 120) * 2) for y in range(100, 140)], lambda y: 20.0)
    fails += not close(dev[0][0], 2, 0.01, "outline_deviation: a flat outline keeps its difference")
    fails += not close(dev[0][1], 120, 0, "outline_deviation: the worst row first")
    # The result records the skills checkout's commit, or "" where Git cannot read it.
    # The repository's top, which is this folder in an auditor's own repository and the
    # Meta-Agent's repository above it where the shared code lives there.
    here = str(Path(__file__).resolve().parents[1])
    top = subprocess.run(["git", "-C", here, "rev-parse", "--show-toplevel"],
                         capture_output=True, text=True).stdout.strip()
    repo = top or here
    sha = fr.skills_commit(repo)
    if top:
        fails += not close(len(sha) if sha else 0, 40, 0, "skills_commit: this repository's HEAD is a 40-character sha")
    else:
        # The shared code is bound into an auditor's session without its repository
        # (/agent_lib holds lib/ and tools/ and no .git), and the documented answer for a
        # folder Git cannot read is an empty string. Asking for a sha here would fail this
        # test in every session that runs it the way the auditors do.
        fails += not close(len(sha) if sha else 0, 0, 0,
                           "skills_commit: a copy bound without its repository gives an empty string")
    fails += not close(len(fr.skills_commit("/nonexistent/skills")), 0, 0, "skills_commit: a missing checkout gives an empty string")
    # Where Git refuses the checkout, HEAD is read from its files and agrees with Git.
    fails += not close(int(fr._head_from_files(repo) == sha), 1, 0, "skills_commit: HEAD read from .git files equals git rev-parse HEAD")
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / ".git"
        d.mkdir()
        (d / "HEAD").write_text("ref: refs/heads/main\n")
        (d / "packed-refs").write_text("# pack-refs with: peeled\n" + "b" * 40 + " refs/heads/main\n")
        fails += not close(int(fr._head_from_files(tmp) == "b" * 40), 1, 0, "skills_commit: a packed ref resolves")
        (d / "HEAD").write_text("c" * 40 + "\n")
        fails += not close(int(fr._head_from_files(tmp) == "c" * 40), 1, 0, "skills_commit: a detached HEAD resolves")
    # The checks are the contract's catalog (0.1.40): the id is built from the entry
    # and the panel, an entry outside the catalog is refused, and `inputs` and
    # `words` take no panel.
    fails += not close(int(fr.check_id("F21", "axes", "B") == "F-F21-axes-B"), 1, 0, "check_id: a per-panel entry")
    fails += not close(int(fr.check_id("F21", "inputs") == "F-F21-inputs"), 1, 0, "check_id: an entry without a panel")
    fails += not close(int(fr.check_id("F21", "points", None) == "F-F21-points"), 1, 0, "check_id: a one-panel figure names no panel")
    fails += not close(int(fr.check_id("F21", "points", "PD-1") == "F-F21-points-PD-1"), 1, 0, "check_id: a facet title with a hyphen")
    def refused(fn):
        try:
            fn()
        except ValueError:
            return 1
        return 0
    # `colours` was the example until the catalog of contract 0.1.61 added it; the example
    # is a question the catalog has never asked, so adding an entry does not make this pass
    # for the wrong reason.
    fails += not close(refused(lambda: fr.check_id("F21", "gridlines", "A")), 1, 0, "check_id: an entry outside the catalog is refused")
    fails += not close(int(fr.check_id("F21", "colours", "A") == "F-F21-colours-A"), 1, 0,
                       "check_id: the entries the 0.1.61 catalog added build ids")
    fails += not close(refused(lambda: fr.check_id("F21", "words", "A")), 1, 0, "check_id: a panel on `words` is refused")
    fails += not close(int(fr.parse_check_id("F21", "F-F21-points-PD-1") == ("points", "PD-1")), 1, 0, "parse_check_id: entry and hyphenated panel")
    fails += not close(int(fr.parse_check_id("F21", "F-F21-inputs") == ("inputs", None)), 1, 0, "parse_check_id: entry without panel")
    fails += not close(int(fr.parse_check_id("F21", "F-F21-001") is None), 1, 0, "parse_check_id: a numbered id is not a catalog id")
    fails += not close(int(fr.parse_check_id("F21", "F-F21-inputs-A") is None), 1, 0, "parse_check_id: a panel on `inputs` is not a catalog id")
    fails += not close(int(fr.parse_check_id("F21", "F-F22-axes-A") is None), 1, 0, "parse_check_id: another subject's id")
    # The validator applies the catalog to a result written under 0.1.40 or later and
    # leaves an earlier result's ids alone.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import validate_result as vr
    def result_with(ids, version="v0.1.40"):
        return {"contract": {"version": version}, "subjects": [{"id": "F21"}],
                "upstream": {"transformation": {"status": "PASS"}},
                "checks": [{"check_id": i, "status": "PASS", "method": "direct_calculation", "description": "x"} for i in ids]}
    fails += not close(len(vr.contract_problems(result_with(["F-F21-inputs", "F-F21-axes-A", "F-F21-axes-B", "F-F21-words"]))), 0, 0, "validate_result: catalog ids pass")
    fails += not close(len(vr.contract_problems(result_with(["F-F21-inputs", "F-F21-gridlines-A"]))), 1, 0, "validate_result: an entry outside the catalog is rejected")
    fails += not close(len(vr.contract_problems(result_with(["F-F21-inputs", "F-F21-values-A", "F-F21-colours-A", "F-F21-links-A"]))), 0, 0,
                       "validate_result: the entries the 0.1.61 catalog added are accepted")
    fails += not close(len(vr.contract_problems(result_with(["F-F21-inputs", "F-F21-001"]))), 1, 0, "validate_result: a numbered id is rejected under 0.1.40")
    fails += not close(len(vr.contract_problems(result_with(["F-F21-axes-A", "F-F21-axes-A"]))), 1, 0, "validate_result: a repeated id is rejected")
    fails += not close(len(vr.contract_problems(result_with(["F-F21-001", "F-F21-002"], "v0.1.38"))), 0, 0, "validate_result: an earlier result keeps its numbered ids")
    # The subject block records the content identity the contract computes (0.1.37+): the
    # same for a manifest rewritten with new times, different after a README edit.
    # Inside the auditor's container the pinned contract is bound at /contract; on the
    # host the versions live under agent_resources.
    contracts = sorted(Path("/managed/agent_resources/contracts/versions").glob("v*")) if Path("/managed/agent_resources/contracts/versions").exists() else []
    contracts.append(Path("/contract"))
    contracts = [c for c in contracts if (c / "tools" / "subject_identity.py").exists()]
    if contracts:
        import yaml
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); sub = root / "workspace" / "figures" / "F01_x"; sub.mkdir(parents=True)
            (root / "contract.lock.yaml").write_text(yaml.safe_dump({"contract": {"version": contracts[-1].name, "commit": "0" * 40, "path": str(contracts[-1])}}))
            (sub / "manifest.yaml").write_text("figure_id: F01\ncreated_at: 2026-09-01T00:00:00+0000\noutputs:\n- path: f.png\n  sha256: 'ffff'\n")
            (sub / "README.md").write_text("# F01\n")
            i1 = fr.identity_sha256(sub, root)
            (sub / "manifest.yaml").write_text("figure_id: F01\ncreated_at: 2026-09-09T00:00:00+0000\noutputs:\n- path: f.png\n  sha256: 'ffff'\n")
            i2 = fr.identity_sha256(sub, root)
            (sub / "README.md").write_text("# F01\n\nedited\n")
            i3 = fr.identity_sha256(sub, root)
            fails += not close(int(bool(i1) and i1 == i2 and i1 != i3), 1, 0, "identity_sha256: the contract's identity, unchanged by a rewritten created_at, changed by a README edit")
            # The audit id follows the same rule: a same-day result of the same subject
            # (checksum and identity) is replaced under its id; a changed identity or,
            # for a result without one, a later created_at takes the next suffix.
            (sub / "README.md").write_text("# F01\n")
            (root / "workspace" / "audit" / "figures" / "lib").mkdir(parents=True)
            subject = root / "workspace" / "audit" / "figures" / "F01"; subject.mkdir()
            today = f"{__import__('datetime').datetime.now(__import__('datetime').timezone.utc):%Y%m%d}"
            def old_result(identity, contract_version=contracts[-1].name):
                doc = {"audit_id": f"F-F01-{today}-2", "evaluated_at": "2026-09-05T00:00:00+0000",
                       "contract": {"version": contract_version, "commit": "0" * 40},
                       "subjects": [{"id": "F01", "sha256": "ffff"}]}
                if identity:
                    doc["subjects"][0]["identity_sha256"] = identity
                (subject / "audit.yaml").write_text(yaml.safe_dump(doc))
            old_result(i1)   # created_at 09-09 is later than evaluated_at, but the identity is the same
            fails += not close(int(fr.Result("F01", root).doc["audit_id"] == f"F-F01-{today}-2"), 1, 0, "audit_id: the same identity keeps the day's id despite a later created_at")
            old_result(i3)
            fails += not close(int(fr.Result("F01", root).doc["audit_id"] == f"F-F01-{today}-3"), 1, 0, "audit_id: a changed identity takes the next suffix")
            old_result(None)
            fails += not close(int(fr.Result("F01", root).doc["audit_id"] == f"F-F01-{today}-3"), 1, 0, "audit_id: a result without identity falls back to created_at, later here")
            (sub / "manifest.yaml").write_text("figure_id: F01\ncreated_at: 2026-09-01T00:00:00+0000\noutputs:\n- path: f.png\n  sha256: 'ffff'\n")
            fails += not close(int(fr.Result("F01", root).doc["audit_id"] == f"F-F01-{today}-2"), 1, 0, "audit_id: a result without identity keeps its id when created_at is earlier")
            # A same-day result of the unchanged subject under another contract version is a
            # finished audit under other rules, not an interim state: the re-judgment takes
            # the next suffix so Result.write() archives it.
            old_result(i1, "v0.0.1")
            fails += not close(int(fr.Result("F01", root).doc["audit_id"] == f"F-F01-{today}-3"), 1, 0, "audit_id: a result under another contract version takes the next suffix")
            # The figure verifier records the finer identity (content, declarations,
            # narrative), not the whole-subject hash, so a component it does not read
            # (execution: generated_by, software) can change without staling it, while
            # a component it does read (narrative: the README) still does.
            (sub / "manifest.yaml").write_text(
                "figure_id: F01\ncreated_at: 2026-09-01T00:00:00+0000\n"
                "outputs:\n- path: f.png\n  sha256: 'ffff'\n"
                "generated_by:\n  image:\n    version: 0.1.5\n")
            c1 = fr.identity_components(sub, root)
            fails += not close(int(bool(c1) and set(c1) == set(fr.IDENTITY_COMPONENTS)), 1, 0,
                                "identity_components: the figure verifier's three components, no others")
            (sub / "manifest.yaml").write_text(
                "figure_id: F01\ncreated_at: 2026-09-09T00:00:00+0000\n"
                "outputs:\n- path: f.png\n  sha256: 'ffff'\n"
                "generated_by:\n  image:\n    version: 0.1.6\n")
            c2 = fr.identity_components(sub, root)
            fails += not close(int(c1 == c2), 1, 0,
                                "identity_components: unchanged by a rewritten created_at and a changed execution component")
            (sub / "README.md").write_text("# F01\n\nedited\n")
            c3 = fr.identity_components(sub, root)
            fails += not close(int(c1["narrative"] != c3["narrative"] and c1["content"] == c3["content"]), 1, 0,
                                "identity_components: a README edit changes narrative alone")
            (sub / "README.md").write_text("# F01\n")
            def old_result_components(identity, contract_version=contracts[-1].name):
                doc = {"audit_id": f"F-F01-{today}-2", "evaluated_at": "2026-09-05T00:00:00+0000",
                       "contract": {"version": contract_version, "commit": "0" * 40},
                       "subjects": [{"id": "F01", "sha256": "ffff", "identity": identity}]}
                (subject / "audit.yaml").write_text(yaml.safe_dump(doc))
            old_result_components(c1)
            fails += not close(int(fr.Result("F01", root).doc["audit_id"] == f"F-F01-{today}-2"), 1, 0,
                                "audit_id: unchanged components keep the day's id despite a later created_at")
            old_result_components(c3)
            fails += not close(int(fr.Result("F01", root).doc["audit_id"] == f"F-F01-{today}-3"), 1, 0,
                                "audit_id: a changed narrative component takes the next suffix")
            # Result.check() builds the catalog id and refuses a second check of the same entry and panel.
            res = fr.Result("F01", root)
            rec = res.check("lines", "A", status="PASS", method="direct_calculation", claim="c", checked_by="b", observed="o 1")
            fails += not close(int(rec["check_id"] == "F-F01-lines-A" and rec["description"].startswith("Panel A: ")), 1, 0, "Result.check: id F-F01-lines-A and the panel in the description")
            fails += not close(int(res.check("inputs", status="PASS", method="direct_calculation", claim="c", checked_by="b", observed="o 1")["check_id"] == "F-F01-inputs"), 1, 0, "Result.check: inputs takes no panel")
            fails += not close(refused(lambda: res.check("lines", "A", status="PASS", method="direct_calculation", claim="c", checked_by="b", observed="o 1")), 1, 0, "Result.check: a repeated entry and panel is refused")
            fails += not close(refused(lambda: res.check("PASS", "direct_calculation", status="PASS", method="direct_calculation", claim="c", checked_by="b", observed="o 1")), 1, 0, "Result.check: the old positional call (status first) is refused")
            fails += words_assertion_m01_054028(fr, vr, root, refused)
            fails += words_elements_f06_184903(fr, vr, root, refused)
            fails += self_review_20260925(fr, fp, vr, root, refused, im, p)
            fails += absence_counts_20260926(fr, fp, vr, root, refused)
            fails += not_applicable_20261016(fr, vr, root, refused)
            lw = fr.Result("F01", root).legend_words()
            fails += not close(int(isinstance(lw["n_issues"], int) and any(ch.isdigit() for ch in lw["observed"])), 1, 0,
                               "legend: Result.legend_words() counts its issues and states them with numbers")
    else:
        print("skip identity_sha256: no contract worktree with tools/subject_identity.py here")
    print(f"\n{fails} expectation(s) failed")
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
