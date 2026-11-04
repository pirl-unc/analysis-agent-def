#!/usr/bin/env python3
"""The content stage for two delimited text tables whose checksums differ.

    from compare_table import compare_tables
    r = compare_tables(production_tsv, clone_tsv)          # a dict, below

    python3 compare_table.py <production table> <clone table>   # prints the dict as YAML, exits 0

Lines beginning with `comment` (default "#", a VCF's or a log's header) are compared
apart from the body, line for line, and every one that differs is listed. The body is
split on `sep` and compared cell by cell:

  - a cell equal as text is equal;
  - a cell that is an integer in both copies (no point, no exponent) is compared exactly,
    so a count that moves is a text difference and never a rounding;
  - a cell that is a decimal number in both copies is a numeric difference, and the
    largest relative and absolute differences are reported with their row and column;
  - anything else that differs (a label, a flag, a number against a word) is a text
    difference.

`outcome` is one of:
  equal           comment lines and every body cell equal as text
  numeric_only    the same shape and header row, and every differing body cell a decimal
                  number in both copies; `largest_relative` and `largest_absolute` say
                  where and how large. Differing comment lines are listed beside it
  comment_only    every body cell equal, and some comment line differs: a table whose
                  data reproduce and whose header text does not
  differs         some body cell differs as text; `first_text_difference` names it
  not_comparable  the number of body rows, a row's number of cells, or the header row
                  differs; `first_text_difference` says which

No tolerance is applied here: the bound is the subject's own declaration, and the
caller holds the largest difference against it (REP-M23).
"""
import re
import sys
from pathlib import Path

INTEGER = re.compile(r"^[+-]?\d+$")
DECIMAL = re.compile(r"^[+-]?(\d+\.\d*|\.\d+|\d+)([eE][+-]?\d+)?$")


def _is_decimal(cell):
    return bool(DECIMAL.match(cell)) and not INTEGER.match(cell)


def compare_tables(a, b, sep="\t", comment="#"):
    la = Path(a).read_text().splitlines()
    lb = Path(b).read_text().splitlines()
    ca = [l for l in la if comment and l.startswith(comment)]
    cb = [l for l in lb if comment and l.startswith(comment)]
    ba = [l.split(sep) for l in la if not (comment and l.startswith(comment))]
    bb = [l.split(sep) for l in lb if not (comment and l.startswith(comment))]
    out = {
        "rows": [len(ba), len(bb)],
        "comment_lines": [len(ca), len(cb)],
        "comment_lines_differ": [i + 1 for i, (x, y) in enumerate(zip(ca, cb)) if x != y]
        + ([f"{len(ca)} against {len(cb)} lines"] if len(ca) != len(cb) else []),
        "numeric_cells_differ": 0,
        "text_cells_differ": 0,
        "largest_relative": None,
        "largest_absolute": None,
        "first_text_difference": None,
    }
    if len(ba) != len(bb):
        out["outcome"] = "not_comparable"
        out["first_text_difference"] = f"{len(ba)} body rows against {len(bb)}"
        return out
    header = ba[0] if ba else []
    if ba and ba[0] != bb[0]:
        out["outcome"] = "not_comparable"
        out["first_text_difference"] = f"header row differs: {sep.join(ba[0])!r} against {sep.join(bb[0])!r}"
        return out
    rel_best, abs_best = (-1.0, None), (-1.0, None)
    for i, (r, s) in enumerate(zip(ba, bb)):
        if len(r) != len(s):
            out["outcome"] = "not_comparable"
            out["first_text_difference"] = f"body row {i + 1} has {len(r)} cells against {len(s)}"
            return out
        for j, (x, y) in enumerate(zip(r, s)):
            if x == y:
                continue
            col = header[j] if j < len(header) else f"column {j + 1}"
            where = f"row {i + 1} {col}"
            if _is_decimal(x) and _is_decimal(y):
                fx, fy = float(x), float(y)
                ad = abs(fx - fy)
                scale = max(abs(fx), abs(fy))
                rd = ad / scale if scale > 0 else 0.0
                out["numeric_cells_differ"] += 1
                if rd > rel_best[0]:
                    rel_best = (rd, {"where": where, "production": x, "clone": y, "value": rd})
                if ad > abs_best[0]:
                    abs_best = (ad, {"where": where, "production": x, "clone": y, "value": ad})
            else:
                out["text_cells_differ"] += 1
                if out["first_text_difference"] is None:
                    out["first_text_difference"] = f"{where}: {x!r} against {y!r}"
    out["largest_relative"] = rel_best[1]
    out["largest_absolute"] = abs_best[1]
    if out["text_cells_differ"]:
        out["outcome"] = "differs"
    elif out["numeric_cells_differ"]:
        out["outcome"] = "numeric_only"
    else:
        out["outcome"] = "equal" if not out["comment_lines_differ"] else "comment_only"
    return out


if __name__ == "__main__":
    import yaml

    print(yaml.safe_dump(compare_tables(sys.argv[1], sys.argv[2]), sort_keys=False, width=120))
